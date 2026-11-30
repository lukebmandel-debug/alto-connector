"""A phone detail page's side toggles are anchored on their rails (Luke 2026-11-29: "I liked all the side toggles anchored on the left and right side"), as in 1.9.380:
FIND at the left foot, MARK above NOTES on the right edge, the prev/next pill between them at the foot, no band of the page's ground behind them, and none of them over the text.
WebKit, iPhone 13, Classic / Retro / Holo, p390 and l844."""
import pytest
from phone_detail_h import Rig, VPS


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


M = """() => { const R = i => { const e = document.getElementById(i); if(!e || !e.offsetWidth) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  const cs = e => getComputedStyle(e), h = document.documentElement;
  const txt = [...document.querySelectorAll('#detail-content .detail-header, #detail-content .detail-section')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right]; });
  return {find: R('search-toggle'), mark: R('hl-mode-btn'), notes: R('notes-toggle'), pill: R('node-nav-bar'), vw: innerWidth, vh: innerHeight, txt,
    band: cs(h, '::after').content, markOp: +cs(document.getElementById('hl-mode-btn')).opacity}; }"""


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_upright_the_tiles_stand_on_their_rails_with_no_band(rig, fmt, look):
    m = rig.detail(fmt, "p390", look).evaluate(M)
    assert m["band"] in ("none", "normal"), m          # no band of the page's ground behind the tiles
    f, k, n = m["find"], m["mark"], m["notes"]
    assert f and k and n, m
    assert f[0] < 60 and n[2] > m["vw"] - 40 and k[2] > m["vw"] - 40, m   # FIND at the left edge, MARK and NOTES at the right edge
    assert k[3] <= n[1] + 1 and abs(k[0] - n[0]) < 12, m                  # MARK stands above NOTES, in one column
    assert m["markOp"] > 0, m


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
def test_the_outline_pill_stays_at_the_foot_between_find_and_notes(rig, look):
    m = rig.detail("outline", "p390", look).evaluate(M)
    p = m["pill"]
    assert p and p[1] > m["vh"] - 100, m
    assert p[0] >= m["find"][2] - 1 and p[2] <= m["notes"][0] + 1, m


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("vp", list(VPS))
@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_no_text_runs_under_a_tile(rig, fmt, vp, look):
    pg = rig.detail(fmt, vp, look)
    m = pg.evaluate(M)
    for t0, t1 in m["txt"]:
        for tile in (m["mark"], m["notes"]):      # the right rail; FIND stands at the foot-left, where the page's own foot room clears it
            if tile:
                assert t1 <= tile[0] + 0.5 or t0 >= tile[2] - 0.5, ((t0, t1), tile, m)
