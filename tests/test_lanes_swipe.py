"""Swiping from enlarged card to enlarged card (B-1205-LANESSWIPE, Luke 2026-12-05, Safari + trackpad: "swiping from enlarged event to
enlarged event in horizontal timeline is really glitchy"; and "moving between enlarged nodes on torts outline ... started feeling glitchy").

A realistic Mac trackpad stream (a finger phase of jittery small deltas, then a decaying inertia tail, a little vertical wobble; a second
swipe that cuts the first one's tail) on an enlarged lanes card:
1. one swipe = exactly one step, in its direction; the tail and a small wobble are none;
2. the card being enlarged grows (it popped to full size: the stylesheet's transform:none !important beat the inline scale), the card
   left keeps its enlarged face while it shrinks (it collapsed to its compact strip at full size), never two cards at full size;
3. three quick arrow presses are three steps, each landing before the next;
4. the Classic tree: the focus-hole mask (focus_holes.py) is off while the view glides and back once it lands.
WebKit (the engine Luke uses)."""
import http.server
import json
import math
import random
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None


def _swipe(t0, sign, rnd, finger_ms, axis="x"):
    ev, t, peak, j = [], t0, rnd.uniform(12, 30), 1.0
    while t - t0 < finger_ms:
        p = (t - t0) / finger_ms
        j = 0.7 * j + 0.3 * rnd.uniform(0.75, 1.25)
        v = peak * j * ((0.25 + 0.75 * math.sin(math.pi * min(1, p * 1.4))) if p < 0.5 else 0.6 + 0.4 * math.cos(math.pi * (p - 0.5)))
        d, w = sign * max(1, round(v)), round(rnd.uniform(-2, 2))
        ev.append((t, d, w) if axis == "x" else (t, w, d))
        t += rnd.uniform(7, 12)
    t += rnd.uniform(8, 25)
    v = abs(ev[-1][1 if axis == "x" else 2]) * rnd.uniform(0.9, 1.4) + 4
    while v >= 0.6:
        d, w = sign * max(1, round(v + rnd.uniform(-1.2, 1.2))), round(rnd.uniform(-1, 1) * min(1.0, v / 8))
        ev.append((t, d, w) if axis == "x" else (t, w, d))
        t += rnd.uniform(15.5, 17.5)
        v *= 0.935
    return ev


def _two(rnd):
    fm = rnd.uniform(80, 450)
    a, b = _swipe(0, 1, rnd, fm), _swipe(fm + rnd.uniform(150, 400), 1, rnd, rnd.uniform(80, 450))
    return [e for e in a if e[0] < b[0][0] - rnd.uniform(6, 60)] + b


PLAY = """(ev) => new Promise(res => { const x=innerWidth/2, y=innerHeight/2, t0=performance.now(); let i=0;
  (function nxt(){ while(i<ev.length && performance.now()-t0>=ev[i][0]){ const t=document.elementFromPoint(x,y)||document.body;
      t.dispatchEvent(new WheelEvent('wheel',{bubbles:true,cancelable:true,clientX:x,clientY:y,deltaX:ev[i][1],deltaY:ev[i][2],deltaMode:0})); i++; }
    if(i<ev.length) setTimeout(nxt, Math.max(0, ev[i][0]-(performance.now()-t0)-1)); else res(); })(); })"""
# per frame: the focused id and every card drawn larger than 1 (zoom x transform scale) with its width
REC = """() => { window.__log=[]; window.__on=true;
  (function f(){ const big=[...document.querySelectorAll('#world .node')].map(n=>{ const k=n.querySelector('.node-card'); if(!k) return null;
      const z=parseFloat(k.style.zoom)||1, tr=getComputedStyle(k).transform; let s=1; if(tr && tr!=='none'){ const m=tr.match(/matrix\\(([^,]+),([^,]+)/); if(m) s=Math.hypot(+m[1],+m[2]); }
      return {id:n.id.slice(5), k:z*s, w:k.getBoundingClientRect().width, f:n.classList.contains('focused')}; }).filter(o=>o && (o.k>1.003 || o.f));
    window.__log.push({f:window._focusedNodeId||null, big}); if(window.__on) requestAnimationFrame(f); })(); }"""


def _serve(d):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("lanes_swipe")
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    (d / "fx.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")
    ol = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    (d / "ol.html").write_text(build_timeline(*load_brief(ol))[0], encoding="utf-8")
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


@pytest.fixture(scope="module")
def page(site, browser):
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{site}/fx.html", wait_until="load")
    pg.wait_for_timeout(3000)
    pg._errs = errs
    yield pg
    pg.close()


def _start(pg, i):
    if pg.evaluate("() => !!window._focusedNodeId"):
        pg.evaluate("() => window.exitFocus()")
        pg.wait_for_timeout(900)
    ids = pg.evaluate("() => NODE_ORDER.filter(id => { const n=document.getElementById('node-'+id); return n && n.offsetParent!==null; })")
    pg.evaluate("(id) => window.enterFocus(id)", ids[i])
    pg.wait_for_timeout(1300)
    return pg.evaluate("() => window._focusedNodeId"), ids


def _run(pg, fn, wait):
    pg.evaluate(REC)
    fn()
    pg.wait_for_timeout(wait)
    return pg.evaluate("() => { window.__on=false; return window.__log; }")


def _check(log, start, ids, want):
    path = [start]
    for i, fr in enumerate(log):
        if fr["f"] and fr["f"] != path[-1]:
            path.append(fr["f"])
        full = [b for b in fr["big"] if b["k"] > 1.6]
        assert len(full) <= 1, ("two cards enlarged at once", i, fr)
        if i:
            prev = {b["id"]: b for b in log[i - 1]["big"]}
            for b in fr["big"]:
                if b["id"] in prev:
                    p = prev[b["id"]]
                    assert abs(b["k"] - p["k"]) < 0.15, ("a scale jump", i, p, b)
                    if abs(b["k"] - p["k"]) < 0.05:
                        assert abs(b["w"] - p["w"]) <= 0.1 * p["w"] + 2, ("a size jump (face swap) at one scale", i, p, b)
                else:
                    assert b["k"] < 1.2, ("a card appeared already enlarged (no grow)", i, b)
    assert len(path) - 1 == abs(want), ("steps", path, want)
    for a, b in zip(path, path[1:]):
        assert (ids.index(b) > ids.index(a)) == (want > 0), ("direction", path)
    end = log[-1]["big"]
    assert len(end) == 1 and end[0]["f"] and abs(end[0]["k"] - 1.7) < 0.01, ("lands: one card, fully enlarged", end)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_one_swipe_one_card(page, seed):
    rnd = random.Random(seed)
    start, ids = _start(page, 3 + seed)
    ev = _swipe(0, 1 if seed != 2 else -1, rnd, rnd.uniform(80, 450))
    log = _run(page, lambda: page.evaluate(PLAY, ev), 1300)
    _check(log, start, ids, 1 if seed != 2 else -1)
    assert not page._errs


@pytest.mark.parametrize("seed", [4, 5])
def test_a_second_swipe_cutting_the_first_tail_is_a_second_card(page, seed):
    rnd = random.Random(seed)
    start, ids = _start(page, 2)
    ev = _two(rnd)
    log = _run(page, lambda: page.evaluate(PLAY, ev), 1800)
    _check(log, start, ids, 2)


def test_a_vertical_wobble_is_nothing_and_a_down_swipe_is_next(page):
    rnd = random.Random(9)
    start, ids = _start(page, 3)
    wob = [(i * 16, 0, rnd.choice([-2, -1, 1, 2])) for i in range(24)]
    log = _run(page, lambda: page.evaluate(PLAY, wob), 900)
    assert {fr["f"] for fr in log} == {start}
    ev = _swipe(0, 1, rnd, 200, axis="y")
    log = _run(page, lambda: page.evaluate(PLAY, ev), 1300)
    _check(log, start, ids, 1)


def test_three_quick_arrows_are_three_steps(page):
    start, ids = _start(page, 2)

    def keys():
        for _ in range(3):
            page.keyboard.press("ArrowRight")
            page.wait_for_timeout(110)
    log = _run(page, keys, 1900)
    _check(log, start, ids, 3)


def test_classic_tree_lifts_the_focus_holes_while_it_glides(site, browser):
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.goto(f"{site}/ol.html", wait_until="load")
    pg.wait_for_timeout(3000)
    ids = pg.evaluate("() => NODE_ORDER")
    pg.evaluate("(id) => window.enterFocus(id)", ids[2])
    pg.wait_for_timeout(1500)
    on = "() => { const s=document.getElementById('river-svg'); return !!(s && s.style.getPropertyValue('--af-holes')); }"
    assert pg.evaluate(on), "at rest the faded cards hide the lines (focus_holes)"
    m = pg.evaluate("""(id) => new Promise(res => { const s=document.getElementById('river-svg'), m=[]; window.enterFocus(id);
      (function f(){ m.push(!!s.style.getPropertyValue('--af-holes')); if(m.length<70) requestAnimationFrame(f); else res(m); })(); })""", ids[3])
    glide = m[1:20]
    assert not any(glide), ("the mask is off while the view glides", m)
    assert m[-1], ("and back once it has landed", m)
    # the pan is not inherited: a card under #world never carries the board's pan
    pg.evaluate("(id) => window.enterFocus(id)", ids[4])
    pg.wait_for_timeout(150)
    assert pg.evaluate("() => getComputedStyle(document.querySelector('#world .node')).getPropertyValue('--pan-x').trim()") in ("", "0px")
    pg.close()
