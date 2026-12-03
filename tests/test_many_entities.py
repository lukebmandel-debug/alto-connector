"""Up to 32 entities (Luke 2026-12-02: 26 Civ Pro element chips): the cap, distinct colours, and a chip bar that scrolls."""
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto.build.brief import ENTITY_PALETTE, MAX_ENTITIES, PALETTE, BriefError  # noqa: E402
from test_subtree import _build, _both_kinds  # noqa: E402


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def _page(n):
    d = _both_kinds()
    d["brief"]["entities"] = [{"id": f"el{i}", "name": f"Element number {i}"} for i in range(n)]
    for k, node in enumerate(d["nodes"]):
        node["entity_ids"] = [f"el{k % n}"]
    return _build(d)[0]


def test_the_palette_never_repeats_and_keeps_the_first_twelve():
    assert len(ENTITY_PALETTE) == MAX_ENTITIES == 32
    assert len({c.lower() for c in ENTITY_PALETTE}) == 32 and ENTITY_PALETTE[:12] == PALETTE and len(PALETTE) == 12


def test_32_build_and_33_do_not():
    assert "Element number 31" in _page(32)
    with pytest.raises(BriefError, match="at most 32 entities"):
        _page(33)


def _bar(pg):
    return pg.evaluate("""()=>{var n=document.getElementById('nav'),r=n.getBoundingClientRect();
      var b=[...n.querySelectorAll('button')].filter(e=>e.offsetWidth).map(e=>Math.round(e.getBoundingClientRect().top));
      var c=document.querySelector('#node-formation .node-card')||document.querySelector('.node-card');
      var t=document.querySelector('#title-bar').getBoundingClientRect();
      return {rows:Math.max(...b)-Math.min(...b), h:r.height, top:r.top, bottom:r.bottom, l:r.left, r:r.right, over:document.documentElement.classList.contains('cb-over'),
              title:t.bottom, card:c.getBoundingClientRect().top, more:n.scrollWidth-n.clientWidth, x:n.scrollLeft}}""")


@pytest.mark.parametrize("n,width", [(12, 1440), (26, 1440), (32, 1440), (12, 1024), (26, 1024), (32, 1024)])
def test_the_chip_bar_is_one_line_that_scrolls(n, width, tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    f = tmp_path / "t.html"
    f.write_text(_page(n), encoding="utf-8")
    with sync_api.sync_playwright() as p:
        b = p.webkit.launch()
        pg = b.new_context(viewport={"width": width, "height": 800}).new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(2000)
        s = _bar(pg)
        assert s["rows"] <= 4 and s["h"] <= 60 and s["l"] >= 0 and s["r"] <= width, s
        assert s["top"] >= s["title"] - 14 and s["card"] >= s["bottom"] - 1, s
        assert s["over"] == (s["more"] > 1), s
        if s["over"]:
            pg.locator(".cb-arrow.r").click()
            pg.wait_for_timeout(900)
            a = _bar(pg)["x"]
            assert a > 100 and pg.locator(".cb-arrow.l").is_visible()
            pg.mouse.move(width / 2, (s["top"] + s["bottom"]) / 2)
            pg.mouse.wheel(0, -2000)
            pg.wait_for_timeout(500)
            assert _bar(pg)["x"] < a
            pg.screenshot(path=str(tmp_path / f"bar-{n}-{width}.png"))
        assert not errs, errs
        b.close()


def test_a_phone_keeps_its_own_chips(tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    f = tmp_path / "t.html"
    f.write_text(_page(26), encoding="utf-8")
    with sync_api.sync_playwright() as p:
        b = p.webkit.launch()
        pg = b.new_context(**p.devices["iPhone 13"]).new_page()
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1500)
        assert not pg.evaluate("document.documentElement.classList.contains('chipline')")
        assert pg.evaluate("[...document.querySelectorAll('#nav-drawer button')].filter(b=>/Element number/.test(b.textContent)).length") == 26
        b.close()


# every frame of a scroll: where the x, the arrows and the bar stand, and how far the line has gone (Luke 2026-12-02: the arrows moved the x)
FRAMES = """ms=>new Promise(done=>{const n=document.getElementById('nav'),out=[],t0=performance.now();
  const at=s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(); return [r.left,r.top,r.width,r.height].map(v=>Math.round(v*10)/10).join(',')};
  (function f(){out.push({x:n.scrollLeft, still:[at('#ct-chips'),at('.cb-arrow.l'),at('.cb-arrow.r'),at('#nav')].join(' | ')});
    performance.now()-t0<ms?requestAnimationFrame(f):done(out)})()})"""


@pytest.mark.parametrize("style,width", [("classic", 1440), ("classic", 1024), ("retro", 1440), ("retro", 1024)])
def test_the_x_and_the_arrows_stay_put_while_the_line_scrolls(style, width, tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    from alto.build import retro
    name, text = retro.retro_asset()
    (tmp_path / "retro").mkdir()
    (tmp_path / "retro" / name).write_text(text, encoding="utf-8")
    (tmp_path / "t.html").write_text(_page(32), encoding="utf-8")
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(tmp_path)))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_api.sync_playwright() as p:
            b = p.webkit.launch()
            pg = b.new_context(viewport={"width": width, "height": 800}).new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/t.html")
            pg.wait_for_timeout(1200)
            pg.evaluate("s=>window._altoStyle&&window._altoStyle.set(s)", style)
            pg.wait_for_timeout(1500)
            if style == "retro":   # a framed ground: the bar sits within its side rules (the picture itself is not served here)
                pg.evaluate("(()=>{var C=window._altoBg.C;for(var k in C) if(C[k].g==='Retro'){window._altoBg.choose(k);break}})()")
                pg.wait_for_timeout(1500)
            seen = []
            for _ in range(10):   # to the far end, then back
                pg.evaluate("document.querySelector('.cb-arrow.r').click()")
                seen += pg.evaluate(FRAMES, 500)
            assert pg.evaluate("(()=>{var n=document.getElementById('nav');return n.scrollWidth-n.clientWidth-n.scrollLeft})()") < 1.5
            assert not pg.locator(".cb-arrow.r").is_visible() and pg.locator(".cb-arrow.l").is_visible()
            xs = [f["x"] for f in seen]
            assert all(b >= a - 2.5 for a, b in zip(xs, xs[1:])) and len(set(xs)) > 10, "one glide, never back"
            pg.mouse.move(width / 2, pg.evaluate("document.getElementById('nav').getBoundingClientRect().top") + 12)
            pg.mouse.wheel(0, -300)
            back = pg.evaluate(FRAMES, 600)
            assert len({f["x"] for f in back}) > 3 and back[-1]["x"] < xs[-1], "a wheel notch glides"
            pg.mouse.wheel(0, -9000)
            back += pg.evaluate(FRAMES, 800)
            assert back[-1]["x"] == 0
            assert len({f["still"] for f in seen + back}) == 1, sorted({f["still"] for f in seen + back})
            pg.screenshot(path=str(tmp_path / f"bar-{style}-{width}.png"))
            assert not errs, errs
            b.close()
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize("style,scale", [("classic", 1), ("classic", 2), ("retro", 1), ("retro", 2)])
def test_the_chevrons_sit_in_the_middle_of_their_buttons(style, scale, tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    from alto.build import retro
    name, text = retro.retro_asset()
    (tmp_path / "retro").mkdir()
    (tmp_path / "retro" / name).write_text(text, encoding="utf-8")
    (tmp_path / "t.html").write_text(_page(32), encoding="utf-8")
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(tmp_path)))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_api.sync_playwright() as p:
            b = p.webkit.launch()
            pg = b.new_context(viewport={"width": 1440, "height": 800}, device_scale_factor=scale).new_page()
            pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/t.html")
            pg.wait_for_timeout(1200)
            pg.evaluate("s=>window._altoStyle&&window._altoStyle.set(s)", style)
            pg.wait_for_timeout(1500)
            for page, js in (("main", "0"), ("file", "showDetail('node', NODES[0].id)"), ("detail", "showDetail('char', 'el1')")):
                pg.evaluate(js)
                pg.wait_for_timeout(1500)
                pg.evaluate("document.getElementById('nav').scrollLeft=420")
                pg.wait_for_timeout(500)
                for side in "lr":
                    d = pg.evaluate("""s=>{var a=document.querySelector('.cb-arrow.'+s), r=a.getBoundingClientRect(), g=a.querySelector('path').getBoundingClientRect();
                      return [(g.left+g.right-r.left-r.right)/2, (g.top+g.bottom-r.top-r.bottom)/2, a.textContent]}""", side)
                    assert abs(d[0]) <= .6 and abs(d[1]) <= .6 and d[2] == "", (page, side, d)
                    pg.locator(".cb-arrow." + side).screenshot(path=str(tmp_path / f"{page}-{side}-{style}-{scale}x.png"))
            b.close()
    finally:
        srv.shutdown()
        srv.server_close()
