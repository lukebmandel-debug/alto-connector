"""Exam Mode reuse counter: a case or Restatement ticked in an earlier claim shows its use count in a later claim that ticks it, a faint
marker where it is not ticked, Copy outline says "see above (claim)", and reordering claims recomputes it. Sample text only."""
import copy

import pytest

import test_exam_mode as T
import test_exam_subsections as SB
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build.builder import build_timeline, load_brief

CK = "#alto-exam .ex-ccr .ex-chip"


def _claim(sub):
    d = copy.deepcopy(SB.CLAIM)
    if not sub:
        d.pop("subsections")
    return d


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    out = {}
    for sub in (False, True):
        p = SB.payload(_claim(sub))
        p["brief"]["exam"]["claims"] = [_claim(sub), _claim(sub)]
        f = tmp_path_factory.mktemp("reuse") / "wrongs.html"
        b, nodes, conns = load_brief(p)
        f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
        out[sub] = f
    return out


def _start(webkit, f, **kw):
    ctx, pg, errs = T._open(webkit, f, **kw)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    for p, d in (("Ann", "Bo"), ("Cy", "Di")):
        pg.click("#alto-exam .ex-new")
        pg.fill("#alto-exam .ex-claim input >> nth=0", p)
        pg.fill("#alto-exam .ex-claim input >> nth=1", d)
        pg.click("#alto-exam .ex-search")
        pg.keyboard.type("negligence")
        pg.keyboard.press("Enter")
        pg.wait_for_selector(CK)
    return ctx, pg, errs


def _tab(pg, i):
    pg.click(f"#alto-exam .ex-tab >> nth={i}")
    pg.wait_for_selector(CK)


def _ck(pg, key):
    return pg.locator(f'#alto-exam .ex-ccr .ex-sp:has(> .ex-chip[data-k="{key}"]) .ex-pm').first


def _tick(pg, key):
    _ck(pg, key).click()
    pg.wait_for_timeout(150)


def test_counter_marker_outline_and_reorder(webkit, page):
    ctx, pg, errs = _start(webkit, page[False])
    keys = pg.evaluate(f"[...document.querySelectorAll('{CK}')].map(c => c.getAttribute('data-k'))")
    a, b, c3 = keys[0], keys[1], keys[2]
    _tab(pg, 0)
    _tick(pg, a); _tick(pg, b)
    assert _ck(pg, a).text_content() == "✓" and "ru" not in (_ck(pg, a).get_attribute("class") or "")      # first claim: the plain check
    _tab(pg, 1)
    assert "ruf" in _ck(pg, a).get_attribute("class") and "ruf" in _ck(pg, b).get_attribute("class")           # used above, not ticked here
    assert "Used above in Ann v. Bo: Negligence" in _ck(pg, a).get_attribute("title")
    _tick(pg, a)
    assert _ck(pg, a).text_content() == "2" and "Used above in Ann v. Bo" in _ck(pg, a).get_attribute("title")
    _tick(pg, a); _tick(pg, a)                                  # off, on again: still 2, never double counted
    assert _ck(pg, a).text_content() == "2"
    out = pg.evaluate("window._altoExam.outline()")
    assert "see above (Ann v. Bo: Negligence)" in out and out.count("see above") == 1
    # reorder: the second claim moves left and becomes the first user, so the numbers swap
    pg.click("#alto-exam .ex-mv .ex-mvb >> nth=0")
    assert pg.inner_text("#alto-exam .ex-tab >> nth=0").startswith("Cy v. Di")
    pg.wait_for_selector(CK)
    assert _ck(pg, a).text_content() == "✓"
    _tab(pg, 1)
    assert _ck(pg, a).text_content() == "2" and "Used above in Cy v. Di" in _ck(pg, a).get_attribute("title")
    assert "ruf" in _ck(pg, c3).get_attribute("class") or "ru" not in _ck(pg, c3).get_attribute("class")
    out = pg.evaluate("window._altoExam.outline()")
    assert out.index("Cy v. Di") < out.index("Ann v. Bo") and "see above (Cy v. Di: Negligence)" in out
    # the order is kept with the rest, and an older state without any order change still loads
    pg.reload(); pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert pg.inner_text("#alto-exam .ex-tab >> nth=0").startswith("Cy v. Di")
    assert not errs, errs
    ctx.close()


def test_subsections_count_and_phone_has_move_controls(webkit, page):
    ctx, pg, errs = _start(webkit, page[True], viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                           user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    assert pg.locator("#alto-exam .ex-mv .ex-mvb").count() == 2
    sub = "#alto-exam .ex-sbs[data-sb='breach'] .ex-sb[data-sub='hand']"
    def hand(i):
        _tab_any(pg, i)
        pg.locator("#alto-exam .ex-sbs[data-sb='breach'] .ex-sb[data-sub='hand'] button", has_text="Analyze").click()
        return pg.locator(sub + " .ex-ccr .ex-sp .ex-pm").first
    k = hand(0); k.click(); pg.wait_for_timeout(150)
    k = hand(1)
    assert "ruf" in k.get_attribute("class"); k.click(); pg.wait_for_timeout(150)
    assert pg.locator(sub + " .ex-ccr .ex-sp .ex-pm").first.text_content() == "2"
    assert "see above (Ann v. Bo: Negligence)" in pg.evaluate("window._altoExam.outline()")
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def _tab_any(pg, i):
    pg.click(f"#alto-exam .ex-tab >> nth={i}")
    pg.wait_for_selector("#alto-exam .ex-sbs")


def test_step_chips_from_gates_count_too(webkit, tmp_path):
    import test_exam_gates as G
    f = tmp_path / "g.html"
    f.write_text(G._html(G._payload((G.ACT, G.ACT))), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    for p, d in (("Ann", "Bo"), ("Cy", "Di")):
        pg.click("#alto-exam .ex-new")
        pg.fill("#alto-exam .ex-claim input >> nth=0", p)
        pg.fill("#alto-exam .ex-claim input >> nth=1", d)
        pg.click("#alto-exam .ex-search")
        pg.keyboard.type("risky")
        pg.keyboard.press("Enter")
        pg.wait_for_selector(f'#alto-exam [data-fs="define"] {CK.split(" ", 1)[1]}')
    ck = '#alto-exam [data-fs="define"] .ex-ccr .ex-sp .ex-pm'
    pg.click("#alto-exam .ex-tab >> nth=0"); pg.wait_for_selector(ck)
    pg.locator(ck).first.click(); pg.wait_for_timeout(150)
    assert pg.locator(ck).first.text_content() == "✓"
    pg.click("#alto-exam .ex-tab >> nth=1"); pg.wait_for_selector(ck)
    assert "ruf" in pg.locator(ck).first.get_attribute("class")
    pg.locator(ck).first.click(); pg.wait_for_timeout(150)
    assert pg.locator(ck).first.text_content() == "2"
    assert "see above (Ann v. Bo: Risky activity)" in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_checklist_item_chips_follow_the_case(webkit, tmp_path):
    import test_exam_gates as G
    f = tmp_path / "g2.html"
    f.write_text(G._html(G._payload((G.BOSS, G.BOSS))), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    for p, d in (("Ann", "Bo"), ("Cy", "Di")):
        pg.click("#alto-exam .ex-new")
        pg.fill("#alto-exam .ex-claim input >> nth=0", p)
        pg.fill("#alto-exam .ex-claim input >> nth=1", d)
        pg.click("#alto-exam .ex-search")
        pg.keyboard.type("boss")
        pg.keyboard.press("Enter")
        pg.wait_for_selector('#alto-exam [data-fs="exc"] .ex-checks')
    item = '#alto-exam [data-fs="exc"] .ex-checks li:first-child'
    chip = item + " .ex-chip .ex-ck"
    pg.click("#alto-exam .ex-tab >> nth=0"); pg.wait_for_selector(item)
    assert pg.locator(chip).count() == 0                                     # first use: nothing to show
    pg.locator(item + " input").click(); pg.wait_for_timeout(200)
    pg.click("#alto-exam .ex-tab >> nth=1"); pg.wait_for_selector(item)
    assert "ruf" in pg.locator(chip).first.get_attribute("class")           # unticked item: faint marker
    assert "Used above in Ann v. Bo" in pg.locator(chip).first.get_attribute("title")
    pg.locator(item + " input").click(); pg.wait_for_timeout(200)
    assert pg.locator(chip).first.text_content() == "2"                      # ticked item: the number on the chip
    out = pg.evaluate("window._altoExam.outline()")
    assert "[x] Duty that cannot be handed off (Cole v. Dunn: see above (Ann v. Bo: Boss pays))" in out
    D = "/Users/lukemandel/Library/Application Support/Claude/side-session-notes/local_f1b6f1ba-ada8-40cb-8505-dff8da2f19b1/exam-reuse-1211"
    import os
    if os.path.isdir(D):
        pg.locator('#alto-exam [data-fs="exc"]').screenshot(path=D + "/6-checklist-numbered-chip.png")
    assert not errs, errs
    ctx.close()
