"""The Picture print, ink-minded (Luke 2026-12-01: "i just tested picture printing option on torts outline, and there is no visible
difference with some of the other options. Picture printing should very closely resemble what appears on screen, just being mindful of
ink, especially for color printing.").

  * the page's own layout, cards, lines, unit colours, chips and glyphs, at a scale that reads (Auto, the default: as few sheets as that
    needs; a whole tall outline on one sheet came out at 7%);
  * on white paper: no wallpaper, no glass slab, every big fill a near-white tint outlined in its colour, small fills (chips) kept,
    no shadow or glow; text too light for paper (dark mode) darkened; nothing hidden;
  * plainly not the Ink-saver: colour stays, the Ink-saver is grey.

Runs in WebKit (the browser Luke prints from); window.print is stubbed, no network.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

pw = pytest.importorskip("playwright.sync_api")
from test_print_standard import _html  # noqa: E402

SUMMARY = """() => { const host = document.getElementById('alto-ink-host'), L = window._altoInkLast || {};
  const rgb = c => { const m = /rgba?\\(([\\d.]+),\\s*([\\d.]+),\\s*([\\d.]+)(?:,\\s*([\\d.]+))?/.exec(c || ''); return m ? [+m[1], +m[2], +m[3], m[4] == null ? 1 : +m[4]] : null; };
  const lum = c => (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255, sat = c => Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]);
  const tile = host.querySelector('.ink-tile'), w = host.querySelector('.ink-world');
  let lightText = [], coloured = 0, bigFills = [], shadows = 0, hiddenTitles = 0;
  w.querySelectorAll('*').forEach(e => { if(e instanceof SVGElement) return; const cs = getComputedStyle(e);
    if(cs.display === 'none' || cs.visibility === 'hidden') return;
    const own = [...e.childNodes].some(n => n.nodeType === 3 && /\\S{2}/.test(n.nodeValue));
    const c = rgb(cs.webkitTextFillColor || cs.color);
    if(own && c && (c[3] < 0.3 || lum(c) > 0.62)) lightText.push(e.className + ':' + cs.color);
    if(c && sat(c) >= 40) coloured++;
    const b = rgb(cs.borderTopColor); if(b && parseFloat(cs.borderTopWidth) > 0 && sat(b) >= 40) coloured++;
    const bg = rgb(cs.backgroundColor);
    if(bg && bg[3] > 0.05 && e.offsetWidth * e.offsetHeight >= 6000 && e.offsetWidth >= 60 && e.offsetHeight >= 40 && lum(bg) < 0.85) bigFills.push(e.className + ':' + cs.backgroundColor);
    if(cs.boxShadow !== 'none' && !/inset/.test(cs.boxShadow)) shadows++;
    if(e.classList.contains('node-title') && (!own || e.getBoundingClientRect().height < 1)) hiddenTitles++; });
  const titles = [...w.querySelectorAll('.node .node-title')].map(e => e.textContent.trim()).filter(Boolean);
  return {L: {light: !!L.light, s: L.s, sheets: L.sheets, orient: L.orient}, tiles: host.querySelectorAll('.ink-tile').length,
          ground: getComputedStyle(tile).backgroundColor + '|' + getComputedStyle(tile).backgroundImage,
          lightText: lightText.slice(0, 5), coloured: coloured, bigFills: bigFills.slice(0, 5), shadows: shadows, hiddenTitles: hiddenTitles,
          titles: titles.length, slab: [...w.querySelectorAll('#glass-slab')].filter(e => getComputedStyle(e).display !== 'none').length}; }"""


@pytest.fixture(scope="module")
def wk():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b
        b.close()


_pages = {}


def _page_file(tmp_path_factory, fmt):
    if fmt not in _pages:
        f = tmp_path_factory.mktemp(f"pic-{fmt}") / "p.html"
        f.write_text(_html(fmt), encoding="utf-8")
        _pages[fmt] = f
    return _pages[fmt]


def _picture(wk, tmp_path_factory, fmt, ps=None, before="", mode="pic"):
    pg = wk.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("window.print = function(){ window.__printed = (window.__printed || 0) + 1; }; try{ localStorage.clear(); }catch(e){}")
    pg.goto(_page_file(tmp_path_factory, fmt).as_uri())
    pg.wait_for_function("document.querySelectorAll('#world .node').length > 0", timeout=20000)
    pg.wait_for_timeout(700)
    if before:
        pg.evaluate(before)
        pg.wait_for_timeout(300)
    live = pg.evaluate("[...document.querySelectorAll('#world .node .node-title')].map(e => e.textContent.trim()).filter(Boolean).length")
    if ps is not None:
        pg.evaluate(f"window._altoPicSheets = {ps}")
    pg.evaluate(f"window.altoPrint('{mode}')")
    pg.wait_for_function("window.__printed > 0", timeout=30000)
    pg.emulate_media(media="print")
    out = pg.evaluate(SUMMARY) if mode == "pic" else pg.evaluate(
        "() => { const h = document.getElementById('alto-ink-host'); let col = 0; h.querySelectorAll('*').forEach(e => { const m = /rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/.exec(getComputedStyle(e).color); if(m && Math.max(m[1], m[2], m[3]) - Math.min(m[1], m[2], m[3]) >= 40) col++; }); return {coloured: col}; }")
    pg.close()
    assert [e for e in errs if "access control" not in e and "ResizeObserver" not in e] == []
    out["live"] = live
    return out


@pytest.mark.parametrize("fmt", ["timeline", "outline", "lanes"])
def test_the_picture_is_the_page_on_white_paper_in_its_own_colours(wk, tmp_path_factory, fmt):
    o = _picture(wk, tmp_path_factory, fmt)
    assert o["L"]["light"], o
    assert o["ground"].startswith("rgb(255, 255, 255)|none"), o["ground"]           # white paper, not the wallpaper
    assert o["bigFills"] == [], o["bigFills"]                                         # big fills are near-white tints
    assert o["coloured"] >= 5, o                                                      # the colour accents stay
    assert o["shadows"] == 0 and o["slab"] == 0, o
    assert o["titles"] >= o["live"] and o["hiddenTitles"] == 0, o                     # nothing hidden
    assert o["lightText"] == [], o["lightText"]


@pytest.mark.parametrize("fmt", ["outline", "timeline"])
def test_a_dark_page_prints_dark_text_on_white(wk, tmp_path_factory, fmt):
    o = _picture(wk, tmp_path_factory, fmt, before="document.documentElement.classList.add('dark')")
    assert o["ground"].startswith("rgb(255, 255, 255)|none") and o["bigFills"] == [], o
    assert o["lightText"] == [], o["lightText"]                                       # every word reads on paper
    assert o["coloured"] >= 5 and o["titles"] >= o["live"] and o["hiddenTitles"] == 0, o


def test_the_picture_is_plainly_not_the_ink_saver(wk, tmp_path_factory):
    pic = _picture(wk, tmp_path_factory, "outline")
    ink = _picture(wk, tmp_path_factory, "outline", mode="ink")
    assert pic["coloured"] >= 5 and ink["coloured"] == 0, (pic["coloured"], ink["coloured"])


def test_auto_is_the_default_and_reads(wk, tmp_path_factory):
    o = _picture(wk, tmp_path_factory, "outline")                                     # nothing chosen: Auto
    assert o["L"]["s"] >= 0.5 - 1e-9 and o["tiles"] == o["L"]["sheets"], o
    one = _picture(wk, tmp_path_factory, "outline", ps=1)                             # 1 is still the whole picture on one sheet
    assert one["L"]["sheets"] == 1


def test_the_auto_plan_reads_and_uses_as_few_sheets_as_it_can(wk):
    from alto.build import print_views as pv
    pg = wk.new_page()
    pg.set_content("<html><body></body></html>")
    js = pv.print_views().split('<script id="alto-print-views-js">', 1)[1].split("</script>", 1)[0]
    pg.evaluate(js)
    small = pg.evaluate("window._altoPicPlan(900, 500, [[0, 900]], [[0, 500]], 0)")
    assert small["sheets"] == 1 and small["fill"] >= 0.99                             # a picture that reads on one sheet is one sheet
    items = [[i * 300, i * 300 + 250] for i in range(50)]
    tall = pg.evaluate("window._altoPicPlan(1400, 15000, [[0, 1400]], %s, 0)" % json.dumps(items))
    assert tall["s"] >= 0.5 and 1 < tall["sheets"] <= 40, tall                      # readable, cut down the page
    assert all(not (b[0] < c[0] < b[1]) for c in tall["rows"][1:] for b in items)     # never through a card
    one = pg.evaluate("window._altoPicPlan(1400, 15000, [[0, 1400]], %s, 1)" % json.dumps(items))
    assert one["sheets"] == 1 and one["s"] < 0.1                                      # what Luke got before: a sliver
    pg.close()
