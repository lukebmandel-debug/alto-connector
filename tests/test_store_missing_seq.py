"""A node stored without `_seq` (Civ Pro lost it on 291 nodes, 2026-12-06) must not
crash put_nodes: the manual-edit fold failed with KeyError '_seq' and the owner's
page edits never reached the draft."""
import json

from alto.store.local import LocalStore


def test_put_nodes_keeps_going_when_seq_missing(tmp_path):
    st = LocalStore(tmp_path)
    st.put_nodes("u", "t", [{"id": "a", "desc": "x"}, {"id": "b", "desc": "y"}])
    f = st._p("u", "timelines", "t", "nodes", "a.json", mkdir=False)
    doc = json.loads(f.read_text()); doc.pop("_seq"); f.write_text(json.dumps(doc))
    st.put_nodes("u", "t", [{"id": "a", "desc": "edited"}])
    by = {n["id"]: n for n in st.list_nodes("u", "t")}
    assert by["a"]["desc"] == "edited" and by["a"].get("_seq", 0) == 0
    assert by["b"]["_seq"] == 2
