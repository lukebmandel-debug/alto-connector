"""A local, test-only fixture shaped like the Criminal Law element page's Concepts section (B-1204-CONCEPTS):
numbered concepts, nested sub-concepts, and Debate leaves under them with a case line. Built from
samples/outline_brief.json only, with neutral invented wording; never a real account's data."""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# (parent concept, id, title as written, explanation, cases)
DEBATES = [
    ("revocation", "d1", "JUSTIFIABILITY OF REVOKING A FIRM OFFER", "Absolute value of a promise (<i>Lucy v. Zehmer</i>) vs. the offeror's freedom to walk away before acceptance, which is a much longer explanation that has to wrap.", ["lucy-v-zehmer"]),
    ("revocation", "d2", "Supremacy of the market's balance of interests", "Individuals don't decide the balance of harms; the market does.", []),
    ("revocation", "d3", "DeferenceToLegislativeBalanceOfInterestsWithAnUnbrokenNameThatMustWrapOnAPhone", "Legislature has the ultimate say: the code withdraws the rule where a purpose excludes it.", ["lucy-v-zehmer"]),
    ("mirror-image", "d4", "Proportionality", "Legislatively predetermined balance; no acceptance by silence.", []),
]


def brief():
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    for n in d["nodes"]:
        n["entity_ids"] = ["formation"] if n["id"] in ("offer", "revocation", "acceptance", "mirror-image") else \
            [e for e in (n.get("entity_ids") or []) if e != "formation"]
    by = {n["id"]: i for i, n in enumerate(d["nodes"])}
    for par, i, t, desc, cases in reversed(DEBATES):
        p = d["nodes"][by[par]]
        d["nodes"].insert(by[par] + 1, {"id": i, "act": p.get("act", 0), "parent": par, "tag": "Debate", "title": t,
                                        "desc": desc, "entity_ids": ["formation"], "axis1_values": cases})
        by = {n["id"]: k for k, n in enumerate(d["nodes"])}
    return copy.deepcopy(d)


def page(data=None):
    from alto.build.builder import build_timeline, load_brief
    return build_timeline(*load_brief(data or brief()))[0]
