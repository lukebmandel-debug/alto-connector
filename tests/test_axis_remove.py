"""set_axis_values(remove=[...]): a value no card carries is deleted (its page and index row go with it); one still on a card,
or one the axis does not hold, is refused and nothing changes. Board B-1129-AXIS-REMOVE (merging two case chips left an orphan)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alto import mcp_server as M  # noqa: E402


@pytest.fixture()
def tid():
    pid = M.create_project("Civ Pro", "1L", "studying")["project_id"]
    t = M.create_timeline(pid, {"title": "Civ Pro", "timeline_id": "cp", "mode": "outline", "columns": 5, "node_noun": "Concept",
                                "acts": [{"label": "UNIT ONE"}, {"label": "UNIT TWO"}], "relations": [{"key": "spine", "label": "Contains"}]})
    assert not t.get("error"), t
    M.record_materials_consent(t["timeline_id"], ["my own outline"], True)
    r = M.set_axis_values(t["timeline_id"], 1, "Cases", "Case", [{"id": "cohen", "name": "Cohen"},
                                                              {"id": "cohen-beneficial", "name": "Cohen v. Beneficial"}], hide_nav=True)
    assert not r.get("error"), r
    r = M.add_nodes(t["timeline_id"], [{"id": "n1", "act": 0, "tag": "Rule", "title": "Erie", "desc": "d", "axis1_values": ["cohen"]}])
    assert not r.get("error"), r
    return t["timeline_id"]


def _ids(tid):
    return [v["id"] for v in M.get_timeline(tid)["brief"]["axes"][0]["values"]]


def test_an_unused_value_is_removed(tid):
    r = M.set_axis_values(tid, 1, remove=["cohen-beneficial"])
    assert not r.get("error") and r["removed"] == ["cohen-beneficial"] and r["values"] == 1, r
    assert _ids(tid) == ["cohen"]


def test_a_value_on_a_card_is_refused_and_the_card_named(tid):
    r = M.set_axis_values(tid, 1, remove=["cohen", "cohen-beneficial"])
    assert r.get("error") == "value_in_use" and r["in_use"] == {"cohen": ["n1"]} and "n1" in r["message"], r
    assert _ids(tid) == ["cohen", "cohen-beneficial"]


def test_an_unknown_value_is_refused(tid):
    r = M.set_axis_values(tid, 1, remove=["nope"])
    assert r.get("error") == "unknown_value" and "nope" in r["message"], r
    assert _ids(tid) == ["cohen", "cohen-beneficial"]


def test_unreadable_cards_refuse_and_change_nothing(tid, monkeypatch):
    doc = M.get_store().get_timeline(M.uid(), tid)
    monkeypatch.setattr(M, "_timeline_or_error", lambda t: ({k: v for k, v in doc.items() if k != "nodes"}, None))
    def boom(*a, **k):
        raise OSError("disk gone")
    monkeypatch.setattr(type(M.get_store()), "list_nodes", boom)
    r = M.set_axis_values(tid, 1, remove=["cohen-beneficial"])
    assert r.get("error") == "nodes_unreadable" and "nothing was removed" in r["message"], r
    monkeypatch.undo()
    assert _ids(tid) == ["cohen", "cohen-beneficial"]
