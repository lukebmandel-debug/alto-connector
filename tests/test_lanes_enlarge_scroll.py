"""Lanes, desktop (B-1205-LANESENLARGE, Luke 2026-12-05):

1. "Scrolling from enlarged node in horizontal timeline outline mode incorrectly just scrolls away instead of navigating to the
   next node in the outline/list": a wheel / trackpad gesture on an enlarged card enlarges the next card in the outline order the
   card numbers follow (NODE_ORDER: an event, then its open branch), one card a gesture (a trackpad's inertia tail is not a second
   step), and the board does not scroll on its own.
2. "it has an issue recognizing both horizontal and vertical scrolling at the same time. If I get it to do one, it will stop
   recognizing the other": with no branch open, an x-burst then a y-burst inside one live gesture both travel the line.
3. The enlarge glides by a transform scale, not a per-frame zoom (no layout per frame).
WebKit (the engine Luke uses)."""
import http.server
import json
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

WH = """([dx, dy]) => { const x=innerWidth/2, y=innerHeight/2, t=document.elementFromPoint(x, y) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles:true, cancelable:true, clientX:x, clientY:y, deltaX:dx, deltaY:dy, deltaMode:0})); }"""
NEXT = """(id) => { const O=NODE_ORDER, sh=window._altoShown; let i=O.indexOf(id);
  for(let j=i+1;j<O.length;j++){ const n=document.getElementById('node-'+O[j]); if(n && n.offsetParent!==null && (!sh || sh(O[j]))) return O[j]; } return null; }"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("lanes_enlarge_scroll")
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    # the first card's summary is longer than the small card's three lines (the Civ Pro "Choosing the Court" case, 2026-12-05)
    fx["nodes"][0]["desc"] = ("She takes a room above the chandler's, pays a month ahead in coin from the tin box, and spends the first evening "
                              "walking the quay from the customs house to the lamp at the end of the breakwater, counting the boats and "
                              "learning the names the fishermen call each other by.")
    (d / "fx.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def page(site):
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:  # pragma: no cover
            pytest.skip(f"WebKit unavailable: {e}")
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"{site}/fx.html", wait_until="load")
        pg.wait_for_timeout(3000)
        pg._errs = errs
        yield pg
        b.close()


def _burst(pg, dx, dy, n=14):
    for _ in range(n):
        pg.evaluate(WH, [dx, dy])
        pg.wait_for_timeout(16)


def _reset(pg):
    if pg.evaluate("() => !!window._focusedNodeId"):
        pg.evaluate("() => window.exitFocus()")
        pg.wait_for_timeout(900)


def test_wheel_on_an_enlarged_card_goes_to_the_next_numbered_card(page):
    _reset(page)
    first = page.evaluate("() => window._altoLanesCurrent()")
    page.evaluate("(id) => window.enterFocus(id)", first)
    page.wait_for_timeout(1200)
    want = page.evaluate(NEXT, first)
    s0 = page.evaluate("() => [document.getElementById('canvas').scrollLeft, document.getElementById('canvas').scrollTop]")
    _burst(page, 0, 9)                                   # one trackpad flick with its inertia tail
    page.wait_for_timeout(1300)
    assert page.evaluate("() => window._focusedNodeId") == want, "one gesture = the next card in the outline order"
    _burst(page, 0, -9)
    page.wait_for_timeout(1300)
    assert page.evaluate("() => window._focusedNodeId") == first, "back up the order"
    assert s0 is not None and not page._errs


def test_wheel_in_an_open_branch_walks_the_branch_in_number_order(page):
    _reset(page)
    root = page.evaluate("() => document.querySelector('#world .node.ln-has-kids').id.slice(5)")
    page.evaluate("(r) => window._altoLanesKids.open(r, true)", root)
    page.wait_for_timeout(1500)
    page.evaluate("(id) => window.enterFocus(id)", root)
    page.wait_for_timeout(1200)
    want = page.evaluate(NEXT, root)
    assert page.evaluate("(id) => NODE_ORDER.indexOf(id)", want) == page.evaluate("(id) => NODE_ORDER.indexOf(id)", root) + 1
    _burst(page, 0, 9)
    page.wait_for_timeout(1300)
    assert page.evaluate("() => window._focusedNodeId") == want
    _reset(page)
    page.evaluate("(r) => window._altoLanesKids.open(r, false)", root)
    page.wait_for_timeout(1200)


def test_enlarge_glides_by_transform_not_per_frame_zoom(page):
    _reset(page)
    cur = page.evaluate("() => window._altoLanesCurrent()")
    zs = page.evaluate("""(id) => new Promise(res => { const c=document.querySelector('#node-'+id+' .node-card'), z=[], t0=performance.now();
      window.enterFocus(id); (function f(t){ z.push([c.style.zoom, c.style.transform]); if(t-t0<700) requestAnimationFrame(f); else res(z); })(t0); })""", cur)
    mid = zs[len(zs) // 3]
    assert mid[0] == "1.7" and mid[1].startswith("scale("), mid
    assert zs[-1][1] in ("", "none") and zs[-1][0] == "1.7"
    _reset(page)


def test_no_branch_open_x_then_y_in_one_gesture_both_travel(page):
    _reset(page)
    page.evaluate("() => window._altoLanesStep('first')")
    page.wait_for_timeout(1500)
    # sideways forward, then up (back along the line) with no pause (16 ms apart, as a trackpad's stream with its inertia: one live gesture)
    u = page.evaluate("""() => new Promise(res => { const x=innerWidth/2, y=innerHeight/2, out=[window._altoLanesTravel().u]; let i=0;
      (function go(){ const t=document.elementFromPoint(x, y) || document.body, dx=i<10 ? 6 : 0, dy=i<10 ? 0 : -8;
        t.dispatchEvent(new WheelEvent('wheel', {bubbles:true, cancelable:true, clientX:x, clientY:y, deltaX:dx, deltaY:dy, deltaMode:0}));
        if(++i===10) out.push(window._altoLanesTravel().u);
        if(i<20) setTimeout(go, 16); else { out.push(window._altoLanesTravel().u); res(out); } })(); })""")
    assert u[1] > u[0] + 1, ("the x burst travels forward", u)
    assert u[2] < u[1] - 1, ("the y burst right after it (back up the line) is heard, not latched out", u)
    page.wait_for_timeout(1500)


FULL = """(id) => { const n=document.getElementById('node-'+id), c=n.querySelector('.node-card'), d=c.querySelector('.node-desc');
  const cs=d ? getComputedStyle(d) : null, clamp=cs ? (cs.webkitLineClamp || cs.getPropertyValue('-webkit-line-clamp') || 'none') : 'none';
  const r=c.getBoundingClientRect(), bars=[...document.querySelectorAll('#lanes-nav,#bottom-bar,#ln-dock')].map(b=>b.getBoundingClientRect()).filter(q=>q.height>0 && q.top>innerHeight/2).map(q=>q.top);
  const fits=c.scrollHeight<=c.clientHeight+1; let reaches=fits;
  if(!fits){ c.scrollTop=c.scrollHeight; reaches=Math.abs(c.scrollTop+c.clientHeight-c.scrollHeight)<=1; c.scrollTop=0; }
  const dOk=!d || d.scrollHeight<=d.clientHeight+1;
  return {clamp, fits, reaches, dOk, ov:getComputedStyle(c).overflowY, bottom:r.bottom, top:r.top, bar:bars.length ? Math.min(...bars) : innerHeight}; }"""


def test_an_enlarged_card_shows_all_its_text(page):
    """Luke 2026-12-05: an enlarged card shows ALL its text — no line clamp, no clipping; it grows to fit, and past the window it
    scrolls inside; never under the step bar."""
    _reset(page)
    ids = page.evaluate("() => NODE_ORDER.filter(id => { const n=document.getElementById('node-'+id); return n && n.offsetParent!==null; }).slice(0, 4)")
    assert ids[0] == "arrive"
    for id_ in ids:
        page.evaluate("(id) => window.enterFocus(id)", id_)
        page.wait_for_timeout(1300)
        m = page.evaluate(FULL, id_)
        assert m["clamp"] in ("none", "unset", "", "0"), (id_, m)
        assert m["dOk"], (id_, "the summary is clipped", m)
        # it scrolls inside only when it is as tall as the window lets it be (not in the small card's shape)
        assert m["fits"] or (m["reaches"] and m["ov"] in ("auto", "scroll") and m["bottom"] - m["top"] >= 0.6 * 900), (id_, m)
        assert m["bottom"] <= m["bar"] + 1 and m["top"] >= 0, (id_, "under the bar", m)
    _reset(page)
