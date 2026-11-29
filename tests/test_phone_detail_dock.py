"""A phone detail page's tiles are one docked row (Luke 2026-11-29: the right-hand toggles are "incorrectly free floating"): upright, MARK and NOTES sit
in the foot row with the pill and FIND, one size, on a band of the page's own ground; the text clears the band; on its side the layout is unchanged."""
import pytest
from phone_detail_h import Rig


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


TILES = """() => { const o = {}; ['search-toggle', 'hl-mode-btn', 'notes-toggle'].forEach(i => { const e = document.getElementById(i); if(!e) return;
    const r = e.getBoundingClientRect(); if(r.width) o[i] = [r.left, r.top, r.right, r.bottom]; });
  const dp = document.getElementById('detail-page'), cs = getComputedStyle(document.documentElement, '::after');
  return {t: o, vw: innerWidth, vh: innerHeight, pad: parseFloat(getComputedStyle(dp).paddingBottom), band: cs.content, bandH: parseFloat(cs.height)}; }"""


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_upright_the_tiles_are_one_row_at_the_foot_on_a_band_the_text_clears(rig, fmt, look):
    r = rig.detail(fmt, "p390", look).evaluate(TILES)
    t = r["t"]
    assert {"hl-mode-btn", "notes-toggle"} <= set(t), r                      # (FIND is the other branch: checked here when it is there)
    for k, (x0, y0, x1, y1) in t.items():
        assert abs((x1 - x0) - 44) < 0.6 and abs((y1 - y0) - 49) < 0.6, (k, t)                  # one size
        assert abs(r["vh"] - y1 - 14) < 1.5, (k, t)                                              # one baseline, 14 pt up
        assert x0 >= 14 - 0.5 and x1 <= r["vw"] - 14 + 0.5, (k, t)
    xs = sorted(t.values())
    for a, b in zip(xs, xs[1:]):
        assert a[2] <= b[0] - 6, (a, b)                                                           # none touching
    assert t["notes-toggle"][2] == pytest.approx(r["vw"] - 14, abs=0.6) and t["hl-mode-btn"][2] < t["notes-toggle"][0]
    assert r["band"] not in ("none", "normal") and r["bandH"] >= 77 and r["pad"] >= r["bandH"], r   # the page's text ends above the band


@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_on_its_side_nothing_changes(rig, fmt):
    r = rig.detail(fmt, "l844", "classic").evaluate(TILES)
    assert r["band"] in ("none", "normal"), r
    assert r["t"]["hl-mode-btn"][0] > r["vw"] - 70 and r["t"]["notes-toggle"][0] > r["vw"] - 70, r     # still the right-hand column


@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_the_band_fades_with_the_tiles_so_no_empty_bar_is_left(rig, fmt):
    pg = rig.detail(fmt, "p390")
    pg.evaluate("document.documentElement.classList.add('pmin-idle')"); pg.wait_for_timeout(900)
    r = pg.evaluate("[+getComputedStyle(document.documentElement, '::after').opacity].concat(['hl-mode-btn','notes-toggle'].map(i => +getComputedStyle(document.getElementById(i)).opacity))")
    assert all(0 < v <= .02 for v in r), r                       # the tiles rest unseen but not hidden (sim1111h), and so does the band
