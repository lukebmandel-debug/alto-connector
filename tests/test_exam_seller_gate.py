"""A checklist item that waits on a subsection gate answer (exam_gates.py `when`), and a gate option that marks the element Not met
(exam_subs.py `met: false`). Sample text only."""
import copy
import os

import pytest

import test_exam_mode as T
import test_exam_subsections as S
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

SHOTS = os.environ.get("SELLER_SHOTS", "/tmp/seller-shots-")
WHEN = {"element": "duty", "option": "nonmfr"}
DEFENSE = "Seller immune in some places"
CLAIM = {"card": "neg", "title": "Negligence", "elements": ["duty", "breach"],
         "steps": [{"id": "defs", "title": "Defenses", "kind": "checklist", "gate": False, "items": [
             {"label": "Contributory fault"}, {"label": DEFENSE, "chips": ["acts"], "when": WHEN}]}],
         "subsections": [{"element": "duty", "card": "duty-card", "gate": {"title": "What kind of seller is D?", "options": [
             {"id": "mfr", "label": "Manufacturer", "met": True},
             {"id": "nonmfr", "label": "Nonmanufacturing seller", "met": True, "cards": ["acts"]},
             {"id": "casual", "label": "Not in the business", "met": False}]}}]}


def _claim(**kw):
    c = copy.deepcopy(CLAIM)
    c.update(kw)
    return c


def test_the_item_carries_its_condition_and_bad_whens_are_refused():
    b, nodes = load_brief(S.payload(CLAIM))[:2]
    validate_brief(b)
    c = exam_mode.table(b, nodes)["claims"][0]
    assert c["fs"][0]["it"][1]["w"] == {"e": "duty", "o": ["nonmfr"]} and "w" not in c["fs"][0]["it"][0]
    assert [o.get("n") for o in c["st"][0]["sg"]["o"]] == [None, None, 1] and c["st"][0]["sg"]["o"][1]["c"] == ["acts"]
    for w in ({"element": "duty", "option": "nope"}, {"element": "breach", "option": "mfr"}, {"element": "duty"}, {"option": "mfr"},
              {"element": "duty", "option": []}, "x", {"element": "duty", "option": "mfr", "x": 1}):
        d = _claim()
        d["steps"][0]["items"][1]["when"] = w
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [d]})
    d = _claim()
    d["steps"][0]["items"][1]["when"] = {"element": "duty", "option": ["mfr", "nonmfr"]}
    exam_mode.check({"claims": [d]})


def test_pages_without_the_new_fields_do_not_carry_the_code():
    plain = _claim()
    del plain["steps"][0]["items"][1]["when"]
    plain["subsections"][0]["gate"]["options"][2]["met"] = True
    b, nodes, conns = load_brief(S.payload(plain))
    html = build_timeline(b, nodes, conns)[0]
    assert "wOk(" not in html and "ex-when" not in html and "want = o.m" not in html
    b, nodes, conns = load_brief(S.payload(CLAIM))
    html = build_timeline(b, nodes, conns)[0]
    assert "wOk(" in html and "want = o.m" in html


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("seller") / "seller.html"
    b, nodes, conns = load_brief(S.payload(CLAIM))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _items(pg):
    return pg.evaluate("[...document.querySelectorAll('#alto-exam [data-fs=defs] .ex-checks li')].map(l => l.textContent.trim())")


def _shot(pg, name):
    pg.screenshot(path=f"{SHOTS}{name}.png")


def test_the_defense_lights_only_for_the_right_seller(webkit, page):
    ctx, pg, errs = S._start(webkit, page)
    ask = lambda t: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text=t)
    assert _items(pg) == ["Contributory fault"]
    _shot(pg, "1-before")
    ask("Nonmanufacturing").click()
    assert _items(pg) == ["Contributory fault", DEFENSE]
    assert pg.locator("#alto-exam [data-fs=defs] li.ex-when").count() == 1
    pg.locator("#alto-exam [data-fs=defs] li.ex-when input").check()
    assert pg.evaluate("window._altoExam.outline()").count(DEFENSE) == 1
    pg.wait_for_timeout(300)
    _shot(pg, "2-nonmfr")
    ask("Manufacturer").click()                          # wrong type: hidden, saved tick kept but not counted or printed
    assert _items(pg) == ["Contributory fault"] and DEFENSE not in pg.evaluate("window._altoExam.outline()")
    ask("Nonmanufacturing").click()
    assert pg.locator("#alto-exam [data-fs=defs] li.ex-when input").is_checked()
    ask("Nonmanufacturing").click()                      # un-answered: hidden again
    assert _items(pg) == ["Contributory fault"]
    assert not errs


def test_a_not_met_answer_marks_the_element_not_met_until_answered(webkit, page):
    ctx, pg, errs = S._start(webkit, page)
    ask = lambda t: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text=t)
    ask("Not in the business").click()
    assert "Duty — Not met" in pg.evaluate("window._altoExam.outline()")
    ask("Manufacturer").click()                          # moving to a Met answer replaces the automatic Not met
    assert "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    ask("Manufacturer").click()
    assert "Duty — Open" in pg.evaluate("window._altoExam.outline()")
    ask("Not in the business").click()
    pg.locator("#alto-exam .ex-stage", has_text="Duty").first.get_by_role("button", name="Met", exact=True).first.click()   # the reader's own answer stays
    ask("Not in the business").click()
    assert "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    assert not errs


def test_phone_width(webkit, page, tmp_path):
    ctx, pg, errs = T._open(webkit, page, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs", state="attached")
    pg.evaluate("document.querySelectorAll('#alto-exam .ex-sbs[data-sb=duty] .ex-sbg button')[1].click()")
    pg.wait_for_timeout(400)
    assert _items(pg) == ["Contributory fault", DEFENSE]
    pg.evaluate("document.querySelector('#alto-exam [data-fs=defs]').scrollIntoView()")
    pg.wait_for_timeout(300)
    _shot(pg, "3-phone")
    assert not errs


# --- a gate with no cards on any option (a gate-only element), and an option's chips ---
ONLY = _claim()
ONLY["subsections"] = [{"element": "duty", "gate": {"title": "What kind of seller is D?", "options": [
    {"id": "mfr", "label": "Manufacturer", "met": True},
    {"id": "nonmfr", "label": "Nonmanufacturing seller", "met": True, "chips": ["k1"]},
    {"id": "casual", "label": "Not in the business", "met": False}]}}]
ONLY["steps"][0]["items"][1]["chips"] = []


def test_a_gate_with_no_cards_is_allowed_and_carries_its_chips():
    b, nodes = load_brief(S.payload(ONLY))[:2]
    validate_brief(b)
    st = exam_mode.table(b, nodes)["claims"][0]["st"][0]
    assert st["sub"] == [] and [o["i"] for o in st["sg"]["o"]] == ["mfr", "nonmfr", "casual"] and st["sg"]["o"][1]["ch"] == ["k1"]
    d = copy.deepcopy(ONLY)
    d["subsections"][0]["gate"]["options"][1]["chips"] = "k1"
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [d]})
    b, nodes, conns = load_brief(S.payload(CLAIM))
    assert "if(s.sub.length)" not in build_timeline(b, nodes, conns)[0]


def test_gate_only_page(webkit, tmp_path):
    f = tmp_path / "only.html"
    b, nodes, conns = load_brief(S.payload(ONLY))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = S._start(webkit, f)
    sb = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert sb.locator(".ex-lead").count() == 0 and sb.locator(".ex-sb").count() == 0
    sb.locator(".ex-sbg button", has_text="Nonmanufacturing").click()
    assert _items(pg) == ["Contributory fault", DEFENSE]
    assert "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    sb = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert sb.locator(".ex-cc .ex-chip").count() == 1
    sb.locator(".ex-cc .ex-ck").first.click()
    pg.wait_for_timeout(300)
    assert pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-cc .ex-ck.on").count() == 1
    _shot(pg, "4-gateonly")
    assert not errs
