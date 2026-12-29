import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock


class BenchTests(unittest.TestCase):
    def test_anonymous_pairs_counterbalanced_without_user_context(self):
        from scripts import carbon_bench as c

        with TemporaryDirectory() as tmp:
            rows = c.cases()
            for row in rows:
                for arm in ("personal", "baseline"):
                    (Path(tmp) / f"{row['id']}-{arm}.json").write_text(
                        c.json.dumps(dict(row, arm=arm, text=arm, session="secret"))
                    )
            a, b = c.pairs(Path(tmp), False), c.pairs(Path(tmp), True)
            self.assertEqual(len(a), 20)
            self.assertTrue(all(x["A"] == y["B"] and x["B"] == y["A"] for x, y in zip(a, b, strict=True)))
            self.assertNotIn("secret", str(a))
            self.assertEqual(sum(x["A"] == "baseline" for x in a), 10)

    def test_judgment_requires_both_positions_and_disagreement_is_visible(self):
        from scripts.carbon_bench import verdict

        self.assertEqual(verdict("A", "A", True), "unstable")
        self.assertEqual(verdict("A", "B", True), "personal")
        self.assertEqual(verdict("tie", "tie", False), "tie")
        self.assertEqual(verdict("neither", "neither", True), "neither")
        with self.assertRaises(ValueError):
            verdict("C", "D", True)

    def test_stop_before_more_calls_on_error_and_resume(self):
        from scripts import carbon_bench as c

        with TemporaryDirectory() as tmp:
            request = Mock(side_effect=ValueError("bad"))
            with self.assertRaises(ValueError):
                c.write(Path(tmp), request)
            self.assertEqual(request.call_count, 1)
            f = Mock(side_effect=lambda prompt: [{"id": x["id"], "text": "Draft"} for x in c.cases()])
            c.write(Path(tmp), f)
            c.write(Path(tmp), f)
            self.assertEqual(f.call_count, 2)

    def test_reject_partial_or_duplicate_response(self):
        from scripts.carbon_bench import validate

        for response in ([], [{"id": 1, "text": "a"}] * 20, [{"id": n, "text": ""} for n in range(1, 21)]):
            with self.assertRaises(ValueError):
                validate(response)

    def test_no_generation_without_explicit_call_budget(self):
        from scripts import carbon_bench as c

        with self.assertRaises(ValueError):
            c.Client("key", 0)("test")

    def test_no_mixing_or_uploading_changed_inputs(self):
        from scripts import carbon_bench as c

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for row in c.cases():
                for arm in c.ARMS:
                    c.save(root / f"{row['id']}-{arm}.json", dict(row, arm=arm, text="Draft"))
            request = Mock(
                side_effect=lambda prompt: [{"id": x["id"], "pick": "tie", "why": "Same"} for x in c.cases()]
            )
            c.judge(root, root, request)
            first = root / "1-baseline.json"
            c.save(first, dict(c.cases()[0], arm="baseline", text="Changed"))
            with self.assertRaises(ValueError):
                c.judge(root, root, request)
            c.save(first, dict(c.cases()[0], arm="baseline", text="PRIVATE_CANARY"))
            with self.assertRaises(ValueError):
                c.pairs(root, False)
            self.assertEqual(request.call_count, 2)

    def test_offline_review_reuses_complete_cached_batches(self):
        from scripts import carbon_bench as c

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for row in c.cases():
                for arm in c.ARMS:
                    c.save(root / f"{row['id']}-{arm}.json", dict(row, arm=arm, text="Claude draft"))
            c.write(root, lambda prompt: [{"id": x["id"], "text": "Carbon draft"} for x in c.cases()])
            c.review(root, root)
            self.assertIn("Carbon draft", (root / "carbon.html").read_text())
            self.assertIn("Claude draft", (root / "writers.html").read_text())
            self.assertNotIn("Claude draft", (root / "carbon.html").read_text())
