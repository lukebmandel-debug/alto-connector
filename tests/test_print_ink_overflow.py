"""A horizontal timeline's ink-saver print at a set number of sheets never cuts a card off at a sheet's edge, and never sets its type smaller
than the floor (Luke 2026-12-07: "we cannot make text any smaller, but you may shrink the margin between columns a bit more to compensate, but
capped at 75% of current margin"). On 1.9.523 his 4-sheet Civ Pro print, saved as PDF from Safari, lost 12 cards: Safari's paper wrapped some
lines longer than the screen measure had, each sheet was its own box, and what ran over made a column past the sheet's edge. Here the paper's
text is made wider than the screen's (as Safari's is) on a made-up board the size of civ-pro-litigation (297 cards, Extend on). WebKit."""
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
except Exception:                                   # CI has no Playwright
    pw = None

WIDER = "@media print{html.printing.print-ink #alto-ink-host .ink-card{letter-spacing:.035em !important;word-spacing:.12em !important;}}"

# every card a reader can see: inside its sheet's window (a sheet may hold the whole run of cards and show only its own columns)
SEEN = """() => { const L = window._altoInkLast || {}, out = [];
  const tiles = [...document.querySelectorAll('#alto-ink-host .ink-tile')];
  tiles.forEach((t, ti) => { const tr = t.getBoundingClientRect(), w = t.querySelector('.ink-win') || t, wr = w.getBoundingClientRect();
    t.querySelectorAll('.ink-card:not(.ink-unit)').forEach(c => { const r = c.getBoundingClientRect();
      if(r.right <= wr.left + 0.5 || r.left >= wr.right - 0.5 || r.bottom <= wr.top + 0.5 || r.top >= wr.bottom - 0.5) return;   // another sheet's
      out.push({t: ti, id: (c.querySelector('.node-order') || {}).textContent + '|' + ((c.querySelector('.node-title') || {}).textContent || ''),
                cut: r.left < Math.max(tr.left, wr.left) - 0.5 || r.right > Math.min(tr.right, wr.right) + 0.5 || r.bottom > Math.min(tr.bottom, wr.bottom) + 0.5}); }); });
  const d = document.querySelector('#alto-ink-host .ink-card .node-desc');
  return {seen: out, n: NODES.length, tiles: tiles.length, sheets: L.sheets, s: L.s, gapPx: L.gap * L.s, short: L.short || 0, spare: !!L.spare, floor: L.floor || 0,
          descPx: d ? parseFloat(getComputedStyle(d).fontSize) : 0}; }"""


@pytest.fixture(scope="module")
def page():
    if pw is None:
        pytest.skip("no Playwright")
    d = lf.brief()
    s = pm.serve({"l": build_timeline(*load_brief(d))[0]}, {}, {})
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


def _print(pg, n, extra=""):
    pg.evaluate("window._altoInkUnstage()")
    pg.evaluate("document.documentElement.classList.remove('printing','print-ink')")
    pg.emulate_media(media="screen")
    assert pg.evaluate(f"(() => {{ window._altoInkSheets = {n}; return window._altoInkStage(); }})()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    if extra:
        pg.add_style_tag(content=extra)
    pg.emulate_media(media="print")
    pg.evaluate("window.dispatchEvent(new Event('beforeprint'))")             # (as the browser does, once the sheets are laid out for paper)
    return pg.evaluate(SEEN)


def _every_card_once_none_cut(r):
    ids = [c["id"] for c in r["seen"]]
    assert len(ids) == len(set(ids)) == r["n"], (len(ids), len(set(ids)), r["n"])          # every card on the sheets, once
    cut = [c for c in r["seen"] if c["cut"]]
    assert not cut, cut[:5]                                                                     # none cut off at a sheet's edge
    assert r["tiles"] == r["sheets"], r


@pytest.mark.parametrize("n", [3, 4])
def test_paper_that_wraps_longer_than_the_screen_never_cuts_a_card_off_at_a_sheets_edge(page, n):
    r = _print(page, n, WIDER)
    _every_card_once_none_cut(r)
    assert r["sheets"] <= n or r["short"] > 0 or r["spare"], r                                # an extra sheet only when reported as a shortfall


@pytest.mark.parametrize("n", [3, 4])
def test_the_set_sheets_type_never_goes_under_the_floor_and_the_column_gap_is_the_box_gap(page, n):
    r = _print(page, n)
    _every_card_once_none_cut(r)
    assert r["floor"] > 0 and r["s"] >= r["floor"] - 1e-9, r                                    # type no smaller than the floor
    assert abs(r["gapPx"] - 3.5 * r["s"]) < 1e-6, r                                              # the gap between columns is the gap between boxes (Luke 2026-12-07)
    assert r["sheets"] <= n or r["short"] > 0 or r["spare"], r
