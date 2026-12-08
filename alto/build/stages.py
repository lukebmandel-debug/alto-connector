"""Stages over units, and nest-numbered cards, on a horizontal timeline (Luke 2026-12-05, Civ Pro: every event its own
numbered unit, in lawsuit order, under the stage of the lawsuit it belongs to).

brief.stages = [{label, summary?, from}]: a header over a run of units, from unit `from` to the next stage's. Shown
  * on the board (desktop and the phone's whole view): a rule over the stage's units with its name riding along it,
    above everything on the board; a click opens the Overview at that stage's paragraph;
  * on the phone's one-card view: the stage's name over the unit's name above each card;
  * in the ink print: a heading row before the first unit of the stage.
The summaries stay in the brief (the Overview carries the prose); only the labels reach the page.

brief.nest_numbers = true: every card is numbered by its nesting (node.nest) instead of unit.place — an event is its
unit's number (3), the cards nested in it 3.a, 3.b, theirs 3.a.1, 3.a.2 … the same path style as an outline's
(numbering.py: letter, .n, .n, -n, letters again). The build, the tools and
the page agree: nest_numbers() here and NUMS_JS on the page walk the same order (ACT_SEQS) and the same parents
(lanes._nest_of / _ALTO_LANES.ev[id].p). Edit mode numbers again after a change through the same function.

A page with neither is built exactly as it was: patch_page returns it untouched.
"""
from __future__ import annotations

from .brief import stage_spans, unit_nos
from .sanitize import js_json
from .verify import VerifyError


def on(brief) -> bool:
    return bool(getattr(brief, "stages", None)) or bool(getattr(brief, "nest_numbers", False))


def nest_numbers(brief, nodes) -> dict:
    """id -> number for a nest-numbered horizontal timeline, on placed nodes (builder.place). In each unit the cards
    whose parent is not in that unit are its top cards: one top card is the unit's number, several are u.1, u.2 …;
    a child is its parent's number + "." + its place among its siblings (page order)."""
    from .lanes import _nest_of
    by = {n.id: n for n in nodes}
    nos = unit_nos(brief) or list(range(1, len(brief.acts) + 1))
    seqs: list = [[] for _ in brief.acts]
    for n in nodes:
        if 0 <= n.act < len(seqs):
            seqs[n.act].append(n.id)
    par = {n.id: _nest_of(n, by) for n in nodes}
    from .numbering import path_numbers
    kids: dict = {}
    for q in seqs:
        in_q = set(q)
        for i in q:
            p = par.get(i)
            if p and p in in_q:
                kids.setdefault(p, []).append(i)
    return path_numbers(seqs, kids, par, nos)


def path_digits(seqs: list, par: dict, nos: list) -> dict:
    out: dict = {}
    for a, q in enumerate(seqs):
        in_q = set(q)
        kids: dict = {}
        for i in q:
            p = par.get(i)
            if p and p in in_q:
                kids.setdefault(p, []).append(i)
        roots = [i for i in q if not (par.get(i) and par[i] in in_q)]
        seen: set = set()

        def walk(x, pre):
            if x in seen:
                return
            seen.add(x)
            out[x] = pre
            for j, k in enumerate(kids.get(x, [])):
                walk(k, f"{pre}.{j + 1}")

        u = str(nos[a] if a < len(nos) else a + 1)
        if len(roots) == 1:
            walk(roots[0], u)
        else:
            for j, r in enumerate(roots):
                walk(r, f"{u}.{j + 1}")
    return out


# The page's side. _altoStageAt(a): the stage that starts at unit a (or null). _altoLanesNums(seqs?): the numbers, as
# nest_numbers() above. _altoLanesRenum(): NODE_ORDER_MAP and the cards' number labels again, after an edit.
HEAD_JS = r"""(function(){
  var S=window._ALTO_STAGES||[];
  window._altoStageAt=function(a){ for(var i=0;i<S.length;i++){ var n=S[i+1]; if(S[i].from===a && (!n || n.from>a)) return S[i]; } return null; };
  window._altoStageRoom=S.length ? 40 : 0;
  window._altoStageOf=function(a){ var r=null; for(var i=0;i<S.length;i++) if(S[i].from<=a) r=S[i]; return r; };
  /* the phone's one-card view: the stage's name over the unit's name above every card (blocks.py UNIT_GLUE's label) */
  window._altoStageKick=function(u, a){ var s=S.length && window._altoStageOf(a); if(!s || !u) return;
    var t=u.textContent, k=document.createElement('span'); k.className='alto-stg-k'; k.textContent=s.label;
    u.textContent=''; u.appendChild(k); u.appendChild(document.createTextNode(t)); };
  /* the board: a rule over each stage's units, its name riding along it while the stage is in view (sticky, like the units' labels) */
  var T=0;
  window._altoStageBands=function(world, cuts, R, again){
    /* (once more when the cards have finished moving: a family that opens glides into place) */
    if(!again){ clearTimeout(T); T=setTimeout(function(){ window._altoStageBands(world, cuts, R, 1); }, 650); }
    [].slice.call(world.querySelectorAll('.alto-stage')).forEach(function(e){ e.remove(); });
    if(!S.length || !cuts || !R) return;
    var wr=world.getBoundingClientRect(), k=(world.offsetWidth && wr.width/world.offsetWidth)||1, top=Infinity;
    [].forEach.call(world.querySelectorAll('.node .node-card, .lanes-flag, .lanes-unit .lu-chip, #lanes-ulabels .lu-chip'), function(e){
      var r=e.getBoundingClientRect(); if(r.height>0) top=Math.min(top, (r.top-wr.top)/k); });
    if(!isFinite(top)) return;
    var y=Math.max(4, top-34);
    S.forEach(function(s, i){
      var a0=s.from, a1=(S[i+1] ? S[i+1].from : R.length)-1;
      while(a0<=a1 && !R[a0]) a0++; while(a1>=a0 && !R[a1]) a1--;
      if(a0>a1) return;
      var x0=cuts[a0], x1=cuts[a1+1]; if(x0==null || x1==null || x1-x0<20) return;
      var b=document.createElement('div'); b.className='alto-stage'; b.setAttribute('data-stage', i);
      b.style.left=(x0+10).toFixed(1)+'px'; b.style.width=(x1-x0-20).toFixed(1)+'px'; b.style.top=y.toFixed(1)+'px';
      var l=document.createElement('button'); l.type='button'; l.className='alto-stage-l'; l.textContent=s.label; l.title=s.label+' — open in the Overview';
      l.addEventListener('click', function(ev){ ev.stopPropagation(); window._altoStageOpen(s); });
      b.appendChild(l); world.appendChild(b);
    });
  };
  window._altoStageOpen=function(s){
    try{ if(typeof summaryOpen!=='undefined' && !summaryOpen && typeof toggleSummary==='function') toggleSummary(); }catch(e){}
    var want=String(s.label||'').toLowerCase().replace(/[.\s]+$/,'');
    setTimeout(function(){ var w=document.getElementById('summary-wrap'), hit=null;
      [].forEach.call(document.querySelectorAll('#summary-inner b, #summary-inner h2'), function(e){ if(!hit && (e.textContent||'').toLowerCase().replace(/[.\s]+$/,'').trim()===want) hit=e; });
      if(w && hit) w.scrollTop=Math.max(0, hit.getBoundingClientRect().top-w.getBoundingClientRect().top+w.scrollTop-12); }, 60);
  };
  if(!window._ALTO_NEST_NUMS) return;
  /* numbering.py's seg(): level 1 a letter (.a), then .n, .n, -n, and a letter again */
  var seg=function(d, i){ var c=(d-1)%4, s='', n=i+1;
    if(c===0){ while(n>0){ var m=(n-1)%26; s=String.fromCharCode(97+m)+s; n=Math.floor((n-1)/26); } return (d===1 ? '.' : '')+s; }
    return (c===3 ? '-' : '.')+n; };
  window._altoLanesNums=function(seqs){
    seqs=seqs || (typeof ACT_SEQS!=='undefined' ? ACT_SEQS : []);
    var ev=(window._ALTO_LANES && window._ALTO_LANES.ev) || {}, out={};
    var uno=function(a){ return window._altoUnitNo ? window._altoUnitNo(a) : a+1; };
    seqs.forEach(function(q, a){
      var inQ={}, kids={}, seen={}; q.forEach(function(i){ inQ[i]=1; });
      var par=function(i){ var p=(ev[i]||{}).p; return (p && inQ[p]) ? p : ''; };
      q.forEach(function(i){ var p=par(i); if(p) (kids[p]=kids[p]||[]).push(i); });
      var roots=q.filter(function(i){ return !par(i); });
      var walk=function(x, pre, d){ if(seen[x]) return; seen[x]=1; out[x]=pre; (kids[x]||[]).forEach(function(c, j){ walk(c, pre+seg(d+1, j), d+1); }); };
      var u=String(uno(a));
      if(roots.length===1) walk(roots[0], u, 0); else roots.forEach(function(r, j){ walk(r, u+seg(1, j), 1); });
    });
    return out;
  };
  window._altoLanesRenum=function(){
    if(typeof NODE_ORDER_MAP==='undefined') return; var m=window._altoLanesNums();
    Object.keys(m).forEach(function(id){ if(NODE_ORDER_MAP[id]!==m[id]){ NODE_ORDER_MAP[id]=m[id];
      var b=document.querySelector('#node-'+id+' .node-order'); if(b && b.textContent!==m[id]) b.textContent=m[id]; } });
    if(window._altoSortOrder) window._altoSortOrder();
  };
})();"""

CSS = """<style id="alto-stages-css">
  html.alto-lanes .alto-stage{position:absolute;z-index:61;height:26px;pointer-events:none;
    border-top:1.5px solid color-mix(in srgb,var(--text,#222) 30%,transparent);box-sizing:border-box;}
  html.alto-lanes .alto-stage::before,html.alto-lanes .alto-stage::after{content:'';position:absolute;top:-1.5px;width:1.5px;height:9px;
    background:color-mix(in srgb,var(--text,#222) 30%,transparent);}
  html.alto-lanes .alto-stage::before{left:0;} html.alto-lanes .alto-stage::after{right:0;}
  html.alto-lanes .alto-stage-l{position:sticky;left:20px;display:inline-block;margin:-11px 0 0 14px;pointer-events:auto;cursor:pointer;
    font-family:inherit;font-size:11px;font-weight:800;line-height:1.2;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap;
    color:color-mix(in srgb,var(--text,#222) 72%,transparent);background:var(--surface,#fff);padding:4px 11px;border-radius:12px;
    border:1.5px solid color-mix(in srgb,var(--text,#222) 22%,transparent);-webkit-tap-highlight-color:transparent;}
  html.alto-lanes .alto-stage-l:hover{border-color:color-mix(in srgb,var(--text,#222) 55%,transparent);color:var(--text,#222);}
  html.alto-lanes .alto-stage-l:focus-visible{outline:2px solid var(--accent,#4a9eff);outline-offset:2px;}
  html.mobile .alto-stage{display:none !important;}
  html.mobile .node-unit .alto-stg-k{display:block;font-size:9px;letter-spacing:.18em;font-weight:700;opacity:.7;margin-bottom:3px;color:var(--text,#222);}
  html.printing .alto-stage{display:none !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-stage{border:0 !important;border-bottom:1.5px solid #000 !important;border-radius:0 !important;
    padding:2px 0 3px !important;margin-top:6px !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-stage .node-order{display:none !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-stage .node-title{font-size:11px !important;letter-spacing:.16em !important;}
</style>"""

# (what the page says, what it says instead) — required ones must be in every lanes page; the rest only where present
_REQUIRED = (
    # the engine's card numbers: a nest-numbered page's own, before the flat unit.place
    ("|| `${actIdx+1}.${seqIdx+1}`;",
     "|| (window._ALTO_NEST_NUMS && window._ALTO_NEST_NUMS[id]) || `${actIdx+1}.${seqIdx+1}`;"),
    # the board leaves room above it for the stage rule (lanes.py lanesRoom)
    ("top:Math.max(t, wo+56)};", "top:Math.max(t, wo+56)+(window._altoStageRoom||0)};"),
    # the stage rules, once the units are placed (lanes.py units())
    ("  unitPin();\n}\nvar UL=null;",
     "  window._altoStageArgs=[world, cuts, R];\n  unitPin();\n}\nvar UL=null;"),
    # … drawn once the nested cards are placed too, so the rule sits above everything on the board
    ("  placeKids();\n",
     "  placeKids();\n  if(window._altoStageBands && window._altoStageArgs) try{ window._altoStageBands.apply(null, window._altoStageArgs); }catch(e){}\n"),
    # the phone's one-card view: the unit's name over each card (blocks.py UNIT_GLUE)
    ("      u.textContent = a.label;\n",
     "      u.textContent = a.label; if(window._altoStageKick) window._altoStageKick(u, OF[el.id.slice(5)]);\n"),
)
_OPTIONAL = (
    # print: a stage's heading row before its first unit's (print_views.py)
    ("        var hid = '\\u0001u' + u.a; items.push({id:hid, d:0, p:'', unit:u, title:u.n + '  ' + u.t}); seen[hid] = 1;",
     "        var sg = window._altoStageAt && window._altoStageAt(u.a);\n"
     "        if(sg){ var sid = '\\u0001s' + u.a; items.push({id:sid, d:0, p:'', unit:{a:-1, n:'', t:sg.label}, stage:1, title:sg.label}); seen[sid] = 1; }\n"
     "        var hid = '\\u0001u' + u.a; items.push({id:hid, d:0, p:'', unit:u, title:u.n + '  ' + u.t}); seen[hid] = 1;"),
    ("uh.className = 'node-card ink-card hub ink-unit';",
     "uh.className = 'node-card ink-card hub ink-unit' + (items[i].stage ? ' ink-stage' : '');"),
    # edit mode: numbers again after a change (manual_edit.py syncCards, lnSync)
    ("      else { var om = {}; seqs.forEach(",
     "      else if(window._altoLanesNums) fill(NODE_ORDER_MAP, window._altoLanesNums(seqs));\n      else { var om = {}; seqs.forEach("),
    ("  function lnSync(){ if(window._altoLanesDerive) try{ window._altoLanesDerive(LN); }catch(e){} }",
     "  function lnSync(){ if(window._altoLanesDerive) try{ window._altoLanesDerive(LN); }catch(e){} if(window._altoLanesRenum) try{ window._altoLanesRenum(); }catch(e){} }"),
)

ANCHOR = '<meta name="theme-color" id="meta-theme"'


def head_block(brief, nodes) -> str:
    stages = [{"label": s["label"], "from": a0} for s, a0, _a1 in stage_spans(brief)]
    data = "window._ALTO_STAGES=" + js_json(stages, separators=(",", ":")) + ";"
    if getattr(brief, "nest_numbers", False):
        data += "window._ALTO_NEST_NUMS=" + js_json(nest_numbers(brief, nodes), separators=(",", ":")) + ";"
    return '<script id="alto-stages">' + data + HEAD_JS + "</script>" + (CSS if stages else "")


def patch_page(html: str, brief, nodes) -> str:
    """The page with its stage headers and nest numbers; untouched when the brief has neither."""
    if not on(brief) or brief.mode != "lanes":
        return html
    for old, new in _REQUIRED:
        if html.count(old) != 1:
            raise VerifyError([f"stages: the page does not say {old[:60]!r} exactly once"])
        html = html.replace(old, new)
    for old, new in _OPTIONAL:
        c = html.count(old)
        if c > 1:
            raise VerifyError([f"stages: the page says {old[:60]!r} {c} times"])
        html = html.replace(old, new)
    if html.count(ANCHOR) != 1:
        raise VerifyError(["stages: the page has no single theme-color tag"])
    return html.replace(ANCHOR, head_block(brief, nodes) + ANCHOR)
