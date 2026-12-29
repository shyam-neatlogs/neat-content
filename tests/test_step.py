import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "library"))
sys.path.insert(0, str(ROOT))
import require_step  # noqa: E402
import step  # noqa: E402
from neatcontent import progress  # noqa: E402


def hook(command):
    p = subprocess.run([sys.executable, str(ROOT / "library/require_step.py")],
                       input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}),
                       capture_output=True, text=True)
    return p.returncode, p.stderr


class StepTests(unittest.TestCase):
    def test_hook_lets_ordinary_words_through(self):
        ok = ('step --macro "Write a post about token costs and secret sauce" --meso "Draft" '
              '--micro "Check the password reset copy" -- lint --platform x out/1/post.md')
        self.assertEqual(hook(ok)[0], 0)  # the hook's other cases are in test_lockdown

    def test_step_needs_all_three_intents(self):
        with self.assertRaises(SystemExit):
            step.parse(["--macro", "a", "--meso", "b", "--", "true"])
        with self.assertRaises(SystemExit):
            step.parse(["--macro", "a", "--meso", "b", "--micro", "c"])
        intents, cmd = step.parse(["--macro", "a", "--meso", "b", "--micro", "c", "--", "echo", "hi"])
        self.assertEqual((intents["micro"], cmd), ("c", ["echo", "hi"]))

    def test_step_records_and_progress_renders_the_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.jsonl"
            env = {**os.environ, "NEATCONTENT_PROGRESS": str(path)}
            run = lambda meso, micro, *cmd: subprocess.run(
                [sys.executable, str(ROOT / "library/step.py"), "--macro", "Draw button states",
                 "--meso", meso, "--micro", micro, "--", *cmd], env=env, capture_output=True, text=True)
            ok = run("Build the board", "Build four cells", sys.executable, "-c",
                     "print('Built \"Board\" (column, id 1): 9 layers, every key read.')\nprint('facet: warning: TEXT_TRUNCATED: x')")
            self.assertEqual(ok.returncode, 0)
            self.assertIn("every key read", ok.stdout)
            bad = run("Export", "Export the PNG", sys.executable, "-c", "import sys; print('facet: NOT_FOUND: no layer'); sys.exit(3)")
            self.assertEqual(bad.returncode, 3)
            records = progress.read(path)
            self.assertEqual(len(records), 4)
            macro, steps = progress.tree(records)
            self.assertEqual(macro, "Draw button states")
            self.assertEqual([s["meso"] for s in steps], ["Build the board", "Export"])
            text, blocks = progress.blocks(records, "done", 12)
            body = json.dumps(blocks, ensure_ascii=False)
            self.assertIn("Goal:* Draw button states", body)
            self.assertIn("Step 01 \u00b7 Build the board", body)
            self.assertNotIn("TEXT_TRUNCATED", body); self.assertNotIn("python3", body)
            self.assertIn(":x:", body)
            self.assertNotIn("NOT_FOUND", body)
            self.assertNotIn("print(", body)
            self.assertLessEqual(len(blocks), 50)


if __name__ == "__main__":
    unittest.main()
