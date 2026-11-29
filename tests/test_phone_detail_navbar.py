"""A phone detail page's prev/next names never disappear (Luke 2026-11-29: "the top nav bar for prev/next disappears incorrectly, leaving a void space"):
the page was fading the strip to nothing once the reading went quiet (a 44 pt tinted band with no names on the horizontal timeline, the pill on an outline), and
it must also come back after a panel closes. WebKit, iPhone 13."""
import pytest
from phone_detail_h import Rig, VPS


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


BAR = """() => { const b = document.getElementById('node-nav-bar'), r = b.getBoundingClientRect(), c = getComputedStyle(b);
  return {op: +c.opacity, vis: c.visibility, disp: c.display, h: r.height, w: r.width, txt: b.textContent.replace(/\\s+/g, ' ').trim()}; }"""


def _ok(b):
    assert b["op"] == 1 and b["vis"] == "visible" and b["disp"] != "none" and b["h"] >= 40 and b["w"] > 150 and len(b["txt"]) > 3, b


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("vp", list(VPS))
@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_the_names_stay_when_the_page_has_been_read_a_while_and_after_scrolling(rig, fmt, vp, look):
    pg = rig.detail(fmt, vp, look)
    _ok(pg.evaluate(BAR))
    pg.evaluate("document.documentElement.classList.add('pmin-idle')"); pg.evaluate("(()=>{const d=document.getElementById('detail-page'); d.scrollTop=300; d.dispatchEvent(new Event('scroll'))})()")
    pg.wait_for_timeout(1500)
    _ok(pg.evaluate(BAR))


@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_the_names_come_back_after_search_and_notes_close(rig, fmt):
    pg = rig.detail(fmt, "p390")
    pg.evaluate("document.getElementById('search-toggle') && document.getElementById('search-toggle').click()"); pg.wait_for_timeout(400)
    pg.evaluate("document.getElementById('msp-close') && document.getElementById('msp-close').click()"); pg.wait_for_timeout(600)
    _ok(pg.evaluate(BAR))
    pg.evaluate("toggleNotes()"); pg.wait_for_timeout(500); pg.evaluate("toggleNotes()"); pg.wait_for_timeout(700)
    _ok(pg.evaluate(BAR))
