"""A search hit on the main page lands its card enlarged, centred in the clear part of the window, ringed and still
(Luke, 2026-12-05: "in civ pro timeline, the search taking you to nodes on main page isn't working very well at all").

Two causes, both in the fly (engine_patches.py, _scrollMax / _panRoom): the board's pan is a translate, and a translated
board changes the canvas's scroll range. A fly read that range mid-pan, so a card enlarged while another card at the far
side was enlarged landed off to the side by the old pan; and near the page's end the canvas clamped the scroll back by the
pan, so the last cards landed low. Checked in WebKit (Luke uses Safari) and Chromium, 1440x900 and 1960x1100."""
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
from tests.test_enlarge_safe_box import CHROME, _inter  # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

SIZES = {"d1440": {"width": 1440, "height": 900}, "d1960": {"width": 1960, "height": 1100}}
DEEP = "revocation"        # formation > offer > revocation: a card two levels down, on the left of the tree
FAR = "certainty"          # remedies > damage-limits > certainty: deep on the right, near the end
LAST = "mitigation"        # the last card of the last unit

STATE = r"""id=>{const n=document.getElementById('node-'+id), c=n.querySelector('.node-card'), q=c.getBoundingClientRect();
 const cv=document.getElementById('canvas').getBoundingClientRect();
 let op=1, shown=true; for(let e=c;e&&e!==document.documentElement;e=e.parentElement){const s=getComputedStyle(e); op*=parseFloat(s.opacity); if(s.display==='none'||s.visibility==='hidden') shown=false;}
 return {l:q.left,t:q.top,r:q.right,b:q.bottom, vw:innerWidth, vh:innerHeight, dx:(q.left+q.right)/2-(cv.left+cv.right)/2, dy:(q.top+q.bottom)/2-(cv.top+cv.bottom)/2,
   shown:shown&&q.width>2, op, focused:n.classList.contains('focused'), ring:n.classList.contains('alto-found'), fid:window._focusedNodeId};}"""
JUMP = """id=>{const S=window._altoSearch, r=S.search(document.getElementById('node-'+id).querySelector('.node-title').textContent)
   .map(o=>o.r.target==='node'?o:o.alt).find(o=>o&&o.r.target==='node'&&o.r.id===id); if(!r) throw new Error('no hit for '+id); S.go(r);}"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("search_jump")
    data = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    (d / "outline.html").write_text(build_timeline(*load_brief(data))[0], encoding="utf-8")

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
    srv.server_close()


@pytest.fixture(scope="module", params=("webkit", "chromium"))
def browser(request):
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = getattr(p, request.param).launch()
        except Exception as e:
            pytest.skip(f"no {request.param}: {e}")
        yield b
        b.close()


def _landed(pg, nid, label):
    pg.wait_for_timeout(1500)
    m = pg.evaluate(STATE, nid)
    pg.wait_for_timeout(500)
    m2 = pg.evaluate(STATE, nid)
    assert m["shown"] and m["op"] > 0.9, f"{label}: {nid} is not shown ({m})"
    assert m["focused"] and m["fid"] == nid and m["ring"], f"{label}: {nid} is not enlarged and ringed ({m})"
    assert abs(m2["l"] - m["l"]) + abs(m2["t"] - m["t"]) <= 1, f"{label}: {nid} still moving after it landed ({m} -> {m2})"
    assert m["t"] >= 0 and m["b"] <= m["vh"] and m["l"] >= 0 and m["r"] <= m["vw"], f"{label}: {nid} off the window ({m})"
    bad = [c["id"] for c in pg.evaluate(CHROME) if _inter(m, c)]
    assert not bad, f"{label}: {nid} lands under {bad} ({m})"
    assert abs(m["dx"]) <= 0.03 * m["vw"] and abs(m["dy"]) <= 0.05 * m["vh"], f"{label}: {nid} not centred, off by {m['dx']:.0f},{m['dy']:.0f}"


@pytest.mark.parametrize("size", SIZES)
def test_search_jump_lands_centred(browser, site, size):
    ctx = browser.new_context(viewport=SIZES[size])
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    try:
        pg.goto(f"{site}/outline.html", wait_until="load")
        pg.wait_for_timeout(1500)
        # from rest, to a deep card
        pg.evaluate(JUMP, DEEP)
        _landed(pg, DEEP, f"{size} rest->deep")
        # already enlarged on the far side: the board is panned the other way
        pg.evaluate(JUMP, FAR)
        _landed(pg, FAR, f"{size} deep->far")
        pg.evaluate(JUMP, DEEP)
        _landed(pg, DEEP, f"{size} far->deep (enlarged elsewhere)")
        # the page's end, from rest
        pg.evaluate("()=>window.exitFocus()")
        pg.wait_for_timeout(800)
        pg.evaluate(JUMP, LAST)
        _landed(pg, LAST, f"{size} rest->last")
        # and back up to the top from there
        pg.evaluate(JUMP, "formation")
        _landed(pg, "formation", f"{size} last->first")
        assert not errors, errors
    finally:
        ctx.close()
