"""A subsection's LEAD balance (exam_subs.py `balance` on the subsection): a balancing test inside the element's box, just above the gate
question. Advisory, saved under the element, printed before the parts, its factor chips mirrored into the element's list. Sample text only."""
import copy

import pytest

import test_exam_subsections as S
from test_exam_subsections import _reopen, _start, payload, table, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

LEAD = {"title": "Was there an act?", "left": {"label": "An act"}, "right": {"label": "No act"},
        "factors": [{"text": "Took a step", "chips": ["k1"]}, "Only watched"]}
SHOT = "/Users/lukemandel/.alto-work/sub-lead/shot-sub-lead.png"


def claim(bal=LEAD):
    d = copy.deepcopy(S.CLAIM)
    if bal is not None:
        d["subsections"][1]["balance"] = bal
    return d


def test_shapes_and_validation():
    st = table(claim())["st"][0]
    assert st["lb"][0]["i"] == "duty/#lead" and st["lb"][0]["t"] == "Was there an act?" and st["lb"][0]["sb"] == 1 and "ps" not in st["lb"][0]
    two = table(claim([LEAD, {**LEAD, "title": "Second"}]))["st"][0]
    assert [b["i"] for b in two["lb"]] == ["duty/#lead", "duty/#lead#1"]
    assert "lb" not in table(claim(None))["st"][0]
    for bad in ([], [LEAD] * 4, "x", [LEAD, "x"], {"left": {"label": "a"}}, {**LEAD, "sets": "part"}, {**LEAD, "factors": []}):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(bad)]})


def test_byte_identical_without_lead():
    b, nodes, conns = load_brief(payload(claim(None)))
    base = build_timeline(b, nodes, conns)[0]
    assert "'#lead'" not in base
    b, nodes, conns = load_brief(payload(claim()))
    assert "'#lead'" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("lead") / "w.html"
    b, nodes, conns = load_brief(payload(claim()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    sbs = "#alto-exam .ex-sbs[data-sb='duty']"
    bal = pg.locator(sbs + " .ex-bal")
    assert bal.count() == 1 and "Was there an act?" in bal.text_content()
    kids = pg.locator(sbs).evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")   # directly above the gate question
    assert kids.index("ex-bal") < kids.index("ex-sbg")
    assert pg.locator(sbs).evaluate("e => e.previousElementSibling && e.parentElement.contains(e)")
    bal.locator(".ex-fac").nth(0).locator(".ex-segb.s-l").click()
    bal.locator(".ex-fac").nth(1).locator(".ex-segb.s-r").click()
    pg.wait_for_timeout(300)
    out = pg.evaluate("window._altoExam.outline()")
    assert "Was there an act?" in out
    pg.locator(sbs + " .ex-sbg button", has_text="Nonfeasance").click()
    pg.locator(sbs + " .ex-sb[data-sub='acts']").locator("button", has_text="Analyze").click()
    out = pg.evaluate("window._altoExam.outline()")
    assert out.index("A. Duty") < out.index("Was there an act?") < out.index("Exception acts"), out
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert pg.locator(sbs + " .ex-bal .ex-fac").nth(0).locator(".ex-segb.s-l.on").count() == 1
    assert pg.locator(sbs + " .ex-bal .ex-fac").nth(1).locator(".ex-segb.s-r.on").count() == 1
    assert pg.locator(sbs + " .ex-bal").count() == 1
    assert not errs, errs
    ctx.close()


def test_factor_chip_mirrors_into_the_element_list(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    sbs = "#alto-exam .ex-sbs[data-sb='duty']"
    fac = pg.locator(sbs + " .ex-bal .ex-fac").nth(0)
    fac.locator(".ex-pm").first.click()
    pg.wait_for_timeout(300)
    main = pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-sh", has_text="Duty")).first.locator(".ex-arg").first.locator(":scope > .ex-cc")
    assert main.locator(".ex-pm.on").count() == 1 and "Took a step" in main.locator(".ex-mo").first.inner_text()
    pg.locator(sbs).scroll_into_view_if_needed()
    pg.locator(sbs + " .ex-sbg button", has_text="Nonfeasance").click()
    pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-sh", has_text="Duty")).first.scroll_into_view_if_needed()
    pg.screenshot(path=SHOT)
    fac.locator(".ex-pm.on").first.click()
    pg.wait_for_timeout(300)
    assert main.locator(".ex-pm.on").count() == 0
    assert not errs, errs
    ctx.close()
