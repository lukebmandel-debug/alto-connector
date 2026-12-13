"""A case or Restatement ticked inside an element's box (a check inside it, a framed balancing test's factor) is mirrored in the element's own
chip list with a "from ..." tag (exam_mirror.py). One way. Sample text only."""
import copy
import os

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

SHOT = os.environ.get("MIRROR_SHOT", "")
BAL = {"left": {"label": "Risky kind", "says": "The claim goes on."}, "right": {"label": "Ordinary", "says": "No claim."},
       "factors": [{"text": "Factor one", "chips": ["c1", "c2"]}, "Factor two"]}
ACT = {"card": "poke", "title": "Risky activity", "elements": ["alpha", "beta"],
       "steps": [{"id": "define", "title": "Define the activity", "gate": False, "at": "start", "with": "alpha"},
                 {"id": "inner", "title": "Inner check", "in": "beta", "chips": ["c1", "c2"]}],
       "balances": [{"id": "s520", "title": "Factor test", "at": "after:define", "with": "alpha", **BAL}]}


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    d = T.payload()
    d["brief"]["exam"] = {"claims": [copy.deepcopy(ACT)], "input": "text"}
    f = tmp_path_factory.mktemp("mirror") / "mirror.html"
    b, nodes, conns = load_brief(d)
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _start(webkit, page):
    ctx, pg, errs = T._open(webkit, page)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("risky")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    return ctx, pg, errs


def _box(pg, name):   # the analysis box (stage) of an element, by its heading
    return pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-sh", has_text=name)).first


def _main(pg, name):   # the element's own list: the .ex-cc directly under its argBox, not one nested in a check or a balance
    return _box(pg, name).locator(".ex-arg").first.locator(":scope > .ex-cc")


def test_step_and_factor_ticks_mirror_one_way(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    beta = _box(pg, "Beta")
    inner = beta.locator(".ex-in").first
    assert _main(pg, "Beta").locator(".ex-pm.on, .ex-dm.on").count() == 0
    inner.locator(".ex-cc .ex-pm").first.click()                    # P ticks a chip in the sub-check
    pg.wait_for_timeout(300)
    main = _main(pg, "Beta")
    assert main.locator(".ex-pm.on").count() == 1 and main.locator(".ex-mo").count() == 1
    assert "Inner check" in main.locator(".ex-mo").first.inner_text()
    assert main.locator(".ex-pm.mir").count() == 1
    # clicking the mirrored side in the list does nothing (no own tick created)
    main.locator(".ex-pm.mir").click()
    pg.wait_for_timeout(200)
    st = pg.evaluate("(() => { const k = Object.keys(localStorage).find(k => k.startsWith('alto-exam:') && !k.includes(':full') && !k.includes(':hint')); return JSON.parse(localStorage.getItem(k)); })()")
    assert not (st["claims"][0].get("ck") or {}).get("1")
    assert _main(pg, "Beta").locator(".ex-pm.on").count() == 1
    # D on a framed balance's factor chip mirrors into Alpha's list
    alpha = _box(pg, "Alpha")
    fac = alpha.locator(".ex-fac").first if alpha.locator(".ex-fac").count() else pg.locator("#alto-exam .ex-fac").first
    fac.locator(".ex-dm").first.click()
    pg.wait_for_timeout(300)
    am = _main(pg, "Alpha")
    assert am.locator(".ex-dm.on").count() == 1 and am.locator(".ex-mo").count() == 1
    assert "Factor one" in am.locator(".ex-mo").first.inner_text()
    # the reader ticks the same chip himself in Beta's list: both states, one chip
    main = _main(pg, "Beta")
    main.locator(".ex-dm").first.click()
    pg.wait_for_timeout(200)
    assert _main(pg, "Beta").locator(".ex-dm.on").count() == 1 and _main(pg, "Beta").locator(".ex-pm.on").count() == 1
    if SHOT:
        _box(pg, "Beta").scroll_into_view_if_needed()
        pg.screenshot(path=SHOT)
    # unticking at the source removes the mirror; his own tick stays
    beta.locator(".ex-in").first.locator(".ex-cc .ex-pm.on").first.click()
    pg.wait_for_timeout(300)
    main = _main(pg, "Beta")
    assert main.locator(".ex-pm.on").count() == 0 and main.locator(".ex-dm.on").count() == 1 and main.locator(".ex-mo").count() == 0
    pg.locator("#alto-exam .ex-fac").first.locator(".ex-dm.on").first.click()
    pg.wait_for_timeout(300)
    assert _main(pg, "Alpha").locator(".ex-dm.on").count() == 0
    # printed outline: the mirrored chip is not duplicated into the element's own list
    inner = _box(pg, "Beta").locator(".ex-in").first
    inner.locator(".ex-cc .ex-pm").nth(1).click()
    pg.wait_for_timeout(300)
    out = pg.evaluate("window._altoExam.outline()")
    assert out.count("Cole v. Dunn") == 1, out
    # survives a reload
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    assert _main(pg, "Beta").locator(".ex-pm.on").count() == 1 and _main(pg, "Beta").locator(".ex-mo").count() == 1
    assert not errs, errs
    ctx.close()


def test_pages_without_nested_chips_do_not_carry_it(tmp_path):
    d = T.payload()
    c = copy.deepcopy(ACT)
    c["steps"], c["balances"] = [{"id": "x", "title": "A step"}], []
    d["brief"]["exam"] = {"claims": [c], "input": "text"}
    b, nodes, conns = load_brief(d)
    assert "mirOf(" not in build_timeline(b, nodes, conns)[0]


def test_check_inside_a_subsection_element_and_its_parts_mirror(webkit, tmp_path):
    import test_exam_subsections as S
    c = copy.deepcopy(S.CLAIM)
    c["steps"] = [{"id": "known", "title": "Danger check", "in": "duty", "chips": ["k1", "k2"]}]
    f = tmp_path / "sub.html"
    b, nodes, conns = load_brief(S.payload(c))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    duty = lambda: _box(pg, "Duty")
    duty().locator(".ex-sbg button", has_text="Nonfeasance").click()
    duty().locator(".ex-in").first.locator(".ex-cc .ex-dm").first.click()              # D ticks a chip in the check
    pg.wait_for_timeout(300)
    main = lambda: duty().locator(".ex-sbo .ex-cc")      # the element's list sits in its opener since the gate moved up
    assert main().locator(".ex-dm.on").count() == 1 and "Danger check" in main().locator(".ex-mo").first.inner_text()
    duty().locator(".ex-sb .ex-sbh button", has_text="Analyze").first.click()           # a part's own box
    pg.wait_for_timeout(300)
    part = duty().locator(".ex-sb").first
    part.locator(".ex-cc .ex-pm").first.click()
    pg.wait_for_timeout(300)
    assert main().locator(".ex-pm.on").count() == 1 and main().locator(".ex-mo").count() >= 1   # one chip may carry both origins
    duty().locator(".ex-sb").first.locator(".ex-cc .ex-pm.on").first.click()
    pg.wait_for_timeout(300)
    assert main().locator(".ex-pm.on").count() == 0 and main().locator(".ex-dm.on").count() == 1
    assert not errs, errs
    ctx.close()
