"""B-1207-DETAILORDER (Luke, Civ Pro, 2026-12-07): "trying to navigate between detail pages is not going in the same order as things
are in the main timeline". A horizontal timeline's detail-page ‹ ›, the phone's swipe and the rail walk NODE_ORDER, which was the
store's order (alphabetical on Civ Pro); the cards are numbered 2, 2.1, 2.3.1 … So NODE_ORDER must be the numbered order, from the
first paint and after an edit. WebKit; the second test runs on Luke's built Civ Pro copy when it is on this machine."""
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

CIVPRO = Path.home() / "Documents/Alto/OvT5dcl81kN5JoqabJ4Eyq1XYUI2/timelines/civ-pro-litigation/artifacts/offline.html"

# the numbered order, and the order ‹ › really walks (navNode from the first card to the end)
WANT = """() => { const k = id => String(NODE_ORDER_MAP[id]).split(/[^0-9]+/).filter(Boolean).map(Number);
  return NODE_ORDER.slice().sort((a, b) => { const x = k(a), y = k(b);
    for (let i = 0; i < Math.max(x.length, y.length); i++) { const p = x[i] == null ? -1 : x[i], q = y[i] == null ? -1 : y[i]; if (p !== q) return p - q; } return 0; }); }"""
WALK = """() => { const seen = []; showDetail('node', NODE_ORDER[0]); seen.push(window._currentDetailId);
  for (let i = 1; i < NODE_ORDER.length; i++) { navNode(1); seen.push(window._currentDetailId); }
  return seen; }"""


def _serve(d):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def _open(url, wait=3000):
    p = pw.sync_playwright().start()
    try:
        b = p.webkit.launch()
    except Exception as e:  # pragma: no cover
        p.stop()
        pytest.skip(f"WebKit unavailable: {e}")
    pg = b.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(wait)
    return p, b, pg, errs


def test_detail_walk_is_the_numbered_order_with_a_scrambled_store(tmp_path):
    """nested branches, both sides of the line, flashbacks; the store lists the cards in reverse"""
    if pw is None:
        pytest.skip("Playwright is not installed")
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    fx["nodes"] = fx["nodes"][::-1]
    (tmp_path / "fx.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")
    srv, base = _serve(tmp_path)
    p, b, pg, errs = _open(f"{base}/fx.html")
    try:
        want = pg.evaluate(WANT)
        assert pg.evaluate("() => NODE_ORDER.slice()") == want
        assert pg.evaluate(WALK) == want
        # after an edit's re-sync the order holds
        pg.evaluate("() => { if(window._altoLanesRenum) window._altoLanesRenum(); }")
        assert pg.evaluate("() => NODE_ORDER.slice()") == want
        assert not errs
    finally:
        b.close(); p.stop(); srv.shutdown()


@pytest.mark.skipif(not CIVPRO.exists(), reason="Luke's Civ Pro copy is not on this machine")
def test_civ_pro_offline_copy(tmp_path):
    if pw is None:
        pytest.skip("Playwright is not installed")
    (tmp_path / "cp.html").write_bytes(CIVPRO.read_bytes())
    srv, base = _serve(tmp_path)
    p, b, pg, errs = _open(f"{base}/cp.html", 6000)
    try:
        pg.evaluate("__altoSwap('t_0.html')")
        pg.wait_for_timeout(12000)
        fr = next(f for f in pg.frames if f.evaluate("() => typeof NODE_ORDER !== 'undefined'"))
        want = fr.evaluate(WANT)
        assert len(want) == 298
        assert want[:3] == ["ev-presuit", "c0-arb", "x-adr"]            # 1, 1.1, 1.2
        if not fr.evaluate("() => typeof window._altoSortOrder === 'function'"):
            pytest.skip("Luke's Civ Pro copy was built before this fix: rebuild it, then this asserts its walk")
        assert fr.evaluate("() => NODE_ORDER.slice()") == want
        assert fr.evaluate(WALK) == want
    finally:
        b.close(); p.stop(); srv.shutdown()
