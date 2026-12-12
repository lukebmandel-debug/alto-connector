"""Exam Mode balancing test, chips under each factor (Luke 2026-12-12): a factor {text, chips: [ids]} shows the same split P / D chips a step has under
its row, ticks count in the reuse counter, saves, Copy outline and PDF carry them; unknown ids are refused. Sample text only."""
import copy
import os

import pytest

import test_exam_balance as B
import test_exam_mode as T
import test_exam_subsections as S
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

SHOTS = os.environ.get("FACTOR_CHIPS_SHOTS", "")
PHONE = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
             user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")


def _claim_with_chips():
    c = copy.deepcopy(B.CLAIM)
    c["balance"]["factors"] = [{"text": "How long", "chips": ["c1", "c2"]}, "How bad", {"text": "Whose fault", "left": "Careless", "right": "Blameless", "chips": ["c2"]}]
    return c


def _two_claims():
    d = B._payload(claim=_claim_with_chips())
    d["brief"]["exam"]["claims"].append({"card": "slight", "balance": {"left": {"label": "Yes"}, "right": {"label": "No"}, "factors": [{"text": "Extent", "chips": ["c1"]}, "Other"]}})
    return d


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("fchips") / "chips.html"
    b, nodes, conns = load_brief(_two_claims())
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _state(pg):
    return pg.evaluate("(() => { const k = Object.keys(localStorage).find(k => k.startsWith('alto-exam:') && !k.includes(':full') && !k.includes(':hint')); return JSON.parse(localStorage.getItem(k)); })()")


def _fac(pg, i):
    return pg.locator("#alto-exam .ex-fac").nth(i)


def test_chips_render_under_the_right_factor_and_tick_per_side(webkit, page):
    ctx, pg, errs = T._open(webkit, page)
    B._claim(pg)
    assert [_fac(pg, i).locator(".ex-sp").count() for i in range(3)] == [2, 0, 1]
    assert _fac(pg, 0).locator(".ex-pm").count() == 2 and _fac(pg, 0).locator(".ex-dm").count() == 2    # the split chip: P left, D right
    assert _fac(pg, 1).locator(".ex-cc").count() == 0
    y = lambda sel: _fac(pg, 0).locator(sel).first.bounding_box()["y"]
    assert y(".ex-seg") < y(".ex-facx") < y(".ex-cc") < y(".ex-fst")                                     # under the row and its note
    _fac(pg, 0).locator(".ex-pm").first.click()
    assert _fac(pg, 0).locator(".ex-chip.pon").count() == 1 and _fac(pg, 2).locator(".ex-chip.pon").count() == 0
    _fac(pg, 0).locator(".ex-dm").nth(1).click()
    assert _fac(pg, 0).locator(".ex-dm.on").count() == 1
    st = _state(pg)["claims"][0]
    assert list(st["bk"]) == ["How long"] and len(st["bk"]["How long"]) == 1 and len(st["bq"]["How long"]) == 1
    assert st["bk"]["How long"] != st["bq"]["How long"]
    assert pg.locator("#alto-exam .ex-balr").inner_text()                                                # the balance still works
    B._lean(pg, 0, "l")
    assert _fac(pg, 0).locator(".ex-chip.pon").count() == 1                                              # a lean tap keeps the ticks
    # Copy outline and the print carry both sides' cases under the factor
    out = pg.evaluate("window._altoExam.outline()")
    seg = out.split("How long")[1].split("How bad")[0]
    assert "P’s cases and Restatements:" in seg and "D’s cases and Restatements:" in seg, out
    # reload keeps them
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-bal")
    assert _fac(pg, 0).locator(".ex-chip.pon").count() == 1 and _fac(pg, 0).locator(".ex-dm.on").count() == 1
    assert not errs, errs
    ctx.close()


def test_factor_ticks_count_in_the_reuse_counter(webkit, page):
    ctx, pg, errs = T._open(webkit, page)
    B._claim(pg)
    _fac(pg, 0).locator(".ex-pm").first.click()                                   # P ticks c1 in claim 1 ("How long")
    _fac(pg, 0).locator(".ex-dm").first.click()
    pg.click("#alto-exam .ex-new")
    pg.click("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-bal")
    row = _fac(pg, 0)
    assert row.locator(".ex-pm.ruf").count() == 1 and row.locator(".ex-dm.ruf").count() == 1    # faint markers: used above
    row.locator(".ex-pm").click()
    assert row.locator(".ex-pm.ru").text_content() == "2"                         # now its second use
    assert row.locator(".ex-dm.on").count() == 0
    assert "see above" in pg.evaluate("window._altoExam.outline()").split("Extent")[1]
    assert not errs, errs
    ctx.close()


def test_unknown_factor_chip_is_refused():
    d = B._payload(claim=_claim_with_chips())
    validate_brief(load_brief(d)[0])
    bad = copy.deepcopy(d)
    bad["brief"]["exam"]["claims"][0]["balance"]["factors"][1] = {"text": "How bad", "chips": ["nope", "c1"]}
    with pytest.raises(BriefError, match="nope"):
        validate_brief(load_brief(bad)[0])
    for chips in ([], "c1", [1], ["c1", "c1"]):
        bad["brief"]["exam"]["claims"][0]["balance"]["factors"][1] = {"text": "How bad", "chips": chips}
        with pytest.raises(BriefError):
            validate_brief(load_brief(bad)[0])
    bad["brief"]["exam"]["claims"][0]["balance"]["factors"][1] = {"text": "How bad", "left": "x", "chips": ["c1"]}
    with pytest.raises(BriefError):
        validate_brief(load_brief(bad)[0])


def test_pages_without_factor_chips_are_unchanged():
    plain = B._html(B._payload())
    assert "balChips" not in plain and "ex-fcc" not in plain
    assert "balChips" in B._html(_two_claims())


def _nested(extra=True):
    d = S._with_balance()
    fs = d["subsections"][1]["gate"]["options"][1]["cards"][0]["balance"]["factors"]
    fs[1] = {"text": "Invited in", "chips": ["k1", "k2"]}
    return d


@pytest.fixture(scope="module")
def npage(tmp_path_factory):
    f = tmp_path_factory.mktemp("fchipsn") / "wrongs.html"
    b, nodes, conns = load_brief(S.payload(_nested()))
    validate_brief(b)
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_chips_inside_a_gate_option_balance(webkit, npage):
    ctx, pg, errs = S._start(webkit, npage)
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts']")
    part.locator("button", has_text="Analyze").click()
    fac = lambda i: part.locator(".ex-fac").nth(i)
    assert [fac(i).locator(".ex-sp").count() for i in range(3)] == [0, 2, 0]
    fac(1).locator(".ex-pm").first.click()
    fac(1).locator(".ex-dm").nth(1).click()
    assert fac(1).locator(".ex-chip.pon").count() == 1 and fac(1).locator(".ex-dm.on").count() == 1
    r = _state(pg)["claims"][0]["sb"]["duty"]["r"]["acts"]["bl"]
    assert len(r["bk"]["Invited in"]) == 1 and len(r["bq"]["Invited in"]) == 1
    assert "P’s cases and Restatements:" in pg.evaluate("window._altoExam.outline()").split("Invited in")[1]
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    assert pg.locator("#alto-exam .ex-sb[data-sub='acts'] .ex-fac").nth(1).locator(".ex-chip.pon").count() == 1
    assert not errs, errs
    ctx.close()


def _shots(pg, name):
    if SHOTS:
        pg.locator("#alto-exam .ex-bal").first.evaluate("e => e.scrollIntoView({block: 'start'})")
        pg.screenshot(path=os.path.join(SHOTS, name), full_page=False)


def _tick(pg):
    for i in (0, 2):
        _fac(pg, i).locator(".ex-pm").first.click()
    _fac(pg, 0).locator(".ex-dm").nth(1).click()
    B._lean(pg, 0, "l")


def test_phone_chips_wrap_without_overflow(webkit, page):
    ctx, pg, errs = T._open(webkit, page, **PHONE)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("small")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-bal")
    _tick(pg)
    over = pg.evaluate("(() => { const p = document.getElementById('alto-exam'); const w = p.clientWidth; return [...p.querySelectorAll('.ex-fac, .ex-fac *')].filter(e => e.getBoundingClientRect().right > p.getBoundingClientRect().left + w + 1).length + (p.scrollWidth - p.clientWidth) + (document.documentElement.scrollWidth - document.documentElement.clientWidth); })()")
    assert over <= 0, over
    _shots(pg, "phone.png")
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


@pytest.mark.skipif(not SHOTS, reason="screenshots only on request")
def test_screenshots_desktop(webkit, page):
    ctx, pg, errs = T._open(webkit, page)
    B._claim(pg)
    _tick(pg)
    _shots(pg, "desktop-panel.png")
    pg.evaluate("document.documentElement.classList.add('ex-full')")
    pg.wait_for_timeout(500)
    _shots(pg, "desktop-full.png")
    ctx.close()
