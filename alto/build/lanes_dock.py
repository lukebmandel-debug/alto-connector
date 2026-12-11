"""The horizontal timeline on a phone: one card to read and a thumb dock to move (Luke picked "C, scrubber dock", 2026-12-04).

The mocks and the pain they answer: ORG/notes-art/lanes-phone-nav (IDEAS.md, idea-c-*, pain-1..6). On a phone the board
(html.phone-whole.alto-lanes) put rows off the screen and under the bars, a swipe on an open row travelled the main line,
there was no trail, and the tabs were 35x20pt. Here, while the dock is on (html.ln-dock), the board is hidden and:

  * the card: the focused event (or child) alone, big and readable, with what is inside it and "Dive"; a tap opens its
    detail page (Open);
  * the dock at the bottom: the timeline in miniature, one track a level. The main line's track is its events in their
    unit colours; drag the knob (or anywhere on the track) to scrub, tap a dot to jump, ‹ n/N › steps. A dive stacks a
    new track above, joined to its parent's dot by a fan, so the whole path stays lit; a tap on a lower track climbs;
  * the trail under the title: Line > ... > current; a tap climbs there;
  * gestures on the card: up dives, down climbs, sideways moves along the current track only.

Search, MENU, Scene, the style switches and the board itself stay: MENU's "Board view" shows the board (as before, kept for
this tab), "Dock view" brings the dock back. The dock reads its colours and type from the page's own cards, so Classic,
Retro, Holo and Amber, dark and light, carry over. Desktop (no html.phone-whole) never runs any of it.
"""

DOCK_CSS = r"""
  /* the phone's scrubber dock (lanes_dock.py) */
  #lnd{ display:none; }
  html.phone-whole.alto-lanes.ln-dock:not(.detail-open):not(.alto-editing):not(.printing) #lnd{ display:block; }
  html.phone-whole.alto-lanes.ln-dock :is(#canvas,#lanes-nav,#ln-trail,#ln-mm):not(#_){ visibility:hidden !important; pointer-events:none !important; }
  /* the search and MENU buttons ride the dock's bottom row: there they never fade with the phone's idle fade (phone_minimal.py), which otherwise
     leaves them at .01 on the dock's glass (Board review 2026-12-04) */
  html.pmin.pmin-idle.phone-whole.alto-lanes.ln-dock:not(.detail-open) :is(#pmin-find,#lnd-idx,#hamburger-tab):not(#_):not(#_):not(#_){ opacity:1 !important; }
  #lnd{ position:fixed; left:0; top:0; width:100%; height:100%; z-index:240;   /* (under the search and menu buttons, the drawer and every panel) */ pointer-events:none; color:var(--lnd-fg, var(--text));
    -webkit-user-select:none; user-select:none; -webkit-tap-highlight-color:transparent; }
  html.rw #lnd{ position:absolute; }
  #lnd>*{ position:absolute; pointer-events:auto; box-sizing:border-box; }
  #lnd button{ all:unset; box-sizing:border-box; cursor:pointer; -webkit-tap-highlight-color:transparent; }
  #lnd button:focus-visible{ outline:2px solid var(--lnd-ac); outline-offset:2px; }
  #lnd .lnd-glass{ background-color:var(--lnd-bg); background-image:var(--lnd-bgi, none); border:var(--lnd-bw, 1px) solid var(--lnd-bd);
    box-shadow:var(--lnd-sh, none); -webkit-backdrop-filter:var(--lnd-bf, none); backdrop-filter:var(--lnd-bf, none); }

  /* the trail */
  #lnd-trail{ left:16px; right:16px; top:var(--lnd-top, 96px); height:44px; display:flex; align-items:center; gap:2px; overflow:hidden; touch-action:pan-x; }
  /* the Line pill is its own flex cell and only the rest scrolls beside it: a sticky Line over a scrolled trail let the chips under it show through (a stray ring, a half "(" and two labels in one pill on a deep path) */
  #lnd-trail .lnd-ts{ flex:1 1 0; min-width:0; height:44px; display:flex; align-items:center; gap:2px; overflow-x:auto; overflow-y:hidden; scrollbar-width:none; touch-action:pan-x; }
  #lnd-trail .lnd-ts::-webkit-scrollbar{ display:none; }
  #lnd-trail button{ flex:0 1 auto; min-width:84px; max-width:var(--lnd-pill, 150px); height:44px; display:flex; align-items:center; padding:0 2px; }
  #lnd-trail button>span{ display:block; box-sizing:border-box; height:34px; line-height:30px; padding:0 13px; border-radius:17px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
    font-family:var(--lnd-tf); font-size:13.5px; color:var(--lnd-tc); }
  #lnd-trail button[data-lv="0"]{ flex:0 0 auto; min-width:44px; }
  #lnd-trail button:last-of-type{ flex-shrink:0; }
  #lnd-trail button>span b{ display:inline-block; width:7px; height:7px; border-radius:50%; margin:0 7px 1px -2px; vertical-align:middle; }
  /* one outline, never two: a 2pt border at most (the card's own can be 4pt, which left the text 26pt of room in a 34pt pill and clipped it), no offset shadow, and the
     pill you are on says so with its border colour instead of a second ring */
  #lnd-trail .lnd-glass{ -webkit-backdrop-filter:none; backdrop-filter:none; background-color:var(--lnd-bg-solid, var(--lnd-bg)); background-image:none;
    border-width:min(var(--lnd-bw, 1px), 2px); box-shadow:none; }
  #lnd-trail button.on>span{ border-color:var(--lnd-ac); }
  #lnd-trail i{ flex:0 0 auto; font-style:normal; opacity:.5; font-size:15px; padding:0 1px; }

  /* the card */
  :is(#lnd-card,.lnd-ghost,#lnd-nb){ left:16px; right:16px; top:calc(var(--lnd-top, 96px) + 52px); max-height:calc(100% - var(--lnd-top, 96px) - 52px - var(--lnd-cb, 330px)); min-height:min(260px, calc(100% - var(--lnd-top, 96px) - 52px - var(--lnd-cb, 330px))); border-radius:var(--lnd-rad, 16px);
    padding:18px 20px 14px; display:flex; flex-direction:column; overflow:hidden; touch-action:none;
    box-shadow:0 0 0 2px var(--lnd-ac), var(--lnd-sh, none); }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-head{ display:flex; justify-content:space-between; align-items:baseline; gap:10px; min-height:14px; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-tag{ font-family:var(--lnd-gf); font-size:11px; letter-spacing:var(--lnd-gls, .12em); text-transform:var(--lnd-gtt, uppercase); color:var(--lnd-gc);
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-num{ font-family:var(--lnd-df); font-size:12px; font-style:italic; color:var(--lnd-dc); }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-title{ font-family:var(--lnd-tf); font-weight:var(--lnd-tw, normal); font-size:24px; line-height:1.18; color:var(--lnd-tc); margin-top:6px;
    overflow-wrap:break-word; hyphens:auto; -webkit-hyphens:auto; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-desc{ font-family:var(--lnd-df); font-size:16px; line-height:1.5; color:var(--lnd-dc); margin-top:10px; flex:1 1 auto; min-height:0; overflow:hidden; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-desc.more{ -webkit-mask-image:linear-gradient(#000 calc(100% - 30px), transparent); mask-image:linear-gradient(#000 calc(100% - 30px), transparent); }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-in{ flex:0 0 auto; margin-top:12px; padding-top:9px; border-top:1px solid var(--lnd-bd); }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-in div{ font-family:var(--lnd-df); font-size:14.5px; line-height:1.45; color:var(--lnd-dc); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-foot{ flex:0 0 auto; display:flex; align-items:center; justify-content:space-between; gap:10px; margin-top:10px; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-cnt{ font-family:var(--lnd-gf); font-size:11px; letter-spacing:var(--lnd-gls, .12em); text-transform:var(--lnd-gtt, uppercase); color:var(--lnd-gcx, var(--lnd-gc));
    flex:1 1 auto; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-open{ height:44px; padding:0 14px 0 2px; display:flex; align-items:center; font-family:var(--lnd-df); font-size:15px; color:var(--lnd-acx, var(--lnd-ac)); flex:0 0 auto; }
  :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-dive{ height:44px; padding:0 20px; border-radius:22px; display:flex; align-items:center; gap:6px; flex:0 0 auto;
    background:var(--lnd-ac); color:var(--lnd-on, #fff); font:600 16px/1 -apple-system, system-ui, sans-serif; }
  #lnd>.lnd-ghost, #lnd>#lnd-nb{ pointer-events:none; }
  #lnd-card, .lnd-ghost, #lnd-nb{ will-change:transform; backface-visibility:hidden; -webkit-backface-visibility:hidden; }

  /* what is next along this track */
  #lnd-peek{ left:12px; right:12px; top:var(--lnd-pt, 600px); height:44px; display:flex; justify-content:space-between; gap:8px; }
  #lnd-peek button{ height:44px; max-width:48%; padding:0 6px; display:flex; align-items:center; font-family:var(--lnd-df); font-size:13.5px; color:var(--lnd-tc); }
  #lnd-peek button span{ white-space:nowrap; overflow:hidden; text-overflow:ellipsis; box-sizing:border-box; height:30px; line-height:28px; padding:0 12px; border-radius:15px;
    background:var(--lnd-bg-solid, var(--lnd-bg)); border:1px solid var(--lnd-bd); }   /* a solid plate, as the trail's: the label never sits straight on the scene */
  #lnd-peek button[hidden]{ visibility:hidden; display:flex; }

  /* the dock */
  #lnd-dock{ left:8px; right:8px; bottom:calc(8px + env(safe-area-inset-bottom, 0px)); height:var(--lnd-dh, 120px); border-radius:28px; touch-action:none; }
  #lnd-dock .lnd-tr{ position:absolute; left:0; right:0; height:var(--lnd-th, 44px); transition:top .26s cubic-bezier(.2,.8,.2,1), opacity .2s; }
  #lnd-dock .lnd-tr.rise{ animation:lnd-rise .28s cubic-bezier(.2,.8,.2,1); }
  @keyframes lnd-rise{ from{ transform:translateY(22px); opacity:0; } }
  #lnd-dock .lnd-ln{ position:absolute; left:20px; right:20px; top:50%; height:2px; margin-top:-1px; border-radius:1px; background:var(--lnd-tc); opacity:.2; }
  #lnd-dock .lnd-tr.cur .lnd-ln{ opacity:.36; }
  #lnd-dock .lnd-dot{ position:absolute; top:50%; width:10px; height:10px; margin:-5px 0 0 -5px; border-radius:50%; box-sizing:border-box;
    border:2px solid var(--c); background:var(--lnd-bg-solid, var(--lnd-bg)); }
  #lnd-dock .lnd-tr:not(.cur) .lnd-dot{ opacity:.5; }
  #lnd-dock .lnd-tr .lnd-dot.on{ opacity:1; width:14px; height:14px; margin:-7px 0 0 -7px; border:0; background:var(--lnd-ac); box-shadow:0 0 0 3px color-mix(in srgb, var(--lnd-ac) 28%, transparent); }
  #lnd-dock .lnd-mk{ position:absolute; top:calc(50% + 8px); width:2px; margin-left:-1px; background:repeating-linear-gradient(var(--c) 0 2px, transparent 2px 4px); opacity:.75; }
  #lnd-dock .lnd-tr:not(.cur) .lnd-mk{ opacity:.3; }
  #lnd-dock .lnd-knob{ position:absolute; top:50%; width:24px; height:24px; margin:-12px 0 0 -12px; border-radius:50%; background:var(--lnd-ac);
    box-shadow:0 0 0 5px color-mix(in srgb, var(--lnd-ac) 22%, transparent), 0 2px 8px rgba(0,0,0,.22); transition:left .18s cubic-bezier(.2,.8,.2,1); pointer-events:none; }
  #lnd-dock.drag .lnd-knob{ transition:none; transform:scale(1.15); }
  #lnd-lab{ position:absolute; top:-15px; height:26px; max-width:min(240px, 70%); padding:0 12px; border-radius:13px; background:var(--lnd-ac); color:var(--lnd-on, #fff);
    font:600 12.5px/26px -apple-system, system-ui, sans-serif; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; transform:translateX(-50%); pointer-events:none;
  }
  #lnd-idx{ display:none; }
  #lnd-row{ position:absolute; left:0; right:0; height:44px; display:flex; align-items:center; justify-content:center; gap:4px; }
  #lnd-row button{ width:44px; height:44px; display:flex; align-items:center; justify-content:center; border-radius:22px; font-size:24px; line-height:1; color:var(--lnd-tc); }
  #lnd-row button:disabled{ opacity:.25; cursor:default; }
  #lnd-row .lnd-n{ min-width:64px; max-width:calc(100% - 220px); text-align:center; font-family:var(--lnd-tf); font-size:17px; color:var(--lnd-tc); white-space:nowrap; overflow:hidden;
    text-overflow:ellipsis; font-variant-numeric:tabular-nums; }
  #lnd-row .lnd-n{ display:flex; align-items:baseline; justify-content:center; gap:4px; }
  #lnd-row .lnd-n b{ font-weight:700; } #lnd-row .lnd-n small{ font-size:11.5px; opacity:.6; margin-left:3px; min-width:0; overflow:hidden; text-overflow:ellipsis; }


  /* the search and MENU buttons in the dock's rounded corners (portrait; sideways the dock is the right half, so the search button stays under the card).
     Both variants: one 44pt button per bottom corner, the icon centred, nothing past the box. */
  @media not ((orientation:landscape) and (max-height:520px)){
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) :is(#pmin-find,#lnd-idx,#hamburger-tab):not(#_):not(#__):not(#___):not(#____){ z-index:296 !important; color:var(--lnd-tc) !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) :is(#pmin-find,#lnd-idx,#hamburger-tab) :is(svg,svg *):not(#_):not(#__):not(#___){ color:inherit !important; stroke:currentColor !important; }
    /* E: the icons go up to the trail's row, as pills of the same plate; the trail stops short of them, so the bottom row is the counter alone */
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #lnd-trail:not(#_):not(#__):not(#___):not(#____){ right:148px !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) :is(#pmin-find,#lnd-idx,#hamburger-tab):not(#_):not(#__):not(#___):not(#____){ width:44px !important; height:44px !important; top:var(--lnd-tt, 96px) !important; bottom:auto !important; background:transparent !important; border:0 !important; box-shadow:none !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #pmin-find:not(#_):not(#__):not(#___):not(#____){ right:100px !important; left:auto !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #lnd-idx:not(#_):not(#__):not(#___):not(#____){ right:56px !important; left:auto !important; }
    /* Index (the old Map) is the dock's own button here, so the menu does not list it a second time */
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #pmin-minimap-toggle:not(#_):not(#__){ display:none !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #lnd-idx{ position:fixed; z-index:296; display:flex; align-items:center; justify-content:center; padding:0; margin:0; cursor:pointer; -webkit-tap-highlight-color:transparent; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #lnd-idx svg{ width:22px; height:22px; stroke:currentColor; fill:none; stroke-width:1.5; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) #hamburger-tab:not(#_):not(#__):not(#___):not(#____){ right:12px !important; left:auto !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) :is(#pmin-find,#lnd-idx,#hamburger-tab):not(#_):not(#__):not(#___):not(#____)::before{ content:""; position:absolute; z-index:-1; left:5px; right:5px; top:5px; bottom:5px; border-radius:17px; border:min(var(--lnd-bw, 1px), 2px) solid var(--lnd-bd) !important; background:var(--lnd-bg-solid) !important; box-shadow:none !important; }
    html.phone-whole.alto-lanes.ln-dock:not(.detail-open) :is(#pmin-find,#lnd-idx,#hamburger-tab):active:not(#_):not(#__):not(#___):not(#____)::before{ background:color-mix(in srgb, var(--lnd-tc) 12%, var(--lnd-bg-solid)) !important; }
  }
  /* sideways: the card on the left, the dock on the right (the search button keeps its corner under the card) */
  @media (orientation:landscape) and (max-height:520px){
    :is(#lnd-card,.lnd-ghost,#lnd-nb){ right:calc(50% + 6px); padding:14px 18px 10px; height:calc(100% - var(--lnd-top, 60px) - 52px - var(--lnd-cb, 76px)); max-height:none; }
    :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-title{ font-size:20px; margin-top:4px; }
    :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-desc{ font-size:15px; margin-top:6px; }
    :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-in{ display:none; }
    :is(#lnd-card,.lnd-ghost,#lnd-nb) .lnd-foot{ margin-top:6px; }
    #lnd-peek{ display:none; }
    #lnd-dock{ left:calc(50% + 2px); right:calc(8px + env(safe-area-inset-right, 0px)); }
    #lnd-trail{ right:calc(50% + 6px); }
  }
  @media (prefers-reduced-motion:reduce){
    :is(#lnd-card,.lnd-ghost,#lnd-nb), #lnd-dock .lnd-tr, #lnd-dock .lnd-knob, #lnd-lab{ animation:none !important; transition:none !important; }
  }
"""

DOCK_JS = r"""
/* ── the phone's scrubber dock (lanes_dock.py) ── */
(function(){
var de=document.documentElement, KEY='alto-lanes-dock:'+location.pathname, R=null, S={path:[], f:''}, K=null, MAIN=null, SRC={}, ST='', DRAG=null, SW=null;
function phoneLanes(){ return de.classList.contains('phone-whole') && de.classList.contains('alto-lanes') && !!window._ALTO_LANES; }
function want(){        /* on unless MENU said Board view in this tab. (An automated browser, the board's own tests, keeps the board unless ?dock=1) */
  var q=/[?&]dock=([01])/.exec(location.search); if(q) return q[1]==='1';
  try{ var v=sessionStorage.getItem(KEY); if(v) return v!=='0'; }catch(e){}
  return !navigator.webdriver; }
function esc(s){ return String(s==null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
/* the data: the main line (the step bar's own events), and who is inside whom (lanes.py nestOf) */
function data(){
  var L=window._ALTO_LANES, ev=L.ev||{}, ord=L.order||Object.keys(ev);
  K={}; ord.forEach(function(i){ var e=ev[i], p=e && e.p, q=p && ev[p]; if(q && p!==i && (q.l||'main')===(e.l||'main')) (K[p]=K[p]||[]).push(i); });
  var T=window._altoLanesTravel && window._altoLanesTravel();
  MAIN=(T && T.ids && T.ids.length) ? T.ids.slice() : ord.filter(function(i){ var e=ev[i]; return !(e.p && K[e.p] && K[e.p].indexOf(i)>=0) && (e.l||'main')==='main'; });
  try{ if(typeof NODES_SRC!=='undefined') NODES_SRC.forEach(function(n){ SRC[n.id]=n; }); }catch(e){}
}
function kids(id){ return (K && K[id]) || []; }
function deep(id){ var n=0; kids(id).forEach(function(c){ n+=1+deep(c); }); return n; }
function parentOf(id){ for(var p in K) if(K[p].indexOf(id)>=0) return p; return ''; }
function row(){ return S.path.length ? kids(S.path[S.path.length-1]) : MAIN; }
function node(id){ return document.querySelector('#node-'+CSS.escape(id)+' .node-card'); }
function info(id){
  var n=SRC[id], c=node(id), q=function(s){ var e=c && c.querySelector(s); return e ? e.textContent : ''; };
  var num=''; try{ num=(typeof NODE_ORDER_MAP!=='undefined' && NODE_ORDER_MAP[id]) || q('.node-order'); }catch(e){ num=q('.node-order'); }
  return {t:(n && n.title) || q('.node-title') || id, d:(n && n.desc) || q('.node-desc'), g:(n && n.tag) || q('.node-tag'), n:num};
}
var UC={};       /* a unit's colour as this style paints it: the board's own unit chip */
function unitCol(id){
  try{ var a=NODE_ACT[id]; if(UC[a]) return UC[a]; }catch(e){}
  try{ var a=NODE_ACT[id], m=PHASE_META[a]; if(m) return (m.cssVar && m.colorRaw) ? m.cssVar.replace(/\)\s*$/, ', '+m.colorRaw+')') : (m.cssVar || m.colorRaw); }catch(e){}
  return 'var(--lnd-ac)';
}
/* colour helpers: rgb() text -> {r,g,b,a}; WCAG contrast; hold() pulls a colour toward the fallback ink until it reads 4.5:1 on the plate */
function rgb(x){ var m=/rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:[ ,/]+([\d.]+%?))?/.exec(x||''); if(!m) return null; var a=m[4]==null ? 1 : (/%$/.test(m[4]) ? parseFloat(m[4])/100 : parseFloat(m[4])); return {r:+m[1], g:+m[2], b:+m[3], a:a}; }
function css(c){ return 'rgb('+Math.round(c.r)+', '+Math.round(c.g)+', '+Math.round(c.b)+')'; }
function lum(c){ var f=function(v){ v/=255; return v<=.03928 ? v/12.92 : Math.pow((v+.055)/1.055, 2.4); }; return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b); }
function cr(a, b){ var x=lum(a), y=lum(b); return (Math.max(x, y)+.05)/(Math.min(x, y)+.05); }
var PL=null, INK=null;
function hold(c, plate, ink, orig){ if(!c) return orig; if(c.a<1) c={r:c.r*c.a+plate.r*(1-c.a), g:c.g*c.a+plate.g*(1-c.a), b:c.b*c.a+plate.b*(1-c.a), a:1}; if(cr(c, plate)>=4.55) return css(c); for(var t=.05;t<=1.001;t+=.05){ var m={r:c.r+(ink.r-c.r)*t, g:c.g+(ink.g-c.g)*t, b:c.b+(ink.b-c.b)*t}; if(cr(m, plate)>=4.55) return css(m); } return css(ink); }
/* the page's own look (Classic, Retro, Holo, Amber; dark or light): read off a main-line card, set as the dock's tokens */
function look(){
  var c=null; for(var i=0;i<MAIN.length && !c;i++){ var x=node(MAIN[i]); if(x && !x.closest('.ln-cur')) c=x; }
  c=c || node(MAIN[0]); if(!c) return;
  var cs=getComputedStyle(c), f=function(s){ var e=c.querySelector(s); return e ? getComputedStyle(e) : cs; }, t=f('.node-title'), d=f('.node-desc'), g=f('.node-tag');
  var th=document.querySelector('#lanes-nav .lnv-thumb'), ac=th && getComputedStyle(th).backgroundColor;
  if(!ac || /rgba\(0, 0, 0, 0\)|transparent/.test(ac)) ac=getComputedStyle(de).getPropertyValue('--accent').trim() || cs.borderTopColor;
  var bg=cs.backgroundColor, solid=/rgba\([^)]*,\s*0(\.\d+)?\)/.test(bg) ? (getComputedStyle(document.body).backgroundColor || bg) : bg;
  var v={'--lnd-bg':bg, '--lnd-bg-solid':solid, '--lnd-bgi':cs.backgroundImage, '--lnd-bd':cs.borderTopColor, '--lnd-bw':(parseFloat(cs.borderTopWidth)||1)+'px',
    '--lnd-rad':Math.max(14, parseFloat(cs.borderTopLeftRadius)||0)+'px', '--lnd-sh':cs.boxShadow, '--lnd-bf':cs.webkitBackdropFilter || cs.backdropFilter || 'none',
    '--lnd-fg':cs.color, '--lnd-tf':t.fontFamily, '--lnd-tw':t.fontWeight, '--lnd-tc':t.color, '--lnd-df':d.fontFamily, '--lnd-dc':d.color,
    '--lnd-gf':g.fontFamily, '--lnd-gc':g.color, '--lnd-gls':g.letterSpacing==='normal' ? '.12em' : g.letterSpacing, '--lnd-gtt':g.textTransform, '--lnd-ac':ac};
  /* text is never faded: every ink the dock sets on the card's plate (and the peek labels on the page itself) is held to 4.5:1 (WCAG AA), pulled toward the title's ink or the page's if it is not */
  var under=null; for(var an=document.body; an && !under; an=an.parentElement){ var ab=rgb(getComputedStyle(an).backgroundColor); if(ab && ab.a>.9) under=ab; }
  if(!under) under=de.classList.contains('dark') ? {r:30,g:22,b:18,a:1} : {r:255,g:255,b:255,a:1};
  var pb=rgb(bg), plate=pb ? {r:pb.r*pb.a+under.r*(1-pb.a), g:pb.g*pb.a+under.g*(1-pb.a), b:pb.b*pb.a+under.b*(1-pb.a), a:1} : under, ink=rgb(t.color);
  if(plate && ink){
    PL=plate; INK=ink;
    v['--lnd-dc']=hold(rgb(d.color), plate, ink, v['--lnd-dc']); v['--lnd-acx']=hold(rgb(ac), plate, ink, ac); v['--lnd-gcx']=hold(rgb(g.color), plate, ink, g.color);
    var fr=rgb(cs.borderTopColor), solidFr=fr && fr.a>.9 && cr(fr, plate)>=4.5 ? fr : ink; v['--lnd-fr']=css(solidFr); v['--lnd-fri']=css(cr(plate, solidFr)>=4.5 ? plate : (lum(solidFr)<.5 ? {r:255,g:255,b:255} : {r:20,g:12,b:8}));
  }
  UC={}; [].forEach.call(document.querySelectorAll('#lanes-ulabels .lu-chip[data-unit]'), function(ch){ var u=ch.getAttribute('data-unit'), cc=getComputedStyle(ch), x=cc.color || cc.getPropertyValue('--unit-color').trim(); if(x) UC[u]=x; });
  var k=JSON.stringify(v)+JSON.stringify(UC); if(k===ST) return; ST=k;
  for(var p in v) R.style.setProperty(p, v[p]==='none' && p==='--lnd-sh' ? 'none' : v[p]);
  ['--lnd-bw','--lnd-bg-solid','--lnd-tc','--lnd-ac','--lnd-fr','--lnd-fri','--lnd-bd'].forEach(function(p){ if(v[p]!=null) de.style.setProperty(p, v[p]); });   /* the search and MENU buttons are outside #lnd: they read the dock's tokens off the page root */
}
/* where things go: under the title, above the search and menu buttons' line */
function vis(e){ if(!e) return null; var r=e.getBoundingClientRect(), c=getComputedStyle(e); return (r.width>0 && c.display!=='none' && c.visibility!=='hidden') ? r : null; }
var _geo='';
function layout(){
  var vw=innerWidth, vh=innerHeight, land=vw>vh && vh<=520, rr=R.getBoundingClientRect(), oy=rr.top;
  var top=60; ['#header .title','.title','#page-title','#header'].some(function(s){ var r=vis(document.querySelector(s)); if(r && r.bottom>0 && r.bottom<vh/2){ top=r.bottom; return true; } });
  top=Math.round(top-oy+16);
  var btn=vis(document.getElementById('search-toggle')) || vis(document.getElementById('hamburger-tab'));
  var dkE=document.getElementById('lnd-dock'), own=!land && dkE;   /* the buttons sit up in the trail's row, so they are not the counter row's anchor: it sits 28pt over the dock's outer bottom */
  var rowC=own ? dkE.getBoundingClientRect().bottom-28-oy : btn ? btn.top+btn.height/2-oy : vh-36-oy, n=1, TH=land ? 40 : 44;
  var dh=Math.round(22+n*TH+(land ? 50 : 54));
  var g=[land, top, TH, dh, Math.round(rowC)].join(',');
  R.style.setProperty('--lnd-top', top+'px'); R.style.setProperty('--lnd-th', TH+'px'); R.style.setProperty('--lnd-dh', dh+'px');
  if(land){ var sb=btn ? btn.top-oy : rr.height-76; R.style.setProperty('--lnd-cb', Math.round(rr.height-sb+10)+'px'); }
  else R.style.setProperty('--lnd-cb', (dh+16+52)+'px');
  R.style.setProperty('--lnd-pill', land ? '230px' : '140px');
  _geo=g; return {land:land, TH:TH, dh:dh, n:n, rowC:rowC};
}
/* ── the card, filled for any node; and the slide between two cards (a carousel: the old one leaves as the new one arrives, transforms only) ── */
function fill(c, f){
  var I=info(f), ks=kids(f);
  var h='<div class="lnd-head"><span class="lnd-tag">'+esc(I.g)+'</span><span class="lnd-num">'+esc(I.n)+'</span></div>'
    +'<div class="lnd-title">'+esc(I.t)+'</div><div class="lnd-desc">'+esc(I.d)+'</div>';
  if(ks.length) h+='<div class="lnd-in">'+ks.slice(0,4).map(function(k){ return '<div>· '+esc(info(k).t)+'</div>'; }).join('')+(ks.length>4 ? '<div>· and '+(ks.length-4)+' more</div>' : '')+'</div>';
  h+='<div class="lnd-foot"><button type="button" class="lnd-open" data-a="open">Open</button><span class="lnd-cnt">'+(ks.length ? ks.length+' inside · '+deep(f)+' in all' : '')+'</span>'
    +(ks.length ? '<button type="button" class="lnd-dive" data-a="dive" aria-label="Dive into '+esc(I.t)+'">Dive <span aria-hidden="true">↓</span></button>' : '')+'</div>';
  c.innerHTML=h; c.setAttribute('aria-label', I.t);
  var tg=c.querySelector('.lnd-tag'), rc=node(f) && node(f).querySelector('.node-tag'); if(tg && rc) tg.style.color=(PL && INK) ? hold(rgb(getComputedStyle(rc).color), PL, INK, getComputedStyle(rc).color) : getComputedStyle(rc).color;
}
function still(){ return !!(window.matchMedia && matchMedia('(prefers-reduced-motion:reduce)').matches); }
function T(x, y){ return 'translate3d('+(+x).toFixed(1)+'px,'+(+y).toFixed(1)+'px,0)'; }
function offs(el){ var m=/matrix\(([^)]+)\)/.exec(getComputedStyle(el).transform||''); if(!m) return [0, 0]; var a=m[1].split(','); return [+a[4]||0, +a[5]||0]; }
function reach2(dir, c){        /* how far the cards travel: sideways a whole card, up or down a short way while they cross-fade */
  return (dir==='l' || dir==='r') ? c.offsetWidth+24 : Math.min(c.offsetHeight*.5, 160); }
var EASE='cubic-bezier(.22,.9,.28,1)', PEND=null;
/* every card that is only passing through (the leaving clone, a neighbour being dragged or settling back) is removed when its animation finishes, is cancelled, or a timer runs out, and sweep() removes any that are left: at most one card is ever on screen once things settle */
function retire(el, an, ms){ var done=false, rm=function(){ if(done) return; done=true; if(el.parentNode) el.parentNode.removeChild(el); };
  if(an){ an.onfinish=rm; an.oncancel=rm; if(an.finished && an.finished.then) an.finished.then(rm, rm); } setTimeout(rm, ms+150); }
function sweep(){ if(!R) return; var keep=SW && SW.nb, c=document.getElementById('lnd-card');
  [].slice.call(R.querySelectorAll('article')).forEach(function(a){ if(a!==c && a!==keep && a.parentNode) a.parentNode.removeChild(a); }); }
function ghostOf(c){
  var g=c.cloneNode(true); g.removeAttribute('id'); g.className='lnd-glass lnd-ghost'; g.setAttribute('aria-hidden', 'true'); g.style.transform=T.apply(null, offs(c));
  [].forEach.call(g.querySelectorAll('button'), function(b){ b.tabIndex=-1; }); R.insertBefore(g, c); return g; }
function slide(c, g, dir, from){
  var hz=dir==='l' || dir==='r', D=reach2(dir, c), sg=(dir==='l' || dir==='u') ? -1 : 1, dur=hz ? 320 : 300;
  var pe=PEND; PEND=null; var end=hz ? [sg*D, 0] : [0, sg*D], inFrom=(pe && pe.inFrom) || (hz ? [-sg*D, 0] : [0, -sg*D]);
  retire(g, g.animate([{transform:T(from[0], from[1]), opacity:pe ? pe.outOp : 1}, {transform:T(end[0], end[1]), opacity:hz ? 1 : 0}], {duration:dur, easing:EASE, fill:'forwards'}), dur);
  c.animate([{transform:T(inFrom[0], inFrom[1]), opacity:pe ? pe.inOp : (hz ? 1 : 0)}, {transform:T(0, 0), opacity:1}], {duration:dur, easing:EASE});
}
/* ── draw ── */
function render(dir){
  if(!R) return;
  var G=layout(), f=S.f, I=info(f), ks=kids(f), rw=row(), ix=rw.indexOf(f);
  /* the card */
  var c=document.getElementById('lnd-card'), g=null, from=[0, 0];
  sweep();
  if(dir && !still() && c.firstChild && c.animate){ from=offs(c); g=ghostOf(c); }
  c.style.transform=''; fill(c, f);
  if(g) slide(c, g, dir, from); else PEND=null;
  R.style.setProperty('--lnd-pt', Math.round(c.offsetTop+c.offsetHeight+4)+'px');
  var dd=c.querySelector('.lnd-desc'); if(dd) dd.classList.toggle('more', dd.scrollHeight>dd.clientHeight+2);
  /* the trail */
  var t='<button type="button" data-lv="0"'+(S.path.length ? '' : ' class="on"')+'><span class="lnd-glass">⌂ Line</span></button><div class="lnd-ts">';
  S.path.forEach(function(p, i){ t+='<i aria-hidden="true">›</i><button type="button" data-lv="'+(i+1)+'"'+(i===S.path.length-1 ? ' class="on"' : '')+'><span class="lnd-glass"><b style="background:'+unitCol(p)+'"></b>'+esc(info(p).t)+'</span></button>'; });
  t+='</div>';
  var tr=document.getElementById('lnd-trail'); tr.innerHTML=t; var ts=tr.querySelector('.lnd-ts'); ts.scrollLeft=ts.scrollWidth;
  /* what is either side */
  var pv=rw[ix-1], nx=rw[ix+1], pk=document.getElementById('lnd-peek');
  pk.innerHTML='<button type="button" data-a="prev"'+(pv ? '' : ' hidden')+'><span>‹ '+esc(pv ? info(pv).t : '')+'</span></button><button type="button" data-a="next"'+(nx ? '' : ' hidden')+'><span>'+esc(nx ? info(nx).t : '')+' ›</span></button>';
  /* the dock */
  /* one straight dot line: the level you are on. Where you are and the way back up are the title pill ("Parent › 2/3"), the trail above and a swipe down; no fan, no diagonal */
  var D=document.getElementById('lnd-dock'), W=D.clientWidth, Lv=S.path.length, top0=22, j=ix, x0=28, x1=W-28, st=rw.length>1 ? (x1-x0)/(rw.length-1) : 0, out='', tracks='';
  var X=function(k){ return rw.length>1 ? x0+k*st : W/2; };
  tracks+='<div class="lnd-tr cur'+(dir==='u' ? ' rise' : '')+'" data-lv="'+Lv+'" style="top:'+top0+'px"><div class="lnd-ln"></div>';
  rw.forEach(function(id, k){ var n=kids(id).length, col=unitCol(id);
    tracks+='<span class="lnd-dot" style="left:'+X(k).toFixed(1)+'px;--c:'+col+'"></span>';
    if(n) tracks+='<span class="lnd-mk" style="left:'+X(k).toFixed(1)+'px;height:'+Math.min(8, 2+2*Math.floor(Math.log2(n+1)/1.3))+'px;--c:'+col+'"></span>'; });
  tracks+='<span class="lnd-knob" style="left:'+X(j).toFixed(1)+'px"></span></div>';
  var pt=S.path.length ? info(S.path[S.path.length-1]).t : '';
  var lab='<div id="lnd-lab" style="left:'+X(j).toFixed(1)+'px;top:'+(top0-14)+'px">'+(pt ? esc(pt)+' › '+(ix+1)+'/'+rw.length : esc(I.t))+'</div>';
  var rowTop=Math.round(G.rowC-(D.getBoundingClientRect().top-R.getBoundingClientRect().top)-22);
  if(!G.land) rowTop=D.clientHeight-50;   /* the row sits 6pt over the box's inner bottom whatever its border (the old line ignored a thick border and let the row run past it) */
  var cnt='<b>'+(ix+1)+'</b><span>/</span><span>'+rw.length+'</span>';
  D.innerHTML=out+tracks+lab+'<div id="lnd-row" style="top:'+rowTop+'px"><button type="button" data-a="prev" aria-label="Previous"'+(ix>0 ? '' : ' disabled')+'>‹</button><span class="lnd-n" aria-live="polite">'+cnt+'</span><button type="button" data-a="next" aria-label="Next"'+(ix<rw.length-1 ? '' : ' disabled')+'>›</button></div>';
  var lb=document.getElementById('lnd-lab'); if(lb) clampLab(lb, X(j), W);
  D.setAttribute('aria-label', 'Timeline: '+(ix+1)+' of '+rw.length);
  syncBtnVars();
  try{ sessionStorage.setItem(KEY+':at', JSON.stringify(S)); }catch(e){}
}
function clampLab(lb, x, W){ var h=lb.offsetWidth/2+10; lb.style.left=Math.max(h, Math.min(W-h, x)).toFixed(1)+'px'; }
/* ── moves ── */
function go(id, dir){ if(!id || id===S.f) return false; S.f=id; render(dir); return true; }
function step(d){ var r=row(), i=r.indexOf(S.f); return go(r[i+d], d>0 ? 'l' : 'r'); }
function dive(){ var ks=kids(S.f); if(!ks.length) return false; S.path.push(S.f); S.f=ks[0]; render('u'); return true; }
function climb(lv){ if(lv==null) lv=S.path.length-1; if(lv<0 || lv>=S.path.length) return false; S.f=S.path[lv]; S.path=S.path.slice(0, lv); render('d'); return true; }
function reach(id){        /* a node from elsewhere (a search hit, the board): the path is its parents */
  if(!id || !K) return; var p=[], q=parentOf(id), g=0; while(q && g++<40){ p.unshift(q); q=parentOf(q); }
  if(MAIN.indexOf(p.length ? p[0] : id)<0) return; S.path=p; S.f=id; render();
}
function open(){ var id=S.f; if(typeof window.showDetail==='function'){ try{ window.showDetail('node', id); }catch(e){} } }
/* the dock: a finger on a track scrubs it (a lower track climbs to it first) */
function trackAt(y){
  var best=null, bd=1e9; [].forEach.call(document.querySelectorAll('#lnd-dock .lnd-tr'), function(t){ var r=t.getBoundingClientRect(), d=Math.abs(r.top+r.height/2-y); if(d<bd){ bd=d; best=t; } });
  return bd<34 ? best : null;
}
function nearest(t, x){
  var lv=+t.getAttribute('data-lv'), r=lv===0 ? MAIN : kids(S.path[lv-1]), D=document.getElementById('lnd-dock'), b=D.getBoundingClientRect(), W=D.clientWidth;
  if(r.length<2) return {lv:lv, id:r[0], x:W/2};
  var x0=28, st=(W-56)/(r.length-1), k=Math.max(0, Math.min(r.length-1, Math.round((x-b.left-x0)/st)));
  return {lv:lv, id:r[k], x:Math.max(x0, Math.min(W-28, x-b.left))};
}
function dockDown(e){
  if(e.target.closest('button') || (e.pointerType==='mouse' && e.button)) return;
  var t=trackAt(e.clientY); if(!t) return;
  e.preventDefault(); var n=nearest(t, e.clientX);
  if(n.lv<S.path.length){ S.path=S.path.slice(0, n.lv); S.f=n.id; render('d'); }
  else go(n.id);
  DRAG={id:e.pointerId}; var D=document.getElementById('lnd-dock'); D.classList.add('drag'); try{ D.setPointerCapture(e.pointerId); }catch(er){}
  dockMove(e);
}
function dockMove(e){
  if(!DRAG || e.pointerId!==DRAG.id) return; e.preventDefault();
  var t=document.querySelector('#lnd-dock .lnd-tr.cur'); if(!t) return; var n=nearest(t, e.clientX);
  if(n.id!==S.f) go(n.id);
  var k=document.querySelector('#lnd-dock .lnd-knob'), lb=document.getElementById('lnd-lab'), W=document.getElementById('lnd-dock').clientWidth;
  if(k) k.style.left=n.x+'px'; if(lb) clampLab(lb, n.x, W);
}
/* where the row, the dock and the trail are, for the corner buttons (distances from the viewport's bottom / the trail's top) */
function syncBtnVars(){
  var rw=document.getElementById('lnd-row'), dk=document.getElementById('lnd-dock'), tl=document.getElementById('lnd-trail'), st=de.style;
  if(rw && dk){ var d=dk.getBoundingClientRect(); st.setProperty('--lnd-rg', Math.round(d.bottom-rw.getBoundingClientRect().bottom)+'px'); st.setProperty('--lnd-dkh', Math.round(d.height)+'px'); }   /* relative to the dock, so a slide in progress does not skew them */
  if(tl) st.setProperty('--lnd-tt', Math.round(tl.getBoundingClientRect().top)+'px');
}
function dockUp(e){ if(!DRAG || e.pointerId!==DRAG.id) return; DRAG=null; var D=document.getElementById('lnd-dock'); D.classList.remove('drag'); render(); }
/* the card: up dives, down climbs, across moves along this track; a tap opens it */
function cardDown(e){ if((e.pointerType==='mouse' && e.button) || e.clientX<10 || e.clientX>innerWidth-10) return;   /* (the edges are iOS's own back gesture) */
  SW=null; sweep();   /* a new touch starts clean: nothing from an earlier slide or settle stays */
  /* a swipe may start on a button (Dive, Open sit low in the card, where a thumb often lands): the card only takes the finger once it has moved, so a plain tap still reaches the button */
  SW={id:e.pointerId, x:e.clientX, y:e.clientY, t:Date.now(), ax:'', nb:null, nbId:'', nbS:0, btn:!!e.target.closest('button')}; }
function sideId(d){ var r=row(), i=r.indexOf(S.f); return r[i+d] || ''; }
function dropNb(){ if(SW && SW.nb && SW.nb.parentNode) SW.nb.parentNode.removeChild(SW.nb); if(SW){ SW.nb=null; SW.nbId=''; SW.nbS=0; } }
/* a vertical drag: up pulls the first card inside up from below (Dive), down pulls the parent down from above (Rise); where there is nothing, a little resistance */
function vTarget(dy){ if(dy<0){ var ks=kids(S.f); return ks.length ? ks[0] : ''; } return S.path.length ? S.path[S.path.length-1] : ''; }
function vmove(c, dy){
  var id=vTarget(dy), sg=dy<0 ? -1 : 1;
  if(!id){ dropNb(); c.style.opacity=''; c.style.transform=T(0, dy*.25); return; }
  if(SW.nbS!==sg){ dropNb(); var nb=document.createElement('article'); nb.id='lnd-nb'; nb.className='lnd-glass'; nb.setAttribute('aria-hidden', 'true'); fill(nb, id); R.insertBefore(nb, c.nextSibling); SW.nb=nb; SW.nbId=id; SW.nbS=sg; }
  var D=reach2('u', c), y=dy*.6, p=Math.min(1, Math.abs(y)/D);
  c.style.transform=T(0, y); c.style.opacity=(1-p).toFixed(3); SW.nb.style.transform=T(0, y-sg*D); SW.nb.style.opacity=p.toFixed(3);
}
function cardMove(e){ if(!SW || e.pointerId!==SW.id) return; e.preventDefault();
  var c=document.getElementById('lnd-card'), dx=e.clientX-SW.x, dy=e.clientY-SW.y;
  if(!SW.ax && Math.max(Math.abs(dx), Math.abs(dy))>8){ SW.ax=(Math.abs(dy)>=1.7*Math.abs(dx)) ? 'v' : 'h'; try{ c.setPointerCapture(SW.id); }catch(er){} }   /* vertical only within ~30 degrees of straight up or down; anything else is sideways */
  if(SW.ax==='v'){ vmove(c, dy); return; }
  if(SW.ax!=='h') return;
  var sg=dx<0 ? 1 : -1, id=sideId(sg);
  if(!id){ dropNb(); c.style.transform=T(dx*.3, 0); return; }                       /* the end of the track: a little resistance */
  if(SW.nbS!==sg){ dropNb(); var nb=document.createElement('article'); nb.id='lnd-nb'; nb.className='lnd-glass'; nb.setAttribute('aria-hidden', 'true'); fill(nb, id); R.insertBefore(nb, c.nextSibling); SW.nb=nb; SW.nbId=id; SW.nbS=sg; }
  var D=reach2('l', c); c.style.transform=T(dx, 0); SW.nb.style.transform=T(dx+sg*D, 0);
}
function cardUp(e){
  if(!SW || e.pointerId!==SW.id) return; var dx=e.clientX-SW.x, dy=e.clientY-SW.y, dt=Math.max(1, Date.now()-SW.t), sw=SW, c=document.getElementById('lnd-card');
  if(sw.ax==='' && Math.abs(dx)<10 && Math.abs(dy)<10){ SW=null; c.style.transform=''; if(dt<600 && !sw.btn) open(); return; }
  if(sw.ax==='v'){
    var vv=dy/dt, ok=sw.nb && (Math.abs(dy)>70 || (Math.abs(dy)>30 && Math.abs(vv)>.4 && (vv<0)===(dy<0)));
    if(ok){ PEND={inFrom:offs(sw.nb), inOp:parseFloat(getComputedStyle(sw.nb).opacity), outOp:parseFloat(getComputedStyle(c).opacity)}; var up=sw.nbS<0; dropNb(); SW=null; c.style.opacity=''; if(up) dive(); else climb(); return; }
    var f0=offs(c), o0=parseFloat(getComputedStyle(c).opacity), nb0=sw.nb, nf=nb0 ? offs(nb0) : null, DV=reach2('u', c); SW=null; c.style.transform=''; c.style.opacity='';
    if(c.animate && !still()){ c.animate([{transform:T(f0[0], f0[1]), opacity:o0}, {transform:'none', opacity:1}], {duration:260, easing:EASE});
      if(nb0) nb0.animate([{transform:T(nf[0], nf[1]), opacity:parseFloat(getComputedStyle(nb0).opacity)}, {transform:T(0, nf[1]<0 ? -DV : DV), opacity:0}], {duration:260, easing:EASE, fill:'forwards'}); retire(nb0, nb0.getAnimations ? nb0.getAnimations()[0] : null, 260); }
    else if(nb0 && nb0.parentNode) nb0.parentNode.removeChild(nb0);
    return; }
  var vel=dx/dt, go1=sw.nb && (Math.abs(dx)>c.offsetWidth*.22 || (Math.abs(dx)>24 && Math.abs(vel)>.35 && (vel<0)===(dx<0)));
  if(go1){ PEND={inFrom:offs(sw.nb)}; var id=sw.nbId, sg=sw.nbS; dropNb(); SW=null; go(id, sg>0 ? 'l' : 'r'); return; }
  /* not far enough: both cards settle back */
  var from=offs(c), nbFrom=sw.nb ? offs(sw.nb) : null, nb=sw.nb, D=reach2('l', c); SW=null; c.style.transform='';
  if(c.animate && !still()){ c.animate([{transform:T(from[0], from[1])}, {transform:'none'}], {duration:240, easing:EASE});
    if(nb){ var tgt=nbFrom[0]>0 ? D : -D; nb.animate([{transform:T(nbFrom[0], 0)}, {transform:T(tgt, 0)}], {duration:240, easing:EASE, fill:'forwards'}); retire(nb, nb.getAnimations ? nb.getAnimations()[0] : null, 240); } }
  else if(nb && nb.parentNode) nb.parentNode.removeChild(nb);
}
function cardCancel(){ var c=document.getElementById('lnd-card'); if(SW) dropNb(); SW=null; sweep(); c.style.transform=''; c.style.opacity=''; }
function click(e){
  var b=e.target.closest('button'); if(!b || !R.contains(b)) return;
  var a=b.getAttribute('data-a'), lv=b.getAttribute('data-lv');
  if(a==='prev') step(-1); else if(a==='next') step(1); else if(a==='dive') dive(); else if(a==='open') open();
  else if(lv!=null){ lv=+lv; if(lv<S.path.length) climb(lv); }
}
/* ── on and off: MENU's Board view / Dock view ── */
function setOn(v){
  try{ sessionStorage.setItem(KEY, v ? '1' : '0'); }catch(e){}
  if(!v){ sync(); de.classList.remove('ln-dock'); }
  else { var c=window._altoLanesCurrent && window._altoLanesCurrent(); if(c && c!==S.f) reach(c); de.classList.add('ln-dock'); render(); }
  menuBtn();
}
function sync(){        /* the board picks up where the dock is */
  try{ var KK=window._altoLanesKids; if(S.path.length && KK && KK.go){ S.path.forEach(function(p){ KK.open(p, true); }); KK.go(S.f); } else if(window._altoLanesStep) window._altoLanesStep(S.f); }catch(e){}
}
/* Index (what the menu calls Map): a button of its own between search and MENU; it does exactly what the menu's item did (taps the page's own minimap toggle) */
function idxBtn(){
  if(document.getElementById('lnd-idx')) return; var b=document.createElement('button'); b.id='lnd-idx'; b.type='button'; b.setAttribute('aria-label', 'Index'); b.title='Index';
  b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 7h11M8.5 12h11M8.5 17h11"/><circle cx="4.5" cy="7" r=".9" fill="currentColor"/><circle cx="4.5" cy="12" r=".9" fill="currentColor"/><circle cx="4.5" cy="17" r=".9" fill="currentColor"/></svg>';
  var go=function(e){ e.stopPropagation(); var t=document.getElementById('minimap-toggle'); if(!t) return; var ev=new Event('touchend', {bubbles:true, cancelable:true}); Object.defineProperty(ev, 'changedTouches', {value:[]}); Object.defineProperty(ev, 'touches', {value:[]}); t.dispatchEvent(ev); };
  /* a finger acts on touchend, as search and MENU do (iOS drops the click of some taps); a mouse or the keyboard clicks */
  var t0=null; b.addEventListener('touchstart', function(e){ var t=e.touches[0]; t0=t && [t.clientX, t.clientY]; }, {passive:true});
  b.addEventListener('touchend', function(e){ var t=e.changedTouches && e.changedTouches[0], ok=t0 && (!t || Math.abs(t.clientX-t0[0])<10 && Math.abs(t.clientY-t0[1])<10); t0=null; if(!ok) return; e.preventDefault(); go(e); }, {passive:false});
  b.addEventListener('click', go);
  document.body.appendChild(b);
}
function menuBtn(){
  var b=document.getElementById('nav-drawer-body'); if(!b) return; var x=document.getElementById('drawer-dock-btn'), on=de.classList.contains('ln-dock');
  if(!x){ x=document.createElement('button'); x.id='drawer-dock-btn'; x.type='button'; x.className='drawer-btn'; x.onclick=function(){ setOn(!de.classList.contains('ln-dock')); var t=document.getElementById('hamburger-tab'); if(t && de.classList.contains('drawer-open')) t.click(); }; }
  var lab=on ? 'Board view' : 'Dock view', ic=on ? '<rect x="2.5" y="4" width="15" height="12" rx="2"/><path d="M5.5 8h4M10.5 12h4"/>' : '<rect x="4.5" y="2.5" width="11" height="9" rx="2"/><path d="M3 15.5h14"/><circle cx="8" cy="15.5" r="1.6" fill="currentColor"/>';
  var html='<span class="drawer-icon"><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6">'+ic+'</svg></span><span class="drawer-label">'+lab+'</span>';
  if(x.innerHTML!==html) x.innerHTML=html;
  var a=document.getElementById('drawer-scene-btn') || document.getElementById('drawer-mode-btn');
  if(a && a.parentNode){ if(a.nextSibling!==x) a.parentNode.insertBefore(x, a.nextSibling); } else if(x.parentNode!==b) b.appendChild(x);
}
/* ── start ── */
var _rq=0; function soon(){ if(_rq) return; _rq=requestAnimationFrame(function(){ _rq=0; if(R && de.classList.contains('ln-dock')){ look(); render(); } }); }
function start(){
  if(R || !phoneLanes()) return; data(); if(!MAIN || !MAIN.length) return;
  R=document.createElement('div'); R.id='lnd'; R.setAttribute('role', 'region'); R.setAttribute('aria-label', 'Timeline card and dock');
  R.innerHTML='<nav id="lnd-trail" aria-label="Where you are"></nav><article id="lnd-card" class="lnd-glass"></article><div id="lnd-peek"></div><div id="lnd-dock" class="lnd-glass" role="group"></div>';
  document.body.appendChild(R);
  var sv=null; try{ sv=JSON.parse(sessionStorage.getItem(KEY+':at')||'null'); }catch(e){}
  var c0=window._altoLanesCurrent && window._altoLanesCurrent();
  if(sv && sv.f && (sv.path||[]).every(function(p, i){ return (i ? kids(sv.path[i-1]) : MAIN).indexOf(p)>=0; }) && (sv.path.length ? kids(sv.path[sv.path.length-1]) : MAIN).indexOf(sv.f)>=0) S={path:sv.path, f:sv.f};
  else S={path:[], f:(c0 && MAIN.indexOf(c0)>=0) ? c0 : MAIN[0]};
  if(want()) de.classList.add('ln-dock');
  idxBtn();
  look(); render(); menuBtn();
  R.addEventListener('click', click);
  var D=document.getElementById('lnd-dock'), C=document.getElementById('lnd-card');
  D.addEventListener('pointerdown', dockDown); D.addEventListener('pointermove', dockMove); D.addEventListener('pointerup', dockUp); D.addEventListener('pointercancel', dockUp);
  C.addEventListener('pointerdown', cardDown); C.addEventListener('pointermove', cardMove); C.addEventListener('pointerup', cardUp);
  C.addEventListener('pointercancel', cardCancel);
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState==='hidden' || !SW) { if(!SW) sweep(); } });
  window.addEventListener('pagehide', sweep); window.addEventListener('resize', function(){ if(!SW) setTimeout(function(){ if(!SW) sweep(); }, 400); });
  /* (the page under it never hears the dock's fingers: no pinch of the hidden board, no runway drag) */
  ['touchstart','touchmove','gesturestart','gesturechange','wheel'].forEach(function(t){ R.addEventListener(t, function(e){ if(t!=='touchstart' || e.touches.length>1) e.preventDefault(); e.stopPropagation(); }, {passive:false}); });
  addEventListener('resize', soon); addEventListener('orientationchange', function(){ setTimeout(soon, 250); });
  var was=de.className;
  new MutationObserver(function(){ var now=de.className; if(now===was) return; var wasOpen=/\bdetail-open\b/.test(was); was=now;
    if(wasOpen && !de.classList.contains('detail-open') && de.classList.contains('ln-dock')){ var id=window._currentDetailType==='node' && window._currentDetailId; if(id && id!==S.f && window._ALTO_LANES.ev[id]) reach(id); }
    soon(); }).observe(de, {attributes:true, attributeFilter:['class', 'data-theme', 'data-style']});
  var nb=document.getElementById('nav-drawer-body'); if(nb) new MutationObserver(function(){ if(!document.getElementById('drawer-dock-btn') || document.getElementById('drawer-dock-btn').parentNode!==nb && !nb.contains(document.getElementById('drawer-dock-btn'))) menuBtn(); }).observe(nb, {childList:true});
  window._altoLanesDock={state:function(){ return {path:S.path.slice(), f:S.f, row:row().slice(), on:de.classList.contains('ln-dock')}; }, go:go, step:step, dive:dive, climb:climb, reach:reach, set:setOn};
}
window.addEventListener('load', function(){ start(); setTimeout(function(){ start(); soon(); }, 700); });
})();
"""
