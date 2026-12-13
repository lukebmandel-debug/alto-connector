"""Exam Mode: a checklist inside a defense's box (Luke, voice, 2026-12-13: "a little checkbox to make sure that the waiver says the D is released from negligence liability").

A claim may carry

    defense_checks: [{defense: <defense group card id, or any card id inside it>,
                      option?: <the outcome card id / exact label picked in that defense; the list shows only while it is picked (search input only)>,
                      title, hint?, chips?: [chip ids],
                      items: [{label, hint?, chips?: [chip ids]}]}]      # 1-12 items

It renders in that defense's stage, above its conclusion, tickable; the ticks are saved with the claim (c.dq[<stage no.>] = [ticked labels])
and print under the defense in Copy outline / PDF. Advisory only: it decides nothing. A page without `defense_checks` builds byte-identical.
"""
from __future__ import annotations

MAX = 12


def _t(v, n):
    return isinstance(v, str) and bool(v.strip()) and len(v) <= n


def _chips(v):
    return isinstance(v, list) and 1 <= len(v) <= 20 and all(isinstance(x, str) and x for x in v)


def check(claim: dict) -> None:
    from .brief import BriefError
    dc = claim.get("defense_checks")
    if dc is None:
        return
    where = f"exam.claims {claim.get('card')}: defense_checks"
    shape = f"{where} is a list of {{defense, option?, title, hint?, chips?, items: [{{label, hint?, chips?}}]}}"
    if not isinstance(dc, list) or not 1 <= len(dc) <= MAX:
        raise BriefError(shape)
    for e in dc:
        if not isinstance(e, dict) or set(e) - {"defense", "option", "title", "hint", "chips", "items"} or not _t(e.get("defense"), 200):
            raise BriefError(shape)
        if not _t(e.get("title"), 160):
            raise BriefError(f"{where} {e.get('defense')}: title is short text")
        if "option" in e and not _t(e["option"], 200):
            raise BriefError(f"{where} {e['defense']}: option is a short text")
        if "hint" in e and not _t(e["hint"], 600):
            raise BriefError(f"{where} {e['defense']}: hint is text of at most 600 characters")
        if "chips" in e and not _chips(e["chips"]):
            raise BriefError(f"{where} {e['defense']}: chips is a list of chip ids")
        it = e.get("items")
        if not (isinstance(it, list) and 1 <= len(it) <= 12):
            raise BriefError(f"{where} {e['defense']}: items is a list of 1-12 items {{label, hint?, chips?}}")
        labels = []
        for x in it:
            if not isinstance(x, dict) or set(x) - {"label", "hint", "chips"} or not _t(x.get("label"), 400):
                raise BriefError(f"{where} {e['defense']}: an item is {{label (max 400 characters), hint?, chips?}}")
            if "hint" in x and not _t(x["hint"], 1500):
                raise BriefError(f"{where} {e['defense']}: an item hint is text of at most 1500 characters")
            if "chips" in x and not _chips(x["chips"]):
                raise BriefError(f"{where} {e['defense']}: an item's chips is a list of chip ids")
            labels.append(x["label"].strip())
        if len(set(labels)) != len(labels):
            raise BriefError(f"{where} {e['defense']}: repeats an item")


def data(spec: dict, dfs: list) -> dict:
    """The claim's table addition `dc`: [{j: defense no., o?, t, h?, c?, i: [{l, h?, c?}]}]."""
    out = []
    for e in spec.get("defense_checks") or []:
        j = next((k for k, d in enumerate(dfs) if e["defense"] == d.get("g") or any(c[0] == e["defense"] for c in d.get("cd") or [])), None)
        if j is None:
            continue
        out.append({"j": j, **({"o": e["option"].strip()} if e.get("option") else {}), "t": e["title"].strip(),
                    **({"h": e["hint"].strip()} if e.get("hint") else {}), **({"c": list(e["chips"])} if e.get("chips") else {}),
                    "i": [{"l": x["label"].strip(), **({"h": x["hint"].strip()} if x.get("hint") else {}), **({"c": list(x["chips"])} if x.get("chips") else {})} for x in e["items"]]})
    return {"dc": out} if out else {}


def used(table: dict) -> bool:
    return any(c.get("dc") for c in table.get("claims") or [])


PATCHES = [
    # the helpers, before the claim's verdict code
    ("  function decided(oc){", r"""  // a defense's own checklist (exam_defchecks.py): saved as c.dq[stage no.] = [ticked labels]; shown while its option (if any) is the picked answer
  function dcFor(c, i){ var d = CL[c.c], j = i - d.st.length; return j < 0 ? [] : (d.dc || []).filter(function(x){ return x.j === j; }); }
  function dcShow(c, i, x){ if(!x.o || TXT) return true; var oc = outcome(c, i), p = oc.o; return !!p && (p.id === x.o || p.n === x.o || p.key === x.o || resTitle(p) === x.o); }
  function dcQ(ids){ var o = []; (ids || []).forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) o.push([t, id]); }); return o; }
  function dcEl(c, i){
    var xs = dcFor(c, i).filter(function(x){ return dcShow(c, i, x); }); if(!xs.length) return null;
    var wr = el('div', 'ex-dcs');
    xs.forEach(function(k, n){
      var w = el('div', 'ex-pck ex-dck'), sh = el('div', 'ex-sh'), on0 = (c.dq || {})[i] || [];
      w.setAttribute('data-dck', i + '.' + n); sh.appendChild(el('span', '', k.t)); sh.appendChild(el('span', 'ex-k', '· tick any that apply')); w.appendChild(sh);
      if(k.h) w.appendChild(el('div', 'ex-hint ex-dch', k.h));
      var kc = dcQ(k.c); if(kc.length) w.appendChild(chipsEl(kc));
      var ul = el('ul', 'ex-pcl');
      k.i.forEach(function(it, j){ var on = on0.indexOf(it.l) >= 0, li = el('li', on ? 'on' : ''), lb = el('label'), ck = el('input'); ck.type = 'checkbox'; ck.checked = on; ck.setAttribute('data-pk', 'd' + i + '.' + n + '.' + j);
        ck.onchange = function(){ c.dq = c.dq || {}; var a = (c.dq[i] || []).filter(function(t){ return t !== it.l; }); if(ck.checked) a.push(it.l); if(a.length) c.dq[i] = a; else delete c.dq[i]; save(); keepDraw();
          var t = body.querySelector('[data-pk="d' + i + '.' + n + '.' + j + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} };
        lb.appendChild(ck); lb.appendChild(el('span', '', it.l)); li.appendChild(lb);
        if(it.h) li.appendChild(el('div', 'ex-dci', it.h));
        var ir = it.c ? chipsEl(dcQ(it.c)) : null; if(ir) li.appendChild(ir); ul.appendChild(li); });
      w.appendChild(ul); wr.appendChild(w); });
    return wr; }
  function dcOut(c, i, L, H, esc, pad){
    dcFor(c, i).forEach(function(x){ if(!dcShow(c, i, x)) return; var on = ((c.dq || {})[i] || []).filter(function(t){ return x.i.some(function(it){ return it.l === t; }); }); if(!on.length) return;
      L.push(pad + x.t + ':'); H.push('<div class="xnote"><b>' + esc(x.t) + '</b></div>');
      x.i.forEach(function(it){ if(on.indexOf(it.l) < 0) return; L.push(pad + '[x] ' + it.l); H.push('<div class="xnote">☑ ' + esc(it.l) + '</div>'); }); }); }
  function decided(oc){"""),
    # the search-flow stage: above its conclusion
    ("        if(list.length || en || s.k === 'e'){   // the element's own conclusion",
     "        if(s.k === 'd'){ var dcw = dcEl(c, i); if(dcw) sec.appendChild(dcw); }\n        if(list.length || en || s.k === 'e'){   // the element's own conclusion"),
    # the text-input stage
    ("      var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));\n      if(!isD){",
     "      if(isD){ var dcw = dcEl(c, i); if(dcw) sec.appendChild(dcw); }\n      var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));\n      if(!isD){"),
    # Copy outline / PDF
    ("        body(); var en = ((c.en || {})[i] || '').trim();", "        body(); if(s.k === 'd') dcOut(c, i, L, H, esc, '      '); var en = ((c.en || {})[i] || '').trim();"),
    ("\n      if(en){ L.push('      Note: ' + en.replace(/\\s*\\n\\s*/g, '\\n            ')); H.push(noteH(en)); }\n",
     "\n      if(s.k === 'd') dcOut(c, i, L, H, esc, '      ');\n      if(en){ L.push('      Note: ' + en.replace(/\\s*\\n\\s*/g, '\\n            ')); H.push(noteH(en)); }\n"),
]

CSS = """
.ex-pck{margin:10px 0 0;}
.ex-pck .ex-sh{display:flex;flex-wrap:wrap;gap:2px 8px;align-items:baseline;font-size:13px;font-weight:600;}
.ex-pcl{list-style:none;margin:4px 0 8px;padding:0;display:flex;flex-direction:column;gap:6px;}
.ex-pcl li{border:1px solid var(--border);border-radius:10px;padding:8px 10px;}
.ex-pcl label{display:flex;gap:8px;align-items:flex-start;font-size:13px;cursor:pointer;} .ex-pcl input{margin-top:3px;flex:none;}
#alto-exam .ex-dcs{margin:8px 0 2px;} #alto-exam .ex-dck{margin:6px 0 0;}
#alto-exam .ex-dci{margin:4px 0 0 24px;font-size:12px;line-height:1.35;color:var(--muted);}
#alto-exam .ex-dck .ex-pcl li.on{border-color:var(--text);background:color-mix(in srgb,var(--text) 8%,transparent);}
html.alto-retro #alto-exam .ex-dck .ex-pcl li{border-radius:0 !important;}
"""


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise RuntimeError(f"exam defchecks: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
