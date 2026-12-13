"""The exception chain (exam_chain.py): balance -> exceptions (unless) -> undoes. Sample text only."""
import copy
import os

import pytest

import test_exam_gates as G
from test_exam_gates import _open, _lean, _step, _is, _verdict  # noqa: F401
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError

SHOTS = os.environ.get("CHAIN_SHOTS", "")
ALT = {"label": "Contractor, but still liable", "met": True}
RS = {"met": "Applies", "not": "Doesn't apply"}


def _claim(marks=True, undoes=True, alt=True):
    c = copy.deepcopy(G.BOSS)
    if alt:
        next(x for x in c["steps"] if x["id"] == "servant")["alt"] = ALT
    exc = next(s for s in c["steps"] if s["id"] == "exc")
    if marks:
        exc["results"] = RS
    if undoes:
        c["steps"].append({"id": "coll", "title": "Collateral negligence", "kind": "checklist", "gate": False, "undoes": "exc", "at": "after:exc",
                           "items": [{"label": "Wilton"}], **({"results": RS} if marks else {})})
    return c


def _tick(pg, step, n, mark=None):
    box = pg.locator(f'#alto-exam [data-fs="{step}"]')
    box.locator(".ex-checks li input").nth(n).check()
    pg.wait_for_timeout(200)
    if mark:
        box.locator(".ex-checks li.on").first.locator(f".ex-rs [data-fk=r{n}{mark}]").click()
        pg.wait_for_timeout(200)


def _why(pg):
    return pg.locator('#alto-exam [data-fs="servant"] .ex-setby').inner_text()


def _shot(pg, name):
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        pg.locator("#alto-exam").screenshot(path=f"{SHOTS}/{name}.png")


def _contractor(pg):
    _step(pg, "tort", "Met")
    _lean(pg, "kind", 0, "r")


def test_shape_and_validation():
    exam_mode.check({"claims": [_claim()]})
    b = _claim(); b["steps"][-1]["undoes"] = "tort"
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [b]})
    b = _claim(); b["steps"][-1]["undoes"] = "nowhere"
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [b]})
    b = _claim(); b["steps"][-1].pop("kind"); b["steps"][-1].pop("items")
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [b]})
    b = _claim(); b["steps"][0]["alt"] = {"label": "x", "met": False}
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [b]})
    b = _claim(); b["steps"][0]["results"] = RS            # results on a plain step: refused
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [b]})
    fs = {f["i"]: f for f in G._claims(_claim())[0]["fs"]}
    assert fs["coll"]["un"] == "exc" and fs["coll"]["g"] == 0 and fs["exc"]["cr"]["l"] == "Applies" and "rs" not in fs["exc"]


def test_pages_without_the_options_are_unchanged():
    a = G._html(G._payload([G.BOSS]))
    assert "chApplies" not in a and "exam_chain" not in a
    assert "chApplies" in G._html(G._payload([_claim()]))


def test_the_chain(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, [_claim()], "boss")
    # servant side: exceptions do not matter
    _step(pg, "tort", "Met")
    _lean(pg, "kind", 0, "l"); _lean(pg, "kind", 1, "l"); _lean(pg, "kind", 2, "l")
    assert _is(pg, "servant") == "Met"
    _tick(pg, "exc", 0, "n")
    assert _is(pg, "servant") == "Met"
    _lean(pg, "kind", 0, "r"); _lean(pg, "kind", 1, "r"); _lean(pg, "kind", 2, "r")
    # contractor, the ticked exception marked "doesn't apply": Not met
    _tick(pg, "exc", 0)
    assert _is(pg, "servant") == "Not met" and _verdict(pg) == "Not Liable: Servant not met"
    _shot(pg, "1-contractor-no-exception")
    # Applies: Met, with the reason
    pg.locator('#alto-exam [data-fs="exc"] .ex-checks li.on [data-fk=r0l]').click()
    assert _is(pg, "servant") == "Contractor, but still liable" and _why(pg).startswith("An exception applies: Duty that cannot be handed off")
    assert _verdict(pg).startswith("Open: Within the job") or _verdict(pg).startswith("Liable")
    _shot(pg, "2-contractor-exception-applies")
    out = pg.evaluate("window._altoExam.outline()")
    assert "Servant — Contractor, but still liable (an exception applies: Duty that cannot be handed off)" in out and "Result: Applies" in out
    # the collateral list undoes it
    pg.locator('#alto-exam [data-fs="coll"] .ex-checks li input').first.check()
    pg.wait_for_timeout(200)
    assert _is(pg, "servant") == "Not met" and _why(pg).startswith("Collateral negligence: exception undone (Wilton)")
    _shot(pg, "3-collateral-undoes")
    out = pg.evaluate("window._altoExam.outline()")
    assert "Servant — Not met (collateral negligence: exception undone (Wilton))" in out.replace("Collateral", "collateral")
    # "Doesn't apply" on the collateral item: back to Met
    pg.locator('#alto-exam [data-fs="coll"] .ex-checks li.on [data-fk=r0n]').click()
    assert _is(pg, "servant") == "Contractor, but still liable"
    pg.locator('#alto-exam [data-fs="coll"] .ex-checks li.on [data-fk=r0l]').click()
    assert _is(pg, "servant") == "Not met"
    # the reader's own answer beats the chain; Open follows it again
    _step(pg, "servant", "Met")
    assert _is(pg, "servant") == "Met" and "the balancing test says Not met" in _why(pg)
    _step(pg, "servant", "Contractor, but still liable")
    assert _is(pg, "servant") == "Contractor, but still liable" and "the balancing test says Not met" in _why(pg)
    assert "Servant — Contractor, but still liable" in pg.evaluate("window._altoExam.outline()")
    _step(pg, "servant", "Open")
    assert _is(pg, "servant") == "Not met"
    # saved
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()")
    assert _is(pg, "servant") == "Not met"
    pg.locator('#alto-exam [data-fs="coll"] .ex-checks li input').first.uncheck()
    _step(pg, "servant", "Open")
    assert _is(pg, "servant") == "Contractor, but still liable"
    assert not errs, errs
    ctx.close()


def test_a_plain_tick_counts_as_applies(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, [_claim()], "boss")
    _contractor(pg)
    assert _is(pg, "servant") == "Not met"
    _tick(pg, "exc", 1)
    assert _is(pg, "servant") == "Contractor, but still liable" and "Special danger" in _why(pg)
    pg.locator('#alto-exam [data-fs="coll"] .ex-checks li input').first.check()
    assert _is(pg, "servant") == "Not met"
    assert not errs, errs
    ctx.close()


def test_without_alt_the_exception_gives_plain_met(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, [_claim(alt=False)], "boss")
    _contractor(pg)
    _tick(pg, "exc", 0)
    assert _is(pg, "servant") == "Met" and pg.locator('#alto-exam [data-fs="servant"] .ex-cw button').count() == 3
    assert not errs, errs
    ctx.close()
