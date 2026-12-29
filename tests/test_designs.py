import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "library"))
import designs  # noqa: E402


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        designs.main(list(argv))
    return buf.getvalue()


class DesignsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        designs.LIB = root / "library"
        self.work = root / "work"
        self.work.mkdir()
        (self.work / "design.facet").write_bytes(b"v1")
        (self.work / "p.png").write_bytes(b"png")
        os.environ.update(DESIGNBOT_CHANNEL="C1", DESIGNBOT_THREAD="100.1", DESIGNBOT_ASK="draw a 2x2 of button states")

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_find_checkout_and_versions(self):
        f = str(self.work / "design.facet")
        self.assertIn("Saved button-states-2x2 v1",
                      run("save", "button-states-2x2", "--file", f, "--title", "Button states",
                          "--tags", "Buttons,States", "--preview", str(self.work / "p.png")))
        os.environ["DESIGNBOT_ASK"] = "a pricing card with three tiers"
        run("save", "pricing-card", "--file", f, "--title", "Pricing card")
        found = run("find", "button", "hover").splitlines()
        self.assertTrue(found[0].startswith("button-states-2x2"))
        self.assertNotIn("pricing-card", "\n".join(found))
        (self.work / "design.facet").write_bytes(b"v2")
        self.assertIn("v2", run("save", "button-states-2x2", "--file", f, "--note", "darker primary"))
        folder = designs.LIB / "button-states-2x2"
        self.assertEqual((folder / "versions/1.facet").read_bytes(), b"v1")
        self.assertEqual((folder / "design.facet").read_bytes(), b"v2")
        meta = json.loads((folder / "meta.json").read_text())
        self.assertEqual(meta["tags"], ["buttons", "states"])
        self.assertEqual(meta["history"][0]["thread"], "100.1")
        out = self.work / "again" / "design.facet"
        self.assertIn("v2", run("checkout", "button-states-2x2", "--to", str(out)))
        self.assertEqual(out.read_bytes(), b"v2")
        self.assertTrue(run("list").startswith("button-states-2x2"))

    def test_guards(self):
        f = str(self.work / "design.facet")
        with self.assertRaises(SystemExit):
            run("save", "Bad Slug", "--file", f, "--title", "x")
        with self.assertRaises(SystemExit):
            run("save", "new-one", "--file", f)  # new design needs a title
        with self.assertRaises(SystemExit):
            run("save", "png-one", "--file", str(self.work / "p.png"), "--title", "x")
        with self.assertRaises(SystemExit):
            run("show", "missing")
        self.assertIn("empty", run("list"))


if __name__ == "__main__":
    unittest.main()
