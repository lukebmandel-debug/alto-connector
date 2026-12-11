"""The phone at rest: the page, and two small controls (Luke, 2026-10-24).

Luke on the phone's tiles: "Still too much clutter, especially on system format"; of the round-3 mockups he picked
"A + fade, but its a little too minimal right now and looks unbalanced". So on every format a phone opens (a timeline or
an outline one card at a time or whole, the System, the horizontal timeline, the Memory Blueprint and the Memory Atlas):

  * at rest only two controls, the same size and look, one in each bottom corner: FIND (bottom-left) opens a full-screen
    search sheet, MENU (bottom-right) the drawer. A horizontal timeline's step bar sits between them. Round, square in
    Retro (Luke's square Retro controls).
  * MAP, INFO ("How to use"), FILTER, NOTES, MARK and each format's own controls (the System's looks and toggles, the
    Atlas's Tour / World) are square buttons in the MENU grid; MARK and NOTES come back on an enlarged card, where
    there is text to mark (the detail page's own BACK and FIND are its own).
  * the controls fade after a few seconds without a touch; any touch brings them back, and a control still answers its
    first tap. Nothing fades while a finger is down, a field has the keyboard or a panel / drawer / sheet is open.
    With reduced motion they stay put (no fade at all).
  * search is a sheet, never a bar on the page (Luke: "I don't want search up at the top ... But I also don't want search
    at the bottom because then when the keyboard pops up, it moves"): its field pinned at the top, results under it,
    Done closes it, the page under it never moves. It is the phone's own search (alto-search-mobile) dressed full screen.
  * the System at rest is the chart: moons' and satellites' names wait for a closer look, rings and paths sit back.
  * the Memory Map keeps its own Apple-Maps page and its bottom search sheet; only its zoom pill goes (a pinch zooms).

Like the whole view (phone.py) this is a hosted script (/phone/alto-phone-min-<hash>.js), fetched synchronously in
<head> on a phone, so its rules are in before Safari first lays the page out; a page whose file cannot be had (an exported
copy, an Artifact preview) keeps the tiles it had before. ?pm=0 on a phone shows the page without it (QA).
"""
from __future__ import annotations

import hashlib as _hashlib
import json as _json

from .phone import FOLDER, _slim

GUARD = "_altoPhoneMin"

# ── in every page's <head> (a phone only) ──
HEAD_JS = r"""(function(){var q=location.search;if(!(/Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent)||/[?&]mobile/.test(q))||/[?&]pm=0/.test(q))return;__LOAD__})();"""

X = ":not(#_):not(#__)"          # outranks the phone design's own rules (and phone.py's remap of them) whatever their order
P = "html.pmin:is(.mobile,.phone-whole)"
WH = "html.pmin:is(.phone-whole,.bldg-open,.wpal-open)"    # a page seen whole (System, horizontal timeline, Blueprint, Atlas, a switched timeline)
C = "#pmin-find,#hamburger-tab"   # the two controls

CSS = r"""
/* at rest: the controls that move into the MENU grid */
P :is(#minimap-toggle,#tutorial-toggle,#filter-toggle,#hl-mode-btn,#notes-toggle,#hl-color-palette,#sol-ctl,#sol-tour,#scroll-hint)X{display:none !important;}
P:not(.msearch-open) #m-search X{opacity:0 !important;pointer-events:none !important;}
P:not(.detail-open) #detail-back-fixed X{display:none !important;}
WH #timeline-label-bar X,WH #bldg-root :is(.bl-zoom,.bl-head :is(.bl-sub,.bl-note)),WH #wpal-root :is(.wp-ctl,.wp-key),html.pmin #pal-mmap .pm-zoom{display:none !important;}
/* an enlarged card: MARK and NOTES come back (there is text to mark), on the right rail above MENU */
P.detail-open :is(#hl-mode-btn,#notes-toggle)X{display:flex !important;}
P.detail-open.hl-mode #hl-color-palette X{display:flex !important;}
/* the two controls: one size, one look, one in each bottom corner */
P :is(C)X{position:fixed !important;top:auto !important;bottom:calc(14px + env(safe-area-inset-bottom,0px)) !important;width:44px !important;height:44px !important;min-width:0 !important;
  min-height:0 !important;padding:0 !important;margin:0 !important;transform:none !important;border-radius:22px !important;border:1px solid var(--border,rgba(127,127,127,.3)) !important;
  display:flex !important;flex-direction:column !important;align-items:center !important;justify-content:center !important;gap:0 !important;box-sizing:border-box !important;z-index:296 !important;
  -webkit-tap-highlight-color:transparent;}
P #pmin-find X{left:14px !important;right:auto !important;}
P #hamburger-tab X{right:14px !important;left:auto !important;}
P :is(C) span X{display:none !important;}
P :is(C) svg X{width:18px !important;height:18px !important;}
html.pmin.alto-retro :is(C)X,html.pmin.sk-retro :is(C)X{border-radius:0 !important;}
/* MENU stays on a detail page too (B-1204-PHONEDETAIL: Luke's "missing toggles": with it hidden a detail page had no way to the look, dark / light, background, filter,
   map or "How to use").
   On a detail page the toggles are edge tabs again, flush to the screen's sides as the phone had them before the at-rest design (B-1204-OVERFLOW, Luke: "still not
   attached to the sides missing map and whatever used to be on top right"): MAP top-left and MENU top-right under the header or names strip (--pm-rtop, measured),
   FIND bottom-left, MARK and NOTES bottom-right. The text keeps clear of them by even gutters (--pm-gut), never by a band; only the floating "Back to" (or the names
   pill) is at the foot, and the text scrolls on under it to the screen's bottom */
P.detail-open #minimap-toggle X{display:flex !important;}
P.detail-open :is(#minimap-toggle,#search-toggle,#hamburger-tab,#hl-mode-btn,#notes-toggle)X{position:fixed !important;width:44px !important;min-width:44px !important;height:50px !important;min-height:0 !important;
  margin:0 !important;padding:4px 0 !important;transform:none !important;box-sizing:border-box !important;flex-direction:column !important;align-items:center !important;justify-content:center !important;gap:3px !important;z-index:296 !important;}
P.detail-open :is(#minimap-toggle,#search-toggle)X{left:env(safe-area-inset-left,0px) !important;right:auto !important;border-left:0 !important;border-radius:0 8px 8px 0 !important;}
P.detail-open :is(#hamburger-tab,#hl-mode-btn,#notes-toggle)X{right:env(safe-area-inset-right,0px) !important;left:auto !important;border-right:0 !important;border-radius:8px 0 0 8px !important;}
html.pmin.detail-open:is(.alto-retro,.alto-holo,.sk-retro) :is(#minimap-toggle,#search-toggle,#hamburger-tab,#hl-mode-btn,#notes-toggle)X{border-radius:0 !important;}
P.detail-open :is(#minimap-toggle,#hamburger-tab)X{top:var(--pm-rtop,calc(60px + env(safe-area-inset-top,0px))) !important;bottom:auto !important;}
P.detail-open :is(#search-toggle,#notes-toggle)X{top:auto !important;bottom:calc(14px + env(safe-area-inset-bottom,0px)) !important;}
P.detail-open #hl-mode-btn X{top:auto !important;bottom:calc(70px + env(safe-area-inset-bottom,0px)) !important;}
P.detail-open #hamburger-tab span X{display:block !important;}
/* the page box runs to the screen's foot (and on under Safari's bar where the page has that runway); its padding lets the last line scroll up clear of what floats at
   the foot (--pm-dock: from the page box's foot to the top of "Back to", the names pill or the step bar, measured) */
P.detail-open #detail-page X{padding-bottom:calc(var(--pm-dock,44px) + 28px) !important;}
html.pmin.phone-whole.detail-open.pmin-dtop #detail-page X{top:var(--pm-dtop) !important;}
/* the Whole view's "Back to" pill: floating low between FIND and NOTES */
html.pmin.phone-whole.detail-open #alto-back-prev X{--bp-page:1;position:absolute !important;top:12px !important;bottom:auto !important;left:50% !important;right:auto !important;transform:translateX(-50%) !important;max-width:calc(100vw - 140px) !important;min-height:44px !important;box-sizing:border-box !important;}
/* (B-1211-BACKPILL, Luke: "Bottom bar is back incorrectly": the Whole view's "Back to <name>" floated over the foot of the text, on top of the lines being read. It lives in the page's own top margin and scrolls away, as in the card view; the page reserves its room with padding) */
html.pmin.phone-whole.detail-open:has(#alto-back-prev:not([hidden])) #detail-page X{padding-top:76px !important;}
/* nothing reaches past the screen's sides: a closed drawer or NOTES panel waiting at +100vw made the body twice the screen's width, which Mobile Safari can take as the page's width */
html.pmin:is(.mobile,.phone-whole) body X{overflow-x:clip !important;}
P.detail-open #pmin-find X{display:none !important;}
/* it floats over the text now, so in Holographic (whose buttons are see-through) it has the panels' own near-opaque ground, never the words showing through it */
html.pmin.alto-holo.detail-open #alto-back-prev X{background-color:var(--panel-glass-bg) !important;}
html.pmin.mobile.detail-open #alto-back-prev X{max-width:calc(100vw - 140px) !important;}   /* (the pill between them: clear of FIND and of NOTES) */
/* the horizontal timeline's step bar: low between the corners */
/* (centred between the corner tiles, 70 px each side, and the island's insets; at most 360 px, so on its side it is a bar, not a 734 px rail) */
html.pmin.phone-whole #lanes-nav X{left:50% !important;right:auto !important;width:min(360px,calc(100vw - 140px - var(--sh-left,0px) - var(--sh-right,0px))) !important;max-width:none !important;transform:translateX(-50%) !important;box-sizing:border-box !important;bottom:calc(18px + env(safe-area-inset-bottom,0px)) !important;}
/* a Blueprint's or an Atlas's plan starts under the header (the tiles that sat there are gone) */
WH #bldg-root :is(.bl-head,.bl-tabs){top:62px !important;}
WH #bldg-root .bl-head{font-size:12px !important;padding:8px 12px !important;max-width:calc(100% - 96px) !important;}
/* the fade */
/* (sim1111h A2: the first tap after the fade was swallowed, 4 of 4. Safari's tap-to-click watches for content that a touch makes VISIBLE and, when clickable content
   appears, treats the touch as a hover and sends no click; to it "hidden" is display:none, visibility:hidden or opacity 0. The controls rest at .01, which no eye
   sees and Safari does not count as hidden, so waking them is not "content appearing" and the tap that wakes them also acts) */
html.pmin :is(C,#lanes-nav,#hl-mode-btn,#notes-toggle,#search-toggle,#minimap-toggle,#pal-mmap .pm-close)X{transition:opacity .6s ease !important;}
html.pmin.pmin-idle :is(C,#lanes-nav,#hl-mode-btn,#notes-toggle,#search-toggle,#minimap-toggle,#pal-mmap .pm-close)X{opacity:.01 !important;}
@media (prefers-reduced-motion:reduce){html.pmin :is(C,#lanes-nav,#hl-mode-btn,#notes-toggle,#search-toggle,#minimap-toggle,#pal-mmap .pm-close)X{transition:none !important;}}
/* the search sheet: full screen, its field pinned at the top */
P.msearch-open #m-search X{position:fixed !important;top:0 !important;bottom:auto !important;left:0 !important;right:0 !important;transform:none !important;width:auto !important;max-width:none !important;
  height:calc(60px + env(safe-area-inset-top,0px)) !important;padding:env(safe-area-inset-top,0px) 12px 0 !important;border-radius:0 !important;z-index:9001 !important;opacity:1 !important;
  display:flex !important;align-items:center !important;background:var(--surface,#fff) !important;box-shadow:0 1px 0 var(--border) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
P.msearch-open #m-search input X{flex:1;height:40px;border-radius:12px;padding:0 12px;background:color-mix(in srgb,var(--text) 7%,transparent);border:0;}
P.msearch-open #m-search-results X{display:block !important;position:fixed !important;top:calc(60px + env(safe-area-inset-top,0px)) !important;bottom:0 !important;left:0 !important;right:0 !important;
  transform:none !important;width:auto !important;max-width:none !important;max-height:none !important;border-radius:0 !important;z-index:9000 !important;background:var(--surface,#fff) !important;overflow-y:auto !important;}
html.pmin.alto-retro.msearch-open :is(#m-search,#m-search-results)X{background:#000 !important;}
P.msearch-open :is(C)X{opacity:0 !important;pointer-events:none !important;}
/* a result's kind tag is a small pill over its title, not a full-width empty box that reads as a field (F15) */
P :is(#m-search-results,#msp-results) .sr-kind X{display:block !important;width:fit-content !important;max-width:100% !important;margin:0 0 5px !important;}
#pmin-done{display:none;}
P.msearch-open #pmin-done{display:block;flex:none;margin-left:10px;font:600 16px -apple-system,system-ui,sans-serif;color:var(--accent,#6d5bd0);background:none;border:0;padding:8px 2px;}
/* the open MENU: every item a square button, icon over its name, three to a row; the section names run across */
P #nav-drawer X{width:min(330px,88vw) !important;max-width:88vw !important;}
P #nav-drawer-body X{display:grid !important;grid-template-columns:repeat(3,1fr);gap:8px;padding:12px !important;align-content:start;}
P #nav-drawer-body>:not(.drawer-btn)X{grid-column:1/-1;margin:6px 2px 0 !important;}
P #nav-drawer-body .drawer-btn X{aspect-ratio:1;width:auto !important;min-width:0 !important;height:auto !important;min-height:0 !important;margin:0 !important;display:flex !important;
  flex-direction:column !important;align-items:center !important;justify-content:center !important;gap:7px;padding:8px 4px !important;border-radius:14px !important;text-align:center !important;}
html.pmin.alto-retro #nav-drawer-body .drawer-btn X{border-radius:0 !important;}
P #nav-drawer-body .drawer-btn>* X{border:0 !important;margin:0 !important;padding:0 !important;flex:none !important;}
P #nav-drawer-body .drawer-btn .drawer-icon X{width:auto !important;height:24px !important;display:flex !important;align-items:center;justify-content:center;font-size:20px;}
html.pmin:not(.has-filter-tab) #pmin-filter-toggle{display:none !important;}
P #nav-drawer-body #drawer-timeline-btn .drawer-icon X{font-size:13px !important;letter-spacing:.04em;}
/* a word tile (no icon) is at least 44 pt and fills its grid row, so a row mixing word and icon tiles is one height (B16) */
P #nav-drawer-body .drawer-btn.pmin-word X{aspect-ratio:auto;height:auto !important;min-height:44px !important;align-self:stretch;}
P #nav-drawer-body .drawer-btn.pmin-word .drawer-icon X{display:none !important;}
/* "Back to the timeline" does something only from the Overview or a detail page: on the timeline itself it is not offered (F13) */
P:not(.detail-open):not(.summary-open) #nav-drawer-body #drawer-timeline-btn X{display:none !important;}
P #nav-drawer-body .drawer-btn .drawer-label X{font-size:11.5px !important;line-height:1.2 !important;letter-spacing:.02em;text-align:center !important;white-space:normal !important;}
/* the System at rest is the chart */
html.pmin.alto-solar #world .node:is([data-solar=moon],[data-solar=sat]):not(.focused):not(.ph-hover)>.sol-lbl{opacity:0 !important;}
html.pmin.alto-solar #canvas:not(.focus-mode) :is(#solar-svg,#river-svg){opacity:.22 !important;}
/* nothing position:fixed on the screen's edges (B-1211-SAFARIBAR, Luke: "the bottom Safari bar", "the page cuts off early"): Safari (iOS 26 on) paints a flat strip over
   its toolbar, with the page cut off at its top edge, whenever a fixed or sticky piece sits at that edge, and shows the page's own pixels under it otherwise (the
   runway's recipe, engine_patches.py mobile-runway-behind-bars: every piece of fixed chrome is absolute in the body, same place on screen as the runway pins the page 80 px down).
   This layer put its edge tabs and the names pill back to fixed with higher specificity than the runway's absolute; on the runway they are absolute again, last word */
P.rw :is(#pmin-find,#hamburger-tab,#search-toggle,#notes-toggle,#hl-mode-btn,#minimap-toggle,#node-nav-bar,#timeline-label-bar,#detail-back-fixed,#lanes-nav,#m-search)X{position:absolute !important;}
html.pmin.rw:is(.mobile,.phone-whole) :is(#timeline-label-bar,#node-nav-bar):not(#_):not(#_):not(#_):not(#_):not(#_):not(#_):not(#_){position:absolute !important;}   /* (the names row: its own rules carry five ids) */
"""


# ── a phone held on its side (Luke 2026-11-11, Art sheet 1111b option 5-C; audit rows C1, C3, W2, F5, H1) ──
# Safari's bars leave the page about 250 pt of 402; the portrait header (52 pt title row + 44 pt prev/next strip) and a card laid out like the portrait one used
# most of it. On a phone on its side: ONE 44 pt header row (clef, previous name, title, next name, wordmark, all kept) and the one-card view's card laid out as a
# two-page spread (unit, kind, title and the chips on the left, the text on the right at about 60 characters a line, scrolling inside its page), 16 pt clear of the
# safe edges and clear of the two corner controls. The row is the page's own glass at its own place, never a painted bar. Portrait is not touched.
LAND_MQ = "@media (orientation:landscape) and (max-height:480px)"
LAND = r"""
:root{--ls-l:max(var(--sh-left,0px),env(safe-area-inset-left,0px));--ls-r:max(var(--sh-right,0px),env(safe-area-inset-right,0px));--ls-cx:calc(var(--ls-l) + 66px);--ls-cy:calc(var(--ls-r) + 66px);}
/* the header row: one 44 pt row */
LH #nav@@{height:44px !important;min-height:0 !important;padding:0 !important;box-sizing:border-box !important;}
LH #nav .brand-mark@@{translate:none !important;left:calc(var(--ls-l) + 16px) !important;right:auto !important;top:50% !important;height:34px !important;}
LH #nav>svg:not(.brand-mark)@@{translate:none !important;right:calc(var(--ls-r) + 16px) !important;left:auto !important;top:50% !important;height:22px !important;}
LH #nav .title@@{position:absolute !important;left:calc(50% + (var(--ls-l) - var(--ls-r)) / 2) !important;top:50% !important;transform:translate(-50%,-50%) !important;flex:none !important;width:auto !important;
  max-width:24% !important;font-size:15px !important;line-height:1.2 !important;text-indent:0 !important;white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;margin:0 !important;padding:0 !important;}
/* the horizontal timeline has no prev/next names in this row, so its title takes the whole run between the clef and the wordmark: one line, else two, else an ellipsis (phone audit B13) */
html.pmin.alto-lanes:is(.mobile,.phone-whole) #nav .title@@{max-width:calc(100% - var(--ls-l) - var(--ls-r) - 176px) !important;white-space:normal !important;display:-webkit-box !important;-webkit-box-orient:vertical !important;-webkit-line-clamp:2 !important;font-size:13px !important;line-height:1.15 !important;text-align:center !important;}
LH #timeline-label-bar@@{top:0 !important;height:44px !important;left:0 !important;right:0 !important;padding:0 var(--ls-r) 0 var(--ls-l) !important;box-sizing:border-box !important;background:none !important;border:0 !important;
  box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;pointer-events:none !important;z-index:106 !important;}
LH #timeline-label-bar :is(#tlb-prev,#tlb-next)@@{pointer-events:auto !important;min-width:0 !important;font-size:12px !important;}
LH #tlb-prev@@{padding:0 10px 0 62px !important;}
LH #tlb-next@@{padding:0 84px 0 10px !important;}
LH #tlb-divider@@{flex:0 0 26% !important;width:26% !important;background:none !important;height:100% !important;pointer-events:none !important;}
LH #timeline-label-bar .wrap-pill@@{max-width:100% !important;margin:0 !important;overflow:hidden !important;text-overflow:ellipsis !important;}
LH #summary-wrap@@{top:44px !important;}
LH #summary-wrap.open@@{max-height:calc(100vh - 44px) !important;height:calc(100vh - 44px) !important;}
/* the corner controls move in by the safe insets themselves (the shell's translate would add them twice) */
LC :is(#pmin-find,#hamburger-tab)@@{translate:none !important;}
LC #pmin-find@@{left:calc(var(--ls-l) + 14px) !important;}
LC #hamburger-tab@@{right:calc(var(--ls-r) + 14px) !important;}
/* the card: a spread, 16 pt clear of the safe edges and of the two corner controls, under the row. Not a card the Memory Atlas has borrowed (.wp-bnode): it sizes and places its own (phone audit B5, 2026-11-26: the spread's height and 170 px unit padding ran it off the screen and stacked its unit label a letter a line) */
LC.focus-mode:not(.detail-open) .node.mobile-featured:not(.wp-bnode)@@{left:calc(50% + (var(--ls-l) - var(--ls-r)) / 2) !important;top:calc(52px + (100dvh - 64px) / 2) !important;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card@@{box-sizing:border-box !important;width:calc(100vw - var(--ls-cx) - var(--ls-cy)) !important;height:calc(100dvh - 64px) !important;max-height:none !important;min-height:0 !important;
  overflow:hidden !important;padding:12px 18px 12px !important;display:grid !important;grid-template-columns:minmax(0,38%) minmax(0,1fr);grid-template-rows:minmax(34px,auto) auto minmax(0,1fr) auto;column-gap:22px;align-content:stretch;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>*@@{grid-column:1 / -1;min-width:0;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>.node-unit@@{grid-column:1 / -1;grid-row:1;position:static !important;margin:0 0 4px !important;padding:0 170px 0 0 !important;letter-spacing:.1em !important;line-height:1.4 !important;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>.node-tag@@{grid-column:1;grid-row:2;margin:0 0 4px !important;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>.node-title@@{grid-column:1;grid-row:3;align-self:start;margin:0 !important;font-size:20px !important;line-height:24px !important;max-height:100%;overflow-y:auto;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>.node-footer@@{grid-column:1;grid-row:4;align-self:end;margin:8px 0 0 !important;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>.node-desc@@{grid-column:2;grid-row:2 / 5;align-self:stretch;max-height:none !important;height:auto !important;min-height:0;overflow-y:auto !important;
  -webkit-overflow-scrolling:touch;padding:2px 0 0 !important;margin:0 !important;font-size:14px !important;line-height:1.55 !important;overscroll-behavior:contain;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .node-card>.node-order@@{position:absolute !important;top:12px !important;right:18px !important;left:auto !important;}
LC.focus-mode .node.mobile-featured:not(.wp-bnode) .sp-tag@@{top:12px !important;right:124px !important;bottom:auto !important;}
/* a detail page on its side (sim1111h): the text keeps clear of the island (its symbol and first letters were under it), and the "Back to" pill, which lay on the
   first line of the summary on so short a screen, sits in the page's own empty top margin at the right */
/* (sim1112a R1: --dp-il / --dp-ir tell a style what the page's side padding gained, so a plate laid behind the text column (Holo on one of its own backgrounds) can run on to the page's
   edges under the island, as it does upright; inset, a 124 pt band of the bare scene rode between the two pages of a swipe) */
/* (sim1112b S4: scrolled, FIND lay on the first letter of a heading and MARK touched the end of a line. FIND, MARK and NOTES stand 14 pt inside the insets and are up to 45 pt
   wide: the text column runs between their two columns, 65 pt in from each inset, so nothing is ever under a tile wherever the page is scrolled to) */
LC.detail-open #detail-page@@{--dp-il:calc(var(--ls-l) + 47px);--dp-ir:calc(var(--ls-r) + 47px);padding-left:calc(var(--ls-l) + 65px) !important;padding-right:calc(var(--ls-r) + 65px) !important;}
/* (sim1112a: the names strip stood at the upright header's 52 pt under this 44 pt row: a pale 8 pt strip of bare ground between the two. It hangs from the row, and the page from it) */
/* (phone navbar B, Luke 2026-11-12: the detail page's names join the title row as the card view's do; the page starts under the 44 pt row) */
LC #node-nav-bar@@{top:0 !important;height:44px !important;min-height:0 !important;left:0 !important;right:0 !important;width:auto !important;padding:0 var(--ls-r) 0 var(--ls-l) !important;box-sizing:border-box !important;
  background:none !important;border:0 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;pointer-events:none !important;z-index:106 !important;}
LC #node-nav-bar :is(#nav-prev-label,#nav-next-label)@@{pointer-events:auto !important;min-width:0 !important;font-size:12px !important;}
LC #nav-prev-label@@{padding:0 10px 0 104px !important;justify-content:flex-start !important;}
LC #nav-next-label@@{padding:0 84px 0 10px !important;justify-content:flex-end !important;}
LC #nav-bar-divider@@{flex:0 0 26% !important;width:26% !important;background:none !important;height:100% !important;pointer-events:none !important;}
LC.detail-open #detail-page@@{top:44px !important;}
LC.detail-open #alto-back-prev@@{--bp-page:1;position:absolute !important;left:auto !important;right:calc(var(--ls-r) + 18px) !important;bottom:auto !important;top:6px !important;transform:none !important;max-width:42vw !important;padding:8px 14px !important;}
/* the focus button: in the card's top-right corner, between DONE and the number (it was above the card, on the strip) */
LC #af-btn@@{left:auto !important;top:calc(52px + 5px) !important;right:calc(var(--ls-cy) + 74px) !important;}
"""


# ── the prev / next names, one glass pill at the bottom (Luke 2026-11-12, Art sheet 1112-navbar, option B) ──
# The card view's strip (#timeline-label-bar) and the detail page's (#node-nav-bar) were a 44 pt band of the unit's colour under the header: a 96 pt blue block. Upright, both
# are now ONE glass pill at the foot between FIND and MENU (the lanes step bar's place and glass); the header is clear and the unit colour stays only as the progress hairline
# along the pill's foot. A name that wraps onto a second line grows the pill from 44 to 52 pt; past two lines it is cut with an ellipsis and a press-and-hold shows it whole.
# On its side the names stay in the title row (LAND above). The tokens --nb-* are a style's own (Retro, Holo below).
PORT_MQ = "@media not all and (orientation:landscape) and (max-height:480px)"
NB_K = ":not(#_)" * 5
NB_BAR = ":is(#timeline-label-bar,#node-nav-bar)"
NB_LAB = ":is(#tlb-prev,#nav-prev-label,#tlb-next,#nav-next-label)"
NB_PREV = ":is(#tlb-prev,#nav-prev-label)"
NB_NEXT = ":is(#tlb-next,#nav-next-label)"
NB_DIV = ":is(#tlb-divider,#nav-bar-divider)"
NB_TOK = r"""
html.pmin{--nb-g:var(--card-glass-bg,rgba(255,255,255,.56));--nb-bd:var(--card-glass-border,var(--border));--nb-r:22px;--nb-sh:0 10px 26px var(--node-rest-shadow,rgba(60,60,120,.16)),inset 0 0 0 .5px var(--card-glass-rim,transparent);
  --nb-bf:blur(18px) saturate(190%) brightness(var(--card-glass-bright,1));--nb-track:color-mix(in srgb,var(--muted,#888) 35%,transparent);--nb-u:var(--accent,#5b5fd6);--nb-ink:var(--text);--nb-pg:color-mix(in srgb,var(--bg) 82%,transparent);
  --nb-dt:var(--detail-glass-tint,rgba(246,247,251,.62));--nb-gd:linear-gradient(var(--nb-dt),var(--nb-dt)),linear-gradient(var(--nb-dt),var(--nb-dt)),linear-gradient(var(--nb-dt),var(--nb-dt));
  --bo-g:#2f5d3a;--bo-ink:#fff;--bo-r:20px;--bo-sh:0 6px 20px rgba(0,0,0,.28);--bo-f:Georgia,serif;}
html.pmin.dark{--bo-g:#1f3e2a;}
html.pmin.alto-retro{--nb-g:rgba(0,0,0,.92);--nb-bd:rgba(217,174,85,.6);--nb-r:0px;--nb-sh:0 0 0 0 transparent;--nb-bf:none;--nb-track:rgba(217,174,85,.25);--nb-u:#d9ae55;--nb-ink:#efe6cf;--nb-gd:#000;--bo-g:#000;--bo-ink:#efe6cf;--bo-r:0px;--bo-sh:0 0 0 1px rgba(217,174,85,.55);--bo-f:var(--rt-f,Georgia,serif);}
html.pmin.alto-holo{--nb-g:rgba(var(--ho-bgrgb),.86);--nb-bd:rgba(var(--ho-rgb),.55);--nb-r:3px;--nb-sh:0 0 14px rgba(var(--ho-rgb),.22);--nb-bf:none;--nb-track:rgba(var(--ho-rgb),.22);--nb-u:rgb(var(--ho-rgb));--nb-ink:var(--text);--nb-gd:rgb(var(--ho-bgrgb));--bo-g:rgb(var(--ho-bgrgb));--bo-ink:var(--text);--bo-r:0px;--bo-sh:0 0 0 1px rgba(var(--ho-rgb),.55);}
/* the hairline's colour is the unit's, read on the bar itself (the bar carries --nb-unit); Retro and Holo keep their own one colour */
html.pmin.mobile:not(.phone-whole):not(.alto-retro):not(.alto-holo) :is(#timeline-label-bar,#node-nav-bar){--nb-u:var(--nb-unit,var(--accent,#5b5fd6));}
.nb-t{display:block;min-width:0;overflow:hidden;text-overflow:ellipsis;}
html.pmin #nb-full{position:fixed;left:50%;transform:translateX(-50%);z-index:9100;max-width:calc(100vw - 32px);box-sizing:border-box;padding:9px 14px;border-radius:min(var(--nb-r),14px);font-size:13px;line-height:1.3;text-align:center;
  background:var(--nb-g);border:1px solid var(--nb-bd);box-shadow:var(--nb-sh);-webkit-backdrop-filter:var(--nb-bf);backdrop-filter:var(--nb-bf);color:var(--nb-ink);pointer-events:none;}
html.pmin.alto-retro #nb-full,html.pmin.alto-holo #nb-full{background:#000;}
html.pmin.alto-holo #nb-full{background:rgb(var(--ho-bgrgb));}
"""
NB_ALL = r"""
/* a phone panel is opaque in every look (no text on text): Holo's and Retro's panel grounds were .98 / .97, so the card faintly showed; desktop keeps its own */
html.pmin.alto-holo@@{--panel-glass-bg:rgb(var(--ho-sfrgb));}
html.pmin.alto-retro@@{--panel-glass-bg:rgb(3,4,7);}
/* a title of three lines ends in an ellipsis in every look (the engine's own rule is copied for the whole view without its -webkit-line-clamp, so it is set here) */
html.pmin #nav .title.ttl-2:not(#_):not(#__){-webkit-line-clamp:2 !important;}
/* the header is clear: no unit colour (Classic); on a detail page it takes the page's own ground so the text can pass under it */
CL #nav@@{background:none !important;border-bottom-color:transparent !important;box-shadow:none !important;}
CL #nav@@::before{background:transparent !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;bottom:0 !important;}
CL.detail-open #nav@@::before{background:var(--nb-pg) !important;-webkit-backdrop-filter:var(--nb-bf) !important;backdrop-filter:var(--nb-bf) !important;}
PREV@@::before,NEXT@@::after{content:'' !important;display:block !important;flex:none !important;width:8px !important;height:8px !important;border:0 solid currentColor !important;border-width:0 0 1.6px 1.6px !important;transform:rotate(45deg) !important;position:static !important;background:none !important;opacity:.9;}
NEXT@@::after{transform:rotate(-135deg) !important;}
/* one type for the names in every style, upright and on its side: mixed case, no tracking, the card view's face (Retro and Holo set the detail page's in spaced capitals, which wrapped nine names in ten) */
LAB@@{gap:5px !important;color:var(--nb-ink) !important;background:none !important;box-shadow:none !important;border:0 !important;font-family:Georgia,serif !important;font-weight:400 !important;font-style:normal !important;letter-spacing:normal !important;text-transform:none !important;}
/* "Back to Overview" was a flat green band from edge to edge under the header: it is the "Back to" pill of each style, under the header (Board 2026-11-12: no flat colour bands) */
BTO@@{position:fixed !important;top:calc(58px + env(safe-area-inset-top,0px)) !important;left:50% !important;right:auto !important;bottom:auto !important;transform:translateX(-50%) !important;width:max-content !important;max-width:calc(100vw - 110px) !important;
  height:auto !important;min-height:0 !important;box-sizing:border-box !important;margin:0 !important;padding:10px 16px !important;border:0 !important;border-radius:var(--bo-r) !important;background:var(--bo-g) !important;color:var(--bo-ink) !important;
  font:14px var(--bo-f) !important;letter-spacing:normal !important;text-transform:none !important;text-align:center !important;white-space:nowrap !important;box-shadow:var(--bo-sh) !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;
  overflow:visible !important;-webkit-tap-highlight-color:transparent;}
BTO@@::after{content:'' !important;position:absolute !important;inset:-5px -8px !important;background:none !important;}
/* the name that wraps round (first card's previous = the last) is set like the other half, with a small turn-back cue: no dark filled pill (F2) */
LAB .wrap-pill@@{background:none !important;color:inherit !important;box-shadow:none !important;border-radius:0 !important;padding:0 !important;font-size:inherit !important;}
LAB .wrap-pill@@{position:relative !important;padding-left:1.15em !important;}
LAB .wrap-pill@@::before{content:"\21BA";position:absolute;left:0;top:0;font-size:.9em;opacity:.7;}
"""

NB_PORT = r"""
/* the pill: fixed at the foot between FIND (14 + 44) and MENU, 10 pt clear of each. ONE height for a whole timeline: 52 pt if any of its names wraps at this width (html.nb-tall, set by the
   script below), else 44, so neither the pill nor a name moves on a swipe (Luke 2026-11-12: "the text shouldn't jump and the background shouldn't jump") */
BAR@@{position:fixed !important;top:auto !important;bottom:calc(14px + env(safe-area-inset-bottom,0px)) !important;left:68px !important;right:68px !important;width:auto !important;height:44px !important;min-height:0 !important;max-height:none !important;
  box-sizing:border-box !important;padding:0 !important;gap:0 !important;border-radius:var(--nb-r) !important;background:var(--nb-g) !important;border:0 !important;box-shadow:inset 0 0 0 1px var(--nb-bd),var(--nb-sh) !important;
  -webkit-backdrop-filter:var(--nb-bf) !important;backdrop-filter:var(--nb-bf) !important;overflow:hidden !important;z-index:290 !important;align-items:stretch !important;}
LAB@@{flex:1 1 0 !important;min-width:0 !important;align-self:stretch !important;height:auto !important;display:flex !important;align-items:center !important;gap:5px !important;box-sizing:border-box !important;padding:0 8px 1px !important;font:400 11px/1.2 Georgia,serif !important;
  letter-spacing:normal !important;text-transform:none !important;color:var(--nb-ink) !important;background:none !important;box-shadow:none !important;border:0 !important;white-space:normal !important;text-overflow:clip !important;-webkit-line-clamp:unset !important;-webkit-tap-highlight-color:transparent;}
PREV@@{justify-content:flex-start !important;text-align:left !important;padding-left:10px !important;}
NEXT@@{justify-content:flex-end !important;text-align:right !important;padding-right:10px !important;}
LAB .nb-t@@{display:-webkit-box !important;-webkit-box-orient:vertical !important;-webkit-line-clamp:2 !important;overflow:hidden !important;word-break:break-word !important;white-space:normal !important;}
LAB .wrap-pill@@{flex:0 1 auto !important;min-width:0 !important;margin:0 !important;}
/* both halves follow one rule: up to two lines, then an ellipsis (the wrap-round name was cut to one) */
LAB .wrap-pill@@{display:-webkit-box !important;-webkit-box-orient:vertical !important;-webkit-line-clamp:2 !important;overflow:hidden !important;word-break:break-word !important;white-space:normal !important;text-overflow:ellipsis !important;}
TALL BAR@@{height:52px !important;}
/* on a detail page the text passes under the pill: its ground is solid there (Retro, Holo), the page's own ground with the blur in Classic; the card view keeps the glass */
html.pmin.mobile:not(.phone-whole).detail-open #node-nav-bar@@{background:var(--nb-gd) !important;}
DIV@@{align-self:center !important;flex:none !important;width:1px !important;height:22px !important;background:var(--nb-track) !important;}
/* Classic: on a detail page the pill is the page's own ground, opaque, so the text being read never shows through it (phone audit B8) */
CL.detail-open #node-nav-bar@@{background:var(--panel-glass-bg) !important;}
/* a panel or sheet is open: the pill is gone, not faded (B4); it comes back when the panel closes */
html.pmin.mobile:not(.phone-whole):has(#notes-panel.open,#minimap-wrap.expanded,#tutorial-wrap.expanded,#nav-drawer.open,#summary-wrap.open,#ef-panel.open,#msp.open) :is(#timeline-label-bar,#node-nav-bar)@@{visibility:hidden !important;}
/* and FIND / MENU too: a panel has its own close, and the two tiles never sit on its text (Board 2026-11-27) */
html.pmin:has(#notes-panel.open,#minimap-wrap.expanded,#tutorial-wrap.expanded,#nav-drawer.open,#summary-wrap.open,#ef-panel.open) :is(#pmin-find,#hamburger-tab)@@{visibility:hidden !important;}
/* it rests with the controls (the lanes step bar does) and comes back to a touch */
BAR@@{transition:opacity .6s ease !important;}
html.pmin.pmin-idle BAR@@{opacity:.01 !important;}
/* a detail page's prev/next names stay: they are its chrome, and faded to nothing the strip was an empty band under the header (horizontal timeline) or a missing pill (Luke 2026-11-29) */
html.pmin.pmin-idle.detail-open #node-nav-bar@@{opacity:1 !important;}
@media (prefers-reduced-motion:reduce){BAR@@{transition:none !important;}}
/* the unit colour, only as the progress hairline along the foot */
BAR@@::after{content:'' !important;position:absolute !important;left:var(--nb-hl,18px) !important;right:var(--nb-hl,18px) !important;bottom:5px !important;height:2px !important;border-radius:1px !important;pointer-events:none !important;
  background:linear-gradient(90deg,var(--nb-u) calc(var(--nb-p,0) * 100%),var(--nb-track) 0) !important;}
html.pmin.alto-retro,html.pmin.alto-holo{--nb-hl:12px;}
/* a detail page starts under the 52 pt header; "Back to" sits above the pill (its height, 44 or 52, is --nb-h) and never over it */
html.pmin.mobile:not(.phone-whole).detail-open #detail-page@@{top:calc(52px + env(safe-area-inset-top,0px)) !important;}
/* (the tiles now stand in the foot row, so the column no longer leaves room for them at the right: 20 pt each side, Luke 2026-11-29 "a bit more wide") */
/* the edge tabs (44 pt) stand at both sides, so the text column has one gutter each side, 50 pt (B-1204-OVERFLOW: a 40 pt right reserve on #detail-content for the old
   right rail, on top of the page's 20 pt, left the boxes 20 pt from the left and 60 pt from the right) */
html.pmin:is(.mobile,.phone-whole).detail-open #detail-content@@{padding-right:0 !important;box-sizing:border-box !important;}
html.pmin:is(.mobile,.phone-whole).detail-open #detail-page@@{padding-left:var(--pm-gut) !important;padding-right:var(--pm-gut) !important;}
html.pmin{--pm-gut:calc(50px + max(env(safe-area-inset-left,0px),env(safe-area-inset-right,0px)));}   /* (on its side, past the island too: one gutter both sides) */
/* with "Back to Overview" showing (it is in #app, not a sibling of the page, so :has), the page's text starts 48 pt under that pill as it does under the header without it */
html.pmin.mobile:not(.phone-whole).detail-open:has(#back-to-overview-bar.visible) #detail-page@@{padding-top:90px !important;}
html.pmin.mobile:not(.phone-whole) #summary-wrap@@{top:calc(52px + env(safe-area-inset-top,0px)) !important;}
html.pmin.mobile:not(.phone-whole) #summary-wrap.open@@{max-height:calc(100vh - 52px - env(safe-area-inset-top,0px)) !important;}
html.pmin.mobile:not(.phone-whole).detail-open #alto-back-prev@@{bottom:calc(14px + var(--nb-h,44px) + 10px + env(safe-area-inset-bottom,0px)) !important;}
/* "Back to <name>" lives in the page's own top margin and scrolls away with the content, as it does on its side (it was a fixed pill over the lines just above the nav pill). The page reserves its room with padding, so nothing is painted and the text never runs under it or over the nav pill (Board 2026-11-12) */
html.pmin.mobile:not(.phone-whole).detail-open #alto-back-prev@@{--bp-page:1;position:absolute !important;top:12px !important;bottom:auto !important;left:50% !important;transform:translateX(-50%) !important;}
html.pmin.mobile:not(.phone-whole).detail-open #alto-back-prev:not(#_):not(#__)@@{background:var(--bo-g) !important;color:var(--bo-ink) !important;border:0 !important;border-radius:var(--bo-r) !important;box-shadow:var(--bo-sh) !important;font:14px var(--bo-f) !important;letter-spacing:normal !important;text-transform:none !important;}   /* (the same look as "Back to Overview", whatever the page's own button rules say now it is in the page) */
html.pmin.mobile:not(.phone-whole).detail-open:has(#alto-back-prev:not([hidden])) #detail-page@@{padding-top:76px !important;}
html.pmin.mobile:not(.phone-whole).detail-open:has(#back-to-overview-bar.visible) #alto-back-prev@@{top:54px !important;}
html.pmin.mobile:not(.phone-whole).detail-open:has(#back-to-overview-bar.visible):has(#alto-back-prev:not([hidden])) #detail-page@@{padding-top:118px !important;}
/* the page sliding in under a swipe is a copy with its own pill taken out, so :has(#alto-back-prev) cannot see one: it reserves the room the page will have when it lands (a swipe always lands with a "Back to" pill), so the text and the ground do not move after the landing (Board: the text shouldn't jump and the background shouldn't jump) */
html.pmin.mobile:not(.phone-whole).detail-open #detail-page.det-peek@@{padding-top:76px !important;}
html.pmin.mobile:not(.phone-whole).detail-open:has(#back-to-overview-bar.visible) #detail-page.det-peek@@{padding-top:118px !important;}
html.pmin.mobile:not(.phone-whole) #nb-full{bottom:calc(14px + var(--nb-h,44px) + 12px + env(safe-area-inset-bottom,0px));}
"""
NB_LANDCSS = r"""
html.pmin.mobile:not(.phone-whole) #nb-full{top:calc(44px + 6px);}
/* on its side the names row has no ground and no border of its own in any style, and covers nothing in the header (Retro's black labels and Holo's bar hid the clef, the title and Alto) */
BAR@@{background:none !important;border:0 !important;box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
BAR@@::before,BAR@@::after{background:none !important;box-shadow:none !important;border:0 !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
/* "Back to Overview": in the page's empty top margin at the left of the text column, as "Back to" is at its right */
BTO@@{top:50px !important;left:calc(var(--ls-l) + 65px) !important;transform:none !important;max-width:42vw !important;padding:8px 14px !important;}
"""

def _nb(css: str, port: bool = True) -> str:
    """The pill's shorthand: BAR the two strips, LAB the four names, PREV / NEXT / DIV their parts, CL Classic only, @@ the specificity that outranks the phone design and the three styles."""
    css = _slim(css)
    base = "html.pmin.mobile:not(.phone-whole)"
    for a, b in (("CL.", base + ":not(.alto-retro):not(.alto-holo)."), ("CL ", base + ":not(.alto-retro):not(.alto-holo) "), ("html.pmin.pmin-idle BAR@@", "html.pmin.pmin-idle " + NB_BAR + "@@"),
                 ("TALL BAR@@", "html.pmin.mobile.nb-tall:not(.phone-whole) " + NB_BAR + "@@"), ("BTO@@", base + " #back-to-overview-bar@@"),
                 ("LAB .nb-t", base + " " + NB_LAB + " .nb-t"), ("LAB .wrap-pill", base + " " + NB_LAB + " .wrap-pill"),
                 ("BAR@@", base + " " + NB_BAR + "@@"), ("LAB@@", base + " " + NB_LAB + "@@"), ("PREV@@", base + " " + NB_PREV + "@@"), ("NEXT@@", base + " " + NB_NEXT + "@@"), ("DIV@@", base + " " + NB_DIV + "@@")):
        css = css.replace(a, b)
    return css.replace("@@", NB_K)

def _nb_port() -> str:
    """The upright pill's rules, inside one media query (the landscape rules above are the complement)."""
    return _slim(NB_TOK) + _nb(NB_ALL) + "\n" + PORT_MQ + "{\n" + _nb(NB_PORT) + "\n}\n" + LAND_MQ + "{" + _nb(NB_LANDCSS) + "}"


def _expand(css: str) -> str:
    """CSS's shorthand: P a phone page, WH a page seen whole, C the two controls, X the specificity that outranks the phone design."""
    css = _slim(css)
    for a, b in (("WH ", WH + " "), ("P.", P + "."), ("P ", P + " "), ("P:", P + ":"), (":is(C", ":is(" + C), (" X", X), (")X", ")" + X)):
        css = css.replace(a, b)
    return css

def _land() -> str:
    """The landscape rules (LAND), inside one media query: LC the one-card view, @@ the specificity that outranks the phone design."""
    css = _slim(LAND).replace("LC", "html.pmin.mobile:not(.phone-whole)").replace("LH", "html.pmin:is(.mobile,.phone-whole)").replace("@@", X)
    return LAND_MQ + "{\n" + css + "\n}"


# The two controls' glyphs: a magnifier for FIND (the search sheet), the engine's three lines for MENU
FIND_SVG = ('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round">'
            '<circle cx="8.6" cy="8.6" r="5.6"/><line x1="12.6" y1="12.6" x2="16.7" y2="16.7"/></svg>')

JS = r"""(function(){var de=document.documentElement;if(window._altoPhoneMin)return;window._altoPhoneMin=1;de.classList.add('pmin');
var st=document.createElement('style');st.id='alto-phone-min';st.textContent=__CSS__;(document.head||de).appendChild(st);
function last(){if(document.body&&st.parentNode!==document.body||st.nextElementSibling)document.body.appendChild(st);}
function $(i){return document.getElementById(i);}
/* FIND: the look of MENU, copied; it opens the phone's own search, dressed as a full-screen sheet */
function find(){var g=$('m-search-glyph'),w=$('m-search'),m=$('hamburger-tab');if(!g||!w||!m)return;var b=$('pmin-find');
if(!b){b=document.createElement('button');b.id='pmin-find';b.type='button';b.setAttribute('aria-label','Find');b.className=m.className;b.innerHTML=__FIND__;
var go=function(e){e.stopPropagation();var gg=$('m-search-glyph');if(gg)gg.click();};
/* a finger acts on touchend, as MENU does: iOS drops the click of a tap that brought a faded control back */
var t0=null;b.addEventListener('touchstart',function(e){var t=e.touches[0];t0=t&&[t.clientX,t.clientY];},{passive:true});
b.addEventListener('touchend',function(e){var t=e.changedTouches&&e.changedTouches[0],ok=t0&&(!t||Math.abs(t.clientX-t0[0])<10&&Math.abs(t.clientY-t0[1])<10);t0=null;if(!ok)return;e.preventDefault();go(e);},{passive:false});
b.addEventListener('click',go);m.parentNode.insertBefore(b,m);}
if(!$('pmin-done')){var d=document.createElement('button');d.id='pmin-done';d.type='button';d.textContent='Done';
d.addEventListener('click',function(e){e.stopPropagation();var i=w.querySelector('input');if(i)i.blur();setTimeout(function(){document.body.dispatchEvent(new MouseEvent('click',{bubbles:true}));if(de.classList.contains('msearch-open')){de.classList.remove('msearch-open');w.classList.remove('expanded');}},0);});w.appendChild(d);}}
/* MENU gains the controls that left the page: Map, Notes, Filter, (Highlight on a card), How to use, and a "View" list of
   the format's own (the System's looks and toggles, the Atlas's Tour / World), by their own names */
function grid(){var b=$('nav-drawer-body');if(!b)return;var at=$('drawer-view-btn')||$('drawer-scene-btn')||$('drawer-mode-btn');if(!at)return;
function row(txt,ic,fn,id){var r=document.createElement('button');r.type='button';r.className='drawer-btn';if(id)r.id=id;r.innerHTML='<span class="drawer-icon"></span><span class="drawer-label"></span>';
r.querySelector('.drawer-label').textContent=txt;if(ic)r.querySelector('.drawer-icon').innerHTML=ic;else r.classList.add('pmin-word');
r.addEventListener('click',function(e){e.stopPropagation();if(window.closeNavDrawer)closeNavDrawer();setTimeout(fn,0);});return r;}
/* each square as soon as its control exists (some come late: the System's FILTER leaves the desktop rail after load) */
var prev=at;[['minimap-toggle',document.documentElement.classList.contains('alto-palace')?'Map':'Index','&#9638;'],['notes-toggle','Notes','&#9776;'],['filter-toggle','Filter','&#9661;'],['tutorial-toggle','How to use','&#9432;']].forEach(function(s){
var el=$(s[0]),r=$('pmin-'+s[0]);if(!r){if(!el||el.hasAttribute('hidden'))return;var sv=el.querySelector('svg');
r=row(s[1],sv?sv.outerHTML:s[2],(s[0]==='minimap-toggle'||s[0]==='tutorial-toggle')?function(){tap($(s[0]));}:function(){$(s[0]).click();},'pmin-'+s[0]);}
if(prev.nextSibling!==r)prev.parentNode.insertBefore(r,prev.nextSibling);prev=r;});
if($('pmin-view'))return;var src=[].slice.call(document.querySelectorAll('#sol-ctl button,#wpal-root .wp-ctl button')).filter(function(x){return (x.textContent||'').trim().length>1;});if(!src.length)return;
var f=document.createDocumentFragment(),l=document.createElement('div');l.className='drawer-section-label';l.id='pmin-view';l.textContent='View';f.appendChild(l);
src.forEach(function(x){var v=x.querySelector('svg');f.appendChild(row(x.textContent.replace(/\s+/g,' ').trim().replace(/\s*(ON|OFF)$/,''),v?v.outerHTML:'',function(){x.click();}));});
prev.parentNode.insertBefore(f,prev.nextSibling);}
/* FIND wears MENU's look (glass, Retro's black and gold, dark or light), copied again whenever the page's look changes */
var LOOK=['backgroundColor','backgroundImage','borderColor','color','boxShadow','backdropFilter','webkitBackdropFilter'],lq=0;
function look(){lq=0;var m=$('hamburger-tab'),b=$('pmin-find');if(!m||!b)return;var c=getComputedStyle(m);LOOK.forEach(function(k){try{b.style[k]=c[k]}catch(e){}});}
new MutationObserver(function(){if(!lq)lq=requestAnimationFrame(look);}).observe(de,{attributes:true,attributeFilter:['class','data-theme','style']});
/* MAP answers a finger's touchend (the engine's list, the Memory Map's own page), not a click */
function tap(el){var e=new Event('touchend',{bubbles:true,cancelable:true});Object.defineProperty(e,'changedTouches',{value:[]});Object.defineProperty(e,'touches',{value:[]});el.dispatchEvent(e);}
/* the squares are checked again each time the drawer opens (a control may have come since) */
function hook(){var o=window.openNavDrawer;if(typeof o!=='function'||o._pmin)return;var w=function(){grid();return o.apply(this,arguments);};w._pmin=1;window.openNavDrawer=w;}
function build(){find();grid();hook();last();look();}
document.addEventListener('DOMContentLoaded',build);window.addEventListener('load',function(){build();setTimeout(build,1000);setTimeout(build,2500);});
/* the fade: a few seconds after the last touch, unless something is in hand */
var IDLE=3500,T=0,down=0,rm=window.matchMedia?matchMedia('(prefers-reduced-motion: reduce)'):{matches:false};
function busy(){var a=document.activeElement;if(down||a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)||a&&a.isContentEditable)return true;
if(/(^|\s)(msearch-open|hl-mode|tut-open|minimap-open)(\s|$)/.test(de.className))return true;
return !!document.querySelector('#nav-drawer.open,#notes-panel.open,#minimap.open,#minimap-panel.open,#filter-panel.open,.ef-panel.open,#tutorial-overlay.visible,#tut-overlay.open,#pal-mmap.pm-tall');}
function rest(){clearTimeout(T);if(rm.matches)return;if(busy()){T=setTimeout(rest,IDLE);return;}de.classList.add('pmin-idle');}
function wake(){de.classList.remove('pmin-idle');clearTimeout(T);if(!rm.matches)T=setTimeout(rest,IDLE);}
document.addEventListener('touchstart',function(e){down=e.touches.length;wake();},{capture:true,passive:true});
document.addEventListener('touchend',function(e){down=e.touches.length;wake();},{capture:true,passive:true});
document.addEventListener('touchcancel',function(e){down=e.touches.length;wake();},{capture:true,passive:true});
['pointerdown','keydown','wheel'].forEach(function(t){document.addEventListener(t,wake,{capture:true,passive:true});});
if(rm.addEventListener)rm.addEventListener('change',wake);window.addEventListener('load',wake);
/* a detail page's measures (B-1204-PHONEDETAIL, B-1204-OVERFLOW): what floats at its foot ("Back to", the names pill, the step bar: never the edge tabs, which stand in
   the gutters) is measured from the page box's foot into --pm-dock, and the page's bottom padding is that, so the last line scrolls up clear of it while the text
   runs on under it to the screen's bottom (473's opaque dock band is gone); the edge tabs at the top stand just under the page box's top (--pm-rtop); in the Whole
   view the page also starts under the names strip (--pm-dtop). Every write is skipped when it would change nothing */
(function(){var q=0;
function cssv(n,v){if(de.style.getPropertyValue(n)!==v){if(v)de.style.setProperty(n,v);else de.style.removeProperty(n);}}
function seen(e){if(!e)return null;var c=getComputedStyle(e);if(c.display==='none'||c.visibility==='hidden')return null;var r=e.getBoundingClientRect();return r.width>2&&r.height>2?r:null;}
function sync(){q=0;var dp=$('detail-page');if(!dp||!document.body)return;var on=de.classList.contains('detail-open');
 if(!on)return;
 var D=dp.getBoundingClientRect(),mid=Math.min(D.top+(D.bottom-D.top)/2,innerHeight/2),t=1e9;
 ['node-nav-bar','alto-back-prev','lanes-nav'].forEach(function(i){var e=$(i);if(!e||dp.contains(e))return;var r=seen(e);if(r&&r.top>mid&&r.top<t)t=r.top;});
 cssv('--pm-dock',t<1e9?Math.max(0,Math.round(D.bottom-t+10))+'px':'');
 var nb=de.classList.contains('phone-whole')?seen($('node-nav-bar')):null,dt=nb&&nb.bottom<mid?Math.round(nb.bottom-(dp.offsetParent&&getComputedStyle(dp).position!=='fixed'?dp.offsetParent.getBoundingClientRect().top:0))+'px':'';
 cssv('--pm-dtop',dt);if(de.classList.contains('pmin-dtop')!==!!dt)de.classList.toggle('pmin-dtop',!!dt);
 cssv('--pm-rtop',Math.max(0,Math.round(Math.max(D.top,nb&&nb.bottom<mid?nb.bottom:0)+8))+'px');
}
function soon(){if(!q)q=requestAnimationFrame(sync);}
new MutationObserver(function(){soon();setTimeout(soon,400);}).observe(de,{attributes:true,attributeFilter:['class']});
window.addEventListener('resize',soon);window.addEventListener('load',soon);window._altoPhoneMinDock=sync;})();
window._altoPhoneMinApi={wake:wake,rest:rest,busy:busy,build:build};
/* the prev / next names pill: each name's text in a span the pill can clamp, its full name for a press-and-hold, the progress along its foot, the unit colour for the hairline, its height for "Back to" */
(function(){var IDS=['tlb-prev','tlb-next','nav-prev-label','nav-next-label'],BARS=['timeline-label-bar','node-nav-bar'],seen={},held=0,tm=0,t0=null,bub=null,hh=0;
function bar(i){return $(BARS[i]);}
function names(b){var p=b&&b.querySelector('#tlb-prev,#nav-prev-label'),n=b&&b.querySelector('#tlb-next,#nav-next-label');return [p,n];}
function wrapText(l){if(!l||l.querySelector('.nb-t,.wrap-pill'))return;var t=l.textContent;if(!t)return;var s=document.createElement('span');s.className='nb-t';s.textContent=t;l.textContent='';l.appendChild(s);}
function full(l){return (l&&(l.textContent||'')||'').replace(/\s+/g,' ').trim();}
function cut(l){var s=l&&l.querySelector('.nb-t,.wrap-pill');return !!s&&(s.scrollHeight>s.clientHeight+1||s.scrollWidth>s.clientWidth+1);}
function prog(b,k){var o=typeof NODE_ORDER!=='undefined'?NODE_ORDER:window.NODE_ORDER;if(!o||!o.length)return;var L=o.length,i=o.indexOf(k?window._currentDetailId:window._featuredNodeId);
if(i<0&&k){var x=$('nav-next'),p=$('nav-prev'),a=x?o.indexOf(x.dataset.navTarget):-1,c=p?o.indexOf(p.dataset.navTarget):-1;i=a>=0?(a-1+L)%L:c>=0?(c+1)%L:-1;}
var v=i<0?'':((i+1)/L).toFixed(4);if(b.style.getPropertyValue('--nb-p')!==v){if(v)b.style.setProperty('--nb-p',v);else b.style.removeProperty('--nb-p');}}
/* one height for the timeline: every card's name is measured once at this width in the names' own type; if any is wider than a name's line the pill is 52 pt on every card
   (a name from elsewhere that wraps, a character's or a theme's, makes it 52 from then on) */
var tk='',tv=0,stick=0;
function tall(){var b=bar(0),d=b&&b.offsetWidth?b:bar(1);if(!d||!d.offsetWidth)return;var ls=names(d),l=ls[0],N=typeof NODES!=='undefined'?NODES:window.NODES;if(!l||!l.clientWidth)return;var c=getComputedStyle(l);
var av=l.clientWidth-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight)-8-(parseFloat(c.columnGap)||5),key=[Math.round(av*2),N?N.length:0,c.fontFamily,c.fontSize,c.letterSpacing,c.textTransform].join('|');
if(key!==tk){tk=key;tv=0;stick=0;if(N&&N.length&&document.body){var m=document.createElement('div');m.setAttribute('aria-hidden','true');
m.style.cssText='position:absolute;left:-9999px;top:0;visibility:hidden;pointer-events:none;white-space:nowrap;font-style:'+c.fontStyle+';font-weight:'+c.fontWeight+';font-size:'+c.fontSize+';font-family:'+c.fontFamily+';letter-spacing:'+c.letterSpacing+';text-transform:'+c.textTransform;
N.forEach(function(n){var s=document.createElement('span');s.style.cssText='display:block;float:left;clear:left';s.textContent=(n&&n.title)||'';m.appendChild(s);});document.body.appendChild(m);
for(var j=0;j<m.children.length;j++)if(m.children[j].getBoundingClientRect().width>av+.5){tv=1;break;}document.body.removeChild(m);}}
ls.forEach(function(q){var s=q&&q.querySelector('.nb-t');if(s&&s.scrollHeight>(parseFloat(c.lineHeight)||13.2)*1.5)stick=1;});
var on=!!(tv||stick);if(de.classList.contains('nb-tall')!==on)de.classList.toggle('nb-tall',on);}
function unit(){var v=getComputedStyle(de).getPropertyValue('--header-tint').match(/[\d.]+/g)||[];if(v.length<3)return;var c='rgb('+v[0]+','+v[1]+','+v[2]+')';
BARS.forEach(function(_,k){var b=bar(k);if(b&&b.style.getPropertyValue('--nb-unit')!==c)b.style.setProperty('--nb-unit',c);});}
function height(){var b=bar(0),d=b&&b.offsetHeight?b:bar(1);var h=d&&d.offsetHeight?Math.round(d.offsetHeight):0;if(h&&h!==hh){hh=h;de.style.setProperty('--nb-h',h+'px');}}
function sync(k){var b=bar(k);if(!b)return;names(b).forEach(function(l){if(!l)return;wrapText(l);var f=full(l);if(f){l.setAttribute('aria-label',f);if(l.getAttribute('title')!==f)l.setAttribute('title',f);}});prog(b,k);unit();tall();height();}
function watch(){var all=1;BARS.forEach(function(_,k){var b=bar(k);if(!b){all=0;return;}if(seen[k])return;seen[k]=1;
new MutationObserver(function(){sync(k);}).observe(b,{childList:true,characterData:true,subtree:true});if(window.ResizeObserver)new ResizeObserver(height).observe(b);sync(k);});return all;}
function hide(){clearTimeout(tm);tm=0;if(bub&&bub.parentNode)bub.parentNode.removeChild(bub);bub=null;}
function show(l){var f=full(l);if(!f)return;hide();bub=document.createElement('div');bub.id='nb-full';bub.textContent=f;(document.body||de).appendChild(bub);held=Date.now();}
function lab(e){var t=e.target;return t&&t.closest&&t.closest('#tlb-prev,#tlb-next,#nav-prev-label,#nav-next-label');}
document.addEventListener('touchstart',function(e){var l=lab(e);hide();if(!l||!cut(l))return;var t=e.touches[0];t0=t&&[t.clientX,t.clientY];tm=setTimeout(function(){show(l);},450);},{capture:true,passive:true});
document.addEventListener('touchmove',function(e){var t=e.touches[0];if(tm&&t0&&t&&(Math.abs(t.clientX-t0[0])>10||Math.abs(t.clientY-t0[1])>10)){clearTimeout(tm);tm=0;}},{capture:true,passive:true});
['touchend','touchcancel'].forEach(function(n){document.addEventListener(n,function(e){if(!bub&&tm){clearTimeout(tm);tm=0;return;}if(bub){hide();if(n==='touchend'&&e.cancelable)e.preventDefault();}},{capture:true,passive:false});});
['click','touchend'].forEach(function(n){document.addEventListener(n,function(e){if(held&&Date.now()-held<900&&lab(e)){e.stopImmediatePropagation();e.preventDefault();}},true);});
function go(){if(!watch()){var mo=new MutationObserver(function(){if(watch())mo.disconnect();});mo.observe(document.body||de,{childList:true,subtree:true});}}
new MutationObserver(unit).observe(de,{attributes:true,attributeFilter:['style']});
if(document.body)go();else document.addEventListener('DOMContentLoaded',go);function all(){watch();BARS.forEach(function(_,k){sync(k);});}window.addEventListener('load',all);window.addEventListener('resize',function(){requestAnimationFrame(all);});
})();
})();"""

ASSET = _slim(JS.replace("__CSS__", _json.dumps(_expand(CSS) + "\n" + _land() + "\n" + _nb_port())).replace("__FIND__", _json.dumps(FIND_SVG)))
V = _hashlib.sha256(ASSET.encode("utf-8")).hexdigest()[:10]
PATH = f"/{FOLDER}/alto-phone-min-{V}.js"


def phone_min_asset() -> tuple[str, str]:
    """(file name under /phone/, the script) for the site (palace_assets.ASSETS)."""
    return PATH.rsplit("/", 1)[1], ASSET


def head_block() -> str:
    """The <script> for <head> of every page (a phone fetches the layer, nothing else does)."""
    from .palace_assets import loader
    return '<script id="alto-phone-min-head">' + HEAD_JS.replace("__LOAD__", loader(PATH, GUARD)) + "</script>"
