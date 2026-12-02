"""Cards without an entity chip are named (alto/build/element_chips.py)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import element_chips as ec  # noqa: E402

BRIEF = {"entities": [{"id": "duty", "name": "Duty"}], "entity_axis_singular": "Element",
         "acts": [{"label": "Negligence"}, {"label": "Products"}]}
NODES = [{"id": "neg", "act": 0, "entity_ids": ["duty"]},
         {"id": "late", "act": 0},                                  # a top card added later
         {"id": "kid", "act": 0, "parent": "neg", "entity_ids": ["duty"]},
         {"id": "grandkid", "act": 0, "parent": "kid"},
         {"id": "prod", "act": 1},
         {"id": "defect", "act": 1, "parent": "prod", "entity_ids": []}]


def test_untagged_cards_come_in_reading_order():
    assert ec.untagged(BRIEF, NODES) == ["grandkid", "late", "prod", "defect"]


def test_a_page_without_entities_says_nothing():
    assert ec.warnings({"entities": []}, NODES) == [] and ec.added_note({}, NODES) == ([], "")


def test_the_build_warning_names_the_cards_where_it_stops_and_the_bare_units():
    count, stops, units = ec.warnings(BRIEF, NODES, {"grandkid": "1.a.1"})
    assert count.startswith("4 card(s) have no Element chip: grandkid (1.a.1), late, prod, defect.")
    assert "stops at grandkid (1.a.1): 4 card(s) in a row" in stops and "through defect" in stops
    assert "no card in unit(s) 2 (Products)" in units


def test_the_add_nodes_note_lists_only_the_cards_just_sent():
    ids, note = ec.added_note(BRIEF, [NODES[0], NODES[1]])
    assert ids == ["late"] and "set_entities" in note and "late" in note
    assert ec.added_note(BRIEF, [NODES[0]]) == ([], "")


def test_the_tools_report_the_gap(tmp_path):
    from alto import mcp_server as srv
    from alto.store.local import LocalStore
    sample = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    nodes = sample["nodes"]
    for n in nodes:
        n["entity_ids"] = n.get("entity_ids") or ["formation"]
    bare = nodes[-1]
    bare.pop("entity_ids")
    srv.set_store(LocalStore(tmp_path))
    try:
        pid = srv.create_project("Law School", "1L year", "studying")["project_id"]
        t = srv.create_timeline(pid, sample["brief"])["timeline_id"]
        srv.record_materials_consent(t, [{"name": "notes.pdf", "kind": "notes"}], True)
        srv.set_entities(t, sample["brief"]["entities"])
        r = srv.add_nodes(t, nodes)
        assert r["cards_without_element_chip"] == [bare["id"]]
        assert any(bare["id"] in w and "set_entities" in w for w in r["warnings"])
        assert any("have no" in w and bare["id"] in w for w in srv.get_timeline(t)["element_chip_gap"])
        srv.add_connections(t, sample.get("connections") or [])
        built = srv.build_timeline(t)
        assert any("have no" in w and bare["id"] in w for w in built["warnings"]), built
        bare["entity_ids"] = ["formation"]
        assert "cards_without_element_chip" not in srv.add_nodes(t, nodes)
        assert "element_chip_gap" not in srv.get_timeline(t)
    finally:
        srv.set_store(None)
