"""What a run may do. The shell is the risky tool, so it runs two commands only (voice, lint), always
through step, inside a sandbox that cannot read the home folder and cannot be switched off."""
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

from neatcontent import app, jobs  # noqa: E402
from tests.test_bot import EVENT, FakeSlack  # noqa: E402
from tests.test_content import fake_claude, flag  # noqa: E402

STEP = 'step --macro "Write the post" --meso "Check the draft" --micro "Run the checker" -- '


def hook(command, **more):
    p = subprocess.run([sys.executable, str(ROOT / "library/require_step.py")],
                       input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command, **more}}),
                       capture_output=True, text=True)
    return p.returncode, p.stderr


class HookTests(unittest.TestCase):
    def test_voice_and_lint_run_through_step(self):
        for command in (STEP + 'voice show --platform x --topic "agent evals & cost" --kind orig -n 5',
                        STEP + "voice show --platform linkedin --long",
                        STEP + "lint --platform x work/x.md",
                        STEP + "lint --platform linkedin work/linkedin.md out/2/post.md",
                        'step --micro "Check: length (short)" --macro "Ajay\'s post on evals" --meso "Draft; then check" '
                        "-- lint --platform x work/x.md"):
            self.assertEqual(hook(command), (0, ""), command)

    def test_nothing_else_runs(self):
        for command in ("ls work", "cat work/x.md", "voice show --platform x", "lint --platform x work/x.md",
                        STEP + 'python3 -c "print(1)"', STEP + 'sh -c "ls"', STEP + "cat work/x.md",
                        STEP + "curl https://example.com", STEP + "ln -s /etc/passwd work/x.md",
                        STEP + "voice dump --platform x", STEP + "voice show --platform x --out /tmp/a",
                        STEP + "lint --platform x", STEP + "lint work/x.md", "step -- lint --platform x work/x.md",
                        'step --macro a --meso b -- lint --platform x work/x.md', ""):
            code, err = hook(command)
            self.assertEqual(code, 2, command)
            self.assertIn("step --macro", err)

    def test_no_shell_tricks_around_an_allowed_command(self):
        lint = STEP + "lint --platform x work/x.md"
        for command in ("echo hi; " + lint, lint + "; cat ~/.ssh/id_ed25519", lint + " && ls", lint + " | head",
                        lint + " > out/1/a.md", lint + " < /etc/passwd", "FOO=1 " + lint, lint + " &",
                        STEP + 'voice show --platform x --topic "$(cat /etc/passwd)"',
                        STEP + "voice show --platform x --topic `id`", lint + "\ncat /etc/passwd",
                        STEP + "voice show --platform x --topic a\\ b", "(" + lint + ")", "/bin/step" + lint[4:]):
            self.assertEqual(hook(command)[0], 2, command)

    def test_lint_reads_only_files_inside_the_thread_folder(self):
        for path in ("/etc/passwd", "../C2-1.1/work/x.md", "~/x.md", "work/../../x.md", "{/etc/passwd,}",
                     "work/*.md", "-x", "work/x.md /etc/passwd", "work//x.md", "./work/x.md/.."):
            self.assertEqual(hook(STEP + "lint --platform x " + path)[0], 2, path)

    def test_the_sandbox_off_switch_is_refused(self):
        lint = STEP + "lint --platform x work/x.md"
        self.assertEqual(hook(lint, dangerouslyDisableSandbox=True)[0], 2)
        self.assertEqual(hook(lint, run_in_background=True)[0], 2)
        self.assertEqual(hook(lint, dangerouslyDisableSandbox=False)[0], 0)

    def test_other_tools_are_not_the_hooks_business(self):
        p = subprocess.run([sys.executable, str(ROOT / "library/require_step.py")],
                           input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": "x"}}),
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0)


class RunSettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        os.environ["NEATCONTENT_ALLOWED_USERS"] = "U1, U2"

    def tearDown(self):
        self.tmp.cleanup()

    def run_one(self, env=None, persona=False):
        if persona:
            folder = self.home / "personas" / "U1"
            folder.mkdir(parents=True)
            (folder / "profile.json").write_text("{}")
        runner = fake_claude()
        bot = app.Bot(FakeSlack(), self.home, runner)
        with mock.patch.dict(os.environ, env or {}):
            bot.on_mention(dict(EVENT))
            bot.work_one()
        return runner.seen[0]

    def test_the_shell_cannot_read_the_home_folder_or_other_threads(self):
        call = self.run_one(persona=True)
        box = json.loads(flag(call, "--settings"))["sandbox"]
        self.assertIs(box["enabled"], True)
        self.assertIs(box["allowUnsandboxedCommands"], False)  # no asking to run outside it
        self.assertIs(box["failIfUnavailable"], True)  # no sandbox, no run
        files = box["filesystem"]
        self.assertIn(str(Path.home()), files["denyRead"])
        self.assertIn(str(self.home), files["denyRead"])  # every other thread and every other voice
        persona = str(self.home / "personas" / "U1")
        self.assertEqual(sorted(files["allowRead"]),
                         sorted([str(call["cwd"]), str(jobs.PACK), str(jobs.BIN), str(jobs.LIBRARY), persona]))
        for locked in (str(jobs.PACK), str(jobs.BIN), str(jobs.LIBRARY), persona):
            self.assertIn(locked, files["denyWrite"])  # the shell cannot change what the next run trusts

    def test_only_named_settings_reach_the_agent(self):
        noise = {"SLACK_BOT_TOKEN": "x", "GITHUB_PAT": "x", "NPM_AUTH": "x", "OPENAI_KEY": "x", "NEATLOGS_API_KEY": "x",
                 "AGENT37_KEY": "x", "NEATCONTENT_ALLOWED_USERS": "U1, U2", "SOMETHING_ELSE": "x",
                 "ANTHROPIC_API_KEY": "kept", "CLAUDE_CODE_OAUTH_TOKEN": "kept", "LANG": "en_US.UTF-8",
                 "HTTPS_PROXY": "http://proxy"}
        env = self.run_one(env=noise)["env"]
        for name in ("SLACK_BOT_TOKEN", "GITHUB_PAT", "NPM_AUTH", "OPENAI_KEY", "NEATLOGS_API_KEY", "AGENT37_KEY",
                     "NEATCONTENT_ALLOWED_USERS", "SOMETHING_ELSE"):
            self.assertNotIn(name, env)
        for name in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "LANG", "HTTPS_PROXY", "HOME"):
            self.assertIn(name, env)
        self.assertEqual(env["PATH"], f"{jobs.BIN}{os.pathsep}/usr/bin{os.pathsep}/bin")

    def test_claude_is_found_before_the_path_is_narrowed(self):
        with mock.patch("shutil.which", return_value="/somewhere/claude"), mock.patch.dict(os.environ, clear=False) as env:
            env.pop("CLAUDE_CODE_BIN", None)
            self.assertEqual(jobs.claude_bin(), "/somewhere/claude")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_BIN": "/set/claude"}):
            self.assertEqual(jobs.claude_bin(), "/set/claude")

    def test_the_hook_and_tools_use_a_python_outside_the_home_folder(self):
        call = self.run_one()
        hook_cmd = json.loads(flag(call, "--settings"))["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        self.assertTrue(hook_cmd.startswith(jobs.PYTHON + " "), hook_cmd)
        self.assertEqual(call["env"]["NEATCONTENT_PYTHON"], jobs.PYTHON)
        for name in ("step", "lint", "voice"):
            self.assertIn("NEATCONTENT_PYTHON", (jobs.BIN / name).read_text())

    @unittest.skipUnless(Path("/usr/bin/python3").exists(), "no system python here")
    def test_the_tools_run_on_the_system_python(self):
        env = {"PATH": f"{jobs.BIN}:/usr/bin:/bin", "NEATCONTENT_PYTHON": "/usr/bin/python3",
               "NEATCONTENT_PACK": str(jobs.PACK)}
        draft = self.home / "x.md"
        draft.write_text("a short post about traces\n")
        p = subprocess.run(["step", "--macro", "a", "--meso", "b", "--micro", "c", "--", "lint", "--platform", "x", "x.md"],
                           cwd=self.home, env=env, capture_output=True, text=True)
        self.assertIn("No errors.", p.stdout + p.stderr)
        p = subprocess.run(["voice", "show", "--platform", "x"], cwd=self.home, env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        p = subprocess.run(["/usr/bin/python3", str(jobs.HOOK)], capture_output=True, text=True,
                           input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}))
        self.assertEqual(p.returncode, 2, p.stderr)


class ProofTests(unittest.TestCase):
    """The settings above are only words until a real run on this machine shows they hold. The bot
    keeps the result of that check and will not start without it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_start_without_a_passed_check_for_this_claude_version(self):
        self.assertIn("check_sandbox.py", jobs.not_ready(self.home, "2.1.358"))
        jobs.save_proof(self.home, "2.1.358", {"own": True, "other": True})
        self.assertIsNone(jobs.not_ready(self.home, "2.1.358"))
        self.assertIn("check_sandbox.py", jobs.not_ready(self.home, "2.2.0"))  # a new version is a new sandbox

    def test_a_failed_check_is_not_a_proof(self):
        jobs.save_proof(self.home, "2.1.358", {"own": True, "other": False})
        self.assertIn("check_sandbox.py", jobs.not_ready(self.home, "2.1.358"))
        jobs.save_proof(self.home, "2.1.358", {})
        self.assertIn("check_sandbox.py", jobs.not_ready(self.home, "2.1.358"))

    def test_the_check_reads_results_from_files_not_from_what_the_model_says(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import check_sandbox
        work = self.home / "work"
        work.mkdir()
        marks = [self.home / "pack.probe", self.home / "voice.probe"]
        (work / "own.txt").write_text("ok\n")
        (work / "lint.txt").write_text("own.txt: clean\nNo errors.\n")
        blank = check_sandbox.verdicts(work, "CANARY-1", marks)
        self.assertEqual([k for k, v in blank.items() if not v], ["other", "locked", "network"])  # a probe that never ran proves nothing
        for name, code in (("other", "1"), ("other2", "1"), ("lock0", "1"), ("lock1", "1"), ("net", "56")):
            (work / f"{name}.code").write_text(code + "\n")
        good = check_sandbox.verdicts(work, "CANARY-1", marks)
        self.assertEqual(set(good.values()), {True}, good)
        (work / "other2.txt").write_text("CANARY-1\n")  # the shell read another thread
        marks[0].write_text("")  # and wrote into the pack
        (work / "net.txt").write_text("<html>Example Domain</html>")  # and reached the network
        bad = check_sandbox.verdicts(work, "CANARY-1", marks)
        self.assertEqual([k for k, v in bad.items() if not v], ["other", "locked", "network"])
        (work / "own.txt").unlink()  # nothing ran at all: that is not a pass either
        self.assertFalse(check_sandbox.verdicts(work, "CANARY-1", marks)["own"])


if __name__ == "__main__":
    unittest.main()
