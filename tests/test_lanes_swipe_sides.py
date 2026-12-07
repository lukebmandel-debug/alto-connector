"""Lanes (B-1207-LANESWIPE, Luke 2026-12-07), enlarged cards on the main line, WebKit:
1. sideways = the next enlarged card on the same side of the line; down / diagonal = the nearest card on the other side;
2. a scroll that starts inside a scrollable nested list scrolls that list and never steps (trackpad, wheel); at its end a fresh gesture steps;
3. one step per trackpad gesture, momentum tail included; a finger swipe (touch) is one step too."""
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from test_lanes_swipe import PLAY, _serve, _swipe  # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

MAIN = """() => { const G=window._altoLanesGeo, sh=window._altoShown;
  return NODE_ORDER.map(id => { const n=document.getElementById('node-'+id);
    if(!n || n.classList.contains('ln-kid') || n.style.display==='none' || n.classList.contains('dimmed') || (sh && !sh(id))) return null;
    return {id, x:parseFloat(n.style.left), s:parseFloat(n.style.top)<G.mainY ? -1 : 1}; }).filter(Boolean); }"""
FOCUS = "() => window._focusedNodeId"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("lanes_swipe_sides")
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    (d / "fx.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")
    srv = _serve(d)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:  # pragma: no cover
            pytest.skip(f"WebKit unavailable: {e}")
        yield b
        b.close()


@pytest.fixture()
def page(site, browser):
    pg = browser.new_page(viewport={"width": 1440, "height": 900}, has_touch=True)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{site}/fx.html", wait_until="load")
    pg.wait_for_timeout(3000)
    pg._errs = errs
    yield pg
    pg.close()


def _enter(pg, cid):
    pg.evaluate("(id) => window.enterFocus(id)", cid)
    pg.wait_for_timeout(1300)
    assert pg.evaluate(FOCUS) == cid


def _burst(pg, ev):
    pg.evaluate(PLAY, ev)
    pg.wait_for_timeout(1500)


def _expect_same_side(main, cur, sg):
    me = next(m for m in main if m["id"] == cur)
    c = [m for m in main if m["s"] == me["s"] and (m["x"] - me["x"]) * sg > 1]
    return min(c, key=lambda m: (m["x"] - me["x"]) * sg)["id"] if c else None


def _expect_other(main, cur, h):
    me = next(m for m in main if m["id"] == cur)
    c = [m for m in main if m["s"] == -me["s"] and (not h or (m["x"] - me["x"]) * h >= -1)]
    return min(c, key=lambda m: ((m["x"] - me["x"]) * h) if h else abs(m["x"] - me["x"]))["id"] if c else None


def test_sideways_stays_on_the_side_and_down_crosses_the_line(page):
    main = page.evaluate(MAIN)
    assert len({m["s"] for m in main}) == 2, "the fixture has cards on both sides of the line"
    start = next(m["id"] for m in main if _expect_same_side(main, m["id"], 1) and _expect_other(main, m["id"], 1))
    me = next(m for m in main if m["id"] == start)
    rnd = random.Random(3)
    _enter(page, start)
    _burst(page, _swipe(0, 1, rnd, 160, axis="x"))                       # sideways, on
    want = _expect_same_side(main, start, 1)
    assert page.evaluate(FOCUS) == want, ("same side", start, want)
    # back, then a swipe down (and a diagonal one down-right) crosses to the other side
    _enter(page, start)
    toward = 1 if me["s"] < 0 else -1                                    # down from above the line; up from below it
    _burst(page, _swipe(0, toward, rnd, 160, axis="y"))
    got = page.evaluate(FOCUS)
    other = next(m for m in main if m["id"] == got)
    assert other["s"] == -me["s"], ("crossed to the other side", start, got)
    assert got == _expect_other(main, start, 0), ("the nearest there", got)
    _enter(page, start)
    diag = [(t, 1 + d, toward * (d + 1)) for t, d, _ in _swipe(0, 1, rnd, 160, axis="x")]
    _burst(page, diag)
    got = page.evaluate(FOCUS)
    assert next(m for m in main if m["id"] == got)["s"] == -me["s"] and got == _expect_other(main, start, 1), ("diagonal", got)
    assert not page._errs


NESTED = """() => { const fn=document.getElementById('node-'+window._focusedNodeId), c=fn.querySelector('.node-card');
  const l=document.createElement('div'); l.id='__list'; l.style.cssText='overflow-y:auto;height:60px;width:100%';
  l.innerHTML='<div style="height:600px">list</div>'; c.insertBefore(l, c.firstChild); return l.getBoundingClientRect().top+30; }"""
WHEEL_AT = """([x, y, dy, n]) => new Promise(res => { let i=0; (function f(){ const t=document.elementFromPoint(x, y)||document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles:true, cancelable:true, clientX:x, clientY:y, deltaX:0, deltaY:dy, deltaMode:0}));
  if(++i<n) setTimeout(f, 14); else res(); })(); })"""


@pytest.mark.parametrize("dy,n", [(14, 14), (100, 1)])      # a trackpad's run, then a mouse's one notch
def test_scrolling_a_nested_list_never_steps(page, dy, n):
    main = page.evaluate(MAIN)
    _enter(page, main[2]["id"])
    y = page.evaluate(NESTED)
    x = page.evaluate("() => { const r=document.getElementById('__list').getBoundingClientRect(); return r.left+r.width/2; }")
    st0 = page.evaluate("() => document.getElementById('canvas').scrollTop")
    page.evaluate(WHEEL_AT, [x, y, dy, n])
    page.wait_for_timeout(1300)
    assert page.evaluate(FOCUS) == main[2]["id"], "no step while the list scrolls"
    assert page.evaluate("() => document.getElementById('__list').scrollTop") > 0, "the list scrolled"
    assert page.evaluate("() => document.getElementById('canvas').scrollTop") == st0, "the page did not"
    # at the list's end a fresh gesture steps
    page.evaluate("() => { const l=document.getElementById('__list'); l.scrollTop=l.scrollHeight; l.parentElement.scrollTop=1e5; }")
    page.wait_for_timeout(400)
    page.evaluate(WHEEL_AT, [x, y, 14, 14])
    page.wait_for_timeout(1500)
    assert page.evaluate(FOCUS) != main[2]["id"], "a fresh gesture at the end steps"
    assert not page._errs


def test_one_step_per_gesture_with_a_momentum_burst(page):
    main = page.evaluate(MAIN)
    start = main[1]["id"]
    ids = page.evaluate("() => NODE_ORDER")
    rnd = random.Random(11)
    _enter(page, start)
    path = [start]
    page.evaluate("() => { window.__p=[]; (function f(){ const i=window._focusedNodeId; if(i && i!==window.__p[window.__p.length-1]) window.__p.push(i); requestAnimationFrame(f); })(); }")
    ev = _swipe(0, 1, rnd, 400, axis="x")          # finger + ~1 s inertia tail
    _burst(page, ev)
    page.wait_for_timeout(800)
    seen = page.evaluate("() => window.__p")
    assert len(seen) == 2 and seen[0] == start, ("exactly one step", seen)


TOUCH = """([x0, y0, x1, y1]) => { const t=document.elementFromPoint(x0, y0)||document.body;
  const mk=(type, x, y) => { const e=new Event(type, {bubbles:true, cancelable:true}); const o={clientX:x, clientY:y, target:t, identifier:1};
    Object.defineProperty(e, 'touches', {value: type==='touchend' ? [] : [o]}); Object.defineProperty(e, 'changedTouches', {value:[o]}); return e; };
  t.dispatchEvent(mk('touchstart', x0, y0)); t.dispatchEvent(mk('touchmove', (x0+x1)/2, (y0+y1)/2)); t.dispatchEvent(mk('touchend', x1, y1)); }"""


def test_a_finger_swipe_is_one_step(page):
    main = page.evaluate(MAIN)
    start = next(m["id"] for m in main if _expect_same_side(main, m["id"], 1))
    _enter(page, start)
    page.evaluate(TOUCH, [900, 450, 500, 450])                            # finger left = on
    page.wait_for_timeout(1300)
    assert page.evaluate(FOCUS) == _expect_same_side(main, start, 1)
    assert not page._errs


# ── Issue 2, Luke's Civ Pro shape: an enlarged card in a long open branch (outline), text longer than the card, a page that scrolls ──
LONG = " ".join(["The rule has several elements and each element needs its own sentence of explanation so the card runs long."] * 14)
STREAM = """([ev, mode]) => new Promise(res => { const t0=performance.now(); let i=0; window.__dp=[0, 0];
  function pt(){ const r=document.getElementById('node-'+window._focusedNodeId).getBoundingClientRect();
    return mode==='in' ? [r.left+r.width/2, r.top+r.height/2] : [Math.min(innerWidth-10, r.right+40), r.top+r.height/2]; }
  (function nxt(){ while(i<ev.length && performance.now()-t0>=ev[i][0]){ const [x, y]=pt(), t=document.elementFromPoint(x, y)||document.body;
      const w=new WheelEvent('wheel', {bubbles:true, cancelable:true, clientX:x, clientY:y, deltaX:ev[i][1], deltaY:ev[i][2], deltaMode:0});
      t.dispatchEvent(w); window.__dp[w.defaultPrevented ? 1 : 0]++; i++; }
    if(i<ev.length) setTimeout(nxt, 4); else res(); })(); })"""


def _ramp(rnd, sign, peak=5):
    ev, t = [], 0.0
    for i in range(18):
        ev.append((t, round(rnd.uniform(-1, 1)), sign * max(1, round(peak * i / 18))))
        t += rnd.uniform(8, 12)
    v = peak
    while v > 0.6:
        ev.append((t, round(rnd.uniform(-1, 1) * 0.6), sign * max(1, round(v))))
        t += rnd.uniform(15.5, 17.5)
        v *= 0.94
    return ev


@pytest.fixture()
def civ(site, browser, tmp_path):
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    for i in range(14):
        fx["nodes"].append({"id": f"wk{i}", "act": 0, "tag": "Warning", "title": f"Sub-point {i}", "desc": "Short.", "nest": "warn-terms", "when": "1890-06"})
    for n in fx["nodes"]:
        n["desc"] = (n.get("desc") or "") + " " + LONG
    (tmp_path / "civ.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")
    srv = _serve(tmp_path)
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/civ.html", wait_until="load")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => window._altoLanesKids.open('warning', true)")
    pg.wait_for_timeout(1500)
    pg.evaluate("() => { const t=document.querySelector('#node-warning .ln-otag'); if(t) t.click(); }")
    pg.wait_for_timeout(1000)
    yield pg
    pg.close()
    srv.shutdown()


@pytest.mark.parametrize("mode", ["in", "beside"])
def test_enlarged_card_in_a_long_open_branch_owns_the_wheel(civ, mode):
    """Safari's wheel listener was passive while a card was enlarged: the step / the card's text scroll ran AND the browser scrolled the page
    under it (the fight). Every wheel of the gesture must be default-prevented, from inside the card and from the open branch's area beside it;
    a gesture that scrolls the card's text is not a step, and its momentum tail at the card's end is not a chain of steps."""
    civ.evaluate("(id) => window.enterFocus(id)", "wk0")
    civ.wait_for_timeout(1400)
    civ.evaluate("() => { window.__p=[]; (function f(){ const i=window._focusedNodeId; if(i && i!==window.__p[window.__p.length-1]) window.__p.push(i); requestAnimationFrame(f); })(); }")
    civ.evaluate(STREAM, [_ramp(random.Random(5), 1), mode])
    civ.wait_for_timeout(2500)
    dp = civ.evaluate("() => window.__dp")
    assert dp[0] == 0, ("every wheel is default-prevented (no native scroll under the step)", dp)
    seen = civ.evaluate("() => window.__p")
    assert seen == ["wk0"], ("scrolling the card's text is not a step", seen)
    civ.evaluate("() => { const c=document.querySelector('#node-'+window._focusedNodeId+' .node-card'); c.scrollTop=c.scrollHeight; }")
    civ.wait_for_timeout(300)
    civ.evaluate("() => { window.__p=[]; }")
    civ.evaluate(STREAM, [_ramp(random.Random(6), 1), mode])
    civ.wait_for_timeout(2500)
    seen = civ.evaluate("() => window.__p")
    assert len(seen) <= 2 and civ.evaluate("() => window.__dp")[0] == 0, ("at the end: one step for the gesture, never a chain", seen)
