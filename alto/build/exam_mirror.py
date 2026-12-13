"""Exam Mode: a case or Restatement ticked P or D inside an element's analysis box is mirrored in the element's own
"Cases and Restatements · tick the ones you will use" list (Luke 2026-12-13: "so that we don't lose track of them").

Where a tick can come from: a check inside the element (a step with `in`, its checklist items), a step or balancing test framed with
the element (`with`), a balancing test's factor chips, and a subsection element's parts (their own boxes, balances).
The element's list shows each such chip ticked on the same side, among the ticked chips at the top, with a small "from <where>" tag
(several places joined). A chip the list did not hold is added. One way only: unticking at the source removes the mirror; a tick or
untick in the element's list never touches the nested ticks. A mirrored side's button does nothing when clicked (untick it where it
was ticked); a side the reader ticked in the list himself is his own tick and shows once, as it always did. Copy outline / PDF read
the element's own ticks (c.ck / c.dk), so a mirrored chip is never printed twice (it prints under its sub-check, step or balance).

Applied ONLY on a page where something can be mirrored (see used()); any other page builds byte-identical. Nothing here is legal content."""

JS = r"""var MIRR = [];
  function mirShort(t){ t = String(t || '').replace(/\s+/g, ' ').trim(); return t.length > 26 ? t.slice(0, 25).replace(/\s+$/, '') + '…' : t; }
  function mirSync(){ MIRR = MIRR.filter(function(r){ return r.w.isConnected; });
    MIRR.slice().forEach(function(r){ var nb = ccBlock.apply(null, r.a); r.w.parentNode.replaceChild(nb, r.w); }); }
  // every chip ticked inside element i's box: {p: {chip key: [where, ...]}, d: {...}}, or null
  function mirOf(c, i){
    var st = stages(c)[i]; if(!st || st.k !== 'e' || !st.s.e) return null; var e = st.s.e, out = {p:{}, d:{}}, any = false;
    function add(sd, ks, name){ (ks || []).forEach(function(k){ var j = k.indexOf(':'); if(j < 0 || !reg(k.slice(0, j))[k.slice(j + 1)]) return;
      var m = out[sd], n = mirShort(name); m[k] = m[k] || []; if(n && m[k].indexOf(n) < 0) m[k].push(n); any = true; }); }
    function step(f){ var x = fsGet(c, f.i), pre = 'f:' + c.c + '/' + f.i;
      if(f.it){ f.it.forEach(function(it){ if((x.on || []).indexOf(it.t) < 0) return; var key = pre + '/' + it.t; add('p', (x.ck || {})[key], it.t); add('d', (x.dk || {})[key], it.t); }); return; }
      add('p', (x.ck || {})[pre], f.t); add('d', (x.dk || {})[pre], f.t); }
    function facs(s){ if(!s) return; Object.keys(s.bk || {}).forEach(function(f){ add('p', s.bk[f], f); }); Object.keys(s.bq || {}).forEach(function(f){ add('d', s.bq[f], f); }); }
    /*IN*/inDefs(c, e).forEach(step);/*IN*/
    /*FR*/if(gCL(c).fr){ var o = gOrd(c), P = -1; o.forEach(function(q, n){ if(q[0] === 's' && q[1] === i) P = n; });
      if(P >= 0) gCL(c).fr.forEach(function(r){ if(r[2] !== P) return;
        for(var n = r[0]; n <= r[1]; n++){ var q = o[n]; if(n === P || !q) continue;
          if(q[0] === 'f'){ var f = fsDef(c, q[1]); if(f) step(f); } else if(q[0] === 'b'){ var B = bsDef(c, q[1]); if(B) facs((c.bx || {})[B.i]); } } }); }/*FR*/
    /*SB*/if(st.s.sub){ var rows = sbGet(c, e).r || {};
      sbShown(st.s, sbGet(c, e).g).forEach(function(sb){ var r = rows[sb.i]; if(!r || r.v !== 'a') return; add('p', r.ck, sb.t); add('d', r.dk, sb.t);
        [sb.bl].concat(sb.bm || []).forEach(function(B){ if(!B) return; var rr = rows[B.rw || sb.i]; if(rr) facs(rr.bl); }); }); }/*SB*/
    return any ? out : null; }
  function ccBlock(F, all, own, anchor, mir){ var w = ccBlock0(F, all, own, anchor, mir); if(mir) MIRR.push({w:w, a:[F, all, own, anchor, mir]}); return w; }
  function ccBlock0(F, all, own, anchor, mir){"""

PATCHES = [
    ("function ccBlock(F, all, own, anchor){", JS),
    ("    pk.forEach(put); dk.forEach(put); all.forEach(function(q){ put(q[0] + ':' + q[1]); });",
     "    var mr = mir ? mir() : null; pk.forEach(put); dk.forEach(put); if(mr){ Object.keys(mr.p).forEach(put); Object.keys(mr.d).forEach(put); } all.forEach(function(q){ put(q[0] + ':' + q[1]); });"),
    ("var k = q[0] + ':' + q[1], on = pk.indexOf(k) >= 0, don = dk.indexOf(k) >= 0, one = chipsEl([q]);",
     "var k = q[0] + ':' + q[1], mp = mr && mr.p[k], md = mr && mr.d[k], oP = pk.indexOf(k) >= 0, oD = dk.indexOf(k) >= 0, on = oP || !!mp, don = oD || !!md, one = chipsEl([q]);"),
    ("var nb = ccBlock(F, all, own, anchor); if(wrap.parentNode) wrap.parentNode.replaceChild(nb, wrap);",
     "var nb = ccBlock(F, all, own, anchor, mir), ay = wrap.getBoundingClientRect().top; if(wrap.parentNode) wrap.parentNode.replaceChild(nb, wrap);\n"
     "        if(!mir && MIRR.length){ mirSync(); var dy = nb.getBoundingClientRect().top - ay; if(dy && body) body.scrollTop += dy; }"),
    ("bb.onclick = function(e){ e.stopPropagation(); e.preventDefault(); tog(F.p, 'p'); };",
     "bb.onclick = function(e){ e.stopPropagation(); e.preventDefault(); if(mp && !oP) return; tog(F.p, 'p'); };"),
    ("dm.onclick = function(e){ e.stopPropagation(); e.preventDefault(); tog(F.q, 'd'); };",
     "dm.onclick = function(e){ e.stopPropagation(); e.preventDefault(); if(md && !oD) return; tog(F.q, 'd'); };"),
    ("if(e.key === ' '){ e.preventDefault(); e.stopPropagation(); tog(F.p, ''); } });",
     "if(e.key === ' '){ e.preventDefault(); e.stopPropagation(); if(!(mp && !oP)) tog(F.p, ''); } });"),
    ("      sp.appendChild(bb); sp.appendChild(chip); sp.appendChild(dm);\n      if(!cg){ row.appendChild(sp); return; }\n"
     "      var gi = cg.of[k], g = gi != null ? cg.g[gi] : null;\n      var gk = gi == null ? -1 : gi;\n"
     "      if(cp){   // Selected block (Luke 2026-12-13): the ticked chips under ONE copy of each category heading; the full list below keeps every chip in place\n"
     "        if(on || don){ (tops[gk] = tops[gk] || el('div', 'ex-chips ex-ccr')).appendChild(sp); nsel++; }\n",
     "      sp.appendChild(bb); sp.appendChild(chip); sp.appendChild(dm);\n"
     "      var og = []; if(mp && !oP) og = og.concat(mp); if(md && !oD) md.forEach(function(n){ if(og.indexOf(n) < 0) og.push(n); }); og = og.join('; ');\n"
     "      if(mp && !oP){ bb.classList.add('mir'); bb.title = 'Ticked in ' + mp.join('; ') + ': untick it there'; } if(md && !oD){ dm.classList.add('mir'); dm.title = 'Ticked in ' + md.join('; ') + ': untick it there'; }\n"
     "      function tagged(){ var sw = el('span', 'ex-spw'); sw.appendChild(el('span', 'ex-sg ex-mo', 'from ' + og)); sw.title = 'ticked in ' + og; sw.appendChild(sp); return sw; }\n"
     "      if(!cg){ row.appendChild(og ? tagged() : sp); return; }\n"
     "      var gi = cg.of[k], g = gi != null ? cg.g[gi] : null;\n      var gk = gi == null ? -1 : gi;\n"
     "      if(cp){   // Selected block (Luke 2026-12-13): the ticked chips under ONE copy of each category heading; the full list below keeps every chip in place (mirrored ones say where they were ticked)\n"
     "        if(on || don){ (tops[gk] = tops[gk] || el('div', 'ex-chips ex-ccr')).appendChild(og ? tagged() : sp); nsel++; }\n"),
    ("w.appendChild(ccBlock(F, cfg.all, cfg.own, cfg.anchor));", "w.appendChild(ccBlock(F, cfg.all, cfg.own, cfg.anchor, cfg.mir));"),
    ("anchor: stageAnchor(c, s.s)}))", "anchor: stageAnchor(c, s.s), mir: isD ? null : function(){ return mirOf(c, i); }}))"),
]

CSS = """
.ex-sg.ex-mo{text-transform:none;letter-spacing:0;font-size:10px;font-weight:600;color:var(--exc,var(--text));}
.ex-pm.mir.on,.ex-dm.mir.on{opacity:.6;cursor:default;}
"""


def used(t: dict) -> bool:
    """True when some claim of the table can hold a nested tick: a check inside an element (with chips or items), a framed step or balance
    with chips, or a subsection element's parts."""
    for c in t["claims"]:
        fs = c.get("fs") or []
        if any(f.get("in") and (f.get("ch") or f.get("it")) for f in fs):
            return True
        if c.get("fr") and (any(f.get("ch") or f.get("it") for f in fs) or any(b.get("q") for b in c.get("bs") or [])):
            return True
        if any(s.get("sub") is not None for s in c["st"]):
            return True
    return False


def apply(js: str, css: str, lead: bool = False, routes: bool = False, note: bool = False) -> tuple[str, str]:
    mine = PATCHES[0][1]      # a source (checks inside, frames, parts) is read only on a page that has its code
    for tag, have in (("IN", "function inDefs("), ("FR", "function gFrames("), ("SB", "function sbGet(")):
        a, b = mine.index(f"/*{tag}*/"), mine.rindex(f"/*{tag}*/") + len(tag) + 4
        mine = mine[:a] + (mine[a:b].replace(f"/*{tag}*/", "") if have in js else "") + mine[b:]
    if lead and "function sbGet(" in js:      # a subsection's lead balance (exam_subs.py) is a source too
        a = "      sbShown(st.s, sbGet(c, e).g).forEach(function(sb){ var r = rows[sb.i];"
        assert mine.count(a) == 1
        mine = mine.replace(a, "      (st.s.lb || []).forEach(function(B, k){ var rr = rows['#lead' + (k ? '#' + k : '')]; if(rr) facs(rr.bl); });\n" + a)
    if routes and "function sbGet(" in js:      # a part's picked route step (exam_subs.py `routes`) is a source too
        a = "add('p', r.ck, sb.t); add('d', r.dk, sb.t);"
        assert mine.count(a) == 1
        mine = mine.replace(a, a + " if(sb.rt && r.rt){ var ro = sb.rt.o.filter(function(x){ return x.i === r.rt; })[0], rx = ro && rows[sb.i + '@' + r.rt]; if(rx){ add('p', rx.ck, ro.l.split(':')[0]); add('d', rx.dk, ro.l.split(':')[0]); } }")
    if note and "function sbGet(" in js:      # a subsection's note chips (exam_subs.py `note`) are a source too
        a = "      sbShown(st.s, sbGet(c, e).g).forEach(function(sb){ var r = rows[sb.i];"
        assert mine.count(a) == 1
        mine = mine.replace(a, "      if(st.s.nt && rows['#note']){ add('p', rows['#note'].ck, 'note'); add('d', rows['#note'].dk, 'note'); }\n" + a)
    patches = [(PATCHES[0][0], mine)] + PATCHES[1:]
    for old, new in patches:
        if js.count(old) != 1:
            raise RuntimeError(f"exam mirror: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
