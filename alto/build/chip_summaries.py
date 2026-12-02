"""Chip summaries: one line on a chip (a case) that jogs the memory, printed in ink-saver under the card that carries the chip.

Luke, 2026-11-28: "in ink saver, I want one line summaries of the starred cases included in the node with enough to jog my memory of the
case facts, holding, and reasoning". A summary belongs to the chip (Entity.summary / AxisValue.summary, set by set_chip_summaries); the
outline's and the horizontal timeline's ink-saver print (print_views.flowStage) lists, under each card's chips, one line "★ Name — summary" for
every ★ chip on that card that has one. On screen, a page whose owner switched on brief.chip_tip_summaries also shows a chip's summary under
its name in the hover label (computers only). A page with no summary gets none of this (byte-identical).
"""
from __future__ import annotations

import json

CSS = "<style id=\"alto-ink-sum-css\">html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-sum{margin:2px 0 0 !important;padding:0 !important;font-size:9.5px !important;line-height:1.25 !important;}</style>\n"

# runs in flowStage with `cl` (the card's compact copy) before icon-only chips are dropped
HOOK = ("var SUMS = window._ALTO_CHIPSUM || {}, sl = {};\n"
        "      cl.querySelectorAll('.csym-btn, .esym-btn, .tsym-btn').forEach(function(b){\n"
        "        var nm = b.getAttribute('data-tn') || b.getAttribute('title') || '';\n"
        "        if(SUMS[nm] && !sl[nm] && b.querySelector('.alto-lbl.star')){ sl[nm] = 1; var sx = document.createElement('div'); sx.className = 'ink-sum';\n"
        "          /* a horizontal timeline's sheets: the note opens with the short name (what the chip shows), and a case starred on several cards prints its note once; later cards say where */\n"
        "          var sh = COMP ? (function(){ var c = b.cloneNode(true); c.querySelectorAll('.alto-lbl, svg').forEach(function(e){ e.remove(); }); return c.textContent.replace(/\\s+/g, ' ').trim(); })() : '';\n"
        "          sh = sh && sh.length < nm.length ? sh : nm;\n"
        "          if(COMP && sumSeen[nm]) sx.textContent = '\\u2605 ' + sh + ' \\u2014 see ' + sumSeen[nm];\n"
        "          else { if(COMP) sumSeen[nm] = NUMOF(items[i].id) || '1'; sx.textContent = '\\u2605 ' + (COMP ? sh : nm) + ' \\u2014 ' + SUMS[nm]; }\n"
        "          cl.appendChild(sx); } });")


def table(brief) -> dict:
    """{chip name: summary} for every chip that has one."""
    out = {}
    for e in getattr(brief, "entities", None) or []:
        if (e.summary or "").strip():
            out[e.name] = e.summary.strip()
    for ax in (getattr(brief, "axes", None) or [])[:2]:
        for v in ax.values:
            if (v.summary or "").strip():
                out[v.name] = v.summary.strip()
    return out


# The summary's popup is its own fixed box on <body>, not the card's footer label: no card or System body can clip it, only one can exist, it
# never takes the pointer, and it closes on leaving the chip, Esc or any key, a click anywhere, wheel / scroll / resize, or the chip moving
# away (Luke 2026-12-02: "cannot but off these popups").
TIP_CSS = ("<style id=\"alto-chiptip-css\">#alto-sumtip{position:fixed;left:0;top:0;z-index:2147483000;pointer-events:none;box-sizing:border-box;"
           "width:max-content;max-width:min(260px,calc(100vw - 16px));padding:6px 10px 7px;border-radius:8px;font-size:11.5px;line-height:1.4;"
           "text-align:left;background:var(--bg);color:var(--text);border:1px solid var(--border);box-shadow:0 8px 22px var(--card-shadow);}\n"
           "#alto-sumtip[hidden]{display:none;}\n"
           "#alto-sumtip .alto-sum-t{display:block;margin-top:2px;font-weight:400;}\n"
           "#alto-sumtip .alto-sum-k{margin-top:6px;padding-top:5px;border-top:1px solid var(--border);font-size:10.5px;}\n"
           "#alto-sumtip .alto-sum-k>div{display:flex;gap:6px;opacity:.6;}#alto-sumtip .alto-sum-k>div.on{opacity:1;}\n"
           "#alto-sumtip .alto-sum-k b{min-width:1.4em;}\n"
           "@media print{#alto-sumtip{display:none;}}</style>")

# after the engine's chip-tip script: a chip with a summary gets this popup instead of the engine's label
TIP_JS = r"""(function(){
  var noTip=window._altoChipNoTip;
  if(!noTip) return;
  var SEL='.csym-btn,.esym-btn,.tsym-btn', GRACE=140, box=null, chip=null, byPointer=false, mx=-1, my=-1, away=0, late=0, raf=0, touch=false;
  function name(c){ return c.getAttribute('data-tn')||c.getAttribute('data-tip')||c.getAttribute('title')||''; }
  function sum(c){
    var S=window._ALTO_CHIPSUM||{}, n=name(c);
    return window._ALTO_CHIPTIP && Object.prototype.hasOwnProperty.call(S,n) ? S[n] : '';
  }
  window._altoChipNoTip=function(c,label){ return sum(c) ? true : noTip.apply(this,arguments); };
  function chipOf(t){ var c=t && t.closest && t.closest(SEL); return c && c.closest('.node-card .node-footer') && sum(c) ? c : null; }
  window._altoSumHas=function(el){ return !!chipOf(el); };
  function hide(){
    clearTimeout(late); late=0; cancelAnimationFrame(raf); chip=null; away=0;
    if(box) box.hidden=true;
  }
  function place(){
    var c=chip.getBoundingClientRect(), W=document.documentElement.clientWidth||innerWidth, H=innerHeight;
    box.style.left='0px'; box.style.top='0px';
    var a=box.getBoundingClientRect();
    box.style.left='100px'; box.style.top='100px';
    var b=box.getBoundingClientRect(), kx=(b.left-a.left)/100||1, ky=(b.top-a.top)/100||1, w=a.width, h=a.height, M=8;
    function cx(v){ return Math.max(M, Math.min(v, W-w-M)); }
    function cy(v){ return Math.max(M, Math.min(v, H-h-M)); }
    var x=cx(c.left+c.width/2-w/2), y=c.top-h-6;
    var body=chip.closest('.node[data-solar] .node-card');
    if(body){                                  // a System body: beside the circle, so its words stay readable
      var r=body.getBoundingClientRect(), mid=cy(c.top+c.height/2-h/2);
      if(r.right+8+w<=W-M){ x=r.right+8; y=mid; }
      else if(r.left-8-w>=M){ x=r.left-8-w; y=mid; }
      else if(r.bottom+8+h<=H-M){ y=r.bottom+8; }
      else if(r.top-8-h>=M){ y=r.top-8-h; }
    }
    if(y<M) y=c.bottom+6;
    box.style.left=((x-a.left)/kx)+'px'; box.style.top=((cy(y)-a.top)/ky)+'px';
  }
  function watch(){
    if(!chip) return;
    if(!chip.isConnected || !chip.getClientRects().length){ hide(); return; }
    var over=!byPointer || chipOf(document.elementFromPoint(mx,my))===chip;
    if(over) away=0; else if(!away) away=performance.now(); else if(performance.now()-away>GRACE){ hide(); return; }
    if(box && !box.hidden) place();
    raf=requestAnimationFrame(watch);
  }
  function show(c,pointer,wait){
    if(chip===c){ away=0; return; }
    hide(); chip=c; byPointer=pointer;
    late=setTimeout(function(){
      if(chip!==c || !c.isConnected) return;
      if(!box){ box=document.createElement('div'); box.id='alto-sumtip'; box.setAttribute('role','tooltip'); document.body.appendChild(box); }
      box.textContent=name(c);
      var d=document.createElement('span'); d.className='alto-sum-t'; d.textContent=sum(c); box.appendChild(d);
      if(window._altoLblRows){ var k=document.createElement('div'); k.className='alto-sum-k'; window._altoLblRows(c,k); if(k.firstChild) box.appendChild(k); }
      var ink=getComputedStyle(c).color;
      box.style.borderColor='color-mix(in srgb, '+ink+' 55%, var(--border))';
      box.hidden=false; place();
    }, wait);
    raf=requestAnimationFrame(watch);
  }
  addEventListener('pointerdown', function(e){ touch=e.pointerType==='touch'; if(!chip || chipOf(e.target)!==chip) hide(); }, true);
  addEventListener('pointermove', function(e){ if(e.pointerType!=='touch'){ mx=e.clientX; my=e.clientY; } }, true);
  document.addEventListener('mouseover', function(e){
    if(touch && e.isTrusted) return;                       // a tap's stand-in mouse events
    var c=chipOf(e.target); if(!c) return;
    if(e.isTrusted){ mx=e.clientX; my=e.clientY; }
    show(c, e.isTrusted, 120);
  }, true);
  document.addEventListener('mouseout', function(e){
    if(!chip || (touch && e.isTrusted)) return;
    var c=e.target && e.target.closest && e.target.closest(SEL);
    if(c!==chip || (e.relatedTarget && c.contains(e.relatedTarget))) return;
    if(!e.isTrusted) hide(); else away=away||performance.now();
  }, true);
  addEventListener('click', function(e){
    var c=chipOf(e.target);
    if(touch && c && !(chip===c && box && !box.hidden)){     // first tap shows, the next one opens the chip's page
      e.preventDefault(); e.stopImmediatePropagation(); show(c,false,0); return;
    }
    hide();
  }, true);
  ['keydown','wheel','scroll','resize','blur','gesturestart','popstate','hashchange'].forEach(function(n){
    addEventListener(n, function(e){ if(n!=='blur' || e.target===window) hide(); }, {capture:true, passive:true});
  });
  document.addEventListener('mouseleave', hide);
})();"""


def tip_block(brief) -> str:
    """The hover label's summary line, and the page's switch for it. Only a page with summaries carries it (the table is print_views')."""
    if brief is None or not table(brief):
        return ""
    on = 1 if getattr(brief, "chip_tip_summaries", False) else 0
    return (TIP_CSS + '<script id="alto-chiptip-js">window._ALTO_CHIPTIP=' + str(on) + ";"
            + "".join(x.strip() + "\n" for x in TIP_JS.splitlines()) + "</script>\n")


# the editing bar's switch, put in manual_edit's script only on a page with summaries: (where, what goes before it)
_EDIT = [
    ("    if(kind === 'pg' && id === 'extend' && p.length === 2){",
     "    if(kind === 'pg' && id === 'chiptip' && p.length === 2){\n"
     "      return {kind:'card', get:function(){ return window._ALTO_CHIPTIP ? 1 : 0; }, set:function(v){ window._ALTO_CHIPTIP = v ? 1 : 0; tipSync(); }};\n"
     "    }\n"),
    ("      + (window._ALTO_LANES ? '<button type=\"button\" class=\"ee-h ee-box\"",
     "      + '<button type=\"button\" class=\"ee-h ee-tip\" title=\"Hovering a chip also shows its one-line summary (on a computer).\">Chip summaries</button>'\n"),
    ("else if(t.classList.contains('ee-ext')) setExtend(!EXT); ",
     "else if(t.classList.contains('ee-tip')){ change('pg|chiptip', window._ALTO_CHIPTIP ? 0 : 1); } "),
    ("  function extSync(){",
     "  function tipSync(){ document.querySelectorAll('#alto-edit-exit .ee-tip').forEach(function(b){ var on = !!window._ALTO_CHIPTIP;\n"
     "    b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); }); }\n"),
    ("document.body.appendChild(b); placePill(); setMove(MOVE); extSync(); ", None),
]
_EDIT_CSS = ("  #alto-edit-exit .ee-tip{padding:0 12px;font-size:12.5px;white-space:nowrap;}\n"
             "  html.mobile #alto-edit-exit .ee-tip{display:none;}\n"
             "  #alto-edit-exit .ee-tip.on{background:#f4f6fc;color:#12151f;font-weight:600;}\n")


def patch_manual(js: str, css: str, brief) -> tuple[str, str]:
    """manual_edit's script and style with the switch in them (only on a page with summaries)."""
    if not table(brief) or any(at not in js for at, _ in _EDIT) or "</style>" not in css:
        return js, css
    for at, new in _EDIT:
        js = js.replace(at, at + "tipSync(); " if new is None else new + at, 1)
    i = css.rindex("</style>")
    return js, css[:i] + _EDIT_CSS + css[i:]


def splice(css: str, js: str, brief) -> str:
    t = table(brief) if brief is not None else {}
    if not t:
        return css + js.replace("      @@INKSUM@@\n", "")
    data = "window._ALTO_CHIPSUM=" + json.dumps(t, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";"
    js = js.replace("@@INKSUM@@", HOOK)
    return CSS + css + js.replace('<script id="alto-print-views-js">', '<script id="alto-print-views-js">' + data, 1)
