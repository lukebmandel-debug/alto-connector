"""Exam Mode's "Also consider" lines (recs P9 and P11, Luke 2026-12-14): a folded row in a claim's Conclusion box naming neighbouring claims the facts may
point at, each with the fact that triggers it and the one-sentence reason it fails. Every word comes from the caller (his notes).

A claim may carry
    consider: [{id, if, name, why, open?: <exam claim card id>, blank_d?: true, copy?: true}]
`if` is the trigger as a short question ("Something crossed onto land?"), `name` the neighbouring claim ("Trespass to land"), `why` one sentence on why it
fails here ("fails without intent to enter; an accidental entry is negligence."). Three ways to leave a line: untouched (nothing prints); "Set aside" (the
sentence "<name>: <why>" is added under the claim's conclusion, editable, and prints with it); "Open as a claim" (only when `open` names another claim of this
exam: a new claim of that type with this claim's plaintiff, defendant, "for" and event, nothing else; `blank_d: true` leaves the defendant empty, for an
employer or host who is a different person; `copy: true`, with `open`, makes the button "Duplicate as <name>": the new claim also carries over everything done in every stage whose definition is identical in both types, and nothing in the others). Saved on the claim as ac: {line id: {k: "s", t: text} | {k: "o", u: new claim id}}.
Pages whose claims carry no `consider` get no row."""
import re

MAX_LINES = 12
_ID = re.compile(r"^[A-Za-z0-9_.-]{1,60}$")


def check(claim: dict) -> None:
    from .brief import BriefError
    v = claim.get("consider")
    if v is None:
        return
    where = f"exam.claims {claim.get('card')}: consider"
    shape = f"{where} is a list of 1-{MAX_LINES} {{id, if, name, why, open?: claim card id, blank_d?: true, copy?: true}}"
    if not isinstance(v, list) or not 1 <= len(v) <= MAX_LINES:
        raise BriefError(shape)
    seen = set()
    for x in v:
        if not isinstance(x, dict) or not set(x) <= {"id", "if", "name", "why", "open", "blank_d", "copy"} or not isinstance(x.get("id"), str) or not _ID.match(x["id"]) or x["id"] in seen:
            raise BriefError(shape + " (ids are unique)")
        seen.add(x["id"])
        for k, n in (("if", 120), ("name", 60), ("why", 240)):
            if not isinstance(x.get(k), str) or not x[k].strip() or len(x[k]) > n:
                raise BriefError(f"{where} {x['id']}: {k} is text of at most {n} characters")
        if "open" in x and (not isinstance(x["open"], str) or not x["open"] or x["open"] == claim.get("card")):
            raise BriefError(f"{where} {x['id']}: open is the card id of another claim in this exam")
        if "blank_d" in x and x["blank_d"] is not True:
            raise BriefError(f"{where} {x['id']}: blank_d is true or left out")
        if "copy" in x and (x["copy"] is not True or "open" not in x):
            raise BriefError(f"{where} {x['id']}: copy is true, and only with open")


def check_exam(exam: dict) -> None:
    from .brief import BriefError
    cards = {c["card"] for c in exam["claims"]}
    for c in exam["claims"]:
        for x in c.get("consider") or []:
            if x.get("open") and x["open"] not in cards:
                raise BriefError(f"exam.claims {c['card']}: consider {x['id']}: open {x['open']} is not a claim in this exam")


def data(spec: dict) -> list:
    return [{"i": x["id"], "w": x["if"].strip(), "n": x["name"].strip(), "y": x["why"].strip(), **({"o": x["open"]} if x.get("open") else {}), **({"b": 1} if x.get("blank_d") else {}), **({"cp": 1} if x.get("copy") else {})}
            for x in spec.get("consider") or []]
