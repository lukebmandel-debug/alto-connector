"""Swipe up dives, swipe down rises, sideways always moves along the track (Luke, 2026-12-09). Vertical only within ~30 degrees of straight
(|dy| >= 1.7 |dx|), everything else is sideways; no nested node / the top level = a little resistance; the cards slide with the finger."""
import pytest
from test_lanes_dock_polish import site, _open, UA  # noqa: F401

GEST = """async ([dx, dy, steps]) => { const c = document.getElementById('lnd-card'), r = c.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height * .45;
  const o = (x, y, type) => c.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, pointerId: 11, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, buttons: type === 'pointerup' ? 0 : 1}));
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  o(x0, y0, 'pointerdown'); for (let i = 1; i <= steps; i++) { o(x0 + dx * i / steps, y0 + dy * i / steps, 'pointermove'); await tick(); }
  const nb = document.getElementById('lnd-nb'), mid = {top: c.getBoundingClientRect().top, left: c.getBoundingClientRect().left, nb: !!nb, op: getComputedStyle(c).opacity};
  o(x0 + dx, y0 + dy, 'pointerup'); return mid; }"""
STATE = "window._altoLanesDock.state()"


def _settle(pg):
    pg.wait_for_timeout(700)
    return pg.evaluate("[document.querySelectorAll('.lnd-ghost').length, document.getElementById('lnd-nb') ? 1 : 0, document.getElementById('lnd-card').getBoundingClientRect().left, document.getElementById('lnd-card').getBoundingClientRect().top, getComputedStyle(document.getElementById('lnd-card')).opacity]")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_swipe_up_dives_and_swipe_down_rises(site, theme):
    ctx, pg = _open(site, 402, 874, theme, "classic")
    a = pg.evaluate(STATE)
    top0 = pg.evaluate("document.getElementById('lnd-card').getBoundingClientRect().top")
    mid = pg.evaluate(GEST, [0, -150, 8])
    assert mid["nb"] and mid["top"] < top0 - 40, mid                     # the card follows, the first card inside rides in
    left = _settle(pg)
    b = pg.evaluate(STATE)
    assert b["path"] == [a["f"]] and b["f"] == b["row"][0], (a, b)
    assert left[0] == 0 and left[1] == 0 and abs(left[2] - 16) < .6 and abs(left[3] - top0) < .6 and float(left[4]) == 1, left
    pg.evaluate(GEST, [0, 150, 8])
    left = _settle(pg)
    c = pg.evaluate(STATE)
    ctx.close()
    assert c["path"] == [] and c["f"] == a["f"], c
    assert left[0] == 0 and abs(left[3] - top0) < .6 and float(left[4]) == 1, left
    assert not pg.errs, pg.errs


@pytest.mark.parametrize("dx,dy,dives", [(-40, -130, True), (35, -130, True), (-90, -150, False), (-130, -130, False), (120, -60, False)])
def test_the_diagonal_cutoff(site, dx, dy, dives):
    ctx, pg = _open(site, 402, 874, "light", "classic")
    a = pg.evaluate(STATE)
    pg.evaluate(GEST, [dx, dy, 8])
    _settle(pg)
    b = pg.evaluate(STATE)
    ctx.close()
    if dives:
        assert b["path"] == [a["f"]], (dx, dy, b)
    else:
        assert b["path"] == [] and b["f"] != a["f"], (dx, dy, a["f"], b)         # sideways: moved along the track, did not dive


def test_nothing_to_dive_into_or_rise_to_only_resists(site):
    ctx, pg = _open(site, 402, 874, "light", "classic")
    top0 = pg.evaluate("document.getElementById('lnd-card').getBoundingClientRect().top")
    a = pg.evaluate(STATE)
    mid = pg.evaluate(GEST, [0, 150, 8])                                   # down at the top level
    assert not mid["nb"] and 0 < mid["top"] - top0 < 60, mid               # a little, not the whole way
    left = _settle(pg)
    assert pg.evaluate(STATE)["path"] == [] and abs(left[3] - top0) < .6 and left[1] == 0
    while pg.evaluate("window._altoLanesDock.dive()"):
        pass
    pg.wait_for_timeout(500)
    deep = pg.evaluate(STATE)
    pg.evaluate(GEST, [0, -150, 8])                                        # up on a card with nothing inside
    left = _settle(pg)
    after = pg.evaluate(STATE)
    ctx.close()
    assert after["path"] == deep["path"] and after["f"] == deep["f"] and abs(left[3] - top0) < .6 and left[1] == 0, (deep, after, left)


def test_a_vertical_slide_is_continuous(site):
    ctx, pg = _open(site, 402, 874, "light", "classic")
    fr = pg.evaluate("""() => new Promise(res => { const out = [], t0 = performance.now(); document.querySelector('#lnd-card .lnd-dive').click();
      const f = () => { const c = document.getElementById('lnd-card'), g = document.querySelector('.lnd-ghost'); out.push({t: c.getBoundingClientRect().top, o: +getComputedStyle(c).opacity, gt: g ? g.getBoundingClientRect().top : null, go: g ? +getComputedStyle(g).opacity : null});
        if (performance.now() - t0 < 600) requestAnimationFrame(f); else res(out); }; f(); })""")
    ctx.close()
    ts = [f["t"] for f in fr]
    assert max(abs(b - a) for a, b in zip(ts, ts[1:])) < 90, ts
    assert fr[0]["o"] < .2 and fr[-1]["o"] == 1 and fr[0]["go"] is not None and abs(fr[-1]["t"] - ts[-1]) < .1, fr[:3]


def test_reduced_motion_still_dives_without_a_slide(site):
    b, base = site
    ctx = b.new_context(viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(f"{base}/civ.html?dock=1", wait_until="load")
    pg.wait_for_timeout(2500)
    a = pg.evaluate(STATE)
    pg.evaluate(GEST, [0, -150, 8])
    pg.wait_for_timeout(300)
    n = pg.evaluate("document.querySelectorAll('.lnd-ghost').length + document.getAnimations().length")
    s = pg.evaluate(STATE)
    ctx.close()
    assert s["path"] == [a["f"]] and n == 0, (s, n)


BTN = """async ([dx, dy]) => { const c = document.getElementById('lnd-card'), b = c.querySelector('.lnd-dive').getBoundingClientRect(), x0 = b.left + b.width / 2, y0 = b.top + b.height / 2;
  const o = (x, y, type) => c.querySelector('.lnd-dive').dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, pointerId: 12, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, buttons: type === 'pointerup' ? 0 : 1}));
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  o(x0, y0, 'pointerdown'); for (let i = 1; i <= 8; i++) { o(x0 + dx * i / 8, y0 + dy * i / 8, 'pointermove'); await tick(); } o(x0 + dx, y0 + dy, 'pointerup'); }"""


def test_a_swipe_that_starts_on_the_dive_button_still_swipes_and_a_tap_still_dives(site):
    ctx, pg = _open(site, 402, 874, "light", "classic")
    a = pg.evaluate(STATE)
    pg.evaluate(BTN, [-130, -110])                                         # sideways-ish, starting on Dive
    _settle(pg)
    b = pg.evaluate(STATE)
    assert b["path"] == [] and b["f"] != a["f"], (a, b)
    pg.locator("#lnd-card .lnd-dive").tap()                                # a plain tap is still Dive
    pg.wait_for_timeout(500)
    c = pg.evaluate(STATE)
    pg.evaluate(BTN, [0, -150]) if False else None
    ctx.close()
    assert c["path"] == [b["f"]], c
