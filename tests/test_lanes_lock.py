"""The horizontal timeline, locked (Luke 2026-11-30: "please eliminate zooming in and out in horizontal timeline, making it function like an
outline where zooming in enlarges the closest node to the cursor. At the same time, lock the perspective of the timeline to the timeline
centered, getting rid of the ability to scroll up and down unless nested branches/outlines are open. When they are open, I want scrolling to be
locked into that branch/outline. Remember the current way of doing things in case i want to revert back afterwards").

Locked (the default): a pinch / ctrl + scroll / Safari's and a phone's gesture never scales the board; in, it enlarges the card nearest the
pointer (the engine's enterFocus, as the outline does); out lets it go. Up and down stays put with nothing open; with a nested branch open it
moves, but only within that branch. The brief's lanes_nav "free" (set_lines nav='free') is the old way: the pinch zooms the board. WebKit."""
import copy
import json

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from tests.test_lanes_extend_1125 import UA, _nested, _page, _tall, pm, pw  # noqa: F401

ST = """() => { const c = document.getElementById('canvas'), w = document.getElementById('world');
  return {nav: window._altoLanesCam, s: window._altoLanesZoom ? window._altoLanesZoom.s() : null, ov: c.classList.contains('ln-ov'),
    k: w.getBoundingClientRect().width / w.offsetWidth, top: c.scrollTop, left: c.scrollLeft, mt: c.scrollHeight - c.clientHeight,
    focused: window._focusedNodeId || null, cur: window._altoLanesCurrent && window._altoLanesCurrent()}; }"""

# a card, and a point just beyond its right edge (empty board: nearest to it, under nothing)
NEAR = """() => { const c = document.getElementById('canvas').getBoundingClientRect();
  const ns = [...document.querySelectorAll('#world .node')].filter(n => getComputedStyle(n).display !== 'none' && !n.classList.contains('ln-kid-shut'))
    .map(n => [n.id.slice(5), n.querySelector('.node-card').getBoundingClientRect()]).filter(([i, r]) => r.width && r.left > c.left + 40 && r.right < c.right - 80 && r.top > c.top + 40 && r.bottom < c.bottom - 120);
  const all = [...document.querySelectorAll('#world .node')].filter(n => getComputedStyle(n).display !== 'none' && !n.classList.contains('ln-kid-shut'))
    .map(n => [n.id.slice(5), n.querySelector('.node-card').getBoundingClientRect()]).filter(([i, r]) => r.width);
  const dist = (r, x, y) => Math.hypot(x < r.left ? r.left - x : x > r.right ? x - r.right : 0, y < r.top ? r.top - y : y > r.bottom ? y - r.bottom : 0);
  for (const [id, r] of ns) for (const [x, y] of [[r.right + 10, r.top + r.height / 2], [r.left - 10, r.top + r.height / 2], [r.left + r.width / 2, r.bottom + 10], [r.left + r.width / 2, r.top - 10]]) {
    const e = document.elementFromPoint(x, y); if (!e || e.closest('.node')) continue;
    if (all.every(([j, q]) => j === id || dist(q, x, y) > 40)) return {id, x, y}; }       // clearly nearest to this card, on no card
  return null; }"""

WHEEL = """([x, y, dy, ctrl]) => { const t = document.elementFromPoint(x, y) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, clientX: x, clientY: y, deltaY: dy, deltaMode: 0, ctrlKey: ctrl})); }"""

GEST = """([x, y, s]) => { const g = (type, sc) => { const t = document.elementFromPoint(x, y) || document.body, e = new Event(type, {bubbles: true, cancelable: true});
    [['scale', sc], ['rotation', 0], ['clientX', x], ['clientY', y], ['pageX', x], ['pageY', y]].forEach(p => Object.defineProperty(e, p[0], {value: p[1]})); t.dispatchEvent(e); };
  g('gesturestart', 1); g('gesturechange', (1 + s) / 2); g('gesturechange', s); g('gestureend', s); }"""


def _free(d):
    d = copy.deepcopy(d)
    d["brief"]["lanes_nav"] = "free"
    return d


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"on": _page(_nested(True)), "plain": _page(_nested(False)), "tall": _page(_tall()),
                  "free": _page(_free(_nested(False))), "tallfree": _page(_free(_tall())),
                  "lighthouse": _page(json.loads((ROOT / "samples" / "lanes_v2_brief.json").read_text(encoding="utf-8")))}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


def _open(site, name, w=1440, h=900, phone=False, q=""):
    b, base = site
    kw = dict(viewport={"width": w, "height": h})
    if phone:
        kw.update(is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/{name}.html{q}", wait_until="load")
    pg.wait_for_timeout(3000)
    pg._errs = errs
    return ctx, pg


def test_the_page_says_locked_by_default_and_free_when_the_brief_asks():
    from alto.build.lanes import lanes_payload
    from alto.build.builder import load_brief
    b, nodes, _ = load_brief(copy.deepcopy(_nested(False)))
    assert "nav" not in lanes_payload(b, nodes)
    b, nodes, _ = load_brief(_free(_nested(False)))
    assert lanes_payload(b, nodes)["nav"] == "free"


@pytest.mark.parametrize("name", ["plain", "on"])
def test_a_ctrl_scroll_pinch_enlarges_the_card_nearest_the_pointer_and_never_scales_the_board(site, name):
    ctx, pg = _open(site, name)
    a = pg.evaluate(ST)
    assert a["nav"] == "locked" and a["s"] == 1 and not a["focused"], a
    t = pg.evaluate(NEAR)
    assert t, "a card with empty board beside it"
    for _ in range(4):
        pg.evaluate(WHEEL, [t["x"], t["y"], -12, True])
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(1200)
    b = pg.evaluate(ST)
    assert b["focused"] == t["id"], (t, b)                                     # the nearest card, though the pointer is on no card
    assert b["s"] == 1 and not b["ov"] and abs(b["k"] - a["k"]) < 1e-3, (a, b)   # the board itself never scaled
    pg.wait_for_timeout(700)
    for _ in range(4):
        pg.evaluate(WHEEL, [t["x"], t["y"], 12, True])
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(1200)
    c = pg.evaluate(ST)
    assert not c["focused"] and c["s"] == 1 and not c["ov"], c                 # the same gesture out lets it go
    assert not pg._errs, pg._errs
    ctx.close()


@pytest.mark.parametrize("phone", [False, True])
def test_a_pinch_gesture_enlarges_then_lets_go(site, phone):
    """Safari's trackpad pinch and a phone's two fingers (phone.py turns them into the same gesture events)."""
    ctx, pg = _open(site, "plain", *((844, 390) if phone else (1440, 900)), phone=phone, q="?view=whole" if phone else "")
    t = pg.evaluate(NEAR) or pg.evaluate("""() => { const n = [...document.querySelectorAll('#world .node')].find(n => { const r = n.querySelector('.node-card').getBoundingClientRect();
        return r.width && r.left > 0 && r.right < innerWidth && r.top > 0 && r.bottom < innerHeight; }); const r = n.querySelector('.node-card').getBoundingClientRect();
        return {id: n.id.slice(5), x: r.left + r.width / 2, y: r.top + r.height / 2}; }""")
    pg.evaluate(GEST, [t["x"], t["y"], 1.6])
    pg.wait_for_timeout(1300)
    b = pg.evaluate(ST)
    assert b["focused"] == t["id"] and b["s"] == 1 and not b["ov"], (t, b)
    pg.wait_for_timeout(700)
    pg.evaluate(GEST, [t["x"], t["y"], 0.5])
    pg.wait_for_timeout(1300)
    c = pg.evaluate(ST)
    assert not c["focused"] and c["s"] == 1 and not c["ov"], c
    assert not pg._errs, pg._errs
    ctx.close()


def test_cmd_plus_enlarges_the_event_you_are_on_and_cmd_minus_lets_go(site):
    ctx, pg = _open(site, "plain")
    a = pg.evaluate(ST)
    pg.keyboard.press("Meta+Equal")
    pg.wait_for_timeout(1200)
    b = pg.evaluate(ST)
    assert b["focused"] == a["cur"] and b["s"] == 1, (a, b)
    pg.keyboard.press("Meta+Minus")
    pg.wait_for_timeout(1200)
    assert not pg.evaluate(ST)["focused"]
    ctx.close()


@pytest.mark.parametrize("name", ["tall", "tallfree"])
def test_up_and_down_with_nothing_open_stays_on_the_spine(site, name):
    """Nothing open: the board all but fits, so only a short window leaves any room; free moves into it, locked never does."""
    ctx, pg = _open(site, name, 1440, 300)
    a = pg.evaluate(ST)
    assert a["mt"] > 3, a
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    pg.evaluate("() => document.querySelector('#lanes-nav .lnv-next').click()")         # onto the spine's own height (the opening rests at the board's top edge)
    pg.wait_for_timeout(1500)
    start = pg.evaluate(ST)["top"]
    for dy in (9, -9):
        for _ in range(12):
            pg.evaluate(WHEEL, [c[0], c[1], dy, False])                         # a trackpad's two fingers going down, then up
            pg.wait_for_timeout(16)
        pg.wait_for_timeout(900)
        b = pg.evaluate(ST)
        if name == "tall":
            assert abs(b["top"] - start) < 1, (a, b)                            # the height never moved
        elif b["top"] != start:
            break
    if name == "tallfree":
        assert b["top"] != start, (a, b)                                        # (the old way: the same input moves it)
    assert not pg._errs, pg._errs
    ctx.close()


def test_with_a_branch_open_up_and_down_is_free_over_the_board_and_comes_home_when_it_shuts(site):
    """Luke 2026-12-04 (B-1204-LANESREVERT): "Only time scrolling is locked is when no nested branches are open." With a branch open the
    trackpad's up and down runs over the whole board, not held to the branch; shut it and the view eases home to the spine."""
    ctx, pg = _open(site, "tall")
    root = pg.evaluate("() => { const n = document.querySelector('#world .node.ln-has-kids'); return n && n.id.slice(5); }")
    assert root
    z = pg.evaluate(ST)                                                        # the spine's height, nothing open
    pg.evaluate("(r) => window._altoLanesKids.open(r, true)", root)
    pg.wait_for_timeout(1800)
    a = pg.evaluate(ST)
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    for _ in range(160):                                                       # far down: as far as the board goes
        pg.evaluate(WHEEL, [c[0], c[1], 39.5, False])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1200)
    b = pg.evaluate(ST)
    assert b["top"] > a["top"] + 20, (a, b)
    assert b["top"] >= b["mt"] - 3, (a, b)                                      # the board's foot, no branch bound
    for _ in range(200):                                                       # far up: the board's top
        pg.evaluate(WHEEL, [c[0], c[1], -39.5, False])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1200)
    u = pg.evaluate(ST)
    assert u["top"] <= 3, (a, u)
    pg.evaluate("(r) => window._altoLanesKids.open(r, false)", root)            # shut: the view eases home to the spine
    pg.wait_for_timeout(2000)
    h = pg.evaluate(ST)
    assert abs(h["top"] - z["top"]) < 3, (z, h)                                 # home on the spine
    for _ in range(12):
        pg.evaluate(WHEEL, [c[0], c[1], 9, False])
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(1000)
    assert abs(pg.evaluate(ST)["top"] - h["top"]) < 1.5
    assert not pg._errs, pg._errs
    ctx.close()


def test_free_brings_back_the_old_zoom(site):
    ctx, pg = _open(site, "free")
    a = pg.evaluate(ST)
    assert a["nav"] == "free", a
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    for _ in range(10):
        pg.evaluate(WHEEL, [c[0], c[1], 12, True])                              # a pinch out: the board scales down
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(300)
    b = pg.evaluate(ST)
    assert b["s"] < 0.95 and b["ov"] and not b["focused"], (a, b)
    ctx.close()


def test_the_free_switch_also_works_from_the_address(site):
    ctx, pg = _open(site, "plain", q="?lanesnav=free")
    assert pg.evaluate(ST)["nav"] == "free"
    ctx.close()


def test_set_lines_sets_and_clears_free(monkeypatch):
    from alto import mcp_server as ms
    d = _nested(False)
    saved = {}

    class St:
        def list_nodes(self, u, t):
            return copy.deepcopy(d["nodes"])

        def put_timeline(self, u, t, doc):
            saved["doc"] = doc
    monkeypatch.setattr(ms, "_timeline_or_error", lambda t: ({"brief": copy.deepcopy(d["brief"]), "timeline_id": "lighthouse", "consent": {"ok": True}}, None))
    monkeypatch.setattr(ms, "_consent_ok", lambda doc: True)
    monkeypatch.setattr(ms, "get_store", lambda: St())
    monkeypatch.setattr(ms, "uid", lambda: "u1")
    f = ms.set_lines
    while hasattr(f, "__wrapped__"):
        f = f.__wrapped__
    lines = d["brief"].get("lines") or []
    r = f("lighthouse", lines, nav="free")
    assert r.get("nav") == "free" and saved["doc"]["brief"]["lanes_nav"] == "free", r
    d["brief"] = saved["doc"]["brief"]
    r = f("lighthouse", lines, nav="locked")
    assert r.get("nav") == "locked" and "lanes_nav" not in saved["doc"]["brief"], r
    assert f("lighthouse", lines, nav="zoomy").get("error") == "invalid_lines"


SPINE = """() => { const c = document.getElementById('canvas').getBoundingClientRect(), m = document.querySelector('#lanes-svg path.ln-main');
      const r = m.getBoundingClientRect(); return [(r.top + r.bottom) / 2 - c.top, c.height, m.getTotalLength ? 1 : 0]; }"""


WH2 = """([x, y, dx, dy, mode, shift]) => { const t = document.elementFromPoint(x, y) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, clientX: x, clientY: y, deltaX: dx, deltaY: dy, deltaMode: mode, shiftKey: shift})); }"""


def _open_branch(site):
    ctx, pg = _open(site, "tall")
    root = pg.evaluate("() => { const n = document.querySelector('#world .node.ln-has-kids'); return n && n.id.slice(5); }")
    pg.evaluate("(r) => window._altoLanesStep(r)", root)
    pg.wait_for_timeout(1500)
    pg.evaluate("(r) => window._altoLanesKids.open(r, true)", root)
    pg.wait_for_timeout(1800)
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    return ctx, pg, c


def test_with_a_branch_open_a_mouse_notch_scrolls_the_board_like_a_page(site):
    """Board 2026-12-04 (B-1204-LANESREVERT): a branch open, a mouse wheel's notch scrolls the board up and down (shift: sideways), it does
    not travel along the line; nothing open, the same notch still travels the line and the height stays the spine's."""
    ctx, pg, c = _open_branch(site)
    assert pg.evaluate("() => window._altoLanesFree()")
    a = pg.evaluate(ST)
    sg = -1 if a["top"] > a["mt"] / 2 else 1                                   # (towards the side with room)
    for _ in range(3):
        pg.evaluate(WH2, [c[0], c[1], 0, 3 * sg, 1, False])                   # three line-mode notches
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(1200)
    b = pg.evaluate(ST)
    assert sg * (b["top"] - a["top"]) > 60 and abs(b["left"] - a["left"]) < 1.5 and b["cur"] == a["cur"], (a, b)   # down, not along
    for _ in range(3):
        pg.evaluate(WH2, [c[0], c[1], 0, 3, 1, True])                         # shift: sideways
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(1200)
    d = pg.evaluate(ST)
    assert d["left"] > b["left"] + 60 and abs(d["top"] - b["top"]) < 1.5, (b, d)
    pg.wait_for_timeout(800)
    assert pg.evaluate(ST)["left"] == d["left"]                                 # left where it was put
    pg.evaluate("() => document.querySelectorAll('#world .node.ln-open').forEach(n => window._altoLanesKids.open(n.id.slice(5), false))")
    pg.wait_for_timeout(2000)
    assert not pg.evaluate("() => window._altoLanesFree()")
    e = pg.evaluate(ST)
    pg.evaluate(WH2, [c[0], c[1], 0, 3, 1, False])                            # nothing open: a notch travels the line
    pg.wait_for_timeout(1500)
    f = pg.evaluate(ST)
    assert abs(f["left"] - e["left"]) > 20 and f["cur"] != e["cur"], (e, f)
    assert not pg._errs, pg._errs
    ctx.close()


def test_with_a_branch_open_sideways_trackpad_travel_never_settles_onto_an_event(site):
    """Board 2026-12-04: a branch open, a trackpad's sideways stream stops where it stops (no settle, no snap); nothing open, 462's settle."""
    ctx, pg, c = _open_branch(site)
    for _ in range(9):
        pg.evaluate(WH2, [c[0], c[1], 17.5, 0, 0, False])                     # a short stream: lands between two events
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    a = pg.evaluate(ST)
    pg.wait_for_timeout(1500)
    b = pg.evaluate(ST)
    assert a["left"] == b["left"] and a["top"] == b["top"] and b["cur"] == a["cur"], (a, b)      # nothing moved after the hand stopped
    pg.evaluate("() => document.querySelectorAll('#world .node.ln-open').forEach(n => window._altoLanesKids.open(n.id.slice(5), false))")
    pg.wait_for_timeout(2000)
    for _ in range(9):
        pg.evaluate(WH2, [c[0], c[1], 17.5, 0, 0, False])
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(120)
    e = pg.evaluate(ST)
    pg.wait_for_timeout(1500)
    f = pg.evaluate(ST)
    assert abs(f["left"] - e["left"]) > 1.5, (e, f)                              # nothing open: the settle still takes it to an event
    assert not pg._errs, pg._errs
    ctx.close()


def test_a_unit_label_click_with_a_branch_open_eases_back_to_the_spine(site):
    """The unit labels (slide buttons, 1.9.406) and the lock never fight: from deep in an open branch, a unit's label slides there and the
    view eases out of the branch's height to the spine's."""
    ctx, pg = _open(site, "tall")
    z = pg.evaluate(ST)
    root = pg.evaluate("() => { const n = document.querySelector('#world .node.ln-has-kids'); return n && n.id.slice(5); }")
    pg.evaluate("(r) => window._altoLanesKids.open(r, true)", root)
    pg.wait_for_timeout(1800)
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    for _ in range(60):
        pg.evaluate(WHEEL, [c[0], c[1], 39.5, False])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1000)
    deep = pg.evaluate(ST)
    assert deep["top"] > z["top"] + 20, (z, deep)                               # down the board (free, a branch open)
    n = pg.evaluate("() => document.querySelectorAll('#lanes-ulabels .lu-chip').length")
    assert n >= 2
    pg.evaluate("() => { const cs = [...document.querySelectorAll('#lanes-ulabels .lu-chip')].sort((a, b) => +a.dataset.unit - +b.dataset.unit); cs[cs.length - 1].click(); }")
    tops = []
    for _ in range(12):
        pg.wait_for_timeout(150)
        tops.append(pg.evaluate(ST)["top"])
    pg.wait_for_timeout(1500)
    e = pg.evaluate(ST)
    assert e["left"] > deep["left"] + 50, (deep, e)                             # it slid to the last unit
    sp = pg.evaluate(SPINE)
    assert 0.2 * sp[1] < sp[0] < 0.8 * sp[1], (sp, deep, e)                      # and came home to the spine: the main line across the middle
    assert all((b - a) * (tops[-1] - deep["top"]) >= -1 for a, b in zip([deep["top"]] + tops, tops)), tops   # one steady ease, no jump back
    assert not pg._errs, pg._errs
    ctx.close()


# ── a flashback under the lock (B-1130-FLASH-SMOOTH): the line dips, the camera does not ──
FLASH = """() => { const L = _ALTO_LANES, c = document.getElementById('canvas'), cr = c.getBoundingClientRect();
  const vis = e => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().height ? e.getBoundingClientRect() : null;
  const k = vis(document.getElementById('key-toggle')), n = vis(document.getElementById('lanes-nav'));
  const top = Math.max(cr.top, (k && k.top < cr.top + cr.height / 2) ? k.bottom : cr.top), bot = Math.min(cr.bottom, n ? n.top : cr.bottom, innerHeight);
  const out = Object.keys(L.ev).filter(id => L.ev[id].flash).map(id => [id, document.querySelector('#node-' + id + ' .node-card').getBoundingClientRect()])
    .filter(([id, r]) => r.width && r.right > cr.left && r.left < cr.right && (r.top < top - 0.5 || r.bottom > bot + 0.5)).map(([id]) => id);
  return {cur: _altoLanesCurrent(), out, st: c.scrollTop}; }"""


@pytest.mark.parametrize("size", [(1440, 900), (1440, 480), (1024, 400)])
def test_travelling_across_a_flashback_keeps_the_camera_level_and_its_cards_in_the_band(site, size):
    """Luke 2026-11-30: no bumpiness. Under the lock the Lighthouse's flashback dips the line, never the view:
    scrollTop is the same on every frame of a wheel ride across it, and its cards sit between the bars and the rail at every stop."""
    ctx, pg = _open(site, "lighthouse", *size)
    assert pg.evaluate("window._altoLanesCam") == "locked"
    fl = pg.evaluate("() => Object.keys(_ALTO_LANES.ev).filter(id => _ALTO_LANES.ev[id].flash)")
    assert len(fl) >= 2
    pg.evaluate("() => { window._r = []; const c = document.getElementById('canvas'); (function fr(){ window._r.push(c.scrollTop); window._raf = requestAnimationFrame(fr); })(); }")
    seen = set()
    for _ in range(140):                                           # a steady scroll from the start, across the flashback and out the other side
        pg.evaluate("() => document.getElementById('world').dispatchEvent(new WheelEvent('wheel', {deltaY: 12, bubbles: true, cancelable: true}))")
        pg.wait_for_timeout(16)
        seen.add(pg.evaluate("_altoLanesCurrent()"))
    pg.wait_for_timeout(1500)
    tops = pg.evaluate("() => { cancelAnimationFrame(window._raf); return window._r; }")
    assert set(fl) <= seen, (fl, seen)                             # it really went through the flashback
    assert max(tops) - min(tops) < 0.5, (min(tops), max(tops))     # and the view never moved up or down
    pg.evaluate("(id) => window._altoLanesStep(id)", fl[0])        # back to the start of it, then stop at each of its events
    pg.wait_for_timeout(1400)
    for id_ in fl:
        pg.evaluate("(id) => window._altoLanesStep(id)", id_)
        pg.wait_for_timeout(1400)
        m = pg.evaluate(FLASH)
        assert m["cur"] == id_ and not m["out"], (size, m)
        assert abs(m["st"] - tops[0]) < 0.5, (size, m["st"], tops[0])
    assert not pg._errs
    ctx.close()


BR = """() => { const K = window._altoLanesKids, G = window._altoLanesGeo, c = document.getElementById('canvas'), cr = c.getBoundingClientRect(), kc = K.cursor();
  const fam = id => { let x = id, n = 0; while (K.nest(x) && n++ < 20) x = K.nest(x); return x; };
  const q = kc && document.querySelector('#node-' + kc + ' .node-card').getBoundingClientRect(), bar = document.getElementById('lanes-nav'), br = bar && bar.getBoundingClientRect();
  const h = document.querySelector('#lanes-svg circle.ln-here');
  return {kc, root: kc ? fam(kc) : '', cur: window._altoLanesCurrent(), top: c.scrollTop, left: c.scrollLeft, held: document.documentElement.classList.contains('ln-slock'), locked: K.locked(),
          here: h ? h.getAttribute('data-id') : null, seen: q ? (q.top >= cr.top + 20 && q.bottom <= (br && br.height ? br.top : cr.bottom) - 10 && q.left >= cr.left && q.right <= cr.right) : null,
          card: q ? [Math.round(q.top), Math.round(q.bottom)] : null}; }"""

HWHEEL = """([x, y, dx]) => { const t = document.elementFromPoint(x, y) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, clientX: x, clientY: y, deltaX: dx, deltaY: 0, deltaMode: 0})); }"""


def test_with_branches_out_the_scroll_is_free_on_any_dot_and_enter_holds_nothing(site):
    """B-1204-LANESREVERT: every branch out (Expanded), a trackpad's up and down moves the view on a dot with no branch too; the arrows
    still walk a branch; Enter no longer holds the scroll in it, and across still travels the line."""
    ctx, pg = _open(site, "tall")
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1800)
    ids = pg.evaluate("() => window._altoLanesTravel() ? window._altoLanesTravel().ids : (window._altoLanesStep('first'), [])") or pg.evaluate("() => window._altoLanesTravel().ids")
    fams = pg.evaluate("() => window._altoLanesGeo.fams")
    root = next(i for i in ids if len(fams.get(i, [])) >= 4)
    bare = next(i for i in ids if i not in fams)
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")

    def wheel(dy, n=40):
        for _ in range(n):
            pg.evaluate(WHEEL, [c[0], c[1], dy, False])
            pg.wait_for_timeout(8)
        pg.wait_for_timeout(1300)

    pg.evaluate("(i) => window._altoLanesStep(i)", bare)
    pg.wait_for_timeout(1600)
    a = pg.evaluate(BR)
    wheel(39.5)
    wheel(-39.5, 8)
    assert abs(pg.evaluate(BR)["top"] - a["top"]) > 20                             # free up and down on a dot with no branch
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1600)
    side = pg.evaluate("(r) => document.getElementById('node-' + r).classList.contains('ln-sd-1') ? -1 : 1", root)
    into = "ArrowDown" if side > 0 else "ArrowUp"
    seen = []
    for _ in range(6):
        pg.keyboard.press(into)
        pg.wait_for_timeout(330)
        seen.append(pg.evaluate(BR)["kc"])
    assert len(set(seen)) >= 3, seen                                               # the arrows walk the branch
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    h = pg.evaluate(BR)
    assert not h["held"] and not h["locked"], h                                    # no Enter hold
    assert not pg._errs, pg._errs
    ctx.close()


def test_a_phone_has_no_dot_tracker_and_no_enter_hold(site):
    ctx, pg = _open(site, "tall", 390, 844, phone=True)
    assert pg.evaluate("() => !document.querySelector('#lanes-svg circle.ln-here') && !document.documentElement.classList.contains('ln-slock')")
    assert not pg._errs, pg._errs
    ctx.close()
