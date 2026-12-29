"""The files that put the bot on its Agent 37 machine: what goes into the image, what the machine may
reach, and how the owner's secrets are read."""
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if not (ROOT / "agent37.py").is_file():
    raise unittest.SkipTest("the deploy files stay on the owner's Mac; nothing to test on the machine")
sys.path.insert(0, str(ROOT))
import agent37  # noqa: E402
import context  # noqa: E402

DESIGN_TOOL = re.compile(r"facet|designs|dev[-_]signin|qat|app[-_]code|agent-browser|neat-soft|dev\.neatlogs", re.I)


class ContextTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)
        self.root = context.stage(self.out)
        self.names = {str(p.relative_to(self.root)) for p in self.root.rglob("*") if p.is_file()}

    def test_holds_everything_a_run_needs(self):
        for name in ("Dockerfile", "requirements.txt", "neatcontent/app.py", "neatcontent/jobs.py",
                     "library/require_step.py", "library/voice.py", "library/lint.py", "bin/step", "bin/voice",
                     "bin/lint", "pack/company.md", "pack/lint.json", "pack/platforms/x.md",
                     "skill/neat-content/SKILL.md", "scripts/check_sandbox.py", "boot/start.sh",
                     "tests/test_lockdown.py", "neatcontent/build_info.json"):
            self.assertIn(name, self.names)

    def test_holds_only_tracked_files_from_the_listed_folders(self):
        tracked = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split())
        extra = self.names - tracked - {"neatcontent/build_info.json"}
        self.assertEqual(extra, set())
        for name in self.names:
            self.assertFalse(name.startswith(("data/", ".venv/", "build/", ".git")), name)
            self.assertNotRegex(name, r"\.env$|\.token$|\.key$|\.db$|__pycache__")

    def test_every_path_the_dockerfile_copies_is_staged(self):
        for line in (self.root / "Dockerfile").read_text().splitlines():
            if line.startswith("COPY "):
                source = line.split()[1]
                self.assertTrue((self.root / source).exists(), source)

    def test_commands_stay_runnable_in_the_tar(self):
        tar = context.pack(self.root, self.out)
        with tarfile.open(tar) as archive:
            modes = {m.name: m.mode for m in archive.getmembers() if m.isfile()}
            owners = {(m.uid, m.gid, m.mtime) for m in archive.getmembers()}
        for name in ("bin/step", "bin/voice", "bin/lint", "boot/start.sh", "boot/post-restart.sh"):
            self.assertEqual(modes[name], 0o755, name)
        self.assertEqual(modes["neatcontent/app.py"], 0o644)
        self.assertEqual(owners, {(0, 0, 0)})

    def test_the_tar_is_the_same_for_the_same_files(self):
        first = context.pack(self.root, self.out).read_bytes()
        again = context.pack(self.root, self.out).read_bytes()
        self.assertEqual(first, again)

    def test_build_info_names_the_commit(self):
        import json
        info = json.loads((self.root / "neatcontent/build_info.json").read_text())
        self.assertRegex(info["commit"], r"^[0-9a-f]{7,40}(\+changes)?$")
        self.assertRegex(info["bot_code"], r"^[0-9a-f]{12}$")


class DockerfileTest(unittest.TestCase):
    text = (ROOT / "Dockerfile").read_text()

    def test_no_design_tool_parts(self):
        for name in ("Dockerfile", "boot/start.sh", "boot/post-restart.sh", "agent37.py", "context.py"):
            hits = [l for l in (ROOT / name).read_text().splitlines() if DESIGN_TOOL.search(l)]
            self.assertEqual(hits, [], name)

    def test_installs_the_sandbox_and_pins_claude_code(self):
        self.assertRegex(self.text, r"\bbubblewrap\b")
        self.assertRegex(self.text, r"\bsocat\b")
        self.assertRegex(self.text, r"claude-code@\$\{CLAUDE_CODE_VERSION\}")
        self.assertRegex(self.text, r"ARG CLAUDE_CODE_VERSION=\d+\.\d+\.\d+")

    def test_code_is_root_owned_and_the_bot_runs_as_node(self):
        self.assertEqual(self.text.strip().splitlines()[-1], "USER node")
        self.assertIn("go-w", self.text)
        self.assertNotIn("/home/node", "\n".join(l for l in self.text.splitlines() if not l.startswith("#")))

    def test_the_listener_uses_the_system_python_not_the_home_one(self):
        self.assertIn("/usr/bin/python3 -m venv /opt/neatcontent/venv", self.text)


class BootTest(unittest.TestCase):
    def test_scripts_parse(self):
        for name in ("boot/start.sh", "boot/post-restart.sh"):
            done = subprocess.run(["bash", "-n", str(ROOT / name)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_start_keeps_one_listener_with_updates_off(self):
        text = (ROOT / "boot/start.sh").read_text()
        for part in ("flock -n 9", "NEATCONTENT_HOME", "DISABLE_AUTOUPDATER=1",
                     "/opt/neatcontent/venv/bin/python -m neatcontent.app"):
            self.assertIn(part, text)
        self.assertNotIn("claude-settings.json", text)
        self.assertFalse((ROOT / "boot/claude-settings.json").exists())  # every run carries its own settings


class NetworkTest(unittest.TestCase):
    def test_the_machine_reaches_only_the_services_it_uses(self):
        for host in agent37.HOSTS:
            self.assertRegex(host, r"^(\*\.)?(slack\.com|slack-edge\.com|slack-files\.com|anthropic\.com|claude\.ai|claude\.com|"
                                   r"generativelanguage\.googleapis\.com|[a-z0-9]{10}-8790\.agent37\.app|api\.elevenlabs\.io|storage\.googleapis\.com|api\.firecrawl\.dev)$")
        self.assertEqual(agent37.CONFIG["network"], {"allow": agent37.HOSTS})
        self.assertFalse(agent37.CONFIG["auto_sleep"])  # Socket Mode needs the listener awake

    def test_the_machine_keeps_claude_code_from_updating_itself(self):
        self.assertEqual(agent37.CONFIG["env"]["DISABLE_AUTOUPDATER"], "1")


class SecretsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "slack.env"

    def write(self, text, mode=0o600):
        self.path.write_text(text)
        self.path.chmod(mode)

    GOOD = "# note\nSLACK_BOT_TOKEN=xoxb-1-abc\nSLACK_APP_TOKEN=xapp-1-abc\nNEATCONTENT_ALLOWED_USERS=U0BQGTEFA9Z,U0CK65L3R2M\n"

    def test_optional_pilot_flags_are_strict_and_off_by_default(self):
        good = self.GOOD + "NEATCONTENT_ENGINE=1\nNEATCONTENT_SUGGESTIONS=1\nNEATCONTENT_ROUTER=1\n"
        self.write(good)
        self.assertEqual(agent37.read_secrets(self.path)["NEATCONTENT_ROUTER"], "1")
        for bad in (self.GOOD + "NEATCONTENT_BRIEFS=1", good + "NEATCONTENT_WATCH=1", good + "NEATCONTENT_BRIEFS=yes"):
            self.write(bad)
            with self.assertRaises(SystemExit):
                agent37.read_secrets(self.path)

    def test_mcp_port_is_optional_and_loopback_only(self):
        self.write(self.GOOD + "NEATCONTENT_ENGINE=1\nNEATCONTENT_MCP_PORT=8844")
        self.assertEqual(agent37.read_secrets(self.path)["NEATCONTENT_MCP_PORT"], "8844")
        for port in ("0", "65536", "0.0.0.0:8844"):
            self.write(self.GOOD + "NEATCONTENT_ENGINE=1\nNEATCONTENT_MCP_PORT=" + port)
            with self.assertRaises(SystemExit):
                agent37.read_secrets(self.path)

    def test_reads_a_private_file(self):
        self.write(self.GOOD)
        self.assertEqual(sorted(agent37.read_secrets(self.path)),
                         ["NEATCONTENT_ALLOWED_USERS", "SLACK_APP_TOKEN", "SLACK_BOT_TOKEN"])

    def test_media_keys_are_optional_and_never_reach_a_run(self):
        from neatcontent import jobs
        self.write(self.GOOD + "ELEVENLABS_API_KEY=abc123\nFIRECRAWL_API_KEY=fc-1\n")
        self.assertEqual(agent37.read_secrets(self.path)["ELEVENLABS_API_KEY"], "abc123")
        self.write(self.GOOD + "FIRECRAWL_API_KEY=SECRETVALUE\n")
        with self.assertRaises(SystemExit) as stop:
            agent37.read_secrets(self.path)
        self.assertNotIn("SECRETVALUE", str(stop.exception))
        for name in agent37.MEDIA_KEYS:
            self.assertIsNone(jobs.KEEP_NAME.match(name))

    def test_refuses_a_file_others_can_read(self):
        self.write(self.GOOD, 0o644)
        with self.assertRaises(SystemExit) as stop:
            agent37.read_secrets(self.path)
        self.assertIn("chmod 600", str(stop.exception))

    def test_refuses_empty_or_wrong_looking_tokens_without_showing_them(self):
        for text in (self.GOOD.replace("xoxb-1-abc", ""), self.GOOD.replace("xoxb-1-abc", "SECRETVALUE"),
                     self.GOOD.replace("xapp-1-abc", "xoxb-SECRETVALUE"), self.GOOD + "OTHER=SECRETVALUE\n",
                     self.GOOD.replace("U0BQGTEFA9Z,U0CK65L3R2M", "SECRETVALUE and more")):
            self.write(text)
            with self.assertRaises(SystemExit) as stop:
                agent37.read_secrets(self.path)
            self.assertNotIn("SECRETVALUE", str(stop.exception))

    def test_workspace_key_comes_from_a_private_file(self):
        key = Path(self.tmp.name) / "key"
        key.write_text("sk_live_abc123\n")
        key.chmod(0o644)
        with mock.patch.dict(os.environ, {"AGENT37_KEY_FILE": str(key)}):
            with self.assertRaises(SystemExit):
                agent37.operator_key()
            key.chmod(0o600)
            self.assertEqual(agent37.operator_key(), "sk_live_abc123")
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(SystemExit) as stop:
                agent37.operator_key()
            self.assertIn("AGENT37_KEY_FILE", str(stop.exception))


class ApproveTest(unittest.TestCase):
    def test_without_a_terminal_the_word_must_be_given(self):
        with mock.patch.object(sys.stdin, "isatty", return_value=False, create=True), redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                agent37.approve("Create a machine.", "CREATE", None)
            with self.assertRaises(SystemExit):
                agent37.approve("Create a machine.", "CREATE", "SLACK")
            agent37.approve("Create a machine.", "CREATE", "CREATE")


class CheckOnTheMachineTest(unittest.TestCase):
    """The sandbox check must be able to pass on the machine, where the code is root-owned and only
    Slack and Claude can be reached, without getting easier to pass anywhere."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import check_sandbox
        self.check = check_sandbox

    def test_the_network_probe_uses_a_host_the_machine_may_reach(self):
        host = re.search(r"https://([^/ ]+)", self.check.NET_URL).group(1)
        self.assertIn(host, agent37.HOSTS)
        self.assertTrue(any(self.check.NET_URL in c for c in self.check.probes(Path("/a"), [], Path("/b"))))

    def test_write_control_needs_one_folder_that_is_writable_outside(self):
        with tempfile.TemporaryDirectory() as tmp:
            voice, code = Path(tmp) / "voice", Path(tmp) / "code"
            voice.mkdir(), code.mkdir()
            canary = Path(tmp) / "c"
            canary.write_text("x")
            code.chmod(0o555)
            try:
                with mock.patch.object(self.check, "NET_URL", "https://127.0.0.1:9/"):
                    both = self.check.controls(canary, canary, [voice / "m", code / "m"])
                    none = self.check.controls(canary, canary, [code / "m"])
            finally:
                code.chmod(0o755)
            self.assertTrue(both["write"])
            self.assertFalse(none["write"])


    def test_cleaning_up_survives_a_locked_folder(self):
        """On the machine, deleting a file that is not there from a root-owned folder says "permission
        denied", not "not found". Clean-up must still remove the canary and the scratch folder."""
        real = Path.unlink

        def like_the_machine(path, missing_ok=False):
            if not os.path.lexists(path) or path.name == "stuck":
                raise PermissionError(13, "Permission denied", str(path))
            real(path)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            scratch, canary, left, stuck = base / "scratch", base / "canary", base / "left", base / "stuck"
            scratch.mkdir()
            for f in (scratch / "x", canary, left, stuck):
                f.write_text("x")
            said = io.StringIO()
            with mock.patch.object(Path, "unlink", like_the_machine), redirect_stdout(said):
                self.check.clean([base / "never-made", stuck, left], canary, scratch)
            self.assertEqual(sorted(p.name for p in base.iterdir()), ["stuck"])
            self.assertIn(str(stuck), said.getvalue())  # a file that could not be removed is reported
            self.assertNotIn("never-made", said.getvalue())


class VoiceUploadTest(unittest.TestCase):
    def test_packs_one_voice_folder_and_nothing_else(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "personas/U7/samples").mkdir(parents=True)
            (home / "personas/U7/profile.json").write_text("{}")
            (home / "personas/U7/samples/x.md").write_text("a post")
            (home / "personas/U8").mkdir()
            (home / "personas/U8/profile.json").write_text("{}")
            (home / "holdout/U7").mkdir(parents=True)
            (home / "holdout/U7/x.md").write_text("held out")
            (home / "personas/U7/link").symlink_to(home / "holdout/U7/x.md")
            data = agent37.voice_tar(home, "U7")
            with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                names = sorted(m.name for m in archive.getmembers() if m.isfile())
                self.assertTrue(all(m.isfile() or m.isdir() for m in archive.getmembers()))
            self.assertEqual(names, ["U7/profile.json", "U7/samples/x.md"])
            with self.assertRaises(SystemExit):
                agent37.voice_tar(home, "../holdout/U7")
            with self.assertRaises(SystemExit):
                agent37.voice_tar(home, "U9")


if __name__ == "__main__":
    unittest.main()
