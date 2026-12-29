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

from neatcontent import app, crew, edit, feedback, film, filmkit, jobs, people, styles  # noqa: E402
from tests.test_bot import EVENT, FakeSlack  # noqa: E402
from tests.test_feedback import buttons, click  # noqa: E402

PLAN = {"title": "Be Nicer", "idea": "One line breaks everything.", "ratio": "16:9", "world": "An office at sunset", "music": "Bossa nova",
        "cast": [{"name": "Kabir", "looks": "round glasses", "voice": "shyam"}, {"name": "Tara", "looks": "black bob", "voice": "ajay"}],
        "shots": [{"seconds": 2.5, "kind": "action", "scene": "The key", "tell": "Kabir presses a key", "see": "A finger, huge, lands on one key.", "sound": "a click", "text": "Friday, 6 PM", "camera": "Top-down"},
                  {"seconds": 1, "kind": "talk", "scene": "The key", "tell": "Kabir stares at it", "who": "Kabir", "line": "I only changed one single little line and now look at it", "see": "Kabir stares.", "how": "small"},
                  {"seconds": 3, "kind": "screen", "file": "screens/incident.jpg", "tell": "The screen glows", "see": "The screen glows."}],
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
        (self.home / "people").mkdir()
        (self.home / "people" / "people.json").write_text(json.dumps({"shyam": {"name": "Shyam", "slack": "U1", "looks": "headphones"}}))
        self.slack, self.whispers = FakeSlack(), []
        self.slack.chat_postEphemeral = lambda **kw: self.whispers.append(kw["text"])
        self.bot = app.Bot(self.slack, self.home, planner())

    def ask(self, text="<@UBOT> make a film about experiments", ts="100.1"):
        self.bot.on_mention({**EVENT, "text": text, "ts": ts, "thread_ts": "100.1"})
        return self.bot.work_one()

    def plan(self, **more):
        path = self.home / "film.json"
        path.write_text(json.dumps({**PLAN, **more}))
        return film.read(path, film.voices(self.home), self.home, people.known(self.home))

    def test_times_add_up_and_a_long_line_gets_the_time_it_needs(self):
        shots = self.plan()["shots"]
        self.assertEqual([(s["from"], s["to"]) for s in shots][0], (0, 2.5))
        for a, b in zip(shots, shots[1:]):
            self.assertEqual(a["to"], b["from"])
        self.assertGreaterEqual(shots[1]["seconds"], 5)  # 12 words do not fit in one second
        said = self.plan(shots=[{**PLAN["shots"][1], "line": "Our agent's rude. One line, I'm gone."}] * 2)
        self.assertEqual(said["shots"][0]["seconds"], 4)  # measured: 3.4 to 3.8 seconds; the plan must not promise less

    def test_only_agreed_voices_and_only_files_from_the_thread(self):
        plan = self.plan(shots=PLAN["shots"][:2] + [{**PLAN["shots"][2], "file": "../../secret.png"}])
        self.assertEqual([c["voice"] for c in plan["cast"]], ["shyam", ""])
        self.assertEqual((plan["shots"][2]["kind"], plan["shots"][2]["file"]), ("action", ""))

    def test_a_broken_plan_is_no_plan(self):
        for bad in ({"shots": "no"}, {"shots": []}, {"shots": [1, {"see": ""}]}):
            self.assertIsNone(self.plan(**bad))
        self.assertEqual(self.plan(shots=[{**PLAN["shots"][0], "tone": ["dark"], "enter": {}, "seconds": 10 ** 400}] * 2)["shots"][0]["tone"], "dark")
        self.assertTrue(self.plan(shots=[{**PLAN["shots"][2], "look": [[10 ** 400, 0, 1, 1]]}] * 2))
        (self.home / "deep.json").write_text("[" * 150_000)
        self.assertIsNone(film.read(self.home / "deep.json", {}))
        self.assertLessEqual(self.plan(shots=[PLAN["shots"][0]] * 200)["seconds"], film.MAX_SECONDS + 3)
        self.assertTrue(self.plan(shots=[{**PLAN["shots"][0], "seconds": float("nan")}] * 3))

    def test_the_card_reads_like_a_story_scene_by_scene(self):
        self.assertTrue(self.ask().ok)
        card = [kw for kind, kw in self.slack.calls if kind == "post"][-1]
        text = "\n".join(b["text"]["text"] for b in card["blocks"] if b.get("text"))
        for part in ("*1. The key*", "Kabir presses a key.", "*Kabir:* \u201cI only changed one", "*Friday, 6 PM*", "The real number"):
            self.assertIn(part, text)
        for noise in ("A finger, huge", "Top-down", "round glasses", "An office at sunset", "a click", ":clapper:"):  # for the artist, not the reader
            self.assertNotIn(noise, text)
        self.assertEqual(text.count("The key"), 1)  # two shots, one scene
        self.assertEqual(buttons(self.slack), ["Make it", "Change"])
        self.assertEqual(self.bot.films.qsize(), 0)  # nothing is made for a plan
        cmd = self.bot.runner.seen[0]
        self.assertEqual(cmd[cmd.index("--model") + 1], jobs.FILM_MODEL)

    def test_a_script_is_kept_word_for_word_or_we_say_so(self):
        self.ask('<@UBOT> make a film. Kabir: "I only changed one single little line and now look at it" Tara: "Never on a Friday, man."')
        text = json.dumps([kw for kind, kw in self.slack.calls if kind == "post"][-1]["blocks"], ensure_ascii=False)
        self.assertIn("left out \u201cNever on a Friday, man.\u201d", text)
        self.assertNotIn("left out \u201cI only", text)

    def test_a_blank_for_a_real_fact_stops_the_film(self):
        self.bot = app.Bot(self.slack, self.home, planner({**PLAN, "shots": [{**PLAN["shots"][1], "line": "Found it. [real cause]."}] * 2}))
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.assertIn("[real cause]", self.whispers[-1])
        self.assertEqual(self.bot.films.qsize(), 0)

    def test_a_missing_real_screen_stops_the_film_and_is_asked_for(self):
        self.bot = app.Bot(self.slack, self.home, planner({**PLAN, "shots": PLAN["shots"][:2] + [{**PLAN["shots"][2], "file": "inputs/page.webp"}]}))
        self.ask()
        self.assertIn("page.webp", json.dumps([kw for kind, kw in self.slack.calls if kind == "post"][-1]["blocks"]))
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.assertIn("page.webp", self.whispers[-1])
        self.assertEqual(self.bot.films.qsize(), 0)  # our product is never drawn instead

    def test_a_plan_from_before_an_update_says_so(self):
        self.ask()
        path = next(film.folder_of(self.home, jobs.Job(channel="C1", thread="100.1", user="U1", text="")).glob("plan-1.json"))
        plan = json.loads(path.read_text())
        for s in plan["shots"]:
            s.pop("tell")
        path.write_text(json.dumps(plan))
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.assertIn("older version", self.whispers[-1])

    def test_a_number_finishes_counting_whatever_is_said(self):
        card = {"kind": "card", "seconds": 1, "score": {"before": "4 of 13", "after": "13 of 13"}, "who": "Kabir", "line": "Fixed."}
        shots = self.plan(shots=[card, {"kind": "end", "seconds": 1, "who": "Kabir", "line": "Go."}])["shots"]
        self.assertEqual([s["seconds"] for s in shots], [2.5, 2.5])

    def test_a_tall_page_shows_its_bottom_and_a_click_stays_in_its_shot(self):
        shot = {"size": (1600, 4000), "dur": 1.25, "look": [[0.1, 0.8, 0.4, 0.05]] * 3, "cursor": "Kabir", "click": True}
        page = edit.page_of(shot, 1920, 1080, 10.0)
        box = page["looks"][0]["box"]
        self.assertAlmostEqual((box[1] + 8) / page["h"], 0.8, places=2)
        self.assertEqual(page["h"], 3840)
        self.assertLess(page["cursor"]["click"], 11.25)
        self.assertLess(page["cursor"]["y0"], 1080)

    def test_a_recording_goes_on_in_the_next_shot(self):
        clip = self.home / "race.mp4"
        clip.write_bytes(b"x")
        s = {"kind": "screen", "file": "screens/experiment-race.mp4", "clip": clip, "size": (1600, 900), "look": [], "speed": 2, "from_second": 1, "text": "", "who": "", "lead": 0, "dur": 2}
        shots = [{**s, "at": 0}, {**s, "at": 2, "from_second": 0}, {**s, "at": 4, "from_second": 0}]
        for i, s in enumerate(shots, 1):
            s |= {"n": i, "scene": "Race", "enter": "cut"}
        scenes, _ = edit.compose(self.plan(), shots)
        html = (edit.page(scenes[0], self.home / "edit") / "index.html").read_text()
        for start in ('data-media-start="1"', 'data-media-start="5"', 'data-media-start="9"'):
            self.assertIn(start, html)

    def test_with_our_google_key_a_picture_never_goes_through_somebody_else(self):
        import base64, io
        from PIL import Image
        jpg = io.BytesIO()
        Image.new("RGB", (32, 18), "red").save(jpg, "JPEG")
        ref, out, sent = self.home / "ref.png", self.home / "new.png", []
        Image.new("RGB", (8, 8)).save(ref)

        def answer(req, timeout=0):
            sent.append(req)
            part = {"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(jpg.getvalue()).decode()}}
            return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "here"}, part]}}]}).encode())
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "g-secret"}), mock.patch.object(filmkit.urllib.request, "urlopen", answer), \
                mock.patch.object(filmkit, "call", side_effect=AssertionError("not through ElevenLabs")):
            filmkit.draw("a red wall", "9:16", out, [ref])
            filmkit.draw("a red wall", "9:16", out, [ref])
        self.assertEqual(len(sent), 1)  # what is there is not paid for twice
        self.assertTrue(sent[0].full_url.startswith("https://generativelanguage.googleapis.com/"))
        self.assertNotIn("g-secret", sent[0].full_url + sent[0].data.decode())
        body = json.loads(sent[0].data)
        self.assertEqual(body["generationConfig"]["imageConfig"], {"aspectRatio": "9:16", "imageSize": "2K"})
        self.assertEqual([next(iter(p)) for p in body["contents"][0]["parts"]], ["inlineData", "text"])
        with Image.open(out) as img:
            self.assertEqual(img.format, "PNG")

    def test_a_refused_google_picture_says_why(self):
        import io
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "g"}), mock.patch.object(
                filmkit.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b'{"candidates":[{"finishReason":"IMAGE_SAFETY"}]}')):
            with self.assertRaisesRegex(RuntimeError, "IMAGE_SAFETY"):
                filmkit.draw("x", "16:9", self.home / "no.png")
        self.assertFalse((self.home / "no.png").exists())

    def test_with_our_google_key_a_drawing_moves_through_google_and_comes_back_silent(self):
        import io
        still, folder, sent = self.home / "still.png", self.home / "film", []
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=64x36:d=1", "-f", "lavfi", "-i", "sine=d=1", "-shortest",
                        "-pix_fmt", "yuv420p", str(self.home / "theirs.mp4")], check=True)
        from PIL import Image
        Image.new("RGB", (8, 8)).save(still)
        states = iter(["PROCESSING", "ACTIVE"])

        def answer(req, timeout=0):
            sent.append(req)
            if req.full_url.endswith("alt=media"):
                return io.BytesIO((self.home / "theirs.mp4").read_bytes())
            if "/files/" in req.full_url:
                return io.BytesIO(json.dumps({"state": next(states)}).encode())
            uri = "https://generativelanguage.googleapis.com/v1beta/files/abc-1:download?alt=media"
            return io.BytesIO(json.dumps({"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "video", "uri": uri}]}]}).encode())
        shot = {"n": 1, "kind": "action", "seconds": 3, "see": "He runs", "camera": "push in"}
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "g-secret"}), mock.patch.object(filmkit.urllib.request, "urlopen", answer), \
                mock.patch.object(filmkit.time, "sleep"), mock.patch.object(filmkit, "call", side_effect=AssertionError("not through ElevenLabs")):
            clip = filmkit.moving({"ratio": "9:16", "style": "ink"}, shot, still, None, folder)
        self.assertNotIn("Audio:", edit.ff("-i", str(clip), "-map", "0", "-c", "copy", "-f", "null", "-"))
        body = json.loads(sent[0].data)
        self.assertEqual((body["model"], body["response_format"]["aspect_ratio"], body["response_format"]["duration"]), (filmkit.OMNI, "9:16", "4s"))
        self.assertIs(body["store"], False)
        self.assertNotIn("g-secret", "".join(r.full_url for r in sent))

    def test_a_clip_from_an_address_that_is_not_googles_is_never_fetched(self):
        import io
        from PIL import Image
        Image.new("RGB", (8, 8)).save(self.home / "s.png")
        doc = {"status": "completed", "steps": [{"type": "model_output", "content": [{"type": "video", "uri": "https://evil.example/v1beta/files/a"}]}]}
        with mock.patch.dict(os.environ, {"GOOGLE_API_KEY": "g"}), mock.patch.object(filmkit.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(json.dumps(doc).encode())):
            with self.assertRaisesRegex(RuntimeError, "no address"):
                filmkit.google_clip("x", "16:9", 4, self.home / "s.png", self.home / "c.mp4")

    def cut_plan(self, **more):
        shot = lambda n, kind, s=3, **k: {"n": n, "kind": kind, "seconds": s, "enter": "cut", "music": "", **k}
        return {"shots": [shot(1, "action"), shot(2, "action", 1.25), shot(3, "screen"), shot(4, "card"), shot(5, "action", music="off"), shot(6, "end")], **more}

    def test_the_edit_director_only_moves_what_we_know_and_inside_our_limits(self):
        plan = self.cut_plan()
        name = styles.directed(plan, {"style": "trailer", "shots": [
            {"n": 1, "enter": "whip", "fx": ["mono", "explode", "shake", "lines"]}, {"n": 2, "enter": "burn"}, {"n": 3, "enter": "push", "fx": ["confetti", "circle"]},
            {"n": 4, "enter": "teleport", "fx": ["confetti"], "motion": "pop", "sfx": [{"name": "boom", "at": 9}, {"name": "rm -rf"}]},
            {"n": 5, "enter": "flash", "fx": ["shake"]}, {"n": 6, "enter": "soft", "fx": ["confetti"], "line": "new words"}, {"n": 99, "enter": "flash"}, "x"]})
        self.assertEqual((name, plan["edit"]), ("trailer", {"style": "trailer", "by": "director"}))
        self.assertEqual([s["enter"] for s in plan["shots"]], ["cut", "cut", "push", "cut", "cut", "soft"])  # the first, a short one, an unknown one, the silence
        self.assertEqual([s.get("fx") for s in plan["shots"]], [["mono", "shake"], None, ["circle"], ["confetti"], None, None])  # confetti once
        self.assertEqual(plan["shots"][3]["sfx"], [{"name": "boom", "at": 0}])
        self.assertNotIn("line", plan["shots"][5])

    def test_what_they_asked_for_wins_and_a_missing_director_stops_nothing(self):
        plan = self.cut_plan(edit={"style": "funny"})
        self.assertEqual(styles.directed(plan, {"style": "human", "shots": []}), "funny")
        plan = self.cut_plan(edit={"style": "funny"})
        self.assertEqual(styles.directed(plan, None), "funny")
        plan = self.cut_plan()
        self.assertEqual((styles.directed(plan, None), "edit" in plan), ("bold", False))
        plan = self.cut_plan(format="lesson", presentation="screens")
        self.assertEqual(styles.directed(plan, {"shots": [{"n": 3, "enter": "spin", "fx": ["shake", "arrow"]}]}), "tutorial")
        self.assertEqual((plan["shots"][2]["enter"], plan["shots"][2]["fx"]), ("cut", ["arrow"]))  # a film that is read stays calm

    def test_the_guides_and_the_code_know_the_same_names(self):
        guide, writer = (jobs.PACK / "edit.md").read_text(), (jobs.PACK / "film.md").read_text()
        for n in styles.STYLES:
            self.assertIn(f"`{n}`", guide)
            self.assertIn(f"`{n}`", writer)
        for n in styles.ART:
            self.assertIn(f"`{n}`", writer)
            self.assertLessEqual(len(styles.ART[n]), 300)  # read again it must stay the same words, or a fix draws the whole film new
        self.assertEqual(set(styles.KNOWN), set(edit.ENTER))

    def test_another_look_is_a_fix_that_draws_nothing(self):
        plan = json.loads(json.dumps(self.plan()))
        plan |= {"missing": plan.get("missing", []), "needs": []}
        found = film.fix(plan, {**plan, "edit": {"style": "terminal"}}, "make it look like a terminal")
        self.assertEqual((found["whole"], found["scenes"]), (["the look"], []))
        self.assertEqual(found["shots"], [s["n"] for s in plan["shots"]])  # the Judge looks at all of it

    def test_big_words_fit_also_when_the_longest_word_comes_last(self):
        from PIL import ImageFont
        for face in {styles.of({"edit": {"style": n}})["font"] for n in styles.STYLES}:
            rows, size = edit.fit("41 refunds", 928, 440, 90, 3, face)
            font = ImageFont.truetype(str(face), size)
            self.assertLessEqual(max(font.getlength(r) for r in rows), 928, face.name)

    def test_a_lost_job_is_forgotten_and_one_part_is_made_once(self):
        out = self.home / "p.png"
        out.with_name("p.png.job").write_text("gone")
        with mock.patch.object(filmkit.time, "sleep"), mock.patch.object(filmkit, "call", side_effect=RuntimeError("flows/image/gone 404 no")):
            self.assertRaises(RuntimeError, filmkit.fetch, "flows/image", {}, out)
        self.assertFalse(out.with_name("p.png.job").exists())
        from concurrent.futures import ThreadPoolExecutor
        import base64, time
        made = []

        def call(*a, **k):
            made.append(1)
            time.sleep(0.1)
            return {"audio_base64": base64.b64encode(b"\0" * 960).decode(), "alignment": {}}
        with mock.patch.object(filmkit, "call", call), ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda _: filmkit.speak("Nice.", "", "v1", self.home), range(3)))
        self.assertEqual(len(made), 1)

    def test_a_flat_bar_along_an_edge_is_cut_off(self):
        from PIL import Image
        real = Image.effect_noise((320, 180), 90).convert("RGB")
        for box, colour in (((0, 150, 320, 180), "white"), ((0, 0, 320, 40), "black"), ((0, 0, 30, 180), "black"), ((290, 0, 320, 180), "white")):
            img = real.copy()
            img.paste(colour, box)
            img.save(self.home / "bar.png")
            filmkit.whole(self.home / "bar.png")
            with Image.open(self.home / "bar.png") as done:
                self.assertEqual(done.size, (320, 180))
                self.assertFalse(any(filmkit.strip(done.transpose(turn) if turn is not None else done) for turn in (None, 2, 3, 4)))
        real.save(self.home / "fine.png")
        before = (self.home / "fine.png").read_bytes()
        filmkit.whole(self.home / "fine.png")
        self.assertEqual((self.home / "fine.png").read_bytes(), before)

    def test_nonsense_subtitles_in_a_talking_shot_are_noticed(self):
        from PIL import Image, ImageDraw
        still = self.home / "still.png"
        Image.new("RGB", (640, 360), (30, 40, 60)).save(still)
        said = Image.open(still)
        ImageDraw.Draw(said).text((200, 320), "ROL PRAT ISADEER TIPS", fill="white", font_size=26)
        said.save(self.home / "said.png")
        for name, bad in (("still", False), ("said", True)):
            clip = self.home / f"{name}.mp4"
            edit.ff("-loop", "1", "-i", str(self.home / f"{name}.png"), "-t", "1", "-r", "10", "-pix_fmt", "yuv420p", str(clip))
            self.assertEqual(filmkit.written(clip, still) >= filmkit.WRITING, bad)
        made = []
        with mock.patch.object(filmkit, "fetch", lambda path, body, out: made.append(out)), mock.patch.object(filmkit, "inline", str), mock.patch.object(filmkit, "written", side_effect=[0.05, 0.0]):
            self.assertEqual(filmkit.moving(self.plan(), {**self.plan()["shots"][1]}, still, self.home / "v.wav", self.home), made[1])
        self.assertEqual(len(set(made)), 2)

    def test_a_recording_slows_down_when_the_voice_takes_longer(self):
        plan = self.plan(shots=[{"kind": "screen", "seconds": 4, "file": "screens/experiment-race.mp4", "speed": 0.5, "from_second": 4.8, "tell": "Race", "who": "Kabir", "line": "What a shot."}] * 2)
        shots = filmkit.timeline(plan, {1: {"clip": "r.mp4", "voice": "v", "words": [("shot", 0, 7.58)]}, 2: {"clip": "r.mp4"}})
        self.assertAlmostEqual(shots[0]["dur"] * shots[0]["speed"], 2.0, places=1)  # the same part of the recording
        self.assertEqual(shots[1]["speed"], 0.5)

    def test_no_word_is_left_alone_on_the_screen(self):
        words = [(w, i * 0.3, i * 0.3 + 0.25) for i, w in enumerate("It never checks if you're a member.".split())]
        self.assertEqual([len(g) for g in edit.groups(words, 6)], [3, 4])

    def test_two_voices_never_overlap_when_a_clip_failed(self):
        plan = self.plan(shots=[PLAN["shots"][1]] * 2)
        words = [("I", 0, 0.94)]
        a, b = filmkit.timeline(plan, {1: {"clip": "c.mp4", "voice": "v", "words": words}, 2: {"clip": None, "voice": "v", "words": words}})
        self.assertGreater(b["at"] + b["lead"], a["at"] + a["lead"] + 0.94)

    def test_only_listed_teammates_are_drawn_after_a_photo(self):
        plan = self.plan(cast=[{"name": "Shyam", "person": "shyam", "looks": "a clown"}, {"name": "Boss", "person": "ceo", "looks": "tall"}])
        self.assertEqual([(c["person"], c["looks"], c["voice"]) for c in plan["cast"]], [("shyam", "headphones", "shyam"), ("", "tall", "")])

    def test_a_real_screen_and_where_the_camera_goes(self):
        (self.home / "inputs").mkdir()
        (self.home / "inputs" / "a.png").write_bytes(b"x")
        shot = {"kind": "screen", "seconds": 3, "tell": "The page", "file": "inputs/a.png", "cursor": "kabir",
                "look": [[0.1, 0.1, 0.2, 0.1], [2, 0, 1, 1], "no such place", [0.9, 0.9, 0.5, 0.05]]}
        got = self.plan(shots=[shot] * 2)["shots"][0]
        self.assertEqual((got["kind"], got["cursor"], got["look"][0]), ("screen", "Kabir", [0.1, 0.1, 0.2, 0.1]))
        self.assertEqual(len(got["look"]), 2)
        self.assertLessEqual(got["look"][1][0] + got["look"][1][2], 1)
        for bad in ("../a.png", "inputs/../voices.json", "/etc/passwd", "screens/../film.md"):
            self.assertEqual(self.plan(shots=[{**shot, "file": bad}] * 2)["shots"][0]["kind"], "action")

    def test_a_score_is_only_two_real_counts(self):
        card = lambda s: {"kind": "card", "seconds": 2, "text": "Proven", "score": s}
        self.assertEqual(self.plan(shots=[card({"before": "4 of 13", "after": "13/13"})] * 2)["shots"][0]["score"]["after"], "13/13")
        self.assertIsNone(self.plan(shots=[card({"before": "bad", "after": "100%"})] * 2)["shots"][0]["score"])

    def test_the_longest_plan_still_fits_in_one_slack_message(self):
        plan = self.plan(shots=[{**PLAN["shots"][0], "seconds": 1.2, "scene": "", "tell": "x" * 600}] * 40)
        _, blocks = film.plan_card(plan, "U1|film:1")
        self.assertLessEqual(len(blocks), 50)
        self.assertEqual(blocks[-1]["type"], "actions")
        self.assertTrue(all(len(b["text"]["text"]) <= 3000 for b in blocks if b.get("text")))

    def test_big_words_get_room_above_the_heads(self):
        plan = self.plan()
        self.assertIn("top third", filmkit.shot_prompt(plan, plan["shots"][0]))
        self.assertNotIn("top third", filmkit.shot_prompt(plan, plan["shots"][1]))

    def test_nothing_is_made_until_the_owner_presses_once(self):
        self.ask()
        self.assertEqual(self.bot.films.qsize(), 0)
        press = click(self.slack, film.MAKE)
        film.on_press(self.bot, {**press, "user": {"id": "U2"}})
        self.assertEqual(self.bot.films.qsize(), 0)
        film.on_press(self.bot, press)
        film.on_press(self.bot, press)
        self.assertEqual([j.kind for j in list(self.bot.films.queue)], ["film"])
        self.assertIn("Already on it.", self.whispers)

    def updates(self):
        return [kw for kind, kw in self.slack.calls if kind == "update"]

    def test_only_the_newest_question_keeps_its_buttons(self):
        self.ask()
        job = jobs.Job(channel="C1", thread="100.1", user="U1", text="")
        folder = film.folder_of(self.home, job)
        before = len(self.updates())
        film.post(self.bot, job.channel, job.thread, folder, film.newest(folder), "Make it?", [film.buttons("U1|film:1")])
        changed = self.updates()[before:]
        self.assertEqual(len(changed), 1)  # the plan stays readable, without buttons
        self.assertGreater(len(changed[0]["blocks"]), 2)
        self.assertNotIn("actions", [b["type"] for b in changed[0]["blocks"]])
        film.post(self.bot, job.channel, job.thread, folder, film.newest(folder), "Again?", [film.buttons("U1|film:1")])
        self.assertEqual(len(self.updates()) - before, 2)  # a message without buttons is left alone
        self.ask("<@UBOT> make shot 2 shorter", ts="100.2")
        self.assertIn("replaced by plan", self.updates()[-1]["text"])

    def test_a_small_change_shows_only_what_changed(self):
        plan = {**PLAN, "shots": PLAN["shots"][:2] + [{**PLAN["shots"][2], "scene": "The page"}, {"seconds": 3, "kind": "end", "scene": "The end", "text": "Done."}]}
        self.bot = app.Bot(self.slack, self.home, planner(plan))
        self.ask()
        new = json.loads(json.dumps(plan))
        new["shots"][2]["tell"] = "The camera stays on the cause"
        self.bot.runner = planner(new)
        before = len(self.updates())
        self.ask("<@UBOT> the zoom misses the cause", ts="100.2")
        text = json.dumps([kw for kind, kw in self.slack.calls if kind == "post"][-1]["blocks"])
        self.assertIn("The camera stays on the cause", text)
        self.assertNotIn("I only changed one", text)  # what did not change is not told again
        self.assertEqual(buttons(self.slack)[-2:], ["Make it", "Change"])
        first = self.updates()[before:][-1]
        self.assertIn("I only changed one", json.dumps(first["blocks"]))  # the whole plan stays, without its buttons
        self.assertNotIn("actions", [b["type"] for b in first["blocks"]])

    def test_a_crash_offers_the_button_it_talks_about(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        with mock.patch.object(filmkit, "make", side_effect=ValueError("boom")), mock.patch.object(film.log, "exception"):
            film.work(self.bot, self.bot.films.get(timeout=5))
        self.assertIn("Make it", buttons(self.slack))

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
        out = self.home / "f.mp4"
        out.write_bytes(b"film")
        with mock.patch.object(filmkit, "make", return_value={"film": out, "sound": out, "shots": [], "stills": [2], "wrong": ["nobody is heard at 3.0 s"]}), mock.patch.object(crew, "judge", return_value=[]):
            film.work(self.bot, self.bot.films.get(timeout=5))
        self.assertEqual([kw for kind, kw in self.slack.calls if kind == "upload"][-1]["file_uploads"][0]["filename"], "be-nicer.mp4")
        self.assertEqual(buttons(self.slack)[-4:], ["Approve", "\U0001F44D Like", "\U0001F44E Dislike", "Give feedback"])
        self.assertIn("nobody is heard at 3.0 s", [kw for kind, kw in self.slack.calls if kind == "post"][-1]["text"])
        self.assertIn("Shot 2 is a still", [kw for kind, kw in self.slack.calls if kind == "post"][-1]["text"])
        self.bot.on_feedback(click(self.slack, feedback.BAD))
        self.assertIn("Weak story", buttons(self.slack))
        self.assertEqual(list(self.bot.pending_dir().glob("*film*")), [])

    def test_a_failure_says_so_and_can_be_pressed_again(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        with mock.patch.object(filmkit, "make", side_effect=filmkit.Trouble("The voices didn't answer.")):
            film.work(self.bot, self.bot.films.get(timeout=5))
        film.on_press(self.bot, click(self.slack, film.MAKE))
        self.assertEqual(self.bot.films.qsize(), 1)

    def test_a_film_waits_in_its_own_line_after_a_restart(self):
        self.ask()
        film.on_press(self.bot, click(self.slack, film.MAKE))
        again = app.Bot(self.slack, self.home, planner())
        again.resume()
        self.assertEqual((again.queue.qsize(), again.films.qsize()), (0, 1))

    def test_the_voice_decides_how_long_a_talking_shot_is(self):
        plan = self.plan()
        words = [("I", 0, 0.2), ("changed", 0.3, 0.9), ("one", 1.6, 1.9), ("line", 2.0, 3.8)]
        parts = {1: {"still": "a", "clip": None}, 2: {"still": "b", "clip": "c.mp4", "voice": "v.wav", "words": words}, 3: {"still": "d", "clip": None}}
        shots = filmkit.timeline(plan, parts)
        self.assertEqual(shots[0]["dur"], 2.5)
        self.assertAlmostEqual(shots[1]["dur"], 4.08, places=1)
        self.assertAlmostEqual(shots[1]["cut"], 2.0, places=1)  # goes closer on a word, not between them
        self.assertAlmostEqual(shots[2]["at"], shots[0]["dur"] + shots[1]["dur"])


    def shots(self):
        """A film with every kind of shot, ready to be cut."""
        from PIL import Image
        inputs = self.home / "inputs"
        inputs.mkdir(exist_ok=True)
        Image.new("RGB", (1600, 1000), "white").save(inputs / "a.png")
        Image.new("RGB", (640, 360), "navy").save(self.home / "s.png")
        plan = self.plan(cast=[{"name": "Shyam", "person": "shyam", "role": "Engineer"}], shots=[
            {"kind": "card", "seconds": 1, "text": "3:07 AM", "tone": "alarm"},
            {"kind": "action", "seconds": 2, "tell": "Rain", "text": "<b>", "enter": "whip"},
            {"kind": "screen", "seconds": 4, "tell": "The page", "file": "inputs/a.png", "look": [[0.1, 0.2, 0.2, 0.05]], "cursor": "Shyam", "click": True, "enter": "push", "who": "Shyam", "line": "Same bug again."},
            {"kind": "card", "seconds": 2.5, "score": {"before": "4 of 13", "after": "13 of 13"}, "music": "off"},
            {"kind": "end", "seconds": 3, "text": "It's live."}])
        still = {"still": self.home / "s.png"}
        words = [("Same", 0, 0.3), ("bug", 0.35, 0.6), ("again.", 0.65, 1.1)]
        parts = {2: still, 3: {"still": inputs / "a.png", "size": edit.size(inputs / "a.png"), "voice": "v.wav", "words": words}}
        return plan, filmkit.timeline(plan, parts)

    def test_the_cut_holds_every_shot_and_no_plan_text_becomes_code(self):
        plan, shots = self.shots()
        scenes, cues = edit.compose(plan, shots)
        html = "".join((edit.page(p, self.home / "edit") / "index.html").read_text() for p in scenes)
        for part in ("Same bug again.", "&lt;b&gt;", "neatlogs.com", 'id="c0"', 'data-composition-id="main"'):
            self.assertIn(part, html)
        self.assertNotIn("<b></", html.replace("<b style", ""))
        self.assertEqual({c for c, _ in cues}, {"hit", "whoosh", "click", "tick", "win", "riser"})
        self.assertTrue(all(0 <= at < sum(s["dur"] for s in shots) for _, at in cues))
        click_at = next(at for c, at in cues if c == "click")
        self.assertTrue(shots[2]["at"] < click_at < shots[2]["at"] + shots[2]["dur"])

    def test_words_break_into_lines_that_fit(self):
        from PIL import ImageFont
        rows, size = edit.fit("The fastest path from failure to fix", 1600, 330, 90, 2)
        font = ImageFont.truetype(str(edit.FONT), size)
        self.assertEqual(" ".join(rows), "The fastest path from failure to fix")
        self.assertTrue(all(font.getlength(r) <= 1650 for r in rows))


if __name__ == "__main__":
    unittest.main()
