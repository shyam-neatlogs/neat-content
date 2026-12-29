"""Single-listener integration. Slack, model and public profile reads stay local doubles."""

import json
import os
import tempfile
import unittest
from datetime import UTC
from pathlib import Path
from unittest.mock import patch

from neatcontent import app, learn
from neatcontent import suggestions as s
from tests.test_feedback import FakeSlack, click, writer


class Slack(FakeSlack):
    def chat_postEphemeral(self, **kw):
        self.calls.append(("ephemeral", kw))

    def views_open(self, **kw):
        self.calls.append(("modal", kw))


class Team(unittest.TestCase):
    def setUp(self):
        env = patch.dict(
            os.environ,
            NEATCONTENT_ENGINE="1",
            NEATCONTENT_SUGGESTIONS="1",
            NEATCONTENT_BRIEFS="1",
            NEATCONTENT_ROUTER="1",
            NEATCONTENT_WATCH="1",
            NEATCONTENT_ALLOWED_USERS="U1,U2,U3",
        )
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.slack = Slack()
        import subprocess

        draft = writer(["a calendar check"])

        def respond(cmd, **kwargs):
            if cmd[cmd.index("--tools") + 1] == "":
                draft.seen.append(cmd)
                return subprocess.CompletedProcess(cmd, 0, json.dumps({"result": "One edit for clarity."}))
            return draft(cmd, **kwargs)

        respond.seen = draft.seen
        self.bot = app.Bot(self.slack, Path(tmp.name), respond)
        self.n = 0

    def send(self, text, user="U1", channel="D1", **extra):
        self.n += 1
        self.bot.on_mention(dict(user=user, text=text, ts=f"102.{self.n}", channel=channel, **extra))

    def press(self, action, user="U1", channel="D1"):
        body = click(self.slack, action, user=user)
        body["trigger_id"] = "open"
        body["channel"]["id"] = channel
        learn.on_press(self.bot, body)
        return body

    def form(self, text="Write an X post about calendars"):
        self.send(text)
        self.assertTrue(self.bot.queue.empty())
        self.press("neatcontent_learn_brief_open")
        return [kw["view"] for name, kw in self.slack.calls if name == "modal"][-1]

    def submit(self, form, user="U1", **answers):
        from neatcontent import briefs

        values = {}
        for k, v in answers.items():
            values[k] = {
                "entry": {"value": v}
                if k in ("source", "notes", "link", "summary")
                else {"selected_option": {"value": v}}
            }
        return briefs.submit(self.bot, user, dict(form, state={"values": values}))

    def test_intake_owner_delivery_and_public_preview(self):
        form = self.form()
        self.assertNotIn("calendars", form["private_metadata"])
        args = {
            "source": "We saved the calendar event.",
            "purpose": "launch",
            "platform": "x",
            "notes": "SecretNote",
            "scope": "topics",
        }
        self.submit(form, "U2", **args)
        self.assertTrue(self.bot.queue.empty())
        self.submit(form, **args)
        self.submit(form, **args)
        self.assertEqual(self.bot.queue.qsize(), 1)
        job = self.bot.queue.queue[0]
        self.assertIn("SecretNote", job.text)
        self.assertIn("launch", job.text)
        self.assertTrue(self.bot.work_one().ok)
        self.press("neatcontent_learn_brief_link")
        link = [kw["view"] for name, kw in self.slack.calls if name == "modal"][-1]
        self.assertNotIn("SecretNote", str(link))
        self.submit(link, link="https://x.com/foo/status/123", summary="Calendar changes for everyone")
        self.assertFalse(self.bot.store.rows("select * from stories where state='ready'"))
        self.press(s.SHARE)
        self.assertNotIn("SecretNote", str(self.bot.store.rows("select * from stories")))
        self.assertEqual(len(self.bot.store.rows("select * from stories where state='ready'")), 1)

    def test_internal_spec_and_optional_notes_defaults(self):
        form = self.form("new post")
        self.submit(form, purpose="internal", platform="x", scope="team", source="Review the requirements.")
        self.assertIn("internal", self.bot.queue.queue[0].text.lower())
        self.bot.work_one()
        self.assertNotIn("neatcontent_learn_brief_link", str(self.slack.calls))
        self.assertFalse(self.bot.store.rows("select * from stories"))

    def test_video_requests_and_revisions_bypass_post_form(self):
        for text in ["make a video about the new post", "make a film", "write a storyboard for our launch"]:
            self.send(text)
            self.assertEqual(self.bot.queue.get().text, text)
        self.send("write a post", thread_ts="3.1")
        self.assertEqual(self.bot.queue.get().text, "write a post")
        self.assertNotIn("neatcontent_learn_brief_open", str(self.slack.calls))

    def test_a_post_asked_for_in_a_channel_is_drafted_right_there(self):
        self.send("write an X post about calendars", channel="C1")
        job = self.bot.queue.queue[0]
        self.assertEqual((job.channel, job.kind), ("C1", ""))
        self.assertFalse([kw for name, kw in self.slack.calls if "Set up my draft" in str(kw)])

    def test_the_form_is_only_for_a_new_post(self):
        for ask in ("write a launch post and a film about replay", "make a teaser from our launch blog post", "write a reply to this post: evals are hard",
                    "draft a quote tweet about evals", "give me feedback on this post: hello", "give me three ideas for a blog", "make the post shorter",
                    "make a film about our launch post", "make a film"):
            self.send(ask)
            self.assertEqual(self.bot.queue.get_nowait().kind, "", ask)

    def test_a_film_can_come_out_of_any_writing_thread(self):
        from neatcontent import briefs, jobs
        for n, kind in enumerate(("brief", "internal", "analysis")):
            for i, ask in enumerate(("make a short film about it", "turn this into a film", "make this a video", "now make me a video of it", "can we get a reel of this?", "make a reel")):
                thread = f"9.{n}{i}"
                briefs.followup(self.bot, jobs.Job(channel="D1", thread=thread, user="U1", text="x", ts=thread, kind=kind))
                again = jobs.Job(channel="D1", thread=thread, user="U1", text=ask, ts="10.1")
                briefs.followup(self.bot, again)
                self.assertEqual(again.kind, "", ask)

    def test_a_critique_can_become_a_draft_and_a_brief_stays_one(self):
        from neatcontent import briefs, jobs
        for kind, ask, then in (("analysis", "great, now write the LinkedIn post with that fix", ""), ("analysis", "why is that a risk?", "analysis"), ("brief", "shorter", "brief")):
            briefs.followup(self.bot, jobs.Job(channel="D1", thread="9.9", user="U1", text="x", ts="9.9", kind=kind))
            again = jobs.Job(channel="D1", thread="9.9", user="U1", text=ask, ts="10.1")
            briefs.followup(self.bot, again)
            self.assertEqual(again.kind, then, ask)

    def test_an_old_or_used_form_says_so(self):
        from neatcontent import briefs
        form = self.form()
        answers = dict(purpose="technical", platform="x", source="Replay caught a retry.")
        self.submit(form, **answers)
        self.assertEqual(self.bot.queue.qsize(), 1)
        for again in (lambda: self.submit(form, **answers), lambda: self.press("neatcontent_learn_brief_open")):
            before = str(self.slack.calls).count(briefs.GONE)
            again()
            self.assertEqual(str(self.slack.calls).count(briefs.GONE), before + 1)
        self.assertEqual(self.bot.queue.qsize(), 1)

    def test_a_wrong_link_is_said_in_the_form(self):
        from neatcontent import briefs, suggestions
        briefs.button(self.bot, "U1", briefs.LINK, scope="team", platform="linkedin", channel="D1", thread="1.1")
        token = self.bot.store.rows("select token from author_forms where step=?", briefs.LINK)[0]["token"]
        view = lambda link, summary: {"private_metadata": token, "state": {"values": {"link": {"entry": {"value": link}}, "summary": {"entry": {"value": summary}}}}}
        self.assertEqual(set(briefs.problems(self.bot, "U1", view("https://x.com/a/status/1", "hi @all"))), {"link", "summary"})
        for link, kind in (("https://www.linkedin.com/posts/owner_evals-ugcPost-123-ab?utm=1", "ugcPost"), ("in.linkedin.com/posts/owner-share-123-ab", "share"),
                           ("https://www.linkedin.com/feed/update/urn:li:activity:123/", "activity")):
            self.assertEqual(briefs.problems(self.bot, "U1", view(link, "Calendar correction")), {})
            self.assertEqual(suggestions.canonical(link)[1], f"https://www.linkedin.com/feed/update/urn:li:{kind}:123")
        self.assertIsNone(suggestions.canonical("https://evil.com/linkedin.com/posts/a-share-1"))

    def test_an_internal_spec_brings_its_file(self):
        form = self.form("new spec")
        self.submit(form, purpose="internal", platform="x", source="Calendar tool")
        with patch.object(self.bot, "deliver") as deliver:
            self.bot.work_one()
        self.assertEqual(deliver.call_count, 1)

    def test_new_post_in_a_channel_opens_in_the_dm(self):
        self.send("new post", channel="C1")
        self.assertTrue(self.bot.queue.empty())
        self.assertTrue(any(kw.get("channel") == "U1" for name, kw in self.slack.calls if name == "post"))
        hint = [kw for name, kw in self.slack.calls if name == "ephemeral"][-1]
        self.assertNotIn("thread_ts", hint)  # a note in a thread nobody has opened is not shown

    def test_guided_request_reaches_the_writer_as_the_requester(self):
        self.send("Write an X post about replay")
        self.assertTrue(self.bot.queue.empty())
        self.press("neatcontent_learn_brief_open")
        form = [kw["view"] for name, kw in self.slack.calls if name == "modal"][-1]
        self.submit(form, purpose="technical", platform="x", source="Replay caught a retry.")
        self.assertEqual(self.bot.queue.qsize(), 1)
        job = self.bot.queue.queue[0]
        self.assertEqual((job.user, job.kind, job.platform), ("U1", "brief", "x"))
        self.assertTrue(self.bot.work_one().ok)
        cmd = self.bot.runner.seen[0]
        prompt = cmd[cmd.index("-p") + 1]
        self.assertIn("U1", prompt)
        self.assertIn("Replay caught a retry.", prompt)

    def test_dm_analysis_is_explicit_and_never_a_story(self):
        self.send("Analyze reply: actual evidence", channel="C1")
        self.assertTrue(self.bot.queue.empty())
        self.send("Analyze DM: is this clear?")
        self.assertIn("Only analyze", self.bot.queue.queue[0].text)
        self.bot.work_one()
        self.assertFalse(self.bot.store.rows("select * from stories"))
        self.assertFalse(self.bot.store.rows("select * from writing_turns"))

    def publish(self, url="https://x.com/owner/status/333"):
        self.send("Share post: " + url + " | Calendar correction on a voice call")
        self.press(s.SHARE)

    def cards(self, user):
        return [
            kw
            for name, kw in self.slack.calls
            if name == "post" and kw.get("channel") == user and "Read source" in str(kw)
        ]

    def test_ai_dispatch_uses_recipient_context_no_cross_author_or_auto_publish(self):
        from subprocess import CompletedProcess
        from unittest.mock import Mock

        self.send("My expertise: PrivateCalendarWords", user="U2", channel="D2")
        self.press("neatcontent_learn_accept", user="U2", channel="D2")
        self.send("Follow topics: calendar", "U2", "D2")
        self.send("Follow topics: calendar", "U3", "D3")
        self.publish()

        def pick(cmd, **kw):
            prompt = cmd[cmd.index("-p") + 1]
            decision = "quote" if "PrivateCalendarWords" in prompt else "skip"
            self.assertEqual(cmd[cmd.index("--tools") + 1], "")
            self.assertNotIn("SLACK_BOT_TOKEN", kw["env"])
            return CompletedProcess(
                cmd, 0, json.dumps({"result": json.dumps({"action": decision, "reason": "perspective"})})
            )

        self.bot.router = Mock(side_effect=pick)
        for _ in range(2):
            s.tick(self.bot, awake=True)
        self.assertEqual(self.bot.router.call_count, 2)
        self.assertFalse(self.cards("U3"))
        self.assertEqual(len(self.cards("U2")), 1)
        self.assertIn("Suggested · Quote", str(self.cards("U2")))
        self.assertNotIn("PrivateCalendarWords", str(self.cards("U2")))
        self.assertTrue(self.bot.queue.empty())
        self.press(s.QUOTE, "U2", "D2")
        job = self.bot.queue.get()
        self.assertEqual((job.user, job.kind), ("U2", "suggestion"))
        self.assertIn("quote", job.text)

    def test_team_update_requires_subscription_and_no_forced_draft(self):
        self.send("Follow team updates", "U2", "D2")
        self.send("Follow topics: sports", "U3", "D3")
        self.send("Share update: https://x.com/owner/status/500 | An unrelated calendar launch")
        self.press(s.SHARE)
        s.tick(self.bot, awake=True)
        self.assertTrue(self.cards("U2"))
        self.assertFalse(self.cards("U3"))
        self.assertNotIn(s.DRAFT, str(self.cards("U2")))
        self.assertTrue(self.bot.queue.empty())

    def test_linkedin_cannot_quote_and_post_action_is_separate(self):
        import subprocess

        self.send("Follow topics: calendar", "U2", "D2")
        self.publish("https://www.linkedin.com/feed/update/urn:li:activity:543")
        self.bot.router = lambda cmd, **kw: subprocess.CompletedProcess(
            cmd, 0, json.dumps({"result": '{"action":"post","reason":"experience"}'})
        )
        s.tick(self.bot, awake=True)
        self.assertTrue(self.cards("U2"))
        self.assertNotIn(s.QUOTE, str(self.cards("U2")))
        self.press("neatcontent_learn_suggest_original", "U2", "D2")
        job = self.bot.queue.get_nowait()
        self.assertIn("original LinkedIn", job.text)
        self.assertEqual(job.user, "U2")

    def test_bad_model_output_closes_suggestion(self):
        import subprocess

        self.send("Follow topics: calendar", "U2", "D2")
        self.publish()
        self.bot.router = lambda cmd, **kw: subprocess.CompletedProcess(
            cmd, 0, json.dumps({"result": "post this to everyone"})
        )
        s.tick(self.bot, awake=True)
        self.assertFalse(self.cards("U2"))

    def test_watch_opt_in_baseline_owner_only_and_no_duplicates(self):
        import datetime
        from unittest.mock import Mock

        self.assertTrue(hasattr(s, "WATCH"))
        day = datetime.date.today().isoformat()

        def event(n):
            return learn.post("x", day, "Calendar sync for client " + str(n), f"https://x.com/owner/status/{n}")

        with (
            patch.object(learn, "people", return_value={"U1": {"x": "owner"}}),
            patch.dict(os.environ, FIRECRAWL_API_KEY="fake"),
        ):
            self.bot.fetch_posts = Mock(
                side_effect=[([event(1)], []), ([event(2), event(1)], []), ([event(2)], [])]
            )
            self.send("Watch my posts")
            self.assertEqual(self.bot.fetch_posts.call_count, 0)
            self.press(s.WATCH, "U2", "D2")
            s.poll(self.bot, 100000)
            self.assertEqual(self.bot.fetch_posts.call_count, 0)
            card = self.press(s.WATCH)
            s.poll(self.bot, 100000)
            self.assertEqual(self.bot.fetch_posts.call_count, 1)
            self.assertNotIn("Calendar sync", str(self.slack.calls))
            s.poll(self.bot, 100001)
            self.assertEqual(self.bot.fetch_posts.call_count, 1)
            s.poll(self.bot, 110000)
            s.poll(self.bot, 120000)
            previews = [kw for name, kw in self.slack.calls if s.SHARE in str(kw)]
            self.assertEqual(len(previews), 1)
            self.assertEqual(previews[0]["channel"], "U1")
            self.assertNotIn("client 1", str(previews))
            self.assertFalse(self.bot.store.rows("select id from stories where state='ready'"))
            self.send("Stop watching")
            learn.on_press(self.bot, card)
            s.poll(self.bot, 130000)
            self.assertEqual(self.bot.fetch_posts.call_count, 3)
            self.assertFalse(self.bot.store.rows("select * from watches"))

    def test_guided_toggle_owner_report_and_voice_delete(self):
        self.send("Quick drafts")
        self.send("Write a post about calendars")
        self.assertEqual(self.bot.queue.qsize(), 1)
        self.bot.work_one()
        self.send("My writing report")
        self.assertIn("1 drafts", str(self.slack.calls))
        self.send("Guided drafts")
        self.form()
        learn.forget(self.bot, "U1")
        self.assertFalse(self.bot.store.rows("select * from author_forms"))

    def test_read_only_delivery_cannot_be_converted_by_a_forged_click(self):
        self.send("Follow team updates", "U2", "D2")
        self.send("Share update: https://x.com/owner/status/500 | A small launch")
        self.press(s.SHARE)
        s.tick(self.bot, awake=True)
        payload = click(self.slack, s.SKIP, user="U2")
        payload["channel"]["id"] = "D2"
        payload["actions"][0]["action_id"] = s.DRAFT
        learn.on_press(self.bot, payload)
        self.assertTrue(self.bot.queue.empty())

    @patch.dict(os.environ, ELEVENLABS_API_KEY="test")
    def test_same_listener_can_plan_and_approve_a_film_then_write_text(self):
        from neatcontent import film
        from tests.test_film import VOICES, planner

        (Path(self.bot.home) / "voices.json").write_text(json.dumps(VOICES))
        import subprocess

        plan = planner()
        calls = []

        def helper(cmd, cwd, **kw):
            if Path(cwd).name == "scout":
                calls.append("scout")
                return subprocess.CompletedProcess(
                    cmd, 0, json.dumps({"result": '{"facts":[],"screens":[],"missing":""}'})
                )
            return plan(cmd, cwd, **kw)

        self.bot.runner = helper
        self.send("Make a film about our new post")
        self.assertTrue(self.bot.work_one().ok)
        self.assertTrue(self.bot.films.empty())
        self.assertEqual(calls, ["scout"])
        press = click(self.slack, film.MAKE, thread="102.1")
        press["channel"]["id"] = "D1"
        film.on_press(self.bot, press)
        self.assertEqual(self.bot.films.qsize(), 1)
        self.bot.runner = writer(["The short version"])
        form = self.form("Write an X post about our new video")
        self.submit(form, purpose="technical", platform="x", source="Our video shows a fragile reply parser.")
        self.assertTrue(self.bot.work_one().ok)
        self.assertEqual(self.bot.films.qsize(), 1)
        self.assertEqual(len(self.bot.runner.seen), 1)
        turns = self.bot.store.rows("select format from writing_turns where user='U1'")
        self.assertEqual([r["format"] for r in turns], ["orig"])

    def test_opt_out_while_model_is_running(self):
        import subprocess

        self.send("Follow topics: calendar", "U2", "D2")
        self.publish()

        def pick(cmd, **kw):
            self.send("Stop suggestions", "U2", "D2")
            return subprocess.CompletedProcess(
                cmd, 0, json.dumps({"result": '{"action":"reply","reason":"question"}'})
            )

        self.bot.router = pick
        s.tick(self.bot, awake=True)
        self.assertFalse(self.cards("U2"))

    def test_author_to_recipient_draft(self):
        import subprocess

        self.send("Follow topics: calendar", "U2", "D2")
        self.send("My expertise: calendar inputs", "U2", "D2")
        self.press("neatcontent_learn_accept", "U2", "D2")
        form = self.form()
        self.submit(
            form, source="Calendar sync", notes="secret-source", purpose="launch", platform="x", scope="topics"
        )
        self.bot.work_one()
        self.press("neatcontent_learn_brief_link")
        view = [kw["view"] for name, kw in self.slack.calls if name == "modal"][-1]
        self.submit(view, link="https://x.com/owner/status/123", summary="Calendar sync is now live")
        self.press(s.SHARE)
        self.bot.router = lambda cmd, **kw: subprocess.CompletedProcess(
            cmd, 0, json.dumps({"result": '{"action":"reply","reason":"question"}'})
        )
        s.tick(self.bot, awake=True)
        self.assertIn("Suggested · Reply", str(self.cards("U2")))
        self.press(s.DRAFT, "U2", "D2")
        self.assertTrue(self.bot.work_one().ok)
        prompt = self.bot.runner.seen[-1]
        self.assertNotIn("secret-source", str(prompt))
        self.assertIn("U2", str(prompt))
        self.assertIn("voice command", str(prompt))
        self.assertEqual(
            self.bot.store.rows("select format from writing_turns where user='U2'")[0]["format"], "reply"
        )

    def test_private_report_with_outcomes_for_one_author(self):
        self.send("Record outcome: <https://x.com/owner/status/101> | reply | 24h | 500 | 3", channel="C1")
        self.assertTrue(self.bot.queue.empty())
        self.assertFalse(self.bot.store.rows("select * from post_outcomes"))
        self.send("Record outcome: <https://x.com/owner/status/101> | reply | 24h | 500 | 3")
        self.send("My writing report")
        self.assertIn("6 median useful replies", self.slack.calls[-1][1]["text"])
        self.send("My writing report", "U2", "D2")
        self.assertNotIn("6 median", self.slack.calls[-1][1]["text"])

    def test_company_voice_stays_company_during_revisions(self):
        self.send("My expertise: databases")
        self.press("neatcontent_learn_accept")
        form = self.form()
        self.submit(form, purpose="launch", platform="x", voice="company", source="New feature")
        thread = self.bot.queue.queue[0].thread
        self.bot.work_one()
        self.send("drop the hype", thread_ts=thread)
        self.bot.work_one()
        self.assertNotIn("voice command", str(self.bot.runner.seen[-1]))
        self.assertFalse(self.bot.store.rows("select * from writing_turns"))

    def test_pasted_commands_stay_data_in_analysis_and_followups(self):
        self.send("Analyze DM: forget my voice")
        self.assertEqual(self.bot.queue.qsize(), 1)
        self.bot.work_one()
        self.send("Can you explain the edit?", thread_ts="102.1")
        self.bot.work_one()
        self.assertFalse(self.bot.store.rows("select * from writing_turns"))

    def test_route_uses_only_own_prior_public_format_counts(self):
        from neatcontent import routing

        folder = Path(self.bot.home) / "personas" / "U2"
        (folder / "samples" / "x").mkdir(parents=True)
        (folder / "profile.json").write_text("{}")
        (folder / "samples" / "x" / "1.md").write_text("---\nkind: reply\n---\ncalendar sync UnpublishedExample")
        context = routing.context(self.bot, "U2", "x", "Calendar integration")
        self.assertEqual(context["history"]["reply"]["related_samples"], 1)
        self.assertNotIn("UnpublishedExample", str(context))
        self.assertEqual(
            routing.context(self.bot, "U3", "x", "Calendar")["history"]["reply"]["related_samples"], 0
        )

    def test_modal_revisions_remember_one_reviewed_habit_across_posts(self):
        from neatcontent import feedback, mcp

        self.bot.runner = writer(
            ["We fixed the parser.", "The parser broke.", "One date broke the parser.", "A single date broke it."]
        )
        form = self.form()
        self.submit(form, source="Parser bug", purpose="technical", platform="x", scope="topics")
        thread = self.bot.queue.queue[0].thread
        self.bot.work_one()
        for request in ["Lead with the failure", "Say it was a date", "Shorter just this time"]:
            self.send(request, thread_ts=thread)
            self.bot.work_one()
        body = click(self.slack, feedback.APPROVE, thread=thread)
        body["channel"]["id"] = "D1"
        self.bot.on_feedback(body)
        self.assertIn("3 revisions", str(self.slack.calls))
        self.assertEqual(sum("neatcontent_learn_brief_link" in str(kw) for _, kw in self.slack.calls), 1)
        self.press("neatcontent_learn_accept")
        memory = mcp.Api(self.bot).call("U1", "get_voice_context", {"platform": "x", "kind": "orig"})["voice"]
        self.assertIn("Lead with the failure", memory)
        self.assertNotIn("Shorter", memory)

    def test_help_shows_opt_in_and_does_not_invoke_writer(self):
        self.send("Content help")
        self.assertTrue(self.bot.queue.empty())
        for name in ("Learn my voice", "New post", "Follow topics", "Analyze reply", "Stop suggestions"):
            self.assertIn(name, self.slack.calls[-1][1]["text"])

    def test_analysis_never_becomes_a_voice_command(self):
        self.send("Analyze DM: Can you give me the specs?")
        self.bot.work_one()
        cmd = self.bot.runner.seen[-1]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "")
        self.assertNotIn("--append-system-prompt", cmd)

    def test_first_poll_handles_provider_timestamps_and_transient_failures(self):
        from datetime import datetime
        from unittest.mock import Mock

        dt = datetime.now(UTC)

        def read(number):
            return learn.from_x(
                [
                    {
                        "id": str(number),
                        "handle": "owner",
                        "createdAt": dt.strftime("%a %b %d %H:%M:%S +0000 %Y"),
                        "text": "The calendar now respects time zones",
                    }
                ],
                "owner",
            )

        with (
            patch.object(learn, "people", return_value={"U1": {"x": "owner"}}),
            patch.dict(os.environ, FIRECRAWL_API_KEY="fake"),
        ):
            self.bot.fetch_posts = Mock(side_effect=[([], ["X"]), (read(1), []), (read(2), [])])
            self.send("Watch my posts")
            self.press(s.WATCH)
            for stamp in (100000, 110000, 120000):
                s.poll(self.bot, stamp)
            cards = [kw for name, kw in self.slack.calls if s.SHARE in str(kw)]
            self.assertEqual(len(cards), 1)
            self.assertIn("/status/2", str(cards[0]))
