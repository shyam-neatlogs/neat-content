"""Three openings to pick from, a second pair of eyes on the plan, and what films somebody likes."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["NEATCONTENT_SKILL"] = "/nonexistent"

from neatcontent import app, choices, crew, feedback, film, jobs, learn, taste  # noqa: E402
from tests.test_bot import FakeSlack  # noqa: E402
from tests.test_feedback import click  # noqa: E402
from tests.test_film import PLAN  # noqa: E402

HOOKS = {"hooks": [{"name": "Seventeen chairs", "see": "Seventeen people, sixteen chairs.", "words": "It counted twice.", "why": "No sound needed"},
                   {"name": "The number", "see": "A counter runs to 41.", "words": "41 refunds"}, {"name": "The end first", "see": "Everybody cheers at 3 AM."}]}


class Taste(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home, self.slack, self.roles = Path(self.tmp.name), FakeSlack(), []

    def bot(self, script=None, hooks=HOOKS):
        def runner(cmd, cwd, **kw):
            cwd, prompt = Path(cwd), cmd[cmd.index("-p") + 1]
            role = cwd.name if cwd.name in ("scout", "hooks", "script") else "writer"
            self.roles.append((role, prompt))
            say = {"scout": {"facts": [], "web": [{"fact": "Reels are short", "link": "https://example.com/a"}]}, "hooks": hooks, "script": script or {"shots": []}}.get(role)
            if role == "writer":
                (cwd / "out" / prompt.split("./out/")[1].split("/")[0] / "film.json").write_text(json.dumps({**PLAN, "needs": []}))
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": json.dumps(say) if say else "A film.", "session_id": "s"}), stderr="")
        return app.Bot(self.slack, self.home, runner)

    def ask(self, bot, text, ts="5.1"):
        bot.queue.put(jobs.Job(channel="C1", thread="5.1", user="U1", text=text, ts=ts))
        return bot.work_one()

    def test_a_new_film_starts_with_three_openings_and_the_pick_becomes_the_plan(self):
        bot = self.bot()
        self.ask(bot, "make a film about our office party with a cake")
        self.assertEqual([r for r, _ in self.roles], ["scout", "hooks"])  # nothing is planned before they pick
        self.assertIn("Seventeen people, sixteen chairs.", json.dumps([kw for _, kw in self.slack.calls]))
        press = click(self.slack, f"{choices.ACTION}_row_1", thread="5.1")
        press["actions"][0]["block_id"] = f"{choices.ACTION}|U1"
        bot.on_choice(press)
        self.assertFalse(bot.queue.empty())
        bot.work_one()
        self.assertEqual([r for r, _ in self.roles], ["scout", "hooks", "writer", "script"])
        told = self.roles[2][1]
        self.assertIn("A counter runs to 41.", told)
        self.assertIn("https://example.com/a", told)  # what the Scout found is not lost by the question

    def test_a_script_or_an_opening_of_their_own_is_never_asked_about(self):
        for text in ("make a film from this script: Kabir: hi", "make a film about cake, surprise me", "make a video about cake, it opens with a phone"):
            self.roles.clear()
            with tempfile.TemporaryDirectory() as home:
                self.home = Path(home)
                self.ask(self.bot(), text)
            self.assertNotIn("hooks", [r for r, _ in self.roles], text)

    def test_no_openings_means_it_just_goes_on(self):
        self.ask(self.bot(hooks={"hooks": []}), "make a film about our office party with a cake")
        self.assertIn("writer", [r for r, _ in self.roles])

    def test_the_script_reader_repairs_words_and_nothing_else(self):
        wish = {"shots": [{"n": 2, "set": {"line": "I changed one line", "kind": "card", "seconds": 9}}, {"n": 1, "set": {"line": "A new line nobody planned"}}, {"n": 77, "set": {"tell": "x"}}]}
        self.ask(self.bot(script=wish, hooks={"hooks": []}), "make a film about our office party with a cake")
        plan = json.loads(next(self.home.glob("**/plan-1.json")).read_text())
        self.assertEqual((plan["shots"][1]["line"], plan["shots"][1]["kind"]), ("I changed one line", "talk"))
        self.assertEqual(plan["shots"][0]["line"], "")

    def test_a_liked_film_is_their_taste_until_they_forget_it(self):
        bot = self.bot()
        folder = film.folder_of(self.home, jobs.Job(channel="C1", thread="5.1", user="U1", text=""))
        folder.mkdir(parents=True)
        (folder / "plan-3.json").write_text(json.dumps({"title": "Chairs", "ratio": "9:16", "seconds": 30, "shots": [{}] * 12, "edit": {"style": "funny"}, "style": "clay", "music": "Bossa nova"}))
        value = feedback.draft_value("U1", "film:3")
        self.slack.chat_postMessage(channel="C1", thread_ts="5.1", text="Here", blocks=feedback.draft_buttons(value))
        press = click(self.slack, feedback.LIKE, thread="5.1")
        bot.on_feedback(press)
        bot.on_feedback(press)
        self.assertEqual([f["title"] for f in taste.films(self.home, "U1")], ["Chairs"])
        bot.store.set_rule(bot.store.add_rule("U1", "Captions in my films are never yellow"), "active")
        bot.store.set_rule(bot.store.add_rule("U1", "I never write in capitals"), "active")
        said = taste.of(bot, "U1")
        self.assertIn("every 2.5 s, cut `funny`", said)
        self.assertIn("never yellow", said)
        self.assertNotIn("capitals", said)
        self.assertEqual(taste.of(bot, "U2"), "")
        learn.forget(bot, "U1")
        self.assertEqual(taste.of(bot, "U1"), "")


if __name__ == "__main__":
    unittest.main()
