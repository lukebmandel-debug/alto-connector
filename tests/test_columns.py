"""The Met / Not met two-column block (Section.columns, alto/build/columns.py)."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.brief import BriefError  # noqa: E402
from alto.build.columns import check_columns  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")

COLS = {"met": [{"text": "A definite promise reaches the offeree.", "chips": ["carbolic", "rst-24", "no-such"]},
                {"text": "The terms are certain."}],
        "not_met": [{"text": "A price quote only invites a deal.", "chips": ["hamer"]}]}


def _d(cols=COLS):
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    d["brief"]["axes"].append({"label": "Restatement Provisions", "singular": "Provision", "values": [
        {"id": "rst-24", "name": "§ 24 Offer defined", "symbol_svg": "",
         "sections": [{"h": "Rule", "t": "A manifestation of willingness to bargain."}]}]})
    d["nodes"][0]["sections"].append({"h": "Field of play", "t": "", "columns": json.loads(json.dumps(cols))})
    return d


def _build(d):
    return build_timeline(*load_brief(d))


def test_the_data_carries_both_sides_and_resolves_chips():
    html, rep = _build(_d())
    m = re.search(r'<script id="alto-mc-data">window._ALTO_MC=(.*?);</script>', html)
    cols = json.loads(m.group(1).replace("<\\/", "</"))["n-formation-1"]
    assert [c["h"] for c in cols] == ["Met", "Not met"]
    assert cols[0]["n"][0]["q"] == [["env", "carbolic"], ["theme", "rst-24"]]
    assert any("no-such" in w for w in rep["warnings"])
    assert 'data-amc="n-formation-1"' in html


def test_a_page_without_columns_carries_none_of_it():
    html, _ = _build(json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8")))
    assert "alto-mc" not in html


@pytest.mark.parametrize("bad", [{"met": []}, {"met": [{"text": ""}]}, {"met": [{"text": "a", "x": 1}]},
                                 {"yes": [{"text": "a"}]}, {"met": [{"text": "a", "chips": "carbolic"}]}])
def test_a_bad_block_is_refused(bad):
    with pytest.raises(BriefError):
        check_columns(bad, "x")


def test_a_section_with_a_tree_and_columns_is_refused():
    d = _d()
    d["nodes"][0]["sections"][-1]["tree"] = {"nodes": [{"id": "q", "title": "Q"}]}
    with pytest.raises(BriefError, match="one of"):
        _build(d)


@pytest.mark.parametrize("w,h,phone,side", [(1440, 900, False, True), (390, 844, True, False), (844, 390, True, True)])
def test_the_columns_show_stack_on_a_phone_open_chips_and_print(tmp_path, w, h, phone, side):
    f = tmp_path / "t.html"
    f.write_text(_build(_d())[0], encoding="utf-8")
    with sync_api.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except sync_api.Error as e:
            if "Executable doesn't exist" in str(e):
                pytest.skip("webkit is not installed here")
            raise
        pg = b.new_page(viewport={"width": w, "height": h}, has_touch=phone, is_mobile=phone)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1000)
        pg.evaluate("showDetail('node', 'formation')")
        pg.wait_for_timeout(600)
        cols = pg.locator("#detail-content .amc-col")
        assert cols.count() == 2
        a, c = cols.nth(0).bounding_box(), cols.nth(1).bounding_box()
        assert (abs(a["y"] - c["y"]) < 2) if side else (c["y"] >= a["y"] + a["height"])
        assert c["x"] + c["width"] <= w + 1
        assert pg.locator("#detail-content .amc .adt-case").count() == 3
        pg.emulate_media(media="print")
        pg.wait_for_timeout(200)
        a, c = cols.nth(0).bounding_box(), cols.nth(1).bounding_box()
        assert abs(a["y"] - c["y"]) < 2
        pg.emulate_media(media="screen")
        pg.locator("#detail-content .amc .adt-case[data-chip-id='rst-24']").click()
        pg.wait_for_timeout(600)
        assert "willingness to bargain" in pg.evaluate("document.getElementById('detail-page').innerText")
        assert not errs
        b.close()
