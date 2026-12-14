"""Exam Mode's subsections (Luke 2026-12-11, reviewing his Torts midterm: "if I'm looking at breach, I would need to go through all the
concepts for how breach can be satisfied ... either say they're not relevant or dive into them"): an element that opens into the child
concept cards of its outline card, each marked Not relevant or Analyze (its own text box, its own cases and Restatements, its own Met / Not met).

A claim may carry
    subsections: [{element: <element chip id>, card?: <node id>, cards?: [node ids], gate?: {title?, options: [...]}}]
`card` is the outline card whose children are the subsections (default: the shallowest card under the claim that carries the element chip
and has concept children); `cards` orders / limits them (default: every child that is not an outcome card, i.e. carries no Liable / Not Liable
value). One level deep. A GATE asks a question first: options: [{id, label, met?: true, cards?: [node id | {card, group}]}]; the answer shows
that option's cards (under the optional `group` heading) and `met: true` marks the element Met until the reader answers it themself;
`met: false` marks it Not met the same way. An option may have no cards, and a gate may have no cards on any option (a GATE-ONLY element: the question and its answers, then the element's
own analysis box; no "Parts of" heading). An option's `chips` [chip ids] show as tickable case / Restatement chips once that option is picked. The claim's checklist items can wait on an option (exam_gates.py `when`).

A part may carry its own BALANCING TEST (Luke 2026-12-11: keep balancing tests within the element): a card item (in `cards` or a gate option's
`cards`) may be {card, group?, balance: {title?, left, right, factors, override?, guide?, sets?: "part"}}. It renders inside that part's Analyze
panel (below its cases, above its Met / Not met), hidden while the part is Not relevant, with every balance feature. `sets: "part"` lets the
winner mark the part Met (left wins) or Not met (right wins) until the reader sets it themself. Its state is saved under the part.

A part may carry a CHECKLIST (Luke 2026-12-13: the Soldano narrow-duty test applies only inside "Duties Arising from Special Relationships"):
{card, group?, balance?, checks: {title, hint?, chips?: [chip ids], items: [{label, chips?: [chip ids]}]}}. It renders in that part's Analyze
panel (below its cases, above the part balance and its Met / Not met), hidden while the part is Not relevant. Items are tickable, saved on the
part's row, and print under the part in Copy outline / PDF. It decides nothing. Pages without `checks` build byte-identical.
An item may carry `side: "left"|"right"` (Luke 2026-12-13, the duty owed to an invitee vs a licensee): it shows only while the part's balance leans that side
(left = the balance's left label); while the balance is undecided or even every item shows, each side's item tagged with its label. Items without `side`
always show. Hidden items keep their ticks (back when the lean flips) and are not printed. `side` needs the part to carry a balance. Pages with no `side`
build byte-identical.

A part may carry a HAND FORMULA (Luke 2026-12-13, Breach / Hand formula): {card, hand: {title?, hint?, marginal?: {title, hint?}}}. Inside BOTH the
"P will argue" and the "D's side" columns of that part's analysis box sits a row B [ ] < P [ ] x L [ ] (free text; numbers give a computed PL and a
B < PL / B >= PL read-out). `marginal` adds a block under the checklist: per side the marginal cost of the precaution (dB), the marginal reduction
in expected accident loss (d(PL)) and a Yes / No / Open "cost-justified at the margin" answer. It decides nothing (never sets Met). Saved on the
part's row (hf, hm); printed in Copy outline / PDF only when filled. Pages without `hand` build byte-identical.

A part may carry ROUTES (Luke 2026-12-13, §332 Invitee: "a route for public invitee or business visitor with an analysis step on both"):
{card, routes: {title, hint?, options: [{id, label, hint?, chips?: [chip ids]}]}} (2-4 options). Inside that part's Analyze box, after its balance
(and checklist / hand formula), the title is a pick-one row of buttons (click the picked one again to clear it). The picked option shows its OWN analysis
step: its label as title, its hint, its cases and Restatements (split P / D), P will argue / D will respond (No counter) and Open / Met / Not met. Only the
picked step shows; the other's answers are kept. Saved on the part's row (rt = picked id) and the step's row "<card>@<option id>"; ticked chips mirror into the
element's list ("from <label before the colon>"); printed in Copy outline / PDF under the part. Advisory: it never changes the part or the element.
Pages without `routes` build byte-identical.

A subsection may carry a LEAD balance (Luke 2026-12-13: the Yania / Globe "was there an act?" test, right above the Duty gate): `balance`, one balance object
or a list of 1-3 (the same shape as any balance, factor chips included; no `sets`: it is advisory and decides nothing). It renders inside the element's
box, just above the gate question (or above the parts when there is no gate), is saved under the element (rows "#lead", "#lead#1" ...), prints in Copy
outline / PDF under the element before the gate's parts, and its factor chips are mirrored into the element's cases list. Pages without it build byte-identical.

A subsection may carry a NOTE (Luke 2026-12-13, "make a big note ... that it's a question of law for the judge"): `note: {text (1-160 chars), chips?: [chip ids]}`.
It shows twice on the element: a big banner (bold, accent bar, tinted) at the very top of the element's analysis box, above the lead balance and the gate
question, and the same words, compact and bold, right under the "Conclusion" label above the Met / Not met buttons. It prints once, bold, under the
element's heading in Copy outline / PDF. Its `chips` are tickable like any case chips (saved on the element's row "#note", mirrored into the element's
cases list as "from note", printed under the note). Pages without a note build byte-identical.

The page changes are patches on exam_mode's script, applied ONLY when some element has subsections, so any other page builds byte-identical.
Nothing here is legal content: every word comes from the caller's outline."""
import json
import re

MAX_SUBS = 12
MAX_OPTS = 6
MAX_BALS = 3
_ID = re.compile(r"^[A-Za-z0-9_.-]{1,60}$")
_SHAPE = "{element, card?, balance?: balance | [balance], cards?: [node id | {card, group?, balance?}], gate?: {title?, options: [{id, label, met?, cards?: [node id | {card, group?, balance?}]}]}}"


def used(claim: dict) -> bool:
    return bool(claim.get("subsections"))


def _cid(x):
    return x.get("card") if isinstance(x, dict) else x


def _chips(v, what, bad):
    if not (isinstance(v, list) and len(v) <= 30 and all(isinstance(c, str) and c for c in v)):
        bad(f"{what} chips is a list of at most 30 chip ids")


def _text(v, n, what, bad):
    if not (isinstance(v, str) and v.strip() and len(v) <= n):
        bad(f"{what} is text of at most {n} characters")


def _checks(k, bad, has_bal=False):
    """A part's checklist: {title, hint?, chips?, items: [{label, chips?, side?}]}. `side` (left|right) needs the part's balance (has_bal)."""
    if not isinstance(k, dict) or set(k) - {"title", "hint", "chips", "items"}:
        bad("a part's checks is {title, hint?, chips?, items: [{label, chips?}]}")
    _text(k.get("title"), 160, "a part's checks title", bad)
    if "hint" in k:
        _text(k["hint"], 600, "a part's checks hint", bad)
    if "chips" in k:
        _chips(k["chips"], "a part's checks", bad)
    it = k.get("items")
    if not (isinstance(it, list) and 1 <= len(it) <= 12):
        bad("a part's checks items is a list of 1-12 items {label, chips?}")
    labels = []
    for x in it:
        if not isinstance(x, dict) or set(x) - {"label", "chips", "side"}:
            bad("a part's checks item is {label, chips?, side?}")
        if "side" in x:
            if x["side"] not in ("left", "right"):
                bad("a part's checks item side is left or right")
            if not has_bal:
                bad("a part's checks item side needs the part to carry a balance")
        _text(x.get("label"), 400, "a part's checks item label", bad)
        if "chips" in x:
            _chips(x["chips"], "a part's checks item", bad)
        labels.append(x["label"].strip())
    if len(set(labels)) != len(labels):
        bad("a part's checks repeat an item")


def _hand(k, bad):
    """A part's hand formula: {title?, hint?, marginal?: {title, hint?}}."""
    if not isinstance(k, dict) or set(k) - {"title", "hint", "marginal"}:
        bad("a part's hand is {title?, hint?, marginal?: {title, hint?}}")
    for n in ("title", "hint"):
        if n in k:
            _text(k[n], 160 if n == "title" else 600, f"a part's hand {n}", bad)
    m = k.get("marginal")
    if m is not None:
        if not isinstance(m, dict) or set(m) - {"title", "hint"}:
            bad("a part's hand marginal is {title, hint?}")
        _text(m.get("title"), 160, "a part's hand marginal title", bad)
        if "hint" in m:
            _text(m["hint"], 600, "a part's hand marginal hint", bad)


def _routes(k, bad):
    """A part's routes: {title, hint?, options: [{id, label, hint?, chips?}]}, 2-4 options."""
    if not isinstance(k, dict) or set(k) - {"title", "hint", "options"}:
        bad("a part's routes is {title, hint?, options: [{id, label, hint?, chips?}]}")
    _text(k.get("title"), 160, "a part's routes title", bad)
    if "hint" in k:
        _text(k["hint"], 600, "a part's routes hint", bad)
    o = k.get("options")
    if not (isinstance(o, list) and 2 <= len(o) <= 4):
        bad("a part's routes options is a list of 2-4 options {id, label, hint?, chips?}")
    ids = []
    for x in o:
        if not isinstance(x, dict) or set(x) - {"id", "label", "hint", "chips"}:
            bad("a part's routes option is {id, label, hint?, chips?}")
        _text(x.get("id"), 40, "a part's routes option id", bad)
        _text(x.get("label"), 160, "a part's routes option label", bad)
        if "hint" in x:
            _text(x["hint"], 600, "a part's routes option hint", bad)
        if "chips" in x:
            _chips(x["chips"], "a part's routes option", bad)
        ids.append(x["id"])
    if len(set(ids)) != len(ids):
        bad("a part's routes repeat an option id")


def _item(x, bad):
    """A card item: a node id, or {card, group?, balance?} (the balance is a part's own balancing test)."""
    if isinstance(x, str) and x:
        return
    if not (isinstance(x, dict) and isinstance(x.get("card"), str) and x["card"] and set(x) <= {"card", "group", "title", "balance", "checks", "hand", "routes"}
            and isinstance(x.get("group", ""), str)):
        bad("a card item is a node id or {card, group?, title?, balance?, checks?, hand?, routes?}")
    if "title" in x:
        _text(x["title"], 160, "a part's title", bad)
    if "checks" in x:
        _checks(x["checks"], bad, bool(x.get("balance")))
    if "hand" in x:
        _hand(x["hand"], bad)
    if "routes" in x:
        _routes(x["routes"], bad)
    b = x.get("balance")
    if b is None:
        return
    from . import exam_balance
    if isinstance(b, list) and not 1 <= len(b) <= MAX_BALS:
        bad(f"a part's balance list has 1-{MAX_BALS} balances")
    for one in b if isinstance(b, list) else [b]:
        if not isinstance(one, dict):
            bad("a part's balance is a balance object (or a list of them)")
        if one.get("sets") not in (None, "part"):
            bad("a part balance's sets is 'part'")
        exam_balance.check({"card": x["card"], "balance": {k: v for k, v in one.items() if k != "sets"}})


def _cards(v, where, bad):
    if not (isinstance(v, list) and len(v) <= 30):
        bad(f"{where} is a list of at most 30 node ids")
    for x in v:
        _item(x, bad)


def _bl(x) -> list:
    """The balances a card item carries: one object, or a list of up to 3."""
    b = x.get("balance") if isinstance(x, dict) else None
    return [b] if isinstance(b, dict) else [y for y in b if isinstance(y, dict)] if isinstance(b, list) else []


def balances(claim: dict) -> list:
    """[(element, card id, balance)] a claim's subsections carry (the first for a card named twice in one element)."""
    out, seen = [], set()
    for s in claim.get("subsections") or []:
        if not isinstance(s, dict):
            continue
        for b in _bl(s):
            k = (s.get("element"), "#lead", json.dumps(b, sort_keys=True, default=str))
            if k not in seen:
                seen.add(k)
                out.append((s.get("element"), "#lead", b))
        items = list(s.get("cards") or [])
        for o in (s.get("gate") or {}).get("options") or []:
            items += (o.get("cards") or []) if isinstance(o, dict) else []
        for x in items:
            for b in _bl(x):
                k = (s.get("element"), x.get("card"), json.dumps(b, sort_keys=True, default=str))
                if k not in seen:
                    seen.add(k)
                    out.append((s.get("element"), x["card"], b))
    return out


def has_balance(claim: dict) -> bool:
    return bool(balances(claim))


def _variants(t: dict) -> list:
    """Every part content in a built table: the parts themselves, and a gate option's own version of a part."""
    return [v for c in t["claims"] for s in c["st"] for x in (s.get("sub") or []) + [v for o in (s.get("sg") or {}).get("o", []) for v in (o.get("v") or {}).values()] for v in [x]]


def table_checks(t: dict) -> bool:
    """True when any part in a built table carries a checklist."""
    return any(x.get("ks") for x in _variants(t))


def table_side(t: dict) -> bool:
    """True when any checklist item in a built table follows its part's balance (`side`)."""
    return any(i.get("s") for x in _variants(t) for i in (x.get("ks") or {}).get("i", []))


def table_hand(t: dict) -> bool:
    """True when any part in a built table carries a hand formula."""
    return any(x.get("hd") for x in _variants(t))


def table_routes(t: dict) -> bool:
    """True when any part in a built table carries routes."""
    return any(x.get("rt") for x in _variants(t))


def table_multi(t: dict) -> bool:
    """True when a part carries a list of balances, or a gate option gives a part its own balances / checklist."""
    return any(x.get("bm") for x in _variants(t)) or any(o.get("v") for c in t["claims"] for s in c["st"] for o in (s.get("sg") or {}).get("o", []))


def table_balances(t: dict) -> list:
    """Every part balance in a built table (for the page's label / guide switches)."""
    return [b for x in _variants(t) for b in ([x["bl"]] if x.get("bl") else []) + (x.get("bm") or [])] + [b for c in t["claims"] for s in c["st"] for b in s.get("lb") or []]


def table_note(t: dict) -> bool:
    """True when any element in a built table carries a note."""
    return any(s.get("nt") for c in t["claims"] for s in c["st"])


def table_lead(t: dict) -> bool:
    """True when any element in a built table carries a lead balance."""
    return any(s.get("lb") for c in t["claims"] for s in c["st"])


def check(claim: dict) -> None:
    from .brief import BriefError
    subs = claim.get("subsections")
    if subs is None:
        return
    where = f"exam.claims {claim.get('card')}"

    def bad(msg):
        raise BriefError(f"{where}: {msg}")

    if not (isinstance(subs, list) and 1 <= len(subs) <= MAX_SUBS):
        bad(f"subsections is a list of 1-{MAX_SUBS} entries {_SHAPE}")
    seen = set()
    for s in subs:
        if not isinstance(s, dict) or set(s) - {"element", "card", "cards", "gate", "balance", "note"} or not isinstance(s.get("element"), str) or not s["element"]:
            bad(f"a subsections entry is {_SHAPE}")
        if s["element"] in seen:
            bad(f"subsections names {s['element']!r} twice")
        seen.add(s["element"])
        given = claim.get("elements")
        if given is not None and s["element"] not in given:
            bad(f"subsections: {s['element']!r} is not one of the claim's elements")
        if "card" in s and not (isinstance(s["card"], str) and s["card"]):
            bad("a subsections card is a node id")
        if "cards" in s:
            _cards(s["cards"], "a subsections cards", bad)
        if "note" in s:
            n = s["note"]
            if not isinstance(n, dict) or set(n) - {"text", "chips"}:
                bad("a subsection's note is {text, chips?: [chip ids]}")
            _text(n.get("text"), 160, "a subsection's note text", bad)
            if "chips" in n:
                _chips(n["chips"], "a subsection's note", bad)
        if "balance" in s:
            b = s["balance"]
            if isinstance(b, list) and not 1 <= len(b) <= MAX_BALS:
                bad(f"a subsection's balance list has 1-{MAX_BALS} balances")
            from . import exam_balance
            for one in b if isinstance(b, list) else [b]:
                if not isinstance(one, dict):
                    bad("a subsection's balance is a balance object (or a list of them)")
                exam_balance.check({"card": claim.get("card"), "balance": one})
        g = s.get("gate")
        if g is None:
            continue
        if not isinstance(g, dict) or set(g) - {"title", "options"}:
            bad("a subsections gate is {title?, options: [...]}")
        if g.get("title") is not None and not (isinstance(g["title"], str) and 0 < len(g["title"]) <= 160):
            bad("a gate's title is text of at most 160 characters")
        opts = g.get("options")
        if not (isinstance(opts, list) and 2 <= len(opts) <= MAX_OPTS):
            bad(f"a gate has 2-{MAX_OPTS} options")
        ids = []
        for o in opts:
            if not isinstance(o, dict) or set(o) - {"id", "label", "met", "cards", "chips", "rival"}:
                bad("a gate option is {id, label, met?, cards?, chips?}")
            if "chips" in o and not (isinstance(o["chips"], list) and len(o["chips"]) <= 30 and all(isinstance(x, str) and x for x in o["chips"])):
                bad("a gate option's chips is a list of at most 30 chip ids")
            if not isinstance(o.get("id"), str) or not _ID.match(o["id"]):
                bad("a gate option's id is 1-60 letters, digits, . _ or -")
            if not (isinstance(o.get("label"), str) and 0 < len(o["label"]) <= 120):
                bad("a gate option's label is text of at most 120 characters")
            if "rival" in o and (not isinstance(o["rival"], str) or not o["rival"].strip() or len(o["rival"]) > 80):
                bad("a gate option rival is text of at most 80 characters (the option it is picked over)")
            if "met" in o and not isinstance(o["met"], bool):
                bad("a gate option's met is true or false")
            if "cards" in o:
                _cards(o["cards"], "a gate option's cards", bad)
            ids.append(o["id"])
        if len(set(ids)) != len(ids):
            bad("a gate's options repeat an id")


def card_ids(claim: dict) -> list:
    """Every node id a claim's subsections name (for the tool's id check)."""
    out = []
    for s in claim.get("subsections") or []:
        if not isinstance(s, dict):
            continue
        out += [s.get("card")] + [_cid(x) for x in s.get("cards") or []]
        for o in (s.get("gate") or {}).get("options") or []:
            if isinstance(o, dict):
                out += [_cid(x) for x in o.get("cards") or []]
    for _e, _c, b in balances(claim):      # a part balance's two sides' cards
        out += [(b.get(k) or {}).get("card") for k in ("left", "right") if isinstance(b.get(k), dict)]
    return [x for x in out if isinstance(x, str) and x]


def stage_data(spec_sub: dict, element: str, inside: list, kids: dict, by: dict, side, chain_len) -> dict:
    """The stage's `sub` (the subsection cards) and `sg` (its gate), or {} when no card is found."""
    def concept(n):       # an outcome card carries the page's two-value filter; a concept card does not
        return not side(n)

    parent = by.get(spec_sub.get("card")) if spec_sub.get("card") else None
    if parent is None:
        cand = [n for n in inside if element in (n.entity_ids or []) and any(concept(k) for k in kids.get(n.id, []))]
        parent = min(cand, key=chain_len) if cand else None   # min keeps the first of equal depth: the outline's own order
    given = [_cid(x) for x in spec_sub.get("cards") or [] if _cid(x) in by]
    gate = spec_sub.get("gate")
    title, base, occ, top = {}, {}, {}, set()
    for oid, x in [(None, y) for y in spec_sub.get("cards") or []] + [(o["id"], y) for o in (gate or {}).get("options") or [] for y in o.get("cards") or []]:
        if isinstance(x, dict) and (_bl(x) or isinstance(x.get("checks"), dict) or isinstance(x.get("hand"), dict) or isinstance(x.get("routes"), dict)):
            if x["card"] not in base and oid is None:
                top.add(x["card"])
            base.setdefault(x["card"], x)
        if oid is not None:
            occ.setdefault(_cid(x), []).append((oid, x))
    sig = lambda x: json.dumps([_bl(x), x.get("checks"), x.get("hand")] + ([x["routes"]] if x.get("routes") else []) if isinstance(x, dict) else [[], None, None], sort_keys=True, default=str)
    if gate:
        for o in gate["options"]:
            for x in o.get("cards") or []:
                cid, grp = (x["card"], x.get("group", "")) if isinstance(x, dict) else (x, "")
                if cid in by:
                    title.setdefault(cid, grp)
    if given:
        ids = given
    elif gate and title:
        ids = list(title)
    elif parent is not None:
        ids = [k.id for k in kids.get(parent.id, []) if concept(k)]
    else:
        ids = []
    lead = _bl(spec_sub)
    note = spec_sub.get("note")
    only = (bool(gate) or bool(lead) or bool(note)) and not given and not title and not spec_sub.get("card")       # a gate with no cards at all asks its question only
    if only:
        ids = []
    if not ids and not only:
        return {}
    from . import exam_balance
    def content(x, i, suf):       # a part's balances (the first as `bl`, any more as `bm`) and checklist; saved work is keyed by the row `rw`
        out, ds = {}, []
        for k, b in enumerate(_bl(x)):
            rw = i + suf + (f"#{k}" if k else "")
            ds.append({**exam_balance.data(b, by), "i": f"{element}/{rw}", "sb": 1, **({"ps": 1} if b.get("sets") == "part" else {}), **({"rw": rw} if rw != i else {})})
        if ds:
            out["bl"] = ds[0]
        if len(ds) > 1:
            out["bm"] = ds[1:]
        k = x.get("checks")
        if isinstance(k, dict):
            out["ks"] = {"t": k["title"].strip(), **({"h": k["hint"].strip()} if k.get("hint") else {}), **({"c": list(k["chips"])} if k.get("chips") else {}),
                         "i": [{"l": y["label"].strip(), **({"c": list(y["chips"])} if y.get("chips") else {}), **({"s": y["side"][0]} if y.get("side") else {})} for y in k["items"]]}
        h = x.get("hand")
        if isinstance(h, dict):
            m = h.get("marginal")
            out["hd"] = {**({"t": h["title"].strip()} if h.get("title") else {}), **({"h": h["hint"].strip()} if h.get("hint") else {}),
                         **({"m": {"t": m["title"].strip(), **({"h": m["hint"].strip()} if m.get("hint") else {})}} if m else {})}
        rt = x.get("routes")
        if isinstance(rt, dict):
            out["rt"] = {"t": rt["title"].strip(), **({"h": rt["hint"].strip()} if rt.get("hint") else {}),
                         "o": [{"i": o["id"], "l": o["label"].strip(), **({"h": o["hint"].strip()} if o.get("hint") else {}), **({"c": list(o["chips"])} if o.get("chips") else {})} for o in rt["options"]]}
        return out
    ptl = {}      # a part's own heading (item `title`), first one given wins; the card's title otherwise
    for x in [y for y in spec_sub.get("cards") or []] + [y for o in (gate or {}).get("options") or [] for y in o.get("cards") or []]:
        if isinstance(x, dict) and x.get("title"):
            ptl.setdefault(x["card"], x["title"].strip())
    sub = [{"i": i, "t": ptl.get(i) or by[i].title, **({"g": title[i]} if title.get(i) else {}), **(content(base[i], i, "") if i in base else {})} for i in ids]
    ov = {}       # a card in two gate options with different balances / checklists: each option shows its own (the first dict item with content is the part's)
    for i in ids:
        if i in base:
            for oid, x in occ.get(i, []):
                if (isinstance(x, dict) or i not in top) and sig(x) != sig(base[i]) and i not in ov.setdefault(oid, {}):
                    ov[oid][i] = content(x, i, "~" + oid) if isinstance(x, dict) else {}
    out = {"sub": sub}
    if note:      # the note (banner on top, repeated by the conclusion, printed under the heading); its chips are saved on the element's row "#note"
        out["nt"] = {"t": note["text"].strip(), **({"c": list(note["chips"])} if note.get("chips") else {})}
    if lead:      # the lead balances above the gate; saved in the element's rows "#lead", "#lead#1" ... (each row's `bl`)
        out["lb"] = [{**exam_balance.data(b, by), "i": f"{element}/#lead" + (f"#{k}" if k else ""), "sb": 1} for k, b in enumerate(lead)]
    if gate:
        out["sg"] = {"t": (gate.get("title") or "").strip(),
                     "o": [{"i": o["id"], "l": o["label"].strip(), **({"m": 1} if o.get("met") else {}), **({"n": 1} if o.get("met") is False else {}),
                            **({"ch": list(o["chips"])} if o.get("chips") else {}), **({"rv": o["rival"].strip()} if o.get("rival") else {}), **({"v": ov[o["id"]]} if ov.get(o["id"]) else {}),
                            "c": [_cid(x) for x in o.get("cards") or [] if _cid(x) in ids]}
                           for o in gate["options"]]}
    return out


# Saved with the claim: sb {element chip id: {g: gate answer id, au: 1 when the answer set Met, r: {card id: {v: 'n'|'a', t: text, ck: [chip keys], mo: 'l'|'n', bl: {bf, bn, bo, bc}}}}}.
_JS = r"""function sbGet(c, e){ return (c.sb || {})[e] || {}; }
  function sbPut(c, e){ c.sb = c.sb || {}; return c.sb[e] || (c.sb[e] = {}); }
  // a part Analyzed but closed (display only, kept in memory, never saved): the panel folds to its row, relevance and every answer stay
  var sbCl = {};
  function sbShut(c, e, sb, shut, back){ var k = e + '|' + sb.i, b = el('button', 'ex-sbcl' + (shut ? ' op' : ''), shut ? 'Open' : back ? 'Reopen' : '\u25b4 Close'); b.type = 'button';
    b.setAttribute('data-sbcl', shut ? 'open' : back ? 'reopen' : 'close'); b.setAttribute('aria-label', (shut ? 'Open ' : back ? 'Reopen ' : 'Close ') + sb.t);
    if(!back) b.setAttribute('aria-expanded', shut ? 'false' : 'true');
    b.onclick = function(){ if(back){ sbRow(c, e, sb.i).v = 'a'; save(); } if(shut || back) delete sbCl[k]; else sbCl[k] = 1; keepDraw();
      var t = body.querySelector('[data-sb="' + e + '"] [data-sub="' + sb.i + '"] [data-sbcl]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} };
    return b; }
  function sbWhy(c, e, sb, th){ var w = el('div', 'ex-why'), inp = el('input'); inp.type = 'text'; inp.maxLength = 160; inp.autocomplete = 'off'; inp.className = 'ex-note ex-why-i';
    inp.placeholder = th ? 'Why not at issue (one line)\u2026' : 'Why not relevant (one line)\u2026'; inp.value = sbRow(c, e, sb.i).nr || ''; inp.setAttribute('aria-label', 'Why ' + sb.t + (th ? ' is not at issue' : ' is not relevant')); inp.setAttribute('data-why', sb.i);
    inp.oninput = function(){ var rr = sbRow(c, e, sb.i); if(inp.value.trim()) rr.nr = inp.value; else delete rr.nr; save(); };
    inp.onkeydown = function(ev){ if(ev.key === 'Enter' || ev.key === 'Escape'){ ev.preventDefault(); inp.blur(); } };
    w.appendChild(inp); return w; }
  function sbRow(c, e, id){ var s = sbPut(c, e); s.r = s.r || {}; return s.r[id] || (s.r[id] = {}); }
  function sbShown(s, g){ var subs = s.sub || []; if(!s.sg) return subs;
    var o = s.sg.o.filter(function(x){ return x.i === g; })[0]; if(!o) return [];
    return subs.filter(function(x){ return o.c.indexOf(x.i) >= 0; }); }
  // the cases and Restatements of one subsection card and the cards under it, never the whole element's
  function sbChips(id){ var T = brTree(), q = [], seen = {};
    (function dn(j, g){ cardChips(card(j)).forEach(function(x){ var k = x[0] + ':' + x[1]; if(x[0] !== 'char' && !seen[k] && reg(x[0])[x[1]]){ seen[k] = 1; q.push(x); } }); if(g < 40) (T.k[j] || []).forEach(function(m){ dn(m, g + 1); }); })(id, 0);
    return q; }
  function sbFlds(c, e, id){ var rd = function(){ return sbGet(c, e).r && sbGet(c, e).r[id] || {}; }, wr = function(){ return sbRow(c, e, id); };
    return argFlds(rd, wr, {t:['t'], d:['dt'], f:['df'], p:['ck'], q:['dk']}); }
  // the gate's answer: a `met` answer marks the element Met until the reader answers it themself; leaving it takes that back
  function sbGate(c, i, s, o){ var x = sbPut(c, s.e); c.mo = c.mo || {};
    if(x.g === o.i){ delete x.g; o = {}; } else x.g = o.i;
    if(x.au && !o.m){ if(c.mo[i] === 'l') delete c.mo[i]; delete x.au; }
    if(o.m && !c.mo[i]){ c.mo[i] = 'l'; x.au = 1; }
    save(); keepDraw(); }
  function sbBtns(label, opts, cur, pick){
    var w = el('span', 'ex-cw'); w.setAttribute('role', 'group'); w.setAttribute('aria-label', label);
    opts.forEach(function(q){ var on = cur === q[0], b = el('button', 'ex-ln' + (on ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.onclick = function(){ pick(q[0]); }; w.appendChild(b); });
    return w; }
  // a part's own balancing test: the balance code reads its saved work (bf, bn, bo, bc) from the part's row, as it does a claim's
  function sbView(c, e, sb){ var r = sbRow(c, e, sb.i), B = sb.bl; r.bl = r.bl || {};
    return new Proxy(r.bl, {get:function(t, k){ return k === 'c' ? c.c : k === 'B' ? B : k === 'claim' ? c : t[k]; }}); }
  // what the winner makes of the part, until the reader answers it: left wins = Met, right wins = Not met
  function sbAuto(c, e, sb, r){ if(!sb.bl || !sb.bl.ps || r.v !== 'a') return ''; var w = balRes(sbView(c, e, sb)).win; return w === 'l' ? 'l' : w === 'r' ? 'n' : ''; }
  function sbEl(c, i, s, sec){
    var e = s.e, st = sbGet(c, e), wrap = el('div', 'ex-sbs'); wrap.setAttribute('data-sb', e);
    wrap.appendChild(el('div', 'ex-lead', 'Parts of ' + s.t));
    if(s.sg){ var gw = el('div', 'ex-sbg'); if(s.sg.t) gw.appendChild(el('span', 'ex-sbq', s.sg.t));
      gw.appendChild(sbBtns(s.sg.t || 'Which applies', s.sg.o.map(function(o){ return [o.i, o.l]; }), st.g || null, function(id){ sbGate(c, i, s, s.sg.o.filter(function(o){ return o.i === id; })[0]); }));
      wrap.appendChild(gw);
      var gr = s.sg.o.filter(function(o){ return o.i === st.g; })[0];
      if(gr && gr.rv) wrap.appendChild(nbEl(gr.rv, ((st.rn || {})[gr.i] || ''), function(t){ var xx = sbPut(c, e); xx.rn = xx.rn || {}; if(t.trim()) xx.rn[gr.i] = t; else delete xx.rn[gr.i]; if(!Object.keys(xx.rn).length) delete xx.rn; save(); }, 'Not ' + gr.rv + ', because'));
      var go = s.sg.o.filter(function(o){ return o.i === st.g; })[0]; if(go && go.m) wrap.appendChild(el('div', 'ex-x2', go.l + ': ' + s.t + ' is met, so there is nothing more to work through here.')); }
    var grp = null;
    sbShown(s, st.g).forEach(function(sb){
      if(sb.g && sb.g !== grp){ grp = sb.g; wrap.appendChild(el('div', 'ex-sbgrp', sb.g)); }
      var r = sbGet(c, e).r && sbGet(c, e).r[sb.i] || {}, v = r.v || '', shut = v === 'a' && !!sbCl[e + '|' + sb.i], row = el('div', 'ex-sb' + (v === 'n' ? ' off' : v === 'a' ? ' open' : '') + (shut ? ' shut' : '')), hd = el('div', 'ex-sbh');
      row.setAttribute('data-sub', sb.i);
      hd.appendChild(el('span', 'ex-sbt', sb.t));
      hd.appendChild(sbBtns(sb.t + ': relevance', [['n', 'Not relevant'], ['a', 'Analyze']], v, function(k){ var rr = sbRow(c, e, sb.i); if(rr.v === k) delete rr.v; else rr.v = k; save(); keepDraw(); }));
      if(v === 'n') hd.appendChild(sbShut(c, e, sb, false, true));
      if(shut){ var q0 = r.mo || sbAuto(c, e, sb, r), tg = el('span', 'ex-sbtg', 'Analyzed \u00b7 ' + (q0 === 'l' ? 'Met' : q0 === 'n' ? 'Not met' : 'Open')); tg.setAttribute('data-sbtag', '1'); hd.appendChild(tg); hd.appendChild(sbShut(c, e, sb, true)); }
      else if(v === 'a') hd.appendChild(sbShut(c, e, sb, false));
      row.appendChild(hd);
      if(v === 'n') row.appendChild(sbWhy(c, e, sb, s.th));   // the one-line reason a part is not relevant (recs P13; theories: "not at issue"), saved on the part's row as nr
      if(v === 'a' && !shut){
        row.appendChild(argBox({F: sbFlds(c, e, sb.i), ph: 'Your analysis of ' + sb.t + '…', lab: 'Your analysis of ' + sb.t, t: sb.t, all: sbChips(sb.i), own: c, hdr: hd, anchor: sb.i}));
        if(sb.bl) row.appendChild(balEl(sbView(c, e, sb)));
        var au = sbAuto(c, e, sb, r), cur = r.mo || au, ec = el('div', 'ex-ec slim k-' + (cur || 'open')), ev = el('div', 'ex-ecv'); ev.appendChild(el('span', 'ex-ecl', 'Conclusion'));
        ev.appendChild(sbBtns('Conclusion on ' + sb.t, [['', 'Open'], ['l', 'Met'], ['n', 'Not met']], cur, function(k){ var rr = sbRow(c, e, sb.i); if(k) rr.mo = k; else delete rr.mo; save(); keepDraw(); }));
        if(au && !r.mo) ev.appendChild(el('div', 'ex-setby', 'Set by the balancing test \u00b7 tap an answer to overrule it'));
        else if(au && r.mo !== au) ev.appendChild(el('div', 'ex-setby', 'Your answer \u00b7 the balancing test says ' + (au === 'l' ? 'Met' : 'Not met') + ' (tap Open to follow it)'));
        ec.appendChild(ev); row.appendChild(ec);
        var fo = el('div', 'ex-sbfo'); fo.appendChild(sbShut(c, e, sb, false)); row.appendChild(fo); }
      wrap.appendChild(row); });
    sec.appendChild(wrap); }
  function sbOut(c, s, L, H, esc, noteH){
    var d = s.s; if(s.k !== 'e' || !d.sub) return; var st = sbGet(c, d.e), any = false;
    var gq = d.sg && d.sg.o.filter(function(o){ return o.i === st.g; })[0], gt = gq && gq.rv ? ((st.rn || {})[gq.i] || '').trim() : '';
    if(gt){ L.push('      Not ' + gq.rv + ', because ' + gt.replace(/\s*\n\s*/g, ' ')); H.push('<div class="xnote"><b>Not ' + esc(gq.rv) + ', because</b> ' + esc(gt) + '</div>'); }
    sbShown(d, st.g).forEach(function(sb){ var r = (st.r || {})[sb.i] || {}, v = r.v; if(!v) return;
      var mo = r.mo || sbAuto(c, d.e, sb, r), cl = v === 'n' ? 'not relevant' + ((r.nr || '').trim() ? ': ' + r.nr.trim() : '') : mo === 'l' ? 'Met' : mo === 'n' ? 'Not met' : 'Open', tx = (r.t || '').trim(), qs = [];
      (r.ck || []).forEach(function(k){ var j = k.indexOf(':'), nm = chipName([k.slice(0, j), k.slice(j + 1)]), sa = seeAbove(c, k); if(nm) qs.push(nm + (sa ? ' \u2014 ' + sa : '')); });
      var ap = v === 'a' ? argPlan(c, tx, r.ck, r.dt, r.df, r.dk, '          ', esc) : null;
      L.push('      - ' + sb.t + ' — ' + cl); H.push('<div class="xnote"><b>' + esc(sb.t) + '</b> — ' + esc(cl) + (!ap && tx && v === 'a' ? '<br>' + esc(tx).replace(/\n/g, '<br>') : '') + (!ap && qs.length && v === 'a' ? '<br><i>' + esc(qs.join('; ')) + '</i>' : '') + '</div>');
      if(ap){ ap.L.forEach(function(l){ L.push(l); }); H.push(ap.H); }
      if(v === 'a'){ if(tx && !ap) L.push('          ' + tx.replace(/\s*\n\s*/g, '\n          ')); if(qs.length && !ap) L.push('          Cases and Restatements: ' + qs.join('; '));
        if(sb.bl){ var n0 = L.length; balOut(sbView(c, d.e, sb), L, H, esc); for(var j = n0; j < L.length; j++) L[j] = '        ' + L[j]; } } });
  }
  function txStages(c, cols){"""

PATCHES = [
    ("function txStages(c, cols){", _JS),
    ("all: txChips(c, i), own: c, hdr: sh, anchor: stageAnchor(c, s.s)})); }", "all: txChips(c, i), own: c, hdr: sh, anchor: stageAnchor(c, s.s)})); if(s.s.sub) sbEl(c, i, s.s, sec); }"),
    ("      H.push('</section>');\n    }\n    S.claims.forEach(function(c){",
     "      sbOut(c, s, L, H, esc, noteH);\n      H.push('</section>');\n    }\n    S.claims.forEach(function(c){"),
]

CSS = """
.ex-why{margin:5px 0 1px;} .ex-why-i{width:100%;box-sizing:border-box;font:inherit;font-size:13px;color:inherit;background:transparent;border:1px solid var(--border);border-radius:8px;padding:5px 8px;}
.ex-why-i:focus{outline:2px solid var(--text);outline-offset:1px;}
html.alto-retro .ex-why-i{border-radius:0 !important;}
.ex-sbs{margin:12px 0 4px;}
.ex-sbg{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;margin:4px 0 6px;}
.ex-sbq{font-size:13px;font-weight:600;}
.ex-sbgrp{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:12px 0 4px;padding-top:8px;border-top:1px dashed var(--border);}
.ex-sb{border:1px solid var(--border);border-radius:10px;padding:7px 10px;margin:6px 0;}
.ex-sb.open{border-color:color-mix(in srgb,var(--ecol,var(--text)) 55%,transparent);}
.ex-sbh{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 8px;}
.ex-sbt{font-size:13.5px;font-weight:600;min-width:0;}
.ex-sbh .ex-cw{margin-left:0;}
.ex-sb.off{opacity:.55;border-style:dashed;padding-top:4px;padding-bottom:4px;} .ex-sb.off .ex-sbt{font-weight:400;text-decoration:line-through;text-decoration-thickness:1px;}
.ex-sbcl{flex:none;border:1px solid var(--border);background:transparent;color:var(--muted);font:inherit;font-size:12px;font-weight:600;border-radius:999px;padding:3px 11px;min-height:28px;cursor:pointer;white-space:nowrap;}
.ex-sbcl:hover{color:var(--text);border-color:var(--text);} .ex-sbcl:focus-visible{outline:2px solid var(--text);outline-offset:2px;}
.ex-sbtg{font-size:11px;font-weight:600;color:var(--muted);white-space:nowrap;} .ex-sbfo{display:flex;justify-content:flex-end;margin:6px 0 0;}
.ex-sb.shut{padding-top:4px;padding-bottom:4px;}
html.mobile .ex-sbcl{min-height:40px;font-size:14px;}
html.alto-retro .ex-sbcl{border-radius:0 !important;}
.ex-sb .ex-tx{margin-top:7px;}
.ex-sb .ex-ec{margin:6px 0 0;padding:0;border:0;}
.ex-sb .ex-bal,html.ex-full:not(.mobile) .ex-sb .ex-bal{margin:10px 0 0;padding:10px;}
html.alto-retro .ex-sb{border-radius:0 !important;}
"""


# A gate option with `met: false` marks the element Not met until answered (applied only on a page that has one).
NOT_MET_PATCHES = [(
    "function sbGate(c, i, s, o){ var x = sbPut(c, s.e); c.mo = c.mo || {};\n    if(x.g === o.i){ delete x.g; o = {}; } else x.g = o.i;\n    if(x.au && !o.m){ if(c.mo[i] === 'l') delete c.mo[i]; delete x.au; }\n    if(o.m && !c.mo[i]){ c.mo[i] = 'l'; x.au = 1; }",
    "function sbGate(c, i, s, o){ var x = sbPut(c, s.e); c.mo = c.mo || {}; var was = x.au === 1 ? 'l' : x.au || '';\n    if(x.g === o.i){ delete x.g; o = {}; } else x.g = o.i;\n    var want = o.m ? 'l' : o.n ? 'n' : '';\n    if(was && was !== want){ if(c.mo[i] === was) delete c.mo[i]; delete x.au; }\n    if(want && !c.mo[i]){ c.mo[i] = want; x.au = want === 'l' ? 1 : 'n'; }")]


# Gate-only elements and option chips (applied only on a page that has one).
GATE_PATCHES = [
    ("wrap.appendChild(el('div', 'ex-lead', 'Parts of ' + s.t));", "if(s.sub.length) wrap.appendChild(el('div', 'ex-lead', 'Parts of ' + s.t));"),
    ("wrap.appendChild(el('div', 'ex-x2', go.l + ': ' + s.t + ' is met, so there is nothing more to work through here.')); }",
     "wrap.appendChild(el('div', 'ex-x2', go.l + ': ' + s.t + ' is met, so there is nothing more to work through here.'));\n      if(go && go.ch){ var gq = []; go.ch.forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) gq.push([t, id]); });\n        wrap.appendChild(ccBlock(sbFlds(c, e, '~' + go.i), gq, c)); } }"),
]


# A part's checklist (applied only on a page where some part carries `checks`). Saved on the part's row: kt [ticked item labels].
CHECKS_PATCHES = [
    ("  function sbEl(c, i, s, sec){", r"""  function sbCk(c, e, sb){
    var k = sb.ks, r = sbRow(c, e, sb.i), w = el('div', 'ex-pck'), sh = el('div', 'ex-sh'), q = function(ids){ var o = [];
      (ids || []).forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) o.push([t, id]); }); return o; };
    w.setAttribute('data-pck', sb.i); sh.appendChild(el('span', '', k.t)); sh.appendChild(el('span', 'ex-k', '· tick any that apply')); w.appendChild(sh);
    if(k.h) w.appendChild(el('div', 'ex-hint', k.h));
    var kc = q(k.c), kr = kc.length ? chipsEl(kc) : null; if(kr) w.appendChild(kr);
    var ul = el('ul', 'ex-pcl');
    k.i.forEach(function(it, j){ var on = (r.kt || []).indexOf(it.l) >= 0, li = el('li', on ? 'on' : ''), lb = el('label'), ck = el('input'); ck.type = 'checkbox'; ck.checked = on; ck.setAttribute('data-pk', 'i' + j);
      ck.onchange = function(){ var rr = sbRow(c, e, sb.i), a = (rr.kt || []).filter(function(t){ return t !== it.l; }); if(ck.checked) a.push(it.l); if(a.length) rr.kt = a; else delete rr.kt; save(); keepDraw();
        var t = body.querySelector('[data-sub="' + sb.i + '"] [data-pk="i' + j + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} };
      lb.appendChild(ck); lb.appendChild(el('span', '', it.l)); li.appendChild(lb);
      var ir = it.c ? chipsEl(q(it.c)) : null; if(ir) li.appendChild(ir); ul.appendChild(li); });
    w.appendChild(ul); return w; }
  function sbCkOut(c, e, sb, L, H, esc){ var on = (sbRow(c, e, sb.i).kt || []).filter(function(t){ return sb.ks.i.some(function(it){ return it.l === t; }); });
    if(!on.length) return; L.push('          ' + sb.ks.t + ':'); H.push('<div class="xnote"><b>' + esc(sb.ks.t) + '</b></div>');
    sb.ks.i.forEach(function(it){ if(on.indexOf(it.l) < 0) return; L.push('          [x] ' + it.l); H.push('<div class="xnote">☑ ' + esc(it.l) + '</div>'); }); }
  function sbEl(c, i, s, sec){"""),
    ("        if(sb.bl) row.appendChild(balEl(sbView(c, e, sb)));", "        if(sb.ks) row.appendChild(sbCk(c, e, sb));\n        if(sb.bl) row.appendChild(balEl(sbView(c, e, sb)));"),
    ("        if(sb.bl){ var n0 = L.length; balOut(", "        if(sb.ks) sbCkOut(c, d.e, sb, L, H, esc);\n        if(sb.bl){ var n0 = L.length; balOut("),
]

# A checklist item that follows its part's balance (applied only on a page where some item has `side`). Runs after CHECKS_PATCHES.
SIDE_PATCHES = [
    ("  function sbCk(c, e, sb){", r"""  // the side the part's (first) balance leans to: 'l', 'r' or '' (undecided / even); an item with a side shows only on that lean, or while it is ''
  function ckLean(c, e, sb){ return sb.bl ? balRes(sbView(c, e, sb)).win || '' : ''; }
  function ckSee(it, lean){ return !it.s || !lean || it.s === lean; }
  function ckSide(sb){ return !!sb.ks && sb.ks.i.some(function(it){ return it.s; }); }
  function sbCk(c, e, sb){"""),
    ("    k.i.forEach(function(it, j){ var on = (r.kt || []).indexOf(it.l) >= 0,", "    var lean = ckLean(c, e, sb);\n    k.i.forEach(function(it, j){ if(!ckSee(it, lean)) return; var on = (r.kt || []).indexOf(it.l) >= 0,"),
    ("lb.appendChild(ck); lb.appendChild(el('span', '', it.l)); li.appendChild(lb);",
     "lb.appendChild(ck); if(it.s && !lean){ var tg = el('b', 'ex-pcs ' + it.s, sb.bl[it.s].n); tg.setAttribute('data-side', it.s); lb.appendChild(tg); } lb.appendChild(el('span', '', it.l)); li.appendChild(lb);"),
    ("        if(sb.ks) row.appendChild(sbCk(c, e, sb));", "        if(sb.ks && !ckSide(sb)) row.appendChild(sbCk(c, e, sb));"),
    ("function sbCkOut(c, e, sb, L, H, esc){ var on = (sbRow(c, e, sb.i).kt || []).filter(function(t){ return sb.ks.i.some(function(it){ return it.l === t; }); });",
     "function sbCkOut(c, e, sb, L, H, esc){ var lean = ckLean(c, e, sb), on = (sbRow(c, e, sb.i).kt || []).filter(function(t){ return sb.ks.i.some(function(it){ return it.l === t && ckSee(it, lean); }); });"),
]

# a checklist with sided items follows the balance's answer, so it sits after the balance and the routes (applied after ROUTES_PATCHES)
SIDE_LATE = [("        var au = sbAuto(c, e, sb, r), cur = r.mo || au,", "        if(ckSide(sb)) row.appendChild(sbCk(c, e, sb));\n        var au = sbAuto(c, e, sb, r), cur = r.mo || au,")]

SIDE_CSS = """
.ex-pcs{flex:none;font-size:10px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;border:1px solid var(--border);border-radius:999px;padding:1px 7px;margin-top:2px;color:var(--muted);}
html.alto-retro .ex-pcs{border-radius:0 !important;}
"""


# A part with a LIST of balances, or a card whose gate options each carry their own balances / checklist (applied only on such a page).
# Saved work stays on the part's row: the first balance in `bl`, more in rows "<card>#k", an option's own in rows "<card>~<option>[#k]" (each row's `bl`).
MULTI_PATCHES = [
    ("return subs.filter(function(x){ return o.c.indexOf(x.i) >= 0; }); }",
     "return subs.filter(function(x){ return o.c.indexOf(x.i) >= 0; }).map(function(x){ var v = (o.v || {})[x.i]; if(!v) return x; var y = {}; Object.keys(x).forEach(function(k){ if(k !== 'bl' && k !== 'bm' && k !== 'ks' && k !== 'rt') y[k] = x[k]; }); Object.keys(v).forEach(function(k){ y[k] = v[k]; }); return y; }); }"),
    ("function sbView(c, e, sb){ var r = sbRow(c, e, sb.i), B = sb.bl; r.bl = r.bl || {};",
     "function sbView(c, e, sb, B2){ var B = B2 || sb.bl, r = sbRow(c, e, B.rw || sb.i); r.bl = r.bl || {};"),
    ("function sbAuto(c, e, sb, r){ if(!sb.bl || !sb.bl.ps || r.v !== 'a') return ''; var w = balRes(sbView(c, e, sb)).win; return w === 'l' ? 'l' : w === 'r' ? 'n' : ''; }",
     "function sbAuto(c, e, sb, r){ if(r.v !== 'a') return ''; var bs = [sb.bl].concat(sb.bm || []);\n    for(var k = 0; k < bs.length; k++){ if(!bs[k] || !bs[k].ps) continue; var w = balRes(sbView(c, e, sb, bs[k])).win; if(w) return w === 'l' ? 'l' : 'n'; } return ''; }"),
    ("        if(sb.bl) row.appendChild(balEl(sbView(c, e, sb)));",
     "        [sb.bl].concat(sb.bm || []).forEach(function(B){ if(B) row.appendChild(balEl(sbView(c, e, sb, B))); });"),
    ("if(sb.bl){ var n0 = L.length; balOut(sbView(c, d.e, sb), L, H, esc); for(var j = n0; j < L.length; j++) L[j] = '        ' + L[j]; }",
     "[sb.bl].concat(sb.bm || []).forEach(function(B){ if(!B) return; var n0 = L.length; balOut(sbView(c, d.e, sb, B), L, H, esc); for(var j = n0; j < L.length; j++) L[j] = '        ' + L[j]; });"),
]

# A part's hand formula (applied only on a page where some part carries `hand`). Saved on the part's row: hf {p|d: {b, p, l}}, hm {p|d: {b, l, j}}.
HAND_PATCHES = [
    ("  function sbEl(c, i, s, sec){", r"""  function hfNum(s){ var t = String(s == null ? '' : s).replace(/[$,\s]/g, ''), pc = /%$/.test(t); if(pc) t = t.slice(0, -1);
    if(!/^-?(\d+\.?\d*|\.\d+)$/.test(t)) return null; var n = parseFloat(t); return pc ? n / 100 : n; }
  function hfFmt(n, d){ var s = Math.abs(n) >= 100 ? Math.round(n).toLocaleString('en-US') : String(parseFloat(n.toPrecision(4))); return (d ? '$' : '') + s; }
  function hfGet(c, e, id, g, sd){ var r = sbGet(c, e).r && sbGet(c, e).r[id]; return r && r[g] && r[g][sd] || {}; }
  function hfSet(c, e, id, g, sd, k, v){ var r = sbRow(c, e, id); r[g] = r[g] || {}; var o = r[g][sd] = r[g][sd] || {};
    if(v) o[k] = v; else delete o[k]; if(!Object.keys(o).length) delete r[g][sd]; if(!Object.keys(r[g]).length) delete r[g]; save(); }
  // B < PL: the numbers a side typed, or null while any of the three is not a number
  function hfRes(v){ var B = hfNum(v.b), P = hfNum(v.p), L = hfNum(v.l); if(B == null || P == null || L == null) return null;
    return {pl: P * L, lt: B < P * L, d: /\$/.test((v.b || '') + (v.l || ''))}; }
  function hmRes(v){ var B = hfNum(v.b), L = hfNum(v.l); if(B == null || L == null) return null; return {lt: B < L}; }
  function hfInput(c, e, sb, g, sd, k, lab, sym, after){
    var w = el('label', 'ex-hff'), inp = el('textarea'), top = el('span', 'ex-hft1'); inp.rows = 1; inp.maxLength = 400; inp.autocomplete = 'off';   // grows downward as he types (Luke 2026-12-14)
    inp.value = hfGet(c, e, sb.i, g, sd)[k] || ''; inp.title = lab; inp.setAttribute('aria-label', sd.toUpperCase() + ' side: ' + lab); inp.setAttribute('data-hf-f', g + sd + k);
    function gr(){ inp.style.height = 'auto'; inp.style.height = (inp.scrollHeight + 2) + 'px'; }
    inp.oninput = function(){ hfSet(c, e, sb.i, g, sd, k, inp.value.trim() ? inp.value : ''); after(); gr(); }; setTimeout(gr, 0);
    top.appendChild(el('span', 'ex-hfl', sym)); top.appendChild(inp); w.appendChild(top); w.appendChild(el('span', 'ex-hfc', lab)); w.title = lab; return w; }
  // the formula row inside one side's argument column (cfg.hf in argBox)
  function sbHf(c, e, sb, sd){
    var w = el('div', 'ex-hf ' + sd), row = el('div', 'ex-hfr'), rd = el('div', 'ex-hfx'); w.setAttribute('data-hf', sd); rd.setAttribute('aria-live', 'polite');
    w.appendChild(el('div', 'ex-hfh', sb.hd.t || 'Hand formula'));
    function upd(){ var q = hfRes(hfGet(c, e, sb.i, 'hf', sd)); rd.hidden = !q; if(q) rd.textContent = 'PL = ' + hfFmt(q.pl, q.d) + ' · ' + (q.lt ? 'B < PL' : 'B ≥ PL'); }
    [['b', 'B', 'Burden of precaution'], ['p', 'P', 'Probability of harm'], ['l', 'L', 'Gravity of harm']].forEach(function(f, j){
      var g = el('span', 'ex-hfg'); if(j) g.appendChild(el('span', 'ex-hfo', j === 1 ? '<' : '×')); g.appendChild(hfInput(c, e, sb, 'hf', sd, f[0], f[2], f[1], upd)); row.appendChild(g); });
    w.appendChild(row); w.appendChild(rd); upd(); return w; }
  // the marginal check under the checklist: per side the marginal cost, the marginal reduction in expected loss and a Yes / No / Open answer
  function sbHm(c, e, sb){
    var m = sb.hd.m, w = el('div', 'ex-hm'), sh = el('div', 'ex-sh'); w.setAttribute('data-hm', sb.i); sh.appendChild(el('span', '', m.t)); w.appendChild(sh);
    if(m.h) w.appendChild(el('div', 'ex-hint', m.h));
    ['p', 'd'].forEach(function(sd){
      var r = el('div', 'ex-hms ' + sd), rd = el('div', 'ex-hfx'), cur = hfGet(c, e, sb.i, 'hm', sd).j || '', fl = el('div', 'ex-hfr');
      r.setAttribute('data-hm-side', sd); r.appendChild(el('div', 'ex-who ' + sd, sd === 'p' ? 'P will argue' : 'D will argue'));
      function upd(){ var q = hmRes(hfGet(c, e, sb.i, 'hm', sd)); rd.hidden = !q; if(q) rd.textContent = q.lt ? 'ΔB < Δ(PL) · leans cost-justified' : 'ΔB ≥ Δ(PL) · leans not cost-justified'; }
      fl.appendChild(hfInput(c, e, sb, 'hm', sd, 'b', 'Marginal cost of the precaution', 'ΔB', upd));
      var g2 = el('span', 'ex-hfg'); g2.appendChild(el('span', 'ex-hfo', '<'));
      g2.appendChild(hfInput(c, e, sb, 'hm', sd, 'l', 'Marginal reduction in expected accident loss', 'Δ(PL)', upd)); fl.appendChild(g2);
      r.appendChild(fl); r.appendChild(rd);
      var jw = el('span', 'ex-cw'); jw.setAttribute('role', 'group'); jw.setAttribute('aria-label', sd.toUpperCase() + ' side: cost-justified at the margin?');
      var bs = [['', 'Open'], ['y', 'Yes'], ['n', 'No']].map(function(q){ var b = el('button', 'ex-ln' + (cur === q[0] ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', cur === q[0] ? 'true' : 'false');
        b.onclick = function(){ hfSet(c, e, sb.i, 'hm', sd, 'j', q[0]); bs.forEach(function(x){ var on = x === b; x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false'); }); };
        jw.appendChild(b); return b; });
      var jr = el('div', 'ex-hmj'); jr.appendChild(el('span', 'ex-hfc', 'Cost-justified at the margin?')); jr.appendChild(jw); r.appendChild(jr);
      upd(); w.appendChild(r); });
    return w; }
  function sbHfOut(c, e, sb, L, H, esc){
    var hd = sb.hd, g = function(k, sd){ return hfGet(c, e, sb.i, k, sd); }, v = function(x){ return (x || '').trim(); }, ind = '          ', one = [], two = [];
    ['p', 'd'].forEach(function(sd){ var f = g('hf', sd), q = hfRes(f), W = sd.toUpperCase() + ': ';
      if(!v(f.b) && !v(f.p) && !v(f.l)) return;
      one.push(W + (q ? 'B ' + v(f.b) + (q.lt ? ' < ' : ' ≥ ') + 'P ' + v(f.p) + ' × L ' + v(f.l) + ' (PL ' + hfFmt(q.pl, q.d) + ')' : 'B ' + (v(f.b) || '?') + ', P ' + (v(f.p) || '?') + ', L ' + (v(f.l) || '?'))); });
    if(hd.m) ['p', 'd'].forEach(function(sd){ var f = g('hm', sd), q = hmRes(f), W = sd.toUpperCase() + ': ', j = f.j === 'y' ? 'Yes' : f.j === 'n' ? 'No' : '', has = v(f.b) || v(f.l);
      if(!has && !j) return;
      two.push(W + (has ? (q ? 'ΔB ' + v(f.b) + (q.lt ? ' < ' : ' ≥ ') + 'Δ(PL) ' + v(f.l) : 'ΔB ' + (v(f.b) || '?') + ', Δ(PL) ' + (v(f.l) || '?')) : '') + (j ? (has ? ' — ' : '') + 'cost-justified at the margin: ' + j : '')); });
    [[hd.t || 'Hand formula', one], [hd.m && hd.m.t, two]].forEach(function(x){ if(!x[1].length) return; L.push(ind + x[0] + ':'); H.push('<div class="xnote"><b>' + esc(x[0]) + '</b></div>');
      x[1].forEach(function(t){ L.push(ind + t); H.push('<div class="xnote">' + esc(t) + '</div>'); }); }); }
  function sbEl(c, i, s, sec){"""),
    ("all: sbChips(sb.i), own: c, hdr: hd, anchor: sb.i}));", "all: sbChips(sb.i), own: c, hdr: hd, anchor: sb.i, hf: sb.hd ? function(sd){ return sbHf(c, e, sb, sd); } : null}));"),
    ("        var au = sbAuto(c, e, sb, r), cur = r.mo || au,", "        if(sb.hd && sb.hd.h){ var hdh = el('div', 'ex-hint ex-hdh', sb.hd.h), ag = row.querySelector('.ex-args'); if(ag) ag.parentNode.insertBefore(hdh, ag); else row.appendChild(hdh); }   // the Hand hint, once above both sides (Luke 2026-12-14)\n        if(sb.hd && sb.hd.m) row.insertBefore(sbHm(c, e, sb), row.querySelector(':scope > .ex-bal'));\n        var au = sbAuto(c, e, sb, r), cur = r.mo || au,"),
    ("      cols.appendChild(pc);\n      if(!folded()){", "      if(cfg.hf) pc.appendChild(cfg.hf('p'));\n      cols.appendChild(pc);\n      if(!folded()){"),
    ("dc.appendChild(nc); look(); cols.appendChild(dc);", "if(cfg.hf) dc.appendChild(cfg.hf('d'));\n        dc.appendChild(nc); look(); cols.appendChild(dc);"),
]

# the printed lines come after the checklist's when there is one, else after the part's cases
HAND_OUT = ("        if(sb.ks) sbCkOut(c, d.e, sb, L, H, esc);", "        if(sb.ks) sbCkOut(c, d.e, sb, L, H, esc);\n        if(sb.hd) sbHfOut(c, d.e, sb, L, H, esc);")
HAND_OUT_NOCK = ("if(qs.length && !ap) L.push('          Cases and Restatements: ' + qs.join('; '));", "if(qs.length && !ap) L.push('          Cases and Restatements: ' + qs.join('; '));\n        if(sb.hd) sbHfOut(c, d.e, sb, L, H, esc);")

HAND_CSS = """
.ex-hf{margin:8px 0 0;min-width:0;}
.ex-hfh{font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);margin:0 0 3px;}
.ex-hfr{display:flex;flex-wrap:wrap;align-items:flex-start;gap:4px 6px;}
.ex-hfg{display:inline-flex;align-items:flex-start;gap:5px;}
.ex-hff{display:flex;flex-direction:column;gap:1px;min-width:0;cursor:text;}
.ex-hft1{display:flex;align-items:flex-start;gap:4px;} .ex-hft1 .ex-hfl{padding-top:4px;}
.ex-hfl{font-size:12px;font-weight:700;}
.ex-hff textarea{width:9em;min-width:0;font:inherit;font-size:13px;line-height:1.35;color:inherit;background:transparent;border:1px solid var(--border);border-radius:6px;padding:3px 6px;resize:none;overflow:hidden;display:block;box-sizing:border-box;}
.ex-hff textarea:focus{outline:2px solid var(--text);outline-offset:1px;}
.ex-hfc{font-size:10px;color:var(--muted);line-height:1.2;max-width:9em;}
.ex-hfo{font-size:14px;font-weight:700;padding-top:3px;}
.ex-hfx{font-size:12px;font-weight:600;margin:4px 0 0;} .ex-hfx[hidden]{display:none;}
.ex-hm{margin:10px 0 0;}
.ex-hm .ex-sh{font-size:13px;font-weight:600;}
.ex-hms{border:1px solid var(--border);border-radius:10px;padding:8px 10px;margin:6px 0;}
.ex-hms .ex-who{margin:0 0 4px;}
.ex-hmj{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:6px 0 0;} .ex-hmj .ex-cw{margin-left:0;}
html.alto-retro .ex-hff textarea,html.alto-retro .ex-hms{border-radius:0 !important;}
"""


CHECKS_CSS = """
.ex-pck{margin:10px 0 0;}
.ex-pck .ex-sh{display:flex;flex-wrap:wrap;gap:2px 8px;align-items:baseline;font-size:13px;font-weight:600;}
.ex-pcl{list-style:none;margin:4px 0 8px;padding:0;display:flex;flex-direction:column;gap:6px;}
.ex-pcl li{border:1px solid var(--border);border-radius:10px;padding:8px 10px;}
.ex-pcl li.on{border-color:var(--exc,var(--text));background:color-mix(in srgb,var(--exc,var(--text)) 10%,transparent);}
.ex-pcl label{display:flex;gap:8px;align-items:flex-start;font-size:13px;cursor:pointer;} .ex-pcl input{margin-top:3px;flex:none;}
html.alto-retro .ex-pcl li{border-radius:0 !important;}
"""


# A lead balance above the gate (applied only on a page where some element carries `balance`).
LEAD_PATCHES = [
    ("wrap.setAttribute('data-sb', e);\n",
     "wrap.setAttribute('data-sb', e);\n    (s.lb || []).forEach(function(B, k){ wrap.appendChild(balEl(sbView(c, e, {i: '#lead' + (k ? '#' + k : ''), bl: B}))); });\n"),
    ("var d = s.s; if(s.k !== 'e' || !d.sub) return; var st = sbGet(c, d.e), any = false;",
     "var d = s.s; if(s.k !== 'e' || !d.sub) return; var st = sbGet(c, d.e), any = false;\n"
     "    (d.lb || []).forEach(function(B, k){ var n0 = L.length; balOut(sbView(c, d.e, {i: '#lead' + (k ? '#' + k : ''), bl: B}), L, H, esc); for(var j = n0; j < L.length; j++) L[j] = '      ' + L[j]; });"),
]


# A GATED element (Luke 2026-12-13, "Duty ... is too confusing now"): the gate question is the first thing in the element's box, the lead balance and the
# element's cases list fold into one-line openers under it, then the P / D boxes, then the chosen option's parts. Applied only on a page that has one.
# Opener state is saved with the claim, under the element: o {l0, l1, c: 1 open | 0 closed}; absent = closed (a lead balance with a factor answered opens itself).
DECL_PATCHES = [
    ("sec.appendChild(argBox({F: argFlds(cf, cf, {t:[null, 'et', i]", "var gab = sec.appendChild(argBox({F: argFlds(cf, cf, {t:[null, 'et', i]"),
    ("if(s.s.sub) sbEl(c, i, s.s, sec); }", "if(s.s.sub) sbEl(c, i, s.s, sec, gab); }"),
    ("  function sbEl(c, i, s, sec){", r"""  function sbOpen(c, e, k, auto){ var o = sbGet(c, e).o || {}; return o[k] === undefined ? !!auto : !!o[k]; }
  function sbOpSet(c, e, k, v){ var x = sbPut(c, e); x.o = x.o || {}; x.o[k] = v ? 1 : 0; save(); }
  // a one-line opener over a folded block (a button with aria-expanded); `tk` is an optional span of small chips on the same line
  function sbOp(c, e, k, auto, body, sync){
    var w = el('div', 'ex-sbo'), row = el('div', 'ex-sbor'), b = el('button', 'ex-sbob'), tx = el('span', 'ex-sbot'), tk = el('span', 'ex-sbtk'), on = sbOpen(c, e, k, auto);
    b.type = 'button'; b.appendChild(el('span', 'ex-sbc', '▸')); b.appendChild(tx); b.setAttribute('aria-expanded', on ? 'true' : 'false'); b.setAttribute('data-sbo', k);
    body.classList.add('ex-sbox'); body.hidden = !on;
    b.onclick = function(){ var v = body.hidden; body.hidden = !v; b.setAttribute('aria-expanded', v ? 'true' : 'false'); sbOpSet(c, e, k, v); };
    row.appendChild(b); row.appendChild(tk); w.appendChild(row); w.appendChild(body); sync(tx, tk); w._sync = function(){ sync(tx, tk); }; return w; }
  function sbPlace(c, e, s, sec, wrap, ab){
    var st = sbGet(c, e), kids = [].slice.call(wrap.children), top = el('div', 'ex-sbtop'), ops = []; top.setAttribute('data-sb', e);
    kids.forEach(function(k){ if(k.classList.contains('ex-sbg') || k.classList.contains('ex-x2') || k.classList.contains('ex-cc') || k.classList.contains('ex-nb')) top.appendChild(k); });
    (s.lb || []).forEach(function(B, k){ var bl = kids.filter(function(x){ return x.classList.contains('ex-bal'); })[k]; if(!bl) return;
      var rb = ((st.r || {})[B.i.slice(B.i.indexOf('/') + 1)] || {}).bl || {}, auto = Object.keys(rb.bf || {}).length > 0;
      ops.push(sbOp(c, e, 'l' + k, auto, el('div'), function(tx){ tx.textContent = 'Unsure? Weigh: ' + B.t; })); ops[ops.length - 1].querySelector('.ex-sbox').appendChild(bl); });
    var cb = ab && ab.querySelector(':scope > .ex-cc');
    if(cb && cb.style.display !== 'none'){
      var bd = el('div'); bd.appendChild(cb); var op = sbOp(c, e, 'c', false, bd, function(tx, tk){
        var sp = [].slice.call(bd.querySelectorAll('.ex-sp')), tkd = sp.filter(function(x){ return x.querySelector('.ex-pm.on, .ex-dm.on'); });
        tx.textContent = 'Cases and Restatements (' + sp.length + ')' + (tkd.length ? ' · ' + tkd.length + ' ticked' : '');
        tk.textContent = ''; tkd.forEach(function(x){ var ch = x.querySelector('.ex-chip'); if(!ch) return; var cl = ch.cloneNode(true); cl.classList.remove('pon', 'ex-off');
          cl.addEventListener('keydown', function(ev){ if(ev.key === 'Enter'){ ev.preventDefault(); cl.click(); } }); tk.appendChild(cl); }); });
      try{ new MutationObserver(function(){ op._sync(); }).observe(bd, {childList: true}); }catch(x){}
      ops.push(op); }
    var hd = wrap.querySelector(':scope > .ex-lead'); if(hd && !st.g) hd.parentNode.removeChild(hd);
    var ref = ab || null; sec.insertBefore(top, ref); ops.forEach(function(o){ sec.insertBefore(o, ref); });
    if(wrap.firstChild) sec.appendChild(wrap); }
  function sbEl(c, i, s, sec, ab){"""),
    ("    sec.appendChild(wrap); }\n  function sbOut(", "    if(s.sg) sbPlace(c, e, s, sec, wrap, ab); else sec.appendChild(wrap); }\n  function sbOut("),
]

DECL_CSS = """
.ex-sbtop{margin:6px 0 2px;} .ex-sbtop .ex-sbg{margin-top:0;}
.ex-sbo{margin:4px 0;}
.ex-sbor{display:flex;flex-wrap:wrap;align-items:center;gap:2px 8px;}
.ex-sbob{display:inline-flex;align-items:baseline;gap:6px;background:none;border:0;padding:6px 0;margin:0;font:inherit;font-size:12.5px;font-weight:600;color:var(--muted);cursor:pointer;text-align:left;max-width:100%;}
.ex-sbob:hover{color:var(--text);} .ex-sbob:focus-visible{outline:2px solid var(--text);outline-offset:2px;border-radius:4px;}
.ex-sbc{display:inline-block;font-size:11px;} .ex-sbob[aria-expanded="true"] .ex-sbc{transform:rotate(90deg);}
.ex-sbtk{display:inline-flex;flex-wrap:wrap;gap:4px;min-width:0;} .ex-sbtk .ex-chip{font-size:10.5px;padding:1px 7px;}
.ex-sbox[hidden]{display:none;} .ex-sbo > .ex-sbox{padding-left:2px;}
"""

# A part's routes (applied only on a page where some part carries `routes`). Saved on the part's row: rt (picked option id); the picked option's own step is
# the row "<card>@<option id>" (t, d, df, ck, dk as any box, mo: 'l' | 'n').
ROUTES_PATCHES = [
    ("  function sbOut(c, s, L, H, esc, noteH){", r"""  function sbRt(c, e, sb){
    var R = sb.rt, r = sbRow(c, e, sb.i), cur = r.rt || null, w = el('div', 'ex-rt'), hd = el('div', 'ex-sbg');
    w.setAttribute('data-rt', sb.i); hd.appendChild(el('span', 'ex-sbq', R.t));
    hd.appendChild(sbBtns(R.t, R.o.map(function(o){ return [o.i, o.l]; }), cur, function(id){ var rr = sbRow(c, e, sb.i); if(rr.rt === id) delete rr.rt; else rr.rt = id; save(); keepDraw(); }));
    w.appendChild(hd); if(R.h) w.appendChild(el('div', 'ex-rth', R.h));
    var o = R.o.filter(function(x){ return x.i === cur; })[0]; if(!o) return w;
    var key = sb.i + '@' + o.i, rr = sbRow(c, e, key), st = el('div', 'ex-rts'), sh = el('div', 'ex-sh'), q = [];
    (o.c || []).forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) q.push([t, id]); });
    st.setAttribute('data-rts', o.i); sh.appendChild(el('span', '', o.l)); st.appendChild(sh); if(o.h) st.appendChild(el('div', 'ex-rth', o.h));
    st.appendChild(argBox({F: sbFlds(c, e, key), ph: 'Your analysis: ' + o.l.split(':')[0] + '…', lab: 'Your analysis of ' + o.l, t: o.l, all: q, own: c, anchor: sb.i}));
    var mo = rr.mo || '', ec = el('div', 'ex-ec slim k-' + (mo || 'open')), ev = el('div', 'ex-ecv'); ev.appendChild(el('span', 'ex-ecl', 'Conclusion'));
    ev.appendChild(sbBtns('Conclusion on ' + o.l, [['', 'Open'], ['l', 'Met'], ['n', 'Not met']], mo, function(k){ var x = sbRow(c, e, key); if(k) x.mo = k; else delete x.mo; save(); keepDraw(); }));
    ec.appendChild(ev); st.appendChild(ec); w.appendChild(st); return w; }
  function sbRtOut(c, e, sb, L, H, esc){
    var rows = sbGet(c, e).r || {}, r = rows[sb.i] || {}, o = sb.rt.o.filter(function(x){ return x.i === r.rt; })[0]; if(!o) return;
    var x = rows[sb.i + '@' + o.i] || {}, cl = x.mo === 'l' ? 'Met' : x.mo === 'n' ? 'Not met' : 'Open', tx = (x.t || '').trim(), qs = [];
    (x.ck || []).forEach(function(k){ var j = k.indexOf(':'), nm = chipName([k.slice(0, j), k.slice(j + 1)]), sa = seeAbove(c, k); if(nm) qs.push(nm + (sa ? ' — ' + sa : '')); });
    var ap = argPlan(c, tx, x.ck, x.dt, x.df, x.dk, '            ', esc), hl = sb.rt.t + ': ' + o.l;
    L.push('          ' + hl + ' — ' + cl);
    H.push('<div class="xnote"><b>' + esc(hl) + '</b> — ' + esc(cl) + (!ap && tx ? '<br>' + esc(tx).replace(/\n/g, '<br>') : '') + (!ap && qs.length ? '<br><i>' + esc(qs.join('; ')) + '</i>' : '') + '</div>');
    if(ap){ ap.L.forEach(function(l){ L.push(l); }); H.push(ap.H); }
    else { if(tx) L.push('            ' + tx.replace(/\s*\n\s*/g, '\n            ')); if(qs.length) L.push('            Cases and Restatements: ' + qs.join('; ')); } }
  function sbOut(c, s, L, H, esc, noteH){"""),
    ("        var au = sbAuto(c, e, sb, r), cur = r.mo || au,", "        if(sb.rt) row.appendChild(sbRt(c, e, sb));\n        var au = sbAuto(c, e, sb, r), cur = r.mo || au,"),
    (" } });\n  }\n  function txStages(c, cols){", "\n        if(sb.rt) sbRtOut(c, d.e, sb, L, H, esc); } });\n  }\n  function txStages(c, cols){"),
]

ROUTES_CSS = """
.ex-rt{margin:12px 0 0;padding-top:8px;border-top:1px dashed var(--border);}
.ex-rt > .ex-sbg{margin:0 0 6px;} .ex-rt .ex-cw{flex-wrap:wrap;min-width:0;max-width:100%;}
.ex-rt .ex-ln{text-align:left;max-width:100%;}
.ex-rts{border:1px solid var(--border);border-radius:10px;padding:8px 10px;margin:6px 0;}
.ex-rts > .ex-sh{font-size:13px;font-weight:600;letter-spacing:0;text-transform:none;color:var(--text);margin:0 0 2px;cursor:default;}
.ex-rth{margin:2px 0 7px;font-size:12.5px;line-height:1.4;color:var(--muted);white-space:pre-line;border:0;padding:0;}
.ex-rt > .ex-sbg .ex-ln{white-space:normal;}
html.alto-retro .ex-rts{border-radius:0 !important;}
"""


# A note on the element (applied only on a page where some element carries `note`): the banner above the analysis box, the same words beside the conclusion,
# once under the heading in Copy outline / PDF. Its chips are saved on the element's row "#note" (ck, dk).
NOTE_PATCHES = [
    ("  function sbBtns(label, opts, cur, pick){", r"""  function sbNoteEl(c, s, k){
    var n = s.nt, w = el('div', k === 't' ? 'ex-snt' : 'ex-snc'); w.setAttribute('role', 'note'); w.setAttribute('data-nt', k);
    w.appendChild(el('span', 'ex-snm', '⚖')); w.appendChild(el('span', 'ex-snx', k === 't' ? n.t : ' ' + n.t));
    if(k === 't' && n.c){ var q = []; n.c.forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t) q.push([t, id]); });
      if(q.length) w.appendChild(ccBlock(sbFlds(c, s.e, '#note'), q, c)); }
    return w; }
  function sbNoteOut(c, d, L, H, esc){
    var n = d.nt, x = (sbGet(c, d.e).r || {})['#note'] || {}, qs = [], seen = {};
    L.push('      ⚖ ' + n.t); H.push('<div class="xnote"><b>⚖ ' + esc(n.t) + '</b></div>');
    (x.ck || []).concat(x.dk || []).forEach(function(k){ if(seen[k]) return; seen[k] = 1; var j = k.indexOf(':'), nm = chipName([k.slice(0, j), k.slice(j + 1)]); if(nm) qs.push(nm); });
    if(qs.length){ L.push('      Cases and Restatements: ' + qs.join('; ')); H.push('<div class="xnote"><i>' + esc(qs.join('; ')) + '</i></div>'); } }
  function sbBtns(label, opts, cur, pick){"""),
    ("      if(ndi) sec.appendChild(el('div', 'ex-ndh', 'Not in dispute: mention it in a line below.'));\n      else { var cf = function(){ return c; };",
     "      if(s.s.nt && !isD && !ndi) sec.appendChild(sbNoteEl(c, s.s, 't'));\n      if(ndi) sec.appendChild(el('div', 'ex-ndh', 'Not in dispute: mention it in a line below.'));\n      else { var cf = function(){ return c; };"),
    # inserted after the Not-in-dispute box (then moved up under the label) so exam_inel's anchor on "'Conclusion'));\n      if(!isD){" stays intact
    ("ndl.appendChild(el('span', '', 'Not in dispute')); ecv.appendChild(ndl); }",
     "ndl.appendChild(el('span', '', 'Not in dispute')); ecv.appendChild(ndl); }\n      if(s.s.nt && !isD && !ndi) ecv.insertBefore(sbNoteEl(c, s.s, 'c'), ecv.children[1] || null);"),
    ("    var e = s.e, st = sbGet(c, e), wrap = el('div', 'ex-sbs');", "    if(!(s.sub || []).length && !s.sg && !(s.lb || []).length) return;      // a note alone has no parts to list\n    var e = s.e, st = sbGet(c, e), wrap = el('div', 'ex-sbs');"),
    ("      if(ap){ ap.L.forEach(function(l){ L.push(l); }); H.push(ap.H); }\n      else if(tx && !ndi){",
     "      if(s.k === 'e' && s.s.nt) sbNoteOut(c, s.s, L, H, esc);\n      if(ap){ ap.L.forEach(function(l){ L.push(l); }); H.push(ap.H); }\n      else if(tx && !ndi){"),
]

NOTE_CSS = """
.ex-snt{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 8px;margin:2px 0 10px;padding:9px 12px;border-left:5px solid var(--ecol,var(--text));background:color-mix(in srgb,var(--ecol,var(--text)) 12%,transparent);border-radius:0 8px 8px 0;font-size:16px;font-weight:700;line-height:1.3;min-width:0;max-width:100%;overflow-wrap:anywhere;}
.ex-snt .ex-snm{font-size:19px;line-height:1;} .ex-snt .ex-snx{min-width:0;flex:1 1 12em;}
.ex-snt .ex-cc{flex:1 1 100%;font-size:12.5px;font-weight:400;min-width:0;}
.ex-snc{display:block;margin:3px 0 5px;font-size:13px;font-weight:700;line-height:1.3;color:var(--ecol,var(--text));min-width:0;overflow-wrap:anywhere;}
html.alto-retro .ex-snt{border-radius:0 !important;}
"""


def apply(js: str, css: str, not_met: bool = False, gate: bool = False, checks: bool = False, multi: bool = False, hand: bool = False, lead: bool = False, decl: bool = False, routes: bool = False, side: bool = False, note: bool = False) -> tuple[str, str]:
    for old, new in PATCHES + (NOT_MET_PATCHES if not_met else []) + (GATE_PATCHES if gate else []) + (CHECKS_PATCHES if checks else []) + (SIDE_PATCHES if side else []) + (MULTI_PATCHES if multi else []) + (HAND_PATCHES + [HAND_OUT if checks else HAND_OUT_NOCK] if hand else []) + (LEAD_PATCHES if lead else []) + (DECL_PATCHES if decl else []) + (ROUTES_PATCHES if routes else []) + (SIDE_LATE if side else []) + (NOTE_PATCHES if note else []):
        if js.count(old) != 1:
            raise RuntimeError(f"exam subsections: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS + (CHECKS_CSS if checks else "") + (SIDE_CSS if side else "") + (HAND_CSS if hand else "") + (DECL_CSS if decl else "") + (ROUTES_CSS if routes else "") + (NOTE_CSS if note else "")
