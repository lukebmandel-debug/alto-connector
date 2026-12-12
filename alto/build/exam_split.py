"""Marks on the ticked items of a checklist inside an element, rolled up into that element's result (Luke 2026-12-12: "Yes, add it").

A checklist step that has `in` may carry `results: {met: "<label>", not: "<label>", split?: "<label>"}`. Each TICKED item then shows the two labels as
small buttons under its title (tap again to clear), saved per item. The element's automatic conclusion follows the marks until the reader answers it
themself: every marked item on one side gives Met / Not met; marks on both sides give a fourth result, `split` (default "Depends"), which is neither
Met nor Not met. A Not met sub-check inside the element still wins. The element's Conclusion row offers the split result as a fourth choice, but only
on an element that has such a checklist. The claim's conclusion reads "<split>: <element>"; Copy outline / PDF print "Result: <label>" under each
marked item and the element's result. The step stays gate: false (no Met / Not met of its own).

Applied ONLY on a page where some step has `results`; any other page builds byte-identical. Nothing here is legal content: every word comes from the caller."""

JS = r"""function inRs(c, e){ return inDefs(c, e).filter(function(f){ return f.rs; }); }
  function inSplit(c, e){ return inRs(c, e).length > 0; }
  function inSplitLbl(c, e){ var d = inRs(c, e)[0]; return d ? d.rs.x : ''; }
  function inLbl(c, i){ var s = stages(c)[i]; return s && s.k === 'e' ? inSplitLbl(c, s.s.e) : ''; }
  // the marks on the ticked, visible items: all one side → that side; both → the split result; none → no effect
  function inRoll(c, e){ var a = 0, b = 0;
    inRs(c, e).forEach(function(f){ var x = fsGet(c, f.i), r = x.rs || {};
      (x.on || []).forEach(function(t){ if(typeof wOkT === 'function' && !wOkT(c, f, t)) return; if(r[t] === 'l') a++; else if(r[t] === 'n') b++; }); });
    if(!a && !b) return null;
    return a && b ? {k:'x', lb:inSplitLbl(c, e), set:'your marks on the checks inside it differ'} : {k:a ? 'l' : 'n', set:'your marks on the checks inside it agree'}; }
  function rsEl(c, f, it, j){
    var w = el('div', 'ex-rs'), cur = (fsGet(c, f.i).rs || {})[it.t] || ''; w.setAttribute('role', 'group'); w.setAttribute('aria-label', 'Result for ' + it.t);
    [['l', f.rs.l], ['n', f.rs.n]].forEach(function(q){
      var b = el('button', 'ex-ln' + (cur === q[0] ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', cur === q[0] ? 'true' : 'false'); b.setAttribute('data-fk', 'r' + j + q[0]);
      b.onclick = function(){ var o = fsPut(c, f.i); o.rs = o.rs || {}; if(cur === q[0]) delete o.rs[it.t]; else o.rs[it.t] = q[0]; if(!Object.keys(o.rs).length) delete o.rs; fsRedraw(f.i, 'r' + j + q[0]); };
      w.appendChild(b); });
    return w; }
"""

PATCHES = [
    ("function inDefs(c, e){", JS + "function inDefs(c, e){"),
    # a Not met check inside the element still wins; then the roll-up of the marks
    ("setOc(c, s.s.e) || inNot(c, s.s.e) : null; }", "setOc(c, s.s.e) || inNot(c, s.s.e) || inRoll(c, s.s.e) : null; }"),
    ("m === 'j' || m === 's' ? {k:m, ln:(c.ml || {})[i] || ''} : m ? {k:m}", "m === 'j' || m === 's' ? {k:m, ln:(c.ml || {})[i] || ''} : m === 'x' ? {k:'x', lb:inLbl(c, i)} : m ? {k:m}"),
    ("if(oc.set) return (oc.k === 'l' ?", "if(oc.k === 'x') return oc.lb + (oc.set ? ' (' + oc.set + ')' : ''); if(oc.set) return (oc.k === 'l' ?"),
    ("['n', isD ? 'Bars the claim' : 'Not met']].forEach(function(x){ var on = (oc.set",
     "['n', isD ? 'Bars the claim' : 'Not met']].concat(!isD && inSplit(c, s.s.e) ? [['x', inSplitLbl(c, s.s.e)]] : []).forEach(function(x){ var on = (oc.set"),
    ("if(on) li.appendChild(fsSides(c, f, it));", "if(on && f.rs) li.appendChild(rsEl(c, f, it, j)); if(on) li.appendChild(fsSides(c, f, it));"),
    # the claim's conclusion: neither Liable nor Not liable
    ("var st = vstages(c), fail = [], ", "var xs = [], st = vstages(c), fail = [], "),
    ("if(oc.k === 'nd'){ nd.push(t); return; }", "if(oc.k === 'nd'){ nd.push(t); return; }\n      if(oc.k === 'x'){ xs.push(oc.lb + ': ' + t); return; }"),
    ("if(jury.length){ var ls", "if(xs.length) return xs.join('; ');\n    if(jury.length){ var ls"),
    # Copy outline / PDF
    ("</div>'); var p2 = fsPlan(c, f, t, esc);",
     r"""</div>'); var rr = f.rs && (x.rs || {})[t]; if(rr){ L.push('          Result: ' + f.rs[rr]); H.push('<div class="xnote"><b>Result:</b> ' + esc(f.rs[rr]) + '</div>'); } var p2 = fsPlan(c, f, t, esc);"""),
]

CSS = """
.ex-rs{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 2px 26px;} .ex-rs .ex-ln{font-size:12px;padding:2px 9px;}
.ex-ec.k-x{border-style:solid;border-color:color-mix(in srgb,#d08a00 50%,transparent);} .ex-ec.k-x .ex-ecs{color:#8a5a00;} html.dark .ex-ec.k-x .ex-ecs{color:#f0b54a;}
"""


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise RuntimeError(f"exam split result: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
