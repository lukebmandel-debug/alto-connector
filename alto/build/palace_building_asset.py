"""The Memory Blueprint's hosted renderer (brief.palace_view "building"): /bldg/palace-building-<hash>.js, loaded by the page (palace_assets.py).

The page holds a ~350 byte loader and the page data (`window._ALTO_BUILDING`: the plan's hash, the timeline's nodes and the room or anchor each stands
in); everything else — the blueprint, and later the first-person view — is this script plus the plan it fetches (/bldg/plan-<hash>.json,
building_schema.hosted_json). A page whose script or plan is missing (an exported single file, an old page) simply keeps its cards.
With the plan loaded there are two views only, the blueprint and the first-person walk (Luke, 2026-10-21): no switch to the card board; a card's
page opened from either returns to it (the blueprint comes back when the page's detail-open class goes, unless the walk is on and resumes itself).

The blueprint draws the plan in Alto's own language (feedback: palace style): every wall the same weight, a frosted tube with a white sheen, rounded
where it turns; a door is a gap in the tube; rooms are frosted glass, tinted by the section of the node standing in them; the nodes are numbered pills in
the section's colour. Geometry the plan is unsure of (confidence 0-1) is dashed. Floors are tabs (an "Outside" tab holds the shell, steps, terraces and
entrances). The text of a plan is only ever written with textContent.

SEAMS for later phases — everything a later module needs hangs on `window.AltoBuilding`:

  AltoBuilding.plan                the loaded plan (building_schema format), or null until `ready`
  AltoBuilding.data                the page data: {name, h, url, mode, acts: [{n, c}], nodes: {id: {n: path number, t: title, a: act index,
                                   r: room id, s: anchor id | null}}, order: [node ids]}
  AltoBuilding.ready               a Promise resolved with the plan (rejected with an Error when it cannot be had)
  AltoBuilding.load(plan)          use a plan object directly (tests, previews); mount(data) normally fetches data.url
  AltoBuilding.mount(data)         draw the blueprint over the page (the page calls this once)
  AltoBuilding.show() / hide() / toggle()   the blueprint over the page (hidden only under a card's page, the walk, or a plan that failed to load)
  AltoBuilding.selectLevel(id)     "outside" or a level id;  AltoBuilding.selectRoom(id)  select (and switch level to) a room
  AltoBuilding.enterFPV(roomId, opts)   THE FIRST-PERSON SEAM. Calls the implementation registered by registerFPV, else dispatches the DOM event
                                   'alto-building-fpv' on window (detail {room, opts}) and shows "not available yet". opts: {slot, node, from: "plan"|"link"}
  AltoBuilding.registerFPV(impl)   impl = {enter(roomId, ctx), exit()}; ctx = {plan, data, room, slot, node}. Returns nothing. The implementation is
                                   palace_building_fpv.py's hosted script, fetched from FPV_URL the first time enterFPV runs (enterFPV then returns 'loading')
  AltoBuilding.showWalker(pos)     draw where the first-person walker stood ({l, x, y, yaw, room}: the 'alto-building-fpv-exit' event's detail)
  AltoBuilding.roomOf(nodeId) -> {room, slot} | null;   AltoBuilding.nodesIn(roomId) -> [node ids]
  AltoBuilding.on(event, fn)       events: 'plan' (plan loaded), 'level', 'select', 'fpv'
  AltoBuilding.geometry            pure helpers shared with the FPV: wallSegments(wall) -> [[ [x,y],[x,y], openings-in-segment ]...], centroid(poly),
                                   bounds(plan, level)
"""
from __future__ import annotations

import hashlib as _hashlib
import json as _json

from .markers import MARKERS_CSS, MARKERS_JS
from .palace_assets import loader as _loader
from .palace_building_fpv import FPV_PATH as _FPV_PATH

# The Memory Blueprint's first-person walk ("Walk in", "Start outside", the W key) is OFF for users (Luke, 2026-11-01: "remove all FPV from memory blueprint,
# but save your work on it for the future"). Nothing is deleted: palace_building_fpv.py, its hosted /bldg/ script and its tests stay in the tree.
# To bring it back set BLUEPRINT_FPV = True and rebuild/republish the /bldg/ assets (ORG/handbooks/blueprint-fpv.md). The city and Atlas first-person views are separate code.
BLUEPRINT_FPV = False

# The "All floors" tab (every level laid out together; the All tab, the A key, selectLevel('all')) is behind a build switch, ON by default since 1.9.269 (was off; CEO brief
# bp-allfloors-fable-1114: its tags overlap in the busiest panel; the rest of the enlarge ships in 1.9.228 without it). Off: no tab, no key, no entry, on a phone
# or a desktop. Build with ALTO_BP_ALL_FLOORS=1 to turn it on (its tests run only then; none is deleted).
import os as _os
BLUEPRINT_ALL_FLOORS = _os.environ.get("ALTO_BP_ALL_FLOORS", "1") != "0"   # ON for release (Board L-1120-ALLFLOORS); ALTO_BP_ALL_FLOORS=0 builds it out

BUILDING_CSS = r"""
#bldg-root{--bl-ink:rgb(60,64,84);--bl-sheen:rgba(255,255,255,.72);--bl-glass:rgba(255,255,255,.46);--bl-glass-edge:rgba(60,64,84,.22);--bl-paper:var(--bg,#f0efea);
  --bl-muted:var(--text-dim,#6b6f85);--bl-text:var(--text,#1c1e2b);--bl-accent:var(--accent,#7c5cff);--bl-panel:var(--surface,#fff);--bl-line:var(--border,#c8c8d8);
  position:fixed;left:0;right:0;bottom:0;top:var(--bl-top,0px);z-index:30;background:var(--bl-paper);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  color:var(--bl-text);overflow:hidden;touch-action:none;user-select:none;-webkit-user-select:none;}
html.dark #bldg-root{--bl-ink:rgb(208,212,226);--bl-sheen:rgba(255,255,255,.5);--bl-glass:rgba(255,255,255,.07);--bl-glass-edge:rgba(255,255,255,.2);}
#bldg-root[hidden]{display:none;}
#bldg-root svg.bl-svg{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab;transform-origin:0 0;overflow:visible;}   /* (a gesture moves the drawn plan as one picture, see applyVB; #bldg-root clips it; its px are css px, under the page's zoom) */
#bldg-root svg.bl-svg.bl-drag{cursor:grabbing;}
#bldg-root .bl-grid{stroke:var(--bl-ink);stroke-opacity:.06;stroke-width:1;vector-effect:non-scaling-stroke;}
#bldg-root .bl-tube,#bldg-root .bl-sheen{fill:none;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke;}
#bldg-root .bl-tube{stroke:var(--bl-ink);stroke-opacity:.92;stroke-width:2.4px;}
#bldg-root .bl-sheen{stroke:var(--bl-sheen);stroke-width:.7px;}
#bldg-root .bl-tube.bl-guess{stroke-opacity:.5;stroke-dasharray:9 7;}
#bldg-root .bl-sheen.bl-guess{stroke-dasharray:9 7;stroke-opacity:.6;}
#bldg-root .bl-rail{stroke-width:2.2px;stroke-opacity:.7;}
#bldg-root .bl-sheen.bl-rail{stroke-width:.8px;}
#bldg-root .bl-win{fill:none;stroke:var(--bl-paper);stroke-width:2.2px;stroke-linecap:butt;vector-effect:non-scaling-stroke;}
#bldg-root .bl-door{fill:none;stroke:var(--bl-ink);stroke-opacity:.55;stroke-width:1.2px;stroke-linecap:round;vector-effect:non-scaling-stroke;}
#bldg-root .bl-room{fill:var(--bl-glass);stroke:var(--bl-glass-edge);stroke-width:1px;vector-effect:non-scaling-stroke;cursor:pointer;transition:fill .15s;}
#bldg-root .bl-room:hover,#bldg-root .bl-room.bl-sel{fill:color-mix(in srgb,var(--bl-accent) 16%,transparent);stroke:var(--bl-accent);stroke-width:1.6px;}
#bldg-root .bl-room.bl-tint{fill:color-mix(in srgb,var(--bl-tint) 15%,transparent);}
#bldg-root .bl-room.bl-guess{stroke-dasharray:5 4;}
#bldg-root .bl-room.bl-area{fill:color-mix(in srgb,var(--bl-area) 17%,transparent);}
#bldg-root .bl-room.bl-est{fill-opacity:.55;stroke-opacity:.7;}
#bldg-root .bl-room.bl-ov{fill:none;stroke:var(--bl-accent);stroke-width:1.4px;stroke-dasharray:2 3;}
#bldg-root .bl-room.bl-ov.bl-area{fill:color-mix(in srgb,var(--bl-area) 10%,transparent);}
#bldg-root .bl-void{fill:none;stroke:var(--bl-ink);stroke-opacity:.18;stroke-width:1px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-shell{fill:color-mix(in srgb,var(--bl-ink) 7%,transparent);stroke:var(--bl-ink);stroke-opacity:.5;stroke-width:1.4px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-terr{fill:color-mix(in srgb,var(--bl-ink) 4%,transparent);stroke:var(--bl-ink);stroke-opacity:.3;stroke-width:1px;stroke-dasharray:3 3;vector-effect:non-scaling-stroke;}
#bldg-root .bl-step{stroke:var(--bl-ink);stroke-opacity:.45;stroke-width:1px;vector-effect:non-scaling-stroke;fill:none;}
#bldg-root .bl-stair{fill:none;stroke:var(--bl-ink);stroke-opacity:.6;stroke-width:1px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-stair-fill{fill:color-mix(in srgb,var(--bl-ink) 6%,transparent);stroke:var(--bl-ink);stroke-opacity:.55;stroke-width:1px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-ghost{stroke-dasharray:3 3;opacity:.55;}
#bldg-root .bl-col{fill:var(--bl-ink);fill-opacity:.8;stroke:var(--bl-sheen);stroke-width:1px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-fix{fill:color-mix(in srgb,var(--bl-ink) 14%,transparent);stroke:var(--bl-ink);stroke-opacity:.55;stroke-width:1px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-slot{stroke:var(--bl-accent);stroke-width:3px;stroke-linecap:round;vector-effect:non-scaling-stroke;}
#bldg-root .bl-ent{fill:var(--bl-accent);fill-opacity:.9;}
#bldg-root .bl-me{fill:var(--bl-accent);stroke:#fff;stroke-width:2px;vector-effect:non-scaling-stroke;}
#bldg-root .bl-cone{fill:var(--bl-accent);fill-opacity:.22;stroke:none;}
#bldg-root .bl-walk{margin-top:8px;height:28px;font-size:12px;}
#bldg-root .bl-lab{font-size:var(--bl-fs,1px);fill:var(--bl-text);text-anchor:middle;pointer-events:none;font-weight:600;paint-order:stroke;stroke:var(--bl-paper);stroke-width:.25px;stroke-opacity:.9;stroke-linejoin:round;}
#bldg-root .bl-labplate{pointer-events:none;}
#bldg-root .bl-lab2{font-weight:400;fill:var(--bl-muted);}
#bldg-root .bl-mk{position:absolute;left:0;top:0;width:0;height:0;z-index:1;pointer-events:none;}
#bldg-root .bl-pill{position:absolute;left:0;top:0;height:22px;margin-top:-11px;padding:0 10px;box-sizing:border-box;border-radius:11px;background:var(--bl-tint,var(--bl-accent));
  border:1.2px solid rgba(255,255,255,.85);color:#fff;font-size:12px;font-weight:700;line-height:19.6px;white-space:nowrap;overflow:hidden;pointer-events:auto;cursor:pointer;will-change:transform;}
#bldg-root .bl-pill:hover{border-color:var(--bl-text);}
/* what the reader's filter hides fades, as on the Atlas (palace_world.py; chips stay a little stronger, .28: on a busy plan, dark and Retro/Holographic grounds .16 nearly vanishes, Art): its chip, its row in the card list, a room whose cards are all hidden and its name */
#bldg-root .bl-pill.bl-dim{opacity:.28;}
#bldg-root .bl-cards button.bl-dim{opacity:.35;}
#bldg-root .bl-room.bl-dim,#bldg-root .bl-lab.bl-dim,#bldg-root .bl-labplate.bl-dim{opacity:.35;}
/* All floors: a tag with no free place by its room is a small dot there; its number shows on hover, on a tap (a second tap enlarges), or once zoomed in far enough for it to fit */
#bldg-root .bl-pill.bl-dot{width:var(--bl-dot,10px) !important;height:var(--bl-dot,10px);margin-top:calc(var(--bl-dot,10px)/-2);padding:0;border-radius:50%;border-width:1px;overflow:visible;font-size:0;line-height:0;}
#bldg-root .bl-pill.bl-dot>*{display:none;}
#bldg-root .bl-pill.bl-dot.bl-badge{width:44px !important;height:44px;margin-top:-22px;padding:0;background:transparent !important;border:0 !important;box-shadow:none !important;display:flex;align-items:center;justify-content:center;overflow:visible;}   /* a room's count badge: a 44 pt hit box round a small disc (its <b>) */
#bldg-root .bl-pill.bl-dot.bl-badge>b{display:flex;align-items:center;justify-content:center;box-sizing:border-box;width:var(--bl-badge,16px);height:var(--bl-badge,16px);border-radius:50%;background:var(--bl-tint,var(--bl-accent));border:1.2px solid rgba(255,255,255,.85);font-size:10px;line-height:1;}
#bldg-root .bl-pill.bl-dot.bl-badge::before{display:none;}
#bldg-root .bl-pill.bl-dot::before{content:'';position:absolute;inset:-5px;border-radius:50%;}
#bldg-root .bl-pill.bl-dot.bl-peek{width:auto !important;min-width:32px;height:22px;margin:-11px 0 0 -11px;padding:0 10px;border-radius:11px;border-width:1.2px;font-size:12px;line-height:19.6px;text-align:center;z-index:3;box-shadow:0 2px 8px rgba(0,0,0,.35);}
#bldg-root .bl-pill.bl-dot.bl-peek>b{display:inline;}
#bldg-root .bl-pill.bl-dot.bl-peek::before{display:none;}
@media (hover:hover){#bldg-root .bl-pill.bl-dot:hover{width:auto !important;min-width:32px;height:22px;margin:-11px 0 0 -11px;padding:0 10px;border-radius:11px;border-width:1.2px;font-size:12px;line-height:19.6px;text-align:center;z-index:3;box-shadow:0 2px 8px rgba(0,0,0,.35);}
#bldg-root .bl-pill.bl-dot:hover>b{display:inline;}#bldg-root .bl-pill.bl-dot:hover::before{display:none;}}
#bldg-root .bl-pill>span{margin-left:6px;opacity:0;transition:opacity .22s ease;}
#bldg-root .bl-mk.bl-near .bl-pill.bl-t>span{opacity:1;}
#bldg-root .bl-gapfill{stroke:none;pointer-events:none;}
html.bldg-open #world{visibility:hidden !important;}
#bldg-root .bl-ui{position:absolute;z-index:2;pointer-events:auto;}
/* an enlarged card (the timeline's own, borrowed from the hidden board, as the Atlas's): over the plan beside its chip, under every bar; it grows out of its chip */
#bldg-root .bl-enl{position:absolute;left:0;top:0;z-index:2;pointer-events:auto;padding-top:30px;transition:opacity .26s cubic-bezier(.25,.2,.4,1),scale .42s cubic-bezier(.2,.75,.25,1);cursor:pointer;}
#bldg-root .bl-enl.bl-grow{opacity:0;scale:.12;transition:none;}
#bldg-root .bl-pill.bl-under,#bldg-root .bl-pill.bl-off{visibility:hidden !important;}
#bldg-root .bl-enl.bl-out{opacity:0;scale:.5;pointer-events:none;transition:opacity .18s ease-in,scale .18s ease-in;}
#bldg-root .bl-enl > .node{position:relative !important;left:auto !important;top:auto !important;right:auto !important;bottom:auto !important;transform:none !important;translate:none !important;scale:none !important;
  rotate:none !important;margin:0 !important;opacity:1 !important;visibility:visible !important;display:block !important;animation:none !important;}
#bldg-root .bl-enl > .node > .node-card{position:relative !important;left:auto !important;top:auto !important;transform:none !important;scale:none !important;margin:0 !important;animation:none !important;opacity:1 !important;
  box-sizing:border-box;background:var(--surface,#fff);box-shadow:0 16px 44px rgba(20,24,40,.22);}
#bldg-root .bl-enl > .node > .node-unit{position:absolute !important;left:2px !important;top:-24px !important;margin:0 !important;}
#bldg-root .bl-enl .node-card.alto-sf{overflow-x:hidden !important;overflow-y:auto !important;overscroll-behavior:contain;}
#bldg-root .bl-enlx{position:absolute;right:0;top:0;width:26px;height:26px;border-radius:13px;border:1px solid var(--bl-glass-edge);background:var(--bl-panel);color:var(--bl-text);display:flex;align-items:center;justify-content:center;
  padding:0;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.12);}
#bldg-root .bl-enlx svg{width:14px;height:14px;}
html.mobile #bldg-root .bl-enlx{width:32px;height:32px;border-radius:16px;}
html.mobile #bldg-root .bl-enl{padding-top:38px;}
/* B14 (phone audit 2026-11-26): the card's Part label stands on its own backing, in one row with the close button, never loose over the plan */
html.mobile #bldg-root .bl-enl > .node > .node-unit{top:-38px !important;right:auto !important;width:auto !important;height:32px;box-sizing:border-box;display:block !important;line-height:30px;padding:0 12px !important;border-radius:16px;background:var(--bl-panel);border:1px solid var(--bl-glass-edge);max-width:calc(100% - 44px);overflow:hidden;white-space:nowrap;text-overflow:ellipsis;}
@media (prefers-reduced-motion: reduce){#bldg-root .bl-enl{transition:opacity .15s linear;}#bldg-root .bl-enl.bl-grow{scale:1;}}
#bldg-root .bl-tabs{top:14px;right:14px;display:flex;flex-direction:column-reverse;gap:6px;}
/* a phone: the plan's name and floor tabs start below the phone design's MAP, Search and MENU (phone.py, 2026-10-23) */
html.mobile #bldg-root :is(.bl-head,.bl-tabs){top:112px;}
html.mobile #bldg-root .bl-tabs{gap:2px;}html.mobile #bldg-root .bl-tab{height:44px;min-width:44px;}   /* 44pt targets (1.9.269) */
@media (max-height:480px){html.pmin.bldg-open.mobile #bldg-root .bl-tabs,html.mobile #bldg-root .bl-tabs{top:6px !important;gap:0;}}   /* a turned phone: six 44pt tabs in one column, up from the menu button */
#bldg-root .bl-tab,#bldg-root .bl-btn{font:inherit;font-size:13px;min-width:38px;height:34px;padding:0 12px;border-radius:17px;border:1px solid var(--bl-line);background:color-mix(in srgb,var(--bl-panel) 82%,transparent);
  color:var(--bl-text);cursor:pointer;backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);transition:border-color .15s,color .15s;}
#bldg-root .bl-tab:hover,#bldg-root .bl-btn:hover{border-color:var(--bl-accent);}
#bldg-root .bl-tab.on{border-color:var(--bl-accent);color:var(--bl-accent);font-weight:600;}
#bldg-root .bl-zoom{right:14px;bottom:58px;display:flex;flex-direction:column;gap:6px;}
#bldg-root .bl-zoom .bl-btn{padding:0;width:34px;font-size:17px;line-height:1;}
#bldg-root .bl-head{left:14px;top:14px;max-width:min(360px,calc(100% - 140px));padding:10px 14px;border-radius:14px;border:1px solid var(--bl-line);
  background:color-mix(in srgb,var(--bl-panel) 82%,transparent);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);}
#bldg-root .bl-kind{font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--bl-accent);margin-bottom:3px;}
#bldg-root .bl-hbar{display:flex;align-items:center;gap:2px;}
#bldg-root .bl-hbar .bl-kind{flex:1;min-width:0;margin-bottom:0;}
#bldg-root .bl-hb{flex:none;display:flex;align-items:center;justify-content:center;box-sizing:border-box;min-width:44px;height:44px;padding:0;margin:-10px 0;border:0;border-radius:12px;background:transparent;color:var(--bl-muted);font:inherit;cursor:pointer;}
#bldg-root .bl-hb:hover{color:var(--bl-text);}
#bldg-root .bl-grip{margin-left:-14px;margin-right:-4px;cursor:grab;touch-action:none;}
#bldg-root .bl-hdrag .bl-grip{cursor:grabbing;}
#bldg-root .bl-hmin{margin-right:-14px;}
#bldg-root .bl-hmn{display:none;font-size:13px;font-weight:650;color:var(--bl-text);max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;padding-left:2px;}
#bldg-root .bl-hmin svg{transition:transform .18s ease;}
#bldg-root .bl-head.bl-min{padding:6px 14px 6px 10px;border-radius:24px;max-width:min(260px,calc(100% - 28px));}
#bldg-root .bl-head.bl-min>:not(.bl-hbar){display:none !important;}
#bldg-root .bl-head.bl-min .bl-kind{display:none;}
#bldg-root .bl-head.bl-min .bl-hmn{display:block;}
#bldg-root .bl-head.bl-min .bl-hmin{padding:0 4px 0 2px;margin-right:-8px;}
#bldg-root .bl-head.bl-min .bl-hmin svg{transform:rotate(180deg);}
#bldg-root .bl-head.bl-hdrag{box-shadow:0 8px 28px rgba(0,0,0,.28);}
#bldg-root .bl-head :is(.bl-hb):focus-visible{outline:2px solid var(--bl-accent);outline-offset:-2px;}
#bldg-root .bl-head h2{margin:0;font-size:15px;font-weight:650;}
#bldg-root .bl-head p{margin:3px 0 0;font-size:12px;color:var(--bl-muted);line-height:1.4;}
#bldg-root .bl-info{left:14px;bottom:58px;width:min(340px,calc(100% - 28px));max-height:46%;overflow:auto;padding:12px 14px;border-radius:14px;border:1px solid var(--bl-line);
  background:var(--bl-panel);user-select:text;-webkit-user-select:text;}
#bldg-root .bl-info[hidden]{display:none;}
#bldg-root .bl-info h3{margin:0 0 2px;font-size:14px;}
#bldg-root .bl-info .bl-sub{font-size:12px;color:var(--bl-muted);margin-bottom:8px;}
#bldg-root .bl-info a{color:var(--bl-accent);cursor:pointer;text-decoration:none;}
#bldg-root .bl-info a:hover{text-decoration:underline;}
#bldg-root .bl-info li{margin:3px 0;font-size:13px;list-style:none;}
#bldg-root .bl-info ul{margin:6px 0 8px;padding:0;}
#bldg-root .bl-go{font:inherit;font-size:13px;height:32px;padding:0 14px;border-radius:16px;border:1px solid var(--bl-accent);background:var(--bl-accent);color:#fff;cursor:pointer;}
#bldg-root .bl-note{font-size:12px;color:var(--bl-muted);margin-top:6px;}
/* On a phone the runway under the screen (what Safari shows under its toolbar) carries the plan's foot on: the root casts its own paper 140px down (a shadow takes no
   room, so nothing moves), in the credit row's colour where there is one (mobile 1129 item 5b) */
html.rw #bldg-root{box-shadow:0 140px 0 0 var(--bl-paper);}
html.rw #bldg-root:has(.bl-foot){box-shadow:0 140px 0 0 var(--bl-panel);}
#bldg-root .bl-msg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;padding:30px;font-size:14px;color:var(--bl-muted);pointer-events:none;}
#bldg-root .bl-foot{left:0;right:0;bottom:0;z-index:3;text-align:center;font-size:10px;line-height:12px;color:var(--bl-muted);padding:3px 10px 4px;background:var(--bl-panel);overflow:hidden;max-height:28px;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;cursor:pointer;}
#bldg-root .bl-foot:hover{color:var(--bl-text);}
#bldg-root .bl-credits{left:14px;right:14px;bottom:22px;max-width:640px;max-height:62%;overflow:auto;padding:12px 14px;border-radius:14px;border:1px solid var(--bl-line);font-size:12px;line-height:1.45;
  background:var(--bl-panel);user-select:text;-webkit-user-select:text;}
#bldg-root .bl-credits[hidden]{display:none;}
#bldg-root .bl-credits h3{margin:8px 0 4px;font-size:12px;} #bldg-root .bl-credits h3:first-child{margin-top:0;}
#bldg-root .bl-credits p{margin:3px 0;} #bldg-root .bl-key{display:flex;align-items:center;gap:7px;margin:2px 0;}
#bldg-root .bl-key i{display:inline-block;width:11px;height:11px;border-radius:3px;flex:none;}
/* ── B "One dock" (Luke 2026-10-29: B; "the bar at the top of the screen" goes; Art's sheet, bench-art-1). On a computer (and any window, 360 wide up) the controls are one glass capsule at the bottom centre,
   the name a chip under the clef, the room a card above the dock, the key and the card list sheets above it too. A phone (html.mobile or html.pmin) keeps the v1.9.152 layout until Luke has seen the dock on it:
   the dock there is display:contents, so its tabs and zoom sit where they always sat, and the dock-only things are hidden. The plan runs to the top edge (no band: --bl-top stays 0) and never
   hides under the dock at rest: fit() stops above it and a room picked is brought clear of it (and of the card). */
#bldg-root .bl-dock{display:contents;}
#bldg-root .bl-dk,#bldg-root .bl-sep,#bldg-root .bl-x,#bldg-root .bl-cards{display:none;}
html:is(.mobile,.pmin) #bldg-root .bl-cards{display:none !important;}
/* B9 (phone audit 2026-11-26): the Key and credits sheet has its close button on a phone too (44pt, held at the top while the sheet scrolls); footClear() keeps the line and the sheet off the page's FIND and MENU */
html:is(.mobile,.pmin) #bldg-root .bl-credits .bl-x{display:flex;position:sticky;top:0;float:right;margin:-8px -8px 0 8px;width:44px;height:44px;padding:0;align-items:center;justify-content:center;border-radius:22px;border:0;background:var(--bl-panel);color:var(--bl-text);cursor:pointer;z-index:1;}
html:is(.mobile,.pmin) #bldg-root .bl-credits .bl-x svg{width:18px;height:18px;}
#bldg-root .bl-vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;}
html:not(.mobile):not(.pmin) #bldg-root .bl-zo{order:1;} html:not(.mobile):not(.pmin) #bldg-root .bl-fit{order:2;} html:not(.mobile):not(.pmin) #bldg-root .bl-zi{order:3;}
html.bl-lift.bldg-open :is(#mode-toggle,#info-btn,#search-btn,#edit-toggle,#alto-edit-pill){translate:0 calc(-1 * var(--bl-lift,46px));}
html.bl-lift-l.bldg-open #account-btn{translate:0 calc(-1 * var(--bl-lift-a,var(--bl-lift,46px)));}
html:not(.mobile):not(.pmin) #bldg-root,html.bl-dock-phone #bldg-root{top:0 !important;--bl-dock-h:50px;}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock,html.bl-dock-phone #bldg-root .bl-dock{display:flex;position:absolute;z-index:4;left:50%;transform:translateX(-50%);bottom:calc(16px + env(safe-area-inset-bottom,0px));
  align-items:center;gap:4px;padding:6px 8px;border-radius:999px;border:1px solid var(--bl-line);max-width:calc(100% - 24px);box-sizing:border-box;pointer-events:auto;
  background:color-mix(in srgb,var(--bl-panel) 88%,transparent);backdrop-filter:blur(14px) saturate(160%);-webkit-backdrop-filter:blur(14px) saturate(160%);box-shadow:0 8px 28px rgba(20,24,48,.16);}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock>.bl-ui,html.bl-dock-phone #bldg-root .bl-dock>.bl-ui{position:static;display:flex;flex-direction:row;gap:4px;inset:auto;transform:none;}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-tabs,html.bl-dock-phone #bldg-root .bl-dock .bl-tabs{flex-direction:row;}
html:not(.mobile):not(.pmin) #bldg-root .bl-dk,html.bl-dock-phone #bldg-root .bl-dk{display:inline-flex;}
html:not(.mobile):not(.pmin) #bldg-root .bl-sep,html.bl-dock-phone #bldg-root .bl-sep{display:block;width:0;height:22px;margin:0 4px;border-left:1px solid var(--bl-line);flex:none;}   /* a border, not a 1px-wide box: on the scaled plan a bare 1px box rounds to nothing in WebKit, and a border never does (R5, All floors) */
html:not(.mobile):not(.pmin) #bldg-root .bl-dock :is(.bl-tab,.bl-btn,.bl-go),html.bl-dock-phone #bldg-root .bl-dock :is(.bl-tab,.bl-btn,.bl-go){height:36px;min-width:36px;padding:0 10px;border-radius:18px;
  display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid transparent;background:transparent;color:var(--bl-text);font-size:14px;font-weight:600;margin:0;}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-zoom .bl-btn{width:36px;padding:0;}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock :is(.bl-tab,.bl-btn):hover{border-color:var(--bl-line);background:color-mix(in srgb,var(--bl-text) 6%,transparent);}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-tab.on,html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-btn.on{background:var(--bl-accent);color:#fff;border-color:var(--bl-accent);}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-go{background:var(--bl-accent);color:#fff;border-color:var(--bl-accent);margin-left:2px;}
@media (max-width:560px){
  html:not(.mobile):not(.pmin) #bldg-root .bl-dock{flex-wrap:wrap;justify-content:center;width:calc(100% - 24px);border-radius:26px;row-gap:2px;}
  html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-go span{display:none;}
  html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-sep{display:none;}
}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-go.bl-alt{background:transparent;color:var(--bl-accent);}
#bldg-root .bl-dock svg{display:block;flex:none;}
#bldg-root :is(.bl-dock,.bl-cards,.bl-credits,.bl-info,.bl-head) :focus-visible{outline:2px solid var(--bl-accent);outline-offset:2px;}
html:not(.mobile):not(.pmin) #bldg-root .bl-head{left:var(--bl-acct,71.5px);top:auto;bottom:var(--alto-row-b,24px);max-width:min(380px,calc(100% - 28px));padding:7px 14px 8px;border-radius:16px;}   /* (Luke, 2026-11-20: bottom-left by default, beside the account avatar on the foot line; a saved or dragged spot still wins) */
html:not(.mobile):not(.pmin) #bldg-root .bl-head :is(p,.bl-walk){display:none !important;}
html:not(.mobile):not(.pmin) #bldg-root .bl-head h2{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
html:not(.mobile):not(.pmin) #bldg-root .bl-kind{font-size:10px;margin-bottom:1px;}
html:not(.mobile):not(.pmin) #bldg-root :is(.bl-info,.bl-credits,.bl-cards){left:50%;right:auto;transform:translateX(-50%);bottom:calc(var(--bl-dock-h,50px) + 28px);width:min(440px,calc(100% - 28px));max-width:none;box-sizing:border-box;}
html:not(.mobile):not(.pmin) #bldg-root .bl-info{max-height:min(40%,320px);padding-right:34px;}
html:not(.mobile):not(.pmin) #bldg-root :is(.bl-credits,.bl-cards){max-height:min(56%,460px);}
html:not(.mobile):not(.pmin) #bldg-root .bl-cards:not([hidden]){display:block;position:absolute;z-index:3;overflow:auto;padding:12px 14px;border-radius:14px;border:1px solid var(--bl-line);pointer-events:auto;
  background:color-mix(in srgb,var(--bl-panel) 94%,transparent);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);}
html:not(.mobile):not(.pmin) #bldg-root .bl-x{display:flex;position:absolute;top:6px;right:6px;width:28px;height:28px;padding:0;align-items:center;justify-content:center;border-radius:14px;border:0;background:transparent;color:var(--bl-muted);cursor:pointer;}
html:not(.mobile):not(.pmin) #bldg-root .bl-x:hover{color:var(--bl-text);background:color-mix(in srgb,var(--bl-text) 8%,transparent);}
html:not(.mobile):not(.pmin) #bldg-root .bl-foot{display:none;}
#bldg-root .bl-cards h3,#bldg-root .bl-credits h3{margin:0 0 6px;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--bl-muted);}
#bldg-root .bl-cards button{display:flex;align-items:center;gap:10px;width:100%;text-align:left;border:0;background:none;color:var(--bl-text);font:inherit;font-size:14px;padding:6px 6px;border-radius:9px;cursor:pointer;}
#bldg-root .bl-cards button:hover{background:color-mix(in srgb,var(--bl-text) 7%,transparent);}
#bldg-root .bl-cards button b{flex:none;min-width:38px;text-align:center;padding:2px 8px;border-radius:11px;background:var(--bl-tint,var(--bl-accent));color:#fff;font-size:12px;font-weight:700;}
#bldg-root .bl-cr{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;cursor:pointer;}
#bldg-root .bl-cr.open{display:block;-webkit-line-clamp:unset;}
@media (max-width:640px){html:not(.mobile):not(.pmin) #bldg-root :is(.bl-zo,.bl-zi),html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-go span{display:none;}}
html:not(.mobile):not(.pmin) #bldg-root .bl-dock .bl-go span{margin-right:2px;}
#bldg-root .bl-dock .bl-go{white-space:nowrap;flex:none;}   /* (Art 2026-10-30: "Walk in" stays on one line, it wrapped at 768) */
@media print{#bldg-root{display:none !important;}}
@media (max-width:700px){#bldg-root .bl-head{max-width:calc(100% - 128px);}#bldg-root .bl-info{bottom:62px;}}
/* All floors: a rounded plate per floor, its name (tap to open it) and, under a filter, how many of its cards are lit; a floor with none lit fades back */
#bldg-root .bl-cellbg{fill:var(--bl-panel);fill-opacity:.8;stroke:var(--bl-line);stroke-width:1;vector-effect:non-scaling-stroke;}
#bldg-root .bl-celltitle{fill:var(--bl-muted);font-weight:800;letter-spacing:.1em;cursor:pointer;pointer-events:all !important;}
#bldg-root .bl-cellbg{pointer-events:none;}
#bldg-root .bl-celltitle:hover{fill:var(--bl-accent);}
#bldg-root .bl-lit{display:none;} #bldg-root .bl-cell.bl-filtering .bl-lit{display:inline;}
#bldg-root .bl-lit rect{fill:var(--bl-accent);} #bldg-root .bl-lit text{fill:#fff;font-weight:700;text-anchor:middle;}
#bldg-root .bl-cell.bl-zero .bl-lit{opacity:.35;}
#bldg-root .bl-cellfade{opacity:.55;}
"""

_UNUSED_ICON = ('<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="vertical-align:-2px;margin-right:5px">'
                   '<path d="M3 9.5 12 4l9 5.5"/><path d="M5.5 10.5v7.5M9.5 10.5v7.5M14.5 10.5v7.5M18.5 10.5v7.5"/><path d="M3 20.5h18"/></svg>')

BUILDING_JS = r"""
(function(){
if(window.AltoBuilding) return;
var NS='http://www.w3.org/2000/svg';
var MUSEUM_ICON='<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="vertical-align:-2px;margin-right:5px"><path d="M3 9.5 12 4l9 5.5"/><path d="M5.5 10.5v7.5M9.5 10.5v7.5M14.5 10.5v7.5M18.5 10.5v7.5"/><path d="M3 20.5h18"/></svg>';
var A={version:1, plan:null, data:null, ready:null, geometry:{}}, ev={}, fpvImpl=null;
var SV='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
var IC={ out:SV+'<path d="M3 21h18"/><path d="M5 21V9l7-5 7 5v12"/><path d="M10 21v-5h4v5"/></svg>', fit:SV+'<path d="M4 9V5a1 1 0 0 1 1-1h4M15 4h4a1 1 0 0 1 1 1v4M20 15v4a1 1 0 0 1-1 1h-4M9 20H5a1 1 0 0 1-1-1v-4"/></svg>',
  plus:SV+'<path d="M12 5v14M5 12h14"/></svg>', minus:SV+'<path d="M5 12h14"/></svg>', list:SV+'<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4.5 6h.01M4.5 12h.01M4.5 18h.01" stroke-width="3"/></svg>',
  key:SV+'<circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5h.01" stroke-width="3"/></svg>', walk:SV+'<path d="M13 4h5a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-5"/><path d="M4 12h10"/><path d="m10 8 4 4-4 4"/></svg>',
  x:SV+'<path d="M6 6l12 12M18 6 6 18"/></svg>' };
var S={root:null, svg:null, view:null, geo:null, rot:0, axis:null, level:'outside', sel:null, vb:null, home:null, info:null, tabs:null, head:null, msg:null, mo:null, nodesByRoom:{}, drag:null, pts:{}};

function on(e,f){ (ev[e]=ev[e]||[]).push(f); }
function emit(e,d){ (ev[e]||[]).slice().forEach(function(f){ try{ f(d); }catch(x){} }); }
A.on=on;
function el(t,a,p){ var n=document.createElementNS(NS,t); if(a) for(var k in a) n.setAttribute(k,a[k]); if(p) p.appendChild(n); return n; }
function h(t,a,p,txt){ var n=document.createElement(t); if(a) for(var k in a) n.setAttribute(k,a[k]); if(txt!=null) n.textContent=txt; if(p) p.appendChild(n); return n; }
function dec(s){ var t=document.createElement('textarea'); t.innerHTML=s==null?'':String(s); return t.value; }
function f2(v){ return Math.round(v*100)/100; }
// plan metres (x east, y north) -> svg (y flipped); the drawing group is then turned by S.rot degrees (orient), and V() gives a point's place after the turn
function P(p){ return f2(p[0])+','+f2(-p[1]); }
function V(p){ var X=p[0], Y=-p[1], a=S.rot*Math.PI/180, c=Math.cos(a), s=Math.sin(a); return [X*c-Y*s, X*s+Y*c]; }
/* the blueprint is turned so the main entrance faces the viewer (bottom of the screen): a symmetrical front then lies level, its wings
   spread left and right, its axis upright; S.axis is that axis on screen, used to centre the view. Labels and chips stay upright (drawn unturned at V()). */
function orient(plan){
  S.rot=0; S.axis=null;
  var ens=(plan.en||[]).filter(function(e){ return e.k==='main'&&e.fc!=null&&e.p; }), sp=plan.sp;
  var en=(sp&&ens.filter(function(e){ return e.l===sp.l; })[0])||ens[0]; if(!en) return;
  S.rot=((90+en.fc)%360+360)%360; S.axis=V(en.p)[0];
}
/* All floors (Art, alto-art 2026-11-01): every level laid out together, the top floor first, 2 by 2 on a desktop (1 by n on a phone); each cell carries its own plan, its name and,
   under a filter, how many of its cards are lit. */
function gridOf(){ var lv=(A.plan.lv||[]).slice().sort(function(a,b){ return b.e-a.e; }), b0=null, n=lv.length, cols=1, rows, best=0;
  lv.forEach(function(l){ var q=screenBounds(l.id); b0=b0?[Math.min(b0[0],q[0]),Math.min(b0[1],q[1]),Math.max(b0[2],q[2]),Math.max(b0[3],q[3])]:q.slice(); });   // (a cell is as large as the floors themselves, not the grounds)
  b0=b0||screenBounds('outside');
  var cw=b0[2]-b0[0], ch=b0[3]-b0[1], fs=Math.max(.4,Math.min(.9,Math.sqrt(A.plan._area||200)/30)), th=fs*4.4, pad=fs*1.4, gap=Math.max(cw,ch)*.03+pad, off={}, sb=allBox();
  for(var pass=0;pass<2;pass++){ best=0;
    if(!isDesk()){ cols=1; best=sb.w/(cw+2*pad); }   // a phone: ONE column of full-width floors, the page scrolls down (Board 2026-11-20: rooms twice the size)
    else for(var c=1;c<=n;c++){ var rw=Math.ceil(n/c), k=Math.min(sb.w/(c*(cw+2*pad)+(c-1)*gap), sb.h/(rw*(ch+th+2*pad)+(rw-1)*gap)); if(k>best*1.001){ best=k; cols=c; } }   // (the columns that draw the floors largest in the safe box)
    th=Math.max(th,20/best); }                                                      // (a floor's name is never smaller than about 11 px at the fit)
  rows=Math.ceil(n/cols);
  lv.forEach(function(l,i){ off[l.id]=[(i%cols)*(cw+2*pad+gap), Math.floor(i/cols)*(ch+th+2*pad+gap)]; });
  var x0=b0[0]-pad, y0=b0[1]-th-pad;
  return {lv:lv, cols:cols, rows:rows, b0:b0, cw:cw, ch:ch, fs:fs, th:th, pad:pad, gap:gap, off:off, box:[x0, y0, x0+cols*(cw+2*pad)+(cols-1)*gap, y0+rows*(ch+th+2*pad)+(rows-1)*gap]}; }
/* All floors fills the measured safe box (the enlarge's: window._altoSafeBox, or the phone's measure of the same bars), in the root's px */
function allBox(){ var r=S.root.getBoundingClientRect(), M=12, B=[M,M,r.width-M,r.height-M], area=function(q){ return Math.max(0,q[2]-q[0])*Math.max(0,q[3]-q[1]); };
  // Round 2 (CEO, 2026-11-20): the floor grid keeps clear of every bar (the page's title, the name card wherever it stands, the dock, the side rail), 12 px off each:
  // for each bar over the box, the one cut (above, below, left of or right of it) that leaves the most room
  var els=chromeEls(), tb=document.getElementById('title-bar'); if(tb&&els.indexOf(tb)<0){ var tq=tb.getBoundingClientRect(), tcs=getComputedStyle(tb); if(tq.width>1&&tq.height>1&&tcs.display!=='none'&&tcs.visibility!=='hidden'&&tq.width*tq.height<.4*innerWidth*innerHeight) els.push(tb); }   // (the page's title pill)
  els.forEach(function(c){ var q=c.getBoundingClientRect(), x0=q.left-r.left, y0=q.top-r.top, x1=q.right-r.left, y1=q.bottom-r.top;
    if(x1<=B[0]||x0>=B[2]||y1<=B[1]||y0>=B[3]) return;
    var cuts=[[B[0],y1+M,B[2],B[3]],[B[0],B[1],B[2],y0-M],[x1+M,B[1],B[2],B[3]],[B[0],B[1],x0-M,B[3]]], best=null; cuts.forEach(function(k){ if(!best||area(k)>area(best)) best=k; }); B=best; });
  if(B[2]-B[0]<r.width*.3||B[3]-B[1]<r.height*.3) B=[8,8,r.width-8,r.height-8];
  return {l:B[0],t:B[1],r:B[2],b:B[3],w:Math.max(1,B[2]-B[0]),h:Math.max(1,B[3]-B[1])}; }
A.allBox=function(){ return allBox(); };   // tests
A.roomPolys=function(){ var t=scr(), Z=pageZ(), rr=S.root.getBoundingClientRect(), go, out=[], seen={};   // tests: each room of the All floors view with its cards and its polygon, in screen px
  (S.chips||[]).forEach(function(p){ var r=p._r; if(!r) return; var o=seen[r.id]; if(!o){ go=S.grid&&S.grid.off[r.l]||[0,0]; o=seen[r.id]={id:r.id,n:0,ids:[],poly:r.p.map(function(pt){ var q=V(pt); return [rr.left+((q[0]+go[0])*t.s+t.x)*Z,rr.top+((q[1]+go[1])*t.s+t.y)*Z]; })}; out.push(o); } o.n++; o.ids.push(p._n.id); });
  return out; };
function drawAll(g){ var G=S.grid=gridOf(); S.labelSets=[]; var cells=el('g',{},g), tops;
  G.lv.forEach(function(l){ var o=G.off[l.id], x=G.b0[0]-G.pad+o[0], y=G.b0[1]-G.th-G.pad+o[1];
    el('rect',{x:f2(x),y:f2(y),width:f2(G.cw+2*G.pad),height:f2(G.ch+G.th+2*G.pad),rx:f2(G.fs*1.6),'class':'bl-cellbg','data-fade':l.id},cells); });
  G.lv.forEach(function(l){ var o=G.off[l.id]; var lg=el('g',{transform:'translate('+f2(o[0])+','+f2(o[1])+')'+(S.rot?' rotate('+f2(S.rot)+')':''),'data-fade':l.id},g); drawLevel(lg,l.id,o); });
  tops=el('g',{},g);
  G.lv.forEach(function(l){ var o=G.off[l.id], c=el('g',{'class':'bl-cell','data-level':l.id},tops), tx=G.b0[0]+o[0], ty=G.b0[1]-G.th*.36+o[1];
    var t=el('text',{x:f2(tx),y:f2(ty),'class':'bl-celltitle'},c); t.style.fontSize=f2(G.th*.55)+'px'; t.textContent='LEVEL '+dec(l.lb||l.n); t.addEventListener('click',function(e){ if(S.moved) return; e.stopPropagation(); lvPick(l.id); });
    var pw=G.th*2.7, ph=G.th*.62, lx=G.b0[2]+o[0]-pw, ly=G.b0[1]-G.th*.9+o[1], lit=el('g',{'class':'bl-lit'},c);
    el('rect',{x:f2(lx),y:f2(ly),width:f2(pw),height:f2(ph),rx:f2(ph/2)},lit); var lt=el('text',{x:f2(lx+pw/2),y:f2(ly+ph*.7),'class':'bl-litt'},lit); lt.style.fontSize=f2(G.th*.34)+'px'; });
  labels(); }
function screenBounds(lv){ // the level's extent on screen, widened to sit even about the entrance axis when the building is (nearly) symmetrical
  if(lv==='all') return gridOf().box;
  var b=A.geometry.bounds(A.plan,lv==='outside'?null:lv)||A.geometry.bounds(A.plan,null)||[0,0,10,10];
  var q=[[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]]].map(V), xs=q.map(function(p){ return p[0]; }), ys=q.map(function(p){ return p[1]; });
  var x0=Math.min.apply(null,xs), x1=Math.max.apply(null,xs), y0=Math.min.apply(null,ys), y1=Math.max.apply(null,ys);
  if(S.axis!=null){ var hw=Math.max(S.axis-x0,x1-S.axis); if(2*hw<=(x1-x0)*1.25){ x0=S.axis-hw; x1=S.axis+hw; } }
  return [x0,y0,x1,y1];
}
function pathOf(pts,loop){ var d='M'+P(pts[0]); for(var i=1;i<pts.length;i++) d+='L'+P(pts[i]); return d+(loop?'Z':''); }

// ── geometry shared with the first-person view ──
function plen(pts,loop){ var s=0,n=pts.length; for(var i=0;i<(loop?n:n-1);i++){ var a=pts[i], b=pts[(i+1)%n]; s+=Math.hypot(b[0]-a[0],b[1]-a[1]); } return s; }
// [start,end] metres along a wall's centre line -> the points of that stretch
function stretch(pts,loop,t0,t1){
  var n=pts.length, out=[], run=0, m=loop?n:n-1;
  for(var i=0;i<m;i++){
    var a=pts[i], b=pts[(i+1)%n], L=Math.hypot(b[0]-a[0],b[1]-a[1]);
    if(L<1e-9) continue;
    var s0=run, s1=run+L;
    if(s1>t0+1e-9 && s0<t1-1e-9){
      var u0=Math.max(t0,s0), u1=Math.min(t1,s1);
      var p0=[a[0]+(b[0]-a[0])*(u0-s0)/L, a[1]+(b[1]-a[1])*(u0-s0)/L], p1=[a[0]+(b[0]-a[0])*(u1-s0)/L, a[1]+(b[1]-a[1])*(u1-s0)/L];
      if(!out.length) out.push(p0); else { var q=out[out.length-1]; if(Math.hypot(q[0]-p0[0],q[1]-p0[1])>1e-6) out.push(p0); }
      out.push(p1);
    }
    run=s1;
  }
  return out;
}
function pointAt(pts,loop,t){ var s=stretch(pts,loop,Math.max(0,t-1e-4),t+1e-4); if(s.length<2) return {p:pts[0],ang:0}; var a=s[0], b=s[s.length-1]; return {p:[(a[0]+b[0])/2,(a[1]+b[1])/2], ang:Math.atan2(b[1]-a[1],b[0]-a[0])}; }
// a wall as solid stretches between its door-like openings: [{pts, ...}], plus the openings with their place
A.geometry.wallSegments=function(w){
  var L=plen(w.p,!!w.loop), gaps=[], wins=[], doors=[];
  (w.o||[]).forEach(function(o){
    var a0=Math.max(0,o.a-o.w/2), a1=Math.min(L,o.a+o.w/2);
    if(o.k==='window'){ wins.push([a0,a1,o]); }
    else { gaps.push([a0,a1,o]); doors.push([a0,a1,o]); }
  });
  gaps.sort(function(x,y){ return x[0]-y[0]; });
  var segs=[], cur=0;
  gaps.forEach(function(g){ if(g[0]>cur+1e-6) segs.push([cur,g[0]]); cur=Math.max(cur,g[1]); });
  if(cur<L-1e-6) segs.push([cur,L]);
  return {length:L, solid:segs.map(function(s){ return stretch(w.p,!!w.loop,s[0],s[1]); }).filter(function(p){ return p.length>1; }),
          windows:wins.map(function(g){ return {pts:stretch(w.p,!!w.loop,g[0],g[1]), o:g[2]}; }),
          doors:doors.map(function(g){ return {pts:stretch(w.p,!!w.loop,g[0],g[1]), o:g[2], at:pointAt(w.p,!!w.loop,(g[0]+g[1])/2)}; })};
};
function centroid(poly){
  var a=0,cx=0,cy=0,n=poly.length;
  for(var i=0;i<n;i++){ var p=poly[i], q=poly[(i+1)%n], c=p[0]*q[1]-q[0]*p[1]; a+=c; cx+=(p[0]+q[0])*c; cy+=(p[1]+q[1])*c; }
  if(Math.abs(a)<1e-9) return poly[0];
  var g=[cx/(3*a), cy/(3*a)];
  return inside(poly,g)?g:interior(poly);
}
function inside(poly,p){ var c=false; for(var i=0,n=poly.length;i<n;i++){ var a=poly[i], b=poly[(i+1)%n]; if((a[1]>p[1])!==(b[1]>p[1]) && p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]) c=!c; } return c; }
function interior(poly){ // a point inside a concave polygon: the widest horizontal chord through the middle of its height
  var y0=Infinity,y1=-Infinity; poly.forEach(function(p){ y0=Math.min(y0,p[1]); y1=Math.max(y1,p[1]); });
  var best=poly[0], bw=-1;
  for(var k=1;k<8;k++){
    var y=y0+(y1-y0)*k/8, xs=[];
    for(var i=0,n=poly.length;i<n;i++){ var a=poly[i], b=poly[(i+1)%n]; if((a[1]>y)!==(b[1]>y)) xs.push(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])); }
    xs.sort(function(p,q){ return p-q; });
    for(var j=0;j+1<xs.length;j+=2){ if(xs[j+1]-xs[j]>bw){ bw=xs[j+1]-xs[j]; best=[(xs[j]+xs[j+1])/2,y]; } }
  }
  return best;
}
A.geometry.centroid=centroid;
A.geometry.bounds=function(plan,level){
  var x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
  function take(pts){ (pts||[]).forEach(function(p){ x0=Math.min(x0,p[0]); y0=Math.min(y0,p[1]); x1=Math.max(x1,p[0]); y1=Math.max(y1,p[1]); }); }
  (plan.wl||[]).forEach(function(w){ if(!level||w.l===level) take(w.p); });
  (plan.rm||[]).forEach(function(r){ if(!level||r.l===level) take(r.p); });
  if(!level||level==='outside'){ var ex=plan.ex||{}; (ex.sh||[]).forEach(function(s){ take(s.p); }); (ex.stp||[]).forEach(function(s){ take(s.p); }); (ex.tr||[]).forEach(function(s){ take(s.p); }); }
  return x0===Infinity?null:[x0,y0,x1,y1];
};

/* PMA plan walls, drawn clean (blueprint only): the 1928 trace gives doubled, crossing, stub-ended strokes. This takes the solid stretches of every wall of a
   level and the door gaps, and returns one straight stroke per wall line: near-parallel overlapping strokes merged, door gaps cut through whatever lies in them,
   corners and T joints closed, lone stubs dropped. Pure (no DOM): segs [{a:[x,y], b:[x,y], k:kind}], gaps [[[x,y],[x,y]]], returns [{a, b, k}]. */
function cleanStrokes(segs, gaps, o){
  o = o || {};
  var SNAP = o.snap || .7, ANG = o.ang || .06, JOIN = o.join || .9, STUB = o.stub || 1.0, EPS = 1e-6, PI = Math.PI;
  function dir(s){ var dx = s.b[0] - s.a[0], dy = s.b[1] - s.a[1], l = Math.hypot(dx, dy); return l < EPS ? null : [dx / l, dy / l, l]; }
  var L = [];
  segs.forEach(function(s){ var d = dir(s); if(!d || d[2] < .05) return; var ux = d[0], uy = d[1], a = s.a, b = s.b;
    if(ux < -EPS || (Math.abs(ux) <= EPS && uy < 0)){ ux = -ux; uy = -uy; var t = a; a = b; b = t; }          // every stroke runs "forward" (angle 0..pi)
    L.push({a: a.slice(), b: b.slice(), k: s.k || 0, ux: ux, uy: uy}); });
  function dist(p, s){ return Math.abs(-s.uy * (p[0] - s.a[0]) + s.ux * (p[1] - s.a[1])); }
  function along(p, s){ return s.ux * (p[0] - s.a[0]) + s.uy * (p[1] - s.a[1]); }
  function angd(x, y){ var d = Math.abs(Math.atan2(x.uy, x.ux) - Math.atan2(y.uy, y.ux)); return Math.min(d, PI - d); }
  // 1. merge near-parallel, overlapping (or nearly touching) strokes: repeat until stable
  for(var more = true, guard = 0; more && guard < 20; guard++){
    more = false;
    for(var i = 0; i < L.length; i++){
      for(var j = i + 1; j < L.length; j++){
        var s = L[i], t = L[j];
        if(s.k !== t.k || angd(s, t) > ANG) continue;
        if(dist(t.a, s) > SNAP || dist(t.b, s) > SNAP) continue;
        var s0 = 0, s1 = along(s.b, s), t0 = along(t.a, s), t1 = along(t.b, s);
        if(Math.max(t0, t1) < s0 - SNAP || Math.min(t0, t1) > s1 + SNAP) continue;                   // collinear but apart: leave
        var lo = Math.min(s0, s1, t0, t1), hi = Math.max(s0, s1, t0, t1), ls = s1 - s0, lt = Math.abs(t1 - t0), w = ls / (ls + lt);
        // the merged line: through the length-weighted middle of the two, at the angle of the longer
        var ux = s.ux, uy = s.uy, off = (-s.uy * (s.a[0]) + s.ux * (s.a[1])), offT = (-s.uy * ((t.a[0] + t.b[0]) / 2) + s.ux * ((t.a[1] + t.b[1]) / 2));
        var d = off * w + offT * (1 - w), nx = -uy, ny = ux, base = s.a[0] * ux + s.a[1] * uy;
        var A = [ (base + lo) * ux + d * nx, (base + lo) * uy + d * ny ], B = [ (base + hi) * ux + d * nx, (base + hi) * uy + d * ny ];
        L[i] = {a: A, b: B, k: s.k, ux: ux, uy: uy}; L.splice(j, 1); more = true; j--;
      }
    }
  }
  // 2. door gaps cut through any stroke that runs along them (a gap is the jamb-to-jamb stretch of the wall that holds the door)
  var out = [];
  L.forEach(function(s){
    var cuts = [];
    gaps.forEach(function(g){ var gx = g[1][0] - g[0][0], gy = g[1][1] - g[0][1], gl = Math.hypot(gx, gy); if(gl < EPS) return;
      var gs = {ux: gx / gl, uy: gy / gl}; if(angd(s, gs) > .14) return;
      var d0 = dist(g[0], s), d1 = dist(g[1], s); if(d0 > 1.1 || d1 > 1.1) return;
      var a0 = along(g[0], s), a1 = along(g[1], s), lo = Math.min(a0, a1), hi = Math.max(a0, a1), ls = along(s.b, s);
      if(hi < 0 || lo > ls) return; cuts.push([lo, hi]); });
    cuts.sort(function(p, q){ return p[0] - q[0]; });
    var pos = 0, ls = along(s.b, s), lockA = false;
    function piece(t0, t1, la, lb){ if(t1 - t0 < .05) return; out.push({a: [s.a[0] + s.ux * t0, s.a[1] + s.uy * t0], b: [s.a[0] + s.ux * t1, s.a[1] + s.uy * t1], k: s.k, ux: s.ux, uy: s.uy, la: la, lb: lb}); }
    cuts.forEach(function(c){ if(c[0] > pos) piece(pos, Math.min(c[0], ls), lockA, true); pos = Math.max(pos, c[1]); lockA = true; });
    if(pos < ls) piece(pos, ls, lockA, false);
  });
  // 3. close corners and T joints: a free end within JOIN of another stroke's line is run out (or back) to it, never at a door jamb
  function onSeg(p, s, tol){ var t = along(p, s), ls = along(s.b, s); return t >= -tol && t <= ls + tol && dist(p, s) <= tol; }
  out.forEach(function(s, i){
    ['a', 'b'].forEach(function(end){
      if(end === 'a' ? s.la : s.lb) return;
      var p = s[end], best = null;
      out.forEach(function(t, j){ if(j === i || angd(s, t) < .35) return;
        var det = s.ux * t.uy - s.uy * t.ux, dx = t.a[0] - p[0], dy = t.a[1] - p[1]; if(Math.abs(det) < 1e-6) return;
        var ps = (dx * t.uy - dy * t.ux) / det, q = [p[0] + s.ux * ps, p[1] + s.uy * ps];                        // where s's line meets t's
        var lt = along(t.b, t), at = along(q, t); if(at < -.25 || at > lt + .25) return;
        if(Math.abs(ps) > JOIN) return; if(onSeg(p, t, .05)) { best = {skip: true}; return; }
        if(!best || Math.abs(ps) < best.d) best = {q: q, d: Math.abs(ps)}; });
      if(best && best.q) s[end] = best.q;
    });
  });
  // 4. lone stubs: short strokes with a free end that touches nothing
  function touches(p, i){ return out.some(function(t, j){ return j !== i && onSeg(p, t, .25); }); }
  var kept = out.filter(function(s, i){ var l = Math.hypot(s.b[0] - s.a[0], s.b[1] - s.a[1]); if(l >= STUB) return true;
    return (s.la || touches(s.a, i)) && (s.lb || touches(s.b, i)) && l >= .3; });
  return kept.map(function(s){ return {a: s.a, b: s.b, k: s.k}; });
}

// ── drawing ──
function conf(plan,e){ return e.c!=null?e.c:(plan.c!=null?plan.c:1); }
function tubes(parent,pts,cls,loop){
  var d=pathOf(pts,loop);
  el('path',{d:d,'class':'bl-tube '+cls},parent); el('path',{d:d,'class':'bl-sheen '+cls},parent);
}
function areaOf(r){ var l=A.plan&&A.plan.ca; if(!r.ca||!l) return null; for(var i=0;i<l.length;i++) if(l[i].id===r.ca) return l[i]; return null; }
function levelOf(id){ var l=A.plan.lv; for(var i=0;i<l.length;i++) if(l[i].id===id) return l[i]; return null; }
function tintOf(nodeIds){ var d=A.data; if(!nodeIds||!nodeIds.length||!d||!d.acts) return null; var n=d.nodes[nodeIds[0]]; var a=n&&d.acts[n.a]; return a&&a.c||null; }

function drawLevel(g,id,off){
  var plan=A.plan, d=A.data;
  var rooms=(plan.rm||[]).filter(function(r){ return r.l===id; });
  var gR=el('g',{},g), gW=el('g',{},g), gX=el('g',{},g), gL=el('g',{},S.view);
  var fs=Math.max(.4,Math.min(.9,Math.sqrt(plan._area||200)/30));
  S.view.style.setProperty('--bl-fs',fs+'px');
  rooms.forEach(function(r){
    var nodes=S.nodesByRoom[r.id]||[], tint=tintOf(nodes.map(function(n){ return n.id; }));
    var c=conf(plan,r), ar=areaOf(r);
    if(r.gp){ el('path',{d:pathOf(r.p,true),'class':'bl-room bl-gapfill'},gR); return; }
    var p=el('path',{d:pathOf(r.p,true),'class':'bl-room'+(c<=1?' bl-guess':'')+(c<=0?' bl-est':'')+(r.ov?' bl-ov':'')+(ar?' bl-area':''),'data-room':r.id},gR);
    if(ar) p.style.setProperty('--bl-area',ar.c);
    if(c<=0) p.setAttribute('filter','url(#bl-feather)');
    if(tint){ p.setAttribute('class',p.getAttribute('class')+' bl-tint'); p.style.setProperty('--bl-tint',tint); }
    p.addEventListener('click',function(e){ if(S.moved) return; e.stopPropagation(); var l=S.nodesByRoom[r.id]||[]; if(l.length) A.enlarge(l[0].id); else { A.shrink(); A.selectRoom(r.id); } });   // a room with cards enlarges its first (the arrows go on to the next)
  });
  // walls: the traced strokes are merged to one line per wall (cleanStrokes), door gaps cut through, corners closed
  var segs=[], gaps=[];
  (plan.wl||[]).filter(function(w){ return w.l===id; }).forEach(function(w){
    var gm=A.geometry.wallSegments(w), kind=(conf(plan,w)<=1?1:0)+(w.k==='rail'?2:0);
    gm.solid.forEach(function(pts){ for(var i=0;i+1<pts.length;i++) segs.push({a:pts[i],b:pts[i+1],k:kind}); });
    gm.doors.forEach(function(x){ if(x.pts.length>1) gaps.push([x.pts[0],x.pts[x.pts.length-1]]); });
  });
  cleanStrokes(segs,gaps).forEach(function(s){ tubes(gW,[s.a,s.b],((s.k&1)?' bl-guess':'')+((s.k&2)?' bl-rail':''),false); });
  (plan.wl||[]).filter(function(w){ return w.l===id; }).forEach(function(w){
    var gm=A.geometry.wallSegments(w);
    if(w.loop && gm.solid.length===1 && !(w.o||[]).some(function(o){ return o.k!=='window'; })) { /* closed, unbroken: drawn as a loop below */ }
    gm.windows.forEach(function(x){ if(x.pts.length>1) el('path',{d:pathOf(x.pts,false),'class':'bl-win'},gW); });
    gm.doors.forEach(function(x){ if(x.o.k==='door' && x.o.d!=='none' && x.pts.length>1){ var a=x.pts[0], b=x.pts[x.pts.length-1];
      el('path',{d:'M'+P(a)+'L'+P(b),'class':'bl-door'},gW); } });
  });
  // vertical links
  (plan.st||[]).forEach(function(s){
    var ghost=s.to===id, here=s.from===id; if(!here&&!ghost) return;
    var poly=s.fp, gs=el('g',{'class':ghost?'bl-ghost':''},gX);
    el('path',{d:pathOf(poly,true),'class':'bl-stair-fill'},gs);
    var c=centroid(poly);
    if(s.k==='elevator'){ var bb=ptsBounds(poly); el('path',{d:'M'+P([bb[0],bb[1]])+'L'+P([bb[2],bb[3]])+'M'+P([bb[0],bb[3]])+'L'+P([bb[2],bb[1]]),'class':'bl-stair'},gs); }
    else {
      var ang=(s.up!=null?s.up:90)*Math.PI/180, ux=Math.cos(ang), uy=Math.sin(ang), vx=-uy, vy=ux, mn=Infinity, mx=-Infinity, vn=Infinity, vm=-Infinity;
      poly.forEach(function(p){ var u=p[0]*ux+p[1]*uy, v=p[0]*vx+p[1]*vy; mn=Math.min(mn,u); mx=Math.max(mx,u); vn=Math.min(vn,v); vm=Math.max(vm,v); });
      var n=Math.max(2,Math.min(s.n||12,18));
      for(var i=1;i<n;i++){ var u=mn+(mx-mn)*i/n; if(!insideBand(poly,ux,uy,u)) continue;
        el('path',{d:'M'+P([u*ux+vn*vx,u*uy+vn*vy])+'L'+P([u*ux+vm*vx,u*uy+vm*vy]),'class':'bl-step','clip-path':''},gs); }
      var v0=(vn+vm)/2, a0=[mn*ux+v0*vx,mn*uy+v0*vy], a1=[mx*ux+v0*vx,mx*uy+v0*vy];
      el('path',{d:'M'+P(a0)+'L'+P(a1)+'M'+P([a1[0]-ux*.8+vx*.5,a1[1]-uy*.8+vy*.5])+'L'+P(a1)+'L'+P([a1[0]-ux*.8-vx*.5,a1[1]-uy*.8-vy*.5]),'class':'bl-stair'},gs);
    }
  });
  var shells=((plan.ex||{}).sh||[]).map(function(x){ return x.p; });
  var colsL=(plan.cols||[]).filter(function(c){ return c.l===id; }).filter(function(c){      // a column drawn outside the building is a tracing stray: kept only inside a room or the shell
    return rooms.some(function(r){ return inside(r.p,c.p); })||shells.some(function(p){ return inside(p,c.p); }); });
  colsL.forEach(function(c){
    if(c.r!=null) el('circle',{cx:f2(c.p[0]),cy:f2(-c.p[1]),r:c.r,'class':'bl-col'},gX);
    else el('rect',{x:f2(c.p[0]-c.sz[0]/2),y:f2(-c.p[1]-c.sz[1]/2),width:c.sz[0],height:c.sz[1],'class':'bl-col'},gX);
  });
  (plan.fx||[]).filter(function(f){ return f.l===id; }).forEach(function(f){
    var r=el('rect',{x:f2(-f.sz[0]/2),y:f2(-f.sz[1]/2),width:f.sz[0],height:f.sz[1],rx:.12,'class':'bl-fix',transform:'translate('+f2(f.p[0])+','+f2(-f.p[1])+') rotate('+(-(f.rot||0))+')'},gX);
    if(f.n){ var t=el('title',{},r); t.textContent=f.n; }
  });
  (plan.sl||[]).forEach(function(s){
    var room=(plan.rm||[]).filter(function(r){ return r.id===s.rm; })[0]; if(!room||room.l!==id) return;
    var a=(s.fc+180)*Math.PI/180, hw=s.sz[0]/2, tx=-Math.sin(a), ty=Math.cos(a); // along the wall = perpendicular to the facing
    el('path',{d:'M'+P([s.p[0]-tx*hw,s.p[1]-ty*hw])+'L'+P([s.p[0]+tx*hw,s.p[1]+ty*hw]),'class':'bl-slot'},gX);
  });
  // labels (placed by labels(): fitted, culled by zoom), then the numbered pills
  if(off) (S.labelSets=S.labelSets||[]).push({g:gL,rooms:rooms,off:off,cols:colsL}); else { S.labelSets=[{g:gL,rooms:rooms,off:[0,0],cols:colsL}]; labels(); }
}
/* Room labels, one size on the screen (12 px, never below 11), re-placed on every zoom and pan. Each room's name is wrapped to its own width (3 lines at most); a room whose
   name cannot fit shows its gallery number alone if that fits, else nothing. Larger and more important rooms (stair halls, courts, halls) claim their place first and a label that
   would touch an earlier one is left out, so at the whole-floor zoom only the big spaces and numbers show and names appear as you zoom in. */
var LAB_PX=12, LAB_MIN=11, LAB_W={'stair-hall':3,court:2.2,hall:2.2,lobby:1.6,auditorium:1.6,gallery:1.2}, labCtx=null, labSoon=0;
var labSty=null;   // the label's own look in this style (Retro: capitals, wide letter-spacing, its own face): measured the way it is drawn, so a plate fits its text
function labStyle(g,k){ labSty={tt:'',ls:0,ff:'-apple-system,BlinkMacSystemFont,sans-serif',fw:'600'};
  try{ var t=el('text',{'class':'bl-lab'},g); t.style.fontSize=f2(12/k)+'px'; t.textContent='x'; var c=getComputedStyle(t), fs=parseFloat(c.fontSize)||1, ls=parseFloat(c.letterSpacing);
    labSty={tt:c.textTransform||'',ls:isNaN(ls)?0:ls/fs,ff:c.fontFamily||labSty.ff,fw:c.fontWeight||'600'}; g.removeChild(t); }catch(x){} }
function labWidth(t,px){ if(!labCtx){ try{ labCtx=document.createElement('canvas').getContext('2d'); }catch(x){} } var st=labSty||{tt:'',ls:0,ff:'-apple-system,BlinkMacSystemFont,sans-serif',fw:'600'}, u=st.tt==='uppercase'?String(t).toUpperCase():String(t);
  if(labCtx&&labCtx.measureText){ labCtx.font=st.fw+' '+px+'px '+st.ff; return labCtx.measureText(u).width+u.length*st.ls*px; } return u.length*(px*.58+st.ls*px); }
function labWrap(name,maxW,px){ // the name in up to three lines no wider than maxW, or null
  var words=String(name).split(/\s+/).filter(Boolean), lines=[], cur='';
  for(var i=0;i<words.length;i++){ var t=cur?cur+' '+words[i]:words[i]; if(labWidth(t,px)<=maxW||!cur) cur=t; else { lines.push(cur); cur=words[i]; } }
  if(cur) lines.push(cur); if(lines.length>3) return null;
  for(var j=0;j<lines.length;j++) if(labWidth(lines[j],px)>maxW) return null;
  return lines;
}
function labels(){
  var sets=S.labelSets; if(!sets||!sets.length||!S.vb||!S.svg) return;
  sets.forEach(function(q){ while(q.g.firstChild) q.g.removeChild(q.g.firstChild); });
  var rw=svgBox().width||S.root.clientWidth||1, k=rw/S.vb[2], px=LAB_PX; if(px<LAB_MIN) return;
  labStyle(sets[0].g,k);
  var items=[], sc0=scr();
  sets.forEach(function(q){ q.rooms.forEach(function(r){
    if(r.gp||!r.n) return;
    var bb=ptsBounds(r.p.map(V)), w=(bb[2]-bb[0])*k, hgt=(bb[3]-bb[1])*k; if(w<px*1.5||hgt<px*1.4) return;
    var many=(S.nodesByRoom[r.id]||[]).length, wt=LAB_W[r.ty]||1, vc=V(centroid(r.p));
    items.push({r:r, g:q.g, w:w, h:hgt, c:[vc[0]+q.off[0],vc[1]+q.off[1]], many:many, pri:w*hgt*wt, q:q});
  }); });
  items.sort(function(a,b){ return b.pri-a.pri; });
  var placed=[], lh=px*1.18;
  if(S.chips&&S.chips.length){ var sc=scr();                       // the numbered chips are in the way too: a label never sits under one
    S.chips.forEach(function(p){ var o=p._o1||p._o||[0,0], x=p._a[0]*sc.s+sc.x+o[0], y=p._a[1]*sc.s+sc.y+o[1], wF=(p._wF||32), w=p._o1&&p._tOn?Math.max(wF,p._wT||wF):wF;   // where the chip is going (its glide may not be done), and as wide as a shown title makes it
      if(S.level==='all'){ if(p.classList.contains('bl-off')) return; var xa=p._a[0]*sc.s+sc.x+(p._o?p._o[0]:0), ya=p._a[1]*sc.s+sc.y+(p._o?p._o[1]:0), hh=p._dot?DOT/2+6:18, dw=p._dot?(p._bd?44:DOT):wF, wa=p._dot?dw:(p._tOn?p._wT:wF);   /* (All floors: a name's real ink is a little taller than its measured lines; a dot or a count badge is its own small size) */ placed.push([xa-dw/2-3,ya-hh,xa-dw/2+wa+3,ya+hh]); return; }
      placed.push([x-wF/2-4,y-5,x-wF/2+w+4,y+27]); }); }
  var nChip=placed.length;
  var sc1=scr();                                                  // the columns (dots) are in the way too: a label never sits on one
  sets.forEach(function(q){ (q.cols||[]).forEach(function(c){ var v=V(c.p), r=(c.r!=null?c.r:Math.max(c.sz[0],c.sz[1])/2)*sc1.s+2, x=(v[0]+q.off[0])*sc1.s+sc1.x, y=(v[1]+q.off[1])*sc1.s+sc1.y; placed.push([x-r,y-r,x+r,y+r]); }); });
  function inPoly(pt,P){ var c=false; for(var i=0,j=P.length-1;i<P.length;j=i++){ if(((P[i][1]>pt[1])!==(P[j][1]>pt[1]))&&(pt[0]<(P[j][0]-P[i][0])*(pt[1]-P[i][1])/(P[j][1]-P[i][1])+P[i][0])) c=!c; } return c; }
  items.forEach(function(it){
    var r=it.r, maxW=it.w-8, lines=labWrap(dec(r.n),maxW,px), num=r.no?String(r.no):null;
    if(!lines||lines.length*lh>it.h-4){ lines=num&&labWidth(num,px)<=maxW&&lh<=it.h-4?[num]:null; }
    if(!lines) return;
    var sets2=[lines]; if(!num||lines[0]!==num) [.72,.55].forEach(function(f){ var l2=labWrap(dec(r.n),maxW*f,px); if(l2&&l2.length!==sets2[sets2.length-1].length&&l2.length*lh<=it.h-4) sets2.push(l2); });   // (a name that finds no free place at its usual wrap tries a narrower, taller one)
    var zz=S.level==='all'?(S.root.clientWidth||rw)/rw:1;   // (All floors: under a page zoom the names are measured in screen px and the chips in the root's css px; one measure for both)
    var tw=0, th=0, twz=0, thz=0, box=null, cx0=it.c[0]*sc0.s+sc0.x, cy0=it.c[1]*sc0.s+sc0.y-(it.many?px*1.6*zz:0), cx=cx0, cy=cy0;
    function hits(b){ for(var i=0;i<placed.length;i++){ var q=placed[i]; if(b[0]<q[2]&&b[2]>q[0]&&b[1]<q[3]&&b[3]>q[1]) return true; } return false; }
    var rpoly=null;
    for(var wi=0;wi<sets2.length&&!box;wi++){ lines=sets2[wi]; tw=0; lines.forEach(function(l){ tw=Math.max(tw,labWidth(l,px)); }); twz=tw*zz; th=lines.length*lh; thz=th*zz;
    // its home first (the room's middle); where a chip, a column or a name is there, the nearest free place inside the room
    var cand=[[0,0]]; for(var j=1;j<=4;j++){ var dy=j*lh*.8*zz; [0,-.25,.25,-.5,.5].forEach(function(f){ cand.push([f*Math.max(0,it.w*zz-twz-8),-dy],[f*Math.max(0,it.w*zz-twz-8),dy]); }); }
    [-.25,.25,-.5,.5].forEach(function(f){ cand.push([f*Math.max(0,it.w*zz-twz-8),0]); });
    for(var ci=0;ci<cand.length;ci++){ var X=cx0+cand[ci][0], Y=cy0+cand[ci][1], b=[X-twz*.54-4,Y-thz/2-3,X+twz*.54+4,Y+thz/2+3];   // (a little wider than the measured text: the browser's own face runs a few px off the canvas measure)
      if(ci){ if(!rpoly) rpoly=it.r.p.map(function(p){ var v=V(p); return [(v[0]+it.q.off[0])*sc0.s+sc0.x,(v[1]+it.q.off[1])*sc0.s+sc0.y]; });
        if(!inPoly([X,Y],rpoly)||!inPoly([b[0],b[1]],rpoly)||!inPoly([b[2],b[1]],rpoly)||!inPoly([b[0],b[3]],rpoly)||!inPoly([b[2],b[3]],rpoly)) continue; }
      if(!hits(b)){ box=b; cx=X; cy=Y; break; } } }
    if(!box) return;
    placed.push(box);
    var ty=(cy-sc0.y)/sc0.s-(lines.length-1)*lh/k/2, tx=(cx-sc0.x)/sc0.s;
    var rp=S.svg.querySelector('[data-room="'+r.id+'"]'), hc=haloColor(rp?getComputedStyle(rp).fill:'');     // a plate in the room's own fill behind the text: no wall or dash ever runs through a label
    el('rect',{x:f2(tx-(tw/2+3)/k),y:f2(ty-px*.92/k),width:f2((tw+6)/k),height:f2(((lines.length-1)*lh+px*1.2)/k),rx:f2(2/k),fill:hc,'fill-opacity':'.88','class':'bl-labplate','data-lab':r.id},it.g);
    var t=el('text',{x:f2(tx),y:f2(ty),'class':'bl-lab','text-anchor':'middle','data-lab':r.id},it.g);
    t.style.fontSize=f2(px/k)+'px'; t.style.strokeWidth='0';
    lines.forEach(function(l,i){ var ts=el('tspan',{x:f2(tx),dy:i?f2(lh/k):0},t); ts.textContent=l; });
    if(nChip&&S.level==='all'){ var bb=null; try{ bb=t.getBBox(); }catch(x){}   // (All floors: the name as it is really drawn, in Retro's and Holographic's wider letters too, never under a tag)
      if(bb&&bb.width){ var b=[bb.x*sc0.s+sc0.x-2,bb.y*sc0.s+sc0.y-2,(bb.x+bb.width)*sc0.s+sc0.x+2,(bb.y+bb.height)*sc0.s+sc0.y+2];
        for(var j=0;j<nChip;j++){ var c=placed[j]; if(b[0]<c[2]&&b[2]>c[0]&&b[1]<c[3]&&b[3]>c[1]){ var pl=t.previousSibling; t.remove(); if(pl) pl.remove(); break; } } } }
  });
  applyDim();
}
var haloCv=null, haloCache={};
function haloColor(fill){ // the room's fill laid over the paper: one opaque colour (a see-through glass fill would let the wall show through the halo)
  var paper=(getComputedStyle(S.root).getPropertyValue('--bl-paper')||'').trim()||'#f3f1ec', key=paper+'|'+fill; if(haloCache[key]) return haloCache[key];
  var out=paper;
  try{ if(!haloCv){ haloCv=document.createElement('canvas'); haloCv.width=haloCv.height=1; } var g=haloCv.getContext('2d');
    g.clearRect(0,0,1,1); g.fillStyle=paper; g.fillRect(0,0,1,1); if(fill&&fill!=='none'){ g.fillStyle=fill; g.fillRect(0,0,1,1); }
    var d=g.getImageData(0,0,1,1).data; out='rgb('+d[0]+','+d[1]+','+d[2]+')'; }catch(x){}
  return haloCache[key]=out;
}
function labelsSoon(){ if(labSoon) return; labSoon=requestAnimationFrame(function(){ labSoon=0; labels(); }); }
function cornerOf(poly){ // the vertex nearest the room's top-left on screen, drawn a little way in
  var cen=centroid(poly), vc=V(cen), best=poly[0], bd=Infinity, bb=ptsBounds(poly.map(V));
  poly.forEach(function(p){ var v=V(p), d=Math.hypot(v[0]-bb[0],v[1]-bb[1]); if(d<bd){ bd=d; best=p; } });
  var dx=cen[0]-best[0], dy=cen[1]-best[1], l=Math.hypot(dx,dy)||1, step=Math.min(.9,l*.25);
  return [best[0]+dx/l*step,best[1]+dy/l*step];
}
function ptsBounds(pts){ var x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity; pts.forEach(function(p){ x0=Math.min(x0,p[0]); y0=Math.min(y0,p[1]); x1=Math.max(x1,p[0]); y1=Math.max(y1,p[1]); }); return [x0,y0,x1,y1]; }
function insideBand(poly,ux,uy,u){ return true; }
function entranceMark(g,e){
  var a=e.fc*Math.PI/180, ux=Math.cos(a), uy=Math.sin(a), vx=-uy, vy=ux, p=e.p, s=Math.max(.9,(e.w||2)*.45);
  var tip=[p[0]+ux*s*1.7,p[1]+uy*s*1.7], l=[p[0]+ux*s*.5+vx*s*.7,p[1]+uy*s*.5+vy*s*.7], r=[p[0]+ux*s*.5-vx*s*.7,p[1]+uy*s*.5-vy*s*.7];
  var n=el('path',{d:'M'+P(tip)+'L'+P(l)+'L'+P([p[0]+ux*s*.9,p[1]+uy*s*.9])+'L'+P(r)+'Z','class':'bl-ent'},g); var t=el('title',{},n); t.textContent=dec(e.n||'Entrance');
}
/* the numbered chips (1.9.145, markers.py): an HTML layer over the drawing, each chip pinned to its anchor and one size on the screen.
   While a zoom or pan runs a chip only follows its anchor (a transform); where it stands beside a crowded anchor and whether it
   shows its title are decided once the gesture settles, held (a chip keeps its place while that is free; the title shows below
   .125 m per px and goes above .14) and glide. Anchors are screen-frame drawing coordinates (after the turn). */
function drawPills(levelId){
  var plan=A.plan, mk=S.mk; while(mk.firstChild) mk.removeChild(mk.firstChild); S.chips=[];
  var allLv=levelId==='all', GR=allLv&&S.grid;
  (plan.rm||[]).filter(function(r){ return (allLv||r.l===levelId)&&!r.gp; }).forEach(function(r){
    var list=S.nodesByRoom[r.id]||[]; if(!list.length) return;
    var c=cornerOf(r.p);                  // a chip sits on a corner of its room (the top-left one on screen), never on the room's name in the middle
    list.forEach(function(n,i){
      var pos=n.s?anchorPoint(n.s):null, q=V(pos||c); if(GR&&GR.off[r.l]) q=[q[0]+GR.off[r.l][0], q[1]+GR.off[r.l][1]];
      var title=dec(n.t); if(title.length>26) title=title.slice(0,25)+'…';
      var pill=h('div',{'class':'bl-pill alto-mk','data-node':n.id,role:'button',title:n.n+'  '+dec(n.t)},mk);
      h('b',null,pill,String(n.n)); h('span',null,pill,title);
      var col=A.data.acts&&A.data.acts[n.a]&&A.data.acts[n.a].c; if(col) pill.style.setProperty('--bl-tint',col);
      pill._n=n; pill._a=q; pill._o=[0,0]; pill._lv=r.l; pill._r=r; pill.setAttribute("data-lv",r.l); S.chips.push(pill);
      pill.addEventListener('pointerdown',function(e){ pill._pt=e.pointerType; });
      pill.addEventListener('click',function(e){ if(S.moved) return; e.stopPropagation();
        if(pill._bd){ openRoomList(r); return; }   // a room's count badge (All floors, a phone): the room's own card list
        if(pill._dot&&pill._pt!=='mouse'&&!pill.classList.contains('bl-peek')&&!(S.level==='all'&&!isDesk())){ unpeek(); pill.classList.add('bl-peek'); return; }   // a dot tapped: its number first (not on a phone's All floors, where a tap opens the card)
        unpeek(); A.enlarge(n.id); });
    });
  });
  S.mkLay=null; layoutPills(false);
}
function unpeek(){ (S.chips||[]).forEach(function(p){ if(p.classList.contains('bl-peek')) p.classList.remove('bl-peek'); }); }
var DOT=10, BADGE=20;
function measurePills(){ // each chip's width with the number alone and with its title (once, while the blueprint shows)
  if(!S.chips.length||S.chips[0]._wF||!S.root.clientWidth) return;
  S.chips.forEach(function(p){ p.style.width='auto'; });
  S.chips.forEach(function(p){ var b=p.firstChild.offsetWidth, t=p.lastChild.offsetWidth; p._wF=Math.ceil(Math.max(32,b+22.4)); p._wT=Math.ceil(Math.min(250,b+t+28.4)); });
  S.chips.forEach(function(p){ p.style.width=''; });
}
function scr(){ var W=S.root.clientWidth||1, s=W/S.vb[2]; return {s:s, x:-S.vb[0]*s, y:-S.vb[1]*s}; }   // drawing units -> the root's px
function movePills(){ // every frame of a zoom or pan: each chip follows its anchor, nothing else changes (its left edge is the number's, so a title only grows rightwards)
  if(!S.chips||!S.vb) return; var t=scr();
  S.chips.forEach(function(p){ AltoMarkers.at(p, p._a[0]*t.s+t.x+p._o[0]-(p._dot?(p._bd?44:DOT):(p._wF||32))/2, p._a[1]*t.s+t.y+p._o[1]); });
}
function layoutPills(glide){ // once a gesture settles: the places of the numbers (held), then which titles have room, then a glide to them
  if(!S.chips||!S.vb||!S.root.clientWidth) return; measurePills();
  var k=S.vb[2]/S.root.clientWidth, key=Math.round(Math.log(k)*40)+':'+S.chips.length;
  if(key===S.mkLay){ movePills(); return; } S.mkLay=key;
  var near=S.near=AltoMarkers.band(S.near, -k, -.14, -.125), t=scr(), H=24, gap=3, sl=3;
  var hx=S.home&&[S.home[0]*t.s+t.x, (S.home[0]+S.home[2])*t.s+t.x];
  S.mk.classList.toggle('bl-near', near);
  var rr=S.root.getBoundingClientRect(), dq=docked()&&S.dock.getBoundingClientRect(), dk=dq&&[dq.left-rr.left-gap, dq.top-rr.top-gap, dq.right-rr.left+gap, dq.bottom-rr.top+gap];
  // placed by the number alone, so a title showing or not never moves a chip (titles once widened every chip and re-laid the lot: up to 233 px)
  var all=S.level==='all', items=S.chips.map(function(p){ var w=p._wF||32, W=w+gap, c=[[0,0]];
    for(var r=1;r<(all?2:7);r++) c.push([0,r*H],[0,-r*H],[W,0],[-W,0],[W,r*H],[-W,-r*H],[W,-r*H],[-W,r*H]);
    if(dk) for(r=7;r<13;r++) c.push([0,-r*H],[W,-r*H],[-W,-r*H],[2*W,-r*H],[-2*W,-r*H]);   // (with the dock drawn, a chip crowded down onto it has places further up, tried last)
    return {id:p._n.id, x:p._a[0]*t.s+t.x, y:p._a[1]*t.s+t.y, w:w, h:H-2, c:c, lv:p._lv, rm:p._r}; });
  S.mkSt=S.mkSt||{};
  // All floors (Art, 2026-11-14): a chip stays inside its own floor's plate and off every bar; the plates and bars measured once per layout, in root px
  var EDGE=20, pan=null, bars=[], hit=function(x,y,w,h,q){ return x-w/2<q[2]&&x+w/2>q[0]&&y-h/2<q[3]&&y+h/2>q[1]; };
  if(S.level==='all'){ pan={}; var Zp=pageZ(); EDGE=(isDesk()?20:4)/Zp; var rp=function(q,m){ return [(q.left-rr.left)/Zp+m,(q.top-rr.top)/Zp+m,(q.right-rr.left)/Zp-m,(q.bottom-rr.top)/Zp-m]; };   // (screen px to the root's css px)
    var thp=S.grid?S.grid.th*t.s:0;   // (the plate's title strip, its name and lit count, is not a tag's place)
    [].forEach.call(S.svg.querySelectorAll('.bl-cellbg[data-fade]'),function(e){ var q=rp(e.getBoundingClientRect(),EDGE); q[1]+=thp; q[0]=Math.max(q[0],EDGE); q[2]=Math.min(q[2],S.root.clientWidth-EDGE); if(isDesk()){ q[1]=Math.max(q[1],EDGE); q[3]=Math.min(q[3],S.root.clientHeight-EDGE); } pan[e.getAttribute('data-fade')]=q; });   // (a tag keeps 20 px from its plate's edges and the window's: Board L-1120-ALLFLOORS)
    if(isDesk()) chromeEls().forEach(function(e){ bars.push(rp(e.getBoundingClientRect(),-gap)); }); }   // (a phone's floors scroll under its bars)
  var inPan=function(x,y,w,h,lv){ var q=pan&&pan[lv]; return !q||(x-w/2>=q[0]&&x+w/2<=q[2]&&y-h/2>=q[1]&&y+h/2<=q[3]); };
  var at, rdFail=0, rdPts=[];
  function pip(poly,x,y){ var c=false; for(var i=0,j=poly.length-1;i<poly.length;j=i++){ var a=poly[i], b=poly[j]; if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]) c=!c; } return c; }
  function roomDots(forced){ var out={}, by={}, order=[], placed=[], U=.6, pts=[];
    rdPts=pts; var
      clear=function(x,y,h,extra){ for(var a=0;a<placed.length;a++){ var q=placed[a]; if(Math.max(Math.abs(x-q[0]),Math.abs(y-q[1]))<h+q[2]+U) return false; }
        if(extra) for(a=0;a<extra.length;a++){ q=extra[a]; if(Math.max(Math.abs(x-q[0]),Math.abs(y-q[1]))<h+q[2]+U) return false; } return true; },
      okXY=function(x,y,lv,w){ return inPan(x,y,w,w,lv)&&!bars.some(function(q){ return hit(x,y,w,w,q); }); };
    items.forEach(function(m,i){ var k=m.rm.id; if(!by[k]){ by[k]=[]; order.push(k); } by[k].push(i); });
    var rooms=order.map(function(k){ var idx=by[k], r=items[idx[0]].rm, lv=items[idx[0]].lv, go=S.grid&&S.grid.off[r.l]||[0,0];
      var poly=r.p.map(function(pt){ var q=V(pt); return [(q[0]+go[0])*t.s+t.x,(q[1]+go[1])*t.s+t.y]; }), x0=1e9,y0=1e9,x1=-1e9,y1=-1e9, cx=0, cy=0;
      poly.forEach(function(q){ x0=Math.min(x0,q[0]); y0=Math.min(y0,q[1]); x1=Math.max(x1,q[0]); y1=Math.max(y1,q[1]); cx+=q[0]/poly.length; cy+=q[1]/poly.length; });
      var cands=[]; for(var y=y0;y<=y1;y+=1.5) for(var x=x0;x<=x1;x+=1.5){ if(!pip(poly,x,y)||!pip(poly,x-1,y)||!pip(poly,x+1,y)||!pip(poly,x,y-1)||!pip(poly,x,y+1)) continue;
        if(okXY(x,y,lv,DOT)) cands.push([x,y,(x-cx)*(x-cx)+(y-cy)*(y-cy)]); }
      cands.sort(function(a,b){ return a[2]-b[2]; });
      return {id:k, idx:idx, lv:lv, cands:cands, cx:cx, cy:cy, bb:[x0,y0,x1,y1], area:(x1-x0)*(y1-y0)}; });
    rooms.sort(function(a,b){ return a.area-b.area; });   // the smallest rooms choose first
    var failed=[]; rdFail=0;
    rooms.forEach(function(R){ if(forced&&forced[R.id]){ failed.push(R); return; } var got=[]; R.idx.forEach(function(){ for(var c=0;c<R.cands.length;c++){ var q=R.cands[c]; if(clear(q[0],q[1],DOT/2,got)){ got.push([q[0],q[1],DOT/2]); return; } } got.push(null); });
      if(got.every(function(q){ return q; })){ got.forEach(function(q){ placed.push(q); pts.push([R.id,q[0],q[1]]); }); R.idx.forEach(function(i,n){ var m=items[i]; m.w=m.h=DOT; out[m.id]={dx:got[n][0]-m.x,dy:got[n][1]-m.y,on:true,dot:true}; }); }
      else failed.push(R); });
    rdFail=failed.length;
    failed.sort(function(a,b){ return b.idx.length-a.idx.length; }).forEach(function(R){   // a room that cannot hold its dots: ONE count badge, in the room where it fits, else just beside it
      var pick=null, B=BADGE/2, tryList=R.cands.filter(function(q){ return true; });
      for(var c=0;c<tryList.length&&!pick;c++) if(okXY(tryList[c][0],tryList[c][1],R.lv,BADGE)&&clear(tryList[c][0],tryList[c][1],B)) pick=tryList[c];
      if(!pick){ var ring=[]; for(var y=R.bb[1]-B;y<=R.bb[3]+B;y+=2) for(var x=R.bb[0]-B;x<=R.bb[2]+B;x+=2) if(okXY(x,y,R.lv,BADGE)&&clear(x,y,B)) ring.push([x,y,(x-R.cx)*(x-R.cx)+(y-R.cy)*(y-R.cy)]);
        ring.sort(function(a,b){ return a[2]-b[2]; }); pick=ring[0]||null; }
      if(pick) placed.push([pick[0],pick[1],B]);
      R.idx.forEach(function(i,n){ var m=items[i]; m.w=m.h=DOT;
        if(n===0&&pick) out[m.id]={dx:pick[0]-m.x,dy:pick[1]-m.y,on:true,dot:true,badge:R.idx.length}; else out[m.id]={dx:0,dy:0,on:true,dot:true,off:true}; }); });
    return out; }
  var s0=S.fitAll?S.root.clientWidth/S.fitAll[2]:t.s;   // (zoomed in 2.2x or more the rooms have room for chips: the general rule below)
  if(pan&&!isDesk()&&t.s<s0*2.2){ var forced={}, R22=22/pageZ(); [10,8,7,6].some(function(sz){ DOT=sz; BADGE=Math.max(14,sz+6); at=roomDots(forced); return !rdFail; });   // the largest dot at which every room holds its own (down to 6 px); a room that still cannot gets its count badge
    for(var it=0;it<4;it++){ var crowd={}, any=false, cnt={}; items.forEach(function(m){ cnt[m.rm.id]=(cnt[m.rm.id]||0)+1; }); rdPts.forEach(function(a){ var near=rdPts.filter(function(b){ return Math.hypot(a[1]-b[1],a[2]-b[2])<=R22; }); if(near.length>3) near.forEach(function(b){ if(!forced[b[0]]&&cnt[b[0]]>1){ crowd[b[0]]=1; any=true; } }); });   // more than 3 dots in one 44 pt circle: those rooms take a count badge instead
      if(!any) break; for(var kk in crowd) forced[kk]=1; at=roomDots(forced); }
    S.mk.style.setProperty('--bl-dot',DOT+'px'); S.mk.style.setProperty('--bl-badge',BADGE+'px'); }
  else if(pan&&(DOT!==10||BADGE!==20)){ DOT=10; BADGE=20; S.mk.style.removeProperty('--bl-dot'); S.mk.style.removeProperty('--bl-badge'); }
  if(at) void 0;   // Round 3 (Board B-1120-LOOK269-R2): on a phone every dot stands IN its own room, else one count badge for the room; never re-gridded
  else if(pan){   // All floors: every tag is first a dot by its room (a cluster of them for a full room); then, in order, each takes its number's chip where one stands clear of every other chip and dot.
    // A dot with no place at all (its plate under a bar after a zoom or pan) waits, hidden.
    var dc=[], P=DOT+3, okAt=function(x,y,w,h,m){ return inPan(x,y,w,h,m.lv)&&!bars.some(function(q){ return hit(x,y,w,h,q); }); };
    for(var gx=-10;gx<=10;gx++) for(var gy=-10;gy<=10;gy++) dc.push([gx*P,gy*P]);
    dc.sort(function(a,b){ return (a[0]*a[0]+a[1]*a[1]+(a[1]<0?1:0)+(a[0]<0?2:0))-(b[0]*b[0]+b[1]*b[1]+(b[1]<0?1:0)+(b[0]<0?2:0)); });
    var dots=items.map(function(m){ var q=pan[m.lv]||[0,0], o=DOT/2+1;   // (dots stand on their plate's own lattice, so a full plate packs: 60 of them fit a phone's)
      return {id:m.id, x:q[0]+o+Math.round((m.x-q[0]-o)/P)*P, y:q[1]+o+Math.round((m.y-q[1]-o)/P)*P, w:DOT, h:DOT, c:dc, lv:m.lv, ax:m.x, ay:m.y}; });
    S.mkDot=S.mkDot||{}; var dat=AltoMarkers.place(dots, S.mkDot, {gap:3, hide:true, ok:okAt});
    var cur=dots.map(function(d){ var o=dat[d.id]; return o.on?[d.x+o.dx,d.y+o.dy,DOT,DOT]:null; });   // what stands where: [centre x, centre y, w, h]
    var freeC=function(i,x,y,w,h,s){ if(!okAt(x,y,w,h,items[i])) return false;
      for(var j=0;j<cur.length;j++){ var b=cur[j]; if(j!==i&&b&&Math.abs(x-b[0])<(w+b[2])/2+gap-s&&Math.abs(y-b[1])<(h+b[3])/2+gap-s) return false; } return true; };
    at={}; items.forEach(function(m,i){ var d=dat[m.id], st=S.mkSt[m.id]||(S.mkSt[m.id]={i:0}), pick=-1, c=m.c, k;
      if(d.on){ if(st.chip&&freeC(i,m.x+c[st.i][0],m.y+c[st.i][1],m.w,m.h,sl)) pick=st.i;                 // the chip it had is kept while free within the slack
        for(k=0;k<c.length&&pick<0;k++) if(freeC(i,m.x+c[k][0],m.y+c[k][1],m.w,m.h,st.chip?0:-sl)) pick=k; }
      st.chip=pick>=0; if(pick>=0){ st.i=pick; cur[i]=[m.x+c[pick][0],m.y+c[pick][1],m.w,m.h]; at[m.id]={dx:c[pick][0],dy:c[pick][1],on:true}; }
      else { m.w=m.h=DOT; at[m.id]={dx:d.dx+dots[i].x-m.x,dy:d.dy+dots[i].y-m.y,on:true,dot:true,off:!d.on}; } }); }
  else { var ph1=!isDesk(), pbars=[], sb1=null; if(ph1){ sb1=allBox(); var Z1=pageZ(); chromeEls().forEach(function(e){ var q=e.getBoundingClientRect(); pbars.push([(q.left-rr.left)/Z1-gap,(q.top-rr.top)/Z1-gap,(q.right-rr.left)/Z1+gap,(q.bottom-rr.top)/Z1+gap]); }); }
    var okS=function(x,y,w,h){ return (!hx||(x-w/2>=hx[0]&&x+w/2<=hx[1]))&&!(dk&&hit(x,y,w,h,dk))&&!pbars.some(function(q){ return hit(x,y,w,h,q); })&&(!sb1||(x-w/2>=sb1.l&&x+w/2<=sb1.r&&y-h/2>=sb1.t&&y+h/2<=sb1.b)); };   // (a phone: inside the box its bars leave, so never far from its room above the name card, nor off the page)
    at=AltoMarkers.place(items, S.mkSt, {gap:gap, hide:ph1, ok:okS});   // pushed aside, a chip stays over the building's width, and never under the dock (a phone: nor under its bars, B9)
    if(ph1){ var cur1=items.map(function(m){ var o=at[m.id]; return o.on?[m.x+o.dx,m.y+o.dy,m.w,m.h]:null; }), P1=DOT+3, ring=[];   // B9: a chip with no free place on a phone is a dot by its room, never stacked on another chip
      for(var gx1=-6;gx1<=6;gx1++) for(var gy1=-6;gy1<=6;gy1++) ring.push([gx1*P1,gy1*P1]); ring.sort(function(a,b){ return a[0]*a[0]+a[1]*a[1]-b[0]*b[0]-b[1]*b[1]; });
      items.forEach(function(m,i){ if(at[m.id].on) return; var pk=null;
        for(var c1=0;c1<ring.length&&!pk;c1++){ var x=m.x+ring[c1][0], y=m.y+ring[c1][1]; if(!okS(x,y,DOT,DOT)) continue;
          if(cur1.every(function(b){ return !b||Math.abs(x-b[0])>=(DOT+b[2])/2+gap||Math.abs(y-b[1])>=(DOT+b[3])/2+gap; })) pk=ring[c1]; }
        m.w=m.h=DOT; if(pk){ cur1[i]=[m.x+pk[0],m.y+pk[1],DOT,DOT]; at[m.id]={dx:pk[0],dy:pk[1],on:true,dot:true}; } else at[m.id]={dx:0,dy:0,on:true,dot:true}; }); } }
  var box=items.map(function(m){ var o=at[m.id]; return [m.x+o.dx-m.w/2, m.y+o.dy, m.w, m.h]; });   // [left, centre y, w, h]
  function clear(i, x, w, s){ var b=box[i]; for(var j=0;j<box.length;j++){ if(j===i) continue; var c=box[j];
    if(x<c[0]+c[2]+gap-s && c[0]<x+w+gap-s && Math.abs(b[1]-c[1])<(b[3]+c[3])/2+gap-s) return false; } return true; }
  S.chips.forEach(function(p, i){ var o=at[p._n.id], wF=p._wF||32, wT=Math.max(wF, p._wT||wF), on=near&&wT>wF&&clear(i, box[i][0], wT, p._tOn?sl:-sl)&&inPan(box[i][0]+wT/2,box[i][1],wT,box[i][3],p._lv);   // a title shown keeps its room within the slack
    if(p.classList.contains('bl-off')!==!!o.off) p.classList.toggle('bl-off',!!o.off);
    if(!!p._dot!==!!o.dot){ p._dot=!!o.dot; p.classList.toggle('bl-dot',p._dot); if(!p._dot) p.classList.remove('bl-peek'); } if(p._dot) on=false;
    if((p._bd||0)!==(o.badge||0)){ p._bd=o.badge||0; p.classList.toggle('bl-badge',!!p._bd); p.firstChild.textContent=p._bd?String(p._bd):String(p._n.n); p.setAttribute('title',p._bd?(p._bd+' cards in this room'):(p._n.n+'  '+dec(p._n.t))); }
    p._tOn=on; if(on) box[i][2]=wT; p._o1=[o.dx,o.dy]; p._w1=on?wT:wF; p._o0=p._o; p._w0=p._w||p._w1; p.classList.toggle('bl-t', on); });
  if(!all||!glide) labelsSoon();   // the labels keep clear of where the chips have settled (All floors, gliding: once the glide ends, below; there the names take ~100 ms, and begun in the glide's first frame they made every chip jump)
  if(!glide){ step(1); return; }
  if(all){ cancelAnimationFrame(S.lpR); S.lpR=requestAnimationFrame(function(){ S.lpR=0; AltoMarkers.glide(S.mk, step); }); return; }   // (All floors: the glide's clock starts after the frame that draws this placing, ~30 ms of it, or its first step is a jump)
  AltoMarkers.glide(S.mk, step);
  function step(k){ // where each chip is k of the way from where it stood to its new place (and width); its anchor read afresh each frame
    S.chips.forEach(function(p){ var w=p._w0+(p._w1-p._w0)*k; p._o=[p._o0[0]+(p._o1[0]-p._o0[0])*k, p._o0[1]+(p._o1[1]-p._o0[1])*k];
      w=Math.round(w*10)/10; if(w!==p._w){ p._w=w; p.style.width=w+'px'; } });
    movePills(); enlPlace(); if(k===1&&S.level==='all') labelsSoon(); }   // (All floors: the room names take what the settled tags leave)
}
function anchorPoint(id){ var s=(A.plan.sl||[]).concat(A.plan.fx||[]); for(var i=0;i<s.length;i++) if(s[i].id===id) return s[i].p; return null; }

function drawOutside(g){
  var plan=A.plan, ex=plan.ex||{};
  (ex.tr||[]).forEach(function(t){ var p=el('path',{d:pathOf(t.p,true),'class':'bl-terr'},g); var ti=el('title',{},p); ti.textContent=dec(t.n||'Terrace'); });
  (ex.stp||[]).forEach(function(s){
    el('path',{d:pathOf(s.p,true),'class':'bl-terr'},g);
    var ang=(s.up!=null?s.up:90)*Math.PI/180, ux=Math.cos(ang), uy=Math.sin(ang), vx=-uy, vy=ux, mn=Infinity,mx=-Infinity,vn=Infinity,vm=-Infinity;
    s.p.forEach(function(p){ var u=p[0]*ux+p[1]*uy, v=p[0]*vx+p[1]*vy; mn=Math.min(mn,u); mx=Math.max(mx,u); vn=Math.min(vn,v); vm=Math.max(vm,v); });
    var n=Math.max(2,Math.min(s.n||6,24));
    for(var i=1;i<n;i++){ var u=mn+(mx-mn)*i/n; el('path',{d:'M'+P([u*ux+vn*vx,u*uy+vn*vy])+'L'+P([u*ux+vm*vx,u*uy+vm*vy]),'class':'bl-step'},g); }
  });
  (ex.sh||[]).forEach(function(s){ var p=el('path',{d:pathOf(s.p,true),'class':'bl-shell'},g); });
  (ex.sh||[]).forEach(function(s){ tubes(g,s.p,conf(plan,s)<=1?' bl-guess':'',true); });
  (plan.en||[]).forEach(function(e){ entranceMark(g,e); });
}

function render(){
  if(!A.plan||!S.svg) return;
  var view=S.view; while(view.firstChild) view.removeChild(view.firstChild);
  S.labelSets=null; S.grid=null;
  var lv=S.level; if(S.hcAuto&&S.head&&S.head.classList.contains('bl-min')!==hMin()) hApply();   // (B9: the turned phone's pill follows one floor / All floors)
  S.geo=el('g',S.rot&&lv!=='all'?{transform:'rotate('+f2(S.rot)+')'}:{},view);   // (All floors: each floor's own group turns, inside its place in the grid)
  if(lv==='outside') drawOutside(S.geo); else if(lv==='all') drawAll(S.geo); else drawLevel(S.geo,lv);
  var bb=screenBounds(lv);
  if(!S.home){ var m=lv==='all'?0:Math.max(bb[2]-bb[0],bb[3]-bb[1])*(S.root.clientWidth<700?.06:.12)+2; S.home=[bb[0]-m,bb[1]-m,(bb[2]-bb[0])+2*m,(bb[3]-bb[1])+2*m]; }
  if(!S.vb) fit();
  if(lv==='outside'){ S.chips=[]; while(S.mk.firstChild) S.mk.removeChild(S.mk.firstChild); }
  applyVB(); if(lv!=='outside') drawPills(lv);
  applyDim();
  [].forEach.call(S.tabs.children,function(b){ b.classList.toggle('on',b.getAttribute('data-level')===lv); });
  if(S.sel){ var r=S.svg.querySelector('[data-room="'+S.sel+'"]'); if(r) r.classList.add('bl-sel'); }
  drawWalker();
}
function fit(){ // the home box centred in the free part of the screen: on a phone the header card spans the top, the tool bar the bottom, the side rail the right (an equal gutter left keeps it centred)
  var h0=S.home, r=S.root.getBoundingClientRect(), W=r.width, H=r.height; S.vb=h0.slice(); if(W<1||H<1) return;
  if(S.level==='all'){ var ab=allBox(), ph=!isDesk(), as=ph?ab.w/h0[2]:Math.min(ab.w/h0[2],ab.h/h0[3]); S.vb=[h0[0]+h0[2]/2-(ab.l+ab.r)/2/as, ph?h0[1]-ab.t/as:h0[1]+h0[3]/2-(ab.t+ab.b)/2/as, W/as, H/as]; S.fitAll=S.vb.slice(); return; }   // (All floors: the grid fills the safe box)
  if(!isDesk()){ var pb=allBox(), ps=Math.min(pb.w/h0[2],pb.h/h0[3]), pcx=h0[0]+h0[2]/2, pcy=h0[1]+h0[3]/2; S.vb=[pcx-(pb.l+pb.r)/2/ps, pcy-(pb.t+pb.b)/2/ps, W/ps, H/ps]; return; }   // B9 (phone audit 2026-11-26): a phone's floor fits the box its bars leave (name card, tabs, title, FIND, MENU, credits), in any orientation
  var top=0, bot=H, side=0, hb=S.head&&S.head.getBoundingClientRect();
  if(hb&&hb.height&&hb.width>W*.6) top=Math.max(0,hb.bottom-r.top+6);
  if(W<700){ bot=H-58; side=30; }
  var rail=0; if(!docked()&&S.dock) [].forEach.call(S.dock.querySelectorAll('button'),function(b){ var q=b.getBoundingClientRect(); if(q.width>1&&q.left>r.left+W/2) rail=Math.max(rail,r.right-q.left+6); });   // the right rail's real width (its tabs and zoom are wider than the 30px gutter): the plan keeps clear of it, the left keeps its gutter
  if(docked()){ var fb=freeBox(); top=fb.top; bot=fb.bot; side=W<700?14:30; }
  else if(bot-top<H*.4){ top=0; bot=H; }
  var sr=Math.max(side,rail), s=Math.min((W-side-sr)/h0[2],(bot-top)/h0[3]), cx=h0[0]+h0[2]/2, cy=h0[1]+h0[3]/2;
  S.vb=[cx-(side+W-sr)/2/s, cy-(top+bot)/2/s, W/s, H/s];
}
function clampPan(){ // the drawing can be pushed off by a drag, never out of reach: at least a margin of the floor stays in view
  var h=S.home, v=S.vb; if(!h||!v) return;
  var fa=S.level==='all'&&S.fitAll;   // (All floors: where the fit put the grid, between the bars, is always within reach)
  [[0,2],[1,3]].forEach(function(a){ var i=a[0], j=a[1], m=v[j]*.4, lo=h[i]-m, hi=h[i]+h[j]-v[j]+m; if(fa){ lo=Math.min(lo,fa[i]); hi=Math.max(hi,fa[i]); } v[i]=hi<lo?(lo+hi)/2:Math.max(lo,Math.min(hi,v[i])); });
}
/* Luke B-1126-BLUEPRINT ("moving around on all levels to be glitchy"): every frame of a pan or zoom used to set the svg's viewBox, so WebKit laid out the
   whole plan again (All floors: ~3,000 shapes, 20 ms of layout forced by the chips' next read) and the room names were rebuilt (up to 50 ms in landscape).
   Now a gesture (live) only moves the drawn plan as one picture by a CSS transform from the last committed viewBox; the viewBox, and the names, are
   committed once the gesture settles (or at once for any call that is not a gesture). The chips follow S.vb every frame as before. */
function commitVB(noLab){ if(!S.vb||!S.svg) return; S.svg.style.transform=''; S.svg.style.willChange=''; S.svg.setAttribute('viewBox',S.vb.map(function(v){ return Math.round(v*1e4)/1e4; }).join(' ')); S.vbC=S.vb.slice(); var q=svgBox(); S.vbW=Math.max(1,q.width)+'x'+Math.max(1,q.height); S.vbZ=pageZ(); if(!noLab) labelsSoon(); }
function svgBox(){ return S.root.getBoundingClientRect(); }   // the svg fills #bldg-root: its box without a gesture's transform
function applyVB(live){ // keep the drawing's aspect equal to the viewport's
  if(!S.vb||!S.svg) return;
  var r=S.root.getBoundingClientRect(), W=Math.max(1,r.width), H=Math.max(1,r.height), vb=S.vb, asp=W/H;
  var w=vb[2], hh=vb[3];
  if(w/hh<asp){ var nw=hh*asp; vb[0]-=(nw-w)/2; vb[2]=nw; } else { var nh=w/asp; vb[1]-=(nh-hh)/2; vb[3]=nh; }
  clampPan();
  headSlide();
  var c=S.vbC;
  if(live&&c&&S.mkSet&&S.vbW===W+'x'+H){ var k=c[2]/vb[2]; S.svg.style.willChange='transform'; S.svg.style.transform='translate('+((c[0]-vb[0])*W/vb[2]/S.vbZ).toFixed(2)+'px,'+((c[1]-vb[1])*H/vb[3]/S.vbZ).toFixed(2)+'px) scale('+k.toFixed(5)+')'; }
  else commitVB();
  if(S.mkSet){ AltoMarkers.stop(S.mk); if(S.lpR){ cancelAnimationFrame(S.lpR); S.lpR=0; } S.mkSet.poke(); movePills(); } else layoutPills(false);
  enlPlace();
}

// ── panel ──
function nodesIn(roomId){ return (S.nodesByRoom[roomId]||[]).map(function(n){ return n.id; }); }
A.nodesIn=nodesIn;
A.roomOf=function(id){ var n=A.data&&A.data.nodes&&A.data.nodes[id]; return n&&n.r?{room:n.r,slot:n.s||null}:null; };
function roomById(id){ var l=A.plan.rm||[]; for(var i=0;i<l.length;i++) if(l[i].id===id) return l[i]; return null; }
function openNode(id){ if(typeof window.showDetail==='function'){ A.hide(); try{ window.showDetail('node',id); }catch(x){} } }
function info(r){
  var box=S.info; while(box.firstChild) box.removeChild(box.firstChild);
  if(!r){ box.hidden=true; return; }
  box.hidden=false;
  var xb=h('button',{'class':'bl-x',type:'button','aria-label':'Close','title':'Close (Esc)'},box); xb.innerHTML=IC.x; xb.addEventListener('click',function(e){ e.stopPropagation(); A.deselect(); });
  var lv=levelOf(r.l);
  h('h3',null,box,dec(r.n)+(r.no?'  ·  '+dec(r.no):''));
  h('div',{'class':'bl-sub'},box,(lv?dec(lv.n):'')+(r.ty?' · '+r.ty:'')+(conf(A.plan,r)<=0?' · estimated':conf(A.plan,r)<=1?' · approximate':''));
  var ar=areaOf(r); if(ar) h('div',{'class':'bl-note'},box,dec(ar.n));
  if(r.x28){ var ch={no:'Layout as drawn in 1928; little changed since.',partly:'1928 layout, partly changed since.',likely:'1928 layout; probably re-partitioned since.',yes:'1928 layout; changed since (rebuilt or converted).',"new":'Not on the 1928 plans: a modern space placed from published dimensions.'}[r.x28]; if(ch) h('div',{'class':'bl-note'},box,ch); }
  if(r.nt) h('div',{'class':'bl-note'},box,dec(r.nt));
  if(!r.no&&r.cand&&r.cand.length) h('div',{'class':'bl-note'},box,'Galleries here today (unresolved): '+r.cand.join(', ')+'.');
  var list=S.nodesByRoom[r.id]||[];
  if(list.length){
    var ul=h('ul',null,box);
    list.forEach(function(n){ var li=h('li',null,ul), a=h('a',null,li,n.n+'  '+dec(n.t)); a.addEventListener('click',function(){ openNode(n.id); }); });
  } else h('div',{'class':'bl-note'},box,'No card stands here yet.');
  if(FPV_ON){ var go=h('button',{'class':'bl-go',type:'button'},box,'Walk in'); go.addEventListener('click',function(){ A.enterFPV(r.id,{from:'plan'}); });
  S.fpvNote=h('div',{'class':'bl-note'},box,''); }
}

// ── public ──
A.selectLevel=function(id){
  if(id==='all' ? !ALLF_ON : (id!=='outside' && !levelOf(id))) return;
  if(S.enl&&S.level!==id) A.shrink();
  S.level=id; S.home=null; S.vb=null; S.sel=null; info(null); render(); emit('level',id);
};
A.selectRoom=function(id){
  var r=roomById(id); if(!r) return;
  if(S.level!==r.l && S.level!=='all'){ S.level=r.l; S.home=null; S.vb=null; }
  S.sel=id; render(); info(r); emit('select',id); clearOf(r);
};
A.deselect=function(){ S.sel=null; info(null); if(S.svg) [].forEach.call(S.svg.querySelectorAll('.bl-sel'),function(n){ n.classList.remove('bl-sel'); }); };
// a room picked stays in the free part of the screen: it is moved (never zoomed) out from under the dock, the room card or the name chip, and a room from the card list is brought in at a close zoom
function clearOf(r,closeUp){
  if(!docked()||!S.vb||!S.home||!r||!S.root||S.root.hidden) return;
  var rr=S.root.getBoundingClientRect(), W=rr.width, H=rr.height, fb=freeBox(), q=V(centroid(r.p)), vb=S.vb, k=vb[3]/H, go=S.level==='all'&&S.grid&&S.grid.off[r.l];
  if(go) q=[q[0]+go[0],q[1]+go[1]];                                      // (All floors: the room where its floor is laid out)
  if(closeUp){ var w=Math.min(vb[2],S.home[2]*.55); vb[2]=w; vb[3]=w*H/W; k=vb[3]/H; vb[0]=q[0]-W/2*k; vb[1]=q[1]-(fb.top+fb.bot)/2*k; applyVB(); return; }
  var px=(q[0]-vb[0])/k, py=(q[1]-vb[1])/k, dy=0, dx=0;
  if(py>fb.bot-24) dy=py-(fb.top+fb.bot)/2; else if(py<fb.top+8) dy=py-(fb.top+fb.bot)/2;
  if(px<24) dx=px-W*.3; else if(px>W-24) dx=px-W*.7;
  if(dx||dy){ vb[0]+=dx*k; vb[1]+=dy*k; applyVB(); }
}
A.focusRoom=function(id){ var r=roomById(id); if(!r) return; A.selectRoom(id); clearOf(r,true); };
// ── enlarge (Luke 2026-11-13: "we need the ability to enlarge nodes in memory blueprint") ──
// As the Atlas (palace_world.py): the timeline's own card is borrowed from the hidden board into a layer over the plan, beside the chip of its room, at
// the timeline's enlarge (zoom FOCUS_K; a phone 1, as the Atlas's), and given back when it shrinks. It never sits under the chrome: engine_patches.py's
// enlarge-safe-box (window._altoSafeBox) measures it, and only when today's box would cross the chrome is the box made smaller, evenly and just enough
// (the text keeps its size and scrolls inside). A click on it opens its page; Esc, the ✕ or a click on the plan shrinks it; the arrows hop card by card.
function ordered(){ var d=A.data||{}, nd=d.nodes||{}; return (d.order||Object.keys(nd)).filter(function(id){ var n=nd[id]; return n&&n.r&&roomById(n.r); }); }
function pageZ(){ var de=document.documentElement; return (parseFloat(getComputedStyle(de).zoom)||1)*(parseFloat(getComputedStyle(document.body).zoom)||1); }   // (the page's own zoom: css px -> screen px)
// a phone's page has no enlarge-safe-box (the engine's desktop focus code carries it): the same measure, the Blueprint's bars and the page's fixed ones, done here
function chromeEls(){ var list=[];   // the page's fixed bars and the Blueprint's own (name card, tabs, zoom, dock, footer, an open sheet)
  [].forEach.call(document.body.children,function(c){ if(c===S.root||c.id==='world'||/^(SCRIPT|STYLE)$/.test(c.tagName)) return; var cs=getComputedStyle(c); if(/^(fixed|absolute|sticky)$/.test(cs.position)&&cs.display!=='none'&&cs.visibility!=='hidden'&&+cs.opacity>0) list.push(c); });
  [].forEach.call(S.root.querySelectorAll('.bl-ui:not([hidden]),.bl-tabs,.bl-zoom'),function(c){ var cs=getComputedStyle(c); if(cs.display!=='contents'&&cs.display!=='none') list.push(c); });
  return list.filter(function(c){ var r=c.getBoundingClientRect(); return r.width>1&&r.height>1&&r.width*r.height<.4*innerWidth*innerHeight; }); }
function phoneBox(x0,x1){ var vw=innerWidth, vh=innerHeight, B={l:0,t:0,r:vw,b:vh}, M=12, list=chromeEls();
  list.forEach(function(c){ var r=c.getBoundingClientRect(), w=Math.min(r.right,vw)-Math.max(r.left,0), h=Math.min(r.bottom,vh)-Math.max(r.top,0); if(w<=1||h<=1||w*h>=.4*vw*vh) return;
    if(h>2*w&&(r.left>vw*.6||r.right<vw*.4)){ if(r.left>vw/2) B.r=Math.min(B.r,r.left); else B.l=Math.max(B.l,r.right); return; }   // a rail down a side
    if(r.right<=x0||r.left>=x1) return; if((r.top+r.bottom)/2<vh/2) B.t=Math.max(B.t,r.bottom); else B.b=Math.min(B.b,r.top); });
  B.l+=M; B.t+=M; B.r-=M; B.b-=M; return B; }
function sBox(x0,x1){ var SB=window._altoSafeBox; return SB?SB.box(x0,x1):phoneBox(x0,x1); }
function enlK(){ return isDesk()?((window._altoSafeBox&&window._altoSafeBox.K)||1.7):1; }
function enlGive(){ var E=S.enl; if(!E) return; S.enl=null; var n=E.node, c=E.card, SB=window._altoSafeBox;
  if(c){ if(SB) SB.clear(c); c.style.zoom=''; }
  (S.chips||[]).forEach(function(p){ p.classList.remove('bl-under'); });
  n.classList.remove('bl-bnode'); n.style.removeProperty('width'); if(E.par&&E.par.isConnected) E.par.insertBefore(n,E.nxt&&E.nxt.parentNode===E.par?E.nxt:null); else n.remove();
  var w=E.w; w.classList.add('bl-out'); setTimeout(function(){ w.remove(); },reduced()?0:200); }
function reduced(){ return !!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches); }
A.enlarged=function(){ return S.enl?S.enl.id:null; }; A.refit=function(){ enlFit(); };
A.enlarge=function(id){
  var d=A.data, n=d&&d.nodes&&d.nodes[id], r=n&&n.r&&roomById(n.r); if(!r||!S.root) return false;
  var node=document.getElementById('node-'+id); if(!node){ openNode(id); return false; }
  if(S.enl&&S.enl.id===id) return true;
  closeSheets(); info(null); enlGive();
  if(S.level!=='all'&&S.level!==r.l){ S.level=r.l; S.home=null; S.vb=null; S.sel=r.id; render(); emit('level',r.l); }
  else { S.sel=r.id; [].forEach.call(S.svg.querySelectorAll('.bl-sel'),function(e){ e.classList.remove('bl-sel'); }); var rp=S.svg.querySelector('[data-room="'+r.id+'"]'); if(rp) rp.classList.add('bl-sel'); }
  var w=h('div',{'class':'bl-enl bl-grow','data-node':id,'data-not-chrome':''}), xb=h('button',{'class':'bl-enlx',type:'button','aria-label':'Close (Esc)',title:'Close (Esc)'},w);
  xb.innerHTML=IC.x; S.root.insertBefore(w,S.head);
  var E=S.enl={id:id,room:r.id,w:w,node:node,card:node.querySelector('.node-card'),par:node.parentNode,nxt:node.nextSibling};
  var pc=getComputedStyle(node.parentNode), cw=E.card&&E.card.offsetWidth;          // the board's type and the card's width there come with it: the same card as a timeline enlarge
  w.style.fontFamily=pc.fontFamily; w.style.fontSize=pc.fontSize; w.style.lineHeight=pc.lineHeight; w.style.color=pc.color;
  node.classList.add('bl-bnode'); w.appendChild(node); if(S.fmo) S.fmo.observe(node,{attributes:true,subtree:true,attributeFilter:['class']}); if(cw) node.style.setProperty('width',cw+'px','important');
  xb.addEventListener('click',function(e){ e.stopPropagation(); A.shrink(); });
  w.addEventListener('click',function(e){ if(e.target.closest('a,button,input,textarea,select,[contenteditable="true"]')) return; e.stopPropagation(); openNode(id); },true);
  w.addEventListener('wheel',function(e){ var c=E.card; S.zt=performance.now(); if(e.ctrlKey||e.metaKey||!c||c.scrollHeight<=c.clientHeight+1) e.preventDefault(); e.stopPropagation(); },{passive:false});   // a wheel over it scrolls it, never the page or the plan
  ['pointerdown','pointerup','gesturestart','gesturechange','gestureend'].forEach(function(t){ w.addEventListener(t,function(e){ if(t.indexOf('gesture')===0){ e.preventDefault(); S.zt=performance.now(); } e.stopPropagation(); },{passive:false}); });
  enlFit(); clearOf(r);
  requestAnimationFrame(function(){ w.classList.remove('bl-grow'); });
  emit('enlarge',id); emit('select',r.id); return true;
};
A.shrink=function(){ if(!S.enl) return; enlGive(); S.sel=null; if(S.svg) [].forEach.call(S.svg.querySelectorAll('.bl-sel'),function(e){ e.classList.remove('bl-sel'); }); emit('enlarge',null); };
A.hop=function(dir){ var l=ordered(); if(!l.length) return null; var i=S.enl?l.indexOf(S.enl.id):-1, j=i<0?(dir<0?l.length-1:0):(i+(dir<0?-1:1)+l.length)%l.length; A.enlarge(l[j]); return l[j]; };
A.tour=function(i){ var l=ordered(); return l[i]?A.enlarge(l[i]):false; };
function enlAnchor(){ var E=S.enl, rr=S.root.getBoundingClientRect(), p=null;
  (S.chips||[]).forEach(function(c){ if(c._n&&c._n.id===E.id) p=c; });
  if(p){ var b=p.getBoundingClientRect(); if(b.width) return {x:b.left+b.width/2,y:b.top+b.height/2,h:b.height}; }
  var r=roomById(E.room), t=scr(), q=r&&V(centroid(r.p)), o=S.grid&&S.grid.off&&r&&S.grid.off[r.l]; if(!q) return {x:rr.left+rr.width/2,y:rr.top+rr.height/2,h:0};
  if(o) q=[q[0]+o[0],q[1]+o[1]]; return {x:rr.left+q[0]*t.s+t.x,y:rr.top+q[1]*t.s+t.y,h:0}; }
// measure (once per enlarge, resize or chrome change): today's enlarged box, and the box the safe-box rule lets it have
function enlFit(){ var E=S.enl, SB=window._altoSafeBox; if(!E||!E.card) return; var c=E.card, K=enlK(), w=E.w;
  if(SB) SB.clear(c); c.style.zoom=''; w.style.scale='1'; w.style.width='';                          // (measured whole, not while it grows out of its chip)
  var w0=c.offsetWidth, h0=c.offsetHeight; c.style.zoom=K>1?String(K):''; var hK=c.offsetHeight, top=E.card.getBoundingClientRect().top-w.getBoundingClientRect().top;
  var Z=pageZ(), W=w0*K*Z, H=hK*K*Z, a=enlAnchor(), sb=sBox;
  var f=1, sw=1e9, sh=1e9;
  for(var it=0;it<4;it++){ var Wc=W*f, B1=sb(a.x-Wc/2,a.x+Wc/2), x=Math.max(B1.l,Math.min(B1.r-Wc,a.x-Wc/2)), B2=sb(x,x+Wc), f1=f;   // where the box would stand decides which bars it must clear: settled in a few rounds
    var gg=14+(a.h||0)/2; sw=Math.min(sw,B2.r-B2.l); sh=Math.min(sh,B2.b-B2.t-top,Math.max(a.y-gg-B2.t,B2.b-(a.y+gg))-top);   // (above or below its own chip, never over it)
    if(W>sw||H>sh) f=Math.max(Math.min(1,sw/W,sh/(h0*K*Z)),K>1?1/K:.5);   // (a phone's card is not enlarged: it may narrow to fit beside the floor rail, its text reflowing)                  // width and height together (the small card's shape), never narrower than the small card
    if(Math.abs(f-f1)<1e-3) break; }
  if(f<1||H>sh){ c._sf={w:w0,h:h0,f:f,hmax:Math.max(40,sh)/(K*Z)}; if(SB) SB.fit(c,K); else { c.style.width=(w0*f)+'px'; c.style.height=Math.min(h0*f,sh/(K*Z))+'px'; } c.classList.add('alto-sf'); }
  var q=c.getBoundingClientRect(); w.style.width=(q.width/Z).toFixed(1)+'px'; w.style.scale=''; E.W=q.width; E.H=q.height+top; E.top=top; E.Z=Z; enlPlace(); }   // (the layer as wide as the zoomed card: its close button at the card's own corner)
// every frame of a pan or zoom: the card rides its chip (above it, else below), held inside the safe box
function enlPlace(){ var E=S.enl, SB=window._altoSafeBox; if(!E||E.W==null) return; var a=enlAnchor(), W=E.W, H=E.H, rr=S.root.getBoundingClientRect(), g=14+(a.h||0)/2;
  var B=sBox(a.x-W/2,a.x+W/2);
  var x=Math.max(B.l,Math.min(B.r-W,a.x-W/2)); B=sBox(x,x+W);
  var up=a.y-g-B.t, dn=B.b-(a.y+g), y=H<=up?a.y-g-H:H<=dn?a.y+g:up>=dn?Math.max(B.t,a.y-g-H):Math.min(a.y+g,B.b-H);   // above its chip, else below, never over it
  var Z=E.Z||1; E.x=x; E.y=y; E.w.style.transform='translate('+((x-rr.left)/Z).toFixed(1)+'px,'+((y-rr.top)/Z).toFixed(1)+'px)'; E.w.style.transformOrigin=((a.x-x)/Z).toFixed(1)+'px '+((a.y-y)/Z).toFixed(1)+'px';
  // Art 2026-11-14: no other chip shows through or over the card or its close button: one under it is hidden (its own chip stays, beside it)
  (S.chips||[]).forEach(function(p){ var q=p.getBoundingClientRect(), on=p._n&&p._n.id!==E.id&&q.right>x-2&&q.left<x+W+2&&q.bottom>y-2&&q.top<y+H+2; if(p.classList.contains('bl-under')!==on) p.classList.toggle('bl-under',on); }); }
// a card the board enlarges (a search hit, a link, a filter's card) is enlarged here; one the engine enlarges because of a pinch on the plan is let go
function watchBoard(){ var w=document.getElementById('world'); if(!w||!window.MutationObserver) return;
  var exit=function(){ if(window._focusedNodeId&&window.exitFocus){ try{ window.exitFocus(); }catch(x){} } };
  var go=function(id){ if(!S.root||S.root.hidden||document.documentElement.classList.contains('detail-open')) return; var n=A.data&&A.data.nodes&&A.data.nodes[id]; exit(); if(n&&n.r) A.enlarge(id); };
  new MutationObserver(function(ms){ var hit=null, foc=null;
    ms.forEach(function(m){ var e=m.target, c=e.classList, was=' '+(m.oldValue||'')+' '; if(!c||!e.id||e.id.indexOf('node-')!==0) return;
      if(c.contains('search-flash')&&was.indexOf(' search-flash ')<0) hit=e.id.slice(5); else if(c.contains('focused')&&was.indexOf(' focused ')<0) foc=e.id.slice(5); });
    if(hit) go(hit); else if(foc) setTimeout(function(){ if(performance.now()-(S.zt||-1e9)<600) exit(); else go(foc); },0);
  }).observe(w,{attributes:true,subtree:true,attributeFilter:['class'],attributeOldValue:true}); }
A.enterFPV=function(roomId,opts){
  if(!FPV_ON) return 'off';
  opts=opts||{};
  var ctx={plan:A.plan,data:A.data,room:roomId,slot:opts.slot||null,node:opts.node||null,from:opts.from||'link'};
  emit('fpv',ctx);
  if(fpvImpl && typeof fpvImpl.enter==='function'){ try{ return fpvImpl.enter(roomId,ctx); }catch(x){ } }
  if(!fpvImpl && FPV_URL && !S.fpvTried && A.plan){         // the first-person view is its own hosted script, fetched the first time someone walks in
    S.fpvTried=1; if(S.fpvNote) S.fpvNote.textContent='Opening the first-person view\u2026';
    var get=function(){ return fetch(FPV_URL,{credentials:'same-origin'}).then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.text(); }); };
    get().catch(function(){ return new Promise(function(ok){ setTimeout(ok,1200); }).then(get); }).then(function(t){          // one retry: a dropped request is not a missing file
      var sc=document.createElement('script'); sc.text=t; (document.head||document.documentElement).appendChild(sc); if(sc.parentNode) sc.parentNode.removeChild(sc);
      if(S.fpvNote) S.fpvNote.textContent=''; if(fpvImpl) A.enterFPV(roomId,opts); else noFPV(roomId,opts);
    }).catch(function(){ noFPV(roomId,opts); });
    return 'loading';
  }
  noFPV(roomId,opts);
  return false;
};
function noFPV(roomId,opts){
  try{ window.dispatchEvent(new CustomEvent('alto-building-fpv',{detail:{room:roomId,opts:opts}})); }catch(x){}
  if(S.fpvNote) S.fpvNote.textContent='The first-person view is not available yet.';
}
// where the walker stood when the first-person view closed: a dot with a view cone on that level's plan
A.showWalker=function(pos){ if(!pos||!A.plan) return; A.walker=pos; if(pos.l&&levelOf(pos.l)&&S.level!==pos.l){ S.level=pos.l; S.home=null; S.vb=null; render(); } else drawWalker(); if(pos.room) { S.sel=pos.room; var r=roomById(pos.room); render(); if(r) info(r); } };
function drawWalker(){ var g=S.svg&&S.svg.querySelector('.bl-walker'); if(g) g.remove(); var w=A.walker; if(!w||!S.view||S.level!==w.l) return;
  var a=(w.yaw||0)*Math.PI/180, x=w.x, y=w.y, c=Math.cos(a), s=Math.sin(a), L=3.2, sp=.55;
  g=el('g',{'class':'bl-walker','pointer-events':'none'},S.geo||S.view);
  el('path',{d:'M'+P([x,y])+'L'+P([x+L*Math.cos(a-sp),y+L*Math.sin(a-sp)])+'A'+L+' '+L+' 0 0 0 '+P([x+L*Math.cos(a+sp),y+L*Math.sin(a+sp)])+'Z','class':'bl-cone'},g);
  el('circle',{cx:f2(x),cy:f2(-y),r:.55,'class':'bl-me'},g); }
window.addEventListener('alto-building-fpv-pos',function(e){ A.walker=e.detail; });
window.addEventListener('alto-building-fpv-exit',function(e){ A.walker=e.detail; });
A.registerFPV=function(impl){ fpvImpl=impl||null; };
A.show=function(){ if(S.root){ S.root.hidden=false; setTop(); applyVB(); } document.documentElement.classList.add('bldg-open'); };
A.hide=function(){ if(S.root) S.root.hidden=true; document.documentElement.classList.remove('bldg-open','bl-lift','bl-lift-l'); };
function walking(){ try{ var f=window.AltoBuildingFPV, st=f&&f.state(); return !!(st&&st.on); }catch(x){ return false; } }
/* The reader's filters: the engine (hidden board) marks a card it hides .dimmed / .ent-dimmed / .rel-dimmed. outOf() reads that once per change, applyDim() paints it
   on whatever is drawn (chips, card-list rows, rooms, names); the drawing code calls applyDim() after it draws. */
function outOf(id){ if(typeof window._altoShown==='function') return !window._altoShown(id);   // the one answer to "is this card shown?" (filter_panel.py); the classes only where a page has none
  var e=document.getElementById('node-'+id), c=e&&e.querySelector('.node-card'); return !!(c&&(c.classList.contains('dimmed')||c.classList.contains('ent-dimmed')||c.classList.contains('rel-dimmed'))); }
function applyDim(){
  var root=S.root; if(!root||!A.data||!A.data.nodes) return; var out=S.out||{}, tog=function(e,on){ if(e.classList.contains('bl-dim')!==on) e.classList.toggle('bl-dim',on); };
  [].forEach.call(root.querySelectorAll('.bl-pill[data-node],.bl-cards button[data-node]'),function(e){ tog(e,!!out[e.getAttribute('data-node')]); });
  var gone={}; for(var r in S.nodesByRoom){ var l=S.nodesByRoom[r]; gone[r]=l.length>0&&l.every(function(n){ return out[n.id]; }); }
  [].forEach.call(root.querySelectorAll('.bl-room[data-room],[data-lab]'),function(e){ tog(e,!!gone[e.getAttribute('data-room')||e.getAttribute('data-lab')]); });
  if(S.level==='all'){ var any=false; for(var kk in out){ any=true; break; }
    [].forEach.call(root.querySelectorAll('.bl-cell[data-level]'),function(c){ var L=c.getAttribute('data-level'), lit=0;
      (A.plan.rm||[]).forEach(function(r){ if(r.l===L) (S.nodesByRoom[r.id]||[]).forEach(function(n){ if(!out[n.id]) lit++; }); });
      var t=c.querySelector('.bl-litt'); if(t&&t.textContent!==lit+' lit') t.textContent=lit+' lit'; tog2(c,'bl-filtering',any); tog2(c,'bl-zero',any&&!lit);
      [].forEach.call(root.querySelectorAll('[data-fade="'+L+'"]'),function(e){ tog2(e,'bl-cellfade',any&&!lit); }); }); }
}
function tog2(e,cls,on){ if(e.classList.contains(cls)!==on) e.classList.toggle(cls,on); }
function watchFilter(){ var w=document.getElementById('world'), t=0; if(!w||S.filterWatch) return; S.filterWatch=1;
  var sync=function(){ var o={}, sig='', d=A.data&&A.data.nodes||{}; for(var id in d){ if(outOf(id)){ o[id]=1; sig+=id+','; } } if(sig===S.outSig) return; S.outSig=sig; S.out=o; applyDim(); };
  S.fmo=new MutationObserver(function(){ clearTimeout(t); t=setTimeout(sync,60); }); S.fmo.observe(w,{attributes:true,subtree:true,attributeFilter:['class']});   // (an enlarged card, borrowed off the board, is watched too: A.enlarge)
  S.syncDim=sync; sync();
}
function watchDetail(){ // a card's page closed: back to the blueprint (the walk, when on, takes itself back)
  var de=document.documentElement, was=de.classList.contains('detail-open');
  S.mo=new MutationObserver(function(){ var o=de.classList.contains('detail-open'); if(was&&!o&&A.plan&&S.root&&S.root.hidden&&!walking()) A.show(); was=o; });
  S.mo.observe(de,{attributes:true,attributeFilter:['class']});
}
A.toggle=function(){ if(S.root&&S.root.hidden) A.show(); else A.hide(); };
A.load=function(plan){
  A.plan=plan; orient(plan);
  var bb=A.geometry.bounds(plan,null)||[0,0,10,10]; plan._area=(bb[2]-bb[0])*(bb[3]-bb[1]);
  index(); emit('plan',plan); build();
};
function index(){
  S.nodesByRoom={}; var d=A.data; if(!d||!d.nodes) return;
  (d.order||Object.keys(d.nodes)).forEach(function(id){ var n=d.nodes[id]; if(!n||!n.r) return; (S.nodesByRoom[n.r]=S.nodesByRoom[n.r]||[]).push({id:id,n:n.n,t:n.t,a:n.a,s:n.s||null}); });
}
function setTop(){ // under the page's title bar and nav, which settle (slide in) a moment after load
  if(!S.root) return;
  var top=0, de=document.documentElement, desk=!de.classList.contains('mobile')&&!de.classList.contains('pmin');
  if(!desk) ['title-bar','nav'].forEach(function(id){ var e=document.getElementById(id); if(!e) return; var b=e.getBoundingClientRect(); if(b.height>0&&b.height<200&&b.top<80&&b.bottom>top) top=Math.round(b.bottom); });
  S.root.style.setProperty('--bl-top',top+'px');
  // a computer: the bottom of the lowest chip or group label on the page's bar (it wraps to a second row, or a third, in a narrow window), so the name chip and the plan stand below it, never over a chip
  var nb=46, nv=desk&&document.getElementById('nav'); if(nv) [].forEach.call(nv.querySelectorAll('button,.nav-group-label'),function(e){ var r=e.getBoundingClientRect(); if(r.width>0&&r.height>0&&r.top<300&&r.bottom>nb) nb=r.bottom; });
  var zr=S.root.getBoundingClientRect(), zz=(S.root.clientWidth&&zr.width/S.root.clientWidth)||1;   // (the page's own zoom, .8 on a computer: screen px -> css px)
  S.root.style.setProperty('--bl-nav',Math.round(nb/zz)+'px'); var ac=desk&&document.getElementById('account-btn'), ar0=ac&&ac.getBoundingClientRect(); if(ar0&&ar0.width>1) S.root.style.setProperty('--bl-acct',Math.round((ar0.right-zr.left)/zz+12)+'px'); dockH(); if(S.vb) applyVB(); hClamp();
}
/* The floating name card (Luke, 2026-11-12): drag it by its grip, or collapse it to a pill. Position and state are kept per timeline in this browser only
   (never synced); it stays inside the safe area and clear of the page's fixed chrome, re-clamped on drop, rotation and resize. */
/* The floor a reader picks (a tab, the A key or a floor's title) is kept per timeline in this browser only and reopens next time; tours and code moves are not kept */
function lvKey(){ return 'alto-bl-level:'+location.pathname+'|'+((A.data&&A.data.name)||''); }
function lvLoad(){ try{ return localStorage.getItem(lvKey()); }catch(e){ return null; } }
function lvPick(id){ A.selectLevel(id); if(S.level===id){ try{ localStorage.setItem(lvKey(),id); }catch(e){} } }
function hKey(){ return 'alto-bl-head:'+location.pathname+'|'+((A.data&&A.data.name)||''); }
function hLoad(){ try{ var v=JSON.parse(localStorage.getItem(hKey())||'null'); return (v&&typeof v==='object')?v:{}; }catch(e){ return {}; } }
function hSave(){ try{ localStorage.setItem(hKey(),JSON.stringify({x:S.hp&&!S.auto?S.hp.x:null,y:S.hp&&!S.auto?S.hp.y:null,c:S.hcAuto?null:(S.hc?1:0)})); }catch(e){} }
function hInit(){ var v=hLoad(); S.hc=!!v.c; S.hcAuto=v.c==null&&innerHeight<500&&!isDesk();   /* B9 (phone audit 2026-11-26): on a phone on its side one floor opens with the label as its pill, so the plan, its tags and a card have the screen (All floors keeps it open, in flow); the reader's own open or closed wins */
  S.hp=(typeof v.x==='number'&&typeof v.y==='number'&&isFinite(v.x)&&isFinite(v.y))?{x:v.x,y:v.y}:null; }
function hZ(){ var r=S.root.getBoundingClientRect(); return (S.root.clientWidth&&r.width/S.root.clientWidth)||1; }
function hBounds(){
  var r=S.root.getBoundingClientRect(), cs=getComputedStyle(document.documentElement), zz=hZ(), pr=S.probe;
  if(!pr){ pr=S.probe=h('div',{'aria-hidden':'true'},S.root); pr.style.cssText='position:absolute;left:0;top:0;width:0;height:0;visibility:hidden;pointer-events:none;padding:env(safe-area-inset-top,0px) env(safe-area-inset-right,0px) env(safe-area-inset-bottom,0px) env(safe-area-inset-left,0px)'; }
  var pc=getComputedStyle(pr), sh=function(n){ return parseFloat(cs.getPropertyValue(n))||0; };
  var st=Math.max(parseFloat(pc.paddingTop)||0,sh('--sh-top')), sr=Math.max(parseFloat(pc.paddingRight)||0,sh('--sh-right')), sb=Math.max(parseFloat(pc.paddingBottom)||0,sh('--sh-foot')), sl=Math.max(parseFloat(pc.paddingLeft)||0,sh('--sh-left'));
  var dk=isDesk(), under=dk?(parseFloat(S.root.style.getPropertyValue('--bl-nav'))||0)*zz-4:(parseFloat(S.root.style.getPropertyValue('--bl-top'))||0)-r.top;
  var bar=0; ['title-bar'].forEach(function(id){ var e=document.getElementById(id), q=e&&e.getBoundingClientRect(); if(q&&q.width>1&&q.height>1&&q.height<200&&q.top<80&&q.bottom>bar) bar=q.bottom; });
  return {l:r.left+Math.max(sl,6),r:r.right-Math.max(sr,6),t:Math.max(r.top+Math.max(st+6,under+6),bar+8),b:r.bottom-Math.max(sb,6)};
}
function hObst(){
  var out=[], vw=innerWidth, vh=innerHeight, add=function(e){ if(!e||e===S.head||S.head.contains(e)) return; var r=e.getBoundingClientRect(); if(r.width<2||r.height<2) return;
    var cs=getComputedStyle(e); if(cs.visibility==='hidden'||cs.display==='none'||parseFloat(cs.opacity)<.05||cs.pointerEvents==='none') return; out.push({l:r.left-6,r:r.right+6,t:r.top-6,b:r.bottom+6}); };
  [].forEach.call(S.root.querySelectorAll('.bl-tabs,.bl-zoom,.bl-dock,.bl-dock .bl-btn,.bl-dock .bl-go,.bl-dock .bl-tab'),add);
  ['search-btn','info-btn','mode-toggle','edit-toggle','alto-edit-pill','account-btn','bg-toggle'].forEach(function(id){ add(document.getElementById(id)); });   /* (#nav and #title-bar are full-width containers: only what they show counts) */
  [].forEach.call(document.querySelectorAll('#nav button,#nav .nav-group-label,#nav a,#title-bar>*'),add);
  [].forEach.call(document.body.children,function(e){ if(e===S.root||e.id==='nav'||e.id==='title-bar') return; var cs=getComputedStyle(e); if(cs.position!=='fixed') return;
    var r=e.getBoundingClientRect(); if(r.width*r.height>.35*vw*vh) return; add(e); });
  return out;
}
function hSolve(x,y,w,hh,B,O){
  var cl=function(v,lo,hi){ return Math.max(lo,Math.min(v,Math.max(lo,hi))); }, fit=function(a,b){ return {x:cl(a,B.l,B.r-w),y:cl(b,B.t,B.b-hh)}; };
  var hit=function(p){ return O.some(function(o){ return p.x<o.r&&p.x+w>o.l&&p.y<o.b&&p.y+hh>o.t; }); };
  var p=fit(x,y); if(!hit(p)) return p;
  var xs=[p.x,B.l,B.r-w], ys=[p.y,B.t,B.b-hh]; O.forEach(function(o){ xs.push(o.l-w,o.r); ys.push(o.t-hh,o.b); });
  var best=null, bd=1e12; xs.forEach(function(a){ ys.forEach(function(b){ var q=fit(a,b); if(hit(q)) return; var d=Math.hypot(q.x-p.x,q.y-p.y); if(d<bd){ bd=d; best=q; } }); });
  return best;
}
function hPut(sx,sy){   /* screen px (the card's top-left) -> inline left/top in the root's css px */
  var r=S.root.getBoundingClientRect(), zz=hZ(), x=(sx-r.left)/zz, y=(sy-r.top)/zz;
  S.hp={x:Math.round(x*10)/10,y:Math.round(y*10)/10};
  S.head.style.setProperty('left',S.hp.x+'px','important'); S.head.style.setProperty('top',S.hp.y+'px','important'); S.head.style.setProperty('right','auto','important'); S.head.style.setProperty('bottom','auto','important');
}
function hDefault(){ S.hp=null; ['left','top','right','bottom','max-width'].forEach(function(k){ S.head.style.removeProperty(k); }); }
function headSlide(){   /* (All floors on a phone, any orientation: the name card sits in flow above the first floor and scrolls away with it, as the floors pan or zoom) */
  var h=S.head; if(!h) return; var f=S.level==='all'&&!isDesk()&&S.fitAll&&S.vb&&S.home&&S.root;
  if(!f||S.hp){ h.style.removeProperty('translate'); return; }
  var W=S.root.clientWidth||1, d=(S.home[1]-S.vb[1])*(W/S.vb[2])-(S.home[1]-S.fitAll[1])*(W/S.fitAll[2]); h.style.setProperty('translate','0 '+(Math.round(d*10)/10)+'px'); }
function hClamp(sx,sy){ if(S.head) S.head.style.removeProperty('translate'); hClamp0(sx,sy); headSlide(); }
function hClamp0(sx,sy){   /* settle the card where it is (or at a wanted screen position): in the safe area, clear of the chrome; no spot at all -> the default one */
  if(!S.root||S.root.hidden||!S.head||!S.head.firstChild) return;
  var rr=S.root.getBoundingClientRect(), zz=hZ();
  if(S.auto){ hDefault(); S.auto=false; }   /* a default spot that had to move is re-measured from the stylesheet's spot each time */
  if(sx==null&&!S.hp){ var d=S.head.getBoundingClientRect(); if(d.width<2) return; var q0=hSolve(d.left,d.top,d.width,d.height,hBounds(),hObst());
    if(q0&&(Math.abs(q0.x-d.left)>1||Math.abs(q0.y-d.top)>1)){
      /* first narrow the card so it stops short of the chrome beside it (the floor tabs); only when that leaves it too thin does it move */
      var lim=1e9; hObst().forEach(function(o){ if(o.l>d.left&&o.l<d.right&&o.t<d.bottom&&o.b>d.top&&o.l<lim) lim=o.l; });
      if(lim<1e9&&lim-d.left>=140){ S.head.style.setProperty('max-width',Math.floor((lim-d.left)/zz)+'px','important'); S.auto=true; }
      else{ hPut(q0.x,q0.y); S.auto=true; } }
    return; }
  if(sx==null){ sx=rr.left+S.hp.x*zz; sy=rr.top+S.hp.y*zz; }
  var hb=S.head.getBoundingClientRect(); if(hb.width<2) return;
  var q=hSolve(sx,sy,hb.width,hb.height,hBounds(),hObst());
  if(q) hPut(q.x,q.y); else hDefault();
}
function hMin(){ return !!S.hc||(!!S.hcAuto&&S.level!=='all'); }
function hApply(){
  var c=hMin(); S.head.classList.toggle('bl-min',c);
  if(S.hTog){ S.hTog.setAttribute('aria-expanded',c?'false':'true'); S.hTog.setAttribute('aria-label',c?'Open the blueprint label: '+S.hName:'Collapse the blueprint label to a pill'); S.hTog.title=c?'Open':'Collapse'; }
  if(S.hp) S.head.style.setProperty('left',S.hp.x+'px','important'),S.head.style.setProperty('top',S.hp.y+'px','important'),S.head.style.setProperty('right','auto','important'),S.head.style.setProperty('bottom','auto','important');
}
function hWire(gr,tg){
  tg.addEventListener('click',function(e){ e.stopPropagation(); S.hc=!hMin(); S.hcAuto=false; hApply(); hSave(); requestAnimationFrame(function(){ hClamp(); }); });
  ['pointerdown','pointerup','click','wheel'].forEach(function(t){ gr.addEventListener(t,function(e){ e.stopPropagation(); }); });
  gr.addEventListener('pointerdown',function(e){
    if(e.button>0) return; S.auto=false; var b=S.head.getBoundingClientRect();
    S.hd={id:e.pointerId,sx:e.clientX,sy:e.clientY,x:b.left,y:b.top,w:b.width,h:b.height,B:hBounds()};
    try{ gr.setPointerCapture(e.pointerId); }catch(x){} S.head.classList.add('bl-hdrag'); e.preventDefault();
  });
  gr.addEventListener('pointermove',function(e){
    var d=S.hd; if(!d||d.id!==e.pointerId) return; e.stopPropagation(); e.preventDefault();
    var B=d.B; hPut(Math.max(B.l,Math.min(d.x+e.clientX-d.sx,B.r-d.w)),Math.max(B.t,Math.min(d.y+e.clientY-d.sy,B.b-d.h)));
  });
  function end(e){ var d=S.hd; if(!d||d.id!==e.pointerId) return; e.stopPropagation(); S.hd=null; S.head.classList.remove('bl-hdrag'); try{ gr.releasePointerCapture(e.pointerId); }catch(x){}
    if(S.hp) hClamp(); hSave(); }
  gr.addEventListener('pointerup',end); gr.addEventListener('pointercancel',end);
  gr.addEventListener('keydown',function(e){
    var k=e.key, dx=k==='ArrowLeft'?-1:k==='ArrowRight'?1:0, dy=k==='ArrowUp'?-1:k==='ArrowDown'?1:0; if(!dx&&!dy) return;
    e.preventDefault(); e.stopPropagation(); S.auto=false; var b=S.head.getBoundingClientRect(), st=(e.shiftKey?48:16)*hZ();
    hClamp(b.left+dx*st,b.top+dy*st); hSave();
  });
}
function isDesk(){ var c=document.documentElement.classList; return !c.contains('mobile')&&!c.contains('pmin'); }
// the dock is drawn (a computer, or a phone trying it with html.bl-dock-phone): then the plan is fitted and kept above it, whatever turned it on
function docked(){ var d=S.dock; return !!(d&&getComputedStyle(d).display!=='contents'&&d.getBoundingClientRect().height>0); }
function dockH(){ if(S.dock&&S.root){ var b=S.dock.getBoundingClientRect(); if(b.height>0){ S.root.style.setProperty('--bl-dock-h',Math.round(b.height)+'px'); document.documentElement.style.setProperty('--bl-dock-h',Math.round(b.height)+'px'); } liftNow(); } }
/* the page's light/dark, INFO, search and edit circles sit bottom right and the account button bottom left: where the dock reaches under them (a narrow window) they stand just above it instead, and above an open card or sheet too */
function liftNow(){ var dt=document.documentElement, b=S.dock&&S.dock.getBoundingClientRect(); if(!b||!b.height||!isDesk()){ dt.classList.remove('bl-lift','bl-lift-l'); return; }
  var lo=1e9; ['search-btn','info-btn','mode-toggle','edit-toggle','alto-edit-pill'].forEach(function(id){ var e=document.getElementById(id), r=e&&e.getBoundingClientRect(); if(r&&r.width>1) lo=Math.min(lo,r.left); });
  var ac=document.getElementById('account-btn'), ar=ac&&ac.getBoundingClientRect(), card=0;
  [S.info,S.cards,S.credits].forEach(function(e){ if(e&&!e.hidden){ var r=e.getBoundingClientRect(); if(r.height>card) card=r.height; } });
  dt.classList.toggle('bl-lift',b.right>lo-10||card>0&&innerWidth<900); dt.classList.toggle('bl-lift-l',!!(ar&&ar.width>1&&b.left<ar.right+10));
  // each side is lifted from where it rests (the account button rests lower than the circles), so neither stands in the dock even when it wraps to two rows
  var rest=function(ids){ var lo=0; ids.forEach(function(id){ var e=document.getElementById(id), r=e&&e.getBoundingClientRect(); if(r&&r.width>1){ var ty=parseFloat((getComputedStyle(e).translate||'').split(' ')[1])||0; lo=Math.max(lo,r.bottom-ty); } }); return lo; };
  var up=function(lo){ return Math.round(Math.max(b.height+4,lo?lo-b.top+6:0)+(card?card+8:0))+'px'; };
  dt.style.setProperty('--bl-lift',up(rest(['search-btn','info-btn','mode-toggle','edit-toggle','alto-edit-pill'])));
  dt.style.setProperty('--bl-lift-a',up(rest(['account-btn']))); }
// the part of the root that is free of the dock, the room card and the name chip: [top,bottom] in root px (a plan placed in it is never under them)
function freeBox(){
  var r=S.root.getBoundingClientRect(), top=0, bot=r.height; if(!docked()) return {top:top,bot:bot,left:0,right:r.width};
  var d=S.dock&&S.dock.getBoundingClientRect(); if(d&&d.height) bot=Math.min(bot,d.top-r.top-14);
  [S.info,S.cards,S.credits].forEach(function(e){ if(e&&!e.hidden){ var b=e.getBoundingClientRect(); if(b.height) bot=Math.min(bot,b.top-r.top-10); } });
  var hb=S.head&&S.head.getBoundingClientRect(); top=(r.width<900&&hb&&hb.height)?hb.bottom-r.top+8:Math.max(52,(parseFloat(S.root.style.getPropertyValue('--bl-nav'))||0)+8);
  if(bot-top<r.height*.3){ bot=r.height-(d&&d.height?d.height+30:0); top=0; }
  return {top:top,bot:bot,left:0,right:r.width};
}
function build(){
  if(!S.root||!A.plan) return;
  var plan=A.plan;
  if(S.msg){ S.msg.remove(); S.msg=null; }
  while(S.tabs.firstChild) S.tabs.removeChild(S.tabs.firstChild);
  var lv=(plan.lv||[]).slice().sort(function(a,b){ return a.e-b.e; });
  var mk=function(id,label,tip){ var b=h('button',{'class':'bl-tab',type:'button','data-level':id,'aria-label':tip||('Level '+label),title:tip||('Level '+label)},S.tabs,label); b.addEventListener('click',function(){ lvPick(id); }); return b; };
  if((plan.ex&&((plan.ex.sh||[]).length||(plan.ex.tr||[]).length))){ var ob=mk('outside','Outside','Outside (O)'); if(isDesk()){ ob.innerHTML=IC.out+'<span class="bl-vh">Outside</span>'; ob.setAttribute('aria-label','Outside'); } }
  if(ALLF_ON&&lv.length>1){ var ab=mk('all','All','All floors (A)'); ab.classList.add('bl-all'); }
  lv.forEach(function(l){ mk(l.id,dec(l.lb||l.n)); });
  S.level=(plan.ex&&(plan.ex.sh||[]).length)?'outside':(lv[0]&&lv[0].id)||'outside';
  var en=(plan.en||[]).filter(function(e){ return e.k==='main'; })[0]||(plan.en||[])[0];
  if(en&&lv.some(function(l){ return l.id===en.l; })&&!(plan.ex&&(plan.ex.sh||[]).length)) S.level=en.l;
  if(plan.sp&&levelOf(plan.sp.l)) S.level=plan.sp.l;                                  /* open where the walk starts, not on an empty outline */
  if(ALLF_ON&&lv.length>1) S.level='all';                                             /* a blueprint opens on All floors (Luke B-1126-BLUEPRINT: "start off showing all levels") */
  var lvS=lvLoad(); if(lvS&&(lvS==='all'?ALLF_ON&&lv.length>1:(lvS==='outside'||levelOf(lvS)))) S.level=lvS;   /* the floor this reader last picked here wins over the default */
  while(S.head.firstChild) S.head.removeChild(S.head.firstChild);
  var nm=dec(plan.name||A.data.name||'Building'), bar=h('div',{'class':'bl-hbar'},S.head), gr=S.grip=h('button',{'class':'bl-hb bl-grip',type:'button','aria-label':'Move the blueprint label (drag, or arrow keys)',title:'Move'},bar);
  gr.innerHTML='<svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true"><circle cx="9" cy="6" r="1.7"/><circle cx="15" cy="6" r="1.7"/><circle cx="9" cy="12" r="1.7"/><circle cx="15" cy="12" r="1.7"/><circle cx="9" cy="18" r="1.7"/><circle cx="15" cy="18" r="1.7"/></svg>';
  var kb=h('div',{'class':'bl-kind'},bar); kb.innerHTML=MUSEUM_ICON; kb.appendChild(document.createTextNode((plan.kind==='museum'?'Memory Blueprint':'Memory Blueprint')));
  var tg=S.hTog=h('button',{'class':'bl-hb bl-hmin',type:'button'},bar); tg.innerHTML='<span class="bl-hmn"></span>'+SV+'<path d="M6 15l6-6 6 6"/></svg>'; tg.firstChild.textContent=nm; S.hName=nm;
  hWire(gr,tg);
  h('h2',null,S.head,nm);
  var n=0; for(var k in (A.data.nodes||{})) n++;
  h('p',null,S.head,n+(n===1?' card':' cards')+' placed in '+Object.keys(S.nodesByRoom).length+' rooms. Dashed outlines are approximate, blurred rooms estimated.');
  if(FPV_ON){ var wb=h('button',{'class':'bl-go bl-walk',type:'button'},S.head,'Walk in'); wb.addEventListener('click',function(){ A.enterFPV(null,{from:'plan'}); }); } if(FPV_ON&&plan.ex&&(plan.ex.sh||[]).length&&plan.sp){ var wo=h('button',{'class':'bl-go bl-walk bl-alt',type:'button'},S.head,'Start outside'); wo.addEventListener('click',function(){ A.enterFPV(null,{from:'plan',outside:true}); }); }
  if(S.walkAlt){ S.walkAlt.remove(); S.walkAlt=null; }
  if(FPV_ON&&plan.ex&&(plan.ex.sh||[]).length&&plan.sp){ var wa=S.walkAlt=h('button',{'class':'bl-go bl-alt bl-dk',type:'button','aria-label':'Start outside the building',title:'Start outside the building'}); wa.innerHTML=IC.out; S.dock.insertBefore(wa,S.walkBtn); wa.addEventListener('click',function(){ A.enterFPV(null,{from:'plan',outside:true}); }); }
  closeSheets(); S.home=null; S.vb=null; render(); footer(); brand(); setTimeout(brand,600); setTimeout(brand,2500); dockH();
  hApply(); [0,300,1200,2600].forEach(function(t){ setTimeout(hClamp,t); });
}
function footer(){
  if(!S.root) return;
  var old=S.root.querySelectorAll('.bl-foot,.bl-credits'); for(var i=0;i<old.length;i++) old[i].remove();
  var plan=A.plan, src=(plan.src||[]).filter(function(x){ return x.cr; }), d=A.data||{};
  var line=src.map(function(x){ return dec(x.cr); }).join(' ');
  var f=src.length||(plan.ca||[]).length?h('div',{'class':'bl-ui bl-foot',role:'button',tabindex:'0',title:'Key and credits'},S.root,line||'Key and credits'):null;
  var box=S.credits=h('div',{'class':'bl-ui bl-credits',hidden:'',role:'dialog','aria-label':'Key and credits'},S.root);
  var xb=h('button',{'class':'bl-x',type:'button','aria-label':'Close','title':'Close (Esc)'},box); xb.innerHTML=IC.x; xb.addEventListener('click',function(e){ e.stopPropagation(); closeSheets(); });
  h('h3',null,box,'Key');
  h('h3',null,box,'Chip colours');                                   // what the colours of the cards mean: the timeline's Parts
  var usedAct={}; Object.keys(d.nodes||{}).forEach(function(id){ var c=d.nodes[id]; if(c&&c.r!=null) usedAct[c.a]=1; });
  (d.acts||[]).forEach(function(a,ai){ if(!usedAct[ai]||!a) return; var k=h('div',{'class':'bl-key'},box); var sw=h('i',null,k); if(a.c) sw.style.background=a.c; sw.style.borderRadius='7px'; h('span',null,k,dec(a.n||('Part '+(ai+1)))); });
  h('h3',null,box,'Lines');
  h('p',null,box,'Solid outlines: drawn from a plan or published dimensions. Dashed outlines: approximate. Blurred rooms: estimated. Dotted accent outlines: modern spaces placed from published sizes.');
  var used={}; (plan.rm||[]).forEach(function(r){ if(r.ca) used[r.ca]=1; });
  var hasCa=(plan.ca||[]).some(function(a){ return used[a.id]; }); if(hasCa) h('h3',null,box,'Collections');
  (plan.ca||[]).forEach(function(a){ if(!used[a.id]) return; var k=h('div',{'class':'bl-key'},box); var sw=h('i',null,k); sw.style.background=a.c; h('span',null,k,dec(a.n)); });
  if(src.length||plan.n) h('h3',null,box,'Credits');
  src.forEach(function(x){ var cr=h('p',{'class':'bl-cr',title:'Show all'},box,dec(x.cr)); cr.addEventListener('click',function(){ cr.classList.toggle('open'); }); });
  if(plan.n) h('p',{'class':'bl-note'},box,dec(plan.n));
  if(f){ f.addEventListener('click',function(e){ e.stopPropagation(); footClear(); box.hidden=!box.hidden; });
    f.addEventListener('keydown',function(e){ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); footClear(); box.hidden=!box.hidden; } }); }
  requestAnimationFrame(footClear);
}
/* a Memory Palace in a building is told apart from the city one by its name and a symbol (columns and a pediment): the back button and nav say "Memory Blueprint" / "Memory Blueprint" */
function brand(){
  if(!A.plan) return; var nm=A.plan.kind==='museum'?'Memory Blueprint':'Memory Blueprint';
  var set=function(sel,pre){ [].forEach.call(document.querySelectorAll(sel),function(e){ e.innerHTML=pre+MUSEUM_ICON+nm; }); };
  set('#nav-timeline','\u21a9 '); [].forEach.call(document.querySelectorAll('#drawer-timeline-btn .drawer-label'),function(e){ e.textContent='Back to the '+nm; });
  [].forEach.call(document.querySelectorAll('#desk-back'),function(e){ e.setAttribute('aria-label','Back to the '+nm); e.title='Back to the '+nm; });
}
function nomsg(t){ if(!S.msg){ S.msg=h('div',{'class':'bl-msg'},S.root); } S.msg.textContent=t; }

// one sheet at a time above the dock: the card list or the key
function footClear(){ // a phone: the credits line runs between the page's bottom tiles (FIND, MENU), never under them; the Key sheet opens above them
  var f=S.root&&S.root.querySelector('.bl-foot'), bx=S.credits; if(!f&&!bx) return;
  if(isDesk()){ if(f){ f.style.paddingLeft=f.style.paddingRight=''; } if(bx) bx.style.bottom=''; return; }
  var rr=S.root.getBoundingClientRect(), vw=innerWidth, vh=innerHeight, pl=10, pr=10, lo=rr.bottom, fr=f&&f.getBoundingClientRect();
  [].forEach.call(document.body.children,function(c){ if(c===S.root||c.id==='world'||/^(SCRIPT|STYLE)$/.test(c.tagName)) return; var cs=getComputedStyle(c); if(!/^(fixed|absolute|sticky)$/.test(cs.position)||cs.display==='none'||cs.visibility==='hidden'||!(+cs.opacity>0)) return;
    var q=c.getBoundingClientRect(); if(q.width<2||q.height<2||q.width>vw*.45||q.top<vh/2) return;   // (a small tile in the bottom half: FIND, MENU)
    lo=Math.min(lo,q.top);
    if(fr&&q.bottom>fr.top&&q.top<fr.bottom){ if((q.left+q.right)/2<vw/2) pl=Math.max(pl,q.right-rr.left+8); else pr=Math.max(pr,rr.right-q.left+8); } });
  if(f){ f.style.paddingLeft=pl+'px'; f.style.paddingRight=pr+'px'; }
  if(bx) bx.style.bottom=Math.max(22,Math.round(rr.bottom-lo+10))+'px'; }
function closeSheets(){ if(S.cards) S.cards.hidden=true; if(S.credits) S.credits.hidden=true; if(S.cardsBtn) S.cardsBtn.classList.remove('on'); if(S.keyBtn) S.keyBtn.classList.remove('on'); }
function sheet(w){
  var box=w==='cards'?S.cards:S.credits, was=box&&!box.hidden; closeSheets(); if(!box||was) return;
  if(w==='cards') cardList(); box.hidden=false; (w==='cards'?S.cardsBtn:S.keyBtn).classList.add('on'); A.deselect();
}
function openRoomList(r){ closeSheets(); S.cardsRoom=r.id; sheet('cards'); }   // a room's count badge: the cards in that room
function cardList(){ // every card by its number and Part colour; picking one flies to its room (a room's badge lists that room's cards only)
  var box=S.cards, only=S.cardsRoom; S.cardsRoom=null; while(box.firstChild) box.removeChild(box.firstChild); h('h3',null,box,only?'Cards in this room':'Cards, in order');
  var d=A.data||{}, ids=d.order||Object.keys(d.nodes||{}), n=0;
  ids.forEach(function(id){ var c=d.nodes&&d.nodes[id]; if(!c||(only&&c.r!==only)) return; n++;
    var b=h('button',{type:'button','data-node':id},box), t=b.appendChild(document.createElement('b')); t.textContent=String(c.n); var col=d.acts&&d.acts[c.a]&&d.acts[c.a].c; if(col) t.style.setProperty('--bl-tint',col);
    h('span',null,b,dec(c.t)); if(!c.r) b.title='Not placed in a room yet';
    b.addEventListener('click',function(){ closeSheets(); if(c.r) A.enlarge(id); }); });
  if(!n) h('p',{'class':'bl-note'},box,'No cards yet.');
  applyDim();
}
function keys(){ // +/- zoom, 0 fit, 1-9 floors, O outside, C cards, K key, W walk in, Esc closes (never while typing, or with a detail page open)
  window.addEventListener('keydown',function(e){   // the arrows hop card by card and Esc shrinks: heard first (window capture), so the hidden board never moves for them
    if(!S.root||S.root.hidden||e.metaKey||e.ctrlKey||e.altKey||document.documentElement.classList.contains('detail-open')) return;
    var t=e.target, tn=t&&t.tagName, k=e.key; if(tn==='INPUT'||tn==='TEXTAREA'||tn==='SELECT'||(t&&t.isContentEditable)||(t&&t.closest&&t.closest('.bl-head,[role=dialog]'))) return;
    if(k==='Escape'&&S.enl) A.shrink(); else if(/^Arrow(Left|Right|Up|Down)$/.test(k)) A.hop(k==='ArrowLeft'||k==='ArrowUp'?-1:1); else return;
    e.preventDefault(); e.stopPropagation(); },true);
  document.addEventListener('keydown',function(e){
    if(!S.root||S.root.hidden||e.metaKey||e.ctrlKey||e.altKey||document.documentElement.classList.contains('detail-open')) return;
    var t=e.target, tn=t&&t.tagName; if(tn==='INPUT'||tn==='TEXTAREA'||tn==='SELECT'||(t&&t.isContentEditable)) return;
    var k=e.key, r=svgBox(), cx=r.left+r.width/2, cy=r.top+r.height/2, ok=true, lvb;
    if(k==='+'||k==='=') zoomGlide(.7,cx,cy); else if(k==='-'||k==='_'||k==='\u2212') zoomGlide(1.4,cx,cy);
    else if(k==='0'){ cancelAnimationFrame(S.zg); fit(); applyVB(); }
    else if(/^[1-9]$/.test(k)){ lvb=S.tabs.querySelectorAll('.bl-tab:not([data-level="outside"]):not([data-level="all"])')[+k-1]; if(lvb) lvb.click(); else ok=false; }
    else if(k==='o'||k==='O'){ lvb=S.tabs.querySelector('[data-level="outside"]'); if(lvb) lvb.click(); else ok=false; }
    else if(k==='a'||k==='A'){ lvb=S.tabs.querySelector('[data-level="all"]'); if(lvb) lvb.click(); else ok=false; }
    else if(k==='c'||k==='C') sheet('cards'); else if(k==='k'||k==='K') sheet('key');
    else if(FPV_ON&&(k==='w'||k==='W')) A.enterFPV(S.sel||null,{from:'plan'});
    else if(k==='Escape'){ var open=(S.cards&&!S.cards.hidden)||(S.credits&&!S.credits.hidden)||S.sel; if(S.enl) A.shrink(); else if(open){ closeSheets(); A.deselect(); } else ok=false; }
    else ok=false;
    if(ok) e.preventDefault();
  });
}
function zoom(f,cx,cy){ // cx,cy in client px
  var r=svgBox(), vb=S.vb; if(!vb) return;
  var px=vb[0]+(cx-r.left)/r.width*vb[2], py=vb[1]+(cy-r.top)/r.height*vb[3];
  var nw=Math.max(4,Math.min(S.home[2]*4,vb[2]*f)), k=nw/vb[2];
  vb[0]=px-(px-vb[0])*k; vb[1]=py-(py-vb[1])*k; vb[2]*=k; vb[3]*=k; applyVB(true);
}
function pan(dx,dy){ var r=svgBox(), vb=S.vb; if(!vb||!r.width) return; vb[0]+=dx/r.width*vb[2]; vb[1]+=dy/r.height*vb[3]; applyVB(true); }   // screen px
function zoomGlide(f,cx,cy){ // the + and - buttons: the same zoom, eased over a moment instead of one jump
  cancelAnimationFrame(S.zg); var t0=performance.now(), done=0, ms=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches?1:240;
  (function step(t){ var u=Math.min(1,(t-t0)/ms), e=1-Math.pow(1-u,3); zoom(Math.exp(Math.log(f)*(e-done)),cx,cy); done=e; if(u<1) S.zg=requestAnimationFrame(step); })(t0);
}
function wire(){
  var svg=S.svg, pts=S.pts, both=function(t,f,o){ svg.addEventListener(t,f,o); S.mk.addEventListener(t,f,o); }, gs=0, ge=-1e9;
  /* Luke 2026-11-13: "two finger zoom in, and two finger scroll moves around". A pinch (a ctrl-wheel in WebKit and Chromium; Safari's gesture events) or a ctrl/cmd
     mouse wheel zooms round the pointer; a two-finger scroll or a plain mouse wheel pans, both ways (shift turns a mouse wheel sideways). The page never scrolls or zooms. */
  both('wheel',function(e){ e.preventDefault(); cancelAnimationFrame(S.zg); S.zt=performance.now();
    var u=e.deltaMode===1?16:e.deltaMode===2?(S.root.clientHeight||800):1, dx=e.deltaX*u, dy=e.deltaY*u;
    if(e.ctrlKey||e.metaKey){ if(gs||performance.now()-ge<160) return; zoom(Math.exp(dy*(Math.abs(dy)<50?.01:.0025)),e.clientX,e.clientY); return; }   // (Safari's pinch is its gesture events: never both)
    if(e.shiftKey&&!dx){ dx=dy; dy=0; }
    pan(dx,dy); },{passive:false});
  /* Safari's trackpad pinch is gesturestart / gesturechange (scale since the start) */
  both('gesturestart',function(e){ e.preventDefault(); e.stopPropagation(); gs=e.scale||1; S.zt=performance.now(); },{passive:false});
  both('gesturechange',function(e){ e.preventDefault(); e.stopPropagation(); if(!gs||!e.scale) return; zoom(gs/e.scale,e.clientX,e.clientY); gs=e.scale; S.zt=performance.now(); },{passive:false});
  both('gestureend',function(e){ e.preventDefault(); gs=0; ge=performance.now(); },{passive:false});
  both('pointerdown',function(e){
    pts[e.pointerId]={x:e.clientX,y:e.clientY}; S.moved=false;
    S.drag={x:e.clientX,y:e.clientY,vb:S.vb.slice(),d:pinch()};
  });             // (the pointer is captured only once a drag starts: capturing at once would send the click to the svg, not to the room or pill)
  both('pointermove',function(e){
    if(!pts[e.pointerId]) return; pts[e.pointerId]={x:e.clientX,y:e.clientY};
    var ids=Object.keys(pts), r=svgBox();
    if(ids.length>=2){ var d=pinch(); S.zt=performance.now(); if(S.drag&&S.drag.d&&d){ zoom(S.drag.d/d,mid().x,mid().y); S.drag.d=d; S.moved=true; } return; }
    var dx=e.clientX-S.drag.x, dy=e.clientY-S.drag.y;
    if(!S.moved && Math.hypot(dx,dy)<5) return;
    if(!S.moved){ try{ svg.setPointerCapture(e.pointerId); }catch(x){} }
    S.moved=true; svg.classList.add('bl-drag');
    var vb=S.drag.vb; S.vb[0]=vb[0]-dx/r.width*vb[2]; S.vb[1]=vb[1]-dy/r.height*vb[3]; S.vb[2]=vb[2]; S.vb[3]=vb[3]; applyVB(true);
  });
  function up(e){ delete pts[e.pointerId]; svg.classList.remove('bl-drag'); if(!Object.keys(pts).length) setTimeout(function(){ S.moved=false; },0); if(S.drag) S.drag.d=0; }
  both('pointerup',up); both('pointercancel',up);
  svg.addEventListener('click',function(){ if(S.moved) return; A.shrink(); closeSheets(); S.sel=null; info(null); [].forEach.call(svg.querySelectorAll('.bl-sel'),function(n){ n.classList.remove('bl-sel'); }); });
  function pinch(){ var k=Object.keys(pts); if(k.length<2) return 0; return Math.hypot(pts[k[0]].x-pts[k[1]].x,pts[k[0]].y-pts[k[1]].y); }
  function mid(){ var k=Object.keys(pts); return {x:(pts[k[0]].x+pts[k[1]].x)/2,y:(pts[k[0]].y+pts[k[1]].y)/2}; }
  document.addEventListener('pointerdown',function(e){ var t=e.target; if(!(t&&t.closest&&t.closest('.bl-pill.bl-peek'))) unpeek(); },true);   // a tap anywhere else puts a dot's number away
  window.addEventListener('resize',function(){ footClear(); if(S.root&&!S.root.hidden&&S.level==='all'){ clearTimeout(S.allT); S.allT=setTimeout(function(){ if(S.level==='all'&&S.grid&&!S.enl&&gridOf().cols!==S.grid.cols){ S.home=null; S.vb=null; render(); } },260); }
    if(S.root&&!S.root.hidden){ setTop(); if(S.vb) applyVB(); clearTimeout(S.enT); S.enT=setTimeout(enlFit,140); [120,500].forEach(function(t){ setTimeout(hClamp,t); }); } });
  window.addEventListener('orientationchange',function(){ [120,500,1000].forEach(function(t){ setTimeout(function(){ if(S.root&&!S.root.hidden){ setTop(); hClamp(); } },t); }); });
}

A.mount=function(data){
  if(S.root) return;
  A.data=data||{}; hInit();
  var css=document.createElement('style'); css.id='bldg-css'; css.textContent=BLDG_CSS; (document.head||document.documentElement).appendChild(css);
  var root=S.root=h('div',{id:'bldg-root','aria-label':'Building blueprint'},document.body);
  S.svg=el('svg',{'class':'bl-svg',role:'img','aria-label':'Blueprint of '+dec(A.data.name||'the building'),preserveAspectRatio:'xMidYMid meet',viewBox:'0 0 100 100'},root);
  var defs=el('defs',{},S.svg), flt=el('filter',{id:'bl-feather',x:'-8%',y:'-8%',width:'116%',height:'116%'},defs); el('feGaussianBlur',{stdDeviation:'.55'},flt);
  S.view=el('g',{},S.svg);
  // A phone's All floors: dots are 6-10 px, so a tap anywhere within 22 px of one (a 44 pt target) opens the NEAREST dot or badge (Board B-1120-LOOK269-R2 round 3)
  root.addEventListener('click',function(e){ if(S.level!=='all'||isDesk()||S.moved||S.hitBusy||(e.target.closest&&e.target.closest('.bl-ui,.bl-enl'))) return;
    var best=null, bd=22*22+1; (S.chips||[]).forEach(function(p){ if(!p._dot||p.classList.contains('bl-off')) return; var b=p.getBoundingClientRect(); if(!b.width) return;
      var dx=e.clientX-(b.left+b.right)/2, dy=e.clientY-(b.top+b.bottom)/2, d=dx*dx+dy*dy; if(d<bd){ bd=d; best=p; } });
    if(!best) return; e.stopPropagation(); e.preventDefault(); S.hitBusy=true; try{ best.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true})); }finally{ S.hitBusy=false; } },true);
  S.svg.setAttribute('data-not-chrome',''); S.mk=h('div',{'class':'bl-mk','data-not-chrome':''},root); S.chips=[]; S.mkSet=AltoMarkers.settle(function(){ var all=S.level==='all'; commitVB(all); cancelAnimationFrame(S.lpR); S.lpR=requestAnimationFrame(function(){ S.lpR=requestAnimationFrame(function(){ S.lpR=0; layoutPills(true); }); }); },170);   // (the chips' glide starts once the committed plan is drawn: begun in that one heavy frame, its first step was a jump; All floors: the names are redrawn once the glide ends)   // (the plan and its chips are not chrome to an enlarged card's safe box)
  AltoMarkers.reg('bldg',function(){ if(!S.vb||S.root.hidden) return []; var r=S.root.getBoundingClientRect(), z=r.width/(S.root.clientWidth||1), t=scr();   // tests: chips and anchors in client px
    return S.chips.map(function(p){ var b=p.getBoundingClientRect(), cs=getComputedStyle(p);
      return {id:p._n.id, x:b.left+b.width/2, y:b.top+b.height/2, w:b.width, h:b.height, ax:r.left+(p._a[0]*t.s+t.x)*z, ay:r.top+(p._a[1]*t.s+t.y)*z, op:cs.visibility==='hidden'?0:+cs.opacity}; }); });
  S.head=h('div',{'class':'bl-ui bl-head'},root);
  var dock=S.dock=h('div',{'class':'bl-ui bl-dock',role:'toolbar','aria-label':'Blueprint controls'},root);      // one capsule at the bottom centre; on a phone it is display:contents, so its tabs and zoom sit where they always sat
  new MutationObserver(function(){ liftNow(); setTimeout(liftNow,120); }).observe(root,{subtree:true,attributes:true,attributeFilter:['hidden']});   /* a card or sheet opening moves the lifted circles above it */
  S.tabs=h('div',{'class':'bl-ui bl-tabs'},dock);
  h('i',{'class':'bl-sep'},dock);
  var z=h('div',{'class':'bl-ui bl-zoom'},dock), desk=isDesk();
  [['bl-zi','+',.7,'Zoom in (+)',IC.plus],['bl-zo','−',1.4,'Zoom out (−)',IC.minus]].forEach(function(b){ var x=h('button',{'class':'bl-btn '+b[0],type:'button','aria-label':b[3],title:b[3]},z); if(desk) x.innerHTML=b[4]; else x.textContent=b[1]; x.addEventListener('click',function(){ var r=S.svg.getBoundingClientRect(); zoomGlide(b[2],r.left+r.width/2,r.top+r.height/2); }); });
  var fitb=h('button',{'class':'bl-btn bl-fit',type:'button','aria-label':'Fit to screen (0)',title:'Fit to screen (0)'},z); if(desk) fitb.innerHTML=IC.fit; else fitb.textContent='▣'; fitb.addEventListener('click',function(){ cancelAnimationFrame(S.zg); fit(); applyVB(); });
  h('i',{'class':'bl-sep'},dock);
  var cb=S.cardsBtn=h('button',{'class':'bl-btn bl-dk',type:'button','aria-label':'Cards, in order (C)',title:'Cards, in order (C)','aria-haspopup':'dialog'},dock); cb.innerHTML=IC.list; cb.addEventListener('click',function(e){ e.stopPropagation(); sheet('cards'); });
  var kb=S.keyBtn=h('button',{'class':'bl-btn bl-dk',type:'button','aria-label':'Key and credits (K)',title:'Key and credits (K)','aria-haspopup':'dialog'},dock); kb.innerHTML=IC.key; kb.addEventListener('click',function(e){ e.stopPropagation(); sheet('key'); });
  if(FPV_ON){ var gb=S.walkBtn=h('button',{'class':'bl-go bl-dk',type:'button','aria-label':'Walk in (W)',title:'Walk in (W)'},dock); gb.innerHTML=IC.walk+'<span>Walk in</span>'; gb.addEventListener('click',function(){ A.enterFPV(S.sel||null,{from:'plan'}); }); }
  S.info=h('div',{'class':'bl-ui bl-info',hidden:''},root);
  S.cards=h('div',{'class':'bl-ui bl-cards',hidden:'',role:'dialog','aria-label':'Cards, in order'},root);
  setTop(); wire(); watchDetail(); watchBoard(); watchFilter(); keys();
  A.show();
  [150,500,1200,2500].forEach(function(t){ setTimeout(setTop,t); });
  var navEl=document.getElementById('nav'); if(navEl&&window.ResizeObserver) new ResizeObserver(function(){ if(S.root&&!S.root.hidden) setTop(); }).observe(navEl);   // the bar's rows wrap or settle: the name chip follows
  if(A.data.none){ nomsg('No building plan yet. Ask Claude to run set_up_building for this Memory Blueprint.'); A.ready=Promise.reject(new Error('no plan')); A.ready.catch(function(){}); return; }
  index();
  nomsg('Loading the plan…');
  A.ready=new Promise(function(res,rej){
    if(A.data.plan){ A.load(A.data.plan); res(A.plan); return; }
    fetch(A.data.url,{credentials:'same-origin'}).then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
      .then(function(p){ A.load(p); res(p); }).catch(function(e){ nomsg('The blueprint could not load its plan. Reload the page; if it still does not appear, ask Claude to republish this Memory Blueprint.'); rej(e); });   // never the cards: this method has only the blueprint and the walk
  });
  A.ready.catch(function(){});
};
A.unmount=function(){ if(S.root){ S.root.remove(); S.root=null; } if(S.mo){ S.mo.disconnect(); S.mo=null; } var c=document.getElementById('bldg-css'); if(c) c.remove(); document.documentElement.classList.remove('bldg-open','bl-lift','bl-lift-l'); };
window.AltoBuilding=A;
})();
"""

# the script text: the stylesheet is spliced in as a JS string, the whole wrapped so BLDG_CSS is not a global
BUILDING_ASSET = (MARKERS_JS + "(function(){\nvar BLDG_CSS=" + _json.dumps(BUILDING_CSS + MARKERS_CSS) + ";\nvar FPV_URL=" + _json.dumps(_FPV_PATH if BLUEPRINT_FPV else "") + ", FPV_ON=" + ("true" if BLUEPRINT_FPV else "false") + ", ALLF_ON=" + ("true" if BLUEPRINT_ALL_FLOORS else "false") + ";\n" + BUILDING_JS + "\n})();\n")
BUILDING_V = _hashlib.sha256(BUILDING_ASSET.encode("utf-8")).hexdigest()[:10]
BUILDING_PATH = f"/bldg/palace-building-{BUILDING_V}.js"
# The newest renderer under a fixed name, written by every publish beside the hashed one (no-cache). A page names the renderer of the
# release that built it; a later deploy that dropped that file left civ-pro-museum with no blueprint (1.9.154's renderer was gone
# once 1.9.155's site went up, 2026-10-23), so the page falls back to this one. The page data is the same contract (window._ALTO_BUILDING v 1).
BUILDING_LATEST = "/bldg/palace-building-latest.js"
# the page's loader: a synchronous request answered from the browser's cache after the first visit, run as an inline script (as the ride's and the fleet's);
# the fixed name only when the hashed file did not load
BUILDING_LOADER = ("\nfunction altoLoadBuilding(){ " + _json.dumps([BUILDING_PATH, BUILDING_LATEST]).replace('"', "'") + ".forEach(function(u){ if(window.AltoBuilding) return;"
                   " try{ var x=new XMLHttpRequest(); x.open('GET',u,false); x.send(null); if(x.status===200&&x.responseText){ var s=document.createElement('script');"
                   " s.text=x.responseText; (document.head||document.documentElement).appendChild(s); s.remove(); } }catch(e){} }); }\n")


def building_asset() -> tuple[str, str]:
    """(file name under /bldg/, the script) for the site."""
    return BUILDING_PATH.rsplit("/", 1)[1], BUILDING_ASSET


# Mounted, or, when no renderer loads at all, a plain notice over a hidden page: this method is the blueprint and the walk, never the
# timeline's cards (Luke: "we don't need the card view for that style").
BUILDING_START = ("\n(function(){ function fail(){ var d=document.documentElement, m=document.createElement('div'); d.classList.add('bldg-open'); m.id='bldg-fail'; m.setAttribute('role','alert');"
                  " m.style.cssText='position:fixed;left:50%;top:45%;transform:translate(-50%,-50%);max-width:min(440px,calc(100vw - 32px));padding:18px 22px;border-radius:14px;"
                  "background:#16181ddd;color:#f3f1ea;font:15px/1.45 system-ui;text-align:center;z-index:50';"
                  " m.textContent='The blueprint could not load. Reload the page; if it still does not appear, ask Claude to republish this Memory Blueprint.'; document.body.appendChild(m);"
                  " var w=document.getElementById('world'); if(w) w.style.visibility='hidden'; }"
                  " function go(){ try{ altoLoadBuilding(); if(window.AltoBuilding) window.AltoBuilding.mount(window._ALTO_BUILDING); }catch(e){} if(!document.getElementById('bldg-root')) fail(); }"
" if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',go); else go(); })();\n")


def resolved(b, nodes) -> dict:
    """{"plan": the plan or None, "assign": {node id: {"r", "a"}}, "unplaced": [...], "notes": [...], "order": [node ids in outline order]} for a Building
    Palace brief: the stored plan, the nodes handed to rooms or anchors (building_schema.assign_nodes), the caller's overrides on top."""
    from .building_schema import assign_nodes, plan_of
    from .palace import structure
    units, floors, _of = structure(b, nodes)
    by = {n.id: n for n in nodes}
    order = [i for u in units for bid in u for i in [bid] + floors.get(bid, [])]
    order += [n.id for n in nodes if n.id not in set(order)]
    plan = plan_of(b)
    bd = b.building or {}
    res = {"plan": plan, "assign": {}, "unplaced": list(order), "notes": [], "order": order}
    if plan:
        res.update(assign_nodes(plan, [by[i] for i in order], bd.get("mode", "room"), bd.get("assign")))
    return res


def building_data(b, nodes) -> str:
    """window._ALTO_BUILDING: what the hosted renderer needs from the page (the plan itself is the hosted file, named by its hash)."""
    from .brief import unit_nos
    from .palace import numbers, structure
    from .sanitize import js_json
    units, floors, _of = structure(b, nodes)
    num = numbers(units, floors, None, unit_nos(b))
    r = resolved(b, nodes)
    bd = b.building or {}
    by = {n.id: n for n in nodes}
    data = {"v": 1, "name": bd.get("name") or "", "mode": bd.get("mode", "room"),
            "acts": [{"n": a.short or a.label, "c": a.color or ""} for a in b.acts],
            "nodes": {i: {"n": num.get(i, ""), "t": by[i].title, "a": by[i].act,
                          **({"r": r["assign"][i]["r"], "s": r["assign"][i]["a"]} if i in r["assign"] else {})} for i in r["order"]},
            "order": r["order"]}
    if r["plan"]:
        from .building_schema import file_name
        data["h"] = bd.get("plan_h")
        data["url"] = "/bldg/" + file_name(bd.get("plan_h"))
        data["name"] = data["name"] or r["plan"].get("name") or ""
        data["kind"] = r["plan"].get("kind") or ""
    else:
        data["none"] = 1
    return "\nwindow._ALTO_BUILDING=" + js_json(data, separators=(",", ":")) + ";" + BUILDING_LOADER + BUILDING_START
