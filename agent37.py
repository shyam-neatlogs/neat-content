"""Puts the neat-content bot on its Agent 37 machine and looks after it. Run from the repo folder.

  python3 -IB agent37.py status            read only: wallet, templates, machines
  python3 -IB agent37.py build SHA256      free private image build from build/context.tar.gz (context.py prints the sha)
  python3 -IB agent37.py create            BILLABLE: one machine, sleep off (asks for the word CREATE)
  python3 -IB agent37.py login ID          opens the machine's terminal in your browser; run there: claude auth login
  python3 -IB agent37.py setup ID          installs the boot hook, checks the tools and the Claude sign-in, starts the listener
  python3 -IB agent37.py voice ID USER     copies one person's voice folder from this Mac to the machine (asks for VOICE)
  python3 -IB agent37.py check ID          runs the tests and the real sandbox check on the machine (needs the Claude sign-in)
  python3 -IB agent37.py slack ID          puts the Slack tokens from ~/.config/secrets/neat-content/slack.env
                                           on the machine and restarts it (asks for SLACK)
  python3 -IB agent37.py logs ID           last 40 lines of the listener log
  python3 -IB agent37.py update ID REV     move the machine to neat-content@REV (its disk is kept)
  python3 -IB agent37.py stop ID | start ID

The workspace key is read from the private file named in AGENT37_KEY_FILE and never leaves this process.
Tokens and signed links are never printed. Where a word is asked for, type it, or pass --yes WORD when
there is no terminal.
"""
import argparse
import base64
import hashlib
import http.client
import io
import json
import os
import re
import shlex
import ssl
import subprocess
import sys
import tarfile
import time
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
API = "https://api.agent37.com/v1"
SANDBOX = "https://sandbox.agent37.app/v1"
TEMPLATE = "neat-content"
SECRETS = Path.home() / ".config/secrets/neat-content/slack.env"
SLACK_KEYS = {"SLACK_BOT_TOKEN": "xoxb-", "SLACK_APP_TOKEN": "xapp-", "NEATCONTENT_ALLOWED_USERS": ""}
# Only the bot's own code sees these; a run never inherits them (jobs.KEEP_NAME). Films need the first, reading
# profile pages the second. The bot works without either.
FEATURE_KEYS = {"NEATCONTENT_" + name for name in ("ENGINE", "BRIEFS", "SUGGESTIONS", "ROUTER", "WATCH")}
MEDIA_KEYS = {"ELEVENLABS_API_KEY": "", "FIRECRAWL_API_KEY": "fc-", "GOOGLE_API_KEY": "",  # Google: pictures, straight from them
              # The camera machine: a private link that ends by itself (`camera` makes a new one), and a secret of ours on top.
              "NEATCONTENT_CAMERA_URL": "https://", "NEATCONTENT_CAMERA_SECRET": ""}
CAMERA, CAMERA_PORT = "3f7hw5bzwx", 8790
DATA = Path(os.environ.get("NEATCONTENT_HOME", str(Path.home() / "neat-content/data")))  # on this Mac
REMOTE = "/home/node/neatcontent"  # the bot's data on the machine's disk
# Everything the machine may reach: Slack (Socket Mode, files), Claude, and the two services that make films and read
# profile pages. storage.googleapis.com is where finished film parts are fetched from. It is also the widest host here:
# a run is kept off the network by its own sandbox, and this list is the second wall.
HOSTS = sorted([
    "slack.com", "*.slack.com", "*.slack-edge.com", "*.slack-files.com",
    "anthropic.com", "*.anthropic.com", "claude.ai", "*.claude.ai", "claude.com", "*.claude.com",
    "api.elevenlabs.io", "storage.googleapis.com", "generativelanguage.googleapis.com", "api.firecrawl.dev",
    f"{CAMERA}-{CAMERA_PORT}.agent37.app",
])
CONFIG = {
    "name": "neat-content", "type": "default", "region": "us",
    "resources": {"cpu": 4, "memory": 16, "disk": 20},
    "auto_sleep": False, "auto_wake": False, "auto_delete_seconds": None,
    "network": {"allow": HOSTS},
    "budget": {"monthly_cap_micros": 0, "credit_micros": 0},
    "env": {"DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1"},
}
CHUNK = 300_000  # characters of base64 per upload call (the API takes 1 MB a request)
KEY = None
YES = None


def require(ok, detail):
    if not ok:
        raise SystemExit(detail)


def approve(message, phrase, given=None):
    """The owner's go-ahead for a step that costs money or moves secrets: the word typed at a terminal,
    or passed with --yes when there is none. A wrong or missing word changes nothing."""
    print(message)
    if given is None and sys.stdin.isatty():
        given = input(f"Type {phrase} to proceed or press Return to stop: ")
    require(given == phrase, f"Stopped. Nothing changed. (This step needs the word {phrase}.)")


def operator_key():
    name = os.environ.get("AGENT37_KEY_FILE", "")
    require(name, "Set AGENT37_KEY_FILE to the private file that holds the Agent 37 workspace key.")
    path = Path(name).expanduser()
    require(path.is_file(), "The file named in AGENT37_KEY_FILE does not exist.")
    require(path.stat().st_mode & 0o077 == 0, "The key file must be readable only by you: chmod 600 it first.")
    require(not os.environ.get("SSLKEYLOGFILE"), "Unset SSLKEYLOGFILE first.")
    key = path.read_text().strip()
    require(key.startswith("sk_") and re.fullmatch(r"[!-~]+", key), "The key file does not hold an Agent 37 key.")
    return key


def request(method, url, data=None, *, missing=False, idempotency=None):
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname and parsed.port in (None, 443), "Bad destination")
    headers = {"User-Agent": "neat-content-deploy"}
    if method == "PUT":  # signed upload link: no workspace key
        require(isinstance(data, bytes), "Bad upload")
    else:
        if url.startswith(API + "/"):
            headers["Authorization"] = "Bearer " + KEY
        elif url.startswith(SANDBOX + "/"):
            headers["X-Agent37-Key"] = KEY
        else:
            raise SystemExit("Unknown API origin")
        if idempotency:
            headers["Idempotency-Key"] = idempotency
        if data is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
    conn = http.client.HTTPSConnection(parsed.hostname, timeout=900, context=ssl.create_default_context())
    try:
        conn.request(method, parsed.path + ("?" + parsed.query if parsed.query else ""), data, headers)
        response = conn.getresponse()
        body = response.read()
        if missing and response.status == 404:
            return None
        if method != "PUT" and response.status in (401, 403):
            raise SystemExit("Agent 37 declined access. Check the key, workspace and expiry in the dashboard.")
        if not 200 <= response.status < 300:
            detail = ""
            try:
                detail = json.loads(body).get("error", {}).get("message", "")[:200]
            except Exception:
                pass
            raise SystemExit(f"Agent 37 {method} {parsed.path} returned HTTP {response.status} {detail}")
        return json.loads(body) if body and method != "PUT" else {}
    finally:
        conn.close()


def wait_for(url, finished, seconds, interval):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = request("GET", url)
        if result["status"] == finished:
            return result
        require(result["status"] not in ("failed", "canceled"),
                "Operation failed: " + str(result.get("error") or result.get("message") or "see the dashboard logs")[:400])
        time.sleep(interval)
    raise SystemExit("Timed out. Check status in the dashboard before retrying.")


def execute(identifier, command, user=None, check=True):
    require(re.fullmatch(r"[a-z0-9]{10}", identifier), "Use the 10-character machine ID.")
    body = {"command": command}
    if user:
        body["user"] = user
    result = request("POST", f"{SANDBOX}/instances/{identifier}/exec", body)
    if check:
        require(result.get("exit_code") == 0,
                f"Command failed (exit {result.get('exit_code')}): {result.get('stderr', '')[-400:]}")
    return result


def instance(identifier):
    require(re.fullmatch(r"[a-z0-9]{10}", identifier or ""), "Use the 10-character machine ID.")
    info = request("GET", f"{API}/instances/{identifier}")
    require(info.get("name") == CONFIG["name"], "That is not the neat-content machine. Nothing changed.")
    return info


def show_list(title, rows, fields):
    print(f"\n{title}")
    if not rows:
        print("  (none)")
    for row in rows:
        print("  " + "  ".join(f"{f}={row.get(f)}" for f in fields))


def status():
    bill = request("GET", f"{API}/billing")
    print(f"Wallet: ${bill.get('balance_usd')}  tier: {bill.get('tier')}")
    templates = request("GET", f"{API}/templates")
    rows = templates.get("data", templates) if isinstance(templates, dict) else templates
    show_list("This bot's image", [t for t in rows if t.get("name") == TEMPLATE], ["name", "revision", "status", "public"])
    insts = request("GET", f"{API}/instances")
    rows = insts.get("data", insts) if isinstance(insts, dict) else insts
    show_list("Machines", rows, ["id", "name", "template", "status", "resources", "auto_sleep"])


def build(expected):
    tar = HERE / "build/context.tar.gz"
    require(tar.is_file(), "Run python3 -IB context.py first.")
    payload = tar.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    require(digest == expected, "The context changed since you looked at it. Run context.py again.")
    existing = request("GET", f"{API}/templates/{TEMPLATE}", missing=True)
    print("Existing image revision:", existing and existing.get("revision"))
    created = request("POST", f"{API}/template-builds", {"name": TEMPLATE, "size_bytes": len(payload)},
                      idempotency=f"neatcontent-{digest}-{int(time.time())}")  # the same files again after a failed build is a new build
    print("Build", created["id"], flush=True)
    request("PUT", created["upload_url"], payload)
    resource = f"{API}/template-builds/{created['id']}"
    request("POST", resource + "/start")
    print("Building (up to 45 minutes)...", flush=True)
    template = wait_for(resource, "succeeded", 2900, 15)["template"]
    published = request("GET", f"{API}/templates/{TEMPLATE}")
    require(published["scope"] == "workspace" and published["public"] is False
            and published["status"] == "ready" and published["image_digest"] == template["image_digest"],
            "The image is not private and ready with the built digest.")
    print(f"Image {TEMPLATE}@{template['revision']} ready, {template['image_digest']}")


def create():
    template = request("GET", f"{API}/templates/{TEMPLATE}")
    require(template["status"] == "ready" and template["public"] is False, "Build the private image first.")
    insts = request("GET", f"{API}/instances")
    rows = insts.get("data", insts) if isinstance(insts, dict) else insts
    require(not [r for r in rows if r.get("name") == CONFIG["name"]], "A neat-content machine already exists.")
    cfg = {**CONFIG, "template": f"{TEMPLATE}@{template['revision']}"}
    cpu, mem, disk = (cfg["resources"][k] for k in ("cpu", "memory", "disk"))
    monthly = 0.80 * cpu + 0.70 * mem + 0.08 * disk
    approve(f"Create one machine from {cfg['template']}: {cpu} vCPU, {mem} GB RAM, {disk} GB disk, "
            f"sleep off, no public ports, outbound HTTPS only to Slack and Claude.\n"
            f"About ${monthly:.2f} a month while it exists and runs (disk only while stopped). "
            "Claude usage goes to the Claude account signed in on it.", "CREATE", YES)
    made = request("POST", f"{API}/instances", cfg, idempotency=f"neatcontent-create-{template['image_digest'][-16:]}")
    ident = made["id"]
    print("Machine", ident, flush=True)
    info = wait_for(f"{API}/instances/{ident}", "running", 300, 5)
    require(info["auto_sleep"] is False and not info.get("public_ports"), "Check settings in the dashboard.")
    print("Running. Next: python3 -IB agent37.py login", ident)


def login(identifier):
    instance(identifier)
    signed = request("POST", f"{API}/instances/{identifier}/signed-url", {"port": 7681})
    url = signed.get("url") or signed.get("signed_url")
    require(url and url.startswith("https://"), "No terminal link returned.")
    subprocess.run(["/usr/bin/open", url], check=True)
    print("Opened the machine's terminal in your browser. Run there:  claude auth login")
    print("Then: python3 -IB agent37.py setup", identifier)


HOOK = r'''
set -e
mkdir -p ~/.agent37/hooks ~/neatcontent
H=~/.agent37/hooks/post-restart.sh
LINE='nohup /opt/neatcontent/boot/start.sh >/dev/null 2>&1 &'
if [ ! -f "$H" ]; then printf '#!/bin/bash\n' > "$H"; fi
grep -qF "$LINE" "$H" || printf '%s\n' "$LINE" >> "$H"
chmod 0755 "$H"
'''

TOOLS = r'''
set -e
echo "claude $(claude --version)"
echo "sandbox tool $(bwrap --version)"
echo "tools run on $(/usr/bin/python3 --version)"
bwrap --ro-bind / / --dev /dev --proc /proc --unshare-net true && echo "a command can be boxed in here"
test ! -w /opt/neatcontent/pack && test ! -w /opt/neatcontent/library && echo "the bot cannot change its own code"
cat /opt/neatcontent/neatcontent/build_info.json | tr -d '\n'; echo
'''

SIGNED_IN = ("cd /tmp && claude -p 'Reply with the single word ok' --output-format json "
             "--max-turns 1 --no-session-persistence")


def signed_in(identifier):
    probe = execute(identifier, SIGNED_IN, check=False)
    try:
        data = json.loads(probe["stdout"].strip().splitlines()[-1])
        return not data.get("is_error") and "ok" in str(data.get("result", "")).lower()
    except Exception:
        return False


def setup(identifier):
    instance(identifier)
    execute(identifier, HOOK)
    print(execute(identifier, TOOLS)["stdout"].strip())
    print("Claude is signed in." if signed_in(identifier)
          else "Claude is not signed in yet: run `login`, then `claude auth login` in the terminal it opens.")
    execute(identifier, "nohup /opt/neatcontent/boot/start.sh >/dev/null 2>&1 &")
    print("Listener loop started. It waits for the Slack tokens and the sandbox check; `logs` says which is missing.")


def read_secrets(path=SECRETS):
    path = Path(path)
    require(path.is_file(), f"Create {path} first (see README.md).")
    require(path.stat().st_mode & 0o077 == 0, f"chmod 600 {path} first.")
    values = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip().strip('"').strip("'")
        if name == "NEATCONTENT_MCP_PORT":
            require(re.fullmatch(r"[0-9]{4,5}", value) and 1024 <= int(value) <= 65535,
                    "Use a loopback MCP port between 1024 and 65535.")
            values[name] = value
            continue
        require(name in SLACK_KEYS or name in MEDIA_KEYS or name in FEATURE_KEYS,
                f"Unexpected name in {path.name} (line not shown). Allowed: {', '.join([*SLACK_KEYS, *MEDIA_KEYS, *sorted(FEATURE_KEYS)])}")
        if name in FEATURE_KEYS:
            require(value in ("0", "1"), f"{name} must be 0 or 1.")
        if name in MEDIA_KEYS:
            require(value_ok(value, MEDIA_KEYS[name]), f"{name} does not look right (value not shown).")
        values[name] = value
    for child, parent in (("BRIEFS", "ENGINE"), ("SUGGESTIONS", "ENGINE"),
                          ("ROUTER", "SUGGESTIONS"), ("WATCH", "SUGGESTIONS")):
        if values.get("NEATCONTENT_" + child) == "1":
            require(values.get("NEATCONTENT_" + parent) == "1", f"{child} requires {parent}.")
    if "NEATCONTENT_MCP_PORT" in values:
        require(values.get("NEATCONTENT_ENGINE") == "1", "The writing MCP requires ENGINE.")
    if values.get("NEATCONTENT_WATCH") == "1":
        require(values.get("FIRECRAWL_API_KEY"), "WATCH requires the public profile provider.")
    for name, prefix in SLACK_KEYS.items():
        require(values.get(name), f"{name} is missing or empty in {path.name}.")
        require(value_ok(values[name], prefix), f"{name} does not look right (value not shown).")
    require(values["NEATCONTENT_ALLOWED_USERS"] == "*" or
            all(re.fullmatch(r"[UW][A-Z0-9]{6,}", u.strip()) for u in values["NEATCONTENT_ALLOWED_USERS"].split(",")),
            "NEATCONTENT_ALLOWED_USERS must be * (anyone) or Slack member IDs like U0123ABCD, comma-separated.")
    return values


def value_ok(value, prefix):
    return value.startswith(prefix) and re.fullmatch(r"[!-~]+", value) is not None


def idle(identifier, info):
    if info.get("status") == "running":
        busy = execute(identifier, "pgrep -f '[c]laude -p' >/dev/null && echo busy || echo idle", check=False)
        require("idle" in busy.get("stdout", ""), "A request is being worked on right now; try again when it has finished.")


def camera():
    """Give the bot a new private link to the camera machine. The link is a password that ends by itself: it goes
    into the settings file and is never printed. `slack` puts it on the bot's machine."""
    values = read_secrets()
    made = request("POST", f"{API}/instances/{CAMERA}/signed-url", {"port": CAMERA_PORT, "ttl_seconds": 604800})
    link = made.get("url") or ""
    require(urlsplit(link).scheme == "https" and urlsplit(link).hostname in HOSTS, "No usable link came back (not shown).")
    secret = values.get("NEATCONTENT_CAMERA_SECRET") or execute(CAMERA, "cat ~/camera/secret")["stdout"].strip()
    require(len(secret) >= 32 and value_ok(secret, ""), "The camera machine has no secret yet (~/camera/secret).")
    new = {"NEATCONTENT_CAMERA_URL": link, "NEATCONTENT_CAMERA_SECRET": secret}
    kept = [line for line in SECRETS.read_text().splitlines() if line.partition("=")[0].strip() not in new]
    part = SECRETS.with_suffix(".part")
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
        fh.write("\n".join([*kept, *(f"{k}={v}" for k, v in new.items())]) + "\n")
    part.replace(SECRETS)
    ends = made.get("expires_at")
    when = time.strftime("%d %B, %H:%M", time.localtime(ends)) if isinstance(ends, (int, float)) else ends or "about seven days from now"
    print(f"Saved a link that works until {when}. Run `slack` to give it to the bot.")


def slack(identifier):
    info = instance(identifier)
    idle(identifier, info)
    values = dict(CONFIG["env"], **read_secrets())
    approve(f"Put {', '.join(sorted(k for k in values if k not in CONFIG['env']))} on the machine, "
            f"keep its network to {len(HOSTS)} hosts (Slack, Claude, film and profile services), and restart it.", "SLACK", YES)
    patched = request("PATCH", f"{API}/instances/{identifier}", {"env": values, "network": {"allow": HOSTS}})
    require(patched.get("id") == identifier, "Change not confirmed.")
    if info["status"] == "running":
        request("POST", f"{API}/instances/{identifier}/restart")
        wait_for(f"{API}/instances/{identifier}", "running", 300, 5)
    print("Restarted. Mention the bot in your test channel; `logs` shows the listener.")


def voice_tar(home, user):
    """One person's voice folder as a tar.gz: plain files only, nothing reached through a link."""
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,40}", user or ""), "Pass the person's Slack member ID.")
    folder = Path(home) / "personas" / user
    require(folder.is_dir() and not folder.is_symlink(), f"No voice folder for {user} on this Mac.")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for path in sorted(folder.rglob("*")):
            if path.is_symlink() or not (path.is_file() or path.is_dir()) or path.name == ".DS_Store":
                continue
            info = tar.gettarinfo(str(path), arcname=str(Path(user) / path.relative_to(folder)))
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            if path.is_file():
                with open(path, "rb") as fh:
                    tar.addfile(info, fh)
            else:
                tar.addfile(info)
    return buf.getvalue()


VOICE_PLACE = r'''
set -e
cd {remote}
test "$(sha256sum .voice-upload.b64 | cut -c1-64)" = {digest}
rm -rf .voice-new && mkdir -p .voice-new personas
base64 -d .voice-upload.b64 | tar xz --no-same-owner -C .voice-new
test -f .voice-new/{user}/profile.json
rm -rf personas/{user} && mv .voice-new/{user} personas/{user}
rm -rf .voice-new .voice-upload.b64
find personas/{user} -type f | wc -l
'''


def voice(identifier, user):
    info = instance(identifier)
    idle(identifier, info)
    encoded = base64.b64encode(voice_tar(DATA, user)).decode()
    profile = json.loads((DATA / "personas" / user / "profile.json").read_text())
    approve(f"Copy the voice folder of {profile.get('name', user)} ({user}), {len(encoded) * 3 // 4 // 1024} KB packed, "
            f"from this Mac to the machine, replacing any copy there.", "VOICE", YES)
    execute(identifier, f"mkdir -p {REMOTE} && : > {REMOTE}/.voice-upload.b64")
    for start in range(0, len(encoded), CHUNK):
        execute(identifier, f"printf %s {shlex.quote(encoded[start:start + CHUNK])} >> {REMOTE}/.voice-upload.b64")
    out = execute(identifier, VOICE_PLACE.format(remote=REMOTE, user=shlex.quote(user),
                                                 digest=hashlib.sha256(encoded.encode()).hexdigest()))["stdout"]
    print(f"Copied. Files on the machine for {user}: {out.strip().splitlines()[-1]}")


CHECK = r'''
cd /opt/neatcontent
export NEATCONTENT_HOME={remote} DISABLE_AUTOUPDATER=1
echo "== tests"
unset NEATCONTENT_ENGINE NEATCONTENT_BRIEFS NEATCONTENT_SUGGESTIONS NEATCONTENT_ROUTER NEATCONTENT_WATCH
report=$(venv/bin/python -B -m unittest discover -s tests -t . -q 2>&1) || {{ echo "$report" | tail -25; exit 1; }}
echo "$report" | tail -3
echo "== sandbox check (two real runs)"
report=$(venv/bin/python -B scripts/check_sandbox.py 2>&1) || {{ echo "$report" | tail -25; exit 1; }}
echo "$report" | tail -25
'''


def check(identifier):
    """The unit tests, then the real sandbox check, on the machine itself. The bot starts only after a pass."""
    instance(identifier)
    require(signed_in(identifier), "Claude is not signed in on the machine yet: run `login` first.")
    result = execute(identifier, CHECK.format(remote=REMOTE), check=False)
    print(result.get("stdout", "").strip())
    require(result.get("exit_code") == 0, "Tests or sandbox check failed.")


def update(identifier, revision):
    info = instance(identifier)
    target = f"{TEMPLATE}@{revision}"
    template = request("GET", f"{API}/templates/{target}")
    require(template.get("status") == "ready" and template.get("public") is False, f"{target} is not ready.")
    idle(identifier, info)
    print(f"Moving {identifier} from {info.get('template')} to {target}. The disk (the home folder) is kept.")
    request("POST", f"{API}/instances/{identifier}/update", {"template": target})
    time.sleep(10)
    info = wait_for(f"{API}/instances/{identifier}", "running", 600, 5)
    require(str(info.get("template_revision")) == str(revision), "Revision not confirmed; check the dashboard.")
    print(f"Updated to {target}. Run `check` again: a new image needs a new sandbox pass.")


def logs(identifier):
    instance(identifier)
    out = execute(identifier, f"tail -n 40 {REMOTE}/logs/listener.log 2>/dev/null; "
                  f"tail -n 5 {REMOTE}/jobs.jsonl 2>/dev/null", check=False)["stdout"]
    # The listener never logs tokens; mask anything token-shaped anyway.
    print(re.sub(r"(xox[a-z]-|xapp-|sk-ant-)[A-Za-z0-9-]+", r"\1***", out))


def lifecycle(identifier, op):
    instance(identifier)
    request("POST", f"{API}/instances/{identifier}/{op}")
    final = "stopped" if op == "stop" else "running"
    wait_for(f"{API}/instances/{identifier}", final, 300, 5)
    print(f"{op}: done ({final}).")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["status", "build", "create", "login", "setup", "voice", "check",
                                           "slack", "camera", "logs", "update", "stop", "start"])
    parser.add_argument("arg", nargs="?", help="machine ID, or the context sha256 for build")
    parser.add_argument("extra", nargs="?", help="image revision for update, Slack member ID for voice")
    parser.add_argument("--yes", metavar="WORD", help="the word a step asks for, when there is no terminal")
    args = parser.parse_args()
    global KEY, YES
    KEY, YES = operator_key(), args.yes
    if args.action == "status":
        status()
    elif args.action == "build":
        require(re.fullmatch(r"[0-9a-f]{64}", args.arg or ""), "Pass the sha256 printed by context.py.")
        build(args.arg)
    elif args.action == "create":
        create()
    elif args.action == "login":
        login(args.arg)
    elif args.action == "setup":
        setup(args.arg)
    elif args.action == "voice":
        voice(args.arg, args.extra)
    elif args.action == "check":
        check(args.arg)
    elif args.action == "camera":
        camera()
    elif args.action == "slack":
        slack(args.arg)
    elif args.action == "update":
        require(re.fullmatch(r"[0-9]+", args.extra or ""), "Pass the image revision number.")
        update(args.arg, args.extra)
    elif args.action == "logs":
        logs(args.arg)
    else:
        lifecycle(args.arg, args.action)


if __name__ == "__main__":
    main()
