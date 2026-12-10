"""The dock's card slides like a carousel (Luke, 2026-12-09: "smooth all the way and bring in the next node at the same time without jumping at all"):
the old card leaves as the next one arrives, every frame continuous, nothing left behind, a finger drags the cards 1:1 and a short drag settles back.
Reduced motion: no slide. Offline, silent, WebKit with a phone's UA."""
import pytest
from test_lanes_dock_polish import site, _open, UA  # noqa: F401

SAMPLE = """(dir) => new Promise(res => {
  const c = () => document.getElementById('lnd-card'), out = [], t0 = performance.now();
  document.querySelector('#lnd-row button[data-a=' + dir + ']').click();
  const f = () => { const g = document.querySelector('.lnd-ghost'), a = c().getBoundingClientRect(), b = g && g.getBoundingClientRect();
    out.push({t: Math.round(performance.now() - t0), x: a.left, gx: b ? b.left : null, ghosts: document.querySelectorAll('.lnd-ghost').length, title: c().querySelector('.lnd-title').textContent});
    if (performance.now() - t0 < 700) requestAnimationFrame(f); else res(out); };
  f(); })"""


@pytest.mark.parametrize("dir_,sign", [("next", 1), ("prev", -1)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_a_step_slides_old_out_and_new_in_without_a_jump(site, dir_, sign, theme):
    ctx, pg = _open(site, 402, 874, theme, "classic")
    before = pg.evaluate("document.querySelector('#lnd-card .lnd-title').textContent")
    fr = pg.evaluate(SAMPLE, dir_)
    ctx.close()
    assert not pg.errs, pg.errs
    first, last = fr[0], fr[-1]
    assert first["title"] != before, "the new card is already the one in place"
    assert first["gx"] is not None and abs(first["gx"] - 16) < 1.5, f"the old card must start where it was: {first}"
    assert sign * (first["x"] - 16) > 250, f"the new card must start a whole card away, on the {dir_} side: {first}"
    assert abs(last["x"] - 16) < 0.6 and last["ghosts"] == 0, f"it must end in place with the old one gone: {last}"
    xs = [f["x"] for f in fr]
    steps = [abs(b - a) for a, b in zip(xs, xs[1:])]
    assert max(steps) < 140, f"a jump between frames: {max(steps)} in {xs}"
    mono = [sign * (b - a) <= 0.6 for a, b in zip(xs, xs[1:])]
    assert all(mono), f"the new card must travel one way only: {xs}"
    gap = [f["x"] - f["gx"] for f in fr if f["gx"] is not None]
    assert all(sign * g > 200 for g in gap), f"the two cards must stay a card apart while they cross: {gap}"


def test_reduced_motion_does_not_slide(site):
    b, base = site
    ctx = b.new_context(viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(f"{base}/civ.html?dock=1", wait_until="load")
    pg.wait_for_timeout(2500)
    pg.click("#lnd-row button[data-a=next]")
    n = pg.evaluate("document.querySelectorAll('.lnd-ghost').length + document.getAnimations().length")
    ctx.close()
    assert n == 0


DRAG = """async ([dx, release]) => { const c = document.getElementById('lnd-card'), r = c.getBoundingClientRect(), x0 = r.left + r.width / 2, y0 = r.top + r.height * .4;
  const o = (x, y, type) => c.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, pointerId: 9, pointerType: 'touch', isPrimary: true, clientX: x, clientY: y, buttons: type === 'pointerup' ? 0 : 1}));
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  o(x0, y0, 'pointerdown'); for (let i = 1; i <= 6; i++) { o(x0 + dx * i / 6, y0, 'pointermove'); await tick(); }
  const nb = document.getElementById('lnd-nb'), mid = {c: c.getBoundingClientRect().left, nb: nb ? nb.getBoundingClientRect().left : null, nbTitle: nb ? nb.querySelector('.lnd-title').textContent : null};
  if (release) o(x0 + dx, y0, 'pointerup'); return mid; }"""


def test_a_finger_drags_both_cards_together_and_a_long_drag_commits(site):
    ctx, pg = _open(site, 402, 874, "light", "classic")
    t0 = pg.evaluate("document.querySelector('#lnd-card .lnd-title').textContent")
    mid = pg.evaluate(DRAG, [-150, True])
    assert abs(mid["c"] - (16 - 150)) < 2, mid                       # the card follows the finger 1:1
    assert mid["nb"] is not None and mid["nb"] - mid["c"] > 330 and mid["nbTitle"] != t0, mid   # and the next one rides in beside it
    pg.wait_for_timeout(700)
    t1 = pg.evaluate("document.querySelector('#lnd-card .lnd-title').textContent")
    left = pg.evaluate("[document.querySelectorAll('.lnd-ghost').length, document.getElementById('lnd-nb') ? 1 : 0, document.getElementById('lnd-card').getBoundingClientRect().left]")
    ctx.close()
    assert t1 == mid["nbTitle"] and t1 != t0, (t0, t1)
    assert left[0] == 0 and left[1] == 0 and abs(left[2] - 16) < .6, left


def test_a_short_drag_settles_back(site):
    ctx, pg = _open(site, 402, 874, "light", "classic")
    t0 = pg.evaluate("document.querySelector('#lnd-card .lnd-title').textContent")
    pg.evaluate(DRAG, [-40, True])
    pg.wait_for_timeout(600)
    t1 = pg.evaluate("document.querySelector('#lnd-card .lnd-title').textContent")
    left = pg.evaluate("[document.querySelectorAll('.lnd-ghost').length, document.getElementById('lnd-nb') ? 1 : 0, document.getElementById('lnd-card').getBoundingClientRect().left]")
    ctx.close()
    assert t1 == t0 and left[0] == 0 and left[1] == 0 and abs(left[2] - 16) < .6, (t0, t1, left)
