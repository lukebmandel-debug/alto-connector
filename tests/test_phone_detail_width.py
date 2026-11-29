"""A phone detail page's reading column is wide (Luke 2026-11-29: "don't have mobile detail page text be so constrained, it can be a bit more wide"): upright, 20 pt
in from each edge in every format and look (the outline left 58 pt unused at the right for tiles that now stand in the foot row; the horizontal timeline was seen with a
desktop's 64 pt margins). On its side the column keeps clear of the tiles' columns."""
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
def test_upright_the_column_runs_20pt_in_from_each_edge(rig, fmt, look):
    r = rig.detail(fmt, "p390", look).evaluate(COL)
    assert r["c"], r
    for k, (x0, x1) in r["c"].items():
        assert abs(x0 - 20) < 1.5 and abs(r["vw"] - 20 - x1) < 1.5, (k, r)


@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_on_its_side_the_column_still_clears_the_tiles(rig, fmt):
    pg = rig.detail(fmt, "l844")
    r = pg.evaluate(COL)
    tiles = pg.evaluate("['search-toggle','hl-mode-btn','notes-toggle'].map(i => document.getElementById(i)).filter(e => e && e.offsetWidth).map(e => e.getBoundingClientRect()).map(b => [b.left, b.right])")
    for k, (x0, x1) in r["c"].items():
        for a, b in tiles:
            assert x1 <= a + 0.5 or x0 >= b - 0.5, (k, (x0, x1), (a, b))
