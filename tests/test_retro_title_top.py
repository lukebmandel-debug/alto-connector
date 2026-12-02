"""Retro file pages name themselves in the top bar the way the Retro homepage does (Luke 2026-12-01: "then on retro, we can move the title back to the
top, it works on homepage, so it should work in file pages the same way"): the name in the open-topped gold tab, centred in the bar, and no cartouche
at the foot; the horizontal timeline keeps its name on the crown."""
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

KEYS = ("contracts-outline", "north-point", "north-point-lanes")
JS = """() => { const t = document.getElementById('title-text'), r = t.getBoundingClientRect(), cs = getComputedStyle(t), m = document.getElementById('sk-mark');
  return {retro: document.documentElement.classList.contains('alto-retro'), vis: cs.visibility, top: r.top, bottom: r.bottom, mid: (r.left + r.right) / 2, w: innerWidth,
          txt: t.textContent.trim(), bt: cs.borderTopWidth, bl: cs.borderLeftWidth, mark: !!m && getComputedStyle(m).display !== 'none' && m.getBoundingClientRect().height > 0} }"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    from alto.build import backgrounds_import as bi, pages, retro
    from alto.build.builder import build_timeline, load_brief
    d = tmp_path_factory.mktemp("rtitle")
    for nm in ("outline", "lanes"):
        b, n, c = load_brief(json.loads((ROOT / "samples" / f"{nm}_brief.json").read_text(encoding="utf-8")))
        (d / f"{nm}.html").write_text(build_timeline(b, n, c)[0], encoding="utf-8")
    (d / "h.html").write_text(pages.build_home([]), encoding="utf-8")
    (d / "retro").mkdir()
    n, t = retro.retro_asset()
    (d / "retro" / n).write_text(t, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")
    H = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(d)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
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


def _look(browser, site, page, size, style="retro"):
    pg = browser.new_page(viewport={"width": size[0], "height": size[1]})
    pg.add_init_script("localStorage.setItem('alto-bg-home-v1-style','%s');" % style + "".join(f"localStorage.setItem('alto-hl-{k}-style','{style}');" for k in KEYS))
    pg.goto(f"{site}/{page}.html")
    pg.wait_for_timeout(1500)
    r = pg.evaluate(JS)
    pg.close()
    return r


@pytest.mark.parametrize("size", [(1440, 900), (1000, 760), (390, 844), (844, 390)], ids=["d1440", "d1000", "n390", "s844"])
def test_a_file_page_names_itself_in_the_bar_like_the_homepage(browser, site, size):
    f, h = _look(browser, site, "outline", size), _look(browser, site, "h", size)
    assert f["retro"] and h["retro"]
    assert f["vis"] == "visible" and f["txt"] == "Contracts", f
    assert f["bottom"] <= 48 and abs(f["mid"] - f["w"] / 2) < 2, f          # in the bar, centred
    px = lambda v: float(v[:-2])
    assert px(f["bl"]) >= 1 and (px(f["bt"]) == 0) == (px(h["bt"]) == 0), (f, h)   # the homepage's tab: gold sides, open-topped where Home's is (page zoom may scale the px)
    assert not f["mark"], "the cartouche at the foot is gone"


@pytest.mark.parametrize("size", [(1440, 900), (390, 844)], ids=["d1440", "n390"])
def test_the_horizontal_timeline_keeps_its_name_on_the_crown(browser, site, size):
    r = _look(browser, site, "lanes", size)
    assert r["retro"] and r["vis"] == "hidden" and not r["mark"], r


def test_classic_is_unchanged(browser, site):
    r = _look(browser, site, "outline", (1440, 900), "classic")
    assert not r["retro"] and r["vis"] == "visible"
