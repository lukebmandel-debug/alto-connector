"""A checklist inside a defense's box (exam_defchecks.py `defense_checks`): tickable above the defense's conclusion, saved with the claim,
printed under the defense. Built on a page that also has an `in:` element step and a subsection note. Sample text only."""
import copy

import pytest

import test_exam_def_box as DB
import test_exam_subsections as S
from test_exam_subsections import webkit  # noqa: F401  (fixture)


def unfold(pg):
    """Lists start folded (1.9.612); open every one, as a student would, before ticking."""
    for _ in range(8):
        b = pg.locator("#alto-exam .ex-dct[aria-expanded='false']")
        if not b.count():
            return
        b.first.click()
        pg.wait_for_timeout(150)


def _start(webkit, page, **kw):
    ctx, pg, errs = S._start(webkit, page, **kw)
    pg.wait_for_selector("#alto-exam .ex-dck")
    unfold(pg)
    return ctx, pg, errs
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

SHOTS = "/Users/lukemandel/.alto-work/relkit/shots/def-checks-"
PRIM = DB.PRIM
HINT2 = ("Comment c: In order for an express agreement assuming the risk to be effective, it must appear that the plaintiff has given his assent to the terms of the agreement. "
         "Particularly where the agreement is drawn by the defendant, and the plaintiff's conduct with respect to it is merely that of a recipient, it must appear that the terms were "
         "in fact brought home to him and understood by him. Illustration 1: A checks his hat; the ticket's fine print says B won't be liable. Reasonably believing it a mere receipt, "
         "A doesn't read it. B negligently loses the hat. A is not bound.")
HINT3 = ("\u00a7496B: a P who expressly agrees to accept a risk of harm from D's negligent or reckless conduct cannot recover for such harm, unless the agreement is invalid as contrary to public policy. "
         "Comment j (bargaining power): not enforced where no free choice, monopoly, industry-wide clauses, exigent need; a waiver is unenforceable if there is a significant disparity of bargaining power. "
         "Illustration 5: after half an hour finding no parking, A, with important business, leaves his car in B's garage. The ticket (a type in general use in the city) says B won't be liable even for negligence. "
         "A reads and accepts it. B's negligence lets the car be stolen. The ticket does not bar A's recovery. "
         "Hospital patient release: P has no bargaining power, so the release is unenforceable (Tunkl). Many jurisdictions adopted the Tunkl test: applies to public utilities, common carriers (compare with Anderson), "
         "employer-employee, hospitals, and agreements that attempt to avoid liability for violations of law and regulations designed to protect human life.")
DC = [{"defense": "prim", "title": "Express assumption of risk: is the release valid?",
       "hint": "\u00a7496B: a P who expressly agrees to accept a risk of harm from D's negligent or reckless conduct cannot recover for it, unless the agreement is invalid as contrary to public policy.", "chips": ["k1"],
       "items": [{"label": "The release clearly states that D is released from negligence liability"},
                 {"label": "The terms were brought home to P and understood (\u00a7496B cmt. c: hat check ticket)", "hint": HINT2, "chips": ["k1"]},
                 {"label": "Not invalid as against public policy (Tunkl factors; cmt. j: significant disparity of bargaining power)", "hint": HINT3, "chips": ["k2", "k3"]},
                 {"label": "Not gross negligence: excusing it (forgetting to pack a parachute) would be against public policy (Manning)", "chips": ["k4"]},
                 {"label": "D is not a common carrier: most states refuse a carrier's waiver, even at a reduced fare (Anderson)", "chips": ["k6"]}]}]


def claim(dc=DC):
    c = DB.claim()
    c["steps"] = [{"id": "inner", "in": "duty", "title": "A check inside duty", "chips": ["k5"]}]
    c["subsections"][1]["note"] = {"text": "Duty is a question of law for the judge"}
    if dc is not None:
        c["defense_checks"] = copy.deepcopy(dc)
    return c


def build(dc=DC):
    d = DB.payload(claim(dc))
    return build_timeline(*load_brief(d)[:3])[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("dck") / "w.html"
    f.write_text(build(), encoding="utf-8")
    return f


def test_check_shapes():
    one = lambda **kw: [{**DC[0], **kw}]
    bads = [[], "x", [{"defense": "prim"}], one(title=""), one(items=[]), one(items=[{"label": "x"}] * 13), one(items=[{"label": "x" * 401}]),
            one(items=[{"label": "a"}, {"label": "a"}]), one(items=[{"label": "a", "foo": 1}]), one(items=[{"label": "a", "hint": ""}]), one(items=[{"label": "a", "hint": "x" * 1501}]),
            one(hint="x" * 601), one(chips="k1"), one(option=""), one(foo=1), [{**DC[0], "defense": ""}]]
    for b in bads:
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(b)]})
    exam_mode.check({"claims": [claim()]})
    exam_mode.check({"claims": [claim(one(option="prim-y"))]})


def test_table_and_byte_identical():
    b, nodes, _ = load_brief(DB.payload(claim()))[:3]
    c = exam_mode.table(b, nodes)["claims"][0]
    assert len(c["dc"]) == 1 and c["dc"][0]["j"] == 1 and [i["l"] for i in c["dc"][0]["i"]][0].startswith("The release clearly")
    assert c["dc"][0]["i"][2]["h"] == HINT3 and c["dc"][0]["i"][2]["c"] == ["k2", "k3"] and "dc" not in c["df"][1]
    plain = build(None)
    assert "dcEl" not in plain and "ex-dck" not in plain and "sbNoteEl" in plain and "inEl(" in plain
    assert "dcEl" in build()


def tick(pg, text):
    pg.locator("#alto-exam .ex-defbox .ex-dck li", has_text=text).locator("input").click()
    pg.wait_for_timeout(250)


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    stg = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM)
    assert pg.locator("#alto-exam .ex-defbox .ex-dck").count() == 1 and stg.locator(".ex-dck").count() == 1
    assert pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=DB.CW).locator(".ex-dck").count() == 0
    # above the stage's conclusion
    assert pg.evaluate("(()=>{const s=[...document.querySelectorAll('#alto-exam .ex-defbox .ex-stage')].find(x=>x.textContent.includes('Primary'));"
                       "return !!(s.querySelector('.ex-dck').compareDocumentPosition(s.querySelector('.ex-ec')) & 4)})()")
    assert stg.locator(".ex-dci").nth(1).inner_text().startswith("\u00a7496B") and stg.locator(".ex-dci").count() == 2 and stg.locator(".ex-dck li").count() == 5
    assert "express assumption of risk" in stg.locator(".ex-dck .ex-sh").inner_text().lower()
    tick(pg, "clearly states")
    tick(pg, "Not invalid")
    assert stg.locator(".ex-dck li.on").count() == 2
    out = pg.evaluate("window._altoExam.outline()")
    assert "Express assumption of risk: is the release valid?:" in out and "[x] The release clearly states" in out and "[x] Not invalid as against" in out and "Not gross" not in out, out
    assert out.index("[x] The release") > out.index("Defense: " + PRIM)
    pg.reload()                                            # saved with the claim
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-dck")
    assert pg.locator("#alto-exam .ex-dck li.on").count() == 2
    tick(pg, "clearly states")
    tick(pg, "Not invalid")
    assert pg.locator("#alto-exam .ex-dck li.on").count() == 0 and "[x]" not in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_screenshots_desktop_and_phone(webkit, page):
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    tick(pg, "clearly states")
    pg.evaluate("document.documentElement.classList.add('ex-full')")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#alto-exam .ex-defbox').scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "desktop.png")
    ctx.close()
    ctx, pg, errs = _start(webkit, page, viewport={"width": 375, "height": 800})
    pg.evaluate("document.querySelector('#alto-exam .ex-dck').scrollIntoView({block: 'start'})")
    pg.wait_for_timeout(300)
    pg.screenshot(path=SHOTS + "phone-375.png")
    assert pg.evaluate("document.documentElement.scrollWidth <= 376")
    assert not errs, errs
    ctx.close()


def test_sides_pill_on_every_item(webkit, page):
    """Change A: every checklist item has a closed-by-default P argues / D argues pill; text saves per item and prints under it."""
    ctx, pg, errs = _start(webkit, page, viewport={"width": 1300, "height": 900})
    stg = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM)
    assert stg.locator(".ex-dck li").count() == 5 and stg.locator(".ex-dcst").count() == 5 and stg.locator(".ex-dcp").count() == 0
    stg.locator(".ex-dcst").nth(1).click()
    pg.wait_for_timeout(250)
    assert stg.locator(".ex-dcp").count() == 1 and stg.locator(".ex-dck li").nth(1).locator(".ex-dcp").count() == 1
    K = stg.locator(".ex-dcst").nth(1).get_attribute("data-ds")
    assert K.endswith(".0.1"), K
    stg.locator("textarea[data-dt='p" + K + "']").fill("P: the ticket was a mere receipt")
    stg.locator("textarea[data-dt='d" + K + "']").fill("D: P read the ticket")
    pg.wait_for_timeout(250)
    assert stg.locator(".ex-dcst.has").count() == 1
    out = pg.evaluate("window._altoExam.outline()")      # filled but unticked: still printed under the item
    assert "P argues: P: the ticket was a mere receipt" in out and "D argues: D: P read the ticket" in out, out
    assert out.index("The terms were brought home") < out.index("P argues: P: the ticket")
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-dck")
    st = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM)
    assert st.locator(".ex-dcst.has").count() == 1 and st.locator(".ex-dcp").count() == 0     # saved; closed again
    st.locator(".ex-dcst.has").click()
    assert st.locator("textarea[data-dt='d" + K + "']").input_value() == "D: P read the ticket"
    for t in ("p" + K, "d" + K):
        st.locator("textarea[data-dt='%s']" % t).fill("")
    pg.wait_for_timeout(250)
    assert "P argues" not in pg.evaluate("window._altoExam.outline()") and st.locator(".ex-dcst.has").count() == 0
    assert not errs, errs
    ctx.close()


def test_sides_pill_screenshots(webkit, page):
    for nm, vp in (("desktop", {"width": 1300, "height": 900}), ("phone-375", {"width": 375, "height": 800})):
        ctx, pg, errs = _start(webkit, page, viewport=vp)
        pg.evaluate("document.documentElement.classList.add('ex-full')")
        pg.locator("#alto-exam .ex-dck .ex-dcst").nth(1).click()
        pg.wait_for_timeout(300)
        pg.locator("#alto-exam .ex-dck textarea.ex-dcx").first.fill("P will say the ticket looked like a receipt.")
        pg.evaluate("document.querySelector('#alto-exam .ex-dck').scrollIntoView({block: 'start'})")
        pg.wait_for_timeout(300)
        pg.screenshot(path="/Users/lukemandel/.alto-work/relkit/shots/def-pd-" + nm + ".png")
        if nm.startswith("phone"):
            assert pg.evaluate("document.documentElement.scrollWidth <= 376")
        assert not errs, errs
        ctx.close()


# ── Change B: `sets` ──
EX = {"label": "P was a firefighter or other rescuer", "hint": "the exception"}
SETS = [{**DC[0], "sets": {"when": "all", "result": "bars"}},
        {"defense": "prim", "title": "Exception: does it still apply?", "sets": {"when": "any", "result": "open"},
         "items": [{"label": "D recklessly or intentionally harmed P"}, {"label": "The risk was created by D's own violation of a statute"}]}]


def sets_page(tmp_path_factory, dc=SETS):
    f = tmp_path_factory.mktemp("dcs") / "w.html"
    f.write_text(build(dc), encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def spage(tmp_path_factory):
    return sets_page(tmp_path_factory)


def test_sets_shapes_and_table():
    one = lambda **kw: [{**DC[0], **kw}]
    for bad in ({"when": "all"}, {"when": "some", "result": "bars"}, {"when": "all", "result": "met"}, {"when": "all", "result": "bars", "x": 1}, "all"):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(one(sets=bad))]})
    exam_mode.check({"claims": [claim(SETS)]})
    b, nodes, _ = load_brief(DB.payload(claim(SETS)))[:3]
    c = exam_mode.table(b, nodes)["claims"][0]
    assert c["dc"][0]["s"] == ["all", "bars"] and c["dc"][1]["s"] == ["any", "open"]
    assert "s" not in exam_mode.table(*load_brief(DB.payload(claim()))[:2])["claims"][0]["dc"][0]


def concl(pg):
    return pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM).locator(".ex-ln.on").inner_text()


def pick(pg, text):
    pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM).locator(".ex-ln", has_text=text).click()
    pg.wait_for_timeout(250)


def test_sets_suggests_and_a_tap_wins(webkit, spage):
    ctx, pg, errs = _start(webkit, spage, viewport={"width": 1300, "height": 900})
    stg = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM)
    assert concl(pg) == "Open" and stg.locator("[data-dcrd='0.0'], .ex-dcrd").first.inner_text() == "0 of 5 met"
    for t in ("clearly states", "brought home", "Not invalid", "Not gross"):
        tick(pg, t)
    assert "4 of 5 met" in stg.locator(".ex-dcrd").first.inner_text() and concl(pg) == "Open"
    tick(pg, "D is not a common carrier")
    assert stg.locator(".ex-dcrd").first.inner_text().startswith("All met: bars the claim") and concl(pg) == "Bars the claim"
    out = pg.evaluate("window._altoExam.outline()")
    assert "Bars the claim (the checklist is met" in out and "bars the claim" in out.lower(), out
    # the other list's exception overrides the bar
    tick(pg, "D recklessly")
    assert concl(pg) == "Does not bar" and stg.locator(".ex-dcrd").nth(1).inner_text().startswith("Exception applies: doesn’t bar")
    assert "overridden by an exception" in stg.locator(".ex-dcrd").first.inner_text()
    tick(pg, "D recklessly")
    assert concl(pg) == "Bars the claim"
    # a tapped answer always wins, even over a checklist that says otherwise
    pick(pg, "Does not bar")
    assert concl(pg) == "Does not bar" and "your answer stands" in stg.locator(".ex-dcrd").first.inner_text()
    tick(pg, "clearly states")
    assert concl(pg) == "Does not bar"
    pick(pg, "Open")                                         # back to following the checklist (now 4 of 5)
    assert concl(pg) == "Open"
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()"); pg.wait_for_selector("#alto-exam .ex-dck")
    assert concl(pg) == "Open" and not errs, errs
    ctx.close()


def test_sets_screenshot(webkit, spage):
    ctx, pg, errs = _start(webkit, spage, viewport={"width": 1300, "height": 900})
    for t in ("clearly states", "brought home", "Not invalid", "Not gross", "D is not a common carrier"):
        tick(pg, t)
    pg.evaluate("document.documentElement.classList.add('ex-full')")
    pg.wait_for_timeout(400)
    pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-defbox .ex-ec')].pop().scrollIntoView({block: 'end'})")
    pg.screenshot(path="/Users/lukemandel/.alto-work/relkit/shots/def-sets-desktop.png")
    assert not errs, errs
    ctx.close()


def test_lists_start_folded_and_say_their_result(webkit, spage):
    """Luke 2026-12-13: "these questions should be collapsed until the user opens them"; folded, the row still says what the ticks decided."""
    ctx, pg, errs = S._start(webkit, spage, viewport={"width": 1300, "height": 900})
    pg.wait_for_selector("#alto-exam .ex-dck")
    stg = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM)
    n = stg.locator(".ex-dck").count()
    assert n >= 2 and stg.locator(".ex-dck.shut").count() == n and stg.locator(".ex-dck li").count() == 0
    assert stg.locator(".ex-dct[aria-expanded='false']").count() == n
    stg.locator(".ex-dct").first.click(); pg.wait_for_timeout(200)
    assert stg.locator(".ex-dck").first.locator("li").count() == 5 and stg.locator(".ex-dct").first.get_attribute("aria-expanded") == "true"
    for t in ("clearly states", "brought home", "Not invalid", "Not gross", "D is not a common carrier"):
        tick(pg, t)
    assert concl(pg) == "Bars the claim"
    stg.locator(".ex-dct").first.click(); pg.wait_for_timeout(200)          # fold it again: the row keeps the result
    assert stg.locator(".ex-dck").first.locator("li").count() == 0
    assert stg.locator(".ex-dcsm.hit").first.inner_text().lower().startswith("all met: bars the claim") and concl(pg) == "Bars the claim"
    stg.locator(".ex-dct").nth(1).click(); pg.wait_for_timeout(200)
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()"); pg.wait_for_selector("#alto-exam .ex-dck")
    stg = pg.locator("#alto-exam .ex-defbox .ex-stage", has_text=PRIM)
    assert stg.locator(".ex-dct").nth(1).get_attribute("aria-expanded") == "true" and stg.locator(".ex-dct").first.get_attribute("aria-expanded") == "false"   # saved
    pg.evaluate("document.documentElement.classList.add('ex-full')"); pg.wait_for_timeout(300)
    stg.locator(".ex-dck").first.scroll_into_view_if_needed()
    pg.screenshot(path="/Users/lukemandel/.alto-work/relkit/shots/def-folded.png")
    assert not errs, errs
    ctx.close()


def test_each_list_says_what_ticking_does(webkit, spage):
    """Luke 2026-12-13: "am I supposed to check off all of the boxes or only some of them?" """
    ctx, pg, errs = _start(webkit, spage, viewport={"width": 1300, "height": 900})
    ks = [t.lower() for t in pg.locator("#alto-exam .ex-defbox .ex-dck .ex-sh .ex-k").all_inner_texts()]
    assert any("tick each one the facts satisfy" in t and "all ticked: the defense bars the claim" in t for t in ks), ks
    assert any("tick any the facts show" in t and "one is enough: the defense doesn" in t for t in ks), ks
    assert not errs, errs
    ctx.close()
