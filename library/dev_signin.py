#!/usr/bin/env python3
"""dev-signin: sign the bot's browser (127.0.0.1:9222) in to the Neatlogs dev site.

Reads ~/.designbot-secrets/dev.env (written at boot, 0600). Fills the two-step form (email, then
password) by its fields; the password reaches the browser over stdin only and is never printed.
Prints only: already signed in / signed in / what went wrong.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SECRETS = Path.home() / ".designbot-secrets" / "dev.env"
CDP = os.environ.get("DEVSIGNIN_CDP", "9222")
AB = ["agent-browser", "--session", "dev-signin"] + (["--cdp", CDP] if CDP else [])

SET = ("(sel, v) => { const el = document.querySelector(sel); if (!el) return 'missing';"
       " Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, v);"
       " el.dispatchEvent(new Event('input', {bubbles: true})); return 'ok'; }")
CLICK = ("(label) => { const b = [...document.querySelectorAll('button')].find(x => x.innerText.trim()"
         ".toLowerCase() === label && !x.disabled); if (!b) return 'missing'; b.click(); return 'ok'; }")
EMAIL = 'input[type=email], input[placeholder*="email" i]'
PASSWORD = 'input[type=password]'


def ab(*args, stdin=None, timeout=45):
    try:
        return subprocess.run(AB + list(args), input=stdin, capture_output=True, text=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        return ""


def js(fn, *args):
    return f"({fn})({', '.join(json.dumps(a) for a in args)})"


def wait_for(selector, seconds=20):
    for _ in range(seconds * 2):
        if "true" in ab("eval", f"!!document.querySelector({json.dumps(selector)})"):
            return True
        time.sleep(0.5)
    return False


def on_auth():
    return "/auth" in ab("get", "url")


def main():
    if not SECRETS.is_file():
        print("No dev sign-in is configured on this server.")
        return 2
    env = dict(l.split("=", 1) for l in SECRETS.read_text().splitlines() if "=" in l)
    url = env.get("DEV_NEATLOGS_URL", "https://dev.neatlogs.com").rstrip("/")
    email, password = env.get("DEV_NEATLOGS_EMAIL"), env.get("DEV_NEATLOGS_PASSWORD")
    if not (email and password):
        print("The dev sign-in is incomplete on this server.")
        return 2
    ab("open", f"{url}/auth?intent=signin", timeout=60)
    time.sleep(2)
    if not on_auth():
        print("Already signed in to dev.")
        return 0
    if wait_for(EMAIL, 15):
        ab("eval", js(SET, EMAIL, email))
        time.sleep(0.5)
        ab("eval", js(CLICK, "continue"))
    if not wait_for(PASSWORD, 20):
        print("The dev sign-in page looks different from what I expect; sign-in not done.")
        return 3
    # The password goes in over stdin as one batch, never on a command line.
    ab("batch", stdin=json.dumps([["eval", js(SET, PASSWORD, password)]]))
    time.sleep(0.5)
    ab("eval", js(CLICK, "sign in"))
    for _ in range(30):
        time.sleep(1)
        if not on_auth():
            print("Signed in to dev.")
            return 0
    print("Sign-in to dev did not go through.")
    return 3


if __name__ == "__main__":
    sys.exit(main())
