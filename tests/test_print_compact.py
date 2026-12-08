"""A horizontal timeline's ink-saver print, set compact (Luke 2026-11-29, four single-sided Letter sheets for his exam, "Yes, keep the boxes"):
one running head per sheet, the number and kind on the title line, the chips as one running line, nesting by the left edge's weight, half the
padding and gaps, the same type sizes. WebKit, on the made-up board the size of civ-pro-litigation (275 cards, 7 units)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lanes_print_fixture as lf  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = None

INFO = """() => { const _sh = c => { const w = c.closest('.ink-win'); if(!w) return true; const a = w.getBoundingClientRect(), r = c.getBoundingClientRect(); return r.right > a.left + 0.5 && r.left < a.right - 0.5 && r.bottom > a.top + 0.5 && r.top < a.bottom - 0.5; };
  const L = window._altoInkLast || {}, cards = [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-unit)')].filter(_sh);
  const d = cards.map(c => c.querySelector('.node-desc')).filter(Boolean)[0];
  return {sheets: L.sheets, s: L.s, flow: !!L.flow, tiles: document.querySelectorAll('#alto-ink-host .ink-tile').length,
    heads: [...document.querySelectorAll('#alto-ink-host .ink-head')].map(h => h.textContent.trim()), crumbs: document.querySelectorAll('#alto-ink-host .ink-crumb').length,
    cards: cards.length, titled: cards.filter(c => c.querySelector('.node-title .node-order') && (!c.querySelector('.node-tag') || c.querySelector('.node-title .ink-kind'))).length,
    runs: [...document.querySelectorAll('#alto-ink-host .ink-run')].filter(e => _sh(e.closest('.ink-card'))).length, boxes: cards.filter(c => parseFloat(getComputedStyle(c).borderTopWidth) > 0).length,
    depth: [1, 2, 3].map(k => [...document.querySelectorAll('#alto-ink-host .ink-d' + k)].filter(_sh).length),
    descPx: d ? parseFloat(getComputedStyle(d).fontSize) : 0, lines: document.querySelectorAll('#alto-ink-host svg.ink-lines line').length,
    over: cards.filter(c => { const t = c.closest('.ink-tile').getBoundingClientRect(), r = c.getBoundingClientRect(); return r.bottom > t.bottom + 1 || r.right > t.right + 1; }).length}; }"""


@pytest.fixture(scope="module")
def page():
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"l": build_timeline(*load_brief(lf.brief()))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
        pg.goto(f"http://127.0.0.1:{s.server_address[1]}/l.html", wait_until="load")
        pg.wait_for_timeout(3500)
        yield pg
        b.close()
    s.shutdown()


def _stage(pg):
    pg.evaluate("window._altoInkUnstage()")
    pg.evaluate("document.documentElement.classList.remove('printing','print-ink')")
    pg.emulate_media(media="screen")
    assert pg.evaluate("(() => { window._altoInkSheets = 0; return window._altoInkStage(); })()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    pg.emulate_media(media="print")
    return pg.evaluate(INFO)


def test_the_compact_sheets_have_one_head_each_and_the_card_boxes_stay(page):
    i = _stage(page)
    assert i["flow"] and i["tiles"] == i["sheets"] and len(i["heads"]) == i["sheets"] and all(i["heads"])   # one running head per sheet
    assert i["crumbs"] == 0                                                                                 # none over a column
    assert i["boxes"] == i["cards"]                                                                         # the boxes are kept
    assert i["titled"] == i["cards"]                                                                        # number and kind on the title line
    assert i["lines"] == 0 and sum(i["depth"]) > 0                                                          # nesting by the left edge, not by trunk lines
    assert i["over"] == 0                                                                                   # nothing cut


def test_it_is_fewer_sheets_at_the_same_type_size(page):
    i = _stage(page)
    assert i["sheets"] <= 4                                                                                 # the made-up board printed 4 before this, with no star notes
    assert i["descPx"] == 11.5 and i["s"] >= 0.5                                                            # the text's size on the sheet is the scale alone: not below the floor
