"""A subsection's NOTE (exam_subs.py `note`): a big banner at the top of the element's box, the same words by the conclusion, once in the print,
tickable chips mirrored into the element's list. Sample text only."""
import copy

import pytest

import test_exam_subsections as S
from test_exam_subsections import _reopen, _start, payload, table, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

NOTE = {"text": "Duty is a question of law for the judge", "chips": ["k2"]}
SHOTS = "/Users/lukemandel/.alto-work/relkit/shots/sub-note-"
DUTY = '#alto-exam .ex-stage:has(.ex-snt)'


def claim(note=NOTE):
    d = copy.deepcopy(S.CLAIM)
    if note is not None:
        d["subsections"][1]["note"] = note
    return d


def test_shapes_and_validation():
    st = table(claim())["st"][0]
    assert st["nt"] == {"t": "Duty is a question of law for the judge", "c": ["k2"]}
    assert table(claim({"text": " Plain "}))["st"][0]["nt"] == {"t": "Plain"}
    assert "nt" not in table(claim(None))["st"][0]
    for bad in ({}, {"text": ""}, {"text": "x" * 161}, {"text": "a", "extra": 1}, "x", {"text": "a", "chips": "k1"}, {"text": "a", "chips": [3]}):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(bad)]})


def test_byte_identical_without_note():
    b, nodes, conns = load_brief(payload(claim(None)))
    base = build_timeline(b, nodes, conns)[0]
    assert "ex-snt" not in base and "sbNoteEl" not in base
    b, nodes, conns = load_brief(payload(claim()))
    assert "sbNoteEl" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("note") / "w.html"
    b, nodes, conns = load_brief(payload(claim()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    st = pg.locator(DUTY).first
    kids = st.evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert kids.index("ex-snt") < kids.index("ex-sbtop") and kids.index("ex-snt") < kids.index("ex-ec")      # banner first, above the gate question
    top = st.locator(".ex-snt")
    assert top.get_attribute("role") == "note" and "question of law for the judge" in top.inner_text()
    assert top.evaluate("e => getComputedStyle(e).fontWeight") in ("700", "bold") and top.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 16
    con = st.locator(".ex-ec .ex-snc")
    assert con.count() == 1 and "question of law for the judge" in con.inner_text() and con.get_attribute("role") == "note"
    assert pg.locator("#alto-exam .ex-snt").count() == 1       # only the Duty element has one; Breach has none
    pg.evaluate("document.querySelector('#alto-exam .ex-stage:has(.ex-snt)').scrollIntoView()")
    pg.screenshot(path=SHOTS + "desktop.png")
    # a chip ticked in the banner mirrors into the element's cases list and survives a reload
    top.locator(".ex-pm").first.click()
    pg.wait_for_timeout(300)
    assert st.locator(".ex-snt .ex-pm.on").count() == 1
    out = pg.evaluate("window._altoExam.outline()")
    assert out.count("Duty is a question of law for the judge") == 1, out
    assert out.index("A. Duty") < out.index("Duty is a question of law") and "Case 2 v. Rest" in out
    st.locator(".ex-sbg button", has_text="Nonfeasance").click()
    pg.wait_for_timeout(300)
    assert st.locator(".ex-ec .ex-snc").count() == 1
    _reopen(pg)
    assert pg.locator(DUTY).first.locator(".ex-snt .ex-pm.on").count() == 1
    assert not errs, errs
    ctx.close()


def test_dark_and_a_phone(webkit, tmp_path):
    f = tmp_path / "long.html"
    b, nodes, conns = load_brief(payload(claim({"text": "Duty is a question of law for the judge, never for the jury, whatever the facts show and however long this line runs", "chips": ["k2"]})))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = S.T._open(webkit, f, viewport={"width": 375, "height": 800}, is_mobile=True, has_touch=True)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-snt")
    for sel in (".ex-snt", ".ex-snc"):
        ok = pg.locator("#alto-exam " + sel).first.evaluate("e => { const r = e.getBoundingClientRect(); return e.scrollWidth <= e.clientWidth + 1 && r.right <= innerWidth && r.left >= 0; }")
        assert ok, sel
    pg.evaluate("document.querySelector('#alto-exam .ex-stage:has(.ex-snt)').scrollIntoView()")
    pg.screenshot(path=SHOTS + "phone-375.png")
    pg.evaluate("document.documentElement.classList.add('dark')")
    pg.wait_for_timeout(200)
    pg.screenshot(path=SHOTS + "phone-375-dark.png")
    assert not errs, errs
    ctx.close()


def test_builds_with_an_in_element_step():
    """Torts 2026-12-13: the note's conclusion patch must leave exam_inel's anchor intact (a claim with an `in:` step on the same page)."""
    d = claim()
    el = d["subsections"][1]["element"]
    d["steps"] = [{"id": "inner", "in": el, "title": "A check inside the element"}]
    b, nodes, conns = load_brief(payload(d))
    html = build_timeline(b, nodes, conns)[0]
    assert "sbNoteEl" in html and "inEl(" in html
