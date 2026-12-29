import unittest


class QualityTests(unittest.TestCase):
    def test_twenty_fresh_cases_are_paired_and_balanced(self):
        from scripts.quality_pilot import cases

        items = cases()
        self.assertEqual(len({i["brief"] for i in items}), 20)
        self.assertEqual(sum(i["platform"] == "x" for i in items), 10)
        self.assertTrue(all(i["required"] in i["brief"] for i in items))

    def test_checks_missing_context_new_numbers_and_private_text(self):
        from scripts.quality_pilot import check

        case = {"brief": "In a simulation we had 2 retries", "required": "retries", "platform": "x"}
        bad = check(case, "We had a 56% lift. PRIVATE_CANARY")
        self.assertTrue({"missing context", "number outside brief", "lost subject", "private marker"} <= set(bad))
        self.assertEqual(check(case, "In a simulation we had 2 retries."), [])
        self.assertIn("missing draft", check(case, ""))
        self.assertIn("number outside brief", check(case, "A simulation showed 2% retries."))

    def test_no_grading_of_missing_votes_or_rejected_both(self):
        from scripts.quality_pilot import tally

        self.assertEqual(
            tally(["AB", "BA", "AB", "BA"], ["A", "A", "neither", ""]),
            {"baseline": 1, "personal": 1, "neither": 1, "pending": 1},
        )
        with self.assertRaises(ValueError):
            tally(["AB"], ["C"])

    def test_opener_check_uses_current_brief_and_respects_exact_quotes(self):
        from library.lint import copied_opening

        text = "In a simulation we ran, a refund was promised."
        self.assertTrue(copied_opening(text, "Draft a post. " + text))
        self.assertFalse(copied_opening(text, "Use this verbatim. " + text))
        self.assertFalse(copied_opening("Did the refund land?", "Say the refund didn't land"))
        self.assertFalse(copied_opening("", text))

    def test_blind_review_blocks_incomplete_pairs_and_embedded_html(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from scripts.quality_pilot import cases
        from scripts.review_drafts import render

        with TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaises(ValueError):
                render(path)
            for case in cases():
                for arm in ("baseline", "personal"):
                    row = dict(case, arm=arm, text="</script><bad> Test", cost=0.12, flags=[])
                    (path / f"{case['id']}-{arm}.json").write_text(json.dumps(row))
            page, report = render(path)
            self.assertNotIn("</script><bad>", page)
            self.assertIn("Neither", page)
            self.assertEqual(report["pairs"], 20)

    def test_resume_skips_valid_drafts_and_stops_on_first_failure(self):
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from scripts import quality_pilot as q

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "eval"
            out.mkdir()
            case = q.cases()[0]
            payload = json.dumps(dict(case, arm="baseline", text="Already reviewed"))
            path = out / "1-baseline.json"
            path.write_text(payload)
            self.assertEqual(len(q.pending(out)), 39)
            with (
                patch.object(q.jobs, "HOME", Path(tmp)),
                patch.object(q.jobs, "not_ready", return_value=None),
                patch.object(q.jobs, "run_job", return_value=q.jobs.Result(ok=False, reply="failed")) as runner,
                patch.dict(q.os.environ, NEATLOGS_ENDPOINT=""),
            ):
                with self.assertRaises(RuntimeError):
                    q.generate(out, 1, resume=True)
                self.assertEqual(runner.call_count, 1)
                self.assertEqual(path.read_text(), payload)

    def test_before_after_only_pairs_same_brief_and_same_profile(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from scripts.quality_pilot import cases
        from scripts.review_drafts import compare

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for version in ["old", "new"]:
                (root / version).mkdir()
                for case in cases()[:2]:
                    text = "These are test words." if case["id"] == 1 or version == "old" else ""
                    row = dict(case, arm="personal", text=text)
                    (root / version / f"{case['id']}-personal.json").write_text(json.dumps(row))
            page, stats = compare(root / "old", root / "new")
            self.assertEqual(stats["pairs"], 1)
            self.assertEqual(stats["unpaired"], 39)
            self.assertIn("After revision", page)
            self.assertNotIn("of 20", page)

    def test_dry_run_and_pair_budget(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from scripts import quality_pilot as q

        with TemporaryDirectory() as temp:
            path = Path(temp) / "pilot"
            with patch.object(q, "generate") as generate:
                q.main([str(path)])
                generate.assert_not_called()
            self.assertFalse(path.exists())
            with (
                patch.object(q.jobs, "HOME", Path(temp)),
                patch.object(q.jobs, "not_ready", return_value=None),
                patch.object(
                    q.jobs,
                    "run_job",
                    return_value=q.jobs.Result(ok=True, reply="ok", drafts={"linkedin": "hello", "x": "hello"}),
                ) as runner,
            ):
                q.generate(path, 2, max_calls=2)
                self.assertEqual(runner.call_count, 2)
                self.assertEqual(len({f.name.split("-")[0] for f in path.glob("*.json")}), 1)

    def test_lint_prints_opening_warnings_and_flags_vague_questions(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from library import lint

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.md"
            (Path(tmp) / "lint.json").write_text('{"platforms":{"x":{}}}')
            path.write_text(
                "in a simulation we ran, an export failed.\n---\nwould your agent catch a false success?\ncheck the destination.\n---\ndid the new export reach the bucket?"
            )
            buf = StringIO()
            with (
                patch.dict(
                    lint.os.environ,
                    NEATCONTENT_PACK=tmp,
                    NEATCONTENT_ASK="In a simulation we ran, an export failed.",
                ),
                redirect_stdout(buf),
            ):
                self.assertEqual(lint.main(["--platform", "x", str(path)]), 0)
            self.assertIn("copied-opening (post 1)", buf.getvalue())
            self.assertIn("generic-question (post 2)", buf.getvalue())
            self.assertNotIn("post 3", buf.getvalue())

    def test_archive_has_no_raw_text_or_duplicate_votes(self):
        from scripts.post_bench import summarize

        rows = [{"text": f"private {n}", "likes": n, "views": 100} for n in range(8)]
        profile = summarize(rows + [rows[1]], "x")
        self.assertEqual(profile["all"]["count"], 8)
        self.assertEqual(profile["high"]["count"], 2)
        self.assertNotIn("private", str(profile))
        self.assertIsNone(summarize(rows, "linkedin")["rate"])
