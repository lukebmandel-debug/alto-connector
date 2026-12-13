"""Exam Mode's gates (Luke 2026-12-10, approving the strict-liability setup: "Ya i think that makes sense, go ahead"): claims that run
as a chain of tests, not only a list of element chips.

A claim may carry:
    steps:    [{id, title, hint?, chips?: [ids], at?, kind?: "text"|"checklist", items?: [{label, chips?, when?}], gate?: bool}]
    balances: [{id?, at?, sets?: {step, met: "left"|"right", unless?}, + a balance as exam_balance.py takes it}]
A checklist item may carry `when: {element: <element chip id>, option: <gate option id> | [ids]}`: it stays hidden (and out of the
outline and print, its saved tick kept) until the reader answers that element's subsection gate (exam_subs.py) with one of those options;
then it shows lit. The page patch for it is applied only on a page where some item has one.
`balance` (one) still works, as one more item. A STEP is not tied to an element chip: a text box, or items to tick. It is a GATE
(Open / Met / Not met, part of the claim's conclusion) unless gate: false; a step used only as an `unless` is not one by default.
`at` places a step or a balance: "start" (before the elements), "end" (after them, before the defenses; the default) or
"after:<element chip id | step id | balance id>". Items at the same place run steps first, then balances, each in list order.
A balance's `sets` marks a gate (a step, or an element chip) Met when the `met` side wins and Not met when the other does, unless
the reader answers it themself; with `unless`, any item ticked in that checklist keeps it Met.

A step or balance may carry `with: "<element chip id | step id>"` (Luke 2026-12-12: "draw a box around it so that we know they're part of the same
elemental analysis"): nothing moves, but the page draws ONE shared outlined frame, labelled with that anchor's title, around the anchor and every
item that is `with` it; those items must stand directly before and/or after the anchor in the page's order (BriefError otherwise). Purely visual:
the chips, tally and conclusion are unchanged; Copy outline / PDF print the framed items indented under the anchor's heading.

The page changes are patches on exam_mode's script, applied ONLY when some claim has steps or balances, so any other page builds
byte-identical. Nothing here is legal content: every word comes from the caller."""
import re

from . import exam_balance

MAX_STEPS = 20
MAX_BALANCES = 6
MAX_ITEMS = 20
_ID = re.compile(r"^[A-Za-z0-9_.-]{1,60}$")
_SHAPE_STEP = "{id, title, hint?, chips?, at?, kind?: 'text'|'checklist', items?: [{label, chips?}], gate?: true|false, results?: {met, not, split?}}"
_EXTRA = ("id", "at", "sets", "with")


def used(claim: dict) -> bool:
    return bool(claim.get("steps") or claim.get("balances"))


def balances(claim: dict) -> list:
    """The claim's balances with their ids: the single `balance` first (id "bal"), then `balances`."""
    out = [{**claim["balance"], "id": "bal"}] if isinstance(claim.get("balance"), dict) else []
    out += [{**b, "id": b.get("id") or f"b{n}"} for n, b in enumerate(claim.get("balances") or [], 1)]
    return out


def _unlesses(claim: dict) -> set:
    """The checklist step ids some balance names in sets.unless (safe on a brief not yet validated)."""
    return {b["sets"].get("unless") for b in [claim.get("balance")] + list(claim.get("balances") or []) if isinstance(b, dict) and isinstance(b.get("sets"), dict)}


def _when(claim, w, bad):
    """An item's `when`: {element, option: id | [ids]} naming a subsection gate of this claim and its option ids."""
    shape = "an item's when is {element: <element chip id>, option: <gate option id> | [gate option ids]}"
    if not isinstance(w, dict) or set(w) != {"element", "option"} or not isinstance(w["element"], str) or not w["element"]:
        bad(shape)
    opts = w["option"] if isinstance(w["option"], list) else [w["option"]]
    if not opts or len(opts) > 6 or not all(isinstance(o, str) and o for o in opts):
        bad(shape)
    sub = next((x for x in claim.get("subsections") or [] if isinstance(x, dict) and x.get("element") == w["element"]), None)
    gate = sub.get("gate") if sub else None
    if not isinstance(gate, dict):
        bad(f"an item's when names {w['element']!r}, which has no subsections gate in this claim (add subsections: [{{element, gate}}])")
    have = {o.get("id") for o in gate.get("options") or [] if isinstance(o, dict)}
    if set(opts) - have:
        bad(f"an item's when names gate option(s) {sorted(set(opts) - have)} that {w['element']!r}'s gate does not have ({sorted(x for x in have if x)})")


def check(claim: dict) -> None:
    from .brief import BriefError
    steps, bals = claim.get("steps"), claim.get("balances")
    if steps is None and bals is None:
        return
    where = f"exam.claims {claim.get('card')}"

    def bad(msg):
        raise BriefError(f"{where}: {msg}")

    def text(v, what, limit, required=True):
        if v is None and not required:
            return
        if not isinstance(v, str) or (required and not v.strip()) or len(v) > limit:
            bad(f"{what} is text of at most {limit} characters")

    def chips(v, what):
        if v is not None and not (isinstance(v, list) and len(v) <= 30 and all(isinstance(x, str) for x in v)):
            bad(f"{what} is a list of at most 30 chip ids")

    if steps is not None and not (isinstance(steps, list) and len(steps) <= MAX_STEPS):
        bad(f"steps is a list of at most {MAX_STEPS} steps")
    if bals is not None and not (isinstance(bals, list) and len(bals) <= MAX_BALANCES):
        bad(f"balances is a list of at most {MAX_BALANCES} balances")
    steps = steps or []
    for s in steps:
        if not isinstance(s, dict) or set(s) - {"id", "title", "hint", "chips", "at", "kind", "items", "gate", "in", "results", "with", "undoes", "alt"}:
            bad(f"a step is {_SHAPE_STEP}")
        if not isinstance(s.get("id"), str) or not _ID.match(s["id"]):
            bad("a step's id is 1-60 letters, digits, . _ or -")
        text(s.get("title"), "a step's title", 160)
        text(s.get("hint"), "a step's hint", 600, False)
        chips(s.get("chips"), "a step's chips")
        if "in" in s:       # a check inside an element's box (exam_inel.py)
            if "at" in s:
                bad("a step has `in` or `at`, not both")
            if not isinstance(s["in"], str) or not s["in"]:
                bad("a step's in is an element chip id")
            if claim.get("elements") is not None and s["in"] not in claim["elements"]:
                bad(f"a step's in names {s['in']!r}, which is not one of the claim's elements")
        if "with" in s and "in" in s:
            bad("a step has `with` or `in`, not both")
        if s.get("kind", "text") not in ("text", "checklist"):
            bad("a step's kind is 'text' or 'checklist'")
        if "results" in s:      # a mark on each ticked item that rolls up into its element (exam_split.py)
            r = s["results"]
            if s.get("kind") != "checklist" or not (s.get("in") or s["id"] in _unlesses(claim) or "undoes" in s):
                bad("results belong to a checklist step that has `in`, or one that is a balance's `unless` or `undoes` another")
            if not isinstance(r, dict) or set(r) - {"met", "not", "split"} or not {"met", "not"} <= set(r):
                bad("a step's results is {met: <label>, not: <label>, split?: <label>}")
            for k in r:
                text(r[k], f"results.{k}", 60)
        if "undoes" in s:       # a checklist that cancels the exceptions of an `unless` list (exam_chain.py)
            u = next((x for x in steps if isinstance(x, dict) and x.get("id") == s["undoes"]), None)
            if s.get("kind") != "checklist" or u is None or u is s or not s["undoes"] in _unlesses(claim):
                bad("a step's undoes names a checklist step that is some balance's sets.unless (and the step is a checklist itself)")
        if "alt" in s:          # a third conclusion that counts as Met, e.g. "Contractor, but still liable" (exam_chain.py)
            a = s["alt"]
            if not isinstance(a, dict) or set(a) - {"label", "met"} or a.get("met") is not True or s.get("kind", "text") != "text" or s.get("gate") is False:
                bad("a step's alt is {label: <text>, met: true} on a step that has a Met / Not met")
            text(a.get("label"), "alt.label", 60)
        if "gate" in s and not isinstance(s["gate"], bool):
            bad("a step's gate is true or false")
        items = s.get("items")
        if s.get("kind") == "checklist":
            if not (isinstance(items, list) and 1 <= len(items) <= MAX_ITEMS):
                bad(f"a checklist step has 1-{MAX_ITEMS} items [{{label, chips?}}]")
            for it in items:
                if not isinstance(it, dict) or set(it) - {"label", "chips", "when"}:
                    bad("a checklist item is {label, chips?, when?}")
                if "when" in it:
                    _when(claim, it["when"], bad)
                text(it.get("label"), "an item's label", 400)
                chips(it.get("chips"), "an item's chips")
            if len({it["label"].strip() for it in items}) != len(items):
                bad("a checklist repeats an item")
        elif items is not None:
            bad("items belong to a step of kind 'checklist'")
    for b in bals or []:
        if not isinstance(b, dict):
            bad("a balance is {id?, at?, sets?, with?, left, right, factors, title?, override?}")
        if "id" in b and (not isinstance(b["id"], str) or not _ID.match(b["id"])):
            bad("a balance's id is 1-60 letters, digits, . _ or -")
        exam_balance.check({"card": claim.get("card"), "balance": {k: v for k, v in b.items() if k not in _EXTRA}})
    all_b = balances(claim)
    by_step = {s["id"]: s for s in steps}
    own = [s["id"] for s in steps] + [b["id"] for b in all_b]
    if len(set(own)) != len(own):
        bad("every step and balance needs its own id")
    given = claim.get("elements")
    chip_ids = set(given or []) | set(claim.get("screens") or [])
    if set(own) & chip_ids:
        bad(f"a step or balance id repeats an element id: {sorted(set(own) & chip_ids)}")
    inside = {x["id"] for x in steps if x.get("in")}
    after = {}
    for x in steps + all_b:
        at = x.get("at", "end")
        if at in ("start", "end"):
            continue
        if not isinstance(at, str) or not at.startswith("after:") or not at[6:]:
            bad("at is 'start', 'end' or 'after:<id>'")
        ref = at[6:]
        if ref in inside:
            bad(f"at: {at!r} names a step placed inside an element")
        if given is not None and ref not in own and ref not in chip_ids:
            bad(f"at: {at!r} names no step, balance or element of this claim")
        after[x["id"]] = ref
    for k in after:
        seen, x = set(), k
        while x in after:
            if x in seen:
                bad(f"at: {k!r} is placed after itself (a circle of 'after:')")
            seen.add(x)
            x = after[x]
    unless = {b["sets"].get("unless") for b in all_b if isinstance(b.get("sets"), dict)}
    taken = set()
    for b in all_b:
        st = b.get("sets")
        if st is None:
            continue
        if not isinstance(st, dict) or set(st) - {"step", "met", "unless"} or st.get("met") not in exam_balance.SIDES or not isinstance(st.get("step"), str):
            bad("sets is {step: <step or element id>, met: 'left'|'right', unless?: <checklist step id>}")
        t = st["step"]
        if t in by_step:
            if not by_step[t].get("gate", t not in unless and "undoes" not in by_step[t]):
                bad(f"sets: step {t!r} has no Met / Not met (gate: false)")
        elif t in own or (given is not None and t not in given):
            bad(f"sets: {t!r} is no gate step or element of this claim")
        if t in taken:
            bad(f"two balances set {t!r}")
        taken.add(t)
        u = st.get("unless")
        if u is not None and (u == t or u not in by_step or by_step[u].get("kind") != "checklist"):
            bad("sets.unless names another step of kind 'checklist'")
    if given is not None and any("with" in x for x in steps + all_b):
        frames(claim, claim.get("screens") or [], given)


def frames(claim: dict, screens: list, elements: list) -> list:
    """[[first, last, anchor]] order positions of each frame (`with`), after checking that every framed item stands right next to its anchor."""
    from .brief import BriefError
    all_b = balances(claim)
    mem = [(("f", x["id"]), x["with"]) for x in claim.get("steps") or [] if "with" in x] + [(("b", x["id"]), x["with"]) for x in all_b if "with" in x]
    if not mem:
        return []
    where = f"exam.claims {claim.get('card')}"
    steps = {x["id"]: x for x in claim.get("steps") or []}
    chips = list(screens) + list(elements)
    order = _order(claim, screens, elements, 0)
    pos = {(k, i): n for n, (k, i) in enumerate(order)}
    by_anchor: dict = {}
    for key, ref in mem:
        if not isinstance(ref, str) or not ref:
            raise BriefError(f"{where}: with is an element chip id or a step id")
        if ref in chips:
            a = ("s", chips.index(ref))
        elif ref in steps and not steps[ref].get("in"):
            a = ("f", ref)
        elif ref in {b["id"] for b in all_b}:
            a = ("b", ref)
        else:
            raise BriefError(f"{where}: with names {ref!r}, which is no element, step or balance of this claim")
        if a == key:
            raise BriefError(f"{where}: {key[1]!r} is placed with itself")
        by_anchor.setdefault(a, []).append(key)
    framed = {k for ks in by_anchor.values() for k in ks}
    out = []
    for a, ks in by_anchor.items():
        if a in framed:
            raise BriefError(f"{where}: {a[1]!r} is framed with another item and cannot also hold a frame")
        ps = sorted(pos[k] for k in ks + [a])
        if ps[-1] - ps[0] + 1 != len(ps):
            raise BriefError(f"{where}: items with {a[1]!r} must stand directly before or after it in the page order (use `at` to place them next to it); "
                             f"they are at positions {ps}")
        out.append([ps[0], ps[-1], pos[a]])
    return sorted(out)


def _order(claim: dict, screens: list, elements: list, ndefs: int) -> list:
    """[["s", stage index] | ["f", step id] | ["b", balance id]] in the order the page shows them."""
    steps, bals = claim.get("steps") or [], balances(claim)
    tail = not used(claim)
    items = [("f", s) for s in steps if not s.get("in")] + [("b", b) for b in bals]
    known = {x["id"] for _, x in items} | set(screens) | set(elements)
    at: dict = {}
    for kind, x in items:
        a = x.get("at", "end")
        if a.startswith("after:"):
            a = a if a[6:] in known else "end"
        at.setdefault(a, []).append((kind, x["id"]))
    out: list = []

    def follow(ref):
        for kind, i in at.get("after:" + ref, []):
            out.append([kind, i])
            follow(i)

    def place(key):
        for kind, i in at.get(key, []):
            out.append([kind, i])
            follow(i)

    chips = screens + elements
    for n, e in enumerate(screens):
        out.append(["s", n])
        follow(e)
    place("start")
    for n, e in enumerate(elements, len(screens)):
        out.append(["s", n])
        follow(e)
    if not tail:
        place("end")
    out += [["s", len(chips) + n] for n in range(ndefs)]
    if tail:          # a claim with only the single `balance`: under everything, where it has always been
        place("end")
    return out


def data(claim: dict, by: dict, screens: list, elements: list, ndefs: int) -> dict:
    """What the page's table carries for a claim, on a page that has gates anywhere: "or" the order, "fs" the steps, "bs" the balances."""
    if not (used(claim) or claim.get("balance")):
        return {}
    order = _order(claim, screens, elements, ndefs)
    pos = {(k, i): n for n, (k, i) in enumerate(order)}
    unless = {b["sets"].get("unless") for b in balances(claim) if b.get("sets")}
    fs = []
    for s in claim.get("steps") or []:
        d = {"i": s["id"], "t": s["title"].strip(), "g": 1 if s.get("gate", s["id"] not in unless and "undoes" not in s) else 0}
        if (s.get("hint") or "").strip():
            d["h"] = s["hint"].strip()
        if s.get("chips"):
            d["ch"] = list(s["chips"])
        if s.get("in"):
            d["in"] = s["in"]
        if s.get("alt"):
            d["alt"] = s["alt"]["label"].strip()
        if s.get("undoes"):
            d["un"] = s["undoes"]
        if s.get("results"):
            r = s["results"]
            d["cr" if not s.get("in") else "rs"] = {"l": r["met"].strip(), "n": r["not"].strip(), "x": (r.get("split") or "Depends").strip() or "Depends"}
        if s.get("kind") == "checklist":
            d["it"] = [{"t": it["label"].strip(), **({"ch": list(it["chips"])} if it.get("chips") else {}),
                        **({"w": {"e": it["when"]["element"], "o": it["when"]["option"] if isinstance(it["when"]["option"], list) else [it["when"]["option"]]}} if it.get("when") else {})}
                       for it in s["items"]]
        fs.append(d)
    bs = []
    for b in sorted(balances(claim), key=lambda b: pos[("b", b["id"])]):
        d = {**exam_balance.data(b, by), "i": b["id"], "n": len(bs), "pos": pos[("b", b["id"])]}
        if b["id"] == "bal":
            d["old"] = 1          # saved work from the single-balance page moves in here
        if not used(claim):
            d["tail"] = 1
        if b.get("sets"):
            st = b["sets"]
            d["set"] = {"s": st["step"], "m": st["met"][0], **({"u": st["unless"]} if st.get("unless") else {})}
        bs.append(d)
    fr = frames(claim, screens, elements)
    return {"or": order, **({"fs": fs} if fs else {}), **({"bs": bs} if bs else {}), **({"fr": fr} if fr else {})}


# Saved with the claim: fs {step id: {t: text, mo: 'l'|'n', note, on: [ticked items], ck}}, bx {balance id: {bf, bn, bo, bc}}.
_JS = r"""function gCL(c){ return CL[c.c] || {}; }
  function gFS(c){ return gCL(c).fs || []; }
  function gBS(c){ return gCL(c).bs || []; }
  function gOrd(c){ return gCL(c).or || stages(c).map(function(s, i){ return ['s', i]; }); }
  function fsDef(c, id){ return gFS(c).filter(function(f){ return f.i === id; })[0] || null; }
  function bsDef(c, id){ return gBS(c).filter(function(b){ return b.i === id; })[0] || null; }
  function fsGet(c, id){ return (c.fs || {})[id] || {}; }
  function fsPut(c, id){ c.fs = c.fs || {}; return c.fs[id] || (c.fs[id] = {}); }
  // a balance's own saved work, read by the balancing test's code as if it were a claim
  function bview(c, B){ var all = c.bx || (c.bx = {}), s = all[B.i];
    if(!s){ s = all[B.i] = {}; if(B.old) ['bf', 'bn', 'bo', 'bc'].forEach(function(k){ if(c[k] != null){ s[k] = c[k]; delete c[k]; } }); }
    return new Proxy(s, {get:function(t, k){ return k === 'c' ? c.c : k === 'B' ? B : k === 'claim' ? c : t[k]; }}); }
  // the claim's gates in page order: its elements and the steps that are Met or Not met
  function gGates(c){ var st = stages(c), out = [];
    gOrd(c).forEach(function(o, pos){
      if(o[0] === 's'){ var s = st[o[1]]; if(s && s.k === 'e') out.push({id:s.s.e, t:s.s.t, pos:pos, i:o[1]}); }
      else if(o[0] === 'f'){ var f = fsDef(c, o[1]); if(f && f.g) out.push({id:f.i, t:f.t, pos:pos, f:f}); } });
    return out; }
  function balBy(c, id){ return gBS(c).filter(function(B){ return B.set && B.set.s === id; })[0] || null; }
  function gMine(c, g){ return g.f ? !!fsGet(c, g.id).mo : ndOf(c, g.i) || !!(c.mo || {})[g.i]; }
  function gOc(c, g){ return g.f ? fsOc(c, g.id) : outcome(c, g.i); }
  // what the balancing test makes of the gate it sets (null while it has no winner)
  // a test is never asked about while it is being worked out (Luke 2026-12-13: Respondeat Superior's two tests waited on each other
  // through a check inside an element and Exam went blank): a test reached again from inside itself counts as no winner yet
  var setBusy = [];
  function setOc(c, id){ var B = balBy(c, id); if(!B || setBusy.indexOf(B) >= 0) return null; setBusy.push(B);
    var x; try{ x = balRes(bview(c, B)); } finally { setBusy.pop(); } if(!x.win) return null;
    if(x.win === B.set.m) return {k:'l', set:'set by the balancing test'};
    var on = B.set.u ? fsGet(c, B.set.u).on || [] : [];
    if(on.length) return {k:'l', set:'an exception applies: ' + on.join('; ')};
    return {k:'n', set:'set by the balancing test'}; }
  function gSet(c, i){ var s = stages(c)[i]; return s && s.k === 'e' ? setOc(c, s.s.e) : null; }
  function fsOc(c, id){ var m = fsGet(c, id).mo; return m ? {k:m} : setOc(c, id) || {k:'open'}; }
  // the gates not met that leave a balance without a winner. A test that decides a gate looks only at the gates before it (and, of
  // those another test sets, only an earlier test's, so two tests never wait on each other); any other balance looks at them all.
  function gNo(v){ var c = v.claim, B = v.B; if(B.sb) return [];   // a part's balance (exam_subs.py) weighs its own part only
    return gGates(c).filter(function(g){
      if(B.set){ if(g.id === B.set.s || g.pos > B.pos) return false; var y = balBy(c, g.id); if(y && y.n >= B.n && !gMine(c, g)) return false; }
      return gOc(c, g).k === 'n'; }).map(function(g){ return g.t; }); }
  function gNoun(c){ return gFS(c).some(function(f){ return f.g; }) ? 'step' : 'element'; }
  function vstages(c){ var st = stages(c), out = [];
    gOrd(c).forEach(function(o){
      if(o[0] === 's'){ var s = st[o[1]]; if(s) out.push({k:s.k, s:s.s, i:o[1]}); }
      else if(o[0] === 'f'){ var f = fsDef(c, o[1]); if(f && f.g) out.push({k:'e', s:{t:f.t}, oc:fsOc(c, f.i)}); } });
    return out; }
  function gSub(d){ if(!d.or) return d.st.map(function(s){ return s.t; });
    var n = (d.sc || []).length, out = [];
    d.or.forEach(function(o){ if(o[0] === 's'){ var s = d.st[o[1] - n]; if(s) out.push(s.t); } else if(o[0] === 'f'){ (d.fs || []).forEach(function(f){ if(f.i === o[1] && f.g) out.push(f.t); }); } });
    return out; }
  var FSQ = {};
  function gQ(ids){ var q = []; (ids || []).forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) q.push([t, id]); }); return q; }
  function setNote(c, id, oc){
    if(oc && oc.set) return oc.set.charAt(0).toUpperCase() + oc.set.slice(1) + ' · tap an answer to overrule it';
    var s = balBy(c, id) && setOc(c, id);
    return s && oc && s.k !== oc.k ? 'Your answer · the balancing test says ' + (s.k === 'l' ? 'Met' : 'Not met') + ' (tap Open to follow it)' : ''; }
  function fsRedraw(id, key){ save(); keepDraw(); var t = body.querySelector('[data-fs="' + id + '"] [data-fk="' + key + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(e){} }
  // a ticked checklist item opens into P will argue | D will argue, its own cases and one notes box (saved in the step: it / id / if / in by item text, ck / dk by 'f:claim/step/item')
  function fsKey(c, f, it){ return 'f:' + c.c + '/' + f.i + '/' + it.t; }
  function fsSides(c, f, it){
    var key = fsKey(c, f, it), rd = function(){ return fsGet(c, f.i); }, wr = function(){ return fsPut(c, f.i); }, w = el('div', 'ex-ia');
    FSQ[key] = gQ(it.ch);
    w.appendChild(argBox({F: argFlds(rd, wr, {t:[null, 'it', it.t], d:[null, 'id', it.t], f:[null, 'if', it.t], p:[null, 'ck', key], q:[null, 'dk', key]}), ph: 'Your argument on ' + it.t + '…', lab: 'Your argument on ' + it.t, t: it.t, all: gQ(it.ch), own: c}));
    var nl = el('div', 'ex-who n', 'Notes');
    w.appendChild(nl);
    w.appendChild(txBox('ex-tx ex-in', '✎ notes…', (fsGet(c, f.i)['in'] || {})[it.t], 'Notes on ' + it.t, function(v){ var o = fsPut(c, f.i); o['in'] = o['in'] || {}; if(v) o['in'][it.t] = v; else delete o['in'][it.t]; }));
    return w; }
  // Copy outline / Print: under a ticked item, what each side argues, each side's cases, the notes
  function fsPlan(c, f, t, esc){
    var x = fsGet(c, f.i), key = 'f:' + c.c + '/' + f.i + '/' + t, g = function(k){ return (x[k] || {})[t]; }, pt = (g('it') || '').trim(), nt = (g('in') || '').trim();
    var ck = (x.ck || {})[key] || [], L = [], H = '', ap = argPlan(c, pt, ck, g('id'), g('if'), (x.dk || {})[key], '         ', esc);
    if(ap){ L = ap.L; H = ap.H; }
    else { if(pt){ L.push('         ' + pt.replace(/\s*\n\s*/g, '\n         ')); H += '<div class="xnote">' + esc(pt).replace(/\n/g, '<br>') + '</div>'; }
      var cs = argNames(c, ck, 'p'); if(cs.length){ L.push('         Cases and Restatements: ' + cs.join('; ')); H += '<div class="xnote"><i>Cases and Restatements: ' + esc(cs.join('; ')) + '</i></div>'; } }
    if(nt){ L.push('         Notes: ' + nt.replace(/\s*\n\s*/g, '\n               ')); H += '<div class="xnote"><b>Notes:</b> ' + esc(nt).replace(/\n/g, '<br>') + '</div>'; }
    return L.length ? {L:L, H:H} : null; }
  function fsEl(c, f){
    var x = fsGet(c, f.i), oc = f.g ? fsOc(c, f.i) : null;
    var sec = el('div', 'ex-stage ex-free ' + (!f.g ? 'ex-notes' : decided(oc) ? 'done' : 'todo')); sec.setAttribute('data-fs', f.i); sec.appendChild(el('span', 'ex-dot'));
    var sh = el('div', 'ex-sh'); sh.appendChild(el('span', '', f.t)); sh.appendChild(el('span', 'ex-k', f.g ? '· must be met' : f.it ? '· tick any that apply' : '· notes')); sec.appendChild(sh);
    if(f.h) sec.appendChild(el('div', 'ex-hint', f.h));
    if(f.it){
      var ul = el('ul', 'ex-checks');
      f.it.forEach(function(it, j){
        var on = (x.on || []).indexOf(it.t) >= 0, li = el('li', on ? 'on' : ''), lb = el('label'), ck = el('input'); ck.type = 'checkbox'; ck.checked = on; ck.setAttribute('data-fk', 'i' + j);
        ck.onchange = function(){ var s = fsPut(c, f.i), a = (s.on || []).filter(function(t){ return t !== it.t; }); if(ck.checked) a.push(it.t); if(a.length) s.on = a; else delete s.on; fsRedraw(f.i, 'i' + j); };
        lb.appendChild(ck); lb.appendChild(el('span', '', it.t)); li.appendChild(lb);
        var r = on ? null : chipsEl(gQ(it.ch)); if(r){ [].forEach.call(r.children, function(chip){ var k = chip.getAttribute('data-k'); if(!k || k.indexOf('char:') === 0) return;   // the counter follows the case onto checklist lines
          var u = reuseOf(c, k); if(!u.first) return; var w = 'Used above in ' + label(u.first), bb = el('i', 'ex-ck ' + (on ? 'ru' : 'ruf'), on ? String(u.n) : '');
          bb.title = chip.title = w; chip.insertBefore(bb, chip.firstChild); }); li.appendChild(r); } if(on) li.appendChild(fsSides(c, f, it)); ul.appendChild(li); });
      sec.appendChild(ul);
    } else if(f.g){ var key = 'f:' + c.c + '/' + f.i; FSQ[key] = gQ(f.ch);   // an analysis box: P's and D's columns, one case list
      sec.appendChild(argBox({F: argFlds(function(){ return fsGet(c, f.i); }, function(){ return fsPut(c, f.i); }, {t:['t'], d:['dt'], f:['df'], p:[null, 'ck', key], q:[null, 'dk', key]}), ph: 'Your analysis of ' + f.t + '…', lab: f.t, t: f.t, all: gQ(f.ch), own: c, hdr: sh})); }
    else { sec.appendChild(txBox('ex-tx', 'Your notes…', x.t, f.t, function(v){ var s = fsPut(c, f.i); if(v) s.t = v; else delete s.t; }));
      if(f.ch){ var key = 'f:' + c.c + '/' + f.i; FSQ[key] = gQ(f.ch); sec.appendChild(ccBlock(argFlds(function(){ return fsGet(c, f.i); }, function(){ return fsPut(c, f.i); }, {t:['t'], d:['dt'], f:['df'], p:[null, 'ck', key], q:[null, 'dk', key]}), gQ(f.ch), c)); } }
    if(f.g){
      var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));
      var cw = el('span', 'ex-cw'); cw.setAttribute('role', 'group'); cw.setAttribute('aria-label', 'Conclusion on ' + f.t);
      [['', 'Open'], ['l', 'Met'], ['n', 'Not met']].forEach(function(q){ var on = (oc.k === 'open' ? '' : oc.k) === q[0];
        var b = el('button', 'ex-ln' + (on ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('data-fk', 'm' + q[0]);
        b.onclick = function(){ var s = fsPut(c, f.i); if(q[0]) s.mo = q[0]; else delete s.mo; fsRedraw(f.i, 'm' + q[0]); }; cw.appendChild(b); });
      ecv.appendChild(cw);
      var sn = setNote(c, f.i, oc); if(sn) ecv.appendChild(el('div', 'ex-setby', sn));
      var ef = el('textarea', 'ex-note ex-en'); ef.rows = 1; ef.placeholder = '✎ note'; ef.value = x.note || ''; ef.setAttribute('aria-label', 'Note on the conclusion for ' + f.t);
      ef.oninput = function(){ var s = fsPut(c, f.i); if(ef.value) s.note = ef.value; else delete s.note; save(); grow(ef); };
      ef.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); ef.blur(); } }; setTimeout(function(){ grow(ef); }, 0);
      ec.appendChild(ecv); ec.appendChild(ef); sec.appendChild(ec);
    }
    return sec;
  }
  // "Decides “Servant”: Servant side = Met"
  function setsEl(v){
    var B = v.B, c = v.claim; if(!B.set) return null;
    var g = gGates(c).filter(function(g){ return g.id === B.set.s; })[0]; if(!g) return null;
    var oc = gOc(c, g), u = B.set.u && fsDef(c, B.set.u), w = el('div', 'ex-sets');
    w.appendChild(el('span', '', 'Decides “' + g.t + '”: ' + balName(B, B.set.m) + ' means Met' + (u ? ', and so does any item ticked in “' + u.t + '”' : '')));
    w.appendChild(el('b', 'k-' + oc.k, oc.k === 'l' || oc.k === 'nd' ? 'Met' : oc.k === 'n' ? 'Not met' : oc.k === 's' ? 'Not at issue' : oc.k === 'j' ? 'Jury' : 'Open'));
    return w;
  }
  // the page's stages put in the claim's order, with its steps and balances between them
  function gOrder(c, cols){
    if(!gCL(c).or) return; var kids = [].slice.call(cols.children);
    gOrd(c).forEach(function(o){
      if(o[0] === 's'){ if(kids[o[1]]) cols.appendChild(kids[o[1]]); }
      else if(o[0] === 'f'){ var f = fsDef(c, o[1]); if(f) cols.appendChild(fsEl(c, f)); }
      else { var B = bsDef(c, o[1]); if(B && !B.tail) cols.appendChild(balEl(bview(c, B))); } });
  }
  function gTail(c){ gBS(c).forEach(function(B){ if(B.tail) body.appendChild(balEl(bview(c, B))); }); }
  function gShow(sel){ var s = body.querySelector(sel); if(!s) return; body.scrollTop += s.getBoundingClientRect().top - body.getBoundingClientRect().top - 12;
    var cs = s.parentNode; if(cs && cs.classList.contains('ex-cols') && cs.scrollWidth > cs.clientWidth) cs.scrollLeft = s.offsetLeft - cs.offsetLeft - 2; }
  function gTally(c, ty){
    if(!gCL(c).or) return; var kids = [].slice.call(ty.children), st = stages(c);
    gOrd(c).forEach(function(o){
      if(o[0] === 's'){ var t = kids[o[1]]; if(!t) return; var oc = outcome(c, o[1]);
        if(oc.set){ t.classList.remove('todo', 'dec', 'l', 'n'); t.classList.add(oc.k); t.textContent = st[o[1]].s.t + (oc.k === 'l' ? ' ✓' : ' ✗'); t.title = oc.set; }
        ty.appendChild(t); }
      else if(o[0] === 'f'){ var f = fsDef(c, o[1]); if(!f || !f.g) return; var k = fsOc(c, f.i).k;
        var p = el('button', k === 'open' ? 'todo' : k, f.t + (k === 'l' ? ' ✓' : k === 'n' ? ' ✗' : '')); p.type = 'button'; p.onclick = function(){ gShow('[data-fs="' + f.i + '"]'); }; ty.appendChild(p); }
      else { var B = bsDef(c, o[1]); if(!B) return; var x = balRes(bview(c, B)), w = x.win;
        var q = el('button', 'bal ' + (w || x.no ? 'dec' : 'todo'), B.t + (x.no ? ': No liability' : w ? ': ' + balName(B, w) : '')); q.type = 'button'; q.onclick = function(){ gShow('.ex-bal[data-bal="' + B.i + '"]'); }; ty.appendChild(q); } });
  }
  // the bubble: every gate counts; a balance counts only when it decides no gate of its own
  function gProg(c){ var n = 0, t = 0;
    gFS(c).forEach(function(f){ if(!f.g) return; t++; if(decided(fsOc(c, f.i))) n++; });
    gBS(c).forEach(function(B){ if(B.set) return; t++; var x = balRes(bview(c, B)); if(x.win || x.no) n++; });
    return {n:n, t:t}; }
  function gBalLines(c, cv){ gBS(c).forEach(function(B){ var v = bview(c, B), x = balRes(v); cv.appendChild(el('div', 'ex-balv', B.t + ': ' + (x.no ? '' : (x.win ? balName(B, x.win) : 'open') + '. ') + balLine(v))); }); }
  // Copy outline / Print: what stands before stage i (i < 0: what follows the last stage), in the page's order
  function gOut(c, i, L, H, esc){
    if(!gCL(c).or) return; var run = [], want = null, sx = {}, sh2 = {};
    gOrd(c).forEach(function(o){ if(want) return; if(o[0] === 's'){ if(o[1] === i) want = run; run = []; } else run.push(o); });
    (i < 0 ? run : want || []).forEach(function(o){
      if(o[0] === 'b'){ var B = bsDef(c, o[1]); if(B){ balOut(bview(c, B), L, H, esc); var g = B.set && gGates(c).filter(function(g){ return g.id === B.set.s; })[0]; if(g) L.push('      Decides: ' + g.t); } return; }
      var f = fsDef(c, o[1]); if(!f) return; var x = fsGet(c, f.i), oc = f.g ? fsOc(c, f.i) : null;
      var concl = !f.g ? '' : oc.k === 'l' ? 'Met' : oc.k === 'n' ? 'Not met' : 'Open'; if(oc && oc.set) concl += ' (' + oc.set + ')';
      var tx = (x.t || '').trim(), on = x.on || [], note = (x.note || '').trim(), cites = [];
      var ck = (x.ck || {})['f:' + c.c + '/' + f.i] || [];
      ck.forEach(function(k){ var j = k.indexOf(':'), nm = chipName([k.slice(0, j), k.slice(j + 1)]), sa = seeAbove(c, k); if(nm) cites.push(nm + (sa ? ' \u2014 ' + sa : '')); });
      var fk = 'f:' + c.c + '/' + f.i, ap = f.g && !f.it ? argPlan(c, tx, ck, x.dt, x.df, (x.dk || {})[fk], '      ', esc) : null;
      L.push('   ' + f.t + (f.g ? ' — ' + concl : ''));
      if(ap) ap.L.forEach(function(l){ L.push(l); }); else if(tx) L.push('      ' + tx.replace(/\s*\n\s*/g, '\n      '));
      if(f.it){ on.forEach(function(t){ var it = f.it.filter(function(y){ return y.t === t; })[0], sa = [];
        if(it) gQ(it.ch).forEach(function(q){ var k = q[0] + ':' + q[1], s2 = q[0] !== 'char' && seeAbove(c, k); if(s2) sa.push(chipName(q) + ': ' + s2); });
        sx[t] = sa.length ? ' (' + sa.join('; ') + ')' : ''; L.push('      [x] ' + t + sx[t]); var p2 = fsPlan(c, f, t, esc); sh2[t] = p2 ? p2.H : ''; if(p2) p2.L.forEach(function(l){ L.push(l); }); }); if(!on.length) L.push('      None ticked'); }
      if(cites.length && !ap) L.push('      Authorities: ' + cites.join('; '));
      if(note) L.push('      Note: ' + note.replace(/\s*\n\s*/g, '\n            '));
      H.push('<section class="xel xfs' + (oc && oc.k === 'l' ? ' xl' : oc && oc.k === 'n' ? ' xn' : '') + '"><h3>' + esc(f.t) + (concl ? '<span class="xres">' + esc(concl) + '</span>' : '') + '</h3>'
        + (ap ? ap.H : tx ? '<div class="xx">' + esc(tx).replace(/\n/g, '<br>') + '</div>' : '')
        + (f.it ? '<ul class="xbl">' + (on.length ? on.map(function(t){ return '<li>☑ ' + esc(t) + (sx[t] ? ' <i>' + esc(sx[t]) + '</i>' : '') + (sh2[t] || '') + '</li>'; }).join('') : '<li>None ticked</li>') + '</ul>' : '')
        + (cites.length && !ap ? '<div class="xnote">Authorities: ' + esc(cites.join('; ')) + '</div>' : '')
        + (note ? '<div class="xnote">' + esc(note).replace(/\n/g, '<br>') + '</div>' : '') + '</section>');
    });
  }
  """

PATCHES = [
    # an element a test decides, until the reader answers it
    ("if(TXT){ var m = (c.mo || {})[i]; return", "if(TXT){ var m = (c.mo || {})[i]; if(!m){ var so = gSet(c, i); if(so) return so; } return"),
    ("if(!o){ var pend", "if(!o){ var so2 = gSet(c, i); if(so2) return so2; var pend"),
    ("return oc.k === 'nd' ? 'Not in dispute (met)'", "if(oc.set) return (oc.k === 'l' ? 'Met' : 'Not met') + ' (' + oc.set + ')';\n    return oc.k === 'nd' ? 'Not in dispute (met)'"),
    ("var on = ((c.mo || {})[i] || '') === x[0] || (!x[0] && !(c.mo || {})[i]);", "var on = (oc.set ? oc.k : (c.mo || {})[i] || '') === x[0];"),
    ("ecv.appendChild(cw); }", "ecv.appendChild(cw); var sn = isD ? '' : setNote(c, s.s.e, oc); if(sn) ecv.appendChild(el('div', 'ex-setby', sn)); }"),
    ("var st = stages(c)[i], q = [], seen = {}; if(!st) return q;", "if(typeof i === 'string') return FSQ[i] || [];\n    var st = stages(c)[i], q = [], seen = {}; if(!st) return q;"),
    # the conclusion's element list: every gate and balance, in the page's order
    ("function topRows(c){ return stages(c)", "function topRows(c){ if(!gCL(c).or) return topRows0(c); var base = topRows0(c), out = [];\n"
     "    gOrd(c).forEach(function(o){\n"
     "      if(o[0] === 's'){ if(base[o[1]]) out.push(base[o[1]]); }\n"
     "      else if(o[0] === 'f'){ var f = fsDef(c, o[1]); if(!f || !f.g) return; var oc = fsOc(c, f.i); out.push({t:f.t, k:oc.k, x:oc.k === 'l' ? 'Met' : oc.k === 'n' ? 'Not met' : 'Open', go:function(){ gShow('[data-fs=\"' + f.i + '\"]'); }}); }\n"
     "      else { var B = bsDef(c, o[1]); if(!B) return; var x = balRes(bview(c, B)); out.push({t:B.t, k:x.win ? 'l' : x.no ? 'n' : 'open', x:x.no ? 'No liability' : x.win ? balName(B, x.win) : 'Open', go:function(){ gShow('.ex-bal[data-bal=\"' + B.i + '\"]'); }}); } });\n"
     "    return out; }\n  function topRows0(c){ return stages(c)"),
    # the conclusion: every gate, in the page's order
    ("var st = stages(c), fail = [], open = [], gap = [], bars = [], jury = [], keeps = [], skip = [], nd = [];",
     "var st = vstages(c), fail = [], open = [], gap = [], bars = [], jury = [], keeps = [], skip = [], nd = [];"),
    ("var oc = outcome(c, i), o = oc.o, t = s.s.t;", "var oc = s.oc || outcome(c, s.i), o = oc.o, t = s.s.t;"),
    ("return PRO + ': every element ", "return PRO + ': every ' + gNoun(c) + ' "),
    ("cv.appendChild(document.createTextNode(verdict(c)));", "cv.appendChild(document.createTextNode(verdict(c))); gBalLines(c, cv);"),
    # the bubble, the tally, the columns, the claim picker
    ("return {n:n, t:st.length, ok:st.length > 0 && n === st.length}; }", "var gp = gProg(c), t = st.length + gp.t; n += gp.n; return {n:n, t:t, ok:t > 0 && n === t}; }"),
    ("ty.appendChild(t); });\n      body.appendChild(ty);", "ty.appendChild(t); });\n      gTally(c, ty);\n      body.appendChild(ty);"),
    ("body.appendChild(cols);", "gOrder(c, cols); body.appendChild(cols); gTail(c);"),
    ("d.st.map(function(s){ return s.t; })", "gSub(d)"),
    ("if(!a && !TXT){", "if(!a && !TXT && st.length){"),
    # Copy outline / Print
    ("if(TXT){ txOut(c, s, i); return; }", "gOut(c, i, L, H, esc); if(TXT){ txOut(c, s, i); return; }"),
    ("var v = verdict(c);", "gOut(c, -1, L, H, esc); var v = verdict(c);"),
]

# the balancing test's own code, told which of the claim's balances it is working on
BAL_PATCHES = [
    ("function bal(c){ return (CL[c.c] || {}).bl || null; }", "function bal(c){ return c.B || null; }"),
    ("var no = stages(c).filter(function(s, i){ return s.k === 'e' && outcome(c, i).k === 'n'; }).map(function(s){ return s.s.t; });", "var no = gNo(c);"),
    ("function balSet(key){ save(); keepDraw(); var t = body.querySelector('.ex-bal [data-bk=\"' + key + '\"]');",
     "function balSet(key){ var a = document.activeElement && document.activeElement.closest && document.activeElement.closest('.ex-bal'), w = a ? '.ex-bal[data-bal=\"' + a.getAttribute('data-bal') + '\"] ' : '.ex-bal '; save(); keepDraw(); var t = body.querySelector(w + '[data-bk=\"' + key + '\"]');"),
    ("sec.setAttribute('aria-label', B.t);", "sec.setAttribute('aria-label', B.t); sec.setAttribute('data-bal', B.i);"),
    ("sec.appendChild(two);\n", "sec.appendChild(two);\n    var se = setsEl(c); if(se) sec.appendChild(se);\n"),
]

CSS = """
.ex-hint{margin:2px 0 7px;font-size:12.5px;line-height:1.4;color:var(--muted);white-space:pre-line;}
#alto-exam .ex-stage.ex-notes>.ex-dot{background:transparent;border-style:dashed;}
html.ex-full:not(.mobile) #alto-exam .ex-cols>.ex-stage.ex-notes{border-style:dashed;background:transparent;}
.ex-checks .ex-ck{cursor:default;} .ex-checks .ex-ck.ru{background:currentColor;-webkit-text-fill-color:#fff;}
.ex-checks{list-style:none;margin:4px 0 8px;padding:0;display:flex;flex-direction:column;gap:6px;}
.ex-checks li{border:1px solid var(--border);border-radius:10px;padding:8px 10px;}
.ex-checks li.on{border-color:var(--exc,var(--text));background:color-mix(in srgb,var(--exc,var(--text)) 10%,transparent);}
.ex-checks label{display:flex;gap:9px;align-items:flex-start;font-size:13.5px;line-height:1.35;cursor:pointer;}
.ex-checks input{margin:2px 0 0;width:15px;height:15px;flex:none;accent-color:var(--exc,var(--text));}
.ex-checks .ex-chips{margin:6px 0 0 24px;}
.ex-checks .ex-ia{margin:8px 0 2px 24px;} .ex-checks .ex-ia .ex-who.n{margin:10px 0 3px;font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);}
html.mobile .ex-checks .ex-ia{margin-left:0;}
.ex-setby{flex:1 0 100%;font-size:12px;line-height:1.35;color:var(--muted);}
.ex-sets{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:10px 0 0;font-size:12px;line-height:1.35;color:var(--muted);}
.ex-sets b{flex:none;padding:2px 9px;border:1px solid var(--border);border-radius:999px;color:var(--text);}
.ex-sets b.k-l,.ex-sets b.k-nd{border-color:#2e8b57;color:#2e8b57;} .ex-sets b.k-n{border-color:#c0392b;color:#c0392b;}
html.dark .ex-sets b.k-l,html.dark .ex-sets b.k-nd{color:#6fd79c;} html.dark .ex-sets b.k-n{color:#ff8a7a;}
html.ex-full:not(.mobile) #alto-exam .ex-cols>.ex-bal{flex:1.5 0 460px;min-width:0;margin:0;box-sizing:border-box;scroll-snap-align:start;}
html.mobile .ex-checks li{padding:11px 12px;}
html.alto-retro :is(.ex-checks li,.ex-sets b){border-radius:0 !important;}
#alto-exam-print .xel.xfs .xx{margin:2px 0;}
"""

# Items that wait on a subsection gate answer (exam_subs.py): applied only on a page where some item has a `when`.
WHEN_JS = r"""function wOk(c, it){ return !it.w || it.w.o.indexOf(((c.sb || {})[it.w.e] || {}).g) >= 0; }
  function wOkT(c, f, t){ var it = (f.it || []).filter(function(y){ return y.t === t; })[0]; return !it || wOk(c, it); }
  function gMode(c, f){ return f.it && f.it.some(function(y){ return y.w; }); }
  """
WHEN_PATCHES = [
    ("function fsEl(c, f){", WHEN_JS + "function fsEl(c, f){"),
    ("f.it.forEach(function(it, j){\n        var on = (x.on || []).indexOf(it.t) >= 0, li = el('li', on ? 'on' : '')",
     "f.it.forEach(function(it, j){ if(!wOk(c, it)) return;\n        var on = (x.on || []).indexOf(it.t) >= 0, li = el('li', (on ? 'on' : '') + (it.w ? ' ex-when' : ''))"),
    ("var tx = (x.t || '').trim(), on = x.on || [], note", "var tx = (x.t || '').trim(), on = (x.on || []).filter(function(t){ return wOkT(c, f, t); }), note"),
]
WHEN_CSS = """
.ex-checks li.ex-when{border-color:var(--exc,var(--text));background:color-mix(in srgb,var(--exc,var(--text)) 14%,transparent);box-shadow:0 0 0 3px color-mix(in srgb,var(--exc,var(--text)) 28%,transparent);font-weight:600;}
"""

# Frames (`with`): applied only on a page where some claim has one.
FRAME_JS = r"""var GF = null;
  function gFt(c, p){ var o = gOrd(c)[p]; if(!o) return ''; if(o[0] === 's'){ var s = stages(c)[o[1]]; return s ? s.s.t : ''; }
    if(o[0] === 'f'){ var f = fsDef(c, o[1]); return f ? f.t : ''; } var B = bsDef(c, o[1]); return B ? B.t : ''; }
  // one outlined frame round the anchor and the items placed with it; nothing moves (they are already side by side)
  function gFrames(c, cols){ var fr = gCL(c).fr; if(!fr) return; var kids = [].slice.call(cols.children); if(kids.length !== gOrd(c).length) return;
    fr.forEach(function(r){ var inner = kids.slice(r[0], r[1] + 1), t = gFt(c, r[2]), w = el('div', 'ex-frame'), l = el('div', 'ex-frame-l', t), wd = 0;
      w.setAttribute('role', 'group'); w.setAttribute('aria-label', t); w.setAttribute('data-frame', t);
      var col = kids[r[2]] && kids[r[2]].style && kids[r[2]].style.getPropertyValue('--ecol'); if(col) w.style.setProperty('--fcol', col);
      l.style.gridColumn = '1 / span ' + inner.length; cols.insertBefore(w, inner[0]); w.appendChild(l);
      inner.forEach(function(k){ wd += k.classList.contains('ex-bal') ? 480 : 340; w.appendChild(k); });
      w.style.setProperty('--fb', (wd + 14 * (inner.length - 1) + 22) + 'px'); w.style.setProperty('--fw', String(inner.length)); }); }
  // Copy outline / Print: the framed items sit indented under the anchor's heading
  function gFpos(c, o){ var r = -1; gOrd(c).forEach(function(q, n){ if(q[0] === o[0] && q[1] === o[1]) r = n; }); return r; }
  function gFopen(c, r, L, H, esc){ var t = gFt(c, r[2]); L.push('   ▸ ' + t); H.push('<div class="xframe"><div class="xfl">' + esc(t) + '</div>'); GF = L.length; }
  function gFclose(L, H){ if(GF === null) return; for(var k = GF; k < L.length; k++) L[k] = '   ' + String(L[k]).replace(/\n/g, '\n   '); GF = null; H.push('</div>'); }
  function gFo(c, o, after, L, H, esc){ var fr = gCL(c).fr; if(!fr) return; var p = gFpos(c, o);
    fr.forEach(function(r){ if(!after && r[0] === p) gFopen(c, r, L, H, esc); if(after && r[1] === p) gFclose(L, H); }); }
  function gFs(c, i, rn, L, H){ var fr = gCL(c).fr; if(!fr || GF === null) return; var prev = (i < 0 ? gOrd(c).length : gFpos(c, ['s', i])) - 1 - rn.length;
    fr.forEach(function(r){ if(r[1] === prev) gFclose(L, H); }); }
  function gFe(c, i, L, H, esc){ var fr = gCL(c).fr; if(!fr || i < 0) return; var P = gFpos(c, ['s', i]); fr.forEach(function(r){ if(r[0] === P) gFopen(c, r, L, H, esc); }); }
  """
FRAME_PATCHES = [
    ("function gOrder(c, cols){\n", "function gOrder(c, cols){ gOrder0(c, cols); gFrames(c, cols); }\n  function gOrder0(c, cols){\n"),
    ("function gShow(sel){", FRAME_JS + "function gShow(sel){"),
    ("var cs = s.parentNode; if(cs && cs.classList.contains('ex-cols') && cs.scrollWidth", "var cs = s.closest('.ex-cols'); if(cs && cs.scrollWidth"),
    ("    (i < 0 ? run : want || []).forEach(function(o){\n      if(o[0] === 'b'){",
     "    var rn = i < 0 ? run : want || []; gFs(c, i, rn, L, H);\n    rn.forEach(function(o){ gFo(c, o, 0, L, H, esc); gOne(o); gFo(c, o, 1, L, H, esc); });\n    gFe(c, i, L, H, esc);\n    function gOne(o){\n      if(o[0] === 'b'){"),
    ("+ (note ? '<div class=\"xnote\">' + esc(note).replace(/\\n/g, '<br>') + '</div>' : '') + '</section>');\n    });\n  }",
     "+ (note ? '<div class=\"xnote\">' + esc(note).replace(/\\n/g, '<br>') + '</div>' : '') + '</section>');\n    }\n  }"),
]
FRAME_CSS = """
.ex-frame{margin:0 0 10px;padding:8px 10px 10px;box-sizing:border-box;border:1px solid color-mix(in srgb,var(--fcol,var(--muted)) 45%,var(--border));border-radius:16px;background:color-mix(in srgb,var(--fcol,var(--muted)) 6%,transparent);}
.ex-frame-l{margin:0 0 6px 2px;font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--fcol,var(--muted));}
.ex-frame>.ex-stage:last-child::before{display:block;}
html.ex-full:not(.mobile) .ex-cols>.ex-frame{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);grid-template-rows:auto 1fr;gap:6px 14px;flex:var(--fw,2) 0 var(--fb,700px);min-width:0;margin:0;scroll-snap-align:start;}
html.ex-full:not(.mobile) .ex-frame>.ex-frame-l{grid-row:1;margin-bottom:0;}
html.ex-full:not(.mobile) .ex-frame>:not(.ex-frame-l){grid-row:2;min-width:0;margin:0;box-sizing:border-box;}
html.ex-full:not(.mobile) .ex-cols>.ex-frame>.ex-stage{padding:12px 12px 14px 30px;border:1px solid var(--border);border-radius:14px;background:color-mix(in srgb,var(--surface,#fff) 85%,transparent);}
html.ex-full:not(.mobile) .ex-cols>.ex-frame>.ex-stage.now{border-color:var(--ecol,var(--muted));box-shadow:0 0 0 1px var(--ecol,var(--muted));}
html.ex-full:not(.mobile) .ex-cols>.ex-frame>.ex-stage::before{display:none;}
html.ex-full:not(.mobile) .ex-cols>.ex-frame>.ex-stage.ex-notes,html.ex-full:not(.mobile) .ex-cols>.ex-frame>.ex-stage.ex-scr{border-style:dashed;background:transparent;}
html.alto-retro .ex-frame{border-radius:0 !important;}
#alto-exam-print .xframe{margin:0 0 9pt;padding:3pt 0 0 9pt;border-left:1pt solid #9aa3b2;}
#alto-exam-print .xfl{break-after:avoid;margin:0 0 3pt;font-size:9.5pt;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#5a6478;}
"""

# exam_balance's patch that gives a claim's other cards their cases (its balance-placing ones are replaced by the ones above)
_CARDS_FROM = "})(st.k === 'd' ? s.g : c.c, 0);\n    return q;"


def apply(js: str, css: str, labels: bool = False, guide: bool = False, when: bool = False, frame: bool = False, chips: bool = False) -> tuple[str, str]:
    def patch(src, pairs):
        for old, new in pairs:
            if src.count(old) != 1:
                raise RuntimeError(f"exam gates: patch anchor found {src.count(old)} times: {old[:70]!r}")
            src = src.replace(old, new)
        return src

    bal = exam_balance._JS
    if labels:
        bal = patch(bal, exam_balance.LABEL_PATCHES)
    if guide:
        bal = patch(bal, exam_balance.GUIDE_PATCHES)
    if chips:
        bal = patch(bal, exam_balance.CHIP_PATCHES)
    bal = patch(bal, BAL_PATCHES)
    first = next(n for n, (old, _) in enumerate(exam_balance.PATCHES) if old == _CARDS_FROM)
    js = patch(js, PATCHES + (exam_balance.CHIP_TICK if chips else []))
    js = patch(js, [("function bubble(c){", bal + _JS + "function bubble(c){")] + exam_balance.PATCHES[first:])
    if when:
        js = patch(js, WHEN_PATCHES)
    if frame:
        js = patch(js, FRAME_PATCHES)
    return js, css + (WHEN_CSS if when else "") + exam_balance.CSS + (exam_balance.LABEL_CSS if labels else "") + (exam_balance.GUIDE_CSS if guide else "") + (exam_balance.CHIP_CSS if chips else "") + CSS + (FRAME_CSS if frame else "")
