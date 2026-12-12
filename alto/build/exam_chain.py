"""The exception chain on a balancing test's `unless` list (Luke 2026-12-12: "checking of boxes doesn't actually seem to change anything").

A balance's `sets: {step, met, unless}` marks `step` Met when the `met` side wins. When the OTHER side wins, the `unless` checklist's items decide:
each item may carry a mark (the checklist step's `results: {met: "Applies", not: "Doesn't apply"}`); an item ticked with no mark counts as Applies.
Any item that applies keeps `step` Met, with the reason. A second checklist, `undoes: "<that unless step id>"`, then cancels the exceptions: any of its
items that applies puts `step` back to Not met, with the reason. The chain runs balance -> exceptions -> undoes; the reader's own answer on `step`
still beats it. Copy outline / PDF print "Result: <label>" under each marked item and the step's conclusion carries the reason.

A gate step may carry `alt: {label: "Contractor, but still liable", met: true}`: a third conclusion that counts as Met for the claim and shows under
its own label. The chain gives it when the contractor side wins and an exception applies (not undone); the reader may pick it by hand.

Applied ONLY on a page where some gates step has `undoes`, `alt`, or `results` without `in` (data keys `un`, `alt`, `cr`); any other page builds byte-identical.
Nothing here is legal content: every word comes from the caller."""

JS = r"""function chOk(c, f, t){ return !(typeof wOkT === 'function') || wOkT(c, f, t); }
  // the ticked items of a checklist that apply: ticked, shown, and not marked "doesn't apply"
  function chApplies(c, f){ var x = fsGet(c, f.i), r = x.rs || {};
    return (x.on || []).filter(function(t){ return chOk(c, f, t) && r[t] !== 'n'; }); }
  function chRs(c, f, it, j){
    var w = el('div', 'ex-rs'), cur = (fsGet(c, f.i).rs || {})[it.t] || ''; w.setAttribute('role', 'group'); w.setAttribute('aria-label', 'Result for ' + it.t);
    [['l', f.cr.l], ['n', f.cr.n]].forEach(function(q){
      var b = el('button', 'ex-ln' + (cur === q[0] ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', cur === q[0] ? 'true' : 'false'); b.setAttribute('data-fk', 'r' + j + q[0]);
      b.onclick = function(){ var o = fsPut(c, f.i); o.rs = o.rs || {}; if(cur === q[0]) delete o.rs[it.t]; else o.rs[it.t] = q[0]; if(!Object.keys(o.rs).length) delete o.rs; fsRedraw(f.i, 'r' + j + q[0]); };
      w.appendChild(b); });
    return w; }
  // the mark under a ticked item in Copy outline / PDF
  function chMark(c, f, t){ var r = (fsGet(c, f.i).rs || {})[t], lb = f.cr && r && f.cr[r]; return lb || ''; }
"""

PATCHES = [
    # the step's own third answer ("alt"): Met for the claim, shown under its own label
    ("function fsOc(c, id){ var m = fsGet(c, id).mo; return m ? {k:m} :", "function fsOc(c, id){ var m = fsGet(c, id).mo, fd = fsDef(c, id); if(m === 'a') return {k:'l', alt:fd && fd.alt || undefined}; return m ? {k:m} :"),
    ("[['', 'Open'], ['l', 'Met'], ['n', 'Not met']].forEach(function(q){ var on = (oc.k === 'open' ? '' : oc.k) === q[0];",
     "[['', 'Open'], ['l', 'Met']].concat(f.alt ? [['a', f.alt]] : []).concat([['n', 'Not met']]).forEach(function(q){ var on = (oc.alt ? 'a' : oc.k === 'open' ? '' : oc.k) === q[0];"),
    ("s && oc && s.k !== oc.k ?", "s && oc && (s.k !== oc.k || (s.alt || '') !== (oc.alt || '')) ?"),
    ("oc.k === 'l' ? 'Met' : oc.k === 'n' ? 'Not met' : 'Open'; if(oc && oc.set)", "oc.k === 'l' ? (oc.alt || 'Met') : oc.k === 'n' ? 'Not met' : 'Open'; if(oc && oc.set)"),
    ("the balancing test says ' + (s.k === 'l' ? 'Met' : 'Not met')", "the balancing test says ' + (s.k === 'l' ? (s.alt || 'Met') : 'Not met')"),
    ("oc.k === 'l' || oc.k === 'nd' ? 'Met' : oc.k === 'n' ? 'Not met' : oc.k === 's'", "oc.alt ? oc.alt : oc.k === 'l' || oc.k === 'nd' ? 'Met' : oc.k === 'n' ? 'Not met' : oc.k === 's'"),
    ("function gSet(c, i){", JS + "function gSet(c, i){"),
    ("""    var on = B.set.u ? fsGet(c, B.set.u).on || [] : [];
    if(on.length) return {k:'l', set:'an exception applies: ' + on.join('; ')};
    return {k:'n', set:'set by the balancing test'}; }""",
     """    var uf = B.set.u && fsDef(c, B.set.u), on = uf ? chApplies(c, uf) : [];
    if(on.length){ var un = [], uu = null;
      gFS(c).forEach(function(g){ if(g.un === B.set.u){ var a = chApplies(c, g); if(a.length){ un = un.concat(a); uu = uu || g; } } });
      if(un.length) return {k:'n', set:uu.t + ': exception undone (' + un.join('; ') + ')'};
      var tf = fsDef(c, B.set.s);
      return {k:'l', alt:tf && tf.alt, set:'an exception applies: ' + on.join('; ')}; }
    return {k:'n', set:'set by the balancing test'}; }"""),
    ("if(on) li.appendChild(fsSides(c, f, it));", "if(on && f.cr) li.appendChild(chRs(c, f, it, j)); if(on) li.appendChild(fsSides(c, f, it));"),
    ("""', and so does any item ticked in “' + u.t + '”'""", """', and so does any item of “' + u.t + '” that applies' + (gFS(c).some(function(g){ return g.un === B.set.u; }) ? ' (unless another list undoes it)' : '')"""),
    ("L.push('      [x] ' + t + sx[t]); var p2 = fsPlan(c, f, t, esc); sh2[t] = p2 ? p2.H : '';",
     "L.push('      [x] ' + t + sx[t]); var mk = chMark(c, f, t); if(mk) L.push('          Result: ' + mk); var p2 = fsPlan(c, f, t, esc); sh2[t] = (mk ? '<div class=\"xnote\"><b>Result:</b> ' + esc(mk) + '</div>' : '') + (p2 ? p2.H : '');"),
]

CSS = """
.ex-rs{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 2px 26px;} .ex-rs .ex-ln{font-size:12px;padding:2px 9px;}
"""


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise RuntimeError(f"exam chain: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
