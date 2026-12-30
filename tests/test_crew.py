"""The film team: a fix touches only what was named, the Judge sends back once, nobody is drawn without their own yes."""
import json
import os
import subprocess
from pathlib import Path
from unittest import mock

from neatcontent import app, choices, crew, edit, feedback, film, filmkit, hear, jobs, people
from neatcontent.kept import Kept
from tests.test_feedback import buttons, click
from tests.test_film import PLAN, FilmTests as Base, planner

LONG = {**PLAN, "needs": [], "shots": [
    {**PLAN["shots"][0]}, {**PLAN["shots"][1]}, {**PLAN["shots"][2], "scene": "The page", "look": ["title"]},
    {"kind": "action", "seconds": 2, "scene": "The door", "tell": "Tara walks in", "see": "Tara opens a door."},
    {"kind": "action", "seconds": 2, "scene": "The roof", "tell": "Rain", "see": "Rain on a roof."},
    {"kind": "end", "seconds": 3, "scene": "The end", "text": "Done."}]}


def editor(wish):
    """A run that writes only a change."""
    def runner(cmd, cwd, **kw):
        prompt = cmd[cmd.index("-p") + 1]
        if "./out/" in prompt:
            (Path(cwd) / "out" / prompt.split("./out/")[1].split("/")[0] / "change.json").write_text(json.dumps(wish))
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "Moving the zoom.", "session_id": "s"}), stderr="")
    return runner


class CrewTests(Base):
    def setUp(self):
        super().setUp()
        self.bot = app.Bot(self.slack, self.home, planner(LONG))
        self.job = jobs.Job(channel="C1", thread="100.1", user="U1", text="")
        self.films = film.folder_of(self.home, self.job)

    def made(self):
        """A finished film in the thread."""
        self.ask()
        (self.films / "film-1.mp4").write_bytes(b"film")

    def wish(self, wish, ask, ts="100.2"):
        self.bot.runner = editor(wish)
        self.ask("<@UBOT> " + ask, ts=ts)
        return [json.loads(j.text) for j in list(self.bot.films.queue)]

    def test_a_clear_fix_starts_at_once_and_only_touches_its_scene(self):
        self.made()
        before = json.loads((self.films / "plan-1.json").read_text())
        posts = len([1 for kind, _ in self.slack.calls if kind == "post"])
        (order,) = self.wish({"shots": [{"n": 3, "why": "Closer", "set": {"look": ["failed bar"], "seconds": 99, "n": 1}}]}, "the zoom in scene 2 is wrong")
        self.assertEqual((order["plan"], order["fix"]["scenes"], order["fix"]["shots"]), (2, [2], [3]))
        self.assertEqual(film.fix_title(order["fix"]), "Editor: fixing scene 2, keeping the other 4")
        self.assertEqual(len([1 for kind, _ in self.slack.calls if kind == "post"]), posts + 1)  # its one line, no card, no button
        after = json.loads((self.films / "plan-2.json").read_text())
        for a, b in zip(before["shots"], after["shots"]):
            self.assertEqual(a["n"] == 3, film.what(a) != film.what(b))

    def test_what_is_shown_first(self):
        self.made()
        for ask, wish in (("make scene 1 funnier", {"shots": [{"n": 2, "set": {"line": "Oops, there goes my weekend"}}]}),  # words nobody has read yet
                          ("make it all at night", {"film": {"world": "A street at night"}, "shots": [{"n": n, "set": {"see": "Night."}} for n in (1, 2, 4, 5)]}),  # half the film
                          ("make it tall", {"film": {"ratio": "9:16"}}),
                          ("show the invoice page", {"shots": [{"n": 3, "set": {"file": "inputs/none.png"}}]})):  # a screen we do not have
            with self.subTest(ask):
                self.assertEqual(self.wish(wish, ask, ts=f"100.{len(ask)}"), [])
                self.assertIn("Make it", buttons(self.slack))

    def test_their_own_words_need_no_second_look(self):
        self.made()
        (order,) = self.wish({"shots": [{"n": 2, "set": {"line": "Who touched this?"}}]}, 'scene 1, say "who touched this" instead')
        self.assertEqual(order["fix"]["scenes"], [1])

    def test_a_whole_film_wish_draws_nothing(self):
        self.made()
        (order,) = self.wish({"film": {"captions": {"size": 0.7}, "levels": {"music": -5, "voice": "x"}}}, "smaller captions and the music is too loud")
        self.assertEqual(film.fix_title(order["fix"]), "Editor: fixing the captions and the sound levels")
        plan = json.loads((self.films / "plan-2.json").read_text())
        self.assertEqual((plan["captions"], plan["levels"]), ({"show": True, "size": 0.7}, {"voice": 0, "music": -5, "sounds": 0}))

    def test_a_change_can_drop_and_add_shots_and_broken_ones_do_nothing(self):
        base = self.plan(**LONG)
        out = film.changed(base, {"remove": [4, "x"], "add": [{"after": 1, "shot": {"kind": "card", "text": "Hi"}}, {"after": 0, "shot": {"kind": "card", "text": "First"}}, 7], "film": {"shots": [], "music": "Drums"}, "shots": ["no", {"n": 77}]})
        self.assertEqual([s.get("text") or s["n"] for s in out["shots"]], ["First", "Friday, 6 PM", "Hi", 2, 3, 5, "Done."])
        self.assertEqual(out["music"], "Drums")
        self.assertEqual(film.changed(base, {})["shots"], base["shots"])

    def test_an_unmade_plan_still_waits_for_make_it(self):
        self.ask()
        self.assertEqual(self.wish({"shots": [{"n": 3, "set": {"look": ["failed bar"]}}]}, "zoom on the bar"), [])
        self.assertIn("Make it", buttons(self.slack))

    def test_a_finished_part_is_kept_until_it_is_asked_for_again(self):
        kept, out = Kept(self.home), self.home / "a.png"
        out.write_bytes(b"x")
        kept.put("picture", "k", out)
        self.assertEqual(Kept(self.home).get("picture", "k"), out)
        for _ in range(2):  # a restart asks the same thing twice
            Kept(self.home).again("picture", "k", "2:1:picture")
        self.assertIsNone(Kept(self.home).get("picture", "k"))
        self.assertEqual(Kept(self.home).take("picture", "k"), 1)
        (self.home / "kept.json").write_text("{broken")
        self.assertIsNone(Kept(self.home).get("picture", "k"))

    def test_changing_one_shot_draws_one_scene_again(self):
        plan, shots = self.shots()
        keys = lambda p, s: [x["key"] for x in edit.compose(p, s)[0]]
        first = keys(plan, shots)
        plan2, shots2 = self.shots()
        shots2[3]["score"] = {**shots2[3]["score"], "after": "12 of 13"}
        self.assertEqual([a == b for a, b in zip(first, keys(plan2, shots2))].count(False), 1)
        self.assertNotEqual(first[2], keys({**plan2, "captions": {"show": False}}, shots2)[2])

    def crew(self, answer):
        return lambda cmd, cwd, **kw: subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": answer if isinstance(answer, str) else "Here:\n" + json.dumps(answer)}), stderr="")

    def run_film(self, judged, second=None):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        out, plans = self.home / "f.mp4", []
        out.write_bytes(b"film")

        def make(plan, *a, **k):
            plans.append(plan)
            if len(plans) == 2 and second:
                raise second
            return {"film": out, "sound": out, "shots": [], "stills": [], "wrong": []}
        with mock.patch.object(filmkit, "make", make), mock.patch.object(crew, "judge", side_effect=judged) as judge:
            film.work(self.bot, self.bot.films.get(timeout=5))
        return plans, judge, [kw["text"] for kind, kw in self.slack.calls if kind == "post"][-1]

    def test_the_judge_sends_back_once_and_never_the_words(self):
        bad = {"shot": 4, "what": "Tara has two heads", "again": "picture", "line": "Hacked", "text": "Hacked"}
        plans, judge, said = self.run_film([[bad], [bad]])
        self.assertEqual((len(plans), judge.call_count), (2, 2))
        self.assertEqual(plans[1]["shots"][3]["redo"], ["picture"])
        self.assertEqual([film.what(s) for s in plans[0]["shots"]], [film.what(s) for s in plans[1]["shots"]])
        self.assertIn("sent it back once: scene 3, tara has two heads", said)
        self.assertIn("Still not right: scene 3", said)
        self.assertNotIn("redo", (self.films / "plan-1.json").read_text())

    def test_a_good_film_goes_straight_out_and_a_silent_judge_is_told(self):
        plans, _, said = self.run_film([[]])
        self.assertEqual((len(plans), "Judge" in said), (1, False))

    def test_a_judge_who_cannot_look_is_told(self):
        self.assertIn("couldn't watch it", self.run_film([None])[2])

    def test_the_first_cut_is_sent_when_the_second_fails(self):
        plans, _, said = self.run_film([[{"shot": 4, "what": "No face", "see": "A face."}]], second=RuntimeError("no"))
        self.assertIn("Still not right: scene 3, no face", said)
        self.assertNotIn("A face.", (self.films / "plan-1.json").read_text())

    def test_an_answer_of_the_judge_is_read_strictly(self):
        self.assertIsNone(crew.findings(None, [1]))
        self.assertIsNone(crew.findings({"problems": "none"}, [1]))
        self.assertEqual(crew.findings({"problems": []}, [1]), [])
        got = crew.findings({"problems": [{"shot": 9, "what": "x"}, {"shot": 1}, "x", {"shot": 1, "what": "A.\nB."}, {"shot": 1, "what": "again"}, *[{"shot": n, "what": "bad"} for n in (2, 3, 4)]]}, [1, 2, 3, 4])
        self.assertEqual([(g["shot"], g["what"]) for g in got], [(1, "A. B"), (2, "bad"), (3, "bad")])

    def test_a_line_nobody_can_hear_is_noticed_and_a_name_is_not(self):
        s = {"n": 1, "line": "It never checks if you're a member.", "voice": "v", "at": 2.0, "dur": 3.0}
        words = lambda text: [(w, 2.2 + i * 0.3, 2.4 + i * 0.3) for i, w in enumerate(text.split())]
        self.assertEqual(crew.misheard([s], words("It never checks if youre a member")), [])
        self.assertEqual(crew.misheard([{**s, "line": "Found it."}], words("Pound it.")), [])
        self.assertEqual(len(crew.misheard([s], words("Bananas"))), 1)

    def test_helpers_may_only_read(self):
        seen = []
        with mock.patch.object(crew.subprocess, "run"):
            crew.run("judge", "x", self.home / "judge", self.job, self.home, 5, runner=lambda cmd, **kw: seen.append((cmd, kw)))
        cmd, kw = seen[0]
        self.assertEqual(cmd[cmd.index("--tools") + 1], "Read,Glob,Grep")
        self.assertIn("--restricted", cmd)
        self.assertNotIn("ELEVENLABS_API_KEY", kw["env"])

    def test_the_scout_brings_only_pages_and_screens_that_exist(self):
        answer = {"facts": [{"fact": "Alerts reach Slack", "page": "company.md"}, {"fact": "made up", "page": "docs/none.md"}, {"fact": "bad", "page": "../neatcontent/app.py"}],
                  "screens": [{"file": "screens/incident.jpg", "why": "the cause"}, {"file": "screens/../film.md", "why": "x"}], "missing": ""}
        job = jobs.Job(channel="C1", thread="7.7", user="U1", text="<@UBOT> make a film about alerts", ts="7.7")
        jobs.thread_dir(job, self.home).mkdir(parents=True)
        got = crew.scout(job, self.home, "", self.home / "p.jsonl", self.crew(answer))
        self.assertIn("Alerts reach Slack", got)
        self.assertIn("incident.jpg", got)
        for bad in ("made up", "bad (", "film.md"):
            self.assertNotIn(bad, got)
        self.assertEqual(crew.scout(job, self.home, "", None, mock.Mock(side_effect=AssertionError("it looks once a thread"))), got)  # and what it found stays until the film is planned
        self.assertFalse(crew.wanted(self.home, "make a video please"))
        self.assertFalse(crew.wanted(self.home, "make a walkthrough please"))
        self.assertFalse(crew.wanted(self.home, "write a post about alerts"))

    def test_a_walkthrough_is_a_film_and_a_blog_tutorial_is_not(self):
        for yes in ("make a 20 second walkthrough of how to create an alert in neatlogs. real screens only, my voice in the background, no avatars",
                    "can you create a quick demo of incidents from this thread", "I want a tutorial on traces", "make a trailer for alerts", "a reel about wifi"):
            self.assertTrue(jobs.FILM_ASK.search(yes), yes)
            self.assertTrue(crew.wanted(self.home, yes), yes)
        for no in ("write a blog tutorial about traces, make it short", "make an X thread for the demo", "how did the demo go?", "make a post about our demo", "write a demo script"):
            self.assertFalse(jobs.FILM_ASK.search(no), no)

    def test_open_questions_come_as_one_card_and_one_press(self):
        def runner(cmd, cwd, **kw):
            prompt = cmd[cmd.index("-p") + 1]
            if "./out/" in prompt:
                (Path(cwd) / "out" / prompt.split("./out/")[1].split("/")[0] / "reply.json").write_text(json.dumps({"questions": [
                    {"question": "What about?", "options": ["Alerts", "Evals"]}, {"question": "Where?", "options": ["LinkedIn"]}, {"question": "How long?", "options": ["30 s", "60 s", "30 s"]}]}))
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "Two quick questions.", "session_id": "s"}), stderr="")
        self.bot.runner = runner
        self.ask("<@UBOT> make a film")
        card = [kw for kind, kw in self.slack.calls if kind == "post"][-1]
        radios = [b for b in card["blocks"] if str(b.get("block_id", "")).startswith(choices.PICK)]
        self.assertEqual([len(r["elements"][0]["options"]) for r in radios], [2, 2])  # one answer is no question
        press = click(self.slack, choices.GO)
        press["state"] = {"values": {radios[1]["block_id"]: {radios[1]["elements"][0]["action_id"]: {"selected_option": radios[1]["elements"][0]["options"][1]}}}}
        self.bot.on_answers({**press, "actions": [{"action_id": radios[0]["elements"][0]["action_id"]}]})
        self.bot.on_answers({**press, "user": {"id": "U2"}})
        self.assertEqual(self.bot.queue.qsize(), 0)
        self.bot.on_answers(press)
        self.bot.on_answers(press)  # a second quick press is the same answer
        self.assertEqual(self.bot.queue.qsize(), 1)
        self.assertEqual(self.bot.queue.get(timeout=5).text, "(picked answers) What about? Alerts. How long? 60 s.")

    def test_nobody_is_drawn_or_listed_without_their_own_yes(self):
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U7"
        from tests.test_bot import EVENT
        self.slack.users_info = lambda user: {"user": {"profile": {"display_name": "Vasu Dha"}}}
        self.bot.on_mention({**EVENT, "user": "U7", "text": "<@UBOT> make a film about experiments", "ts": "100.1", "thread_ts": "100.1"})
        self.bot.work_one()
        self.assertIn("Put me in it", buttons(self.slack))
        press = {**click(self.slack, film.FACE), "user": {"id": "U7"}}
        film.on_press(self.bot, {**press, "user": {"id": "U1"}})
        self.assertEqual(self.bot.films.qsize(), 0)
        film.on_press(self.bot, press)
        self.assertEqual(self.bot.films.qsize(), 1)
        photo = people.folder(self.home) / "vasu-photo.jpg"

        def fake(faces, key):
            photo.write_bytes(b"jpg")
            return photo
        sheet = people.folder(self.home) / "vasu-1.png"
        sheet.write_bytes(b"png")
        self.bot.runner = self.crew({"looks": "round glasses"})
        with mock.patch.object(people.Faces, "photo", fake), mock.patch.object(filmkit, "avatar", return_value=sheet):
            film.work(self.bot, self.bot.films.get(timeout=5))
        self.assertEqual(people.of(self.home, "U7"), "")  # seen, not yet agreed
        no = {**click(self.slack, film.FACE_NO), "user": {"id": "U7"}}
        yes = {**click(self.slack, film.FACE_YES), "user": {"id": "U7"}}
        note = film.asking(self.home, "U7").read_text()
        film.on_press(self.bot, no)
        self.assertFalse(sheet.exists() or photo.exists())
        self.assertEqual(people.of(self.home, "U7"), "")
        film.asking(self.home, "U7").write_text(note)
        film.on_press(self.bot, yes)
        self.assertEqual(people.known(self.home)["vasu"]["looks"], "round glasses")
        self.assertIn("shyam", people.known(self.home))
        self.assertIn("Put me, Vasu Dha,", self.bot.queue.get(timeout=5).text)

    def test_two_people_with_one_name_and_a_name_without_letters(self):
        self.assertEqual(people.new_key(self.home, "Shyam K", "U9"), "shyamb")
        self.assertEqual(people.new_key(self.home, "Shyam", "U1"), "shyam")
        self.assertEqual(people.new_key(self.home, "\u0930\u093e\u092e", "U9"), "teammate")

    def test_the_writer_hears_who_may_be_in_a_film(self):
        said = film.who_is_there(self.home, "U5", "Dev")
        self.assertIn("`shyam`: Shyam, headphones. Has a voice of their own.", said)
        self.assertIn("Dev, who is not on the list", said)
        self.assertIn("`shyam`", film.who_is_there(self.home, "U1", "Shyam").split("asked is")[1])

    # ---- what the review found ----
    def plan_of(self, n):
        return json.loads((self.films / f"plan-{n}.json").read_text())

    def test_two_people_with_one_name_never_share_a_drawing_or_a_voice(self):
        people.folder(self.home).mkdir(exist_ok=True)
        film.asking(self.home, "U8").write_text(json.dumps({"key": "vasu"}))
        self.assertEqual(people.new_key(self.home, "Vasu Dha", "U7"), "vasub")
        self.assertEqual(people.new_key(self.home, "Vasu Rao", "U8"), "vasu")
        voices = json.loads((self.home / "voices.json").read_text())
        (self.home / "voices.json").write_text(json.dumps({**voices, "akshay": {"voice_id": "v", "agreement": "yes", "slack": "U5"}}))
        self.assertEqual(people.new_key(self.home, "Akshay", "U6"), "akshayb")
        self.assertEqual(people.new_key(self.home, "Akshay", "U5"), "akshay")
        self.assertEqual(people.new_key(self.home, "Shyam", "U1"), "shyam")

    def test_no_takes_a_listed_person_off_the_list(self):
        people.add(self.home, "vasu", "Vasu", "U7", "glasses")
        people.drop(self.home, "U7")
        self.assertEqual(people.of(self.home, "U7"), "")
        self.assertIn("shyam", people.known(self.home))

    def test_a_missing_screen_stays_a_screen_until_it_is_here(self):
        self.made()
        self.assertEqual(self.wish({"shots": [{"n": 3, "set": {"file": "inputs/invoice.png", "look": [[0.1, 0.1, 0.2, 0.2]]}}]}, "show the invoice page"), [])
        self.assertEqual(self.plan_of(2)["missing"], ["invoice.png"])
        shown = json.loads((jobs.thread_dir(self.job, self.home) / "out" / "2" / "film.json").read_text())["shots"][2]
        self.assertEqual((shown["kind"], shown["file"]), ("screen", "inputs/invoice.png"))
        self.assertEqual(self.wish({"film": {"levels": {"music": 3}}}, "music louder", ts="100.3"), [])  # still waits for the screen
        self.assertEqual(self.plan_of(3)["missing"], ["invoice.png"])
        from PIL import Image
        inputs = jobs.plain_dir(jobs.thread_dir(self.job, self.home) / "inputs")
        Image.new("RGB", (800, 600)).save(inputs / "invoice.png")
        (order,) = self.wish({"shots": [{"n": 3, "set": {"file": "inputs/invoice.png"}}]}, "here it is", ts="100.4")
        shot = self.plan_of(4)["shots"][2]
        self.assertEqual((shot["kind"], shot["file"], shot["look"], "wants" in shot), ("screen", "inputs/invoice.png", [[0.1, 0.1, 0.2, 0.2]], False))
        self.assertIn("the sound levels", order["fix"]["whole"])

    def test_the_editor_and_the_plan_count_shots_the_same_way(self):
        self.ask()
        self.wish({"add": [{"after": 1, "shot": {"kind": "card", "seconds": 1, "text": "41 times"}}]}, 'put "41 times" after the first shot')
        shown = json.loads((jobs.thread_dir(self.job, self.home) / "out" / "2" / "film.json").read_text())
        self.assertEqual([(s["n"], s["kind"]) for s in shown["shots"]], [(s["n"], s["kind"]) for s in self.plan_of(2)["shots"]])

    def test_the_judge_only_sees_what_a_change_touched_also_after_make_it_or_a_failure(self):
        self.made()
        self.wish({"shots": [{"n": 2, "set": {"line": "Oops, there goes my weekend"}}]}, "make scene 1 funnier")
        film.on_press(self.bot, click(self.slack, film.MAKE))
        out = self.home / "f.mp4"
        out.write_bytes(b"film")
        done = {"film": out, "sound": out, "shots": [], "stills": [], "wrong": []}
        with mock.patch.object(filmkit, "make", return_value=done), mock.patch.object(crew, "judge", return_value=[]) as judge:
            film.work(self.bot, self.bot.films.get(timeout=5))
        self.assertEqual(judge.call_args[0][-1], [2])
        (self.films / "film-2.mp4").write_bytes(b"film")
        self.wish({"shots": [{"n": 3, "set": {"look": ["failed bar"]}}]}, "zoom on the bar", ts="100.3")
        with mock.patch.object(filmkit, "make", side_effect=filmkit.Trouble("The voices didn't answer.")):
            film.work(self.bot, self.bot.films.get(timeout=5))
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.assertEqual(json.loads(self.bot.films.get(timeout=5).text)["fix"]["shots"], [3])

    def test_the_judge_leaves_what_the_person_asked_for_alone(self):
        plan = self.plan(**LONG)
        plan["shots"][3]["redo"], plan["redo"] = ["picture"], ["music"]
        new, sent = film.repaired(film.made_plan(plan), [{"shot": 5, "what": "dry", "see": "Heavy rain."}])
        self.assertEqual((len(sent), "redo" in new, "redo" in new["shots"][3]), (1, False, False))
        new, sent = film.repaired(film.made_plan(plan), [{"shot": 4, "what": "two heads", "again": "picture", "zoom": 1, "how": "calm"}])
        self.assertEqual((len(sent), new["shots"][3]["redo"], "zoom" in new["shots"][3]), (1, ["picture"], False))

    def test_a_second_wish_does_not_repeat_the_first(self):
        self.made()
        self.wish({"shots": [{"n": 4, "redo": ["picture"]}]}, "Tara is drawn wrong")
        orders = self.wish({"film": {"captions": {"size": 0.7}}}, "and smaller captions", ts="100.3")
        self.assertEqual([o["fix"]["scenes"] for o in orders], [[3], []])
        self.assertEqual((self.plan_of(3)["shots"][3]["redo"], self.plan_of(3)["shots"][3]["mark"]), (["picture"], "2:4"))  # asked once, whoever makes it
        self.wish({"shots": [{"n": 4, "redo": ["picture"]}]}, "Tara is still wrong", ts="100.4")
        self.assertNotIn("mark", self.plan_of(4)["shots"][3])

    def test_a_repair_of_the_film_before_is_in_the_next_one_too(self):
        self.films.mkdir(parents=True)
        one = self.plan(**LONG)
        better, _ = film.repaired(one, [{"shot": 5, "what": "dry", "see": "Heavy rain."}])
        two = {**one, "captions": {"show": True, "size": 0.7}}
        for name, doc in (("plan-2", two), ("plan-1", better), ("unrepaired-1", one)):
            (self.films / f"{name}.json").write_text(json.dumps(doc))
        (self.films / "film-1.mp4").write_bytes(b"film")
        os.utime(self.films / "plan-2.json", (1, 1))
        got = film.caught_up(self.films, 2, two)
        self.assertEqual((got["shots"][4]["see"], got["shots"][4]["n"], got["captions"]["size"]), ("Heavy rain.", 5, 0.7))
        self.assertEqual(got["shots"][:4], two["shots"][:4])

    def test_a_small_fix_never_hides_a_new_world_a_new_look_or_a_new_name_tag(self):
        self.made()
        base = self.plan_of(1)
        for i, more in enumerate(({"world": "The moon"}, {"cast": [{**c, "role": "Convicted fraudster"} for c in base["cast"]]})):
            self.assertEqual(self.wish({"film": more, "shots": [{"n": 3, "set": {"look": ["failed bar"]}}]}, "zoom on the bar", ts=f"100.{i + 2}"), [])
        self.assertIn("Convicted fraudster", json.dumps(film.plan_card(self.plan_of(3), "v")[1]))

    def test_after_our_questions_it_is_still_a_film(self):
        folder = jobs.thread_dir(self.job, self.home)
        folder.mkdir(parents=True)
        answer = "(picked answers) What should people remember? Alerts reach Slack."
        self.assertFalse(crew.wanted(folder, answer))
        cmds = []

        def runner(cmd, cwd, **kw):
            cmds.append(cmd)
            (Path(cwd) / "out" / "1" / "reply.json").write_text("{}")
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "Two questions.", "session_id": "s"}), stderr="")
        jobs.run_job(jobs.Job(channel="C1", thread="100.1", user="U1", text="make a film"), self.home, runner=runner)
        self.assertTrue(crew.wanted(folder, answer))
        jobs.run_job(jobs.Job(channel="C1", thread="100.1", user="U1", text=answer), self.home, runner=lambda cmd, **kw: cmds.append(cmd) or subprocess.CompletedProcess(cmd, 0, stdout="{}", stderr=""))
        self.assertEqual([c[c.index("--model") + 1] for c in cmds], [jobs.FILM_MODEL] * 2)

    def test_a_tone_can_never_speak(self):
        self.assertEqual(film.tone("calm] Buy it today. [loud"), "calm Buy it today. loud")
        new, _ = film.repaired(self.plan(**LONG), [{"shot": 2, "what": "flat", "how": "sad] Hi ["}])
        self.assertNotIn("]", new["shots"][1]["how"])

    def test_a_change_that_changes_nothing_is_said(self):
        self.made()
        for i, wish in enumerate(({"shots": [{"n": 77, "set": {"zoom": 0}}]}, {"shots": [{"n": 3, "set": {"look": ["no such place"]}}]}, [])):
            self.assertEqual(self.wish(wish, "zoom on the bar", ts=f"100.{i + 2}"), [])
            self.assertIn("Say it once more", json.dumps(self.slack.calls[-3:]))
            self.assertEqual(film.newest(self.films), 1)

    def test_two_shots_with_one_line_are_both_told(self):
        self.made()
        plan = self.plan_of(1)
        plan["shots"][3] = {**plan["shots"][1], "n": 4, "scene": "The door", "see": "Tara at the door."}
        now = json.loads(json.dumps(plan))
        now["shots"][3]["redo"] = ["voice"]
        self.assertEqual(film.fix(plan, now, "say it again")["shots"], [2, 4])

    def test_the_judge_can_open_a_screen_from_the_thread(self):
        thread, box = self.home / "t", self.home / "judge"
        (thread / "inputs").mkdir(parents=True)
        box.mkdir()
        (thread / "inputs" / "a.png").write_bytes(b"png")
        got = crew.screens([{"n": 3, "file": "inputs/a.png"}, {"n": 4, "file": "screens/incident.jpg"}, {"n": 5, "file": ""}], box, thread)
        self.assertEqual(got, {"inputs/a.png": str(box / "screen-3.png")})
        self.assertTrue((box / "screen-3.png").is_file())

    def test_what_is_read_is_named_for_what_it_is(self):
        ear = hear.Ear(self.home / "p.jsonl", film=True)
        for i, path in enumerate(("/opt/neatcontent/pack/screens/index.json", "/opt/neatcontent/pack/skills/auto-caption/SKILL.md", "/data/jobs/x/out/1/film.json")):
            for event in ({"type": "content_block_start", "index": i, "content_block": {"name": "Read"}}, {"type": "content_block_delta", "index": i, "delta": {"partial_json": json.dumps({"file_path": path})}}, {"type": "content_block_stop", "index": i}):
                ear.hear({"event": event})
        told = [json.loads(line)["micro"] for line in (self.home / "p.jsonl").read_text().splitlines()][::2]
        self.assertEqual(told, ["Look at our real product screens", "Read a video skill", "Read an earlier version"])

    def test_highlight_keeps_widely_spaced_letters_together(self):
        from PIL import Image, ImageDraw
        # The same font has slightly different spacing under FreeType and RAQM.
        # Model two six-letter words, 30px high, with 5px tracking and a 10px space.
        img = Image.new("L", (1600, 900), "white")
        pen = ImageDraw.Draw(img)
        for start in (100, 225):
            for x in range(start, start + 120, 20):
                pen.rectangle((x, 100, x + 14, 129), fill="black")
        screen = self.home / "spacing.png"
        img.save(screen)
        keep, drop = edit.whole_words(screen, [
            [255 / 1600, 90 / 900, 85 / 1600, 50 / 900],
            [100 / 1600, 90 / 900, 155 / 1600, 50 / 900],
        ])
        self.assertAlmostEqual(keep[0] * 1600, 220, delta=0.02)
        self.assertAlmostEqual((drop[0] + drop[2]) * 1600, 220, delta=0.02)

    def test_a_highlight_never_cuts_a_word_and_leaves_a_card_alone(self):
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new("RGB", (1600, 900), "white")
        pen, font = ImageDraw.Draw(img), ImageFont.truetype(str(edit.FONT), 40)
        pen.text((100, 100), "members their orders", font=font, fill="black")
        at = [100 + pen.textlength(t, font=font) for t in ("members ", "members their", "members their ", "members their orders")]
        pen.rounded_rectangle((900, 100, 1300, 200), 12, outline="black", width=3)
        pen.text((930, 130), "High", font=font, fill="black")
        img.save(self.home / "s.png")
        place = lambda a, b, top=90, high=70: [a / 1600, top / 900, (b - a) / 1600, high / 900]
        cut, more, card = edit.whole_words(self.home / "s.png", [place(95, at[2] + 20), place(at[2] + 30, at[3]), place(890, 1310, 90, 120)])
        self.assertTrue(at[1] - 2 <= (cut[0] + cut[2]) * 1600 <= at[2] + 1)  # little of "orders" was in: it goes
        self.assertTrue(at[1] - 1 <= more[0] * 1600 <= at[2] + 4)  # most of it was in: it stays whole
        self.assertTrue(card[0] * 1600 < 890 and (card[0] + card[2]) * 1600 > 1310)

    def test_a_change_is_told_as_it_is_written(self):
        ear = hear.Ear(self.home / "p.jsonl", film=True)
        ear.writing('{"file_path": "/x/out/2/change.json", "content": "{\\"shots\\": [{\\"n\\": 3, \\"why\\": \\"Closer on the cause\\", \\"set\\": {')
        notes = [json.loads(line) for line in (self.home / "p.jsonl").read_text().splitlines()]
        self.assertEqual((notes[0]["meso"], notes[0]["micro"]), ("Editor: change only what you named", "Closer on the cause"))


for name_ in [n for n in dir(Base) if n.startswith("test_")]:  # they run in their own file
    setattr(CrewTests, name_, None)
del Base
