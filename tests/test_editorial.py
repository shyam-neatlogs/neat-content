import os
import unittest
from unittest.mock import patch

from neatcontent import jobs


class EditorialTest(unittest.TestCase):
    def test_editorial_contract_reaches_worker_only_in_pilot(self):
        with patch.dict(os.environ, NEATCONTENT_ENGINE="1"):
            prompt = jobs.build_prompt("Write a LinkedIn post", 1)
            self.assertIn("two genuinely different angles", prompt)
            self.assertIn("false positive", prompt)
            self.assertIn("one specific question", prompt)
        with patch.dict(os.environ, NEATCONTENT_ENGINE="0"):
            self.assertNotIn("two genuinely different angles", jobs.build_prompt("Hello", 1))

    def test_checks_real_defects(self):
        from neatcontent import editorial as ed

        task = {"id": 1, "platform": "x", "brief": "In a simulation the export failed."}
        self.assertIn("unsupported number", ed.issues(task, "In production we lost 14 files."))
        self.assertIn("missing qualification", ed.issues(task, "An export failed."))
        self.assertIn(
            "repeated opening",
            ed.issues(task, "the export failed in a simulation.", ["the export failed in a different run."]),
        )
        self.assertFalse(ed.issues(task, "the simulated export failed."))

    def test_bad_or_repeated_candidates_rejected(self):
        from neatcontent import editorial as ed

        tasks = [{"id": 1, "platform": "x", "brief": "Test"}]
        for value in [[], [{"id": 2}], [{"id": 1, "a": "same", "b": "same"}], [{"id": 1, "a": "a", "b": "b"}] * 2]:
            with self.assertRaises(ValueError):
                ed.parse(value, tasks)
        self.assertEqual(ed.parse([{"id": 1, "a": "why", "b": "how"}], tasks)[1]["a"], "why")

    def test_no_publishable_claim_without_valid_selection(self):
        from neatcontent import editorial as ed

        task = {"id": 1, "platform": "x", "brief": "In a simulation we found an error."}
        with self.assertRaises(ValueError):
            ed.parse([{"id": 1, "choice": "A", "text": "we gained 14 users", "critique": "bad"}], [task], True)
        answer = {"id": 1, "choice": "ask", "text": "What was the error?", "critique": "missing"}
        self.assertEqual(ed.parse([answer], [task], True)[1]["choice"], "ask")

    def test_workflow_selects_and_edits_then_reuses_cache(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock

        from neatcontent.editorial import compose
        from scripts import carbon_bench as c

        self.assertTrue(hasattr(c, "recorded"))
        task = {"id": 1, "platform": "x", "brief": "In a simulation the result was stale."}
        with TemporaryDirectory() as d:
            provider = Mock(
                side_effect=[
                    [{"id": 1, "a": "in a simulation the result was stale.", "b": "Fresh?"}],
                    [
                        {
                            "id": 1,
                            "choice": "B",
                            "text": "did the simulated run update the value?",
                            "critique": "Specific.",
                        }
                    ],
                ]
            )
            for _ in range(2):
                request = c.recorded(Path(d), "sample", provider)
                result = compose([task], {"role": "writer"}, request)
                self.assertEqual(result[1]["choice"], "B")
            self.assertEqual(provider.call_count, 2)
            self.assertIn("copied lead", provider.call_args.args[0])
            with self.assertRaises(ValueError):
                compose([task], {"role": "changed"}, c.recorded(Path(d), "sample", provider))

    def test_notice_uniform_shape_even_when_openings_differ(self):
        from neatcontent import editorial as ed

        self.assertTrue(hasattr(ed, "batch_notes"))
        drafts = [str(i) + " different wording? abc. test it." for i in range(6)]
        self.assertIn("same shape", ed.batch_notes(drafts))
        self.assertFalse(ed.batch_notes(drafts[:2]))
        self.assertFalse(ed.batch_notes(["word " * i for i in range(1, 10)]))

    def test_blind_comparison_is_complete_and_unchanged_on_replay(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from scripts import carbon_bench as c

        self.assertTrue(hasattr(c, "compare_edits"))
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            old = [{"id": t["id"], "text": "A simulated example."} for t in c.cases()]
            c.save(dest / "carbon-personal.json", {"rows": old})
            for platform in ["x", "linkedin"]:
                new = [
                    {"id": t["id"], "choice": "A", "critique": "Clear", "text": "A different simulation."}
                    for t in c.cases()
                    if t["platform"] == platform
                ]
                c.save(dest / f"{platform}-polished.json", new)
            c.compare_edits(dest, dest)
            self.assertEqual(len(c.pairs(dest / "comparison", False)), 20)
            self.assertIn("Earlier writer", (dest / "compare.html").read_text())
            self.assertNotIn("With preference", (dest / "compare.html").read_text())
            c.save(dest / "linkedin-polished.json", new[:-1])
            with self.assertRaises(ValueError):
                c.compare_edits(dest, dest)

    def test_local_writer_only_shares_scoped_reviewed_context_with_opt_in(self):
        from library import voice as editorial

        self.assertTrue(hasattr(editorial, "profile"))
        items = [
            {"platform": "x", "kind": "orig", "style": "Write plainly"},
            {"platform": "linkedin", "kind": "orig", "style": "hidden"},
            {"platform": "x", "kind": "reply", "style": "hidden"},
            {"dimension": "audience", "value": "developers", "extra": "hidden"},
            {"work": "cache", "example": "Warm it first", "private": "hidden"},
        ]
        voice = editorial.profile(items, "x", "orig", "cache")
        self.assertNotIn("hidden", str(voice))
        self.assertIn("developers", str(voice))
        self.assertIn("Warm it first", str(voice))
        self.assertIn("Write plainly", str(voice))

    def test_private_draft_preview_and_generation_dont_use_the_archive(self):
        import json
        import tempfile
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        from unittest.mock import Mock

        self.assertTrue(Path("scripts/draft.py").is_file())
        from scripts import draft

        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            (d / "reviewed.json").write_text(json.dumps([{"dimension": "expertise", "value": "delivery"}]))
            (d / "persona.md").write_text("not approved to share")
            args = ["x", "The parcel was delivered.", "--reviewed", str(d / "reviewed.json")]
            out = StringIO()
            with patch.object(draft, "Client") as client, redirect_stdout(out):
                draft.main(args)
            client.assert_not_called()
            self.assertIn("delivery", out.getvalue())
            self.assertNotIn("not approved", out.getvalue())
            provider = Mock(
                side_effect=[
                    [{"id": 1, "a": "a", "b": "b"}],
                    [{"id": 1, "text": "delivered.", "choice": "B", "critique": "correct"}],
                ]
            )
            with patch.object(draft, "Client", return_value=provider), redirect_stdout(out):
                draft.main(args + ["--send-to-gemini"])
            self.assertEqual(provider.call_count, 2)
            self.assertNotIn("not approved", str(provider.call_args_list))

    def test_unseen_voice_trial_separates_readers_and_keeps_missing_evidence(self):
        from scripts import carbon_bench as c

        self.assertTrue(hasattr(c, "fresh_briefs"))
        tasks = c.fresh_briefs()
        self.assertEqual(len({t["id"] for t in tasks}), len(tasks))
        self.assertFalse({t["brief"] for t in tasks} & {t["brief"] for t in c.cases()})
        self.assertEqual(tasks[0]["brief"], tasks[1]["brief"])
        self.assertNotEqual(tasks[0]["author"], tasks[1]["author"])

    def test_native_worker_catches_second_sentence_parroting_and_missing_context(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from library import lint

        ask = "Draft X. In a simulation we ran, the search answer cited a deleted page."
        with TemporaryDirectory() as folder, patch.dict(os.environ, NEATCONTENT_ASK=ask):
            path = Path(folder) / "x.md"
            path.write_text(
                "does this happen? in a simulation we ran, the search answer cited a deleted page.\n---\nsearch cited a deleted page."
            )
            buf = StringIO()
            with redirect_stdout(buf):
                lint.main(["--platform", "x", str(path)])
            self.assertIn("copied-passage (post 1)", buf.getvalue())
            self.assertIn("missing-qualification (post 2)", buf.getvalue())

    def test_user_specified_evidence_must_survive_the_edit(self):
        from neatcontent.editorial import parse

        task = {
            "id": 1,
            "platform": "x",
            "brief": "Delete the page and wait for index sync.",
            "preserve": ["index sync"],
        }
        row = {"id": 1, "choice": "B", "critique": "shorter", "text": "delete the page."}
        with self.assertRaises(ValueError):
            parse([row], [task], True)
        row["text"] = "wait for index sync."
        self.assertEqual(parse([row], [task], True)[1]["choice"], "B")

    def test_distinguishes_suggested_checks_from_unsupported_routine(self):
        from library import lint

        self.assertTrue(hasattr(lint, "routine_claim"))
        source = "In a simulation, an expired export reported success."
        self.assertTrue(lint.routine_claim("In the mock test, it passed. I check the file timestamp.", source))
        self.assertFalse(lint.routine_claim("I'd check the file timestamp.", source))
        self.assertFalse(
            lint.routine_claim("I check the file timestamp.", source + " I check the file timestamp.")
        )

    def test_polish_cannot_change_author_choice_or_turn_a_question_into_a_claim(self):
        from unittest.mock import Mock

        from neatcontent import editorial as ed

        tasks = [{"id": n, "platform": "x", "brief": "Write a post."} for n in range(5)]
        draft = {n: {"id": n, "choice": "A", "text": "words", "critique": "ok"} for n in range(5)}
        draft[0].update(choice="ask", text="Proof?")
        response = Mock(return_value=[dict(row, choice="B") for row in draft.values()])
        with self.assertRaises(ValueError):
            ed.finish(tasks, {}, draft, response)
        response.return_value = [dict(row, choice="A", text="changed") for row in draft.values()]
        self.assertEqual(ed.finish(tasks, {}, draft, response)[0]["text"], "Proof?")
