"""placement `line_from`: a card's tree line leaves another card; where the card stands, its
numbering and its real parent do not change."""
import copy
import json
import re
from pathlib import Path

from alto.build.builder import build_timeline, load_brief

ROOT = Path(__file__).resolve().parent.parent
BASE = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))


def _build(hint=None, layout="tree"):
    d = copy.deepcopy(BASE)
    d["brief"]["layout"] = layout
    if hint is not None:
        d["brief"]["placement"] = {"revocation": hint}
    html, report = build_timeline(*load_brief(d))
    return html, report


def _line_from(html):
    m = re.search(r"window\._ALTO_LINE_FROM=(\{[^}]*\});", html)
    return json.loads(m.group(1)) if m else None


def test_the_line_leaves_the_named_card_and_nothing_else_moves():
    plain, _ = _build()
    moved, _ = _build({"line_from": "definiteness"})
    assert _line_from(plain) is None
    assert _line_from(moved) == {"revocation": "definiteness"}
    # the only difference in the page is that map: cards, numbers, CONNECTIONS (the real parent) are identical
    assert moved.replace('window._ALTO_LINE_FROM={"revocation": "definiteness"};', "") == plain
    assert re.search(r'"offer",\s*"revocation",\s*"spine"', moved)   # the real parent link stays
    # the page draws a spine line from the mapped card
    assert "_ALTO_LINE_FROM[toId]" in moved


def test_null_a_missing_card_and_the_card_itself_leave_the_normal_line():
    plain, _ = _build()
    for hint in ({"line_from": None}, {"line_from": "nope"}, {"line_from": "revocation"}):
        html, rep = _build(hint)
        assert _line_from(html) is None
        if hint["line_from"]:
            assert any("line_from" in w for w in rep.get("warnings", [])), rep.get("warnings")


def test_flow_layout_keeps_the_normal_line():
    html, _ = _build({"line_from": "definiteness"}, layout="flow")
    assert _line_from(html) is None
