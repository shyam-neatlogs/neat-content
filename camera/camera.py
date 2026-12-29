"""The Camera: opens our dev site in a real browser, does a few simple steps and films them.

It runs on its own machine, next to a browser that somebody signed in to dev once. The bot sends it steps by name ("open",
"click", "scroll"); it never gets code to run, and it opens one site only. Every picture is a sharp still of the real page at
twice its size. The film is put together from those stills, so nothing is dropped and nothing is made up: only the cursor and
the slow move closer are drawn by us.

  python3 camera.py serve           wait for the bot (needs CAMERA_SECRET or ~/camera/secret)
  python3 camera.py try STEPS.json  one take without the bot, for testing
"""
from __future__ import annotations

import base64
import hmac
import json
import os
import re
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE = "dev.neatlogs.com"
HOME = Path(os.environ.get("CAMERA_HOME", str(Path.home() / "camera")))
SESSION = HOME / "session.json"  # the sign-in, readable by this user only
W, H, SHARP = 1600, 900, 2
MOST_SECONDS, MOST_STEPS = 90, 40
IDLE = 240  # a take nobody continues is closed after this
# The projects a film may show: ours, never one named after a customer. {"org": id, "projects": {name: id}}; the first is the usual one.
PROJECTS = HOME / "projects.json"
KINDS = ("project", "open", "wait", "click", "click_row", "type", "press", "hover", "scroll", "look", "pause")
KEYS = ("Escape", "Enter", "Tab", "ArrowDown", "ArrowUp", "ArrowLeft", "ArrowRight", "Home", "End")
# Words on a button that change, send, pay for or end something. A film never needs them.
RISKY = re.compile(r"\b(delete|remove|invite|pay|upgrade|downgrade|subscribe|checkout|send|disconnect|revoke|archive|unarchive|merge|"
                   r"sign out|log ?out|leave|transfer|rotate|regenerate|reset|publish|deploy|start experiment|start capture|save|"
                   r"push to|copy prompt|approve|resolve|close incident|reopen|enable|disable|turn (?:on|off)|buy|cancel plan)\b", re.I)
# The same promise once more on the wire: these requests never leave the browser.
CHANGES = ("DELETE", "PUT", "PATCH")
NEVER = re.compile(r"/(?:billing|checkout|invit\w*|members?|api-?keys?|sign-?out|signout|disconnect|revoke|delete|remove|send-test|test-send|secrets?)(?:/|$|\?)", re.I)

HIDE = r"""
(() => {
  const SECRET = /[\w.+-]+@[\w-]+\.[\w.]+|\b(?:sk|pk|nl|xox[a-z]|ghp|gho|key)[-_][\w-]{12,}|\b[A-Za-z0-9_-]{40,}\b/;
  const hide = root => {
    if (!root) return;
    const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) {
      const p = n.parentElement;
      if (p && !p.dataset.hid && SECRET.test(n.nodeValue) && !/^(SCRIPT|STYLE)$/.test(p.tagName)) { p.dataset.hid = 1; p.style.filter = 'blur(7px)'; }
    }
    for (const i of (root.querySelectorAll ? root.querySelectorAll('input,textarea') : []))
      if (SECRET.test(i.value || '')) i.style.filter = 'blur(7px)';
  };
  const go = () => {
    const mine = document.createElement('style');
    mine.textContent = '[aria-label^="Account menu"]{filter:blur(7px)!important}';
    document.head.append(mine);
    hide(document.body);
    new MutationObserver(all => { for (const m of all) hide(m.type === 'characterData' ? m.target.parentElement : m.target); })
      .observe(document.body, {subtree: true, childList: true, characterData: true});
    const s = document.createElement('style');
    s.textContent = '*{caret-color:auto} ::-webkit-scrollbar{display:none} nextjs-portal,[data-nextjs-toast]{display:none!important}';
    document.head.append(s);
  };
  document.body ? go() : addEventListener('DOMContentLoaded', go);
})();
"""

# What is on the page, in words: what can be pressed, and where.
SEEN = r"""
() => {
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 4 && r.height > 4 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && s.visibility !== 'hidden' && s.opacity !== '0'; };
  const say = e => (e.getAttribute('aria-label') || e.placeholder || e.innerText || e.title || '').replace(/\s+/g, ' ').trim().slice(0, 90);
  const out = [], had = new Set();
  for (const e of document.querySelectorAll('button,a[href],[role=button],[role=tab],[role=menuitem],[role=option],[role=switch],[role=combobox],input,textarea,select,tr[data-state],tbody tr,h1,h2,h3')) {
    if (!vis(e)) continue;
    const kind = e.getAttribute('role') || {A: 'link', TR: 'row', INPUT: 'field', TEXTAREA: 'field'}[e.tagName] || e.tagName.toLowerCase(), name = say(e);
    if (!name || had.has(kind + name)) continue;
    had.add(kind + name); out.push(kind + ': ' + name + (e.disabled ? ' (off)' : ''));
    if (out.length > 90) break;
  }
  return out;
}
"""

BUSY = r"""() => [...document.querySelectorAll('.animate-pulse,.animate-spin,[aria-busy=true],[data-slot=skeleton],[class*=skeleton i]')]
  .filter(e => { const r = e.getBoundingClientRect(); return r.width > 24 && r.height > 8 && r.bottom > 0 && r.top < innerHeight; }).length"""

# The part of the page that scrolls, at a point.
SCROLLER = r"""
([x, y]) => {
  let e = document.elementFromPoint(x, y);
  for (; e; e = e.parentElement) if (e.scrollHeight > e.clientHeight + 40 && /auto|scroll/.test(getComputedStyle(e).overflowY)) break;
  if (!e) e = [...document.querySelectorAll('main,main *,div')].filter(d => d.scrollHeight > d.clientHeight + 40 && d.clientHeight > 300 && /auto|scroll/.test(getComputedStyle(d).overflowY)).sort((a, b) => b.clientHeight * b.clientWidth - a.clientHeight * a.clientWidth)[0] || document.scrollingElement;
  window.__scroller = e; e.style.scrollBehavior = 'auto';
  return [e.scrollTop, e.scrollHeight - e.clientHeight];
}
"""


class Stop(Exception):
    """A step that could not be done, in words for the person and the agent."""


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def check(steps) -> list[dict]:
    """Only our own step names with plain values. Anything else is refused before the browser moves."""
    if not isinstance(steps, list) or not steps or len(steps) > MOST_STEPS:
        raise Stop(f"Give 1 to {MOST_STEPS} steps.")
    out = []
    for s in steps:
        kind = next((k for k in KINDS if isinstance(s, dict) and k in s), None)
        if not kind or set(s) - {kind, "into", "unsure"}:
            raise Stop(f"Not a step I know: {json.dumps(s)[:120]}")
        v = s[kind]
        if kind in ("pause", "scroll", "click_row"):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise Stop(f"{kind} needs a number.")
            v = {"pause": min(max(float(v), 0), 8), "scroll": min(max(int(v), -4000), 4000), "click_row": min(max(int(v), 1), 30)}[kind]
        elif not isinstance(v, str) or not v.strip() or len(v) > 300:
            raise Stop(f"{kind} needs a short text.")
        if kind == "open":
            url = urllib.parse.urlparse(urllib.parse.urljoin(f"https://{SITE}/", v))
            if url.scheme != "https" or url.netloc != SITE or url.path.startswith("/api/"):
                raise Stop(f"I only open pages of {SITE}.")
            v = url.geturl()
        if kind == "press" and v not in KEYS:
            raise Stop(f"I only press {', '.join(KEYS)}.")
        out.append({"kind": kind, "value": v, "into": str(s.get("into") or "")[:200], "unsure": bool(s.get("unsure"))})
    return out


def projects() -> dict:
    try:
        return json.loads(PROJECTS.read_text())
    except (OSError, ValueError):
        return {"org": "", "projects": {}}


# What the site shows when its own server did not answer. Worth another try before anybody hears of it.
BROKEN = r"""() => /Unable to load|API returned|unavailable\s*\n|couldn.t (?:be )?load|Something went wrong|failed to load/i.test((document.querySelector('main') || document.body).innerText.replace(/Trace progress unavailable/g, ''))"""


class Take:
    """One film being recorded: the open page, the stills so far, and what every frame shows."""

    def __init__(self, browser, folder: Path, fps: int):
        self.folder, self.fps = folder, fps
        folder.mkdir(parents=True, exist_ok=True)
        self.ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=SHARP, reduced_motion="reduce", locale="en-US",
                                       color_scheme="light", timezone_id="Asia/Kolkata", accept_downloads=False,
                                       storage_state=str(SESSION) if SESSION.is_file() else None)
        self.ctx.add_init_script(HIDE)
        self.ctx.route("**/*", self.guard)
        self.page = self.ctx.new_page()
        self.page.set_default_timeout(8000)
        self.ctx.on("page", lambda p: p.close() if p != self.page else None)  # no second windows
        self.page.on("dialog", lambda d: d.dismiss())
        self.stills = 0
        self.frames: list[dict] = []   # {a, b, mix, x, y, down, zoom: (cx, cy, z)}
        self.places: list[dict] = []   # {at, what, box}
        self.refused: list[str] = []
        self.hosts: set[str] = set()
        self.x, self.y = W * 0.62, H * 0.7
        self.zoom = (W / 2, H / 2, 1.0)
        self.now = None
        self.ours = projects()
        self.project = next(iter(self.ours["projects"].values()), "")
        self.views: list[dict] = []    # a small picture after every step that shows something new
        self.touched = time.time()

    # ---- the wall ----
    def guard(self, route) -> None:
        r = route.request
        url = urllib.parse.urlparse(r.url)
        asked = urllib.parse.parse_qs(url.query).get("projectId", [""])[0]
        other = r.is_navigation_request() and asked and self.ours["projects"] and asked not in self.ours["projects"].values()
        away = other or r.is_navigation_request() and r.frame == self.page.main_frame and url.netloc != SITE and url.scheme.startswith("http")
        if away or r.method in CHANGES or (r.method == "POST" and NEVER.search(url.path)):
            self.refused.append(f"{r.method} {url.netloc}{url.path}"[:160])
            return route.abort()
        if url.netloc:
            self.hosts.add(url.netloc)
        route.continue_()

    # ---- stills and frames ----
    def still(self) -> int:
        self.stills += 1
        self.page.screenshot(path=str(self.folder / f"{self.stills:04d}.jpg"), type="jpeg", quality=94, caret="initial")
        return self.stills

    def add(self, a: int, b: int | None = None, mix: float = 0.0, down: float = 0.0) -> None:
        if len(self.frames) >= MOST_SECONDS * self.fps:
            raise Stop(f"That is longer than {MOST_SECONDS} seconds.")
        self.frames.append({"a": a, "b": b, "mix": mix, "x": self.x, "y": self.y, "down": down, "zoom": self.zoom})

    def hold(self, seconds: float) -> None:
        for _ in range(round(seconds * self.fps)):
            self.add(self.now)

    def become(self, new: int, seconds: float = 0.22) -> None:
        """From what we saw to what is there now."""
        if self.now is not None:
            n = max(1, round(seconds * self.fps))
            for i in range(1, n):
                self.add(self.now, new, ease(i / n))
        self.now = new

    def settled(self, most: float = 15) -> None:
        """Wait until the page has stopped changing. The wait itself is not in the film."""
        last, same, end = None, 0, time.time() + most
        while time.time() < end:
            try:
                busy = self.page.evaluate(BUSY)
                text = self.page.evaluate("() => location.href + document.body.innerText.length + '|' + document.querySelectorAll('*').length + '|' + document.querySelectorAll('canvas,svg path,svg rect').length")
            except Exception:  # the page is changing under us
                busy, text = 1, None
            same = same + 1 if text and text == last and not busy else 0
            if same >= 3:
                return
            last = text
            self.page.wait_for_timeout(250)

    def move(self, x: float, y: float) -> None:
        far = ((x - self.x) ** 2 + (y - self.y) ** 2) ** 0.5
        if far < 2:
            return
        n, x0, y0 = max(6, round((0.32 + min(far, 1400) / 2600) * self.fps)), self.x, self.y
        bend = min(60, far * 0.08)
        for i in range(1, n + 1):
            t = ease(i / n)
            self.x, self.y = x0 + (x - x0) * t, y0 + (y - y0) * t - bend * 4 * t * (1 - t)
            self.add(self.now)
        self.page.mouse.move(x, y)

    def near(self, box: dict, z: float) -> None:
        """Where the film moves closer: the middle of what matters, never so close that it is cut off."""
        fit = min(W / (box["width"] + 220), H / (box["height"] + 160))
        self.zoom = (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, max(1.0, min(z, fit)))

    def wide(self) -> None:
        self.zoom = (W / 2, H / 2, 1.0)

    # ---- finding things by the words on them ----
    def find(self, text: str, press: bool = False, wait: float = 6):
        p, exact = self.page, re.compile(rf"^\s*{re.escape(text)}\s*$", re.I)
        # A name may carry a count or a badge after it ("New 3").
        starts = re.compile(rf"^\s*{re.escape(text)}\b", re.I) if re.match(r"\w", text[-1:]) else re.compile(re.escape(text), re.I)
        tries = [lambda n: [p.get_by_role(r, name=n) for r in ("button", "tab", "link", "menuitem", "option", "radio", "checkbox", "combobox", "switch", "textbox")],
                 lambda n: [p.get_by_label(n), p.get_by_placeholder(n), p.get_by_text(n)]]
        ways = [w for n in (exact, starts) for t in (tries if press else tries[::-1]) for w in t(n)] + [p.get_by_text(text)]
        end, off, listed = time.time() + wait, None, None
        while True:
            for way in ways:
                try:
                    for i in range(min(way.count(), 6)):
                        one = way.nth(i)
                        box = one.bounding_box() if one.is_visible() else None
                        if not box or box["width"] < 3 or box["height"] < 3:
                            continue
                        # "Finished" is a tab, and also a word in every row under it. The tab is what a person means.
                        if press and one.evaluate("e => !!e.closest('tbody tr, [role=row]')"):
                            listed = listed or (one, box)
                            continue
                        if 0 <= box["y"] + box["height"] / 2 <= H and 0 <= box["x"] + box["width"] / 2 <= W:
                            return one, box
                        off = off or (one, box)
                except Exception:
                    continue
            off = off or listed
            if off or time.time() > end:
                break
            p.wait_for_timeout(300)
        if not off:
            raise Stop(f"I cannot find \u201c{text}\u201d on the page.")
        return off

    def bring(self, one, box: dict) -> dict:
        """Scroll until it is in view, as a person would."""
        if box["y"] < 60 or box["y"] + min(box["height"], 300) > H - 60:
            self.scroll(box["y"] - H * 0.36, at=(min(max(box["x"] + box["width"] / 2, 5), W - 5), H / 2))
            box = one.bounding_box() or box
        if not (-5 <= box["y"] + box["height"] / 2 <= H + 5):
            one.scroll_into_view_if_needed()
            self.become(self.still())
            box = one.bounding_box() or box
        return box

    def mark(self, what: str, box: dict) -> None:
        x0, y0, x1, y1 = max(box["x"], 0), max(box["y"], 0), min(box["x"] + box["width"], W), min(box["y"] + box["height"], H)
        self.places.append({"at": round(len(self.frames) / self.fps, 2), "what": what,
                            "box": [round(x0 / W, 4), round(y0 / H, 4), round(max(x1 - x0, 1) / W, 4), round(max(y1 - y0, 1) / H, 4)]})

    # ---- the steps ----
    def do(self, s: dict) -> None:
        self.touched = time.time()
        kind, v = s["kind"], s["value"]
        if kind == "project":
            if v not in self.ours["projects"]:
                raise Stop(f"I may only show these projects: {', '.join(self.ours['projects'])}.")
            self.project = self.ours["projects"][v]
        elif kind == "open":
            if self.project:
                v += ("&" if "?" in v else "?") + urllib.parse.urlencode({"orgId": self.ours["org"], "projectId": self.project})
            for again in range(4):
                self.page.goto(v, wait_until="domcontentloaded", timeout=30000)
                self.settled(25)
                if again == 3 or re.search(r"/(sign-?in|login)\b", self.page.url) or not self.page.evaluate(BROKEN):
                    break
                self.page.wait_for_timeout(1500 * (again + 1))
            if re.search(r"/(sign-?in|login)\b", self.page.url):
                raise Stop("SIGNED OUT")
            self.wide()
            self.become(self.still())
            self.hold(0.6)
        elif self.now is None:
            raise Stop("Open a page first.")
        elif kind == "wait":
            self.find(v, wait=15)
            self.settled(6)
            self.become(self.still())
        elif kind == "pause":
            self.settled(4)
            self.become(self.still(), 0.1)
            self.hold(v)
        elif kind == "look":
            one, box = self.find(v)
            box = self.bring(one, box)
            self.mark(v, box)
            self.near(box, 1.5)
            self.hold(1.3)
        elif kind == "scroll":
            self.wide()
            self.scroll(v)
            self.hold(0.35)
        elif kind == "press":
            self.page.keyboard.press(v)
            self.settled()
            self.become(self.still())
            self.hold(0.3)
        elif kind == "type":
            self.type(v, s["into"])
        elif kind in ("click", "hover"):
            one, box = self.find(v, press=True)
            self.point(one, box, v, kind == "click")
        elif kind == "click_row":
            rows = self.page.locator("tbody tr:has(td):visible, [role=row]:has([role=cell]):visible, [role=row]:has([role=gridcell]):visible")
            try:
                rows.nth(int(v) - 1).wait_for(timeout=8000)
            except Exception:
                raise Stop("There is no such row in a list on this page.")
            row = rows.nth(int(v) - 1)
            self.point(row, row.bounding_box(), f"row {v}", True)

    def point(self, one, box: dict, name: str, click: bool) -> None:
        if click:
            words = " ".join(filter(None, (one.get_attribute("aria-label"), (one.inner_text() or "")[:120] if "row" not in name else "", name)))
            if RISKY.search(words) and not name.startswith("row "):
                raise Stop(f"I do not press \u201c{name}\u201d: it can change, send or cost something.")
            if box["y"] < 60 and box["x"] < 200:
                raise Stop("I do not open the project menu: it lists projects that are not ours to show. Use the project step.")
            if one.get_attribute("role") == "switch":
                raise Stop("I do not flip switches: that changes a setting.")
        box = self.bring(one, box)
        wide = box["width"] > 700
        self.near(box, 1.0 if wide else 1.35)
        x = box["x"] + (min(260, box["width"] * 0.3) if wide else box["width"] / 2)
        self.move(x, box["y"] + box["height"] / 2)
        self.page.wait_for_timeout(120)
        self.become(self.still(), 0.1)
        self.mark(name, box)
        self.hold(0.25)
        if not click:
            return self.hold(0.5)
        n = max(4, round(0.2 * self.fps))
        before = self.page.url
        self.page.mouse.click(self.x, self.y)
        for i in range(n):
            self.add(self.now, down=1 - i / n)
        self.settled()
        if re.search(r"/(sign-?in|login)\b", self.page.url):
            raise Stop("SIGNED OUT")
        if self.page.url != before:
            self.wide()
        self.become(self.still())
        self.hold(0.45)
        self.wide()

    def type(self, text: str, into: str) -> None:
        one, box = self.find(into, press=True) if into else (None, None)
        if one is not None:
            if one.evaluate("e => !e.matches('input,textarea,[contenteditable=true]') && !e.querySelector('input,textarea,[contenteditable=true]')"):
                raise Stop(f"\u201c{into}\u201d is not a field to type in.")
            box = self.bring(one, box)
            self.near(box, 1.4)
            self.move(box["x"] + min(120, box["width"] / 2), box["y"] + min(box["height"] / 2, 30))
            self.page.mouse.click(self.x, self.y)
            self.mark(into, box)
        for i, ch in enumerate(text):
            self.page.keyboard.type(ch)
            if len(text) <= 60 or i % 2 or i == len(text) - 1:
                self.now = self.still()
                self.add(self.now)
                if ch in " ,.?":
                    self.add(self.now)
        self.settled(5)
        self.become(self.still(), 0.1)
        self.hold(0.5)

    def scroll(self, by: float, at=None) -> None:
        top, room = self.page.evaluate(SCROLLER, list(at or (W / 2, H * 0.55)))
        to = min(max(top + by, 0), room)
        if abs(to - top) < 4:
            return
        n = max(8, round((0.5 + min(abs(to - top), 2400) / 1500) * self.fps))
        for i in range(1, n + 1):  # one real still for every frame: a scroll that never skips
            self.page.evaluate("y => { window.__scroller.scrollTop = y }", top + (to - top) * ease(i / n))
            self.now = self.still()
            self.add(self.now)
        self.settled(5)
        self.become(self.still(), 0.1)

    def view(self, step: dict) -> None:
        from io import BytesIO
        from PIL import Image
        with Image.open(self.folder / f"{self.now:04d}.jpg") as img:
            small, buf = img.resize((1100, 619), Image.LANCZOS), BytesIO()
            small.save(buf, "JPEG", quality=78)
        self.views.append({"step": {step["kind"]: step["value"]}, "at": round(len(self.frames) / self.fps, 1), "shot": base64.b64encode(buf.getvalue()).decode()})

    # ---- the film ----
    def look_now(self) -> dict:
        try:
            return {"url": self.page.url.replace(f"https://{SITE}", ""), "title": self.page.title(), "seen": self.page.evaluate(SEEN)}
        except Exception:
            return {"url": "", "title": "", "seen": []}

    def close(self) -> None:
        try:
            if SESSION.is_file() and self.now is not None and not re.search(r"/(sign-?in|login)\b", self.page.url):
                state = self.ctx.storage_state()  # the site renews the sign-in while it is used
                if any("session" in c["name"] for c in state["cookies"]):
                    tmp = SESSION.with_suffix(".tmp")
                    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as fh:
                        json.dump(state, fh)
                    tmp.replace(SESSION)
        except Exception:
            pass
        try:
            self.ctx.close()
        except Exception:
            pass


def cursor(size: int):
    """The pointer, drawn once: white edge, dark body, soft shadow. BGR and its own see-through part."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    k, pad = size / 24, size // 2
    pts = [(1, 0), (1, 19), (5.6, 14.9), (8.7, 22), (11.7, 20.7), (8.7, 13.8), (14.9, 13.6)]
    big = 4
    img = Image.new("RGBA", ((size + 2 * pad) * big,) * 2, (0, 0, 0, 0))
    at = [((x * k + pad) * big, (y * k + pad) * big) for x, y in pts]
    shade = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shade).polygon([(x, y + 2 * k * big) for x, y in at], fill=(0, 0, 0, 120))
    img = Image.alpha_composite(shade.filter(ImageFilter.GaussianBlur(2.2 * k * big)), img)
    d = ImageDraw.Draw(img)
    d.polygon(at, fill=(17, 17, 17, 255))
    d.line([*at, at[0], at[1]], fill=(255, 255, 255, 255), width=round(1.7 * k * big), joint="curve")
    a = np.asarray(img.resize((size + 2 * pad,) * 2, Image.LANCZOS)).astype("float32")
    return a[:, :, 2::-1], a[:, :, 3:] / 255, pad


def render(take: Take, out: Path, show: bool) -> None:
    """Stills, cursor and the slow move closer, frame by frame, into one film.
    show: 1920x1080 that moves closer to what matters. Otherwise the whole page at full size, for the editor to work with."""
    import cv2
    import numpy as np
    cv2.setNumThreads(4)
    OW, OH = (1920, 1080) if show else (W * SHARP, H * SHARP)
    k = OW / W
    ink, see, pad = cursor(round(30 * k * (1.15 if show else 1)))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", str(take.fps), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17" if show else "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    kept: dict[int, object] = {}

    def still(n: int):
        if n not in kept:
            while len(kept) > 3:
                kept.pop(next(iter(kept)))
            kept[n] = cv2.imread(str(take.folder / f"{n:04d}.jpg"))
        return kept[n]

    at, speed = np.array([W / 2, H / 2, 1.0]), np.zeros(3)
    goals = [f["zoom"] for f in take.frames]
    lead = round(0.25 * take.fps)  # start to move a moment before
    last = base = None
    try:
        for i, f in enumerate(take.frames):
            goal = np.array(goals[min(i + lead, len(goals) - 1)] if show else (W / 2, H / 2, 1.0))
            dt, w = 1 / take.fps, 5.2  # a spring that never swings past its goal
            speed += (w * w * (goal - at) - 2 * w * speed) * dt
            at = at + speed * dt
            z = max(1.0, float(at[2]))
            cx, cy = min(max(at[0], W / 2 / z), W - W / 2 / z), min(max(at[1], H / 2 / z), H - H / 2 / z)
            key = (f["a"], f["b"], round(f["mix"], 3), round(cx, 2), round(cy, 2), round(z, 4))
            if key != last:
                img = still(f["a"])
                if f["b"] is not None and f["mix"]:
                    img = cv2.addWeighted(img, 1 - f["mix"], still(f["b"]), f["mix"], 0)
                if show:
                    s = z * OW / (W * SHARP)
                    m = np.float32([[s, 0, OW / 2 - cx * SHARP * s], [0, s, OH / 2 - cy * SHARP * s]])
                    img = cv2.resize(img, (OW, OH), interpolation=cv2.INTER_AREA) if z < 1.002 else cv2.warpAffine(img, m, (OW, OH), flags=cv2.INTER_AREA if s < 0.7 else cv2.INTER_LINEAR)
                base, last = img, key
            frame = base.copy()
            px, py = OW / 2 + (f["x"] - cx) * k * z, OH / 2 + (f["y"] - cy) * k * z
            if f["down"]:
                ring = frame.copy()
                r = round((10 + 26 * (1 - f["down"])) * k)
                cv2.circle(ring, (round(px), round(py)), r, (246, 130, 59), -1, cv2.LINE_AA)
                frame = cv2.addWeighted(ring, 0.35 * f["down"], frame, 1 - 0.35 * f["down"], 0)
            x0, y0 = round(px) - pad, round(py) - pad
            h, wd = ink.shape[:2]
            ax, ay, bx, by = max(x0, 0), max(y0, 0), min(x0 + wd, OW), min(y0 + h, OH)
            if ax < bx and ay < by:
                sl = (slice(ay - y0, by - y0), slice(ax - x0, bx - x0))
                part = frame[ay:by, ax:bx].astype("float32")
                frame[ay:by, ax:bx] = (part * (1 - see[sl]) + ink[sl] * see[sl]).astype("uint8")
            pipe.stdin.write(frame.tobytes())
    finally:
        pipe.stdin.close()
        if pipe.wait() != 0:
            raise RuntimeError("the film could not be written")


class Studio:
    """One browser, one take at a time. All browser work happens in one thread."""

    def __init__(self):
        self.jobs: dict[str, dict] = {}
        self.line: list[tuple[str, dict]] = []
        self.wake = threading.Condition()
        self.take: Take | None = None
        self.name = ""
        threading.Thread(target=self.loop, daemon=True).start()

    def ask(self, body: dict) -> str:
        name = uuid.uuid4().hex
        with self.wake:
            for old in list(self.jobs)[:-60]:
                self.jobs.pop(old)
            self.jobs[name] = {"state": "waiting"}
            self.line.append((name, body))
            self.wake.notify()
        return name

    def loop(self) -> None:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = None
            while True:
                with self.wake:
                    if not self.line:
                        self.wake.wait(20)
                    job = self.line.pop(0) if self.line else None
                if self.take and time.time() - self.take.touched > IDLE:
                    self.end()
                if not job:
                    continue
                try:
                    if not browser or not browser.is_connected():
                        browser = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox", "--hide-scrollbars", "--disable-gpu", "--force-color-profile=srgb"])
                    self.jobs[job[0]] = {"state": "done", **self.work(browser, job[1])}
                except Exception as error:
                    traceback.print_exc()
                    self.end()
                    self.jobs[job[0]] = {"state": "done", "ok": False, "why": f"The browser failed ({type(error).__name__}).", "again": True}

    def end(self) -> None:
        if self.take:
            self.take.close()
        self.take, self.name = None, ""

    def work(self, browser, body: dict) -> dict:
        """{take?, steps, finish?: "show"|"full", fps?}: do the steps, say how far it came, and make the film when asked."""
        name = str(body.get("take") or "")
        if name:
            if name != self.name:
                return {"ok": False, "why": "That take is gone.", "again": True}
        elif self.take:
            return {"ok": False, "why": "busy", "again": True}
        try:
            steps = check(body["steps"]) if body.get("steps") else []
        except Stop as no:
            return {"ok": False, "take": name, "why": str(no), "at": 0}
        if not name:
            self.name = name = uuid.uuid4().hex[:12]
            self.take = Take(browser, HOME / "takes" / name, 24 if body.get("fps") == 24 else 30)
        t, skipped, why, at = self.take, [], "", len(steps)
        t.views, t.refused = [], []
        for i, s in enumerate(steps):
            began = len(t.frames)
            try:
                t.do(s)
                if s["kind"] in ("open", "click", "click_row", "press", "look", "scroll", "type"):
                    t.view(s)
            except Stop as no:
                if str(no) == "SIGNED OUT":
                    self.end()
                    return {"ok": False, "signed_out": True, "why": "The camera is signed out of dev."}
                del t.frames[began:]
                if s["unsure"]:
                    skipped.append(f"{s['kind']} {s['value']}: {no}")
                    continue
                why, at = str(no), i
                break
            except Exception as error:
                del t.frames[began:]
                if s["unsure"]:
                    skipped.append(f"{s['kind']} {s['value']}: {type(error).__name__}")
                    continue
                why, at = f"{s['kind']} \u201c{s['value']}\u201d did not work ({type(error).__name__}).", i
                break
        out = {"ok": not why, "take": name, "why": why, "at": at, "skipped": skipped, "seconds": round(len(t.frames) / t.fps, 1),
               "refused": t.refused[-10:], "hosts": sorted(t.hosts), "page": t.look_now(), "views": t.views[-14:]}
        if why and t.now is not None:  # what it looks like where it went wrong
            t.become(t.still())
            t.view({"kind": "stopped at", "value": s["value"]})
            out["views"] = t.views[-14:]
        if body.get("finish") and (not why or body.get("anyway")) and t.frames:
            film = t.folder / ("take.jpg" if body["finish"] == "still" else "take.mp4")
            if body["finish"] == "still":
                (t.folder / f"{t.now:04d}.jpg").rename(film)
            else:
                render(t, film, body["finish"] == "show")
            for old in t.folder.glob("[0-9]*.jpg"):
                old.unlink()
            out |= {"film": f"/film/{name}", "places": t.places, "size": film.stat().st_size}
            self.end()
        elif body.get("drop"):
            self.end()
        return out


def secret() -> str:
    path = HOME / "secret"
    return os.environ.get("CAMERA_SECRET") or (path.read_text().strip() if path.is_file() else "")


def serve(port: int) -> None:
    key, studio = secret(), Studio()
    if len(key) < 32:
        raise SystemExit("No secret: the camera does not start open to everyone.")

    class Door(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def say(self, code: int, doc: dict) -> None:
            data = json.dumps(doc).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def known(self) -> bool:
            if hmac.compare_digest((self.headers.get("X-Camera-Secret") or "").encode(), key.encode()):
                return True
            self.say(403, {"ok": False})
            return False

        def do_GET(self):
            if not self.known():
                return
            path = urllib.parse.urlparse(self.path).path
            if path == "/health":
                return self.say(200, {"ok": True, "signed_in": SESSION.is_file(), "busy": bool(studio.take)})
            if m := re.fullmatch(r"/state/([0-9a-f]{32})", path):
                return self.say(200, studio.jobs.get(m[1], {"state": "gone"}))
            if m := re.fullmatch(r"/film/([0-9a-f]{12})", path):
                film = next((HOME / "takes" / m[1]).glob("take.*"), None)
                if film:
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg" if film.suffix == ".jpg" else "video/mp4")
                    self.send_header("Content-Length", str(film.stat().st_size))
                    self.end_headers()
                    with open(film, "rb") as fh:
                        while part := fh.read(1 << 20):
                            self.wfile.write(part)
                    return
            self.say(404, {"ok": False})

        def do_POST(self):
            if not self.known():
                return
            size = int(self.headers.get("Content-Length") or 0)
            if self.path.split("?")[0] != "/run" or not 0 < size < 100_000:
                return self.say(404, {"ok": False})
            try:
                body = json.loads(self.rfile.read(size))
                assert isinstance(body, dict)
            except Exception:
                return self.say(400, {"ok": False})
            self.say(200, {"id": studio.ask(body)})

    print(f"camera on port {port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Door).serve_forever()


def once(steps: list, show: str) -> None:
    studio = Studio()
    name = studio.ask({"steps": steps, "finish": show, "anyway": True})
    while studio.jobs[name]["state"] != "done":
        time.sleep(0.2)
    doc = studio.jobs[name]
    for i, v in enumerate(doc.pop("views", [])):
        (HOME / f"view-{i:02d}.jpg").write_bytes(base64.b64decode(v["shot"]))
    print(json.dumps(doc, indent=1)[:6000])


if __name__ == "__main__":
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    if sys.argv[1:2] == ["serve"]:
        serve(int(os.environ.get("CAMERA_PORT", "8790")))
    elif sys.argv[1:2] == ["try"]:
        once(json.loads(Path(sys.argv[2]).read_text()), (sys.argv[3:] or ["show"])[0])
    else:
        print(__doc__)
