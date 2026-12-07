"""Lanes (B-1207-ENLDROP, Luke 2026-12-07): "when an event node ... is enlarged, i want the drop down menu for list/outline to come with it".
An enlarged card keeps its two tabs (hide/inside, list/outline): visible, inside the card's box, at its zoom; List and Outline each open
from it; letting the card go puts them back as they were. WebKit, desktop + a 390x844 phone."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from test_lanes_swipe import _serve  # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

TABS = """() => { const n=document.getElementById('node-warning'), c=n.querySelector('.node-card').getBoundingClientRect();
  return {card:[c.left,c.top,c.right,c.bottom], zoom:getComputedStyle(n.querySelector('.node-card')).zoom,
    tabs:[...n.querySelectorAll('.ln-chip,.ln-otag')].map(t => { const r=t.getBoundingClientRect(), s=getComputedStyle(t);
      return {cls:t.className, text:t.textContent, pressed:t.getAttribute('aria-pressed'), shown:s.display!=='none' && s.visibility!=='hidden' && r.width>4 && r.height>4,
              box:[r.left,r.top,r.right,r.bottom], hit:(()=>{ const e=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2); return e===t || t.contains(e); })()}; })}; }"""
FOCUS = "() => window._focusedNodeId"
OUTLINE = "() => window._altoLanesKids.outline('warning')"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("lanes_enlarge_dropdown")
    fx = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text(encoding="utf-8"))
    (d / "fx.html").write_text(build_timeline(*load_brief(fx))[0], encoding="utf-8")
    srv = _serve(d)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:  # pragma: no cover
            pytest.skip(f"WebKit unavailable: {e}")
        yield b
        b.close()


@pytest.fixture(params=[(1440, 900), (390, 844)], ids=["desktop", "phone"])
def page(request, site, browser):
    w, h = request.param
    pg = browser.new_page(viewport={"width": w, "height": h})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{site}/fx.html", wait_until="load")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => window._altoLanesKids.open('warning', true)")
    pg.wait_for_timeout(1200)
    pg._errs = errs
    yield pg
    pg.close()


def _enter(pg):
    pg.evaluate("() => window.enterFocus('warning')")
    pg.wait_for_timeout(1500)
    assert pg.evaluate(FOCUS) == "warning"


def _inside(box, card):
    return box[0] >= card[0] - 1 and box[2] <= card[2] + 1 and box[1] >= card[1] - 1 and box[3] <= card[3] + 1


def test_tabs_ride_with_the_enlarged_card(page):
    _enter(page)
    d = page.evaluate(TABS)
    assert float(d["zoom"]) > 1.2, d
    assert len(d["tabs"]) == 2, d
    for t in d["tabs"]:
        assert t["shown"] and t["hit"], ("visible and reachable (not clipped by the card)", t)
        assert _inside(t["box"], d["card"]), ("inside the enlarged card's box", t, d["card"])
    over = page.evaluate("""() => { const n=document.getElementById('node-warning'), out=[];
      n.querySelectorAll('.ln-chip,.ln-otag').forEach(t => { const a=t.getBoundingClientRect();
        n.querySelectorAll('.node-title,.node-desc,.node-tag,.node-summary,.lanes-when').forEach(e => { const b=e.getBoundingClientRect();
          if(b.width && b.height && a.left<b.right-1 && a.right>b.left+1 && a.top<b.bottom-1 && a.bottom>b.top+1) out.push([t.className, e.className]); }); });
      return out; }""")
    assert not over, ("the tabs never cover the card's text (Luke 2026-11-26)", over)
    assert not page._errs, page._errs


def test_list_and_outline_open_from_the_enlarged_card(page):
    _enter(page)
    assert page.evaluate(OUTLINE) is False
    page.evaluate("() => document.querySelector('#node-warning .ln-otag').click()")
    page.wait_for_timeout(900)
    assert page.evaluate(OUTLINE) is True, "Outline opens from the enlarged card"
    assert page.evaluate(FOCUS) == "warning", "the card stays enlarged"
    otag = next(t for t in page.evaluate(TABS)["tabs"] if "ln-otag" in t["cls"])
    assert otag["shown"] and otag["pressed"] == "true" and "list" in otag["text"], otag
    page.evaluate("() => document.querySelector('#node-warning .ln-otag').click()")
    page.wait_for_timeout(900)
    assert page.evaluate(OUTLINE) is False, "List opens from the enlarged card"
    assert page.evaluate(FOCUS) == "warning"
    assert not page._errs, page._errs


def test_letting_the_card_go_puts_the_tabs_back(page):
    before = page.evaluate(TABS)
    assert all(t["shown"] for t in before["tabs"]), before
    _enter(page)
    page.evaluate("() => window.exitFocus()")
    page.wait_for_timeout(1500)
    assert not page.evaluate(FOCUS), "the card is let go"
    after = page.evaluate(TABS)
    assert [t["text"] for t in after["tabs"]] == [t["text"] for t in before["tabs"]], (before, after)
    for a, b in zip(after["tabs"], before["tabs"]):
        assert a["shown"], a
        ra = [a["box"][0] - after["card"][0], a["box"][1] - after["card"][1]]    # (the view may have panned: compare to the card)
        rb = [b["box"][0] - before["card"][0], b["box"][1] - before["card"][1]]
        assert all(abs(x - y) < 3 for x, y in zip(ra, rb)), ("back where it was on the card", a, b)
    assert not page._errs, page._errs
