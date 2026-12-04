"""The one popup a chip has: its name in bold, its one-line summary (chip_summaries.py), then the label key with its own letters lit
(chip_labels.py), on a card next to the chip with a pointer to it. The look is the label bubble Luke asked to have back (2026-12-02: "i want
you to revert to that there but also add the summary into it"), on the outline, lanes, System and detail pages alike; a chip with no key
simply has none. Only one exists, it never takes the pointer, it is never clipped, and it closes on leaving the chip, Esc or any key, a click
anywhere, wheel / scroll / resize, or the chip moving away. A page with neither labels nor summaries carries none of this."""
from __future__ import annotations

import json

CSS = ("<style id=\"alto-chiptip-css\">"
       "#alto-lbl-tip{position:fixed;left:0;top:0;z-index:2147483000;pointer-events:none;display:none;box-sizing:border-box;width:max-content;"
       "max-width:min(286px,calc(100vw - 16px));padding:8px 11px;border-radius:10px;text-align:left;background:var(--surface,#fff);color:var(--text,#222);"
       "border:1px solid var(--border,rgba(0,0,0,.2));box-shadow:0 8px 22px rgba(0,0,0,.25);font:13.2px/1.35 system-ui,-apple-system,sans-serif;}"
       "html.dark #alto-lbl-tip{background:var(--surface,#1c1c22);}"
       "#alto-lbl-tip>i{position:absolute;left:var(--ax,50%);width:8px;height:8px;margin-left:-5px;background:inherit;border:solid var(--border,rgba(0,0,0,.2));transform:rotate(45deg);}"
       "#alto-lbl-tip.up>i{bottom:-5px;border-width:0 1px 1px 0;}#alto-lbl-tip.dn>i{top:-5px;border-width:1px 0 0 1px;}"
       "#alto-lbl-tip .alto-tip-n{font-weight:600;}"
       "#alto-lbl-tip .alto-sum-t{margin-top:3px;}"
       "#alto-lbl-tip .alto-sum-k{margin-top:5px;}"
       "#alto-lbl-tip .alto-sum-k>div{display:flex;gap:7px;align-items:baseline;margin-top:2px;}"
       "#alto-lbl-tip b{display:inline-block;min-width:1.7em;text-align:center;font-weight:700;border:1px solid currentColor;border-radius:.8em;padding:0 .3em;font-size:.92em;opacity:.7;}"
       "#alto-lbl-tip div.on{font-weight:600;}"
       "#alto-lbl-tip div.on b{opacity:1;background:var(--text,#222);color:var(--surface,#fff);border-color:transparent;}"
       "@media print{#alto-lbl-tip{display:none !important;}}</style>")

# after the engine's chip-tip script and chip_labels' badges
JS = r"""(function(){
  var FOOT='.csym-btn,.esym-btn,.tsym-btn', GRACE=140, GAP=8, box=null, chip=null, byPointer=false, mx=-1, my=-1, away=0, late=0, raf=0, last='';
  var touch=false, pressT=0, held=false, holdT=0, sx=0, sy=0;
  function ref(c){ var o=c.getAttribute('onclick'), m=o&&o.match(/showDetail\('(char|env|theme)','([^']+)'/); return m; }
  function name(c){
    var n=c.getAttribute('data-tn')||c.getAttribute('data-tip')||c.getAttribute('title')||''; if(n) return n;
    var m=ref(c); if(m){ try{ var R=m[1]==='char'?CHARS:m[1]==='env'?ENVS:THEMES; if(R[m[2]]) return R[m[2]].name; }catch(e){} }
    var d=c.cloneNode(true); d.querySelectorAll('.alto-lbl,svg').forEach(function(e){ e.remove(); }); return d.textContent.replace(/\s+/g,' ').trim();
  }
  function sum(c){
    var S=window._ALTO_CHIPSUM||{}, n=name(c);
    return window._ALTO_CHIPTIP && Object.prototype.hasOwnProperty.call(S,n) ? S[n] : '';
  }
  function pg(c){
    var P=window._ALTO_CHIPPG; if(!P) return '';
    var has1=function(k){ return Object.prototype.hasOwnProperty.call(P,k); };
    var k=c.getAttribute('data-k'); if(!k){ var m=ref(c); k=m ? m[1]+':'+m[2] : ''; }
    if(k) return has1(k) ? P[k] : '';
    /* a card's footer chip carries no id: its class gives the axis, its name the chip */
    var cl=c.classList, kind=cl && cl.contains('esym-btn') ? 'env' : cl && cl.contains('tsym-btn') ? 'theme' : '';
    if(!kind) return '';
    try{ var R=kind==='env'?ENVS:THEMES, n=name(c); for(var id in R) if(R[id].name===n && has1(kind+':'+id)) return P[kind+':'+id]; }catch(e){}
    return '';
  }
  function has(c){ return !!(c.getAttribute('data-lbl') || sum(c) || pg(c)); }
  /* a card's footer chip, a chip on a detail page, or anything that wears a label */
  function chipOf(t){
    if(!t || !t.closest) return null;
    var c=t.closest('[data-lbl]'); if(c) return c;
    c=t.closest(FOOT); if(c && !c.closest('.node-card .node-footer')) c=null;
    if(!c){ c=t.closest('#detail-page [onclick*="showDetail("]'); if(c && !ref(c)) c=null; }
    return c && (sum(c) || pg(c)) ? c : null;
  }
  var noTip=window._altoChipNoTip;
  if(noTip) window._altoChipNoTip=function(c){ return has(c) ? true : noTip.apply(this,arguments); };
  function shown(){ return !!box && box.style.display==='block'; }
  function hide(){
    clearTimeout(late); clearTimeout(holdT); late=0; cancelAnimationFrame(raf); chip=null; away=0;
    if(box) box.style.display='none';
  }
  function el(tag,cls,text){ var e=document.createElement(tag); if(cls) e.className=cls; if(text) e.textContent=text; return e; }
  function fill(c){
    if(!box){ box=el('div'); box.id='alto-lbl-tip'; box.setAttribute('role','tooltip'); document.body.appendChild(box); }
    box.textContent='';
    box.appendChild(el('div','alto-tip-n',name(c)));
    var s=sum(c); if(s) box.appendChild(el('div','alto-sum-t',s)); var q=pg(c); if(q) box.appendChild(el('div','alto-sum-t','p. '+q));
    if(window._altoLblRows){ var k=el('div','alto-sum-k'); window._altoLblRows(c,k); if(k.firstChild) box.appendChild(k); }
    box.appendChild(el('i'));
    box.style.display='block'; last=''; place();
  }
  /* next to the chip, whatever the page's zoom or scroll: both are measured in the same coordinates */
  function place(){
    var c=chip.getBoundingClientRect(), key=[c.left,c.top,c.width,c.height,innerWidth,innerHeight].join();
    if(key===last) return; last=key;
    var W=document.documentElement.clientWidth||innerWidth, H=innerHeight, M=8;
    box.className=''; box.style.left='0px'; box.style.top='0px';
    var a=box.getBoundingClientRect();
    box.style.left='100px'; box.style.top='100px';
    var b=box.getBoundingClientRect(), kx=(b.left-a.left)/100||1, ky=(b.top-a.top)/100||1, w=a.width, h=a.height;
    function cx(v){ return Math.max(M, Math.min(v, W-w-M)); }
    function cy(v){ return Math.max(M, Math.min(v, H-h-M)); }
    var x=cx(c.left+c.width/2-w/2), y=c.top-h-GAP, how='up';
    if(y<M){ y=c.bottom+GAP; how='dn'; }
    box.className=how;
    box.style.setProperty('--ax', Math.max(12, Math.min((c.left+c.width/2-x)/kx, w/kx-12))+'px');
    box.style.left=((x-a.left)/kx)+'px'; box.style.top=((cy(y)-a.top)/ky)+'px';
  }
  function watch(){
    if(!chip) return;
    if(!chip.isConnected || !chip.getClientRects().length){ hide(); return; }
    var over=!byPointer || chipOf(document.elementFromPoint(mx,my))===chip;
    if(over) away=0; else if(!away) away=performance.now(); else if(performance.now()-away>GRACE){ hide(); return; }
    if(shown()) place();
    raf=requestAnimationFrame(watch);
  }
  function show(c,pointer,wait){
    if(chip===c){ away=0; return; }
    hide(); chip=c; byPointer=pointer;
    late=setTimeout(function(){ if(chip===c && c.isConnected && has(c)) fill(c); }, wait);
    raf=requestAnimationFrame(watch);
  }
  addEventListener('pointerdown', function(e){ touch=e.pointerType==='touch'; if(!chip || chipOf(e.target)!==chip) hide(); }, true);
  addEventListener('pointermove', function(e){ if(e.pointerType!=='touch'){ mx=e.clientX; my=e.clientY; } }, true);
  document.addEventListener('mouseover', function(e){
    if(touch && e.isTrusted) return;                       /* a tap's stand-in mouse events */
    var c=chipOf(e.target); if(!c) return;
    if(e.isTrusted){ mx=e.clientX; my=e.clientY; }
    show(c, e.isTrusted, 120);
  }, true);
  document.addEventListener('mouseout', function(e){
    if(!chip || (touch && e.isTrusted) || !chip.contains(e.target) || (e.relatedTarget && chip.contains(e.relatedTarget))) return;
    if(!e.isTrusted) hide(); else away=away||performance.now();
  }, true);
  /* a touch screen: a long press shows a labelled chip's card; a chip with a summary shows on the first tap and opens on the next */
  document.addEventListener('touchstart', function(e){
    window._altoLblTouch=true; touch=true; held=false; clearTimeout(pressT);
    var c=e.target.closest && e.target.closest('[data-lbl]'); if(!c || !e.touches[0]) return; sx=e.touches[0].clientX; sy=e.touches[0].clientY;
    pressT=setTimeout(function(){ held=true; show(c,false,0); setTimeout(function(){ clearTimeout(holdT); holdT=setTimeout(hide,2600); },20); },450);
  }, {passive:true,capture:true});
  document.addEventListener('touchmove', function(e){ var t=e.touches[0]; if(t && (Math.abs(t.clientX-sx)>8 || Math.abs(t.clientY-sy)>8)) clearTimeout(pressT); }, {passive:true,capture:true});
  document.addEventListener('touchend', function(){ clearTimeout(pressT); }, {passive:true,capture:true});
  document.addEventListener('contextmenu', function(e){ if(window._altoLblTouch && e.target.closest && e.target.closest('[data-lbl]')) e.preventDefault(); }, true);
  addEventListener('click', function(e){
    if(held){ held=false; e.preventDefault(); e.stopImmediatePropagation(); return; }
    var c=chipOf(e.target);
    if(touch && c && (sum(c) || pg(c)) && !(chip===c && shown())){
      e.preventDefault(); e.stopImmediatePropagation(); show(c,false,0); return;
    }
    hide();
  }, true);
  ['keydown','wheel','scroll','resize','blur','gesturestart','popstate','hashchange'].forEach(function(n){
    addEventListener(n, function(e){ if(n!=='blur' || e.target===window) hide(); }, {capture:true, passive:true});
  });
  document.addEventListener('mouseleave', hide);
  window._altoTipHide=hide;
})();"""


# Exam Mode's lines on the card (exam_mode.py: where a chip is already used), and a chip with only those still gets one
_PG = "var q=pg(c); if(q) box.appendChild(el('div','alto-sum-t','p. '+q));"
_EXAM = (("sum(c) || pg(c)); }", "sum(c) || pg(c) || (window._altoExamHas && window._altoExamHas(c))); }"),
         ("return c && (sum(c) || pg(c)) ? c : null;", "return c && (sum(c) || pg(c) || (window._altoExamHas && window._altoExamHas(c))) ? c : null;"),
         (_PG, _PG + " if(window._altoExamTip) window._altoExamTip(c, box);"),
         # a tap on an Exam chip's ✓ bubble is the switch, never the popup's first tap
         ("var c=chipOf(e.target);\n    if(touch && c && (sum(c)",
          "var c=chipOf(e.target); if(c && e.target.closest && e.target.closest('.ex-ck')){ hide(); return; }\n    if(touch && c && (sum(c)"))
_DETAIL = """c=t.closest('#detail-page [onclick*="showDetail("]');"""


def block(exam: bool = False) -> str:
    """exam: the page has Exam Mode (exam_mode.py), whose steps' chips get the same popup as a detail page's."""
    import re
    js = re.sub(r"/\*.*?\*/", "", JS, flags=re.S)
    plain = "\n".join(x.strip() for x in js.splitlines() if x.strip())
    if not exam:
        return CSS + '<script id="alto-chiptip-js">' + plain + "</script>\n"
    js = js.replace(_DETAIL, _DETAIL.replace("\"]'", "\"],#alto-exam [onclick*=\"showDetail(\"]'"))
    for a, b in _EXAM:
        js = js.replace(a, b, 1)
    # Exam's popup is owner-only (exam_mode.owner_open: a share snapshot empties it); the plain popup after it runs only where that one
    # did not, i.e. on a share link, which so carries no Exam hook.
    from .exam_mode import owner_open
    return (CSS + owner_open() + "\n".join(x.strip() for x in js.splitlines() if x.strip()) + "</script>\n"
            + '<script id="alto-chiptip-js">if(!window._altoTipHide)' + plain + "</script>\n")


_CASEBOOK = r"casebookconnect\.com/[^\"'\s]*#page-(\d+)"


def chip_pages(brief) -> dict:
    """{"env:id"|"theme:id": casebook page} for each chip whose own data gives one: its casebook cite's page (the #page-N its Casebook
    link jumps to), else a casebook #page-N link in its notes. Never invented. Shared by the popup and Exam's Copy outline."""
    import re
    pages = {}
    for ai, ax in enumerate((getattr(brief, "axes", None) or [])[:2]):
        kind = ("env", "theme")[ai]
        for v in ax.values:
            p = str((getattr(v, "cite", None) or {}).get("p") or "").strip()
            if not p:
                m = re.search(_CASEBOOK, " ".join((sec.t or "") for sec in v.sections or []))
                p = m.group(1) if m else ""
            if p:
                pages[kind + ":" + v.id] = p
    return pages


def with_card(parts: str, exam: bool = False, brief=None) -> str:
    """The labels' and summaries' blocks, then the card they share; nothing on a page with none of those and no chip with a casebook page
    (an Exam page always has the card: its chips show where a chip is already used)."""
    pages = chip_pages(brief)
    if not (parts or exam or pages):
        return ""
    data = ("<script>window._ALTO_CHIPPG=" + json.dumps(pages, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
            + ";</script>\n") if pages else ""
    return parts + data + block(exam)
