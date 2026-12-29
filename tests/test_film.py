"""Films: a plan is read strictly, shown so a person can picture it, and nothing is made before their press."""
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

from neatcontent import app, feedback, film, filmkit, jobs  # noqa: E402
from tests.test_bot import EVENT, FakeSlack  # noqa: E402
from tests.test_feedback import buttons, click  # noqa: E402

PLAN = {"title": "Be Nicer", "idea": "One line breaks everything.", "ratio": "16:9", "world": "An office at sunset", "music": "Bossa nova",
        "cast": [{"name": "Kabir", "looks": "round glasses", "voice": "shyam"}, {"name": "Tara", "looks": "black bob", "voice": "ajay"}],
        "shots": [{"seconds": 2.5, "kind": "action", "see": "Kabir presses a key.", "sound": "a click", "text": "Friday, 6 PM", "camera": "Top-down"},
                  {"seconds": 1, "kind": "talk", "who": "Kabir", "line": "I only changed one single little line and now look at it", "see": "Kabir stares.", "how": "small"},
                  {"seconds": 3, "kind": "screen", "file": "../../secret.png", "see": "The screen glows."}],
        "needs": ["The real number"]}
VOICES = {"shyam": {"voice_id": "v1", "agreement": "yes"}, "ajay": {"voice_id": "v2"}}


def planner(plan=PLAN):
    seen = []

    def runner(cmd, cwd, **kw):
        seen.append(cmd)
        run = cmd[cmd.index("-p") + 1].split("./out/")[1].split("/")[0]
        (Path(cwd) / "out" / run / "film.json").write_text(json.dumps(plan))
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "A film about one line.", "session_id": "s"}), stderr="")
    runner.seen = seen
    return runner


class FilmTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"
        env = mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "test"})
        env.start()
        self.addCleanup(env.stop)
        (self.home / "voices.json").write_text(json.dumps(VOICES))
        self.slack, self.whispers = FakeSlack(), []
        self.slack.chat_postEphemeral = lambda **kw: self.whispers.append(kw["text"])
        self.bot = app.Bot(self.slack, self.home, planner())

    def ask(self, text="<@UBOT> make a film about experiments", ts="100.1"):
        self.bot.on_mention({**EVENT, "text": text, "ts": ts, "thread_ts": "100.1"})
        return self.bot.work_one()

    def plan(self, **more):
        path = self.home / "film.json"
        path.write_text(json.dumps({**PLAN, **more}))
        return film.read(path, film.voices(self.home), self.home)

    def test_times_add_up_and_a_long_line_gets_the_time_it_needs(self):
        shots = self.plan()["shots"]
        self.assertEqual([(s["from"], s["to"]) for s in shots][0], (0, 2.5))
        for a, b in zip(shots, shots[1:]):
            self.assertEqual(a["to"], b["from"])
        self.assertGreaterEqual(shots[1]["seconds"], 5)  # 12 words do not fit in one second
        said = self.plan(shots=[{**PLAN["shots"][1], "line": "Our agent's rude. One line, I'm gone."}] * 2)
        self.assertEqual(said["shots"][0]["seconds"], 4)  # measured: 3.4 to 3.8 seconds; the plan must not promise less

    def test_only_agreed_voices_and_only_files_from_the_thread(self):
        plan = self.plan()
        self.assertEqual([c["voice"] for c in plan["cast"]], ["shyam", ""])
        self.assertEqual((plan["shots"][2]["kind"], plan["shots"][2]["file"]), ("action", ""))

    def test_a_broken_plan_is_no_plan(self):
        for bad in ({"shots": "no"}, {"shots": []}, {"shots": [1, {"see": ""}]}):
            self.assertIsNone(self.plan(**bad))
        self.assertLessEqual(self.plan(shots=[PLAN["shots"][0]] * 200)["seconds"], film.MAX_SECONDS + 3)
        self.assertTrue(self.plan(shots=[{**PLAN["shots"][0], "seconds": float("nan")}] * 3))

    def test_the_card_shows_when_what_we_see_and_what_we_hear(self):
        self.assertTrue(self.ask().ok)
        card = [kw for kind, kw in self.slack.calls if kind == "post"][-1]
        text = "\n".join(b["text"]["text"] for b in card["blocks"] if b.get("text"))
        for part in ("*0\u20132.5 s*", "Kabir presses a key", "I only changed one", "Friday, 6 PM", "a click", "Shyam's voice", "The real number"):
            self.assertIn(part, text)
        self.assertEqual(buttons(self.slack), ["Make the film", "Change something"])
        self.assertLessEqual(len(card["blocks"]), 50)
        cmd = self.bot.runner.seen[0]
        self.assertEqual(cmd[cmd.index("--model") + 1], jobs.FILM_MODEL)

    def test_the_longest_plan_still_fits_in_one_slack_message(self):
        plan = self.plan(shots=[{**PLAN["shots"][0], "seconds": 1.2, "see": "x" * 600}] * 40)
        _, blocks = film.plan_card(plan, "U1|film:1")
        self.assertLessEqual(len(blocks), 50)
        self.assertEqual(blocks[-1]["type"], "actions")
        self.assertTrue(all(len(b["text"]["text"]) <= 3000 for b in blocks if b.get("text")))

    def test_big_words_get_room_above_the_heads(self):
        plan = self.plan()
        self.assertIn("top quarter", filmkit.shot_prompt(plan, plan["shots"][0]))
        self.assertNotIn("top quarter", filmkit.shot_prompt(plan, plan["shots"][1]))

    def test_nothing_is_made_until_the_owner_presses_once(self):
        self.ask()
        self.assertEqual([j.kind for j in list(self.bot.films.queue)], ["draw"])
        press = click(self.slack, film.MAKE)
        film.on_press(self.bot, {**press, "user": {"id": "U2"}})
        self.assertEqual(self.bot.films.qsize(), 1)
        film.on_press(self.bot, press)
        film.on_press(self.bot, press)
        self.assertEqual([j.kind for j in list(self.bot.films.queue)], ["draw", "film"])
        self.assertIn("Already on it.", self.whispers)

    def updates(self):
        return [kw for kind, kw in self.slack.calls if kind == "update"]

    def test_only_the_newest_question_keeps_its_buttons(self):
        self.ask()
        job = self.bot.films.get()
        folder = film.folder_of(self.home, job)
        before = len(self.updates())
        film.post(self.bot, job.channel, job.thread, folder, film.newest(folder), "Make it?", [film.buttons("U1|film:1")])
        changed = self.updates()[before:]
        self.assertEqual(len(changed), 1)  # the plan stays readable, without buttons
        self.assertGreater(len(changed[0]["blocks"]), 3)
        self.assertNotIn("actions", [b["type"] for b in changed[0]["blocks"]])
        film.post(self.bot, job.channel, job.thread, folder, film.newest(folder), "Again?", [film.buttons("U1|film:1")])
        self.assertEqual(len(self.updates()) - before, 2)  # a message without buttons is left alone
        self.ask("<@UBOT> make shot 2 shorter", ts="100.2")
        self.assertIn("replaced by plan", self.updates()[-1]["text"])

    def test_a_crash_offers_the_button_it_talks_about(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.bot.films.get()
        with mock.patch.object(filmkit, "make", side_effect=ValueError("boom")), mock.patch.object(film.log, "exception"):
            film.work(self.bot, self.bot.films.get())
        self.assertIn("Make the film", buttons(self.slack))

    def test_an_old_plan_cannot_be_made_after_a_change(self):
        self.ask()
        old = click(self.slack, film.MAKE)
        self.ask("<@UBOT> make shot 2 shorter", ts="100.2")
        film.on_press(self.bot, old)
        self.assertNotIn("film", [j.kind for j in list(self.bot.films.queue)])
        self.assertIn("newer plan", self.whispers[-1])

    def test_a_finished_film_is_posted_with_the_feedback_buttons(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.bot.films.get()  # the drawing
        out = self.home / "f.mp4"
        out.write_bytes(b"film")
        with mock.patch.object(filmkit, "make", return_value=(out, [2])):
            film.work(self.bot, self.bot.films.get())
        self.assertEqual([kw for kind, kw in self.slack.calls if kind == "upload"][-1]["file_uploads"][0]["filename"], "be-nicer.mp4")
        self.assertEqual(buttons(self.slack)[-4:], ["Approve", "\U0001F44D Like", "\U0001F44E Dislike", "Give feedback"])
        self.assertIn("Shot 2 is a still", [kw for kind, kw in self.slack.calls if kind == "post"][-1]["text"])
        self.bot.on_feedback(click(self.slack, feedback.BAD))
        self.assertIn("Weak story", buttons(self.slack))
        self.assertEqual(list(self.bot.pending_dir().glob("*film*")), [])

    def test_a_failure_says_so_and_can_be_pressed_again(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.bot.films.get()
        with mock.patch.object(filmkit, "make", side_effect=filmkit.Trouble("The voices didn't answer.")):
            film.work(self.bot, self.bot.films.get())
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.assertEqual(self.bot.films.qsize(), 1)

    def test_a_film_waits_in_its_own_line_after_a_restart(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        again = app.Bot(self.slack, self.home, planner())
        again.resume()
        self.assertEqual((again.queue.qsize(), again.films.qsize()), (0, 2))

    def test_the_voice_decides_how_long_a_talking_shot_is(self):
        plan = self.plan()
        words = [("I", 0, 0.2), ("changed", 0.3, 0.9), ("one", 1.6, 1.9), ("line", 2.0, 3.0)]
        parts = {1: {"still": "a", "clip": None}, 2: {"still": "b", "clip": "c.mp4", "voice": "v.wav", "words": words}, 3: {"still": "d", "clip": None}}
        shots = filmkit.timeline(plan, parts)
        self.assertEqual(shots[0]["dur"], 2.5)
        self.assertAlmostEqual(shots[1]["dur"], 3.29, places=1)
        self.assertAlmostEqual(shots[1]["cut"], 1.6, places=1)  # goes closer on a word, not between them
        self.assertAlmostEqual(shots[2]["at"], shots[0]["dur"] + shots[1]["dur"])
        text = filmkit.captions(shots, 1920, 1080, 10)
        self.assertIn("changed", text)
        self.assertNotIn("{\\evil", filmkit.clean("{\\evil"))


if __name__ == "__main__":
    unittest.main()
