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


def test_with_a_branch_open_up_and_down_moves_only_within_it_and_comes_home_when_it_shuts(site):
    ctx, pg = _open(site, "tall")
    root = pg.evaluate("() => { const n = document.querySelector('#world .node.ln-has-kids.ln-sd1'); return n && n.id.slice(5); }")
    assert root
    z = pg.evaluate(ST)                                                        # the spine's height, nothing open
    pg.evaluate("() => window._altoLanesKids.view('expanded')")      # (tall columns are the Expanded view's since the drop-down rows, 2026-12-03)
    pg.wait_for_timeout(1800)
    a = pg.evaluate(ST)
    ext = pg.evaluate("""(r) => { const c = document.getElementById('canvas'), cr = c.getBoundingClientRect(), K = window._altoLanesKids;
      const fam = id => { let x = id, n = 0; while (K.nest(x) && n++ < 20) x = K.nest(x); return x; };
      let t = 1e9, b = -1e9; document.querySelectorAll('#world .node').forEach(n => { const id = n.id.slice(5);
        if (n.classList.contains('ln-kid-shut') || getComputedStyle(n).display === 'none') return; if (id !== r && !(n.classList.contains('ln-kid') && fam(id) === r)) return;
        const q = n.querySelector('.node-card').getBoundingClientRect(); t = Math.min(t, c.scrollTop + q.top - cr.top); b = Math.max(b, c.scrollTop + q.bottom - cr.top); });
      return [t, b, c.clientHeight]; }""", root)
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    # (two fingers on a trackpad: a stream of small moves. A mouse wheel's notch is the line's: 2026-12-02, the scroll is the main line's
    # but on the dot you are on, and a notch travels off it)
    pg.evaluate("(r) => window._altoLanesKids.enter(r)", root)             # a branch scrolls once entered (Luke 2026-12-03)
    pg.wait_for_timeout(1200)
    s0 = pg.evaluate(ST)                                                       # (entering centred its first card)
    for _ in range(120):                                                       # far down: it stops at the branch's foot
        pg.evaluate(WHEEL, [c[0], c[1], 39.5, False])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1200)
    b = pg.evaluate(ST)
    assert b["top"] > s0["top"] + 20, (s0, b, ext)                                # it moved down into the branch
    assert b["top"] <= max(a["top"], ext[1] - 16) + 2, (a, b, ext)               # but not past its last card into empty board
    for _ in range(160):                                                       # far up: it stops at the branch's (or the spine's) top
        pg.evaluate(WHEEL, [c[0], c[1], -39.5, False])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1200)
    u = pg.evaluate(ST)
    # the branch's top card may come down far enough to clear the top bar, the title and the chip rows by 20 px (Luke 2026-12-02: "I can't
    # scroll any higher ... can't fully see the top node"; lanes_nav.py lockBand), and no further into empty board
    room = pg.evaluate("""() => { const c = document.getElementById('canvas'), r = c.getBoundingClientRect(), k = r.height / c.clientHeight || 1;
      let f = r.top + 28; ['title-bar', 'title-text', 'nav'].forEach(id => { const e = document.getElementById(id), q = e && e.getBoundingClientRect();
        if (q && q.height && q.bottom < r.top + r.height / 2) f = Math.max(f, q.bottom + 20); }); return (f - r.top) / k + 12; }""")
    assert u["top"] >= min(a["top"], ext[0] - max(40, room / max(u["k"], .1))) - 2, (a, u, ext, room)
    assert u["top"] <= ext[0] + 2 or u["top"] <= a["top"] + 2, (a, u, ext)        # it reached the branch's top
    pg.evaluate("() => window._altoLanesKids.view('compact')")                     # shut: the view eases home to the spine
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


def test_a_unit_label_click_with_a_branch_open_eases_back_to_the_spine(site):
    """The unit labels (slide buttons, 1.9.406) and the lock never fight: from deep in an open branch, a unit's label slides there and the
    view eases out of the branch's height to the spine's."""
    ctx, pg = _open(site, "tall")
    z = pg.evaluate(ST)
    root = pg.evaluate("() => { const n = document.querySelector('#world .node.ln-has-kids'); return n && n.id.slice(5); }")
    pg.evaluate("() => window._altoLanesKids.view('expanded')")      # (tall columns are the Expanded view's since the drop-down rows, 2026-12-03)
    pg.wait_for_timeout(1800)
    c = pg.evaluate("() => { const r = document.getElementById('canvas').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    pg.evaluate("(r) => window._altoLanesKids.enter(r)", root)             # a branch scrolls once entered (Luke 2026-12-03)
    pg.wait_for_timeout(1200)
    for _ in range(60):
        pg.evaluate(WHEEL, [c[0], c[1], 39.5, False])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1000)
    deep = pg.evaluate(ST)
    assert deep["top"] > z["top"] + 20, (z, deep)                               # down in the branch
    d0 = pg.evaluate(SPINE)
    assert not (0.2 * d0[1] < d0[0] < 0.8 * d0[1]), d0                          # (the main line is out of the middle there)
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


def test_the_scroll_is_the_lines_until_you_are_on_a_dot_with_an_open_branch_and_enter_holds_it_there(site):
    """Luke 2026-12-02: "And we forgot to lock scrolling. Here is how i want it in horizontal when nested branch is open: scrolling stays on the
    main line only unless the nested branch is the dot that has been navigated to. Once that locks into place as the one (we need a dot tracker
    on the line showing us where we are on the main line), then if the branch is open, you can use up down arrow keys to navigate on the
    branch, then scroll like an outline, or press enter to switch over to scrolling on the list/outline only and not beyond it. Press escape or
    go back to the main line to scroll normal on timeline again." Every branch out (Expanded): on a dot with no branch an up and down moves
    nothing up or down; on a dot with one it does, inside it; the ring on the line is on that dot; the arrows stay in the branch with the card
    in view; Enter holds the scroll there (no travel, never past its first card); Esc gives the timeline back."""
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

    pg.evaluate("(i) => window._altoLanesStep(i)", bare)                            # a dot with no branch: other dots' open branches hold nothing
    pg.wait_for_timeout(1600)
    a = pg.evaluate(BR)
    assert a["cur"] == bare and a["here"] == bare, a                              # the tracker is on the dot you are on
    wheel(9.5, 12)
    assert abs(pg.evaluate(BR)["top"] - a["top"]) < 1.5                            # no up and down
    pg.evaluate("(i) => window._altoLanesStep(i)", root)                            # the dot with a branch
    pg.wait_for_timeout(1600)
    b = pg.evaluate(BR)
    assert b["cur"] == root and b["here"] == root and not b["held"], b
    side = pg.evaluate("(r) => document.getElementById('node-' + r).classList.contains('ln-sd-1') ? -1 : 1", root)
    into, back = ("ArrowDown", "ArrowUp") if side > 0 else ("ArrowUp", "ArrowDown")
    wheel(39.5 * side)                                                            # (a trackpad's stream; a mouse's notch travels the line)
    assert abs(pg.evaluate(BR)["top"] - b["top"]) < 1.5                            # not entered: the scroll is the main line's (Luke 2026-12-03)
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1600)
    pg.keyboard.press(back)                                                       # the key away from the branch: never a hop to another line
    pg.wait_for_timeout(700)
    assert pg.evaluate(BR)["cur"] == root
    seen = []
    for _ in range(30):                                                           # (Board: thirty presses ran off into the next step, the card under the step bar)
        pg.keyboard.press(into)
        pg.wait_for_timeout(330)
        s = pg.evaluate(BR)
        assert s["root"] == root and s["seen"], s
        seen.append(s["kc"])
    assert len(set(seen)) >= 4 and pg.evaluate(BR)["here"] == root, seen           # through the branch, the ring still on its dot
    pg.keyboard.press("Enter")                                                    # hold the scroll in this branch
    pg.wait_for_timeout(500)
    h = pg.evaluate(BR)
    assert h["held"] and h["locked"] == root and h["kc"] == seen[-1], h
    for _ in range(40):
        if pg.evaluate(BR)["kc"] == fams[root][0]:
            break
        pg.keyboard.press(back)
        pg.wait_for_timeout(150)
    pg.wait_for_timeout(600)
    t = pg.evaluate(BR)
    assert t["root"] == root and t["kc"] == fams[root][0] and t["seen"] and t["held"], t      # at its first card, still inside
    for _ in range(12):
        pg.evaluate(HWHEEL, [c[0], c[1], 60])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1200)
    u = pg.evaluate(BR)
    assert abs(u["left"] - t["left"]) < 1.5 and u["cur"] == root, (t, u)            # nothing travels along the line
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(1800)
    e = pg.evaluate(BR)
    assert not e["held"] and not e["locked"] and not e["kc"] and e["cur"] == root, e
    sp = pg.evaluate(SPINE)
    assert 0.15 * sp[1] < sp[0] < 0.85 * sp[1], sp                                  # back on the main line: the line is in view again
    for _ in range(12):
        pg.evaluate(HWHEEL, [c[0], c[1], 60])
        pg.wait_for_timeout(8)
    pg.wait_for_timeout(1500)
    assert abs(pg.evaluate(BR)["left"] - e["left"]) > 20                           # the timeline's scroll again
    assert not pg._errs, pg._errs
    ctx.close()


def test_a_phone_has_no_dot_tracker_and_no_enter_hold(site):
    ctx, pg = _open(site, "tall", 390, 844, phone=True)
    assert pg.evaluate("() => !document.querySelector('#lanes-svg circle.ln-here') && !document.documentElement.classList.contains('ln-slock')")
    assert not pg._errs, pg._errs
    ctx.close()
