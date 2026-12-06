"""A citation link never starts inside a longer citation, and links the whole
citation to the right page (Luke 2026-12-06: "Rule 54(d)(2)" rendered as
"Rule 5" + a link on "4(d)"). The detail-page linker (detail_extras.AUTOLINK)
runs in a real browser on a stub page."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import load_brief  # noqa: E402
from alto.build import detail_extras as dx  # noqa: E402

VALUES = [
    {"id": "frcp-4d", "name": "Fed. R. Civ. P. 4(d)", "aliases": ["Rule 4(d)", "4(d)", "4(d)(1)"]},
    {"id": "frcp-8a", "name": "Fed. R. Civ. P. 8(a)", "aliases": ["Rule 8(a)", "Rule 8"]},
    {"id": "frcp-16", "name": "Fed. R. Civ. P. 16", "aliases": ["Rule 16"]},
    {"id": "frcp-23", "name": "Fed. R. Civ. P. 23", "aliases": ["Rule 23"]},
    {"id": "frcp-50", "name": "Fed. R. Civ. P. 50", "aliases": ["Rule 50"]},
    {"id": "frcp-52", "name": "Fed. R. Civ. P. 52", "aliases": ["Rule 52"]},
    {"id": "frcp-54b", "name": "Fed. R. Civ. P. 54(b)", "aliases": ["Rule 54(b)", "Rule 54"]},
    {"id": "frcp-59", "name": "Fed. R. Civ. P. 59", "aliases": ["Rule 59"]},
    {"id": "frcp-28", "name": "Fed. R. Civ. P. 28", "aliases": ["Rule 28"]},
    {"id": "frcp-32", "name": "Fed. R. Civ. P. 32", "aliases": ["Rule 32"]},
    {"id": "frap-3", "name": "Fed. R. App. P. 3", "aliases": ["FRAP 3"]},
    {"id": "frap-4", "name": "Fed. R. App. P. 4", "aliases": ["FRAP 4"]},
    {"id": "usc-1292", "name": "28 U.S.C. § 1292", "aliases": ["§ 1292"]},
    {"id": "usc-1332", "name": "28 U.S.C. § 1332", "aliases": []},
    {"id": "fre-103", "name": "Fed. R. Evid. 103", "aliases": ["FRE 103"]},
    {"id": "const-art-3", "name": "U.S. Const. art. III", "aliases": ["Article III"]},
]
TEXT = ("A claim must be made by motion under Rule 54(d)(2), as provided in "
        "Rule 54(d)(2)(D). Waiver under 4(d) or Rule 4(d)(1); appeal under "
        "§ 1292(a)(1); Rule 23(c)(2)(B) notice; Rule 8(b) denials; Rule 54(b)(1).")


def _table(extra=()):
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    d["brief"]["axes"].append({"label": "Statutes & Rules", "singular": "Section",
                               "values": [dict(v) for v in VALUES + list(extra)]})
    d["brief"]["autolink"] = ["env", "theme"]
    b, _, _ = load_brief({"brief": d["brief"]})
    return dx.autolink_table(b)


def _links(page, table, text, show=("node", "x")):
    page.set_content("<div id='detail-content'><p></p></div><script>window.showDetail=function(){};"
                     "window._ALTO_AUTOLINK=" + json.dumps(table) + ";</script>" + dx.AUTOLINK)
    page.evaluate("([t, ty, id]) => { document.querySelector('#detail-content p').textContent = t;"
                  " showDetail(ty, id); }", [text, *show])
    return page.evaluate("() => Array.from(document.querySelectorAll('#detail-content .autolink'))"
                         ".map(e => [e.textContent, e.getAttribute('data-sd-id')])")


@pytest.fixture(scope="module")
def page():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()          # Luke reads in Safari
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b.new_page()
        b.close()


def test_the_table_carries_each_rules_citation_and_family():
    t = _table()
    assert t["cite"]["frcp-54b"] == "54(b)" and t["cite"]["frcp-23"] == "23"
    assert t["rk"]["R:54(b)"] == "frcp-54b" and t["rk"]["A:4"] == "frap-4"
    assert t["fam"]["frap-3"] == "A" and t["fam"]["usc-1292"] == "S"


def test_an_alias_never_matches_inside_a_longer_cite(page):
    got = _links(page, _table(), TEXT)
    # Rule 54(d)(2) links nowhere (no 54(d) page; "Rule 54" is the 54(b)
    # page), and Rule 8(b) is not the Rule 8(a) page.
    assert got == [["4(d)", "frcp-4d"], ["Rule 4(d)(1)", "frcp-4d"], ["§ 1292(a)(1)", "usc-1292"],
                   ["Rule 23(c)(2)(B)", "frcp-23"], ["Rule 54(b)(1)", "frcp-54b"]]


def test_the_longest_citation_wins_when_its_page_exists(page):
    got = _links(page, _table([{"id": "frcp-54d", "name": "Fed. R. Civ. P. 54(d)",
                                "aliases": ["Rule 54(d)"]}]), TEXT)
    assert got[:2] == [["Rule 54(d)(2)", "frcp-54d"], ["Rule 54(d)(2)(D)", "frcp-54d"]]


def test_lists_bare_subdivisions_and_other_acts(page):
    got = _links(page, _table(), "Extend the time under Rules 50(b) and (d), 52(b), 59(b), (d), and (e). "
                 "Good cause under 16(b)(4). Defined under 16(f)(3) 1 of the Securities Act; "
                 "section 2(a)(1) of the Securities Act; jurisdiction under section 1332(a) or (d).")
    assert got == [["Rules 50(b)", "frcp-50"], ["(d)", "frcp-50"], ["52(b)", "frcp-52"], ["59(b)", "frcp-59"],
                   ["(d)", "frcp-59"], ["(e)", "frcp-59"], ["16(b)(4)", "frcp-16"],
                   ["section 1332(a)", "usc-1332"], ["(d)", "usc-1332"]]


def test_a_rule_quoted_on_another_rule_sets_page_is_of_that_set(page):
    got = _links(page, _table(), "the time Rule 4 allows; an order described in Rule 4(a)(4)(A).",
                 show=("theme", "frap-3"))
    assert got == [["Rule 4", "frap-4"], ["Rule 4(a)(4)(A)", "frap-4"]]


def test_ranges_and_rules_quoted_on_a_statute_page(page):
    got = _links(page, _table(), "Depositions (Rules 28-32). Parties joined under Rule 50 or 52. A non-Article III body. Except Rules 103 and 615. Same effect under FRAP 4(a)(4); not FRE 4(d).",
                 show=("theme", "usc-1332"))
    assert got == [["Rules 28", "frcp-28"], ["32", "frcp-32"], ["Rule 50", "frcp-50"], ["52", "frcp-52"],
                   ["Article III", "const-art-3"], ["Rules 103", "fre-103"], ["FRAP 4(a)(4)", "frap-4"]]
