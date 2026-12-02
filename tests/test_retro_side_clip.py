"""The two framed Retro grounds (Setback, Portal) cut a file page's board at the frame's side rules as well as top and bottom (Luke 2026-12-02,
Civil Procedure's lanes in Retro: "apply the same border rule to moving horizontally"; the homepage's top and bottom: test_retro_frame_clip.py).

The strips outside the left and right rules look the same with the board there or not, a board panned under them included; the lanes board
starts inside the rule; Classic and Retro Plain draw no such layer, and neither does a detail page."""
import copy
import functools
import http.server
import json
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
HIDE = "document.getElementById('world').style.visibility = '%s'"


def test_the_side_clip_follows_each_framing():
    from alto.build import retro, retro_backgrounds as rb
    css = retro.css()
    assert "html.alto-retro.alto-bg-h:not(.alto-home):not(.alto-rep):not(.detail-open):not(#_)::after" in css
    for k, ((W, H), _s, _g) in rb.FRAMINGS.items():
        assert f"--rt-kx:{(rb.FRAME_M + 6) / W * 100:.4f}%" in css, k


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    from alto.build import holo, phone, retro
    from alto.build.builder import build_timeline, load_brief
    d = tmp_path_factory.mktemp("sideclip")
    b = copy.deepcopy(json.loads((ROOT / "samples" / "lanes_v2_brief.json").read_text(encoding="utf-8")))
    (d / "l.html").write_text(build_timeline(*load_brief(b))[0], encoding="utf-8")
    for mod, folder in ((holo, "holo"), (retro, "retro"), (phone, "phone")):
        n, t = getattr(mod, folder + "_asset")()
        (d / folder).mkdir(exist_ok=True)
        (d / folder / n).write_text(t, encoding="utf-8")
    H = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(d)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}/l.html"
    s.shutdown()


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


def _open(browser, site, size, bg):
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]})
    pg = ctx.new_page()
    pg.goto(site)
    pg.wait_for_timeout(1200)
    pg.evaluate("window._altoStyle.set('retro')")
    pg.wait_for_timeout(600)
    if bg:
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
        if pg.is_visible("#bg-panel .bg-tile") and pg.is_visible("#bg-toggle"):
            pg.click("#bg-toggle")
        pg.wait_for_timeout(400)
    return pg


def _sides(pg):
    """the window outside the left and right rules' inner line, between the top and bottom strips, as pictures"""
    w, h = pg.viewport_size["width"], pg.viewport_size["height"]
    kx = float(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--rt-kx')").strip().rstrip("%")) / 100 * w
    y0, y1 = int(h * .2), int(h * .8)
    x = int(kx) - 1
    return (pg.screenshot(clip={"x": 0, "y": y0, "width": x, "height": y1 - y0}),
            pg.screenshot(clip={"x": w - x, "y": y0, "width": x, "height": y1 - y0}))


@pytest.mark.parametrize("bg", SCENES)
@pytest.mark.parametrize("size", SIZES, ids=["d1440", "p390", "s844"])
def test_the_board_stops_at_the_side_rules(browser, site, bg, size):
    pg = _open(browser, site, size, bg)
    assert pg.evaluate("document.documentElement.classList.contains('alto-bg-h')")
    kx = float(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--rt-kx')").strip().rstrip("%")) / 100 * size[0]
    assert pg.evaluate("document.querySelector('#world .ln-main-tag').getBoundingClientRect().left") > kx + 2   # at rest: inside the rule
    pg.evaluate("document.getElementById('canvas').scrollLeft = 300")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.getElementById('canvas').scrollLeft") > 100       # the board runs under both side rules
    with_board = _sides(pg)
    pg.evaluate(HIDE % "hidden")
    pg.wait_for_timeout(200)
    without = _sides(pg)
    assert with_board == without, "the board shows past a side rule"
    # the test can see the board there: with the layer gone a strip differs
    pg.add_style_tag(content="html.alto-retro.alto-bg-h:not(#a):not(#b):not(#c)::after{display:none !important;}")
    pg.evaluate(HIDE % "visible")
    pg.wait_for_timeout(200)
    assert _sides(pg) != without
    pg.context.close()


@pytest.mark.parametrize("look", ["classic", "plain"])
def test_no_side_clip_without_a_framed_ground(browser, site, look):
    pg = _open(browser, site, (1440, 900), None)
    if look == "classic":
        pg.evaluate("window._altoStyle.set('classic')")
        pg.wait_for_timeout(500)
    after = pg.evaluate("getComputedStyle(document.documentElement, '::after').content")
    assert after in ("none", "normal", ""), after
    assert pg.evaluate("getComputedStyle(document.getElementById('world')).marginLeft") == "0px"
    pg.context.close()


def test_a_detail_page_has_no_side_clip(browser, site):
    pg = _open(browser, site, (1440, 900), SCENES[0])
    pg.evaluate("document.documentElement.classList.add('detail-open')")
    pg.wait_for_timeout(200)
    assert pg.evaluate("getComputedStyle(document.documentElement, '::after').content") in ("none", "normal", "")
    pg.context.close()
