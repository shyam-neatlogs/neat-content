"""The blind test: three unlabelled versions per brief, a hidden key, picks scored per arm, and
numbers measured against the person's real posts."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "library"))
sys.path.insert(0, str(ROOT))
import blindtest  # noqa: E402

ITEMS = [{"id": f"p{i}", "platform": "x", "brief": f"brief {i}", "real": f"real post {i}",
          "plain": f"Plain {i}.", "pasted": f"pasted {i}", "engine": f"engine {i}"} for i in range(1, 5)]


class BlindTestTests(unittest.TestCase):
    def test_post_text_comes_from_the_draft_file_or_the_first_code_block(self):
        self.assertEqual(blindtest.post_text({"x": "one\n---\ntwo"}, "x", "ignored"), "one")
        self.assertEqual(blindtest.post_text({}, "x", "Here:\n```\nfrom the reply\n```\nnote"), "from the reply")
        self.assertEqual(blindtest.post_text({}, "x", "no draft at all"), "")

    def test_sheet_hides_the_arms_and_the_key_maps_them_back(self):
        sheet, key = blindtest.sheet(ITEMS, seed=7)
        for word in ("plain", "pasted", "engine", "real post"):
            self.assertNotIn(word + " 1", sheet.replace("Plain 1.", "").replace("pasted 1", "").replace("engine 1", ""))
        self.assertNotIn("Arm", sheet)
        self.assertEqual(sorted(key["1"].values()), ["engine", "pasted", "plain"])
        orders = {tuple(key[str(n)][k] for k in "ABC") for n in range(1, 5)}
        self.assertGreater(len(orders), 1)  # the order changes from brief to brief
        self.assertEqual(blindtest.sheet(ITEMS, seed=7)[1], key)  # and is repeatable

    def test_picks_are_scored_per_arm(self):
        _, key = blindtest.sheet(ITEMS, seed=7)
        letter = lambda n, arm: next(k for k, v in key[str(n)].items() if v == arm)
        picks = f"{letter(1, 'engine')}{letter(2, 'engine')}{letter(3, 'plain')}-"
        score = blindtest.score(key, picks)
        self.assertEqual((score["engine"], score["plain"], score["pasted"], score["none"]), (2, 1, 0, 1))
        with self.assertRaises(ValueError):
            blindtest.score(key, "AB")  # one pick per brief

    def test_measured_table_compares_each_arm_with_the_real_posts(self):
        table = blindtest.measured(ITEMS, lint_rules={})
        self.assertEqual(table["real"]["starts_lowercase_pct"], 100)
        self.assertEqual(table["plain"]["starts_lowercase_pct"], 0)
        self.assertEqual(table["plain"]["no_final_punctuation_pct"], 0)
        self.assertEqual(table["engine"]["drafts"], 4)

    def test_a_post_with_nothing_to_brief_is_not_a_test_item(self):
        self.assertFalse(blindtest.usable("https://x.com/i/article/2133236961968345088"))
        self.assertFalse(blindtest.usable("goated team \U0001F410"))
        self.assertTrue(blindtest.usable("evals slow you down in the short run and speed you up in the long run"))

    def test_five_pasted_posts_are_the_newest_originals(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "samples" / "x"
            folder.mkdir(parents=True)
            for i in range(1, 8):
                (folder / f"2026-12-0{i}-{i}.md").write_text(f"---\nkind: orig\ndate: 2026-12-0{i}\n---\npost {i}\n")
            (folder / "2026-12-09-9.md").write_text("---\nkind: reply\ndate: 2026-12-09\n---\na reply\n")
            self.assertEqual(blindtest.newest(Path(tmp), "x", 5), [f"post {i}" for i in (7, 6, 5, 4, 3)])


if __name__ == "__main__":
    unittest.main()
