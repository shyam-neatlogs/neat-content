"""lint and voice: the two commands the agent runs through `step`, and the persona builder that feeds them."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "library"))
sys.path.insert(0, str(ROOT / "scripts"))
import lint  # noqa: E402
import voice  # noqa: E402
import build_persona  # noqa: E402

RULES = {
    "all": {"rules": [
        {"id": "brand-case", "pattern": r"\bNeatlogs\b", "flags": "", "severity": "error",
         "message": "Write the name in lowercase: neatlogs."},
        {"id": "em-dash", "pattern": "\u2014", "flags": "", "severity": "warn", "message": "No em dash."}]},
    "platforms": {"x": {"max_chars": 280, "max_chars_long": 25000, "rules": [
        {"id": "hashtag", "pattern": r"#\w+", "flags": "", "severity": "warn", "message": "No hashtags on X."}]},
                  "linkedin": {"max_chars": 3000, "rules": []}},
}

X_RAW = """## 2026-12-25 16:36 orig v333 l6 r0 rt0 b1 [] 111 
newest post about hiring a CRO
## 2026-12-24 08:01 orig v208 l2 r1 rt0 b1 [] 222 
\u201cjust point claude at your traces\u201d is great advice if you have 40 traces
## 2026-12-24 05:15 quote v188 l1 r0 rt0 b2 [] 333 
or you can just use neatlogs :)
  >>Q @someone: 'a long quoted post about evals'
## 2026-12-20 10:00 orig v9000 l400 r1 rt0 b2 [] 444 
building agents is easy

getting them to production is hard
## 2026-12-19 10:00 orig v50 l1 r1 rt0 b2 [] 555 
Delhi air is something else today
"""
LI_RAW = """## 2026-12-25 by ajay yadav l51 c10 s3 img0 vid0 art0 REPOST=False https://www.linkedin.com/posts/a-1
my #1 priority in jan is to find a CRO.
## 2026-12-24 by ajay yadav l148 c23 s0 img1 vid0 art0 REPOST=False https://www.linkedin.com/posts/a-2
I sold my car to buy vegetables.

It was a maroon Alto.
## 2026-12-23 by ajay yadav l5 c0 s0 img0 vid0 art0 REPOST=True https://www.linkedin.com/posts/a-3
someone else's words
"""


class LintTests(unittest.TestCase):
    def test_brand_case_is_an_error(self):
        found = lint.check("We shipped replay in Neatlogs today.", "x", RULES)
        self.assertEqual([(f["severity"], f["id"]) for f in found], [("error", "brand-case")])
        self.assertEqual(lint.check("we shipped replay in neatlogs today", "x", RULES), [])

    def test_platform_rules_only_on_that_platform(self):
        self.assertEqual([f["id"] for f in lint.check("ship it #ai", "x", RULES)], ["hashtag"])
        self.assertEqual(lint.check("ship it #ai", "linkedin", RULES), [])

    def test_length_counts_each_post_and_links_as_23(self):
        long_link = "https://example.com/" + "a" * 400
        self.assertEqual(lint.check("read this " + long_link, "x", RULES), [])
        two = "short one\n---\n" + "word " * 70
        found = lint.check(two, "x", RULES)
        self.assertEqual([(f["id"], f["post"]) for f in found], [("too-long", 2)])
        self.assertIn("280", found[0]["message"])

    def test_person_rules_and_limits_apply(self):
        person = {"limits": {"x": {"max_chars": 25000}},
                  "rules": [{"id": "no-emoji", "pattern": "[\U0001F300-\U0001FAFF]", "flags": "", "severity": "error",
                             "message": "Ajay asked for no emojis."}]}
        found = lint.check("word " * 70 + "\U0001F680", "x", RULES, person)
        self.assertEqual([f["id"] for f in found], ["no-emoji"])

    def test_a_habit_that_is_rare_for_the_person_is_flagged(self):
        """A tic seen in 1 real post in 50 must not show up in every draft: that is parody."""
        person = {"stats": {"text_smiley_pct": 2, "emoji_pct": 40, "hashtag_pct": 0}}
        found = lint.check("we shipped it :) \U0001F680", "x", RULES, person)
        self.assertEqual([(f["severity"], f["id"]) for f in found], [("warn", "rare-for-them")])
        self.assertIn("2%", found[0]["message"])
        self.assertEqual(lint.check("we shipped it", "x", RULES, person), [])
        self.assertEqual(lint.check("we shipped it :)", "x", RULES, {}), [])  # no measurements: nothing to compare

    def test_command_exits_1_on_errors_and_0_on_warnings(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = Path(tmp)
            (pack / "lint.json").write_text(json.dumps(RULES))
            bad, ok = pack / "bad.md", pack / "ok.md"
            bad.write_text("Neatlogs is here")
            ok.write_text("neatlogs is here \u2014 finally")
            env = {**os.environ, "NEATCONTENT_PACK": str(pack)}
            run = lambda f: subprocess.run([sys.executable, str(ROOT / "library/lint.py"), "--platform", "x", str(f)],
                                           capture_output=True, text=True, env=env)
            self.assertEqual(run(bad).returncode, 1)
            self.assertIn("brand-case", run(bad).stdout)
            self.assertEqual(run(ok).returncode, 0)
            self.assertIn("em-dash", run(ok).stdout)


class PersonaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        tmp = Path(self.tmp.name)
        (tmp / "x.txt").write_text(X_RAW)
        (tmp / "li.txt").write_text(LI_RAW)
        self.home = tmp / "home"
        self.folder = build_persona.build(self.home, "U7", "Ajay", x_posts=tmp / "x.txt", linkedin_posts=tmp / "li.txt",
                                          holdout=1, source="public posts")

    def tearDown(self):
        self.tmp.cleanup()

    def test_samples_are_verbatim_with_metadata_and_no_reposts(self):
        files = sorted(p.name for p in (self.folder / "samples" / "x").glob("*.md"))
        self.assertEqual(len(files), 4)  # 5 posts, the newest original is held out
        sample = voice.read_sample(self.folder / "samples" / "x" / "2026-12-20-444.md")
        self.assertEqual(sample["text"], "building agents is easy\n\ngetting them to production is hard")
        self.assertEqual((sample["likes"], sample["kind"], sample["origin"]), (400, "orig", "own"))
        quote = voice.read_sample(self.folder / "samples" / "x" / "2026-12-24-333.md")
        self.assertEqual(quote["text"], "or you can just use neatlogs :)")
        self.assertIn("a long quoted post", quote["quoted"])
        self.assertEqual(len(list((self.folder / "samples" / "linkedin").glob("*.md"))), 1)  # 1 held out, 1 repost dropped

    def test_newest_originals_are_held_out_outside_the_voice_folder(self):
        """Where they are kept. That a run cannot reach that place is the sandbox's job (test_lockdown)."""
        held = list((self.home / "holdout" / "U7" / "x").glob("*.md"))
        self.assertEqual([p.name for p in held], ["2026-12-25-111.md"])
        self.assertFalse((self.folder / "samples" / "x" / "2026-12-25-111.md").exists())
        self.assertNotIn(self.folder, held[0].parents)

    def test_a_rebuild_leaves_no_post_from_the_last_build_behind(self):
        """A post held out now must not stay readable because an earlier build filed it as a sample."""
        tmp = Path(self.tmp.name)
        before = {p.name for p in (self.folder / "samples" / "x").glob("*.md")}
        build_persona.build(self.home, "U7", "Ajay", x_posts=tmp / "x.txt", linkedin_posts=tmp / "li.txt",
                            holdout=2, source="public posts")
        held = {p.name for p in (self.home / "holdout" / "U7" / "x").glob("*.md")}
        kept = {p.name for p in (self.folder / "samples" / "x").glob("*.md")}
        self.assertGreater(len(held), 1)
        self.assertEqual(held & kept, set())
        self.assertLess(len(kept), len(before))
        build_persona.build(self.home, "U7", "Ajay", x_posts=tmp / "x.txt", linkedin_posts=tmp / "li.txt",
                            holdout=1, source="public posts")
        self.assertEqual({p.name for p in (self.home / "holdout" / "U7" / "x").glob("*.md")}, {"2026-12-25-111.md"})

    def test_a_rebuild_keeps_what_the_person_set(self):
        tmp = Path(self.tmp.name)
        profile = json.loads((self.folder / "profile.json").read_text())
        profile.update(consent="given 2026-12-29", limits={"x": {"max_chars": 25000}})
        (self.folder / "profile.json").write_text(json.dumps(profile))
        build_persona.build(self.home, "U7", "Ajay", x_posts=tmp / "x.txt", linkedin_posts=tmp / "li.txt",
                            holdout=1, source="public posts, again")
        after = json.loads((self.folder / "profile.json").read_text())
        self.assertEqual((after["consent"], after["limits"]), ("given 2026-12-29", {"x": {"max_chars": 25000}}))
        self.assertEqual(after["source"], "public posts, again")

    def test_everything_from_the_held_out_days_is_held_out(self):
        """A reply or quote from the same days could carry a held-out post's topic to the writer."""
        tmp = Path(self.tmp.name)
        home = tmp / "home2"
        folder = build_persona.build(home, "U7", "Ajay", x_posts=tmp / "x.txt", linkedin_posts=tmp / "li.txt",
                                     holdout=2, source="public posts")
        kept = sorted(p.name for p in (folder / "samples" / "x").glob("*.md"))
        self.assertEqual(kept, ["2026-12-19-555.md", "2026-12-20-444.md"])  # the 24 Dec quote went with the originals
        self.assertTrue((home / "holdout" / "U7" / "x" / "2026-12-24-333.md").exists())

    def test_stats_are_measured_not_guessed(self):
        stats = json.loads((self.folder / "stats.json").read_text())["x"]["orig"]
        self.assertEqual(stats["posts"], 3)
        self.assertEqual(stats["starts_lowercase_pct"], 67)  # by first letter: a quote mark does not count
        self.assertEqual(stats["no_final_punctuation_pct"], 100)
        self.assertEqual(stats["median_words"], 10)

    def test_profile_records_consent_as_pending(self):
        profile = json.loads((self.folder / "profile.json").read_text())
        self.assertEqual((profile["name"], profile["consent"], profile["status"]), ("Ajay", "pending", "provisional"))

    def test_voice_picks_topic_matches_first_then_best_liked(self):
        picked = voice.pick(self.folder, "x", topic="reading traces with claude", n=2)
        self.assertEqual([s["id"] for s in picked], ["222", "444"])

    def test_rare_topic_words_count_more_than_common_ones(self):
        folder = self.folder / "samples" / "x"
        for i in range(6):  # "traces" is everywhere in this person's posts, "pricing" is rare
            (folder / f"2026-11-0{i + 1}-9{i}.md").write_text(
                f"---\nplatform: x\nkind: orig\ndate: 2026-11-0{i + 1}\nwords: 5\nlikes: {900 + i}\n---\ntraces traces everywhere number {i}\n")
        (folder / "2026-11-09-77.md").write_text(
            "---\nplatform: x\nkind: orig\ndate: 2026-11-09\nwords: 6\nlikes: 1\n---\nour pricing page is a mess\n")
        picked = voice.pick(self.folder, "x", topic="traces and pricing", n=1)
        self.assertEqual(picked[0]["id"], "77")

    def test_a_quote_post_on_the_topic_is_a_sample_too(self):
        picked = voice.pick(self.folder, "x", topic="just use neatlogs", n=3)
        self.assertEqual(picked[0]["id"], "333")
        self.assertEqual({s["kind"] for s in picked[1:]}, {"orig"})  # the fill is originals only

    def test_voice_show_prints_persona_stats_rules_and_samples(self):
        (self.folder / "rules.md").write_text("- Never use emojis.\n")
        text = voice.show(self.folder, "x", topic="", n=2)
        for part in ("Ajay", "Never use emojis", "median", "building agents is easy", "provisional"):
            self.assertIn(part, text)

    def test_voice_without_a_persona_points_to_the_company_voice(self):
        text = voice.show(self.home / "personas" / "U404", "x", topic="", n=2)
        self.assertIn("company voice", text)


if __name__ == "__main__":
    unittest.main()
