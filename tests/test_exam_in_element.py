"""A step with `in: <element>` renders inside that element's analysis box (exam_inel.py). Sample text only."""
import copy
import os

import pytest

import test_exam_mode as T
import test_exam_subsections as S
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

SHOTS = os.environ.get("INEL_SHOTS", "/tmp/inel-shots-")
CLAIM = {"card": "neg", "title": "Negligence", "elements": ["commercial", "duty", "defect", "causation", "damages"],
         "steps": [{"id": "known", "title": "Danger not known in the community", "in": "duty", "chips": ["k1", "k2"]},
                   {"id": "same", "title": "Reached P unchanged", "in": "defect", "chips": ["k3"]},
                   {"id": "heed", "title": "Heeding presumption", "in": "causation", "chips": ["k4"]},
                   {"id": "second", "title": "A second duty check", "in": "duty", "chips": ["k5"]}],
         "subsections": [{"element": "duty", "gate": {"title": "What kind of seller is D?", "options": [
             {"id": "mfr", "label": "Manufacturer", "met": True}, {"id": "other", "label": "Other seller"}]}}]}


def _payload(claim):
    d = S.payload(claim)
    d["brief"]["entities"] += [{"id": x, "name": x.title(), "summary": x, "sections": []} for x in ("commercial", "defect", "causation", "damages")]
    return d


def _claim(**kw):
    c = copy.deepcopy(CLAIM)
    c.update(kw)
    return c


def test_shape_and_bad_shapes():
    b, nodes = load_brief(_payload(CLAIM))[:2]
    validate_brief(b)
    c = exam_mode.table(b, nodes)["claims"][0]
    assert [f.get("in") for f in c["fs"]] == ["duty", "defect", "causation", "duty"]
    assert all(o[0] == "s" for o in c["or"])                           # not separate rows
    for bad in ({"at": "end"}, {"in": "nope"}, {"kind": "checklist"}, {"in": ""}):
        d = _claim()
        d["steps"][0] = {**d["steps"][0], **bad}
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [d]})
    d = _claim()
    d["steps"][1]["at"] = "after:known"
    d["steps"][1]["in"] = "defect"
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [d]})


def test_pages_without_in_do_not_carry_the_code():
    plain = _claim()
    plain["steps"] = [{"id": "x", "title": "A step"}]
    b, nodes, conns = load_brief(_payload(plain))
    assert "inDefs(" not in build_timeline(b, nodes, conns)[0]
    b, nodes, conns = load_brief(_payload(CLAIM))
    assert "inDefs(" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("inel") / "inel.html"
    b, nodes, conns = load_brief(_payload(CLAIM))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _start(webkit, page, **kw):
    ctx, pg, errs = T._open(webkit, page, **kw)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    return ctx, pg, errs


def _duty(pg):
    return pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-ins[data-ins=duty]")).first


def test_checks_live_in_the_box_and_roll_up(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    duty = _duty(pg)
    # inside the Duty box, in list order, between the gate and the Conclusion; none as a separate row
    assert duty.locator(".ex-in").count() == 2 and pg.locator("#alto-exam .ex-stage[data-fs]").count() == 0
    order = duty.evaluate("s => [...s.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-sbs") < order.index("ex-ins") < order.index("ex-ec")
    first = duty.locator(".ex-in").first
    assert first.locator(".ex-dm").count() == 2 and first.locator(".ex-pcol").count() == 1 and first.locator(".ex-dnc").count() == 1
    duty.locator(".ex-sbs .ex-sbg button", has_text="Manufacturer").click()
    duty = _duty(pg)
    assert "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    # P / D text and a case
    first = duty.locator(".ex-in").first
    first.locator(".ex-pcol textarea").first.fill("P says common knowledge fails")
    first.locator(".ex-dx").first.fill("D says it is obvious")
    first.locator(".ex-cc .ex-ck").first.click()
    pg.wait_for_timeout(300)
    # a Not met sub-check turns the element Not met (over the gate's Met), until the reader answers
    _duty(pg).locator(".ex-in").first.get_by_role("button", name="Not met", exact=True).click()
    pg.wait_for_timeout(300)
    duty = _duty(pg)
    out = pg.evaluate("window._altoExam.outline()")
    assert "Duty — Not met" in out and "Danger not known in the community — Not met" in out
    assert "P will argue: P says common knowledge fails" in out and "D will respond: D says it is obvious" in out
    assert out.index("Duty — Not met") < out.index("Danger not known") < out.index("Defect")
    assert duty.locator(".ex-ec:not(.slim) .ex-setby").count() == 1
    pg.wait_for_timeout(300)
    pg.screenshot(path=f"{SHOTS}2-notmet.png")
    duty.locator(".ex-ec:not(.slim)").get_by_role("button", name="Met", exact=True).click()   # the reader's own answer wins
    assert "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    duty = _duty(pg)
    duty.locator(".ex-ec:not(.slim)").get_by_role("button", name="Open", exact=True).click()      # Open hands it back to the automatic Not met
    assert "Duty — Not met" in pg.evaluate("window._altoExam.outline()")
    assert not errs


def test_gate_and_checks_in_one_box_shot_and_saved(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    duty = _duty(pg)
    duty.locator(".ex-sbs .ex-sbg button", has_text="Other seller").click()
    duty = _duty(pg)
    duty.locator(".ex-in").first.locator(".ex-pcol textarea").first.fill("P argues it")
    duty.locator(".ex-in").first.locator(".ex-cc .ex-ck").first.click()
    duty.locator(".ex-in").first.get_by_role("button", name="Met", exact=True).click()
    pg.wait_for_timeout(500)
    assert "Duty — Open" in pg.evaluate("window._altoExam.outline()")      # Met inside is not all-clear for the element
    _duty(pg).scroll_into_view_if_needed()
    pg.screenshot(path=f"{SHOTS}1-duty-gate-and-check.png")
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    first = _duty(pg).locator(".ex-in").first
    assert first.locator(".ex-pcol textarea").first.input_value() == "P argues it"
    assert first.locator(".ex-ln.on", has_text="Met").count() == 1 and first.locator(".ex-ck.on").count() == 1
    assert not errs


def test_bubble_does_not_count_the_checks(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    assert pg.evaluate("window._altoExam.outline()").count("Danger not known") == 0     # untouched checks are not printed
    assert pg.locator("#alto-exam .ex-cb").count() >= 1
    assert not errs


def test_phone_width(webkit, page):
    ctx, pg, errs = T._open(webkit, page, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-ins", state="attached")
    pg.evaluate("document.querySelectorAll('#alto-exam .ex-sbs[data-sb=duty] .ex-sbg button')[1].click()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#alto-exam .ex-ins[data-ins=duty]').scrollIntoView()")
    pg.wait_for_timeout(300)
    pg.screenshot(path=f"{SHOTS}3-phone.png")
    assert not errs


# --- a checklist inside an element box, waiting on that same element's gate ---
RX = _claim()
RX["steps"] = [{"id": "drugs", "kind": "checklist", "gate": False, "in": "defect", "title": "Four approaches (depends on place)",
                "items": [{"label": f"Approach {n}", "chips": [f"k{n}"], "when": {"element": "defect", "option": "rx"}} for n in range(1, 5)]}]
RX["subsections"] = [{"element": "defect", "gate": {"title": "Prescription drug?", "options": [
    {"id": "rx", "label": "Yes, a prescription drug"}, {"id": "other", "label": "No"}]}}]


def test_checklist_in_an_element_waits_on_its_gate(webkit, tmp_path):
    exam_mode.check({"claims": [RX]})
    f = tmp_path / "rx.html"
    b, nodes, conns = load_brief(_payload(RX))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs[data-sb=defect]", state="attached")
    assert pg.locator("#alto-exam .ex-ins").count() == 0                      # the whole checklist, heading included, is hidden
    pg.locator("#alto-exam .ex-sbs[data-sb=defect] .ex-sbg button", has_text="Yes, a prescription").click()
    box = pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-ins[data-ins=defect]")).first
    assert box.locator(".ex-checks li").count() == 4 and box.locator(".ex-ins .ex-ec").count() == 0    # gate:false: no Met / Not met
    box.locator(".ex-checks li input").nth(1).check()
    pg.wait_for_timeout(300)
    li = pg.locator("#alto-exam .ex-ins .ex-checks li.on")
    assert li.locator(".ex-pcol").count() == 1 and li.locator(".ex-dm").count() >= 1
    li.locator(".ex-pcol textarea").first.fill("P argues approach two")
    pg.wait_for_timeout(300)
    out = pg.evaluate("window._altoExam.outline()")
    assert "[x] Approach 2" in out and "P argues approach two" in out and "Defect — Open" in out
    pg.locator("#alto-exam .ex-ins").first.scroll_into_view_if_needed()
    pg.screenshot(path=f"{SHOTS}4-checklist-in-element.png")
    pg.locator("#alto-exam .ex-sbs[data-sb=defect] .ex-sbg button", has_text="No").click()
    assert pg.locator("#alto-exam .ex-ins").count() == 0 and "Approach 2" not in pg.evaluate("window._altoExam.outline()")
    assert not errs
