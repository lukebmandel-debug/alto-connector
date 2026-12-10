"""A card left behind (Luke, 2026-12-10: a second card, numbered 12, stuck half over the left of the current one).
However the slide is interrupted, at most one card is ever on screen once things settle. Offline, silent, WebKit with a phone's UA."""
import pytest
from test_lanes_dock_polish import site, _open, UA  # noqa: F401

COUNT = "() => ({ghosts: document.querySelectorAll('.lnd-ghost').length, nbs: document.querySelectorAll('#lnd article:not(#lnd-card)').length, cards: document.querySelectorAll('#lnd article').length})"
SETTLE = 900

DRAG = """async ([dx, how]) => { const c = document.getElementById('lnd-card'), r = c.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height * .4;
  const o = (x, y, type) => c.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, pointerId: 9, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, buttons: type === 'pointerup' ? 0 : 1}));
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  o(x0, y0, 'pointerdown'); for (let i = 1; i <= 6; i++) { o(x0 + dx * i / 6, y0, 'pointermove'); await tick(); }
  o(x0 + dx, y0, how); }"""


def _end(pg):
    pg.wait_for_timeout(SETTLE)
    return pg.evaluate(COUNT)


def _ok(n):
    assert n["ghosts"] == 0 and n["cards"] == 1, n


def test_animations_that_never_finish_leave_nothing_behind(site):
    ctx, pg = _open(site, 402, 874, "dark", "classic")
    pg.click("#lnd-row button[data-a=next]")
    pg.wait_for_timeout(60)
    pg.evaluate("document.getAnimations().forEach(a => a.cancel())")     # as when the browser drops an animation: no finish ever comes
    n = _end(pg)
    ctx.close()
    _ok(n)


def test_rapid_steps_and_cancelled_animations(site):
    ctx, pg = _open(site, 402, 874, "dark", "classic")
    for d in ["next", "next", "prev", "next"]:
        pg.click("#lnd-row button[data-a=" + d + "]")
        pg.wait_for_timeout(70)
        pg.evaluate("document.getAnimations().forEach(a => a.cancel())")
    n = _end(pg)
    ctx.close()
    _ok(n)


def test_a_swipe_during_a_slide_and_a_settle(site):
    ctx, pg = _open(site, 402, 874, "dark", "classic")
    pg.click("#lnd-row button[data-a=next]")
    pg.wait_for_timeout(80)
    pg.evaluate(DRAG, [-60, "pointerup"])          # a short drag mid-slide: settles back
    pg.wait_for_timeout(60)
    pg.evaluate("document.getAnimations().forEach(a => a.cancel())")
    pg.evaluate(DRAG, [-200, "pointerup"])         # then a long one
    pg.wait_for_timeout(60)
    pg.evaluate("document.getAnimations().forEach(a => a.cancel())")
    n = _end(pg)
    ctx.close()
    _ok(n)


def test_a_cancelled_touch_mid_slide(site):
    ctx, pg = _open(site, 402, 874, "dark", "classic")
    pg.click("#lnd-row button[data-a=next]")
    pg.wait_for_timeout(80)
    pg.evaluate(DRAG, [-120, "pointercancel"])
    pg.evaluate("document.getAnimations().forEach(a => a.cancel())")
    n = _end(pg)
    ctx.close()
    _ok(n)


def test_the_page_hidden_mid_slide(site):
    ctx, pg = _open(site, 402, 874, "dark", "classic")
    pg.click("#lnd-row button[data-a=next]")
    pg.wait_for_timeout(60)
    pg.evaluate("document.getAnimations().forEach(a => a.cancel()); Object.defineProperty(document, 'visibilityState', {value: 'hidden', configurable: true}); document.dispatchEvent(new Event('visibilitychange'))")
    n = _end(pg)
    ctx.close()
    _ok(n)


def test_dive_swipe_during_a_slide(site):
    ctx, pg = _open(site, 402, 874, "dark", "classic")
    pg.click("#lnd-row button[data-a=next]")
    pg.wait_for_timeout(80)
    pg.evaluate("""async () => { const c = document.getElementById('lnd-card'), r = c.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height * .6;
      const o = (y, type) => c.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, pointerId: 7, pointerType: 'touch', isPrimary: true, clientX: x0, clientY: y, buttons: 1}));
      const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      o(y0, 'pointerdown'); for (let i = 1; i <= 6; i++) { o(y0 - 30 * i, 'pointermove'); await tick(); } o(y0 - 180, 'pointerup'); }""")
    pg.evaluate("document.getAnimations().forEach(a => a.cancel())")
    n = _end(pg)
    ctx.close()
    _ok(n)
