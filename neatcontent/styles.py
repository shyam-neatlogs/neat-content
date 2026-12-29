"""How a film is cut: its type, colours and captions, and the tested effects the Edit director may use.

A film without an `edit` is cut in the first style, exactly as before. Everything here is a name with one fixed behaviour, so
no model ever writes code or CSS: it picks names, this file knows what they do, and anything unknown is left out.
"""
from __future__ import annotations

from pathlib import Path

FONTS = Path(__file__).resolve().parent / "fonts"

# How we arrive in a shot, beside the first five in edit.ENTER: name -> (what it looks like, its sound).
ARRIVE = {"up": ("a fast camera move upwards into the next picture", "whoosh"), "spin": ("the picture turns away and the next one turns in", "whoosh"),
          "burn": ("warm light floods the picture, like the end of a film roll", "swish"), "glitch": ("the signal breaks for a moment", "glitch"),
          "iris": ("a circle closes on the picture and opens on the next one", "swish"), "wipe": ("a panel of colour sweeps over the screen", "whoosh"),
          "shutter": ("stripes close and open like blinds", "swish"), "soft": ("slowly out of focus and back, for a memory or a calm change", "")}

# What may happen in a shot: name -> (kinds of shot it fits, what it does, its sound).
FX = {"shake": (("talk", "action", "card", "screen"), "the camera is hit: one short hard shake", "boom"),
      "glitch": (("talk", "action", "card", "screen"), "the picture breaks twice for a moment: something is wrong", "glitch"),
      "punch": (("action",), "one hard jump closer in the middle of a moving shot", ""),
      "drift": (("action",), "the whole picture slowly tilts: unease", ""),
      "mono": (("talk", "action"), "black and white: the past, or the world with the bug", ""),
      "lines": (("talk", "action", "card"), "speed lines around the middle: comic energy", "whoosh"),
      "confetti": (("talk", "action", "card", "end"), "confetti falls: a real win, once in a film", "win"),
      "sweep": (("screen", "card", "end"), "a band of light runs over it: this is new", "sparkle"),
      "circle": (("screen",), "a hand draws a circle around the last place of `look`", "swish"),
      "arrow": (("screen",), "a hand-drawn arrow points at the last place of `look`", "swish"),
      "face": (("screen",), "the speaker's drawn face in a small circle over the screen; only for somebody on the team list", "pop")}

# How big words come in: name -> (what it looks like, its sound).
MOTION = {"slam": ("each word hits the screen", "hit"), "rise": ("words slide up into place, calm and clean", ""), "type": ("typed letter by letter", "typing"),
          "pop": ("words jump in like stickers", "pop"), "spread": ("wide letters close up slowly, like a cinema title", "boom"), "mark": ("a marker is pulled behind the words", "swish")}

CAPTIONS = {"plain": "white words with a soft shadow", "pill": "words on a dark plate, for screens and lessons", "word": "the word being said lights up",
            "sticker": "thick comic letters with a black edge, the word being said in colour", "serif": "small quiet cinema subtitles", "mono": "typewriter letters on black"}

# Letters of their own for some captions, and how big they are on a tall and on a wide film.
CAPTION_FACE = {"word": "", "sticker": "", "serif": "InstrumentSerif-Regular.ttf", "mono": "GeistMono-Bold.ttf"}
CAPTION_SIZE = {"word": (78, 62), "sticker": (104, 78), "serif": (84, 70), "mono": (50, 42)}

SFX = {"pop": ("One short bright bubble pop, cartoon interface, dry", 0.5), "boing": ("One springy cartoon boing, short and funny", 1.0), "glitch": ("Short digital glitch burst, broken signal, half a second", 0.7),
       "typing": ("Fast soft mechanical keyboard typing, close, one second", 1.0), "boom": ("Deep low cinematic boom, short tail, trailer hit", 1.8), "ding": ("One clean small bell ding, correct answer", 0.9),
       "scratch": ("One vinyl record scratch stop, comedic", 0.8), "camera": ("One camera shutter click, crisp", 0.5), "swish": ("Very soft short air swish, gentle paper movement", 0.6),
       "sparkle": ("Short magical shimmer sparkle, soft, modern product reveal", 1.2), "gasp": ("Small group of people gasp in surprise, short", 1.0), "laugh": ("Short warm laugh of a few friends in a room", 1.5)}
SFX_LOUD = {"pop": -14, "boing": -14, "glitch": -16, "typing": -19, "boom": -10, "ding": -15, "scratch": -13, "camera": -15, "swish": -20, "sparkle": -17, "gasp": -16, "laugh": -17}

PLAIN = {"dark": ("#0e1116", "#f4f5f7"), "accent": ("#ffb02e", "#15130d"), "light": ("#f3f1ec", "#15171b"), "alarm": ("#e5322d", "#ffffff")}

# A style is the hand that cuts the film. `swap` replaces a sound of the cut ("" leaves it out), `finish` lies over every picture.
STYLES = {
    "bold": {"what": "graphic and loud, big white letters, amber light: a story with people", "motion": "slam", "captions": "plain"},
    "launch": {"what": "a product launch: deep violet to blue, clean big type that rises, light sweeps, everything smooth", "font": "BricolageGrotesque-Bold.ttf", "weight": 700,
               "tones": {"dark": ("#0b0820", "#f6f4ff"), "accent": ("#7c5cff", "#ffffff"), "light": ("#f4f2ff", "#17122e"), "alarm": ("#ff4d5e", "#ffffff")}, "accent": ("#8b6cff", "#ffffff"),
               "desk": "radial-gradient(110% 95% at 18% 0%,#6a4dff 0%,#2b1c86 40%,#0b0820 100%)", "motion": "rise", "captions": "word", "swap": {"hit": "swish"}, "finish": ("glow",)},
    "tutorial": {"what": "a lesson: light paper, dark ink, a marker that points, calm moves, plenty of time to read", "font": "InstrumentSans.ttf", "weight": 700,
                 "tones": {"dark": ("#1d2a26", "#f7f5ee"), "accent": ("#ffd84d", "#1b1a14"), "light": ("#f7f3e8", "#1b2320"), "alarm": ("#e8553f", "#ffffff")}, "accent": ("#ffd84d", "#1b1a14"),
                 "desk": "linear-gradient(#f7f3e8,#eee7d5)", "motion": "mark", "captions": "pill", "swap": {"hit": "tick", "whoosh": "swish", "boom": "tick", "riser": ""}, "finish": ()},
    "funny": {"what": "a funny reel: fat comic letters, sticker words, hard zooms, silly sounds, fast", "font": "LilitaOne-Regular.woff2", "weight": 400,
              "tones": {"dark": ("#1b1036", "#fff7d6"), "accent": ("#ffe14a", "#1b1036"), "light": ("#ff7ab8", "#ffffff"), "alarm": ("#ff3b3b", "#ffffff")}, "accent": ("#ffe14a", "#1b1036"),
              "desk": "radial-gradient(90% 80% at 50% 30%,#ff8fc4 0%,#8a4dff 60%,#33137a 100%)", "motion": "pop", "captions": "sticker", "swap": {"hit": "pop"}, "finish": ("dots",)},
    "trailer": {"what": "a cinema trailer: black bars, grain, tall letters, red, silence and booms", "font": "BigShoulders-Bold.ttf", "weight": 700, "upper": True,
                "tones": {"dark": ("#050506", "#ece7df"), "accent": ("#c5161d", "#fff4ea"), "light": ("#e9e3d8", "#0b0b0c"), "alarm": ("#c5161d", "#ffffff")}, "accent": ("#e02a2a", "#ffffff"),
                "desk": "radial-gradient(100% 90% at 50% 30%,#2a1416 0%,#0c0a0b 60%,#000 100%)", "motion": "spread", "captions": "serif", "swap": {"hit": "boom", "click": "click"}, "finish": ("bars", "grain", "vignette")},
    "human": {"what": "a warm portrait of people or an event: book letters, soft light, film grain, no hard hits", "font": "InstrumentSerif-Regular.ttf", "weight": 400,
              "tones": {"dark": ("#221a14", "#f6ead8"), "accent": ("#d98f4e", "#22160c"), "light": ("#f5ead9", "#2a1f17"), "alarm": ("#b5452f", "#fff3e6")}, "accent": ("#e8a15c", "#22160c"),
              "desk": "radial-gradient(110% 95% at 25% 0%,#8a5a3a 0%,#3a271c 55%,#1a120d 100%)", "motion": "rise", "captions": "serif", "swap": {"hit": "", "whoosh": "swish", "boom": "", "riser": ""}, "finish": ("grain", "vignette")},
    "terminal": {"what": "for engineers: a dark terminal, typed letters, a green light, broken signals", "font": "GeistMono-Bold.ttf", "weight": 700,
                 "tones": {"dark": ("#07110d", "#d7ffe9"), "accent": ("#27e08a", "#04130b"), "light": ("#dff7ea", "#07110d"), "alarm": ("#ff5247", "#160302")}, "accent": ("#27e08a", "#04130b"),
                 "desk": "radial-gradient(100% 90% at 30% 10%,#0f3a2a 0%,#081812 55%,#030806 100%)", "motion": "type", "captions": "mono", "swap": {"hit": "tick"}, "finish": ("scan",)},
}
FIRST = "bold"
USUAL = {"lesson": "tutorial", "product": "launch", "event": "human", "team": "human"}  # when the Edit director could not answer, by the format of the film
KNOWN = ("cut", "whip", "push", "flash", "dip", *ARRIVE)
QUICK = ("cut", "flash", "whip", "push", "glitch", "up")  # the others need time on both sides
CALM = ("cut", "dip", "soft", "wipe", "iris")  # a film led by screens is read: nothing may shake the page away

# How people and places are drawn. The writer says a name; anything else is taken as their own words.
ART = {"painted": "high-end animated feature film, sculpted 3D characters with visible hand-painted brush texture, adult natural proportions, rich cinematic light, detailed real world places",
       "ink": "bold inked graphic novel, like the cover art of a blockbuster game: confident black ink lines, painted colour, hard film light",
       "anime": "modern anime feature film, clean thin lines, painted backgrounds with depth, dramatic light, adult natural proportions",
       "clay": "stop-motion clay film, handmade adult figures with fingerprints in the clay, real small sets, warm practical lamps, shallow focus",
       "paper": "layered cut-paper theatre, figures and places cut from coloured paper with real shadows between the layers, visible paper fibre",
       "noir": "film noir drawing in deep black and white with one red accent, hard window light, long shadows, smoke, wet streets",
       "pop": "1960s pop art print, thick outlines, flat bright colour, halftone dots, strong comic poses"}
MOST_FX, MOST_HARD = 2, 6  # effects in one shot, and arrivals in a film that are not a cut


def of(plan: dict) -> dict:
    """The style of a film, whole: every key is there."""
    given = plan.get("edit") if isinstance(plan.get("edit"), dict) else {}
    name = given.get("style") if given.get("style") in STYLES else FIRST
    own = STYLES[name]
    return {"name": name, "font": FONTS / own.get("font", "InstrumentSans.ttf"), "weight": own.get("weight", 700), "upper": own.get("upper", False),
            "tones": own.get("tones", PLAIN), "accent": own.get("accent", PLAIN["accent"]), "desk": own.get("desk", ""), "motion": own["motion"],
            "captions": given.get("captions") if given.get("captions") in CAPTIONS else own["captions"], "swap": own.get("swap", {}), "finish": own.get("finish", ())}


def fits(name: str, kind: str) -> bool:
    return name in FX and kind in FX[name][0]


def shot_edit(shot: dict, kind: str) -> dict:
    """What a plan or the Edit director says about the cut of one shot, with only what we know and what fits its kind."""
    out = {}
    fx = [f for f in dict.fromkeys(x for x in (shot.get("fx") if isinstance(shot.get("fx"), list) else []) if isinstance(x, str)) if fits(f, kind)][:MOST_FX]
    if fx:
        out["fx"] = fx
    if isinstance(shot.get("motion"), str) and shot["motion"] in MOTION:
        out["motion"] = shot["motion"]
    sfx = []
    for x in (shot.get("sfx") if isinstance(shot.get("sfx"), list) else [])[:2]:
        if isinstance(x, dict) and isinstance(x.get("name"), str) and x["name"] in SFX:
            at = x.get("at") if isinstance(x.get("at"), (int, float)) and not isinstance(x.get("at"), bool) and 0 <= x["at"] <= 1 else 0
            sfx.append({"name": x["name"], "at": round(float(at), 2)})
    if sfx:
        out["sfx"] = sfx
    return out


def film_edit(value) -> dict:
    if not isinstance(value, dict) or value.get("style") not in STYLES:
        return {}
    return {"style": value["style"], **({"by": "director"} if value.get("by") == "director" else {}), **({"captions": value["captions"]} if isinstance(value.get("captions"), str) and value["captions"] in CAPTIONS else {})}


def art(value: str) -> str:
    return ART.get(value.strip().lower(), value) or ART["painted"]


def directed(plan: dict, doc: dict | None) -> str:
    """Put what the Edit director chose into the plan, inside our limits. Gives the name of the style."""
    asked, calm = film_edit(plan.get("edit")), plan.get("presentation") in ("screens", "badges")
    doc = doc if isinstance(doc, dict) else {}
    look = film_edit({**doc, "by": "director"})
    if asked:  # what the person asked for wins over what the director likes
        look = {**look, **asked, "by": "director"} if look else {**asked}
    if not look:
        usual = USUAL.get(plan.get("format", ""), "")
        look = {"style": usual} if usual else {}
    if look:
        plan["edit"] = look
    rows = {r["n"]: r for r in (doc.get("shots") if isinstance(doc.get("shots"), list) else []) if isinstance(r, dict) and isinstance(r.get("n"), int)}
    hard, party, before = 0, False, None
    for s in plan["shots"]:
        r = rows.get(s["n"], {})
        enter = r["enter"] if isinstance(r.get("enter"), str) and r["enter"] in KNOWN else s.get("enter", "cut")
        if before is None or s.get("music") == "off" or calm and enter not in CALM or enter not in QUICK and min(s["seconds"], before["seconds"]) < 1.5:
            enter = "cut"
        hard += enter != "cut"
        s["enter"] = enter if hard <= MOST_HARD else "cut"
        if r and s.get("music") != "off":  # the second of silence stays silent and still
            new = shot_edit(r, s["kind"])
            if calm:
                new["fx"] = [f for f in new.get("fx", []) if f in ("sweep", "circle", "arrow", "face")]
            if party:
                new["fx"] = [f for f in new.get("fx", []) if f != "confetti"]
            party = party or "confetti" in new.get("fx", [])
            s.update({k: v for k, v in new.items() if v})
        before = s
    return look.get("style", FIRST)


def catalogue() -> str:
    """The names, for the Edit director and the writer. The code is the only list, so the guide can never promise what is not there."""
    rows = lambda d, say: "\n".join(f"- `{k}`: {say(v)}" for k, v in d.items())
    return ("Styles (`style`):\n" + rows(STYLES, lambda v: v["what"]) + "\n\nCaptions (`captions`), when not the one of the style:\n" + rows(CAPTIONS, str) +
            "\n\nArriving in a shot (`enter`): `cut`, `whip` (fast sideways), `push` (dive in), `flash` (one big hit), `dip` (through black, time passes)\n" + rows(ARRIVE, lambda v: v[0]) +
            "\n\nEffects in a shot (`fx`), with the kinds of shot they fit:\n" + rows(FX, lambda v: f"{v[1]} ({', '.join(v[0])})") +
            "\n\nHow big words come in (`motion`), for a card, the end, or a shot with `text`:\n" + rows(MOTION, lambda v: v[0]) +
            "\n\nExtra sounds (`sfx`); `at` is a part of the shot from 0 to 1:\n" + ", ".join(f"`{k}`" for k in SFX))


# ---- what it looks like -------------------------------------------------------------------------------
def css(style: dict, tall: bool) -> str:
    if style["name"] == FIRST and style["captions"] == "plain":
        return EXTRA
    tint, ink = style["accent"]
    dark, pale = style["tones"]["dark"]
    kind = "woff2" if style["font"].suffix == ".woff2" else "truetype"
    out = EXTRA + f"@font-face{{font-family:Show;src:url(assets/show{style['font'].suffix}) format('{kind}')}}:root{{--tint:{tint};--ink:{ink}}}"
    if style["name"] != FIRST:
        upper = "text-transform:uppercase;letter-spacing:-.005em;" if style["upper"] else ""
        out += (f".big,.score,.end h2,.copy,.name strong{{font-family:Show,Sans;font-weight:{style['weight']};{upper}}}.big{{line-height:1.02}}"
                f".name div{{background:{tint};color:{ink}}}.spot{{box-shadow:0 0 0 3px {tint},0 0 0 4000px rgba(8,8,20,.66)}}.end{{background:{dark}}}.end h2{{color:{pale}}}.end p{{color:{tint}}}"
                f".desk{{background:{style['desk']}}}.brief{{background:{dark};color:{pale}}}.copy small,.markers div:last-child{{color:{tint}}}")
        if style["name"] == "tutorial":  # ink on paper, also at the end
            back, line = style["tones"]["light"]
            out += (f":root{{--logo:brightness(0)}}.end,.brief{{background:{back};color:{line}}}.end h2{{color:{line}}}.end img{{filter:brightness(0)}}.end p{{color:#8a6b00}}.byline small,.markers small{{color:#5c625c}}.copy small{{color:#8a6b00}}"
                    f".markers div:last-child{{color:#0b7a55}}.rule{{background:#d8d0bb}}.spot{{box-shadow:0 0 0 4px {tint},0 0 0 4000px rgba(24,26,20,.5)}}.page{{box-shadow:0 40px 90px rgba(60,48,20,.28),0 0 0 1px rgba(0,0,0,.08)}}")
        if style["name"] == "funny":
            out += ".big{text-shadow:0 .055em 0 rgba(0,0,0,.85)}.over{-webkit-text-stroke:.05em #1b1036;paint-order:stroke fill}"
    return out


EXTRA = """
@font-face{font-family:Serif2;src:url(assets/serif.ttf)}@font-face{font-family:Mono2;src:url(assets/mono.ttf)}
.spot.soft{box-shadow:0 0 0 4000px rgba(8,8,20,.38)!important}.big.marked{isolation:isolate}
.cap .cw{display:inline-block}
.cap.word span,.cap.word.pill span{font-family:Show,Sans}.cap.word span{text-shadow:0 2px 18px rgba(0,0,0,.75),0 1px 4px rgba(0,0,0,.8)}
.cap.sticker span{font-family:Show,Sans;letter-spacing:.005em;-webkit-text-stroke:.13em #120a24;paint-order:stroke fill;text-shadow:0 .07em 0 #120a24;padding:.1em .3em}
.cap.serif span{font-family:Serif2,serif;font-weight:400;letter-spacing:.008em;text-shadow:0 2px 14px rgba(0,0,0,.9),0 0 3px rgba(0,0,0,.9)}
.cap.mono span{font-family:Mono2,monospace;background:rgba(2,8,5,.88);border-radius:4px;letter-spacing:-.03em}
.over-all{position:absolute;inset:0;pointer-events:none;z-index:2}
.grain{inset:-128px;background:url(assets/grain.png);opacity:.17;mix-blend-mode:overlay}
.vignette{background:radial-gradient(120% 100% at 50% 48%,transparent 52%,rgba(0,0,0,.55) 100%)}
.glow{background:radial-gradient(70% 60% at 82% 100%,rgba(124,92,255,.2),transparent 70%)}
.scan{background:repeating-linear-gradient(rgba(0,0,0,.2) 0 2px,transparent 2px 5px)}
.dots{background:radial-gradient(rgba(255,255,255,.16) 24%,transparent 26%) 0 0/16px 16px;-webkit-mask:linear-gradient(200deg,#000,transparent 42%);mask:linear-gradient(200deg,#000,transparent 42%)}
.bar{position:absolute;left:0;right:0;height:9.6%;background:#000;z-index:8}
.sweep{position:absolute;top:-20%;bottom:-20%;left:0;width:26%;background:linear-gradient(90deg,transparent,rgba(255,255,255,.5),transparent);mix-blend-mode:screen;z-index:3;opacity:0}
.speed{position:absolute;inset:-60%;z-index:1;background:repeating-conic-gradient(rgba(255,255,255,.75) 0 .5deg,transparent .5deg 3.1deg,rgba(255,255,255,.5) 3.1deg 3.4deg,transparent 3.4deg 7deg);-webkit-mask:radial-gradient(circle,transparent 27%,#000 46%);mask:radial-gradient(circle,transparent 27%,#000 46%)}
.bit{position:absolute;top:-6%;z-index:4;border-radius:2px}
.draw{position:absolute;overflow:visible}.draw path{fill:none;stroke-linecap:round;stroke-linejoin:round}
.pip{position:absolute;z-index:4;border-radius:50%;overflow:hidden;border:7px solid var(--tint,#ffb02e);box-shadow:0 18px 50px rgba(0,0,0,.45);background:#222}.pip img{width:100%;height:100%;object-fit:cover}
.big .l{display:inline-block;white-space:pre}.big.marked{padding:0}.big.marked .row{display:table;position:relative;padding:.02em .12em .06em}.big .ink{position:absolute;left:0;right:0;top:8%;bottom:2%;background:var(--tint,#ffd84d);transform-origin:0 50%;border-radius:.08em;z-index:-1}
#burn{position:absolute;inset:-45%;z-index:6;opacity:0;mix-blend-mode:screen;background:radial-gradient(75% 110% at 88% 25%,#fff3c9 0%,#ffb13d 26%,#ff5a1e 52%,rgba(160,20,0,.35) 78%,transparent 100%)}
#wipe{position:absolute;inset:0;z-index:6;background:var(--tint,#ffb02e);transform:translateX(-101%)}
#blinds{position:absolute;inset:0;z-index:6;display:flex;flex-direction:column;visibility:hidden}#blinds i{flex:1;background:#050507;transform:scaleY(0);margin-bottom:-1px}
"""

# Every effect as one function of its start time, so any frame can still be drawn on its own.
SCRIPT = """
const E={
 up:{in:(m,t)=>tl.fromTo(m,{yPercent:12,scale:1.26,filter:'blur(20px)'},{yPercent:0,scale:1,filter:'blur(0px)',duration:.36,ease:'power4.out'},t),
     out:(m,e)=>tl.fromTo(m,{yPercent:0,scale:1,filter:'blur(0px)'},{yPercent:-12,scale:1.26,filter:'blur(18px)',duration:.16,ease:'power3.in',immediateRender:false},e-.16)},
 spin:{in:(m,t)=>tl.fromTo(m,{rotation:-16,scale:1.55,filter:'blur(16px)'},{rotation:0,scale:1,filter:'blur(0px)',duration:.42,ease:'power4.out'},t),
     out:(m,e)=>tl.fromTo(m,{rotation:0,scale:1,filter:'blur(0px)'},{rotation:16,scale:1.55,filter:'blur(14px)',duration:.18,ease:'power3.in',immediateRender:false},e-.18)},
 burn:{in:(m,t)=>tl.fromTo('#burn',{opacity:1,xPercent:0,scale:1.5},{opacity:0,xPercent:26,scale:1.9,duration:.5,ease:'power2.out',immediateRender:!t},t),
     out:(m,e)=>tl.fromTo('#burn',{opacity:0,xPercent:-26,scale:1.2},{opacity:1,xPercent:0,scale:1.5,duration:.3,ease:'power2.in',immediateRender:false},e-.3)},
 iris:{in:(m,t)=>tl.fromTo(m,{clipPath:'circle(0% at 50% 46%)'},{clipPath:'circle(76% at 50% 46%)',duration:.42,ease:'power3.out'},t),
     out:(m,e)=>tl.fromTo(m,{clipPath:'circle(76% at 50% 46%)'},{clipPath:'circle(0% at 50% 46%)',duration:.3,ease:'power3.in',immediateRender:false},e-.3)},
 wipe:{in:(m,t)=>tl.fromTo('#wipe',{xPercent:0,x:0},{xPercent:101,x:0,duration:.34,ease:'power3.out',immediateRender:!t},t),
     out:(m,e)=>tl.fromTo('#wipe',{xPercent:-101,x:0},{xPercent:0,x:0,duration:.24,ease:'power3.in',immediateRender:false},e-.24)},
 shutter:{in:(m,t)=>{tl.set('#blinds',{visibility:'visible'},t);tl.fromTo('#blinds i',{scaleY:1.02,transformOrigin:'50% 0%'},{scaleY:0,duration:.3,stagger:.015,ease:'power2.out',immediateRender:!t},t)},
     out:(m,e)=>{tl.set('#blinds',{visibility:'visible'},e-.28);tl.fromTo('#blinds i',{scaleY:0,transformOrigin:'50% 100%'},{scaleY:1.02,duration:.17,stagger:.012,ease:'power2.in',immediateRender:false},e-.28)}},
 soft:{in:(m,t)=>tl.fromTo(m,{opacity:0,filter:'blur(26px)',scale:1.06},{opacity:1,filter:'blur(0px)',scale:1,duration:.55,ease:'power2.out'},t),
     out:(m,e)=>tl.fromTo(m,{opacity:1,filter:'blur(0px)',scale:1},{opacity:0,filter:'blur(26px)',scale:1.05,duration:.42,ease:'power2.in',immediateRender:false},e-.42)},
 glitch:{in:(m,t)=>broken(m,t,5),out:(m,e)=>broken(m,e-4*F,4)}};
function broken(m,t,n){ const X=[34,-52,18,-26,44], K=['a','b','a','c','b'];
  for(let q=0;q<n;q++) tl.set(m,{x:X[q%5],skewX:q%2?5:-3,filter:'url(#g'+K[q%5]+')'},t+q*F);
  tl.set(m,{x:0,skewX:0,filter:'none'},t+n*F); }
const M={
 rise:(id,t)=>document.querySelectorAll('.'+id).forEach((w,i)=>tl.fromTo(w,{opacity:0,y:'.55em',filter:'blur(8px)'},{opacity:1,y:0,filter:'blur(0px)',duration:.5,ease:'expo.out'},t+i*.07)),
 pop:(id,t)=>document.querySelectorAll('.'+id).forEach((w,i)=>tl.fromTo(w,{opacity:0,scale:.2,rotation:i%2?14:-14},{opacity:1,scale:1,rotation:i%2?2.5:-2.5,duration:.34,ease:'back.out(2.6)'},t+i*.11)),
 spread:(id,t)=>document.querySelectorAll('.'+id).forEach(w=>tl.fromTo(w,{opacity:0,scaleX:1.32,filter:'blur(9px)'},{opacity:1,scaleX:1,filter:'blur(0px)',duration:.95,ease:'power3.out'},t)),
 type:(id,t)=>document.querySelectorAll('.'+id+' .l').forEach((l,i)=>tl.fromTo(l,{opacity:0},{opacity:1,duration:.001},t+i*F)),
 mark:(id,t)=>document.querySelectorAll('.'+id+'-ink').forEach((w,i)=>tl.fromTo(w,{scaleX:0},{scaleX:1,duration:.42,ease:'power3.inOut'},t+.12+i*.18))};
function fx(s,i,m){ const t=s.at, end=s.at+s.dur;
  (s.fx||[]).forEach(f=>{
    if(f==='shake'){ const X=[-15,13,-11,8,-6,4,-2,0], Y=[9,-12,7,-6,4,-3,1,0]; X.forEach((x,q)=>tl.set(m,{x:x,y:Y[q]},t+(q+1)*F)); }
    if(f==='glitch') [t+s.dur*.3,t+s.dur*.72].forEach(a=>broken(m,Math.round(a/F)*F,4));
    if(f==='drift') tl.fromTo('#in'+i,{rotation:-1.6,scale:1.09},{rotation:2.2,scale:1.13,duration:s.dur,ease:'none'},t);
    if(f==='sweep') tl.fromTo('#sw'+i,{xPercent:-140,skewX:-16,opacity:1},{xPercent:430,skewX:-16,opacity:1,duration:1.05,ease:'power2.inOut',immediateRender:false},t+.3);
    if(f==='lines') for(let q=0;q*2*F<s.dur;q++) tl.set('#sp-'+i,{rotation:(q*47)%360,opacity:.35+(q%3)*.12},t+q*2*F);
    if(f==='confetti') document.querySelectorAll('.bit'+i).forEach(b=>{const d=b.dataset; tl.fromTo(b,{y:0,x:0,rotation:0},{y:+d.y,x:+d.x,rotation:+d.r,duration:+d.d,ease:'none',immediateRender:false},t+ +d.t);});
    if(f==='face') tl.fromTo('#pip'+i,{scale:0},{scale:1,duration:.4,ease:'back.out(1.8)'},t+.2);
    if(f==='circle'||f==='arrow') document.querySelectorAll('.dr'+i).forEach((p,q)=>{const n=p.getTotalLength(); tl.fromTo(p,{strokeDasharray:n,strokeDashoffset:n,opacity:1},{strokeDashoffset:0,duration:q?.16:.5,ease:'power2.inOut'},s.drawn+(q?.46:0));});
  }); }
document.querySelectorAll('.grain').forEach(g=>{ for(let q=0;q*2*F<__TOTAL__;q++) tl.set(g,{x:(q*61)%128-64,y:(q*37)%128-64},q*2*F); });
"""
# After the captions are on the page: the word that is being said.
WORDS = "document.querySelectorAll('.cw').forEach(w=>{ if(w.dataset.on==='') return; tl.set(w,{color:'var(--tint)'},+w.dataset.on); if(w.dataset.off) tl.set(w,{color:'#fff'},+w.dataset.off); });"

# Broken colour channels, for the glitch.
FILTERS = '<svg width="0" height="0" style="position:absolute"><defs>' + "".join(
    f'<filter id="g{n}" x="-10%" y="-10%" width="120%" height="120%"><feColorMatrix in="SourceGraphic" values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result="r"/><feOffset in="r" dx="{dx}" dy="{dy}" result="r2"/>'
    f'<feColorMatrix in="SourceGraphic" values="0 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 1 0" result="c"/><feOffset in="c" dx="{-dx}" dy="0" result="c2"/><feBlend in="r2" in2="c2" mode="screen"/></filter>'
    for n, dx, dy in (("a", 14, 0), ("b", -22, 3), ("c", 9, -4))) + "</defs></svg>"


def grain(path: Path) -> None:
    """The same noise in every film: no chance, so a scene drawn again is the same scene."""
    import random
    from PIL import Image
    r = random.Random(7)
    img = Image.new("L", (256, 256))
    img.putdata([min(max(int(r.gauss(128, 46)), 0), 255) for _ in range(256 * 256)])
    img.save(path)


def finish(style: dict, tall: bool) -> str:
    out = "".join(f'<div class="over-all {f}"></div>' for f in style["finish"] if f != "bars")
    return out + ('<div class="bar" style="top:0"></div><div class="bar" style="bottom:0"></div>' if "bars" in style["finish"] and not tall else "")


def confetti(i: int, dur: float, w: int, h: int, tint: str) -> str:
    import random
    r, out = random.Random(11 + i), []
    for _ in range(90):
        wide, t = r.randint(10, 24), r.uniform(0, max(dur - 0.8, 0.3))
        out.append(f'<div class="bit bit{i}" style="left:{r.uniform(0, 100):.1f}%;width:{wide}px;height:{int(wide * r.uniform(.4, 1.6))}px;background:{r.choice((tint, "#ff5d8f", "#3ddc97", "#4cc9f0", "#ffffff"))}" '
                   f'data-t="{t:.3f}" data-d="{r.uniform(1.6, 2.8):.2f}" data-x="{r.randint(-160, 160)}" data-y="{int(h * 1.2)}" data-r="{r.randint(-900, 900)}"></div>')
    return "".join(out)


def drawing(name: str, i: int, box: list, z: float, tint: str, page: tuple[int, int]) -> str:
    """A circle around a place on the page, or an arrow to it, as a hand would draw it."""
    x, y, w, h = box
    line = 10 / z
    if name == "circle":
        px, py = max(w * 0.07, 16 / z), max(h * 0.22, 16 / z)
        a, b, c, d = x - px, y - py, x + w + px, y + h + py
        mx, my, rx, ry = (a + c) / 2, (b + d) / 2, (c - a) / 2, (d - b) / 2
        paths = [f"M{mx - rx * .2:.1f} {b - ry * .06:.1f} C{c + rx * .06:.1f} {b - ry * .1:.1f} {c + rx * .1:.1f} {d:.1f} {mx:.1f} {d + ry * .04:.1f} C{a - rx * .1:.1f} {d:.1f} {a - rx * .06:.1f} {b:.1f} {mx + rx * .16:.1f} {b - ry * .14:.1f}"]
    else:
        left = x > page[0] * 0.3  # it comes from the side where there is room
        tip = (x - 12 / z if left else x + w + 12 / z, y + h / 2)
        go = -1 if left else 1
        from_ = (tip[0] + go * 190 / z, tip[1] + 130 / z)
        paths = [f"M{from_[0]:.1f} {from_[1]:.1f} Q{tip[0] + go * 160 / z:.1f} {tip[1]:.1f} {tip[0]:.1f} {tip[1]:.1f}",
                 f"M{tip[0] + go * 40 / z:.1f} {tip[1] - 26 / z:.1f} L{tip[0]:.1f} {tip[1]:.1f} L{tip[0] + go * 34 / z:.1f} {tip[1] + 34 / z:.1f}"]
    return (f'<svg class="draw" width="{page[0]}" height="{page[1]}" style="left:0;top:0">' +
            "".join(f'<path class="dr{i}" d="{p}" stroke="{tint}" stroke-width="{line:.2f}" opacity="0"/>' for p in paths) + "</svg>")
