"""The phone's scrubber dock on a horizontal timeline (Luke picked "C, scrubber dock", 2026-12-04; lanes_dock.py).

On a phone (html.phone-whole) the board is hidden under one card and a thumb dock: a track a level, Dive stacks a track
above, the trail climbs back, a sideways swipe on the card moves along the current track only (pain 3: it used to travel
the main line). The desktop never builds any of it. Offline, silent: the repo's civ-pro-sized fixture (20 events, 255
children up to 3 deep), WebKit with a phone's UA and touch; swipes are synthetic touch PointerEvents."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.lanes import LANES_CSS, LANES_JS  # noqa: E402
from alto.build.lanes_dock import DOCK_CSS, DOCK_JS  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")


def test_the_dock_is_in_the_page_and_only_for_a_phone():
    assert DOCK_JS in LANES_JS and DOCK_CSS in LANES_CSS
    assert "return de.classList.contains('phone-whole') && de.classList.contains('alto-lanes')" in DOCK_JS
    assert "html.phone-whole.alto-lanes.ln-dock" in DOCK_CSS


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


def _open(site, w, h, phone=True):
    b, base = site
    kw = dict(viewport={"width": w, "height": h})
    if phone:
        kw.update(is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    pg = b.new_context(**kw).new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(f"{base}/civ.html?dock=1", wait_until="load")
    pg.wait_for_timeout(3000)
    return pg


SWIPE = """([dx, dy]) => new Promise(res => { const t = document.getElementById('lnd-card'), r = t.getBoundingClientRect(), x0 = r.left + r.width/2, y0 = r.top + r.height*0.4;
  const o = (x, y, type) => t.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, pointerId: 7, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, buttons: type === 'pointerup' ? 0 : 1}));
  o(x0, y0, 'pointerdown'); let i = 0; const f = () => { i++; o(x0 + dx*i/8, y0 + dy*i/8, 'pointermove'); if (i < 8) requestAnimationFrame(f); else { o(x0 + dx, y0 + dy, 'pointerup'); res(); } };
  requestAnimationFrame(f); })"""
BOX = """() => { const R = s => { const e = document.querySelector(s); if(!e) return null; const r = e.getBoundingClientRect(); return r.width ? [r.left, r.top, r.right, r.bottom] : null; };
  const ov = (a, b) => !!(a && b && a[0] < b[2]-1 && b[0] < a[2]-1 && a[1] < b[3]-1 && b[1] < a[3]-1);
  const card = R('#lnd-card'), dock = R('#lnd-dock');
  return {card, dock, over: ov(card, dock) || ov(card, R('#search-toggle')) || ov(card, R('#hamburger-tab')),
    small: [...document.querySelectorAll('#lnd button')].filter(b => { const r = b.getBoundingClientRect(); return r.width && !b.hidden && getComputedStyle(b).visibility !== 'hidden' && (r.width < 43.5 || r.height < 43.5); }).length,
    off: [...document.querySelectorAll('#lnd-dock *, #lnd-card *')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.left < -1 || r.right > innerWidth+1 || r.bottom > innerHeight+1); }).map(e => (e.id || String(e.className.baseVal ?? e.className)) + ':' + JSON.stringify(e.getBoundingClientRect()))}; }"""


def test_the_desktop_has_no_dock(site):
    pg = _open(site, 1440, 900, phone=False)
    try:
        assert pg.evaluate("() => !document.getElementById('lnd') && !document.documentElement.classList.contains('ln-dock')")
        assert pg.errs == []
    finally:
        pg.context.close()


@pytest.mark.parametrize("w,h", [(390, 844), (844, 390)], ids=["upright", "sideways"])
def test_dive_swipe_climb_on_a_phone(site, w, h):
    pg = _open(site, w, h)
    D = "window._altoLanesDock.state()"
    try:
        a = pg.evaluate(D)
        assert a["on"] and a["path"] == [] and len(a["row"]) == 20
        assert pg.evaluate("() => getComputedStyle(document.getElementById('canvas')).visibility") == "hidden"
        b0 = pg.evaluate(BOX)
        assert not b0["over"] and b0["small"] == 0 and b0["off"] == [], b0
        pg.locator("#lnd-card .lnd-dive").tap()                     # Dive: still ONE straight dot line (the level you are on), no fan
        pg.wait_for_timeout(400)
        b = pg.evaluate(D)
        assert b["path"] == [a["f"]] and b["f"] == b["row"][0] and pg.locator("#lnd-dock .lnd-tr").count() == 1
        assert pg.locator("#lnd-dock svg, #lnd-dock path").count() == 0 and pg.locator("#lnd-dock .lnd-dot").count() == len(b["row"])
        assert "›" in pg.locator("#lnd-lab").inner_text() and pg.locator("#lnd-lab").inner_text().endswith("/" + str(len(b["row"])))   # the title pill says where: "Parent › 1/6"
        pg.evaluate(SWIPE, [-120, 0])                               # across: along the branch, never the main line (pain 3)
        pg.wait_for_timeout(400)
        c = pg.evaluate(D)
        assert c["path"] == b["path"] and c["f"] == b["row"][1]
        while not pg.evaluate("() => window._altoLanesDock.dive()"):      # deeper, where there is a deeper
            pg.evaluate("() => window._altoLanesDock.step(1)")
        pg.wait_for_timeout(600)                                    # (the card's slide in is over)
        b1 = pg.evaluate(BOX)
        assert not b1["over"] and b1["small"] == 0 and b1["off"] == [], b1
        pg.evaluate(SWIPE, [0, 150])                                # down: climbs one
        pg.wait_for_timeout(400)
        assert len(pg.evaluate(D)["path"]) == 1
        pg.locator("#lnd-trail button[data-lv='0']").tap()          # the trail's Line: back on the main line
        pg.wait_for_timeout(400)
        e = pg.evaluate(D)
        assert e["path"] == [] and e["f"] == a["f"]
        assert pg.errs == []
    finally:
        pg.context.close()


def test_board_view_brings_the_board_back(site):
    pg = _open(site, 390, 844)
    try:
        pg.evaluate("() => window._altoLanesDock.set(false)")
        pg.wait_for_timeout(500)
        s = pg.evaluate("() => [document.documentElement.classList.contains('ln-dock'), getComputedStyle(document.getElementById('canvas')).visibility, getComputedStyle(document.getElementById('lnd')).display]")
        assert s == [False, "visible", "none"]
        assert pg.evaluate("() => !!document.getElementById('drawer-dock-btn')")
        assert pg.errs == []
    finally:
        pg.context.close()


def test_search_and_menu_stay_clear_on_the_dock(site):
    """Board review 2026-12-04: after the phone's idle fade (pmin-idle) the two buttons were .01 on the dock (frames 1 and 3). On the dock they stay."""
    pg = _open(site, 390, 844)
    try:
        pg.evaluate("() => document.documentElement.classList.add('pmin-idle')")
        pg.wait_for_timeout(900)
        r = pg.evaluate("""() => ['pmin-find', 'hamburger-tab'].map(i => { const e = document.getElementById(i), b = e.getBoundingClientRect(), c = getComputedStyle(e);
          const hit = document.elementFromPoint(b.left + b.width/2, b.top + b.height/2);
          return [+c.opacity, Math.round(b.width), Math.round(b.height), !!(hit && e.contains(hit))]; })""")
        for op, w, h, hit in r:
            assert op == 1 and w >= 44 and h >= 44 and hit, r
        pg.evaluate("() => window._altoLanesDock.set(false)")     # the board keeps the fade as it was
        pg.wait_for_timeout(900)
        assert pg.evaluate("() => +getComputedStyle(document.getElementById('hamburger-tab')).opacity") < .5
    finally:
        pg.context.close()



def test_a_deep_trail_scrolls_beside_the_line_pill_never_under_it(site):
    """Luke 2026-12-11 (iPhone): on a deep path the Line pill sat sticky over scrolled chips, which showed through it (a stray ring, a half "(" and two labels in one pill)."""
    pg = _open(site, 390, 844)
    try:
        for _ in range(3):
            pg.evaluate("() => window._altoLanesDock.dive()"); pg.wait_for_timeout(450)
        r = pg.evaluate("""() => { const t = document.getElementById('lnd-trail'), s = t.querySelector('.lnd-ts'), h = t.querySelector('button[data-lv="0"]'), hr = h.getBoundingClientRect(), sr = s.getBoundingClientRect();
          return {home: getComputedStyle(h).position, homeInScroller: s.contains(h), gap: sr.left - hr.right,
          reach: s.scrollLeft + s.clientWidth >= s.scrollWidth - 1}; }""")
        assert r["home"] != "sticky" and not r["homeInScroller"] and r["gap"] >= 0 and r["reach"], r
        assert pg.evaluate("() => { const h = document.querySelector('#lnd-trail button[data-lv=\"0\"]').getBoundingClientRect(), s = document.querySelector('#lnd-trail .lnd-ts').getBoundingClientRect(); return s.left >= h.right; }")
        assert pg.errs == []
    finally:
        pg.context.close()
