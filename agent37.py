"""Owner-run Agent37 helper for the neat-content bot. Run it yourself in a Mac terminal.

  python3 -IB agent37.py status               read only: wallet, templates, instances
  python3 -IB agent37.py build SHA256         free private template build from build/context.tar.gz
  python3 -IB agent37.py create               BILLABLE: one instance, sleep off (asks you to type CREATE)
  python3 -IB agent37.py login ID             opens the instance terminal in your browser (run: claude auth login)
  python3 -IB agent37.py setup ID             installs the boot hook, checks Facet, fonts and Claude
  python3 -IB agent37.py slack ID             puts the Slack tokens from ~/.config/secrets/neat-content/slack.env
                                              on the instance and restarts it (asks you to type SLACK)
  python3 -IB agent37.py logs ID              last 40 lines of the listener log
  python3 -IB agent37.py update ID REV         move the instance to neat-content@REV (disk kept)
  python3 -IB agent37.py stop ID | start ID

The workspace key comes from the Keychain item named in KEYCHAIN_ITEM (account "workspace")
and never leaves this process. Tokens and signed URLs are never printed.
"""
import argparse
import hashlib
import http.client
import json
import os
import re
import ssl
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
API = "https://api.agent37.com/v1"
SANDBOX = "https://sandbox.agent37.app/v1"
TEMPLATE = "neat-content"
SECRETS = Path.home() / ".config/secrets/neat-content/slack.env"
SLACK_KEYS = {"SLACK_BOT_TOKEN": "xoxb-", "SLACK_APP_TOKEN": "xapp-", "NEATCONTENT_ALLOWED_USERS": ""}
DEV_SECRETS = Path.home() / ".config/secrets/neat-content/dev.env"
DEV_KEYS = ("DEV_NEATLOGS_URL", "DEV_NEATLOGS_EMAIL", "DEV_NEATLOGS_PASSWORD")
NEATLOGS_SECRETS = Path.home() / ".config/secrets/neat-content/neatlogs.env"  # dev project neatcontent: traces
GITHUB_SECRETS = Path.home() / ".config/secrets/neat-content/github.env"  # GITHUB_TOKEN=github_pat_… (fine-grained, read-only)
QAT_HOST = "<your-qat-host>"
QAT_LINK_HOST = "<your-qat-start-link-host>"
KEYCHAIN_ITEM = "<your Agent37 keychain item>"
QAT_LINK = Path.home() / ".ssh/qat-start-link.txt"
HOSTS = sorted([
    "slack.com", "*.slack.com", "*.slack-edge.com", "*.slack-files.com",
    "anthropic.com", "*.anthropic.com", "claude.ai", "*.claude.ai", "claude.com", "*.claude.com",
    "fonts.googleapis.com", "fonts.gstatic.com", "api.iconify.design",  # Facet fonts and icons
    "dev.neatlogs.com",  # the Neatlogs dev site, signed in as the owner (never prod)
    "neatlogs-dev-cloud.neatlogs.com",  # traces of each job (dev project neatcontent)
    "github.com", "ssh.github.com", "api.github.com", "codeload.github.com",  # read-only: repos and PRs (never push)
    QAT_HOST, QAT_LINK_HOST,  # the owner's QAT VM (ssh) and its start link
])
CONFIG = {
    "name": "neat-content", "type": "default", "region": "us",
    "resources": {"cpu": 2, "memory": 4, "disk": 12},
    "auto_sleep": False, "auto_wake": False, "auto_delete_seconds": None,
    "network": {"allow": HOSTS},
    "budget": {"monthly_cap_micros": 0, "credit_micros": 0},
    "env": {"DISABLE_AUTOUPDATER": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1"},
}
KEY = None


def require(ok, detail):
    if not ok:
        raise SystemExit(detail)


def approve(message, phrase):
    print(message)
    require(input(f"Type {phrase} to proceed or press Return to stop: ") == phrase, "Stopped. Nothing changed.")


def operator_key():
    require(sys.platform == "darwin" and sys.stdin.isatty() and sys.stdout.isatty(),
            "Run this yourself in an interactive Mac terminal.")
    require(not os.environ.get("SSLKEYLOGFILE"), "Unset SSLKEYLOGFILE first.")
    result = subprocess.run(
        ["/usr/bin/security", "find-generic-password", "-s", KEYCHAIN_ITEM,
         "-a", "workspace", "-w", str(Path.home() / "Library/Keychains/login.keychain-db")],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90)
    key = result.stdout.rstrip(b"\r\n")
    require(result.returncode == 0 and key.startswith(b"sk_") and re.fullmatch(rb"[!-~]+", key),
            "Keychain item unavailable or expired (expected expiry 24 Dec 2026).")
    return key.decode("ascii")


def request(method, url, data=None, *, missing=False, idempotency=None, raw=False):
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname and parsed.port in (None, 443), "Bad destination")
    headers = {}
    if method == "PUT":  # signed upload URL: no workspace key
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
            raise SystemExit("Agent37 declined access. Check the key, workspace and expiry in the dashboard.")
        if not 200 <= response.status < 300:
            detail = ""
            try:
                detail = json.loads(body).get("error", {}).get("message", "")[:200]
            except Exception:
                pass
            raise SystemExit(f"Agent37 {method} {parsed.path} returned HTTP {response.status} {detail}")
        return json.loads(body) if body and method != "PUT" else {}
    finally:
        conn.close()


def wait_for(url, finished, seconds, interval):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        result = request("GET", url)
        if result["status"] == finished:
            return result
        require(result["status"] not in ("failed", "canceled"), "Operation failed. See the dashboard logs.")
        time.sleep(interval)
    raise SystemExit("Timed out. Check status in the dashboard before retrying.")


def execute(identifier, command, user=None, check=True):
    require(re.fullmatch(r"[a-z0-9]{10}", identifier), "Use the 10-character instance ID.")
    body = {"command": command}
    if user:
        body["user"] = user
    result = request("POST", f"{SANDBOX}/instances/{identifier}/exec", body)
    if check:
        require(result.get("exit_code") == 0,
                f"Command failed (exit {result.get('exit_code')}): {result.get('stderr', '')[-400:]}")
    return result


def instance(identifier):
    require(re.fullmatch(r"[a-z0-9]{10}", identifier or ""), "Use the 10-character instance ID.")
    info = request("GET", f"{API}/instances/{identifier}")
    require(info.get("name") == CONFIG["name"], "That is not the neat-content instance. Nothing changed.")
    return info


def show_list(title, rows, fields):
    print(f"\n{title}")
    if not rows:
        print("  (none)")
    for row in rows:
        print("  " + "  ".join(f"{f}={row.get(f)}" for f in fields))


def status():
    bill = request("GET", f"{API}/billing")
    refill = bill.get("auto_top_up") or {}
    print(f"Wallet: ${bill.get('balance_usd')}  past due: {bill.get('past_due')}  "
          f"auto top-up: {refill.get('enabled', False)}")
    templates = request("GET", f"{API}/templates")
    rows = templates.get("data", templates) if isinstance(templates, dict) else templates
    rows = [t for t in rows if t.get("scope") == "workspace"]
    show_list("Workspace templates", rows, ["name", "revision", "status", "public"])
    insts = request("GET", f"{API}/instances")
    rows = insts.get("data", insts) if isinstance(insts, dict) else insts
    show_list("Instances", rows, ["id", "name", "template", "status", "resources", "auto_sleep"])
    for row in rows:
        backups = request("GET", f"{API}/instances/{row['id']}/backups", missing=True) or {}
        n = len(backups.get("data", []))
        print(f"  {row['id']}: {n} backup(s)")


def build(expected):
    tar = HERE / "build/context.tar.gz"
    require(tar.is_file(), "Run python3 -IB context.py first.")
    payload = tar.read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    require(digest == expected, "The context changed since you reviewed it. Run context.py again.")
    existing = request("GET", f"{API}/templates/{TEMPLATE}", missing=True)
    print("Existing template revision:", existing and existing.get("revision"))
    created = request("POST", f"{API}/template-builds", {"name": TEMPLATE, "size_bytes": len(payload)},
                      idempotency="neatcontent-" + digest)
    print("Build", created["id"], flush=True)
    request("PUT", created["upload_url"], payload)
    resource = f"{API}/template-builds/{created['id']}"
    request("POST", resource + "/start")
    print("Building (up to 45 minutes)...", flush=True)
    template = wait_for(resource, "succeeded", 2900, 15)["template"]
    published = request("GET", f"{API}/templates/{TEMPLATE}")
    require(published["scope"] == "workspace" and published["public"] is False
            and published["status"] == "ready" and published["image_digest"] == template["image_digest"],
            "Template is not private and ready with the built digest.")
    print(f"Template {TEMPLATE}@{template['revision']} ready, image {template['image_digest']}")


def create():
    template = request("GET", f"{API}/templates/{TEMPLATE}")
    require(template["status"] == "ready" and template["public"] is False, "Build the private template first.")
    cfg = {**CONFIG, "template": f"{TEMPLATE}@{template['revision']}"}
    cpu, mem, disk = (cfg["resources"][k] for k in ("cpu", "memory", "disk"))
    monthly = 0.80 * cpu + 0.70 * mem + 0.08 * disk
    approve(f"Create one instance from {cfg['template']}: {cpu} vCPU, {mem} GB RAM, {disk} GB disk, "
            f"sleep off, no public ports, outbound HTTPS only to Slack and Anthropic.\n"
            f"About ${monthly:.2f} a month while it exists and runs (disk only while stopped). "
            "Claude usage bills to your Anthropic account.", "CREATE")
    made = request("POST", f"{API}/instances", cfg, idempotency=f"neatcontent-create-{template['image_digest'][-16:]}")
    ident = made["id"]
    print("Instance", ident, flush=True)
    info = wait_for(f"{API}/instances/{ident}", "running", 300, 5)
    require(info["auto_sleep"] is False and not info.get("public_ports"), "Check settings in the dashboard.")
    print("Running. Next: python3 -IB agent37.py login", ident)


def login(identifier):
    instance(identifier)
    signed = request("POST", f"{API}/instances/{identifier}/signed-url", {"port": 7681})
    url = signed.get("url") or signed.get("signed_url")
    require(url and url.startswith("https://"), "No terminal URL returned.")
    subprocess.run(["/usr/bin/open", url], check=True)
    print("Opened the instance terminal in your browser. Run:  claude auth login")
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

SMOKE = r'''
set -e
T=$(mktemp -d)
fc-list | grep -q 'Instrument Sans' && echo 'fonts ok'
claude --version
cd "$T"
facet --doc t.facet --headless build '{"name":"Card","width":320,"padding":16,"fill":"#FFFFFF","column":[{"text":"Hello","font":"Instrument Sans 24/32 700"}]}' --preview t2.png
facet --doc t.facet --headless export --out . --node Card --format pdf --wait >/dev/null
facet --doc t.facet close >/dev/null
test -s t2.png && ls *.pdf >/dev/null && echo 'facet ok'
rm -rf "$T"
'''


def setup(identifier):
    instance(identifier)
    execute(identifier, HOOK)
    out = execute(identifier, SMOKE)["stdout"]
    print(out.strip())
    probe = execute(identifier, "cd /tmp && claude -p 'Reply with the single word ok' --output-format json "
                    "--max-turns 1", check=False)
    try:
        data = json.loads(probe["stdout"].strip().splitlines()[-1])
        ok = not data.get("is_error") and "ok" in str(data.get("result", "")).lower()
    except Exception:
        ok = False
    print("claude login works" if ok else "claude is not signed in yet: run `login` and `claude auth login`")
    execute(identifier, "nohup /opt/neatcontent/boot/start.sh >/dev/null 2>&1 &")
    print("Listener started (it waits for Slack tokens if they are not set yet).")


def read_secrets():
    require(SECRETS.is_file(), f"Create {SECRETS} first (see bot/README.md).")
    require(SECRETS.stat().st_mode & 0o077 == 0, f"chmod 600 {SECRETS} first.")
    values = {}
    for line in SECRETS.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, value = line.partition("=")
        name, value = name.strip(), value.strip().strip('"').strip("'")
        require(name in SLACK_KEYS, f"Unexpected name {name} in {SECRETS.name}. Allowed: {', '.join(SLACK_KEYS)}")
        values[name] = value
    for name, prefix in SLACK_KEYS.items():
        require(values.get(name), f"{name} is missing in {SECRETS.name}.")
        require(value_ok(values[name], prefix), f"{name} does not look right (value not shown).")
    require(values["NEATCONTENT_ALLOWED_USERS"] == "*" or
            all(re.fullmatch(r"[UW][A-Z0-9]{6,}", u.strip()) for u in values["NEATCONTENT_ALLOWED_USERS"].split(",")),
            "NEATCONTENT_ALLOWED_USERS must be * (anyone) or Slack member IDs like U0123ABCD, comma-separated.")
    return values


def value_ok(value, prefix):
    return value.startswith(prefix) and re.fullmatch(r"[!-~]+", value) is not None


def idle_or_stop(identifier, info):
    if info.get("status") == "running":
        busy = execute(identifier, "pgrep -f '[c]laude -p' >/dev/null && echo busy || echo idle", check=False)
        require("idle" in busy.get("stdout", ""), "A design job is running right now; try again when it has finished.")


def slack(identifier):
    info = instance(identifier)
    idle_or_stop(identifier, info)
    values = dict(CONFIG["env"], **read_secrets())
    if DEV_SECRETS.is_file():
        require(DEV_SECRETS.stat().st_mode & 0o077 == 0, f"chmod 600 {DEV_SECRETS} first.")
        for line in DEV_SECRETS.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() in DEV_KEYS and value.strip():
                values[name.strip()] = value.strip()
    if NEATLOGS_SECRETS.is_file():
        require(NEATLOGS_SECRETS.stat().st_mode & 0o077 == 0, f"chmod 600 {NEATLOGS_SECRETS} first.")
        for line in NEATLOGS_SECRETS.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() in ("NEATLOGS_API_KEY", "NEATLOGS_ENDPOINT", "NEATLOGS_PROJECT_ID") and value.strip():
                values[name.strip()] = value.strip()
    if GITHUB_SECRETS.is_file():
        require(GITHUB_SECRETS.stat().st_mode & 0o077 == 0, f"chmod 600 {GITHUB_SECRETS} first.")
        for line in GITHUB_SECRETS.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GITHUB_TOKEN" and value.strip():
                require(value.strip().startswith("github_pat_"),
                        "GITHUB_TOKEN must be a fine-grained token (github_pat_…), read-only; a classic token can push.")
                values["GITHUB_TOKEN"] = value.strip()
    if QAT_LINK.is_file():
        link = QAT_LINK.read_text().splitlines()[0].strip()
        if link.startswith("https://" + QAT_LINK_HOST):
            values["QAT_START_LINK"] = link
        else:
            print("Skipping the QAT start link: it looks different from what I expect (not shown).")
    approve(f"Put {', '.join(sorted(k for k in values if k not in CONFIG['env']))} on the instance, "
            f"allow {len(HOSTS)} hosts (incl. dev.neatlogs.com), and restart it.", "SLACK")
    patched = request("PATCH", f"{API}/instances/{identifier}", {"env": values, "network": {"allow": HOSTS}})
    require(patched.get("id") == identifier, "Patch not confirmed.")
    if info["status"] == "running":
        request("POST", f"{API}/instances/{identifier}/restart")
        wait_for(f"{API}/instances/{identifier}", "running", 300, 5)
    print("Restarted. Mention the bot in your test channel; `logs` shows the listener.")


SSH_SETUP = r"""
set -e
mkdir -p -m 700 ~/.ssh
[ -f ~/.ssh/github_app_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C 'neatcontent@agent37 read-only neatlogs-app' -f ~/.ssh/github_app_ed25519
[ -f ~/.ssh/qat_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -C 'neatcontent@agent37' -f ~/.ssh/qat_ed25519
cat > ~/.ssh/config <<CFG
Host github.com
  HostName ssh.github.com
  Port 443
  User git
  IdentityFile ~/.ssh/github_app_ed25519
  IdentitiesOnly yes
Host qat
  HostName QAT_HOST
  User <you>
  IdentityFile ~/.ssh/qat_ed25519
  IdentitiesOnly yes
  ServerAliveInterval 30
CFG
chmod 600 ~/.ssh/config
printf '%s\n' KNOWN > ~/.ssh/known_hosts
chmod 644 ~/.ssh/known_hosts
echo GITHUB_PUB; cat ~/.ssh/github_app_ed25519.pub
echo QAT_PUB; cat ~/.ssh/qat_ed25519.pub
"""


def keys(identifier):
    """Make the bot's two SSH keys on the instance (private halves never leave it); print the public halves."""
    instance(identifier)
    known = subprocess.run(["ssh-keygen", "-F", QAT_HOST], capture_output=True, text=True).stdout
    known = [l for l in known.splitlines() if l and not l.startswith("#")]
    require(known, f"No known host key for {QAT_HOST} on this Mac; ssh qat once first.")
    github = [f"[ssh.github.com]:443 {k}" for k in (
        "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl",)]
    lines = [f"{QAT_HOST} {' '.join(l.split()[1:])}" for l in known] + github
    script = SSH_SETUP.replace("QAT_HOST", QAT_HOST).replace(
        "KNOWN", " ".join("'" + l + "'" for l in lines))
    out = execute(identifier, script)["stdout"]
    print(out.strip())


CHECK = r"""
facet --version
curl -s -m 5 127.0.0.1:9222/json/version | grep -o '"Browser": "[^"]*"'
echo "running now: $(pgrep -c -f '[c]laude -p')"
grep -E 'requests from|Bolt app is running|picked up' ~/neatcontent/logs/listener.log | tail -2 | cut -c1-120
"""


SAMPLES = r"""cd ~
N=${N:-4}
{ ls -t .claude/projects/*/*.jsonl 2>/dev/null | head -n $N
  ls -t neatcontent/jobs/*/progress/*.jsonl 2>/dev/null | head -n $((N*2))
  ls neatcontent/jobs.jsonl 2>/dev/null; } | while read -r f; do echo "$(stat -c %s "$f") $(sha256sum "$f" | cut -c1-64) $f"; done
"""
CHUNK = 150_000


def samples(identifier, out):
    """Copy the newest job transcripts, step records and the job log here. Read-only on the box."""
    import base64, shlex
    instance(identifier)
    dest = Path(out).expanduser()
    for line in execute(identifier, SAMPLES)["stdout"].split("\n"):
        if not line.strip():
            continue
        size, digest, name = line.split(" ", 2)
        require(".." not in name and not name.startswith("/"), f"Odd path {name!r}")
        parts = []
        for start in range(0, int(size), CHUNK):
            cmd = f"tail -c +{start + 1} ~/{shlex.quote(name)} | head -c {CHUNK} | base64 -w0"
            parts.append(base64.b64decode(execute(identifier, cmd)["stdout"].strip()))
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        body = b"".join(parts)
        import hashlib as _h
        ok = len(body) == int(size) and _h.sha256(body).hexdigest() == digest
        target.write_bytes(body)
        print(name, size, "ok" if ok else "MISMATCH (file changed or output cut)")


GH_LOGIN = r"""
if gh auth status -h github.com >/dev/null 2>&1; then gh auth status -h github.com 2>&1 | grep -E 'Logged in|scopes'; exit 0; fi
mkdir -p ~/neatcontent/logs; L=~/neatcontent/logs/gh-login.log; rm -f $L
cat > /tmp/gh_device.py <<'PY'
import json, subprocess, sys, time, urllib.parse, urllib.request
CLIENT = "178c6fc778ccc68e1d6a"  # GitHub CLI's public OAuth app
def post(url, data):
    req = urllib.request.Request(url, urllib.parse.urlencode(data).encode(), {"Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))
log = open(sys.argv[1], "a", buffering=1)
d = post("https://github.com/login/device/code", {"client_id": CLIENT, "scope": "repo read:org"})
log.write(f"one-time code: {d['user_code']}\n")
wait = d.get("interval", 5)
deadline = time.time() + d.get("expires_in", 900)
while time.time() < deadline:
    time.sleep(wait)
    r = post("https://github.com/login/oauth/access_token", {"client_id": CLIENT, "device_code": d["device_code"],
             "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
    if "access_token" in r:
        p = subprocess.run(["gh", "auth", "login", "-h", "github.com", "-p", "https", "--with-token"],
                           input=r["access_token"], text=True, capture_output=True)
        subprocess.run(["gh", "auth", "setup-git", "-h", "github.com"], capture_output=True)
        log.write("signed in\n" if p.returncode == 0 else f"gh refused the token: {p.stderr.strip()[-200:]}\n")
        break
    if r.get("error") == "slow_down":
        wait += 5
    elif r.get("error") not in ("authorization_pending",):
        log.write(f"stopped: {r.get('error')}\n")
        break
else:
    log.write("code expired\n")
PY
nohup python3 /tmp/gh_device.py $L >/dev/null 2>&1 &
for i in $(seq 1 20); do grep -q 'one-time code' $L 2>/dev/null && break; sleep 1; done
cat $L
"""


def ghlogin(identifier):
    """Allow GitHub's hosts, then start gh's device sign-in on the box and print the one-time code.
    The owner enters it at https://github.com/login/device. Run again to see the signed-in state."""
    instance(identifier)
    patched = request("PATCH", f"{API}/instances/{identifier}", {"network": {"allow": HOSTS}})
    require(patched.get("id") == identifier, "Network patch not confirmed.")
    print(execute(identifier, GH_LOGIN, check=False).get("stdout", "").strip())
    print("Enter the code at https://github.com/login/device (signed in as the account the bot should read as).")


CODE_SMOKE = r"""
export PATH=/usr/local/bin:$PATH
echo "== app-code"; timeout 600 app-code 2>&1 | tail -2
N=$(gh pr list --repo neatlogs/neatlogs-app -L 1 --json number -q '.[0].number' 2>&1)
echo "== newest PR: $N"; timeout 300 app-code pr "$N" 2>&1 | tail -4
echo "== ai repo"; timeout 600 app-code ai 2>&1 | tail -1
echo "== push blocked"; git -C ~/code/neatlogs-app remote get-url --push origin
echo "== tools"; fk --version 2>&1 | head -1; ls ~/.claude/skills | tr '\n' ' '; echo
"""


LANES_SMOKE = r"""
export PATH=/usr/local/bin:$PATH
D=$(mktemp -d); E=~/.claude/skills/workflow-lanes/examples/2026-11-12-dismiss
cp $E/* $D/ 2>/dev/null; cd $D
timeout 300 fk build dismiss.spec.json --file $D/lanes.facet --page Workflows --no-show 2>&1 | grep -E 'Built|wrote|error|Error' | head -4
timeout 300 fk pdf --file $D/lanes.facet --page Workflows $D/lanes.pdf 2>&1 | tail -2
ls -l $D/*.pdf $D/*.png 2>/dev/null | awk '{print $5, $9}'
facet --doc $D/lanes.facet close >/dev/null 2>&1; rm -rf $D
"""


def lanes(identifier):
    """A workflow-lanes plate built and exported to PDF on the box, from the skill's own example."""
    instance(identifier)
    print(execute(identifier, LANES_SMOKE, check=False).get("stdout", "").strip())


PROGRESS = r"""
P=$(ls -t ~/neatcontent/jobs/*/progress/*.jsonl 2>/dev/null | head -1); echo "$P"
python3 - "$P" <<'PY'
import json, sys
seen = {}
for line in open(sys.argv[1]):
    try: r = json.loads(line)
    except ValueError: continue
    seen.setdefault(r.get("id"), {}).update(r)
for c in seen.values():
    print(("ok " if c.get("event") == "done" and c.get("code") == 0 else ".. " if c.get("event") != "done" else "x  ")
          + (c.get("meso") or "")[:50] + " | " + (c.get("micro") or "")[:90])
PY
ls -t ~/neatcontent/jobs/*/out/*/ 2>/dev/null | head -8
"""


PDF_HOW = r"""
F=$(ls -t ~/.claude/projects/*${THREAD:?set THREAD to CHANNEL-THREADTS}*/*.jsonl 2>/dev/null | head -1); echo "$F"
python3 - "$F" <<'PY'
import json, sys
for line in open(sys.argv[1]):
    try: r = json.loads(line)
    except ValueError: continue
    c = (r.get("message") or {}).get("content")
    if not isinstance(c, list): continue
    for b in c:
        if b.get("type") == "tool_use":
            s = json.dumps(b.get("input"))
            if "pdf" in s.lower(): print(r.get("timestamp", "")[11:19], b["name"], s[:400])
        if b.get("type") == "tool_result":
            t = json.dumps(b.get("content"))
            if "pdf" in t.lower() and len(t) < 3000: print("   ->", t[:300])
PY
P=$(ls -t ~/neatcontent/jobs/*/out/*/*.pdf 2>/dev/null | head -1)
python3 - "$P" <<'PY'
import re, sys
b = open(sys.argv[1], "rb").read()
print("bytes", len(b), "pages", len(re.findall(rb"/Type\s*/Page[^s]", b)),
      "images", len(re.findall(rb"/Subtype\s*/Image", b)), "fonts", len(re.findall(rb"/Type\s*/Font", b)),
      "mediabox", re.findall(rb"/MediaBox\s*\[[^\]]*\]", b)[:2], "producer", re.findall(rb"/Producer\s*\(([^)]*)\)", b)[:1])
PY
"""


def pdfhow(identifier):
    """How one thread's job made its PDF: its pdf-related calls and results. Read-only."""
    instance(identifier)
    print(execute(identifier, PDF_HOW, check=False).get("stdout", "").strip())


def progress(identifier):
    """The newest job's plan steps, and what it has made so far. Read-only."""
    instance(identifier)
    print(execute(identifier, PROGRESS, check=False).get("stdout", "").strip())


def smoke(identifier):
    """Code access and new tools on the box: clone, newest PR, ai repo, push blocked, fk, skills."""
    instance(identifier)
    print(execute(identifier, CODE_SMOKE, check=False).get("stdout", "").strip())


def check(identifier):
    """Browser and dev sign-in health on the instance. Prints no secrets."""
    instance(identifier)
    print(execute(identifier, CHECK, check=False).get("stdout", "").strip())


def update(identifier, revision):
    info = instance(identifier)
    target = f"{TEMPLATE}@{revision}"
    template = request("GET", f"{API}/templates/{target}")
    require(template.get("status") == "ready" and template.get("public") is False, f"{target} is not ready.")
    if info.get("status") == "running":
        busy = execute(identifier, "pgrep -f '[c]laude -p' >/dev/null && echo busy || echo idle", check=False)
        require("idle" in busy.get("stdout", ""), "A design job is running right now; try again when it has finished.")
    print(f"Moving {identifier} from {info.get('template')} to {target}. The disk (/home/node) is kept.")
    request("POST", f"{API}/instances/{identifier}/update", {"template": target})
    time.sleep(10)
    info = wait_for(f"{API}/instances/{identifier}", "running", 600, 5)
    require(str(info.get("template_revision")) == str(revision), "Revision not confirmed; check the dashboard.")
    print(f"Updated to {target}. Env kept: {sorted((info.get('env') or {}).keys()) or 'not reported'}")


def logs(identifier):
    instance(identifier)
    out = execute(identifier, "tail -n 40 ~/neatcontent/logs/listener.log 2>/dev/null; "
                  "tail -n 5 ~/neatcontent/jobs.jsonl 2>/dev/null", check=False)["stdout"]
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
    parser.add_argument("action", choices=["status", "build", "create", "login", "setup", "slack",
                                           "logs", "stop", "start", "update", "keys", "check", "samples", "ghlogin", "smoke", "lanes", "progress", "pdfhow"])
    parser.add_argument("arg", nargs="?", help="instance ID, or the context sha256 for build")
    parser.add_argument("revision", nargs="?", help="template revision for update")
    args = parser.parse_args()
    global KEY
    KEY = operator_key()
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
    elif args.action == "slack":
        slack(args.arg)
    elif args.action == "update":
        require(re.fullmatch(r"[0-9]+", args.revision or ""), "Pass the template revision number.")
        update(args.arg, args.revision)
    elif args.action == "pdfhow":
        pdfhow(args.arg)
    elif args.action == "progress":
        progress(args.arg)
    elif args.action == "lanes":
        lanes(args.arg)
    elif args.action == "smoke":
        smoke(args.arg)
    elif args.action == "ghlogin":
        ghlogin(args.arg)
    elif args.action == "samples":
        samples(args.arg, args.revision or "./samples")
    elif args.action == "check":
        check(args.arg)
    elif args.action == "keys":
        keys(args.arg)
    elif args.action == "logs":
        logs(args.arg)
    else:
        lifecycle(args.arg, args.action)


if __name__ == "__main__":
    main()
