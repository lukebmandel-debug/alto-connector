"""A part's checklist items that follow the part's balance (exam_subs.py checks item `side`). Sample text only."""
import copy

import pytest

from test_exam_part_checks import claim
from test_exam_part_routes import ROUTES
from test_exam_subsections import _reopen, _start, payload, table, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

SIDED = {"title": "Duty owed", "hint": "Inspect only for an invitee.",
         "items": [{"label": "Always item"}, {"side": "left", "label": "Failed to inspect"}, {"side": "left", "label": "Failed in activities"},
                   {"side": "right", "label": "Knew of the condition"}, {"side": "right", "label": "Licensee did not know"}]}


def test_shapes():
    c = table(claim(SIDED, bal=True))["st"][0]
    sp = next(x for x in c["sub"] if x["i"] == "special")
    assert [i.get("s") for i in sp["ks"]["i"]] == [None, "l", "l", "r", "r"]
    for bad in ({**SIDED, "items": [{"label": "a", "side": "middle"}]}, {**SIDED, "items": [{"label": "a", "side": 1}]}):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(bad, bal=True)]})
    with pytest.raises(BriefError):                                    # a side needs the part's balance
        exam_mode.check({"claims": [claim(SIDED, bal=False)]})
    exam_mode.check({"claims": [claim(SIDED, bal=True)]})


def test_byte_identical_without_side():
    b, nodes, conns = load_brief(payload(claim(bal=True)))
    base = build_timeline(b, nodes, conns)[0]
    assert "ckLean" not in base and "ex-pcs" not in base and "sbCk" in base
    b, nodes, conns = load_brief(payload(claim(SIDED, bal=True)))
    assert "ckLean" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("psc") / "w.html"
    d = claim(SIDED, bal=True)
    d["subsections"][1]["gate"]["options"][1]["cards"][2]["routes"] = ROUTES
    b, nodes, conns = load_brief(payload(d))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = lambda: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='special']")
    part().locator("button", has_text="Analyze").click()
    order = part().evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-bal") < order.index("ex-rt") < order.index("ex-pck") < order.index("ex-ec")       # the balance first, then the checks that follow it
    texts = lambda: part().locator(".ex-pck li").evaluate_all("e => e.map(x => x.textContent.trim())")
    # undecided: all five, each sided item tagged with its side's label
    t = texts()
    assert len(t) == 5 and t[0] == "Always item" and t[1].startswith("Invitee") and t[3].startswith("Licensee")
    assert part().locator(".ex-pcs").count() == 4
    part().locator(".ex-pck input").nth(1).check()                    # tick a left item
    part().locator(".ex-pck input").nth(3).check()                    # and a right item
    # lean right: factors 1+2 Licensee
    fac = lambda n, s: part().locator(".ex-bal .ex-fac").nth(n).locator(f".ex-segb.s-{s}").click()
    fac(0, "r"); fac(1, "r")
    assert texts() == ["Always item", "Knew of the condition", "Licensee did not know"] and part().locator(".ex-pcs").count() == 0
    out = pg.evaluate("window._altoExam.outline()")
    assert "[x] Knew of the condition" in out and "Failed to inspect" not in out
    # lean left: the right item's tick is hidden, the left one comes back ticked
    fac(0, "l"); fac(1, "l"); fac(2, "l")
    assert texts() == ["Always item", "Failed to inspect", "Failed in activities"]
    assert part().locator(".ex-pck input").nth(1).is_checked()
    out = pg.evaluate("window._altoExam.outline()")
    assert "[x] Failed to inspect" in out and "Knew of the condition" not in out
    # even again: everything back, both ticks kept
    fac(0, "r")
    fac(1, "r"); fac(2, "m")
    fac(0, "l")
    assert len(texts()) == 5 and part().locator(".ex-pck input:checked").count() == 2
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert part().locator(".ex-pck input:checked").count() == 2
    assert not errs, errs
    ctx.close()
