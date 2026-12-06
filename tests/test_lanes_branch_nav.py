"""An enlarged card in an open branch of a horizontal timeline (B-1205-BRANCHNAV, Luke 2026-12-05: "I think you still misunderstood how
navigation is supposed to work in an outline/list within a horizontal timeline. It doesn't feel right at all.").

1. nothing enlarged, a branch open: a scroll pans the board freely (no stepping);
2. a card enlarged: one swipe = one card, depth first through the branch (the Classic outline's down); back the other way, from the first
   card to the event;
3. a branch above the line grows up: up and down swap (an ↑ swipe and the ↑ key go deeper);
4. past the last card the branch shuts and the view is back on its event, nothing enlarged; the rest of that gesture is swallowed;
5. sideways on a branch set out as a list (no card on the same row): on / back in outline order.
WebKit (the engine Luke uses); a trackpad's stream, each event carrying its own time."""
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


def _swipe(sign, rnd, axis="y"):
    ev, t, fm, peak, j = [], 0.0, rnd.uniform(120, 300), rnd.uniform(14, 26), 1.0
    while t < fm:
        p = t / fm
        j = 0.7 * j + 0.3 * rnd.uniform(0.8, 1.2)
        v = peak * j * ((0.25 + 0.75 * math.sin(math.pi * min(1, p * 1.4))) if p < 0.5 else 0.6 + 0.4 * math.cos(math.pi * (p - 0.5)))
        d, w = sign * max(1, round(v)), round(rnd.uniform(-2, 2))
        ev.append((t, d, w) if axis == "x" else (t, w, d))
        t += rnd.uniform(7, 12)
    t += rnd.uniform(8, 25)
    v = abs(ev[-1][1 if axis == "x" else 2]) * 1.1 + 4
    while v >= 0.6:
        d = sign * max(1, round(v))
        ev.append((t, d, 0) if axis == "x" else (t, 0, d))
        t += 16.5
        v *= 0.935
    return ev


# the pointer at the window's left, off the enlarged card (a card that scrolls its own text takes a fresh gesture, as on the Classic outline)
PLAY = """(ev) => new Promise(res => { const x=140, y=innerHeight/2, t0=performance.now(); let i=0;
  (function nxt(){ while(i<ev.length && performance.now()-t0>=ev[i][0]){ const t=document.elementFromPoint(x,y)||document.body;
      const w=new WheelEvent('wheel',{bubbles:true,cancelable:true,clientX:x,clientY:y,deltaX:ev[i][1],deltaY:ev[i][2],deltaMode:0});
      Object.defineProperty(w,'timeStamp',{value:t0+ev[i][0]}); t.dispatchEvent(w); i++; }
    if(i<ev.length) setTimeout(nxt, Math.max(0, ev[i][0]-(performance.now()-t0)-1)); else res(); })(); })"""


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
def page(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("lanes_branch_nav")
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    (d / "fx.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")
    srv = _serve(d)
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:  # pragma: no cover
            pytest.skip(f"WebKit unavailable: {e}")
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/fx.html", wait_until="load")
        pg.wait_for_timeout(3000)
        pg._errs = errs
        yield pg
        b.close()
    srv.shutdown()


def _fresh(pg, root):
    if pg.evaluate("() => !!window._focusedNodeId"):
        pg.evaluate("() => window.exitFocus()")
        pg.wait_for_timeout(800)
    pg.evaluate("""() => { const K=window._altoLanesKids; Object.keys(window._altoLanesGeo.fams).forEach(r => {
      if(document.getElementById('node-'+r).classList.contains('ln-open')) K.open(r, false); }); }""")
    pg.evaluate("(r) => window._altoLanesKids.open(r)", root)
    pg.wait_for_timeout(400)
    return pg.evaluate("(r) => window._altoLanesGeo.fams[r].slice()", root)


def _side(pg, root):
    return pg.evaluate("(r) => document.getElementById('node-'+r).classList.contains('ln-sd-1') ? -1 : 1", root)


def _go(pg, sign, rnd, axis="y", wait=1100):
    pg.evaluate(PLAY, _swipe(sign, rnd, axis))
    pg.wait_for_timeout(wait)
    return pg.evaluate("() => window._focusedNodeId || null")


def _roots(pg):
    fams = pg.evaluate("() => Object.keys(window._altoLanesGeo.fams)")
    below = [r for r in fams if _side(pg, r) > 0]
    above = [r for r in fams if _side(pg, r) < 0]
    assert below and above, ("the fixture has a branch on each side of the line", fams)
    return below[0], above[0]


def test_nothing_enlarged_a_branch_open_pans_freely(page):
    below, _ = _roots(page)
    _fresh(page, below)
    page.evaluate("(r) => window._altoLanesStep(r)", below)
    page.wait_for_timeout(1400)
    sc = "() => { const c=document.getElementById('canvas'); return [c.scrollLeft, c.scrollTop]; }"
    a = page.evaluate(sc)
    assert _go(page, 1, random.Random(1), "x", 1400) is None
    b = page.evaluate(sc)
    assert b != a, ("a sideways scroll moves the board", a, b)


def test_below_the_line_down_goes_depth_first_then_the_branch_shuts(page):
    below, _ = _roots(page)
    fam = _fresh(page, below)
    page.evaluate("(r) => window.enterFocus(r)", below)
    page.wait_for_timeout(1200)
    rnd = random.Random(2)
    path = [_go(page, 1, rnd) for _ in fam]
    assert path == fam, ("one swipe = one card, in outline order", path, fam)
    assert _go(page, 1, rnd, wait=1500) is None, "past the last card: nothing enlarged"
    assert not page.evaluate("(r) => document.getElementById('node-'+r).classList.contains('ln-open')", below), "the branch is shut"
    assert page.evaluate("() => window._altoLanesCurrent()") == below, "the view is back on its event"
    # and back: ↑ from the first card is the event
    _fresh(page, below)
    page.evaluate("(k) => window.enterFocus(k)", fam[1])
    page.wait_for_timeout(1200)
    assert [_go(page, -1, rnd), _go(page, -1, rnd)] == [fam[0], below]
    assert not page._errs


def test_above_the_line_up_and_down_swap(page):
    _, above = _roots(page)
    fam = _fresh(page, above)
    page.evaluate("(r) => window.enterFocus(r)", above)
    page.wait_for_timeout(1200)
    rnd = random.Random(3)
    assert _go(page, -1, rnd) == fam[0], "an ↑ swipe goes into a branch that grows up"
    assert _go(page, 1, rnd) == above, "↓ goes back toward the line"
    page.keyboard.press("ArrowUp")
    page.wait_for_timeout(800)
    assert page.evaluate("() => window._focusedNodeId") == fam[0], "the ↑ key, the same"
    for k in fam[1:]:
        assert _go(page, -1, rnd) == k
    assert _go(page, -1, rnd, wait=1500) is None, "past the last card (↑): shut, nothing enlarged"
    assert page.evaluate("() => window._altoLanesCurrent()") == above


def test_sideways_in_a_list_branch_is_on_and_back(page):
    _, above = _roots(page)
    fam = _fresh(page, above)
    assert len(fam) >= 3
    page.evaluate("(k) => window.enterFocus(k)", fam[1])
    page.wait_for_timeout(1200)
    rnd = random.Random(4)
    assert _go(page, 1, rnd, "x") == fam[2]
    assert _go(page, -1, rnd, "x") == fam[1]
    # the mapping itself (no gesture): the Classic sectors, flipped for a branch above the line
    br = "(a) => window._altoLanesKids.branch(a[0], a[1])"
    assert page.evaluate(br, [fam[1], "n"]) == fam[2]
    assert page.evaluate(br, [fam[1], "s"]) == fam[0]
    assert page.evaluate(br, [fam[-1], "n"]) == "", "past the last card: close"
    assert page.evaluate(br, [above, "s"]) is None, "the event, away from its branch: the line's own rules"
    page.evaluate("() => window.exitFocus()")
    page.wait_for_timeout(600)


# ── a card with more than fits (Luke 2026-12-05: "scroll within card until top or bottom is reached, then can scroll to next enlarged node") ──
SC = "() => { const c=document.querySelector('#world .node.focused .node-card'); return c ? [Math.round(c.scrollTop), c.scrollHeight-c.clientHeight] : null; }"


def _tall(pg, k):
    """the card's text made long enough to scroll once enlarged (the fixture's cards all fit)"""
    pg.evaluate("""(k) => { const c=document.querySelector('#node-'+k+' .node-card'), p=document.createElement('p'); p.className='t-long';
      p.textContent=Array(60).fill('More text than the enlarged card can show at once.').join(' '); c.appendChild(p); }""", k)


def test_a_tall_card_scrolls_its_text_then_a_fresh_gesture_steps(page):
    below, _ = _roots(page)
    fam = _fresh(page, below)
    _tall(page, fam[0])
    page.evaluate("(k) => window.enterFocus(k)", fam[0])
    page.wait_for_timeout(1300)
    s0 = page.evaluate(SC)
    assert s0 and s0[0] == 0 and s0[1] > 40, ("the card holds more than fits", s0)
    rnd = random.Random(5)
    seen = []
    for _ in range(12):
        f = _go(page, 1, rnd, wait=900)
        seen.append((f, page.evaluate(SC)))
        if f != fam[0]:
            break
    assert seen[0][0] == fam[0] and seen[0][1][0] > 0, ("1. ↓ scrolls the card's own text, the card stays", seen)
    edge = [i for i, q in enumerate(seen) if q[0] == fam[0] and q[1][0] >= q[1][1] - 1]
    assert edge, ("the text reaches its bottom", seen)
    assert len(seen) == edge[0] + 2 and seen[-1][0] == fam[1], ("2-3. the gesture that hit the bottom did not step; the next fresh one did", seen)
    # and back up: ↑ on a card scrolled down scrolls its text first
    page.evaluate("(k) => window.enterFocus(k)", fam[0])
    page.wait_for_timeout(1300)
    page.evaluate("() => { const c=document.querySelector('#world .node.focused .node-card'); c.scrollTop=c.scrollHeight; }")
    assert _go(page, -1, rnd, wait=900) == fam[0] and page.evaluate(SC)[0] < page.evaluate(SC)[1], "↑ scrolls the text, no step"
    page.evaluate("(k) => document.querySelectorAll('#node-'+k+' .t-long').forEach(p => p.remove())", fam[0])
    assert not page._errs


def test_a_card_that_fits_steps_at_once(page):
    below, _ = _roots(page)
    fam = _fresh(page, below)
    page.evaluate("(k) => window.enterFocus(k)", fam[0])
    page.wait_for_timeout(1300)
    s0 = page.evaluate(SC)
    assert s0 and s0[1] <= 1, ("the card fits", s0)
    assert _go(page, 1, random.Random(6)) == fam[1], "one gesture, one step"
