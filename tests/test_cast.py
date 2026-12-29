import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

from neatcontent import app, film, filmkit
from tests.test_bot import FakeSlack


class CastTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.slack = FakeSlack()
        self.bot = app.Bot(self.slack, self.home)
        patch = mock.patch.dict(os.environ, NEATCONTENT_ALLOWED_USERS="U1,U2,U3", ELEVENLABS_API_KEY="dummy")
        patch.start()
        self.addCleanup(patch.stop)
        self.config = self.home / "team-film.json"
        self.spec = {
            "title": "Which K?",
            "director": "U1",
            "audio": "captions",
            "world": "Studio",
            "audience": "Private draft for the director",
            "cast": [{"id": "U1", "name": "K One", "group": "A"}, {"id": "U2", "name": "K Two", "group": "B"}],
            "shots": [
                {"seconds": 4, "kind": "action", "players": ["U1"], "see": "K One looks up."},
                {"seconds": 4, "kind": "action", "players": ["U2"], "see": "K Two waves."},
            ],
        }
        self.save()

    def save(self):
        self.config.write_text(json.dumps(self.spec))

    def dm(self, text, user="U1"):
        self.bot.on_message({"user": user, "channel": "D" + user, "ts": "100.2", "channel_type": "im", "text": text})

    def last(self):
        return next(v for k, v in reversed(self.slack.calls) if k == "post")

    def press(self, label, user="U1", card=None, channel=None):
        card = card or self.last()
        button = next(e for block in card["blocks"] for e in block.get("elements", []) if e["text"]["text"] == label)
        film.on_press(
            self.bot,
            {
                "actions": [button],
                "channel": {"id": channel or card["channel"]},
                "user": {"id": user},
                "message": {"thread_ts": card["thread_ts"], "ts": "104.5"},
            },
        )

    def test_private_profile_never_goes_to_writer_or_fetches_without_press(self):
        self.dm("My avatar")
        self.assertTrue(self.bot.queue.empty())
        self.assertIn("Draw my avatar", str(self.last()))
        self.press("Draw my avatar", user="U2")
        self.press("Draw my avatar", channel="C123")
        self.assertTrue(self.bot.films.empty())
        self.press("Draw my avatar")
        self.assertEqual(self.bot.films.qsize(), 1)

    def draw(self, user="U1"):
        self.dm("my avatar", user)
        self.press("Draw my avatar", user)
        self.preview()
        return self.last()

    def preview(self):
        def sheet(key, looks, faces):
            path = faces.folder / "self-fake.png"
            Image.new("RGB", (320, 180), "#234257").save(path)
            return path

        with (
            mock.patch("neatcontent.crew.run", return_value={"looks": "black shirt"}),
            mock.patch("neatcontent.people.Faces.photo", return_value="fake.jpg"),
            mock.patch.object(filmkit, "avatar", side_effect=sheet),
        ):
            film.work(self.bot, self.bot.films.get_nowait())

    def enroll(self, user):
        self.draw(user)
        self.press("Use it", user)

    def test_redraw_rejects_stale_yes_and_does_not_enroll_in_legacy_films(self):
        from neatcontent import people

        old = self.draw()
        self.press("Draw again")
        self.preview()
        latest = self.last()
        self.press("Use it", card=old)
        self.assertFalse(film.casting.record(self.home, "U1").get("sheet"))
        self.press("Use it", card=latest)
        self.assertTrue(film.casting.record(self.home, "U1")["sheet"])
        self.assertEqual(people.known(self.home), {})
        self.dm("my avatar")
        self.press("Remove my avatar")
        self.assertFalse(film.casting.record(self.home, "U1"))

    def test_everyone_reviews_the_current_script_before_render(self):
        self.enroll("U1")
        self.enroll("U2")
        self.dm("team film", "U2")
        old = self.last()
        self.assertIn("K Two waves", str(old))
        self.press("Approve my part", "U2")
        self.dm("team film")
        self.press("Approve my part")
        allowed = self.last()
        self.assertIn("Render private draft", str(allowed))
        self.spec["audience"] = "New audience"
        self.save()
        self.press("Render private draft", card=allowed)
        self.press("Approve my part", "U2", old)
        self.assertTrue(self.bot.films.empty())
        self.dm("team film")
        self.assertNotIn("Render private draft", str(self.last()))

    def test_revoked_while_queued_or_restarted(self):
        for uid in ("U2", "U1"):
            self.enroll(uid)
            self.dm("team film", uid)
            self.press("Approve my part", uid)
        render_card = self.last()
        self.press("Render private draft")
        self.press("Render private draft", card=render_card)
        self.assertEqual(self.bot.films.qsize(), 1)
        self.dm("team film", "U2")
        self.press("Withdraw", "U2")
        with mock.patch.object(filmkit, "make") as make:
            film.work(self.bot, self.bot.films.get_nowait())
            make.assert_not_called()
        self.assertFalse(
            any(i["filename"].endswith(".mp4") for k, v in self.slack.calls if k == "upload" for i in v["file_uploads"])
        )

    def test_compiled_plan_uses_the_approved_files_including_two_similar_names(self):
        from neatcontent import ensemble

        for uid in ("U1", "U2"):
            self.enroll(uid)
        self.spec["shots"].append({"kind": "portrait", "players": ["U1", "U2"], "seconds": 4, "see": "Team portrait"})
        rows = film.casting.readiness(self.home, self.spec)
        folder = self.home / "cut"
        plan, faces, voices = ensemble.compile_plan(self.spec, rows, folder)
        self.assertEqual(len(plan["cast"]), 2)
        self.assertEqual([c["name"] for c in filmkit.in_shot(plan, plan["shots"][1])], ["K Two"])
        self.assertEqual(voices, {})
        self.assertFalse(plan["needs"])
        with mock.patch.object(filmkit, "avatar", side_effect=AssertionError("Do not regenerate")):
            refs = filmkit.characters(plan, folder, faces)
        self.assertEqual(len(set(refs.values())), 2)
        self.assertEqual(plan["shots"][2]["kind"], "screen")

    def test_changed_voice_owner_or_unavailable_proof_blocks_access(self):
        self.spec["audio"] = "voice"
        self.spec["shots"][0].update(speaker="U1", line="One more.")
        self.enroll("U1")
        voice = self.home / "voices.json"
        voice.write_text(json.dumps({"one": {"slack": "U2", "agreement": True, "voice_id": "other"}}))
        self.assertIn("voice", film.casting.readiness(self.home, self.spec)["U1"]["status"])
        voice.write_text(json.dumps({"one": {"slack": "U1", "agreement": True, "voice_id": "ok"}}))
        self.spec["shots"].append(
            {"kind": "screen", "players": [], "seconds": 3, "proof": "demo.mp4", "see": "Show the count"}
        )
        self.assertIn("recording", film.casting.readiness(self.home, self.spec)["U1"]["status"])
        self.spec["shots"][-1]["proof"] = "../secret.mp4"
        with self.assertRaises(ValueError):
            film.casting.readiness(self.home, self.spec)

    def test_withdraw_during_render_blocks_delivery_and_closes_progress(self):
        from neatcontent import live

        for uid in ("U2", "U1"):
            self.enroll(uid)
            self.dm("team film", uid)
            self.press("Approve my part", uid)
        self.press("Render private draft")

        def make(*args):
            self.dm("team film", "U2")
            self.press("Withdraw", "U2")
            return {"film": "private.mp4", "wrong": [], "stills": []}

        with mock.patch("neatcontent.ensemble.make", side_effect=make), mock.patch.object(live, "Message") as progress:
            film.work(self.bot, self.bot.films.get_nowait())
            progress.return_value.finish.assert_called_once()
        self.assertFalse(any("private.mp4" in str(v) for k, v in self.slack.calls if k == "upload"))

    def test_registered_character_may_reuse_own_sheet_but_still_must_review(self):
        folder = self.home / "people"
        folder.mkdir()
        (folder / "people.json").write_text(json.dumps({"first": {"slack": "U1", "name": "K One", "looks": "hat"}}))
        Image.new("RGB", (320, 180)).save(folder / "first-abc.png")
        self.dm("my avatar")
        self.press("Preview existing avatar")
        self.assertIn("Use it", str(self.last()))
        self.assertFalse(film.casting.record(self.home, "U1").get("sheet"))
        self.press("Use it")
        self.assertTrue(film.casting.record(self.home, "U1")["sheet"])
        self.dm("my avatar", "U2")
        self.assertNotIn("Preview existing avatar", str(self.last()))

    def test_director_can_only_render_once_and_only_to_original_dm(self):
        for uid in ("U2", "U1"):
            self.enroll(uid)
            self.dm("team film", uid)
            self.press("Approve my part", uid)
        self.press("Render private draft")
        job = self.bot.films.get_nowait()
        with mock.patch.object(
            filmkit, "make", return_value={"film": "private.mp4", "wrong": [], "stills": []}
        ) as make:
            film.work(self.bot, job)
            film.work(self.bot, job)
            make.assert_called_once()
        media = [v for k, v in self.slack.calls if k == "upload" and "private.mp4" in str(v)]
        self.assertEqual([m["channel"] for m in media], ["DU1"])

    def test_full_cast_can_review_individually_and_compile_in_one_edit(self):
        from neatcontent import ensemble

        ids = [f"U{i + 1}" for i in range(17)]
        os.environ["NEATCONTENT_ALLOWED_USERS"] = ",".join(ids)
        self.spec.update(
            audio="voice",
            cast=[{"id": u, "name": f"Member {i + 1}", "group": i // 6} for i, u in enumerate(ids)],
            shots=[
                dict(
                    kind="action",
                    players=[u],
                    seconds=3,
                    see=f"Member {i + 1} enters",
                    **({"speaker": u, "line": "Here."} if i < 4 else {}),
                )
                for i, u in enumerate(ids)
            ]
            + [
                {"kind": "portrait", "seconds": 6, "players": ids, "see": "Everyone"},
                {"kind": "end", "seconds": 3, "players": [], "see": "End"},
            ],
        )
        self.save()
        (self.home / "voices.json").write_text(
            json.dumps(
                {f"voice{i}": {"slack": u, "voice_id": f"v{i}", "agreement": True} for i, u in enumerate(ids[:4])}
            )
        )
        for user in reversed(ids):
            self.enroll(user)
            self.dm("team film", user)
            if user != "U1":
                self.assertNotIn("Member 1 enters", str(self.last()))
            self.press("Approve my part", user)
        self.press("Render private draft")
        request = self.bot.films.get_nowait()
        with mock.patch.object(filmkit, "make", return_value={"film": "film.mp4", "wrong": [], "stills": []}) as make:
            film.work(self.bot, request)
            make.assert_called_once()
            plan, _, _, voices = make.call_args.args[:4]
            self.assertEqual((len(plan["cast"]), len(voices), plan["seconds"]), (17, 4, 60))
            self.assertEqual([voices[c["voice"]]["slack"] for c in plan["cast"][:4]], ids[:4])
            self.assertEqual(len(filmkit.in_shot(plan, plan["shots"][0])), 1)
        self.spec["shots"][0]["players"] = ids[:7]
        with self.assertRaises(ValueError):
            ensemble.validate(self.spec)

    def test_dm_only_and_unlisted_or_disabled_members_cannot_enroll(self):
        self.dm("My avatar", "U3")
        self.assertNotIn("Draw my avatar", str(self.last()))
        self.dm("my avatar")
        saved = self.last()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U2"
        self.press("Draw my avatar", card=saved)
        self.assertTrue(self.bot.films.empty())
        self.config.unlink()
        self.dm("team film", "U2")
        self.assertEqual(self.bot.queue.qsize(), 1)

    def test_render_does_not_shorten_spoken_team_shot(self):
        shot = {"kind": "talk", "seconds": 4, "n": 1, "who": "K One", "music": "", "see": "K One"}
        parts = {1: {"clip": "clip", "voice": "recording", "words": [("Ready", 0, 1.25)]}}
        result = filmkit.timeline({"ensemble": True, "cast": [], "shots": [shot]}, parts)
        self.assertEqual(result[0]["dur"], 4)

    def test_no_two_people_can_speak_with_one_voice(self):
        self.spec["audio"] = "voice"
        for i, u in enumerate(("U1", "U2")):
            self.enroll(u)
            self.spec["shots"][i].update(speaker=u, line="Ready.")
        (self.home / "voices.json").write_text(
            json.dumps({u: {"slack": u, "voice_id": "same", "agreement": True} for u in ("U1", "U2")})
        )
        with self.assertRaises(ValueError):
            film.casting.readiness(self.home, self.spec)

    def test_caption_only_ignores_personal_audio_and_rejects_invisible_cast(self):
        from neatcontent import ensemble

        self.spec["shots"][0].update(speaker="U1", line="Ready.")
        (self.home / "voices.json").write_text(
            json.dumps({"one": {"voice_id": "mine", "slack": "U1", "agreement": True}})
        )
        self.assertIsNone(film.casting.readiness(self.home, self.spec)["U1"]["voice"])
        self.spec["shots"][0].update(speaker="U2")
        with self.assertRaises(ValueError):
            ensemble.validate(self.spec)

    def test_half_changed_proof_invalidates_earlier_review(self):
        media = self.home / "team-footage"
        media.mkdir()
        (media / "trace.mp4").write_bytes(b"first")
        self.spec["shots"].append(
            {"kind": "screen", "players": [], "seconds": 3, "proof": "trace.mp4", "see": "See the count."}
        )
        self.save()
        self.enroll("U1")
        self.dm("team film")
        before = self.last()
        (media / "trace.mp4").write_bytes(b"second")
        self.press("Approve my part", card=before)
        self.assertNotIn("approval", film.casting.record(self.home, "U1"))

    def test_malformed_cast_and_extra_instructions_fail_closed(self):
        from neatcontent import ensemble

        for change in [
            {"players": ["U9"]},
            {"seconds": 2.1},
            {"line": "a" * 400},
            {"camera": "x" * 130},
            {"kind": "talk"},
            {"kind": "action", "file": "../demo.mp4"},
        ]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                ensemble.validate({**self.spec, "shots": [{**self.spec["shots"][0], **change}, self.spec["shots"][1]]})

    def test_legacy_six_member_cap_is_unchanged(self):
        path = self.home / "plan.json"
        path.write_text(
            json.dumps(
                {"cast": [{"name": f"Alias {n}"} for n in range(12)], "ensemble": True, "shots": self.spec["shots"]}
            )
        )
        result = film.read(path, {})
        self.assertEqual(len(result["cast"]), 6)
        self.assertNotIn("ensemble", result)

    def test_access_removed_after_consent_stops_the_queued_production(self):
        for uid in ("U2", "U1"):
            self.enroll(uid)
            self.dm("team film", uid)
            self.press("Approve my part", uid)
        self.press("Render private draft")
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1"
        with mock.patch.object(filmkit, "make") as make:
            film.work(self.bot, self.bot.films.get_nowait())
            make.assert_not_called()
        self.dm("team film")
        self.assertIn("K Two • needs bot access", str(self.last()))
        self.assertNotIn("Render private draft", str(self.last()))
