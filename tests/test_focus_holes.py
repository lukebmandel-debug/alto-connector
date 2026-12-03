"""Focus mode never shows a line through a faded card (alto/build/focus_holes.py). Luke, 2026-12-03, real Safari, torts in Focus:
"small issue in focus mode where faded lines are visible behind faded nodes". A probe line is drawn in each line layer straight through
the faded cards; it must show beside a card and not inside it, in Classic, Retro and Holo, on the outline (an enlarged card and a held
branch), the horizontal timeline and the System. WebKit; skipped without Playwright or its browsers."""
import copy
import http.server
import io
import json
import socketserver
import threading
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
Image = pytest.importorskip("PIL.Image")
ImageChops = pytest.importorskip("PIL.ImageChops")

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build import palace_assets  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _html(name):
    d = json.loads((ROOT / "samples" / f"{'outline' if name == 'system' else name}_brief.json").read_text(encoding="utf-8"))
    if name == "system":
        d["brief"]["layout"], d["brief"]["hub_look"] = "solar", "stars"
    return build_timeline(*load_brief(copy.deepcopy(d)))[0]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    root = tmp_path_factory.mktemp("holes")
    for name in ("outline", "lanes", "system"):
        (root / f"{name}.html").write_text(_html(name), encoding="utf-8")

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            p = self.path.split("?")[0]
            f = root / p.lstrip("/")
            if p.endswith(".html") and f.exists():
                ct, body = "text/html", f.read_bytes()
            else:
                hit = palace_assets.find(p)
                if not hit:
                    self.send_response(404)
                    self.end_headers()
                    return
                ct, body = hit[0], hit[1]
                body = body.encode() if isinstance(body, str) else body
            self.send_response(200)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    srv = S(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def webkit():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b
        b.close()


# A thick red line through the middle of every faded card on screen (clear of the enlarged one), in every line layer there is.
PROBE = """() => { const NS = 'http://www.w3.org/2000/svg', out = [], F = document.querySelector('#world .node.focused .node-card'), q = F && F.getBoundingClientRect();
  const svgs = ['river-svg', 'lanes-svg', 'solar-svg'].map(i => document.getElementById(i)).filter(s => s && s.getScreenCTM && s.getScreenCTM() && getComputedStyle(s).display !== 'none');
  [...document.querySelectorAll('#world .node:not(.focused) .node-card')].forEach(c => {
    const r = c.getBoundingClientRect(); if(r.width < 60 || r.height < 60 || r.top < 100 || r.bottom > innerHeight - 100 || r.left < 40 || r.right > innerWidth - 40) return;
    const cx = r.left + r.width / 2;                                                   // its probe must not cross the enlarged card
    if(q && cx > q.left - 14 && cx < q.right + 14 && r.bottom + 40 > q.top && r.top - 40 < q.bottom) return;
    if(+getComputedStyle(c).opacity > .99 && !c.closest('.af-out')) return;            // only the faded ones
    svgs.forEach(s => { const M = s.getScreenCTM().inverse(), pt = (x, y) => { const p = s.createSVGPoint(); p.x = x; p.y = y; return p.matrixTransform(M); };
      const a = pt(r.left + r.width / 2, r.top - 34), b = pt(r.left + r.width / 2, r.bottom + 34), e = document.createElementNS(NS, 'path');
      e.setAttribute('d', 'M' + a.x + ' ' + a.y + 'L' + b.x + ' ' + b.y); e.setAttribute('stroke', '#ff0000'); e.setAttribute('stroke-width', '10'); e.setAttribute('class', 'fh-probe'); s.appendChild(e); });
    out.push({id: c.closest('.node').id, x0: r.left + 10, y0: r.top + 10, x1: r.right - 10, y1: r.bottom - 10, cx: r.left + r.width / 2}); });
  return out; }"""


def _shot(pg):
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGB")


def _diff(a, b, box):
    d = ImageChops.difference(a.crop(box), b.crop(box))
    return max(max(px) for px in d.getdata())


def _measure(pg):
    before = _shot(pg)
    pg.wait_for_timeout(350)
    still = _shot(pg)
    cards = pg.evaluate(PROBE)
    pg.wait_for_timeout(350)
    after = _shot(pg)
    res = []
    for c in cards:
        box = (int(c["x0"]), int(c["y0"]), int(c["x1"]), int(c["y1"]))
        assert _diff(before, still, box) <= 2, ("the page moves on its own here: no measure", c)
        inside = _diff(before, after, box)
        beside = _diff(before, after, (int(c["cx"]) - 8, int(c["y0"]) - 40, int(c["cx"]) + 8, int(c["y0"]) - 14))
        res.append((c["id"], inside, beside))
    pg.evaluate("() => document.querySelectorAll('.fh-probe').forEach(e => e.remove())")
    return res


def _open(webkit, server, page, style):
    ctx = webkit.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")   # a still page: the System's orbits hold
    pg = ctx.new_page()
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.goto(f"{server}/{page}.html")
    pg.wait_for_function("typeof enterFocus === 'function' && !!window._altoFocusHoles", timeout=60000)
    pg.wait_for_timeout(1500)
    if style != "classic":
        pg.evaluate("s => window._altoStyle && window._altoStyle.set(s)", style)
        pg.wait_for_timeout(1200)
    return pg


def _check(res, where):
    assert res, f"{where}: no faded card on screen to test"
    assert max(b for _, _, b in res) > 6, (where, res)                      # the probe shows beside the cards ...
    assert all(i <= 2 for _, i, _ in res), (where, res)                     # ... and never through a faded one


@pytest.mark.parametrize("style", ["classic", "retro", "holo"])
def test_no_line_shows_through_a_faded_card_on_the_outline(webkit, server, style):
    pg = _open(webkit, server, "outline", style)
    pg.evaluate("id => enterFocus(id)", "acceptance")
    pg.wait_for_function("() => window._focusedNodeId === 'acceptance'", timeout=5000)
    pg.wait_for_timeout(900)
    _check(_measure(pg), f"enlarged, {style}")
    held = pg.evaluate("() => !!document.getElementById('af-btn')")
    if held:                                                                 # a held branch: inside it .42, outside .14
        pg.wait_for_function("() => { var b = document.getElementById('af-btn'); return b && b.classList.contains('in'); }", timeout=5000)
        pg.wait_for_timeout(350)
        pg.click("#af-btn")
        pg.wait_for_function("() => window._altoFocusBranch.root() === 'acceptance'", timeout=3000)
        pg.wait_for_timeout(900)
        _check(_measure(pg), f"held branch, {style}")
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")
    pg.wait_for_function("() => !document.getElementById('canvas').classList.contains('focus-mode')", timeout=5000)
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.querySelectorAll('.af-holed, defs.af-holes').length") == 0      # off focus: the layers as before
    assert pg.errors == []
    pg.context.close()


@pytest.mark.parametrize("page", ["lanes", "system"])
def test_no_line_shows_through_a_faded_card_on_the_horizontal_timeline_and_the_system(webkit, server, page):
    pg = _open(webkit, server, page, "classic")
    nid = pg.evaluate("NODE_ORDER[Math.min(3, NODE_ORDER.length - 1)]")
    pg.evaluate("id => enterFocus(id)", nid)
    pg.wait_for_timeout(1400)
    if not pg.evaluate("document.getElementById('canvas').classList.contains('focus-mode')"):
        pg.context.close()
        pytest.skip(f"{page}: no Focus mode")
    res = _measure(pg)
    if res:
        _check(res, page)
    assert pg.evaluate("document.querySelectorAll('.af-holed').length") >= 1
    assert pg.errors == []
    pg.context.close()
