"""Exam Mode: a defense that negates elements, and a defense that only limits recovery (Luke, voice, 2026-12-13).

The claim's "Defense: ..." stages always sit in ONE outer "Defenses" box (exam_mode.py). On top of that a claim may carry

    negates: [{defense: <defense group card id, or any card id inside it>,
               option?: <the outcome card id / exact label picked in that defense; search input only, a text-input defense has no options>,
               elements: "all" | [element chip ids],          # optional when `limits` is given
               label?: short text (used in "negated by <label>"; default the defense's name),
               limits?: {label: "Limits recovery (doesn't bar it)", note?: text}}]

When that defense is answered "Bars the claim" (and, if `option` is given, that option is the one picked) the listed elements' rows in the
conclusion's status list are struck through with "(negated by <defense>)", and the claim's result reads "Not liable: <defense> bars the claim".
`limits` adds a fourth button to that defense's conclusion (text input): picking it strikes nothing, leaves the claim liable-if-elements-met,
and the Conclusion box, Copy outline and Print show "Recovery limited: <defense>" (+ note). Put the two on one entry for the usual
contributory-negligence pair: {defense, elements: "all", limits: {...}}: "bars" = the traditional all-or-nothing rule, "limits" = comparative.

Applied (after the other Exam patches) ONLY on a page where some claim has `negates`; the "Defenses" box itself is in the base script.
Saved with the claim: mo[<stage index>] may be 'r' (limits recovery)."""
from __future__ import annotations

MAX = 20


def check(claim: dict) -> None:
    from .brief import BriefError
    ng = claim.get("negates")
    if ng is None:
        return
    where = f"exam.claims {claim.get('card')}: negates"
    if not isinstance(ng, list) or not 1 <= len(ng) <= MAX:
        raise BriefError(f"{where} is a list of {{defense, option?, elements: 'all' | [chip ids], label?, limits?: {{label, note?}}}}")
    for e in ng:
        if not isinstance(e, dict) or set(e) - {"defense", "option", "elements", "label", "limits"} or not isinstance(e.get("defense"), str) or not e["defense"]:
            raise BriefError(f"{where}: each entry is {{defense: <defense card id>, option?, elements: 'all' | [chip ids], label?, limits?: {{label, note?}}}}")
        el = e.get("elements")
        lim = e.get("limits")
        if el is None and lim is None:
            raise BriefError(f"{where} {e['defense']}: give elements ('all' or a list of chip ids), limits, or both")
        if el is not None and not (el == "all" or (isinstance(el, list) and 1 <= len(el) <= 30 and all(isinstance(x, str) and x for x in el))):
            raise BriefError(f"{where} {e['defense']}: elements is 'all' or a list of element chip ids")
        for k in ("option", "label"):
            if k in e and not (isinstance(e[k], str) and e[k].strip() and len(e[k]) <= 200):
                raise BriefError(f"{where} {e['defense']}: {k} is a short text")
        if lim is not None:
            if not isinstance(lim, dict) or set(lim) - {"label", "note"} or not isinstance(lim.get("label"), str) or not lim["label"].strip() or len(lim["label"]) > 80 \
                    or ("note" in lim and not (isinstance(lim["note"], str) and len(lim["note"]) <= 400)):
                raise BriefError(f"{where} {e['defense']}: limits is {{label: short text, note?: text}}")


def data(spec: dict, dfs: list, sts: list) -> dict:
    """The claim's table additions: `ng` [{i: defense stage no., e: 'all' | [element stage nos.], o?, t?}] and `lm` set on the defense it limits."""
    out = []
    for e in spec.get("negates") or []:
        i = next((k for k, d in enumerate(dfs) if e["defense"] == d.get("g") or any(c[0] == e["defense"] for c in d.get("cd") or [])), None)
        if i is None:
            continue
        lim = e.get("limits")
        if lim:
            dfs[i]["lm"] = {"l": lim["label"].strip(), **({"n": lim["note"].strip()} if (lim.get("note") or "").strip() else {})}
        el = e.get("elements")
        if el is None:
            continue
        idx = "all" if el == "all" else [k for k, s in enumerate(sts) if s.get("e") in el]
        if idx == "all" or idx:
            out.append({"i": i, "e": idx, **({"o": e["option"].strip()} if e.get("option") else {}), **({"t": e["label"].strip()} if e.get("label") else {})})
    return {"ng": out} if out else {}


def used(table: dict) -> bool:
    return any(c.get("ng") or any(d.get("lm") for d in c.get("df") or []) for c in table.get("claims") or [])


PATCHES = [
    # a Limits recovery answer (mo 'r') is a defense that does not bar, flagged
    ("m ? {k:m} : {k:'open'}; }", "m ? (m === 'r' ? {k:'l', lm:1} : {k:m}) : {k:'open'}; }"),
    ("oc.k === 'l' ? (d ? 'Does not bar the claim' : 'Met')", "oc.k === 'l' ? (d ? (oc.lm && s.s.lm ? s.s.lm.l : 'Does not bar the claim') : 'Met')"),
    ("oc.k === 'l' ? (d ? 'Does not bar' : 'Met')", "oc.k === 'l' ? (d ? (oc.lm && s.s.lm ? s.s.lm.l : 'Does not bar') : 'Met')"),
    # the fourth button
    ("        ecv.appendChild(cw); }", "        if(isD && s.s.lm) cw.appendChild(limBtn(c, i, s)); ecv.appendChild(cw); }"),
    # the conclusion box and its element list
    ("cc.appendChild(cv); var cel = topEl(c);", "cc.appendChild(cv); var lme = limEl(c); if(lme) cc.appendChild(lme); var cel = topEl(c);"),
    ("var rows = topRows(c); if(!rows.length) return null;", "var rows = negRows(c, topRows(c)); if(!rows.length) return null;"),
    ("b.setAttribute('aria-label', r.t + ': ' + r.x + '. Go to it');", "b.setAttribute('aria-label', r.t + ': ' + (r.ng ? 'negated by ' + r.ng + ' (was ' + r.x + ')' : r.x) + '. Go to it'); if(r.ng) b.classList.add('ex-neg');"),
    ("b.appendChild(el('span', 'ex-crs', r.x)); b.onclick", "b.appendChild(el('span', 'ex-crs', r.x)); if(r.ng) b.appendChild(el('span', 'ex-crt', '(negated by ' + r.ng + ')')); b.onclick"),
    ("var v = verdict(c), rows = topRows(c); L.push('   Conclusion: ' + v);", "var v = verdict(c), rows = negRows(c, topRows(c)); L.push('   Conclusion: ' + v); limOut(c, L);"),
    ("L.push('      ' + r.t + ': ' + r.x); });", "L.push('      ' + r.t + ': ' + r.x + (r.ng ? ' (negated by ' + r.ng + ')' : '')); });"),
    ("H.push('<div class=\"xverd\"><b>Conclusion</b> ' + esc(v) + noteH(c.cn)", "H.push('<div class=\"xverd\"><b>Conclusion</b> ' + esc(v) + limH(c, esc) + noteH(c.cn)"),
    ("return '<li class=\"k-' + esc(r.k) + '\"><span>' + esc(r.t) + '</span><b>' + esc(r.x) + '</b></li>'; })",
     "return '<li class=\"k-' + esc(r.k) + (r.ng ? ' xneg' : '') + '\"><span>' + esc(r.t) + '</span><b>' + esc(r.x) + '</b>' + (r.ng ? '<i class=\"xnt\">(negated by ' + esc(r.ng) + ')</i>' : '') + '</li>'; })"),
    # the verdict: a defense that negates elements bars the claim
    ("  function verdict(c){\n", """  // which elements a defense negates, and which defenses only limit recovery (Luke 2026-12-13); all of it read live from the answers
  function optOk(c, si, o){ var oc = outcome(c, si), p = oc.o; if(!p) return false; return p.id === o || p.n === o || p.key === o || resTitle(p) === o; }
  function negated(c){ var d = CL[c.c], out = {by:{}, names:[], lim:[]}; if(!d) return out;
    (d.ng || []).forEach(function(g){ var si = d.st.length + g.i, s = stages(c)[si]; if(!s) return; var oc = outcome(c, si), nm = g.t || s.s.t;
      if(oc.k !== 'n' || (g.o && !optOk(c, si, g.o))) return;
      if(out.names.indexOf(nm) < 0) out.names.push(nm);
      for(var k = 0; k < d.st.length; k++) if(g.e === 'all' || g.e.indexOf(k) >= 0){ out.by[k] = out.by[k] || []; if(out.by[k].indexOf(nm) < 0) out.by[k].push(nm); } });
    (d.df || []).forEach(function(f, j){ if(!f.lm) return; var oc = outcome(c, d.st.length + j); if(oc.lm) out.lim.push({n:f.t, t:f.lm.n || ''}); });
    return out; }
  function negRows(c, rows){ var ng = negated(c); rows.forEach(function(r){ if(r.si != null && ng.by[r.si]) r.ng = ng.by[r.si].join(', '); }); return rows; }
  function limBtn(c, i, s){ var on = (c.mo || {})[i] === 'r', b = el('button', 'ex-ln' + (on ? ' on' : ''), s.s.lm.l); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.title = s.s.lm.n || 'Does not bar the claim; limits what P recovers';
    b.onclick = function(){ c.mo = c.mo || {}; c.mo[i] = 'r'; save(); keepDraw(); }; return b; }
  function limEl(c){ var l = negated(c).lim; if(!l.length) return null; var w = el('div', 'ex-lim'); w.setAttribute('role', 'status');
    l.forEach(function(x){ var r = el('div', 'ex-liml'); r.appendChild(el('b', '', 'Recovery limited: ')); r.appendChild(document.createTextNode(x.n + (x.t ? ' \\u2014 ' + x.t : ''))); w.appendChild(r); }); return w; }
  function limOut(c, L){ negated(c).lim.forEach(function(x){ L.push('   Recovery limited: ' + x.n + (x.t ? ' \\u2014 ' + x.t : '')); }); }
  function limH(c, esc){ return negated(c).lim.map(function(x){ return '<div class="xlim"><b>Recovery limited:</b> ' + esc(x.n + (x.t ? ' \\u2014 ' + x.t : '')) + '</div>'; }).join(''); }
  function verdict(c){ var ng = negated(c); if(ng.names.length) return CON + ': ' + ng.names.join(', ') + ' bars the claim';
    return verdict0(c); }
  function verdict0(c){
"""),
]

CSS = """
#alto-exam .ex-neg .ex-crn,#alto-exam .ex-neg .ex-crs{text-decoration:line-through;text-decoration-thickness:1.5px;opacity:.75;}
#alto-exam .ex-crt{flex:0 0 100%;font-size:11.5px;font-weight:600;color:#c0392b;} html.dark #alto-exam .ex-crt{color:#ff8a7a;}
#alto-exam .ex-lim{margin:0 0 6px;padding:5px 8px;border-left:3px solid #b7791f;border-radius:4px;background:color-mix(in srgb,#b7791f 10%,transparent);font-size:12.5px;}
#alto-exam-print .xvl li{flex-wrap:wrap;} #alto-exam-print .xneg span,#alto-exam-print .xneg b{text-decoration:line-through;} #alto-exam-print .xnt{flex:0 0 100%;font-size:8.5pt;font-style:normal;color:#8a2a1e;}
#alto-exam-print .xlim{margin:3pt 0;font-size:9.5pt;padding-left:5pt;border-left:2pt solid #b7791f;}
"""


# the same anchor once exam_gates.py (a step anywhere on the page) has appended its set-by note to the line
ALT = {"        ecv.appendChild(cw); }": ("ecv.appendChild(cw); var sn = isD ? '' : setNote(c, s.s.e, oc);",
                                         "if(isD && s.s.lm) cw.appendChild(limBtn(c, i, s)); ecv.appendChild(cw); var sn = isD ? '' : setNote(c, s.s.e, oc);")}


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) == 0 and old in ALT:
            old, new = ALT[old]
        if js.count(old) != 1:
            raise RuntimeError(f"exam defbox: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
