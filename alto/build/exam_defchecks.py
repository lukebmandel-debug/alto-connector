"""Exam Mode: a checklist inside a defense's box (Luke, voice, 2026-12-13: "a little checkbox to make sure that the waiver says the D is released from negligence liability").

A claim may carry

    defense_checks: [{defense: <defense group card id, or any card id inside it>,
                      option?: <the outcome card id / exact label picked in that defense; the list shows only while it is picked (search input only)>,
                      title, hint?, chips?: [chip ids], sets?: {when: "all" | "any", result: "bars" | "open"},
                      items: [{label, hint?, chips?: [chip ids]}]}]      # 1-12 items

It renders in that defense's stage, above its conclusion, tickable; the ticks are saved with the claim (c.dq[<stage no.>] = [ticked labels])
and print under the defense in Copy outline / PDF. Advisory unless a list carries `sets`: "all" ticked / "any" ticked then suggests the defense reads "bars" (Bars the claim) or "open" (Does not bar);
"open" overrides another list's "bars" in the same defense; a tapped answer always wins (the suggestion is shown only until he answers). A page without `defense_checks` builds byte-identical.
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
    shape = f"{where} is a list of {{defense, option?, title, hint?, chips?, sets?, items: [{{label, hint?, chips?}}]}}"
    if not isinstance(dc, list) or not 1 <= len(dc) <= MAX:
        raise BriefError(shape)
    for e in dc:
        if not isinstance(e, dict) or set(e) - {"defense", "option", "title", "hint", "chips", "items", "sets"} or not _t(e.get("defense"), 200):
            raise BriefError(shape)
        if not _t(e.get("title"), 160):
            raise BriefError(f"{where} {e.get('defense')}: title is short text")
        if "option" in e and not _t(e["option"], 200):
            raise BriefError(f"{where} {e['defense']}: option is a short text")
        if "hint" in e and not _t(e["hint"], 600):
            raise BriefError(f"{where} {e['defense']}: hint is text of at most 600 characters")
        if "chips" in e and not _chips(e["chips"]):
            raise BriefError(f"{where} {e['defense']}: chips is a list of chip ids")
        if "sets" in e:
            st = e["sets"]
            if not isinstance(st, dict) or set(st) != {"when", "result"} or st["when"] not in ("all", "any") or st["result"] not in ("bars", "open"):
                raise BriefError(f"{where} {e['defense']}: sets is {{when: 'all' | 'any', result: 'bars' | 'open'}}")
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
    """The claim's table addition `dc`: [{j: defense no., o?, t, h?, c?, s?: [when, result], i: [{l, h?, c?}]}]."""
    out = []
    for e in spec.get("defense_checks") or []:
        j = next((k for k, d in enumerate(dfs) if e["defense"] == d.get("g") or any(c[0] == e["defense"] for c in d.get("cd") or [])), None)
        if j is None:
            continue
        out.append({"j": j, **({"o": e["option"].strip()} if e.get("option") else {}), "t": e["title"].strip(),
                    **({"h": e["hint"].strip()} if e.get("hint") else {}), **({"c": list(e["chips"])} if e.get("chips") else {}),
                    **({"s": [e["sets"]["when"], e["sets"]["result"]]} if e.get("sets") else {}),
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
  // each item's own P argues / D argues pill (as the balancing-test factors have), closed by default; texts saved as c.dp / c.dd["stage.list.item"]
  var dcOpen = {};
  function dcTx(c, f, k){ return (((c[f] || {})[k]) || '').trim(); }
  function dcSides(c, k, lab){
    var w = el('div', 'ex-dcsd'), hp = dcTx(c, 'dp', k), hd = dcTx(c, 'dd', k), tg = el('button', 'ex-dcst' + (hp || hd ? ' has' : '') + (dcOpen[k] ? ' open' : '')), mp = el('b', 'ex-dcm p' + (hp ? ' on' : ''), 'P'), md = el('b', 'ex-dcm d' + (hd ? ' on' : ''), 'D');
    tg.type = 'button'; tg.setAttribute('data-ds', k); tg.setAttribute('aria-expanded', dcOpen[k] ? 'true' : 'false'); tg.setAttribute('aria-label', 'What each side argues on ' + lab + (hp || hd ? ' (' + (hp ? 'P argues' : '') + (hp && hd ? ', ' : '') + (hd ? 'D argues' : '') + ')' : ''));
    tg.appendChild(el('span', 'ex-dcl', 'Sides')); tg.appendChild(mp); tg.appendChild(md);
    tg.onclick = function(){ if(dcOpen[k]) delete dcOpen[k]; else dcOpen[k] = 1; keepDraw(); var t = body.querySelector('[data-ds="' + k + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} };
    w.appendChild(tg);
    if(dcOpen[k]){ var pn = el('div', 'ex-dcp');
      [['p', 'dp', 'P argues', mp], ['d', 'dd', 'D argues', md]].forEach(function(q){ var col = el('div', 'ex-dcc ' + q[0]); col.appendChild(el('div', 'ex-dcw ' + q[0], q[2]));
        var tb = txBox('ex-dcx', q[2] + '\u2026', (c[q[1]] || {})[k], q[2] + ' on ' + lab, function(v){ c[q[1]] = c[q[1]] || {}; if(v.trim()) c[q[1]][k] = v; else { delete c[q[1]][k]; if(!Object.keys(c[q[1]]).length) delete c[q[1]]; }
          q[3].classList.toggle('on', !!v.trim()); tg.classList.toggle('has', !!dcTx(c, 'dp', k) || !!dcTx(c, 'dd', k)); }); tb.setAttribute('data-dt', q[0] + k); col.appendChild(tb); pn.appendChild(col); });
      w.appendChild(pn); }
    return w; }
  // a list's `sets` (all / any ticked → bars / open): only a suggestion, and only until he answers the defense himself; "open" beats "bars"
  var dcOff = 0;
  function dcTicked(c, i, x){ var on = (c.dq || {})[i] || []; return x.i.filter(function(it){ return on.indexOf(it.l) >= 0; }).length; }
  function dcHit(c, i, x){ var n = dcTicked(c, i, x); return !!x.s && (x.s[0] === 'all' ? n === x.i.length : n > 0); }
  function dcOc(c, i){
    if(dcOff) return null; var xs = dcFor(c, i).filter(function(x){ return x.s && (TXT || !x.o); }); if(!xs.length) return null;
    if(TXT ? (c.mo || {})[i] : mainsDone(c, i).length) return null;
    var bars = false, open = false; xs.forEach(function(x){ if(dcHit(c, i, x)){ if(x.s[1] === 'open') open = true; else bars = true; } });
    return open ? {k:'l', set:'the checklist', dcs:'an exception applies'} : bars ? {k:'n', set:'the checklist', dcs:'the checklist is met'} : null; }
  function dcRead(c, i, x){
    if(!x.s) return ''; var n = dcTicked(c, i, x), w = x.s[1] === 'bars' ? 'bars the claim' : 'doesn’t bar', mine = TXT ? (c.mo || {})[i] : mainsDone(c, i).length, hit = dcHit(c, i, x), o = dcOc(c, i), t;
    if(x.s[0] === 'all') t = hit ? 'All met: ' + w : n + ' of ' + x.i.length + ' met'; else t = hit ? 'Exception applies: ' + w : 'None applies yet';
    if(hit && mine) t += ' · your answer stands'; else if(hit && o && o.k !== (x.s[1] === 'bars' ? 'n' : 'l')) t += ' · overridden by an exception'; else if(hit) t += ' · tap an answer to overrule it';
    return t; }
  function dcEl(c, i){
    var xs = dcFor(c, i).filter(function(x){ return dcShow(c, i, x); }); if(!xs.length) return null;
    var wr = el('div', 'ex-dcs');
    xs.forEach(function(k, n){
      var w = el('div', 'ex-pck ex-dck'), sh = el('div', 'ex-sh'), on0 = (c.dq || {})[i] || [];
      // each list is folded until he opens it (Luke 2026-12-13: "these questions should be collapsed until the user opens them … not every question is necessarily applicable"); open state saved as c.dco["stage.list"]
      var ky = i + '.' + dcFor(c, i).indexOf(k), op = !!(c.dco || {})[ky], tg = el('button', 'ex-dct'), nt = dcTicked(c, i, k), rd0 = dcRead(c, i, k);
      tg.type = 'button'; tg.setAttribute('data-dct', ky); tg.setAttribute('aria-expanded', op ? 'true' : 'false');
      tg.appendChild(el('span', 'ex-dca', op ? '\u25BE' : '\u25B8')); tg.appendChild(el('span', '', k.t));
      tg.onclick = function(){ c.dco = c.dco || {}; if(c.dco[ky]) delete c.dco[ky]; else c.dco[ky] = 1; if(!Object.keys(c.dco).length) delete c.dco; save(); keepDraw(); var t = body.querySelector('[data-dct="' + ky + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} };
      w.setAttribute('data-dck', i + '.' + n); sh.appendChild(tg);
      if(!op){ var sm = rd0 ? rd0.replace(/ · tap an answer to overrule it$/, '') : (nt ? nt + ' of ' + k.i.length + ' ticked' : ''); if(sm) sh.appendChild(el('span', 'ex-dcsm' + (dcHit(c, i, k) ? ' hit' : ''), sm));
        w.classList.add('shut'); w.appendChild(sh); wr.appendChild(w); return; }
      // say what ticking does (Luke 2026-12-13: "am I supposed to check off all of the boxes or only some of them?")
      var dw = k.s ? (k.s[1] === 'bars' ? 'the defense bars the claim' : 'the defense doesn\u2019t bar') : '';
      sh.appendChild(el('span', 'ex-k', k.s ? (k.s[0] === 'all' ? '\u00b7 tick each one the facts satisfy \u00b7 all ticked: ' + dw : '\u00b7 tick any the facts show \u00b7 one is enough: ' + dw) : '\u00b7 tick any the facts show')); w.appendChild(sh);
      if(k.h) w.appendChild(el('div', 'ex-hint ex-dch', k.h));
      var kc = dcQ(k.c); if(kc.length) w.appendChild(chipsEl(kc));
      var ul = el('ul', 'ex-pcl');
      k.i.forEach(function(it, j){ var on = on0.indexOf(it.l) >= 0, li = el('li', on ? 'on' : ''), lb = el('label'), ck = el('input'); ck.type = 'checkbox'; ck.checked = on; ck.setAttribute('data-pk', 'd' + i + '.' + n + '.' + j);
        ck.onchange = function(){ c.dq = c.dq || {}; var a = (c.dq[i] || []).filter(function(t){ return t !== it.l; }); if(ck.checked) a.push(it.l); if(a.length) c.dq[i] = a; else delete c.dq[i]; save(); keepDraw();
          var t = body.querySelector('[data-pk="d' + i + '.' + n + '.' + j + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} };
        lb.appendChild(ck); lb.appendChild(el('span', '', it.l)); li.appendChild(lb);
        if(it.h) li.appendChild(el('div', 'ex-dci', it.h));
        var ir = it.c ? chipsEl(dcQ(it.c)) : null; if(ir) li.appendChild(ir);
        li.appendChild(dcSides(c, i + '.' + dcFor(c, i).indexOf(k) + '.' + j, it.l)); ul.appendChild(li); });
      w.appendChild(ul); var rd = dcRead(c, i, k); if(rd){ var rl = el('div', 'ex-dcrd' + (dcHit(c, i, k) ? ' hit' : ''), rd); rl.setAttribute('role', 'status'); rl.setAttribute('data-dcrd', i + '.' + dcFor(c, i).indexOf(k)); w.appendChild(rl); } wr.appendChild(w); });
    return wr; }
  function dcOut(c, i, L, H, esc, pad){
    dcFor(c, i).forEach(function(x, n){ if(!dcShow(c, i, x)) return; var on0 = (c.dq || {})[i] || [], sh = [];
      x.i.forEach(function(it, j){ var k = i + '.' + n + '.' + j, on = on0.indexOf(it.l) >= 0, pa = dcTx(c, 'dp', k), da = dcTx(c, 'dd', k); if(on || pa || da) sh.push([it, on, pa, da]); });
      if(!sh.length) return; L.push(pad + x.t + ':'); H.push('<div class="xnote"><b>' + esc(x.t) + '</b></div>');
      sh.forEach(function(q){ L.push(pad + (q[1] ? '[x] ' : '- ') + q[0].l); H.push('<div class="xnote">' + (q[1] ? '\u2611 ' : '') + esc(q[0].l) + '</div>');
        if(q[2]){ L.push(pad + '    P argues: ' + q[2].replace(/\s*\n\s*/g, ' ')); H.push('<div class="xnote xsd"><b>P argues:</b> ' + esc(q[2]).replace(/\n/g, '<br>') + '</div>'); }
        if(q[3]){ L.push(pad + '    D argues: ' + q[3].replace(/\s*\n\s*/g, ' ')); H.push('<div class="xnote xsd"><b>D argues:</b> ' + esc(q[3]).replace(/\n/g, '<br>') + '</div>'); } }); }); }
  function decided(oc){"""),
    # a list's `sets`: until he answers the defense himself, the checklist reads as its answer
    ("  function outcome(c, i){ if(ndOf(c, i)) return {k:'nd'};", "  function outcome(c, i){ var dso = dcOc(c, i); if(dso) return dso; if(ndOf(c, i)) return {k:'nd'};"),
    ("TXT = false; try{ oc = outcome(c, i); }catch(e){} TXT = t0;", "TXT = false; dcOff = 1; try{ oc = outcome(c, i); }catch(e){} dcOff = 0; TXT = t0;"),
    ("  function ocTxt(s, oc){ var d = s.k === 'd';\n", "  function ocTxt(s, oc){ var d = s.k === 'd';\n    if(oc.dcs) return (oc.k === 'l' ? 'Does not bar the claim' : 'Bars the claim') + ' (' + oc.dcs + ' \u00b7 tap an answer to overrule it)';\n"),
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
#alto-exam .ex-dct{all:unset;cursor:pointer;display:inline-flex;gap:6px;align-items:baseline;font:inherit;font-weight:600;color:inherit;border-radius:6px;} #alto-exam .ex-dct:focus-visible{outline:2px solid var(--accent);outline-offset:2px;}
#alto-exam .ex-dca{display:inline-block;width:10px;color:var(--muted);} #alto-exam .ex-dck.shut{border:1px solid var(--border);border-radius:10px;padding:7px 10px;}
#alto-exam .ex-dcsm{font-size:12px;font-weight:500;color:var(--muted);text-transform:none;letter-spacing:normal;flex-basis:100%;padding-left:16px;} #alto-exam .ex-dcsm.hit{color:var(--text);font-weight:600;}
#alto-exam .ex-dci{margin:4px 0 0 24px;font-size:12px;line-height:1.35;color:var(--muted);}
#alto-exam .ex-dck .ex-pcl li.on{border-color:var(--text);background:color-mix(in srgb,var(--text) 8%,transparent);}
html.alto-retro #alto-exam .ex-dck .ex-pcl li{border-radius:0 !important;}
#alto-exam .ex-dcrd{margin:2px 0 6px;font-size:12px;color:var(--muted);} #alto-exam .ex-dcrd.hit{color:var(--text);font-weight:600;}
#alto-exam .ex-dcsd{margin:6px 0 0 24px;display:flex;flex-direction:column;gap:6px;}
#alto-exam .ex-dcst{align-self:flex-start;display:inline-flex;align-items:center;gap:4px;min-height:26px;padding:2px 9px;border:1px solid var(--border);border-radius:999px;background:transparent;color:var(--muted);font:inherit;font-size:11.5px;cursor:pointer;}
#alto-exam .ex-dcst:hover,#alto-exam .ex-dcst.open{color:var(--text);background:color-mix(in srgb,var(--text) 6%,transparent);} #alto-exam .ex-dcst.has{color:var(--text);}
.ex-dcm{font-size:10.5px;line-height:1;padding:2px 4px;border-radius:5px;border:1px solid currentColor;opacity:.45;}
.ex-dcm.p.on{background:#B84A33;border-color:#B84A33;color:#fff;opacity:1;} .ex-dcm.d.on{background:#2F5A8C;border-color:#2F5A8C;color:#fff;opacity:1;}
.ex-dcp{display:grid;grid-template-columns:1fr 1fr;gap:10px;}
.ex-dcc{min-width:0;display:flex;flex-direction:column;gap:3px;} .ex-dcc.p{border-top:3px solid #B84A33;padding-top:5px;} .ex-dcc.d{border-top:3px solid #2F5A8C;padding-top:5px;}
.ex-dcw{font-size:12px;font-weight:600;} .ex-dcw.p{color:#B84A33;} .ex-dcw.d{color:#2F5A8C;} html.dark .ex-dcw.d{color:#8fb3de;}
#alto-exam .ex-dcx{width:100%;flex:none;min-height:34px;box-sizing:border-box;}
html.mobile .ex-dcp{grid-template-columns:1fr;} @media (max-width:600px){ .ex-dcp{grid-template-columns:1fr;} } @container (max-width:520px){ .ex-dcp{grid-template-columns:1fr;} }
html.alto-retro #alto-exam .ex-dcst{border-radius:0 !important;}
"""


# the Open / Does not bar / Bars the claim buttons follow a suggestion; exam_gates.py (when on the page) already patched this line the same way
ON = ("var on = ((c.mo || {})[i] || '') === x[0] || (!x[0] && !(c.mo || {})[i]);", "var on = (oc.set ? oc.k : (c.mo || {})[i] || '') === x[0];")


def apply(js: str, css: str) -> tuple[str, str]:
    if js.count(ON[0]) == 1:
        js = js.replace(*ON)
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise RuntimeError(f"exam defchecks: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
