"""Nested branches on a phone's horizontal timeline (Luke 2026-12-03: "mobile horizontal timeline doesn't have nested branches,
incorrectly putting every node on the main line").

The phone's whole view (html.phone-whole, upright and sideways) draws the same board as the desktop, but lanes.py kidsOn() left
it out, so every child (node.nest) became an event of the main line: Civ Pro's 20 litigation events read "1 / 275" on the step
bar. Now the whole view nests as the desktop does: children tucked behind their parent with the "n inside" chip, a tap on the
chip opens the branch, and while the dot you are on has its branch open an up-and-down swipe reads the branch (the desktop's
lock range, lanes_nav lockRange) when it is taller than the screen; a swipe across still travels the line. The one-card phone
page (html.mobile: a copy whose hosted /phone/ script cannot be had) has no board and is unchanged.

Offline, silent: the repo's civ-pro-sized lanes fixture (tests/lanes_print_fixture.py: 20 events, 255 children up to 3 deep),
WebKit with a phone's UA and touch."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.lanes import LANES_JS  # noqa: E402
from alto.build.lanes_nav import NAV_JS  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")


def test_the_whole_view_nests_and_the_card_view_does_not():
    assert "function kidsOn(){ return !de.classList.contains('mobile'); }" in LANES_JS
    assert "if(!LOCK || !M.pth) return null;" in NAV_JS                       # (lockRange: phones too)
    assert "else if(phone() && LR && LR[1]-LR[0]>8 && DR.ax==='y'){" in NAV_JS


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


def _open(site, w, h, q="", phone=True):
    b, base = site
    kw = dict(viewport={"width": w, "height": h})
    if phone:
        kw.update(is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(f"{base}/civ.html{q}", wait_until="load")
    pg.wait_for_timeout(3000)
    return pg


BOARD = """() => { const shown = n => getComputedStyle(n).display !== 'none', all = [...document.querySelectorAll('#world .node')];
  return {N: (document.querySelector('#lanes-nav .lnv-N') || {}).textContent, kids: all.filter(n => n.classList.contains('ln-kid')).length,
    shownKids: all.filter(n => n.classList.contains('ln-kid') && shown(n)).length, chips: document.querySelectorAll('#world .ln-chip').length,
    whole: document.documentElement.classList.contains('phone-whole'), mobile: document.documentElement.classList.contains('mobile')}; }"""
ST = """() => { const c = document.getElementById('canvas'), kids = [...document.querySelectorAll('#world .node.ln-kid')].filter(n => getComputedStyle(n).display !== 'none');
  return {st: c.scrollTop, sl: c.scrollLeft, n: document.querySelector('#lanes-nav .lnv-n').textContent, open: document.querySelectorAll('#world .node.ln-open').length,
    kids: kids.length, tops: kids.map(n => n.querySelector('.node-card').getBoundingClientRect().top)}; }"""
SWIPE = """([x0, y0, dx, dy, n]) => new Promise(res => { const t = document.elementFromPoint(x0, y0);
  const o = (x, y, type) => t.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, composed: true, pointerId: 7, pointerType: 'touch',
    isPrimary: true, clientX: x, clientY: y, button: 0, buttons: type === 'pointerup' ? 0 : 1}));
  o(x0, y0, 'pointerdown'); let i = 0; const f = () => { i++; o(x0 + dx * i, y0 + dy * i, 'pointermove'); if (i < n) requestAnimationFrame(f); else { o(x0 + dx * n, y0 + dy * n, 'pointerup'); res(); } };
  requestAnimationFrame(f); })"""


@pytest.mark.parametrize("w,h,phone", [(390, 844, True), (844, 390, True), (932, 430, True), (1440, 900, False)], ids=["upright", "sideways", "sideways-max", "desktop"])
def test_twenty_events_on_the_line_and_every_child_tucked_behind_its_parent(site, w, h, phone):
    pg = _open(site, w, h, phone=phone)
    try:
        s = pg.evaluate(BOARD)
        assert s["whole"] == phone and not s["mobile"]
        assert s["N"] == "20" and s["kids"] == 255 and s["shownKids"] == 0 and s["chips"] == 20, s
        assert pg.errs == []
    finally:
        pg.context.close()


@pytest.mark.parametrize("w,h", [(390, 844), (844, 390)])
def test_a_tap_on_the_chip_opens_the_branch_and_a_tall_one_reads_by_swiping_up_and_down(site, w, h):
    pg = _open(site, w, h)
    try:
        pg.locator("#world .node.ln-cur .ln-chip").first.tap()
        pg.wait_for_timeout(1500)
        a = pg.evaluate(ST)
        assert a["open"] == 1 and a["kids"] == 6      # the row: what is directly inside, a
        hidden = any(t < 52 or t > h - 120 for t in a["tops"])
        pg.evaluate(SWIPE, [w // 2, h // 2, 0, -30 if a["tops"] and max(a["tops"]) > h - 120 else 30, 8])
        pg.wait_for_timeout(1500)
        b = pg.evaluate(ST)
        assert b["n"] == a["n"] and b["sl"] == a["sl"], "up and down reads the branch: it does not travel the line"
        if hidden:
            assert abs(b["st"] - a["st"]) > 20, (a, b)
        pg.evaluate(SWIPE, [w // 2, h // 2, -25, 0, 8])
        pg.wait_for_timeout(1600)
        c = pg.evaluate(ST)
        assert c["n"] != b["n"] and c["sl"] > b["sl"], "across still travels"
        assert pg.errs == []
    finally:
        pg.context.close()
