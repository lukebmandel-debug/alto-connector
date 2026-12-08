"""A generated short form of a case ("Case" for Case v. State Farm) links only
where it reads as that case (Luke 2026-12-08: in Civ Pro's Citation field
"Case management" linked "Case" to Case v. State Farm). Every string below is
from Luke's own timelines (the Board's audit, ORG/notes-art/autolink-audit).
The detail-page linker (detail_extras.AUTOLINK) runs in a real browser."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import load_brief  # noqa: E402
from alto.build import detail_extras as dx  # noqa: E402

CASES = ["Case v. State Farm", "Title v. Rutter", "U.S. v. Jones", "Burden v. Smith", "Montana v. Kelly",
         "Martin v. Wilks", "Walker v. Armco Steel", "Marcelli v. Walker (6th Cir. 2009)", "Swift v. Tyson", "Robinson v. California",
         "States v. Peoni", "Tolan v. Cotton", "Winter v. NRDC", "Hanna v. Plumer", "Ragan v. Merchants",
         "Lambert v. California", "Erie v. Tompkins", "Ross v. Bernhard", "Frank v. United States",
         "Globe v. Stout", "Hurley v. Eddingfield", "O'Neill v. Montefiore", "Van Vacter v. Hierholzer", "Bond v. Otis Elevator Co.",
         "Mullane v. Central Hanover Bank & Trust Co. (1950)"]
VALUES = [{"id": c.split(" v. ")[0].lower().replace(" ", "-").replace("'", "").replace(".", ""), "name": c} for c in CASES]
# the page's own prose: these words also appear in lower case, so they are ordinary words here
PROSE = [{"id": "n1", "desc": "In this case the title and the burden of proof; two states; a swift post-seizure hearing."},
         {"id": "n2", "desc": "From your roadmap notes — MPC sections assigned (Robinson Appendix)"}]

NOT = ["Case management", "Case Management (Rule 16)", "Case set for trial: either party files", "Judge Can Take Away Case From Jury",
       "Title VII backpay is equitable", "Smith v. Kansas City Title & Trust Co. (1921)",
       "Dual nationals treated as U.S. citizens.", "Federal Arbitration Act (FAA) – 9 U.S. Code § 1",
       "Burden of production usually P", "The Movant's Burden",
       "claims unrelated to Montana activity can't be brought there.",
       "Semtek Internat’l, Inc. v. Lockheed Martin Corp.",
       "Unitherm Food Systems, Inc. v. Swift-Eckrich, Inc. (2006)", "Swift federal common law is different",
       "MPC sections assigned (Robinson Appendix)", "“wicked disposition,” callous disregard. States a conclusion rather than a standard."]
YES = [("genuine disputes are for juries (Tolan).", "Tolan", "tolan"), ("Winter: court of appeals required only a possibility", "Winter", "winter"),
       ("Hanna did not overrule Ragan, the rules clashed", "Hanna", "hanna"), ("Hanna did not overrule Ragan, the rules clashed", "Ragan", "ragan"),
       ("Unlikely: Lambert is interpreted very narrowly", "Lambert", "lambert"), ("Erie overruled Swift; VERY IMPORTANT CASE", "Erie", "erie"),
       ("Erie overruled Swift; VERY IMPORTANT CASE", "Swift", "swift"), ("Ross Footnote 10 & the Complexity Exception", "Ross", "ross"),
       ("Frank is not the same as Lawter: this was the only boat", "Frank", "frank"), ("Globe from Yania: Yania's taunting", "Globe", "globe"),
       ("Hurley — the physician refused to see the patient", "Hurley", "hurley"), ("O'Neill — a physician who undertakes", "O'Neill", "oneill"),
       ("Van Vacter 93% responsible, no damages.", "Van Vacter", "van-vacter"), ("point at which you can't amend (Case case).", "Case", "case"),
       ("Case v. State Farm: Case terminated", "Case v. State Farm", "case")]


def _table():
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    d["brief"]["axes"][0]["values"] = [dict(v) for v in VALUES]
    d["brief"]["autolink"] = ["env", "theme"]
    b, _, _ = load_brief({"brief": d["brief"]})
    return dx.autolink_table(b, PROSE)


def _links(page, table, text, italic=False):
    page.set_content("<div id='detail-content'><p></p></div><script>window.showDetail=function(){};"
                     "window._ALTO_AUTOLINK=" + json.dumps(table) + ";</script>" + dx.AUTOLINK)
    page.evaluate("([t, it]) => { const p = document.querySelector('#detail-content p');"
                  " if(it){ p.innerHTML = '<i></i>'; p.firstChild.textContent = t; } else p.textContent = t; showDetail('node', 'x'); }",
                  [text, italic])
    return page.evaluate("() => Array.from(document.querySelectorAll('#detail-content .autolink'))"
                         ".map(e => [e.textContent, e.getAttribute('data-sd-id')])")


@pytest.fixture(scope="module")
def table():
    return _table()


@pytest.fixture(scope="module")
def page():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        yield pg
        b.close()


def test_the_table_marks_ordinary_words_and_places(table):
    g = table["gen"]
    assert {k: g[k] for k in ("Case", "Title", "Burden", "Swift")} == dict.fromkeys(("Case", "Title", "Burden", "Swift"), "o")
    assert g["Montana"] == "p" and g["U.S."] == "p"
    assert all(g[k] == "s" for k in ("Tolan", "Frank", "Globe", "Hurley", "O'Neill", "Van Vacter", "Martin", "Lambert"))
    # the page itself uses these inside a longer name, so they are ambiguous here (Board R8)
    assert g["Robinson"] == "a" and g["Walker"] == "a"
    assert g["Bond v. Otis Elevator"] == "s"                # its own full name in the text is not a second use
    # never a short form from "States v. Peoni" / "United States" (Board R8)
    assert "States" not in table["names"] and "States" not in g


def test_an_authored_alias_links_as_written():
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    d["brief"]["axes"][0]["values"] = [{"id": "case", "name": "Case v. State Farm", "aliases": ["Case"]}]
    b, _, _ = load_brief({"brief": d["brief"]})
    assert "Case" not in dx.autolink_table(b, PROSE)["gen"]


@pytest.mark.parametrize("text", NOT)
def test_an_ordinary_word_or_a_longer_name_does_not_link(page, table, text):
    assert _links(page, table, text) == [], text


@pytest.mark.parametrize("text,form,vid", YES)
def test_a_case_reference_still_links(page, table, text, form, vid):
    assert [form, vid] in _links(page, table, text), text


def test_an_ordinary_word_in_italics_links(page, table):
    assert _links(page, table, "Case", italic=True) == [["Case", "case"]]
    assert _links(page, table, "Case management") == []


def test_the_other_side_of_a_case_does_not_link(page, table):
    # "Walker" names Walker v. Armco Steel, not the second party of Marcelli v. Walker
    assert _links(page, table, "Rule 60(d): Marcelli v. Walker.") == [["Marcelli", "marcelli"]]


def test_a_name_the_page_also_uses_in_a_longer_name_needs_a_citation_mark(page, table):
    assert _links(page, table, "failing to punish gives an unfair advantage; Robinson says moral intuitions are shared") == []
    # Board R9: an ambiguous name links in italics only
    for t in ["Against (Andenaes, Robinson): it punishes", "Robinson: conflicting principles invite abuse", "Robinson's fix: allow liability",
              "where Groome breaks with Robinson), purpose is required", "2.02(4) and Robinson's reading", "Robinson",
              "Walker: Rule 3 not intended to toll"]:
        assert _links(page, table, t) == [], t
    assert _links(page, table, "Robinson", italic=True) == [["Robinson", "robinson"]]
    # a page cite is the author's book, even in italics: "Robinson (p. 289, 342): the circumstance is not elevated"
    for t in [" (p. 289, 342): the circumstance is not elevated", " p. 130: the line is a positive desire", " (pp. 216-18)"]:
        assert _links(page, table, "Robinson" + t) == [], t
    assert _links(page, table, "Robinson (p. 289, 342): the circumstance", italic=True) == []
    # as on the page: the name alone in italics, the page cite in the text after it
    page.set_content("<div id='detail-content'><p><i>Robinson</i> (p. 289, 342): the circumstance is not elevated</p></div><script>window.showDetail=function(){};"
                     "window._ALTO_AUTOLINK=" + json.dumps(table) + ";</script>" + dx.AUTOLINK)
    page.evaluate("showDetail('node', 'x')")
    assert page.evaluate("document.querySelectorAll('#detail-content .autolink').length") == 0


@pytest.mark.parametrize("text", ["States:", "States: Arizona, Arkansas, Delaware", "Wheel (Kotteakos v. United States)"])
def test_states_never_links(page, table, text):
    assert _links(page, table, text) == [] and _links(page, table, text, italic=True) == []


# Luke 2026-12-08: "Jones v. Flowers" linked "Flowers" to Flowers v. Flowers. A
# first party followed by "v. Y" names its own case only when Y is (the start
# of) that case's second party; otherwise it is some other case.
@pytest.mark.parametrize("text,want", [
    ("Mullane v. Flowers", []), ("Notice failed (Mullane v. Flowers).", []),
    ("Mullane v. Central Bank held", []),
    ("Mullane v. Central", [["Mullane", "mullane"]]), ("Mullane v. Central, 339 U.S. 306", [["Mullane", "mullane"]]),
    ("Mullane v. Central Hanover held", [["Mullane", "mullane"]]),
    ("Mullane v. Central Hanover Bank & Trust", [["Mullane", "mullane"]]),
    ("Rule 60(d): Marcelli v. Walker.", [["Marcelli", "marcelli"]]),
    ("Case v. State Farm: Case terminated", [["Case v. State Farm", "case"]]),
])
def test_a_first_party_before_v_links_only_to_its_own_case(page, table, text, want):
    assert _links(page, table, text) == want, text


def test_the_table_carries_each_first_partys_second_party(table):
    gv = table["gv"]
    assert gv["Mullane"] == "Central Hanover Bank & Trust" and gv["Marcelli"] == "Walker" and gv["Tolan"] == "Cotton"
    assert all(" v. " not in k for k in gv)


def test_build_time_check_agrees():
    assert dx._fits_y("Central Hanover", "Central Hanover Bank & Trust")
    assert dx._fits_y("State Farm Mut. Auto. Ins. Co., 294 F.2d", "State Farm")
    assert not dx._fits_y("Flowers", "Central Hanover Bank & Trust")
    assert not dx._fits_y("Flowers", None)
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    d["brief"]["axes"][0]["values"] = [{"id": "jones", "name": "Jones v. Smith"}]
    d["brief"]["autolink"] = ["env", "theme"]
    b, _, _ = load_brief({"brief": d["brief"]})
    assert dx.autolink_table(b, [{"id": "n", "desc": "Jones v. Smith; Jones v. Smith, 1 U.S. 2"}])["gen"]["Jones"] == "s"
    b, _, _ = load_brief({"brief": d["brief"]})
    assert dx.autolink_table(b, [{"id": "n", "desc": "Notice: Jones v. Flowers (2006)"}])["gen"]["Jones"] == "a"
