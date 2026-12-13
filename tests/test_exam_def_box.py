"""A claim's defenses sit in ONE "Defenses" box; a defense that negates elements strikes them through in the conclusion's element list; a defense
can also only limit recovery (a fourth answer that strikes nothing). Sample text only."""
import copy

import pytest

import test_exam_subsections as S
from test_exam_subsections import _start, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

SHOTS = "/Users/lukemandel/.alto-work/relkit/shots/def-box-"
CW = "Contributory and Comparative Negligence"
PRIM = "Primary Assumption of the Risk"
LIM = "Limits recovery (doesn't bar it)"
NEG = [{"defense": "contrib", "elements": "all", "limits": {"label": LIM, "note": "P's negligence reduces the amount of recovery"}},
       {"defense": "prim", "elements": ["duty"]}]


def claim(negates=NEG):
    c = copy.deepcopy(S.CLAIM)
    if negates is not None:
        c["negates"] = copy.deepcopy(negates)
    return c


def payload(c):
    d = S.payload(c)
    N = lambda i, title, parent, out=None: {"id": i, "act": 0, "tag": "Outcome" if out else "Concept", "title": title, "desc": title + " text.", "parent": parent,
                                          "entity_ids": [], "axis1_values": [], "filters": {"out": out} if out else None}
    d["nodes"] += [N("defs", "Defenses", "neg"), N("contrib", CW, "defs"), N("contrib-y", "Liable: Recovery Reduced", "contrib", "yes"), N("contrib-n", "Not Liable: Recovery Barred", "contrib", "no"),
                   N("prim", PRIM, "defs"), N("prim-y", "Liable: Risk Not Assumed", "prim", "yes"), N("prim-n", "Not Liable: Risk Assumed", "prim", "no")]
    for n in d["nodes"][-7:]:
        if n["filters"] is None:
            n.pop("filters")
    return d


def build(negates=NEG):
    b, nodes, conns = load_brief(payload(claim(negates)))
    return build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("db") / "w.html"
    f.write_text(build(), encoding="utf-8")
    return f


def mark(pg, label, name):
    pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=label).locator(".ex-cw").get_by_role("button", name=name, exact=True).click()
    pg.wait_for_timeout(250)


def rows(pg):
    return pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-concl .ex-cr')].map(e => [e.classList.contains('ex-neg'), e.getAttribute('aria-label'), e.innerText.replace(/\\s+/g, ' ')])")


def test_check_shapes():
    for bad in ([], [{"defense": "x"}], [{"defense": "x", "elements": []}], [{"defense": "x", "elements": "some"}], [{"defense": "x", "elements": "all", "foo": 1}],
                [{"defense": "x", "limits": {"note": "n"}}], [{"defense": "x", "elements": "all", "label": ""}], "all"):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(bad)]})
    exam_mode.check({"claims": [claim()]})
    exam_mode.check({"claims": [claim([{"defense": "x", "limits": {"label": "L"}}])]})


def test_unchanged_without_negates():
    out = build(None)
    assert "negRows" not in out and "ex-defbox" in out
    d = S.T.payload()
    d["brief"].pop("exam", None)
    b, nodes, conns = load_brief(d)
    plain = build_timeline(b, nodes, conns)[0]
    assert "ex-defbox" not in plain and "negRows" not in plain


def test_one_box_in_place_and_negation(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    box = pg.locator("#alto-exam .ex-cols > .ex-defbox")
    assert box.count() == 1 and box.get_attribute("aria-label") == "Defenses" and box.locator(".ex-dbh").text_content() == "Defenses"
    assert [t.strip() for t in box.locator(".ex-stage .ex-sh > span:first-child").all_text_contents()] == ["Defense: " + CW, "Defense: " + PRIM]
    assert pg.evaluate("[...document.querySelector('#alto-exam .ex-cols').children].map(e => e.className.split(' ')[0])") == ["ex-stage", "ex-stage", "ex-defbox"]
    assert [r[0] for r in rows(pg)][:2] == [False, False]
    mark(pg, PRIM, "Bars the claim")                      # strikes Duty only
    r = rows(pg)
    assert [x[0] for x in r[:2]] == [True, False] and "negated" in r[0][1] and "negated by " + PRIM in r[0][2], r
    assert "bars the claim" in pg.locator("#alto-exam .ex-concl .ex-cv").inner_text() and PRIM in pg.locator("#alto-exam .ex-concl .ex-cv").inner_text()
    mark(pg, CW, "Bars the claim")                        # all
    assert [x[0] for x in rows(pg)[:2]] == [True, True]
    out = pg.evaluate("window._altoExam.outline()")
    assert "Defenses:" in out and out.index("Defenses:") > out.index("B. Breach") and "Duty: Open (negated by " + CW + ", " + PRIM + ")" in out, out
    mark(pg, CW, "Does not bar")
    mark(pg, PRIM, "Does not bar")                        # undone
    assert [x[0] for x in rows(pg)[:2]] == [False, False] and "bars the claim" not in pg.locator("#alto-exam .ex-concl .ex-cv").inner_text()
    assert "negated" not in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_limits_recovery(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    st = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=CW)
    assert st.locator(".ex-cw button").all_inner_texts() == ["Open", "Does not bar", "Bars the claim", LIM]
    assert pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM).locator(".ex-cw button").count() == 3
    mark(pg, CW, LIM)
    assert st.locator(".ex-cw button.on").all_inner_texts() == [LIM]
    assert not any(x[0] for x in rows(pg))
    lim = pg.locator("#alto-exam .ex-concl .ex-lim")
    assert "Recovery limited: " + CW in lim.inner_text() and "reduces the amount of recovery" in lim.inner_text()
    assert "bars the claim" not in pg.locator("#alto-exam .ex-concl .ex-cv").inner_text()
    out = pg.evaluate("window._altoExam.outline()")
    assert "Recovery limited: " + CW + " — P's negligence reduces" in out and "Defense: " + CW + " — " + LIM in out, out
    pg.reload()                                           # kept
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-concl .ex-lim")
    mark(pg, CW, "Open")
    assert pg.locator("#alto-exam .ex-concl .ex-lim").count() == 0 and "Recovery limited" not in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_screenshots_desktop_and_phone(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    mark(pg, PRIM, "Bars the claim")
    mark(pg, CW, LIM)
    pg.evaluate("document.documentElement.classList.add('ex-full')")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#alto-exam .ex-top').scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "desktop-limits-primary.png")
    mark(pg, CW, "Bars the claim")
    pg.screenshot(path=SHOTS + "desktop-negated.png")
    pg.evaluate("document.documentElement.classList.remove('ex-full')")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#alto-exam .ex-defbox').scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "desktop-panel.png")
    ctx.close()
    ctx, pg, errs = _start(webkit, page, viewport={"width": 375, "height": 800}, is_mobile=True, has_touch=True)
    mark(pg, CW, "Bars the claim")
    pg.evaluate("document.querySelector('#alto-exam .ex-concl').scrollIntoView()")
    pg.screenshot(path=SHOTS + "phone-375-negated.png")
    over = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-concl *, #alto-exam .ex-defbox *')].some(e => e.getBoundingClientRect().right > innerWidth + 1)")
    assert not over
    pg.evaluate("document.querySelector('#alto-exam .ex-defbox').scrollIntoView()")
    pg.screenshot(path=SHOTS + "phone-375-box.png")
    assert not errs, errs
    ctx.close()
