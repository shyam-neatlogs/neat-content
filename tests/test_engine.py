"""Opt-in author workflow, using the same Slack actions and worker as production."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from neatcontent import learn, mcp
from tests.test_feedback import FakeSlack, app, click, feedback, writer


class EngineTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, NEATCONTENT_ENGINE="1", NEATCONTENT_ALLOWED_USERS="U1,U2")
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.client = FakeSlack()
        self.bot = app.Bot(
            self.client,
            self.home,
            writer(
                [
                    "Excited to share the booking demo.",
                    "One retry. Two bookings.",
                    "Two bookings in a simulation.",
                    "Simulating retries exposed duplicate reservations.",
                ]
            ),
        )
        self.n = 0
        self.api = mcp.Api(self.bot)

    def send(self, text, user="U1", channel="D1"):
        self.n += 1
        self.bot.on_mention(
            {"user": user, "channel": channel, "thread_ts": "100.1", "ts": f"100.{self.n}", "text": text}
        )
        if self.bot.queue.qsize():
            self.assertTrue(self.bot.work_one().ok)

    def press(self, action, user="U1"):
        payload = click(self.client, action, user=user)
        payload["channel"]["id"] = "D1"
        if action.startswith("neatcontent_learn_"):
            learn.on_press(self.bot, payload)
        else:
            self.bot.on_feedback(payload)
        return payload

    def context(self, user="U1", platform="x", kind="orig"):
        return self.api.call(user, "get_voice_context", {"platform": platform, "kind": kind})["voice"]

    def test_complete_rewrite_reviews_all_corrections_then_remembers_only_style(self):
        for text in (
            "Write about our test",
            "Lead with the failure",
            "Say this is a simulation",
            "Shorter just this time",
        ):
            self.send(text)
        self.press(feedback.APPROVE)
        cards = [kw for k, kw in self.client.calls if k == "post" and kw["channel"] == "U1"]
        self.assertEqual(len(cards), 1)
        self.assertIn("3 revisions", str(cards))
        self.assertNotIn("Lead with the failure", self.context())
        self.press("neatcontent_learn_accept", "U2")
        self.assertNotIn("Lead with the failure", self.context())
        save = self.press("neatcontent_learn_accept")
        self.assertIn("Lead with the failure", self.context())
        for forbidden in ("simulation", "Shorter", "reservations", "Excited"):
            self.assertNotIn(forbidden, self.context())
        for other in (self.context("U2"), self.context(platform="linkedin"), self.context(kind="reply")):
            self.assertNotIn("Lead with the failure", other)
        self.press("neatcontent_learn_revert")
        learn.on_press(self.bot, save)
        self.assertNotIn("Lead with the failure", self.context())

    def test_cold_start_requires_review_and_forget_invalidates_pending(self):
        self.send("Learn my voice")
        self.assertIn("my work", str(self.client.calls).lower())
        self.send("My work: Agent reliability | I check what changed on disk.")
        self.assertNotIn("Agent reliability", self.context())
        self.press("neatcontent_learn_accept")
        self.assertIn("Agent reliability", self.context())
        self.assertIn("I check what changed on disk.", self.context())
        self.send("My work: New project | My own sentence")
        save = click(self.client, "neatcontent_learn_accept")
        learn.forget(self.bot, "U1")
        learn.on_press(self.bot, save)
        self.assertNotIn("New project", self.context())
        self.assertNotIn("Agent reliability", self.context())

    def test_no_public_work_setup_or_accidental_one_off(self):
        self.send("my work: private topic | I use short lines", channel="C1")
        self.assertEqual(len(self.bot.runner.seen), 0)
        self.assertNotIn("private topic", str(self.client.calls))
        self.send("draft a post")
        self.send("Lead with the failure just this time")
        self.press(feedback.APPROVE)
        self.assertNotIn("neatcontent_learn_accept", str(self.client.calls))

    def test_new_piece_and_author_are_boundaries(self):
        self.send("write x")
        self.send("Lead with the failure")
        self.send("New post: write about hiring")
        self.send("Drop hashtags", user="U2")
        self.bot.learn_from_approval("U1", "A", "D1", "100.1", "D1:100.3")
        self.assertNotIn("neatcontent_learn_accept", str(self.client.calls))

    def test_mcp_tool_listing_and_profile_are_per_caller(self):
        listing = mcp.answer(self.api, "U1", {"id": 1, "method": "tools/list"})
        self.assertIn("propose_voice", [t["name"] for t in listing["result"]["tools"]])
        args = {"work": "Retry testing", "example": "Count the bookings."}
        with self.assertRaises(mcp.ToolError):
            self.api.call("U1", "propose_voice", dict(args, user="U2"))
        result = self.api.call("U1", "propose_voice", args)
        self.assertEqual(result["status"], "pending")
        self.assertNotIn("Retry testing", self.context())
        self.press("neatcontent_learn_accept")
        self.assertIn("Retry testing", self.context())
        self.assertNotIn("Retry testing", self.context("U2"))
        with self.assertRaises(mcp.ToolError):
            self.api.call("U1", "propose_voice", {"work": "foo", "example": "secret\nkey"})

    def test_mcp_branch_follows_requested_parent_only(self):
        stamps = iter(str(i) + ".1" for i in range(100, 200))

        def post(**kw):
            self.client.calls.append(("post", kw))
            return {"ts": next(stamps), "channel": "D1"}

        self.client.chat_postMessage = post
        original = self.api.create_content("U1", "retry", "x")["job_id"]
        self.bot.work_one()
        self.api.revise_content("U1", original, "Drop hashtags")
        self.bot.work_one()
        final = self.api.revise_content("U1", original, "Lead with the failure")["job_id"]
        self.bot.work_one()
        for _ in range(2):
            self.api.give_feedback("U1", final, "approve")
        cards = [kw for k, kw in self.client.calls if "neatcontent_learn_accept" in str(kw)]
        self.assertEqual(len(cards), 1)
        self.assertNotIn("Drop hashtags", str(cards))
        self.press("neatcontent_learn_accept")
        self.assertIn("Lead with the failure", self.context())

    def test_unknown_missing_and_wrong_owner_never_save(self):
        for invalid in ("x", "linkedin"):
            self.assertNotIn("secret", self.context(platform=invalid))
        with self.assertRaises(mcp.ToolError):
            self.api.call("U1", "get_voice_context", {"platform": "x", "kind": "../../bad"})

    def test_only_an_author_grounded_hint_can_propose_style(self):
        def runner(cmd, cwd, **kw):
            result = fake(cmd, cwd, **kw)
            out = Path(cwd) / "out" / str(len(fake.seen)) / "reply.json"
            out.write_text(json.dumps({"voice_hint": {"style": "question", "evidence": "make me curious"}}))
            return result

        fake = writer(["old", "changed", "different"])
        self.bot.runner = runner
        self.send("write a post")
        self.send("simulation")
        self.press(feedback.APPROVE)
        self.assertNotIn("neatcontent_learn_accept", str(self.client.calls))
        self.send("Can you make me curious with a question?")
        self.press(feedback.APPROVE)
        self.assertIn("Open with a question", str(self.client.calls))

    def test_missing_history_and_forget_skip_learning(self):
        self.send("write about retry")
        self.client.conversations_replies = lambda **kw: (_ for _ in ()).throw(RuntimeError())
        self.send("Drop hashtags")
        self.press(feedback.APPROVE)
        self.assertNotIn("neatcontent_learn_accept", str(self.client.calls))

    def test_private_review_can_be_declined(self):
        self.send("write a post")
        self.send("Drop hashtags")
        action = self.press(feedback.APPROVE)
        accept = click(self.client, "neatcontent_learn_accept")
        self.press("neatcontent_learn_decline")
        learn.on_press(self.bot, accept)
        self.bot.on_feedback(action)
        self.assertNotIn("Avoid hashtags", self.context())

    def test_feedback_sweep_separates_format_author_and_window(self):
        args = {
            "url": "https://x.com/me/status/123",
            "window": "7d",
            "impressions": 2000,
            "useful_replies": 4,
            "kind": "orig",
        }
        for _ in range(2):
            self.api.call("U1", "record_outcome", args)
        self.api.call("U1", "record_outcome", dict(args, window="24h", useful_replies=0))
        self.api.call("U1", "record_outcome", dict(args, url="https://x.com/me/status/234", kind="reply"))
        with self.assertRaises(mcp.ToolError):
            self.api.call("U1", "record_outcome", dict(args, url="https://evil.example/status/3"))
        with self.assertRaises(mcp.ToolError):
            self.api.call("U1", "record_outcome", dict(args, useful_replies=-1))
        query = {"platform": "x", "kind": "orig", "window": "7d"}
        summary = self.api.call("U1", "content_sweep", query)
        self.assertEqual(summary["post_count"], 1)
        self.assertEqual(summary["median_useful_per_1000"], 2)
        self.assertFalse(summary["enough_history"])
        self.assertEqual(self.api.call("U2", "content_sweep", query)["post_count"], 0)
        self.assertNotIn("https://", str(summary))
        self.assertNotIn("123", self.context())
        learn.forget(self.bot, "U1")
        self.assertEqual(self.api.call("U1", "content_sweep", query)["post_count"], 0)

    def test_http_token_user_to_private_review_roundtrip(self):
        import threading
        from urllib.request import Request, urlopen

        server = mcp.serve(self.api, 0)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)

        def call(user, tool, args):
            body = {"id": 1, "jsonrpc": "2.0", "method": "tools/call", "params": {"name": tool, "arguments": args}}
            req = Request(
                f"http://127.0.0.1:{server.server_port}/mcp",
                data=json.dumps(body).encode(),
                headers={"Authorization": "Bearer " + self.api.new_token(user)},
            )
            with urlopen(req, timeout=5) as response:
                reply = json.loads(response.read())["result"]
            self.assertFalse(reply["isError"])
            return json.loads(reply["content"][0]["text"])

        call("U1", "propose_voice", {"work": "timers", "example": "I start with timing."})
        self.press("neatcontent_learn_accept")
        self.assertIn("timers", call("U1", "get_voice_context", {"platform": "x"})["voice"])
        self.assertNotIn("timers", call("U2", "get_voice_context", {"platform": "x"})["voice"])

    def test_dm_suggests_differences_even_after_clarifying_turn(self):
        self.bot.runner = writer(["One long post with a hashtag. #release", None, "Try it."])
        self.send("write an X post")
        self.send("Drop hashtags")
        self.send("yes")
        self.press(feedback.APPROVE)
        self.assertIn("2 revisions", str(self.client.calls))
        self.assertIn("Avoid hashtags", str(self.client.calls))

    def test_work_entry_cannot_reactivate_via_pending_rule_after_forget(self):
        from neatcontent import personas

        personas.ensure(self.home, "U1", "One")
        rule_id = self.bot.store.add_rule("U1", "Use hashtags")
        learn.forget(self.bot, "U1")
        self.assertNotEqual(self.bot.store.rule(rule_id)["status"], "pending")

    def test_confirmed_answer_is_available_to_blog_mcp(self):
        self.send("my work: reliability | Short and clear.")
        self.press("neatcontent_learn_accept")
        self.assertIn("Short and clear.", self.context(platform="blog"))

    def test_mcp_cannot_confirm_its_own_proposal(self):
        args = {"work": "Caches", "example": "Clear it before measuring."}
        result = self.api.call("U1", "propose_voice", args)
        self.assertEqual(result["status"], "pending")
        with self.assertRaises(mcp.ToolError):
            self.api.call("U1", "confirm_voice", {"id": 1})
        self.assertNotIn("Caches", self.context())

    def test_second_platform_does_not_learn_first_platform_correction(self):
        self.bot.store.save_drafts("U1", "D1", "100.1", 1, "two platforms", {"linkedin": "old"}, "D1:100.1")
        self.send("write for both")
        self.send("Drop hashtags")
        self.bot.store.save_drafts("U1", "D1", "100.1", 3, "revise for linkedin", {"linkedin": "new"}, "D1:100.3")
        self.send("revise for linkedin")
        self.press(feedback.APPROVE)
        self.assertNotIn("linkedin · orig · Avoid hashtags", str(self.client.calls))

    def test_new_edition_after_approval_does_not_inherit_previous_one(self):
        self.send("draft x post")
        self.send("Drop hashtags")
        self.press(feedback.APPROVE)
        self.press("neatcontent_learn_decline")
        self.send("draft an x post about kubernetes")
        self.press(feedback.APPROVE)
        self.assertEqual(
            len([kw for k, kw in self.client.calls if k == "post" and "neatcontent_learn_accept" in str(kw)]), 1
        )

    def test_claude_skills_have_manual_invocation_and_valid_tool_names(self):
        root = Path(__file__).resolve().parents[1] / "clients" / "claude"
        config = json.loads((root / ".mcp.json").read_text())
        self.assertIn("${NEAT_CONTENT_TOKEN}", config["mcpServers"]["neat-content"]["headers"]["Authorization"])
        for name, tool in [
            ("burst", "create_content"),
            ("sweep", "propose_voice"),
            ("learn-voice", "propose_voice"),
            ("post-review", "record_outcome"),
        ]:
            raw = (root / ".claude" / "skills" / name / "SKILL.md").read_text()
            self.assertIn("disable-model-invocation: true", raw)
            self.assertIn(tool, raw)

    def test_local_console_separates_threads_and_private_cards(self):
        from scripts.mcp_console import PilotConsole

        console = PilotConsole({}, self.home / "mcp-console.jsonl")
        first = console.chat_postMessage(channel="U1", text="first piece")["ts"]
        second = console.chat_postMessage(channel="U1", text="other subject")["ts"]
        console.chat_postMessage(channel="U1", thread_ts=first, text="revise")
        console.chat_postMessage(channel="U1", text="private review")
        one = str(console.conversations_replies(channel="U1", ts=first))
        self.assertIn("revise", one)
        self.assertIn("first piece", one)
        self.assertNotIn("other subject", one)
        self.assertNotIn("private review", one)
        self.assertNotIn("revise", str(console.conversations_replies(channel="U1", ts=second)))

    def test_cross_author_request_in_channel_cannot_use_other_authors_draft(self):
        self.send("x post", channel="C1")
        self.send("Drop hashtags", user="U2", channel="C1")
        self.send("shorter just this time", channel="C1")
        self.bot.learn_from_approval("U1", "A", "C1", "100.1", "C1:100.3")
        self.assertNotIn("neatcontent_learn_accept", str(self.client.calls))

    def test_work_prompt_sample_and_confirmed_style_do_not_disappear_for_new_writer(self):
        self.send("my work: timers | Time one job.")
        self.press("neatcontent_learn_accept")
        context = self.context()
        self.assertIn("Time one job.", context)
        self.assertNotIn("rules only", context)

    def test_private_prompt_stops_on_retracted_suggestion(self):
        self.send("write a post")
        self.send("Drop hashtags")
        self.send("Actually keep the hashtags")
        self.press(feedback.APPROVE)
        self.assertNotIn("neatcontent_learn_accept", str(self.client.calls))

    def test_local_launcher_rejects_unknown_actions(self):
        import subprocess

        script = Path(__file__).resolve().parents[1] / "scripts" / "local-pilot"
        result = subprocess.run(["bash", str(script), "deploy"], check=False, text=True, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("client", result.stderr)

    def test_console_never_claims_a_real_slack_message(self):
        self.bot.local_console = True
        result = self.api.call("U1", "propose_voice", {"work": "Retries", "example": "How many?"})
        self.assertIn("local-pilot press Remember", result["next"])
        draft = self.api.create_content("U1", "retry simulation")
        self.assertNotIn("Slack", draft["next"])
        listing = mcp.answer(self.api, "U1", {"id": 1, "method": "tools/list"})
        self.assertNotIn("Slack DM", str(listing["result"]["tools"]))

    def test_new_choice_replaces_incompatible_opening_and_undo_restores_it(self):
        from neatcontent import engine

        for suggestion in ("Lead with the failure", "Open with a question"):
            engine.propose(self.bot, "U1", {"style": suggestion, "kind": "orig", "platform": "x"}, suggestion)
            self.press(engine.ACCEPT)
        self.assertIn("Open with a question", self.context())
        self.assertNotIn("Lead with the failure", self.context())
        self.assertIn("replace", str(self.client.calls).lower())
        self.press(engine.REVERT)
        self.assertIn("Lead with the failure", self.context())
        self.assertNotIn("Open with a question", self.context())

    def test_evidence_counts_independent_threads_once_and_respects_skip(self):
        for idx, thread in enumerate(["100.1", "100.1", "101.1"]):
            self.bot.runner = writer(["headline #release", "headline"])
            for ask in ("write a post", "Drop hashtags"):
                self.i = getattr(self, "i", 0) + 1
                self.bot.on_mention(
                    {"user": "U1", "channel": "D1", "thread_ts": thread, "ts": str(200 + self.i), "text": ask}
                )
                self.bot.work_one()
            self.bot.learn_from_approval("U1", "A", "D1", thread, "D1:" + str(200 + self.i))
            if idx == 0:
                self.press("neatcontent_learn_decline")
        cards = [kw for k, kw in self.client.calls if k == "post" and "neatcontent_learn_accept" in str(kw)]
        self.assertEqual(len(cards), 2)
        self.assertIn("2 separate threads", str(cards[-1]))
        self.assertNotIn("Avoid hashtags", self.context())

    def test_reviewed_personal_context_requires_explicit_owner_and_supports_undo(self):
        self.send("My audience: data engineers", channel="C1")
        self.assertNotIn("data engineers", str(self.client.calls))
        self.send("My audience: data engineers")
        self.assertNotIn("data engineers", self.context())
        self.press("neatcontent_learn_accept")
        self.assertIn("data engineers", self.context())
        self.assertNotIn("data engineers", self.context(user="U2"))
        self.send("My audience: infrastructure engineers")
        self.press("neatcontent_learn_accept")
        self.assertNotIn("data engineers", self.context())
        self.press("neatcontent_learn_revert")
        self.assertIn("data engineers", self.context())
        self.send("My perspective: Compare saved state to what the user asked for.")
        self.press("neatcontent_learn_accept")
        self.assertIn("Compare saved state", self.context())
        self.assertNotIn("Compare saved state", self.context(user="U2"))

    def test_learn_editorial_intent_from_discussion_with_scoped_confirmation(self):
        self.send("Draft an X post about bookings")
        self.send("Remove the product pitch. I want engineers to learn something.")
        self.send("Keep the technical detail about the booking id")
        self.send("Use a question just this once")
        self.press(feedback.APPROVE)
        cards = [str(kw) for k, kw in self.client.calls if k == "post" and "neatcontent_learn_accept" in str(kw)]
        self.assertEqual(len(cards), 2)
        self.assertIn("product promotion", str(cards))
        self.assertIn("verification step", str(cards))
        self.assertNotIn("booking id", str(cards))
        self.assertNotIn("product promotion", self.context())
        self.press("neatcontent_learn_accept")
        self.assertIn("verification step", self.context())
        self.assertNotIn("verification step", self.context(platform="linkedin"))
        self.assertNotIn("verification step", self.context(kind="reply"))

    def test_private_evidence_inference_rejects_temporary_and_negated_feedback(self):
        from neatcontent import engine

        hint = {"style": "detail", "evidence": "technical detail"}
        for text in (
            "Don't keep the technical detail",
            "Just today, keep the technical detail",
            "A teammate asked for technical detail",
            "Could we skip the technical detail for this one?",
        ):
            self.assertEqual(engine.infer(text, hint), "")
        self.assertIn("verification step", engine.infer("Keep the technical detail", hint))

    def test_explicit_context_rejects_private_data(self):
        self.send("My audience: person@example.com")
        self.assertNotIn("person@example.com", str(self.client.calls))
        self.assertFalse(self.bot.runner.seen)

    def test_repeated_edits_propose_a_habit_without_replaying_drafts(self):
        def revise(thread, base, ask):
            self.bot.runner = writer(
                ["Can a sandbox fail?\n\nPrivateWord changed.", "PrivateWord changed in a sandbox."]
            )
            for i, text in enumerate(("write a post", ask)):
                self.bot.on_mention(
                    {"user": "U1", "channel": "D1", "thread_ts": thread, "ts": f"{base}.{i + 1}", "text": text}
                )
                self.bot.work_one()
            for _ in range(2):
                self.bot.learn_from_approval("U1", "A", "D1", thread, f"D1:{base}.2")

        def proposals():
            return [
                str(kw) for k, kw in self.client.calls if k == "post" and "neatcontent_learn_accept" in str(kw)
            ]

        revise("301.1", 301, "Rewrite the hook for this one")
        revise("302.1", 302, "Try a different opener")
        self.assertEqual(proposals(), [])
        revise("303.1", 303, "Rewrite the hook")
        cards = proposals()
        self.assertEqual(len(cards), 1)
        self.assertIn("2 separate", cards[0])
        self.assertNotIn("PrivateWord", cards[0])
        self.assertNotIn("statement", self.context())
        self.press("neatcontent_learn_accept")
        self.assertIn("statement", self.context())
        self.assertNotIn("statement", self.context(user="U2"))
        self.assertNotIn("statement", self.context(kind="reply"))
        learn.forget(self.bot, "U1")
        self.assertFalse(self.bot.store.rows("select * from edit_patterns where user='U1'"))

    def test_can_reach_and_undo_old_reviewed_memories(self):
        for i in range(9):
            self.send(f"My expertise: Field {i}")
            self.press("neatcontent_learn_accept")
        self.client.calls.clear()
        self.send("my voice")
        self.assertIn("my voice 2", str(self.client.calls))
        self.client.calls.clear()
        self.send("my voice 2")
        self.assertIn("Field 0", str(self.client.calls))
        self.press("neatcontent_learn_revert")
        from neatcontent import engine

        self.assertNotIn("Field 0", str(engine.entries(self.bot, "U1")))
