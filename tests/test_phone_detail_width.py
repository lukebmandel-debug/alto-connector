"""A phone detail page's reading column: upright, one 50 pt gutter each side, clear of the edge tabs (B-1204-OVERFLOW; it was 20 pt in from the left and stopping short of the right rail (MARK and NOTES stand anchored on the right edge again, Luke
2026-11-29 "I liked all the side toggles anchored on the left and right side"). On its side the column keeps clear of the tiles' columns."""
import pytest
from phone_detail_h import Rig


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


COL = """() => { const o = {}; ['.detail-header', '.detail-section'].forEach(s => { const e = document.querySelector('#detail-content ' + s); if(e){ const r = e.getBoundingClientRect(); o[s] = [r.left, r.right]; } });
  return {c: o, vw: innerWidth}; }"""


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_upright_the_column_has_even_gutters_clear_of_the_edge_tabs(rig, fmt, look):
    r = rig.detail(fmt, "p390", look).evaluate(COL)
    assert r["c"], r
    for k, (x0, x1) in r["c"].items():
        assert abs(x0 - 50) < 1.5, (k, r)                      # 50 pt from the left edge, clear of MAP and FIND (edge tabs, 44 pt)
        assert abs((r["vw"] - x1) - x0) <= 4, (k, r)           # and the same from the right, clear of MENU, MARK and NOTES (B-1204-OVERFLOW: even gutters)


@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_on_its_side_the_column_still_clears_the_tiles(rig, fmt):
    pg = rig.detail(fmt, "l844")
    r = pg.evaluate(COL)
    tiles = pg.evaluate("['search-toggle','hl-mode-btn','notes-toggle'].map(i => document.getElementById(i)).filter(e => e && e.offsetWidth).map(e => e.getBoundingClientRect()).map(b => [b.left, b.right])")
    for k, (x0, x1) in r["c"].items():
        for a, b in tiles:
            assert x1 <= a + 0.5 or x0 >= b - 0.5, (k, (x0, x1), (a, b))
