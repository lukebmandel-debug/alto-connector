"""Exam Mode's underlying tort (Luke 2026-12-12: "stay in the same screen ... bring up all the elemental analysis and all the questions we
would normally ask for any of the other claims, and then attach respondeat superior questions afterwards").

A claim (respondeat superior) may carry `underlying: {step: "<step id>", claims: "all" | [<claim card ids>]}`. That step becomes a picker,
"Underlying tort: [select]", listing the other Exam claims. Picking one puts that claim's WHOLE analysis (every element box, check, gate,
balance, checklist, defense, chip, note) in the same row of columns straight after the picker, drawn by the same code that draws it as a
claim of its own, with the claim's own stages pushed further along. The embedded claim's conclusion (Liable / Not Liable) sets the picker
step Met / Not met until the reader answers it. One underlying tort per claim.

The embedded analysis is a second claim state, c.em[<picked claim id>], kept inside the claim's saved data (so Save to file, Load from file
and the device copy carry it) and kept for every pick, so switching away and back finds the work. It is never in S.claims, so it has no tab
and its cases do not count in "see above" against the other claims. Copy outline and Print put it first, headed "Employee: <title>".

Applied (to the script after exam_gates) ONLY on a page where some claim has `underlying`; every other page is byte-identical. Text input only."""
from __future__ import annotations

MAX_PICKS = 40


def has(claim: dict) -> bool:
    return isinstance(claim, dict) and claim.get("underlying") is not None


def check(claim: dict) -> None:
    """Shape of one claim's `underlying` (the cross-claim rules are in check_exam)."""
    from .brief import BriefError
    u = claim.get("underlying")
    if u is None:
        return
    where = f"exam.claims {claim.get('card')}: underlying"
    if not isinstance(u, dict) or set(u) - {"step", "claims"} or not isinstance(u.get("step"), str) or not u["step"]:
        raise BriefError(f"{where} is {{step: <step id>, claims: 'all' | [claim card ids]}}")
    cl = u.get("claims", "all")
    if not (cl == "all" or (isinstance(cl, list) and 1 <= len(cl) <= MAX_PICKS and all(isinstance(x, str) and x for x in cl))):
        raise BriefError(f"{where}.claims is 'all' or a list of claim card ids")
    step = next((s for s in claim.get("steps") or [] if isinstance(s, dict) and s.get("id") == u["step"]), None)
    if step is None:
        raise BriefError(f"{where}.step {u['step']!r} is not one of this claim's steps")
    if step.get("kind") == "checklist" or step.get("gate") is False:
        raise BriefError(f"{where}.step {u['step']!r} must be a Met / Not met step, not a checklist or notes box")
    for b in claim.get("balances") or []:
        if isinstance(b, dict) and isinstance(b.get("sets"), dict) and u["step"] in (b["sets"].get("step"), b["sets"].get("unless")):
            raise BriefError(f"{where}.step {u['step']!r} is decided by a balancing test; the underlying claim must decide it")


def options(claim: dict, claims: list) -> list:
    """The card ids a claim may embed, in the page's claim order (never itself, never a claim that embeds one)."""
    cl = (claim.get("underlying") or {}).get("claims", "all")
    return [c["card"] for c in claims if c["card"] != claim["card"] and not has(c) and (cl == "all" or c["card"] in cl)]


def _ids(c: dict) -> set:
    return {s.get("id") for s in c.get("steps") or [] if isinstance(s, dict)} | {b.get("id") for b in c.get("balances") or [] if isinstance(b, dict) and b.get("id")}


def check_exam(exam: dict) -> None:
    from .brief import BriefError
    by = {c["card"]: c for c in exam["claims"]}
    for c in exam["claims"]:
        if not has(c):
            continue
        where = f"exam.claims {c['card']}: underlying"
        if exam.get("input", "text") != "text":
            raise BriefError(f"{where} needs exam.input 'text'")
        cl = c["underlying"].get("claims", "all")
        for x in cl if isinstance(cl, list) else []:
            if x == c["card"]:
                raise BriefError(f"{where}: a claim cannot embed itself")
            if x not in by:
                raise BriefError(f"{where}: {x!r} is not a claim of this exam")
            if has(by[x]):
                raise BriefError(f"{where}: {x!r} has an underlying tort of its own; only one level is allowed")
        opts = options(c, exam["claims"])
        if not opts:
            raise BriefError(f"{where}: there is no other claim to pick from")
        for x in opts:      # the embedded claim's steps and balances share the page with the claim's own: their ids may not meet
            both = _ids(by[x]) & _ids(c)
            if both:
                raise BriefError(f"{where}: {x!r} and this claim both have a step or balance id {sorted(both)[0]!r}; rename one")


def data(claim: dict, claims_out: list) -> dict:
    """The table's `un` for a claim: {s: the picker step, o: [[claim id, title], ...]} (claims_out: the finished claims, by id)."""
    u = claim["underlying"]
    ids = options(claim, [{"card": c["id"], **({"underlying": 1} if c.get("un") else {})} for c in claims_out])
    cl = u.get("claims", "all")
    ids = [x for x in ids if cl == "all" or x in cl]
    t = {c["id"]: c["t"] for c in claims_out}
    return {"s": u["step"], "o": [[x, t[x]] for x in ids if x in t]}


_JS = r"""var EMP = new WeakMap();
  function unD(c){ return gCL(c).un || null; }
  function unStep(c){ var u = unD(c); return u ? u.s : null; }
  function unTitle(id){ return (CL[id] || {}).t || ''; }
  function emOf(c){ var u = unD(c); if(!u || !c.ep || !c.em || !c.em[c.ep] || !CL[c.ep]) return null; var q = c.em[c.ep]; EMP.set(q, c); return q; }
  function unNew(c, id){ return {c:id, u:c.u + '~' + id, n:0, cur:null, br:[], tm:1}; }
  // saved work: every pick's analysis is kept; a pick that is no longer on offer is dropped
  function unAll(c){ var u = unD(c);
    if(!u){ delete c.em; delete c.ep; return; }
    var ok = {}; u.o.forEach(function(o){ ok[o[0]] = 1; });
    Object.keys(c.em || {}).forEach(function(k){ var q = c.em[k]; if(!ok[k] || !q || typeof q !== 'object'){ delete c.em[k]; return; }
      q.c = k; q.u = c.u + '~' + k; if(!Array.isArray(q.br)) q.br = []; if(q.n == null) q.n = 0; q.tm = 1; EMP.set(q, c); });
    if(c.ep && !(c.em || {})[c.ep] && !ok[c.ep]) delete c.ep;
    if(c.ep && ok[c.ep]){ c.em = c.em || {}; if(!c.em[c.ep]) c.em[c.ep] = unNew(c, c.ep); EMP.set(c.em[c.ep], c); } }
  function unFlat(){ var out = []; S.claims.forEach(function(c){ var q = emOf(c); if(q) out.push(q); out.push(c); }); return out; }
  function unOc(c, id){ if(id !== unStep(c)) return null; var q = emOf(c); if(!q) return null; var v = verdict(q), who = 'set by the underlying tort: ' + unTitle(q.c);
    if(v.indexOf(PRO + ':') === 0) return {k:'l', set:who}; if(v.indexOf(CON + ':') === 0) return {k:'n', set:who}; return null; }
  function unSet(c, id){ if(id){ c.em = c.em || {}; if(!c.em[id]) c.em[id] = unNew(c, id); c.ep = id; EMP.set(c.em[id], c); } else delete c.ep;
    save(); keepDraw(); var s = body.querySelector('[data-fs="' + unStep(c) + '"] select'); if(s) try{ s.focus({preventScroll:true}); }catch(e){} }
  function unPick(c, f){ var w = el('div', 'ex-un'), lb = el('label', 'ex-unl'), sl = el('select', 'ex-uns');
    lb.appendChild(el('span', 'ex-unk', 'Underlying tort')); sl.setAttribute('aria-label', 'Underlying tort');
    var o0 = el('option', '', 'Choose the employee’s tort…'); o0.value = ''; sl.appendChild(o0);
    unD(c).o.forEach(function(o){ var op = el('option', '', o[1]); op.value = o[0]; if(c.ep === o[0]) op.selected = true; sl.appendChild(op); });
    sl.onchange = function(){ unSet(c, sl.value); }; lb.appendChild(sl); w.appendChild(lb);
    if(!c.ep) w.appendChild(el('div', 'ex-unh', 'Pick it and its whole analysis opens to the right, before the claim’s own steps.'));
    return w; }
  // the picked claim's stages, drawn by the same code as a claim of its own, straight after the picker (or its frame)
  function unCols(c, cols){ var q = emOf(c); if(!q) return; var ec = el('div'); txStages(q, ec); gOrder(q, ec);
    var a = cols.querySelector('[data-fs="' + unStep(c) + '"]'); while(a && a.parentNode !== cols) a = a.parentNode;
    var ref = a ? a.nextSibling : cols.firstChild;
    [].slice.call(ec.children).forEach(function(k){ k.classList.add('ex-un-in'); cols.insertBefore(k, ref); }); }
  function unTail(c){ var q = emOf(c); if(q) gTail(q); }
  """

PATCHES = [
    # saved work
    ("S = St; S.claims.forEach(migrate);", "S = St; S.claims.forEach(function(c){ try{ unAll(c); }catch(e){} }); S.claims.forEach(migrate);"),
    ("function links(c){\n    var want = {}", "function links(c){ var eq = emOf(c); if(eq) links(eq);\n    var want = {}"),
    ("function reuseOf(c, k, sd){ var n = 0, first = null, mine = false;", "function reuseOf(c, k, sd){ var n = 0, first = null, mine = false; if(S.claims.indexOf(c) < 0) return {n:0, first:null, mine:false};"),
    # the step is a picker, and the picked claim's conclusion decides it until the reader does
    ("function fsOc(c, id){ var m = fsGet(c, id).mo; return m ? {k:m} : setOc(c, id) || {k:'open'}; }",
     "function fsOc(c, id){ var m = fsGet(c, id).mo; return m ? {k:m} : setOc(c, id) || unOc(c, id) || {k:'open'}; }"),
    ("} else if(f.g){ var key = 'f:' + c.c + '/' + f.i; FSQ[key] = gQ(f.ch);", "} else if(f.g && unStep(c) === f.i){ sec.appendChild(unPick(c, f));\n    } else if(f.g){ var key = 'f:' + c.c + '/' + f.i; FSQ[key] = gQ(f.ch);"),
    ("function setNote(c, id, oc){", "function setNote(c, id, oc){ if(id === unStep(c) && oc && oc.set && !fsGet(c, id).mo) return oc.set.charAt(0).toUpperCase() + oc.set.slice(1) + ' · tap an answer to overrule it';"),
    # the columns, the bubble
    ("gOrder(c, cols); body.appendChild(cols); gTail(c);", "gOrder(c, cols); unCols(c, cols); body.appendChild(cols); unTail(c); gTail(c);"),
    ("var gp = gProg(c), t = st.length + gp.t; n += gp.n;", "var gp = gProg(c), t = st.length + gp.t; n += gp.n; var eq = emOf(c); if(eq){ var ep = prog(eq); n += ep.n; t += ep.t; }"),
    # Copy outline / Print: the embedded analysis first
    ("S.claims.forEach(function(c){\n      var d = CL[c.c]; if(!d) return; n++; migrate(c);",
     "unFlat().forEach(function(c){ var pc = EMP.get(c) || c, em = EMP.has(c);\n      var d = CL[c.c]; if(!d) return; if(!em) n++; migrate(c);"),
    ("var okc = prog(c).ok; L.push(n + '. ' + label(c) + (okc ? ' \\u2713' : ''));", "var okc = prog(c).ok; L.push(em ? 'Employee: ' + d.t + (okc ? ' \\u2713' : '') : n + '. ' + label(c) + (okc ? ' \\u2713' : ''));"),
    ("<span class=\"xnum\">' + n + '</span><span class=\"xpd\"><b>' + esc((c.p || '').trim() || 'Plaintiff') + '</b> v. <b>' + esc((c.d || '').trim() || 'Defendant') + '</b></span>'\n        + ((c.fo || '').trim() ? '<span class=\"xfor\">for ' + esc(c.fo.trim()) + '</span>' : '')",
     "<span class=\"xnum\">' + (em ? '\\u21b3' : n) + '</span><span class=\"xpd\"><b>' + esc((pc.p || '').trim() || 'Plaintiff') + '</b> v. <b>' + esc((pc.d || '').trim() || 'Defendant') + '</b></span>'\n        + ((pc.fo || '').trim() ? '<span class=\"xfor\">for ' + esc(pc.fo.trim()) + '</span>' : '')"),
    ("'\">' + esc(d.t) + (d.u && d.u !== d.t", "'\">' + (em ? 'Employee: ' : '') + esc(d.t) + (d.u && d.u !== d.t"),
]

CSS = """
.ex-un{margin:2px 0 4px;} .ex-unl{display:flex;flex-direction:column;gap:5px;font-size:12px;color:var(--muted);}
.ex-unk{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;}
.ex-uns{width:100%;box-sizing:border-box;padding:8px 10px;font:inherit;font-size:14px;color:var(--text);background:var(--surface,transparent);border:1px solid var(--border);border-radius:10px;}
.ex-unh{margin-top:6px;font-size:12px;line-height:1.35;color:var(--muted);}
html.alto-retro .ex-uns{border-radius:0 !important;}
"""


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise RuntimeError(f"exam underlying: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    anchor = "function bubble(c){"
    if js.count(anchor) != 1:
        raise RuntimeError("exam underlying: bubble anchor")
    return js.replace(anchor, _JS + anchor), css + CSS
