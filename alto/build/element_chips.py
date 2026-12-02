"""Which cards carry no chip from the entity axis (a page's element chips).

A page with entities should have every card tagged with at least one: cards
added in later passes were going untagged, and the chip set was never grown,
with nothing saying so. add_nodes, build_timeline and get_timeline now do.
Reads the stored dicts (brief, nodes); no build needed.
"""
from __future__ import annotations

MAX_LISTED = 300

RULE = ("An element chip marks the element the card's question is about (its exam issue "
        "heading): the top card of a doctrine carries the full checklist, every other card "
        "1-2, every card at least one. Elements are requirements, never categories.")


def _noun(brief: dict) -> str:
    return str(brief.get("entity_axis_singular") or "entity").strip() or "entity"


def in_order(nodes: list) -> list:
    """Cards as the outline reads them: by unit, each card before its children."""
    ids = {n.get("id") for n in nodes}
    kids, tops = {}, []
    for n in nodes:
        p = n.get("parent")
        if p and p in ids and p != n.get("id"):
            kids.setdefault(p, []).append(n)
        else:
            tops.append(n)
    tops.sort(key=lambda n: n.get("act") or 0)
    out, seen, stack = [], set(), list(reversed(tops))
    while stack:
        n = stack.pop()
        if n.get("id") in seen:
            continue
        seen.add(n.get("id"))
        out.append(n)
        stack.extend(reversed(kids.get(n.get("id"), [])))
    return out + [n for n in nodes if n.get("id") not in seen]


def untagged(brief: dict, nodes: list) -> list:
    """Ids of the cards with no entity chip, in reading order ([] on a page without entities)."""
    if not (brief or {}).get("entities"):
        return []
    return [n["id"] for n in in_order(nodes) if not n.get("entity_ids")]


def _names(ids: list, numbers: dict) -> str:
    out = ", ".join(f"{i} ({numbers[i]})" if numbers.get(i) else i for i in ids[:MAX_LISTED])
    return out + (f", and {len(ids) - MAX_LISTED} more" if len(ids) > MAX_LISTED else "")


def added_note(brief: dict, sent: list, numbers: dict | None = None) -> tuple:
    """For add_nodes: (ids of the cards just sent that have no chip, warning or "")."""
    ids = untagged(brief, sent)
    if not ids:
        return [], ""
    s = _noun(brief)
    return ids, (f"{len(ids)} card(s) just added or updated have no {s} chip (entity_ids): "
                 f"{_names(ids, numbers or {})}. Tag each with the {s}(s) it turns on, or if none "
                 f"fits add a new {s} with set_entities. {RULE}")


def warnings(brief: dict, nodes: list, numbers: dict | None = None) -> list:
    """For build_timeline and get_timeline: the whole page's gap, in plain lines."""
    ids = untagged(brief, nodes)
    if not ids:
        return []
    numbers, s = numbers or {}, _noun(brief)
    out = [f"{len(ids)} card(s) have no {s} chip: {_names(ids, numbers)}. Tag them (entity_ids) "
           f"or grow the set with set_entities. {RULE}"]
    order, gone = in_order(nodes), set(ids)
    start = next(i for i, n in enumerate(order) if n["id"] in gone)
    run = []
    for n in order[start:]:
        if n["id"] not in gone:
            break
        run.append(n["id"])
    out.append(f"{s} tagging first stops at {_names(run[:1], numbers)}: {len(run)} card(s) in a row "
               f"have none, through {_names(run[-1:], numbers)}.")
    units = {}
    for n in nodes:
        a = n.get("act") or 0
        units[a] = units.get(a, False) or bool(n.get("entity_ids"))
    bare = sorted(a for a, tagged in units.items() if not tagged)
    if bare:
        acts = brief.get("acts") or []
        label = lambda a: str((acts[a] or {}).get("label") or "") if 0 <= a < len(acts) else ""
        names = ", ".join(f"{a + 1} ({label(a)})" if label(a) else str(a + 1) for a in bare)
        out.append(f"The {s} set covers only some units: no card in unit(s) {names} has a {s} chip. "
                   f"Add the {s}s that material needs with set_entities.")
    return out
