"""Film decisions at the Slack, media and editor boundaries. No provider calls."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PIL import Image, ImageDraw, ImageFont

from neatcontent import edit, film, filmkit, people


class Direction(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        people.add(self.home, "sam", "Sam", "U1", "headphones")
        self.voices = {"sam": {"voice_id": "one", "agreement": "yes"}, "man": {"voice_id": "stock"}}
        self.doc = dict(format="team", presentation="badges", audio="voice", audience="Engineers on X",
                        script_mode="exact", cast=[dict(name="Sam", person="sam")], shots=[
                            dict(kind="screen", file="screens/experiment-proven.jpg", look=["proof"],
                                 label="Hidden cases", headline="Four still fail", who="Sam", line="No, bhai.", seconds=3),
                            dict(kind="end", seconds=3)])

    def plan(self):
        path = self.home / "test.json"
        path.write_text(json.dumps(self.doc))
        return film.read(path, self.voices, self.home, people.known(self.home))

    def test_plan_and_revisions(self):
        p = self.plan()
        card = str(film.plan_card(p, "value"))
        for label in ("Engineers on X", "Four still fail", "Hidden cases", "badges", "exact", "experiment-proven.jpg"):
            self.assertIn(label, card)
        self.doc = film.changed(p, {"film": {"presentation": "screens"}})
        new = self.plan()
        self.assertIsNone(film.fix(p, new, "remove the faces"))
        self.assertIsNone(film.changes(p, new))
        self.assertEqual(new["presentation"], "screens")
        self.assertEqual(new["shots"][0]["line"], "No, bhai.")

    def test_unknown_speaker_is_never_cast_zero(self):
        self.doc["shots"][0]["who"] = "Other"
        p = self.plan()
        self.assertNotEqual(p["shots"][0]["who"], "Sam")
        self.assertTrue(p["needs"])

    def test_screen_plan_cannot_order_drawings(self):
        self.doc["shots"][0].update(kind="talk", see="Face")
        self.assertTrue(self.plan()["needs"])

    def test_no_borrowed_or_revoked_voice_before_any_media(self):
        faces = people.Faces(SimpleNamespace(home=self.home, client=Mock()))
        plan = self.plan()
        for mode in ("missing", "wrong", "revoked"):
            voices = dict(self.voices)
            if mode == "missing":
                del voices["sam"]
            if mode == "wrong":
                plan["cast"][0]["voice"] = "man"
            if mode == "revoked":
                plan["cast"][0]["voice"] = "sam"
                people.drop(self.home, "U1")
            with self.subTest(mode=mode), patch.object(filmkit, "speak") as speak, patch.object(edit, "cut") as cut:
                with self.assertRaisesRegex(filmkit.Trouble, "Sam"):
                    filmkit.make(plan, self.home, self.home, voices, 1, Mock(), faces)
                speak.assert_not_called()
                cut.assert_not_called()

    def test_keep_short_phrases_together(self):
        words = [("No,", 0, .15), ("bhai.", .16, .52)]
        self.assertEqual(edit.groups(words), [words])

    def test_silent_cut_requires_no_speech_art_or_sound_call(self):
        self.doc["audio"] = "captions"
        p = self.plan()
        faces = people.Faces(SimpleNamespace(home=self.home, client=Mock()))
        with patch.object(filmkit, "call", side_effect=AssertionError) as api, patch.object(filmkit, "characters") as art, \
                patch.object(edit, "cut") as cut, patch.object(edit, "mix"), patch.object(edit, "join"), patch.object(edit, "faults", return_value=[]):
            filmkit.make(p, self.home, self.home, {}, 1, Mock(), faces)
            api.assert_not_called()
            art.assert_not_called()
            html = "".join(cut.call_args.args[0][0]["body"])
            self.assertIn("No, bhai.", html)
            self.assertIn("Four still fail", html)
            self.assertIn("Sam", html)
            self.assertEqual(html.count("clip cap "), 1)
            faces.client.users_info.assert_not_called()

    def test_still_crop_tracks_whole_words_without_losing_the_speaker_or_captions(self):
        self.doc["audio"] = "captions"
        faces = people.Faces(SimpleNamespace(home=self.home, client=Mock()))
        for ratio in ("16:9", "9:16"):
            self.doc["ratio"] = ratio
            plan = self.plan()
            shot = plan["shots"][0]
            screen = film.screen(shot["file"], None)
            expected = edit.whole_words(screen, shot["look"])
            self.assertNotEqual(expected, shot["look"])
            with patch.object(edit, "cut") as cut, patch.object(edit, "mix"), patch.object(edit, "join"), \
                    patch.object(edit, "faults", return_value=[]):
                result = filmkit.make(plan, self.home, self.home, {}, 1, Mock(), faces)
            made = result["shots"][0]
            self.assertEqual(made["look"], expected)
            self.assertTrue(made["snug"])
            self.assertNotEqual(shot["look"], expected)
            first = cut.call_args.args[0][0]
            self.assertIn("Sam", "".join(first["body"]))
            self.assertIn("No, bhai.", "".join(first["body"]))
            x, y, width, height = first["data"][0]["page"]["rest"]["box"]
            self.assertAlmostEqual(width, made["size"][0] * expected[0][2])

    def test_overlays_on_generated_footage_only(self):
        base = Image.new("RGB", (640, 360), "#1a2030")
        still = self.home / "base.png"
        base.save(still)
        font = ImageFont.truetype(str(edit.FONT), 27)
        for tag in ("brief", "grey", "top", "square", "clean"):
            marked = base.copy()
            draw = ImageDraw.Draw(marked)
            if tag == "square":
                draw.rectangle((220, 270, 290, 340), fill="white")
            elif tag != "clean":
                draw.text((145, 22 if tag == "top" else 277), "STRAY WORDS ON SCREEN", font=font,
                          fill="#b0b0b0" if tag == "grey" else "white")
            clip = self.home / f"{tag}.mp4"
            frames = [(base if tag == "brief" and i not in range(9, 13) else marked).tobytes() for i in range(24)]
            subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "640x360",
                            "-r", "24", "-i", "-", "-pix_fmt", "yuv420p", str(clip)], input=b"".join(frames), check=True)
            with self.subTest(tag=tag):
                self.assertEqual(filmkit.written(clip, still) >= filmkit.WRITING, tag not in ("square", "clean"))

    def test_only_cast_can_approve_and_the_approval_expires(self):
        from neatcontent import feedback, jobs
        bot = Mock(home=self.home)
        (self.home / "voices.json").write_text(json.dumps(self.voices))
        folder = film.folder_of(self.home, jobs.Job(user="U2", thread="1", channel="C1", text=""))
        folder.mkdir(parents=True)
        plan = self.plan()
        (folder / "plan-1.json").write_text(json.dumps(plan))
        def press(user, button):
            film.on_press(bot, {"user": {"id": user}, "channel": {"id": "C1"}, "message": {"thread_ts": "1"},
                                "actions": [{"action_id": button, "value": feedback.draft_value("U2", "film:1")}]})
        with patch.object(filmkit, "ready", return_value=True), patch.object(film, "queue", return_value=0) as queue:
            press("U2", "neatcontent_film_review")
            press("U2", film.MAKE)
            queue.assert_not_called()
            press("U1", "neatcontent_film_review")
            press("U1", "neatcontent_film_decline")
            press("U2", film.MAKE)
            queue.assert_not_called()
            press("U1", "neatcontent_film_review")
            plan["shots"][0]["line"] = "New line."
            (folder / "plan-1.json").write_text(json.dumps(plan))
            press("U2", film.MAKE)
            queue.assert_not_called()
            press("U1", "neatcontent_film_review")
            press("U2", film.MAKE)
            queue.assert_called_once()

    def test_two_rejected_clips_use_clean_still_without_outer_retry(self):
        still = self.home / "still.png"
        Image.new("RGB", (640, 360), "#18252f").save(still)
        shot = dict(self.plan()["shots"][0], kind="talk")
        with patch.object(filmkit, "fetch") as fetch, patch.object(filmkit, "inline", str), \
                patch.object(filmkit, "written", return_value=.01), patch.object(filmkit.time, "sleep"):
            def work(n):
                return filmkit.moving(self.plan(), shot, still, self.home / "v.wav", self.home)
            self.assertEqual(filmkit.gather(work, [1], Mock(), str, "video"), {1: None})
            self.assertEqual(fetch.call_count, 2)

    def test_panel_fits_the_focus_and_holds_the_full_caption(self):
        self.doc.update(audio="captions")
        self.doc["shots"][0].update(line="Return denied. Day forty-six.", look=[[.25,.6,.11,.026]])
        for ratio in ("16:9", "9:16"):
            self.doc["ratio"] = ratio
            p = self.plan()
            source = film.screen(p["shots"][0]["file"], None)
            parts = {1: dict(still=source, size=edit.size(source), words=filmkit.timed_words(p["shots"][0]["line"], 3))}
            rendered, cues = edit.compose(p, filmkit.timeline(p, parts))
            page = rendered[0]["data"][0]["page"]
            self.assertNotIn("click", dict(cues))
            self.assertLess(page.get("height", 1000), 320)
            self.assertEqual("".join(rendered[0]["body"]).count("clip cap "), 1)

    def test_locked_script_must_retain_speakers_and_order(self):
        self.doc["shots"].insert(1, dict(self.doc["shots"][0], line="I would wait."))
        plan = self.plan()
        self.assertTrue(film.left_out(plan, 'Sam: "I would wait."\nSam: "No, bhai."'))
        self.assertTrue(film.left_out(plan, 'Dev: "No, bhai."'))
        self.assertEqual(film.left_out(plan, 'Sam: "No, bhai."\nSam: "I would wait."'), [])

    def test_milestones_are_visible_on_card_and_in_edit(self):
        marks = [{"label": "Standard", "value": 30}, {"label": "Request", "value": 46}, {"label": "Member", "value": 60}]
        self.doc["shots"][0]["milestones"] = marks
        plan = self.plan()
        self.assertIn("Member", str(film.plan_card(plan, "v")))
        source = film.screen(plan["shots"][0]["file"], None)
        parts = {1: dict(still=source, size=edit.size(source))}
        rendered, _ = edit.compose(plan, filmkit.timeline(plan, parts))
        self.assertIn("Member", "".join(rendered[0]["body"]))
        self.doc["shots"][0]["milestones"][0]["value"] = "bad"
        self.assertFalse(self.plan()["shots"][0].get("milestones"))

    def test_a_direction_change_gets_a_full_visual_review(self):
        before = self.plan()
        self.doc["presentation"] = "screens"
        self.assertEqual(film.fresh(before, self.plan()), [1, 2])

    def test_no_anonymous_voice_with_somebody_elses_key(self):
        self.doc["cast"] = [dict(name="Sam", voice="sam")]
        self.assertTrue(self.plan()["needs"])

    def test_invalid_aligned_words_fail_before_cut(self):
        faces = people.Faces(SimpleNamespace(home=self.home, client=Mock()))
        with patch.object(filmkit, "speak", return_value=(self.home / "v.wav", [("No,", 0, .1)])), patch.object(edit, "cut") as cut:
            with self.assertRaisesRegex(filmkit.Trouble, "timing"):
                filmkit.make(self.plan(), self.home, self.home, self.voices, 1, Mock(), faces)
            cut.assert_not_called()

    def test_omitting_brief_cannot_skip_teammate_review(self):
        for k in ("audience", "format", "presentation", "audio", "script_mode"):
            del self.doc[k]
        self.assertIn("Approve my part", str(film.plan_card(self.plan(), "v")))

    def test_captions_only_plan_works_without_paid_media_access(self):
        from neatcontent import feedback, jobs
        bot = Mock(home=self.home)
        folder = film.folder_of(self.home, jobs.Job(user="U2", thread="1", channel="C1", text=""))
        folder.mkdir(parents=True)
        self.doc.update(audio="captions", cast=[dict(name="Narrator", voice="woman")])
        self.doc["shots"][0]["who"] = "Narrator"
        (folder / "plan-1.json").write_text(json.dumps(self.plan()))
        body = {"user": {"id": "U2"}, "channel": {"id": "C1"}, "message": {"thread_ts": "1"},
                "actions": [{"action_id": film.MAKE, "value": feedback.draft_value("U2", "film:1")}]}
        with patch.object(filmkit, "ready", return_value=False), patch.object(film, "queue", return_value=0) as queue:
            film.on_press(bot, body)
            film.on_press(bot, body)
            queue.assert_called_once()

    def test_no_real_likeness_or_voice_substitution(self):
        self.doc["cast"][0]["name"] = "Alex"
        self.doc["shots"][0]["who"] = "Alex"
        self.assertTrue(self.plan()["needs"])

    def test_captions_on_a_card_cannot_repeat_its_title(self):
        self.doc["shots"][0].update(kind="card", text="No, bhai.")
        self.doc["audio"] = "captions"
        plan = self.plan()
        parts = {1: dict(words=filmkit.timed_words("No, bhai.", 3))}
        result, _ = edit.compose(plan, filmkit.timeline(plan, parts))
        self.assertNotIn("clip cap ", "".join(result[0]["body"]))

    def test_delivery_cannot_reuse_a_review_after_voice_change(self):
        (self.home / "voices.json").write_text(json.dumps(self.voices))
        plan = self.plan()
        from neatcontent import direction
        approvals = direction.approvals(plan, self.home, 2, people.known(self.home), self.voices)
        approvals["U1"][1].touch()
        self.assertFalse(film.pending(self.home, self.home, 2, plan))
        self.voices["sam"]["voice_id"] = "new"
        (self.home / "voices.json").write_text(json.dumps(self.voices))
        self.assertTrue(film.pending(self.home, self.home, 2, plan))

    def test_plan_card_never_hides_dialogue_from_reviewers(self):
        self.doc["shots"] = [dict(self.doc["shots"][0], scene="Proof", line=("A" * 260 + str(i)), tell="B" * 210)
                             for i in range(8)]
        p = self.plan()
        blocks = film.plan_card(p, "value")[1]
        self.assertIn(p["shots"][-1]["line"], str(blocks))
        self.assertTrue(all(len(b["text"]["text"]) <= 2900 for b in blocks if "text" in b))

    def test_unresolved_user_spelling_does_not_disappear_on_revision(self):
        self.doc["shots"][0]["who"] = "Other"
        p = self.plan()
        self.doc = film.changed(p, {"film": {"title": "Change"}})
        self.assertNotEqual(self.plan()["shots"][0]["who"], "Sam")

    def test_pending_rejected_still_blocks_video_before_any_voice(self):
        self.doc.update(format="skit", presentation="illustrated")
        self.doc["shots"][0].update(kind="talk", see="Face")
        still = self.home / "still.png"
        picture = Image.new("RGB", (640, 360), "black")
        ImageDraw.Draw(picture).text((100, 190), "INVENTED CAPTION", font=ImageFont.truetype(str(edit.FONT), 29))
        picture.save(still)
        faces = people.Faces(SimpleNamespace(home=self.home, client=Mock()))
        with patch.object(filmkit, "characters", return_value={}), patch.object(filmkit, "picture", return_value=still), \
                patch.object(filmkit, "speak") as speak, patch.object(filmkit, "moving") as moving:
            with self.assertRaisesRegex(filmkit.Trouble, "lettering"):
                filmkit.make(self.plan(), self.home, self.home, self.voices, 1, Mock(), faces)
            speak.assert_not_called()
            moving.assert_not_called()

    def test_new_script_is_shown_in_order_before_rendering(self):
        p = self.plan()
        p["shots"].insert(1, dict(p["shots"][0], line="Unrequested line."))
        self.assertTrue(film.left_out(p, 'Sam: "No, bhai."'))

    def test_invalid_times_and_late_captions_stop_before_render(self):
        faces = people.Faces(SimpleNamespace(home=self.home, client=Mock()))
        for end in (0, float("nan")):
            with self.subTest(end=end), patch.object(filmkit, "speak", return_value=(
                    self.home / "voice.wav", [("No,", 0, .2), ("bhai.", .2, end)])), \
                    patch.object(edit, "cut") as cut, patch.object(edit, "mix"), patch.object(edit, "join"), \
                    patch.object(edit, "faults", return_value=[]):
                with self.assertRaisesRegex(filmkit.Trouble, "timing"):
                    filmkit.make(self.plan(), self.home, self.home, self.voices, 1, Mock(), faces)
                cut.assert_not_called()


def preview():
    """Render the documented fixture through the actual editor, offline, in the film image."""
    from neatcontent import live
    guide = (film.SCREENS.parent / "film.md").read_text()
    doc, _ = json.JSONDecoder().raw_decode(guide.split("## The file", 1)[1].lstrip())
    for number, ratio in enumerate(("16:9", "9:16"), 1):
        folder = Path("/preview")
        path = folder / f"example-{number}.json"
        path.write_text(json.dumps(dict(doc, ratio=ratio)))
        plan = film.read(path, {})
        if not plan or plan["needs"] or plan.get("audio") != "captions":
            raise ValueError("Expected a self-contained captioned example")
        with patch.object(filmkit, "call", side_effect=AssertionError("offline")) as provider:
            result = filmkit.make(plan, folder, folder, {}, number, live.Watch())
            provider.assert_not_called()
        if result["wrong"] or edit.frames(result["film"]) != round(plan["seconds"] * edit.FPS):
            raise ValueError(result["wrong"] or "unexpected frame count")
        print(ratio, result["film"], flush=True)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--preview"]:
        preview()
    else:
        unittest.main()
