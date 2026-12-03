"""A phone held sideways on a horizontal timeline with Extend on (Luke 2026-12-03: "please look into horizontal timeline in landscape
mode on mobile, it has significant navigation problems").

The board is taller than a sideways phone (cards above and below the line do not both fit between the header row and the step bar).
Extend's camera rule for that case (lanes._EXT_SWAPS, camFor) brings the view up or down just enough to show the event's card whole,
but the lock's one spine height (lanes_nav buildPath, 1.9.407) flattened every stop to the median height on phones too: a step, a
key or a swipe landed with the card above the top of the screen or under the step bar, and a tap on it hit the step bar. The lock's
flat path stays on desktop; a phone's whole view keeps each stop's own height. Upright phones are unchanged (their board fits).

Offline, silent: the repo's civ-pro-sized lanes fixture (tests/lanes_print_fixture.py), WebKit with a phone's UA and touch."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.lanes import lanes_ext_js  # noqa: E402
from alto.build.lanes_nav import NAV_JS  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")


def test_the_flat_spine_is_kept_off_a_phone_only():
    assert "if(LOCK && P.length && !S.ch && !(phone() && window.innerWidth>window.innerHeight)){ var hs=" in NAV_JS
    assert "if(phone() && window.innerWidth>window.innerHeight) b-=28;" in NAV_JS
    assert "q.top-8-(ph && window.innerWidth>window.innerHeight ? 28 : 0)" in lanes_ext_js("x")


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    import lanes_print_fixture as F
    s = pm.serve({"civ": build_timeline(*load_brief(F.brief(True)))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


ST = """() => { const c = document.getElementById('canvas'), cur = document.querySelector('#world .node.ln-cur .node-card'), nav = document.getElementById('lanes-nav');
  const r = e => { const q = e.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; };
  return {st: c.scrollTop, n: nav.querySelector('.lnv-n').textContent, cur: cur ? r(cur) : null, nav: r(nav)}; }"""
SWIPE = """([x0, y0, dx, n]) => new Promise(res => { const t = document.elementFromPoint(x0, y0);
  const o = (x, type) => t.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, composed: true, pointerId: 7, pointerType: 'touch',
    isPrimary: true, clientX: x, clientY: y0, button: 0, buttons: type === 'pointerup' ? 0 : 1}));
  o(x0, 'pointerdown'); let i = 0; const f = () => { i++; o(x0 + dx * i, 'pointermove'); if (i < n) requestAnimationFrame(f); else { o(x0 + dx * n, 'pointerup'); res(); } };
  requestAnimationFrame(f); })"""


def _open(site, w, h):
    b, base = site
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    pg = ctx.new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(f"{base}/civ.html", wait_until="load")
    pg.wait_for_timeout(3000)
    assert pg.evaluate("document.documentElement.classList.contains('phone-whole')")
    return pg


def _whole(s, h):
    """the card you are on stands whole between the 44 pt header row and the step bar"""
    c = s["cur"]
    assert c, s
    assert c[1] >= 44 and c[3] <= s["nav"][1] - 36 and c[3] <= h, s      # (36: the unit label that shows over the bar for a moment)


@pytest.mark.parametrize("w,h", [(844, 390), (932, 430)])
def test_sideways_every_step_key_and_swipe_lands_with_the_card_whole(site, w, h):
    pg = _open(site, w, h)
    try:
        _whole(pg.evaluate(ST), h)
        seen = set()
        for i in range(5):
            pg.locator("#lanes-nav .lnv-next").tap()
            pg.wait_for_timeout(1300)
            s = pg.evaluate(ST)
            _whole(s, h)
            seen.add(round(s["st"]))
        assert len(seen) > 1, "cards above and below the line both reached"
        for k in ("ArrowRight", "ArrowLeft", "ArrowDown", "3"):
            pg.keyboard.press(k)
            pg.wait_for_timeout(1500)
            _whole(pg.evaluate(ST), h)
        for dx in (-25, -25, 25, -6):
            n0 = pg.evaluate(ST)["n"]
            pg.evaluate(SWIPE, [w // 2 + 40, h // 2 + 50, dx, 8])
            pg.wait_for_timeout(1600)
            s = pg.evaluate(ST)
            assert s["n"] != n0
            _whole(s, h)
        assert pg.errs == []
    finally:
        pg.context.close()


def test_a_tap_on_the_card_you_stepped_to_opens_it_and_back_returns_there(site):
    pg = _open(site, 844, 390)
    try:
        pg.locator("#lanes-nav .lnv-next").tap()
        pg.wait_for_timeout(1300)
        s = pg.evaluate(ST)
        c = s["cur"]
        pg.touchscreen.tap((c[0] + c[2]) / 2, (c[1] + c[3]) / 2)
        pg.wait_for_timeout(1500)
        assert pg.evaluate("document.documentElement.classList.contains('detail-open')")
        pg.evaluate("() => history.back()")
        pg.wait_for_timeout(1800)
        t = pg.evaluate(ST)
        assert t["n"] == s["n"] and abs(t["st"] - s["st"]) < 2
        _whole(t, 390)
        assert pg.errs == []
    finally:
        pg.context.close()


def test_turned_sideways_and_back_upright(site):
    pg = _open(site, 390, 844)
    try:
        tops = set()
        for i in range(3):
            pg.locator("#lanes-nav .lnv-next").tap()
            pg.wait_for_timeout(1300)
            tops.add(round(pg.evaluate(ST)["st"]))
        assert len(tops) == 1, "upright: the view stays at one height, as before"
        pg.set_viewport_size({"width": 844, "height": 390})
        pg.wait_for_timeout(2500)
        for i in range(3):
            pg.locator("#lanes-nav .lnv-next").tap()
            pg.wait_for_timeout(1300)
            _whole(pg.evaluate(ST), 390)
        assert pg.errs == []
    finally:
        pg.context.close()
