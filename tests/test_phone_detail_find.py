"""A phone detail page has FIND (the page's own search) in every format: the horizontal timeline is seen whole (html.phone-whole, no .mobile),
and its FIND tile was never built (Luke 2026-11-29: "no search page in detail pages is available"). WebKit, iPhone 13."""
import pytest
from phone_detail_h import Rig, VPS


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("vp", list(VPS))
@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_find_is_on_the_detail_page_in_the_corner_and_opens_a_working_search(rig, fmt, vp, look):
    pg = rig.detail(fmt, vp, look)
    r = pg.evaluate("""() => { const e = document.getElementById('search-toggle'); if(!e) return null; const b = e.getBoundingClientRect(), c = getComputedStyle(e);
        return {x: b.left, y: b.top, w: b.width, h: b.height, d: c.display, vw: innerWidth, vh: innerHeight}; }""")
    assert r and r["d"] != "none" and r["w"] > 0, r
    assert -0.5 <= r["x"] <= 0.5 + r.get("sl", 0) and r["y"] + r["h"] <= r["vh"] - 13, r                                  # at the left foot, an edge tab flush to the side (B-1204-OVERFLOW)
    pg.evaluate("document.getElementById('search-toggle').click()"); pg.wait_for_timeout(500)
    assert pg.evaluate("document.getElementById('msp').classList.contains('open')")
    word = pg.evaluate("(document.querySelector('#detail-content .detail-name, #detail-content h1, #detail-content h2')||document.querySelector('#detail-content')).textContent.trim().split(/\\s+/).filter(w => w.length > 3)[0]")
    pg.fill("#msp-input", word); pg.wait_for_timeout(700)
    assert pg.evaluate("document.querySelectorAll('#msp-results .search-result').length") >= 1, word
