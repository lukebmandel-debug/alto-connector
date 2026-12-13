"""Exam Mode: a rule scale inside a defense's box (Luke, 2026-12-13: "a scale for contributory and comparative negligence ... from modified to pure").

A claim may carry

    defense_scales: [{defense: <defense group card id, or any card id inside it>, title, hint?, chips?: [chip ids], pct?: true,
                      stops: [{id, label, says, bar: "any"|"ge50"|"gt50"|"never", chips?: [chip ids]}]}]      # 2-6 stops, left to right

It renders in that defense's stage, above its conclusion (below any defense checklist): one track of tappable stops (radiogroup, arrow keys).
With `pct` a "P's share of fault" box gives a one-line read-out (Barred / P recovers, reduced by P's share). Advisory only: it decides nothing.
The pick is saved with the claim (c.dsc[<stage no.>] = {s: stop id, p: percent}) and printed under the defense in Copy outline / PDF.
A page without `defense_scales` builds byte-identical.
"""
from __future__ import annotations

BARS = ("any", "ge50", "gt50", "never")


def _t(v, n):
    return isinstance(v, str) and bool(v.strip()) and len(v) <= n


def _chips(v):
    return isinstance(v, list) and 1 <= len(v) <= 20 and all(isinstance(x, str) and x for x in v)


def check(claim: dict) -> None:
    from .brief import BriefError
    ds = claim.get("defense_scales")
    if ds is None:
        return
    where = f"exam.claims {claim.get('card')}: defense_scales"
    shape = f"{where} is a list of {{defense, title, hint?, chips?, pct?, stops: [{{id, label, says, bar, chips?}}]}}"
    if not isinstance(ds, list) or not 1 <= len(ds) <= 6:
        raise BriefError(shape)
    for e in ds:
        if not isinstance(e, dict) or set(e) - {"defense", "title", "hint", "chips", "pct", "stops"} or not _t(e.get("defense"), 200):
            raise BriefError(shape)
        if not _t(e.get("title"), 160):
            raise BriefError(f"{where} {e.get('defense')}: title is short text")
        if "hint" in e and not _t(e["hint"], 600):
            raise BriefError(f"{where} {e['defense']}: hint is text of at most 600 characters")
        if "chips" in e and not _chips(e["chips"]):
            raise BriefError(f"{where} {e['defense']}: chips is a list of chip ids")
        if "pct" in e and not isinstance(e["pct"], bool):
            raise BriefError(f"{where} {e['defense']}: pct is true or false")
        st = e.get("stops")
        if not (isinstance(st, list) and 2 <= len(st) <= 6):
            raise BriefError(f"{where} {e['defense']}: stops is a list of 2-6 stops {{id, label, says, bar, chips?}}")
        ids = []
        for x in st:
            if not isinstance(x, dict) or set(x) - {"id", "label", "says", "bar", "chips"} or not _t(x.get("id"), 60) or not _t(x.get("label"), 60) \
                    or not _t(x.get("says"), 200) or x.get("bar") not in BARS:
                raise BriefError(f"{where} {e['defense']}: a stop is {{id, label (max 60 characters), says (max 200), bar: any|ge50|gt50|never, chips?}}")
            if "chips" in x and not _chips(x["chips"]):
                raise BriefError(f"{where} {e['defense']}: a stop's chips is a list of chip ids")
            ids.append(x["id"].strip())
        if len(set(ids)) != len(ids):
            raise BriefError(f"{where} {e['defense']}: repeats a stop id")


def data(spec: dict, dfs: list) -> dict:
    """The claim's table addition `ds`: [{j: defense no., t, h?, c?, p?, s: [{i, l, w, b, c?}]}]."""
    out = []
    for e in spec.get("defense_scales") or []:
        j = next((k for k, d in enumerate(dfs) if e["defense"] == d.get("g") or any(c[0] == e["defense"] for c in d.get("cd") or [])), None)
        if j is None:
            continue
        out.append({"j": j, "t": e["title"].strip(), **({"h": e["hint"].strip()} if e.get("hint") else {}), **({"c": list(e["chips"])} if e.get("chips") else {}),
                    **({"p": 1} if e.get("pct") else {}),
                    "s": [{"i": x["id"].strip(), "l": x["label"].strip(), "w": x["says"].strip(), "b": x["bar"], **({"c": list(x["chips"])} if x.get("chips") else {})} for x in e["stops"]]})
    return {"ds": out} if out else {}


def used(table: dict) -> bool:
    return any(c.get("ds") for c in table.get("claims") or [])


HELPERS = r"""  // a defense's rule scale (exam_defscale.py): saved as c.dsc[stage no.] = {s: stop id, p: percent}; advisory only
  function dsFor(c, i){ var d = CL[c.c], j = i - d.st.length; return j < 0 ? [] : (d.ds || []).filter(function(x){ return x.j === j; }); }
  function dsQ(ids){ var o = []; (ids || []).forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) o.push([t, id]); }); return o; }
  function dsPct(v){ if(v === '' || v == null) return null; var n = Number(v); return isFinite(n) && n >= 0 && n <= 100 ? n : null; }
  function dsRead(k, st, p){
    if(!st || p == null) return null;
    var bar = st.b === 'any' ? p > 0 : st.b === 'ge50' ? p >= 50 : st.b === 'gt50' ? p > 50 : false;
    return bar ? {bar: true, t: 'Barred', h: 'Bars the claim'} : {bar: false, t: 'P recovers ' + (100 - p) + '% of damages (reduced by P’s ' + p + '% share)', h: 'Limits recovery'}; }
  function dsPick(c, i, n){ return ((c.dsc || {})[i] || {})[n] || {}; }
  function dsEl(c, i){
    var xs = dsFor(c, i); if(!xs.length) return null;
    var wr = el('div', 'ex-dss');
    xs.forEach(function(k, n){
      var w = el('div', 'ex-pck ex-dsk'), sh = el('div', 'ex-sh'), cur = dsPick(c, i, n), pick = null;
      k.s.forEach(function(s){ if(s.i === cur.s) pick = s; });
      w.setAttribute('data-dsk', i + '.' + n); sh.appendChild(el('span', '', k.t)); sh.appendChild(el('span', 'ex-k', '· pick the rule')); w.appendChild(sh);
      if(k.h) w.appendChild(el('div', 'ex-hint ex-dch', k.h));
      var kc = dsQ(k.c); if(kc.length) w.appendChild(chipsEl(kc));
      var tr = el('div', 'ex-dstr'); tr.setAttribute('role', 'radiogroup'); tr.setAttribute('aria-label', k.t);
      function set(s){ c.dsc = c.dsc || {}; var o = c.dsc[i] = c.dsc[i] || {}, q = o[n] = o[n] || {}; q.s = s.i; save(); keepDraw();
        var t = body.querySelector('[data-dsp="' + i + '.' + n + '.' + s.i + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} }
      k.s.forEach(function(s, m){
        var b = el('button', 'ex-dst' + (pick === s ? ' on' : '')), dt = el('span', 'ex-dsd'), lb = el('span', 'ex-dsl', s.l);
        b.type = 'button'; b.setAttribute('role', 'radio'); b.setAttribute('aria-checked', pick === s ? 'true' : 'false'); b.setAttribute('data-dsp', i + '.' + n + '.' + s.i);
        b.tabIndex = pick === s || (!pick && m === 0) ? 0 : -1; b.appendChild(dt); b.appendChild(lb);
        b.onclick = function(){ set(s); };
        b.onkeydown = function(e){ var d = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0; if(!d) return;
          e.preventDefault(); set(k.s[(m + d + k.s.length) % k.s.length]); };
        tr.appendChild(b); });
      w.appendChild(tr);
      if(pick){ var sy = el('div', 'ex-dsy'); sy.appendChild(el('div', '', pick.w)); var pc = dsQ(pick.c); if(pc.length) sy.appendChild(chipsEl(pc)); w.appendChild(sy); }
      if(k.p){
        var pr = el('label', 'ex-dsp'), inp = el('input'), ro = el('div', 'ex-dsr');
        inp.type = 'number'; inp.min = 0; inp.max = 100; inp.step = 1; inp.inputMode = 'numeric'; inp.value = cur.p == null ? '' : cur.p; inp.setAttribute('aria-label', 'P’s share of fault, percent');
        pr.appendChild(el('span', '', 'P’s share of fault:')); pr.appendChild(inp); pr.appendChild(el('span', '', '%'));
        function show(){ var r = dsRead(k, pick, dsPct(inp.value)); ro.textContent = ''; ro.className = 'ex-dsr' + (r ? (r.bar ? ' bar' : ' ok') : '');
          if(r){ ro.appendChild(el('b', '', r.t)); ro.appendChild(el('span', 'ex-dsh', ' · Mark the defense: ' + r.h)); } }
        inp.oninput = function(){ var v = dsPct(inp.value); c.dsc = c.dsc || {}; var o = c.dsc[i] = c.dsc[i] || {}, q = o[n] = o[n] || {};
          if(v == null) delete q.p; else q.p = v; save(); show(); };
        show(); w.appendChild(pr); w.appendChild(ro); }
      wr.appendChild(w); });
    return wr; }
  function dsOut(c, i, L, H, esc, pad){
    dsFor(c, i).forEach(function(x, n){ var cur = dsPick(c, i, n), st = null; x.s.forEach(function(s){ if(s.i === cur.s) st = s; }); if(!st) return;
      var r = x.p ? dsRead(x, st, cur.p == null ? null : cur.p) : null, t = 'Rule: ' + st.l + (x.p && cur.p != null ? ' — P’s share ' + cur.p + '%' + (r ? ' → ' + r.t : '') : '');
      L.push(pad + t); H.push('<div class="xnote"><b>' + esc(t) + '</b></div>'); }); }
  function decided(oc){"""

CSS = """
#alto-exam .ex-dss{margin:8px 0 2px;} #alto-exam .ex-dsk{margin:6px 0 0;}
#alto-exam .ex-dstr{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:0;margin:8px 0 6px;position:relative;}
#alto-exam .ex-dstr::before{content:"";position:absolute;left:8%;right:8%;top:14px;height:2px;background:var(--border);}
#alto-exam .ex-dst{position:relative;background:none;border:0;padding:0 2px;margin:0;color:inherit;font:inherit;cursor:pointer;display:flex;flex-direction:column;align-items:center;gap:6px;min-width:0;}
#alto-exam .ex-dsd{width:18px;height:18px;border-radius:50%;border:2px solid var(--text);background:var(--bg,#fff);margin-top:6px;box-sizing:border-box;}
#alto-exam .ex-dst.on .ex-dsd{background:var(--text);box-shadow:0 0 0 3px color-mix(in srgb,var(--text) 22%,transparent);}
#alto-exam .ex-dsl{font-size:12px;line-height:1.25;text-align:center;overflow-wrap:anywhere;hyphens:auto;max-width:100%;}
#alto-exam .ex-dst.on .ex-dsl{font-weight:700;}
#alto-exam .ex-dst:focus-visible{outline:2px solid var(--text);outline-offset:2px;border-radius:8px;}
#alto-exam .ex-dsy{margin:2px 0 6px;font-size:13px;line-height:1.35;border:1px solid var(--border);border-radius:10px;padding:8px 10px;}
#alto-exam .ex-dsp{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px;margin:6px 0 0;}
#alto-exam .ex-dsp input{width:64px;font:inherit;padding:4px 6px;border:1px solid var(--border);border-radius:8px;background:transparent;color:inherit;}
#alto-exam .ex-dsr{font-size:13px;margin:4px 0 2px;min-height:1.2em;} #alto-exam .ex-dsr.bar b{color:#c0392b;} #alto-exam .ex-dsh{color:var(--muted);font-size:12px;}
html.alto-retro #alto-exam .ex-dsy{border-radius:0 !important;}
@media (max-width:480px){#alto-exam .ex-dsl{font-size:11px;}}
"""

# insertion points; each is tried in the form defense_checks leaves it, then the plain form
_IN1 = "        if(list.length || en || s.k === 'e'){   // the element's own conclusion"
_IN2 = "      var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));\n      if(!isD){"
_O1 = "body(); if(s.k === 'd') dcOut(c, i, L, H, esc, '      ');"
_O1P = "        body(); var en = ((c.en || {})[i] || '').trim();"
_O2 = "\n      if(s.k === 'd') dcOut(c, i, L, H, esc, '      ');\n"
_O2P = "\n      if(en){ L.push('      Note: ' + en.replace(/\\s*\\n\\s*/g, '\\n            ')); H.push(noteH(en)); }\n"


def _once(js, old, new):
    if js.count(old) != 1:
        raise RuntimeError(f"exam defscale: patch anchor found {js.count(old)} times: {old[:70]!r}")
    return js.replace(old, new)


def apply(js: str, css: str) -> tuple[str, str]:
    js = _once(js, "  function decided(oc){", HELPERS)
    js = _once(js, _IN1, "        if(s.k === 'd'){ var dsw = dsEl(c, i); if(dsw) sec.appendChild(dsw); }\n" + _IN1)
    js = _once(js, _IN2, "      if(isD){ var dsw = dsEl(c, i); if(dsw) sec.appendChild(dsw); }\n" + _IN2)
    call = "if(s.k === 'd') dsOut(c, i, L, H, esc, '      ');"
    if _O1 in js:
        js = _once(js, _O1, _O1 + " " + call)
        js = _once(js, _O2, _O2 + "      " + call + "\n")
    else:
        js = _once(js, _O1P, "        body(); " + call + " var en = ((c.en || {})[i] || '').trim();")
        js = _once(js, _O2P, "\n      " + call + "\n      if(en){ L.push('      Note: ' + en.replace(/\\s*\\n\\s*/g, '\\n            ')); H.push(noteH(en)); }\n")
    return js, css + CSS
