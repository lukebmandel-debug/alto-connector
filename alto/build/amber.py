"""Amber: a fourth style of every format, after Classic, Retro and Holographic (Luke, 2026-12-03: "I want you to come up with one more style
like classic, retro, and holographic with these pictures as inspiration"; his pick, 2026-12-04, on the pairs sheets: "That's all good ...
then push it out". Brief: ORG/briefs/BRIEF-style-4-1203.md, mocks ORG/notes-art/style-4/mock-amber-pairs-1/2.png and mock-amber-pit.png).

The look: 70s space-age warmth. Kraft tan by day and espresso by night, burnt orange and glowing amber the only lights, cream hairlines,
no blues. Light is the material: a card is a backlit panel and the chosen card glows; nothing else does.

How it is built. Unlike Retro and Holographic (dark-only re-inkings of Retro's square sheets) Amber keeps Classic's own layout, round
shapes and BOTH themes: it re-colours Classic through Classic's own custom properties (the tokens below, light and dark) and adds a few
rules of its own (CHROME_CSS), so every format Classic draws (timeline, horizontal timeline, outline, the System, the city map, the Museum,
the Memory Atlas, the Exam panel, the homepage, a phone) is covered by the same rules Classic already proves, and no shape is new to the
engine. The card has three shapes (CARD_CSS), each paired with the backgrounds Luke approved (amber_backgrounds.py): A Lit panel,
B Poster, C Wireframe. The page holds only the switch (backgrounds.py head script, window._altoStyle, `amber`); the rules, the fonts'
hook and the eight backgrounds are a hosted script, /retro/alto-amber-<hash>.js (palace_assets.SHARED; the Retro folder, so no new
hosted path), fetched only by a page set to Amber.

THE CONTRAST FLOOR. Every pair of tokens text can meet (PAIRS) is held to WCAG AA by tests/test_amber.py, light and dark, and the browser
audit there measures every piece of text on a real page. Text never sits on a scene: cards, chips, bars and panels are solid plates.

Fonts. The brief names Jost (display) and Newsreader (text). Their Latin-subset woff2 files (OFL 1.1, licence texts beside them in
alto/assets/amber_fonts; from Google Fonts' own latin slices) ride as data: URIs inside THIS hosted script, never in a page (the CSP
already allows `font-src data:`; the script is fetched only by a page set to Amber). Variable uprights cover every weight the rules
reach (Jost 400-800, Newsreader 300-700) and Newsreader's italic is real; Jost's italic is left to the browser's slant (it is an oblique
face anyway). File names say the face: <family>-<weight or lo_hi>[-italic].woff2. The stacks keep the geometric and book faces every
Apple device has (Futura, Avenir Next; Iowan Old Style, Charter, Georgia) behind them, and font-display:swap.
"""
from __future__ import annotations

import base64 as _b64
import hashlib as _hashlib
import json as _json
import re as _re
from pathlib import Path as _Path

from . import amber_backgrounds as _ab, retro as _rt

FOLDER = "retro"     # (the hosted file sits beside Retro's: one folder, no new hosted path)

# ── the tokens: (dark, light). tx text, mu quieter text, ac the amber light (accents, the chosen card, text on a plate), bg the page,
# sf a card's or a control's plate, sf2 a panel, on the text that stands on a filled ac, ln the lines (connectors, spine), wire the
# hairline colour as r,g,b for alpha ──
TOKENS = {
    "dark": {"tx": "#f7e6cd", "mu": "#cdb496", "ac": "#f0a35e", "bg": "#1c1512", "sf": "#2a1f19", "sf2": "#221a15", "on": "#1c1512", "ln": "#c9a880",
             "rgb": "240,163,94", "bgrgb": "28,21,18", "sfrgb": "42,31,25", "wire": "247,206,150"},
    "light": {"tx": "#2a1b12", "mu": "#4f3727", "ac": "#6e270d", "bg": "#c9a77c", "sf": "#f4e2c4", "sf2": "#ecd5b0", "on": "#fff3e0", "ln": "#5c3a24",
              "rgb": "164,64,28", "bgrgb": "201,167,124", "sfrgb": "244,226,196", "wire": "60,34,18"},
}
# (foreground, background, minimum ratio): every pair the rules can put together. Text stands on plates (sf, sf2), and some (a horizontal
# timeline's lane labels, the homepage's group names) straight on the page's own ground (bg).
PAIRS = ([(f, b, 4.5) for f in ("tx", "mu", "ac") for b in ("sf", "sf2", "bg")] + [("on", "ac", 4.5), ("ln", "bg", 3.0)])

# the cards' own fixed colours (CARD_CSS), each pair held to the floor too: (foreground, plate, ratio)
CARD_PAIRS = [
    ("#2a140a", "#f0a35e", 4.5), ("#2a140a", "#ffd9a8", 4.5),     # A: the chosen card's glowing plate, its two ends
    ("#2a1b12", "#e8d2ab", 4.5), ("#4d3d30", "#e8d2ab", 4.5), ("#8a3314", "#e8d2ab", 4.5),   # B: the poster card, its text, desc, tag
    ("#fff2dc", "#b4471f", 4.5),                                   # B: the chosen poster card
    ("#2a1b12", "#fff0d6", 4.5), ("#2a1b12", "#f0dab6", 4.5), ("#4f3727", "#f0dab6", 4.5),   # A light: the card's two ends, its desc
    ("#f7e6cd", "#36271d", 4.5), ("#cdb496", "#271c16", 4.5),      # A dark
]

DISP = '"Jost","Futura","Avenir Next","Century Gothic",system-ui,sans-serif'
BODY = '"Newsreader","Iowan Old Style","Charter","Georgia",serif'
FONT_DIR = _Path(__file__).resolve().parent.parent / "assets" / "amber_fonts"   # jost-400_800.woff2, newsreader-300_700.woff2, newsreader-400-italic.woff2


def _faces() -> str:
    out = []
    if FONT_DIR.is_dir():
        for p in sorted(FONT_DIR.glob("*.woff2")):
            fam, w, *rest = p.stem.split("-") + ["400"]
            out.append("@font-face{font-family:%s;font-weight:%s;font-style:%s;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2');}"
                       % (_json.dumps(fam.capitalize()), w.replace("_", " "), "italic" if "italic" in rest else "normal",
                          _b64.b64encode(p.read_bytes()).decode("ascii")))
    return "\n".join(out)


def _vars(t: dict) -> str:
    v = ";".join(f"--am-{k}:{t[k]}" for k in t)
    return v + (";--bg:var(--am-bg);--surface:var(--am-sf);--border:rgba(var(--am-wire),.26);--text:var(--am-tx);--muted:var(--am-mu);--accent:var(--am-ac);"
                "--theme-color:var(--am-ac);--card-glass-bg:var(--am-sf);--card-desc-color:var(--am-mu);--card-glass-border:rgba(var(--am-wire),.26);"
                "--card-glass-rim:transparent;--card-glass-hi:transparent;--card-glass-sheen:transparent;--card-hover-border:var(--am-ac);"
                "--panel-glass-bg:rgba(var(--am-sfrgb),.98);--chip-glass-bg:var(--am-sf);--chip-plate:var(--am-sf);"
                "--nav-bg:rgba(var(--am-bgrgb),.97);--nav-bar-bg:rgba(var(--am-bgrgb),.97);--legend-bg:rgba(var(--am-bgrgb),.97);--header-glass-bg:transparent;"
                "--detail-glass-tint:rgba(var(--am-bgrgb),.94);--page-glass-tint:transparent;--glass-slab-bg:none;--glass-slab-border:transparent;"
                "--glass-slab-shadow:none;--glass-sheen:transparent;--line-flow:var(--am-ln);--btn-border:rgba(var(--am-wire),.3);"
                "--am-disp:" + DISP + ";--am-body:" + BODY)


# ── what every Amber page has: the ground, the type, the chrome (Classic's layout, Amber's plates) ──
CHROME_CSS = r"""
  /* the page's own ground with no Amber background chosen (a page that draws its own, a System, a map, keeps its own): espresso or kraft, a glow from above, the grain */
  X:not(.alto-palace):not(.alto-stars):not(.alto-bg-h) #page-bg:not(#_):not(#__){background:GRAIN,radial-gradient(120% 70% at 50% 0,rgba(var(--am-rgb),.22),transparent 70%),var(--am-bg) !important;}
  X:not(.alto-palace):not(.alto-stars) :is(body,#app,#canvas):not(#_):not(#__){background-color:transparent !important;}
  X:not(.alto-palace):not(.alto-stars){background-color:var(--am-bg);}
  /* an Amber scene (amber_backgrounds.py) is drawn as it was approved: no blur or colour lift on it */
  X.alto-bg-h #page-bg:not(#_)::before{-webkit-filter:none !important;filter:none !important;}
  /* no glass: the veil and the unit sheet stand aside (the scene or the ground shows; the plates carry the text) */
  X :is(#page-glass,#glass-slab):not(#_):not(#__){background:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;box-shadow:none !important;border-color:transparent !important;}
  X .phase-band:not(#_){background:transparent !important;box-shadow:none !important;border-color:rgba(var(--am-wire),.26) !important;}
  /* the type: a geometric grotesk for names and labels, a calm book face for text */
  X :is(body,#app):not(#_){font-family:var(--am-body);}
  X :is(.node-title,#title-text,.phase-label,.phase-label-float,.lu-chip,.ex-h,.phase-numeral,.node-tag,.nav-group-label,.bg-h,.tile-title):not(#_):not(#__){font-family:var(--am-disp) !important;}
  X :is(.node-desc,.node-order,.ex-body,.ex-claim,.tile-sub):not(#_){font-family:var(--am-body) !important;}
  X .node-title:not(#_){font-weight:500 !important;}
  X .node-desc:not(#_){letter-spacing:-.01em;}
  X .node-tag:not(#_):not(#__){letter-spacing:.2em !important;color:var(--am-ac) !important;opacity:1 !important;}
  X :is(.nav-chip-count,.node-order,.aep-pen,.node-unit,#alto-edit-pill,#alto-edit-pill .aep-half):not(#_):not(#__){opacity:1 !important;}   /* (no dimmed text: Holographic's rule too) */
  /* the controls: capsule pills on a solid plate */
  X :is(#nav .nav-btn,.ex-btn,.ex-tab,.ex-x):not(#_):not(#__){background:var(--am-sf) !important;color:var(--am-tx) !important;border:1px solid rgba(var(--am-wire),.3) !important;border-radius:999px !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #nav .nav-btn *:not(#_){color:inherit !important;}
  X #nav .nav-btn.active:not(#_):not(#__),X #nav .nav-btn[aria-pressed="true"]:not(#_):not(#__){background:var(--am-ac) !important;color:var(--am-on) !important;border-color:var(--am-ac) !important;}
  /* (the chip row's own plates are Classic's see-through glass under a long :not() chain: solid here, as Holographic's are) */
  X:not(.mobile) :is(#ct-chips,.cb-arrow,#nav .nav-btn):not(#_):not(#__):not(#___):not(#____):not(#_____):not(#______){background-color:var(--am-pill,var(--am-sf)) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X:not(.mobile) #nav .nav-group-label:not(#_):not(#__):not(#___):not(#____):not(#_____):not(#______){background-color:var(--am-ac) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #nav .nav-group-label:not(#_):not(#__){background:var(--am-ac) !important;color:var(--am-on) !important;border-color:transparent !important;border-radius:999px !important;letter-spacing:.2em;}
  X:not(.mobile) :is(#search-btn,#key-toggle,#info-btn,#mode-toggle,#account-btn,#overview-toggle,#notes-toggle,#filter-toggle,#bg-toggle,#claude-toggle,#alto-edit-pill,#lanes-nav,.cb-arrow,#tab-rail button):not(#_):not(#__){
    background:var(--am-sf) !important;color:var(--am-tx) !important;border-color:rgba(var(--am-wire),.3) !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X :is(.csym-btn,.esym-btn,.tsym-btn):not(#_):not(#__){background:transparent !important;color:var(--am-ac) !important;border:1px solid rgba(var(--am-wire),.3) !important;border-radius:999px !important;}
  /* a horizontal timeline card's "▾ n inside" tab (and its outline tag) hangs off the card over the scene: a see-through pill there was amber ink on
     whatever lay under it, near invisible (Luke 2026-12-05: "the list pop out things on each event are too hard to see"). It is a filled pill now, lit
     like the chip bar's chosen button (ac with on: 9.8:1 light, 8.7:1 dark); the Poster card is the same kraft by day and night, so its tab is the
     Poster's own orange with cream (4.9:1). The id chain out-ranks every `.node-card *` ink rule. */
  X #world .node .node-card .ln-chip:not(#_):not(#__):not(#___):not(#____){background:var(--am-ac) !important;color:var(--am-on) !important;-webkit-text-fill-color:var(--am-on) !important;border:1px solid var(--am-ac) !important;border-radius:999px !important;}
  X #world .node .node-card .ln-otag:not(#_):not(#__):not(#___):not(#____){background:var(--am-ac) !important;color:var(--am-on) !important;-webkit-text-fill-color:var(--am-on) !important;}
  X.am-c-b #world .node .node-card :is(.ln-chip,.ln-otag):not(#_):not(#__):not(#___):not(#____){background:#b4471f !important;border-color:#b4471f !important;color:#fff2dc !important;-webkit-text-fill-color:#fff2dc !important;}
  /* the name: a plate hung from the top edge, lit along its foot (a computer; a phone keeps its full bar) */
  X:not(.mobile) #title-bar #title-text:not(#_):not(#__){background:var(--am-sf) !important;color:var(--am-tx) !important;border-radius:0 0 22px 22px !important;letter-spacing:.08em;
    box-shadow:inset 0 -10px 18px -12px var(--am-ac) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X.mobile :is(#title-bar,#timeline-label-bar,#node-nav-bar):not(#_):not(#__){background:rgba(var(--am-bgrgb),.97) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;
    border-bottom:1px solid rgba(var(--am-wire),.26) !important;}
  X:not(.ct-on):not(.alto-home.alto-clear-top):not(.alto-rep.alto-clear-top):not(.mobile) :is(#title-bar,#nav,#node-nav-bar):not(#_):not(#__){background:rgba(var(--am-bgrgb),.97) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X :is(.phase-label,.phase-label-float,.lu-chip):not(#_):not(#__){background:var(--am-sf) !important;color:var(--am-tx) !important;border:1px solid rgba(var(--am-wire),.3) !important;border-radius:999px !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X :is(.phase-label *,.lu-chip *):not(#_){color:var(--am-ac) !important;}
  X :is(.phase-numeral,.phase-numeral *):not(#_):not(#__){color:var(--am-ac) !important;background:var(--am-sf) !important;}
  /* the unit divider: its name and numeral plates nest in the bar's rounded ends, every shape (Luke 2026-12-04, "not having rounded corners on unit
     label here with the unit divider having them"): inner radius = the bar's radius less the plates' inset, so the curves run parallel */
  X{--am-ubr:24px;--am-ubi:9px;}
  X #world .unit-bar:not(#_):not(#__){border-radius:var(--am-ubr) !important;}
  X #world :is(.phase-label-float,.phase-numeral):not(#_):not(#__):not(#___):not(#____){border-radius:calc(var(--am-ubr) - var(--am-ubi)) !important;}
  X .lanes-tag:not(#_){background:var(--am-sf) !important;color:var(--am-tx) !important;border-color:var(--am-ac) !important;}
  /* the lines: thin cream (or espresso) wire, and the horizontal timeline's spine in the amber light (its characters' lines keep their own hues) */
  X #river-svg path:not(#_){stroke:var(--am-ln) !important;stroke-width:1.5px !important;filter:none !important;}
  X #lanes-svg .ln-main:not(#_){stroke:var(--am-ac) !important;opacity:1 !important;}
  X #lanes-svg .ln-main-halo:not(#_){stroke:transparent !important;}
  X #lanes-svg circle.ln-dot:not(#_){fill:var(--am-sf) !important;stroke:var(--am-ac) !important;}
  X #lanes-svg circle.ln-dothit:not(#_){fill:transparent !important;stroke:transparent !important;}
  X .lnv-thumb:not(#_){background-color:var(--am-ac) !important;}
  /* the minimap's unit numerals: Classic draws them in the unit's own hue on the plate (too faint to read on Amber's); here they are text-coloured on a small plate underlined in that hue */
  X #ln-mm .mm-un:not(#_){color:var(--am-tx) !important;text-shadow:none !important;background:var(--am-sf);padding:1px 3px 2px;border-radius:999px;box-shadow:inset 0 -2px 0 var(--uc);}
  X .footer-sep:not(#_){background:rgba(var(--am-wire),.26) !important;}
  /* the Exam panel: a solid panel, its fields and lists on plates, the chosen row lit */
  X #alto-exam:not(#_):not(#__){background:var(--am-sf2) !important;color:var(--am-tx) !important;border-left:1px solid rgba(var(--am-wire),.26) !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #alto-exam :is(.ex-head,.ex-tabs,.ex-body):not(#_){background:transparent !important;}
  X #alto-exam :is(input,textarea,.ex-search):not(#_):not(#__){background:var(--am-sf) !important;color:var(--am-tx) !important;border:1px solid rgba(var(--am-wire),.35) !important;border-radius:18px !important;}
  X #alto-exam :is(input,textarea)::placeholder{color:var(--am-mu) !important;opacity:1;}
  X #alto-exam :is([aria-selected=true],.ex-opt.on,.ex-opt.sel):not(#_):not(#__){background:var(--am-ac) !important;color:var(--am-on) !important;}
  X #alto-exam [aria-selected=true] *:not(#_){color:var(--am-on) !important;}
  /* panels and sheets: solid plates, no frost */
  X :is(#bg-panel,#search-panel,#overview-panel,#filter-panel,#notes-panel,#info-panel):not(#_){-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #bg-panel .bg-segb.on:not(#_):not(#__){background:var(--am-ac) !important;color:var(--am-on) !important;border-color:var(--am-ac) !important;}
  /* the Background picker in Amber lists Amber's own eight (and the Import tile, Yours), as Holographic does; a photograph chosen earlier comes back with Classic */
  X:not(.alto-palace):not(.alto-stars) #bg-panel .bg-sec:not(#_):not(#__):not(.bg-auto):not(#bg-style):not(#bg-motion):not(#bg-yours):not(#bg-units):not(:has(.bg-tile[data-bg^="am-"])){display:none !important;}
  X:not(.alto-palace):not(.alto-stars) #bg-motion:not(#_){display:none !important;}
  /* the homepage: tiles are lit panels too */
  X .course-tile:not(.new-tile):not(#_){background:var(--am-sf) !important;border:1px solid rgba(var(--am-wire),.26) !important;box-shadow:inset 0 -14px 24px -18px rgba(var(--am-rgb),.55) !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X .course-tile .tile-title:not(#_){color:var(--am-tx) !important;}
  X .project-slab:not(#_){-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* the detail page: Classic's layout on a solid plate of the theme */
  X #detail-page:not(#_):not(#__){background:rgba(var(--am-bgrgb),.97) !important;}
  /* the prev/next bar meets the page with a drawn hairline in Amber's own wire, never a gap (Luke 2026-12-05) */
  X:not(.mobile):not(#_){--nav-seam:rgba(var(--am-wire),.3);}
  /* the title and glyph in their kind's hue at 4.5:1 on the plate (the hosted script works out --am-ink-l/-d; none written when the colour reads) */
  X:not(.dark) #detail-content .detail-header :is(.detail-name,.detail-symbol)[style*="--am-ink-l"]:not(#_):not(#__){color:var(--am-ink-l) !important;}
  X.dark #detail-content .detail-header :is(.detail-name,.detail-symbol)[style*="--am-ink-d"]:not(#_):not(#__){color:var(--am-ink-d) !important;}
  X #detail-page :is(h1,h2,h3,.detail-title):not(#_){font-family:var(--am-disp) !important;}
  /* printing stays the engine's black on white */
"""

# ── Alto's own marks in Amber (B-1204-AMBERLOGO; Luke 2026-12-04: "why was no amber design made for alto glyph and logo?"): the same clef and
# wordmark, re-inked as Retro and Holographic do it, but through the marks' own gradients (their <stop>s take Amber's colours, so every rule
# that already picks altoG or altoG2, the pale pair, picks Amber's) and in both themes. Dark: lit amber, cream at the top-left running to
# burnt orange, the clef's arrowhead the one burnt-orange accent, a soft amber glow (light is Amber's material). Light: espresso to burnt
# umber on the kraft, the arrowhead burnt orange, a cream edge under each stroke like a pressed mark. BRAND_PAIRS holds each ink against the
# ground it stands on (3:1, a graphic's floor). The hover outline (hover_lines.py) and the lanes' bare-mark halo keep their own rules. ──
BRAND = {
    "dark": {"clef": ("#fff0d6", "#ffd59c", "#f6b46e", "#f0a35e", "#e8803f"), "word": ("#fff0d6", "#ffd59c", "#f6b46e", "#e8803f"),
             "head": "#ea6a2a", "sheen": "#fff6e6"},
    "light": {"clef": ("#2a1b12", "#3d2316", "#5a2a12", "#6e270d", "#8a3314"), "word": ("#2a1b12", "#3d2316", "#6e270d", "#8a3314"),
              "head": "#9a3a17", "sheen": "#fff3e0"},
}
BRAND_PAIRS = [(c, TOKENS[t][g], 3.0) for t in ("dark", "light") for g in ("bg", "sf")
               for c in BRAND[t]["clef"] + BRAND[t]["word"] + (BRAND[t]["head"],)]


def _brand_css() -> str:
    out = []
    for theme, sel in (("light", "X"), ("dark", "X.dark")):
        b = BRAND[theme]
        for gid, key in (("altoG", "clef"), ("altoG2", "clef"), ("altoWordG", "word"), ("altoWordG2", "word")):
            out += [f"  {sel} #{gid} stop:nth-child({i + 1}){{stop-color:{c} !important;}}" for i, c in enumerate(b[key])]
        out.append(f"  {sel} svg.brand-mark :not(.alto-ring)>path.alto-head:not(#_){{fill:{b['head']} !important;stroke:{b['head']} !important;}}")
        out.append(f"  {sel} svg.brand-mark g[stroke=\"#fff\"]:not(#_){{stroke:{b['sheen']} !important;}}")
    out += [
        "  X svg.brand-mark g[stroke=\"#fff\"]:not(#_){opacity:.32;}",
        "  X.dark svg.brand-mark g[stroke=\"#fff\"]:not(#_){opacity:.42;}",
        "  X:not(.ln-under) svg:is(.brand-mark,.brand-word):not(#_):not(#__){filter:drop-shadow(0 1px 0 rgba(255,243,224,.55)) !important;opacity:1 !important;}",
        "  X.dark:not(.ln-under) svg:is(.brand-mark,.brand-word):not(#_):not(#__){filter:drop-shadow(0 0 1px rgba(28,21,18,.9)) drop-shadow(0 0 7px rgba(240,163,94,.36)) !important;}",
        # an Amber scene runs under the bar (alto-bg-h): a lit ceiling can sit right behind the marks, so each keeps a halo of the other theme's ground (Retro's black halo, in Amber's own espresso and cream)
        "  X.alto-bg-h:not(.ln-under) svg:is(.brand-mark,.brand-word):not(#_):not(#__){filter:drop-shadow(0 0 1px rgba(255,243,224,.85)) drop-shadow(0 0 3px rgba(255,243,224,.45)) !important;}",
        "  X.dark.alto-bg-h:not(.ln-under) svg:is(.brand-mark,.brand-word):not(#_):not(#__){filter:drop-shadow(0 0 1px #1c1512) drop-shadow(0 0 2.5px rgba(28,21,18,.95)) drop-shadow(0 0 7px rgba(28,21,18,.75)) !important;}",
    ]
    return "\n".join(out) + "\n"

# ── the card's three shapes (Luke's pairs: the background chosen decides; data-amc on <html>) ──
CARD_CSS = r"""
  /* A  Lit panel: a backlit panel, soft inner glow, a large radius; the chosen card glows amber all over */
  X #world .node-card:not(#_):not(#__){background:linear-gradient(180deg,#fff0d6,#f0dab6) #f0dab6 !important;border:1px solid rgba(var(--am-wire),.26) !important;border-radius:26px !important;
    box-shadow:inset 0 0 18px rgba(255,255,255,.7),inset 0 -14px 22px -16px rgba(164,64,28,.35) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X.dark #world .node-card:not(#_):not(#__){background:linear-gradient(180deg,#36271d,#271c16) #271c16 !important;box-shadow:inset 0 1px 0 rgba(255,214,160,.35),inset 0 -18px 28px -18px rgba(240,163,94,.35) !important;}
  X #world .node-card .node-title:not(#_):not(#__){color:var(--am-tx) !important;}
  X #world .node-card :is(.node-desc,.node-order):not(#_):not(#__){color:var(--am-mu) !important;}
  X #world .node.focused .node-card:not(#_):not(#__):not(#___){background:radial-gradient(120% 100% at 50% 100%,#ffd9a8,#f0a35e) #f0a35e !important;border-color:#ffd9a8 !important;
    box-shadow:0 0 0 5px rgba(240,163,94,.28),0 0 46px 8px rgba(240,163,94,.55) !important;}
  /* (the chosen card's text is dark on its glow in both themes: the light theme's title read faint here in the mocks) */
  X:not(.am-c-b):not(.am-c-c) #world .node.focused .node-card *:not(.chip-tip):not(#_):not(#__):not(#___){color:#2a140a !important;-webkit-text-fill-color:#2a140a !important;opacity:1 !important;}
  X:not(.am-c-b):not(.am-c-c) #world .node.focused .node-card :is(.csym-btn,.tsym-btn,.esym-btn,.ln-chip):not(#_):not(#__):not(#___){color:#2a140a !important;border-color:rgba(42,20,10,.4) !important;}
  X.am-c-a #lanes-svg .ln-main:not(#_):not(#__),X.am-c-a #lanes-svg circle.ln-dot:not(#_):not(#__){-webkit-filter:drop-shadow(0 0 4px rgba(240,163,94,.7));filter:drop-shadow(0 0 4px rgba(240,163,94,.7));}
  X.am-c-a #lanes-svg circle.ln-dot:not(#_):not(#__){fill:#ffd9a8 !important;stroke:#f0a35e !important;}
  X.am-c-a #alto-exam :is(.ex-btn,.ex-tab):not(#_):not(#__):not(#___){box-shadow:inset 0 -8px 12px -8px rgba(240,163,94,.6) !important;}

  /* B  Poster: a cream print with a heavy ink rule along its top and a hard offset shadow; the chosen card is the burnt-orange print */
  X.am-c-b #world .node-card:not(#_):not(#__):not(#___){background:#e8d2ab !important;border:0 !important;border-top:7px solid #2a1b12 !important;border-radius:0 0 22px 22px !important;
    box-shadow:5px 5px 0 rgba(8,4,2,.35) !important;}
  X.am-c-b #world .node-card *:not(#_):not(#__):not(#___){color:#2a1b12 !important;}
  X.am-c-b #world .node-card .node-title:not(#_):not(#__):not(#___){color:#2a1b12 !important;}
  X.am-c-b #world .node-card :is(.node-desc,.node-order):not(#_):not(#__):not(#___){color:#4d3d30 !important;}
  X.am-c-b #world .node-card .node-tag:not(#_):not(#__):not(#___){color:#8a3314 !important;}
  X.am-c-b #world .node-card :is(.csym-btn,.tsym-btn,.esym-btn):not(#_):not(#__):not(#___){color:#8a3314 !important;border-color:rgba(42,27,18,.4) !important;}
  /* a branch's small cards are 60px boxes (lanes.py KIDH): the Poster's 7px top bar left a two-line title no room for its second line (Luke 2026-12-06) */
  X.am-c-b:not(.mobile) #world .node.ln-kid:not(.focused):not(.ln-going) .node-card:not(.focused):not(#_):not(#__):not(#___){border-top-width:4px !important;}
  X.am-c-b #world .node.focused .node-card:not(#_):not(#__):not(#___){background:#b4471f !important;border-top-color:#2a1b12 !important;box-shadow:0 0 0 3px #f6e7cc,5px 5px 0 rgba(8,4,2,.35) !important;}
  X.am-c-b #world .node.focused .node-card *:not(#_):not(#__):not(#___){color:#fff2dc !important;-webkit-text-fill-color:#fff2dc !important;border-color:rgba(255,242,220,.55) !important;}
  X.am-c-b #river-svg path:not(#_):not(#__){stroke-width:2.6px !important;}
  X.am-c-b:not(.mobile) :is(#nav .nav-btn,#search-btn,#key-toggle,#info-btn,#mode-toggle,#account-btn,#alto-edit-pill,#tab-rail button,.ex-btn,.ex-tab):not(#_):not(#__):not(#___){background:#e8d2ab !important;color:#2a1b12 !important;border-color:#2a1b12 !important;box-shadow:3px 3px 0 rgba(8,4,2,.35) !important;}
  X.am-c-b:not(.mobile) :is(#nav .nav-btn *,#search-btn *,#key-toggle *,#mode-toggle *,#account-btn *,#alto-edit-pill *,#tab-rail button *,#info-btn #info-icon,#info-btn #info-icon *):not(#_):not(#__){color:#2a1b12 !important;opacity:1 !important;}
  /* the search box's results hang under the cream Poster search pill and took its dark ink, but kept the dark panel behind them: ink on near-black,
     unreadable (Luke 2026-12-06). They are the pill's cream plate now, with the Poster's orange for the hit marks. */
  X.am-c-b:not(.mobile) #search-btn #search-results:not(#_):not(#__):not(#___){background:#e8d2ab !important;border-color:#2a1b12 !important;}
  X.am-c-b:not(.mobile) #search-btn #search-results *:not(#_):not(#__):not(#___){color:#2a1b12 !important;-webkit-text-fill-color:#2a1b12 !important;}
  X.am-c-b:not(.mobile) #search-btn #search-results mark:not(#_):not(#__):not(#___){background:#b4471f !important;color:#fff2dc !important;-webkit-text-fill-color:#fff2dc !important;}
  /* (the guide inside #info-btn takes the ink but NOT opacity:1: its own opacity:0 is what hides it while the button is a shut 35px circle; forcing 1 showed the "M" of "Making it" at the circle's foot) */
  X.am-c-b:not(.mobile) :is(#info-btn #info-content,#info-btn #info-content *):not(#_):not(#__){color:#2a1b12 !important;}
  X.am-c-b:not(.mobile){--am-pill:#e8d2ab;}
  X.am-c-b .phase-label:not(#_):not(#__):not(#___){background:#b4471f !important;border:0 !important;border-radius:0 999px 999px 0 !important;}
  X.am-c-b :is(.phase-label,.phase-label *):not(#_):not(#__):not(#___){color:#fff2dc !important;}
  X.am-c-b #lanes-svg .ln-main:not(#_):not(#__){stroke:#e8d2ab !important;stroke-width:7px !important;}
  X.am-c-b:not(.dark) #lanes-svg .ln-main:not(#_):not(#__){stroke:#2a1b12 !important;}
  X.am-c-b #lanes-svg circle.ln-dot:not(#_):not(#__){fill:#b4471f !important;stroke:#e8d2ab !important;stroke-width:3px !important;}
  X.am-c-b #alto-exam :is(input,.ex-search):not(#_):not(#__):not(#___){background:#e8d2ab !important;color:#2a1b12 !important;border:0 !important;border-top:5px solid #2a1b12 !important;border-radius:0 0 16px 16px !important;}
  X.am-c-b #alto-exam input::placeholder{color:#5c4330 !important;}
  X.am-c-b #alto-exam [aria-selected=true]:not(#_):not(#__):not(#___){background:#b4471f !important;}
  X.am-c-b #alto-exam [aria-selected=true] *:not(#_):not(#__){color:#fff2dc !important;}

  /* C  Wireframe: a thin hairline plate with an outer ring of air, corners cut one large and one small; the chosen card is ringed in orange */
  X.am-c-c #world .node-card:not(#_):not(#__):not(#___){background:var(--am-sf) !important;border:1px solid rgba(var(--am-wire),.6) !important;border-radius:24px 10px !important;
    box-shadow:0 0 0 4px var(--am-bg),0 0 0 5px rgba(var(--am-wire),.22) !important;}
  X.am-c-c.dark #world .node-card:not(#_):not(#__):not(#___){border-color:rgba(241,228,205,.55) !important;box-shadow:0 0 0 4px var(--am-bg),0 0 0 5px rgba(241,228,205,.2) !important;}
  X.am-c-c #world .node.focused .node-card:not(#_):not(#__):not(#___){background:var(--am-sf) !important;border:2px solid var(--am-c-ring) !important;box-shadow:0 0 0 4px var(--am-bg),0 0 0 6px var(--am-c-ring),0 0 40px 10px rgba(238,127,61,.5) !important;}
  X.am-c-c #world .node.focused .node-card :is(.node-title,.node-order):not(#_):not(#__):not(#___){color:var(--am-tx) !important;-webkit-text-fill-color:var(--am-tx) !important;}
  X.am-c-c #world .node.focused .node-card .node-desc:not(#_):not(#__):not(#___){color:var(--am-mu) !important;-webkit-text-fill-color:var(--am-mu) !important;}
  X.am-c-c #world .node.focused .node-card :is(.node-tag,.csym-btn,.tsym-btn,.esym-btn):not(#_):not(#__):not(#___){color:var(--am-ac) !important;-webkit-text-fill-color:var(--am-ac) !important;border-color:rgba(var(--am-wire),.3) !important;}
  X.am-c-c{--am-c-ring:#a8411a;}
  X.am-c-c.dark{--am-c-ring:#ee7f3d;}
  X.am-c-c:not(.mobile) :is(#nav .nav-btn,#title-bar #title-text,.phase-label):not(#_):not(#__):not(#___){background:var(--am-bg) !important;border:1px solid rgba(var(--am-wire),.55) !important;box-shadow:none !important;}
  X.am-c-c:not(.mobile){--am-pill:var(--am-bg);}
  X.am-c-c .phase-label:not(#_):not(#__):not(#___){border-color:var(--am-c-ring) !important;}
  X.am-c-c #river-svg path:not(#_):not(#__){stroke-width:1px !important;}
  X.am-c-c #lanes-svg .ln-main:not(#_):not(#__){stroke:var(--am-tx) !important;stroke-width:1.2px !important;}
  X.am-c-c #lanes-svg circle.ln-dot:not(#_):not(#__){fill:var(--am-bg) !important;stroke:var(--am-tx) !important;stroke-width:1.2px !important;}
  X.am-c-c #alto-exam :is(input,.ex-search):not(#_):not(#__):not(#___){background:transparent !important;border:1px solid rgba(var(--am-wire),.55) !important;border-radius:26px 8px !important;}
  X.am-c-c #alto-exam :is(.ex-btn,.ex-tab):not(#_):not(#__):not(#___){background:transparent !important;border:1px solid rgba(var(--am-wire),.55) !important;}
  /* a chip's hover name sits inside its card, so the cards' own text rules (dark ink on the chosen card, Poster's ink everywhere, cream on the chosen Poster) reached it: it was dark on espresso
     or cream on kraft and unreadable. It is its own cream plate with its own ink in every shape and theme; the id chain out-ranks every `.node-card *` rule above. */
  /* a System's suns, planets and moons stay round in every shape (Luke 2026-12-16, Torts in Amber: "why are nodes square in system?"): the shapes above
     out-rank solar_draw.py's disc rule, so the disc is said again here, above them all (as holo.py does); Poster's heavy top rule becomes an even ink ring on a disc */
  X.alto-solar:not(.mobile) #world .node[data-solar] .node-card:not(#_):not(#__):not(#___):not(#____),X.alto-solar:not(.mobile) #world .node[data-solar] .node-card:not(#_):not(#__):not(#___):not(#____)::before{border-radius:50% !important;}
  X.am-c-b.alto-solar:not(.mobile) #world .node[data-solar] .node-card:not(#_):not(#__):not(#___):not(#____){border:2px solid #2a1b12 !important;}
  X.am-c-b.dark.alto-solar:not(.mobile) #world .node[data-solar] .node-card:not(#_):not(#__):not(#___):not(#____){border-color:#e8d2ab !important;}
  X #world .node .node-card .chip-tip:not(#_):not(#__):not(#___):not(#____):not(#_____){background:var(--am-sf) !important;color:var(--am-tx) !important;-webkit-text-fill-color:var(--am-tx) !important;border:1px solid rgba(var(--am-wire),.5) !important;}
"""


def _cards_for_enlarged(css: str) -> str:
    """The board's card rules said again for the card a Memory Atlas or a Blueprint enlarges off the board (it borrows the board's card)."""
    body = _re.sub(r"/\*.*?\*/", "", css, flags=_re.S)
    rows = [r.strip() for r in _re.findall(r"[^{}]+\{[^{}]*\}", body) if "#world .node" in r.split("{")[0]]
    return "\n".join("  " + r for r in rows).replace("#world .node", ":is(#wpal-root .wp-enl,#bldg-root .bl-enl) .node")


def _phone_css() -> str:
    """Lit panels and Disc city have their own phone scene: on a narrow screen it is laid over the desktop one."""
    out = []
    for bid, (light, dark) in _ab.phone_scenes().items():
        for theme, b in (("", light), (".dark", dark)):
            out.append('  html.alto-amber%s.alto-bg-h[data-ambg="%s"] #page-bg:not(#_):not(#__)::before{background:%s !important;}' % (theme, bid, b))
    return "@media (max-width:700px){\n" + "\n".join(out) + "\n}"


def css() -> str:
    """Every format's Amber rules, as the hosted script adds them."""
    sel = "html.alto-amber"
    body = (CHROME_CSS + _brand_css() + CARD_CSS).replace("GRAIN", _ab.GRAIN)
    body = body + "\n" + _cards_for_enlarged(CARD_CSS)
    toks = (f"  {sel}:not(#_){{color-scheme:light;{_vars(TOKENS['light'])}}}\n"
            f"  {sel}.dark:not(#_){{color-scheme:dark;{_vars(TOKENS['dark'])}}}\n")
    return _faces() + "\n@media screen{\n" + _rt._slim(toks + _rt.scoped(body, sel)) + "\n}\n" + _phone_css()


JS = r"""(function(){
if(window._altoAmber) return;
var r=document.documentElement, CSS=__CSS__, BGS=__BGS__, DEF='am-panels', st=null, busy=0;
function setA(n,v){ if(v==null){ if(r.hasAttribute(n)) r.removeAttribute(n); } else if(r.getAttribute(n)!==v) r.setAttribute(n,v); }   // (no-op writes skipped: observers watch <html>)
function setC(c,on){ if(r.classList.contains(c)!==!!on) r.classList.toggle(c,!!on); }
// the card's shape follows the background drawn (Luke's pairs): A Lit panel, B Poster, C Wireframe
function shape(){
  if(!r.classList.contains('alto-amber')){ ['a','b','c'].forEach(function(k){ setC('am-c-'+k,0); }); setA('data-ambg',null); return; }
  var id=window._altoBgId||'', c=(BGS[id]||{}).c||'a';
  ['a','b','c'].forEach(function(k){ setC('am-c-'+k,k===c); }); setA('data-ambg', BGS[id] ? id : null);
}
// a page in Amber draws one of Amber's own scenes: with none of them chosen (a photograph, a colour, the wallpaper) the first, Lit panels, is
// drawn without being saved, and the choice comes back with Classic. A page that makes its own background (a map, a System) keeps its own; an imported picture of the reader's own is kept.
function ground(){
  var B=window._altoBg; if(busy || !B || !B.C || !r.classList.contains('alto-amber') || B.auto) return;
  var cur=B.read(), c=B.C[cur];
  if(cur in BGS || (c && c.u)){ if(window._altoBgId!==cur){ busy=1; try{ B.apply(); }finally{ busy=0; } } return; }
  if(window._altoBgId!==DEF){ busy=1; try{ B.apply(DEF); }finally{ busy=0; } }
}
function painted(){ ground(); shape(); }
function sec(){ var U=(window._altoBg||{}).ui; if(!U||!U.body) return null; return [].filter.call(U.body.querySelectorAll('.bg-sec'), function(s){ var h=s.querySelector('.bg-h'); return h && h.textContent==='Amber'; })[0]||null; }
function bgs(on){
  var B=window._altoBg; if(!B||!B.C) return;
  Object.keys(BGS).forEach(function(id){ if(on) B.C[id]=BGS[id]; else delete B.C[id]; });
  var U=B.ui, s=sec();
  if(!on){ if(s) s.parentNode.removeChild(s); return; }
  if(!U||!U.body||s) return;
  s=U.mk('div','bg-sec'); s.appendChild(U.mk('div','bg-h','Amber')); var g=U.mk('div','bg-grid');
  Object.keys(BGS).forEach(function(id){ g.appendChild(U.tile(id, BGS[id])); }); s.appendChild(g);
  var at=document.getElementById('bg-yours'); if(!at){ var all=U.body.querySelectorAll('.bg-sec'); at=all[all.length>1 ? 2 : 0]||null; }
  U.body.insertBefore(s, at); if(U.mark) U.mark();
}
function redraw(){ try{ if(typeof window.drawLines==='function') window.drawLines(); if(typeof window.redrawConnections==='function') window.redrawConnections(); window.dispatchEvent(new Event('resize')); }catch(e){} }
// a detail page's title and its glyph wear the card's kind colour; on Amber's tan or dark plate a pale or deep kind colour fades into it
// (Luke 2026-12-05: "page label is too washed out in light mode"). Each keeps its hue, its lightness moved until it reads at 4.5:1 on
// the plate of each mode, deepened for light, lifted for dark, written as --am-ink-l/-d that only Amber's rules read (Classic untouched).
var PLATE=__PLATE__;
function rgbOf(c){ var m=/rgba?\(([^)]+)\)/.exec(c||''); if(!m) return null; var v=m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat); return v.length>=3 && !(v[3]===0) ? v.slice(0,3) : null; }
function lumOf(c){ return c.reduce(function(s,x,i){ x/=255; x=x<=0.03928 ? x/12.92 : Math.pow((x+0.055)/1.055,2.4); return s+x*[0.2126,0.7152,0.0722][i]; },0); }
function ratio(a,b){ var x=lumOf(a), y=lumOf(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); }
function hsl(c){ var r=c[0]/255,g=c[1]/255,b=c[2]/255,M=Math.max(r,g,b),m=Math.min(r,g,b),l=(M+m)/2,d=M-m,h=0,s=0;
  if(d){ s=d/(1-Math.abs(2*l-1)); h=M===r ? ((g-b)/d)%6 : M===g ? (b-r)/d+2 : (r-g)/d+4; h*=60; if(h<0) h+=360; } return [h,s,l]; }
function rgbFrom(h,s,l){ var C=(1-Math.abs(2*l-1))*s, X=C*(1-Math.abs((h/60)%2-1)), m=l-C/2, k=Math.floor(h/60)%6, t=[[C,X,0],[X,C,0],[0,C,X],[0,X,C],[X,0,C],[C,0,X]][k];
  return t.map(function(v){ return Math.round((v+m)*255); }); }
function reach(c,bg,dir){ if(ratio(c,bg)>=4.5) return null; var q=hsl(c), l=q[2], o=c;
  for(var i=0;i<100 && ratio(o,bg)<4.5;i++){ l=Math.max(0,Math.min(1,l+dir*0.01)); o=rgbFrom(q[0],q[1],l); } return 'rgb('+o.join(',')+')'; }
function setP(e,n,v){ if(v==null){ if(e.style.getPropertyValue(n)) e.style.removeProperty(n); } else if(e.style.getPropertyValue(n)!==v) e.style.setProperty(n,v); }
function ink(){
  if(!r.classList.contains('alto-amber')) return;
  var dc=document.getElementById('detail-content'); if(!dc) return;
  [].forEach.call(dc.querySelectorAll('.detail-header :is(.detail-name,.detail-symbol)'), function(e){
    var src=e.style.color; if(!src) return; if(e._amSrc===src) return; e._amSrc=src;
    var c=rgbOf(getComputedStyle(e).color); if(!c) return;
    setP(e,'--am-ink-l',reach(c,PLATE.light,-1)); setP(e,'--am-ink-d',reach(c,PLATE.dark,1));
  });
}
var wired=0, mo=null;
function on(){
  if(!st){ st=document.createElement('style'); st.id='alto-amber-css'; st.textContent=CSS; }
  if(!st.parentNode) (document.head||r).appendChild(st);
  setC('alto-amber',1); bgs(true);
  if(!wired){ wired=1; window.addEventListener('alto-bg-painted', painted); window.addEventListener('alto-bg', function(){ setTimeout(painted,0); }); }
  var B=window._altoBg; if(B && B.apply && !B.auto){ busy=1; try{ B.apply(); }finally{ busy=0; } }
  painted(); redraw();
  if(!mo && window.MutationObserver){ var dc=document.getElementById('detail-content'); if(dc){ mo=new MutationObserver(ink); mo.observe(dc,{childList:true,subtree:true}); } }
  ink();
}
function off(){
  if(!r.classList.contains('alto-amber')) return;
  setC('alto-amber',0); bgs(false); shape();
  var B=window._altoBg; if(B && B.apply){ busy=1; try{ B.apply(); }finally{ busy=0; } }
  if(st && st.parentNode) st.parentNode.removeChild(st);
  redraw();
}
window._altoAmber={on:on, off:off};
})();"""

ASSET = _rt._slim(JS.replace("__PLATE__", _json.dumps({m: [int(x) for x in TOKENS[m]["bgrgb"].split(",")] for m in ("light", "dark")})).replace("__CSS__", _json.dumps(css())).replace("__BGS__", _json.dumps(_ab.client_entries(), separators=(",", ":"))))
V = _hashlib.sha256(ASSET.encode("utf-8")).hexdigest()[:10]
PATH = f"/{FOLDER}/alto-amber-{V}.js"
GUARD = "_altoAmber"


def amber_asset() -> tuple[str, str]:
    """(file name under /retro/, the script) for the site (palace_assets.SHARED)."""
    return PATH.rsplit("/", 1)[1], ASSET


def _lum(h: str) -> float:
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a: str, b: str) -> float:
    """WCAG 2.x contrast ratio of two #rrggbb colours."""
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + .05) / (lb + .05)
