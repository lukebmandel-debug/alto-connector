"""Exam Mode recs for the Torts final (recs.md in relkit/final-2025): P10 Duplicate claim, and the items stacked on it.
Built on the made-up fixture in test_exam_mode.py (no real course content). Text mode, WebKit."""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_exam_mode as T  # noqa: E402
from test_exam_mode import _open, webkit  # noqa: E402,F401
from alto.build.builder import build_timeline, load_brief  # noqa: E402

SHOTS = Path.home() / ".alto-work/relkit/shots"


def build_page(tmp_path_factory, name, mut=None, mode="text"):
    old, T.INPUT = T.INPUT, mode
    try:
        d = T.payload()
        d["brief"]["entities"][0]["name"] = "Duty"
        d["brief"]["entities"][1]["name"] = "Breach"
        d["brief"]["entities"][2]["name"] = "Causation"
        if mut:
            mut(d)
        b, nodes, conns = load_brief(copy.deepcopy(d))
        f = tmp_path_factory.mktemp(name) / "wrongs.html"
        f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
        return f
    finally:
        T.INPUT = old


@pytest.fixture(scope="module")
def page_a(tmp_path_factory):
    return build_page(tmp_path_factory, "recs")


def new_claim(pg, p="Lena", d="Jax", fo="the foot", ev="the fall"):
    pg.click("#alto-exam .ex-new")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    pg.evaluate("""([p, d, fo, ev]) => { const set = (e, v) => { e.value = v; e.dispatchEvent(new Event('input')); };
        const i = document.querySelectorAll('#alto-exam .ex-claim input'); set(i[0], p); set(i[1], d);
        set(document.querySelector('#alto-exam .ex-for'), fo); set(document.querySelector('#alto-exam .ex-ev'), ev); }""", [p, d, fo, ev])
    pg.wait_for_timeout(150)


def state(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).filter(k => k.startsWith('alto-exam:'))[0]))")


def open_exam(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")


def test_duplicate_for_a_new_defendant(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    pg.fill("#alto-exam .ex-cn", "Lena wins v. Jax")
    pg.evaluate("() => { document.querySelectorAll('#alto-exam .ex-stage')[0].querySelector('.ex-ln:nth-child(2)').click(); }")  # Duty: Met
    pg.evaluate("() => { document.querySelectorAll('#alto-exam .ex-stage')[1].querySelector('.ex-ln:nth-child(2)').click(); }")  # Causation: Met
    pg.wait_for_timeout(150)
    pg.click("#alto-exam .ex-dupw .ex-dup")
    pg.get_by_role("button", name="New defendant").click()
    pg.wait_for_timeout(250)
    s = state(pg)
    a, b = s["claims"]
    assert s["cur"] == b["u"] and a["u"] != b["u"]
    assert (b["p"], b["d"], b["fo"], b["ev"]) == ("Lena", "", "the foot", "the fall")
    assert "cn" not in b and a["cn"] == "Lena wins v. Jax"
    assert b["mo"] == a["mo"] and a.get("rc") is None
    assert sorted(b["rc"]) == ["0", "2"]                                      # Duty and Breach turn on D (stages: Duty, Causation, Breach)
    assert pg.evaluate("document.activeElement.getAttribute('aria-label')") == "Defendant"
    assert pg.locator("#alto-exam .ex-rc").count() == 2
    assert pg.locator("#alto-exam .ex-tab .ex-cb.ok").count() == 0
    # the first touch clears one flag, and only that one
    pg.locator("#alto-exam .ex-stage").nth(0).locator(".ex-ln").nth(1).click()
    pg.wait_for_timeout(200)
    assert sorted(state(pg)["claims"][1]["rc"]) == ["2"] and pg.locator("#alto-exam .ex-rc").count() == 1
    pg.screenshot(path=str(SHOTS / "recs-p10.png"))
    assert not errs, errs
    ctx.close()


def test_duplicate_for_a_new_plaintiff_and_old_saves(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    pg.click("#alto-exam .ex-dupw .ex-dup")
    pg.get_by_role("button", name="New plaintiff").click()
    pg.wait_for_timeout(250)
    a, b = state(pg)["claims"]
    assert (b["p"], b["d"]) == ("", "Jax")
    assert sorted(b["rc"]) == ["0", "1"]                                      # Causation and Duty; Breach stays
    assert pg.evaluate("document.activeElement.getAttribute('aria-label')") == "Plaintiff"
    pg.click("#alto-exam .ex-dupw .ex-dup")
    pg.get_by_role("button", name="Cancel").last.click()
    assert len(state(pg)["claims"]) == 2
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-tab:not(.ex-new)").count() == 2 and pg.locator("#alto-exam .ex-rc").count() == 2
    assert not errs, errs
    ctx.close()


def test_duplicate_on_a_phone(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a, viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    open_exam(pg)
    new_claim(pg)
    pg.click("#alto-exam .ex-dupw .ex-dup")
    box = pg.locator("#alto-exam .ex-dupw").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 376
    pg.screenshot(path=str(SHOTS / "recs-p10-phone.png"))
    pg.get_by_role("button", name="New defendant").click()
    pg.wait_for_timeout(250)
    assert len(state(pg)["claims"]) == 2
    assert not errs, errs
    ctx.close()
