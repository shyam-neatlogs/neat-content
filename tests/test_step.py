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
    def test_hook_requires_step_for_work_but_not_looks(self):
        self.assertEqual(hook("ls work && cat work/a.json | head")[0], 0)
        self.assertEqual(hook('step --macro a --meso b --micro c -- facet --doc x.facet --headless build @b.json')[0], 0)
        code, err = hook("facet --doc x.facet --headless build @b.json")
        self.assertEqual(code, 2)
        self.assertIn("step --macro", err)
        self.assertEqual(hook("ls && python3 work/make.py")[0], 2)
        self.assertEqual(hook('echo hi; step --macro a --meso b --micro c -- lint --platform x work/x.md')[0], 0)
        self.assertEqual(hook("FOO=1 python3 x.py")[0], 2)

    def test_hook_refuses_secrets_even_through_step(self):
        for command in ("cat ~/.config/secrets/neat-content/slack.env", "cat ~/.ssh/id_ed25519",
                        'step --macro a --meso b --micro c -- sh -c "echo $SLACK_BOT_TOKEN"',
                        "grep KEY .env", "security find-generic-password -s x -w"):
            self.assertEqual(hook(command)[0], 2, command)

    def test_hook_lets_ordinary_words_through(self):
        ok = 'step --macro "Write a post about token costs and secret sauce" --meso "Draft" --micro "Check the password reset copy" -- lint out/1/post.md'
        self.assertEqual(hook(ok)[0], 0)
        self.assertEqual(hook("cat pack/environment.md")[0], 0)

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
