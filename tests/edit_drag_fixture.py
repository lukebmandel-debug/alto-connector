"""An outline shaped like Luke's Criminal Law unit 15 (B-1204-EDITDRAG, 2026-12-04): a parent card
("Durham Product Test", 15.b.1) with one child (15.b.1.1) moved under it, and the owner's drag offsets
(brief.placement) as his page had them. Made-up card text of the same lengths."""
import copy

_W = "lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore".split()


def _txt(n, seed):
    return " ".join(_W[(seed + i) % len(_W)] for i in range(n)).capitalize() + "."


NODES = [
    ("s21", None, "Section 21", "Insanity", 18),
    ("s21-over", "s21", "Overview", "Overview of the Insanity Defense", 30),
    ("s21-tests", "s21", "Tests", "Insanity Defense Tests", 14),
    ("s21-mn", "s21-dur", "Test", "M'Naghten Test", 13),
    ("s21-ii", "s21-mpc", "Test", "Irresistible Impulse Test", 10),
    ("s21-dur", "s21-tests", "Test", "Durham Product Test", 18),
    ("s21-mpc", "s21-tests", "Test", "MPC (ALI) Test", 12),
    ("s21-ali", "s21-tests", "Test", "Earlier ALI Formulation", 16),
    ("s21-fed", "s21-tests", "Test", "Federal Test", 16),
    ("s21-prac", "s21", "Consequences", "Practical Consequences of the Insanity Verdict", 22),
    ("s21-gbmi", "s21", "Verdict", "Guilty But Mentally Ill (GBMI)", 26),
]
PLACEMENT = {"s21-mn": {"order": 1, "shift": [4, -3]}, "s21-ii": {"order": 1}, "s21-ali": {"shift": [571, -210]},
             "s21-fed": {"shift": [346, -224]}, "s21-mpc": {"shift": [-230, 45]}, "s21-dur": {"shift": [43, 65]},
             "s21-over": {"shift": [-560, 12]}, "s21-tests": {"shift": [-118, -205]}, "s21-prac": {"shift": [316, -1038]},
             "s21-gbmi": {"shift": [672, -1300]}}


def brief(placement=True, extend=False, unfiled=False):
    """unfiled: M'Naghten and Irresistible Impulse still under "Insanity Defense Tests", before Luke re-filed them
    (rp|) under Durham and MPC, with no hints of their own: the session of the incident starts there."""
    nodes = []
    for k, (i, p, tag, title, n) in enumerate(NODES):
        nd = {"id": i, "act": 0, "tag": tag, "title": title, "desc": _txt(n, k), "entity_ids": ["e-mdd"],
              "sections": [{"h": "From the outline", "t": _txt(40, k)}]}
        if unfiled and i in ("s21-mn", "s21-ii"):
            p = "s21-tests"
        if p:
            nd["parent"] = p
        nodes.append(nd)
    b = {"title": "Criminal Law", "subject": "Criminal Law", "timeline_id": "crim-drag", "mode": "outline",
         "node_noun": "Concept", "period_noun": "Unit", "entity_axis_label": "Elements", "entity_axis_singular": "Element",
         "acts": [{"label": "Insanity", "short": "Insanity", "summary": _txt(30, 3)},
                  {"label": "Defensive Force", "short": "Defensive Force", "summary": _txt(30, 5)}],
         "relations": [{"key": "spine", "label": "Outline"}],
         "entities": [{"id": "e-mdd", "name": "Mental disease or defect", "sections": [{"h": "From the outline", "t": _txt(20, 1)}]}]}
    nodes += [{"id": "s18", "act": 1, "tag": "Section 18", "title": "Defensive Force", "desc": _txt(16, 2), "entity_ids": ["e-mdd"]},
              {"id": "s18-trig", "act": 1, "parent": "s18", "tag": "Trigger", "title": "Triggering Conditions", "desc": _txt(14, 4), "entity_ids": ["e-mdd"]}]
    if placement:
        b["placement"] = copy.deepcopy(PLACEMENT)
        if unfiled:
            for i in ("s21-mn", "s21-ii"):
                b["placement"].pop(i, None)
    if extend:
        b["extend"] = True
    return {"brief": b, "nodes": nodes, "connections": []}
