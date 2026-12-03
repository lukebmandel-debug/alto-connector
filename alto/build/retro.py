"""Retro: the Star chart's Retro style (solar_stars.RETRO_CSS, Luke's Voyager poster and Foundation's Empire) as a style
of every format (Luke, 2026-10-22: "add retro style to timeline (vertical/horizontal), outline, and mind palace (world,
city, and building) in blueprint mode (not fpv)").

One look for the family: poster black with gold linework, the art-deco frame and its corners, spaced capitals, gold
accents, Alto's marks in gold. Each format keeps its own layout; only how it is drawn changes (Luke: "Everything but
same general structure that is unique to that format").

How it is carried. A page holds only the switch's hook (HEAD_JS, inside the background head script): the choice,
Classic or Retro, kept per timeline in the browser like the Star chart's styles (`alto-hl-{tid}-style`), and, when it
is Retro, a synchronous request for the hosted script (/retro/alto-retro-<hash>.js, palace_assets.ASSETS) that adds the
rules below and the frame. A Classic page never fetches it; a page whose file is missing (an exported copy) stays
Classic. The switch itself is drawn in the Background picker by the hosted /alto-bglib.js (backgrounds_import.py),
which the picker already loads, so the page carries no switch either. The System format keeps its own three styles
(solar_draw.py); the frame, the gold marks, the wordmark and the palette below are shared with them.

A format that is added later (the world-map palace) adopts Retro by adding its rules to FORMAT_CSS: html.alto-retro is
on <html>, the engine's dark tokens are in force (Retro wears the dark theme), and #sk-frame / #sk-mark are drawn for it.
"""
from __future__ import annotations

import hashlib as _hashlib
import json as _json
import re as _re

from . import retro_backgrounds as _rb

FOLDER = "retro"

# the palette and the lettering (the Star chart's Retro uses the same)
GOLD = "#d9ae55"
GOLD_HI = "#f0c15e"
CREAM = "#efe6cf"
NAVY = "#0a1b34"
FONT = '"Avenir Next","Futura","Century Gothic","Helvetica Neue",system-ui,sans-serif'

# ── shared with the Star chart (solar_stars.RETRO_CSS splices these in; `X ` is the style's own selector) ──
FRAME_CSS = r"""  /* the frame round the whole page (Luke, 2026-10-22: "for the two top corners, they should be above the Alto logo", "bottom
     corner caps … should actually be at the bottom corner"): its corners in the window's four corners, clear of the marks and controls */
  X #sk-frame{display:block;position:fixed;pointer-events:none;z-index:299;left:0;right:0;top:0;height:0;}
  /* (sim1113 #1) only as tall as its rule (its <b> hangs from the top): a fixed layer over the content down to the screen's foot is what Safari keys its toolbar's
     flat tint on. The homepage on its side has it fixed (no runway there), and turned upright Safari kept a flat black band behind its toolbar over the list */
  /* (Luke 2026-11-12, Art option D: no frame round the page, only one plain gold line, faded at both ends, under the title (Luke: no diamond); the rule is lowered to clear the title,
     and on the homepage it is a plain rule under the HOME tab) */
  X #sk-frame b{position:absolute;left:50%;top:40px;width:min(46vw,520px);height:1.5px;transform:translateX(-50%);background:linear-gradient(90deg,transparent,#d9ae55 14%,#d9ae55 86%,transparent);opacity:.7;}
  @media (max-height:500px) and (orientation:landscape){ X #sk-frame b:not(#_){top:38px;} }
  X:not(.mobile):not(.alto-home) :is(#account-btn,#pal-ctl):not(#_){bottom:var(--alto-row-b,24px) !important;}   /* (the left bottom row rides the right row's baseline; not the homepage, whose account toggle shares the 24px baseline of the other home toggles) */
"""
BRAND_CSS = r"""  /* Alto's own marks in Retro: the glyph and the wordmark in the Empire's gold (Retro only) */
  X svg:is(.brand-mark,.brand-word) [fill^="url"],X svg:is(.brand-mark,.brand-word) .alto-word{fill:#d9ae55 !important;}
  X svg:is(.brand-mark,.brand-word) [stroke^="url"],X svg.brand-mark .alto-head{stroke:#d9ae55 !important;}
  X svg:is(.brand-mark,.brand-word){filter:drop-shadow(0 0 6px rgba(217,174,85,.35));}
  /* a Retro ground behind the bar (alto-bg-h; Luke 2026-11-30): the frame's rule and corner fan pass under the clef and the wordmark, so each keeps a black halo (no gold line through a glyph) */
  html.alto-retro.alto-bg-h svg:is(.brand-mark,.brand-word):not(#_){filter:drop-shadow(0 0 2px #000) drop-shadow(0 0 4px #000) drop-shadow(0 0 7px #000) drop-shadow(0 0 6px rgba(217,174,85,.25));}
"""
WORDMARK_CSS = r"""  X #sk-mark{display:block;position:fixed;left:50%;transform:translateX(-50%);bottom:78px;z-index:300;pointer-events:none;color:#efe6cf;font-size:20px;font-weight:300;letter-spacing:.62em;opacity:.95;white-space:nowrap;}
  X #sk-mark::before,X #sk-mark::after{content:'';display:inline-block;width:64px;height:1.5px;margin:0 22px 6px;background:#d9ae55;vertical-align:middle;}
"""
FRAME_HTML = "<b></b>"

# ── the chrome round every Retro page, shared with the System's Retro (solar_stars.RETRO_CSS splices it in with scoped()): Retro is a
# dark look, so these are the dark tokens and the dark drawing of the bars, chips, controls, panels and detail pages whatever the theme
# toggle says (DARK_JS keeps html.dark on while Retro is), screen only (a page prints in the engine's own black on white) ──
CHROME_CSS = r"""
  X:not(#_){color-scheme:dark;--rt-g:#d9ae55;--rt-gh:#f0c15e;--rt-c:#efe6cf;--rt-ink:#b9b2a0;--rt-line:rgba(217,174,85,.5);--rt-f:FONT;
    --bg:#000;--surface:#05070b;--border:rgba(217,174,85,.32);--text:#efe6cf;--muted:#b9b2a0;--accent:#d9ae55;
    --card-glass-bg:#05070b;--card-desc-color:#b9b2a0;--panel-glass-bg:rgba(3,4,7,.97);--chip-glass-bg:#000;--chip-plate:#000;
    --nav-bg:rgba(0,0,0,.96);--nav-bar-bg:rgba(0,0,0,.96);--legend-bg:rgba(0,0,0,.94);--header-glass-bg:transparent;--page-glass-tint:transparent;
    --glass-slab-bg:none;--glass-slab-border:transparent;--glass-slab-shadow:none;--glass-sheen:transparent;}
  X body:has(#detail-page.visible) :is(#sk-mark,#sk-frame),X.detail-open :is(#sk-mark,#sk-frame){display:none !important;}
  X #mode-toggle{display:none !important;}   /* (Retro is always dark: DARK_JS; info and search close up into its place, engine_patches alignInfo) */
  /* the bars: the name in poster letters, the chips cut square and rimmed in gold */
  X #title-text:not(#_){color:#efe6cf !important;font-family:var(--rt-f) !important;font-weight:300 !important;text-transform:uppercase;letter-spacing:.5em;font-size:15px;}
  X :is(#title-text,.nav-group-label){box-shadow:none !important;background:transparent !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* the name: a black plate in a gold rim hung from the top edge, the same as the corner toggles (Luke, 2026-11-11: "the top label tab is too strong, make it the same
opacity as toggles"; was a solid gold plate with cut feet, 2026-11-05 "1, B"), the format symbol in the light ink beside it (title_tab.py).
     Shown where the name shows: the homepage, a detail page, a narrow window (the crown on the board carries it otherwise) */
  @media (min-width:641px){
  X:not(.mobile) #title-bar #title-text:not(#_){--tt-pt:10px;--tt-i:var(--tt-syd) !important;background:#000 !important;color:#d9ae55 !important;border:0 !important;border-radius:0 !important;
    box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;font-weight:500 !important;font-size:14px;letter-spacing:.3em;text-transform:uppercase;translate:0 calc(3px / var(--alto-zoom,.8));
    clip-path:none;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X:not(.mobile) #title-bar #title-text:not(#_){box-shadow:none !important;border:1.5px solid #d9ae55 !important;border-top-width:0 !important;}
  }
  X .cb-arrow{border-radius:0;background:#000;color:#d9ae55;border-color:#d9ae55;}
  X.alto-bg-h.chipline:not(.detail-open):not(.mobile) #nav:not(#_):not(#__):not(#___){left:calc(var(--rt-kx,2.2%) + 6px) !important;right:calc(var(--rt-kx,2.2%) + 6px) !important;}
  X.chipline.cb-over:not(.mobile) :is(#ct-chips,.cb-arrow,#nav .nav-group-label):not(#_):not(#__):not(#___){background:rgba(0,0,0,.55) !important;-webkit-backdrop-filter:blur(10px) !important;backdrop-filter:blur(10px) !important;}
  X.chipline.cb-over:not(.mobile) #nav .nav-group-label:not(#_):not(#__):not(#___){box-shadow:none !important;}
  X #nav .nav-group-label:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;font-weight:400 !important;letter-spacing:.28em !important;
    background:#000 !important;box-shadow:0 0 0 3px #000 !important;text-shadow:none;}   /* the chip groups' names on a black pad: readable over whatever passes under them */
  X :is(#title-bar,#nav,#node-nav-bar):not(#_){background:transparent !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;border-color:transparent !important;}
  X.detail-open :is(#title-bar,#nav,#node-nav-bar):not(#_){background:#000 !important;border-bottom:1px solid rgba(217,174,85,.35) !important;}
  html.alto-retro.detail-open.alto-bg-h:not(.mobile):not(.phone-whole) :is(#title-bar,#nav,#node-nav-bar):not(#_):not(#__){background:transparent !important;}
  html.alto-retro.detail-open.alto-bg-h:not(.mobile):not(.phone-whole) :is(#nav-prev-label,#nav-next-label):not(#_):not(#__):not(#___){background:transparent !important;}   /* (the two label boxes span half the row each; the words keep their own plates, .wrap-pill) */
  html.alto-retro.detail-open.alto-bg-h:not(.mobile):not(.phone-whole) #node-nav-bar:not(#_):not(#__):not(#___)::before,html.alto-retro.detail-open.alto-bg-h:not(.mobile):not(.phone-whole) #node-nav-bar:not(#_):not(#__):not(#___)::after{background:transparent !important;}   /* (a Retro ground chosen: it runs under the bars to the window's top; the page scrolls below them, from 116px, so no text sits on text; their gold rules stay; Luke 2026-11-30) */
  X :is(#title-bar,#nav,#node-nav-bar):not(#_)::before,X :is(#title-bar,#nav,#node-nav-bar):not(#_)::after{background:transparent !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #nav .nav-btn:not(#_){background:#000 !important;color:#efe6cf !important;border:1.5px solid rgba(217,174,85,.55) !important;border-radius:0 !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.12em;font-size:10px !important;}
  X #nav .nav-btn:hover,X #nav .nav-btn.active{border-color:#d9ae55 !important;color:#d9ae55 !important;}
  X #nav .nav-btn :is(.nav-chip-count){color:#d9ae55 !important;background:transparent !important;}
  X #nav .nav-divider{background:rgba(217,174,85,.4) !important;}
  X #ct-chips{background:#000 !important;border-color:rgba(217,174,85,.6) !important;color:#d9ae55 !important;}
  /* the controls round the edges (rail, search, info, account, the format's own buttons): black, square, a gold rim */
  X :is(#tab-rail>button,#search-btn,#info-icon,#account-btn,#key-toggle,.alto-edit-pill,#timeline-return-pill,#sx-toggle):not(#_){background:#000 !important;color:#d9ae55 !important;
    border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* the edit pill's rim is an outline, not a 1px spread shadow: the page is zoomed (0.85 at 1440), the pill's width is fractional, and a sub-pixel shadow ring lost its left and right sides in WebKit (the pill sat bare at 1280-1440; outlines never paint under one device pixel) */
  X .alto-edit-pill:not(#_):not(.in-page){box-shadow:none !important;outline:1px solid rgba(217,174,85,.55) !important;outline-offset:0 !important;}
  X #tab-rail>button:not(#_){font-family:var(--rt-f) !important;letter-spacing:.18em;}
  X :is(#tab-rail>button,#search-btn,#info-icon,#account-btn,#key-toggle):hover{box-shadow:0 0 0 1px #d9ae55 !important;}
  X :is(#tab-rail>button.active,#tab-rail>button[aria-expanded=true]){background:#d9ae55 !important;color:#000 !important;}
  X #search-input{color:#efe6cf !important;font-family:var(--rt-f) !important;letter-spacing:.08em;}
  /* the big/mini search is one field with one gold rim: the hint and the expand button inside it get no frame (Luke 2026-11-12); focus brightens the field's rim */
  X #search-btn #sx-toggle:not(#_):not(#__):not(#___){background:transparent !important;border:0 !important;outline:none !important;box-shadow:none !important;}
  X #search-btn #sx-toggle:is(:hover,:focus-visible):not(#_):not(#__):not(#___){color:#f6d98a !important;}
  X #search-btn #search-input:focus-visible:not(#_){outline:none !important;box-shadow:none !important;}
  X #search-btn.expanded:focus-within:not(#_):not(#__){border-color:#f6d98a !important;box-shadow:0 0 0 1px #f6d98a !important;}
  X #search-results,X #info-content,X #bg-panel,X #ef-panel,X #notes-panel,X #summary-wrap,X .key-pop,X #share-dialog>*{background:rgba(3,4,7,.97) !important;color:#efe6cf !important;
    border:1px solid rgba(217,174,85,.45) !important;border-radius:0 !important;box-shadow:0 0 0 4px #000 !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X :is(#bg-panel,#ef-panel,#notes-panel,#summary-wrap) :is(h1,h2,h3,.bg-t,.bg-h,.ef-h){color:#d9ae55 !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.22em;font-weight:400 !important;}
  /* a detail page: the poster's black, gold rules and headings, cream text */
  X #detail-page:not(#_){background:#000 !important;color:#efe6cf !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #detail-page :is(h1,.detail-name):not(#_){color:#efe6cf !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.12em;font-weight:300 !important;}
  X #detail-page :is(h2,h3,h4,.detail-section-title,.section-title,.dp-h):not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.26em;font-weight:400 !important;border-color:rgba(217,174,85,.4) !important;}
  X #detail-page :is(p,li,td,th,dd,dt,blockquote){color:#e3dccb;}
  X #detail-page .detail-role:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;letter-spacing:.3em;}
  X #detail-page .detail-header:not(#_){border-color:rgba(217,174,85,.45) !important;}
  X #detail-page a{color:#f0c15e !important;}
  X #detail-page :is(.detail-card,.detail-section,.dp-card,section,.card,.panel,blockquote,table):not(#_){background:#030407 !important;border-color:rgba(217,174,85,.35) !important;border-radius:0 !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #detail-page :is(button,.chip,.nav-btn,.node-nav-btn):not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.55) !important;border-radius:0 !important;box-shadow:none !important;}
  X .node-nav-btn:not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.55) !important;border-radius:0 !important;font-family:var(--rt-f) !important;letter-spacing:.14em;text-transform:uppercase;}
  X :is(#nav-prev-label,#nav-next-label,#nav-prev-label .wrap-pill,#nav-next-label .wrap-pill):not(#_){background:#000 !important;color:#efe6cf !important;border-radius:0 !important;box-shadow:none !important;
    font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.12em;font-size:11px !important;}
  X :is(#nav-prev-label,#nav-next-label) .wrap-pill:not(#_){box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;}
  X #nav-label{color:#efe6cf !important;font-family:var(--rt-f) !important;letter-spacing:.3em;text-transform:uppercase;}
  X .alto-fmt-sym,X [class*="fmt-sym"],X .fmt-badge{color:#d9ae55 !important;opacity:1 !important;}   /* the format symbols keep showing, in gold */
  /* the name stands at the foot of a Retro page (the cartouche, #sk-mark), so the top keeps only the frame's crown, in the name's
     place between the clef and the wordmark (Luke, 2026-10-22: "put it where Torts -- System would be, then eliminate that in retro
     mode because we already have the title at the bottom of the page"); a detail page, a narrow window and the horizontal timeline have
     no cartouche: there the name stays and the crown goes back to the very top */
  /* (Luke, 2026-10-28: "don't try to squeeze in the title there underneath it. It kind of mushes it together": the crown stands alone, at every width and on the horizontal timeline too) */
  /* (Luke 2026-12-01: "then on retro, we can move the title back to the top, it works on homepage, so it should work in file pages the same way"): every Retro page now
     names itself as the homepage does, the name in the open-topped gold tab in the bar, the crown's rule under it; the cartouche at the foot goes */
  X #sk-mark:not(#_):not(#__){display:none !important;}
  X.alto-lanes:not(.detail-open):not(.mobile) #title-bar #title-text:not(#_):not(#__){visibility:hidden !important;}   /* (the horizontal timeline already carries its name on the crown) */
  /* the rest of a detail page (Luke, 2026-10-22: "detail pages are the worst"): its back button, the page's chips, the study blocks' buttons */
  X:not(.mobile) #desk-back:not(#_){translate:none;}   /* (Luke 2026-11-26: "the back button is not centered with everything else in that row": the clef no longer drops in Retro, so the 7.6px Back used to drop with it left Back ~7px low; it stands on the clef's centre line like Classic and Holographic) */
  X:is(.mobile,.phone-whole) #detail-back-fixed:not(#_){background:#000 !important;color:#d9ae55 !important;border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #desk-back:not(#_){font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.14em;font-size:12px;background:#000 !important;color:#d9ae55 !important;border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* the Back strip of a detail page (Back to Overview / Back to <page>; Luke 2026-11-05, "6 B"): quiet glass, no colour of its own: the black plate and gold rim of Back above, one rim round the row */
  X:not(.mobile):not(.phone-whole) #desktop-banner-row:not(#_){border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;}
  X:not(.mobile):not(.phone-whole) #desktop-banner-row > :is(.dbr-back,.dbr-prev):not(#_){font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.14em;font-size:12px;background:#000 !important;color:#d9ae55 !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X:not(.mobile):not(.phone-whole) #desktop-banner-row > :is(.dbr-back,.dbr-prev):hover:not(#_){color:#f0c15e !important;}
  X:not(.mobile):not(.phone-whole) #desktop-banner-row .dbr-arr:not(#_){top:-1px;}   /* (capitals only: the arrow's centre is the caps' centre, half a pixel higher than lower-case text's) */
  X:not(.mobile):not(.phone-whole) #desktop-banner-row > :is(.dbr-back,.dbr-prev):not([hidden]) ~ :is(.dbr-back,.dbr-prev):not([hidden]):not(#_){border-left:1px solid rgba(217,174,85,.55) !important;}
  X #detail-page .char-chip:not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.55) !important;border-radius:0 !important;box-shadow:none !important;}
  X #detail-page .ast-btn.pri:not(#_){background:#d9ae55 !important;color:#000 !important;}
  /* the controls drawn round in Classic, as deliberate squares in Retro (Luke, 2026-10-23: "things that were designed to be circular
     toggles but are square in retro, make them square properly"): the same box (so the same hit area), corners square on the control and
     on everything inside it (no round halo, knob or pill left within), a 1px gold rim, the glyph centred, gold when on; Classic stays round */
  X :is(#info-btn,#ct-chips,#m-search,.wrap-pill,#sol-tour):not(#_){border-radius:0 !important;}
  X #info-btn{--info-r-open:0px;--info-r-shut:0px;}   /* (the engine's open / shut animation writes its corners inline: these keep them square, timeline_template patchInfoExpand) */
  X #info-btn:not(#_){background:#000 !important;border:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;}   /* (its frame on the box: the icon's own was clipped by the box's overflow, so info had none) */
  X #info-btn:not(#_) #info-icon{background:transparent !important;box-shadow:none !important;}
  X #info-btn:not(.expanded):hover{box-shadow:0 0 0 1px #d9ae55 !important;}
  X #search-btn:not(#_) #search-glyph{color:#d9ae55 !important;}   /* (it was the theme's grey: the only control not in gold) */
  /* signed in: the photo fills the square frame, square (Luke: "the Google sign-in is still a circle within a square") */
  X #account-btn:not(#_) #acct-avatar-mini,X #account-btn:not(#_) #acct-avatar-mini img{border-radius:0 !important;}
  X #account-btn.signed-in:not(#_) #acct-avatar-mini{width:100% !important;height:100% !important;}
  X #account-btn.signed-in:not(#_){overflow:hidden;}
  X #ct-chips:not(#_){border:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.6) !important;}
  X :is(#notes-panel button:not(#fw-seg button),#ef-close,#bg-close,#msp-close,#minimap-close,#tutorial-close,.nt-btn):not(#_){border-radius:0 !important;background:#000 !important;color:#d9ae55 !important;
    border:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;display:inline-flex;align-items:center;justify-content:center;}
  X :is(#notes-panel button:not(#fw-seg button),#ef-close,#bg-close,#msp-close,#minimap-close,#tutorial-close,.nt-btn):not(#_):hover{box-shadow:0 0 0 1px #d9ae55 !important;}
  X :is(#notes-panel button,.nt-btn):is(.active,[aria-pressed=true]):not(#fw-seg button):not(#_){background:#d9ae55 !important;color:#000 !important;}
  /* the panel's two tabs (Notes & highlights | Freewrite, freewrite.py): one square segmented bar, the chosen half in gold */
  X #fw-seg:not(#_){border-radius:0 !important;border-color:rgba(217,174,85,.55) !important;background:#000 !important;}
  X #fw-seg button:not(#_){border-radius:0 !important;background:transparent !important;color:#b9b2a0 !important;box-shadow:none !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.04em;font-size:10.5px !important;flex:1 1 auto !important;padding-left:4px !important;padding-right:4px !important;}   /* both tabs on one line down to a 237 px panel (they share the bar by their lettering); only the narrow floor wraps */
  X #fw-seg button[aria-selected="true"]:not(#_){background:#d9ae55 !important;color:#000 !important;}
  /* the filter's chips: square tabs, gold when on */
  X .ef-chip:not(#_){border-radius:0 !important;background:#000 !important;color:#efe6cf !important;border:1.5px solid rgba(217,174,85,.5) !important;box-shadow:none !important;
    font-family:var(--rt-f) !important;letter-spacing:.06em;}
  X .ef-chip:not(#_):hover{border-color:#d9ae55 !important;}
  X .ef-chip:is(.active,[aria-pressed=true]):not(#_){background:#d9ae55 !important;color:#000 !important;border-color:#d9ae55 !important;}
  X .ef-chip .ef-line:not(#_){border-radius:0 !important;}
  /* the highlight colours: square swatches; the chosen one framed in gold (not grown) */
  X .hl-color-swatch:not(#_){border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.35) !important;}
  X .hl-color-swatch.active:not(#_){transform:none !important;box-shadow:0 0 0 2px #000,0 0 0 3px #d9ae55 !important;}
  /* a phone's search: a square field with the gold rim, no soft shadow */
  X :is(#m-search,#sol-tour):not(#_){background:#000 !important;border:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X .wrap-pill:not(#_){background:#000 !important;color:#efe6cf !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;font-family:var(--rt-f) !important;}
  /* a phone's "Back to" pill kept Classic's green (sim1112a): the style's own pill, as above */
  X #alto-back-prev:not(#_){background:#000 !important;color:#efe6cf !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;font-family:var(--rt-f) !important;}
  /* the System's tour bar (Next / Back, solar_*.py): a square bar of square buttons, Next in gold */
  X #sol-tour button:not(#_){border-radius:0 !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.12em;}
  X #sol-tour .tb-next:not(#_){background:#d9ae55 !important;color:#000 !important;}
  X #sol-tour button:not(.tb-next):not(#_):hover{box-shadow:inset 0 0 0 1px rgba(217,174,85,.7) !important;color:#d9ae55 !important;}
  /* the cards' chips (doctrine / court glyphs) wherever they stand, the System's bodies included: square, a gold rim */
  X :is(.csym-btn,.esym-btn,.tsym-btn):not(#_){border-radius:0 !important;background:#000 !important;color:#d9ae55 !important;border:0 !important;box-shadow:inset 0 0 0 1px rgba(217,174,85,.55) !important;}
"""

# ── the board of an engine page (timeline, horizontal, outline, the palaces' map and plan): the hosted layer only ──
BOARD_CSS = r"""
  /* the poster's name on an engine page: a small cartouche in the bottom row, between its controls (the Star chart keeps its own place) */
  X:not(.alto-stars) #sk-mark{bottom:28px;font-size:12px;letter-spacing:.5em;padding:9px 4px 9px 16px;background:#000;font-family:var(--rt-f);text-transform:uppercase;}
  X:not(.alto-stars) #sk-mark::before,X:not(.alto-stars) #sk-mark::after{width:40px;margin:0 16px 4px;}
  X.alto-lanes #sk-mark{display:none !important;}
  @media (max-width:900px){ X #sk-mark{display:none !important;} }   /* (a narrow window: no cartouche) */
  X.wpal-open #sk-mark{display:none !important;}   /* (the World map's Tour bar has the bottom middle) */
  X.bldg-open #sk-mark{display:none !important;}   /* (the Blueprint's dock has the bottom middle: the cartouche drew "WALK" over its zoom buttons) */                  /* (the Museum's own panels sit in the corners: the frame keeps its crown) */           /* (the horizontal timeline's step bar has the middle of that row) */                 /* Retro is one look: the poster's night, in either theme */
  /* the page: flat black, no wallpaper, no picture, no glass slab */
  X body,X #app,X #canvas{background:#000 !important;}
  X #page-bg:not(#_),X.alto-bg #page-bg:not(#_),X.alto-bg.mobile.rw #page-bg:not(#_){background:#000 !important;filter:none !important;}   /* (a saved background's own `html.alto-bg #page-bg` rule has the same weight: with .alto-bg here Retro wins whatever loads last) */
  X #page-bg::before,X #page-bg::after{display:none !important;}
  /* one of the style's own backgrounds chosen (retro_backgrounds.py): the background layer paints it again, the board lets it through; the rest of the sheet is unchanged */
  X.alto-bg-h #page-bg:not(#_):not(#__){background:var(--alto-top) !important;}
  X.alto-bg-h #page-bg:not(#_):not(#__)::before{display:block !important;position:fixed !important;left:0 !important;right:0 !important;bottom:0 !important;top:0 !important;}   /* (the window exactly, like holo_anim's: not the 40 px overhang a blurred photograph needs, nor the phone layer's taller box, which scaled the art up half again: the Deco frame is drawn 20 px in from the window's edge) */
  X.alto-bg-h :is(body,#app,#canvas):not(#_):not(#__){background:transparent !important;}
  /* the ground runs under the top bar to the window's top, the gilt frame (rules and corner fans) starts below the bar, where it was (Board B-1439): the ground alone, without the frame (--rt-gnd, retro_backgrounds.py),
     is the layer behind; the frame alone (--rt-frm: top rule, side rules, corner fans, drawn for the window below the bar) is moved down to start at --rt-hb, the bar's bottom edge, whole, not cut */
  html.alto-retro.alto-bg-h #page-bg:not(#_):not(#__)::after{display:block !important;content:'';position:fixed;left:0;right:0;top:0;bottom:0;z-index:-1;pointer-events:none;background:var(--rt-gnd) center bottom / cover no-repeat,var(--alto-top) !important;}
  html.alto-retro.alto-bg-h #page-bg:not(#_):not(#__):not(#___)::before{top:calc(var(--rt-hb) - 12px) !important;background:var(--rt-frm) 0 0 / 100% 100% no-repeat !important;}
  html.alto-retro:not(#_){--rt-hb:54px;}
  html.alto-retro.detail-open:not(#_){--rt-hb:113px;}
  @media (max-width:640px){ html.alto-retro:not(#_){--rt-hb:calc(108px + env(safe-area-inset-top,0px));} html.alto-retro.detail-open:not(#_){--rt-hb:calc(96px + env(safe-area-inset-top,0px));} }
  @media (min-width:641px) and (min-height:501px){ html.alto-retro:not(.alto-home):not(.alto-rep):not(.detail-open):not(#_){--rt-hb:83px;} }   /* (a timeline's title bar and chip row reach 83px) */
  @media (min-width:641px) and (max-height:500px){ html.alto-retro:not(#_){--rt-hb:60px;} html.alto-retro.detail-open:not(#_){--rt-hb:96px;} }
  X.alto-bg-h #bldg-root:not(#_):not(#__){background:transparent !important;}   /* (the Museum's plan sits on the scene: its black floor would hide it) */
  X #glass-slab{background:none !important;box-shadow:none !important;border-color:transparent !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* the units: no glass bars; a fine gold rule, the unit's name in spaced capitals, its numeral in thin gold */
  X:not(.alto-lanes) #world .phase-band:not(#_){background:none !important;border:0 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #world .phase-band::before,X #world .phase-band::after{display:none !important;}
  X #world :is(.unit-bar,.phase-label-float):not(#_){background:none !important;border:0 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #world .unit-bar::before{content:'';position:absolute;left:0;right:0;top:50%;height:1px;background:linear-gradient(90deg,rgba(217,174,85,.55),rgba(217,174,85,.15) 30%,rgba(217,174,85,.15) 70%,rgba(217,174,85,.55));}
  X #world :is(.phase-label,.phase-label-float .phase-label):not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;box-shadow:0 0 0 4px #000 !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;font-weight:400 !important;letter-spacing:.32em !important;text-transform:uppercase;}
  X #world .phase-label::before,X #world .phase-label::after{content:'\25C6';margin:0 .8em;font-size:.7em;vertical-align:.15em;color:#d9ae55;}
  X #world .phase-numeral:not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;box-shadow:0 0 0 4px #000 !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;font-family:"Didot","Bodoni 72","Bodoni MT",Georgia,serif !important;font-style:normal !important;font-weight:400 !important;letter-spacing:.06em;}
  X #world :is(.unit-dots,.ud-base,.ud-sheen){filter:sepia(1) saturate(2) hue-rotate(-8deg) brightness(.85);}
  /* the cards: a black plate, a fine gold rim, the unit's hue on its top edge, poster letters (not the System's Retro poster, html.sk-retro: its bodies are solar_stars.py RETRO_CSS's own discs) */
  X:where(:not(.sk-retro)) #world .node-card:not(#_){background:#05070b !important;border-radius:2px !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;filter:none !important;
    border-left-color:rgba(217,174,85,.4) !important;border-right-color:rgba(217,174,85,.4) !important;border-bottom-color:rgba(217,174,85,.4) !important;}
  X:where(:not(.sk-retro)) #world .node-card::before,X:where(:not(.sk-retro)) #world .node-card::after{display:none !important;}
  X:where(:not(.sk-retro)) #world .node:not(.dimmed):is(:hover:not([data-solar]),.sol-hov) .node-card:not(#_){border-left-color:#d9ae55 !important;border-right-color:#d9ae55 !important;border-bottom-color:#d9ae55 !important;}
  X:where(:not(.sk-retro)) #world .node-tag:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;letter-spacing:.24em !important;font-weight:400 !important;}
  X:where(:not(.sk-retro)) #world .node-title:not(#_){color:#efe6cf !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.07em;font-weight:500 !important;}
  X:where(:not(.sk-retro)) #world .node-desc:not(#_){color:#b9b2a0 !important;font-family:var(--rt-f) !important;}
  X:where(:not(.sk-retro)) #world .node-order:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;letter-spacing:.1em;}
  X:where(:not(.sk-retro)) #world .node-unit:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;letter-spacing:.22em;}
  X:where(:not(.sk-retro)) #world .node-footer :is(button,.chip,.csym-btn,.esym-btn,.tsym-btn,a):not(#_){background:#000 !important;color:#d9ae55 !important;border:0 !important;border-radius:0 !important;
    box-shadow:inset 0 0 0 1px rgba(217,174,85,.55) !important;font-family:var(--rt-f) !important;}
  X:where(:not(.sk-retro)) #world .footer-sep{background:rgba(217,174,85,.4) !important;}
  X:where(:not(.sk-retro)) #world .node.focused .node-card:not(#_){background:#0a1b34 !important;border-color:#d9ae55 !important;box-shadow:0 0 0 6px #000,0 0 0 7px rgba(217,174,85,.55) !important;}
  X:where(:not(.sk-retro)) .alto-fshadow{display:none !important;}
  /* the lines: gold linework; a line of a named kind keeps its own hue, drawn flat */
  X #river-svg path[data-edge]:not(#_){stroke-width:1.6px !important;stroke-opacity:.95 !important;filter:none !important;}
  X #river-svg path[data-edge]:is([stroke="rgb(60,64,84)"],[stroke="rgb(208,212,226)"]){stroke:#d9ae55 !important;}
  X #river-svg path[data-edge-part]{display:none;}
  X .line-tip{background:#000 !important;color:#d9ae55 !important;border:1px solid #d9ae55 !important;border-radius:0 !important;font-family:var(--rt-f) !important;letter-spacing:.06em;text-transform:uppercase;}
"""

# ── the Deadlines / Key figures box (detail_extras.DEADLINES_CSS, figures.py) in Retro: hosted, not in the page (a hosted look's rules never ride in the page) ──

def _side_clip_css() -> str:
    """The two framed grounds on a file page (Luke 2026-12-02, Civil Procedure's lanes in Retro: "apply the same border rule to moving horizontally"):
    what pans or scrolls stops at the frame's double rule on all four sides, as the homepage's list does top and bottom (HOME_CSS). A window-fixed
    layer repaints the ground and the frame exactly where #page-bg draws them, clipped to the ring outside the rules' inner line (a polygon with
    the inner box wound the other way: a hole). The frame is drawn for each framing's window (retro_backgrounds.FRAMINGS) and stretched to the
    real one, so the rule's inset is that framing's share of the width and of the frame box's height, not a fixed number of pixels. Under the
    bars, chips and corner buttons (z 99); not on a detail page, which covers the board."""
    m = _rb.FRAME_M + 6                                      # the inner rule (5 px in) and its stroke
    q = {}
    for k, ((W, H), _s, _g) in _rb.FRAMINGS.items():
        q[k] = f"--rt-kx:{m / W * 100:.4f}%;--rt-ky:{m / (H - _rb.BAR[k] + _rb.LIFT):.5f};"
    top = "calc(var(--rt-hb) - 12px + (100% - var(--rt-hb) + 12px) * var(--rt-ky))"
    bot = "calc(100% - (100% - var(--rt-hb) + 12px) * var(--rt-ky))"
    lft, rgt = "var(--rt-kx)", "calc(100% - var(--rt-kx))"
    poly = f"polygon(0 0,100% 0,100% 100%,0 100%,0 {top},{lft} {top},{lft} {bot},{rgt} {bot},{rgt} {top},{lft} {top},0 {top})"
    return (f"  html.alto-retro:not(#_){{{q['land']}}}@media (max-aspect-ratio:1/1){{html.alto-retro:not(#_){{{q['port']}}}}}"
            f"@media (min-aspect-ratio:1/1) and (max-height:500px){{html.alto-retro:not(#_){{{q['short']}}}}}\n"
            "  html.alto-retro.alto-bg-h:not(.alto-home):not(.alto-rep):not(.detail-open):not(#_)::after{content:'';display:block;position:fixed;left:0;right:0;top:0;bottom:0;z-index:99;pointer-events:none;"
            "background:var(--rt-frm) 0 calc(var(--rt-hb) - 12px) / 100% calc(100% - var(--rt-hb) + 12px) no-repeat,var(--rt-gnd) center bottom / cover no-repeat,var(--alto-top);"
            f"-webkit-clip-path:{poly};clip-path:{poly};}}\n"
            # (the lanes board starts its main line's tag 8 px off the window's edge: framed, it starts as far inside the rule)
            "  html.alto-retro.alto-bg-h.alto-lanes:not(#_):not(#__) #world:not(#_){margin-left:var(--rt-kx) !important;}\n")


BOARD_CSS += _side_clip_css()

DEADLINES_RETRO_CSS = r"""
  X .dl-box{--dl-pw:15em;border:2px solid #d9ae55;border-radius:0;background:#000;box-shadow:0 0 0 4px #000,0 0 0 5px rgba(217,174,85,.45);}
  X .dl-row + .dl-row{border-top:1px solid rgba(217,174,85,.45);}
  X .dl-per{color:#f0c15e;font-family:var(--rt-f);font-weight:400;letter-spacing:.06em;text-transform:uppercase;}
  X .dl-what{color:#efe6cf;font-family:var(--rt-f);font-weight:400;letter-spacing:.14em;text-transform:uppercase;font-size:1em;}
  X .dl-trg,X .dl-q{color:#e3dccb;}
  X .dl-q{border-left-color:rgba(217,174,85,.6);}
  X .dl-cite{color:#d9ae55;font-family:var(--rt-f);font-weight:400;letter-spacing:.2em;}
"""

# ── every engine page (timeline, horizontal, outline, the palaces' chrome and detail pages) ──
COMMON_CSS = r"""
  #sk-frame,#sk-mark{display:none;}
""" + CHROME_CSS + "  FRAME BRAND WORD\n" + BOARD_CSS

# ── each format's own drawing (its structure stays; only how it is drawn changes) ──
FORMAT_CSS = r"""
  /* focus on a branch (focus_branch.py): square, and the Exit pill's ink is dark on the accent fill (Classic's is set in JS from the accent's brightness, so this wins over it); the rules live here, not in the page */
  X :is(#af-btn,#af-exit){border-radius:0;}
  X #af-exit{color:#000 !important;}
  /* the study plan's late and done rings (study_plan.py) wear the gold like everything else */
  X{--sp-late:var(--accent);--sp-ok:var(--accent);}
  X :is(.sp-tag,#sp-sheet .sp-pill):not(#_){border-radius:0 !important;}   /* Retro's day tags are square (Art alto-art-1101-4900-a), a phone card's too */
  /* the horizontal timeline (lanes.py): the story's line a gold beam, each character's line its own hue, flat and fine */
  X #lanes-svg .ln-main-halo{stroke:#d9ae55 !important;stroke-opacity:.12 !important;stroke-width:14 !important;}
  X #lanes-svg .ln-main{stroke:#d9ae55 !important;stroke-width:4 !important;}
  X #lanes-svg .ln-br{stroke-width:1.8 !important;opacity:1 !important;}
  X #lanes-svg .ln-ring,X #lanes-svg .ln-dot,X #lanes-svg .ln-merge{fill:#000 !important;stroke:#d9ae55 !important;}
  X #lanes-svg .ln-past-band{fill:#0a1b34 !important;fill-opacity:.55 !important;stroke:#d9ae55 !important;stroke-opacity:.6 !important;stroke-dasharray:6 6;}
  X #lanes-svg :is(.ln-tick,.ln-break){stroke:#d9ae55 !important;opacity:.45 !important;}
  X #lanes-svg .ln-rule{stroke:#d9ae55 !important;opacity:.18 !important;}
  X .lu-chip b{color:#d9ae55 !important;font-family:"Didot","Bodoni 72",Georgia,serif !important;}
  X #lanes-svg .ln-ticklbl{fill:#d9ae55 !important;font-family:var(--rt-f);letter-spacing:.12em;}
  X #lanes-svg .ln-stem{stroke:#d9ae55 !important;opacity:.4 !important;}
  X .lanes-when:not(#_){color:#d9ae55 !important;background:none !important;border:0 !important;box-shadow:none !important;font-family:var(--rt-f) !important;letter-spacing:.16em;}
  X #world .phase-band:not(#_){background:none !important;box-shadow:none !important;border-color:rgba(217,174,85,.16) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X .lanes-unit:not(#_){background:none !important;box-shadow:none !important;border-color:rgba(217,174,85,.13) !important;}
  X :is(.lanes-tag,.ln-main-tag,.lanes-past,.lu-chip):not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.6) !important;border-radius:0 !important;
    box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.16em;}
  X .lanes-flag:not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;font-size:11px;text-transform:uppercase;letter-spacing:.14em;max-width:34ch;}
  X .lanes-box:not(#_){background:rgba(0,0,0,.8) !important;color:rgba(217,174,85,.85) !important;border:1px dashed rgba(217,174,85,.55) !important;border-radius:0 !important;box-shadow:none !important;
    font-family:var(--rt-f) !important;font-size:11px;text-transform:uppercase;letter-spacing:.14em;}
  X .lanes-box .lb-g svg{stroke:#d9ae55;}
  X #lanes-svg .ln-bstub{stroke:#d9ae55 !important;opacity:.55;}
  X.phone-whole .lanes-box:not(#_){font-size:11px;letter-spacing:.08em;}
  X .lanes-bchip:not(#_){background:none !important;color:rgba(217,174,85,.85) !important;border:1px dashed rgba(217,174,85,.55) !important;border-radius:0 !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.08em;}
  X .lanes-flag-n:not(#_){max-width:none !important;letter-spacing:.04em;}
  X .lanes-flaglist:not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;box-shadow:none !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.08em;}
  X .lanes-fchip:not(#_){background:none !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.08em;}
  X.phone-whole .lanes-flag:not(#_){letter-spacing:.08em;font-size:11px;max-width:19ch;}
  X #lanes-svg .ln-fpole{stroke:#d9ae55 !important;stroke-width:1.5;opacity:.45 !important;}
  X #lanes-svg .ln-fdia{fill:#d9ae55 !important;stroke:#000 !important;}
  X #lanes-svg .ln-fera{fill:#d9ae55 !important;opacity:.4 !important;}
  /* the mini timeline in a detail page (subtree.py, layout "timeline"): a black band with a gold rim, square gold-rimmed events */
  X .amt:not(#_){background:#000 !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;box-shadow:none !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X .amt :is(.adt-bar,.adt-scroll):not(#_){border-color:rgba(217,174,85,.35) !important;}
  X .amt .adt-name:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;letter-spacing:.26em;}
  X .amt :is(.amt-ev,.amt-chip,.amt-flag,.amt-box,.amt-nav):not(#_){background:#000 !important;color:#efe6cf !important;border:1px solid rgba(217,174,85,.7) !important;border-radius:0 !important;box-shadow:none !important;
    font-family:var(--rt-f) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X .amt .amt-box:not(#_){border-style:dashed !important;color:rgba(217,174,85,.85) !important;text-transform:uppercase;letter-spacing:.1em;}
  X .amt .amt-flag:not(#_){color:#d9ae55 !important;text-transform:uppercase;letter-spacing:.14em;}
  X .amt .amt-when:not(#_){color:#d9ae55 !important;font-family:var(--rt-f) !important;letter-spacing:.12em;}
  X .amt .adt-t:not(#_){font-family:var(--rt-f) !important;}
  X .amt :is(.amt-axis,.amt-tick,.amt-con,.amt-pole):not(#_){stroke:#d9ae55 !important;}
  X .amt .amt-con:not(#_){opacity:.6;}
  X .amt .amt-dot:not(#_){fill:#d9ae55 !important;stroke:#000 !important;}
  X .amt .amt-era:not(#_){fill:#d9ae55 !important;opacity:.5 !important;stroke:#d9ae55;stroke-width:1;stroke-opacity:.8;}
  X .amt :is(.adt-btn,.adt-chip):not(#_){background:#000 !important;color:#d9ae55 !important;border:1px solid rgba(217,174,85,.55) !important;border-radius:0 !important;font-family:var(--rt-f) !important;font-size:11px !important;text-transform:uppercase;letter-spacing:.12em;}
  X .amt .amt-tl:not(#_){fill:#d9ae55 !important;font-family:var(--rt-f);letter-spacing:.1em;}
  X .amt .amt-fade.l:not(#_){background:linear-gradient(90deg,#000 55%,transparent) !important;}
  X .amt .amt-fade.r:not(#_){background:linear-gradient(270deg,#000 55%,transparent) !important;}
  X .amt .amt-row:not(#_)::before{border-top-color:rgba(217,174,85,.6) !important;}
  X #lanes-nav:not(#_),X #lanes-nav *:not(svg *){background-color:transparent;}
  X #lanes-nav:not(#_){background:#000 !important;border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;color:#d9ae55 !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X #lanes-ov-sky{background:#000 !important;}
  X #lanes-nav .lnv-thumb:not(#_){border-radius:0 !important;background:#d9ae55 !important;box-shadow:0 0 0 2px #000 !important;}   /* (the step bar's thumb: a square, not a dot) */
  /* the outline (the tree): its lines are the engine's, drawn gold above */

  /* the city Memory Palace's map (palace.py), as a blueprint: the ground black, the streets fine gold, water deep navy,
     parks a dim green line, buildings outlined; the units keep their hue on the buildings that hold their cards */
  X:not(#_){--pal-river:#0e2a4d !important;--pal-rv-rim:rgba(217,174,85,.45) !important;--pal-casing:#000 !important;--pal-br-edge:rgba(217,174,85,.7) !important;--pal-br-pier:rgba(217,174,85,.45) !important;--pal-br-text:#d9ae55 !important;--pal-rv-lite:#163a66 !important;--pal-rv-sheen:rgba(217,174,85,.25) !important;--pal-glass:rgba(217,174,85,.05) !important;--pal-glass-edge:rgba(217,174,85,.45) !important;--pal-water:#0a1b34 !important;--pal-water-edge:rgba(217,174,85,.5) !important;--pal-park:rgba(217,174,85,.04) !important;--pal-pk:rgba(140,170,110,.10) !important;--pal-pk-edge:rgba(160,190,120,.5) !important;--pal-pk-path:rgba(217,174,85,.3) !important;--pal-pk-txt:#b9c79a !important;--pal-lm:rgba(217,174,85,.06) !important;--pal-text:#efe6cf !important;--pal-halo:#000 !important;--pal-trail:#9fb27a !important;--pal-ground:0,0,0 !important;}
  X.alto-palace :is(#page-bg,#canvas):not(#_){background:#000 !important;}
  X .pal-svg .pl-tube:not(.tr-m):not(.tr-r):not(.tr-t):not(.tr-bus):not(.hw):not(.r-line){stroke:#d9ae55 !important;stroke-opacity:.62;filter:none !important;}
  X .pal-svg .pl-tube.t-min{stroke-width:calc(var(--tw,1) * 1.4px) !important;stroke-opacity:.38 !important;}
  X .pal-svg .pl-tube.t-maj{stroke-width:calc(var(--tw,1) * 2.4px) !important;}
  X .pal-svg .pl-sheen{display:none;}
  X .pal-svg .pl-tube:is(.tr-m,.tr-r,.tr-t,.tr-bus,.hw,.r-line){filter:none !important;stroke-opacity:.85;}
  X .pal-svg :is(.pl-land,.pl-land-top){fill:#030407 !important;}
  X .pal-svg :is(.pl-land-bank,.pl-sea-bank){stroke:rgba(217,174,85,.12) !important;}
  X .pal-svg .pl-sea{fill:#0a1b34 !important;}
  X .pal-svg .pl-st:not(#_){fill:#d9ae55 !important;stroke:#000 !important;font-family:var(--rt-f);letter-spacing:.14em;text-transform:uppercase;font-weight:500 !important;}
  X .pal-svg :is(.pl-area,.pl-pkt,.pl-brn,.pl-river):not(#_){fill:#d9ae55 !important;stroke:#000 !important;font-family:var(--rt-f);font-weight:400 !important;letter-spacing:.3em;}
  X .pal-svg .pl-river:not(#_){fill:#7f9cc4 !important;}
  X .pal-svg :is(.lm-name,.pl-stt,.tr-lbl):not(#_){fill:#efe6cf !important;stroke:#000 !important;font-family:var(--rt-f) !important;letter-spacing:.1em;text-transform:uppercase;font-weight:500 !important;}
  X .pal-svg .pl-lmb .lm-card{fill:#000 !important;stroke:#d9ae55 !important;}
  X .pal-svg .pl-lmb .lm-shadow{fill:transparent !important;}
  X .pal-svg .tr-ring{fill:#000 !important;}
  /* the buildings as drawings: outlines in their hue on black, no glass (the 3D faces keep their shape) */
  X .pal-svg:not(#_){--lz-line:rgba(217,174,85,.55);--lz-win:rgba(217,174,85,.18);--lz-mu:rgba(217,174,85,.10);--lz-sl:#0b0d12;--lz-hi:rgba(217,174,85,.12);--lz-gs:transparent;
    --lz-seat-a:#1b2030;--lz-seat-b:#151a28;--lz-seat-d:#10141f;--lz-grass:#1d2a1a;--lz-grass2:#1a2617;--lz-dirt:#2a2418;--lz-endz:#1a2a20;--lz-base:#0b0d12;}
  X .pal-svg :is(.lz-f,.lz-sd,.lz-tp){stroke:rgba(217,174,85,.55) !important;}
  /* a card's building (nbDraw): dark glass in its unit's hue, its window lines faint */
  X .nb3d :is(.nb-f,.nb-s):not(#_){fill:color-mix(in srgb,var(--pc,#888) 15%,#000) !important;}
  X .nb3d .nb-r:not(#_){fill:color-mix(in srgb,var(--pc,#888) 30%,#000) !important;}
  X .nb3d .nb-l{stroke-opacity:.16 !important;}
  X .pal-svg :is(.lz-f,.lz-sd){fill:#06080c !important;} X .pal-svg .lz-tp{fill:#0d1016 !important;}
  X .pal-svg :is(.lz-gl,.lz-hi,.lm-sheen,.lm-strip){display:none !important;}
  X .nb3d .nb-sheen{display:none;}
  X .nb3d :is(.nb-f,.nb-s,.nb-r){stroke-width:1.4 !important;}
  X #pal-ctl :is(.pc-pill,button):not(#_),X #pal-tr :is(button,.pc-pill):not(#_){background:#000 !important;color:#d9ae55 !important;border:0 !important;border-radius:0 !important;
    box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.12em;}
  X #pal-ctl .pc-pill button:not(#_){box-shadow:none !important;}
  X #pal-ctl :is(button.on,button[aria-pressed=true]):not(#_){background:#d9ae55 !important;color:#000 !important;}
  X #pal-ctl .pc-div{background:rgba(217,174,85,.45) !important;}
  /* the controls' tips and the ride switch in the key (palace.py, palace_ride_*): square too; a card's number pin a square tab */
  X :is(#pal-ctl button,#alto-edit-pill .aep-half)::after{border-radius:0 !important;background:#000 !important;color:#d9ae55 !important;box-shadow:0 0 0 1px rgba(217,174,85,.6) !important;
    font-family:var(--rt-f) !important;text-transform:uppercase;letter-spacing:.1em;}
  X .pr-tk:not(#_){border-radius:0 !important;background:#000 !important;box-shadow:inset 0 0 0 1px rgba(217,174,85,.6) !important;}
  X .pr-tk i:not(#_){border-radius:0 !important;background:rgba(217,174,85,.55) !important;box-shadow:none !important;}
  X [aria-checked=true] > .pr-tk:not(#_){background:rgba(217,174,85,.22) !important;} X [aria-checked=true] > .pr-tk i:not(#_){background:#d9ae55 !important;}
  X.alto-palace #world .node-card::before{border-radius:0 !important;}

  /* the Museum / Memory Blueprint's blueprint (palace_building_asset.py): an architect's plan in gold on black */
  X #bldg-root:not(#_){--bl-ink:#d9ae55;--bl-sheen:rgba(0,0,0,0);--bl-glass:rgba(217,174,85,.035);--bl-glass-edge:rgba(217,174,85,.38);--bl-paper:#000;--bl-text:#efe6cf;--bl-muted:#b9b2a0;
    --bl-line:rgba(217,174,85,.55);--bl-panel:#000;--bl-accent:#f0c15e;background:#000 !important;}
  X #bldg-root .bl-tube{stroke-width:2.2px;}
  X #bldg-root .bl-grid{stroke-opacity:.09;}
  X #bldg-root .bl-lab{font-family:var(--rt-f);letter-spacing:.12em;text-transform:uppercase;font-weight:500;}
  X #bldg-root .bl-pill rect{fill:#000 !important;stroke:var(--bl-tint,#d9ae55) !important;stroke-width:1.4px;rx:0;}
  X #bldg-root .bl-pill text{fill:#efe6cf !important;font-family:var(--rt-f);letter-spacing:.08em;font-weight:500;}
  X #bldg-root :is(.bl-tab,.bl-btn,.bl-head,.bl-info,.bl-credits,.bl-cards,.bl-dock,.bl-go,.bl-x):not(#_){background:#000 !important;color:#efe6cf !important;border-color:rgba(217,174,85,.55) !important;border-radius:0 !important;
    box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;}
  X #bldg-root :is(.bl-tab.on,.bl-btn.on,.bl-go):not(#_){background:#d9ae55 !important;color:#000 !important;}
  X #bldg-root .bl-dock :is(.bl-tab,.bl-btn,.bl-go):not(#_){border-color:transparent !important;}
  X #bldg-root .bl-dock :is(.bl-tab,.bl-btn,.bl-go):hover:not(#_){border-color:rgba(217,174,85,.55) !important;}
  X #bldg-root .bl-dock :is(.bl-tab.on,.bl-btn.on,.bl-go):not(#_){border-color:#d9ae55 !important;}
  X #bldg-root .bl-cards button b{border-radius:0 !important;color:#000 !important;}
  X #bldg-root .bl-kind{color:#d9ae55 !important;letter-spacing:.28em !important;font-weight:400 !important;}
  X #bldg-root .bl-head h2{text-transform:uppercase;letter-spacing:.14em;font-weight:300 !important;}
  X #bldg-root .bl-head h2:not(#_){white-space:normal;text-overflow:clip;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-height:1.35;}   /* (Art 2026-10-30: the spaced capitals cut the name short on one line: it wraps, two lines at most) */

  /* the Memory Atlas's map (palace_world.py): a navigator's chart, gold on night blue, the units in the poster's inks */
  X #wpal-root:not(#_){--w-sea1:#0a1b34;--w-sea2:#05070b;--w-land:#0b0d12;--w-edge:rgba(217,174,85,.32);--w-grat:rgba(217,174,85,.07);--w-text:#efe6cf;--w-sub:#b9b2a0;
    --w-panel:#000;--w-panel-b:rgba(217,174,85,.55);--w-card:#000;--w-shadow:none;--w-font:var(--rt-f);--w-mix:#0b0d12;--w-used:22%;--w-pin:#05070b;--w-halo:#000;
    background:radial-gradient(120% 90% at 50% 45%,#0a1b34 0%,#05070b 75%) !important;}
  X #wpal-root .wu0:not(#_){--u:#d9ae55;}
  X #wpal-root .wu1:not(#_){--u:#9fb27a;}
  X #wpal-root .wu2:not(#_){--u:#7f9cc4;}
  X #wpal-root .wu3:not(#_){--u:#e3dccb;}
  X #wpal-root .wu4:not(#_){--u:#c98a5a;}
  X #wpal-root .wu5:not(#_){--u:#b28ad1;}
  X #wpal-root .wu6:not(#_){--u:#f0c15e;}
  X #wpal-root .wu7:not(#_){--u:#b9c79a;}
  X #wpal-root .wu8:not(#_){--u:#a7bde0;}
  X #wpal-root .wu9:not(#_){--u:#d8b48a;}
  X #wpal-root .wu10:not(#_){--u:#cfa0d8;}
  X #wpal-root .wu11:not(#_){--u:#efe6cf;}
  X #wpal-root .wp-land{filter:none;}
  X #wpal-root .wp-c.wp-u.wp-on{fill:color-mix(in srgb,var(--u) 34%,#0b0d12);}
  X #wpal-root :is(.wp-arc.h,.wp-arc.s){display:none;}
  X #wpal-root .wp-arc.m{stroke-width:1.6px;}
  X #wpal-root .wp-chev{stroke:#efe6cf;stroke-width:1.4px;}
  X #wpal-root .wp-pin:not(#_){box-shadow:none;border-width:1.4px;font-weight:400;font-family:var(--rt-f);color:var(--u);}
  X #wpal-root .wp-lbl{font-weight:400;text-transform:uppercase;letter-spacing:.16em;font-size:10.5px;text-shadow:0 0 4px #000,0 0 4px #000;}
  X #wpal-root .wp-lbl i{text-transform:none;letter-spacing:.04em;font-style:italic;}
  X #wpal-root :is(.wp-card,.wp-bar,.wp-list,.wp-tag):not(#_){border-radius:0;-webkit-backdrop-filter:none;backdrop-filter:none;box-shadow:none;}
  X #wpal-root .wp-tag:not(#_){border-width:1px;letter-spacing:.06em;}
  X #wpal-root .wp-card h4{font-weight:400;letter-spacing:.03em;}
  X #wpal-root .wp-card .n{font-weight:400;letter-spacing:.18em;}
  X #wpal-root .wp-btn:not(#_){border-radius:0;color:#d9ae55;border-color:rgba(217,174,85,.55);letter-spacing:.12em;text-transform:uppercase;font-size:11px;}
  X #wpal-root .wp-btn.r:not(#_){border-radius:0;}                       /* (round in Classic: a deliberate square here, 1.9.160) */
  X #wpal-root .wp-key i:not(#_){border-radius:0;}
  X #wpal-root .wp-tour .c{color:#f0c15e;font-weight:400;letter-spacing:.06em;}
  /* manual edit mode (item 14, quiet glass in Retro): black, square, a gold rim; the rail a gold dash line */
  X #alto-edit-rail:not(#_){background:repeating-linear-gradient(90deg,#d9ae55 0 14px,transparent 14px 20px) !important;height:3px;animation:none !important;}
  X #alto-edit-exit:not(#_){background:#000 !important;color:#efe6cf !important;border:0 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.7) !important;
    -webkit-backdrop-filter:none !important;backdrop-filter:none !important;font-family:var(--rt-f) !important;letter-spacing:.1em;}
  X #alto-edit-exit .ee-dot{border-radius:0;transform:rotate(45deg);background:#d9ae55;box-shadow:none;animation:none !important;}
  X #alto-edit-exit[data-st="error"] .ee-dot{background:#f87171;}
  X #alto-edit-exit button:not(#_){background:transparent !important;color:#d9ae55 !important;border-radius:0 !important;box-shadow:0 0 0 1px rgba(217,174,85,.45) !important;}
  X #alto-edit-exit button:hover{box-shadow:0 0 0 1px #d9ae55 !important;}
  X #alto-edit-exit .ee-done:not(#_){background:#d9ae55 !important;color:#000 !important;}
  X :is(.aed-uc,.aed-cc button,.aed-sc button,.aed-tc button,.aed-nadd,.aed-chadd):not(#_){background:#000 !important;color:#d9ae55 !important;border:0 !important;border-radius:0 !important;
    box-shadow:0 0 0 1px rgba(217,174,85,.6) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X :is(.aed-uc,.aed-cc button,.aed-sc button,.aed-tc button,.aed-nadd,.aed-chadd):hover{box-shadow:0 0 0 1px #d9ae55 !important;transform:none !important;}
  X .aed-uc.aed-unew:not(#_){box-shadow:0 0 0 1px rgba(217,174,85,.6) !important;}
  X :is(.aed-uc.aed-ux,.aed-cc button[data-x="delc"]):hover{color:#f87171 !important;box-shadow:0 0 0 1px #f87171 !important;}
  X #aed-bar:not(#_){background:#000 !important;border-radius:0 !important;border:1px solid rgba(217,174,85,.6) !important;color:#efe6cf !important;}
  X #aed-bar button:not(#_){border-radius:0 !important;color:#d9ae55 !important;}
  X #aed-bar .ab-done:not(#_){background:#d9ae55 !important;color:#000 !important;}
  X:where(:not(.sk-retro)) :where(#canvas .node-card){outline-color:rgba(217,174,85,.5);}
  X:where(:not(.sk-retro)) :where(#canvas .node:hover .node-card){outline-color:#d9ae55;}
  X :is(.aed-flags,.aed-chips,.aed-add):not(#_){border-radius:0 !important;border-color:rgba(217,174,85,.5) !important;}
  /* the System (solar_draw.py), in either look (Style C: Retro is the page's style, the frame, labels and bars; the bodies keep their own light): the bottom row of
     switches, the 3D scene's labels and pills, and the line labels in the poster's lettering */
  X #sol-ctl :is(.sol-seg,#sol-motion,.sol-opt),X #sk3d-reset{background:#000 !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;box-shadow:0 0 0 1px rgba(217,174,85,.55) !important;border:0 !important;border-radius:0 !important;}
  X #sol-ctl>*{border-radius:0 !important;}
  X #sol-ctl button,X #sk3d-reset,X #nvo-where{color:#efe6cf !important;font-family:"Avenir Next","Futura",system-ui,sans-serif !important;text-transform:uppercase;letter-spacing:.12em;font-size:11px !important;border-radius:0 !important;}
  X #sol-ctl :is(.sol-seg button.on,#sol-motion.on,.sol-opt.on){color:#000 !important;background:#d9ae55 !important;}
  X #sk3d-l b{font-family:"Avenir Next","Futura",system-ui,sans-serif;text-transform:uppercase;letter-spacing:.16em;font-weight:500;color:#efe6cf;}
  X #sk3d-l b.u{background:#000;border-color:#d9ae55;border-radius:0;color:#d9ae55;letter-spacing:.3em;font-weight:500;}
  X .nv-at b{color:#efe6cf !important;}
  X #sk3d-l i{background:#000;border-color:#d9ae55;border-radius:0;color:#d9ae55;font-family:"Avenir Next","Futura",system-ui,sans-serif;text-transform:uppercase;letter-spacing:.1em;}
  X #sk3d-l i kbd{border-radius:0;background:#d9ae55;color:#000;}
  X.alto-stars.sk-real:not(.sk-3d) #world .node[data-solar]:not(.focused):not(.sol-closing) .node-card:not(#_):not(#__){border-radius:50% !important;background:transparent !important;border-color:transparent !important;box-shadow:none !important;}   /* (no WebGL: the flat scene's globes keep their round bodies, no square plate) */
  X.alto-solar .line-tip{background:#000 !important;color:#d9ae55 !important;border:1px solid #d9ae55 !important;border-radius:0 !important;}
  /* the ship and craft popups wear the page's style (the tour bar already does, above); Style C is frame-only: the Retro chart's own ship art, flames, fly path and flight clock stay on sk-retro): a black plate, a gold rim, square corners, Avenir capitals */
  X :is(#sol-craft-pop,.nvo,#nvo-map){background:#000 !important;border:1px solid rgba(217,174,85,.55) !important;border-radius:0 !important;color:#efe6cf !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X :is(#sol-craft-pop,.nvo) :is(h1,h2,h3,b,.cr-n,.cr-h,.cr-g,.cr-t span){font-family:"Avenir Next","Futura",system-ui,sans-serif;text-transform:uppercase;letter-spacing:.12em;}
  X #sol-craft-pop .cr-t{border-radius:0;} X #sol-craft-pop .cr-t.on{border-color:#d9ae55;background:rgba(217,174,85,.14);box-shadow:0 0 0 1px #d9ae55 inset;border-radius:0;}
"""

# ── the homepage (home_look.py; Art's spec, Luke 2026-10-28 "8A": the homepage follows Classic | Retro): square plates, gold caps, solid dialogs ──
HOME_CSS = r"""
  X.alto-home:not(.alto-bg-h),X.alto-home:not(.alto-bg-h) body{background:#000 !important;}   /* (a Retro ground chosen on the homepage, alto-bg-h, shows through: the plates and rows above stay black) */
  X.alto-home #page-glass{display:none !important;}
  /* the top rows on solid ground (Sim 1110b: tiles showed through behind HOME and the wordmark, and under the chip row): a phone's portrait page, header + chip row; a phone held sideways, the header row alone */
  @media (max-width:640px){ X.alto-home::before{content:'';position:fixed;left:0;right:0;top:0;height:calc(108px + env(safe-area-inset-top,0px));background:linear-gradient(#000 calc(100% - 12px),transparent);z-index:101;pointer-events:none;} }
  @media (min-width:641px) and (max-height:500px){ X.alto-home::before{content:'';position:fixed;left:0;right:0;top:0;height:60px;background:linear-gradient(#000 calc(100% - 10px),transparent);z-index:101;pointer-events:none;} }
  @media (min-width:641px) and (min-height:501px){ X.alto-home::before{content:'';position:fixed;left:0;right:0;top:0;height:54px;background:linear-gradient(#000 calc(100% - 10px),transparent);z-index:101;pointer-events:none;} }   /* (desktop Home: tiles tuck under the rule, not through it) */
  /* a Retro ground chosen (alto-bg-h, retro_backgrounds.py; Luke 2026-11-30, real Safari: "retro background isn't reaching the top"): the strip above is a flat black slab over the art's top 54px, so the rays, arcs and the gold frame
     started under the rule. With the ground on the strip goes, and the tiles fade out under the bar instead (a mask on the list, the same height and soft edge as the strip), so the logo, HOME and the wordmark never sit on a tile's text */
  html.alto-retro.alto-home.alto-bg-h:not(#_)::before{display:none !important;}
  @media (max-width:640px){ html.alto-retro.alto-home.alto-bg-h #projects-wrap:not(#_){-webkit-mask-image:linear-gradient(transparent calc(86px + env(safe-area-inset-top,0px)),#000 calc(108px + env(safe-area-inset-top,0px)));mask-image:linear-gradient(transparent calc(86px + env(safe-area-inset-top,0px)),#000 calc(108px + env(safe-area-inset-top,0px)));} }
  @media (min-width:641px) and (max-height:500px){ html.alto-retro.alto-home.alto-bg-h.alto-clear-top #title-bar:not(#_):not(#__){background:transparent !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;} }   /* (pages.py's phone-on-its-side glass: Retro's was solid black) */
  @media (min-width:641px) and (max-height:500px){ html.alto-retro.alto-home.alto-bg-h #projects-wrap:not(#_){-webkit-mask-image:linear-gradient(transparent 38px,#000 60px);mask-image:linear-gradient(transparent 38px,#000 60px);} }
  @media (min-width:641px) and (min-height:501px){ html.alto-retro.alto-home.alto-bg-h #projects-wrap:not(#_){-webkit-mask-image:linear-gradient(transparent 32px,#000 54px);mask-image:linear-gradient(transparent 32px,#000 54px);} }
  /* the two framed grounds (Setback, Portal; Luke 2026-12-01: "it looks weird to have the content on the page going beyond the artificial borders ... make the top and bottom cutoff
     at the drawn borders"): the list stops at the frame's double rule, top and bottom. The window-fixed layer below repaints the ground and the frame, exactly where #page-bg draws
     them, but only in the strip above the top rule's inner line (--rt-hb + 14) and below the bottom rule's inner line (26 px up); in between it is clipped away (a zero-width seam
     down the left edge joins the two strips), so the tiles scroll under the rules, never past them. The bars and corner buttons stay above it */
  html.alto-retro.alto-bg-h:is(.alto-home,.alto-rep):not(#_)::after{content:'';display:block;position:fixed;left:0;right:0;top:0;bottom:0;z-index:100;pointer-events:none;
    background:var(--rt-frm) 0 calc(var(--rt-hb) - 12px) / 100% calc(100% - var(--rt-hb) + 12px) no-repeat,var(--rt-gnd) center bottom / cover no-repeat,var(--alto-top);
    -webkit-clip-path:polygon(0 0,100% 0,100% calc(var(--rt-hb) + 14px),0 calc(var(--rt-hb) + 14px),0 calc(100% - 26px),100% calc(100% - 26px),100% 100%,0 100%);
    clip-path:polygon(0 0,100% 0,100% calc(var(--rt-hb) + 14px),0 calc(var(--rt-hb) + 14px),0 calc(100% - 26px),100% calc(100% - 26px),100% 100%,0 100%);}
  X:is(.alto-home,.alto-rep) #sk-frame b:not(#_){top:40px;width:min(46vw,520px);}   /* (Art option D: on Home the same plain line under the HOME tab) */
  @media (max-width:640px){ X:is(.alto-home,.alto-rep) #sk-frame b:not(#_){top:54px;width:88vw;} }
  @media (max-height:500px) and (orientation:landscape){ X:is(.alto-home,.alto-rep) #sk-frame b:not(#_){top:44px;} }
  X.alto-home #sk-mark{display:none !important;}   /* (nothing new along the bottom edge: the corner controls keep it) */
  X.alto-rep #sk-mark{display:none !important;}   /* (the Reports page: the same as the homepage, its name hangs from the top) */
  /* the top row: the Home pill a square chip in gold capitals */
  X:not(.detail-open):not(.mobile):not(.alto-lanes) #title-bar #title-text:not(#_){visibility:visible !important;}   /* (Luke 2026-12-01: every page names itself in the bar like the homepage; the horizontal timeline keeps its name on the crown) */   /* (the other formats hide the name above 900px for the cartouche; the homepage has none, nor have the world map or the Blueprint: Board 1119, their title was missing in Retro) */
  @media (max-width:640px){ X #title-bar #title-text:not(#_){font-family:var(--rt-f) !important;text-transform:uppercase;color:#d9ae55 !important;background:#000 !important;border:1.5px solid #d9ae55 !important;border-radius:0 !important;padding:5px 16px !important;font-size:13px;font-weight:500 !important;letter-spacing:.2em;} }   /* (a phone keeps its Home chip: Luke, 1 B, phone unchanged) */
  /* projects: no glass, a fine gold rim, the name in gold capitals */
  X.alto-home .project-slab:not(.new-project-slab):not(#_){background:#000 !important;border:1px solid rgba(217,174,85,.4) !important;border-radius:0 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  X.alto-home .project-slab .slab-kicker:not(#_){color:#d9ae55;font-family:var(--rt-f);font-size:12px;letter-spacing:.14em;font-weight:400;}
  X.alto-home .slab-kicker .slab-rename{border-radius:0;color:#d9ae55;}
  X.alto-home .home-section-label:not(#_){color:#d9ae55;font-family:var(--rt-f);font-size:11px;letter-spacing:.3em;}
  X.alto-home .home-section-label .hs-t{opacity:1;}
  X.alto-home .home-sort:not(#_){color:#d9ae55;font-family:var(--rt-f);font-size:11px;letter-spacing:.14em;text-transform:uppercase;}
  X.alto-home .home-sort:hover{color:#f0c15e;}
  X.alto-home .home-sort-pop:not(#_){background:#05070a;border:1px solid #d9ae55;border-radius:0;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;}
  X.alto-home .home-sort-pop button{border-radius:0;font-family:var(--rt-f);}
  /* row B under HOME: square gold chips, the chosen side of the switch filled */
  X.alto-home #home-row .hr-chip:not(#_):not(#__){background:#000;color:#d9ae55;border:1px solid #d9ae55;border-radius:0;font-family:var(--rt-f);font-size:11px;letter-spacing:.14em;-webkit-backdrop-filter:none;backdrop-filter:none;}
  X.alto-home #home-row .hr-switch:not(#_){border-radius:0;border:1px solid #d9ae55;background:#000;-webkit-backdrop-filter:none;backdrop-filter:none;}
  X.alto-home #home-row .hr-switch .hr-chip:not(#_):not(#__){border:0;}
  X.alto-home #home-row .hr-switch .hr-chip[aria-checked="true"]:not(#_):not(#__){background:rgba(217,174,85,.2);color:#f0c15e;box-shadow:inset 0 -2px 0 #d9ae55;}
  X.alto-home #home-row .hr-chip:hover:not(.hr-plain){color:#f0c15e;}
  /* cards: square, a gold rim, a black plate; the title in capitals; the symbol in gold, very faint; the strip thin with square ends */
  X.alto-home .course-tile:not(.new-tile):not(#_){background:#070a0f !important;border:1px solid rgba(217,174,85,.6) !important;border-radius:0 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* a Retro ground chosen on the homepage shows through the plates (Luke 2026-11-30: "i want to see some background through them"): the section frames more, the tiles a little less; Plain and no ground keep the solid black */
  html.alto-retro.alto-home.alto-bg-h .project-slab:not(.new-project-slab):not(#_):not(#__){background:rgba(0,0,0,.42) !important;}
  html.alto-retro.alto-home.alto-bg-h .course-tile:not(.new-tile):not(#_):not(#__){background:rgba(7,10,15,.66) !important;}
  X.alto-home .course-tile.live:hover{transform:none;border-color:#d9ae55 !important;}
  X.alto-home .course-tile .tile-title:not(#_){color:#efe6cf;font-family:var(--rt-f);font-size:15px;font-weight:500;letter-spacing:.08em;text-transform:uppercase;}
  X.alto-home .course-tile .tile-sub:not(#_){color:#b9b2a0;font-family:var(--rt-f);}
  @media (max-width:900px){ X.alto-home .course-tile .tile-title:not(#_){font-size:13.5px;letter-spacing:.04em;} }   /* (a small card: the capitals stay whole words) */
  X.alto-home .tile-emblem:not(#_){color:#d9ae55 !important;opacity:.16;}
  X.alto-home .course-tile .unit-strip{height:3px;}
  X.alto-home :is(.priv-sym,.fmt-sym){color:#d9ae55;}
  X.alto-home :is(.tile-more,.tile-reports,.tile-share,.tile-download):not(#_){width:28px;height:28px;border-radius:0;background:#000;border:1px solid rgba(217,174,85,.7);color:#d9ae55;-webkit-backdrop-filter:none;backdrop-filter:none;box-shadow:none;}
  X.alto-home :is(.tile-more,.tile-reports,.tile-share,.tile-download):hover{color:#f0c15e;border-color:#d9ae55;}
  X.alto-home .tile-more{width:32px;height:24px;}
  /* the New timeline and Start new project tiles: an open slot in a double gold frame, like a poster border (Luke, 2026-11-05, "2, A" of the new-tiles sheet; no dashed outline).
     The plus and the words are one group, centred in the frame (line-height 1 and no padding, so no line box tips it low) */
  X.alto-home .course-tile.new-tile:not(#_),X.alto-home .project-slab.new-project-slab:not(#_){background:#000 !important;border:1px solid #d9ae55 !important;border-radius:0 !important;
    box-shadow:inset 0 0 0 5px #000,inset 0 0 0 6px rgba(217,174,85,.7) !important;color:#d9ae55;text-transform:uppercase;letter-spacing:.14em;font-family:var(--rt-f);padding:0 !important;gap:10px;}
  X.alto-home .course-tile.new-tile:hover:not(#_),X.alto-home .project-slab.new-project-slab:hover:not(#_){border-color:#f0c15e !important;color:#f0c15e;
    box-shadow:inset 0 0 0 5px #000,inset 0 0 0 6px #f0c15e !important;}
  X.alto-home :is(.new-tile .nt-plus,.new-project-slab .nps-plus,.nt-label,.nps-label){line-height:1 !important;margin:0 !important;}
  X.alto-home .project-slab.new-project-slab{min-height:84px;gap:14px;}
  X.alto-home .new-project-note{color:#b9b2a0;}
  X.alto-home .bin-group .bin-toggle:not(#_){color:#d9ae55;font-family:var(--rt-f);font-size:11px;letter-spacing:.14em;text-transform:uppercase;}
  X.alto-home .bin-row:not(#_){background:#070a0f;border:1px solid rgba(217,174,85,.5);border-radius:0;}
  X.alto-home .bin-row button{border-radius:0;border-color:rgba(217,174,85,.6);color:#d9ae55;background:#000;}
  /* the corner controls: square chips with a gold rim (the light / dark button is gone: Retro is always dark) */
  X.alto-home :is(#search-btn,#info-btn,#account-btn,#bin-btn,#download-all,#bg-toggle,#drawer-scene-btn):not(#_){border-radius:0 !important;background:#000 !important;border:1.5px solid #d9ae55 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;color:#d9ae55;}
  @media (min-width:641px){X.alto-home:not(.mobile) #info-btn.expanded #info-icon:not(#_):not(#__){border:1.5px solid #d9ae55 !important;border-radius:0 !important;background:#000 !important;color:#d9ae55 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}}   /* the open guide's info button keeps its own square in the row (v1.9.234) */
  X.alto-home :is(#search-btn,#info-btn):not(.expanded) :is(#search-glyph,#info-icon){color:#d9ae55;}
  /* the Reports page (alto-rep) wears the same corner chips and a square gold Home link */
  X.alto-rep :is(#bg-toggle,#drawer-scene-btn):not(#_){border-radius:0 !important;background:#000 !important;border:1.5px solid #d9ae55 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;color:#d9ae55;}
  X.alto-rep #home-link:not(#_){border-radius:0 !important;background:#000 !important;border:1px solid rgba(217,174,85,.7) !important;color:#d9ae55 !important;font-family:var(--rt-f);letter-spacing:.14em;text-transform:uppercase;font-size:11px;}
  @media (min-width:641px){X.alto-rep:not(.mobile) body > #bg-toggle:not(#_):not(#__){right:20px !important;}}
  /* Luke 2026-11-26: the timeline's rail (Scene button and its tabs) sits flush on the right edge, as in Classic and Holographic (it floated 20px in before); filter_panel.py and freewrite.py place it, beside the docked notes panel when that is open */
  X.alto-home #search-btn.expanded{background:#000 !important;}
  X.alto-home #info-btn.expanded:not(#_){background:#05070a !important;}
  X.alto-home #search-results:not(#_){background:#05070a;border:1px solid #d9ae55;border-radius:0;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;}
  X.alto-home .search-result{border-radius:0;}
  X.alto-home .search-result .sr-kind{border-radius:0;border-color:rgba(217,174,85,.6);color:#d9ae55;}
  X.alto-home #claude-toast:not(#_){background:#05070a;border:1px solid #d9ae55;border-radius:0;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;}
  /* dialogs: a solid plate, a gold rim, a black scrim: nothing shows through */
  X.alto-home :is(#account-scrim,#dl-scrim,#nt-scrim,.share-scrim):not(#_){background:rgba(0,0,0,.72);-webkit-backdrop-filter:none;backdrop-filter:none;}
  X.alto-home :is(#account-modal,#dl-modal,#nt-modal,.share-menu,#bin-panel):not(#_){background:#05070a !important;border:1px solid #d9ae55;border-radius:0;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;}
  X.alto-home :is(.acct-title,#bin-panel .bin-head){color:#d9ae55;font-family:var(--rt-f);}
  X.alto-home :is(#account-modal,#dl-modal,#nt-modal,.share-menu) :is(button,input,select,.nt-kind,.dl-choice,.acct-provider):not(#_){border-radius:0;}
  X.alto-home :is(.nt-kind,.dl-choice,.share-menu button,.acct-provider):not(#_){border-color:rgba(217,174,85,.5);}
  X:not(.alto-home) #account-modal:not(#_){background:#05070a !important;border:1px solid #d9ae55;border-radius:0;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;}
  X:not(.alto-home) #account-modal :is(.acct-title){color:#d9ae55;font-family:var(--rt-f);}
  X:not(.alto-home) #account-modal :is(button,input,.acct-provider):not(#_){border-radius:0;}
  X:not(.alto-home) #account-modal .acct-provider:not(#_){border-color:rgba(217,174,85,.5);}
  /* B: the engraved plate (Art, Luke picked B 2026-10-31): a medallion with the format symbol, a ledger line, a foot of three cells */

  X.alto-home .course-tile:not(.new-tile) .tile-emblem svg :is(rect:first-child,rect[mask]){rx:0;ry:0}
  X.alto-home .t-actions button:not(#_){position:static !important;right:auto !important;bottom:auto !important;top:auto !important;width:100% !important;height:38px !important;border:0 !important;border-radius:0 !important;background:transparent !important;color:#d9ae55;display:grid;place-items:center;margin:0;padding:0}
  X.alto-home .t-actions button+button:not(#_){border-left:1px solid rgba(217,174,85,.32) !important}
  X.alto-home .t-actions button:hover{background:rgba(217,174,85,.14) !important}
  X.alto-home .t-actions .tile-more{font-size:16px;line-height:1}
  X.alto-home .course-tile.new-tile{min-height:0}
  X.alto-home .course-tile :is(.t-no,.t-kind,.t-units){font-family:var(--rt-f)}

  /* B: engraved plate with a medallion and a ledger foot */
  X.alto-home .course-tile:not(.new-tile){display:grid !important;grid-template-columns:84px minmax(0,1fr);grid-template-rows:1fr auto;height:auto !important;min-height:170px;padding:0 !important;background:#06080c !important;border:1px solid rgba(217,174,85,.6) !important;overflow:visible}
  X.alto-home .course-tile .tile-emblem{position:relative !important;inset:auto !important;width:auto !important;height:auto !important;min-width:0;max-width:none;margin:0 !important;opacity:1 !important;grid-column:1;grid-row:1;display:grid;place-items:center;border-right:1px solid rgba(217,174,85,.32);color:#d9ae55 !important;transform:none !important;
    background:repeating-linear-gradient(0deg,rgba(217,174,85,.07) 0 1px,transparent 1px 10px),repeating-linear-gradient(90deg,rgba(217,174,85,.07) 0 1px,transparent 1px 10px),#090c11}
  X.alto-home .course-tile .tile-emblem svg{width:48px;height:48px;stroke-width:.95}
  X.alto-home .course-tile .tile-emblem .tile-sub{position:absolute !important;left:6px;top:6px;display:flex;color:#d9ae55}
  X.alto-home .course-tile .tile-emblem .tile-sub svg{width:15px;height:15px}
  X.alto-home .course-tile .tile-emblem .tile-sub:not(:has(.priv-sym)){display:none}   /* a static course's count ("3 units") is plain text: the card already says its count once, in its own row, so never twice and never over the plate's corner (the lock glyph stays) */
  X.alto-home .course-tile .tile-emblem .priv-sym svg[viewBox="0 0 36 24"]{width:22px;height:15px}
  X.alto-home .course-tile .t-main{grid-column:2;grid-row:1;display:flex;flex-direction:column;padding:12px 12px 12px;min-width:0}
  X.alto-home .course-tile .t-top{display:flex;gap:10px;align-items:center;margin-bottom:8px}
  X.alto-home .course-tile .t-no{color:#d9ae55;font-size:10px;letter-spacing:.22em}
  X.alto-home .course-tile .t-kind{color:#b9b2a0;font-size:10px;letter-spacing:.2em;text-transform:uppercase}
  X.alto-home .course-tile .t-kind::before{content:"/";margin-right:10px;color:rgba(217,174,85,.32)}
  X.alto-home .course-tile .tile-body{position:static !important;flex:1;padding:0 !important}
  X.alto-home .course-tile .tile-title{font-size:15px !important;line-height:1.3;letter-spacing:.06em !important}
  X.alto-home .course-tile .t-meta{margin-top:10px}
  X.alto-home .course-tile .t-units{display:block;color:#b9b2a0;font-size:10px;letter-spacing:.16em;text-transform:uppercase;margin-bottom:6px}
  X.alto-home .course-tile .unit-strip{position:static !important;display:flex;gap:2px;height:4px !important;width:100%;inset:auto !important}
  X.alto-home .course-tile .unit-strip span{flex:1;height:4px;display:block}
  X.alto-home .course-tile .t-actions{grid-column:1/3;grid-row:2;display:grid;grid-auto-flow:column;grid-auto-columns:1fr;border-top:1px solid rgba(217,174,85,.32)}
  X.alto-home .course-tile .t-actions button svg{width:16px;height:16px}
  @media (max-width:600px){
   X.alto-home .course-tile:not(.new-tile){grid-template-columns:1fr;grid-template-rows:76px 1fr auto;min-height:0}
   X.alto-home .course-tile .tile-emblem{grid-column:1;grid-row:1;border-right:0;border-bottom:1px solid rgba(217,174,85,.32)}
   X.alto-home .course-tile .tile-emblem svg{width:46px;height:46px}
   X.alto-home .course-tile .t-main{grid-column:1;grid-row:2;padding:10px 12px}
   X.alto-home .course-tile .t-no{display:none}
   X.alto-home .course-tile .t-kind::before{display:none}
   X.alto-home .course-tile .tile-title{font-size:13px !important}
   X.alto-home .course-tile .t-actions{grid-column:1;grid-row:3}
   X.alto-home .course-tile .t-actions button:not(#_){height:44px !important}   /* (a phone's tap target) */
  }
  X.alto-home .course-tile .tile-body{width:100% !important;max-width:none !important;min-width:0}
  X.alto-home .course-tile .tile-title:not(#_){word-break:normal !important;overflow-wrap:normal !important;hyphens:manual !important;max-width:none !important;margin-right:0 !important;padding-right:0 !important}   /* (the Classic card's reserved zone beside its symbol is not the plate's) */
  X.alto-home .course-tile .t-actions button:not(#_){display:flex !important;align-items:center;justify-content:center}
  @media (max-width:600px){
   X.alto-home .course-tile .t-actions .tile-download:not(#_){display:none !important}
  }

  X.alto-home .course-grid{align-items:stretch}
  X.alto-home .course-tile:not(.new-tile):focus-visible{outline:2px solid #f0c15e;outline-offset:-3px}
  X.alto-home .course-tile:not(.new-tile){align-self:stretch}
  X.alto-home .course-tile .t-main .tile-body{flex:1 1 auto}
"""

HOME_B_JS = r"""(function(){
if(window._altoRetroHome) return;   /* (Retro's script and Holographic's each carry this copy: the first to load is the one that runs) */
var NAMES={timeline:'Timeline',lanes:'Horizontal',outline:'Outline',system:'System',palace:'Memory Map',building:'Blueprint',world:'Atlas'};
var mo=null, busy=false, raf=0;
function el(t,c,x){var e=document.createElement(t); if(c) e.className=c; if(x!=null) e.textContent=x; return e;}
function two(n){return n<10?'0'+n:''+n;}
function live(){ var c=document.documentElement.classList; return (c.contains('alto-retro') || c.contains('alto-holo')) && c.contains('alto-home'); }
function decorate(){
  if(!live()) return; busy=true;
  document.querySelectorAll('.project-slab:not(.new-project-slab)').forEach(function(slab){
    var k=slab.querySelector('.slab-kicker'), g=slab.querySelector('.course-grid'); if(!k||!g) return;
    var tiles=g.querySelectorAll('.course-tile:not(.new-tile)');
    tiles.forEach(function(t,i){
      var no=t.querySelector('.t-no');
      if(no){ var nt='Nº '+two(i+1); if(no.textContent!==nt) no.textContent=nt; return; }   /* already decorated: only the number can change (a re-sort) */
      var st=t.querySelector('.unit-strip'), em=t.querySelector('.tile-emblem'), body=t.querySelector('.tile-body'), sub=t.querySelector('.tile-sub');
      if(!em && st && body){ em=(typeof window.tileEmblem==='function' && window.tileEmblem('timeline',[])) || el('div','tile-emblem'); em.setAttribute('aria-hidden','true'); em._rhMade=true; }   /* (a card the page drew without its format symbol, such as a static course: the plate still gets its medallion, the skin's padding is written for it) */
      var btns=['tile-download','tile-share','tile-reports','tile-more'].map(function(n){return t.querySelector('.'+n);}).filter(Boolean);
      if(!st||!em||!body) return;
      t._rhOrder=Array.prototype.slice.call(t.children);   /* the card's own child order, to put back exactly */
      var units=st.querySelectorAll('span:not([data-acc])').length;
      var main=el('div','t-main'), top=el('div','t-top'), meta=el('div','t-meta'), acts=el('div','t-actions');
      top.appendChild(el('span','t-no','Nº '+two(i+1)));
      if(NAMES[t.getAttribute('data-fmt')]) top.appendChild(el('span','t-kind',NAMES[t.getAttribute('data-fmt')]));
      if(units) meta.appendChild(el('span','t-units',units+(units==1?' unit':' units')));
      meta.appendChild(st);
      main.appendChild(top); main.appendChild(body); main.appendChild(meta);
      if(sub) em.appendChild(sub);                 /* the lock / shared glyph sits in the medallion's corner */
      btns.forEach(function(b){acts.appendChild(b);});
      t.appendChild(em); t.appendChild(main); t.appendChild(acts);
    });
  });
  busy=false;
}
function undo(){
  busy=true;
  document.querySelectorAll('.course-tile:not(.new-tile)').forEach(function(t){
    var main=t.querySelector('.t-main'); if(!main) return;
    var body=main.querySelector('.tile-body'), em=t.querySelector('.tile-emblem'), sub=em&&em.querySelector('.tile-sub');
    if(sub&&body) body.appendChild(sub);
    if(em&&em._rhMade){ em.remove(); em=null; }
    (t._rhOrder||[]).forEach(function(n){ t.appendChild(n); });
    main.remove(); var a=t.querySelector('.t-actions'); if(a) a.remove();
    t._rhOrder=null;
  });
  document.querySelectorAll('.slab-count').forEach(function(n){n.remove();});
  busy=false;
}
function watch(){
  if(mo||typeof MutationObserver!=='function') return;
  var root=document.documentElement;
  mo=new MutationObserver(function(){ if(busy||raf) return; raf=requestAnimationFrame(function(){ raf=0; decorate(); }); });
  mo.observe(root,{childList:true,subtree:true});
}
function unwatch(){ if(mo){ mo.disconnect(); mo=null; } }
window._altoRetroHome={on:function(){ if(!document.documentElement.classList.contains('alto-home')) return; decorate(); watch(); }, off:function(){ unwatch(); undo(); }};
})();
"""


ROWPLATE_JS = r"""(function(){
/* B-1126-BUTTONS-OPAQUE: the bottom-right row (search, list, i, style / edit) stood on the board with air between its buttons, and card text showed through
   the gaps (and through Holographic's glass): one solid plate behind the row, the union of its buttons, in the style's own black. Sizes and places are the buttons'. */
if(window._altoRowPlate) return; window._altoRowPlate=1;
var de=document.documentElement, SEL='#search-btn,#key-toggle,#info-btn,.alto-edit-pill,#sx-toggle,#ext-view-btn', pl=null;
function put(){
  var on=(de.classList.contains('alto-retro')||de.classList.contains('alto-holo')) && !de.classList.contains('mobile') && !de.classList.contains('pmin') && !de.classList.contains('alto-home') && innerWidth>640;
  var L=1e9,T=1e9,R=-1e9,B=-1e9,n=0;
  if(on){
    if(document.querySelector('#search-btn.expanded,#info-btn.expanded')) on=false;
    else document.querySelectorAll(SEL).forEach(function(e){ var c=getComputedStyle(e); if(c.display==='none'||c.visibility==='hidden'||parseFloat(c.opacity)<.05) return;
      var r=e.getBoundingClientRect(); if(!r.width||r.height>60||r.bottom<innerHeight-90||r.bottom>innerHeight||r.left<innerWidth*.4) return; L=Math.min(L,r.left);T=Math.min(T,r.top);R=Math.max(R,r.right);B=Math.max(B,r.bottom);n++; });
  }
  if(!on||n<2){ if(pl) pl.style.display='none'; return; }
  if(!pl){ pl=document.createElement('div'); pl.id='alto-row-plate'; pl.setAttribute('aria-hidden','true'); document.body.appendChild(pl); }
  var holo=de.classList.contains('alto-holo'), bg=holo ? 'rgb('+(getComputedStyle(de).getPropertyValue('--ho-bgrgb')||'0,0,0')+')' : '#000';
  var s=pl.style, z=1; s.cssText='position:fixed;z-index:299;pointer-events:none;display:block;background:'+bg+';left:0;top:0;width:100px;height:10px;';
  z=pl.getBoundingClientRect().width/100 || 1;   /* (the page is zoomed on a computer: this plate carries the same zoom as the buttons, so screen px / z) */
  s.left=(L/z)+'px'; s.top=(T/z)+'px'; s.width=((R-L)/z)+'px'; s.height=((B-T)/z)+'px';
  s.borderRadius=holo ? ((B-T)/z/2)+'px' : '0';   /* (Holographic's buttons are round: its plate is a pill) */
}
setInterval(put,250); addEventListener('resize',put); addEventListener('load',put); put();
})();"""


JS = r"""(function(){
if(window._altoRetro) return;
var r=document.documentElement, CSS=__CSS__, FRAME=__FRAME__, BGS=__BGS__, OLD=__OLDBG__, st=null;
function desk(){ return !r.classList.contains('mobile'); }
function plain(s){ return String(s||'').replace(/\s+/g,' ').trim(); }
// the frame and the wordmark are the Star chart's (#sk-frame, #sk-mark): drawn on a desktop page
function art(){
  if(!document.body) return;
  var on=r.classList.contains('alto-retro') && desk(), fr=document.getElementById('sk-frame'), m=document.getElementById('sk-mark');
  if(on && !fr){ fr=document.createElement('div'); fr.id='sk-frame'; fr.setAttribute('aria-hidden','true'); fr.innerHTML=FRAME; document.body.appendChild(fr); }
  else if(!on && fr) fr.remove();
  if(on){ if(!m){ m=document.createElement('div'); m.id='sk-mark'; m.setAttribute('aria-hidden','true'); document.body.appendChild(m); }
    var tt=document.getElementById('title-text'); m.textContent=plain(tt ? tt.textContent : document.title).split(/\s+[—–-]\s+/)[0]; }
  else if(m) m.remove();
}
HOMEB
ROWPLATE
__DARK__
function redraw(){ try{ if(typeof window.drawLines==='function') window.drawLines(); if(typeof window.redrawConnections==='function') window.redrawConnections(); window.dispatchEvent(new Event('resize')); }catch(e){} }   // (the lines break at a divider by the style: vSegWithGaps)
// the style's own backgrounds (retro_backgrounds.py): in the picker's catalog only while Retro is on and the page is not a System; a page
// set to one of them paints it when the style comes on and goes back to no background when it goes off (the choice itself is kept)
function sys(){ return r.classList.contains('alto-stars') || !!document.getElementById('solar-svg'); }
function sec(){ var U=(window._altoBg||{}).ui; if(!U||!U.body) return null; return [].filter.call(U.body.querySelectorAll('.bg-sec'), function(s){ var h=s.querySelector('.bg-h'); return h && h.textContent==='Retro'; })[0]||null; }
function bgs(on){
  var B=window._altoBg; if(!B||!B.C) return; on=on && !sys() && !B.auto;   /* (the homepage and the Reports page too, Luke 2026-11-29: "Yes, add them"; a System and the formats that draw their own ground stay out) */ var cur=B.read();
  Object.keys(BGS).forEach(function(id){ if(on) B.C[id]=BGS[id]; else delete B.C[id]; });
  if(on && OLD.indexOf(cur)>=0 && B.choose){ cur=Object.keys(BGS)[0]; B.choose(cur); }   // (a retired ground, Green Light: its page gets the first of the new ones)
  if(cur in BGS) B.apply(cur);
  var U=B.ui, s=sec();
  if(!on){ if(s) s.parentNode.removeChild(s); return; }
  if(!U||!U.body||s) return;
  s=U.mk('div','bg-sec'); s.appendChild(U.mk('div','bg-h','Retro')); var g=U.mk('div','bg-grid');
  Object.keys(BGS).forEach(function(id){ g.appendChild(U.tile(id, BGS[id])); }); if(U.plain) g.appendChild(U.plain()); s.appendChild(g);   // (Plain: Retro's own black, the way off a ground)
  var at=document.getElementById('bg-yours'); if(!at){ var all=U.body.querySelectorAll('.bg-sec'); at=all[all.length>1 ? 2 : 0]||null; }
  U.body.insertBefore(s, at); if(U.mark) U.mark();
}
function on(){
  if(!st){ st=document.createElement('style'); st.id='alto-retro-css'; st.textContent=CSS; }
  if(!st.parentNode) (document.head||r).appendChild(st);
  r.classList.add('alto-retro'); window._altoRetroDark(1); art(); bgs(true); redraw(); if(window._altoRetroHome) window._altoRetroHome.on();
}
function off(){
  if(!r.classList.contains('alto-retro')) return;
  if(window._altoRetroHome) window._altoRetroHome.off();
  r.classList.remove('alto-retro'); window._altoRetroDark(0); art(); bgs(false); redraw();
}
if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', art);
window.addEventListener('load', art);
window._altoRetro={on:on, off:off, art:art};
})();"""


# Retro wears the dark theme, in every format and the System's Star chart alike (Luke, 2026-10-22: "finding many things about dark
# mode do not work on retro"): on, html.dark goes on and stays on whatever the toggle does (the toggle is hidden: CHROME_CSS); off,
# the theme the reader had comes back (the engine stores a theme only when its toggle is used). One function, in the hosted layer
# and in the System's page (solar_draw.py).
DARK_JS = r"""window._altoRetroDark=window._altoRetroDark||function(on){
  var r=document.documentElement, o=window._altoRetroDark;
  if(on){ if(o.was==null) o.was=r.classList.contains('dark'); r.classList.add('dark');
    if(!o.mo && typeof MutationObserver==='function'){ o.mo=new MutationObserver(function(){ if(o.was!=null && !r.classList.contains('dark')) r.classList.add('dark'); });
      o.mo.observe(r,{attributes:true,attributeFilter:['class']}); } }
  else if(o.was!=null){ var w=o.was; o.was=null; if(!w) r.classList.remove('dark'); }
  var ib=document.getElementById('info-btn'); if(ib) ib.style.removeProperty('border-radius');   /* (corners an open / shut left inline in the other style: the style's own rules take over) */
  if(window._altoAlignInfo) setTimeout(window._altoAlignInfo, 0);   /* (the light / dark toggle comes and goes with Retro: info and search close up into its place, engine_patches' alignInfo) */
};"""


def scoped(css: str, sel: str) -> str:
    """Rules written with the `X` selector token (X , X., X:, X{) for the style class `sel`."""
    return (css.replace("FONT", FONT).replace("X ", sel + " ").replace("X.", sel + ".").replace("X{", sel + "{")
            .replace("X:", sel + ":"))


def _slim(src: str) -> str:
    src = _re.sub(r"/\*.*?\*/", "", src, flags=_re.S)
    return "\n".join(t for t in (ln.strip() for ln in src.split("\n")) if t and not t.startswith("//"))


def enlarged_cards(at: str) -> str:
    """The board's card rules (`#world .node...`) said again for a card enlarged off the board, borrowed into `at` (the Memory Blueprint's
    `#bldg-root .bl-enl`; the Atlas keeps its own copy in its hosted script), so it wears exactly what the board's card does."""
    body = _re.sub(r"/\*.*?\*/", "", COMMON_CSS, flags=_re.S)
    rows = [r.strip() for r in _re.findall(r"[^{}]+\{[^{}]*\}", body) if "#world .node" in r.split("{")[0] and "phase" not in r.split("{")[0]]
    return "\n".join(rows).replace(":where(:not(.sk-retro))", "").replace("#world .node", at + " .node")


def css() -> str:
    """Every format's Retro rules, as the hosted script adds them."""
    body = COMMON_CSS.replace("FRAME BRAND WORD", FRAME_CSS + BRAND_CSS + WORDMARK_CSS) + FORMAT_CSS + HOME_CSS + DEADLINES_RETRO_CSS + enlarged_cards("#bldg-root .bl-enl")
    return ("@media screen{\n" + _slim(scoped(body, "html.alto-retro")) + "\n}\n"     # (printing: the engine's black on white)
            "@media print{#sk-frame,#sk-mark{display:none !important;}}\n" + _rb.css_vars())


ASSET = _slim(JS.replace("HOMEB", HOME_B_JS).replace("ROWPLATE", ROWPLATE_JS).replace("__DARK__", DARK_JS).replace("__CSS__", _json.dumps(css())).replace("__FRAME__", _json.dumps(FRAME_HTML)).replace("__BGS__", _json.dumps(_rb.client_entries(), separators=(",", ":"))).replace("__OLDBG__", _json.dumps(list(_rb.OLD_IDS))))
V = _hashlib.sha256(ASSET.encode("utf-8")).hexdigest()[:10]
PATH = f"/{FOLDER}/alto-retro-{V}.js"
GUARD = "_altoRetro"


def retro_asset() -> tuple[str, str]:
    """(file name under /retro/, the script) for the site (palace_assets.ASSETS)."""
    return PATH.rsplit("/", 1)[1], ASSET
