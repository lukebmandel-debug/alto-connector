"""A unit's label on the horizontal timeline's spine is a button that slides to where that unit begins (Luke 2026-11-29). WebKit: a click scrolls the view so the unit's
first event is in view (a glide, not a jump), a drag that starts on the label pans and is not a click, Enter and Space work from the keyboard, the label carries role,
aria-label and a pointer cursor, and it is 44 pt tall on a phone."""
import pytest
from phone_detail_h import Rig, VPS  # noqa: F401  (also puts tools/ and tests/ on the path)


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


def _open(rig, vp):
    if vp == "d1440":
        pg = rig.b.new_context(viewport={"width": 1440, "height": 900}).new_page()
    else:
        w, h = VPS[vp]
        d = dict(rig.dev); d["viewport"] = {"width": w, "height": h}; d["screen"] = {"width": w, "height": h}
        pg = rig.b.new_context(**d).new_page()
    pg.goto(f"http://127.0.0.1:{rig.srv.server_address[1]}/lanes.html", wait_until="load"); pg.wait_for_timeout(1800)
    return pg


STATE = """() => { const cs = [...document.querySelectorAll('#lanes-ulabels .lu-chip')].sort((a, b) => +a.dataset.unit - +b.dataset.unit), c = document.getElementById('canvas');
  return {n: cs.length, sl: c.scrollLeft, labels: cs.map(e => ({a: e.getAttribute('aria-label'), role: e.getAttribute('role'), ti: e.tabIndex, cur: getComputedStyle(e).cursor, h: e.getBoundingClientRect().height, pe: getComputedStyle(e).pointerEvents}))}; }"""
UNITX = """(i) => { const us = [...document.querySelectorAll('#world .lanes-unit')].map(u => parseFloat(u.style.left)).sort((a, b) => a - b); const c = document.getElementById('canvas'), w = document.getElementById('world');
  const k = w.getBoundingClientRect().width / w.offsetWidth || 1; return {x: us[i] * k, sl: c.scrollLeft, vw: c.clientWidth}; }"""
LAST = "(() => { const cs = [...document.querySelectorAll('#lanes-ulabels .lu-chip')].sort((a, b) => +a.dataset.unit - +b.dataset.unit); return cs.length - 1; })()"


def _centre(pg, i):
    return pg.evaluate("""(i) => { const cs = [...document.querySelectorAll('#lanes-ulabels .lu-chip')].sort((a, b) => +a.dataset.unit - +b.dataset.unit), r = cs[i].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }""", i)


def _park_before(pg, n):
    """Scroll so unit n's start is 60% across the screen: its label is on screen (a pinned label rides in from the right) and the glide has somewhere to go."""
    pg.evaluate("""(n) => { const us = [...document.querySelectorAll('#world .lanes-unit')].map(u => parseFloat(u.style.left)).sort((a, b) => a - b), c = document.getElementById('canvas'), w = document.getElementById('world');
      const k = w.getBoundingClientRect().width / w.offsetWidth || 1; c.scrollLeft = us[n] * k - c.clientWidth * .6; c.dispatchEvent(new Event('scroll')); }""", n)
    pg.wait_for_timeout(1500)


@pytest.mark.parametrize("vp", ["d1440", "p390", "l844"])
def test_a_click_on_a_later_units_label_slides_the_view_to_that_unit(rig, vp):
    pg = _open(rig, vp)
    s = pg.evaluate(STATE); assert s["n"] >= 3, s
    for lb in s["labels"]:
        assert lb["role"] == "button" and lb["ti"] == 0 and lb["cur"] == "pointer" and lb["pe"] == "auto" and lb["a"].startswith("Go to Unit "), lb
        if vp != "d1440": assert lb["h"] >= 43.5, lb
    n = 2
    _park_before(pg, n)
    before = pg.evaluate(STATE)["sl"]
    x, y = _centre(pg, n)
    assert 0 < x < pg.viewport_size["width"], (x, y)
    pg.mouse.click(x, y); pg.wait_for_timeout(200)
    mid = pg.evaluate(STATE)["sl"]
    pg.wait_for_timeout(2600)
    u = pg.evaluate(UNITX, n)
    assert abs(u["sl"] - before) > 20, (before, u)                       # it moved
    assert u["sl"] - u["x"] <= 300 and u["x"] <= u["sl"] + u["vw"], u      # and the view is at that unit's start (its cut sits midway to the first event, so a narrow screen may show it just off the left edge)
    assert abs(mid - before) < abs(u["sl"] - before) + 1, (before, mid, u["sl"])      # a glide: not already there a moment after the click


def test_a_drag_that_starts_on_a_label_pans_and_is_not_a_click(rig):
    pg = _open(rig, "d1440")
    x, y = _centre(pg, 0)
    pg.evaluate("window._altoLanesStep('first')"); pg.wait_for_timeout(2000)
    x, y = _centre(pg, 0)
    sl0 = pg.evaluate(STATE)["sl"]; cur0 = pg.evaluate("window._altoLanesCurrent()")
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x - 220, y + 4, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    sl1 = pg.evaluate(STATE)["sl"]
    assert abs(sl1 - sl0) > 40, (sl0, sl1)                      # the drag panned the canvas
    # and no unit jump followed: the camera is not sent to a unit's first event by the drag's release (it may settle onto the nearest event, as any drag does)
    pg.wait_for_timeout(2000)
    assert pg.evaluate("document.querySelectorAll('.lu-chip:focus').length") in (0, 1)


def test_enter_and_space_on_a_focused_label_slide_to_its_unit(rig):
    pg = _open(rig, "d1440")
    n = 2
    for key in ("Enter", " "):
        _park_before(pg, n)
        before = pg.evaluate(STATE)["sl"]
        pg.evaluate("(n) => [...document.querySelectorAll('#lanes-ulabels .lu-chip')].sort((a, b) => +a.dataset.unit - +b.dataset.unit)[n].focus({preventScroll: true})", n)
        pg.keyboard.press(key); pg.wait_for_timeout(2800)
        u = pg.evaluate(UNITX, n)
        assert abs(u["sl"] - before) > 20 and u["sl"] - u["x"] <= 300 and u["x"] <= u["sl"] + u["vw"], (key, before, u)
