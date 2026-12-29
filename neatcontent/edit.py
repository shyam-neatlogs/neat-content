"""The editor: takes the made parts of a film and cuts them into one, with HyperFrames.

  shots (clip or picture, voice, words)  ->  one web page a scene  ->  frames  ->  scenes joined into picture.mp4
  voices, room sounds, hits and music    ->  one mix                           ->  film.mp4

A finished scene is kept. A change to one shot draws one scene again, and the rest is joined as it was.

The plan says what each shot is and how we arrive in it. Everything about how that looks (moves, type,
captions, cards, cursor, hits) is decided here, once, so every film is cut by the same hand.
"""
from __future__ import annotations

import array
import html
import json
import logging
import os
import re
import shutil
import subprocess
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import direction, styles
from .kept import key as name_of

log = logging.getLogger("neatcontent.edit")

FPS = 24
HERE = Path(__file__).resolve().parent
FONT, WORDMARK = HERE / "fonts" / "InstrumentSans.ttf", HERE / "brand" / "wordmark.png"
TOOLS = Path(os.environ.get("NEATCONTENT_EDITOR", "/opt/editor/node_modules"))  # HyperFrames and GSAP, baked into the image
ENTER = ("cut", "whip", "push", "flash", "dip", *styles.ARRIVE)
TONES = styles.PLAIN
GOOD, BAD = "#2fbf71", "#e5532d"
QUIET = 2 / FPS  # captions leave two frames before a cut, so no words sit on the next picture

# Sounds an editor adds under the picture. Made once by the sound model, then used in every film.
KIT = {"whoosh": ("Fast airy camera whoosh passing left to right, short and clean, no reverb tail", 1.0),
       "hit": ("Deep cinematic impact hit with a tight low thump and a short tail, one single hit", 1.5),
       "click": ("One crisp computer mouse click, close and dry", 0.6),
       "riser": ("Short tense riser that builds and stops dead, no impact at the end", 2.0),
       "tick": ("One small soft interface tick, dry, high and short", 0.5),
       "win": ("Bright satisfying success chime, two warm notes, modern and short", 1.5)} | styles.SFX


def ready() -> bool:
    return (TOOLS / "hyperframes" / "bin" / "hyperframes.mjs").is_file()


def snap(t: float) -> float:
    return round(round(t * FPS) / FPS, 4)


# ---- type ---------------------------------------------------------------------------------------
def fit(text: str, width: float, most: float, least: float, lines: int = 1, face: Path = FONT) -> tuple[list[str], int]:
    """Break big words into at most `lines` lines and give the largest size at which they fit the width."""
    from PIL import ImageFont
    font = ImageFont.truetype(str(face), 100)
    try:
        font.set_variation_by_axes([100, 700])
    except (OSError, ValueError, TypeError):
        pass
    parts = text.split() or [""]
    best = None
    for n in range(1, min(lines, len(parts)) + 1):
        rows, cap = None, sorted({font.getlength(" ".join(parts[i:j])) for i in range(len(parts)) for j in range(i + 1, len(parts) + 1)})
        for limit in cap:  # the narrowest column that holds the words in n rows
            row, tried = "", []
            for w in parts:
                if font.getlength(f"{row} {w}".strip()) <= limit:
                    row = f"{row} {w}".strip()
                else:
                    tried.append(row)
                    row = w
            tried.append(row)
            if "" not in tried and len(tried) <= n and all(font.getlength(x) <= limit for x in tried):  # one long word may not stick out
                rows = (tried, limit)
                break
        if rows:
            size = min(most, width / rows[1] * 100 / 1.03)
            if best is None or size > best[1] * 1.15:  # another line must earn its place
                best = (rows[0], size)
    return best[0], int(max(best[1], least))


def groups(words: list, most: int = 3) -> list[list]:
    """Spoken words in small groups that end where a person would breathe."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        pause = i + 1 < len(words) and words[i + 1][1] - w[2] > 0.3
        brief = len(cur) == 1 and w[2] - w[1] < .8 and i + 1 < len(words)
        if pause or i + 1 == len(words) or not brief and re.search(r"[.?!,\u2026]$", w[0]):
            if out and len(cur) == 1 and len(out[-1]) < most and cur[0][1] - out[-1][-1][2] <= .3:
                out[-1].extend(cur)
                cur = []
                continue
            parts = -(-len(cur) // most)  # even parts: never one word left alone on the screen
            out += [cur[len(cur) * k // parts:len(cur) * (k + 1) // parts] for k in range(parts)]
            cur = []
    return out


# ---- the page -------------------------------------------------------------------------------------
def esc(text: str) -> str:
    return html.escape(text.replace("Neet-logs", "neatlogs").replace("neet-logs", "neatlogs"), quote=True)


def spans(rows: list[str], ident: str, motion: str = "slam") -> str:
    n, out = 0, []
    for row in rows:
        line = []
        for w in row.split():
            inner = "".join(f'<i class="l" style="font-style:normal">{esc(c)}</i>' for c in w) if motion == "type" else esc(w)
            line.append(f'<span class="w {ident}" id="{ident}-{n}">{inner}</span>')
            n += 1
        out.append(f'<div class="row"><i class="ink {ident}-ink"></i>{" ".join(line)}</div>' if motion == "mark" else f"<div>{' '.join(line)}</div>")
    return "".join(out)


CURSOR = ('<svg width="54" height="62" viewBox="0 0 27 31"><path d="M2 2v23.5l6.2-5.6 4 9 4.6-2-4-8.8 8.7-.5z" fill="#111" stroke="#fff" '
          'stroke-width="2.2" stroke-linejoin="round"/></svg>')

STYLE = """
@font-face{font-family:Sans;src:url(assets/sans.ttf);font-weight:400 700;font-stretch:75% 100%}
*{box-sizing:border-box}html,body{margin:0;background:#000}
#root{position:relative;overflow:hidden;background:#000;font-family:Sans;letter-spacing:-.02em;color:#fff}
.full{position:absolute;inset:0;width:100%;height:100%}.stage{position:absolute;inset:0;overflow:hidden}
video.full,img.full{object-fit:cover}
.brief{background:#0e1116;color:#f7f7f4;position:absolute;inset:0}
.byline{display:flex;align-items:center;gap:22px;position:absolute;left:6%;right:6%;top:6%;font-size:44px;font-weight:650}
.byline b{border-radius:50%;width:102px;height:102px;background:#263039;display:grid;place-items:center;overflow:hidden}
.byline img{width:100%;height:100%;object-fit:cover}
.byline small{margin-left:auto;color:#bfc4cb;font-weight:500;font-size:36px}
.copy{position:absolute;left:6%;top:47%;font-weight:650;letter-spacing:-.045em;line-height:1.05}
.copy small{display:block;letter-spacing:.02em;font-size:36px;font-weight:550;color:#72d9b0;margin-bottom:24px}
.window{position:absolute;overflow:hidden;border-radius:22px;background:#191e24}
.window .page{box-shadow:none}.window .spot{box-shadow:0 0 0 2px #66d8ac,0 0 0 4000px rgba(8,12,26,.72)}
.markers{position:absolute;display:flex;justify-content:space-around;align-items:center;height:280px}
.markers:before{position:absolute;content:"";height:4px;background:#4d535a;left:0;right:0;top:50%}
.markers div{flex:1;position:relative;display:flex;flex-direction:column;align-items:center;gap:22px}
.markers b{font-size:78px;line-height:80px;letter-spacing:-.05em}
.markers i{height:24px;width:24px;border-radius:50%;background:currentColor}
.markers small{font-size:40px;height:80px;color:#e1e5e9}
.markers div:last-child{color:#72d9b0}
.rule{height:2px;background:#292f36;position:absolute;left:6%;right:6%;bottom:22%}
.cap.calm span{overflow-wrap:anywhere;max-width:94%}
.desk{position:absolute;inset:0;background:radial-gradient(120% 90% at 28% 12%,#2a3140 0%,#141820 48%,#0a0c10 100%);perspective:2600px;overflow:hidden}
.page{position:absolute;overflow:hidden;background:#fff;box-shadow:0 60px 140px rgba(0,0,0,.6),0 0 0 1px rgba(255,255,255,.12);transform-origin:0 0}
.page>img,.page>video{position:absolute;left:0;top:0;width:100%;height:100%;object-fit:cover;object-position:top}
.spot{position:absolute;border-radius:10px;opacity:0;box-shadow:0 0 0 3px #ffb02e,0 0 0 4000px rgba(8,12,26,.74)}
.cursor{position:absolute;left:0;top:0;transform-origin:4px 4px;filter:drop-shadow(0 6px 10px rgba(0,0,0,.35));white-space:nowrap}
.cursor b{position:absolute;left:40px;top:46px;font-size:27px;font-weight:650;padding:5px 14px 6px;border-radius:8px;color:#15130d;letter-spacing:-.01em}
.big{position:absolute;font-weight:700;line-height:.98;letter-spacing:-.045em}.w{display:inline-block;white-space:nowrap;will-change:transform}
.over{text-shadow:0 4px 34px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.5)}
.cap{position:absolute;left:0;right:0;text-align:center;font-weight:650;line-height:1.12;letter-spacing:-.022em}
.cap span{display:inline-block;padding:.12em .42em .16em;border-radius:.28em}
.cap.soft span{text-shadow:0 2px 18px rgba(0,0,0,.75),0 1px 4px rgba(0,0,0,.8)}.cap.pill span{background:rgba(12,14,18,.86)}
.name{position:absolute;overflow:hidden}.name div{padding:14px 26px 18px;background:#ffb02e;color:#15130d}
.name strong{display:block;font-weight:700;letter-spacing:-.03em;line-height:1.05}.name em{font-style:normal;font-weight:500;display:block;line-height:1.2}
.score{position:absolute;left:9%;right:9%;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center}.score p{margin:0;font-weight:600;letter-spacing:-.02em;opacity:.72}
.score .n{font-weight:700;letter-spacing:-.05em;line-height:1;font-variant-numeric:tabular-nums}
.boxes{display:flex;gap:12px}.boxes i{flex:1;border-radius:7px;background:rgba(255,255,255,.13);display:block;position:relative;overflow:hidden}
.boxes i u{position:absolute;inset:0;display:block}
.end{position:absolute;inset:0;background:#0e1116;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.end img{filter:brightness(0) invert(1)}.end h2{margin:0;text-wrap:balance;font-weight:650;letter-spacing:-.035em;line-height:1.08}.end p{margin:0;color:#ffb02e;font-weight:600}
"""

# Every move is written once here and set by numbers from the shots, so any frame can be drawn on its own.
SCRIPT = """
const S=__DATA__, tl=gsap.timeline({paused:true}), F=1/24, LOGO=getComputedStyle(document.documentElement).getPropertyValue('--logo').trim()||'brightness(0) invert(1)';
__EFFECTS__
const words=(id,t,gap,from)=>document.querySelectorAll('.'+id).forEach((w,i)=>tl.fromTo(w,Object.assign({opacity:0},from),{opacity:1,scale:1,y:0,filter:'blur(0px)',duration:.2,ease:'expo.out'},t+i*gap));
S.forEach((s,i)=>{
  const m='#m'+i, end=s.at+s.dur;
  if(s.hide){ if(s.at>0) tl.set(m,{visibility:'hidden'},0); tl.set(m,{visibility:'visible'},s.at); tl.set(m,{visibility:'hidden'},end); }
  if(E[s.enter]) E[s.enter].in(m,s.at);
  if(E[s.leaves]) E[s.leaves].out(m,end);
  fx(s,i,m);
  if(s.enter==='whip') tl.fromTo(m,{xPercent:11,scale:1.26,filter:'blur(22px)'},{xPercent:0,scale:1,filter:'blur(0px)',duration:.34,ease:'power4.out'},s.at);
  if(s.enter==='push'&&!s.page) tl.fromTo(m,{scale:1.22,filter:'blur(12px)'},{scale:1,filter:'blur(0px)',duration:.4,ease:'power4.out'},s.at);
  if(s.leaves==='whip') tl.fromTo(m,{xPercent:0,scale:1,filter:'blur(0px)'},{xPercent:-11,scale:1.26,filter:'blur(20px)',duration:.15,ease:'power3.in',immediateRender:false},end-.15);
  if(s.leaves==='push') tl.fromTo(m,{scale:1,filter:'blur(0px)'},{scale:1.5,filter:'blur(12px)',duration:.17,ease:'power3.in',immediateRender:false},end-.17);
  if(s.enter==='flash') tl.fromTo('#flash',{opacity:.9},{opacity:0,duration:.3,ease:'power2.out',immediateRender:!s.at},s.at);
  if(s.enter==='dip') tl.fromTo('#dip',{opacity:1},{opacity:0,duration:.35,ease:'power2.out',immediateRender:!s.at},s.at);
  if(s.leaves==='dip') tl.fromTo('#dip',{opacity:0},{opacity:1,duration:.3,ease:'power2.in',immediateRender:false},end-.3);
  if(s.punch) tl.set('#in'+i,{scale:1+.24*s.zoom},s.at+s.punch);
  if(s.still) tl.fromTo('#in'+i,{scale:1.02},{scale:1.02+.08*s.zoom,duration:s.dur,ease:'none'},s.at);
  if(s.brief){
    tl.fromTo(m+' .copy',{opacity:.25,y:18,yPercent:-s.lift},{opacity:1,y:0,yPercent:-s.lift,duration:.32,ease:'power2.out'},s.at);
    if(s.markers) tl.fromTo(m+' .markers div',{opacity:0,y:20},{opacity:1,y:0,duration:.32,stagger:.12,ease:'power2.out'},s.at+.08);
    else if(!s.hold) tl.fromTo(m+' .window',{scale:.96,opacity:.4},{scale:1,opacity:1,duration:.38,ease:'power2.out'},s.at);
  }
  if(s.page){
    const p='#p'+i; let prev=s.page.rest;
    if(s.page.flat) tl.set(p,{x:prev.x,y:prev.y,scale:prev.z,rotationX:0,rotationY:0},s.at);
    else if(s.enter==='push') tl.fromTo(p,{x:prev.x+s.page.w*.15,y:prev.y+s.page.h*.15,scale:prev.z*.7},{x:prev.x,y:prev.y,scale:prev.z,duration:.42,ease:'power4.out'},s.at);
    else tl.fromTo(p,{x:prev.x+s.page.w*.05,y:prev.y+60,scale:prev.z*.93,rotationY:-15,rotationX:7},{x:prev.x,y:prev.y,scale:prev.z,rotationY:-5,rotationX:2.5,duration:.7,ease:'expo.out'},s.at);
    s.page.looks.forEach((l,k)=>{
      tl.to(p,{x:l.x,y:l.y,scale:l.z,rotationY:0,rotationX:0,duration:l.move,ease:'power3.inOut'},l.t);
      const b=l.box, at={left:b[0],top:b[1],width:b[2],height:b[3]}, sp='#sp'+i;
      if(!k) tl.set(sp,s.page.spot?{left:s.page.spot[0],top:s.page.spot[1],width:s.page.spot[2],height:s.page.spot[3],opacity:1}:at,s.at);
      if(k||s.page.spot) tl.to(sp,Object.assign({duration:l.move,ease:'power3.inOut'},at),l.t); else tl.to(sp,{opacity:1,duration:.35,ease:'power2.out'},l.t+l.move*.45);
    });
    if(!s.brief&&!s.page.looks.length) tl.to(p,{scale:prev.z*1.07,x:prev.x-s.page.w*.035,rotationY:-2,duration:Math.max(s.dur-.7,.1),ease:'none'},s.at+.7);
    const c=s.page.cursor;
    if(c){ tl.set('#c'+i,{x:c.x0,y:c.y0,scale:c.size},s.at);
      tl.to('#c'+i,{x:c.x,y:c.y,duration:c.move,ease:'power3.inOut'},c.t);
      if(c.click){ tl.to('#c'+i,{scale:c.size*.8,duration:.07,ease:'power2.out'},c.click); tl.to('#c'+i,{scale:c.size,duration:.22,ease:'back.out(2)'},c.click+.07);
      tl.to(p,{scale:c.z*.988,duration:.07,ease:'power2.out'},c.click); tl.to(p,{scale:c.z,duration:.3,ease:'power3.out'},c.click+.07); } }
  }
  if(s.card&&!s.first&&M[s.motion]) M[s.motion]('k'+i,s.at+.04);
  if(s.big&&!s.first&&M[s.motion]) M[s.motion]('b'+i,s.at+.14);
  if(s.card&&!s.first&&!M[s.motion]) words('k'+i,s.at+.02,.075,{scale:1.28,filter:'blur(12px)'});
  if(s.big&&!s.first&&!M[s.motion]) words('b'+i,s.at+.12,.07,{scale:1.35,filter:'blur(10px)'});
  if(s.name) { tl.fromTo('#n'+i+' div',{yPercent:104},{yPercent:0,duration:.42,ease:'expo.out'},s.at+.25); tl.to('#n'+i+' div',{yPercent:104,duration:.22,ease:'power3.in',immediateRender:false},s.at+s.name-.22); }
  if(s.score){ s.score.forEach((r,k)=>{ tl.fromTo('#r'+i+'-'+k,{opacity:0,y:40},{opacity:1,y:0,duration:.3,ease:'expo.out'},r.t-.12);
      const e=document.querySelector('#v'+i+'-'+k); if(!e) return;
      for(let q=0;q<r.of;q++){ tl.fromTo('#x'+i+'-'+k+'-'+q,{scaleY:0},{scaleY:1,duration:.16,ease:'expo.out',transformOrigin:'50% 100%'},r.t+q*r.gap); }
      const o={v:0}; tl.to(o,{v:r.got,duration:Math.max(r.got*r.gap,.05),ease:'none',onUpdate:()=>{e.textContent=Math.round(o.v)+' of '+r.of}},r.t); }); }
  if(s.last){ tl.fromTo('#e'+i+' img',{opacity:0,filter:LOGO+' blur(14px)'},{opacity:1,filter:LOGO+' blur(0px)',duration:.45,ease:'power3.out'},s.at+.05);
    tl.fromTo('#e'+i+' h2',{opacity:0,y:26},{opacity:1,y:0,duration:.45,ease:'expo.out'},s.at+.45); tl.fromTo('#e'+i+' p',{opacity:0},{opacity:1,duration:.3},s.at+.8); }
});
document.querySelectorAll('.cap').forEach(c=>{const t=+c.dataset.start; tl.fromTo(c.firstElementChild,{scale:.94,opacity:.2},{scale:1,opacity:1,duration:.1,ease:'power2.out'},t);});
__WORDS__
tl.set('#root',{'--end':1},__TOTAL__);
window.__timelines=window.__timelines||{}; window.__timelines.main=tl;
"""


def space_in(ink: list[bool], tall: int) -> float:
    """The gap that tells two words from two letters on this line. Bold titles are tight and small text is loose, so the line itself
    says it: its gaps come in two sizes, and the border is where they part."""
    gaps, run = [], None
    for on in ink:
        if on:
            gaps += [run] if run else []
            run = 0
        elif run is not None:
            run += 1
    gaps = sorted(min(g, tall * 0.5) for g in gaps)  # the far end of a card is no wider a space than any other
    best, border = 0.0, tall * 0.16
    for i in range(1, len(gaps)):  # the split that keeps both groups closest to their own average
        small, big = sum(gaps[:i]) / i, sum(gaps[i:]) / (len(gaps) - i)
        if (apart := i * (len(gaps) - i) * (big - small) ** 2) > best and big > small * 1.7:
            best, border = apart, (gaps[i - 1] + gaps[i]) / 2
    return max(border, 1.5)


def panel(shot: dict, w: int, h: int, at: float) -> dict:
    """The window with the evidence: the real page, first wider and then close on the proof. No badge or caption ever sits on it."""
    tall = h > w
    annotated = bool(shot.get("headline") or shot.get("label"))
    left, top, width = (.03, .28 if annotated else .19, .94) if tall else (.5, .19, .46) if annotated else (.06, .19, .88)
    width, height = round(w * width), round(h * (.745 - top))
    pw, ph = shot["size"]
    near = lambda look: .92 * min(width / (pw * look[2]), height / (ph * look[3]))
    looks = shot.get("look") or [[0, 0, 1, 1]]
    least = min(near(look) / (.92 if look[2] > .9 or look[3] > .9 else 1) for look in looks)
    small_w, small_h = min(width, int(pw * least)), min(height, int(ph * least))  # a page shown whole gets a window of its own shape
    left, top = left + (width - small_w) / (2 * w), top + (height - small_h) / (2 * h)
    full, width, height = (width, height), small_w, small_h

    def view(look: list, wider: float = 1) -> dict:
        x, y, bw, bh = look
        z = max(.92 * min(full[0] / (pw * bw), full[1] / (ph * bh)) * wider, width / pw, height / ph)  # the page always covers the window
        return dict(z=z, x=min(max(width / 2 - pw * (x + bw / 2) * z, width - pw * z), 0), y=min(max(height / 2 - ph * (y + bh / 2) * z, height - ph * z), 0),
                    box=[x * pw, y * ph, bw * pw, bh * ph])

    came = shot.get("came")  # what the shot before looked at on this same page: the camera goes on from there
    views = [view(look) for look in looks]
    rest = views[0] if shot.get("hold") else view(came) if came else view(looks[0], .5)
    steps = [dict(v, t=snap(at + (i * shot["dur"] / len(views) if i else 0 if shot.get("hold") else .12 if came else .5)), move=.05 if shot.get("hold") and not i else .6)
             for i, v in enumerate(views)]
    return dict(w=pw, h=ph, rest=rest, flat=True, spot=rest["box"] if came or shot.get("hold") else None, looks=steps, height=height,
                cursor=None, window=f"left:{left*100}%;top:{top*100}%;width:{width}px;height:{height}px")


def layout(plan: dict, shot: dict, page: dict, inner: str, w: int, files: dict, i: int) -> str:
    tall = w == 1080
    name, badge, portrait = "", "", ""
    if plan["presentation"] == "badges" and shot["who"]:
        name = esc(shot["who"][:24])
        badge = esc(shot["who"][:1].upper())
        if path := shot.get("badge"):
            files[f"assets/badge{i}.jpg"] = path
            badge = f'<img src="assets/badge{i}.jpg">'
            if shot.get("portrait"):
                portrait = f'<img src="assets/badge{i}.jpg" style="width:100%;height:100%;object-fit:cover">'
        badge = f'<b>{badge}</b>' if not portrait else ""
    rows, size = fit(shot["headline"], w * (.86 if tall else .41), 96 if tall else 114, 1, 2 if tall else 3) if shot["headline"] else ([], 0)
    label = esc(shot["label"])
    copy = "<br>".join(esc(row) for row in rows)
    window = page["window"]
    if portrait:
        inner = portrait
        window = ("left:26%;top:40%;" if tall else "left:59%;top:22%;") + "width:518px;height:518px;border-radius:50%"
    inset = f'<div class="window" style="{window}">{inner}</div>'
    if shot.get("milestones"):
        cells = "".join(f'<div><b>{m["value"]}</b><i></i><small>{esc(m["label"])}</small></div>' for m in shot["milestones"])
        position = "left:6%;top:42%;width:88%" if tall else "left:51%;top:34%;width:43%"
        inset = f'<div class="markers" style="{position}">{cells}</div>'
    return (f'<div class="brief"><div class="byline">{badge}{name}<small>neatlogs</small></div>'
            f'<div class="copy" style="font-size:{size}px;top:{26 if tall else 47}%;width:{87 if tall else 42}%">'
            f'<small>{label}</small>{copy}</div>{inset}'
            '<div class="rule"></div></div>')


def whole_words(screen: Path, look: list[list[float]]) -> list[list[float]]:
    """The same places on a picture of a screen, with their left and right edges between two words: a highlight never cuts one.

    An edge that touches a word moves to the gap beside it; the word stays in when half of it was in. Everything else, like a
    card or a chart, only gets a little air."""
    from PIL import Image
    out = []
    with Image.open(screen) as img:
        img = img.convert("L")
    pw, ph = img.size
    for x, y, w, h in look:
        top, end = round(y * ph), max(round((y + h) * ph), round(y * ph) + 2)
        from_, to = max(round((x - 0.15) * pw), 0), min(round((x + w + 0.15) * pw), pw)  # no word is longer than this
        band = img.crop((from_, top, to, end))
        flat = lambda box: (lambda low, high: high - low < 40)(*band.crop(box).getextrema())
        rows = [r for r in range(band.height) if not flat((0, r, band.width, r + 1))]
        ink = [not flat((c, 0, c + 1, band.height)) for c in range(band.width)]
        space = space_in(ink, rows[-1] - rows[0] + 1) if rows else 0
        words, start = [], None  # [first column, last column + 1] of every word
        for c, on in enumerate(ink + [False]):
            if on and start is None:
                if words and c - words[-1][1] < space:
                    start = words.pop()[0]
                else:
                    start = c
            elif not on and start is not None:
                words.append([start, c])
                start = None
        left, right = x * pw - from_, (x + w) * pw - from_
        air, a, b = pw * 0.005, left - pw * 0.005, right + pw * 0.005
        inside = [i for i, (a, b) in enumerate(words) if min(b, right) - max(a, left) >= (b - a) / 2]
        touches = lambda one, two: any(s < two and e > one for s, e in words)
        if len(words) > 1 and inside and max(e - s for s, e in words) <= max(0.14 * pw, (right - left) * 0.6):
            first, last = words[inside[0]], words[inside[-1]]
            if touches(left - air, left + 1):
                a = first[0] - min(air, (first[0] - words[inside[0] - 1][1]) / 2 if inside[0] else air)
            if touches(right - 1, right + air):
                b = last[1] + min(air, (words[inside[-1] + 1][0] - last[1]) / 2 if inside[-1] + 1 < len(words) else air)
        a, b = max(a + from_, 0), min(b + from_, pw)
        out.append([round(a / pw, 5), y, round((b - a) / pw, 5), h])
    return out


def page_of(shot: dict, w: int, h: int, at: float, before: dict | None = None) -> dict:
    """Where the camera is on a real screen: rest, then close on each place, then the click."""
    pw, ph = shot["size"]
    tall = h > w
    rest_w = w * (1.5 if tall else 0.8)
    height = rest_w * ph / pw
    rest = {"z": 1.0, "x": (w - rest_w) / 2 if not tall else w * 0.06, "y": max((h - height) / 2, h * 0.09)}
    if before:  # the same page as in the shot before: the camera goes on from where it was
        rest = {k: before[k] for k in "zxy"}
    looks, n = [], len(shot["look"])
    first = 0.1 if before else 0.55
    room = shot["dur"] - first
    for k, (x, y, bw, bh) in enumerate(shot["look"]):
        bx, by, bw, bh = x * rest_w, y * height, bw * rest_w, bh * height
        z = min(w * 0.86 / bw, h * 0.5 / bh, min(max(1.5 * pw / rest_w, 3.0), 5.0) if tall else 3.0)  # on a phone the words have to be big
        side = 0 if shot.get("snug") else 8  # its edges are between two words already
        z = max(1 + (z - 1) * shot.get("zoom", 1), 1.0 if shot.get("zoom", 1) < 1 else 1.12)
        move = min(0.8, room / n * 0.4)
        # the page always covers the frame: never slide past its edge
        left, top = w / 2 - (bx + bw / 2) * z, h * 0.46 - (by + bh / 2) * z
        left = min(max(left, w - rest_w * z), 0) if rest_w * z > w else (w - rest_w * z) / 2
        top = min(max(top, h - height * z), 0) if height * z > h else (h - height * z) / 2
        looks.append({"t": snap(at + first + k * room / n), "move": round(move, 3), "z": round(z, 4), "x": round(left, 1), "y": round(top, 1), "box": [round(v, 1) for v in (bx - side, by - 8, bw + 2 * side, bh + 16)]})
    out = {"w": round(rest_w), "h": round(height), "rest": rest, "looks": looks, "cursor": None, "flat": bool(before), "spot": before["box"] if before else None}
    if shot.get("cursor") and looks:
        last = looks[-1]
        x, y = last["box"][0] + last["box"][2] * (0.55 if shot.get("click") else 0.93), last["box"][1] + last["box"][3] * (0.6 if shot.get("click") else 0.86)  # beside the words, unless it clicks
        arrive, move = last["t"] + last["move"] * 0.45, 0.75
        if shot.get("click"):  # the click ends the shot: what comes next is what it did
            arrive = max(arrive, at + shot["dur"] - 0.38 - move)
        move = min(move, max(at + shot["dur"] - 0.38 - arrive, 0.25))
        out["cursor"] = {"x0": round(rest_w * 0.72), "y0": round(min(height, h) * 0.82), "x": round(x, 1), "y": round(y, 1), "t": round(arrive, 3), "move": round(move, 3),
                         "click": min(snap(arrive + move + 0.08), snap(at + shot["dur"] - 2 / FPS)) if shot.get("click") else 0, "z": last["z"], "size": round(1.15 / last["z"], 3)}
    return out


def two(text: str) -> tuple[int, int] | None:
    m = re.fullmatch(r"\s*(\d+)\s*(?:of|/)\s*(\d+)\s*", text or "")
    return (int(m[1]), int(m[2])) if m and 0 < int(m[2]) <= 40 and int(m[1]) <= int(m[2]) else None


def scenes(shots: list[dict]) -> list[list[int]]:
    """Which shots are drawn together: those with the same scene name, one after the other."""
    out = []
    for i, s in enumerate(shots):
        if i and s.get("scene") and s["scene"] == shots[i - 1].get("scene"):
            out[-1].append(i)
        else:
            out.append([i])
    return out


# What a finished scene depends on. Anything not in here can change without drawing it again.
LOOKS = ("kind", "dur", "enter", "text", "tone", "score", "size", "look", "cursor", "click", "from_second", "speed", "who", "words", "lead", "cut", "side", "zoom", "before", "leaves")


def compose(plan: dict, shots: list[dict], take=lambda of: 0) -> tuple[list[dict], list[tuple[str, float]]]:
    """The film as scenes ready to draw, and the sounds the edit itself needs: (name, when). `take`: how often a shot was asked to be cut again."""
    w, h = (1080, 1920) if plan["ratio"] == "9:16" else (1920, 1080)
    out, cues, met = [], [], set()
    roles = {c["name"]: c for c in plan["cast"]}
    editorial, style = direction.editorial(plan), styles.of(plan)
    own = [] if (style["name"], style["captions"]) == (styles.FIRST, "plain") else [style["name"], style["captions"]]  # a film without a style keeps the scenes it has
    first = plan["cast"][0]["name"] if plan["cast"] else ""
    captions = plan.get("captions") or {}
    for i, s in enumerate(shots):
        q = shots[i - 1] if i else {}
        if s["kind"] == "screen" and q and not s.get("from_second") and s["file"] == q.get("file"):  # the same recording goes on, it does not start again
            s["from_second"] = round(q.get("from_second", 0) + q["dur"] * q.get("speed", 1), 3)
        who = roles.get(s["who"])
        s["title"] = who["role"] if who and who.get("role") and s["kind"] == "talk" and s["who"] not in met else ""  # shown once
        if s["title"]:
            met.add(s["who"])
        s["enter"] = s.get("enter", "cut") if i else "cut"
        s["leaves"] = shots[i + 1].get("enter", "cut") if i + 1 < len(shots) else ""  # how we go out is part of this shot, so it can be drawn alone
        if editorial and s["kind"] == "screen":
            s["hold"] = bool(q and q.get("file") == s["file"] and q.get("look") == s["look"] and
                             not (q.get("portrait") or s.get("portrait") or q.get("milestones") or s.get("milestones")))
            s["came"] = q["look"][-1] if q.get("file") == s["file"] and q.get("look") and s["look"] and not (s["hold"] or q.get("portrait") or q.get("milestones")) else None
        if s["kind"] == "screen" and not editorial:  # the same page as in the shot before: the camera goes on from where it was
            same = q.get("kind") == "screen" and q["file"] == s["file"] and q["camera_at"]
            s["before"] = {n: same[n] for n in ("z", "x", "y", "box")} if same else None
            looks_ = page_of({**s, "dur": snap(s["dur"])}, w, h, 0, s["before"])["looks"]
            s["camera_at"] = looks_[-1] if looks_ else None
    for run in scenes(shots):
        base = snap(shots[run[0]]["at"])
        part = [shots[i] for i in run]
        body, data, media, heard = scene(plan, part, base, w, h, run[0] == 0, run[-1] == len(shots) - 1, first)
        if run[0] and part[0].get("music") == "off" and shots[run[0] - 1].get("music") != "off":
            heard.append(("riser", 0.0))
        spec = []
        for s in part:
            source = s.get("clip") or s.get("still")
            one = {k: s.get(k) for k in LOOKS} | ({"snug": True} if s.get("snug") else {}) | {"title": s["title"], "source": [Path(source).name, Path(source).stat().st_size if Path(source).is_file() else 0] if source else []}
            one |= {k: s[k] for k in ("fx", "motion") if s.get(k)} | ({"face": Path(s["badge"]).name} if "face" in s.get("fx", []) and s.get("badge") else {})
            if editorial:
                one.update(milestones=s.get("milestones"), hold=s.get("hold"), came=s.get("came"), presentation=plan["presentation"], label=s.get("label"), headline=s.get("headline"),
                           badge=Path(s["badge"]).name if s.get("badge") else "", portrait=s.get("portrait"))
            spec.append(one | {"take": take(name_of(one))})
        out.append({"key": name_of(*(["editorial-v2"] if editorial else []), *own, spec, plan["ratio"], captions, run[0] == 0, run[-1] == len(shots) - 1, [s["cursor"] == first for s in part if s.get("cursor")]),
                    "shots": [s["n"] for s in part], "specs": [name_of({k: v for k, v in one.items() if k != "take"}) for one in spec],
                    "at": base, "dur": snap(sum(s["dur"] for s in part)), "body": body, "data": data, "media": media, "w": w, "h": h, "title": plan["title"], "style": style})
        cues += [(name, base + at) for name, at in heard]
    return out, [] if editorial and not plan.get("music") else sorted(cues, key=lambda c: c[1])


def scene(plan: dict, shots: list[dict], base: float, w: int, h: int, opens: bool, closes: bool, first: str) -> tuple[list, list, dict, list]:
    """One scene as parts of a page, its times counted from its own start: body, data for the script, files, sounds."""
    k, tall = min(w, h) / 1080, h > w
    captions = plan.get("captions") or {}
    body, data, cues, files = [], [], [], {}
    style = styles.of(plan)
    tint = style["accent"][0]

    def hear(name: str, when: float) -> None:
        """A sound of the cut, in the hand of this style."""
        if name := style["swap"].get(name, name):
            cues.append((name, when))

    def media(path: Path, i: int) -> str:
        name = f"assets/{i}{Path(path).suffix.lower()}"
        files[name] = path
        return name

    for i, s in enumerate(shots):
        at, dur, kind = snap(snap(s["at"]) - base), snap(s["dur"]), s["kind"]
        start = opens and i == 0
        span = f'data-start="{at}" data-duration="{dur}"'
        d = {"at": at, "dur": dur, "enter": s["enter"], "leaves": s["leaves"], "first": start, "zoom": s.get("zoom", 1)}
        clip = lambda inner: f'<div class="clip full" id="s{i}" {span} data-track-index="0"><div class="stage" id="m{i}">{inner}</div></div>'
        fx, motion = s.get("fx") or [], s.get("motion") or style["motion"]
        d |= ({"fx": fx} if fx else {}) | ({"motion": motion} if motion != "slam" else {})
        if d["enter"] in ("whip", "push"):
            hear("whoosh", at)
        if d["enter"] == "flash":
            hear("hit", at)
        if sound_ := styles.ARRIVE.get(d["enter"], ("", ""))[1]:
            hear(sound_, at)
        for f in fx:
            if styles.FX[f][2] and f not in ("circle", "arrow", "glitch"):
                hear(styles.FX[f][2], at + (0.3 if f in ("sweep", "face") else 0.04))
        if "glitch" in fx:
            cues += [("glitch", at + dur * 0.3), ("glitch", at + dur * 0.72)]
        cues += [(x["name"], at + x["at"] * dur) for x in s.get("sfx") or []]
        over = "".join((f'<div class="sweep" id="sw{i}"></div>' if "sweep" in fx else "", f'<div class="speed" id="sp-{i}"></div>' if "lines" in fx else "",
                        styles.confetti(i, dur, w, h, tint) if "confetti" in fx else ""))
        if s.get("music") == "off" and i and shots[i - 1].get("music") != "off":
            hear("riser", at)
        if kind == "screen":
            d["page"] = p = panel(s, w, h, at) if direction.editorial(plan) else page_of({**s, "dur": dur}, w, h, at, s.get("before"))
            src = media(s["still"] if not s.get("clip") else s["clip"], i)
            film = src.endswith((".mp4", ".mov", ".webm"))
            inner = (f'<video id="v{i}" muted playsinline src="{src}" {span} data-media-start="{s.get("from_second", 0)}" data-playback-rate="{s.get("speed", 1)}" data-track-index="0"></video>'
                     if film else f'<img src="{src}">')
            drawn = next((f for f in fx if f in ("circle", "arrow")), "") if p["looks"] else ""
            marks = f'<div class="spot{" soft" if drawn else ""}" id="sp{i}"></div>' if p["looks"] else ""  # one light that travels with the camera
            if drawn:
                last = p["looks"][-1]
                d["drawn"] = snap(last["t"] + last["move"] * 0.8)
                marks += styles.drawing(drawn, i, last["box"], last["z"], tint, (p["w"], p["h"]))
                hear(styles.FX[drawn][2], d["drawn"])
            hand = ""
            if p["cursor"]:
                hue = tint if s["cursor"] == first else "#7ed0ff"
                hand = f'<div class="cursor" id="c{i}">{CURSOR}<b style="background:{hue}">{esc(s["cursor"])}</b></div>'
                if p["cursor"]["click"]:
                    cues.append(("click", p["cursor"]["click"]))
            layer = f'<div class="page" id="p{i}" style="width:{p["w"]}px;height:{p["h"]}px;border-radius:16px">{inner}{marks}{hand}</div>'
            if direction.editorial(plan):
                d.update(brief=True, lift=100 if tall else 50, hold=s.get("hold"), markers=bool(s.get("milestones")))
                if s.get("milestones") or s.get("portrait") and s.get("badge"):
                    d.pop("page")
                elif not s.get("hold"):
                    cues.extend(("tick", l["t"] + l["move"] * .8) for l in p["looks"])  # the camera lands on the proof
                whole = layout(plan, s, p, layer, w, files, i)
            else:
                whole = f'<div class="desk">{layer}</div>'
            if "face" in fx and s.get("badge"):
                files[f"assets/face{i}.jpg"] = s["badge"]
                whole += f'<div class="pip" id="pip{i}" style="width:{int(250 * k)}px;height:{int(250 * k)}px;left:4%;bottom:{27 if tall else 5}%"><img src="assets/face{i}.jpg"></div>'
            whole += over
            d["hide"] = film  # a recording times itself inside an untimed desk, which the timeline shows and hides
            body.append(f'<div class="stage" id="m{i}">{whole}</div>' if film else clip(whole))
        elif kind == "card" and s.get("score"):
            back, ink = style["tones"]["dark"]
            rows, d["score"] = [], []
            size = 150 * k if not tall else 170 * k
            for q, (label, value) in enumerate((("before", s["score"]["before"]), ("after", s["score"]["after"]))):
                got, of = two(value)
                begin = snap(at + 0.15 + q * max(dur * 0.32, 0.7))
                gap = min(0.09, 0.8 / of)
                d["score"].append({"t": begin, "got": got, "of": of, "gap": gap})
                boxes = "".join(f'<i><u id="x{i}-{q}-{b}" style="background:{GOOD if b < got else BAD}"></u></i>' for b in range(of))
                rows.append(f'<div id="r{i}-{q}" style="margin:{int(38 * k)}px 0"><p style="font-size:{int(46 * k)}px">{esc(s["score"].get(label + "_label") or label.title())}</p>'
                            f'<div class="n" id="v{i}-{q}" style="font-size:{int(size)}px;color:{ink if not q else GOOD}">{got} of {of}</div>'
                            f'<div class="boxes" style="height:{int(54 * k)}px;margin-top:{int(20 * k)}px">{boxes}</div></div>')
                cues += [("tick", begin + b * gap) for b in range(of)] + ([("win", begin + of * gap)] if q else [])
            body.append(clip(f'<div class="full" style="background:{back}"></div><div class="score">{"".join(rows)}</div>{over}'))
        elif kind == "card":
            back, ink = style["tones"][s.get("tone", "dark")]
            if motion == "mark":
                ink = style["accent"][1] if s.get("tone", "dark") != "accent" else ink
            said_ = s["text"].upper() if style["upper"] else s["text"]
            rows, size = fit(said_, w * (0.86 if motion != "mark" else 0.8), 440 * k, 90 * k, 3 if tall else 2, style["font"])
            d["card"] = True
            body.append(clip(f'<div class="full" style="background:{back}"></div><div class="big{" marked" if motion == "mark" else ""}" style="left:7%;right:7%;top:50%;font-size:{size}px;color:{ink};'
                             f'margin-top:{-int(size * 0.5 * len(rows))}px">{spans(rows, f"k{i}", motion)}</div>{over}'))
            hear(styles.MOTION[motion][1], at + 0.04)
        elif kind == "end":
            d["last"] = True
            body.append(clip(f'<div class="end" id="e{i}"><img src="assets/wordmark.png" style="width:{int(w * (0.42 if not tall else 0.74))}px;margin-bottom:{int(54 * k)}px">'
                             f'<h2 style="font-size:{int(66 * k)}px;max-width:84%;margin-bottom:{int(34 * k)}px">{esc(s["text"])}</h2><p style="font-size:{int(40 * k)}px">neatlogs.com</p></div>{over}'))
        else:
            film = bool(s.get("clip"))
            src = media(s["clip"] if film else s["still"], i)
            grey = ";filter:grayscale(1) contrast(1.18)" if "mono" in fx else ""
            if "punch" in fx and film and not s.get("cut"):
                d["punch"] = snap(dur * 0.5)
            if film:
                body.append(f'<div class="stage" id="m{i}"><div class="full" id="in{i}" style="transform-origin:{"64%" if s.get("side") else "36%"} 34%{grey}"><video class="full" id="v{i}" muted playsinline src="{src}" {span} '
                            f'data-track-index="0"></video></div>{over}</div>')
                if s.get("cut"):
                    d["punch"] = snap(s["cut"])
            else:
                d["still"] = True
                body.append(clip(f'<div class="full" id="in{i}" style="{grey[1:]}"><img class="full" src="{src}"></div>{over}'))
        if s["text"] and kind not in ("card", "end"):
            rows, size = fit(s["text"].upper() if style["upper"] else s["text"], w * 0.8, 190 * k, 70 * k, 2, style["font"])
            d["big"] = True
            ink_ = f";color:{style['accent'][1]};text-shadow:none" if motion == "mark" else ""
            body.append(f'<div class="clip full" id="t{i}" {span} data-track-index="2" style="z-index:3"><div class="big over{" marked" if motion == "mark" else ""}" style="left:5%;top:{(6 if "bars" not in style["finish"] else 13) if not tall else 14}%;font-size:{size}px{ink_}">'
                        f'{spans(rows, f"b{i}", motion)}</div></div>')
            hear(styles.MOTION[motion][1], at + 0.14)
        if s.get("title"):
            d["name"] = min(dur, 2.4)
            low = 23 if not tall else 40
            body.append(f'<div class="clip name" id="n{i}" data-start="{at}" data-duration="{d["name"]}" data-track-index="3" style="left:5%;bottom:{low}%;z-index:4"><div>'
                        f'<strong style="font-size:{int(62 * k)}px">{esc(s["who"])}</strong><em style="font-size:{int(32 * k)}px">{esc(s["title"])}</em></div></div>')
        data.append(d)
        words = s.get("words") or []
        way = style["captions"]
        calm = direction.editorial(plan) and way in ("plain", "pill")  # a film led by screens is read: longer phrases, always on a pill, under the proof
        said = groups(words, (5 if tall else 7) if calm else ((3 if tall else 4) if way in ("sticker", "word") else 5 if tall else 8) if way in styles.CAPTION_FACE else (3 if tall else 6)) if captions.get("show", True) else []
        if kind in ("card", "end") and s["line"].casefold() == s["text"].casefold():
            said = []
        if calm and said and len(words) <= 7 and len(s["line"]) <= 42 and dur <= 4.5:
            said = [words]
        for q, g in enumerate(said):
            begin = max(at + s["lead"] + g[0][1], at)
            stop = at + s["lead"] + (said[q + 1][0][1] if q + 1 < len(said) else g[-1][2] + 0.25)
            stop = min(stop, at + dur - (0 if closes and i + 1 == len(shots) else QUIET))
            if stop - begin < 0.08:
                continue
            text = " ".join(x[0] for x in g)
            if calm:
                rows, size = fit(text, w * .84, (68 if tall else 72) * k * captions.get("size", 1), 28 * k, 2)
                look, shown, low = "pill calm", "<br>".join(esc(row) for row in rows), 248 if tall else 42
            elif way in styles.CAPTION_FACE:
                face, big = style["font"] if way in ("word", "sticker") else styles.FONTS / styles.CAPTION_FACE[way], styles.CAPTION_SIZE[way][0 if tall else 1]
                most = big * k * captions.get("size", 1)
                size = min(int(most), fit(text, w * 0.84, most, 30 * k, 1, face)[1])
                look, low = way + (" pill" if way in ("word", "serif") and kind == "screen" else ""), 520 if tall else 124 if "bars" in style["finish"] else 66
                ends = [at + s["lead"] + x[1] for x in g[1:]] + [""]
                shown = " ".join(f'<b class="cw" data-on="{round(max(at + s["lead"] + x[1], begin), 3)}" data-off="{off if off == "" else round(off, 3)}">{esc(x[0])}</b>' for x, off in zip(g, ends)) if way in ("word", "sticker") else esc(text)
            else:
                most = (68 if tall else 56) * k * captions.get("size", 1)
                size = min(int(most), fit(text, w * 0.86, most, 30 * k)[1])
                look, shown, low = "pill" if kind == "screen" or way == "pill" else "soft", esc(text), 520 if tall else 66
            body.append(f'<div class="clip cap {look}" id="q{i}-{q}" data-start="{begin:.3f}" data-duration="{stop - begin:.3f}" data-track-index="1" '
                        f'style="bottom:{int(low * k)}px;font-size:{size}px;z-index:5"><span>{shown}</span></div>')
    return body, data, files, cues


def page(part: dict, folder: Path) -> Path:
    """Write one scene as a page the renderer can open."""
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "assets").mkdir(parents=True)
    shutil.copy(FONT, folder / "assets" / "sans.ttf")
    shutil.copy(WORDMARK, folder / "assets" / "wordmark.png")
    style, w, h = part.get("style") or styles.of({}), part["w"], part["h"]
    shutil.copy(style["font"], folder / "assets" / f"show{style['font'].suffix}")
    for name, face in (("serif.ttf", styles.CAPTION_FACE["serif"]), ("mono.ttf", styles.CAPTION_FACE["mono"])):
        shutil.copy(styles.FONTS / face, folder / "assets" / name)
    if "grain" in style["finish"]:
        styles.grain(folder / "assets" / "grain.png")
    used = {d.get(k) for d in part["data"] for k in ("enter", "leaves")} | {f for d in part["data"] for f in d.get("fx", [])}
    extra = (styles.finish(style, h > w) + (styles.FILTERS if "glitch" in used else "") + ('<div id="burn"></div>' if "burn" in used else "") + ('<div id="wipe"></div>' if "wipe" in used else "") +
             ('<div id="blinds">' + "<i></i>" * 9 + "</div>" if "shutter" in used else ""))
    if (TOOLS / "gsap").is_dir():
        shutil.copy(TOOLS / "gsap" / "dist" / "gsap.min.js", folder / "assets" / "gsap.js")
    for name, path in part["media"].items():
        shutil.copy(path, folder / name)
    code = SCRIPT.replace("__EFFECTS__", styles.SCRIPT).replace("__WORDS__", styles.WORDS).replace("__TOTAL__", str(part["dur"])).replace("__DATA__", json.dumps(part["data"]).replace("</", "<\\/"))
    (folder / "index.html").write_text(
        f'<!doctype html><html><head><meta charset="utf-8"><title>{esc(part["title"])}</title><script src="assets/gsap.js"></script><style>{STYLE}{styles.css(style, h > w)}</style></head><body>'
        f'<div id="root" data-composition-id="main" data-start="0" data-duration="{part["dur"]}" data-width="{w}" data-height="{h}" data-fps="{FPS}" style="width:{w}px;height:{h}px">'
        f'{"".join(part["body"])}{extra}<div class="full" id="dip" style="background:#000;opacity:0;z-index:6"></div><div class="full" id="flash" style="background:#fff;opacity:0;z-index:7"></div></div>'
        f'<script>{code}</script></body></html>')
    return folder


SHELLS = (Path("/usr/bin/chromium-headless-shell"), Path("/usr/lib/chromium/chromium-headless-shell"))  # draws frames far faster than the whole browser
ATONCE = int(os.environ.get("NEATCONTENT_SCENES", "0")) or max((os.cpu_count() or 2) // 2, 1)  # scenes drawn at the same time


def frames(film: Path) -> int:
    found = re.findall(r"frame=\s*(\d+)", ff("-i", str(film), "-map", "0:v", "-c", "copy", "-f", "null", "-"))
    return int(found[-1]) if found else 0


def missing(parts: list[dict], folder: Path) -> list[dict]:
    return [p for p in parts if not (folder / "scenes" / f"{p['key']}.mp4").is_file()]


def cut(parts: list[dict], folder: Path, out: Path, say=lambda done, of: None) -> Path:
    """Draw the scenes that are not there yet and join them all. Joining copies the picture as it is, so a kept scene stays exactly the same."""
    (folder / "scenes").mkdir(parents=True, exist_ok=True)
    todo = missing(parts, folder)
    count = {p["key"]: 0 for p in todo}
    of = sum(round(p["dur"] * FPS) for p in todo)

    def draw(part: dict) -> None:
        def heard(done: int, _: int) -> None:
            count[part["key"]] = done
            say(sum(count.values()), of)
        want, desk = round(part["dur"] * FPS), folder / f"desk-{part['key']}"
        raw = folder / "scenes" / f"{part['key']}.part.mp4"
        for last in (False, True):  # a browser can fall over; what it left is thrown away and the scene drawn once more
            try:
                render(page(part, desk), raw, heard, workers=max((os.cpu_count() or 2) // max(min(len(todo), ATONCE), 1), 1))
                got = frames(raw)
                if got != want:
                    raise RuntimeError(f"a scene has {got} frames, not {want}")
                break
            except RuntimeError as error:
                if last:
                    raise
                log.warning("drawing a scene again: %s", str(error)[-300:])
        shutil.rmtree(desk, ignore_errors=True)
        raw.replace(folder / "scenes" / f"{part['key']}.mp4")

    with ThreadPoolExecutor(ATONCE) as pool:
        list(pool.map(draw, sorted({p["key"]: p for p in todo}.values(), key=lambda p: -p["dur"])))
    listing = out.with_suffix(".txt")
    listing.write_text("".join(f"file 'scenes/{p['key']}.mp4'\n" for p in parts))
    ff("-f", "concat", "-i", str(listing), "-map", "0:v", "-c", "copy", "-movflags", "+faststart", str(out))
    listing.unlink()
    return out


def render(folder: Path, out: Path, say=lambda done, of: None, limit: int = 1500, workers: int = 1) -> Path:
    """Draw every frame. `say` hears how many are done."""
    chrome = os.environ.get("NEATCONTENT_CHROME") or next((str(p) for p in SHELLS if p.is_file()), None) or shutil.which("chromium") or ""
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "TMPDIR")}  # no keys: this only draws
    env |= {"HYPERFRAMES_RENDER_LOCK": "off",  # we decide how many scenes are drawn side by side
            "HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1", "DO_NOT_TRACK": "1", "HYPERFRAMES_BROWSER_PATH": chrome,
            "PRODUCER_HEADLESS_SHELL_PATH": chrome, "PUPPETEER_EXECUTABLE_PATH": chrome}
    cmd = ["nice", "node", str(TOOLS / "hyperframes" / "bin" / "hyperframes.mjs"), "render", str(folder), "-o", str(out), "--fps", str(FPS), "--crf", "17",
           "--max-bitrate", "14M", "--keyframe-interval", "2", "--workers", os.environ.get("NEATCONTENT_WORKERS") or str(workers)]
    import threading
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=env, cwd=folder)
    stop, tail = threading.Timer(limit, proc.kill), []
    stop.start()
    try:
        for line in proc.stdout:
            tail = (tail + [line.rstrip()])[-60:]
            seen = re.search(r'"code":"capture","done":(\d+),"total":(\d+)', line)
            if seen:
                say(int(seen[1]), int(seen[2]))
        code = proc.wait()
    finally:
        stop.cancel()
        proc.stdout.close()
    if code or not out.is_file():
        raise RuntimeError("the editor stopped: " + "\n".join(l for l in tail if "hf-progress" not in l)[-1500:])
    return out


# ---- looking at it ------------------------------------------------------------------------------------
def look(film: Path, shots: list[dict], folder: Path, only: list[int] | None = None) -> list[Path]:
    """Pictures of a finished film for eyes that cannot play one: a row for every shot, its start, middle and end."""
    from PIL import Image, ImageDraw, ImageFont
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("film-*.jpg"):
        old.unlink()
    seen = [s for s in shots if only is None or s["n"] in only]
    if not seen:
        return []
    last = frames(film) - 1
    want = [min(round((s["at"] + s["dur"] * part) * FPS), last) for s in seen for part in (0.22, 0.55, 0.9)]
    raw = folder / "frames"
    shutil.rmtree(raw, ignore_errors=True)
    raw.mkdir()
    ff("-i", str(film), "-vf", "select='" + "+".join(f"eq(n,{n})" for n in sorted(set(want))) + "',scale=640:360:force_original_aspect_ratio=decrease", "-fps_mode", "passthrough", "-q:v", "3", str(raw / "%04d.jpg"))
    place = {n: raw / f"{i:04d}.jpg" for i, n in enumerate(sorted(set(want)), 1)}
    font, out = ImageFont.truetype(str(FONT), 22), []
    with Image.open(place[want[0]]) as first:
        w, h = first.size
    for start in range(0, len(seen), 5):
        part = seen[start:start + 5]
        sheet = Image.new("RGB", (max(w * 3 + 20, 900), len(part) * (h + 44)), "#15171b")
        pen = ImageDraw.Draw(sheet)
        for r, s in enumerate(part):
            y = r * (h + 44)
            pen.text((8, y + 8), f"Shot {s['n']}   {s['at']:.1f} to {s['at'] + s['dur']:.1f} s   {s.get('scene', '')}", font=font, fill="#ffb02e")
            for c in range(3):
                with Image.open(place[want[(start + r) * 3 + c]]) as img:
                    sheet.paste(img, (c * (w + 10), y + 40))
        out.append(folder / f"film-{len(out) + 1}.jpg")
        sheet.save(out[-1], quality=88)
    shutil.rmtree(raw, ignore_errors=True)
    return out


# ---- sound -------------------------------------------------------------------------------------------
def ff(*args: str) -> str:
    done = subprocess.run(["nice", "ffmpeg", "-hide_banner", "-nostats", "-y", *args], capture_output=True, text=True, errors="replace")
    if done.returncode:
        raise RuntimeError("ffmpeg: " + done.stderr[-800:])
    return done.stderr


def size(path: Path) -> tuple[int, int]:
    """Width and height of a picture or a recording."""
    if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        from PIL import Image
        with Image.open(path) as img:
            return img.size
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path)], capture_output=True, text=True, errors="replace").stderr
    found = re.search(r"Video:.*?\b(\d{2,5})x(\d{2,5})\b", err)
    if not found:
        raise RuntimeError("this recording has no picture")
    return int(found[1]), int(found[2])


SHEET_EVERY = 2


def contact_sheet(film: Path) -> None:
    """The writer cannot watch a recording, so it gets a picture of it: a frame every two seconds, left to right, top to bottom."""
    try:
        ff("-t", "120", "-i", str(film), "-vf", f"fps=10,select='not(mod(n,{10 * SHEET_EVERY}))',scale=640:-2,tile=4x15:nb_frames=60", "-frames:v", "1", "-q:v", "4", str(film.with_name(film.name + ".sheet.jpg")))
    except (OSError, RuntimeError) as error:
        log.warning("no pictures from a recording: %s", str(error)[:200])


def loudness(path: Path) -> float | None:
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", ff("-i", str(path), "-af", "apad=pad_dur=1,ebur128", "-f", "null", "-"))
    return float(found[-1]) if found and float(found[-1]) > -69 else None


def level(voice: Path, folder: Path, goal: float = -16.0) -> Path:
    """A line at an even level, in a file of its own. Doing this inside the big mix lost the start times on newer ffmpeg."""
    out = folder / f"level-{voice.stem}.wav"
    if not out.exists():
        now = loudness(voice)
        gain = min(max(goal - now, -20), 20) if now is not None else 0
        part = out.with_suffix(".part.wav")
        ff("-i", str(voice), "-af", f"highpass=f=75,volume={gain:.2f}dB,acompressor=threshold=-18dB:ratio=3:attack=5:release=90,alimiter=limit=0.7:level=false",
           "-ar", "48000", "-ac", "2", str(part))
        part.replace(out)
    return out


def peak(path: Path) -> float:
    """When a sound is loudest: that moment goes on the cut, not its first sample."""
    raw = path.with_suffix(".peak.wav")
    ff("-i", str(path), "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le", str(raw))
    with wave.open(str(raw)) as w:
        data = array.array("h", w.readframes(w.getnframes()))
    raw.unlink()
    step = 80
    power = [max(map(abs, data[i:i + step]), default=0) for i in range(0, len(data), step)]
    return power.index(max(power)) * step / 8000 if power else 0.0


def windows(path: Path, step: float = 0.5) -> list[float]:
    """How strong a sound is, half a second at a time."""
    raw = path.with_suffix(".win.wav")
    ff("-i", str(path), "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le", str(raw))
    with wave.open(str(raw)) as w:
        data = array.array("h", w.readframes(w.getnframes()))
    raw.unlink()
    size_ = int(8000 * step)
    return [(sum(v * v for v in data[i:i + size_:4]) / max(size_ // 4, 1)) ** 0.5 for i in range(0, len(data), size_)]


def len_of(path: Path) -> float:
    return len(windows(path)) * 0.5


def drop(path: Path) -> float:
    """Where a track jumps up the most, looking past its start and before its end."""
    power = windows(path)
    spots = range(max(int(len(power) * 0.2), 1), max(int(len(power) * 0.6), 2))
    return max((i for i in spots if i + 1 < len(power)), key=lambda i: (power[i] + power[i + 1]) / 2 - power[i - 1], default=0) * 0.5


# How loud each thing sits, and how close together the same sound may come.
LOUD = {"whoosh": -15, "hit": -10, "click": -11, "riser": -17, "tick": -20, "win": -12} | styles.SFX_LOUD


def mix(shots: list[dict], cues: list, kit: dict, music: Path | None, folder: Path, out: Path, levels: dict | None = None) -> Path:
    """Voices first, then everything else around them. Music stops where the plan wants silence and comes back on the cut."""
    total = sum(s["dur"] for s in shots)
    more = {k: (levels or {}).get(k, 0) for k in ("voice", "music", "sounds")}  # dB louder or softer than we would have it
    inputs, graph, said, bed, score = [], [], [], [], []

    def layer(path: Path, at: float, how: str, into: list) -> None:
        n = len(inputs) // 2
        inputs.extend(["-i", str(path)])
        ms = max(round(at * 1000), 0)
        graph.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,{how},adelay={ms}|{ms},apad,atrim=0:{total:.3f}[x{n}]")
        into.append(f"[x{n}]")

    for s in shots:
        if s.get("voice"):
            layer(level(Path(s["voice"]), folder), s["at"] + s["lead"], f"volume={more['voice']}dB", said)
        if s.get("effect"):
            keep = min(s["dur"] + 0.25, total - s["at"])
            layer(s["effect"], s["at"], f"atrim=0:{keep:.3f},afade=t=in:d=0.03,afade=t=out:st={max(keep - 0.3, 0):.3f}:d=0.3,volume={(-17 if s.get('voice') else -9) + more['sounds']}dB", bed)
    last, tops = {}, {name: peak(path) for name, path in kit.items()}
    for name, at in cues:
        if name not in kit or at - last.get(name, -9) < 0.06:
            continue
        last[name] = at
        early = at - tops[name]
        cut = f"atrim=start={-early:.3f},asetpts=PTS-STARTPTS," if early < 0 else ""
        if name == "riser":  # it builds up to the silence and stops dead there
            cut += f"atrim=0:{tops[name] + min(early, 0):.3f}," if tops[name] + min(early, 0) > 0.1 else "volume=0,"
        layer(kit[name], max(early, 0), f"{cut}volume={LOUD[name] + more['sounds']}dB", bed)
    if music:
        quiet = [(s["at"], s["at"] + s["dur"]) for s in shots if s.get("music") == "off"]
        pieces, start = [], 0.0
        for a, b in quiet:
            if a > start:
                pieces.append((start, a))
            start = b
        if start < total:
            pieces.append((start, total))
        now = loudness(music)
        gain = min(max(-20 - now, -30), 12) if now is not None else -14
        length = len_of(music)
        for a, b in pieces:  # after a silence the music comes back on its own biggest moment, not wherever it had got to
            keep = b - a
            skip = 0.0 if a == 0 else min(drop(music), max(length - keep, 0)) if quiet and a == quiet[-1][1] else min(a, max(length - keep, 0))
            out_ = 1.4 if b == total else 0.05
            layer(music, a, f"atrim={skip:.3f}:{skip + keep:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(keep - out_, 0):.3f}:d={out_},volume={gain + more['music']:.2f}dB", score)
    join = lambda parts, tail: graph.append((f"{''.join(parts)}amix={len(parts)}:normalize=0" if parts else f"anullsrc=r=48000:cl=stereo,atrim=0:{total:.3f}") + tail)
    join(said, ",asplit=2[vo][key]")
    join(bed, "[bed]")
    join(score, "[score]")  # only the music steps back for a voice; the room and the hits stay
    graph.append("[score][key]sidechaincompress=threshold=0.05:ratio=3:attack=30:release=400[duck];[vo][duck][bed]amix=3:normalize=0[a]")
    raw = out.with_suffix(".raw.wav")
    ff(*inputs, "-filter_complex", ";".join(graph), "-map", "[a]", "-t", f"{total:.3f}", "-ar", "48000", str(raw))
    now = loudness(raw)
    gain = -14 - now if now is not None else 0
    ff("-i", str(raw), "-af", f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.8:attack=3:release=80:level=false,aresample=48000", str(out))
    raw.unlink()
    return out


def join(picture: Path, sound: Path, out: Path) -> Path:
    part = out.with_name("part-" + out.name)
    ff("-i", str(picture), "-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(part))
    return part.replace(out)


# ---- the last look before a person sees it -----------------------------------------------------------
def faults(film: Path, shots: list[dict], sound: Path) -> list[str]:
    """What a viewer would notice at once and a machine can measure. Empty: fine."""
    out, total = [], sum(s["dur"] for s in shots)
    seen = ff("-i", str(film), "-vf", "blackdetect=d=1.2:pix_th=0.03", "-an", "-f", "null", "-")
    size = re.search(r"Duration: (\d+):(\d+):([\d.]+)", seen)
    real = int(size[1]) * 3600 + int(size[2]) * 60 + float(size[3]) if size else 0
    if abs(real - total) > 0.4:
        out.append(f"the film is {real:.1f} s long, not {total:.1f} s")
    out += [f"the picture is black at {float(b):.1f} s" for b in re.findall(r"black_start:([\d.]+)", seen)]
    for s in shots:  # every line must be heard where its shot is
        if s.get("voice"):
            heard = re.search(r"max_volume: (-?[\d.]+) dB", ff("-ss", f"{s['at'] + s['lead']:.3f}", "-t", f"{max(s['dur'] - s['lead'], 0.3):.3f}", "-i", str(sound), "-af", "volumedetect", "-f", "null", "-"))
            alone = re.search(r"max_volume: (-?[\d.]+) dB", ff("-i", str(s["voice"]), "-af", "volumedetect", "-f", "null", "-"))  # music hides a silent line in the mix
            if not heard or float(heard[1]) < -24 or not alone or float(alone[1]) < -45:
                out.append(f"nobody is heard at {s['at']:.1f} s")
    return out
