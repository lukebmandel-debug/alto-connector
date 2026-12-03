"""Holographic: a third style of every format, after Classic and Retro (Luke, 2026-10-28, picking direction B of the Item 1 sheet:
"On holographic style, i like B, but make sure that text is not blending into the background too much.").

The look is the sheet's "Projector": one cyan light, square wireframe cards, a faint grid and scan lines, as if projected into the air.
It is square like Retro (the square-vs-round rule). It is dark only, like Retro (Luke, 2026-11-01: "Eliminate light mode on
holographic, just like retro"; on a phone too since 2026-11-13: "light mode is still available incorrectly on mobile holo"): the light/dark
button is hidden and html.dark held on while the style is, and the reader's own theme comes back with the style off (the saved choice is never
written, so Classic keeps it).

THE CONTRAST FLOOR. Every colour a rule uses for text or for the plate under it is one of the tokens below (TOKENS), and every pair
that can meet (PAIRS) is held to WCAG AA by tests/test_holo.py (4.5:1 for text, 3:1 for a line or an outline), light and dark. The
bars and the chip rows are solid (not see-through), so a card passing under them never shows through a label.

How it is built. The rules are Retro's own (retro.CHROME_CSS / BOARD_CSS / FORMAT_CSS / HOME_CSS: the same selectors for the bars, chips,
panels, detail pages, cards, lines, both palaces' maps, the Atlas and the homepage), re-inked: `ink()` swaps Retro's gold, black, cream and navy for the tokens,
drops the frame, the cartouche, the forced dark theme and the poster lettering, and HOLO_CSS adds what only Projector has (the grid, the
scan lines, the glow, the solid bars, the phone's square controls). A format department refines its own part by adding rules to
FORMAT_CSS below. Carried like Retro: a page holds only the switch (backgrounds.py head script, window._altoStyle, `holo`) and a hosted
script (/holo/alto-holo-<hash>.js, palace_assets.ASSETS) that adds the rules, fetched only by a page set to Holographic.
"""
from __future__ import annotations

import hashlib as _hashlib
import json as _json
import re as _re

from . import holo_anim as _ha, holo_backgrounds as _hb, holo_trace as _ht, retro as _rt

FOLDER = "holo"

# ── the tokens: (dark, light). tx text, mu quieter text, ac the cyan light (lines, accents, text on a plate), ac2 its brighter pair, bg the page, sf a
# card's plate, sf2 a deeper plate (water, a chosen card), on the text that stands on a filled cyan, rgb / bgrgb / sfrgb the same for alpha, glow the
# light's halo (Art's spec, ORG/notes-art-projector-spec.md: ac is the line, ac2 the ink of controls) ──
TOKENS = {
    "dark": {"tx": "#c9fffa", "mu": "#8fc9c6", "ac": "#4ff0e0", "ac2": "#8ffcf2", "bg": "#010a0e", "sf": "#021b21", "sf2": "#06323a", "on": "#00262b",
             "rgb": "79,240,224", "bgrgb": "1,10,14", "sfrgb": "2,27,33", "glow": "0 0 10px rgba(79,240,224,.45)"},
    "light": {"tx": "#06485c", "mu": "#335f6c", "ac": "#0a6f8c", "ac2": "#06607c", "bg": "#e9f7fa", "sf": "#fcfeff", "sf2": "#dcf1f6", "on": "#ffffff",
              "rgb": "10,111,140", "bgrgb": "233,247,250", "sfrgb": "252,254,255", "glow": "0 0 3px rgba(10,111,140,.1)"},
}
# the twelve unit hues of the Atlas (retro's .wu0-.wu11), chosen per theme so each reads on every plate
UNITS = {
    "dark": ["#22e0f0", "#9fe0a0", "#7fb4ff", "#e3f3ff", "#ffb482", "#d2a2ff", "#ffe27a", "#c6e68a", "#a7c8ff", "#f0c898", "#f0a8ff", "#ffffff"],
    "light": ["#00606f", "#2f5f12", "#1f4f9a", "#274453", "#8a3a00", "#6a2490", "#6a4d00", "#3f5f1a", "#24489a", "#6a4218", "#7a2a80", "#2a2a2a"],
}
# (foreground, background, minimum ratio): every pair the rules can put together
PAIRS = ([(f, b, 4.5) for f in ("tx", "mu", "ac", "ac2") for b in ("bg", "sf", "sf2")] + [("on", "ac", 4.5), ("on", "ac2", 4.5)])   # (Art: text 4.5; lines 3)
UNIT_PAIRS = [(i, b, 4.5) for i in range(12) for b in ("bg", "sf", "sf2")]


def _vars(t: dict, units: list) -> str:
    v = ";".join(f"--ho-{k}:{t[k]}" for k in t) + ";" + ";".join(f"--ho-u{i}:{c}" for i, c in enumerate(units))
    return v + (";--bg:var(--ho-bg);--surface:var(--ho-sf);--border:rgba(var(--ho-rgb),.42);--text:var(--ho-tx);--muted:var(--ho-mu);--accent:var(--ho-ac);"
                "--card-glass-bg:var(--ho-sf);--card-desc-color:var(--ho-mu);--panel-glass-bg:rgba(var(--ho-sfrgb),.98);--chip-glass-bg:var(--ho-bg);--chip-plate:var(--ho-bg);"
                "--nav-bg:rgba(var(--ho-bgrgb),.97);--nav-bar-bg:rgba(var(--ho-bgrgb),.97);--legend-bg:rgba(var(--ho-bgrgb),.97);--header-glass-bg:transparent;"
                "--page-glass-tint:transparent;--glass-slab-bg:none;--glass-slab-border:transparent;--glass-slab-shadow:none;--glass-sheen:transparent;--rt-f:inherit")


# ── what only Projector has ──
HOLO_CSS = r"""
  /* (the filter chips and their group names stand solid over the board: Holographic's own ground under the S1 sheen and blur; the page carries only Classic's rule, engine_patches.py, 66d51e81) */
  X:not(.mobile) :is(#ct-chips, .cb-arrow, #nav .nav-btn, #nav .nav-group-label):not(#_):not(#__):not(#___):not(#____):not(#_____):not(#______){ background-color:rgba(var(--ho-bgrgb),1) !important; }
  /* the plate of the page: the faint grid and the scan lines, under everything (the palaces and the Star chart draw their own ground) */
  X:not(.alto-palace):not(.alto-stars):not(.alto-bg-h) :is(body,#canvas):not(#_){background-color:var(--ho-bg) !important;
    background-image:repeating-linear-gradient(0deg,rgba(var(--ho-rgb),.045) 0 1px,transparent 1px 3px),linear-gradient(rgba(var(--ho-rgb),.07) 1px,transparent 1px),linear-gradient(90deg,rgba(var(--ho-rgb),.07) 1px,transparent 1px) !important;
    background-size:auto,48px 48px,48px 48px !important;}
  /* the same ground on the page-bg layer, which is fixed and the screen's whole size, for every page that scrolls its document (the homepage, Reports,
     a detail page). Painted on the body it stopped at the body's own height and the rest of a long page scrolled over a flat colour (a non-Holographic
     background chosen or saved: Retro's sheet hides every photograph, and the grid was all that was left, cut off partway down: Luke, 2026-11-05).
     The body lets it through (a phone's page too: Luke's standing phone rule, 2026-11-05). */
  X:not(.alto-palace):not(.alto-stars):not(.alto-bg-h) #page-bg:not(#_):not(#__){background-color:var(--ho-bg) !important;
    background-image:repeating-linear-gradient(0deg,rgba(var(--ho-rgb),.045) 0 1px,transparent 1px 3px),linear-gradient(rgba(var(--ho-rgb),.07) 1px,transparent 1px),linear-gradient(90deg,rgba(var(--ho-rgb),.07) 1px,transparent 1px) !important;
    background-size:auto,48px 48px,48px 48px !important;}
  X:not(.alto-palace):not(.alto-stars):not(.alto-bg-h) body:not(#_):not(#__){background:transparent !important;}
  /* the Background picker in Holographic lists the style's own backgrounds and nothing else (Luke, 2026-11-10: "Only the holo backgrounds should be available"; the Import tile stays); a photograph or colour chosen
     earlier stays stored and comes back with Classic. A phone's picker too; the palaces and the Star chart keep theirs. */
  X:not(.alto-palace):not(.alto-stars) #bg-panel .bg-sec:not(#_):not(#__):not(.bg-auto):not(#bg-style):not(#bg-motion):not(#bg-yours):not(#bg-units):not(:has(.bg-tile[data-bg^="h-"])){display:none !important;}
  X:not(.alto-palace):not(.alto-stars):not(.alto-bg-h) #bg-panel .bg-foot:not(#_):not(#__){display:none !important;}   /* (the credit of a photograph that is not showing) */
  /* one of the style's own backgrounds chosen (holo_backgrounds.py): the background layer paints it again (Retro's rules, re-inked, hide it)
     and the plates under the board let it through */
  /* the homepage's solid top strip (Retro's rule: tiles tuck under it, retro.HOME_CSS X.alto-home::before) would paint a flat slab over a Holographic background's own top: the background reaches the top and the bars stay clear (Luke, real Safari 1.9.237). The labels keep their own plates, so nothing reads through them. */
  X.alto-home:not(#_):not(#__)::before{display:none !important;}
  X.alto-bg-h #page-bg:not(#_):not(#__){background:var(--alto-top) !important;}
  X.alto-bg-h #page-bg:not(#_)::before{display:block !important;}
  X.alto-bg-h :is(body,#app,#canvas):not(#_):not(#__){background:transparent !important;}
  /* the bars: where a page keeps them (a detail page, a phone) they are solid, so a card or a line passing under a label never shows
     through it; a desktop timeline or the homepage has no top bars (clear_top.py, Luke 2026-10-21/22), so there each label carries its
     own solid square plate instead (the floor on text over anything) */
  X:not(.ct-on):not(.alto-home.alto-clear-top):not(.alto-rep.alto-clear-top) :is(#title-bar,#nav,#node-nav-bar):not(#_):not(#__){--header-tint:transparent !important;background:rgba(var(--ho-bgrgb),.97) !important;}
  X:not(.ct-on):not(.alto-home.alto-clear-top):not(.alto-rep.alto-clear-top) #title-bar:not(#_):not(#__){border-bottom:1px solid rgba(var(--ho-rgb),.5) !important;box-shadow:var(--ho-glow) !important;}
  /* a phone's one-card view, upright: the previous / next names strip under the header kept Classic's unit tint (grey-beige on the light theme, brown on the dark; sim1112a). It is the
     header's own solid bar, as the same strip on a detail page (#node-nav-bar) is. On its side the strip has no ground of its own (phone_minimal.py), and keeps none */
  X.pmin.mobile:not(.sh-landscape) #timeline-label-bar:not(#_):not(#__){--header-tint:transparent !important;background:rgba(var(--ho-bgrgb),.97) !important;border-bottom:1px solid rgba(var(--ho-rgb),.35) !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;box-shadow:none !important;}
  X:is(.ct-on,.alto-home.alto-clear-top) :is(#title-text,.nav-group-label):not(#_):not(#__){background:var(--ho-bg) !important;box-shadow:0 0 0 6px var(--ho-bg) !important;border-radius:0 !important;}
  /* a group label's plate stays inside the gap between chips (the row's column gap is 5px): a 6px plate cut a corner off the chip on each side of ELEMENT (Luke, 2026-11-01) */
  X:is(.ct-on,.alto-home.alto-clear-top) #nav .nav-group-label:not(#_):not(#__){box-shadow:0 0 0 4px var(--ho-bg) !important;}
  /* Back stays on the clef's line: Retro lowers the clef, name and wordmark 8px and Back with them (retro.py), but this style leaves those three where Classic has them, so the carried 7.6px left Back lower than the name and wordmark and put its bottom edge on the header line (Luke, 2026-11-01) */
  X:not(.mobile) #desk-back:not(#_):not(#__){translate:none;}
  /* no unit-colour sheet, like Retro: clear_top.py's sheet reaching up past the window's top (#glass-slab's 1200px top border) is undone */
  X.alto-clear-top #glass-slab:not(#_):not(#__){margin-top:0 !important;border-top-width:0 !important;}
  X #title-text:not(#_){color:var(--ho-tx) !important;font-weight:500 !important;}
  /* the cards: a square wireframe plate lit from its edge */
  X #world .node-card:not(#_){border:1px solid rgba(var(--ho-rgb),.62) !important;border-radius:0 !important;
    box-shadow:var(--ho-glow),inset 0 0 18px rgba(var(--ho-rgb),.06) !important;}
  X #world .node:not(.dimmed):hover .node-card:not(#_){border-color:var(--ho-ac) !important;box-shadow:var(--ho-glow),var(--ho-glow),inset 0 0 18px rgba(var(--ho-rgb),.1) !important;}
  X #world .node.focused .node-card:not(#_){background:var(--ho-sf2) !important;border-color:var(--ho-ac) !important;box-shadow:0 0 0 2px var(--ho-bg),0 0 0 3px var(--ho-ac),var(--ho-glow) !important;}
  X #world .node-tag:not(#_){letter-spacing:.14em !important;}
  /* a System's suns, planets and moons stay round (Luke, 2026-10-30: "we don't want square planets"): only the cards above are square */
  X.alto-solar:not(.mobile) #world .node[data-solar] .node-card:not(#_):not(#__),X.alto-solar:not(.mobile) #world .node[data-solar] .node-card:not(#_):not(#__)::before{border-radius:50% !important;}
  /* a card a filter hides, the System's bodies too (Art, 2026-11-01, alto-art-1101-4600-a): the whole card fades together: no glow or shadow, the plate at 15%, a 1px edge at 30%,
     its contents 15% (the engine's rule) and a System body's name 14% (solar_draw.py); colour and opacity only */
  X #world .node .node-card:is(.dimmed,.rel-dimmed,.ent-dimmed):not(#_):not(#__):not(#___){background:rgba(var(--ho-sfrgb),.15) !important;
    border:1px solid rgba(var(--ho-rgb),.3) !important;box-shadow:none !important;}
  /* no dimmed text (Art's rule 2): the small numerals and glyphs wear the controls' ink at full strength */
  X :is(.nav-chip-count,.node-order,.aep-pen,.node-unit):not(#_):not(#__){color:var(--ho-ac2) !important;opacity:1 !important;}
  X :is(#alto-edit-pill,#alto-edit-pill .aep-half):not(#_):not(#__){opacity:1 !important;}
  X #detail-page :is(.doc-row-tag,.hc-arrow,.detail-symbol):not(#_):not(#__){opacity:1 !important;}
  X #detail-page :is(.doc-thin,.doc-thin *):not(#_):not(#__){color:var(--ho-tx) !important;opacity:1 !important;}
  X #detail-page .detail-symbol:not(#_):not(#__){color:var(--ho-ac) !important;}
  /* the lines: one cyan light, glowing a little */
  X #river-svg path[data-edge]:is([stroke="rgb(60,64,84)"],[stroke="rgb(208,212,226)"]){stroke:var(--ho-ac) !important;filter:drop-shadow(var(--ho-glow)) !important;}
  /* the glass of the controls and panels is square and rimmed in the light, with a faint glow */
  X :is(#tab-rail>button,#search-btn,#info-icon,#account-btn,#key-toggle,.alto-edit-pill,#timeline-return-pill,#sx-toggle){box-shadow:0 0 0 1px var(--ho-ac),var(--ho-glow) !important;}
  X :is(#search-results,#info-content,#bg-panel,#ef-panel,#notes-panel,#summary-wrap,.key-pop,#share-dialog>*){box-shadow:0 0 0 4px var(--ho-bg),var(--ho-glow) !important;}
  /* the phone parks these side panels just off-screen; their 4px ring + glow would land inside the screen edge as a flat strip (Art, holo-home-int-look-1111b): no ring while closed, the ring returns on .open */
  X:is(.mobile,.rw) :is(#bg-panel,#ef-panel,#notes-panel,#summary-wrap,#search-results,#info-content):not(.open):not(.show){box-shadow:none !important;}
  X #search-input:not(#_){color:var(--ho-tx) !important;}
  X ::placeholder{color:var(--ho-mu);opacity:1;}
  X :focus-visible{outline:2px solid var(--ho-ac) !important;outline-offset:2px !important;}   /* (Art's rule 3: both themes) */
  /* the search is ONE glass field (Luke, 2026-11-12: "see the problem with search bar?  problem in mini version as well, only in holo"): the field's rim is its only
     outline; the input, the hint and the grow/shrink control sit in it with no box, ring or plate of their own (the rule above and the toggles' rim had drawn a box round
     each). Keyboard focus lights the field's rim and glow, and the control's ink; the control's name shows inside the field in place of the hint (big) or just left of
     it (compact) instead of the browser's title bubble, which spilled over the rim (search.py drops the title in Holo) */
  X :is(#search-btn,#m-search) input:not(#_):not(#__):not(#___){outline:none !important;border:0 !important;box-shadow:none !important;background:transparent !important;}
  X #search-btn #sx-toggle:not(#_):not(#__):not(#___){outline:none !important;border:0 !important;box-shadow:none !important;background:transparent !important;color:var(--ho-ac2) !important;position:relative;}
  X #search-btn #sx-toggle:is(:hover,:focus-visible):not(#_):not(#__):not(#___){color:var(--ho-ac) !important;}
  X #search-btn #sx-toggle:focus-visible svg{filter:drop-shadow(0 0 4px var(--ho-ac));}
  X :is(#search-btn,#m-search):focus-within:not(#_):not(#__):not(#___){box-shadow:0 0 0 1px var(--ho-ac),0 0 14px rgba(var(--ho-rgb),.4) !important;}
  X #search-btn #sx-toggle::before{content:attr(aria-label);display:none;white-space:nowrap;font-size:11.5px;color:var(--ho-ac);pointer-events:none;}
  X.sx-big #search-btn #sx-toggle:is(:hover,:focus-visible) .sx-hint:not(#_){display:none !important;}
  X.sx-big #search-btn #sx-toggle:is(:hover,:focus-visible)::before{display:inline;font-size:calc(11.5px * var(--sx-k,1));}
  X:not(.sx-big) #search-btn #sx-toggle:is(:hover,:focus-visible)::before{display:block;position:absolute;right:calc(100% + 4px);top:50%;transform:translateY(-50%);padding:2px 6px;background:rgb(var(--ho-bgrgb));}
  X.sx-big #search-btn.expanded{--ho-frost:.86;}   /* (the big field floats over the cards: their text must not read through the search's own) */
  /* the picker's style row (backgrounds_import.py): square, the chosen one filled */
  X #bg-panel .bg-seg{border-radius:0;border-color:rgba(var(--ho-rgb),.6);}
  X #bg-panel .bg-segb{text-transform:none;}
  X #bg-panel .bg-segb.on{background:var(--ho-ac);color:var(--ho-on);}
  /* the phone: its two corner controls and the MENU's squares, and the search sheet, square and in the light */
  html.pmin.alto-holo :is(#pmin-find,#hamburger-tab):not(#_):not(#__){border-radius:0 !important;}
  html.pmin.alto-holo #nav-drawer-body .drawer-btn:not(#_):not(#__){border-radius:0 !important;}
  html.pmin.alto-holo.msearch-open :is(#m-search,#m-search-results):not(#_):not(#__){background:var(--ho-bg) !important;}
  /* light/dark: a square chip with the same rim as its neighbours, not the engine's glowing circle (Art, alto-art-1029-0033, fix 1) */
  X #mode-toggle:not(#_):not(#__){background:var(--ho-bg) !important;color:var(--ho-ac) !important;border:0 !important;border-radius:0 !important;
    box-shadow:0 0 0 1px var(--ho-ac),var(--ho-glow) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* dark only (Luke, 2026-11-01, on a computer; 2026-11-13 on a phone too: "light mode is still available incorrectly on mobile holo"): no light/dark button anywhere (JS: hdark) */
  X #mode-toggle:not(#_):not(#__){display:none !important;}
  /* ... and no Dark / Light tile in the MENU, on a phone or a computer: Holographic is dark only (Luke, 2026-11-13); Classic and Retro keep it */
  X #nav-drawer-body #drawer-mode-btn:not(#_):not(#__){display:none !important;}   /* (the phone's MENU squares set display with three ids: this has four) */
  /* the Alto marks (Luke, 2026-11-01: "the alto logo and glyph in holographic style ... the glyph should rotate like the glyphs for file type"):
     the clef and the wordmark in the light, on every page that has them, a phone's too; the clef turns on Y on the homepage's motion budget, the phone timeline's clef in #nav too (CEO 2026-11-05)
     (transform only, 10 s, still under reduced motion and while the tab is hidden) */
  X svg:is(.brand-mark,.brand-word) [fill^="url"],X svg:is(.brand-mark,.brand-word) .alto-word{fill:var(--ho-ac2) !important;}
  X svg:is(.brand-mark,.brand-word) [stroke^="url"],X svg.brand-mark .alto-head{stroke:var(--ho-ac2) !important;}
  X #title-bar svg.brand-word:not(#_):not(#__){filter:drop-shadow(0 0 5px rgba(var(--ho-rgb),.5)) !important;}
  X #title-bar svg.brand-mark:not(#_):not(#__),X.pmin #nav svg.brand-mark:not(#_):not(#__){filter:drop-shadow(-1.5px 0 0 rgba(255,95,210,.5)) drop-shadow(0 0 5px rgba(var(--ho-rgb),.5)) !important;
    animation:ho-logo 10s linear infinite;will-change:transform;}
  X.hp-hid #title-bar svg.brand-mark,X.hp-hid.pmin #nav svg.brand-mark{animation-play-state:paused;}
  /* a full turn (Luke, 2026-11-19: "make them spin all the way around, while still being 3d"): one even 360 degrees on Y in the same 10 s. The back half is never mirrored: the turn is
     written as the face swinging from edge-on to edge-on, 0 to 90, then -90 to 90 (the back, read the right way round), then -90 to 0, with the jump hidden at each edge-on. It starts facing front. */
  @keyframes ho-logo{0%,100%{transform:perspective(260px) rotateY(0deg)}25%{transform:perspective(260px) rotateY(90deg)}25.01%{transform:perspective(260px) rotateY(-90deg)}75%{transform:perspective(260px) rotateY(90deg)}75.01%{transform:perspective(260px) rotateY(-90deg)}}
  /* the phone's clef is centred by translateY(-50%) (html.mobile #nav .brand-mark), and an animated or reduced-motion transform replaces it: carry it */
  @keyframes ho-logo-p{0%,100%{transform:translateY(-50%) perspective(260px) rotateY(0deg)}25%{transform:translateY(-50%) perspective(260px) rotateY(90deg)}25.01%{transform:translateY(-50%) perspective(260px) rotateY(-90deg)}75%{transform:translateY(-50%) perspective(260px) rotateY(90deg)}75.01%{transform:translateY(-50%) perspective(260px) rotateY(-90deg)}}
  X.pmin #nav svg.brand-mark:not(#_):not(#__){animation-name:ho-logo-p;}
  @media (prefers-reduced-motion:reduce){ X #title-bar svg.brand-mark:not(#_):not(#__),X.pmin #nav svg.brand-mark:not(#_):not(#__){animation:none !important;transform:perspective(260px) rotateY(24deg);will-change:auto;}
    X.pmin #nav svg.brand-mark:not(#_):not(#__){transform:translateY(-50%) perspective(260px) rotateY(24deg);} }
  /* the Back strip (Luke, 2026-11-05: "holo needs visibility work"): on every ground of the style, a solid plate in the page's own black, the light's full-strength rim, a 3px halo of the plate round it (so no ground, however bright, touches the edge) and the lightest ink */
  X:not(.mobile):not(.phone-whole) #desktop-banner-row:not(#_):not(#__){box-shadow:0 0 0 1px var(--ho-ac),0 0 0 4px var(--ho-bg),var(--ho-glow) !important;}
  X:not(.mobile):not(.phone-whole) #desktop-banner-row > :is(.dbr-back,.dbr-prev):not(#_):not(#__){background:var(--ho-bg) !important;color:var(--ho-tx) !important;font-weight:500;}
  X:not(.mobile):not(.phone-whole) #desktop-banner-row > :is(.dbr-back,.dbr-prev):hover:not(#_):not(#__){color:var(--ho-ac2) !important;}
  X:not(.mobile):not(.phone-whole) #desktop-banner-row > :is(.dbr-back,.dbr-prev):not([hidden]) ~ :is(.dbr-back,.dbr-prev):not([hidden]):not(#_):not(#__){border-left-color:var(--ho-ac) !important;}
  /* the toggles (Luke, 2026-11-01: "toggles feel a little bit heavy and not holographic enough"; Art's sheet, accepted): one 1px soft-cyan edge, square, the
     same on every one of them (the bottom-left and bottom-right controls, the edit pair, the right-edge tabs); at rest the plate is the page's own colour (so
     nothing under it shows through a glyph), no glow; hover and focus brighten the edge, the chosen one takes a faint tint. A computer only: a phone keeps its own */
  @media (min-width:641px){
   X:not(.mobile):not(.pmin){--ho-edge:#2fa79d;}
   X:not(.mobile):not(.pmin) :is(#tab-rail>button,#search-btn,#info-btn,#account-btn,#key-toggle,.alto-edit-pill,#timeline-return-pill,#sx-toggle):not(#_):not(#__){
     box-shadow:0 0 0 1px var(--ho-edge) !important;border:0 !important;background:var(--ho-bg) !important;color:var(--ho-ac2) !important;filter:none !important;}
   X:not(.mobile):not(.pmin) :is(#tab-rail>button,#search-btn,#info-btn,#account-btn,#key-toggle,.alto-edit-pill,#timeline-return-pill,#sx-toggle):is(:hover,:focus-visible,:focus-within):not(#_):not(#__){
     box-shadow:0 0 0 1px var(--ho-ac) !important;}
   X:not(.mobile):not(.pmin) :is(#tab-rail>button,#search-btn,#info-btn,#account-btn,#key-toggle,#sx-toggle):is(.on,.active,.open,[aria-pressed="true"],[aria-expanded="true"]):not(#_):not(#__){
     background:rgba(var(--ho-rgb),.16) !important;box-shadow:0 0 0 1px var(--ho-ac) !important;}
   X:not(.mobile):not(.pmin) .alto-edit-pill .aep-half:not(#_):not(#__){box-shadow:none !important;}
   X:not(.mobile):not(.pmin) .alto-edit-pill .aep-half + .aep-half:not(#_):not(#__){box-shadow:inset 1px 0 0 rgba(47,167,157,.45) !important;}
  }
  /* focus on a branch (focus_branch.py): square, the Exit pill's ink dark on the cyan fill, its keys at full strength; the rules live here, not in the page */
  X :is(#af-btn,#af-exit){border-radius:0;}
  X #af-exit{color:var(--ho-bg) !important;}
  X #af-exit :is(.af-who,.af-esc){opacity:1;}
  /* the palace has no nav items: its empty band is not painted, so the Tour / World / zoom row clears it (Art fix 2) */
  X.wpal-open #nav:not(#_):not(#__){background:transparent !important;border:0 !important;box-shadow:none !important;}
  @media print{ X :is(#title-bar,#nav,#node-nav-bar){box-shadow:none !important;} }
"""

# ── the homepage's Projector (Art, SPEC-holo-home-A, Luke 2026-11-01 "I like A"): the medallion's flat symbol becomes three layers turning on Y over a
# pulsing base ring, a light cone and one scan line per tile. transform and opacity only; desktop only (the script adds it on a computer's page) ──
PROJ_CSS = r"""
  X{--hp-mg:#ff5fd2;--hp-cone:.28;}
  X:not(.dark){--hp-mg:#b3249a;--hp-cone:.14;}
  X.alto-home .course-tile .tile-emblem.hp-on{pointer-events:auto !important;cursor:default;}
  X.alto-home .course-tile .tile-emblem.hp-on > svg{display:none !important;}
  X.alto-home .course-tile .tile-emblem.hp-on:focus-visible{outline:2px solid var(--ho-ac2);outline-offset:-3px;}
  X.alto-home .course-tile.hp:hover,X.alto-home .course-tile.hp:focus-within{z-index:4;}
  X .hp-stage{position:relative;width:84px;height:104px;perspective:420px;}
  X .hp-spin{position:absolute;inset:12px 14px 34px;transform-style:preserve-3d;animation:ho-turn 9s linear infinite;animation-delay:calc(var(--hp-i,0) * -.7s);}
  X.alto-home .course-tile .hp-stage .hp-l{position:absolute;inset:0;display:block;width:100%;height:100%;fill:none;stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;overflow:visible;}
  X .hp-stage .hp-l1{stroke:var(--hp-mg);color:var(--hp-mg);opacity:.55;transform:translateZ(-12px);}
  X .hp-stage .hp-l3{stroke:var(--ho-ac);color:var(--ho-ac);opacity:1;transform:translateZ(12px);}
  X .hp-stage .hp-l4{stroke:color-mix(in srgb,var(--ho-ac) 30%,#000);color:color-mix(in srgb,var(--ho-ac) 30%,#000);opacity:1;transform:translateZ(-8px);}
  X .hp-stage .hp-l5{stroke:color-mix(in srgb,var(--ho-ac) 38%,#000);color:color-mix(in srgb,var(--ho-ac) 38%,#000);opacity:1;transform:translateZ(-4px);}
  X .hp-stage .hp-l2{stroke:color-mix(in srgb,var(--ho-ac) 48%,#000);color:color-mix(in srgb,var(--ho-ac) 48%,#000);opacity:1;transform:translateZ(0px);}
  X .hp-stage .hp-l6{stroke:color-mix(in srgb,var(--ho-ac) 60%,#000);color:color-mix(in srgb,var(--ho-ac) 60%,#000);opacity:1;transform:translateZ(4px);}
  X .hp-stage .hp-l7{stroke:color-mix(in srgb,var(--ho-ac) 74%,#000);color:color-mix(in srgb,var(--ho-ac) 74%,#000);opacity:1;transform:translateZ(8px);}
  X.alto-home .tile-emblem.hp-on .hp-l rect[mask]{fill-opacity:.62;stroke:currentColor;stroke-width:.9}
  X.alto-home .tile-emblem.hp-on :is(.hp-l2,.hp-l4,.hp-l5,.hp-l6,.hp-l7) rect[mask]{fill-opacity:1;stroke-width:1.5}
  /* the glyph's thickness, lit (1.9.266, full turn): a flat plate has no width edge-on, and tilted side walls were not painted by WebKit, so a lit bar the slab's depth wide is faded in over the last
     stretch to edge-on (opacity only, on the turn's own clock): near edge-on the glyph reads as a solid lit slab, never a vanishing line */
  X .hp-edge{position:absolute;left:50%;top:12px;bottom:34px;width:18px;margin-left:-9px;opacity:0;pointer-events:none;z-index:1;animation:ho-edge 9s linear infinite;animation-delay:calc(var(--hp-i,0) * -.7s);
    background:linear-gradient(90deg,color-mix(in srgb,var(--ho-ac) 35%,#000),var(--ho-ac) 50%,color-mix(in srgb,var(--ho-ac) 35%,#000));box-shadow:0 0 6px rgba(var(--ho-rgb),.5);}
  @keyframes ho-edge{0%,16%{opacity:0}25%{opacity:1}34%{opacity:0}66%{opacity:0}75%{opacity:1}84%,100%{opacity:0}}
  /* the slab's rim (1.9.266): ten border-only boxes 2px apart in Z, brighter than the face, so at an oblique angle the plate shows a lit side edge, a solid slab, not a flat card (translateZ slices paint in WebKit; tilted side walls did not) */
  X .hp-spin .hp-rim{position:absolute;inset:0;box-sizing:border-box;border:2px solid var(--ho-ac2);opacity:.85;pointer-events:none;}
  X .hp-beam{position:absolute;left:50%;bottom:22px;width:62px;height:58px;transform:translateX(-50%);background:linear-gradient(to top,rgba(var(--ho-rgb),var(--hp-cone)),transparent);clip-path:polygon(24% 0,76% 0,100% 100%,0 100%);}
  X .hp-base{position:absolute;left:50%;bottom:12px;width:64px;height:14px;transform:translateX(-50%);}
  X .hp-base i{position:absolute;inset:0;border:1px solid var(--ho-ac);border-radius:50%;}
  X .hp-base i + i{border-color:var(--hp-mg);animation:ho-pulse 3.2s ease-out infinite;animation-delay:calc(var(--hp-i,0) * -.7s);}
  X .hp-scan{position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:1;}
  X .hp-scan i{position:absolute;left:0;right:0;top:0;height:100%;background:linear-gradient(var(--ho-ac),var(--ho-ac)) top/100% 1px no-repeat;opacity:.16;animation:ho-scan 7s linear infinite;animation-delay:calc(var(--hp-i,0) * -.7s);}
  X .hp-tip{position:absolute;left:50%;top:-6px;transform:translate(-50%,-100%);z-index:9;padding:5px 8px;white-space:nowrap;pointer-events:none;opacity:0;transition:opacity .15s;
    background:var(--ho-bg);color:var(--ho-tx);border:1px solid var(--ho-ac);font:12px/1 "SF Mono",ui-monospace,Menlo,monospace;letter-spacing:.1em;text-transform:uppercase;}
  X .hp-on:hover .hp-tip,X .hp-on:focus-visible .hp-tip{opacity:1;}
  X .course-tile.hp-still .hp-spin{animation:none;transform:rotateY(14deg) rotateX(4deg);}
  X .course-tile.hp-still .hp-edge{display:none;}
  X .course-tile.hp-still :is(.hp-base i + i,.hp-scan){display:none;}
  X .course-tile.hp-off :is(.hp-spin,.hp-edge,.hp-base i + i,.hp-scan i){animation-play-state:paused;}
  X.hp-hid .course-tile :is(.hp-spin,.hp-edge,.hp-base i + i,.hp-scan i){animation-play-state:paused;}
  @keyframes ho-turn{0%,100%{transform:rotateY(0deg) rotateX(5deg)}25%{transform:rotateY(90deg) rotateX(0deg)}25.01%{transform:rotateY(-90deg) rotateX(0deg)}50%{transform:rotateY(0deg) rotateX(-4deg)}75%{transform:rotateY(90deg) rotateX(0deg)}75.01%{transform:rotateY(-90deg) rotateX(0deg)}}   /* a full turn on Y, even; the back half is the face again, never mirrored (see ho-logo) */
  @keyframes ho-pulse{from{transform:scale(.55);opacity:.9}to{transform:scale(1.25);opacity:0}}
  @keyframes ho-scan{from{transform:translateY(0)}to{transform:translateY(100%)}}
  @media (prefers-reduced-motion:reduce){
   X .hp-spin{animation:none !important;transform:rotateY(14deg) rotateX(4deg);}
   X .hp-edge{display:none !important;}
   X .hp-base i + i,X .hp-scan{display:none !important;}
   X .hp-base i:first-child{opacity:.6;}
   X .hp-tip{transition:none;}
  }
"""

# ── each format's own refinement lives here: its department adds rules (Retro's FORMAT_CSS, re-inked, is the base) ──
FORMAT_CSS = r"""
  /* the Memory Atlas's own nodes (Luke, 2026-11-04: "the holo style didn't make it to nodes"): the map's pins and unit labels are the same square glass plates as
     the cards, rimmed in their unit's light with a faint glow, in the cards' own type (the enlarged card and its chips are the board's own rules, copied below) */
  X :is(#wpal-root .wp-enl,#bldg-root .bl-enl) .node :is(.node-order,.node-unit):not(#_):not(#__){color:var(--ho-ac2) !important;opacity:1 !important;}   /* (the board's rule for these two is global, so the copied card rules would otherwise out-rank it) */
  X #wpal-root .wp-pin:not(#_):not(#__){border-radius:0;font:inherit;font-size:9px;font-weight:500;line-height:1;letter-spacing:.06em;border-width:1px;}   /* (`font:inherit`: the sheet names no font family) */
  X #wpal-root .wp-pin:not(.wp-hint):not(#_):not(#__){box-shadow:0 0 8px color-mix(in srgb,var(--u) 45%,transparent),inset 0 0 8px color-mix(in srgb,var(--u) 12%,transparent);}
  X #wpal-root .wp-pin.wp-hint:not(#_):not(#__){box-shadow:0 0 0 4px color-mix(in srgb,var(--u) 38%,transparent),0 0 10px color-mix(in srgb,var(--u) 55%,transparent);}
  X #wpal-root .wp-train:not(#_):not(#__){filter:drop-shadow(0 0 4px rgba(79,240,224,.55));}   /* the Tour train: square cyan plates on the dark teal, two lit bead windows per car, a comet of beads for steam, a cyan hairline track (Art, train sheet) */
  X #wpal-root .wp-train path:not(#_):not(#__){fill:rgb(2,27,33);stroke:rgb(79,240,224);stroke-width:1px;stroke-linejoin:miter;}
  X #wpal-root .wp-train path.f:not(#_):not(#__){fill:none;}
  X #wpal-root .wp-train path.bd:not(#_):not(#__){display:inline;fill:none;stroke-width:2.2px;stroke-linecap:round;}
  X #wpal-root .wp-train > g:first-child path:not(#_):not(#__){fill:rgb(79,240,224);stroke:none;}
  X #wpal-root .wp-rail .c:not(#_):not(#__){stroke:rgb(79,240,224);stroke-width:1.2px;}
  X #wpal-root .wp-rail .h:not(#_):not(#__){stroke:rgba(79,240,224,.22);}
  X #wpal-root .wp-rail .s:not(#_):not(#__){stroke:rgb(79,240,224);opacity:.4;}
  X #wpal-root .wp-pin.wp-on:not(#_):not(#__){border-width:2px;font-size:11px;}
  /* the Atlas's Start Tour pill (Art, 2026-11-05: white on the cyan plate was 1.41:1 and read as a blank block): the page's dark ink on the light, square like the rest */
  @media (min-width:701px){ X:not(.mobile) #wpal-root .wp-row .wp-tt:not(#_):not(#__){color:var(--ho-bg) !important;border-radius:0;} }   /* (the accent pill is a wide screen's: on a narrow one the Tour toggle is a plain chip, and its dark ink on no fill read as an empty box; #23) */
  @media (max-width:700px){ X:not(.mobile) #wpal-root .wp-row .wp-tt:not(#_):not(#__){border-radius:0;} }
  X #wpal-root .wp-tag:not(#_):not(#__){letter-spacing:.14em;text-transform:uppercase;box-shadow:0 0 8px color-mix(in srgb,var(--u) 45%,transparent),inset 0 0 8px color-mix(in srgb,var(--u) 12%,transparent);}
  /* the detail page, "readout column" (Luke 2026-11-05, option A of the holographic-detail-pages sheet): no boxes, one centred column, a lit line
     running down beside each section with a square light at its head, a lit diamond for the symbol. A computer's page here (a phone's own block follows below; a phone's Whole view keeps its own look); a palace's door pages keep their own header and the elevator's gutter */
  @media (min-width:641px){
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content:not(#_):not(#__){box-sizing:border-box;max-width:1400px;padding-left:calc(48px + clamp(0px,(100% - 1136px)/2,132px));padding-right:calc(48px + clamp(0px,(100% - 1136px)/2,132px));margin-left:auto;margin-right:auto;position:relative;isolation:isolate;}
   /* on one of the style's own backgrounds the column has no plate to read on: a feathered scrim of the page's colour stands behind it, edgeless (no box).
      Wide text, soft sides (Luke L-1111-105552, 17-B of the 11 Nov Art sheet): the text column is 1040px, the .9 plate is the same as before and is full 10px outside the text, and the
      scene shows only in the fades each side (up to 170px). The fades live in the column's own padding, which grows by up to 132px a side only where the page has the room
      (100% here is the page's width), so the box never passes the page's edge: no sideways scroll at any window width (Art look, 11 Nov) */
   X.alto-bg-h:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content::before{content:"";position:absolute;z-index:-1;inset:-48px 0 -160px;pointer-events:none;
     background:linear-gradient(90deg,transparent,rgba(var(--ho-bgrgb),.9) calc(38px + clamp(0px,(100% - 1136px)/2,132px)),rgba(var(--ho-bgrgb),.9) calc(100% - 38px - clamp(0px,(100% - 1136px)/2,132px)),transparent);-webkit-mask-image:linear-gradient(to bottom,transparent,#000 48px,#000 calc(100% - 160px),transparent);mask-image:linear-gradient(to bottom,transparent,#000 48px,#000 calc(100% - 160px),transparent);}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr):not(#_):not(#__){position:relative;flex-direction:column;align-items:center;gap:6px;
     text-align:center;border-bottom:0 !important;margin-bottom:44px;padding-bottom:40px;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr)::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;
     background:linear-gradient(90deg,transparent,rgba(var(--ho-rgb),.85) 18%,rgba(var(--ho-rgb),.85) 82%,transparent);box-shadow:0 0 8px rgba(var(--ho-rgb),.45);}
   /* the symbol: the glyph stands lit in the middle of two nested diamonds */
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol:not(#_):not(#__){position:relative;display:grid;place-items:center;
     width:124px;height:124px;font-size:34px;color:var(--ho-ac2) !important;text-shadow:0 0 12px rgba(var(--ho-rgb),.7);}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::before,
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::after{content:"";position:absolute;transform:rotate(45deg);pointer-events:none;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::before{inset:18px;border:1px solid rgba(var(--ho-rgb),.75);
     box-shadow:var(--ho-glow),inset 0 0 14px rgba(var(--ho-rgb),.18);}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::after{inset:29px;border:1px solid var(--ho-ac);}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol > *{position:relative;z-index:1;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-name:not(#_):not(#__){font-size:38px;line-height:1.2;letter-spacing:.2em;
     margin-top:4px;text-shadow:0 0 14px rgba(var(--ho-rgb),.5);}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-role:not(#_):not(#__){letter-spacing:.2em;color:var(--ho-mu) !important;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-badge:not(#_):not(#__){background:transparent !important;border:1px solid rgba(var(--ho-rgb),.6) !important;
     border-radius:0 !important;border-top-color:transparent !important;color:var(--ho-ac2) !important;}
   /* a section: its lit line beside it, a square light at its head; nothing boxed */
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section:not(#_):not(#__){position:relative;background:transparent !important;border:0 !important;
     border-left:1px solid rgba(var(--ho-rgb),.5) !important;box-shadow:none !important;padding:0 0 4px 30px;margin-bottom:34px;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section::before{content:"";position:absolute;left:-4px;top:2px;width:7px;height:7px;background:var(--ho-ac);
     box-shadow:var(--ho-glow);}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section > h3:not(#_):not(#__){letter-spacing:.3em;color:var(--ho-ac2) !important;margin:0 0 14px;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section p:not(#_):not(#__){font-size:19px;line-height:1.7;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section > :is(ul,ol):not(#_):not(#__){font-size:19px;line-height:1.6;}
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section .alto-lead-num:not(#_):not(#__){opacity:1;color:var(--ho-mu);}
   /* an outline page's rows: a hairline between them */
   X:not(.mobile):not(.pmin):not(.phone-whole):not(.pal-elev-on) #detail-page .detail-section .ol-row:not(#_):not(#__){border-top:1px solid rgba(var(--ho-rgb),.28);padding:12px 0 10px;}
  }
  /* the System's Star chart (Style C: Holographic is the page's style, the bars and labels; the bodies and the space keep their own light): the sky stays space whatever the theme */
  X.alto-stars.sk-real :is(#canvas,#page-bg,#app):not(#_):not(#__){background:var(--sk-sky,linear-gradient(180deg,#05070f,#0a0b1d 50%,#06050f)) !important;}
  /* the 3D scene's labels stand on space, which is dark in both themes: they keep the dark theme's light ink */
  X.sk-3d #sk3d-l b{color:#c9fffa;text-shadow:0 0 3px #010a0e,0 0 2px #010a0e;}
  X.sk-3d #sk3d-l b.u{background:rgba(1,10,14,.9);color:#4ff0e0;border-color:#4ff0e0;text-shadow:none;}
  X.sk-3d #sk3d-l i{background:rgba(1,10,14,.92);color:#c9fffa;border-color:#4ff0e0;}
  /* the name: a pane hung from the top edge in the toggles' own edge (one 1px soft-cyan ring, no glow, no corner ticks) and, on the homepage, their frost (--ho-frost, below);
     the format symbol in the light beside it (Luke, 2026-11-05, "1, B"; 2026-11-11, same as the toggles; title_tab.py). The same plate on every page that shows the name */
  @media (min-width:641px){
  X:not(.mobile) #title-bar #title-text:not(#_):not(#__){background:var(--ho-bg) !important;
    color:var(--ho-tx) !important;border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px var(--ho-edge,rgba(var(--ho-rgb),.55)) !important;
    font-weight:500 !important;font-size:14px;letter-spacing:.2em;text-transform:uppercase;clip-path:none;translate:none;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X:not(.mobile) #title-bar #title-text:not(#_):not(#__){--tt-i:var(--tt-syh) !important;}
  X.dark:not(.mobile) #title-bar #title-text:not(#_):not(#__){--tt-i:var(--tt-syk) !important;}
  }
  /* the New timeline and Start new project tiles: a lit glass pane that shows the grid through it (Luke, 2026-11-05, "2, A": no dashed outline); the Import tile in the Scene panel the same */
  /* ONE glass for the Start new project box AND every timeline card (Luke, 2026-11-12: "getting home page project boxes to be more transparent in holo ... make them all like the new project
     box"): the fill, the rim, the glow and the blur are these four variables, read by both, so they cannot drift apart. The blur is none (the box has none: large panes and Safari's costly paint).
     The outer panels stay clear (Luke picked C) */
  X.alto-home{--ho-glass-bg:linear-gradient(180deg,rgba(var(--ho-rgb),.16),rgba(var(--ho-rgb),.04));--ho-glass-bd:1px solid rgba(var(--ho-rgb),.6);
    --ho-glass-sh:0 0 14px rgba(var(--ho-rgb),.22),inset 0 0 22px rgba(var(--ho-rgb),.12);--ho-glass-bf:none;}
  X.alto-home :is(.course-tile.new-tile,.project-slab.new-project-slab):not(#_):not(#__){background:var(--ho-glass-bg) !important;
    border:var(--ho-glass-bd) !important;border-radius:0 !important;box-shadow:var(--ho-glass-sh) !important;-webkit-backdrop-filter:var(--ho-glass-bf) !important;backdrop-filter:var(--ho-glass-bf) !important;}
  X.alto-home :is(.course-tile.new-tile,.project-slab.new-project-slab):not(#_):not(#__){color:var(--ho-ac2);}
  X.alto-home .course-tile.new-tile:hover:not(#_):not(#__),X.alto-home .project-slab.new-project-slab:hover:not(#_):not(#__){border-color:var(--ho-ac) !important;
    box-shadow:0 0 18px rgba(var(--ho-rgb),.4),inset 0 0 26px rgba(var(--ho-rgb),.2) !important;color:var(--ho-ac2);}
  X #bg-panel .bg-tile.bg-add:not(#_):not(#__){background:linear-gradient(180deg,rgba(var(--ho-rgb),.16),rgba(var(--ho-rgb),.04)) !important;border:1px solid rgba(var(--ho-rgb),.6) !important;border-radius:0 !important;
    box-shadow:0 0 12px rgba(var(--ho-rgb),.22),inset 0 0 18px rgba(var(--ho-rgb),.12) !important;}
  X #bg-panel .bg-tile.bg-add:hover:not(#_):not(#__),X #bg-panel .bg-tile.bg-add:focus-visible:not(#_):not(#__){border-color:var(--ho-ac) !important;box-shadow:0 0 16px rgba(var(--ho-rgb),.4),inset 0 0 22px rgba(var(--ho-rgb),.2) !important;}
  /* the homepage is see-through (Luke, 2026-11-05: "should be able to see the background on home page through the project boxes and toggle boxes", "this is for holo
     specifically"; his pick L-1105-185607 = Art's rec on ORG/option-sheets/see-through-home): the PROJECT PANELS were B, clear (restored: clear; the labels wear a halo, below), the TOGGLE BOXES are A, frost (46% and a 10px blur; glyphs keep a dark halo).
     The tiles stay solid (Luke: "no"). Phones too (L-1105-160112). No backdrop blur on the panels: they are large, and blur is Safari's costly paint */
  X.alto-home .project-slab:not(.new-project-slab):not(#_):not(#__):not(#___){background:rgba(var(--ho-bgrgb),.16) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;
    border:1px solid rgba(var(--ho-rgb),.75) !important;box-shadow:0 0 0 1px rgba(var(--ho-bgrgb),.6),0 0 16px rgba(var(--ho-rgb),.2),inset 0 0 28px rgba(var(--ho-bgrgb),.4) !important;}
  X.alto-home .project-slab:not(.new-project-slab) :is(.slab-kicker):not(#_):not(#__){padding:3px 9px;width:fit-content;}
  /* C final (Luke 2026-11-12, "C is good", "holo looks good"): every timeline card wears the New tile's glass (the --ho-glass-* variables: body, icon cell; the button row is clear), the outer panels stay as clear as before, no label backings:
     one shared halo in the ground colour (1px, 2px and 3px axis rings are load-bearing: Grid horizon's count is 4.50 without the 3px layer 3.34), the full text colour on the small labels, a keyline on the unit bars over a thin solid track */
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___){background:var(--ho-glass-bg) !important;border:var(--ho-glass-bd) !important;box-shadow:var(--ho-glass-sh) !important;-webkit-backdrop-filter:var(--ho-glass-bf) !important;backdrop-filter:var(--ho-glass-bf) !important;}
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) .tile-emblem{background-color:transparent !important;}
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) :is(.tile-title,.t-units,.tile-sub,.t-top,.t-top *,.sp-card,.sp-card *){text-shadow:1px 0px 0 rgb(var(--ho-bgrgb)),-1px 0px 0 rgb(var(--ho-bgrgb)),0px 1px 0 rgb(var(--ho-bgrgb)),0px -1px 0 rgb(var(--ho-bgrgb)),1px 1px 0 rgb(var(--ho-bgrgb)),-1px 1px 0 rgb(var(--ho-bgrgb)),1px -1px 0 rgb(var(--ho-bgrgb)),-1px -1px 0 rgb(var(--ho-bgrgb)),2px 0 0 rgb(var(--ho-bgrgb)),-2px 0 0 rgb(var(--ho-bgrgb)),0 2px 0 rgb(var(--ho-bgrgb)),0 -2px 0 rgb(var(--ho-bgrgb)),2px 2px 0 rgb(var(--ho-bgrgb)),-2px 2px 0 rgb(var(--ho-bgrgb)),2px -2px 0 rgb(var(--ho-bgrgb)),-2px -2px 0 rgb(var(--ho-bgrgb)),3px 0 0 rgb(var(--ho-bgrgb)),-3px 0 0 rgb(var(--ho-bgrgb)),0 3px 0 rgb(var(--ho-bgrgb)),0 -3px 0 rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 8px rgb(var(--ho-bgrgb)),0 0 8px rgb(var(--ho-bgrgb)) !important;}
  /* the TODAY / late chips keep their own solid colour: the ground-colour halo above is for text on glass, and on a chip it ringed the white (or dark) glyphs in the ground colour until they could not be read (Luke B-1115-022740 b) */
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) .sp-card b{text-shadow:none !important;}
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) :is(.tile-sub,.t-units,.t-top,.t-top *){color:var(--text) !important;}
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) .unit-strip{background:rgb(var(--ho-bgrgb)) !important;box-shadow:0 0 0 1px rgb(var(--ho-bgrgb)),0 0 5px 1px rgba(var(--ho-bgrgb),.9) !important;}
  X:not(.dark).alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) .unit-strip{box-shadow:0 0 0 1px color-mix(in srgb,var(--text) 40%,#000),0 0 5px 1px rgba(var(--ho-bgrgb),.9) !important;}   /* (light: a 1px ink keyline (the text colour darkened: at .55 it measured 2.7 against the bar, red bars included), so the bars hold 3:1 against their surround) */
  X.alto-home .project-slab:not(.new-project-slab) :is(.slab-kicker):not(#_):not(#__):not(#___){background:transparent !important;text-shadow:1px 0px 0 rgb(var(--ho-bgrgb)),-1px 0px 0 rgb(var(--ho-bgrgb)),0px 1px 0 rgb(var(--ho-bgrgb)),0px -1px 0 rgb(var(--ho-bgrgb)),1px 1px 0 rgb(var(--ho-bgrgb)),-1px 1px 0 rgb(var(--ho-bgrgb)),1px -1px 0 rgb(var(--ho-bgrgb)),-1px -1px 0 rgb(var(--ho-bgrgb)),2px 0 0 rgb(var(--ho-bgrgb)),-2px 0 0 rgb(var(--ho-bgrgb)),0 2px 0 rgb(var(--ho-bgrgb)),0 -2px 0 rgb(var(--ho-bgrgb)),2px 2px 0 rgb(var(--ho-bgrgb)),-2px 2px 0 rgb(var(--ho-bgrgb)),2px -2px 0 rgb(var(--ho-bgrgb)),-2px -2px 0 rgb(var(--ho-bgrgb)),3px 0 0 rgb(var(--ho-bgrgb)),-3px 0 0 rgb(var(--ho-bgrgb)),0 3px 0 rgb(var(--ho-bgrgb)),0 -3px 0 rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 8px rgb(var(--ho-bgrgb)),0 0 8px rgb(var(--ho-bgrgb)) !important;}
  X.alto-home .home-section-label :is(.hs-t,.home-sort):not(#_):not(#__):not(#___){background:transparent !important;text-shadow:1px 0px 0 rgb(var(--ho-bgrgb)),-1px 0px 0 rgb(var(--ho-bgrgb)),0px 1px 0 rgb(var(--ho-bgrgb)),0px -1px 0 rgb(var(--ho-bgrgb)),1px 1px 0 rgb(var(--ho-bgrgb)),-1px 1px 0 rgb(var(--ho-bgrgb)),1px -1px 0 rgb(var(--ho-bgrgb)),-1px -1px 0 rgb(var(--ho-bgrgb)),2px 0 0 rgb(var(--ho-bgrgb)),-2px 0 0 rgb(var(--ho-bgrgb)),0 2px 0 rgb(var(--ho-bgrgb)),0 -2px 0 rgb(var(--ho-bgrgb)),2px 2px 0 rgb(var(--ho-bgrgb)),-2px 2px 0 rgb(var(--ho-bgrgb)),2px -2px 0 rgb(var(--ho-bgrgb)),-2px -2px 0 rgb(var(--ho-bgrgb)),3px 0 0 rgb(var(--ho-bgrgb)),-3px 0 0 rgb(var(--ho-bgrgb)),0 3px 0 rgb(var(--ho-bgrgb)),0 -3px 0 rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 2px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 4px rgb(var(--ho-bgrgb)),0 0 8px rgb(var(--ho-bgrgb)),0 0 8px rgb(var(--ho-bgrgb)) !important;}
  X:not(.dark).alto-home .project-slab:not(.new-project-slab) :is(.slab-kicker):not(#_):not(#__):not(#___),X:not(.dark).alto-home .home-section-label :is(.hs-t,.home-sort):not(#_):not(#__):not(#___){color:var(--text) !important;}
  X.alto-home .course-tile:not(.new-tile):not(#_):not(#__):not(#___) .tile-sub,X.alto-home .home-section-label :is(.hs-t,.home-sort,.home-sort *):not(#_):not(#__):not(#___){opacity:1 !important;}
  X.alto-home .bin-group .bin-toggle:not(#_):not(#__){text-shadow:0 0 8px rgba(var(--ho-bgrgb),.95),0 0 3px rgba(var(--ho-bgrgb),.95),0 1px 1px rgba(var(--ho-bgrgb),.9) !important;}
  X.alto-home :is(#search-btn,#info-btn,#account-btn,#bin-btn,#download-all,#bg-toggle,#drawer-scene-btn,#m-search,#mode-toggle,.slab-share,.slab-download):not(#_):not(#__):not(#___){
    background:rgba(var(--ho-bgrgb),var(--ho-frost)) !important;-webkit-backdrop-filter:blur(10px) saturate(1.25) !important;backdrop-filter:blur(10px) saturate(1.25) !important;}
  X.alto-home :is(#search-btn,#info-btn,#account-btn,#bin-btn,#download-all,#bg-toggle,#drawer-scene-btn,#m-search,#mode-toggle):is(.on,.active,.open,[aria-pressed="true"],[aria-expanded="true"]):not(#_):not(#__):not(#___){
    background:linear-gradient(rgba(var(--ho-rgb),.16),rgba(var(--ho-rgb),.16)),rgba(var(--ho-bgrgb),var(--ho-frost)) !important;}
  /* one frost for the toggles AND the top label tab (Luke, 2026-11-11: "the top label tab is too strong, make it the same opacity as toggles so it doesn't instantly draw the eye
     there"): --ho-frost is the plate's share of the page colour, 46%, and 60% on a short window; the tab reads the same variable and the same blur, so the two cannot drift apart */
  X.alto-home{--ho-frost:.46;}
  /* row B under HOME: square outlined chips on the same frost as the corner toggles */
  X.alto-home #home-row :is(.hr-chip,.hr-switch):not(#_):not(#__){background:rgba(var(--ho-bgrgb),var(--ho-frost)) !important;border:1px solid rgba(var(--ho-rgb),.6) !important;border-radius:0 !important;color:var(--ho-ac) !important;-webkit-backdrop-filter:blur(10px) saturate(1.25) !important;backdrop-filter:blur(10px) saturate(1.25) !important;}
  /* light: the ink of the chips is the page text, not the accent (Lightspeed light measured 4.0 with the accent), like the labels above */
  X:not(.dark).alto-home #home-row :is(.hr-chip,.hr-switch):not(#_):not(#__):not(#___){color:var(--text) !important;}
  X.alto-home #home-row .hr-switch .hr-chip:not(#_):not(#__){border:0 !important;background:transparent !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X.alto-home #home-row .hr-switch .hr-chip[aria-checked="true"]:not(#_):not(#__){background:rgba(var(--ho-rgb),.18) !important;box-shadow:inset 0 -2px 0 var(--ho-ac) !important;}
  @media (max-height:500px){ X.alto-home{--ho-frost:.60;} }
  X.alto-home #title-bar #title-text:not(#_):not(#__):not(#___){background:rgba(var(--ho-bgrgb),var(--ho-frost)) !important;-webkit-backdrop-filter:blur(10px) saturate(1.25) !important;backdrop-filter:blur(10px) saturate(1.25) !important;}
  X.alto-home :is(#search-btn,#info-btn,#account-btn,#bin-btn,#download-all,#bg-toggle,#drawer-scene-btn,#m-search,#mode-toggle,.slab-share,.slab-download) :is(svg,#search-glyph,#info-icon):not(#_):not(#__){
    filter:drop-shadow(0 0 3px rgba(var(--ho-bgrgb),.95)) drop-shadow(0 0 1px rgba(var(--ho-bgrgb),.9)) !important;}
  /* (the Whole view, html.phone-whole, too: the desktop page on a phone takes the phone's readout at its own 64px gutters, integration brief 1111)
  /* the same readout on a phone (Luke 2026-11-05, "assume my changes apply to phone as well"): the phone's own order, padding, gestures and bars are untouched; only the
     blocks' skin changes: the header stacks and centres under a smaller lit diamond, each section loses its box for a lit line and a square light, outline rows get hairlines */
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content:not(#_):not(#__){position:relative;isolation:isolate;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on).alto-bg-h #detail-content::before{content:"";position:absolute;z-index:-1;inset:-24px calc(-18px - var(--dp-ir,0px)) -90px calc(-18px - var(--dp-il,0px));pointer-events:none;background:rgba(var(--ho-bgrgb),.9);
     -webkit-mask-image:linear-gradient(to bottom,transparent,#000 24px,#000 calc(100% - 90px),transparent);mask-image:linear-gradient(to bottom,transparent,#000 24px,#000 calc(100% - 90px),transparent);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr):not(#_):not(#__){flex-direction:column;align-items:center;gap:4px;text-align:center;border-bottom:0 !important;
     margin-bottom:26px !important;padding-bottom:30px;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr)::after{content:"";position:absolute;left:0;right:0;bottom:0;height:1px;
     background:linear-gradient(90deg,transparent,rgba(var(--ho-rgb),.85) 14%,rgba(var(--ho-rgb),.85) 86%,transparent);box-shadow:0 0 8px rgba(var(--ho-rgb),.45);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol:not(#_):not(#__){position:relative;display:grid;place-items:center;width:84px;height:84px;font-size:26px;
     color:var(--ho-ac2) !important;text-shadow:0 0 10px rgba(var(--ho-rgb),.7);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::before,
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::after{content:"";position:absolute;transform:rotate(45deg);pointer-events:none;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::before{inset:12px;border:1px solid rgba(var(--ho-rgb),.75);box-shadow:var(--ho-glow),inset 0 0 10px rgba(var(--ho-rgb),.18);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol::after{inset:20px;border:1px solid var(--ho-ac);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-symbol > *{position:relative;z-index:1;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-name:not(#_):not(#__){letter-spacing:.14em;margin-top:2px;text-shadow:0 0 12px rgba(var(--ho-rgb),.5);overflow-wrap:anywhere;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-role:not(#_):not(#__){letter-spacing:.16em;color:var(--ho-mu) !important;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-content .detail-header:not(.pd-hdr) .detail-badge:not(#_):not(#__){background:transparent !important;border:1px solid rgba(var(--ho-rgb),.6) !important;
     border-radius:0 !important;border-top-color:transparent !important;color:var(--ho-ac2) !important;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-page .detail-section:not(#_):not(#__){position:relative;background:transparent !important;border:0 !important;border-left:1px solid rgba(var(--ho-rgb),.5) !important;
     box-shadow:none !important;padding:0 0 2px 20px;margin-bottom:28px;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-page .detail-section::before{content:"";position:absolute;left:-4px;top:2px;width:7px;height:7px;background:var(--ho-ac);box-shadow:var(--ho-glow);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-page .detail-section > h3:not(#_):not(#__){letter-spacing:.26em;color:var(--ho-ac2) !important;margin:0 0 12px;}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-page .detail-section .alto-lead-num:not(#_):not(#__){opacity:1;color:var(--ho-mu);}
  X:is(.mobile,.pmin,.phone-whole):not(.pal-elev-on) #detail-page .detail-section .ol-row:not(#_):not(#__){border-top:1px solid rgba(var(--ho-rgb),.28);padding:10px 0 8px;}
"""

# The toggles as glass (S1 Glass, Luke 2026-11-15, Board B-1115-190321: "s1 is best"): a frosted round lens (a pill for Search, the Edit pill and the return pill), no
# outline, a soft glint and glow, the glyph in the accent. Art's sheet had the glyph dipping to 2.5 over a bright streak, so the lens carries a deeper plate of the page's own
# colour under the glow: the worst pixel around a glyph stays at 4.5:1 or better on every Holo ground (ORG/notes-art/holo-toggles/S1-final/). Holo is dark-only.
_S1_IDS = ("#search-btn", "#info-btn", "#account-btn", "#bin-btn", "#bg-toggle", "#download-all", "#drawer-scene-btn", "#tab-rail>button", "#key-toggle", ".alto-edit-pill", "#timeline-return-pill", "#nt-tabs .nt-tab", "#nt-cancel")
_S1_NOT = ":not(#_):not(#__):not(#___):not(#____):not(#_____)"
S1_PLATE = "rgba(var(--ho-bgrgb),.86)"


def _s1(suffix: str = "") -> str:
    return ",".join(f"X {i}{suffix}{_S1_NOT}" for i in _S1_IDS)


S1_CSS = (_s1() + "{border:0 !important;outline:none;border-radius:999px !important;"
          "background:radial-gradient(circle at 32% 24%,rgba(255,255,255,.14),transparent 55%)," + S1_PLATE + " !important;"
          "box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 14px rgba(var(--ho-rgb),.16),0 0 16px rgba(var(--ho-rgb),.30) !important;"
          "-webkit-backdrop-filter:blur(14px) saturate(1.5) !important;backdrop-filter:blur(14px) saturate(1.5) !important;filter:none !important;color:var(--ho-ac) !important;}\n"
          + ",".join(_s1(":is(:hover,:focus-visible)").split(",")) + "{box-shadow:inset 0 1px 0 rgba(255,255,255,.5),inset 0 0 16px rgba(var(--ho-rgb),.3),0 0 22px rgba(var(--ho-rgb),.55) !important;}\n"
          + _s1(':is(.on,.active,.open,[aria-pressed="true"],[aria-expanded="true"])') + "{background:linear-gradient(rgba(var(--ho-rgb),.26),rgba(var(--ho-rgb),.26))," + S1_PLATE + " !important;}\n"
          # the NEW dialog's tabs and Cancel: the same glass, in a rounded rectangle (not a lens); the Claude tab keeps its orange when chosen
          "X #nt-tabs .nt-tab" + _S1_NOT + ",X #nt-cancel" + _S1_NOT + "{border-radius:12px !important;}\n"
          "X #nt-tabs .nt-tab.on" + _S1_NOT + "{color:var(--text) !important;box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 0 1px var(--ho-ac),0 0 16px rgba(var(--ho-rgb),.30) !important;}\n"
          "X #nt-tabs .nt-tab[data-tab=\"claude\"].on" + _S1_NOT + "{box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 0 1px #e8845f,0 0 16px rgba(232,132,95,.35) !important;"
          "background:linear-gradient(rgba(232,132,95,.2),rgba(232,132,95,.2))," + S1_PLATE + " !important;}\n"
          "X:not(.mobile):not(.pmin) .alto-edit-pill .aep-half:not(#_):not(#__){box-shadow:none !important;}\n"
          "X:not(.mobile):not(.pmin) .alto-edit-pill .aep-half + .aep-half:not(#_):not(#__){box-shadow:inset 1px 0 0 rgba(47,167,157,.45) !important;}\n"
          # a phone's controls keep their 1px border box (transparent now) so the guide that drops from the info tile, and every width, sit exactly where they did
          "@media (max-width:640px){" + _s1() + "{border:1px solid transparent !important;}}\n"
          # v1.9.234 (Luke L-1116-104958, Art's mock notes-art/holo-toggles/234-sort/): on a phone the homepage's PRIVATE chip / Private|Shared switch and Sort chip wear the same glass
          # (their 1px border box stays, transparent, so the size and every position are unchanged; worst glyph pixel 9.19:1 or better on Lightspeed and Amber haze)
          "@media (max-width:640px){" + ",".join(f"X.alto-home #home-row {t}{_S1_NOT}" for t in (".hr-chip.hr-plain", ".home-sort", ".hr-switch")) + "{border:1px solid transparent !important;border-radius:999px !important;"
          "background:radial-gradient(circle at 32% 24%,rgba(255,255,255,.14),transparent 55%)," + S1_PLATE + " !important;"
          "box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 14px rgba(var(--ho-rgb),.16),0 0 16px rgba(var(--ho-rgb),.30) !important;"
          "-webkit-backdrop-filter:blur(14px) saturate(1.5) !important;backdrop-filter:blur(14px) saturate(1.5) !important;color:var(--ho-ac) !important;}\n"
          "X.alto-home #home-row .home-sort:is(:hover,:focus-visible,[aria-expanded=\"true\"])" + _S1_NOT + "{box-shadow:inset 0 1px 0 rgba(255,255,255,.5),inset 0 0 16px rgba(var(--ho-rgb),.3),0 0 22px rgba(var(--ho-rgb),.55) !important;}\n"
          "X.alto-home #home-row .hr-switch .hr-chip[aria-checked=\"true\"]" + _S1_NOT + "{background:linear-gradient(rgba(var(--ho-rgb),.26),rgba(var(--ho-rgb),.26)) !important;border-radius:999px !important;box-shadow:none !important;}}\n"
          # v1.9.234 (Luke L-1116-110333): the OPEN info guide on a computer is a rounded rectangle on a SOLID plate (the 999px S1 circle had been carried into its expanded state and cut its text
          # off), never taller than the window less its 20px margins; a phone's open guide is its own child panel, the round tile keeps the circle
          "@media (min-width:641px){X #info-btn.expanded" + _S1_NOT + "{border-radius:14px !important;background:radial-gradient(circle at 32% 24%,rgba(255,255,255,.10),transparent 55%),rgb(var(--ho-bgrgb)) !important;"
          "max-height:min(660px,calc(100vh - 124px)) !important;translate:-16px 0;}}\n"
          "@media (min-width:641px){X:not(.mobile) #info-btn.expanded #info-icon" + _S1_NOT + "{width:44px !important;height:44px !important;border:1px solid transparent !important;border-radius:999px !important;translate:16px 0;background:radial-gradient(circle at 32% 24%,rgba(255,255,255,.14),transparent 55%)," + S1_PLATE + " !important;"
          "box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 14px rgba(var(--ho-rgb),.16),0 0 16px rgba(var(--ho-rgb),.30) !important;color:var(--ho-ac) !important;}}\n"
          "@media (max-width:640px){X #info-btn.expanded #info-content" + _S1_NOT + "{background:rgb(var(--ho-bgrgb)) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}}\n"
          # the engine's open / shut animation writes the info button's corners inline (timeline_template patchInfoExpand, --info-r-open / --info-r-shut). The rules here are Retro's,
          # whose corners are square: left at that, a timeline's info button came back from its guide a SQUARE with no lens (Luke 2026-11-17: "this glitch happened to info toggle when
          # i collapsed it again"). The lens when shut, the rounded rectangle when open; and on a timeline its button in the row below the guide is the row's own size
          "X #info-btn" + _S1_NOT + "{--info-r-open:14px;--info-r-shut:999px;}\n"
          "@media (min-width:641px){X:not(.alto-home):not(.mobile) #info-btn.expanded #info-icon" + _S1_NOT + "{width:35px !important;height:35px !important;}}\n"
          "@media (min-width:641px){X:not(.alto-home) #info-btn.expanded" + _S1_NOT + "{max-height:calc(var(--info-h, 658px) + 2px) !important;height:calc(var(--info-h, 658px) + 2px) !important;}}\n"
          # the focused Search keeps its one teal rim (border and ring one colour), over the glass
          "X #search-btn:focus-within" + _S1_NOT + "{border-color:var(--ho-ac) !important;box-shadow:0 0 0 1px var(--ho-ac),0 0 14px rgba(var(--ho-rgb),.4) !important;}\n"
          # the timeline's and detail page's right rail sits in the same 20px margin (a computer; beside the docked notes panel when it is open)
          "@media (min-width:641px){X:not(.mobile):not(.pmin) #tab-rail" + _S1_NOT + "{right:calc(var(--np-dock,0px) + 20px / var(--alto-zoom,.8)) !important;}}\n"
          # the home's right-edge Background button sits in the page's 20px margin, not on the edge (a computer; the phone's own row is unchanged)
          "@media (min-width:641px){X.alto-rep:not(.mobile) body > #bg-toggle" + _S1_NOT + "{right:20px !important;}}\n")

# v1.9.273 (Luke L-1116-110714 "the glass bubbles in holo brought to subchips and all bottom page controls"; L-1118-001345 / B-1118-GLASSCHROME "the elements in the screenshot excluding alto glyph and logo
# should also adopt the glass bubble style"): the SAME S1 glass (the declarations S1_CSS above writes, held equal by tests/test_holo_glass_273.py) on the top bar's group labels, chips and the x, the
# sub-chip rows and every format's bottom controls. The title tab already wears it (1.9.265); the clef and the wordmark are left alone. Shape follows the control: pills stay pills,
# a wide control is never a circle; the 1px border box stays (transparent), so no size or position moves. Lifted from alto-236-hologlass (8e4f37a1), re-pointed at 1.9.265.
S1_RIM = "inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 14px rgba(var(--ho-rgb),.16),0 0 16px rgba(var(--ho-rgb),.30)"
S1_RIM_HOVER = "inset 0 1px 0 rgba(255,255,255,.5),inset 0 0 16px rgba(var(--ho-rgb),.3),0 0 22px rgba(var(--ho-rgb),.55)"
S1_BG = "radial-gradient(circle at 32% 24%,rgba(255,255,255,.14),transparent 55%)," + S1_PLATE
S1_BG_SOLID = "radial-gradient(circle at 32% 24%,rgba(255,255,255,.14),transparent 55%),rgb(var(--ho-bgrgb))"   # the page name's pill: solid, so a card's text passing under it never reads through (Luke 2026-11-27, Torts)
S1_BLUR = "-webkit-backdrop-filter:blur(14px) saturate(1.5) !important;backdrop-filter:blur(14px) saturate(1.5) !important;"
_G_OUTER = ("#nav .nav-btn", "#nav .nav-group-label", "#ct-chips", "#node-nav-bar button", "#sol-ctl .sol-seg", "#sol-ctl #sol-motion", "#sol-ctl .sol-opt", "#lanes-nav", "#pal-ctl .pc-pill", "#pal-ctl .pc-city",
            "#pal-ctl .pc-dirb", "#wpal-root .wp-bar:not(.wp-pick)", "#bldg-root .bl-btn")
_G_INNER_ON = ("#sol-ctl .sol-seg button.on", "#nvo-a button.on", "#pal-ctl .pc-pill button.on")
_G273 = ",".join(f"X {t}{_S1_NOT}" for t in _G_OUTER)
G273_CSS = (_G273 + "{border:1px solid transparent !important;border-radius:999px !important;background:" + S1_BG + " !important;box-shadow:" + S1_RIM + " !important;" + S1_BLUR + "color:var(--ho-ac) !important;}\n"
            # the group names are plain labels: the glass is a lighter pill of text colour (they are not pressed), the text the page's own ink
            + f"X #nav .nav-group-label{_S1_NOT}" + "{color:#fff !important;font-weight:700 !important;padding-inline:8px;background:radial-gradient(circle at 32% 24%,rgba(255,255,255,.1),transparent 55%),rgba(var(--ho-bgrgb),.96) !important;}\n"
            # the lanes step bar's glyphs and count in the page's ink (they were the muted grey: 3.1:1 on the plate)
            + f"X #lanes-nav :is(button:not(:disabled),span,b,i){_S1_NOT}" + "{color:var(--ho-tx) !important;}\n"
            # Orbit (paused / running) in the light's bright ink: the muted ink was 4.3:1 on the plate
            + f"X #sol-ctl #sol-motion{_S1_NOT}" + "{color:var(--ho-ac2) !important;}\n"
            # the segmented bars' inner buttons are clear (the bar is the glass); the chosen one is a tinted pill inside it
            + ",".join(f"X {t} button{_S1_NOT}" for t in ("#sol-ctl .sol-seg", "#pal-ctl .pc-pill")) + f",X #nvo-a button{_S1_NOT}"
            + "{background:transparent !important;border-radius:999px !important;box-shadow:none !important;color:var(--ho-ac) !important;}\n"
            # the Atlas's bars (Tour, Whole world path): the bar is the glass, its buttons clear (the Start Tour pill keeps Art's dark-on-cyan plate); 22px corners = a pill at the bar's 44px height, and a rounded rectangle when the phone-landscape bar wraps
            + f"X #wpal-root .wp-bar:not(.wp-pick) button:not(.wp-tt){_S1_NOT}" + "{background:transparent !important;box-shadow:none !important;border-color:transparent !important;color:var(--ho-ac) !important;}\n"
            + f"X #wpal-root .wp-bar:not(.wp-pick){_S1_NOT}" + "{border-radius:22px !important;}\n"
            + ",".join(f"X {t}{_S1_NOT}" for t in _G_INNER_ON) + "{background:rgba(var(--ho-rgb),.16) !important;color:#fff !important;font-weight:700 !important;}\n"
            + ",".join(f"X {t}:is(:hover,:focus-visible){_S1_NOT}" for t in _G_OUTER if t != "#nav .nav-group-label") + "{box-shadow:" + S1_RIM_HOVER + " !important;}\n"
            + "X #sol-ctl .sol-opt.on" + _S1_NOT + ",X #sol-ctl #sol-motion.on" + _S1_NOT + "{background:linear-gradient(rgba(var(--ho-rgb),.26),rgba(var(--ho-rgb),.26))," + S1_PLATE + " !important;color:var(--ho-ac) !important;}\n"
            + "X #nav .nav-btn:is(.active,.on)" + _S1_NOT + "{background:linear-gradient(rgba(var(--ho-rgb),.26),rgba(var(--ho-rgb),.26))," + S1_PLATE + " !important;}\n"
            # the chips' plate is denser than the other controls' (cards scroll under the clear bars: no text on text; Board L-1123 chip backdrop)
            + "X #nav .nav-btn" + _S1_NOT + ",X #nav .nav-btn:is(.active,.on)" + _S1_NOT + "{background-color:rgba(var(--ho-bgrgb),.96) !important;}\n"
            # the title tab (Luke B-1118-GLASSCHROME: "the title tab"): the same S1 plate as a full pill, 6px off the top edge (a margin: its width and the row below do not move); the clef and wordmark stay as they are
            + f"@media (min-width:641px){{X:not(.mobile) #title-bar #title-text{_S1_NOT}" + "{border-radius:999px !important;margin-top:6px !important;background:" + S1_BG_SOLID + " !important;box-shadow:" + S1_RIM + " !important;" + S1_BLUR + "}}\n"
            + f"X.pmin #nav .title{_S1_NOT}" + "{border-radius:999px !important;margin-top:6px !important;background:" + S1_BG_SOLID + " !important;box-shadow:" + S1_RIM + " !important;" + S1_BLUR + "}\n"
            # the phone's prev / next names (B-1121-LOOK273-R3): upright, the one foot pill takes the S1 plate (its tokens: pill radius, plate, rim, blur; the strip is 44-52pt tall);
            # on its side each name's own label (the left one a square box, the right bare text) is an S1 pill inside its 44pt-tall touch row, which is not resized
            + "X.pmin.pmin{--nb-r:26px;--nb-g:" + S1_BG + ";--nb-bd:transparent;--nb-sh:" + S1_RIM + ";--nb-bf:blur(14px) saturate(1.5);}\n"
            # (round 5, Luke: "text is not centered on each side respectively"): upright, the foot pill is TWO EQUAL HALVES and each name (chevron + text together) sits in the middle of its half, an
            # over-long name cut with an ellipsis and still centred; on its side the whole 44pt control is the pill (it starts clear of the corner control, as its old padding did) and its name is centred in it
            + "X.pmin.mobile:not(.sh-landscape) #timeline-label-bar :is(#tlb-prev,#tlb-next)" + _S1_NOT + "{flex:1 1 0 !important;width:auto !important;justify-content:center !important;text-align:center !important;padding:0 10px !important;}\n"
            + "X.pmin.mobile.sh-landscape #timeline-label-bar :is(#tlb-prev,#tlb-next)" + _S1_NOT + "{flex:1 1 0 !important;align-self:center !important;height:44px !important;box-sizing:border-box !important;justify-content:center !important;text-align:center !important;"
            "padding:0 14px !important;border:1px solid transparent !important;border-radius:999px !important;background:" + S1_BG + " !important;box-shadow:" + S1_RIM + " !important;" + S1_BLUR + "color:var(--ho-tx) !important;}\n"
            + "X.pmin.mobile.sh-landscape #timeline-label-bar #tlb-prev" + _S1_NOT + "{margin-left:62px !important;margin-right:6px !important;}\n"
            + "X.pmin.mobile.sh-landscape #timeline-label-bar #tlb-next" + _S1_NOT + "{margin-right:84px !important;margin-left:6px !important;}\n"
            + "X.pmin.mobile :is(#tlb-prev,#tlb-next) :is(.wrap-pill,.nb-t)" + _S1_NOT + "{flex:0 1 auto !important;min-width:0 !important;background:none !important;border:0 !important;box-shadow:none !important;padding:0 !important;border-radius:0 !important;color:var(--ho-tx) !important;}\n"
            + "X.pmin.mobile #timeline-label-bar :is(#tlb-prev,#tlb-next) :is(.wrap-pill,.nb-t)" + _S1_NOT + "{display:block !important;-webkit-box-orient:horizontal !important;-webkit-line-clamp:unset !important;line-height:1.2 !important;white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;}\n"   # (round 6: one line each, always, on both sides)
            + "X.pmin.mobile.sh-landscape :is(#tlb-prev,#tlb-next) :is(.wrap-pill,.nb-t)" + _S1_NOT + "{display:block !important;white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;}\n"
            # a keyboard user sees a ring, a mouse click never leaves one
            + ",".join(f"X {t}:focus:not(:focus-visible){_S1_NOT}" for t in _G_OUTER) + "{outline:none !important;}\n"
            + ",".join(f"X {t}:focus-visible{_S1_NOT}" for t in _G_OUTER) + "{outline:2px solid var(--ho-ac) !important;outline-offset:2px !important;}\n")

# v1.9.265 (Luke L-1119-DIVIDERS-YES, Art's mock notes-art/unit-dividers/): Holo glass on the unit dividers: the desktop unit name plate and numeral, the 6px glass divider tube, the
# phone Whole view's unit boxes (20px in) and the title plate's glass tab. Holo only (Classic, Retro and ink print are untouched: the sheet is inside @media screen and scoped to X). The
# desktop unit name plate sits 20px in from the left edge (the engine's inline 9px is overridden), as the numeral does on the right.
UNIT_GLASS_CSS = r"""
  X{--uc:rgb(var(--ho-rgb))}
  X #world :is(.phase-label-float,.phase-numeral):not(#_):not(#__):not(#___){
 --uc:color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 100%,transparent);
 border-radius:999px !important;border:1.5px solid color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 80%,transparent) !important;
 background:radial-gradient(circle at 30% 20%,rgba(255,255,255,.14),transparent 55%),linear-gradient(color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 20%,transparent),color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 20%,transparent)),rgba(var(--ho-bgrgb),.86) !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 14px color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 30%,transparent),0 0 16px color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 38%,transparent) !important;
 -webkit-backdrop-filter:blur(14px) saturate(1.5) !important;backdrop-filter:blur(14px) saturate(1.5) !important;}
  X #world .phase-numeral:not(#_):not(#__){min-width:64px;box-sizing:border-box;text-align:center;justify-content:center;}
  X #world .unit-bar:not(#_)::before{left:calc(20px / var(--alto-zoom,.8) - 20px + var(--xl,0px)) !important;right:48px !important;height:6px !important;margin-top:-3px;border-radius:999px;
 background:linear-gradient(rgba(255,255,255,.4),rgba(255,255,255,.4)) center/100% 1px no-repeat,linear-gradient(90deg,color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 80%,transparent),color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 26%,transparent) 30%,color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 26%,transparent) 70%,color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 80%,transparent)) !important;
 box-shadow:0 0 12px color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 35%,transparent);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);}
  X #world .unit-bar:not(#_) .unit-dots{filter:drop-shadow(0 0 4px color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 70%,transparent)) !important;}
  X #world .unit-bar:not(#_) .unit-dots .ud-sheen{display:none !important;}
  X #world .unit-bar:not(#_) .unit-dots .ud-base :is(circle,rect){fill:rgba(var(--ho-bgrgb),.92) !important;stroke:color-mix(in srgb,var(--unit-color,rgb(var(--ho-rgb))) 90%,white) !important;stroke-width:1.6 !important;}
  X:not(.mobile) #title-bar #title-text:not(#_):not(#__):not(#___){
 border:0 !important;border-radius:0 0 20px 20px !important;
 background:radial-gradient(circle at 32% 0%,rgba(255,255,255,.14),transparent 60%),rgb(var(--ho-bgrgb)) !important;
 box-shadow:inset 0 -1px 0 rgba(255,255,255,.3),inset 0 0 14px rgba(var(--ho-rgb),.16),0 8px 16px -4px rgba(var(--ho-rgb),.30) !important;
 -webkit-backdrop-filter:blur(14px) saturate(1.5) !important;backdrop-filter:blur(14px) saturate(1.5) !important;}
  X.pmin #nav .title:not(#_):not(#__):not(#___){position:absolute;left:50%;top:0;transform:translateX(-50%);width:auto;max-width:calc(100% - 150px);box-sizing:border-box;height:34px;line-height:31px;padding:0 22px !important;margin:0 !important;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;text-align:center;
 border:0 !important;border-radius:0 0 20px 20px !important;
 background:radial-gradient(circle at 32% 0%,rgba(255,255,255,.14),transparent 60%),rgb(var(--ho-bgrgb)) !important;
 box-shadow:inset 0 -1px 0 rgba(255,255,255,.3),inset 0 0 14px rgba(var(--ho-rgb),.16),0 8px 16px -4px rgba(var(--ho-rgb),.30) !important;
 -webkit-backdrop-filter:blur(14px) saturate(1.5) !important;backdrop-filter:blur(14px) saturate(1.5) !important;}
  /* one title rule in every look (phone audit B6/B7/B13): one line, else two, else an ellipsis; never under the clef, the Back button or the wordmark */
  X.pmin #nav .title.ttl-2:not(#_):not(#__):not(#___){height:auto;min-height:34px;line-height:1.2;padding:5px 22px 7px !important;white-space:normal;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;align-self:auto;font-size:12.5px;border-radius:0 0 18px 18px !important;}
  X.pmin.detail-open #nav .title:not(#_):not(#__):not(#___){max-width:calc(100% - 190px);}
  X.pmin .ix-tile:not(#_):not(#__):not(#___){--uu:var(--uc,rgb(var(--ho-rgb)));margin-inline:4px;border-radius:22px !important;
 border:1.5px solid color-mix(in srgb,var(--uu) 80%,transparent) !important;
 background:radial-gradient(circle at 30% 0%,rgba(255,255,255,.12),transparent 50%),linear-gradient(color-mix(in srgb,var(--uu) 12%,transparent),color-mix(in srgb,var(--uu) 12%,transparent)),rgba(var(--ho-bgrgb),.86) !important;
 box-shadow:inset 0 1px 0 rgba(255,255,255,.3),inset 0 0 14px color-mix(in srgb,var(--uu) 22%,transparent),0 0 16px color-mix(in srgb,var(--uu) 32%,transparent) !important;
 -webkit-backdrop-filter:blur(14px) saturate(1.5);backdrop-filter:blur(14px) saturate(1.5);}
  X.pmin .ix-hd .ix-num:not(#_):not(#__){min-width:34px;box-sizing:border-box;padding:3px 8px;text-align:center;border-radius:999px;
 background:linear-gradient(color-mix(in srgb,var(--uc,rgb(var(--ho-rgb))) 30%,transparent),color-mix(in srgb,var(--uc,rgb(var(--ho-rgb))) 30%,transparent)),rgba(var(--ho-bgrgb),.86);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.3),0 0 10px color-mix(in srgb,var(--uc,rgb(var(--ho-rgb))) 35%,transparent);border:1px solid color-mix(in srgb,var(--uc,rgb(var(--ho-rgb))) 80%,transparent);}
  X:not(.mobile) #world .phase-label-float:not(#_):not(#__):not(#___){left:calc(20px / var(--alto-zoom,.8)) !important;}
  
"""

_UNIT_CSS = "".join(f"  X #wpal-root .wu{i}:not(#_){{--u:var(--ho-u{i});}}\n" for i in range(12))


def _chunks(css: str) -> list[str]:
    """Rules of an already comment-free sheet: a new one begins at each line indented by exactly two spaces."""
    out: list[str] = []
    for ln in css.split("\n"):
        if _re.match(r"^  \S", ln) or not out:
            out.append(ln)
        else:
            out[-1] += "\n" + ln
    return out


_DROP = ("#sk-", "visibility:hidden", "#mode-toggle", "--rt-g:", "#wpal-root .wu")


def ink(css: str) -> str:
    """Retro's rules, re-inked in the tokens: no frame, cartouche, forced dark theme or poster lettering; gold, black, cream and navy are
    the tokens (the plate under a gold fill carries the `on` text)."""
    css = _re.sub(r"/\*.*?\*/", "", css, flags=_re.S)
    css = "\n".join(c for c in _chunks(css) if not any(d in c for d in _DROP))
    css = _re.sub(r"(background:#d9ae55(?: !important)?;\s*color:)#000", r"\1var(--ho-on)", css)
    css = _re.sub(r"(background:#f0c15e(?: !important)?;\s*color:)#000", r"\1var(--ho-on)", css)
    css = css.replace("rgba(217,174,85,", "rgba(var(--ho-rgb),").replace("rgba(3,4,7,", "rgba(var(--ho-sfrgb),").replace("rgba(0,0,0,", "rgba(var(--ho-bgrgb),")
    # (sim1113 #3) #f6d98a, Retro's brighter gold for a focused search field's rim, was never re-inked: Holo's focused field kept a gold inner line inside its teal ring
    for a, b in (("#f6d98a", "var(--ho-ac)"), ("#f0c15e", "var(--ho-ac2)"), ("#d9ae55", "var(--ho-ac)"), ("#efe6cf", "var(--ho-tx)"), ("#b9b2a0", "var(--ho-mu)"), ("#7f9cc4", "var(--ho-mu)"),
                 ("#0a1b34", "var(--ho-sf2)"), ("#e3dccb", "var(--ho-tx)")):
        css = css.replace(a, b)
    css = _re.sub(r"#(?:030407|05070a|05070b|06080c|070a0f|090c11|0b0d12|0d1016)(?![0-9a-fA-F])", "var(--ho-sf)", css)
    css = _re.sub(r"#000(?![0-9a-fA-F])", "var(--ho-bg)", css)
    css = css.replace("sepia(1) saturate(2) hue-rotate(-8deg) brightness(.85)", "grayscale(1) sepia(1) hue-rotate(125deg) saturate(3)")
    css = _re.sub(r"font-family:[^;}]*(;|(?=}))", "", css)
    css = _re.sub(r"letter-spacing:(\.\d+)em", lambda m: "letter-spacing:" + ("%.2f" % min(float(m.group(1)), .12)).lstrip("0") + "em", css)
    return css


DEADLINES_HOLO_CSS = r"""
  X .dl-box{--dl-pw:12.5em;border:1px solid rgba(var(--ho-rgb),.85);border-radius:0;background:rgba(var(--ho-rgb),.07);
    box-shadow:var(--ho-glow),inset 0 0 28px rgba(var(--ho-rgb),.12);}
  X .dl-row + .dl-row{border-top:1px solid rgba(var(--ho-rgb),.3);}
  X .dl-per{color:var(--ho-ac);font-weight:300;letter-spacing:.04em;text-shadow:var(--ho-glow);}
  X .dl-what{letter-spacing:.14em;text-transform:uppercase;font-weight:500;font-size:1em;color:var(--ho-ac2);}
  X .dl-q{border-left-color:rgba(var(--ho-rgb),.6);}
  X .dl-cite{color:var(--ho-ac2);letter-spacing:.2em;}
"""


def atlas_cards(css: str) -> str:
    """The board's card rules (`#world .node...`: plate, rim, glow, type, chips, the chosen card) said again for the card the Memory Atlas enlarges
    (`#wpal-root .wp-enl .node...`, palace_world.py borrows the board's own card), so the map's card wears exactly what the board's does. A System's
    round planets and the phase rows are not part of it."""
    css = _re.sub(r"/\*.*?\*/", "", css, flags=_re.S)
    rows = [c for c in _chunks(css) if "#world .node" in c.split("{")[0] and "phase" not in c.split("{")[0] and "solar" not in c.split("{")[0]]
    return "\n".join(rows).replace(":where(:not(.sk-retro))", "").replace("#world .node", ":is(#wpal-root .wp-enl,#bldg-root .bl-enl) .node")   # (retro.py keeps its card plates off the System's Retro poster, html.sk-retro; an Atlas has none; the Blueprint enlarges the same way)


def css() -> str:
    """Every format's Holographic rules, as the hosted script adds them."""
    base = ink(_rt.CHROME_CSS + _rt.BOARD_CSS + _rt.FORMAT_CSS + _rt.HOME_CSS)   # (HOME_CSS: the homepage, home_look.py)
    board = base + "\n" + HOLO_CSS
    body = board + DEADLINES_HOLO_CSS + PROJ_CSS + FORMAT_CSS + atlas_cards(board) + _UNIT_CSS + S1_CSS + UNIT_GLASS_CSS + G273_CSS
    sel = "html.alto-holo"
    toks = (f"  {sel}:not(#_){{color-scheme:light;{_vars(TOKENS['light'], UNITS['light'])}}}\n"
            f"  :is({sel}.dark,{sel}.alto-stars.sk-real):not(#_){{color-scheme:dark;{_vars(TOKENS['dark'], UNITS['dark'])}}}\n")   # (the Star chart's sky is space in both themes)
    return "@media screen{\n" + _rt._slim(toks + _rt.scoped(body, sel)) + "\n}"   # (the animated backgrounds' rules ride in the script's data and go in only with a layer: holo_anim.py)


JS = r"""(function(){
if(window._altoHolo) return;
var r=document.documentElement, CSS=__CSS__, BGS=__BGS__, st=null;
HOMEB
ROWPLATE
// the homepage's Projector (PROJ_CSS): each plate's flat symbol is kept (hidden) and three clones turn in its place. A computer's page only: a phone's tiles stay as they are.
var PN={timeline:'Timeline',lanes:'Timeline · Horizontal',outline:'Outline',system:'System',palace:'Memory Map',building:'Memory Blueprint',world:'Memory Atlas'}, MAXT=40, pmo=null, praf=0, pio=null, rz=0;
function pel(c,t){ var e=document.createElement(t||'div'); if(c) e.className=c; return e; }
function desk(){ return !r.classList.contains('mobile') && window.innerWidth>640; }   // (the home page's phone layout is the media query's, 640 and under)
function phone(){ return Math.min(screen.width,screen.height)<=500; }   // (a phone, either way up: no moving projector)
function plive(){ return r.classList.contains('alto-holo') && r.classList.contains('alto-home') && desk() && !phone(); }
function pun(t){
  var em=t.querySelector('.tile-emblem');
  [].slice.call(t.querySelectorAll('.hp-scan')).forEach(function(n){ n.remove(); });
  if(em){ [].slice.call(em.querySelectorAll('.hp-stage,.hp-tip')).forEach(function(n){ n.remove(); });
    if(em.classList.contains('hp-on')){ em.classList.remove('hp-on'); ['role','aria-label','tabindex'].forEach(function(a){ em.removeAttribute(a); }); em.setAttribute('aria-hidden','true'); if(!em.getAttribute('class')) em.removeAttribute('class'); } }
  t.classList.remove('hp','hp-still','hp-off'); t.style.removeProperty('--hp-i'); if(!t.getAttribute('style')) t.removeAttribute('style'); if(!t.getAttribute('class')) t.removeAttribute('class');
}
function proj(){
  if(!plive()) return;
  [].forEach.call(document.querySelectorAll('.course-tile:not(.new-tile)'), function(t,i){
    var em=t.querySelector('.tile-emblem'), name=PN[t.getAttribute('data-fmt')];
    if(!em||!name||!t.querySelector('.t-main')) return;
    var still=i>=MAXT;
    if(em.classList.contains('hp-on')){ t.classList.toggle('hp-still',still); return; }
    var svg=null; for(var c=em.firstChild;c;c=c.nextSibling){ if(c.nodeName.toLowerCase()==='svg'){ svg=c; break; } }
    if(!svg) return;
    var stage=pel('hp-stage'), spin=pel('hp-spin'), base=pel('hp-base'), scan=pel('hp-scan'), tip=pel('hp-tip'); stage.setAttribute('aria-hidden','true'); scan.setAttribute('aria-hidden','true');
    ['hp-l1','hp-l4','hp-l5','hp-l2','hp-l6','hp-l7','hp-l3'].forEach(function(k){ var s=svg.cloneNode(true); s.setAttribute('class','hp-l '+k); s.setAttribute('aria-hidden','true'); spin.appendChild(s); });
    base.appendChild(pel('','i')); base.appendChild(pel('','i')); scan.appendChild(pel('','i'));
    for(var z=-12;z<=6;z+=2){ var rm=pel('hp-rim'); rm.style.transform='translateZ('+z+'px)'; rm.setAttribute('aria-hidden','true'); spin.appendChild(rm); } stage.appendChild(pel('hp-beam')); stage.appendChild(spin); var edge=pel('hp-edge'); edge.setAttribute('aria-hidden','true'); stage.appendChild(edge); stage.appendChild(base);
    tip.textContent=name; tip.setAttribute('aria-hidden','true');
    em.insertBefore(stage, em.firstChild); em.appendChild(tip);
    em.classList.add('hp-on'); em.setAttribute('role','img'); em.setAttribute('aria-label',name); em.setAttribute('tabindex','0'); em.setAttribute('aria-hidden','false');
    t.appendChild(scan); t.classList.add('hp'); t.classList.toggle('hp-still',still); t.style.setProperty('--hp-i', i);
    if(pio) pio.observe(t);
  });
}
function pwatch(){
  if(!pio && typeof IntersectionObserver==='function'){
    pio=new IntersectionObserver(function(es){ es.forEach(function(e){ e.target.classList.toggle('hp-off', !e.isIntersecting); }); }, {rootMargin:'80px'});
    [].forEach.call(document.querySelectorAll('.course-tile.hp'), function(t){ pio.observe(t); });
  }
  if(!pmo && typeof MutationObserver==='function'){
    pmo=new MutationObserver(function(){ if(praf) return; praf=requestAnimationFrame(function(){ praf=0; proj(); }); });
    pmo.observe(r,{childList:true,subtree:true});
  }
}
function punwatch(){ if(pmo){ pmo.disconnect(); pmo=null; } if(pio){ pio.disconnect(); pio=null; } }
// dark only, on a computer and a phone: html.dark is held on while the style is, the reader's own theme comes back with it off
var hd={was:null,mo:null};
function hdark(on){
  if(on){ if(hd.was==null) hd.was=r.classList.contains('dark'); r.classList.add('dark');
    if(!hd.mo && typeof MutationObserver==='function'){ hd.mo=new MutationObserver(function(){ if(hd.was!=null && !r.classList.contains('dark')) r.classList.add('dark'); }); hd.mo.observe(r,{attributes:true,attributeFilter:['class']}); } }
  else if(hd.was!=null){ var w=hd.was; hd.was=null; if(!w && !r.classList.contains('alto-retro')) r.classList.remove('dark'); }
  if(window._altoAlignInfo) setTimeout(window._altoAlignInfo, 0);
}
function hsync(){
  if(!r.classList.contains('alto-holo')) return;
  hdark(1);   // dark on every screen, a phone's too (2026-11-13); the saved light/dark choice is left as it is, for Classic
  var H=window._altoRetroHome;
  if(r.classList.contains('alto-home')){ if(H) H.on(); }   // (the plate's markup on a phone too: the skin's padding and grid are written for it)
  else if(H && !r.classList.contains('alto-retro')) H.off();
  if(plive()){ pwatch(); proj(); }
  else { punwatch(); [].forEach.call(document.querySelectorAll('.course-tile'), pun); }
}
function hoff(){
  hdark(0); punwatch(); [].forEach.call(document.querySelectorAll('.course-tile'), pun); r.classList.remove('hp-hid');
  if(window._altoRetroHome && !r.classList.contains('alto-retro')) window._altoRetroHome.off();
}
document.addEventListener('visibilitychange', function(){ if(r.classList.contains('alto-holo')) r.classList.toggle('hp-hid', document.hidden); });
window.addEventListener('resize', function(){ if(rz) return; rz=setTimeout(function(){ rz=0; hsync(); hasync(); }, 150); });
function redraw(){ try{ if(typeof window.drawLines==='function') window.drawLines(); if(typeof window.redrawConnections==='function') window.redrawConnections(); window.dispatchEvent(new Event('resize')); }catch(e){} }   // (the lines break at a divider by the style: vSegWithGaps)
// the style's own backgrounds (holo_backgrounds.py): in the picker's catalog only while Holographic is on; a page set to one of them
// paints it when the style comes on and goes back to no background when it goes off (the choice itself is kept)
function sec(){ var U=(window._altoBg||{}).ui; if(!U||!U.body) return null; return [].filter.call(U.body.querySelectorAll('.bg-sec'), function(s){ var h=s.querySelector('.bg-h'); return h && h.textContent==='Holographic'; })[0]||null; }
function bgs(on){
  var B=window._altoBg; if(!B||!B.C) return; var cur=B.read();
  Object.keys(BGS).forEach(function(id){ if(on) B.C[id]=BGS[id]; else delete B.C[id]; });
  if(cur in BGS) B.apply(cur);
  var U=B.ui, s=sec();
  if(!on){ if(s) s.parentNode.removeChild(s); return; }
  if(!U||!U.body||s) return;
  s=U.mk('div','bg-sec'); s.appendChild(U.mk('div','bg-h','Holographic')); var g=U.mk('div','bg-grid');
  Object.keys(BGS).forEach(function(id){ g.appendChild(U.tile(id, BGS[id])); }); s.appendChild(g);
  var at=document.getElementById('bg-yours'); if(!at){ var all=U.body.querySelectorAll('.bg-sec'); at=all[all.length>1 ? 2 : 0]||null; }
  U.body.insertBefore(s, at); if(U.mark) U.mark();
}
ANIMJS
function on(){
  if(!st){ st=document.createElement('style'); st.id='alto-holo-css'; st.textContent=CSS; }
  if(!st.parentNode) (document.head||r).appendChild(st);
  r.classList.add('alto-holo'); bgs(true); redraw(); hsync(); hawatch(true); hasync();
}
function off(){ if(!r.classList.contains('alto-holo')) return; r.classList.remove('alto-holo'); hoff(); bgs(false); redraw(); hawatch(false); hasync(); }
window._altoHolo={on:on, off:off};
})();"""
JS = JS.replace("window._altoHolo={on:on, off:off};", _ht.JS + "window._altoHolo={on:on, off:off};", 1)   # (the wordmark's trace of light: holo_trace.py)

ASSET = _rt._slim(JS.replace("ANIMJS", _ha.JS.replace("__HA__", _ha.client())).replace("HOMEB", _rt.HOME_B_JS).replace("ROWPLATE", _rt.ROWPLATE_JS).replace("__CSS__", _json.dumps(css())).replace("__BGS__", _json.dumps(_hb.client_entries(), separators=(",", ":"))))
V = _hashlib.sha256(ASSET.encode("utf-8")).hexdigest()[:10]
PATH = f"/{FOLDER}/alto-holo-{V}.js"
GUARD = "_altoHolo"


def holo_asset() -> tuple[str, str]:
    """(file name under /holo/, the script) for the site (palace_assets.ASSETS)."""
    return PATH.rsplit("/", 1)[1], ASSET


def _lum(h: str) -> float:
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a: str, b: str) -> float:
    """WCAG 2.x contrast ratio of two #rrggbb colours."""
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + .05) / (lb + .05)
