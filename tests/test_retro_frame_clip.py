"""The two framed Retro grounds (Setback, Portal) cut the homepage's list at the frame's gilt rules, top and bottom (Luke 2026-12-01: "it looks weird to
have the content on the page going beyond the artificial borders ... please make the top and bottom cutoff at the drawn borders").

The strip above the top rule and the strip below the bottom rule look the same with the cards there or not; Plain, Classic and Holographic draw
no such layer."""
import functools
import http.server
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

SCENES = ["r-deco-setback", "r-deco-portal"]
SIZES = [(1440, 900), (390, 844), (844, 390)]
STYLE = "localStorage.setItem('alto-bg-home-v1-style', '%s')"
HIDE = "document.querySelectorAll('.project-slab').forEach(e => e.style.visibility = '%s')"


def test_the_clip_layer_is_in_the_retro_sheet():
    from alto.build import retro
    css = retro.HOME_CSS
    assert "html.alto-retro.alto-bg-h:is(.alto-home,.alto-rep):not(#_)::after" in css
    assert "calc(var(--rt-hb) + 14px)" in css and "calc(100% - 26px)" in css


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    from alto.build import backgrounds_import as bi, holo, pages, retro
    d = tmp_path_factory.mktemp("frameclip")
    cs = [{"title": f"Course {i}", "href": "t.html", "sub": "4 units", "courseId": f"c{i}", "units": ["#4a9eff", "#f43f5e"], "fmt": "timeline"} for i in range(9)]
    (d / "h.html").write_text(pages.build_home([{"name": "Law", "pid": "p", "courses": cs}, {"name": "Torts", "pid": "q", "courses": cs[:5]}]), encoding="utf-8")
    (d / "retro").mkdir()
    n, t = retro.retro_asset()
    (d / "retro" / n).write_text(t, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")
    (d / "holo").mkdir()
    n, t = holo.holo_asset()
    (d / "holo" / n).write_text(t, encoding="utf-8")
    H = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(d)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}/h.html"
    s.shutdown()


@pytest.fixture(scope="module", params=["webkit", "chromium"])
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


def _open(browser, site, size, look):
    pg = browser.new_page(viewport={"width": size[0], "height": size[1]})
    pg.goto(site)
    pg.evaluate(STYLE % look)
    pg.reload()
    pg.wait_for_timeout(1200)
    return pg


def _choose(pg, bg):
    if pg.is_visible("#bg-toggle"):
        pg.click("#bg-toggle")
    else:
        pg.click("#hb-menu")
        pg.wait_for_timeout(300)
        pg.click('#hb-sheet [data-hb="scene"]')
    pg.wait_for_timeout(500)
    pg.click(f'.bg-tile[data-bg="{bg}"]')
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)


def _strips(pg):
    """the window above the top rule's inner line and below the bottom rule's inner line, as pictures"""
    w, h = pg.viewport_size["width"], pg.viewport_size["height"]
    hb = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#page-bg'), '::before').top) + 12")
    return (pg.screenshot(clip={"x": 0, "y": 0, "width": w, "height": hb + 12}),
            pg.screenshot(clip={"x": 0, "y": h - 24, "width": w, "height": 24}))


@pytest.mark.parametrize("bg", SCENES)
@pytest.mark.parametrize("size", SIZES, ids=["d1440", "p390", "s844"])
def test_cards_stop_at_the_frames_rules(browser, site, bg, size):
    pg = _open(browser, site, size, "retro")
    _choose(pg, bg)
    assert pg.evaluate("document.documentElement.classList.contains('alto-bg-h')")
    pg.evaluate("document.scrollingElement.scrollTop = 400")
    pg.wait_for_timeout(400)
    assert pg.evaluate("document.scrollingElement.scrollTop") > 100           # cards run under both rules
    with_cards = _strips(pg)
    pg.evaluate(HIDE % "hidden")
    pg.wait_for_timeout(200)
    without = _strips(pg)
    assert with_cards == without, "a card shows past the frame's rule"
    # the test can see a card there: with the clip layer gone the strips differ
    pg.add_style_tag(content="html.alto-retro.alto-bg-h:not(#a):not(#b):not(#c)::after{display:none !important;}")
    pg.evaluate(HIDE % "visible")
    pg.wait_for_timeout(200)
    assert _strips(pg) != without
    pg.close()


@pytest.mark.parametrize("look", ["retro", "classic", "holo"])
def test_no_clip_layer_without_a_framed_ground(browser, site, look):
    pg = _open(browser, site, (1440, 900), look)
    after = pg.evaluate("getComputedStyle(document.documentElement, '::after').content")
    assert after in ("none", "normal", ""), after
    pg.close()
