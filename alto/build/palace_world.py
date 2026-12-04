"""The Memory Atlas's hosted renderer (brief.palace_view "world"): /world/palace-world-<hash>.js, loaded by the page (palace_assets.py).

The page holds a ~350 byte loader and the page data (`window._ALTO_WORLD`, world_data below: each card's number, title, unit and — for the cards that
stand on the map — where, in world units, plus the clusters round them); the map itself is the hosted geodata (world_geo.py: base tier at 1:110m, a
continent's 1:50m detail and a country's state lines fetched when zoomed in). A page whose script or map is missing (an exported single file, no
network) keeps its cards.

Luke's design (2026-10-22, the spec in the CEO notes world-palace/): a smoothed real world (Equal Earth, coastlines curved), flat Alto glass land,
only the countries in use tinted (the unit's colour) and labelled; numbered pins; the route as curved flight arcs in the unit's colour with
direction chevrons, a dotted arc handing one unit to the next; a place opens into its cluster of cards; free zoom / pan, a click flies there, and a
Tour steps the route (◀ ▶, the arrow keys). Classic and Retro (retro.FORMAT_CSS styles #wpal-root); no first-person view. Text is only ever
written with textContent.

SEAMS: window.AltoWorld — data, mount(data), show(), hide(), select(nodeId) (enlarges it), hop(±1), tour(i), tourMode(on?) (the Tour switch; no argument reads it), unit(a), world(), view() -> {cx, cy, k}, plane() (a paper plane
is flying a Tour leg), on(event, fn)
('ready' when the map is drawn, 'select', 'land' when a flight ends).
"""
from __future__ import annotations

import hashlib as _hashlib
import json as _json

from .palace_assets import loader as _loader

def _ring() -> str:
    """The label halo as text-shadows: a solid ring of copies round the letters (12 round at 2.1 px, 6 at 1.05 px, so no gap is left in a thin
    stroke), then a soft glow past it. One colour, var(--w-halo)."""
    import math
    out = []
    for r, n, ph in ((2.1, 12, 0), (1.05, 6, 15)):
        for i in range(n):
            t = math.radians(ph + i * 360 / n)
            out.append("%.2fpx %.2fpx 0 var(--w-halo)" % (r * math.cos(t), r * math.sin(t)))
    return ",".join(out + ["0 0 2px var(--w-halo)", "0 0 3px var(--w-halo)", "0 0 6px var(--w-halo)"])


WORLD_CSS = r"""
#wpal-root{--w-sea1:#eef2fb;--w-sea2:#dde6f6;--w-land:rgba(255,255,255,.93);--w-edge:rgba(110,125,165,.30);--w-grat:rgba(110,130,180,.11);
  --w-text:var(--text,#1d2433);--w-sub:var(--text-dim,#5b6478);--w-panel:rgba(255,255,255,.78);--w-panel-b:rgba(255,255,255,.95);
  --w-card:rgba(255,255,255,.9);--w-shadow:0 10px 30px rgba(40,55,95,.16);--w-font:inherit;--w-mix:#fff;--w-used:30%;--w-pin:#fff;--w-halo:#fff;
  position:fixed;left:0;right:0;bottom:0;top:0;z-index:30;overflow:hidden;touch-action:none;user-select:none;-webkit-user-select:none;
  background:radial-gradient(120% 90% at 50% 42%,var(--w-sea1),var(--w-sea2));color:var(--w-text);font-family:var(--w-font);}
html.dark #wpal-root{--w-sea1:#16203a;--w-sea2:#0b1122;--w-land:rgba(36,44,66,.95);--w-edge:rgba(170,185,225,.22);--w-grat:rgba(170,190,240,.07);
  --w-panel:rgba(20,26,42,.86);--w-panel-b:rgba(255,255,255,.12);--w-card:rgba(22,28,46,.94);--w-shadow:0 12px 32px rgba(0,0,0,.45);--w-mix:#1a2238;--w-used:42%;--w-pin:#121a2e;--w-halo:#0b1122;}
/* a map label is read over ANY land or sea colour (Luke 2026-11-01; Art's method: a solid outline in the plate's own colour, --w-halo, round the letters, then a soft
   glow past it) so the letters are always set against the halo, never against the map; each style sets only --w-halo */
#wpal-root{--w-ring:__RING__;}
/* (the rules that use it are the ATLAS CONTRAST block further down; phones and desktops alike) */
#wpal-root[hidden]{display:none;}
html.wpal-open #world{visibility:hidden !important;}
#wpal-root svg.wp-svg{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab;}
#wpal-root.wp-drag svg.wp-svg{cursor:grabbing;}
#wpal-root .wp-grat{fill:none;stroke:var(--w-grat);stroke-width:1px;vector-effect:non-scaling-stroke;}
#wpal-root .wp-sphere{fill:none;stroke:var(--w-edge);stroke-width:1.2px;vector-effect:non-scaling-stroke;}
#wpal-root .wp-c{fill:var(--w-land);stroke:var(--w-edge);stroke-width:.8px;vector-effect:non-scaling-stroke;stroke-linejoin:round;fill-rule:evenodd;}
#wpal-root .wp-land{filter:drop-shadow(0 3px 5px rgba(40,55,95,.13));}
html.dark #wpal-root .wp-land{filter:none;}
#wpal-root .wp-c.wp-u{fill:color-mix(in srgb,var(--u) var(--w-used),var(--w-mix));stroke:color-mix(in srgb,var(--u) 80%,transparent);stroke-width:1.2px;cursor:pointer;}
#wpal-root .wp-c.wp-u.wp-on{fill:color-mix(in srgb,var(--u) 52%,var(--w-mix));stroke-width:2.2px;}
#wpal-root.wp-focus .wp-c.wp-u:not(.wp-on){opacity:.55;}
#wpal-root.wp-one .wp-c:not(.wp-u){opacity:.45;}
#wpal-root .wp-a1{fill:none;stroke:var(--w-edge);stroke-width:.8px;stroke-dasharray:3 3;vector-effect:non-scaling-stroke;}
#wpal-root .wp-arc{fill:none;stroke-linecap:round;vector-effect:non-scaling-stroke;}
#wpal-root .wp-arc.h{stroke:color-mix(in srgb,var(--u) 35%,transparent);stroke-width:6px;}
#wpal-root .wp-arc.m{stroke:var(--u);stroke-width:3px;}
#wpal-root .wp-arc.s{stroke:rgba(255,255,255,.6);stroke-width:1px;}
#wpal-root .wp-arc.k{stroke:var(--u);stroke-width:1.6px;stroke-opacity:.85;}
#wpal-root .wp-arc.hand{stroke:var(--w-sub);stroke-width:1.6px;stroke-dasharray:2 7;stroke-opacity:.7;}
#wpal-root.wp-focus .wp-arcs g:not(.wp-on){opacity:.22;}
#wpal-root svg.wp-ov{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible;}
#wpal-root .wp-chev{fill:none;stroke:#fff;stroke-width:1.8px;stroke-linecap:round;stroke-linejoin:round;}
#wpal-root .wp-link{fill:none;stroke:var(--u);stroke-width:2.2px;stroke-linecap:round;opacity:.9;}
#wpal-root .wp-dot{fill:var(--u);}
#wpal-root .wp-layer{position:absolute;inset:0;pointer-events:none;}
#wpal-root .wp-pin{position:absolute;left:0;top:0;width:12px;height:12px;translate:-50% -50%;border-radius:999px;box-sizing:border-box;pointer-events:auto;cursor:pointer;
  background:var(--w-pin);border:2px solid var(--u);box-shadow:0 0 0 3px color-mix(in srgb,var(--u) 25%,transparent);white-space:nowrap;
  display:flex;align-items:center;justify-content:center;font-size:9px;font-weight:700;line-height:1;color:color-mix(in srgb,var(--u) 75%,#000);}
html.dark #wpal-root .wp-pin{color:color-mix(in srgb,var(--u) 70%,#fff);}
/* a numbered pin is a pill as wide as its number ("2.1-11" stays inside it), centred on its place */
#wpal-root .wp-pin.n{width:auto;min-width:24px;height:24px;padding:0 5px;}
#wpal-root .wp-pin.wp-on{min-width:34px;height:34px;font-size:11px;border-width:2.5px;}
#wpal-root .wp-pin.wp-on:not(.n){width:34px;}
#wpal-root .wp-pin.wp-dim{opacity:.16;}
#wpal-root .wp-c.wp-u.wp-dim{opacity:.4;}
#wpal-root .wp-card.wp-dim{opacity:.35;}
/* an enlarged card is the timeline's own card, borrowed from the hidden board while it shows (its chips, highlights, filters and edits
   come with it; a click on it opens its page, as everywhere in Alto) */
#wpal-root .wp-enl{position:absolute;left:0;top:0;pointer-events:auto;z-index:4;transform-origin:50% 100%;}
/* a Tour stop (Art's option B "Hand-off", 2026-10-29): the card a stop leaves folds into its own pin (220 ms) and the next grows out of its
   marker, starting just before the map stops; the origin of both is their pin, set every frame, so they ride it */
#wpal-root :is(.wp-enl,.wp-card){transition:opacity .3s cubic-bezier(.25,.2,.4,1),scale .78s cubic-bezier(.2,.75,.25,1);}
#wpal-root :is(.wp-enl,.wp-card).wp-grow{opacity:0;scale:.12;transition:none;}
#wpal-root .wp-ghost{position:absolute;left:0;top:0;pointer-events:none;z-index:3;transition:opacity .22s ease-in,scale .22s cubic-bezier(.5,0,.75,0);}
#wpal-root .wp-ghost.wp-fold{opacity:0;scale:.06;}
#wpal-root .wp-enl.kid{transform-origin:50% 50%;z-index:5;}
#wpal-root .wp-enl.s-down{transform-origin:50% 0;}#wpal-root .wp-enl.s-left{transform-origin:100% 50%;}#wpal-root .wp-enl.s-right{transform-origin:0 50%;}
#wpal-root .wp-enl > .node{position:relative !important;left:auto !important;top:auto !important;right:auto !important;bottom:auto !important;
  transform:none !important;translate:none !important;scale:none !important;rotate:none !important;margin:0 !important;opacity:1 !important;visibility:visible !important;
  display:block !important;animation:none !important;zoom:1.18;}
#wpal-root .wp-enl > .node > .node-card{position:relative !important;left:auto !important;top:auto !important;transform:none !important;scale:none !important;margin:0 !important;
  animation:none !important;opacity:1 !important;}
/* the paper plane on a Tour leg (Luke 2026-10-29: "i like the paper plane instead of airliner"; Art's sheet): a flat Alto glyph, one stroke
   weight, round caps and joins, ink in Classic and gold in Retro, a thin dotted contrail; the camera holds origin and destination in view */
#wpal-root .wp-plane path{fill:var(--w-card);stroke:var(--w-text);stroke-width:1.5px;stroke-linecap:round;stroke-linejoin:round;}
#wpal-root .wp-plane path.f{fill:none;}
#wpal-root .wp-trail{fill:none;stroke:var(--w-text);stroke-width:1.6px;stroke-linecap:round;stroke-dasharray:.1 6;opacity:.55;transition:opacity .4s;}
#wpal-root .wp-c.wp-hid{fill:none !important;stroke:none !important;pointer-events:none;}
#wpal-root .wp-s{stroke:rgba(90,105,150,.9);stroke-width:1.25px;pointer-events:none;}html.dark #wpal-root .wp-s{stroke:rgba(170,185,225,.55);}
#wpal-root .wp-s.t1:not(.wp-u){fill:color-mix(in srgb,var(--w-land) 78%,#9db4ea);}#wpal-root .wp-s.t2:not(.wp-u){fill:color-mix(in srgb,var(--w-land) 78%,#9ad6c8);}
#wpal-root .wp-s.t3:not(.wp-u){fill:color-mix(in srgb,var(--w-land) 78%,#ead9a6);}#wpal-root .wp-s.t4:not(.wp-u){fill:color-mix(in srgb,var(--w-land) 78%,#e3b6c8);}
#wpal-root .wp-frame{fill:var(--w-sea2);stroke:var(--w-edge);stroke-width:1px;vector-effect:non-scaling-stroke;}
#wpal-root .wp-lbl.wp-inl{font-size:10px;font-weight:650;text-align:left;}#wpal-root .wp-lbl.wp-stn{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;pointer-events:none;}
html.alto-retro #wpal-root .wp-s:not(.wp-u):not(#_){fill:color-mix(in srgb,#0b0d12 93%,#d9ae55);stroke:rgba(217,174,85,.8);stroke-width:1.25px;}html.alto-retro #wpal-root .wp-frame:not(#_){fill:#05070b;stroke:rgba(217,174,85,.55);}
#wpal-root .wp-trail.wp-gone{opacity:0;}
#wpal-root .wp-train .bd{display:none;}#wpal-root .wp-train > g:first-child path{fill:#e3e6f0;stroke:var(--w-text);stroke-width:1px;stroke-opacity:.35;filter:drop-shadow(0 0 3px rgba(70,85,130,.55));}html.alto-retro #wpal-root .wp-train > g:first-child path:not(#_){fill:#efe6cf;stroke:none;filter:none;}#wpal-root .wp-rail{transition:opacity .4s;pointer-events:none;}html.mobile #wpal-root .wp-enl .node > .node-unit{bottom:auto;top:6px;left:16px;text-align:left;}#wpal-root .wp-rail.wp-gone{opacity:0;}
#wpal-root .wp-rail path{fill:none;stroke-linecap:round;stroke-linejoin:round;}#wpal-root .wp-rail .h{stroke:var(--w-halo);stroke-width:5px;opacity:.8;}
#wpal-root .wp-rail .c{stroke:var(--u);stroke-width:2.4px;}#wpal-root .wp-rail .s{stroke:var(--w-text);stroke-width:1px;opacity:.35;}#wpal-root .wp-train circle{fill:var(--w-text);}
html.alto-retro #wpal-root .wp-rail .c:not(#_){stroke:#d9ae55;}html.alto-retro #wpal-root .wp-rail .h:not(#_){stroke:#0b0d12;}html.alto-retro #wpal-root .wp-train circle:not(#_){fill:#d9ae55;}

#wpal-root .wp-pulse{fill:none;stroke:var(--u);stroke-width:2px;animation:wp-pulse .45s cubic-bezier(.2,.7,.2,1) forwards;}
@keyframes wp-pulse{from{r:6px;opacity:.9;}to{r:26px;opacity:0;}}
html.alto-retro #wpal-root .wp-plane path:not(#_){fill:#0b0d12;stroke:#d9ae55;}html.alto-retro #wpal-root .wp-plane path.f:not(#_){fill:none;}
html.alto-retro #wpal-root .wp-trail:not(#_){stroke:#d9ae55;}
/* Flat | Globe (Art's option 1 "Alto-line globe": flat-shaded, a thin sphere edge, pale land with one-weight coasts and fine borders, a dotted
   graticule; Retro gold line on black): the same map, the same camera, drawn on a sphere */
#wpal-root canvas.wp-globe{position:absolute;inset:0;width:100%;height:100%;display:block;opacity:0;pointer-events:none;transition:opacity .35s ease;}
#wpal-root.wp-g canvas.wp-globe{opacity:1;pointer-events:auto;cursor:grab;}
#wpal-root canvas.wp-globe.v{pointer-events:none !important;}
#wpal-root.wp-g.wp-drag canvas.wp-globe{cursor:grabbing;}
#wpal-root svg.wp-svg{transition:opacity .35s ease;}
#wpal-root.wp-g svg.wp-svg{opacity:0;pointer-events:none;}
#wpal-root .wp-ga{fill:none;stroke:var(--u);stroke-width:2.6px;stroke-linecap:round;stroke-linejoin:round;opacity:.85;}
#wpal-root .wp-ga.k{stroke-width:1.5px;}#wpal-root .wp-ga.hand{stroke:var(--w-sub);stroke-width:1.5px;stroke-dasharray:2 7;opacity:.7;}
#wpal-root.wp-focus .wp-ovg g:not(.wp-on){opacity:.25;}
#wpal-root .wp-seg{display:inline-flex;border-radius:999px;background:color-mix(in srgb,var(--w-text) 7%,transparent);padding:2px;margin-right:4px;}
#wpal-root .wp-seg .wp-btn.r{width:26px;height:26px;}
#wpal-root .wp-seg .wp-btn.r[aria-pressed="true"]{background:var(--w-card);color:var(--w-text);box-shadow:0 1px 3px rgba(0,0,0,.14);}
html.alto-retro #wpal-root .wp-seg:not(#_){border-radius:0;background:none;border:1px solid rgba(217,174,85,.4);}
html.alto-retro #wpal-root .wp-seg .wp-btn.r[aria-pressed="true"]:not(#_){background:#d9ae55;color:#000;box-shadow:none;}
/* adding a country by hand (edit mode, desktop; Luke 2026-10-29: "Make sure user can manually add countries"): the edit pill's + Country */
/* (a solid plate: no map shows through it; Art 2026-10-30) */
#wpal-root .wp-bar.wp-pick{background:#fbfcff;-webkit-backdrop-filter:none;backdrop-filter:none;color-scheme:light;}
html.dark #wpal-root .wp-bar.wp-pick{background:#151b2c;color-scheme:dark;}
html.alto-retro #wpal-root .wp-bar.wp-pick:not(#_){background:#05070b;color-scheme:dark;}
#wpal-root .wp-pick{left:50%;top:64px;transform:translateX(-50%);width:min(380px,calc(100% - 32px));display:flex;flex-direction:column;align-items:stretch;gap:8px;white-space:normal;padding:12px;z-index:8;}
#wpal-root .wp-pick .r{display:flex;gap:6px;align-items:center;width:100%;box-sizing:border-box;}
#wpal-root .wp-pick b{font-size:13.5px;flex:1;}
#wpal-root .wp-pick :is(input,select){font:inherit;font-size:13px;color:var(--w-text);background:var(--w-card);border:1px solid var(--w-edge);border-radius:9px;padding:6px 9px;min-width:0;}
#wpal-root .wp-pick :is(input,select){box-sizing:border-box;max-width:100%;}
#wpal-root .wp-pick input{flex:1 1 0;width:0;}
#wpal-root .wp-pick select{flex:0 1 auto;width:auto;max-width:48%;text-overflow:ellipsis;}   /* (a region's long name never widens the row past the plate) */
#wpal-root .wp-pick .l{max-height:300px;overflow:auto;touch-action:pan-y;width:100%;}
#wpal-root .wp-pick .l button{display:flex;justify-content:space-between;gap:8px;width:100%;text-align:left;border:0;background:none;color:var(--w-text);font:inherit;font-size:13px;padding:6px 8px;border-radius:8px;cursor:pointer;}
#wpal-root .wp-pick .l button:hover,#wpal-root .wp-pick .l button:focus-visible{background:color-mix(in srgb,var(--accent,#5b6cff) 14%,transparent);outline:0;}
#wpal-root .wp-pick .l button span{color:var(--w-sub);font-size:11.5px;white-space:nowrap;}
html.alto-retro #wpal-root .wp-pick :is(input,select):not(#_){border-radius:0;background:#0b0d12;border-color:rgba(217,174,85,.45);}
html.alto-retro #wpal-root .wp-pick .l button:not(#_){border-radius:0;}
html.mobile #wpal-root .wp-pick{display:none !important;}
/* the Edit bar clears the Tour's strip (Art, 2026-10-30) */
html.alto-editing:has(#wpal-root:not([hidden]) .wp-tour:not([hidden])) #alto-edit-exit{bottom:73px;}
@media (prefers-reduced-motion: reduce){#wpal-root :is(canvas.wp-globe,svg.wp-svg){transition:none;}}
@media (prefers-reduced-motion: reduce){#wpal-root :is(.wp-enl,.wp-card){transition:opacity .15s linear;}#wpal-root :is(.wp-enl,.wp-card).wp-grow{scale:1;transition:none;}
  #wpal-root .wp-ghost{transition:opacity .15s linear;}#wpal-root .wp-ghost.wp-fold{scale:1;}}
#wpal-root .wp-rel{fill:none;stroke:var(--u);stroke-width:1.8px;stroke-dasharray:5 5;stroke-linecap:round;opacity:.85;}
#wpal-root .wp-reld{fill:var(--u);stroke:var(--w-pin);stroke-width:1.5px;}
#wpal-root .wp-relh{fill:none;stroke:transparent;stroke-width:16px;pointer-events:stroke;cursor:pointer;}
#wpal-root .wp-relh:hover ~ .wp-reld,#wpal-root g:hover > .wp-rel{stroke-width:3px;opacity:1;}
/* a background the reader picked (a photo, a colour, a pattern) is the sea: the land lies on it */
html.alto-bg:not(.alto-bg-map) #wpal-root{background:none;}
/* the map is not drawn over a card's page, nor while the cards are edited by hand */
html.detail-open #wpal-root{visibility:hidden !important;}
#wpal-root .wp-pin:focus-visible{outline:2px solid var(--u);outline-offset:3px;}
#wpal-root .wp-pin .wp-nm{position:absolute;right:-9px;top:-11px;width:11px;height:14px;pointer-events:none;}
#wpal-root .wp-pin .wp-nm path{fill:var(--u);stroke:var(--w-pin);stroke-width:1.5px;}
#wpal-root.wp-focus .wp-pin:not(.wp-in){opacity:.35;}
#wpal-root .wp-lbl{position:absolute;left:0;top:0;transform:translate(-50%,0);white-space:nowrap;text-align:center;font-size:11.5px;font-weight:650;line-height:1.25;
  text-shadow:0 0 3px var(--w-sea1),0 0 3px var(--w-sea1),0 0 6px var(--w-sea1);pointer-events:none;}
#wpal-root .wp-lbl i{display:block;font-style:normal;font-weight:500;font-size:11px;color:var(--w-sub);}
#wpal-root :is(.wp-lbl,.wp-tag,.wp-pin){transition:opacity .22s,visibility 0s linear 0s,width .22s,height .22s,margin .22s,font-size .22s;}
#wpal-root :is(.wp-lbl,.wp-tag).wp-off{opacity:0;visibility:hidden;pointer-events:none;transition:opacity .22s,visibility 0s linear .22s;}
#wpal-root .wp-tag{position:absolute;left:0;top:0;transform:translate(-50%,-50%);padding:3px 9px;border-radius:999px;border:1.5px solid var(--u);background:var(--w-card);
  font:inherit;font-size:11.5px;color:var(--w-text);white-space:nowrap;box-shadow:var(--w-shadow);pointer-events:auto;cursor:pointer;}
#wpal-root .wp-tag b{color:color-mix(in srgb,var(--u) 75%,var(--w-text));margin-right:4px;}
#wpal-root .wp-tag span{color:var(--w-sub);}
#wpal-root .wp-card{position:absolute;left:0;top:0;width:220px;box-sizing:border-box;padding:10px 13px 11px;border-radius:14px;background:var(--w-card);border:1px solid var(--w-panel-b);
  box-shadow:var(--w-shadow);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);font-size:12px;line-height:1.35;pointer-events:auto;cursor:pointer;text-align:left;color:var(--w-text);font-family:var(--w-font);}
#wpal-root .wp-card:hover{border-color:var(--u);}
#wpal-root .wp-card .n{font-size:10.5px;font-weight:700;letter-spacing:.04em;color:color-mix(in srgb,var(--u) 80%,var(--w-text));text-transform:uppercase;}
#wpal-root .wp-card h4{margin:2px 0 0;font-size:14px;line-height:1.22;font-weight:650;}
#wpal-root .wp-card.main{width:290px;padding:13px 16px 14px;}
#wpal-root .wp-card.main h4{font-size:17px;}
#wpal-root .wp-card .pl{margin-top:5px;color:var(--w-sub);font-size:11.5px;}
#wpal-root .wp-list{position:absolute;right:20px;top:calc(var(--w-top,0px) + 64px);bottom:96px;width:300px;overflow:auto;padding:10px;border-radius:14px;background:var(--w-panel);border:1px solid var(--w-panel-b);
  box-shadow:var(--w-shadow);pointer-events:auto;-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);touch-action:pan-y;}
#wpal-root .wp-list[hidden]{display:none;}
#wpal-root .wp-list button{display:block;width:100%;text-align:left;border:0;background:none;color:var(--w-text);font:inherit;font-size:13px;padding:7px 8px;border-radius:9px;cursor:pointer;}
#wpal-root .wp-list button:hover{background:color-mix(in srgb,var(--u) 14%,transparent);}
#wpal-root .wp-list button b{color:color-mix(in srgb,var(--u) 80%,var(--w-text));margin-right:6px;font-size:11px;}
#wpal-root .wp-bar{position:absolute;display:flex;align-items:center;gap:8px;padding:7px 9px;border-radius:14px;background:var(--w-panel);border:1px solid var(--w-panel-b);
  box-shadow:var(--w-shadow);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);font-size:13px;white-space:nowrap;}
#wpal-root .wp-bar[hidden]{display:none;}
#wpal-root .wp-btn{border:1px solid var(--w-edge);background:none;color:var(--w-text);font:inherit;font-size:12.5px;padding:5px 11px;border-radius:9px;cursor:pointer;}
#wpal-root .wp-btn:hover{background:color-mix(in srgb,var(--w-text) 7%,transparent);}
#wpal-root .wp-btn.r{width:30px;height:30px;padding:0;border-radius:50%;display:flex;align-items:center;justify-content:center;}
#wpal-root .wp-ctl{right:16px;top:calc(var(--w-top,0px) + 12px);}html.mobile #wpal-root .wp-ctl{top:112px !important;}
#wpal-root .wp-tour{left:50%;bottom:18px;transform:translateX(-50%);max-width:calc(100% - 32px);}
/* the Editing bar (manual edit) rides 8px above the tour strip while it is up, covering none of its controls (Art, 2026-10-30) */
html.alto-editing:not(.mobile):has(#wpal-root .wp-tour:not([hidden])) #alto-edit-exit{bottom:73px;}
#wpal-root .wp-tour .d{color:var(--w-sub);overflow:hidden;text-overflow:ellipsis;max-width:180px;}
#wpal-root .wp-tour .c{font-weight:650;overflow:hidden;text-overflow:ellipsis;}
@media (orientation:landscape) and (max-height:460px){html.mobile #wpal-root .wp-tour{bottom:8px;left:calc(env(safe-area-inset-left,0px) + 66px);transform:none;width:196px;box-sizing:border-box;flex-wrap:wrap;row-gap:5px;padding:8px 10px;}html.mobile #wpal-root .wp-tour .c{order:-1;flex:0 0 100%;min-width:0;height:32px;line-height:16px;font-size:12.5px;white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;}html.mobile #wpal-root .wp-tour .d{display:none;}html.mobile #wpal-root .wp-tour .wp-btn.r{width:40px;height:34px;border-radius:17px;}html.mobile #wpal-root .wp-tour .x{margin-left:auto;}html.mobile #wpal-root .wp-enl > .node > .node-card{max-width:220px !important;box-sizing:border-box;}html.mobile.wpal-open:not(.summary-open) #summary-wrap:not(#_){border-color:transparent !important;box-shadow:none !important;background:none !important;}}
#wpal-root .wp-key{left:16px;bottom:66px;display:block;font-size:12px;line-height:20px;max-width:340px;white-space:normal;}
#wpal-root .wp-key button.u{display:flex;align-items:center;gap:7px;border:0;background:none;color:var(--w-text);font:inherit;padding:0 4px;border-radius:6px;cursor:pointer;width:100%;text-align:left;}
#wpal-root .wp-key button.u:hover{background:color-mix(in srgb,var(--u) 14%,transparent);}
#wpal-root .wp-key i{display:inline-block;width:10px;height:10px;border-radius:5px;background:var(--u);flex:none;}
#wpal-root .wp-key span{color:var(--w-sub);}
#wpal-root .wp-key .wp-kt{display:flex;align-items:center;gap:6px;border:0;background:none;color:var(--w-text);font:inherit;padding:0;cursor:pointer;}
#wpal-root .wp-key.shut .u,#wpal-root .wp-key.shut .wp-kn{display:none;}
#wpal-root .wp-key:not(.shut) .wp-kt{margin-bottom:4px;color:var(--w-sub);}
#wpal-root .wp-kn{color:var(--w-sub);margin-top:4px;display:flex;align-items:center;gap:6px;}
/* the Tour switch (Luke, 2026-10-26: "i can't turn tour mode off and freely go around the world"): on, the route as before; off, the map is free */
#wpal-root .wp-tt{display:flex;align-items:center;gap:7px;}
#wpal-root .wp-sw{position:relative;width:24px;height:14px;border-radius:7px;background:color-mix(in srgb,var(--w-text) 22%,transparent);transition:background .2s;flex:none;}
#wpal-root .wp-sw::after{content:'';position:absolute;left:2px;top:2px;width:10px;height:10px;border-radius:5px;background:var(--w-pin);box-shadow:0 1px 2px rgba(0,0,0,.25);transition:translate .2s;}
#wpal-root .wp-tt[aria-pressed="true"] .wp-sw{background:var(--accent,#5b6cff);}
#wpal-root .wp-tt[aria-pressed="true"] .wp-sw::after{translate:10px 0;}
#wpal-root .wp-tour .x{margin-left:2px;}
/* where a card stands ("Lima, Peru"; "Peru" for a country's own card): under the enlarged card, and on its page under its kind */
#wpal-root .wp-where{display:flex;align-items:center;gap:5px;margin:7px auto 0;width:max-content;max-width:100%;box-sizing:border-box;padding:3px 10px 3px 8px;border-radius:999px;
  background:var(--w-card);border:1px solid var(--w-panel-b);box-shadow:var(--w-shadow);font-size:10.5px;font-weight:600;line-height:1.3;letter-spacing:.12em;text-transform:uppercase;
  color:var(--w-sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);}
#wpal-root .wp-where > svg,#detail-page .wp-where-d svg{width:9px;height:11px;flex:none;}
#wpal-root .wp-where > svg path,#detail-page .wp-where-d path{fill:var(--u,currentColor);}
#detail-page .wp-where-d{display:flex;align-items:center;gap:6px;margin-top:7px;font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted,#5b6478);}
html.alto-retro #wpal-root .wp-where:not(#_){border-radius:0;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;font-family:var(--rt-f);font-weight:400;letter-spacing:.2em;color:#d9ae55;border-color:rgba(217,174,85,.55);background:#0b0d12;}
html.alto-retro #detail-page .wp-where-d:not(#_){color:#d9ae55;font-family:var(--rt-f);letter-spacing:.3em;}
/* the country's flag on an enlarged card (Luke 2026-11-04, then 2026-11-05 "i agree A2, but make sure there isn't a noticable break between the flag and the extension"):
   a banner 46 px tall on the card's top edge, the flag at its true shape at the left (61 x 46) and its own right-edge colours running out across the rest, the country's
   name on that tail. The flag and its tail are ONE canvas (script: banPaint): the flag is drawn into it, then each row to its right is that row's own last flag pixel, so
   there is no gap, frame line, shadow or shift between them; a flag with no rectangle edge (Nepal) leaves its tail the banner's plain tint. Holographic: a cyan frame, a faint
   scan and a 7 s bead of light round the banner's edges with a magenta ghost behind it; the flag never turns; still under reduced motion. A country without a flag
   (Antarctica, a disputed area, a file the site lacks) gets the neutral outline pennant beside where the card stands, as before. */
#wpal-root .wp-ban{position:relative;display:block;height:46px;margin:0 0 -1px;border-radius:16px 16px 0 0;overflow:hidden;background:var(--w-card);pointer-events:none;}
#wpal-root .wp-ban canvas{position:absolute;left:0;top:0;width:100%;height:100%;display:block;}
#wpal-root .wp-ban::after{content:'';position:absolute;inset:0;border-radius:inherit;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--w-text) 14%,transparent);pointer-events:none;}
#wpal-root .wp-ban .ban-n{position:absolute;left:73px;top:50%;transform:translateY(-50%);max-width:calc(100% - 85px);padding:4px 11px;border-radius:7px;background:rgba(10,14,20,.62);color:#fff;
  font-size:13px;font-weight:700;letter-spacing:.2em;line-height:1.2;text-transform:uppercase;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
html.mobile #wpal-root .wp-ban .ban-n{left:66px;max-width:calc(100% - 74px);padding:3px 8px;font-size:11px;letter-spacing:.1em;line-height:1.15;white-space:normal;overflow-wrap:anywhere;text-overflow:clip;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-clamp:2;}   /* a long name wraps to two lines, never "BRA..." */
#wpal-root .wp-ban .ban-t{display:none;position:absolute;inset:0;width:100%;height:100%;overflow:visible;fill:none;}
#wpal-root .wp-flag{position:relative;flex:none;display:block;width:24px;height:18px;margin:-2px 1px -2px -3px;}
#wpal-root .wp-flag.none svg{display:block;width:100%;height:100%;fill:none;stroke:var(--w-sub);stroke-width:1.4px;stroke-linecap:round;stroke-linejoin:round;}
html.alto-retro #wpal-root .wp-ban:not(#_){border-radius:0;}
html.alto-retro #wpal-root .wp-ban:not(#_)::after{box-shadow:inset 0 0 0 1px #d9ae55;}
html.alto-retro #wpal-root .wp-ban .ban-n:not(#_){border-radius:0;font-family:var(--rt-f);font-weight:400;letter-spacing:.24em;color:#d9ae55;background:#0b0d12;box-shadow:inset 0 0 0 1px rgba(217,174,85,.55);}
html.alto-retro #wpal-root .wp-flag.none svg:not(#_){stroke:#d9ae55;}
html.alto-holo #wpal-root .wp-flag{--fg:var(--ho-ac,#2ee6ff);}
html.alto-holo #wpal-root .wp-ban{--fg:var(--ho-ac,#2ee6ff);}
html.alto-holo #wpal-root .wp-ban:not(#_){border-radius:0;overflow:visible;box-shadow:0 0 7px color-mix(in srgb,var(--fg) 55%,transparent);}
html.alto-holo #wpal-root .wp-ban canvas:not(#_){border-radius:0;}
html.alto-holo #wpal-root .wp-ban:not(#_)::after{box-shadow:inset 0 0 0 1px var(--fg);
  background:repeating-linear-gradient(to bottom,rgba(var(--ho-rgb,46,230,255),.22) 0 1px,transparent 1px 3px);}
html.alto-holo #wpal-root .wp-ban .ban-n:not(#_){border-radius:0;font-family:var(--ho-f,inherit);color:#e8ffff;background:rgba(2,16,20,.78);box-shadow:inset 0 0 0 1px var(--fg);}
html.alto-holo #wpal-root .wp-flag.none svg:not(#_){stroke:var(--fg);}
@media (prefers-reduced-motion:no-preference){
  html.alto-holo #wpal-root .wp-ban .ban-t:not(#_){display:block;}
  html.alto-holo #wpal-root .wp-ban .ban-t rect{stroke-width:2;stroke-dasharray:7 93;animation:wp-ban-bead 7s linear infinite;}
  html.alto-holo #wpal-root .wp-ban .ban-t .b1{stroke:#eaffff;filter:drop-shadow(0 0 3px var(--fg));}
  html.alto-holo #wpal-root .wp-ban .ban-t .b2{stroke:#ff3df0;opacity:.6;animation-delay:-.45s;}
  html.alto-holo #wpal-root.wp-hid .wp-ban .ban-t rect:not(#_){animation-play-state:paused;}}
@keyframes wp-ban-bead{from{stroke-dashoffset:0}to{stroke-dashoffset:-100}}

/* the Tour's flag fill (Luke 2026-11-05, item 9: "the background of the country be its flag when zoomed in on the tour within that country"; Art's sheets tour-flag-fill
   B + C and holo-flag-anim C): while the Tour stands in a country, its own flag is laid over the country's unit colour at about a third, clipped to the country and
   sized to its main landmass (the card's own hosted flag file, so nothing more is fetched). Laid in as the flight starts (Luke 2026-11-30), fading in over ~180 ms; before then it waited for the camera to settle
   and out when the Tour leaves the country (no fade under reduced motion). Holographic: the fill holds still under a 7 s scan line, and a magenta ghost layer drifts in step
   with the card flag's turn (script: ffPhase); transform and opacity only, computers only, still on a phone or under reduced motion. The globe lays the same flag on its own canvas. */
#wpal-root .wp-ff{opacity:0;visibility:hidden;pointer-events:none;transition:opacity .25s ease,visibility 0s .25s;}
#wpal-root .wp-ff.on{opacity:1;visibility:visible;transition:opacity .18s ease-out,visibility 0s;}
#wpal-root .wp-ff .ff-m{opacity:.34;}
#wpal-root .wp-ff .ff-m image:not(.ff-a){image-rendering:pixelated;image-rendering:crisp-edges;}
#wpal-root .wp-ff .ff-g,#wpal-root .wp-ff .ff-s{display:none;}
#wpal-root #wpff-s stop{stop-color:var(--ho-ac,#2ee6ff);}
#wpal-root canvas.wp-gflag{position:absolute;inset:0;width:100%;height:100%;display:block;pointer-events:none;opacity:0;visibility:hidden;transition:opacity .25s ease,visibility 0s .25s;}
#wpal-root canvas.wp-gflag.on{opacity:1;visibility:visible;transition:opacity .18s ease-out,visibility 0s;}
html.alto-holo #wpal-root .wp-ff .ff-m:not(#_){opacity:.3;}
@media (min-width:701px) and (prefers-reduced-motion:no-preference){
  html.alto-holo:not(.mobile) #wpal-root .wp-ff .ff-g:not(#_){display:inline;opacity:.2;transform-box:fill-box;animation:wp-ff-drift 10s linear infinite;}
  html.alto-holo:not(.mobile) #wpal-root .wp-ff .ff-s:not(#_){display:inline;opacity:.55;transform-box:fill-box;animation:wp-ff-scan 7s linear infinite;}
  html.alto-holo:not(.mobile) #wpal-root.wp-hid .wp-ff :is(.ff-g,.ff-s):not(#_){animation-play-state:paused;}
}
@keyframes wp-ff-scan{from{transform:translateY(-100%)}to{transform:translateY(0)}}
@keyframes wp-ff-drift{0%{transform:translateX(0);animation-timing-function:cubic-bezier(.25,.46,.45,.94)}25%{transform:translateX(-1.4%);animation-timing-function:cubic-bezier(.55,.06,.68,.19)}
  50%{transform:translateX(0);animation-timing-function:cubic-bezier(.25,.46,.45,.94)}75%{transform:translateX(1.4%);animation-timing-function:cubic-bezier(.55,.06,.68,.19)}100%{transform:translateX(0)}}
@media (prefers-reduced-motion:reduce){#wpal-root .wp-ff,#wpal-root .wp-ff.on,#wpal-root canvas.wp-gflag,#wpal-root canvas.wp-gflag.on{transition:none;}}
html.alto-retro #wpal-root .wp-sw,html.alto-retro #wpal-root .wp-sw::after{border-radius:0;}
html.alto-retro #wpal-root .wp-tt[aria-pressed="true"] .wp-sw{background:#d9ae55;}
#wpal-root .wp-msg{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);color:var(--w-sub);font-size:13px;}
/* the key in Alto's floating key toggle (outside the map's root): the same rows */
.key-pop.wk button.u{display:flex;align-items:center;gap:7px;border:0;background:none;color:var(--text);font:inherit;padding:2px 4px;border-radius:6px;cursor:pointer;width:100%;text-align:left;line-height:20px;}
.key-pop.wk button.u:hover{background:color-mix(in srgb,var(--u) 14%,transparent);}
.key-pop.wk i{display:inline-block;width:10px;height:10px;border-radius:5px;background:var(--u);flex:none;}
.key-pop.wk span{color:var(--muted);}.key-pop.wk h5 span{color:inherit;}
.key-pop.wk .wp-kn{color:var(--muted);margin-top:4px;display:flex;align-items:center;gap:6px;}
html:not(.wpal-open) #key-toggle,html:not(.wpal-open) .key-pop.wk{display:none !important;}
html.alto-retro .key-pop.wk i{border-radius:0;}
/* moving round the map the System's way (solar_navopt.py, adapted): Back up a level, where you are, Next along the level, the minimap; the
   places beside the one you are on are lit and numbered (1-9); ? lists the keys. Desktop only: a phone keeps its map as it is (suggest-first). */
#wpal-root .wp-nav{left:16px;bottom:66px;gap:2px;padding:3px 5px;}
#wpal-root .wp-nav .wp-btn.r{border:0;width:28px;height:28px;color:var(--w-sub);}
#wpal-root .wp-nav .wp-btn.r:hover:not(:disabled){color:var(--w-text);}
#wpal-root .wp-nav .wp-btn.r:disabled{opacity:.35;cursor:default;}
#wpal-root .wp-nav .wp-btn.r.on{color:var(--accent,#5b6cff);}
#wpal-root :is(.wp-nav,.wp-seg) svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.6px;stroke-linecap:round;stroke-linejoin:round;}
html.mobile.wpal-open:not(.alto-holo):not(.alto-retro) #nav-drawer{background:var(--surface,var(--bg)) !important;}html.mobile.wpal-open.alto-retro #nav-drawer{background:#05070a !important;}   /* (the phone MENU is opaque: the map's labels never read through its tiles; Holo keeps its own) */
#wpal-root .wp-at{border:0;background:none;font:inherit;font-size:12.5px;color:var(--w-sub);padding:0 6px;max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;cursor:pointer;line-height:28px;}
#wpal-root .wp-at b{color:var(--w-text);font-weight:650;}#wpal-root .wp-at:hover b{text-decoration:underline;text-underline-offset:3px;}
#wpal-root .wp-hk{position:absolute;right:-8px;top:-8px;min-width:15px;height:15px;padding:0 3px;box-sizing:border-box;border-radius:8px;background:var(--u);color:var(--w-pin);
  font-size:10px;font-weight:700;line-height:15px;text-align:center;pointer-events:none;font-family:var(--w-font);}
#wpal-root .wp-pin.wp-hint{box-shadow:0 0 0 5px color-mix(in srgb,var(--u) 38%,transparent);opacity:1 !important;}
#wpal-root .wp-pin.wp-hint:not(.n):not(.wp-on){width:16px;height:16px;}
#wpal-root .wp-lbl.wp-hint{font-size:12.5px;}#wpal-root .wp-lbl.wp-hint b{text-decoration:underline;text-decoration-color:color-mix(in srgb,var(--u) 60%,transparent);text-underline-offset:3px;}
#wpal-root .wp-card.wp-hint,#wpal-root .wp-enl.wp-hint{outline:0;}
/* ATLAS CONTRAST (Luke 2026-11-01: "some text here isn't that visible with similar colors to the background"). On a phone too (Luke 2026-11-04: "phone version too"); `html:root` only keeps each rule's specificity as it was.
   A map label is read over ANY land or sea colour, in every style: the letters get a solid halo (--w-halo, set by each style) and sit nearer the full text colour
   (the grey second line was the worst); the numbers on pins, tags and cards are set mostly in the text colour with the unit's hue in the ring, not in the hue itself
   (a pale yellow unit made a pale yellow number on white). Held by tests/test_atlas_label_contrast.py: WCAG 4.5:1 at 3 zooms in every style. */
html:root #wpal-root .wp-lbl{color:var(--w-text);text-shadow:var(--w-ring);}
html:root #wpal-root .wp-lbl i{color:color-mix(in srgb,var(--w-sub) 30%,var(--w-text));}
html:root #wpal-root .wp-pin{color:color-mix(in srgb,var(--u) 30%,var(--w-text));}
html:root #wpal-root .wp-tag b{color:color-mix(in srgb,var(--u) 30%,var(--w-text));}
html:root #wpal-root .wp-card .n,html:root #wpal-root .wp-list button b{color:color-mix(in srgb,var(--u) 30%,var(--w-text));}
html:root #wpal-root .wp-hk{background:var(--w-pin);border:1.5px solid var(--u);color:var(--w-text);line-height:12px;}
html:is(.alto-retro,.alto-holo):root #wpal-root .wp-lbl:not(#_){text-shadow:var(--w-ring);}
#wpal-root .wp-mm{position:absolute;z-index:6;right:16px;bottom:66px;padding:5px;opacity:0;visibility:hidden;transition:opacity .28s ease,visibility 0s .28s;cursor:pointer;touch-action:none;}
#wpal-root .wp-mm.on{opacity:1;visibility:visible;transition:opacity .28s ease;}
#wpal-root .wp-mm svg{display:block;width:var(--mw,calc(var(--mh,86px)*2.05));height:var(--mh,86px);}
#wpal-root .wp-mm .rz{position:absolute;left:0;top:0;width:24px;height:24px;cursor:nwse-resize;touch-action:none;z-index:2;}
#wpal-root .wp-mm .rz::before{content:"";position:absolute;left:5px;top:5px;width:14px;height:14px;border:solid var(--w-text);border-width:2px 0 0 2px;border-radius:7px 0 0 0;}
#wpal-root .wp-mm .c{fill:color-mix(in srgb,var(--w-text) 16%,transparent);stroke:none;}
#wpal-root .wp-mm .c.u{fill:color-mix(in srgb,var(--u) 55%,transparent);}
#wpal-root .wp-mm circle{fill:var(--u);stroke:none;}
#wpal-root .wp-mm circle.h{fill:none;stroke:var(--w-text);stroke-width:1.6px;vector-effect:non-scaling-stroke;}
#wpal-root .wp-mm rect{fill:var(--accent,#5b6cff);fill-opacity:.1;stroke:var(--accent,#5b6cff);stroke-width:1.4px;vector-effect:non-scaling-stroke;cursor:move;}
#wpal-root .wp-mmtip{position:absolute;right:var(--mmr,16px);bottom:calc(var(--mmb,66px) + var(--mh,86px) + 16px);padding:3px 9px;font-size:11.5px;border-radius:8px;pointer-events:none;}
#wpal-root .wp-help{right:16px;top:64px;width:min(330px,calc(100% - 32px));display:block;white-space:normal;line-height:1.5;font-size:12.5px;padding:12px 14px;}
#wpal-root .wp-help kbd{font:inherit;font-weight:700;border:1px solid var(--w-edge);border-radius:5px;padding:0 5px;}
#wpal-root.wp-mmon .wp-list{bottom:calc(var(--mmb,66px) + var(--mh,86px) + 26px);}
/* the key opens above its toggle in the bottom-right row (key_toggle.py, Luke's pick A): while it is open the minimap beside it steps aside */
html:has(.key-pop.wk.open,#summary-wrap.open) #wpal-root .wp-mm{opacity:0;visibility:hidden;pointer-events:none;}
html:is(.mobile,.alto-editing) #wpal-root :is(.wp-nav,.wp-mm,.wp-mmtip,.wp-help){display:none !important;}
html.alto-retro #wpal-root :is(.wp-hk,.wp-help kbd,.wp-mm):not(#_){border-radius:0;}
html.alto-retro #wpal-root .wp-nav .wp-btn.r:not(#_){border:0;}html.alto-retro #wpal-root .wp-nav .wp-btn.r.on:not(#_){background:#d9ae55;color:#000;}
html.alto-retro #wpal-root .wp-at{font-family:var(--rt-f,inherit);}html.alto-retro #wpal-root .wp-at b{color:#efe6cf;font-weight:400;}
html.alto-retro #wpal-root .wp-mm rect{fill:#d9ae55;stroke:#d9ae55;}
@media (max-width:700px){#wpal-root :is(.wp-nav,.wp-mm,.wp-mmtip){display:none !important;}}
/* ONE ICON ROW at the bottom centre on a desktop (Luke, L-1104-122629, option C): Start Tour (which becomes the player in the same spot),
   flat map | globe, the whole world, zoom. The three groups stay three elements in the page (a phone keeps each where it was: the wrapper is
   display:contents there and nothing below applies); here they are flattened into the one bar. Where you are (back / name / next, and the minimap
   switch) is a small label bar just above it. */
#wpal-root .wp-row{display:contents;}
#wpal-root .wp-row > .wp-seg{display:none;}
@media (min-width:701px){
  html:not(.mobile) #wpal-root .wp-row{display:flex;align-items:center;gap:8px;left:50%;bottom:18px;transform:translateX(-50%);max-width:calc(100% - 32px);box-sizing:border-box;}
  html:not(.mobile) #wpal-root .wp-row > .wp-ctl,html:not(.mobile) #wpal-root .wp-row > .wp-tour:not([hidden]){display:contents;}
  html:not(.mobile) #wpal-root .wp-row > .wp-seg{display:inline-flex;order:20;margin:0 0 0 6px;position:relative;}
  html:not(.mobile) #wpal-root .wp-row > .wp-seg .wp-btn.r{border:0;color:var(--w-sub);}
  html:not(.mobile) #wpal-root .wp-row > .wp-seg .wp-btn.r[aria-pressed="true"]{color:var(--w-text);}
  html.alto-retro:not(.mobile) #wpal-root .wp-row > .wp-seg .wp-btn.r:not(#_){border:0;}
  html.alto-retro:not(.mobile) #wpal-root .wp-row > .wp-seg .wp-btn.r[aria-pressed="true"]:not(#_){color:#000;}
  html:not(.mobile) #wpal-root .wp-row > .wp-seg::before{content:'';position:absolute;left:-7px;top:5px;bottom:5px;width:1px;background:var(--w-edge);}
  html:not(.mobile) #wpal-root .wp-row .wp-tt{order:1;font-size:0 !important;gap:0;background:var(--accent,#5b6cff);border-color:transparent;color:#14122b;padding:5px 12px 5px 10px;}
  html:not(.mobile) #wpal-root .wp-row .wp-tt:hover{background:var(--accent,#5b6cff);filter:brightness(1.1);}
  html:not(.mobile) #wpal-root .wp-row .wp-tt::before{content:'\25B6  Start Tour';font-size:12.5px;font-weight:650;white-space:pre;}
  html:not(.mobile) #wpal-root .wp-row .wp-tt .wp-sw{display:none;}
  html:not(.mobile) #wpal-root .wp-row:has(> .wp-tour:not([hidden])) .wp-tt{display:none;}
  html:not(.mobile) #wpal-root .wp-row .wp-tour > *,html:not(.mobile) #wpal-root .wp-row > .wp-tour:not([hidden]) > *{order:1;}
  html:not(.mobile) #wpal-root .wp-row > .wp-tour .d{display:none;}
  html:not(.mobile) #wpal-root .wp-row > .wp-tour .c{max-width:clamp(120px,19vw,230px);white-space:nowrap;}
  html:not(.mobile) #wpal-root .wp-row > .wp-tour .x{margin-left:0;}
  html:not(.mobile) #wpal-root .wp-row .wp-ctl > .wp-btn:not(.wp-tt){width:30px;height:30px;padding:0;border-radius:50%;display:flex;align-items:center;justify-content:center;}
  html:not(.mobile) #wpal-root .wp-row .wp-ctl > .wp-btn:nth-child(2){order:21;font-size:0 !important;}
  html:not(.mobile) #wpal-root .wp-row .wp-ctl > .wp-btn:nth-child(2)::before{content:'';width:15px;height:15px;background:currentColor;
    -webkit-mask:var(--wp-whole) center/contain no-repeat;mask:var(--wp-whole) center/contain no-repeat;}
  html:not(.mobile) #wpal-root .wp-row .wp-ctl > .wp-btn:nth-child(4){order:22;}
  html:not(.mobile) #wpal-root .wp-row .wp-ctl > .wp-btn:nth-child(3){order:23;}
  html:not(.mobile) #wpal-root .wp-row{--wp-whole:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='black' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3h5v5M17 3l-5.5 5.5M8 17H3v-5M3 17l5.5-5.5'/%3E%3C/svg%3E");}
  html:not(.mobile) #wpal-root .wp-nav{left:50%;bottom:66px;transform:translateX(-50%);max-width:calc(100% - 32px);}
  html:not(.mobile) #wpal-root .wp-nav .wp-at{max-width:220px;}
  html.alto-retro:not(.mobile) #wpal-root .wp-row .wp-tt:not(#_){background:#d9ae55;color:#000;border-radius:0;}
  html.alto-editing:not(.mobile):has(#wpal-root:not([hidden]) .wp-row) #alto-edit-exit{bottom:73px;}
}
@media print{#wpal-root{display:none !important;}html.wpal-open #world{visibility:visible !important;}}
@media (max-width:700px){#wpal-root .wp-card{width:180px;padding:8px 10px 9px;}#wpal-root .wp-card.main{width:220px;}#wpal-root .wp-card h4{font-size:13px;}
  #wpal-root .wp-card.main h4{font-size:15px;}#wpal-root .wp-tour .d{display:none;}#wpal-root .wp-tour{bottom:68px;width:min(calc(100% - 32px),370px);box-sizing:border-box;}#wpal-root .wp-tour .c{flex:1;min-width:0;text-align:center;}#wpal-root .wp-tour .x{margin-left:8px;}
  #wpal-root .wp-key{bottom:120px;left:12px;max-width:calc(100% - 24px);}#wpal-root .wp-ctl{right:10px;top:8px;}
  html:not(.mobile) #wpal-root .wp-ctl{top:54px;left:10px;right:10px;justify-content:flex-end;flex-wrap:wrap;}   /* (a phone seen whole or a narrow window: the Tour / country / zoom group sat ON the title and the wordmark, and clipped the country name: it hangs under the header, wraps, its names whole; #23) */
  html.phone-whole #wpal-root .wp-ctl{top:112px !important;}
  #wpal-root .wp-ctl .wp-btn{white-space:nowrap;max-width:100%;}
  #wpal-root .wp-list{left:12px;right:12px;width:auto;top:auto;bottom:120px;max-height:40%;}
  #wpal-root .wp-enl > .node{zoom:1;max-width:calc(100vw - 28px);}}
"""
WORLD_CSS = WORLD_CSS.replace("__RING__", _ring())

WORLD_JS = r"""
var NS='http://www.w3.org/2000/svg', A=window.AltoWorld={}, ev={};
var S={k:1,cx:0,cy:0,vw:1,vh:1,kW:1,paths:{},bb:{},base:{},det:{},detOn:{},cont:{},a1:{},pins:{},lbls:{},tags:[],chev:[],sel:null,ti:-1,ptr:{},anim:null,cl:null,
  out:{},dimSig:null,bor:null,cur:null,rel:[],tour:true};
try{ S.tour=localStorage.getItem('alto-world-tour')!=='off'; }catch(x){}      // the Tour switch, remembered on this device
function on(e,f){ (ev[e]=ev[e]||[]).push(f); }
function emit(e,d){ (ev[e]||[]).slice().forEach(function(f){ try{ f(d); }catch(x){} }); }
function el(t,a,p){ var n=document.createElementNS(NS,t); if(a) for(var k in a) n.setAttribute(k,a[k]); if(p) p.appendChild(n); return n; }
function _wU(n,d){ return window._altoU ? window._altoU(n,d) : String(n); }   /* unit numbers, Roman or arabic (unit_numbers.py; an older page has no choice) */
function h(t,a,p,txt){ var n=document.createElement(t); if(a) for(var k in a) n.setAttribute(k,a[k]); if(txt!=null) n.textContent=txt; if(p) p.appendChild(n); return n; }
function dec(s){ var t=document.createElement('textarea'); t.innerHTML=s==null?'':String(s); return t.value; }
function clamp(v,a,b){ return Math.max(a,Math.min(b,v)); }
function mj(t){ return t*t*t*(10-15*t+6*t*t); }            // minimum jerk: Alto's one motion curve
function reduced(){ try{ return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }catch(x){ return false; } }
function phone(){ return S.vw<700; }
function lbo(){ return 2; }          // a name sits 2 px clearer of its pin's glow (phones too)

// ── geometry: integer delta rings → smooth closed curves (centripetal Catmull-Rom) ──
function decode(flat,q){ var x=flat[0],y=flat[1],o=[[x/q,y/q]]; for(var i=2;i<flat.length;i+=2){ x+=flat[i]; y+=flat[i+1]; o.push([x/q,y/q]); } return PJ?pjMap(o):o; }
function pjMap(o){ var mx=0,my=0; o.forEach(function(p){ mx+=p[0]; my+=p[1]; }); var c=eeR(mx/o.length,my/o.length), g=PJ.reg(PJC,c[0],c[1]); if(!g) return [];
  return o.map(function(p){ var l=eeR(p[0],p[1]); return PJ.fwd(l[0],l[1],g); }); }
function curve(P,dp){
  var n=P.length, f=function(v){ return v.toFixed(dp); };
  if(n<4){ var s='M'+f(P[0][0])+' '+f(P[0][1]); for(var j=1;j<n;j++) s+='L'+f(P[j][0])+' '+f(P[j][1]); return s+'Z'; }
  var d='M'+f(P[0][0])+' '+f(P[0][1]);
  for(var i=0;i<n;i++){
    var p0=P[(i-1+n)%n],p1=P[i],p2=P[(i+1)%n],p3=P[(i+2)%n];
    var l01=Math.sqrt(Math.hypot(p1[0]-p0[0],p1[1]-p0[1])),l12=Math.sqrt(Math.hypot(p2[0]-p1[0],p2[1]-p1[1])),l23=Math.sqrt(Math.hypot(p3[0]-p2[0],p3[1]-p2[1]));
    var a1=p1,a2=p2,e=1e-9;
    if(l01>e){ var a=2*l01*l01+3*l01*l12+l12*l12, nn=3*l01*(l01+l12); a1=[(p1[0]*a-p0[0]*l12*l12+p2[0]*l01*l01)/nn,(p1[1]*a-p0[1]*l12*l12+p2[1]*l01*l01)/nn]; }
    if(l23>e){ var b=2*l23*l23+3*l23*l12+l12*l12, m=3*l23*(l23+l12); a2=[(p2[0]*b+p1[0]*l23*l23-p3[0]*l12*l12)/m,(p2[1]*b+p1[1]*l23*l23-p3[1]*l12*l12)/m]; }
    d+='C'+f(a1[0])+' '+f(a1[1])+' '+f(a2[0])+' '+f(a2[1])+' '+f(p2[0])+' '+f(p2[1]);
  }
  return d+'Z';
}
// bb gets the box of the country's main landmass (its largest ring): France is zoomed to France, not to French Guiana as well
function rings2d(list,q,dp,bb){ var d='', best=-1; list.forEach(function(fl){ var P=decode(fl,q), b=[1e9,1e9,-1e9,-1e9]; if(P.length<2) return;
  P.forEach(function(p){ if(p[0]<b[0])b[0]=p[0]; if(p[1]<b[1])b[1]=p[1]; if(p[0]>b[2])b[2]=p[0]; if(p[1]>b[3])b[3]=p[1]; });
  var u=bb.u||(bb.u=[1e9,1e9,-1e9,-1e9]); u[0]=Math.min(u[0],b[0]); u[1]=Math.min(u[1],b[1]); u[2]=Math.max(u[2],b[2]); u[3]=Math.max(u[3],b[3]);   /* (the union of all its rings: a country of islands) */
  var a=(b[2]-b[0])*(b[3]-b[1]); if(a>best){ best=a; bb[0]=b[0]; bb[1]=b[1]; bb[2]=b[2]; bb[3]=b[3]; } d+=curve(P,dp); }); return d; }
function line2d(flat,q){ var P=decode(flat,q); if(P.length<2) return ''; var d='M'+P[0][0].toFixed(2)+' '+P[0][1].toFixed(2); for(var i=1;i<P.length;i++) d+='L'+P[i][0].toFixed(2)+' '+P[i][1].toFixed(2); return d; }
function quad(a,b,bend){ var mx=(a[0]+b[0])/2,my=(a[1]+b[1])/2,dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy)||1,k=bend*Math.min(L,520);
  return {c:[mx-dy/L*k,my+dx/L*k],L:L}; }

// ── view ──
// The engine may scale the whole page (CSS zoom on <html>, e.g. ×0.85 on a 1440 px window): the map is laid out in CSS px, while
// events and getBoundingClientRect come in the window's px. cp() turns a window point into the map's own (S.z, S.rl, S.rt from resize).
function cp(x,y){ return [(x-(S.rl||0))/(S.z||1),(y-(S.rt||0))/(S.z||1)]; }
function scr(x,y){ if(S.globe) return gScr(x,y); return [(x-S.cx)*S.k+S.vw/2,(y-S.cy)*S.k+S.vh/2]; }
function wld(sx,sy){ if(S.globe){ var w=gWld(sx,sy); if(w) return w; return [S.cx,S.cy]; } return [(sx-S.vw/2)/S.k+S.cx,(sy-S.vh/2)/S.k+S.cy]; }
// (a phone on its side, F5: the map sits between the header row's foot and the Tour bar's top, 14 pt clear of the island's insets: Safari's bars leave ~250 pt, so the old 56 / 124
// left 70 pt and the whole world ran under the header and the Tour bar)
function side(n){ return Math.max(0,parseFloat(getComputedStyle(document.documentElement).getPropertyValue(n))||0); }
function sideways(){ return S.vh<500&&document.documentElement.classList.contains('mobile'); }      // (a phone on its side: wider than phone() allows, but short)
// (three cases, in this order. One country on a short landscape, e8 / #19: the pill and the Tour block are a column at the left, the map and its cards live beside it, never
// under the 44 pt header row. Any other map on a phone on its side, F5. Else the upright phone's and the desktop's bands.)
function inset(){ if(shortC()){ var Ll=30; (S.obs||[]).forEach(function(r){ if(r[0]<S.vw*.3&&r[2]<S.vw*.5) Ll=Math.max(Ll,r[2]+10); }); return {t:Math.max(S.top||52,44)+6,b:8,l:Ll,r:66}; }
  var I=sideways()?{t:Math.max(S.top||0,44)+6,b:S.tour?64:10,l:14+side('--sh-left'),r:14+side('--sh-right')}:phone()?{t:56,b:124,l:14,r:14}:{t:60,b:96,l:30,r:70};      // (clear of the page's own corner buttons and side rail)
  if(sideways()&&S.tour){ var tb=tourBox(); if(tb&&tb[2]<S.vw*.5){ I.b=10; I.l=Math.max(I.l,tb[2]+10); } }      // (the Tour bar is a block at the left on a short landscape, e8: clear of it means beside it, not above it)
  return I; }
function tourBox(){ var e=S.tourEl; if(!e) return null; var h=e.hidden; if(h) e.hidden=false; var r=e.getBoundingClientRect(); if(h) e.hidden=true; if(r.width<2||r.height<2) return null;
  var a=cp(r.left,r.top), q=cp(r.right,r.bottom); return [a[0],a[1],q[0],q[1]]; }
function fitBox(bb,pad,xl){ var I=inset(); I.l+=xl||0; var w=Math.max(S.vw-I.l-I.r-2*pad,40), hh=Math.max(S.vh-I.t-I.b-2*pad,40), bw=Math.max(bb[2]-bb[0],1e-3), bh=Math.max(bb[3]-bb[1],1e-3);
  var k=Math.min(w/bw,hh/bh); return {k:k,cx:(bb[0]+bb[2])/2-((I.l-I.r)/2)/k,cy:(bb[1]+bb[3])/2-((I.t-I.b)/2)/k}; }
// The whole world, centred in the map (Luke, 2026-10-26: "have the map centered when opening from homepage"): the same margin on either
// side (the map's bars float over the sea), less on a short landscape phone; a phone held upright shows the world taller (60% of its
// height) and the reader pans sideways from its middle.
function worldView(){ var short=S.vh<500, px=phone()?10:short?16:40, py=short?18:62, bw=2000, bh=974;
  // (a phone on its side, the whole world: still the map's middle, as Luke asked. Its top margin is the header row's foot + 6 and the foot's margin is the same, so nothing is
  // under the 44 pt row and the world is not pushed off centre (the first F5 fit centred it in the box between the header and the Tour bar: 7 px high and 0.669 of a 750 x 342
  // map's height). Either side clears the wider of the island's two insets by 14 pt. The Tour block floats over the far south-west Pacific, open sea. One country keeps its own fit.)
  if(sideways()&&!S.globe&&!one()){ var m=Math.max(S.top||0,44)+6, sx=14+Math.max(side('--sh-left'),side('--sh-right')); return {k:Math.min((S.vw-2*sx)/bw,(S.vh-2*m)/bh),cx:0,cy:0}; }
  var k=Math.min((S.vw-2*px)/bw,(S.vh-2*py)/bh); if(phone()&&!short) k=Math.max(k,(S.vh-2*py)*.6/bh);
  if(S.globe) return {k:Math.min(S.vw*.42,(S.vh-2*py)*.46)/GR,cx:S.cx,cy:0};          // (the globe: whole, turned where it was)
  return {k:k,cx:0,cy:0}; }
function apply(){ if(S.mmBox) mmBox(); if(S.globe) gDraw();
  S.g.setAttribute('transform','translate('+(S.vw/2-S.cx*S.k).toFixed(2)+' '+(S.vh/2-S.cy*S.k).toFixed(2)+') scale('+S.k.toFixed(5)+')');
  place();
}
function setView(cx,cy,k){ var kmin=S.kW*(phone()?.35:.6), kmax=S.kW*60; S.k=clamp(k,kmin,kmax); S.cx=S.globe?wrapX(cx):clamp(cx,-1100,1100); S.cy=clamp(cy,-560,560); apply(); settleSoon(); }
function zoomAt(f,sx,sy){ S.zt=performance.now(); var p=wld(sx,sy), k=clamp(S.k*f,S.kW*(phone()?.35:.6),S.kW*60); S.cx=p[0]-(sx-S.vw/2)/k; S.cy=p[1]-(sy-S.vh/2)/k; S.k=k; stop(); apply(); settleSoon(); }
function stop(){ if(S.anim){ cancelAnimationFrame(S.anim.raf); S.anim=null; } }
function fly(cx,cy,k,done,early){
  if(S.globe) cx+=2000*Math.round((S.cx-cx)/2000);                             // (on the globe: the short way round)
  stop(); var c0=[S.cx,S.cy,S.k], d=Math.hypot(cx-c0[0],cy-c0[1]), kmin=Math.min(c0[2],k), l0=Math.log(c0[2]), l1=Math.log(k);
  var far=d*kmin/Math.max(S.vw,1), dip=far>1.1&&!phone()?Math.log(Math.max((S.vw*.85)/(d*kmin),.08)):0;       // a long flight rises first (not on a phone)
  var cap=1875*d*Math.exp((l0+l1)/2+dip)/(1.4*Math.max(S.vw,1));            // min-jerk's peak speed is 1.875 d/T: kept under 1.4 widths a second
  var ms=reduced()?0:clamp(Math.max(480+260*Math.log2(1+far)+90*Math.abs(l1-l0)/Math.LN2,cap),480,phone()?1500:1100);
  if(!ms){ S.cx=cx; S.cy=cy; S.k=k; apply(); settleSoon(); if(early) early(); if(done) done(); return; }
  var t0=performance.now(), pre=early?Math.max(0,ms-200):-1;
  var A0={raf:0}; S.anim=A0;
  (function step(now){
    var t=clamp((now-t0)/ms,0,1), e=mj(t);
    S.cx=c0[0]+(cx-c0[0])*e; S.cy=c0[1]+(cy-c0[1])*e; S.k=Math.exp(l0+(l1-l0)*e+dip*4*e*(1-e)); apply();
    if(pre>=0&&now-t0>=pre&&S.anim===A0){ pre=-1; early(); }
    if(t<1&&S.anim===A0) A0.raf=requestAnimationFrame(step); else if(S.anim===A0){ S.anim=null; settleSoon(); if(done) done(); emit('land',S.sel); }
  })(t0);
}
var settleT=0; function settleSoon(){ clearTimeout(settleT); settleT=setTimeout(settle,140); }
function settle(){ S.ffTk=null; detail(); labels(); ffSync(); }

// ── page data ──
function D(){ return A.data||{}; }
function N(id){ return (D().nodes||{})[id]; }
function placed(id){ var n=N(id); return n&&n.x!=null; }
function unitOf(id){ var n=N(id); return n?n.a:0; }
function stops(){ var o=[]; (D().u||[]).forEach(function(u){ if(u.hub) o.push(u.hub); (u.st||[]).forEach(function(id){ if(placed(id)) o.push(id); }); }); return o; }
function hubUnit(id){ var U=D().u||[]; for(var a=0;a<U.length;a++) if(U[a].hub===id) return a; return -1; }
function ucls(a){ return 'wu'+(a%12); }
function placeOf(id){ var n=N(id); while(n&&n.x==null&&n.par){ id=n.par; n=N(id); } return n&&n.x!=null?id:null; }
// every card in the order the Tour and the arrow keys hop through them: each stop, then the cards clustered round it
function seq(){ var o=[]; stops().forEach(function(id){ o.push(id); ((D().cl||{})[id]||[]).forEach(function(c){ o.push(c); }); }); return o; }
// the reader's filters (the engine dims a card it hides): a filtered-out card's pin fades and the hops skip it
function out(id){ var e=document.getElementById('node-'+id), c=e&&e.querySelector('.node-card'); return !!(c&&(c.classList.contains('dimmed')||c.classList.contains('ent-dimmed')||c.classList.contains('rel-dimmed'))); }
function live(){ return seq().filter(function(id){ return !S.out[id]; }); }

// ── drawing ──
function drawBase(G){
  S.base=G; var q=G.q, used=D().used||{};
  if(!PJ) (G.grat||[]).forEach(function(fl){ el('path',{d:line2d(fl,q),'class':'wp-grat'},S.gGrat); });
  if(G.sphere&&!PJ) el('path',{d:curve(decode(G.sphere,q),1),'class':'wp-sphere'},S.gGrat);
  Object.keys(G.c).sort().forEach(function(cid){
    PJC=cid; var bb=[1e9,1e9,-1e9,-1e9], d=rings2d(G.c[cid],q,1,bb); S.bb[cid]=bb;
    var p=el('path',{d:d,'class':'wp-c'+(used[cid]!=null?' wp-u '+ucls(used[cid]):'')+(PJ&&cid===D().scope&&GEO.s&&GEO.s[cid]?' wp-hid':'')},S.gLand); p._base=d; p._cid=cid; S.paths[cid]=p;
    p.addEventListener('click',function(){ if(S.dragged||(D().used||{})[cid]==null) return; var f=firstIn(cid); if(f) A.select(f); });
  });
}
function firstIn(cid){ var s=stops(); for(var i=0;i<s.length;i++) if(N(s[i])&&N(s[i]).c===cid) return s[i]; return null; }
function drawArcs(){
  var g=S.gArcs; while(g.firstChild) g.removeChild(g.firstChild); S.chev=[]; S.tubes=[];
  var U=D().u||[], prev=null;
  U.forEach(function(u,a){
    var gu=el('g',{'class':ucls(a),'data-u':a},g), tops=(u.tops||[]).filter(placed);
    for(var i=0;i+1<tops.length;i++) tube(gu,N(tops[i]),N(tops[i+1]),a,.22,true);
    tops.forEach(function(t){ (D().cl[t]||[]).concat(kidsPlaced(t)).forEach(function(c){ if(placed(c)&&N(c).par===t) tube(gu,N(t),N(c),a,.12,false,'k'); }); });
    if(prev&&tops.length){ var p0=N(prev),p1=N(tops[0]); if(Math.hypot(p1.x-p0.x,p1.y-p0.y)>1){ var Q=quad([p0.x,p0.y],[p1.x,p1.y],.18);
      el('path',{d:'M'+p0.x+' '+p0.y+'Q'+Q.c[0].toFixed(2)+' '+Q.c[1].toFixed(2)+' '+p1.x+' '+p1.y,'class':'wp-arc hand'},gu);
      S.tubes.push({a:[p0.x,p0.y],b:[p1.x,p1.y],u:a,k:'hand'}); } }
    if(tops.length) prev=tops[tops.length-1];
  });
}
function kidsPlaced(t){ var o=[]; var all=D().nodes||{}; for(var id in all) if(all[id].par===t&&all[id].x!=null) o.push(id); return o; }
function tube(g,a,b,u,bend,chev,only){
  if(Math.hypot(b.x-a.x,b.y-a.y)<.5) return; S.tubes.push({a:[a.x,a.y],b:[b.x,b.y],u:u,k:only||''});
  var Q=quad([a.x,a.y],[b.x,b.y],bend), d='M'+a.x+' '+a.y+'Q'+Q.c[0].toFixed(2)+' '+Q.c[1].toFixed(2)+' '+b.x+' '+b.y;
  if(only){ el('path',{d:d,'class':'wp-arc '+only},g); return; }
  el('path',{d:d,'class':'wp-arc h'},g); el('path',{d:d,'class':'wp-arc m'},g); el('path',{d:d,'class':'wp-arc s'},g);
  if(chev) S.chev.push({a:[a.x,a.y],c:Q.c,b:[b.x,b.y],u:u});
}
function drawPins(){
  var all=D().nodes||{}, groups={};
  Object.keys(all).forEach(function(id){ var n=all[id]; if(n.x==null) return;
    var key=n.x.toFixed(1)+','+n.y.toFixed(1); (groups[key]=groups[key]||[]).push(id);
    var p=h('button',{type:'button','class':'wp-pin '+ucls(n.a),'aria-label':dec(n.n+' '+n.t+' — '+(n.pl||''))},S.lPins);
    p.addEventListener('click',function(e){ e.stopPropagation(); if(!S.dragged) A.select(id); });
    if(n.r){ var s=el('svg',{'class':'wp-nm',viewBox:'-8 -16 16 17'},p); el('path',{d:'M0,0 c-5,-7 -8,-11 -8,-15 a8,8 0 1 1 16,0 c0,4 -3,8 -8,15z'},s);
      p.title='Place named in your notes'+(n.nm?': '+dec(n.nm):''); }
    var t=h('span',null,p,''); var L=h('div',{'class':'wp-lbl'},S.lLbl); h('b',null,L,dec(n.pl||'')); h('i',null,L,dec(n.t||''));
    S.pins[id]={el:p,num:t,lbl:L,off:[0,0]};
  });
  Object.keys(groups).forEach(function(k){ var g=groups[k]; if(g.length<2) return;            // cards sharing a capital fan round it
    g.forEach(function(id,i){ var a=-Math.PI/2+i*2*Math.PI/g.length, r=12+3*g.length; S.pins[id].off=[r*Math.cos(a),r*Math.sin(a)]; S.pins[id].fan=1; }); });
  (D().u||[]).forEach(function(u,a){
    var tg=h('button',{type:'button','class':'wp-tag '+ucls(a)},S.lTag); h('b',{'class':'un-n'},tg,_wU(a+1, 'numbers')); tg.appendChild(document.createTextNode(dec((D().acts[a]||{}).n||''))); h('span',null,tg,' · '+(u.tops||[]).length);
    tg.addEventListener('click',function(e){ e.stopPropagation(); if(S.dragged) return; if(u.hub) A.select(u.hub); else A.unit(a); });
    S.tags.push({el:tg,a:a});
  });
}
// Markers (the shared rules, Luke 2026-10-22: "shifting so much and changing size"): every pin, name and tag keeps one screen size and is
// pinned to its place, so a zoom or a pan changes only its transform; which names show, where the tags sit and whether pins carry their
// numbers is decided once the gesture settles (bands, not thresholds), a marker keeps its place while it is still free, and what goes fades.
function place(){
  var big=S.big;
  for(var id in S.pins){ var P=S.pins[id], n=N(id), s=scr(n.x,n.y), f=big?1.6:1, x=s[0]+P.off[0]*f, y=s[1]+P.off[1]*f;
    if(s[2]===false){ x=-9999; y=-9999; } P.el.style.visibility=s[2]===false?'hidden':'';
    P.x=x; P.y=y; P.el.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)';
    P.lbl.style.transform='translate(-50%,0) translate('+x.toFixed(1)+'px,'+(y+(big?16:10)+lbo()).toFixed(1)+'px)'; }
  // a one-country map (e8): a state's own card that is the state's only card (Nevada's, pinned on Carson City beside Sacramento) slides to the middle of its state
  // while its capital is crowded, as far as it overlaps; pushing every pin apart where it stood sent California's and Nevada's down the Pacific in a column
  if(D().scope&&S.sts&&!S.globe){ var by=null;
    for(var q3 in S.pins){ var Pc=S.pins[q3]; if(Pc.cen===undefined){ if(!by){ by={par:{}}; S.sts.forEach(function(s){ by['$'+dec(s.n)]=s; }); for(var q0 in D().nodes){ var m0=N(q0); if(m0&&m0.par&&m0.x!=null) by.par[m0.par]=1; } }
        var s2=by['$'+dec(N(q3).pl||'')]; var n3=N(q3), ins=0; if(PJ) for(var kb in PJ.box){ var Xb=PJ.box[kb]; if(n3.x/ESC>=Xb[0]&&n3.x/ESC<=Xb[2]&&n3.y/ESC>=Xb[1]&&n3.y/ESC<=Xb[3]) ins=1; }      // (not in the small Alaska / Hawaii frames)
        Pc.cen=s2&&!ins&&!by.par[q3]&&!Pc.fan?[s2.x,s2.y]:null; }
      if(!Pc.cen||Pc.x<-9000) continue; var mo=0; for(var q4 in S.pins){ var Po=S.pins[q4]; if(Po===Pc||Po.x<-9000) continue; mo=Math.max(mo,Math.min(38-Math.abs(Po.x-Pc.x),24-Math.abs(Po.y-Pc.y))); }
      if(mo>0){ var cc=scr(Pc.cen[0],Pc.cen[1]), tt=Math.min(1,mo/10); Pc.x+=(cc[0]-Pc.x)*tt; Pc.y+=(cc[1]-Pc.y)*tt; } } }
  if(D().scope){ var SA=[]; for(var q1 in S.pins){ var Z=S.pins[q1]; if(Z.x>-9000) SA.push(Z); }   // a one-country map: pins that would overprint (California's 1.1-3 / 1.1-4) are pushed apart on screen
    for(var it=0;it<10;it++){ var mvd=0;
      for(var i1=0;i1<SA.length;i1++) for(var j1=i1+1;j1<SA.length;j1++){ var a1=SA[i1], b1=SA[j1], dx=b1.x-a1.x, dy=b1.y-a1.y, ox=38-Math.abs(dx), oy=24-Math.abs(dy);
        if(ox>0&&oy>0){ mvd=1; if(oy<=ox){ var sy=(dy>0||(dy===0))?1:-1, m=oy/2+.5; a1.y-=sy*m; b1.y+=sy*m; } else { var sx=dx>=0?1:-1, m2=ox/2+.5; a1.x-=sx*m2; b1.x+=sx*m2; } } }
      if(!mvd) break; }
    SA.forEach(function(Z){ Z.el.style.transform='translate('+Z.x.toFixed(1)+'px,'+Z.y.toFixed(1)+'px)'; Z.lbl.style.transform='translate(-50%,0) translate('+Z.x.toFixed(1)+'px,'+(Z.y+(big?16:10)+lbo()).toFixed(1)+'px)'; }); }
  if(S.sts) S.sts.forEach(function(s){ if(s.on){ var c=scr(s.x,s.y); s.lbl.style.transform='translate(-50%,-50%) translate('+c[0].toFixed(1)+'px,'+c[1].toFixed(1)+'px)'; } });
  if(S.insL){ var tk=[], LB=[]; for(var id3 in S.pins){ var Pl=S.pins[id3], Lq=Pl.lbl; if(Pl.x>-9000&&Lq&&!Lq.classList.contains('wp-off')){ var lw=Lq.offsetWidth, lh=Lq.offsetHeight, ly=Pl.y+(big?16:10)+lbo(); if(lw) LB.push([Pl.x-lw/2,ly,Pl.x+lw/2,ly+lh]); } }   // (the cards' names under their pins, sim1111d: "Alaska / Erie & Co" over HAWAII)
    var OB=S.obs||[], RT=[]; if(!S.globe) S.chev.forEach(function(C){ for(var u=0;u<=1.001;u+=.08){ var x=(1-u)*(1-u)*C.a[0]+2*(1-u)*u*C.c[0]+u*u*C.b[0], y=(1-u)*(1-u)*C.a[1]+2*(1-u)*u*C.c[1]+u*u*C.b[1]; RT.push(scr(x,y)); } });
    // a frame's name sits clear of every pin, the cards' names, the other frame's name, the route lines and the map's panels (sim1111f E2: on Safari's real
    // 402 x 714 the three old spots all hit something and the first, over pin 1.1-3, was kept): above / below / inside its frame at the left, then at the right,
    // then beside it; if none is free, the one that hits least
    S.insL.forEach(function(t){ var c=scr(t.x,t.y), c0=scr(t.x,t.y0), c1=scr(t.x1,t.y), w=(t.lbl.offsetWidth||80)+4, hh=18, X0=c[0]+4, X1=c1[0]-w-4,
      cand=[[X0,c0[1]-hh-2],[X0,c[1]+3],[X0,c0[1]+3],[X0,c[1]-hh-3],[X1,c0[1]-hh-2],[X1,c[1]+3],[X1,c[1]-hh-3],[X1,c0[1]+3],[c[0]-w-4,c0[1]+3],[c[0]-w-4,c[1]-hh],[c1[0]+4,c0[1]+3],[c1[0]+4,c[1]-hh]], pick=cand[0], least=1e9;
    LB.forEach(function(o){ if(o[1]>c[1]-4&&o[1]<c[1]+20&&o[0]<c1[0]&&o[2]>c[0]) [X0,X1].forEach(function(x){ cand.push([x,o[3]+3]); }); });      // (and under a card's name that sits under the frame)
    for(var ci=0;ci<cand.length;ci++){ var q=cand[ci], bad=0;
      for(var id2 in S.pins){ var Pn=S.pins[id2]; if(Pn.x>-9000&&Math.abs(Pn.x-(q[0]+w/2))<w/2+(big?21:12)&&Math.abs(Pn.y-(q[1]+hh/2))<hh/2+(big?14:10)) bad+=10; }
      tk.forEach(function(o){ if(Math.abs(o[0]-q[0])<Math.max(o[2],w)&&Math.abs(o[1]-q[1])<hh) bad+=10; });
      LB.forEach(function(o){ if(q[0]<o[2]+1&&q[0]+w>o[0]-1&&q[1]<o[3]+2&&q[1]+hh>o[1]-2) bad+=5; });
      OB.forEach(function(o){ if(q[0]<o[2]+3&&q[0]+w>o[0]-3&&q[1]<o[3]+2&&q[1]+hh>o[1]-2) bad+=8; });
      RT.forEach(function(r){ if(r[0]>q[0]-2&&r[0]<q[0]+w+2&&r[1]>q[1]-2&&r[1]<q[1]+hh+2) bad+=1; });
      if(q[0]<4||q[0]+w>S.vw-4||q[1]<(S.top||0)||q[1]+hh>S.vh-4) bad+=8;
      if(bad<least){ least=bad; pick=q; } if(!bad) break; }
    tk.push([pick[0],pick[1],w]); t.lbl.style.transform='translate('+pick[0].toFixed(1)+'px,'+pick[1].toFixed(1)+'px)'; t.lbl.style.display=S.globe?'none':''; }); }
  S.tags.forEach(function(T){ if(T.pos&&T.d){ var s=scr(T.pos[0],T.pos[1]); T.el.style.transform='translate(-50%,-50%) translate('+(s[0]+T.d[0]).toFixed(1)+'px,'+(s[1]+T.d[1]).toFixed(1)+'px)'; } });
  var ov=S.ovChev; while(ov.firstChild) ov.removeChild(ov.firstChild);
  if(S.globe) gArcs(); else if(S.ovg&&S.ovg.firstChild) S.ovg.textContent='';
  if(!S.globe) S.chev.forEach(function(C){ var t=.5, x=(1-t)*(1-t)*C.a[0]+2*(1-t)*t*C.c[0]+t*t*C.b[0], y=(1-t)*(1-t)*C.a[1]+2*(1-t)*t*C.c[1]+t*t*C.b[1];
    var tx=2*(1-t)*(C.c[0]-C.a[0])+2*t*(C.b[0]-C.c[0]), ty=2*(1-t)*(C.c[1]-C.a[1])+2*t*(C.b[1]-C.c[1]), s=scr(x,y);
    if(Math.hypot(C.b[0]-C.a[0],C.b[1]-C.a[1])*S.k<46) return;
    el('path',{d:'M-4,-4L3,0L-4,4','class':'wp-chev','transform':'translate('+s[0].toFixed(1)+' '+s[1].toFixed(1)+') rotate('+(Math.atan2(ty,tx)*180/Math.PI).toFixed(1)+')',opacity:S.sel!=null&&unitOf(S.sel)!==C.u?.25:1},ov); });
  // the enlarged card's links to other cards (the hover lines of every other format): dashed arcs from its place to theirs
  var rv=S.ovRel; while(rv.firstChild) rv.removeChild(rv.firstChild);
  var A0=S.cur&&S.pins[placeOf(S.cur)];
  if(A0) S.rel.forEach(function(to){ var P=S.pins[to]; if(!P||P===A0||S.out[to]) return; var Q=quad([A0.x,A0.y],[P.x,P.y],.2), g=el('g',{'class':ucls(N(to).a)},rv);
    var d='M'+A0.x.toFixed(1)+' '+A0.y.toFixed(1)+'Q'+Q.c[0].toFixed(1)+' '+Q.c[1].toFixed(1)+' '+P.x.toFixed(1)+' '+P.y.toFixed(1);
    el('path',{d:d,'class':'wp-rel'},g); el('path',{d:d,'class':'wp-relh','data-to':to},g);
    el('circle',{cx:P.x.toFixed(1),cy:P.y.toFixed(1),r:4.5,'class':'wp-reld'},g); });
  cluster(); (S.ghosts||[]).forEach(gpos);
}
function band(was,v,lo,hi){ return was?v>=lo:v>=hi; }
function off(e,on){ e.classList.toggle('wp-off',!on); }
function labels(){                                  // decided once a gesture settles: names that fit, the ones already showing first
  if(D().scope) S.obs=obstacles();                  // (the map's panels, for the frame names: measured here and on resize, not every frame)
  var lvl=S.k/S.kW, big=S.big=band(S.big,lvl,1.65,1.9), tags=S.tagsOn=!band(!S.tagsOn,lvl,1.3,1.55), tight=!big;
  for(var id0 in S.pins){ var P0=S.pins[id0], n0=N(id0); P0.el.classList.toggle('n',big); P0.num.textContent=big?(n0.n||''):''; }
  place();
  var taken=[];
  var mob=document.documentElement.classList.contains("mobile"); for(var id in S.pins){ var P=S.pins[id], q=[P.x-8,P.y-8,P.x+8,P.y+8];   // a pin as it is really drawn: its number plate when zoomed in and its count badge, not a 16 px dot (phone audit B12, 2026-11-26: "Erie & Co" under the "2.1-1" plate)
    if(mob&&P.el&&P.el.offsetWidth){ [P.el].concat([].slice.call(P.el.children)).forEach(function(e){ var r=e.getBoundingClientRect(); if(r.width<1) return; var a=cp(r.left,r.top), b=cp(r.right,r.bottom); q=[Math.min(q[0],a[0]-2),Math.min(q[1],a[1]-2),Math.max(q[2],b[0]+2),Math.max(q[3],b[1]+2)]; }); }
    taken.push(q); }
  if(S.cl) S.cl.boxes.forEach(function(b){ taken.push(b); });
  [S.rowEl,S.ctlEl,S.keyEl,S.tourEl,S.list,S.navEl,S.mmEl].forEach(function(e){ if(!e||e.hidden||(e===S.mmEl&&!e.classList.contains('on'))) return; var r=e.getBoundingClientRect(); if(!r.width) return;      // the map's own panels: no name goes under them
    var a=cp(r.left,r.top), b=cp(r.right,r.bottom); taken.push([a[0]-6,a[1]-6,b[0]+6,b[1]+6]); });
  var FR=[]; if(S.insL&&shortC()) S.insL.forEach(function(t){ var a=scr(t.x,t.y0), b=scr(t.x1,t.y); FR.push([a[0],a[1],b[0],b[1]]); });      // (a phone on its side: a lower-48 card's name stays off the Alaska / Hawaii frames, e8)
  var hit=function(b,sl){ sl=sl||0; for(var i=0;i<taken.length;i++){ var t=taken[i]; if(b[0]+sl<t[2]&&b[2]-sl>t[0]&&b[1]+sl<t[3]&&b[3]-sl>t[1]) return true; } return false; };
  var seenC={}, order=Object.keys(S.hint||{}).concat(stops(),Object.keys(S.pins)), was=order.filter(function(id){ return S.pins[id]&&S.pins[id].on; });
  was.concat(order).forEach(function(id){ var P=S.pins[id]; if(!P||P._done===S) return; P._done=S; var n=N(id);
    var L=P.lbl, show=!S.out[id]&&!(S.cl&&S.cl.id===id)&&P.x>-50&&P.x<S.vw+50&&P.y>-50&&P.y<S.vh+50;
    if(show&&tight){ if(seenC[n.c]&&n.k==='country') show=false; seenC[n.c]=1; }
    L.querySelector('i').style.display=tight?'none':'';
    if(show){ var w=L.offsetWidth, hh=L.offsetHeight, y=P.y+(tight?10:16)+lbo(), b=[P.x-w/2,y,P.x+w/2,y+hh]; if(hit(b,P.on?1:0)||b[3]>S.vh-2||b[0]<2||b[2]>S.vw-2||FR.some(function(f){ return !(P.x>f[0]&&P.x<f[2]&&P.y>f[1]&&P.y<f[3])&&b[0]<f[2]&&b[2]>f[0]&&b[1]<f[3]&&b[3]>f[1]; })) show=false; else taken.push(b); }      // (a name that would be cut by the screen's edge stays off: e8)
    P.on=show; off(L,show); });
  for(var k in S.pins) delete S.pins[k]._done;
  if(S.sts){ var lv=S.k/(S.kHome||S.kW), bs=phone()?3:2.2; S.sts.forEach(function(s){ var c=scr(s.x,s.y), L=s.lbl, show=lv>=bs&&c[2]!==false&&c[0]>24&&c[0]<S.vw-24&&c[1]>24&&c[1]<S.vh-24;
    if(show){ var w=L.offsetWidth, hh=L.offsetHeight, b=[c[0]-w/2,c[1]-hh/2,c[0]+w/2,c[1]+hh/2]; if(hit(b)) show=false; else taken.push(b); }
    s.on=show; off(L,show); if(show) L.style.transform='translate(-50%,-50%) translate('+c[0].toFixed(1)+'px,'+c[1].toFixed(1)+'px)'; }); }
  // the unit tags (world view only): beside their unit's pins where nothing else is; a tag keeps its side while that is free
  S.tags.forEach(function(T){ var u=D().u[T.a], ids=(u.tops||[]).filter(placed); if(!ids.length){ T.pos=null; off(T.el,false); return; }
    var cx=0,cy=0; ids.forEach(function(i){ cx+=N(i).x; cy+=N(i).y; }); cx/=ids.length; cy/=ids.length; T.pos=[cx,cy];
    var w=T.el.offsetWidth||120, hh=T.el.offsetHeight||22, s=scr(cx,cy), best=null, I=inset();
    var fits=function(v,sl){ var dx=v[0]*(w/2+44), dy=v[1]*(hh/2+40), b=[s[0]+dx-w/2,s[1]+dy-hh/2,s[0]+dx+w/2,s[1]+dy+hh/2];
      if(b[0]<10||b[2]>S.vw-10||b[1]<I.t||b[3]>S.vh-I.b||hit(b,sl)) return null; taken.push(b); return [dx,dy]; };
    if(T.v) best=fits(T.v,3);
    if(!best) [[-1,0],[1,0],[0,-1],[0,1],[-1,-1],[1,-1],[-1,1],[1,1],[-1.6,0],[1.6,0],[0,-1.8],[0,1.8]].some(function(v){ best=fits(v,0); if(best) T.v=v; return !!best; });
    if(best) T.d=best; off(T.el,!!best&&tags); });
  place();
}

// ── a one-country map's states as filled shapes (the hosted a1p tier: faces of the same Natural Earth coast + border lines) ──
function stDraw(T){ if(!PJ||S.sts||!S.gLand) return; var used=D().st||{}, g=el('g',{'class':'wp-sts'},S.gLand); PJC=D().scope; S.sts=[]; S.sts._T=T;
  S.insL=[]; for(var k in PJ.box){ var X=PJ.box[k]; el('rect',{x:X[0]*ESC,y:X[1]*ESC,width:(X[2]-X[0])*ESC,height:(X[3]-X[1])*ESC,'class':'wp-frame'},g);
    S.insL.push({x:X[0]*ESC,x1:X[2]*ESC,y:X[3]*ESC,y0:X[1]*ESC,lbl:h('div',{'class':'wp-lbl wp-stn wp-inl'},S.lLbl,k==='A'?'Alaska':k==='H'?'Hawaii':k)}); }
  T.s.forEach(function(r,i){ var d='', big=-1, cx=0, cy=0;
    r[1].forEach(function(fl){ var P=decode(fl,T.q); if(P.length<3) return; var b=[1e9,1e9,-1e9,-1e9]; P.forEach(function(p,j){ d+=(j?'L':'M')+p[0].toFixed(2)+' '+p[1].toFixed(2); if(p[0]<b[0])b[0]=p[0]; if(p[1]<b[1])b[1]=p[1]; if(p[0]>b[2])b[2]=p[0]; if(p[1]>b[3])b[3]=p[1]; }); d+='Z';
      var a=(b[2]-b[0])*(b[3]-b[1]); if(a>big){ big=a; cx=(b[0]+b[2])/2; cy=(b[1]+b[3])/2; } });
    var u=used[r[0]], p=el('path',{d:d,'class':'wp-c wp-s t'+(i%5)+(u!=null?' wp-u '+ucls(u):'')},g), L=h('div',{'class':'wp-lbl wp-stn wp-off'},S.lLbl,dec(r[0]));
    S.sts.push({n:r[0],p:p,x:cx,y:cy,fl:r[1],lbl:L,on:false}); });
  mmDraw(); labels(); gAgain(); }
function gSts(x,W,H){ var T=S.sts._T; PJC=D().scope;
  S.sts.forEach(function(s){ var st=getComputedStyle(s.p); x.fillStyle=st.fill; x.strokeStyle=st.stroke; x.lineWidth=s.p.classList.contains('wp-u')?2.2:1.3; x.beginPath();
    s.fl.forEach(function(fl){ var P=decode(fl,T.q), last=null, pts=[]; P.forEach(function(w){ var l=eeI(w[0],w[1]); if(last!=null){ while(l[0]-last>180) l[0]-=360; while(l[0]-last<-180) l[0]+=360; } last=l[0]; pts.push([(l[0]+180)/360*W,(90-l[1])/180*H]); });
      [-W,0,W].forEach(function(o){ pts.forEach(function(p,i){ if(i) x.lineTo(p[0]+o,p[1]); else x.moveTo(p[0]+o,p[1]); }); x.closePath(); }); });
    x.fill('evenodd'); x.stroke(); }); }
// ── zoomed-in detail: a continent at 1:50m, a country's state lines ──
function fetchJSON(url){ return fetch(url,{credentials:'same-origin'}).then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); }); }
function visBox(){ var a=wld(0,0), b=wld(S.vw,S.vh); return [a[0],a[1],b[0],b[1]]; }
function meets(a,b){ return a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1]; }
// (the globe asks for the same tiers once its sharp land is drawn, F2: what is on the screen, as the world boxes of a grid of its points)
function wantD(){ return S.globe?gOn():S.k>=S.kW*2.4; }
function gVis(){ var R=S.k*GR, b=[1e9,1e9,-1e9,-1e9], N=6;
  for(var i=0;i<=N;i++) for(var j=0;j<=N;j++){ var dx=(i/N-.5)*S.vw/R, dy=(j/N-.5)*S.vh/R, r=Math.sqrt(dx*dx+dy*dy), f=r>.99?.99/r:1, w=gWld(S.vw/2+dx*f*R,S.vh/2+dy*f*R);
    if(w){ b[0]=Math.min(b[0],w[0]); b[1]=Math.min(b[1],w[1]); b[2]=Math.max(b[2],w[0]); b[3]=Math.max(b[3],w[1]); } }
  return [b,[b[0]-2000,b[1],b[2]-2000,b[3]],[b[0]+2000,b[1],b[2]+2000,b[3]]]; }
function seen(a,V){ return V.some(function(v){ return meets(a,v); }); }
function detail(){ var want=wantD(), vb=S.globe?gVis():[visBox()];
  Object.keys(GEO.cont).forEach(function(cs){
    if(want&&seen(CBOX[cs]||[-1e9,-1e9,1e9,1e9],vb)){
      if(!S.cont[cs]){ S.cont[cs]='loading'; fetchJSON(GEO.cont[cs]).then(function(G){ S.cont[cs]=G; if(wantD()) swapIn(cs); }).catch(function(){ S.cont[cs]=null; }); }
      else if(S.cont[cs]!=='loading') swapIn(cs);
    } else if(S.detOn[cs]) swapOut(cs);
  });
  if(want) (D().multi||[]).forEach(function(cid){ if(S.a1[cid]||!GEO.a1[cid]||!S.bb[cid]||!seen(S.bb[cid],vb)) return; S.a1[cid]='loading';
    fetchJSON(GEO.a1[cid]).then(function(G){ S.a1[cid]=G; var g=el('g',{'data-c':cid},S.gA1); PJC=cid; if(!PJ||!(GEO.s&&GEO.s[cid])) G.l.forEach(function(fl){ el('path',{d:line2d(fl,G.q),'class':'wp-a1'},g); }); /* (the states as shapes replace the dashed lines where that tier exists) */ gAgain(); }).catch(function(){ S.a1[cid]=null; }); });
  S.gA1.style.display=want?'':'none';
}
// ── the Tour's flag fill (CSS: .wp-ff) ──
// Wanted only while the Tour is on and stands in a country with a flag and a unit colour; the camera must be at rest ~160 ms (plain while flying), a hop
// inside the same country keeps it, a hop out fades it, a manual zoom out ends it. Flat map: an SVG group over the country's land (under the state lines
// and routes), the country's own path as the clip, the flag as an <image> sized to its main landmass; Holographic adds a magenta ghost (an SVG filter) and a
// scan rect. The globe: S.gf, a canvas over the sharp land, the same flag clipped to the country's rings (gFlag).
function ffInit(){ if(S.ffG) return; var d=el('defs',null,S.svg);
  S.ffPath=el('path',{'clip-rule':'evenodd'},el('clipPath',{id:'wpff-c'},d));
  el('feColorMatrix',{type:'matrix',values:'.3 .59 .11 0 0 .11 .22 .04 0 0 .25 .48 .09 0 0 0 0 0 1 0'},el('filter',{id:'wpff-m',x:0,y:0,width:1,height:1,'color-interpolation-filters':'sRGB'},d));
  var gr=el('linearGradient',{id:'wpff-s',x1:0,y1:0,x2:0,y2:1},d);
  S.ffStops=[0,0,.6,.1].map(function(o){ return el('stop',{offset:0,'stop-opacity':o},gr); });
  S.ffG=el('g',{'class':'wp-ff','clip-path':'url(#wpff-c)'}); S.g.insertBefore(S.ffG,S.gA1);
  var im=function(c,f,p){ return el('image',{'class':c,preserveAspectRatio:'xMidYMid meet',filter:f||'none'},p||S.ffG); };
  im('ff-g','url(#wpff-m)'); S.ffM=el('g',{'class':'ff-m'},S.ffG); im('ff-a',null,S.ffM); el('rect',{'class':'ff-s',fill:'url(#wpff-s)'},S.ffG); }
// Luke 2026-11-05/06: "when the country is taller than the flag, just extend the top/bottom colors to fill in the whole country; vice versa if too wide": the flag is
// drawn whole, unstretched, centred on the main landmass (meet), and each of its four edges runs out, per pixel, over everything round it (the clip trims it to the country);
// an emblem is never stretched. The edge strips are one pixel of the flag's own file (a canvas, same origin), kept per file; the whole is one group, tinted once, so no seam.
function ffEdge(url,cb){ var E=S.ffE||(S.ffE={}), e=E[url]; if(e){ if(e.r!==undefined) cb(e.r); else e.q.push(cb); return; }
  e=E[url]={q:[cb]}; var i=new Image(), done=function(r){ e.r=r; e.q.forEach(function(f){ f(r); }); e.q=[]; };
  i.onload=function(){ try{ var W=1280,H=960,c=document.createElement('canvas'), q; c.width=W; c.height=H; var x=c.getContext('2d',{willReadFrequently:true}); x.drawImage(i,-2,-2,W+4,H+4);
      var st=function(sx,sy,w,h){ var d=document.createElement('canvas'); d.width=w; d.height=h; d.getContext('2d').drawImage(c,sx,sy,w,h,0,0,w,h); return d; },
        px=function(a,b){ var p=x.getImageData(a,b,1,1).data; return 'rgba('+p[0]+','+p[1]+','+p[2]+','+(p[3]/255)+')'; };
      var r={cv:[st(0,0,W,1),st(0,H-1,W,1),st(0,0,1,H),st(W-1,0,1,H)],cn:[px(0,0),px(W-1,0),px(0,H-1),px(W-1,H-1)]}; r.u=r.cv.map(function(d){ return d.toDataURL(); }); done(r); }catch(x){ done(null); } };
  i.onerror=function(){ done(null); }; i.src=url; }
function ffFit(cid){ var bb=S.bb[cid], cx=(bb[0]+bb[2])/2, cy=(bb[1]+bb[3])/2, s=Math.min((bb[2]-bb[0])/640,(bb[3]-bb[1])/480); return {x:cx-320*s,y:cy-240*s,w:640*s,h:480*s}; }
function ffLay(cid,r){ if(S.ffC!==cid||!S.ffM) return; var f=ffFit(cid), B=3000, u=1.5, M=S.ffM, a=M.querySelector('.ff-a'); [].slice.call(M.children).forEach(function(c){ if(c!==a) c.remove(); });
  var im=function(h,x,y,w,hh){ el('image',{href:h,x:x,y:y,width:w,height:hh,preserveAspectRatio:'none'},M); M.insertBefore(M.lastChild,a); },
      rc=function(c,x,y,w,hh){ el('rect',{x:x,y:y,width:w,height:hh,fill:c},M); M.insertBefore(M.lastChild,a); };
  a.setAttribute('x',f.x.toFixed(2)); a.setAttribute('y',f.y.toFixed(2)); a.setAttribute('width',f.w.toFixed(2)); a.setAttribute('height',f.h.toFixed(2)); if(!r) return;
  var x0=f.x, y0=f.y, x1=f.x+f.w, y1=f.y+f.h;                                                           // (the strips tuck 1.5 units under the flag: one group, no hairline)
  im(r.u[0],x0,y0-B,f.w,B+u); im(r.u[1],x0,y1-u,f.w,B+u); im(r.u[2],x0-B,y0,B+u,f.h); im(r.u[3],x1-u,y0,B+u,f.h);
  rc(r.cn[0],x0-B,y0-B,B+u,B+u); rc(r.cn[1],x1-u,y0-B,B+u,B+u); rc(r.cn[2],x0-B,y1-u,B+u,B+u); rc(r.cn[3],x1-u,y1-u,B+u,B+u); }
function ffWant(){ if(D().scope||!S.tour||!S.sel||!S.cur||S.ua!=null||!S.ready) return null; var n=N(S.sel), cid=n&&n.c;
  if(!cid||!(GEO.flag||{})[cid]||!S.paths[cid]||!S.bb[cid]||!S.paths[cid].classList.contains('wp-u')||(S.ffTk!=null?S.ffTk:S.k)<S.kW*1.6) return null; return cid; }
// the scan line is ~14 px of screen at any zoom (Art 2026-11-05: a fixed share of the box was a 45 px slab on France), refitted when the camera settles
function ffBand(){ if(!S.ffC||!S.ffStops) return; var bb=S.bb[S.ffC], f=Math.min(.25,14/Math.max((bb[3]-bb[1])*S.k,1)), o=[0,1-f,1-f*.15,1];
  S.ffStops.forEach(function(t,i){ t.setAttribute('offset',o[i].toFixed(4)); }); }
function ffClip(){ if(S.ffC&&S.ffPath) S.ffPath.setAttribute('d',S.paths[S.ffC].getAttribute('d')); }
function ffShow(cid){ var url=GEO.flag[cid], bb=S.bb[cid]; ffInit(); S.ffC=cid; ffClip(); ffBand();
  [].forEach.call(S.ffG.querySelectorAll('.ff-g,.ff-s'),function(c){ c.setAttribute('x',bb[0].toFixed(2)); c.setAttribute('y',bb[1].toFixed(2)); c.setAttribute('width',(bb[2]-bb[0]).toFixed(2)); c.setAttribute('height',(bb[3]-bb[1]).toFixed(2)); });
  S.ffG.querySelector('.ff-g').setAttribute('href',url); S.ffM.querySelector('.ff-a').setAttribute('href',url); ffLay(cid,null); ffEdge(url,function(r){ ffLay(cid,r); });
  void getComputedStyle(S.ffG).opacity; S.ffG.classList.add('on'); requestAnimationFrame(ffPhase);      // (the style is read first: a fill made in this very task would otherwise appear without its fade)
  if(!S.gf.fi||S.gf.fi.getAttribute('data-c')!==cid){ var i=S.gf.fi=new Image(); i.setAttribute('data-c',cid); i.onload=function(){ if(S.gf.fi===i) gAgain(); }; i.src=url; }
  clearTimeout(S.gfT); S.gf.classList.add('on'); gAgain(); }
function ffHide(){ if(!S.ffC) return; S.ffC=null; if(S.ffG) S.ffG.classList.remove('on'); S.gf.classList.remove('on');
  clearTimeout(S.gfT); S.gfT=setTimeout(function(){ if(!S.ffC){ var x=S.gf.getContext('2d'); x.setTransform(1,0,0,1,0,0); x.clearRect(0,0,S.gf.width,S.gf.height); } },400); }
function ffSync(){ if(!S.root||!S.gf) return; ffBand(); var want=ffWant();
  if(S.ffC&&S.ffC!==want) ffHide();
  if(!want||S.ffC===want||(S.globe&&(S.anim||S.plane))) return; ffShow(want); }
// Luke 2026-11-30 ("The map fill"): it no longer waits for the camera to rest. The country's fill is laid in the moment a card of it is chosen, on a flight too, faded in over
// ~180 ms from the flight's start as the country comes into view (S.ffTk = the flight's destination zoom); it rides the map's own transform, so nothing is repainted while
// the camera moves. The globe, which redraws the decal every frame, still waits for the camera to land.
// a flag is fetched and its edge strips read as soon as a card of its country is chosen, and for the next Tour stops: the fill never waits on the network
// (a first visit, a cleared cache), and the banner's flag is the same file
// Luke 2026-11-30 "flags in memory atlas are still too slow to load": the flag of the card just chosen is fetched alone and first (it used to share the line with the next
// three, and a heavy neighbour such as Serbia's 180 KB slowed the one on screen); then the next three stops, then the rest of the route, two at a time at low priority, each
// decoded as it lands, so by the time the Tour steps there the flag is already in the cache. S.fh = chosen flags in flight, S.fn = background ones, S.fq = the queue
function flagGo(it){ var u=it.u, P=S.fpre||(S.fpre={}); if(P[u]) return; var i=P[u]=new Image(), hot=it.h, fin=function(){ if(i.d) return; i.d=1; if(hot) S.fh=Math.max(0,(S.fh||0)-1); else S.fn=Math.max(0,(S.fn||0)-1);
    if(it.e) ffEdge(u,function(){}); flagPump(); };
  if(hot) S.fh=(S.fh||0)+1; else S.fn=(S.fn||0)+1; i.onload=function(){ if(i.decode){ i.decode().then(fin,fin); } else fin(); }; i.onerror=fin;
  try{ if(!hot) i.fetchPriority='low'; }catch(x){} i.src=u; if(hot) ffEdge(u,function(){}); }
function flagPump(){ var q=S.fq||[]; while(!S.fh&&(S.fn||0)<2&&q.length) flagGo(q.shift()); }
function flagPre(cid,kind){ var u=cid&&(GEO.flag||{})[cid]; if(!u) return; var P=S.fpre||(S.fpre={}), q=S.fq||(S.fq=[]), k=-1, j; if(P[u]) return;
  for(j=0;j<q.length;j++) if(q[j].u===u){ k=j; break; }
  if(kind==='hot'){ if(k>=0) q.splice(k,1); flagGo({u:u,h:1,e:1}); return; }
  if(k>=0){ if(kind==='next'&&k>0){ var it=q.splice(k,1)[0]; it.e=1; q.unshift(it); } return; }
  var n={u:u,e:kind==='next'}; if(kind==='next') q.unshift(n); else q.push(n); flagPump(); }
function flagPreFor(id,kind){ try{ var p=placeOf(id), n=p&&N(p); flagPre(n&&n.c,kind||'hot'); }catch(x){} }
function flagPreNext(){ try{ var q=seq(), i=q.indexOf(S.sel); if(i<0) return; for(var j=3;j>=1;j--) flagPreFor(q[(i+j)%q.length],'next'); flagAll(i); }catch(x){} }
function flagAll(i){ try{ var q=seq(), n=q.length, j; for(j=4;j<n;j++) flagPreFor(q[(i+j)%n],'bg'); }catch(x){} }
// the ghost drifts with the card flag's turn: its animation is given the card flag's own start time (the card's flag is made after the fill may be)
function ffPhase(){ if(!S.ffC||!S.ffG||!S.ffG.getAnimations) return; var sp=S.root.querySelector('.wp-enl .fl-spin'), g=S.ffG.querySelector('.ff-g'); if(!sp||!g) return;
  var f=function(e,n){ return e.getAnimations().filter(function(a){ return a.animationName===n; })[0]; }, a=f(sp,'wp-flag-spin'), b=f(g,'wp-ff-drift');
  if(a&&b&&a.startTime!=null) b.startTime=a.startTime; }
// the globe: the flag as a flat decal on the screen box of the country's main landmass, clipped to the country's rings as the globe now draws them
function gFlag(todo){ var cv=S.gf, i=cv.fi, t=S.ffC&&todo.filter(function(q){ return q[0]._cid===S.ffC; })[0];
  if(!S.ffC) return; if(cv.width!==S.gl.width||cv.height!==S.gl.height){ cv.width=S.gl.width; cv.height=S.gl.height; }
  var x=cv.getContext('2d'), d=S.G.d||1; x.setTransform(d,0,0,d,0,0); x.clearRect(0,0,S.vw,S.vh); cv.style.display=t&&i&&i.complete?'':'none'; if(!t||!i||!i.complete) return;
  var b=t[4]; if(!b){ cv.style.display='none'; return; } var x0=b.b[0], y0=b.b[1], x1=b.b[2], y1=b.b[3];                  // (the screen box of the country's main landmass: its largest ring, as the globe draws it)
  var w=x1-x0, hh=y1-y0, s=Math.min(w/640,hh/480), dw=640*s, dh=480*s, fx=(x0+x1)/2-dw/2, fy=(y0+y1)/2-dh/2, R=cv.fe, B=Math.max(S.vw,S.vh)*3, u=1;       // (meet: the whole flag, unstretched; its edges run out over the rest)
  if(R===undefined){ R=cv.fe=null; ffEdge(cv.fi.src,function(r){ cv.fe=r; if(S.ffC) gAgain(); }); }
  var al=document.documentElement.classList.contains('alto-holo')?.3:.34, tmp=cv.tmp||(cv.tmp=document.createElement('canvas'));      // (drawn whole at full strength on a scratch canvas, then tinted once: no seam)
  if(tmp.width!==cv.width||tmp.height!==cv.height){ tmp.width=cv.width; tmp.height=cv.height; }
  var y=tmp.getContext('2d'); y.setTransform(d,0,0,d,0,0); y.clearRect(0,0,S.vw,S.vh);
  [t[1],t[2]].forEach(function(P){ y.save(); y.clip(P,'evenodd');
    if(R){ y.drawImage(R.cv[0],fx,fy-B,dw,B+u); y.drawImage(R.cv[1],fx,fy+dh-u,dw,B+u); y.drawImage(R.cv[2],fx-B,fy,B+u,dh); y.drawImage(R.cv[3],fx+dw-u,fy,B+u,dh);
      [[fx-B,fy-B],[fx+dw-u,fy-B],[fx-B,fy+dh-u],[fx+dw-u,fy+dh-u]].forEach(function(q,k){ y.fillStyle=R.cn[k]; y.fillRect(q[0],q[1],B+u,B+u); }); }
    y.drawImage(i,fx,fy,dw,dh); y.restore(); });
  x.globalAlpha=al; x.setTransform(1,0,0,1,0,0); x.drawImage(tmp,0,0); x.setTransform(d,0,0,d,0,0); x.globalAlpha=1; }
function swapIn(cs){ if(S.detOn[cs]) return; var G=S.cont[cs]; if(!G||!G.c) return; S.detOn[cs]=1; var used=D().used||{};
  Object.keys(G.c).forEach(function(cid){ var p=S.paths[cid];
    if(!p){ p=el('path',{'class':'wp-c'+(used[cid]!=null?' wp-u '+ucls(used[cid]):'')},S.gLand); p._cid=cid; p._extra=1; S.paths[cid]=p; }
    if(!p._det){ PJC=cid; var bb=[1e9,1e9,-1e9,-1e9]; p._det=rings2d(G.c[cid],G.q,2,bb); if(!S.bb[cid]) S.bb[cid]=bb; }
    p.setAttribute('d',p._det); p.style.display=''; }); gAgain(); }
function swapOut(cs){ var G=S.cont[cs]; S.detOn[cs]=0; if(!G||!G.c) return; Object.keys(G.c).forEach(function(cid){ var p=S.paths[cid]; if(!p) return; if(p._extra) p.style.display='none'; else p.setAttribute('d',p._base); }); gAgain(); }
function gAgain(){ ffClip(); if(S.globe&&S.G&&S.gM) gVector(S.k*GR); }

// ── a place and its cluster ──
function placeView(id){
  var n=N(id), bb=S.bb[n.c], I=inset(), room=Math.min(S.vw-I.l-I.r,S.vh-I.t-I.b);
  var span=bb?Math.max(bb[2]-bb[0],bb[3]-bb[1]):8; if(n.k==='sub') span=Math.min(span,110); else if(n.k==='city') span=Math.min(span,60);
  var cities=n.k==='country'&&Object.keys(D().nodes||{}).some(function(c){ var m=N(c); return m.par===id&&m.k==='city'; });
  var k=clamp(room*(phone()?.62:cities?.72:.42)/Math.max(span,4),S.kW*2.2,S.kW*30);          // (a country with cards on its cities: close enough to tell them apart)
  if(shortC()) return {cx:n.x-((I.l-I.r)/2)/k,cy:n.y-((I.t-I.b)/2)/k,k:k};      // (a phone on its side: the pin in the middle of the free box, its card beside it, e4)
  return {cx:n.x,cy:n.y-(phone()?40:30)/k,k:k};
}
// A card is enlarged where it stands (Luke, 2026-10-23: "it should still have the ability to enlarge nodes"): a pin, a cluster card, a
// Tour stop or an arrow key enlarges that card; a click on the enlarged card opens its page, a click away or Esc shrinks it.
A.select=function(id,opts){
  if(hubUnit(id)>=0) return A.unit(hubUnit(id),opts);
  var pl=placed(id)?id:placeOf(id); if(!pl) return; opts=opts||{};
  S.cur=id; S.ua=null; rels(id); flagPreFor(pl);
  if(S.cl&&S.cl.id===pl&&!S.anim){ swapEnl(id); tourBar(); place(); emit('select',id); return; }      // a card of the cluster that is open
  var from=S.sel&&placed(S.sel)?S.sel:null; planeStop();
  S.sel=pl; var n=N(pl); closeCluster(true);
  var v=placeView(pl); S.ffTk=v.k;
  focus(n.a,n.c,pl); tourBar();
  setTimeout(flagPreNext,0);
  var land=function(){ if(S.sel===pl&&S.cur===id&&!(S.cl&&S.cl.id===pl)) openCluster(pl,null,id); };
  if(opts.leg&&S.tour&&from&&from!==pl&&!opts.instant&&!reduced()&&planeHop(from,pl,v,land)){ emit('select',id); return; }
  if(opts.instant){ S.cx=v.cx; S.cy=v.cy; S.k=v.k; apply(); settle(); land(); } else fly(v.cx,v.cy,v.k,land,land);
  emit('select',id);
};
// ── the paper plane (a Tour leg; Art's sheet, notes atlas-build (b)) ──
// 0-0.3 s the card it leaves folds into its pin and the plane winds up there; then it flies the route's arc (nose on the arc's screen
// tangent, a little lift mid-route, a dotted contrail) while the camera holds origin and destination together; a landing pulse, then the
// camera settles on the place and the card grows out of its marker. A hop under ~120 px keeps the plain hand-off; a click, Esc, Enter or
// the next hop goes straight to the landing.
function planeHop(from,to,v,land){
  var a=N(from), b=N(to), sa=scr(a.x,a.y), sb=scr(b.x,b.y);
  if(D().scope){                                                               // (a country: every leg rides, however short; the plane's 120 px floor left neighbouring states with no train)
    if(PJ&&[a,b].some(function(n){ for(var k in PJ.box){ var X=PJ.box[k], u=n.x/ESC, w=n.y/ESC; if(u>=X[0]&&u<=X[2]&&w>=X[1]&&w<=X[3]) return true; } return false; })) return false;   // no rail runs into an inset (Alaska, Hawaii): hand-off only
    return trainHop(from,to,v,land,a,b,sa,sb); }                  // a country: a train on a rail, not the plane
  if(Math.hypot(sb[0]-sa[0],sb[1]-sa[1])<120) return false;
  var sq=seq(), back=sq.indexOf(to)<sq.indexOf(from), Q=quad([a.x,a.y],[b.x,b.y],back?-.22:.22), bb=[Math.min(a.x,b.x,Q.c[0]),Math.min(a.y,b.y,Q.c[1]),Math.max(a.x,b.x,Q.c[0]),Math.max(a.y,b.y,Q.c[1])];
  var f=fitBox(bb,phone()?36:110), kf=Math.min(f.k,v.k), I=inset();
  var fits=[sa,sb].every(function(q){ return q[0]>I.l+30&&q[0]<S.vw-I.r-30&&q[1]>I.t+30&&q[1]<S.vh-I.b-30; });
  if(!fits) fly(f.cx,f.cy,kf);                                                 // the frame: both ends in view (the camera does not follow)
  var g=el('g',{'class':'wp-plane'},S.ovPlane), tr=el('path',{'class':'wp-trail'},S.ovPlane);
  el('path',{d:'M18 0 L-14 -13 L-6 0 L-14 13 Z'},g); el('path',{'class':'f',d:'M-6 0 L18 0'},g);      // (32 x 26 px: Art, never under 24)
  var L=Math.hypot(sb[0]-sa[0],sb[1]-sa[1]), dur=clamp(900+420*Math.log2(1+L/300),1000,1800), W=300;
  var P=S.plane={g:g,tr:tr,a:[a.x,a.y],c:Q.c,b:[b.x,b.y],t0:performance.now(),dur:dur,W:W,to:to,v:v,land:land,raf:0};
  var at=function(t){ var u=1-t; return [u*u*P.a[0]+2*u*t*P.c[0]+t*t*P.b[0],u*u*P.a[1]+2*u*t*P.c[1]+t*t*P.b[1]]; };
  var pt=function(t){ return scr.apply(null,at(t)); };                       // (on the globe: a great circle, lifting ~12% of the radius mid-route)
  if(S.globe){ var ga=gVec(a.x,a.y), gb=gVec(b.x,b.y); pt=function(t){ return gProj(gSlerp(ga,gb,t),1+.12*Math.sin(Math.PI*t)); }; }
  (function step(now){ if(S.plane!==P) return; var e=now-P.t0-W, t=clamp(e/dur,0,1), m=e<0?0:mj(t);
    var p=pt(m), q=pt(Math.min(1,m+.01)), r=e<0?0:Math.atan2(q[1]-p[1],q[0]-p[0]);
    if(e<0){ var p1=pt(.02); r=Math.atan2(p1[1]-p[1],p1[0]-p[0]); }
    var sc=(e<0?.6+.4*mj(clamp((now-P.t0)/W,0,1)):1)*(1+.15*Math.sin(Math.PI*t));                 // (wind-up at the pin; lift mid-route)
    g.setAttribute('transform','translate('+p[0].toFixed(1)+' '+p[1].toFixed(1)+') rotate('+(r*180/Math.PI).toFixed(1)+') scale('+sc.toFixed(3)+')');
    var d=''; for(var i=0;i<=24;i++){ var w=pt(m*i/24); d+=(i?'L':'M')+w[0].toFixed(1)+' '+w[1].toFixed(1); } tr.setAttribute('d',d);
    if(t<1) P.raf=requestAnimationFrame(step); else planeLand(P); })(P.t0);
  return true; }
// ── the toy train (Tour legs on a map of one country; Luke 2026-11-06: "For single country, make it travel by train instead of plane"; Art: notes-art/atlas-country-look.md) ──
// An octilinear rail (a 45-degree run from the stop, then straight in, corners rounded) in map units; each frame it is projected, a halo + core
// + sleepers drawn, and three units (engine, two cars) placed at arc-length offsets so the train bends round a corner. The camera frames both ends as for the plane.
function railPts(a,b){ var dx=b.x-a.x, dy=b.y-a.y, d=Math.min(Math.abs(dx),Math.abs(dy));
  return d<1e-6||Math.abs(Math.abs(dx)-Math.abs(dy))<1e-6?[[a.x,a.y],[b.x,b.y]]:[[a.x,a.y],[a.x+(dx<0?-d:d),a.y+(dy<0?-d:d)],[b.x,b.y]]; }
function railScr(W){ var out=[],i,j,r;
  if(S.globe){ for(i=0;i<W.length-1;i++){ var ga=gVec(W[i][0],W[i][1]), gb=gVec(W[i+1][0],W[i+1][1]); for(j=i?1:0;j<=12;j++) out.push(gProj(gSlerp(ga,gb,j/12),1.002)); } }
  else{ var Q=W.map(function(w){ return scr(w[0],w[1]); }); out.push(Q[0]);
    if(Q.length===3){ var A=Q[0], B=Q[1], C=Q[2], l1=Math.hypot(B[0]-A[0],B[1]-A[1]), l2=Math.hypot(C[0]-B[0],C[1]-B[1]); r=Math.min(phone()?30:64,l1/2,l2/2);
      var E=[B[0]+(A[0]-B[0])*r/Math.max(l1,1e-6),B[1]+(A[1]-B[1])*r/Math.max(l1,1e-6)], X=[B[0]+(C[0]-B[0])*r/Math.max(l2,1e-6),B[1]+(C[1]-B[1])*r/Math.max(l2,1e-6)];
      for(j=0;j<=8;j++){ var t=j/8, u=1-t; out.push([u*u*E[0]+2*u*t*B[0]+t*t*X[0],u*u*E[1]+2*u*t*B[1]+t*t*X[1]]); } }
    out.push(Q[Q.length-1]); }
  var Ls=[0]; for(i=1;i<out.length;i++) Ls.push(Ls[i-1]+Math.hypot(out[i][0]-out[i-1][0],out[i][1]-out[i-1][1]));
  return {P:out,Ls:Ls,L:Ls[Ls.length-1]}; }
function railAt(R,sd){ var P=R.P, Ls=R.Ls, i=1;
  if(sd<0){ var h=Math.atan2(P[1][1]-P[0][1],P[1][0]-P[0][0]); return [P[0][0]+Math.cos(h)*sd,P[0][1]+Math.sin(h)*sd,h]; }   // behind the first stop: the cars wait on the line's own direction, never piled on the engine
  sd=clamp(sd,0,R.L); while(i<Ls.length-1&&Ls[i]<sd) i++;
  var u=(sd-Ls[i-1])/Math.max(Ls[i]-Ls[i-1],1e-6); return [P[i-1][0]+(P[i][0]-P[i-1][0])*u,P[i-1][1]+(P[i][1]-P[i-1][1])*u,Math.atan2(P[i][1]-P[i-1][1],P[i][0]-P[i-1][0])]; }
// a unit's pose for a heading: heading west mirrors it left-right, and it never tilts past 45 degrees, so its chimney always points screen-up (Luke: "don't let the train turn upside down")
function orient(th){ var fx=Math.cos(th)<0?-1:1, ro=fx<0?th+(th>0?-Math.PI:Math.PI):th; return [clamp(ro,-Math.PI/4,Math.PI/4),fx]; }
A.orient=orient;
function trainHop(from,to,v,land,a,b,sa,sb){
  var W0=railPts(a,b), bb=[1e9,1e9,-1e9,-1e9]; W0.forEach(function(w){ bb=[Math.min(bb[0],w[0]),Math.min(bb[1],w[1]),Math.max(bb[2],w[0]),Math.max(bb[3],w[1])]; });
  var f=fitBox(bb,shortC()?26:phone()?36:110), kf=Math.min(f.k,v.k), I=inset();
  var fits=[sa,sb].every(function(q){ return q[0]>I.l+30&&q[0]<S.vw-I.r-30&&q[1]>I.t+30&&q[1]<S.vh-I.b-30; });
  var Lm=phone()?150:240, L0=Math.hypot(sb[0]-sa[0],sb[1]-sa[1]);          // a short hop: the camera closes in until the rail is long enough to ride
  if(!S.globe&&L0<Lm){ var kz=Math.min(S.k*Lm/Math.max(L0,1),f.k,S.kW*40), sc=shortC(); fly((bb[0]+bb[2])/2-(sc?(I.l-I.r)/2/kz:0),(bb[1]+bb[3])/2-(sc?(I.t-I.b)/2/kz:0),kz); } else if(!fits) fly(f.cx,f.cy,kf);      // (a phone on its side: the rail in the middle of the free box, not under the title bar)
  var us=phone()?.75:1, tr=el('g',{'class':'wp-rail '+ucls(N(to).a)},S.ovPlane), hp=el('path',{'class':'h'},tr), cp=el('path',{'class':'c'},tr), sp=el('path',{'class':'s'},tr);
  // Luke 2026-11-06 (L-1106-100308): "i like the folded steam engine, but i like the steam of the second one": the sheet's C1 folded locomotive (gL1) leading two folded cars (gK)
  // with the C2 soft-cloud puffs (gS2) drifting and fading behind. 83 px locomotive / 36 px cars on desktop, 44 / 19 on phone (scale 1.8 / .95 of the 46 / 20 px glyphs).
  var ts=phone()?.95:1.8, g=el('g',{'class':'wp-plane wp-train'},S.ovPlane), pf=el('g',null,g), puffs=[], lastP=0, CH=null, FUN=[9,-15],
    LOCO=[['M-23 -10L-15 -15L-7 -10L-7 7L-23 7Z'],['M-7 -5L12 -5L23 2L23 7L-7 7Z'],['M7 -5L4 -15L14 -15L11 -5Z'],['M-7 1L19 1',1],['M-15 -15L-15 7',1],['M-3 -5L0 -9L3 -5',1],
      ['M-12.4 8.2L-14.2 11.3L-17.8 11.3L-19.6 8.2L-17.8 5.1L-14.2 5.1Z'],['M0.6 8.2L-1.2 11.3L-4.8 11.3L-6.6 8.2L-4.8 5.1L-1.2 5.1Z'],['M13.6 8.2L11.8 11.3L8.2 11.3L6.4 8.2L8.2 5.1L11.8 5.1Z'],['M21.6 8.6L20.3 10.9L17.7 10.9L16.4 8.6L17.7 6.3L20.3 6.3Z']],
    CAR=[['M-10 -4L-6 -8L6 -8L10 -4L10 7L-10 7Z'],['M-4 -1h.1M3 -1h.1',2],['M-10 -4L10 -4',1],['M0 -4L0 7',1],['M10 2L15 0L19 2',1],['M-2.4 7.6L-3.7 9.9L-6.3 9.9L-7.6 7.6L-6.3 5.3L-3.7 5.3Z'],['M7.6 7.6L6.3 9.9L3.7 9.9L2.4 7.6L3.7 5.3L6.3 5.3Z']],
    U=[[0,LOCO],[36,CAR],[59,CAR]].map(function(d){ var u=el('g',null,g); d[1].forEach(function(a){ el('path',a[1]?{d:a[0],'class':a[1]>1?'bd':'f'}:{d:a[0]},u); }); return {g:u,off:d[0]}; });
  var R0=railScr(W0), spd=phone()?360:420, dur=clamp(900+1000*R0.L/spd,1000,phone()?2000:2400), Wd=300;
  var P=S.plane={g:g,tr:tr,t0:performance.now(),dur:dur,W:Wd,to:to,v:v,land:land,raf:0};
  (function step(now){ if(S.plane!==P) return; var e=now-P.t0-Wd, t=clamp(e/dur,0,1), m=e<0?0:mj(t), R=railScr(W0), d='', k;
    d=R.P.map(function(q,i){ return (i?'L':'M')+q[0].toFixed(1)+' '+q[1].toFixed(1); }).join(''); hp.setAttribute('d',d); cp.setAttribute('d',d);
    var sl=''; if(!S.globe){ var gap=phone()?8:7; for(k=gap;k<R.L;k+=gap){ var q=railAt(R,k), nx=-Math.sin(q[2])*3*us, ny=Math.cos(q[2])*3*us; sl+='M'+(q[0]-nx).toFixed(1)+' '+(q[1]-ny).toFixed(1)+'L'+(q[0]+nx).toFixed(1)+' '+(q[1]+ny).toFixed(1); } }
    sp.setAttribute('d',sl);
    var sd=m*Math.max(R.L-(23*ts+10),0), sc=ts*(e<0?.3+.7*mj(clamp((now-P.t0)/Wd,0,1)):1);
    U.forEach(function(u,ui){ var q=railAt(R,sd-u.off*ts), oo=orient(q[2]), ro=oo[0], fx=oo[1];
      u.g.setAttribute('transform','translate('+q[0].toFixed(1)+' '+q[1].toFixed(1)+') rotate('+(ro*180/Math.PI).toFixed(1)+') scale('+(fx*sc).toFixed(3)+' '+sc.toFixed(3)+')');
      if(!ui){ var cs=Math.cos(ro), sn=Math.sin(ro), fl=FUN[0]*fx; CH=[q[0]+(cs*fl-sn*FUN[1])*ts,q[1]+(sn*fl+cs*FUN[1])*ts,fx];
        if(e>0&&now-lastP>90&&puffs.length<5){ lastP=now; puffs.push({x:CH[0],y:CH[1],t:now,e:el('path',{d:'M-5 2Q-7 -2 -3 -3Q-2 -7 2 -5Q6 -5 5 -1Q7 2 3 2Z'},pf)}); } } });
    puffs=puffs.filter(function(f){ var a=(now-f.t)/700; if(a>=1||!CH){ f.e.remove(); return false; }       // a plume on the chimney: each puff rides with it (15% left behind), rises and drifts back 24 px, grows to 2.5x, fades in .7 s
      f.e.setAttribute('transform','translate('+(CH[0]+(f.x-CH[0])*.15-CH[2]*24*a*ts).toFixed(1)+' '+(CH[1]+(f.y-CH[1])*.15-24*a*ts).toFixed(1)+') scale('+((.5+.75*a)*ts*1.3).toFixed(2)+')'); f.e.setAttribute('opacity',(.9*(1-a)).toFixed(2)); return true; });
    if(t<1) P.raf=requestAnimationFrame(step); else planeLand(P); })(P.t0);
  return true; }
function planeLand(P){ if(S.plane!==P) return; S.plane=null; P.g.remove(); var tr=P.tr; tr.classList.add('wp-gone'); setTimeout(function(){ tr.remove(); },450);
  var pin=S.pins[P.to]; if(pin){ var c=el('circle',{'class':'wp-pulse '+ucls(N(P.to).a),cx:pin.x.toFixed(1),cy:pin.y.toFixed(1),r:6},S.ovPlane); setTimeout(function(){ c.remove(); },500); }
  fly(P.v.cx,P.v.cy,P.v.k,P.land,P.land); }
function planeSkip(){ var P=S.plane; if(!P) return; planeStop(); stop(); S.cx=P.v.cx; S.cy=P.v.cy; S.k=P.v.k; apply(); settleSoon(); P.land(); emit('land',S.sel); }
function planeStop(){ var P=S.plane; if(!P) return; S.plane=null; cancelAnimationFrame(P.raf); P.g.remove(); P.tr.remove(); }
A.plane=function(){ return !!S.plane; };
A.ata=function(raw){ var q=S.base.q, L=S.base.c.ATA||[]; return (raw?L:gFls('ATA',L,q)).map(function(f){ return decode(f,q).map(function(w){ return eeI(w[0],w[1]); }); }); };         // (Antarctica's rings as lon,lat, drawn on the globe or as the map has them: a test hook)
A.rings=function(){ var o={}; (S.gRings||[]).forEach(function(r){ o[r.c]=1; }); return Object.keys(o); };            // (which countries the globe draws: a test hook)
function rels(id){ S.rel=[]; if(typeof CONNECTIONS==='undefined') return; var seen={}, n=N(id);
  try{ CONNECTIONS.forEach(function(c){ var o=c[0]===id?c[1]:c[1]===id?c[0]:null, m=o&&N(o); if(!m||n.par===o||m.par===id) return;
    var p=placeOf(o); if(p&&!seen[p]){ seen[p]=1; S.rel.push(p); } }); }catch(x){} }
function focus(a,cid,id){
  S.root.classList.toggle('wp-focus',a!=null);
  Object.keys(S.paths).forEach(function(c){ S.paths[c].classList.toggle('wp-on',c===cid); });
  [].forEach.call(S.gArcs.children,function(g){ g.classList.toggle('wp-on',+g.getAttribute('data-u')===a); });
  for(var k in S.pins){ S.pins[k].el.classList.toggle('wp-in',N(k).a===a); S.pins[k].el.classList.toggle('wp-on',k===id); }
  ffSync();
}
function unfocus(){ closeCluster(true); S.sel=null; S.cur=null; S.ua=null; S.rel=[]; focus(null,null,null); tourBar(); place(); }
// the timeline's own card, borrowed from the board while it is enlarged and given back after (the board keeps its order)
function giveBack(){ var B=S.bor; if(!B) return; S.bor=null; var n=B.el; n.classList.remove('wp-bnode'); if(B.un){ B.un.classList.remove('in-card'); n.insertBefore(B.un,n.firstChild); }
  if(B.par&&B.par.isConnected&&document.getElementById(n.id)===n) B.par.insertBefore(n,B.nxt&&B.nxt.parentNode===B.par?B.nxt:null); else n.remove(); }
function enlarge(id,kid){
  var n=N(id), node=document.getElementById('node-'+id); if(!node||node.closest('#wpal-root')) return card(id,!kid);
  giveBack(); var w=h('div',{'class':'wp-enl '+ucls(n.a)+(kid?' kid':'')+' wp-grow','data-id':id},S.lCards);
  S.bor={el:node,par:node.parentNode,nxt:node.nextSibling}; node.classList.add('wp-bnode'); w.appendChild(node); flagIn(id,whereLine(id,'wp-where',w),w);
  // the phone's unit label ("ERIE", blocks.UNIT_GLUE) hangs above a card, where the flag banner is here (sim1111d F4): it goes inside the card's top, as the glue's own in-card fallback, and back after
  var un=node.querySelector(':scope > .node-unit'), cd=node.querySelector('.node-card'); if(un&&cd){ S.bor.un=un; un.classList.add('in-card'); cd.insertBefore(un,cd.firstChild); }
  return w;
}
// the flag of the country a card sits in, first in its place line: a hosted SVG fetched now, only this one (GEO.flag, world_flags.py); Holographic turns
// it (CSS), a country without a flag, or a file the site lacks, gets the neutral pennant
function pennant(w){ while(w.firstChild) w.removeChild(w.firstChild); w.classList.add('none'); w.setAttribute('aria-label','No flag shown'); w.title='No flag shown';
  var s=el('svg',{viewBox:'0 0 24 18','aria-hidden':'true'},w); el('path',{d:'M5 2.5v14M5 3.5h14l-3.5 4.5 3.5 4.5H5'},s); }
function flagIn(id,line,enl){ var p=placeOf(id), n=p&&N(p), cid=n&&n.c, url=cid&&(GEO.flag||{})[cid], nm=cid?dec((D().names||{})[cid]||''):'';
  if(!cid) return null;
  var pen=function(){ if(!line||line.querySelector('.wp-flag')) return; var w=h('span',{'class':'wp-flag',role:'img','aria-label':nm?'Flag of '+nm:'Flag','data-c':cid}); line.insertBefore(w,line.firstChild); pennant(w); };
  if(!url||!enl){ pen(); return null; }
  var b=h('div',{'class':'wp-ban',role:'img','aria-label':nm?'Flag of '+nm:'Flag','data-c':cid}), cv=h('canvas',{'aria-hidden':'true'},b), im=new Image(), ok=0;
  enl.insertBefore(b,enl.firstChild); if(nm) h('span',{'class':'ban-n'},b,nm);
  var t=el('svg',{'class':'ban-t','aria-hidden':'true'},b); ['b1','b2'].forEach(function(k){ el('rect',{'class':k,pathLength:100},t); });
  var draw=function(){ if(ok) banPaint(b,cv,im); };
  im.onload=function(){ ok=1; draw(); if(window.ResizeObserver) new ResizeObserver(draw).observe(b); }; im.onerror=function(){ b.remove(); pen(); };
  im.decoding='async'; im.src=url; return b; }
// the banner: the flag (61 x 46 css px) drawn into the canvas, then every row to its right is that row's own last flag pixel, written as exact bytes (nothing blended, so no
// seam); a transparent edge row (Nepal) stays transparent over the banner's own tint. Sized in device pixels, so 1x and 2x screens both land on whole pixels.
function banEdge(im){ if(im._e) return im._e; var c=document.createElement('canvas'), x; c.width=640; c.height=480; x=c.getContext('2d',{willReadFrequently:true}); x.drawImage(im,-2,-2,644,484);
  return im._e=x.getImageData(0,0,640,480).data; }          // (the flag at its natural size: its edge colours are read from this, never from the 61 px copy, where an emblem's tip lands in the last column)
function med(a){ a.sort(function(p,q){ return p-q; }); return a[a.length>>1]; }
function banPaint(b,cv,im){ var W=b.clientWidth, H=b.clientHeight; if(!W||!H) return; var d=Math.max(1,window.devicePixelRatio||1), pw=Math.round(W*d), ph=Math.round(H*d), fw=Math.min(pw,Math.round(61*d));
  cv.width=pw; cv.height=ph; var x=cv.getContext('2d',{willReadFrequently:true}); x.clearRect(0,0,pw,ph); x.drawImage(im,0,-1,fw+2,ph+2); x.clearRect(fw,0,pw-fw,ph);     // (drawn 2 device px big and trimmed: no half-covered edge column)
  if(pw>fw){ var n=banEdge(im), tw=pw-fw, o=x.createImageData(tw,ph), q=o.data, r,i,j,k,y,c,v=[[],[],[],[]];
    var ch=(fw+2)*.75, tp=-1+((ph+2)-ch)/2;          // (where the flag really sits in the canvas, so a row reads the file rows it is drawn from)
    for(r=0;r<ph;r++){ var y0=Math.max(0,Math.min(479,Math.floor((r-tp)/ch*480))), y1=Math.max(y0+1,Math.min(480,Math.ceil((r+1-tp)/ch*480))); v[0].length=v[1].length=v[2].length=v[3].length=0;        // (this row's share of the file's rows, median over the band 3..8 px in from its right edge)
      for(y=y0;y<y1&&y<480;y++) for(c=632;c<638;c++) for(k=0;k<4;k++) v[k].push(n[(y*640+c)*4+k]);
      var e0=med(v[0]),e1=med(v[1]),e2=med(v[2]),e3=med(v[3]); for(i=0;i<tw;i++){ j=(r*tw+i)*4; q[j]=e0; q[j+1]=e1; q[j+2]=e2; q[j+3]=e3; } }
    x.putImageData(o,fw,0); }
  [].forEach.call(b.querySelectorAll('.ban-t rect'),function(r){ r.setAttribute('x',.5); r.setAttribute('y',.5); r.setAttribute('width',Math.max(1,W-1)); r.setAttribute('height',Math.max(1,H-1)); }); }// where a card stands: its own place or the place it is clustered round ("Lima, Peru"; "Peru"), a unit's own card its regions
function where(id){ var p=placeOf(id); if(!p){ var a=hubUnit(id); return a>=0?dec((D().u[a].reg||[]).join(', ')):''; }
  var n=N(p), cn=dec((D().names||{})[n.c]||''), pl=dec(n.pl||''); if(n.k==='country'||!pl) return cn||pl; return pl+(cn&&pl!==cn?', '+cn:''); }
function pinIcon(p){ var s=el('svg',{viewBox:'-8 -16 16 17','aria-hidden':'true'},p); el('path',{d:'M0,0 c-5,-7 -8,-11 -8,-15 a8,8 0 1 1 16,0 c0,4 -3,8 -8,15z'},s); return s; }
function whereLine(id,cls,p){ var t=where(id); if(!t) return null; var d=h('div',{'class':cls},p); pinIcon(d); h('span',null,d,t); d.title=t; return d; }
function closeCluster(fold){ if(!S.cl) return; var C=S.cl; if(fold) els(C).forEach(function(e){ ghost(e,C.id,C.at); }); giveBack(); els(C).forEach(function(e){ e.remove(); }); S.list.hidden=true; S.cl=null; S.ovLinks.innerHTML=''; }
// a copy of a card (no ids: the card itself goes back to the board) folding into its pin, riding it while the map moves
function ghost(e,id,at){ if(!e||!e.isConnected||e._x==null) return; var g=e.cloneNode(true); g.removeAttribute('data-id');
  [].forEach.call(g.querySelectorAll('[id]'),function(x){ x.removeAttribute('id'); }); g.removeAttribute('id');
  g.className=e.className.replace(/\bwp-(grow|hint)\b/g,'')+' wp-ghost'; [].forEach.call(g.querySelectorAll('.wp-hk'),function(x){ x.remove(); });
  var P=anchorOf({id:id,at:at}); if(!P) return; var G={el:g,id:id,at:at,dx:e._x-P.x,dy:e._y-P.y}; S.ghosts=(S.ghosts||[]).concat([G]);
  S.lCards.insertBefore(g,S.lCards.firstChild); gpos(G); void g.offsetWidth; g.classList.add('wp-fold');
  setTimeout(function(){ g.remove(); S.ghosts=S.ghosts.filter(function(x){ return x!==G; }); },reduced()?200:280); }
function gpos(G){ var P=anchorOf({id:G.id,at:G.at}); if(!P) return; var x=P.x+G.dx, y=P.y+G.dy;
  G.el.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)'; G.el.style.transformOrigin=P.x.toFixed(1)+'px '+P.y.toFixed(1)+'px'; }
// a card that stands by its pin grows out of it (the next frame, once its place and origin are set)
function grow(list){ var g=list.filter(function(e){ return e&&e.classList.contains('wp-grow'); }); if(!g.length) return; void g[0].offsetWidth;
  requestAnimationFrame(function(){ g.forEach(function(e){ e.classList.remove('wp-grow'); }); }); }
function els(C){ return [C.main].concat(C.cards.map(function(K){ return K.el; })); }
function card(id,main){
  var n=N(id), c=h('div',{'class':'wp-card wp-grow '+ucls(n.a)+(main?' main':'')+(S.out[id]?' wp-dim':''),role:'button',tabindex:'0','data-id':id},S.lCards);
  var ha=hubUnit(id);
  h('div',{'class':'n'},c,ha>=0?'Unit '+_wU(ha+1, 'numbers')+' · '+(D().u[ha].reg||[]).join(', '):dec(n.n||'')+(main&&n.pl?' · '+dec(n.pl):''));
  h('h4',null,c,dec(n.t||''));
  if(main&&n.nm) h('div',{'class':'pl'},c,'Named in your notes: '+dec(n.nm));
  var go=function(e){ if(e) e.stopPropagation(); A.select(id); };
  c.addEventListener('click',go); c.addEventListener('keydown',function(e){ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); go(); } });
  return c;
}
function anchorOf(C){ if(C.at){ var s=scr(C.at[0],C.at[1]); return {x:s[0],y:s[1]}; } return S.pins[C.id]; }
function openCluster(id,at,enl){
  closeCluster(); enl=enl||id; var kids=at?[]:((D().cl||{})[id]||[]), cards=[];
  var main=enl===id?enlarge(id,false):card(id,true);
  var many=kids.length>(phone()?4:10);
  if(many){ S.list.hidden=false; S.list.className='wp-list '+ucls(N(id).a); while(S.list.firstChild) S.list.removeChild(S.list.firstChild);
    kids.forEach(function(c){ var b=h('button',{type:'button'},S.list); h('b',null,b,dec(N(c).n||'')); b.appendChild(document.createTextNode(dec(N(c).t||''))); b.addEventListener('click',function(){ A.select(c); }); });
    if(enl!==id) cards.push({id:enl,el:enlarge(enl,true),extra:1}); }
  else kids.forEach(function(c){ cards.push({id:c,el:c===enl?enlarge(c,true):card(c,false)}); });
  S.cl={id:id,main:main,cards:cards,k:S.k,boxes:[],at:at||null,enl:enl};
  layoutCluster(); place(); labels(); navSync(); if(S.cl) grow(els(S.cl));
}
function swapEnl(id){
  var C=S.cl; if(!C||C.enl===id) return;
  var rec=function(x){ for(var i=0;i<C.cards.length;i++) if(C.cards[i].id===x) return C.cards[i]; return null; };
  var was=C.enl===C.id?C.main:(rec(C.enl)||{}).el; ghost(was,C.id,C.at); giveBack();         // the card it leaves folds into the pin
  var put=function(K,big){ var nid=K?K.id:C.id, e=big?enlarge(nid,!!K):card(nid,!K), old=K?K.el:C.main; old.replaceWith(e); if(K) K.el=e; else C.main=e; };
  if(C.enl===C.id) put(null,false); else { var K0=rec(C.enl); if(K0&&K0.extra){ K0.el.remove(); C.cards.splice(C.cards.indexOf(K0),1); } else if(K0) put(K0,false); }
  if(id===C.id) put(null,true);
  else { var K=rec(id); if(K) put(K,true); else { K={id:id,el:enlarge(id,true),extra:1,c:[Math.min(S.vw*.28,320),0]}; C.cards.push(K); } }
  C.enl=id; place(); labels(); navSync(); grow(els(C));
}
function layoutCluster(){
  var C=S.cl; if(!C) return; var P=anchorOf(C), I=inset();
  var mw=C.main.offsetWidth, mh=C.main.offsetHeight, gap=phone()?22:30;
  // the place's own card goes on the side of its pin that hides the fewest other pins (above, then beside, then below)
  // (Luke 2026-11-26, "try to not have nodes block the countries generally": it also keeps off its own country: the side, and how far out, that cover the least of the land,
  // sampled on a grid against the country's real outline; the page's 20 px edge margin on a computer)
  var sc=shortC()||(sideways()&&S.tour), E=phone()?8:20, cid=N(C.id)&&N(C.id).c, cp=cid&&!S.globe&&S.paths[cid], land=function(b){ if(!cp||!cp.isPointInFill) return 0; var hit=0, tot=0;
      for(var i=0;i<5;i++) for(var j=0;j<4;j++){ tot++; try{ if(cp.isPointInFill(new DOMPoint((b[0]+(b[2]-b[0])*(i+.5)/5-S.vw/2)/S.k+S.cx,(b[1]+(b[3]-b[1])*(j+.5)/4-S.vh/2)/S.k+S.cy))) hit++; }catch(x){ return 0; } }
      return hit/tot; },
    cost=function(sd,gx){ var b=mainBox(P,sd,mw,mh,gx), c=(sc?b[0]<I.l-2||b[2]>S.vw-I.r+2||b[1]<I.t-2||b[3]>S.vh-I.b+2:b[0]<E||b[2]>S.vw-E||b[1]<E||b[3]>S.vh-I.b+40)?1000:0;
    for(var k in S.pins){ var Q=S.pins[k]; if(k!==C.id&&Q.x>b[0]-14&&Q.x<b[2]+14&&Q.y>b[1]-14&&Q.y<b[3]+14) c++; } return c+land(b)*6+gx/70*.8; };
  var bc=1e9; C.side='up'; C.gx=0;
  ['up','right','left','down'].forEach(function(sd){ (cp&&!sc?[0,70,140]:[0]).forEach(function(gx){ var c=cost(sd,gx); if(c<bc-1e-9){ bc=c; C.side=sd; C.gx=gx; } }); });
  var mb=mainBox(P,C.side,mw,mh,C.gx);
  var n=C.cards.length, rx=Math.min(S.vw*(phone()?.3:.36),430), ry=Math.min(S.vh*.3,250), boxes=[mb,[P.x-20,P.y-20,P.x+20,P.y+20]];
  C.cards.forEach(function(K,i){
    var w=K.el.offsetWidth, hh=K.el.offsetHeight, a=(n===1?35:-160+i*(320/(n-1)))*Math.PI/180, r=1, b;
    for(var tries=0;tries<14;tries++){
      var x=P.x+Math.cos(a)*rx*r-w/2, y=P.y+Math.sin(a)*ry*r-hh/2;
      x=clamp(x,I.l,S.vw-I.r-w); y=clamp(y,I.t,S.vh-I.b-hh); b=[x,y,x+w,y+hh];
      if(!boxes.some(function(o){ return b[0]<o[2]+10&&b[2]>o[0]-10&&b[1]<o[3]+8&&b[3]>o[1]-8; })) break;
      r+=.14; a+=(i%2?-1:1)*.09;
    }
    boxes.push(b); K.c=[(b[0]+b[2])/2-P.x,(b[1]+b[3])/2-P.y];                   // (its centre: an enlarged card grows round it)
  });
  C.boxes=boxes; C.main.classList.remove('s-down','s-left','s-right'); if(C.side!=='up') C.main.classList.add('s-'+C.side);
}
function mainBox(P,sd,mw,mh,gx){ var g=(phone()?22:30)+(gx||0), x=sd==='left'?P.x-g-mw:sd==='right'?P.x+g:P.x-mw/2, y=sd==='up'?P.y-g-mh:sd==='down'?P.y+g:P.y-mh/2;
  return [x,y,x+mw,y+mh]; }
function cluster(){
  var C=S.cl; if(!C) return; var P=anchorOf(C);
  if(!P||S.k<C.k*.55||S.k>C.k*1.9){ if(!S.anim){ closeCluster(); if(!S.tour) setTimeout(function(){ if(!S.cl&&!S.anim) unfocus(); },0); } return; }
  var I=inset(), links=S.ovLinks; while(links.firstChild) links.removeChild(links.firstChild);
  var mw=C.main.offsetWidth, mh=C.main.offsetHeight, mb=mainBox(P,C.side||'up',mw,mh,C.gx);
  var sc=shortC()||(sideways()&&S.tour), E=phone()?8:20, mx=sc?clamp(mb[0],I.l,Math.max(I.l,S.vw-I.r-mw)):clamp(mb[0],E,Math.max(E,S.vw-E-mw)), my=sc?clamp(mb[1],I.t,Math.max(I.t,S.vh-I.b-mh)):clamp(mb[1],E,Math.max(E,S.vh-E-mh));     // the place's own card beside its pin (a phone on its side: never over the Tour block, whose arrows it covered, e4; any map with the Tour on, not only one country: phone audit B5)
  C.main.style.transform='translate('+mx.toFixed(1)+'px,'+my.toFixed(1)+'px)'; C.main._x=mx; C.main._y=my; var org=P.x.toFixed(1)+'px '+P.y.toFixed(1)+'px'; C.main.style.transformOrigin=org;
  C.boxes=[[mx,my,mx+mw,my+mh]];
  C.cards.forEach(function(K){ var w=K.el.offsetWidth, hh=K.el.offsetHeight, x=P.x+K.c[0]-w/2, y=P.y+K.c[1]-hh/2;
    if(K.el.classList.contains('wp-enl')){ x=clamp(x,I.l,Math.max(I.l,S.vw-I.r-w)); y=clamp(y,I.t,Math.max(I.t,S.vh-I.b-hh)); }
    K.el.style.transform='translate('+x.toFixed(1)+'px,'+y.toFixed(1)+'px)'; K.el._x=x; K.el._y=y; K.el.style.transformOrigin=org; C.boxes.push([x,y,x+w,y+hh]);
    var q=[clamp(P.x,x,x+w),clamp(P.y,y,y+hh)], Q=quad([P.x,P.y],q,.1), g=el('g',{'class':ucls(N(C.id).a)},links);
    el('path',{d:'M'+P.x.toFixed(1)+' '+P.y.toFixed(1)+'Q'+Q.c[0].toFixed(1)+' '+Q.c[1].toFixed(1)+' '+q[0].toFixed(1)+' '+q[1].toFixed(1),'class':'wp-link'},g);
    el('circle',{cx:q[0].toFixed(1),cy:q[1].toFixed(1),r:3.5,'class':'wp-dot'},g); });
}

// ── tour, hops, units, the whole world ──
A.tour=function(i){ var s=live(); if(!s.length) return; A.select(s[((i%s.length)+s.length)%s.length],{leg:1}); };
// the arrow keys and ◀ ▶: the next card on the route that the reader's filters show
A.hop=function(d){ var all=seq(), n=all.length; if(!n) return; var i=all.indexOf(S.cur); if(i<0) i=d>0?-1:n;
  for(var k=1;k<=n;k++){ var j=((i+d*k)%n+n)%n; if(!S.out[all[j]]) return A.select(all[j],{leg:S.tour}); } };
A.unit=function(a,opts){ var u=(D().u||[])[a]; if(!u) return; var bb=[1e9,1e9,-1e9,-1e9];
  (u.st||[]).filter(placed).forEach(function(id){ var n=N(id), b=S.bb[n.c]||[n.x,n.y,n.x,n.y]; bb=[Math.min(bb[0],n.x,b[0]),Math.min(bb[1],n.y,b[1]),Math.max(bb[2],n.x,b[2]),Math.max(bb[3],n.y,b[3])]; });
  if(bb[0]>bb[2]) return; opts=opts||{}; closeCluster(true); S.ua=a; S.sel=u.hub||null; S.cur=u.hub||null; if(u.hub) rels(u.hub); else S.rel=[]; focus(a,null,null); tourBar();
  var sc=shortC(), I=inset(), v=sc?fitBox(bb,10,u.hub?296:0):fitBox(bb,phone()?20:60), k=Math.min(v.k,S.kW*14), mh=u.hub&&!sc?(phone()?150:260):0;
  v.cy-=mh/2/k;                                                               // room above the region for its own card (a phone on its side: beside it, the fixed bands left a negative scale there, e4)
  var land=function(){ if(u.hub&&S.sel===u.hub&&!(S.cl&&S.cl.id===u.hub)) openCluster(u.hub,sc?[bb[0],(bb[1]+bb[3])/2]:[(bb[0]+bb[2])/2,bb[1]]); };
  if(opts.instant){ S.cx=v.cx; S.cy=v.cy; S.k=k; apply(); settle(); land(); } else fly(v.cx,v.cy,k,land,land); emit('select',u.hub||null); };
// the Tour switch: off, the bar goes, nothing is dimmed and the map stays where the reader is (free to pan, zoom and fly anywhere; the
// arrow keys pan); on, it starts from the card the reader is on, or the first stop
A.tourMode=function(v){ if(v==null) return S.tour; S.tour=!!v; try{ localStorage.setItem('alto-world-tour',S.tour?'on':'off'); }catch(x){}
  if(S.tourBtn) S.tourBtn.setAttribute('aria-pressed',String(S.tour)); S.root.classList.toggle('wp-free',!S.tour);
  if(S.tour){ if(S.cur) A.select(S.cur); else A.hop(1); } else { stop(); if(S.cl||S.cur) unfocus(); else tourBar(); if(S.ready) labels(); } };
A.world=function(){ unfocus(); var v=homeView(); if(one()) S.hv=v; fly(v.cx,v.cy,v.k); };
// a map of one country (brief.world.country, world_plan._plan_country): its home is the country, framed; the rest of the world is still
// there to pan to, faded
function one(){ var c=D().scope; return c&&S.bb[c]?c:null; }
function hbox(c){ var b=(PJ&&PJ.union&&c===D().scope&&S.bb[c].u||S.bb[c]).slice(); if(PJ&&c===D().scope) for(var k in PJ.box){ var X=PJ.box[k]; b=[Math.min(b[0],X[0]*ESC),Math.min(b[1],X[1]*ESC),Math.max(b[2],X[2]*ESC),Math.max(b[3],X[3]*ESC)]; } return b; }   // (the country's box, its insets in)
function homeView(){ var c=one(); if(!c) return worldView(); var b=hbox(c);
  var v=short()?fitFree(b,6):fitBox(b,phone()?14:S.vh<500?12:40); S.kHome=v.k; return v; }
// a phone on its side (sim1111f E8, real Mobile Safari: 874 x 292 css px with its bars and tab strip, not the 874 x 402 of a bare WebKit window): the fixed
// portrait / desktop bands (pill +8 at the top, 96 px at the foot) left the US a 72 px slot. Here the map's own panels, measured, are the obstacles, and of a
// few candidate frames (under the title bar or under each top panel, above the foot or above each foot panel) the one with the biggest scale that clears every panel wins.
function short(){ return S.vw>S.vh&&S.vh<460; }
function shortC(){ return !!(one()&&short()&&!S.globe); }
function obstacles(){ var o=[]; [S.ctlEl,S.keyEl,S.tourEl,S.navEl].forEach(function(e){ if(!e) return; var tb=e===S.tourEl&&S.tour&&e.hidden; if(e.hidden&&!tb) return;      // (the Tour's strip counts before its first show)
    if(tb) e.hidden=false; var r=e.getBoundingClientRect(); if(tb) e.hidden=true; if(r.width<2||r.height<2) return;
    var a=cp(r.left,r.top), q=cp(r.right,r.bottom); if(q[0]<0||a[0]>S.vw||q[1]<0||a[1]>S.vh) return; o.push([a[0],a[1],q[0],q[1]]); }); return o; }
function fitFree(bb,pad){ var O=S.obs=obstacles(), pr=5, T=(S.top||0)+pad+pr, ts=[T], bs=[pad+pr], sl=66, bw=Math.max(bb[2]-bb[0],1e-3), bh=Math.max(bb[3]-bb[1],1e-3), best=null, xs=[[sl,S.vw-sl]];
  // (pr: room for a numbered pin's half height at the box's top and foot edge: pins sit on their states, not under a panel)
  O.forEach(function(r){ if(r[1]<S.vh/2) ts.push(r[3]+pad+pr); else { bs.push(S.vh-r[1]+pad+pr); xs.push([r[2]+10,S.vw-sl],[sl,r[0]-10]); } });      // (and the strip at the foot can leave the country the whole height beside it, e8)
  ts.forEach(function(t){ bs.forEach(function(b){ xs.forEach(function(xr){ var w=xr[1]-xr[0], hh=S.vh-t-b; if(hh<20||w<60) return; var k=Math.min(w/bw,hh/bh), xm=(xr[0]+xr[1])/2, cx=(bb[0]+bb[2])/2-(xm-S.vw/2)/k, cy=(bb[1]+bb[3])/2-((t-b)/2)/k;
    var x0=S.vw/2+((bb[0]-cx)*k), x1=S.vw/2+((bb[2]-cx)*k), y0=S.vh/2+((bb[1]-cy)*k), y1=S.vh/2+((bb[3]-cy)*k);
    if(O.some(function(r){ return x0<r[2]+4&&x1>r[0]-4&&y0<r[3]+4&&y1>r[1]-4; })) return;
    if(!best||k>best.k*1.001) best={k:k,cx:cx,cy:cy}; }); }); });
  return best||fitBox(bb,pad); }      // (a phone on its side: a slim margin, the country as big as the box takes)
function homeName(){ var c=D().scope; return c?dec((D().names||{})[c]||c):'Whole world'; }
A.view=function(){ return {cx:S.cx,cy:S.cy,k:S.k,kW:S.kW,g:S.gN}; };
function tourBar(){ navSync();
  var s=live(), B=S.tourEl, i=s.indexOf(S.cur), on=S.tour&&s.length>0; B.hidden=!on; if(!on) return;      // (the Tour on: its bar is there before the first stop)
  var nm=function(id){ var n=N(id), a=hubUnit(id); if(a>=0) return dec(_wU(a+1, 'numbers')+' '+((D().acts[a]||{}).n||'')); var q=N(placeOf(id)||id); return dec((n.n||'')+' '+(n.pl||(q&&q.pl)||'')); };
  if(i<0){ S.tPrev.textContent=''; S.tCur.textContent='Tour · '+s.length+' stops'; S.tNext.textContent=nm(s[0]); return; }
  S.tPrev.textContent=nm(s[(i-1+s.length)%s.length]); S.tNext.textContent=nm(s[(i+1)%s.length]);
  S.tCur.textContent='Tour '+(i+1)+' / '+s.length+' · '+nm(S.cur);
}
// the reader's filters: the cards they hide fade on the map, a country all of whose cards are hidden fades, and the map flies to what is left
function dim(){ if(!S.ready) return; var sig='', any=0, byC={};
  for(var id in (D().nodes||{})){ var o=out(id); S.out[id]=o; if(o){ sig+=id+','; any=1; } var p=placeOf(id); if(p){ var c=N(p).c; byC[c]=byC[c]||[0,0]; byC[c][0]++; if(o) byC[c][1]++; } }
  for(var k in S.pins) S.pins[k].el.classList.toggle('wp-dim',!!S.out[k]);
  for(var c in byC){ var pp=S.paths[c]; if(pp) pp.classList.toggle('wp-dim',byC[c][0]===byC[c][1]); }
  [].forEach.call(S.lCards.querySelectorAll('.wp-card[data-id]'),function(e){ e.classList.toggle('wp-dim',!!S.out[e.getAttribute('data-id')]); });
  if(sig!==S.dimSig){ var first=S.dimSig==null; S.dimSig=sig; tourBar(); labels(); if(!first&&any) fitLive(); } }
function fitLive(){ var bb=[1e9,1e9,-1e9,-1e9], k=0;
  live().forEach(function(id){ var p=placeOf(id), n=p&&N(p); if(!n) return; bb=[Math.min(bb[0],n.x),Math.min(bb[1],n.y),Math.max(bb[2],n.x),Math.max(bb[3],n.y)]; k++; });
  if(!k) return; unfocus(); var v=fitBox([bb[0]-6,bb[1]-6,bb[2]+6,bb[3]+6],phone()?30:80); fly(v.cx,v.cy,Math.min(v.k,S.kW*14)); }
// what happens on the hidden board reaches the map: a search hit (the engine flashes it) or a card the engine enlarges is enlarged here
// A card the engine enlarges because of a zoom on the map is not one (Luke, 2026-10-26: "it keeps bouncing back when i try to zoom in"):
// the engine's focus mode hears a pinch first (window capture) and enlarges the card nearest it; the map's own handlers run after, so its
// 'focused' is weighed once the event is done (a map zoom stamps S.zt) — let go of on the board, never flown to.
function watchBoard(){ var t=0, w=document.getElementById('world');
  var exit=function(){ if(window._focusedNodeId&&window.exitFocus){ try{ window.exitFocus(); }catch(x){} } };
  var go=function(hit){ if(N(hit)&&!S.root.hidden&&!document.documentElement.classList.contains('detail-open')){ exit(); A.select(hit); } };
  var mo=new MutationObserver(function(ms){ var hit=null, foc=null;
    ms.forEach(function(m){ var e=m.target, c=e.classList, was=' '+(m.oldValue||'')+' '; if(!c||!e.id||e.id.indexOf('node-')!==0) return;
      if(c.contains('search-flash')&&was.indexOf(' search-flash ')<0) hit=e.id.slice(5);
      else if(c.contains('focused')&&was.indexOf(' focused ')<0) foc=e.id.slice(5); });
    if(hit) go(hit);
    else if(foc) setTimeout(function(){ if(S.root.hidden) return; if(performance.now()-(S.zt||-1e9)<600) exit(); else go(foc); },0);
    clearTimeout(t); t=setTimeout(dim,60); });
  var o={attributes:true,subtree:true,attributeFilter:['class'],attributeOldValue:true};
  if(w) mo.observe(w,o); mo.observe(S.lCards,o); }

// ── Flat | Globe (Art's sheet, option 1 "Alto-line globe"; notes atlas-build (c)) ──
// The globe is the same map and the same camera: the view's centre (S.cx, S.cy, in the flat map's units) is the point facing the reader and
// S.k sets the radius (equal scale at the centre), so a place, a Tour stop, the plane, the cards and the keys all carry over. The surface is
// painted once (2048 x 1024, equirectangular) from the map's own rings and colours, and a WebGL quad turns it into an orthographic sphere.
var EA1=1.340264,EA2=-0.081106,EA3=0.000893,EA4=0.003796,EM=Math.sqrt(3)/2,ESC=1000/(Math.PI/(EM*EA1)),GR=1000/Math.PI,D2R=Math.PI/180;
function eeF(lon,lat){ return PJ?PJ.fwd(lon,lat,'M'):eeE(lon,lat); }
function eeE(lon,lat){ var th=Math.asin(EM*Math.sin(lat*D2R)), t2=th*th, t6=t2*t2*t2;
  return [lon*D2R*Math.cos(th)/(EM*(EA1+3*EA2*t2+t6*(7*EA3+9*EA4*t2)))*ESC,-th*(EA1+EA2*t2+t6*(EA3+EA4*t2))*ESC]; }
// A country's own projection (PJ; the US: Albers equal-area conic, Alaska + Hawaii in insets): the SAME constants as world_geo.py (usa_project). decode() re-projects the
// hosted Equal Earth tiles into it (flat), eeI() un-projects for the globe, so flat and globe draw ONE set of Natural Earth geometry (Luke 2026-11-06).
var PJ=null, PJC=null;
function mkUSA(){
  var T={M:{l:-96,a:29.5,b:45.5,c:[-96.6,38.7],s:1,o:[0,0]},A:{l:-154,a:55,b:65,c:[-156,58.5],s:.35,o:[-.307,.201]},H:{l:-157,a:8,b:18,c:[-160,19.9],s:1,o:[-.205,.212]}};
  function alb(lo,la,P){ var a=P.a*D2R, n=(Math.sin(a)+Math.sin(P.b*D2R))/2, C=Math.cos(a)*Math.cos(a)+2*n*Math.sin(a), r=Math.sqrt(C-2*n*Math.sin(la*D2R))/n, t=n*(lo-P.l)*D2R; return [r*Math.sin(t),r*Math.cos(t)-Math.sqrt(C)/n]; }
  function albI(X,Y,P){ var a=P.a*D2R, n=(Math.sin(a)+Math.sin(P.b*D2R))/2, C=Math.cos(a)*Math.cos(a)+2*n*Math.sin(a), y=Y+Math.sqrt(C)/n, r=Math.hypot(X,y); return [P.l+Math.atan2(X,y)/n/D2R,Math.asin(clamp((C-r*r*n*n)/(2*n),-1,1))/D2R]; }
  for(var k in T) T[k].cc=alb(T[k].c[0],T[k].c[1],T[k]);
  var BOX={A:[-.425,.120,-.214,.234],H:[-.214,.166,-.115,.234]};
  return {box:BOX,
    reg:function(c,lon,lat){ if(c==='USA'){ if(lat<25&&lon<-150&&lon>-165) return 'H'; if(lat>50&&(lon<-129&&lon>-180||lon>165)) return 'A'; return 'M'; } return lon>-170&&lon<-30&&lat>0&&lat<85?'M':null; },
    fwd:function(lon,lat,g){ var P=T[g||'M']; if(g&&g!=='M') lon=P.l+((lon-P.l+540)%360)-180; var q=alb(lon,lat,P); return [((q[0]-P.cc[0])*P.s+P.o[0])*ESC,((q[1]-P.cc[1])*P.s+P.o[1])*ESC]; },
    inv:function(x,y){ var g='M', u=x/ESC, v=y/ESC; for(var k in BOX){ var b=BOX[k]; if(u>=b[0]&&u<=b[2]&&v>=b[1]&&v<=b[3]) g=k; } var P=T[g]; return albI((u-P.o[0])/P.s+P.cc[0],(v-P.o[1])/P.s+P.cc[1],P); }}; }
function eeR(x,y){ var X=x/ESC, Y=clamp(-y/ESC,-1.3173,1.3173), th=Y/EA1;
  for(var i=0;i<8;i++){ var t2=th*th, t6=t2*t2*t2, f=th*(EA1+EA2*t2+t6*(EA3+EA4*t2))-Y, d=EA1+3*EA2*t2+t6*(7*EA3+9*EA4*t2); th-=f/d; }
  var t2b=th*th, t6b=t2b*t2b*t2b, db=EA1+3*EA2*t2b+t6b*(7*EA3+9*EA4*t2b);
  return [X*EM*db/Math.max(Math.cos(th),1e-6)/D2R,Math.asin(clamp(Math.sin(th)/EM,-1,1))/D2R]; }
// Another country (data.proj = world_geo.COUNTRY_PROJ[cid]): the same maths as world_geo._conic_xy, no insets; a neighbour's land within R degrees of the centre stays as context (P.x: the country's own far-off pieces too are cut at R: France without Guyane, Japan without Minami-Tori-shima).
function mkConic(P,scope){ var t=P.t, l0=P.l0, ra=(P.a||0)*D2R, rb=(P.b||0)*D2R, n, F, wrap=function(lo){ return l0+((lo-l0+540)%360)-180; };
  if(t==='alb') n=(Math.sin(ra)+Math.sin(rb))/2; else if(t==='lcc') n=Math.log(Math.cos(ra)/Math.cos(rb))/Math.log(Math.tan(Math.PI/4+rb/2)/Math.tan(Math.PI/4+ra/2));
  var C=Math.cos(ra)*Math.cos(ra)+2*(n||0)*Math.sin(ra); F=t==='lcc'?Math.cos(ra)*Math.pow(Math.tan(Math.PI/4+ra/2),n)/n:0;
  function xy(lo,la){ lo=wrap(lo); var th;
    if(t==='merc') return [(lo-l0)*D2R,-Math.log(Math.tan(Math.PI/4+clamp(la,-85,85)*D2R/2))];
    th=n*(lo-l0)*D2R;
    if(t==='alb'){ var r=Math.sqrt(C-2*n*Math.sin(la*D2R))/n; return [r*Math.sin(th),r*Math.cos(th)-Math.sqrt(C)/n]; }
    var rho=F/Math.pow(Math.tan(Math.PI/4+la*D2R/2),n); return [rho*Math.sin(th),rho*Math.cos(th)]; }
  var cc=xy(P.c[0],P.c[1]);
  return {box:{},union:true,
    reg:function(c,lon,lat){ if(c===scope&&!P.x) return 'M'; var a=lat*D2R,b=P.c[1]*D2R,d=Math.acos(clamp(Math.sin(a)*Math.sin(b)+Math.cos(a)*Math.cos(b)*Math.cos((lon-P.c[0])*D2R),-1,1))/D2R; return d<P.R?'M':null; },
    fwd:function(lon,lat){ var q=xy(lon,lat); return [(q[0]-cc[0])*ESC,(q[1]-cc[1])*ESC]; },
    inv:function(x,y){ var X=x/ESC+cc[0], Y=y/ESC+cc[1];
      if(t==='merc') return [l0+X/D2R,(2*Math.atan(Math.exp(-Y))-Math.PI/2)/D2R];
      if(t==='alb'){ var yy=Y+Math.sqrt(C)/n, r=Math.hypot(X,yy); return [l0+Math.atan2(X*(n<0?-1:1),yy*(n<0?-1:1))/n/D2R,Math.asin(clamp((C-r*r*n*n)/(2*n),-1,1))/D2R]; }
      var sg=n<0?-1:1, rho=sg*Math.hypot(X,Y), th=Math.atan2(sg*X,sg*Y); return [l0+th/n/D2R,(2*Math.atan(Math.pow(F/rho,1/n))-Math.PI/2)/D2R]; }}; }
function eeI(x,y){ return PJ?PJ.inv(x,y):eeR(x,y); }
var GC={};
function gVec(x,y){ var k=x+','+y, v=GC[k]; if(v) return v; var l=eeI(x,y), la=l[1]*D2R, lo=l[0]*D2R; v=GC[k]=[Math.cos(la)*Math.sin(lo),Math.sin(la),Math.cos(la)*Math.cos(lo)]; return v; }
function gSlerp(a,b,t){ var d=clamp(a[0]*b[0]+a[1]*b[1]+a[2]*b[2],-1,1), w=Math.acos(d); if(w<1e-6) return a; var s=Math.sin(w), p=Math.sin((1-t)*w)/s, q=Math.sin(t*w)/s;
  return [a[0]*p+b[0]*q,a[1]*p+b[1]*q,a[2]*p+b[2]*q]; }
function gRot(){ var c=eeI(S.cx,clamp(S.cy,-480,480)), lo=c[0]*D2R, la=c[1]*D2R, cl=Math.cos(lo), sl=Math.sin(lo), ca=Math.cos(la), sa=Math.sin(la);
  return [cl,0,-sl, -sa*sl,ca,-sa*cl, ca*sl,sa,ca*cl]; }                        // Rx(lat0)·Ry(-lon0), row by row
function gProj(v,lift){ var M=S.gM||(S.gM=gRot()), R=S.k*GR*(lift||1), x=M[0]*v[0]+M[1]*v[1]+M[2]*v[2], y=M[3]*v[0]+M[4]*v[1]+M[5]*v[2], z=M[6]*v[0]+M[7]*v[1]+M[8]*v[2];
  return [S.vw/2+R*x,S.vh/2-R*y,z>0||(lift>1&&x*x+y*y>1/(lift*lift))]; }
function gScr(x,y){ return gProj(gVec(x,y)); }
function gWld(sx,sy){ var R=S.k*GR, px=(sx-S.vw/2)/R, py=-(sy-S.vh/2)/R, r2=px*px+py*py; if(r2>1) return null; var z=Math.sqrt(1-r2), M=S.gM||(S.gM=gRot());
  var wx=M[0]*px+M[3]*py+M[6]*z, wy=M[1]*px+M[4]*py+M[7]*z, wz=M[2]*px+M[5]*py+M[8]*z, lat=Math.asin(clamp(wy,-1,1))/D2R, lon=Math.atan2(wx,wz)/D2R;
  var c0=eeI(S.cx,clamp(S.cy,-480,480))[0], dl=((lon-c0)%360+540)%360-180; return eeF(c0+dl,lat); }
function wrapX(cx){ return clamp(cx,-1e5,1e5); }                            // (the globe turns on and on; the flat map's centre is put back in range)
var GLS={vs:'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}',
  fs:'precision highp float;uniform sampler2D T;uniform vec2 C;uniform float R,E;uniform mat3 M;uniform vec4 K,B;'+
     'void main(){vec2 q=(gl_FragCoord.xy-C)/R;float r=length(q);if(r>1.){discard;}'+
     'vec3 w=M*vec3(q,sqrt(max(0.,1.-r*r)));float la=asin(clamp(w.y,-1.,1.)),lo=atan(w.x,w.z);'+
     'vec4 c=texture2D(T,vec2(lo/6.2831853+.5,.5-la/3.1415927));c.rgb=mix(c.rgb,B.rgb,B.a*smoothstep(.55,1.,r));'+
     'gl_FragColor=mix(c,K,smoothstep(1.-E*2.,1.-E*.5,r)*K.a);}'};
function gOk(){ if(S.glOk!=null) return S.glOk; try{ var c=document.createElement('canvas'); S.glOk=!!(window.WebGLRenderingContext&&(c.getContext('webgl')||c.getContext('experimental-webgl'))); }catch(x){ S.glOk=false; } return S.glOk; }
function gInit(){ if(S.G) return true; if(!gOk()) return false; var gl=S.gl.getContext('webgl',{premultipliedAlpha:false,antialias:true})||S.gl.getContext('experimental-webgl'); if(!gl) return false;
  var sh=function(t,src){ var o=gl.createShader(t); gl.shaderSource(o,src); gl.compileShader(o); return o; }, pr=gl.createProgram();
  gl.attachShader(pr,sh(gl.VERTEX_SHADER,GLS.vs)); gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,GLS.fs)); gl.linkProgram(pr); if(!gl.getProgramParameter(pr,gl.LINK_STATUS)) return false;
  gl.useProgram(pr); var bf=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,bf); gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
  var lp=gl.getAttribLocation(pr,'p'); gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp,2,gl.FLOAT,false,0,0);
  var tx=gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D,tx); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  var u={}; ['T','C','R','E','M','K','B'].forEach(function(n){ u[n]=gl.getUniformLocation(pr,n); });
  S.G={gl:gl,u:u,tx:tx,key:''}; gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA); gSize(); gPaint(); return true; }
function gSize(){ if(!S.G) return; var d=Math.min(window.devicePixelRatio||1,2), w=Math.round(S.vw*d), hh=Math.round(S.vh*d); if(S.gl.width!==w||S.gl.height!==hh){ S.gl.width=w; S.gl.height=hh; S.gv.width=w; S.gv.height=hh; } S.G.d=d; S.G.gl.viewport(0,0,w,hh); }
function rgba(c){ var x=document.createElement('canvas').getContext('2d'); x.fillStyle='#000'; x.fillStyle=c; x.fillRect(0,0,1,1); var d=x.getImageData(0,0,1,1).data; return [d[0]/255,d[1]/255,d[2]/255,d[3]/255]; }
// the surface: the sea, a dotted graticule, every country in its own colours (a used one in its unit's tint), coasts and borders one weight
function gPaint(){ if(!S.G||!S.base||!S.base.c) return; var cs=getComputedStyle(S.root), v=function(n){ return cs.getPropertyValue(n).trim(); };
  var sea=v('--w-sea1')||'#eef2fb', edge=v('--w-edge'), grat=v('--w-grat'), key=[sea,edge,v('--w-land'),document.documentElement.className].join('|'); if(key===S.G.key) return; S.G.key=key; S.G.sea=sea;
  S.gRings=[]; GC={}; var W=2048, H=1024, c=document.createElement('canvas'); c.width=W; c.height=H; var x=c.getContext('2d'), q=S.base.q;
  x.fillStyle=sea; x.fillRect(0,0,W,H); x.lineCap='round'; x.lineJoin='round';
  x.strokeStyle=grat; x.lineWidth=2; x.setLineDash([1,7]); x.beginPath();
  for(var lo=-180;lo<=180;lo+=30){ var px=(lo+180)/360*W; x.moveTo(px,0); x.lineTo(px,H); } for(var la=-60;la<=60;la+=30){ var py=(90-la)/180*H; x.moveTo(0,py); x.lineTo(W,py); } x.stroke(); x.setLineDash([]);
  Object.keys(S.base.c).forEach(function(cid){ var pth=S.paths[cid]; if(!pth) return; var st=getComputedStyle(pth);
    x.fillStyle='rgba(255,255,255,.9)'; x.fillStyle=st.fill; x.strokeStyle=edge; x.strokeStyle=st.stroke; x.lineWidth=pth.classList.contains('wp-u')?2.2:1.3;
    PJC=cid; var Pf=new Path2D(), Ps=new Path2D();                                                // (filled whole; stroked without a ring's polar edge, which on the sphere would be a little circle round the pole)
    gFls(cid,S.base.c[cid],q).forEach(function(fl){ var P=decode(fl,q), last=null, pts=[], sp=[]; S.gRings.push(gR(cid,gVecs(fl,q)));
      P.forEach(function(w){ var l=eeI(w[0],w[1]), pole=l[1]<-89; if(pole) l[1]=-90; if(last!=null){ while(l[0]-last>180) l[0]-=360; while(l[0]-last<-180) l[0]+=360; } last=l[0]; var u=[(l[0]+180)/360*W,(90-l[1])/180*H]; pts.push(u); if(!pole) sp.push(u); });
      [-W,0,W].forEach(function(o){ pts.forEach(function(p,i){ if(i) Pf.lineTo(p[0]+o,p[1]); else Pf.moveTo(p[0]+o,p[1]); }); Pf.closePath();
        sp.forEach(function(p,i){ if(i) Ps.lineTo(p[0]+o,p[1]); else Ps.moveTo(p[0]+o,p[1]); }); if(sp.length===pts.length) Ps.closePath(); }); });
    x.fill(Pf,'evenodd'); x.stroke(Ps); });
  if(S.sts) gSts(x,W,H);
  var gl=S.G.gl; gl.bindTexture(gl.TEXTURE_2D,S.G.tx); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,c);
  S.G.K=rgba(edge); S.G.K[3]=Math.min(1,S.G.K[3]*2.4); S.G.B=rgba(sea); S.G.B[3]=.18; }
function gDraw(){ var G=S.G; if(!G) return; S.gM=gRot(); var gl=G.gl, M=S.gM, d=G.d||1, R=S.k*GR*d;
  gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.uniform1i(G.u.T,0); gl.uniform2f(G.u.C,S.vw/2*d,S.vh/2*d); gl.uniform1f(G.u.R,R); gl.uniform1f(G.u.E,1.4*d/R);
  gl.uniformMatrix3fv(G.u.M,false,new Float32Array(M));                        // (column-major: M as given is Mᵀ, the view-to-world turn)
  gl.uniform4fv(G.u.K,G.K||[.5,.55,.7,.6]); gl.uniform4fv(G.u.B,G.B||[1,1,1,0]); gl.drawArrays(gl.TRIANGLE_STRIP,0,4); gVector(R/d); }
// zoomed in, the land is drawn sharp over the surface, from the map's own rings and in their live colours (a picked or hidden country shows).
// F2 (Luke, 2026-11-04: "clearly higher quality geography/borders in flat map"): zoomed in as far as the flat map swaps in a continent at
// 1:50m and a country's state lines, so does the globe (the same hosted tiers, fetched by detail()); a ring that runs round the back is cut
// at the limb (filled to the chord, stroked only where it is seen) instead of falling back to the blurry surface; the coasts are drawn as the
// flat map draws them (centripetal Catmull-Rom); rings off the screen or behind it are skipped by their bounding cap, points under .6 px apart are dropped.
// Antarctica on the globe: the map's coarse tier has the continent as two rings cut at the antimeridian, each closed along the flat map's polar edge (and with inland spurs where the cut
// meets the ice shelves), which is right flat and wrong on a sphere (a polar circle, a seam, spikes). The globe draws ONE ring made of EVERY coast vertex: the west ring (from the cut at -180)
// and the east ring (to the cut at +180) end to end in coast order, the vertices on the cut line left out (but the one where the coast itself crosses it), closed round the pole (one point on
// the sphere); the small shelf rings stay as they are. (The 1:50m tier is already a single ring from cut to cut: it is left alone, and its islands never join it.)
function gFls(cid,list,q){ if(cid!=='ATA') return list; var cut=function(l){ return Math.abs(l[0])>179.9; }, big=[], rest=[];
  list.forEach(function(f){ var P=f.length>80?decode(f,q).map(function(w){ return eeI(w[0],w[1]); }):null; if(P&&P.some(cut)) big.push(P); else rest.push(f); });
  if(big.length<2) return list;
  var coast=big.map(function(P){ return P.filter(function(l,i){ return !cut(l)||[P[i-1],P[i+1]].some(function(n){ return n&&!cut(n)&&Math.abs(n[0]-l[0])<20&&Math.abs(n[1]-l[1])<3; }); }); })
      .sort(function(a,b){ return a[0][0]-b[0][0]; }), pts=[].concat.apply([],coast), a=eeF(-180,-89.95), z=eeF(180,-89.95),
    ring=[a].concat(pts.map(function(l){ return eeF(l[0],l[1]); }),[z]), out=[], px=0, py=0;
  ring.forEach(function(w,i){ var X=Math.round(w[0]*q), Y=Math.round(w[1]*q); out.push(i?X-px:X, i?Y-py:Y); px=X; py=Y; });
  return rest.concat([out]); }
function gOn(){ return S.k*GR>Math.max(S.vw,S.vh)*.55; }
// a ring on the sphere (unit vectors); a vertex in the last degree before the south pole (the polar edge of the flat map's rings, kept for the surface texture) is left out, and a vertex that
// lands on the one before it (or, last, on the first) too: on the sphere those corners are one point and would draw as a little loop at the pole
function gVecs(flat,q){ var n=flat.length>>1, v=new Float32Array(3*n), x=flat[0], y=flat[1], m=0, same=function(j){ var a=v[3*m]-v[3*j], b=v[3*m+1]-v[3*j+1], c=v[3*m+2]-v[3*j+2]; return a*a+b*b+c*c<1e-9; };
  for(var i=0;i<n;i++){ if(i){ x+=flat[2*i]; y+=flat[2*i+1]; } var l=eeI(x/q,y/q); if(l[1]<-89) continue; var la=l[1]*D2R, lo=l[0]*D2R, c=Math.cos(la); v[3*m]=c*Math.sin(lo); v[3*m+1]=Math.sin(la); v[3*m+2]=c*Math.cos(lo);
    if(m&&same(m-1)) continue; m++; }
  if(m>1&&(function(){ var a=v[0]-v[3*m-3], b=v[1]-v[3*m-2], c=v[2]-v[3*m-1]; return a*a+b*b+c*c<1e-9; })()) m--;
  return m<n?v.slice(0,3*m):v; }
function gR(c,v){ var n=v.length/3, a=0, b=0, d=0, r=Math.PI, i; for(i=0;i<n;i++){ a+=v[3*i]; b+=v[3*i+1]; d+=v[3*i+2]; }
  var s=Math.sqrt(a*a+b*b+d*d); if(s>.3*n){ a/=s; b/=s; d/=s; r=0; for(i=0;i<n;i++) r=Math.max(r,Math.acos(clamp(a*v[3*i]+b*v[3*i+1]+d*v[3*i+2],-1,1))); } else { a=0; b=0; d=1; }
  return {c:c,v:v,k:[a,b,d,r]}; }
function gSkip(k,R){ var M=S.gM, a=k[0], b=k[1], c=k[2], r=k[3];
  if(r<1.5&&M[6]*a+M[7]*b+M[8]*c<-Math.sin(r)) return true;                      // (wholly behind)
  var rr=2*R*Math.sin(Math.min(r,Math.PI)/2)+2, px=S.vw/2+R*(M[0]*a+M[1]*b+M[2]*c), py=S.vh/2-R*(M[3]*a+M[4]*b+M[5]*c);
  return px+rr<0||px-rr>S.vw||py+rr<0||py-rr>S.vh; }
// a ring's seen stretches, in screen px (flat x,y lists); a stretch that leaves the near side ends on the limb
function gRuns(v,R,closed){ var M=S.gM, cx=S.vw/2, cy=S.vh/2, n=v.length/3, m=closed?n+1:n, runs=[], cur=null, pv=false, pX=0, pY=0, pZ=0, hid=false, v0=false;
  for(var j=0;j<m;j++){ var i=j%n, a=v[3*i], b=v[3*i+1], c=v[3*i+2], X=M[0]*a+M[1]*b+M[2]*c, Y=M[3]*a+M[4]*b+M[5]*c, Z=M[6]*a+M[7]*b+M[8]*c, vis=Z>0;
    if(!j) v0=vis; if(!vis) hid=true;
    if(j&&vis!==pv){ var t=pZ/(pZ-Z), X0=pX+(X-pX)*t, Y0=pY+(Y-pY)*t, s=Math.sqrt(X0*X0+Y0*Y0)||1, lx=cx+R*X0/s, ly=cy-R*Y0/s;
      if(vis){ cur=[lx,ly]; runs.push(cur); } else { cur.push(lx,ly); cur=null; } }
    if(vis){ var sx=cx+R*X, sy=cy-R*Y; if(!cur){ cur=[]; runs.push(cur); } var L=cur.length;
      if(!(L>=2&&j<m-1&&(sx-cur[L-2])*(sx-cur[L-2])+(sy-cur[L-1])*(sy-cur[L-1])<.36)) cur.push(sx,sy); }
    pv=vis; pX=X; pY=Y; pZ=Z; }
  if(closed&&runs.length){ if(!hid) runs[0].length-=2; else if(v0&&runs.length>1){ var e=runs.pop(); e.length-=2; runs[0]=e.concat(runs[0]); } }      // (the closing point is the first again)
  return {runs:runs,whole:!hid}; }
// a state's border runs straight between its few corners (a parallel is straight on the Equal Earth plane): the plane edge is cut into ~1 unit pieces so it bends round the globe,
// and drawn as a plain polyline (a Catmull-Rom through the corners would bulge)
function stVecs(fl,q){ var n=fl.length>>1, pts=[[fl[0]/q,fl[1]/q]], x=fl[0], y=fl[1], px=x, py=y, i, j;
  for(i=1;i<n;i++){ x+=fl[2*i]; y+=fl[2*i+1]; var m=Math.max(1,Math.ceil(Math.hypot(x-px,y-py)/q)); for(j=1;j<=m;j++) pts.push([(px+(x-px)*j/m)/q,(py+(y-py)*j/m)/q]); px=x; py=y; }
  var v=new Float32Array(3*pts.length); pts.forEach(function(p,k){ var l=eeR(p[0],p[1]), la=l[1]*D2R, lo=l[0]*D2R, c=Math.cos(la); v[3*k]=c*Math.sin(lo); v[3*k+1]=Math.sin(la); v[3*k+2]=c*Math.cos(lo); });
  return v; }
function gLine(p,P,closed){ var n=P.length>>1; if(!n) return; p.moveTo(P[0],P[1]); for(var j=1;j<n;j++) p.lineTo(P[2*j],P[2*j+1]); if(closed) p.closePath(); }
function gCurve(p,P,closed){ var n=P.length>>1; if(!n) return; p.moveTo(P[0],P[1]);
  if(n<4){ for(var j=1;j<n;j++) p.lineTo(P[2*j],P[2*j+1]); if(closed) p.closePath(); return; }
  var ix=function(i){ return 2*(closed?(i+n)%n:i<0?0:i>n-1?n-1:i); }, m=closed?n:n-1, e=1e-9;
  for(var i=0;i<m;i++){ var i0=ix(i-1), i1=ix(i), i2=ix(i+1), i3=ix(i+2), x0=P[i0], y0=P[i0+1], x1=P[i1], y1=P[i1+1], x2=P[i2], y2=P[i2+1], x3=P[i3], y3=P[i3+1],
      l01=Math.sqrt(Math.sqrt((x1-x0)*(x1-x0)+(y1-y0)*(y1-y0))), l12=Math.sqrt(Math.sqrt((x2-x1)*(x2-x1)+(y2-y1)*(y2-y1))), l23=Math.sqrt(Math.sqrt((x3-x2)*(x3-x2)+(y3-y2)*(y3-y2))), ax=x1, ay=y1, bx=x2, by=y2;
    if(l01>e){ var a=2*l01*l01+3*l01*l12+l12*l12, nn=3*l01*(l01+l12); ax=(x1*a-x0*l12*l12+x2*l01*l01)/nn; ay=(y1*a-y0*l12*l12+y2*l01*l01)/nn; }
    if(l23>e){ var b=2*l23*l23+3*l23*l12+l12*l12, mm=3*l23*(l23+l12); bx=(x2*b+x1*l23*l23-x3*l12*l12)/mm; by=(y2*b+y1*l23*l23-y3*l12*l12)/mm; }
    p.bezierCurveTo(ax,ay,bx,by,x2,y2); }
  if(closed) p.closePath(); }
// a country's colours as the map has them now (read again only when its classes, the page's or the theme change)
function gSt(pth){ var k=pth.getAttribute('class')+'|'+S.root.className+'|'+S.G.key; if(pth._gk!==k){ var st=getComputedStyle(pth); pth._gk=k; pth._gs={f:st.fill,s:st.stroke,w:parseFloat(st.strokeWidth)||1,o:+st.opacity||1}; } return pth._gs; }
function gTile(G,key,f){ if(!G[key]){ G[key]={}; f(G[key]); } return G[key]; }
function gVector(R){ var cv=S.gv, on=gOn()&&S.gRings; cv.style.display=on?'':'none'; if(!on){ S.gN=null; S.gf.style.display='none'; return; }
  var d=S.G.d||1; if(cv.width!==S.gl.width||cv.height!==S.gl.height){ cv.width=S.gl.width; cv.height=S.gl.height; }
  var x=cv.getContext('2d'), W=S.vw, H=S.vh, used=D().used||{}; x.setTransform(d,0,0,d,0,0); x.clearRect(0,0,W,H); x.lineJoin='round';
  var nR=0, nP=0, todo=[], src={}; S.gRings.forEach(function(r){ (src[r.c]=src[r.c]||[]).push(r); });
  Object.keys(S.detOn).forEach(function(cs){ var G=S.cont[cs]; if(!S.detOn[cs]||!G||!G.c) return;                 // (a country in a continent that is in: its 1:50m rings instead)
    var g=gTile(G,'_g',function(o){ Object.keys(G.c).forEach(function(cid){ o[cid]=gFls(cid,G.c[cid],G.q).map(function(fl){ return gR(cid,gVecs(fl,G.q)); }); }); });
    Object.keys(g).forEach(function(cid){ src[cid]=g[cid]; }); });
  Object.keys(src).forEach(function(cid){ var pth=S.paths[cid]; if(!pth) return; var W0=new Path2D(), PF=new Path2D(), PS=new Path2D(), any=false, fb=null;
    src[cid].forEach(function(r){ if(gSkip(r.k,R)) return; var q=gRuns(r.v,R,true); if(!q.runs.length) return; any=true; nR++; q.runs.forEach(function(P){ nP+=P.length>>1; });
      if(cid===S.ffC&&(!fb||r.k[3]>fb.r)){ fb={r:r.k[3],b:[1e9,1e9,-1e9,-1e9]}; q.runs.forEach(function(P){ for(var i=0;i<P.length;i+=2){ fb.b[0]=Math.min(fb.b[0],P[i]); fb.b[1]=Math.min(fb.b[1],P[i+1]); fb.b[2]=Math.max(fb.b[2],P[i]); fb.b[3]=Math.max(fb.b[3],P[i+1]); } }); }
      if(q.whole) gCurve(W0,q.runs[0],true);
      else q.runs.forEach(function(P){ gCurve(PS,P,false); if(r.k[3]<1.5){ PF.moveTo(P[0],P[1]); for(var i=2;i<P.length;i+=2) PF.lineTo(P[i],P[i+1]); PF.closePath(); } }); });
    if(any) todo.push([pth,W0,PF,PS,fb]); });
  // the surface's own coast line, magnified, is a soft band round every coast: laid over with the sea first, then the land
  x.strokeStyle=S.G.sea; x.lineWidth=R*Math.PI/1024*2.6+2; todo.forEach(function(t){ x.stroke(t[1]); x.stroke(t[3]); });
  todo.forEach(function(t){ var st=gSt(t[0]); x.globalAlpha=st.o; x.fillStyle=st.f; x.strokeStyle=st.s; x.lineWidth=st.w;
    x.fill(t[1],'evenodd'); x.fill(t[2],'evenodd'); x.stroke(t[1]); x.stroke(t[3]); });
  if(S.sts&&S.sts._T&&D().scope){ var T=S.sts._T, scid=D().scope;                                                   // a one-country map: its states drawn sharp over the country, each in its live colour (read at paint time, with the tint class)
    S.sts.forEach(function(st0){ var rr=gTile(st0,'_g',function(o){ o.r=st0.fl.map(function(fl){ return gR(scid,stVecs(fl,T.q)); }); }).r, SW=new Path2D(), SF=new Path2D(), SS=new Path2D(), ok=false;
      rr.forEach(function(r){ if(gSkip(r.k,R)) return; var q=gRuns(r.v,R,true); if(!q.runs.length) return; ok=true;
        if(q.whole) gLine(SW,q.runs[0],true); else q.runs.forEach(function(P){ gLine(SS,P,false); if(r.k[3]<1.5){ SF.moveTo(P[0],P[1]); for(var i=2;i<P.length;i+=2) SF.lineTo(P[i],P[i+1]); SF.closePath(); } }); });
      if(!ok) return; var st=gSt(st0.p); x.globalAlpha=st.o; x.fillStyle=st.f; x.strokeStyle=st.s; x.lineWidth=st.w; x.fill(SW,'evenodd'); x.fill(SF,'evenodd'); x.stroke(SW); x.stroke(SS); }); }
  x.globalAlpha=1; gFlag(todo);
  var a1=S.gA1.querySelector('path');                                                                                // (the state lines, dashed as the flat map has them)
  if(a1&&S.gA1.style.display!=='none'){ var as=gSt(a1), P1=new Path2D();
    Object.keys(S.a1).forEach(function(cid){ var G=S.a1[cid]; if(!G||!G.l) return;
      gTile(G,'_g',function(o){ o.r=G.l.map(function(fl){ return gR(cid,gVecs(fl,G.q)); }); }).r.forEach(function(r){ if(gSkip(r.k,R)) return;
        gRuns(r.v,R,false).runs.forEach(function(P){ P1.moveTo(P[0],P[1]); for(var i=2;i<P.length;i+=2) P1.lineTo(P[i],P[i+1]); }); }); });
    x.strokeStyle=as.s; x.lineWidth=as.w; x.setLineDash([3,3]); x.stroke(P1); x.setLineDash([]); }
  S.gN=[nR,nP]; }
// the route on the globe: great circles, the near side only
function gArcs(){ var g=S.ovg; g.textContent=''; var fu=S.sel!=null?unitOf(S.sel):S.ua;
  (S.tubes||[]).forEach(function(T){ var a=gVec(T.a[0],T.a[1]), b=gVec(T.b[0],T.b[1]), d='', pen=false;
    for(var i=0;i<=24;i++){ var p=gProj(gSlerp(a,b,i/24)); if(p[2]){ d+=(pen?'L':'M')+p[0].toFixed(1)+' '+p[1].toFixed(1); pen=true; } else pen=false; }
    if(!d) return; var gu=el('g',{'class':ucls(T.u)+(fu===T.u?' wp-on':'')},g); el('path',{d:d,'class':'wp-ga'+(T.k?' '+T.k:'')},gu); }); }
A.globe=function(on){ if(on==null) return !!S.globe; on=!!on&&!phone()&&!document.documentElement.classList.contains('mobile');
  if(on===!!S.globe) return S.globe; if(on&&!gInit()) return false; stop(); planeStop();
  var atWorld=!S.cur&&S.ua==null&&Math.abs(Math.log(S.k/(S.globe?worldView().k:S.kW)))<.35;
  if(on){ S.globe=1; S.root.classList.add('wp-g'); gSize(); gPaint(); }
  else { S.gv.style.display='none'; S.gf.style.display='none'; var c=eeI(S.cx,clamp(S.cy,-480,480)), f=eeF(((c[0]+180)%360+360)%360-180,c[1]); S.globe=0; S.cx=f[0]; S.cy=f[1]; S.root.classList.remove('wp-g'); }
  try{ localStorage.setItem('alto-world-globe',S.globe?'1':'0'); }catch(x){}
  apply(); labels(); if(atWorld){ var v=worldView(); fly(v.cx,v.cy,v.k); } else if(S.cl) layoutCluster(); navSync(); settleSoon(); return S.globe; };


// ── adding and removing countries by hand (edit mode; Luke 2026-10-29: "Make sure user can manually add countries", no Claude, no MCP) ──
// The edit pill's + Country opens a picker; a pick is a new card in the chosen unit (under its own card when the unit has one) standing on
// that country: two edits in one undo step, the card (`nn|`) and its place (`w|<id>|place` = {c}), which edits.py folds into
// brief.world.places, so a republish keeps it. Until then the page lays them over itself (replay below). Removing the card is the card's own
// ✕; its place goes with it.
S.hand={};
function cOf(id){ var e=document.querySelector('#node-'+(window.CSS&&CSS.escape?CSS.escape(id):id)+' .node-title'); return e?e.textContent:''; }
function ops(){ try{ return (window._altoManual&&window._altoManual.ops())||{}; }catch(x){ return {}; } }
function reUsed(){ var U={}, all=D().nodes||{}; seq().forEach(function(id){ var n=all[id]; if(n&&n.x!=null&&n.c&&U[n.c]==null) U[n.c]=n.a; });
  for(var id in all){ var n=all[id]; if(n.x!=null&&n.c&&U[n.c]==null) U[n.c]=n.a; } A.data.used=U; }
function redraw(){ if(!S.ready) return; var C=S.cl&&{id:S.cl.id,enl:S.cl.enl}; if(S.cl) closeCluster();
  reUsed(); var U=D().used||{};
  for(var cid in S.paths){ var p=S.paths[cid], u=U[cid]; p.setAttribute('class','wp-c'+(u!=null?' wp-u '+ucls(u):'')); }
  drawArcs(); [S.lPins,S.lLbl,S.lTag].forEach(function(L){ while(L.firstChild) L.removeChild(L.firstChild); }); S.pins={}; S.tags=[]; drawPins();
  mmDraw(); S.dimSig=null; dim(); if(S.G){ S.G.key=''; gPaint(); }
  if(C&&N(C.enl)&&placeOf(C.id)===C.id) openCluster(C.id,null,C.enl); else if(S.cur&&!N(S.cur)) unfocus();
  if(S.sel&&N(S.sel)) focus(N(S.sel).a,N(S.sel).c,S.sel); apply(); labels(); navSync(); }
function handPlace(id,cid){ var c=CTRY[cid]; if(!c) return false; var all=D().nodes, n=all[id];
  if(!n){ var o=(ops()['nn|'+id]||{}).v; if(!o) return false; var a=typeof o.a==='number'?o.a:/^\d+$/.test(String(o.a))?+o.a:-1, u=(D().u||[])[a]; if(!u) return false;
    n=all[id]={n:'',t:cOf(id)||o.t||c[0],a:a}; if(o.p) n.par=o.p; u.tops.push(id); u.st.push(id); S.hand[id]='new'; }
  else if(!S.hand[id]) S.hand[id]={x:n.x,y:n.y,c:n.c,pl:n.pl,k:n.k};
  n.x=c[1]; n.y=c[2]; n.c=cid; n.pl=c[0]; n.k='country'; (A.data.names=A.data.names||{})[cid]=c[0]; redraw(); return true; }
function handDrop(id){ var hd=S.hand[id], n=N(id); delete S.hand[id]; if(!n) return;
  if(hd==='new'){ cardGone(id); return; } if(hd){ n.x=hd.x; n.y=hd.y; n.c=hd.c; n.pl=hd.pl; n.k=hd.k; } redraw(); }
function cardGone(id){ var all=D().nodes; if(!all[id]) return; S.gone=S.gone||{}; S.gone[id]=all[id]; delete all[id];
  (D().u||[]).forEach(function(u){ ['tops','st'].forEach(function(f){ var i=(u[f]||[]).indexOf(id); if(i>=0) u[f].splice(i,1); }); });
  var cl=D().cl||{}; for(var s0 in cl){ var j=cl[s0].indexOf(id); if(j>=0) cl[s0].splice(j,1); }
  var was=S.cur===id||S.sel===id; if(was){ closeCluster(); S.sel=null; S.cur=null; } redraw(); if(was) unfocus(); }
function cardBack(id){ var n=S.gone&&S.gone[id]; if(!n||N(id)) return; delete S.gone[id]; D().nodes[id]=n; var u=(D().u||[])[n.a];
  if(u&&n.x!=null&&(!n.par||!N(n.par)||N(n.par).x==null||hubUnit(n.par)>=0)){ u.tops.push(id); u.st.push(id); } redraw(); }
window._altoWorldField=function(k){ var p=k.split('|'), id=p[1]; if(p.length!==3||p[2]!=='place') return null;
  return {kind:'card', sig:function(){ return null; }, get:function(){ var n=N(id); return S.hand[id]&&n?{c:n.c}:null; },
    set:function(v){ if(v&&v.c) handPlace(id,v.c); else handDrop(id); }}; };
window._altoEditHook=function(k,v){ var p=k.split('|'), id=p[1];
  if(p[0]==='nn'&&!v){ delete S.hand[id]; cardGone(id); }
  else if(p[0]==='nn'&&v){ var w=ops()['w|'+id+'|place']; if(w&&!w.done&&w.v&&!N(id)) setTimeout(function(){ handPlace(id,w.v.c); },0); }
  else if(p[0]==='nd'){ if(v) cardGone(id); else cardBack(id); } };
// a reload before the next republish: the page's own edits laid over the map (cards added, placed, removed)
function replay(){ var O=ops(), K=Object.keys(O).sort(function(a,b){ return (O[a].t||0)-(O[b].t||0); });
  K.forEach(function(k){ var o=O[k], p=k.split('|'); if(!o||o.done) return;
    if(p[0]==='w'&&p[2]==='place'&&o.v&&o.v.c){ var n=N(p[1]); if(!n||n.c!==o.v.c||S.hand[p[1]]) handPlace(p[1],o.v.c); }
    else if(p[0]==='nd'&&o.v) cardGone(p[1]);
    else if(p[0]==='nn'&&!o.v) cardGone(p[1]); }); }
A.pickCountry=function(btn){ if(!S.root||S.root.hidden) return; if(S.pick){ S.pick.remove(); S.pick=null; return; }
  var E=window._altoEdit; if(!E||!E.addCard) return;
  var P=S.pick=h('div',{'class':'wp-bar wp-pick',role:'dialog','aria-label':'Add a country'},S.root), hd=h('div',{'class':'r'},P);
  h('b',null,hd,'Add a country'); var x=h('button',{type:'button','class':'wp-btn r','aria-label':'Close'},hd,'✕');
  var r1=h('div',{'class':'r'},P), q=h('input',{type:'search',placeholder:'Search countries','aria-label':'Search countries'},r1), rg=h('select',{'aria-label':'Region'},r1);
  h('option',{value:''},rg,'All regions'); REG.forEach(function(n){ h('option',{value:n},rg,n); });
  var U=D().u||[], us=null; if(U.length>1){ var r2=h('div',{'class':'r'},P); h('span',null,r2,'In unit'); us=h('select',{'aria-label':'Unit'},r2);
    U.forEach(function(u,a){ h('option',{value:a},us,nname(ukey(a))); }); us.value=String(S.ua!=null?S.ua:S.cur&&N(S.cur)?N(S.cur).a:U.length-1); }
  var L=h('div',{'class':'l',role:'listbox'},P), used=D().used||{};
  var close=function(){ if(S.pick===P){ P.remove(); S.pick=null; } };
  var go=function(cid){ var a=us?+us.value:0, u=U[a]; close(); if(!u) return;
    var id=E.addCard(u.hub||null,a,!u.hub,{spec:{t:CTRY[cid][0]},ops:function(nid){ return [['w|'+nid+'|place',{c:cid}]]; },toast:CTRY[cid][0]+' added — ⌘Z takes it back.',edit:false});
    if(id) setTimeout(function(){ if(N(id)) A.select(id); },420); };
  var fill=function(){ while(L.firstChild) L.removeChild(L.firstChild); var t=(q.value||'').toLowerCase().trim(), want=rg.value, n=0;
    var st=function(cid){ return t&&CTRY[cid][0].toLowerCase().indexOf(t)===0?0:1; };          // (names that start with it first)
    Object.keys(CTRY).sort(function(a,b){ return st(a)-st(b)||(CTRY[a][0]<CTRY[b][0]?-1:1); }).forEach(function(cid){ var c=CTRY[cid]; if(n>=80) return;
      if(want&&c[3]!==want) return; if(t&&c[0].toLowerCase().indexOf(t)<0&&cid.toLowerCase()!==t) return; n++;
      var b=h('button',{type:'button',role:'option','data-c':cid},L); b.appendChild(document.createTextNode(c[0])); h('span',null,b,(used[cid]!=null?'in use · ':'')+c[3]);
      b.addEventListener('click',function(e){ e.stopPropagation(); go(cid); }); }); };
  q.addEventListener('input',fill); rg.addEventListener('change',fill); x.addEventListener('click',function(e){ e.stopPropagation(); close(); });
  P.addEventListener('keydown',function(e){ if(e.key==='Escape'){ e.stopPropagation(); close(); } else if(e.key==='Enter'){ var f=L.querySelector('button'); if(f){ e.preventDefault(); go(f.getAttribute('data-c')); } } });
  ['pointerdown','wheel','click'].forEach(function(t){ P.addEventListener(t,function(e){ e.stopPropagation(); },{passive:true}); });
  fill(); setTimeout(function(){ try{ q.focus(); }catch(e){} },0); };

// ── moving round the map the System's way (solar_navopt.py, adapted to the map) ──
// The levels: the whole world ('') > a unit (its own card, or '@<a>') > a stop (a card standing on a place) > the cards clustered round it.
// Back goes up a level, Next along it, and with a card enlarged the arrows (the Tour off) and 1-9 go round what is beside it: what is
// under it, else what is beside it on its own level. The Tour keeps its own arrows (its route is the Atlas's way along); O the whole world.
function ukey(a){ var u=(D().u||[])[a]; return u?(u.hub||'@'+a):''; }
function ua(h){ if(h&&h.charAt(0)==='@') return +h.slice(1); var a=hubUnit(h); return a; }
function nkids(h){ var U=D().u||[];
  if(!h) return U.map(function(u,a){ return (u.tops||[]).some(placed)||u.hub?ukey(a):null; }).filter(Boolean);
  var a=ua(h); if(a>=0) return (U[a].tops||[]).filter(function(id){ return placed(id)&&!S.out[id]; });
  var all=D().nodes||{}, o=seq().filter(function(id){ return all[id]&&all[id].par===h; });
  for(var id in all) if(all[id].par===h&&o.indexOf(id)<0) o.push(id);
  return o.filter(function(id){ return !S.out[id]; }); }
function nup(h){ if(!h||ua(h)>=0) return ''; var n=N(h); if(!n) return '';
  if(n.par&&N(n.par)) return n.par;
  var cl=D().cl||{}; for(var s in cl) if(cl[s].indexOf(h)>=0) return s;
  return ukey(n.a); }
function nsibs(h){ return nkids(nup(h)); }
function nscope(h){ var k=nkids(h); return k.length?k:nsibs(h); }
function nnext(h){ if(!h) return null; var s=nsibs(h), i=s.indexOf(h); return i>=0&&s[i+1]?s[i+1]:null; }
function nround(h,d){ var s=nscope(h), i=s.indexOf(h); if(!s.length||(s.length===1&&i===0)) return null; return i<0?s[d>0?0:s.length-1]:s[(i+d+s.length)%s.length]; }
function nname(h){ if(!h) return homeName(); var a=ua(h); if(a>=0) return dec(_wU(a+1, 'numbers')+' '+((D().acts[a]||{}).n||'')); var n=N(h); return n?dec(((n.n||'')+' '+(n.t||'')).trim()):''; }
function nhome(){ return S.cur||(S.ua!=null?ukey(S.ua):''); }
function ngo(h){ if(!h){ A.world(); return; } var a=ua(h); if(a>=0){ A.unit(a); return; } A.select(h); }
var NKEYS=[['Back','up to the place or unit it belongs to'],['Next','the next one at the same level'],['Left / Right arrows','round the ones beside the enlarged card (Tour off; on, the arrows step the Tour)'],['1 – 9','that one beside it (lit and numbered on the map)'],['O','the whole world'],['Esc','the card goes, then the whole world'],['T','the Tour on or off'],['+ / −','zoom']];
function svgI(p,d){ var s=el('svg',{viewBox:'0 0 20 20','aria-hidden':'true'},p); d.forEach(function(x){ el('path',{d:x},s); }); return s; }
function navChrome(){
  var b=S.navEl=h('div',{'class':'wp-bar wp-nav',role:'navigation','aria-label':'Where you are'},S.root);
  if(gOk()){ var sg=h('span',{'class':'wp-seg',role:'group','aria-label':'Flat map or globe'},S.rowEl);      // (in the one row on a desktop; hidden with the nav on a phone)
    S.nFlat=h('button',{type:'button','class':'wp-btn r',title:'Flat map','aria-label':'Flat map'},sg); svgI(S.nFlat,['M3 5.5 7.5 4l5 1.5L17 4v10.5L12.5 16l-5-1.5L3 16z','M7.5 4v10.5','M12.5 5.5V16']);
    S.nGlb=h('button',{type:'button','class':'wp-btn r',title:'Globe','aria-label':'Globe'},sg); svgI(S.nGlb,['M10 3a7 7 0 1 0 0 14a7 7 0 1 0 0-14z','M10 3c-2.6 2.2-2.6 11.8 0 14','M10 3c2.6 2.2 2.6 11.8 0 14','M3.4 8h13.2','M3.4 12h13.2']);
    S.nFlat.addEventListener('click',function(ev){ ev.stopPropagation(); A.globe(false); }); S.nGlb.addEventListener('click',function(ev){ ev.stopPropagation(); A.globe(true); }); }
  S.nUp=h('button',{type:'button','class':'wp-btn r wp-up'},b); svgI(S.nUp,['M8 4.5 4 8.5l4 4','M4 8.5h7a5 5 0 0 1 5 5v2']);
  S.nAt=h('button',{type:'button','class':'wp-at'},b);
  S.nNx=h('button',{type:'button','class':'wp-btn r wp-nx'},b); svgI(S.nNx,['M8 4.5 13.5 10 8 15.5']);
  S.nMp=h('button',{type:'button','class':'wp-btn r'},b); svgI(S.nMp,['M5 4.5h10a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2z','M7.5 8.5v.01','M12.5 11.5v.01','M8.5 9.4 11.5 11']);
  // Luke 2026-11-21: no "Change map…" button on the Atlas itself. The one entry lives in the page's own MENU drawer (every viewport), same action.
  var rescope=function(){ var q='?rescope='+encodeURIComponent(D().scope||'world')+'&tl='+encodeURIComponent((document.title||'').replace(/\s*[·|–-]\s*Alto\s*$/,''));
    if(window.__altoGo) window.__altoGo('index.html'+q); else A.scopePill=q; }; S.rescope=rescope;
  var db=document.getElementById('nav-drawer-body'); if(db&&!document.getElementById('drawer-changemap-btn')){ var dr=h('button',{type:'button','class':'drawer-btn pmin-word',id:'drawer-changemap-btn'},db);
    dr.innerHTML='<span class="drawer-icon"></span><span class="drawer-label">Change map…</span>';   // (the same word-only tile as its row-mates Tour and World: phone_minimal.py row())
    dr.addEventListener('click',function(ev){ ev.stopPropagation(); if(window.closeNavDrawer) window.closeNavDrawer(); rescope(); }); }
  [S.nUp,S.nAt,S.nNx].forEach(function(e){ e.addEventListener('click',function(ev){ ev.stopPropagation(); if(e.disabled) return;
    if(e===S.nAt&&!e.getAttribute('data-go')) return; ngo(e.getAttribute('data-go')||''); }); });
  S.nMp.addEventListener('click',function(ev){ ev.stopPropagation(); S.mmOn=!S.mmOn; try{ localStorage.setItem('alto-world-map',S.mmOn?'1':'0'); }catch(x){} navSync(); });
  try{ S.mmOn=localStorage.getItem('alto-world-map')!=='0'; }catch(x){ S.mmOn=true; }
  var mm=S.mmEl=h('div',{'class':'wp-bar wp-mm alto-mm',role:'group','aria-label':'Minimap: the whole world, the box is what the map shows'},S.root);
  S.mmSvg=el('svg',{viewBox:'-1010 -497 2020 994'},mm); S.mmLand=el('g',null,S.mmSvg); S.mmPins=el('g',null,S.mmSvg);
  S.mmHere=el('circle',{'class':'h',r:26},S.mmSvg); S.mmBox=el('rect',null,S.mmSvg);
  S.mmTip=h('div',{'class':'wp-bar wp-mmtip',hidden:''},S.root);
  mmInput(); mmSize(mm); }
// the minimap's size and place are the user's to set: drag its corner (size) or the map outside the box (place), both kept per viewer; a
// double-click on the corner puts it back. Otherwise it sits just above the bottom-right toggles, as wide as they are (minimap_home.py)
var MMK={h:'alto-world-map-h',at:'alto-world-map-at'};
function mmLs(k,v){ try{ if(v===undefined) return localStorage.getItem(k); if(v===null) localStorage.removeItem(k); else localStorage.setItem(k,v); }catch(x){} return null; }
function mmZ(){ return parseFloat(getComputedStyle(document.documentElement).zoom)||1; }
function mmHome(){ var mm=S.mmEl; if(!mm||phone()||!S.root||S.root.hidden||!mm.offsetParent) return; var R=window._altoMmRow&&window._altoMmRow(); if(!R) return;
  var z=mmZ(), rr=S.root.getBoundingClientRect(), st=S.root.style, ex=mm.offsetWidth-S.mmSvg.getBoundingClientRect().width/z; if(!(ex>0&&ex<60)) ex=12;
  var uh=S.mmUH||0, mh=uh||Math.max(30,((R[2]-R[0])/z-ex)/2.05), mw=uh?uh*2.05:(R[2]-R[0])/z-ex;
  var w=mw+ex, hh=mh+ex, W=rr.width/z, H=rr.height/z, at=S.mmAt, r, b;
  if(at){ r=Math.max(4,Math.min(W-w-4,at.x*(W-w))); b=Math.max(4,Math.min(H-hh-4,at.y*(H-hh))); }
  else { r=(rr.right-R[2])/z; b=(rr.bottom-R[1])/z+(window._altoMmGap||12); }
  var v={'--mh':mh.toFixed(2)+'px','--mw':mw.toFixed(2)+'px','--mmr':r.toFixed(2)+'px','--mmb':b.toFixed(2)+'px'}, ch=0;
  for(var k in v) if(st.getPropertyValue(k)!==v[k]){ st.setProperty(k,v[k]); ch=1; }
  if(mm.style.right!=='var(--mmr)'){ mm.style.right='var(--mmr)'; mm.style.bottom='var(--mmb)'; }
  if(ch){ mmBox(); if(window._altoSafeRefit) window._altoSafeRefit(); } }
function mmSize(mm){ var rz=h('i',{'class':'rz',title:'Drag to resize; double-click to put it back'},mm), d=null, v=0;
  S.mmUH=+mmLs(MMK.h)>=60?+mmLs(MMK.h):0; try{ var a=JSON.parse(mmLs(MMK.at)||'null'); S.mmAt=a&&isFinite(a.x)&&isFinite(a.y)?a:null; }catch(x){ S.mmAt=null; }
  rz.addEventListener('pointerdown',function(e){ if(e.button>0) return; e.stopPropagation(); e.preventDefault(); d=[e.clientX,e.clientY,S.mmSvg.getBoundingClientRect().height/mmZ()]; v=0; try{ rz.setPointerCapture(e.pointerId); }catch(x){} });
  rz.addEventListener('pointermove',function(e){ if(!d) return; var z=mmZ(); v=Math.round(Math.max(60,Math.min(300,(S.root.clientWidth-80)/2.05,d[2]-((e.clientY-d[1])+(e.clientX-d[0])/2.05)/2/z))); S.mmUH=v; mmHome(); });
  rz.addEventListener('pointerup',function(){ if(d&&v) mmLs(MMK.h,String(v)); d=null; });
  rz.addEventListener('dblclick',function(){ S.mmUH=0; S.mmAt=null; mmLs(MMK.h,null); mmLs(MMK.at,null); mmHome(); });
  window.addEventListener('resize',mmHome); setInterval(mmHome,250); }
function mmDraw(){ var L=S.mmLand, used=D().used||{}; while(L.firstChild) L.removeChild(L.firstChild);
  var oc=one(); if(oc){ var bb=hbox(oc), w=bb[2]-bb[0], hh=bb[3]-bb[1], m=Math.max(w,hh*2.05)*.08, W=Math.max(w,hh*2.05)+2*m, H=W/2.05;
    S.mmSvg.setAttribute('viewBox',[(bb[0]+bb[2])/2-W/2,(bb[1]+bb[3])/2-H/2,W,H].map(function(v){ return v.toFixed(1); }).join(' ')); S.mmHere.setAttribute('r',(W/80).toFixed(1)); }
  for(var cid in S.paths){ var p=S.paths[cid]; if(!p._base||(S.sts&&cid===D().scope)) continue; el('path',{d:p._base,'class':'c'+(used[cid]!=null?' u '+ucls(used[cid]):'')},L); }
  if(S.sts) S.sts.forEach(function(t){ el('path',{d:t.p.getAttribute('d'),'class':'c'+(t.p.classList.contains('wp-u')?' u '+/wu\d+/.exec(t.p.getAttribute('class'))[0]:'')},L); });   // (a one-country map: its states, tinted)
  var P=S.mmPins; while(P.firstChild) P.removeChild(P.firstChild);
  var pr=oc?(S.mmSvg.viewBox.baseVal.width/160):12; stops().forEach(function(id){ var n=N(id); if(n&&n.x!=null) el('circle',{cx:n.x,cy:n.y,r:pr.toFixed(1),'class':ucls(n.a),'data-id':id},P); }); }
function mmPt(e){ var M=S.mmSvg.getScreenCTM(); if(!M) return null; var p=S.mmSvg.createSVGPoint(); p.x=e.clientX; p.y=e.clientY; p=p.matrixTransform(M.inverse()); return [p.x,p.y]; }
function mmNear(q){ var best=null, bd=1e9; stops().forEach(function(id){ var n=N(id); if(!n||S.out[id]) return; var d=Math.hypot(n.x-q[0],n.y-q[1]); if(d<bd){ bd=d; best=id; } }); return bd<=S.mmSvg.viewBox.baseVal.width/28?best:null; }
function mmInput(){ var mm=S.mmEl, dg=null;
  mm.addEventListener('pointerdown',function(e){ if(e.button>0) return; e.stopPropagation(); var q=mmPt(e); if(!q) return; var b=visBox();
    dg={x:e.clientX,y:e.clientY,q:q,in:q[0]>b[0]&&q[0]<b[2]&&q[1]>b[1]&&q[1]<b[3],c:[S.cx,S.cy],on:0}; try{ mm.setPointerCapture(e.pointerId); }catch(x){} });
  mm.addEventListener('pointermove',function(e){ var q=mmPt(e); if(!q) return;
    if(!dg){ var t=mmNear(q); S.mmTip.hidden=!t; if(t) S.mmTip.textContent=nname(t)+(t===placeOf(nhome())?' · you are here':''); return; }
    if(!dg.on&&Math.hypot(e.clientX-dg.x,e.clientY-dg.y)<4) return; dg.on=1; S.mmTip.hidden=true;
    if(dg.in){ stop(); setView(dg.c[0]+q[0]-dg.q[0],dg.c[1]+q[1]-dg.q[1],S.k); mmBox(); return; }
    if(!dg.m){ var z=mmZ(), rr=S.root.getBoundingClientRect(), m=mm.getBoundingClientRect(); dg.m=[(rr.right-m.right)/z,(rr.bottom-m.bottom)/z,(rr.width-m.width)/z,(rr.height-m.height)/z]; }
    var z2=mmZ(), M=dg.m; S.mmAt={x:Math.max(0,Math.min(1,(M[0]-(e.clientX-dg.x)/z2)/Math.max(1,M[2]))),y:Math.max(0,Math.min(1,(M[1]-(e.clientY-dg.y)/z2)/Math.max(1,M[3])))}; mmHome(); });   // (outside the box: the map itself moves)
  var up=function(e){ if(!dg) return; var d=dg; dg=null; if(d.m&&S.mmAt) mmLs(MMK.at,JSON.stringify({x:+S.mmAt.x.toFixed(4),y:+S.mmAt.y.toFixed(4)})); if(d.on) return; var t=mmNear(d.q); if(t) A.select(t); else fly(d.q[0],d.q[1],S.k); };
  mm.addEventListener('pointerup',up); mm.addEventListener('pointercancel',function(){ dg=null; });
  mm.addEventListener('pointerleave',function(){ if(!dg) S.mmTip.hidden=true; });
  mm.addEventListener('click',function(e){ e.stopPropagation(); }); }
function mmBox(){ if(!S.mmBox||!S.mmEl.classList.contains('on')) return; var b=visBox(), r=S.mmBox; r.setAttribute('rx',0);
  if(S.globe){ var c=eeI(S.cx,clamp(S.cy,-480,480)), f=eeF(((c[0]+180)%360+360)%360-180,c[1]), rr=Math.min(GR*1.5,Math.min(S.vw,S.vh)/2/S.k);
    r.setAttribute('x',(f[0]-rr).toFixed(0)); r.setAttribute('y',(f[1]-rr).toFixed(0)); r.setAttribute('width',(2*rr).toFixed(0)); r.setAttribute('height',(2*rr).toFixed(0)); r.setAttribute('rx',rr.toFixed(0)); return; }
  var V=S.mmSvg.viewBox.baseVal, x0=Math.max(b[0],V.x), y0=Math.max(b[1],V.y), x1=Math.min(b[2],V.x+V.width), y1=Math.min(b[3],V.y+V.height), mn=V.width/250;
  r.setAttribute('x',x0.toFixed(1)); r.setAttribute('y',y0.toFixed(1)); r.setAttribute('width',Math.max(mn,x1-x0).toFixed(1)); r.setAttribute('height',Math.max(mn,y1-y0).toFixed(1)); }
// what is drawn follows where you are: the control's labels, the minimap (only while a card or a unit is enlarged), the lit and numbered places
function navSync(){ if(!S.navEl) return; var hm=nhome(), u=nup(hm), nx=nnext(hm), p=hm?nup(hm):null;
  var lab=function(e,t){ e.title=t; e.setAttribute('aria-label',t); };
  S.nUp.disabled=!hm; S.nUp.setAttribute('data-go',u); lab(S.nUp,hm?'Back to '+nname(u):'Back');
  S.nNx.disabled=!nx; S.nNx.setAttribute('data-go',nx||''); lab(S.nNx,nx?'Next: '+nname(nx):'Nothing after this one');
  if(S.nFlat){ S.nFlat.setAttribute('aria-pressed',String(!S.globe)); S.nGlb.setAttribute('aria-pressed',String(!!S.globe)); }
  S.nMp.classList.toggle('on',!!S.mmOn); S.nMp.setAttribute('aria-pressed',String(!!S.mmOn)); lab(S.nMp,S.mmOn?'Hide the minimap':'Show the minimap');
  var at=S.nAt; while(at.firstChild) at.removeChild(at.firstChild); at.setAttribute('data-go',hm);
  if(hm&&p) at.appendChild(document.createTextNode(nname(p)+' › ')); h('b',null,at,nname(hm)); lab(at,hm?'You are at '+nname(hm)+(p?', in '+nname(p):'')+' (? for the keys)':'All of '+homeName().replace(/^Whole world$/,'the world')+' (? for the keys)');
  var mmOn=!!(S.mmOn&&hm&&S.ready); S.mmEl.classList.toggle('on',mmOn); S.root.classList.toggle('wp-mmon',mmOn); if(!mmOn) S.mmTip.hidden=true; mmHome();
  var hp=placeOf(hm)||(ua(hm)>=0?null:null), hn=hp&&N(hp); if(hn){ S.mmHere.setAttribute('cx',hn.x); S.mmHere.setAttribute('cy',hn.y); S.mmHere.style.display=''; } else S.mmHere.style.display='none';
  mmBox(); hints(hm); }
function hints(hm){ var sc=hm?nscope(hm).slice(0,9):[], on={};
  sc.forEach(function(id,i){ if(id!==hm) on[id]=i+1; }); S.hint=on;
  [].forEach.call(S.root.querySelectorAll('.wp-hk'),function(e){ e.remove(); });
  [].forEach.call(S.root.querySelectorAll('.wp-hint'),function(e){ e.classList.remove('wp-hint'); });
  Object.keys(on).forEach(function(id){ var c=cardEl(id), P=S.pins[id], t=c||(P&&P.el); if(!t) return;
    if(P){ P.el.classList.add('wp-hint'); P.lbl.classList.add('wp-hint'); }
    t.classList.add('wp-hint'); h('span',{'class':'wp-hk','aria-hidden':'true'},t,String(on[id])); }); }
function cardEl(id){ var e=S.lCards.querySelector('[data-id="'+(window.CSS&&CSS.escape?CSS.escape(id):id)+'"]'); return e; }
function help(on){ if(S.helpEl){ S.helpEl.remove(); S.helpEl=null; } if(!on) return;
  var p=S.helpEl=h('div',{'class':'wp-bar wp-help',role:'dialog','aria-label':'How to move'},S.root); h('b',null,p,'How to move');
  NKEYS.forEach(function(k){ h('br',null,p); h('kbd',null,p,k[0]); p.appendChild(document.createTextNode(' '+k[1])); });
  if(S.rescope){ h('br',null,p); var cm=h('button',{type:'button','class':'wp-btn',id:'help-changemap-btn'},p,'Change map…'); cm.addEventListener('click',function(ev){ ev.stopPropagation(); help(false); S.rescope(); }); } }   // (the desktop route: a desktop Atlas has no MENU drawer; a phone's is in its drawer)
// the keys the System uses, on the map (the Tour's arrows, T, + and − stay as they were)
function navKey(e){ var k=e.key, hm=nhome();
  if(k==='?'){ if(!e.repeat) help(!S.helpEl); return true; }
  if(k==='o'||k==='O'){ if(!e.repeat){ help(false); A.world(); } return true; }
  if(/^[1-9]$/.test(k)){ if(e.repeat) return true; var to=nscope(hm)[+k-1]; if(to&&to!==hm) ngo(to); return true; }
  if(!S.tour&&hm&&(k==='ArrowLeft'||k==='ArrowRight')){ if(e.repeat) return true; var r=nround(hm,k==='ArrowRight'?1:-1); if(r) ngo(r); return true; }
  return false; }

// ── input: drag, pinch, wheel, Safari's trackpad gestures, keys ──
function bindInput(){
  var svg=S.svg, root=S.root;
  root.addEventListener('wheel',function(e){ if(e.target.closest&&e.target.closest('.wp-list,.wp-key')) return; e.preventDefault(); stop();
    var m=e.deltaMode===1?16:e.deltaMode===2?S.vh:1;
    if(e.ctrlKey){ var q=cp(e.clientX,e.clientY); zoomAt(Math.exp(clamp(-e.deltaY*m*.01,-.3,.3)),q[0],q[1]); }       // a pinch's small steps, a mouse notch at most ×1.35
    else { S.cx+=e.deltaX*m/S.k; S.cy+=e.deltaY*m/S.k; setView(S.cx,S.cy,S.k); } },{passive:false});
  var gs=1;
  root.addEventListener('gesturestart',function(e){ e.stopPropagation(); S.zt=performance.now(); if(Object.keys(S.ptr).length) return; e.preventDefault(); gs=1; },{passive:false});
  root.addEventListener('gesturechange',function(e){ e.stopPropagation(); if(Object.keys(S.ptr).length) return; e.preventDefault(); var q=e.clientX?cp(e.clientX,e.clientY):[S.vw/2,S.vh/2]; zoomAt(e.scale/gs,q[0],q[1]); gs=e.scale; },{passive:false});
  root.addEventListener('gestureend',function(e){ e.stopPropagation(); e.preventDefault(); S.zt=performance.now(); },{passive:false});      // (the engine's gestureend would enlarge a card)
  var last=null;
  var mid=function(){ var k=Object.keys(S.ptr), a=S.ptr[k[0]], b=S.ptr[k[1]]||a; return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)}; };
  // a drag pans from anywhere on the map, a pin or a name too (not from a card or a panel); it takes the pointer once it is a drag, so a
  // tap on a pin is still the pin's
  var mine=function(t){ return t===svg||!(t.closest&&t.closest('.wp-bar,.wp-list,.wp-enl,.wp-card,.wk,.key-pop,.wp-pick')); };
  root.addEventListener('pointerdown',function(e){ if(S.plane&&e.button===0&&!(e.target.closest&&e.target.closest('.wp-bar,.wp-list'))){ planeSkip(); return; }
    if(!mine(e.target)||e.button>0) return; stop(); var q=cp(e.clientX,e.clientY); S.ptr[e.pointerId]={x:q[0],y:q[1]};
    if(e.target===svg) try{ svg.setPointerCapture(e.pointerId); }catch(x){}
    S.dragged=false; S.down={x:e.clientX,y:e.clientY}; last=mid(); root.classList.add('wp-drag'); });
  root.addEventListener('pointermove',function(e){ if(!S.ptr[e.pointerId]) return; var q=cp(e.clientX,e.clientY); S.ptr[e.pointerId]={x:q[0],y:q[1]};
    if(!S.dragged&&Math.hypot(e.clientX-S.down.x,e.clientY-S.down.y)>5){ S.dragged=true; try{ root.setPointerCapture(e.pointerId); }catch(x){} }
    var m=mid(); if(last){ if(Object.keys(S.ptr).length>1&&last.d>0) zoomAt(m.d/last.d,m.x,m.y); S.cx-=(m.x-last.x)/S.k; S.cy-=(m.y-last.y)/S.k; setView(S.cx,S.cy,S.k); } last=m; });
  var up=function(e){ if(!S.ptr[e.pointerId]) return; delete S.ptr[e.pointerId]; last=Object.keys(S.ptr).length?mid():null; if(!last){ root.classList.remove('wp-drag'); if(S.dragged) setTimeout(function(){ S.dragged=false; },0); } };
  root.addEventListener('pointerup',up); root.addEventListener('pointercancel',up);
  svg.addEventListener('click',function(e){ if(S.dragged) return; if(e.target===svg||e.target.classList.contains('wp-c')&&!e.target.classList.contains('wp-u')){ if(S.cl||S.cur) unfocus(); } });
  S.gl.addEventListener('click',function(e){ if(S.dragged||!S.globe) return; var q=cp(e.clientX,e.clientY), w=gWld(q[0],q[1]), used=D().used||{};
    if(w&&window.DOMPoint) for(var c in used){ var pp=S.paths[c]; try{ if(pp&&pp.isPointInFill(new DOMPoint(w[0],w[1]))){ var f=firstIn(c); if(f){ A.select(f); return; } } }catch(x){} }
    if(S.cl||S.cur) unfocus(); });
  svg.addEventListener('dblclick',function(e){ e.preventDefault(); var q=cp(e.clientX,e.clientY), s=S.k*2, p=wld(q[0],q[1]); fly(p[0],p[1],s); });
  document.addEventListener('keydown',function(e){
    if(S.root.hidden||document.documentElement.classList.contains('detail-open')) return;
    var t=e.target, tag=t&&t.tagName; if(tag==='INPUT'||tag==='TEXTAREA'||(t&&t.isContentEditable)) return;
    if(e.metaKey||e.ctrlKey||e.altKey){ }
    else if(navKey(e)){ e.preventDefault(); }
    else if(e.key==='Escape'&&S.helpEl){ help(false); }
    else if(!S.tour&&/^Arrow/.test(e.key)){ e.preventDefault(); var st=.18*(e.shiftKey?2.5:1), dx=e.key==='ArrowLeft'?-1:e.key==='ArrowRight'?1:0, dy=e.key==='ArrowUp'?-1:e.key==='ArrowDown'?1:0;
      stop(); setView(S.cx+dx*st*S.vw/S.k,S.cy+dy*st*S.vh/S.k,S.k); }               // the Tour off: the arrows pan the map
    else if(e.key==='ArrowRight'){ e.preventDefault(); A.hop(1); }
    else if(e.key==='ArrowLeft'){ e.preventDefault(); A.hop(-1); }
    else if((e.key==='t'||e.key==='T')&&!e.metaKey&&!e.ctrlKey&&!e.altKey){ A.tourMode(!S.tour); }
    else if((e.key==='Escape'||e.key==='Enter')&&S.plane){ e.preventDefault(); planeSkip(); }
    else if(e.key==='Escape'){ if(S.cl||S.cur) unfocus(); else if(S.sel!=null) A.world(); }      // Esc shrinks the card; again, the whole world
    else if(e.key==='+'||e.key==='='){ zoomAt(1.5,S.vw/2,S.vh/2); } else if(e.key==='-'){ zoomAt(1/1.5,S.vw/2,S.vh/2); } });
  var rz=[], again=function(){ rz.forEach(clearTimeout); rz=[450,1100].map(function(ms){ return setTimeout(function(){ if(!S.root.hidden) resize(); },ms); }); };
  window.addEventListener('resize',function(){ if(!S.root.hidden) resize(); again(); });
  window.addEventListener('orientationchange',function(){ setTimeout(function(){ if(!S.root.hidden) resize(); },250); again(); });      // (Safari may report the turned size only after the event)
  // (sim1111f: Mobile Safari fires its last resize while the turned page is still scrolled up by its bars, the title bar measured off screen; the re-runs see it settled)
}
function resize(){ setTop(); var r=S.root.getBoundingClientRect(), was=S.kW; S.vw=S.root.clientWidth||r.width||window.innerWidth; S.vh=S.root.clientHeight||r.height||window.innerHeight;
  S.z=r.width&&S.root.clientWidth?r.width/S.root.clientWidth:1; S.rl=r.left; S.rt=r.top; var v=worldView(); S.kW=v.k;
  if(S.globe){ S.globe=0; S.kW=worldView().k; S.globe=1; } gSize();
  // one country (sim1111d E8): a turn of the phone, or a first landscape layout Safari settles late, refits the country (or the card the reader is on) to the new box;
  // scaling the old view by the world's ratio left the US tiny. The world map keeps its own rule.
  var H=S.hv, home=H&&S.cx===H.cx&&S.cy===H.cy&&S.k===H.k, turn=S.wasL!=null&&S.wasL!==(S.vw>S.vh); S.wasL=S.vw>S.vh;
  if(!S.inited){ S.inited=1; if(one()) v=S.hv=homeView(); S.cx=v.cx; S.cy=v.cy; S.k=v.k; }
  else if(one()&&!S.plane&&(home||turn)){ stop(); v=S.sel&&placed(S.sel)?placeView(S.sel):(S.hv=homeView()); S.cx=v.cx; S.cy=v.cy; S.k=v.k; }
  else S.k*=S.kW/was; apply(); if(S.cl) layoutCluster(); settleSoon(); }
function setTop(){ var top=0; ['title-bar','nav'].forEach(function(id){ var e=document.getElementById(id); if(!e) return; var b=e.getBoundingClientRect(); if(b.height>0&&b.height<200&&b.top<80&&b.bottom>top) top=Math.round(b.bottom); });
  S.top=top; S.root.style.setProperty('--w-top',top+'px'); }

// ── chrome ──
function chrome(){
  var root=S.root;
  var row=S.rowEl=h('div',{'class':'wp-bar wp-row',role:'group','aria-label':'Tour, flat map or globe, whole world, zoom'},root);      // (one bar on a desktop; a phone keeps the groups apart: CSS)
  var ctl=S.ctlEl=h('div',{'class':'wp-bar wp-ctl'},row);
  var tb=S.tourBtn=h('button',{type:'button','class':'wp-btn wp-tt','aria-pressed':String(S.tour),title:'Tour the route stop by stop, or turn it off to roam the world (T)'},ctl,'Tour');
  h('span',{'class':'wp-sw','aria-hidden':'true'},tb); tb.addEventListener('click',function(){ A.tourMode(!S.tour); }); root.classList.toggle('wp-free',!S.tour);
  var wb=h('button',{type:'button','class':'wp-btn',title:D().scope?'The whole of '+homeName()+' (O)':'The whole world (O)'},ctl,D().scope?'⤢ '+homeName():'⤢ World'); wb.addEventListener('click',A.world);
  var zi=h('button',{type:'button','class':'wp-btn r','aria-label':'Zoom in',title:'Zoom in (+)'},ctl,'+'); zi.addEventListener('click',function(){ zoomAt(1.6,S.vw/2,S.vh/2); });
  var zo=h('button',{type:'button','class':'wp-btn r','aria-label':'Zoom out',title:'Zoom out (−)'},ctl,'−'); zo.addEventListener('click',function(){ zoomAt(1/1.6,S.vw/2,S.vh/2); });
  var narrow=(window.innerWidth||1000)<700||document.documentElement.classList.contains('mobile');      // (the map is not measured yet; a phone on its side too)
  var key=S.keyEl=h('div',{'class':'wp-bar wp-key'+(narrow?' shut':'')},root);
  var kt=h('button',{type:'button','class':'wp-kt'},key); (D().acts||[]).forEach(function(a,i){ h('i',{'class':ucls(i),style:'width:8px;height:8px'},kt); }); kt.appendChild(document.createTextNode(' Key'));
  kt.addEventListener('click',function(){ key.classList.toggle('shut'); });
  (D().u||[]).forEach(function(u,a){ var b=h('button',{type:'button','class':'u '+ucls(a)},key); h('i',null,b); b.appendChild(document.createTextNode(_wU(a+1, 'numbers')+' '+dec((D().acts[a]||{}).n||'')+' ')); h('span',null,b,'· '+(u.reg||[]).join(', '));
    b.addEventListener('click',function(){ A.unit(a); }); });
  if(Object.keys(D().nodes||{}).some(function(id){ return N(id).r; })){ var kn=h('div',{'class':'wp-kn'},key); var s=el('svg',{viewBox:'-8 -16 16 17',width:10,height:12},kn); el('path',{d:'M0,0 c-5,-7 -8,-11 -8,-15 a8,8 0 1 1 16,0 c0,4 -3,8 -8,15z',fill:'currentColor'},s); kn.appendChild(document.createTextNode('place named in your notes')); }
  // the key is Alto's floating key toggle on desktop (key_toggle.py, as the city palace's and the horizontal timeline's): a round glass
  // button top left under the bars, the key opening beside it; a phone keeps the small key at the bottom (no room for a toggle there)
  if(!narrow&&typeof window._altoKeyToggle==='function'){ key.className='wk'; kt.remove(); var hd=document.createElement('h5'); h('span',null,hd,'Key'); h('span',null,hd,'');
    key.insertBefore(hd,key.firstChild); try{ window._altoKeyToggle(key,'alto-world-key','Key to the map'); }catch(x){} }
  var tour=S.tourEl=h('div',{'class':'wp-bar wp-tour',hidden:''},row);
  var pv=h('button',{type:'button','class':'wp-btn r','aria-label':'Previous stop',title:'Previous stop'},tour,'◀'); onTap(pv,function(){ A.hop(-1); });
  S.tPrev=h('span',{'class':'d'},tour,''); S.tCur=h('span',{'class':'c'},tour,''); S.tNext=h('span',{'class':'d'},tour,'');
  var nx=h('button',{type:'button','class':'wp-btn r','aria-label':'Next stop',title:'Next stop'},tour,'▶'); onTap(nx,function(){ A.hop(1); });
  var tx=h('button',{type:'button','class':'wp-btn r x','aria-label':'End the Tour',title:'End the Tour: roam the world freely'},tour,'✕'); tx.addEventListener('click',function(){ A.tourMode(false); });
  S.list=h('div',{'class':'wp-list',hidden:''},root);
  navChrome();
}
// a finger acts on touchend (as the phone layer's FIND does): iOS dropped the first tap's click on ◀ ▶ after a pause (sim1111d); a mouse still clicks
function onTap(b,fn){ var t0=null, tt=0;
  b.addEventListener('touchstart',function(e){ var t=e.touches&&e.touches[0]; t0=t?[t.clientX,t.clientY]:[0,0]; },{passive:true});
  b.addEventListener('touchend',function(e){ var t=e.changedTouches&&e.changedTouches[0], ok=t0&&(!t||Math.abs(t.clientX-t0[0])<10&&Math.abs(t.clientY-t0[1])<10); t0=null; if(!ok) return; if(e.cancelable) e.preventDefault(); tt=Date.now(); fn(); },{passive:false});
  b.addEventListener('touchcancel',function(){ t0=null; });
  b.addEventListener('click',function(){ if(Date.now()-tt<800) return; fn(); }); }
function unitStyle(){ var css=''; (D().acts||[]).forEach(function(a,i){ if(a.c) css+='#wpal-root .wu'+(i%12)+',.wk .wu'+(i%12)+',.wp-where-d.wu'+(i%12)+'{--u:'+String(a.c).replace(/[^#0-9a-zA-Z(),.% ]/g,'')+';}'; });
  var s=document.getElementById('wpal-units')||h('style',{id:'wpal-units'},document.head); s.textContent=css; }

A.show=function(){ if(S.root){ S.root.hidden=false; resize(); } document.documentElement.classList.add('wpal-open'); };
A.hide=function(){ giveBack(); if(S.root) S.root.hidden=true; document.documentElement.classList.remove('wpal-open'); };
A.on=on;
// a card's page hides the map (CSS) and takes its card back to the board; closing it brings the map back where the reader is — on the card
// they stepped to through the pages, if they did. Editing by hand stays on the map (Luke, 2026-10-29: "stay in the mode we are in"): the
// edit layer works on the card the map has opened (manual_edit.py reaches #wpal-root), and the map is only ever hidden by a card's page.
function watchDetail(){ var de=document.documentElement, was=de.classList.contains('detail-open');
  new MutationObserver(function(){ var o=de.classList.contains('detail-open');
    if(o&&!was){ S.reopen=S.cl?{id:S.cl.id,at:S.cl.at,enl:S.cl.enl}:null; S.f0=window._featuredNodeId; giveBack(); }
    if(!o&&was&&S.ready) back();
    was=o; }).observe(de,{attributes:true,attributeFilter:['class']}); }
// a card's page says where the card stands, under its kind (the engine writes the page afresh for every card)
function watchPage(){ var dc=document.getElementById('detail-content'); if(!dc) return;
  var put=function(){ if(window._currentDetailType!=='node') return; var id=window._currentDetailId, n=N(id), r=dc.querySelector('.detail-header .detail-role');
    if(!n||!r||dc.querySelector('.wp-where-d')) return; var d=whereLine(id,'wp-where-d '+ucls(n.a),null); if(d) r.parentNode.insertBefore(d,r.nextSibling); };
  new MutationObserver(put).observe(dc,{childList:true}); put(); }
function back(){ var f=window._featuredNodeId, R=S.reopen; S.reopen=null;
  if(f&&f!==S.f0&&N(f)&&placeOf(f)){ A.select(f,{instant:true}); return; }
  if(R) openCluster(R.id,R.at,R.enl); }
A.mount=function(data){
  if(S.root||!data||!window.fetch) return; A.data=data; PJ=data.proj==='USA'?mkUSA():data.proj?mkConic(data.proj,data.scope):null;
  var st=h('style',{id:'wpal-css'},document.head); st.textContent=WORLD_CSS; unitStyle();
  var root=S.root=h('div',{id:'wpal-root','aria-label':data.scope?'Map':'World map','class':data.scope?'wp-one':''},document.body);
  S.svg=el('svg',{'class':'wp-svg',role:'img','aria-label':'World map with the cards on their places'},root);
  S.g=el('g',null,S.svg); S.gGrat=el('g',null,S.g); S.gLand=el('g',{'class':'wp-land'},S.g); S.gA1=el('g',null,S.g); S.gArcs=el('g',{'class':'wp-arcs'},S.g);
  S.gl=h('canvas',{'class':'wp-globe','aria-hidden':'true'},root); S.gv=h('canvas',{'class':'wp-globe v','aria-hidden':'true'},root); S.gf=h('canvas',{'class':'wp-gflag','aria-hidden':'true'},root);
  S.ov=el('svg',{'class':'wp-ov'},root); S.ovg=el('g',{'class':'wp-ovg'},S.ov); S.ovRel=el('g',null,S.ov);
  S.ovRel.addEventListener('click',function(e){ var t=e.target.getAttribute&&e.target.getAttribute('data-to'); if(t){ e.stopPropagation(); A.select(t); } }); S.ovLinks=el('g',null,S.ov); S.ovChev=el('g',null,S.ov); S.ovPlane=el('g',null,S.ov);
  S.lTag=h('div',{'class':'wp-layer'},root); S.lLbl=h('div',{'class':'wp-layer'},root); S.lPins=h('div',{'class':'wp-layer'},root); S.lCards=h('div',{'class':'wp-layer'},root);
  var msg=h('div',{'class':'wp-msg'},root,'Loading the world…');
  try{ var q0=seq(); if(q0.length){ flagPreFor(q0[0],'hot'); for(var j0=3;j0>=1;j0--) flagPreFor(q0[j0%q0.length],'next'); flagAll(0); } }catch(x){}      // (the first stop's flag is on its way while the map itself loads)
  chrome(); A.show(); bindInput(); watchDetail(); watchPage();
  document.addEventListener('visibilitychange',function(){ if(S.root) S.root.classList.toggle('wp-hid',document.hidden); });
  fetchJSON(GEO.base).catch(function(){ return new Promise(function(ok){ setTimeout(ok,1200); }).then(function(){ return fetchJSON(GEO.base); }); }).then(function(G){
    msg.remove(); drawBase(G); if(PJ&&GEO.s&&GEO.s[data.scope]) fetchJSON(GEO.s[data.scope]).then(stDraw).catch(function(){}); drawArcs(); drawPins(); mmDraw(); S.ready=1; resize(); if(one()){ var hv=S.hv=homeView(); S.cx=hv.cx; S.cy=hv.cy; S.k=hv.k; apply(); } settle(); watchBoard(); dim(); navSync();
    new MutationObserver(function(){ if(S.globe&&S.G) setTimeout(function(){ gPaint(); gDraw(); },60); }).observe(document.documentElement,{attributes:true,attributeFilter:['class']});
    replay();
    try{ if(localStorage.getItem('alto-world-globe')==='1'&&!phone()) A.globe(true); }catch(x){}
    emit('ready');
  }).catch(function(){ msg.remove(); A.hide(); S.root.remove(); S.root=null; });      // no map: the page keeps its cards
};
"""


def _retro_cards() -> str:
    """Retro's look for the timeline's cards (retro.COMMON_CSS, written for the board #world) on the card the map enlarges."""
    from . import retro
    import re
    body = re.sub(r"/\*.*?\*/", "", retro.COMMON_CSS, flags=re.S)
    rows = [r.strip() for r in re.findall(r"[^{}]+\{[^{}]*\}", body) if "#world .node" in r.split("{")[0] and "phase" not in r.split("{")[0]]
    out = "\n".join(rows).replace(":where(:not(.sk-retro))", "").replace("#world .node", "#wpal-root .wp-enl .node")   # (retro.py keeps its card plates off the System's Retro poster, html.sk-retro; an Atlas has none)
    return retro._slim(retro.scoped(out, "html.alto-retro"))


def _countries() -> dict:
    """The picker's countries: {iso3: [name, x, y (its pin: the capital, as world_plan places it), region]} (the hosted renderer, not the page)."""
    from .world_geo import REGIONS, gazetteer
    from .world_plan import _country_place, _xy
    reg = {s: r for r, subs in REGIONS for s in subs}
    out = {}
    for cid, c in gazetteer()["countries"].items():
        if cid == "ATA" or not c.get("n"):
            continue
        x, y = _xy(_country_place(cid))
        out[cid] = [c["n"], round(x, 2), round(y, 2), reg.get(c.get("sub"), "")]
    return out


def _asset() -> str:
    from .world_geo import REGIONS, manifest, continent_boxes
    from .world_flags import manifest as flag_manifest
    from .key_toggle import KEY_CSS, KEY_JS
    from .minimap_home import MM_HOME_JS
    return (KEY_JS + MM_HOME_JS + "\n(function(){\nvar WORLD_CSS=" + _json.dumps(KEY_CSS + WORLD_CSS + _retro_cards()) + ";\nvar GEO=" + _json.dumps({**manifest(), "flag": flag_manifest()}, sort_keys=True)
            + ";\nvar CBOX=" + _json.dumps(continent_boxes(), sort_keys=True) + ";\nvar CTRY=" + _json.dumps(_countries(), sort_keys=True, separators=(",", ":"))
            + ";\nvar REG=" + _json.dumps([r for r, _ in REGIONS]) + ";\n" + WORLD_JS + "\n})();\n")


WORLD_ASSET = _asset()
WORLD_V = _hashlib.sha256(WORLD_ASSET.encode("utf-8")).hexdigest()[:10]
WORLD_PATH = f"/world/palace-world-{WORLD_V}.js"
# the page's loader: a synchronous request answered from the browser's cache after the first visit, run as an inline script (as the building's)
WORLD_LOADER = "\nfunction altoLoadWorld(){ " + _loader(WORLD_PATH, "AltoWorld") + " }\n"
WORLD_START = ("\n(function(){ function go(){ try{ altoLoadWorld(); if(window.AltoWorld) window.AltoWorld.mount(window._ALTO_WORLD); }catch(e){} }"
               " if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',go); else go(); })();\n")


def world_asset() -> tuple[str, str]:
    """(file name under /world/, the script) for the site."""
    return WORLD_PATH.rsplit("/", 1)[1], WORLD_ASSET


def _unit_name(s: str) -> str:
    """A unit's name without its own number ("Unit 1 — Formation" → "Formation"): the map numbers its units itself."""
    import re
    t = re.sub(r"^\s*(unit|part|section|chapter|module|week|topic)\s+[\w.]+\s*[—–:\-]\s*", "", s or "", flags=re.I)
    return t or s


def world_data(b, nodes) -> str:
    """window._ALTO_WORLD: what the hosted renderer needs from the page (the map itself is hosted, world_geo.py)."""
    from .brief import unit_nos
    from .palace import numbers, structure
    from .sanitize import js_json
    from .world_geo import gazetteer
    from .world_plan import plan
    units, floors, _of = structure(b, nodes)
    num = numbers(units, floors, None, unit_nos(b))
    p = plan(b, nodes)
    C = gazetteer()["countries"]
    out = {}
    for n in nodes:
        rec = {"n": num.get(n.id, ""), "t": n.title, "a": n.act}
        if n.parent:
            rec["par"] = n.parent
        q = p["places"].get(n.id)
        if q:
            rec.update({"x": q["x"], "y": q["y"], "c": q["c"], "pl": q["label"], "k": q["k"]})
            if q.get("r"):
                rec["r"] = 1
            if q.get("named"):
                rec["nm"] = q["named"]
        out[n.id] = rec
    data = {"v": 1, "lv": p["level"],
            "acts": [{"n": _unit_name(a.short or a.label), "c": a.color or ""} for a in b.acts],
            "u": [{"reg": u["reg"], "tops": u["tops"], "st": u["stops"], **({"hub": u["hub"]} if u.get("hub") else {})} for u in p["units"]],
            "nodes": out, "cl": p["cl"], "used": p["used"], "multi": p["multi"],
            "names": {c: C[c]["n"] for c in p["used"] if c in C}, **({"scope": p["country"], "st": p.get("st") or {}, **({"proj": p["proj"]} if p.get("proj") else {})} if p.get("country") else {})}
    return "\nwindow._ALTO_WORLD=" + js_json(data, separators=(",", ":")) + ";" + WORLD_LOADER + WORLD_START
