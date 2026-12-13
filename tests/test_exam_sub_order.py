"""A gated element's box order (Luke 2026-12-13, "Duty ... is too confusing now"): the gate question first, the lead balance and the cases list as
one-line openers under it (closed by default, state saved with the claim, ticked chips shown on the opener line), then the P / D boxes, then the
parts. Pages without a gated subsection build byte-identical. Sample text only."""
import copy

import pytest

import test_exam_sub_lead as LD
import test_exam_subsections as S
from test_exam_subsections import _reopen, _start, payload, webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

SHOT = "/Users/lukemandel/.alto-work/duty-declutter/shot-order.png"
BOX = "#alto-exam .ex-stage:has(.ex-sbtop)"


def claim(gate=True):
    d = LD.claim()
    if not gate:
        d["subsections"][1].pop("gate")
    return d


def test_byte_identical_without_gate():
    plain = {k: v for k, v in S.CLAIM.items() if k != "subsections"}
    for c in (plain, claim(gate=False)):
        b, nodes, conns = load_brief(payload(c))
        assert "sbPlace" not in build_timeline(b, nodes, conns)[0]
    b, nodes, conns = load_brief(payload(claim()))
    assert "sbPlace" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("order") / "w.html"
    b, nodes, conns = load_brief(payload(claim()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def kinds(pg):
    return pg.locator(BOX).evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")


def test_order_and_openers(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    k = kinds(pg)
    assert k.index("ex-sbtop") < k.index("ex-sbo") < k.index("ex-arg") < k.index("ex-ec")           # gate, openers, P / D boxes, conclusion
    assert k.index("ex-sh") + 1 == k.index("ex-sbtop")                                              # the gate is right under the heading
    assert pg.locator(BOX + " .ex-sbtop .ex-sbg").count() == 1 and pg.locator(BOX + " .ex-sbs .ex-lead").count() == 0   # no parts heading yet
    ops = pg.locator(BOX + " .ex-sbob")
    assert ops.count() == 2 and "Unsure? Weigh: Was there an act?" in ops.nth(0).text_content() and "Cases and Restatements (" in ops.nth(1).text_content()
    for i in range(2):
        assert ops.nth(i).get_attribute("aria-expanded") == "false"
    assert pg.locator(BOX + " .ex-sbox:visible").count() == 0 and pg.locator(BOX + " .ex-bal:visible").count() == 0
    pg.locator(BOX + " .ex-sbg button", has_text="Nonfeasance").click()
    k = kinds(pg)
    assert k.index("ex-arg") < k.index("ex-sbs") < k.index("ex-ec") and pg.locator(BOX + " .ex-sbs .ex-lead").count() == 1
    assert pg.locator(BOX + " .ex-sbo").first.evaluate("e => e.querySelector('.ex-sbox').hidden")
    assert not errs


def test_open_state_persists_and_ticks_show(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    ops = pg.locator(BOX + " .ex-sbob")
    ops.nth(1).click()
    assert ops.nth(1).get_attribute("aria-expanded") == "true" and pg.locator(BOX + " .ex-sbo").nth(1).locator(".ex-cc:visible").count() == 1
    pg.locator(BOX + " .ex-sbo").nth(1).locator(".ex-cc .ex-pm").first.click()                                                # tick a chip, then close the list
    ops = pg.locator(BOX + " .ex-sbob")
    assert "1 ticked" in ops.nth(1).text_content() and pg.locator(BOX + " .ex-sbtk .ex-chip").count() == 1
    ops.nth(1).click()
    assert pg.locator(BOX + " .ex-sbo").nth(1).locator(".ex-cc:visible").count() == 0 and pg.locator(BOX + " .ex-sbtk .ex-chip:visible").count() == 1   # still visible, closed
    ops.nth(1).click()
    ops.nth(0).click()
    assert pg.locator(BOX + " .ex-bal:visible").count() == 1
    _reopen(pg)
    ops = pg.locator(BOX + " .ex-sbob")
    assert ops.nth(0).get_attribute("aria-expanded") == "true" and ops.nth(1).get_attribute("aria-expanded") == "true"
    assert "1 ticked" in ops.nth(1).text_content()
    ops.nth(0).click()
    ops.nth(0).press("Enter")                                                                       # keyboard: a real button
    assert ops.nth(0).get_attribute("aria-expanded") == "true"
    ops.nth(0).click()
    pg.locator(BOX + " .ex-sbo").first.locator(".ex-bal").count()
    pg.locator(BOX + " .ex-sbob").nth(0).click()
    pg.locator(BOX + " .ex-fac").nth(0).locator(".ex-segb.s-l").click()                            # an answered factor: it opens by itself on a fresh claim
    _reopen(pg)
    assert pg.locator(BOX + " .ex-sbob").nth(0).get_attribute("aria-expanded") == "true"
    pg.screenshot(path=SHOT)
    assert not errs
