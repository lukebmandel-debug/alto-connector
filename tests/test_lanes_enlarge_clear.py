"""An enlarged card on the horizontal timeline keeps the unit labels on the line (Luke 2026-12-11: "i'd like if enlarged node weren't making unit
labels on the line disappear, but i also want the enlarged node centered and not overlapping with the labels"). WebKit: the card is centred
sideways, clear of every label on the line, and every label stays fully shown."""
import http.server
import json
import os
import socketserver
import threading
from pathlib import Path

import pytest
from phone_detail_h import Rig  # noqa: F401  (also puts tools/ and tests/ on the path)
from alto.build.builder import build_timeline, load_brief  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SHOTS = os.environ.get("ALTO_SHOTS")

CHECK = """() => {
  const f = document.querySelector('#world .node.focused .node-card'); if (!f) return null;
  const r = f.getBoundingClientRect(), vw = innerWidth;
  const chips = [...document.querySelectorAll('#lanes-ulabels .lu-chip')].filter(e => { const q = e.getBoundingClientRect(); return q.width && q.right > 0 && q.left < vw; });
  const hit = chips.filter(e => { const q = e.getBoundingClientRect(); return q.left < r.right && r.left < q.right && q.top < r.bottom && r.top < q.bottom; }).length;
  const bad = chips.filter(e => { const cs = getComputedStyle(e); return cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) <= .9; }).length;
  return {n: chips.length, hit, bad, cx: (r.left + r.right) / 2, vw, top: r.top, bottom: r.bottom, vh: innerHeight}; }"""


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    """One main line with its units and its cards straight on it (Luke's Civ Pro shape): the enlarged card lands over the line."""
    b = json.loads((ROOT / "samples" / "lanes_v2_brief.json").read_text(encoding="utf-8"))
    b["brief"]["lines"] = []; b["brief"]["flashbacks"] = []
    for n in b["nodes"]:
        for k in ("present", "line", "flashback", "l", "flash"):
            n.pop(k, None)
    d = tmp_path_factory.mktemp("lanes_clear")
    (d / "a.html").write_text(build_timeline(*load_brief(b))[0], encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/a.html"
    srv.shutdown(); srv.server_close()


@pytest.mark.parametrize("which", range(10))
def test_enlarged_card_clears_the_unit_labels(rig, site, which):
    pg = rig.b.new_context(viewport={"width": 1400, "height": 900}).new_page()
    pg.goto(site, wait_until="load"); pg.wait_for_timeout(1800)
    ids = pg.evaluate("() => [].concat.apply([], ACT_SEQS).filter(id => document.querySelector('#node-' + id + ' .node-card'))")
    pg.evaluate("id => enterFocus(id)", ids[min(which, len(ids) - 1)])
    pg.wait_for_timeout(2200)
    m = pg.evaluate(CHECK)
    if SHOTS:
        pg.screenshot(path=os.path.join(SHOTS, f"after-d1400-{which}.png"))
    assert m and m["n"] > 0, m
    assert m["hit"] == 0, m
    assert m["bad"] == 0, m
    assert abs(m["cx"] - m["vw"] / 2) <= m["vw"] * 0.05, m
    pg.context.close()
