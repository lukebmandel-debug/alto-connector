"""A lanes branch taller than the window scrolls far enough that its top card clears the top bar, the title and the chip rows, and its
bottom card the step bar, 20 px each way (Luke 2026-12-02, Civil Procedure's lanes in real Safari, a tall branch at step 20/21: "I can't
scroll any higher, this is a problem because can't fully see the top node"; lanes_nav.py lockBand). A card the keys bring into view
lands as clear of the chip rows (clear_top.py). WebKit, desktop: the phone keeps its own layout and has no such lock."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

SAMPLE = ROOT / "samples" / "lanes_children_brief.json"
N = 14


def _brief():
    d = copy.deepcopy(json.loads(SAMPLE.read_text(encoding="utf-8")))
    d["brief"]["extend"] = True                                     # (as Civil Procedure: Extend on)
    for i in range(N):
        d["nodes"].append({"id": f"warn-x{i}", "act": 0, "tag": "Warning", "title": f"A further condition {i + 1}",
                           "desc": "One more thing the keeper says about the point at night.", "nest": "warning", "when": "1890-06"})
    return d


@pytest.fixture(scope="module")
def page_file(tmp_path_factory):
    f = tmp_path_factory.mktemp("branchroom") / "b.html"
    f.write_text(build_timeline(*load_brief(_brief()))[0], encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


EDGES = """() => { var w=document.getElementById('world'), fam=[...w.querySelectorAll('.node')].filter(function(n){ var id=n.id.slice(5);
    return (id==='warning' || id.indexOf('warn-')===0) && !n.classList.contains('ln-kid-shut') && getComputedStyle(n).display!=='none'; })
    .map(function(n){ return (n.querySelector('.node-card')||n).getBoundingClientRect(); }).filter(function(r){ return r.height>0; });
  var foot=0; ['title-bar','title-text','nav'].forEach(function(id){ var e=document.getElementById(id), r=e && e.getBoundingClientRect(); if(r && r.height && r.bottom<innerHeight/2) foot=Math.max(foot, r.bottom); });
  var nv=document.getElementById('lanes-nav').getBoundingClientRect();
  return {top:Math.min.apply(null, fam.map(function(r){ return r.top; })), bot:Math.max.apply(null, fam.map(function(r){ return r.bottom; })),
    foot:foot, nav:nv.top, st:document.getElementById('canvas').scrollTop, n:fam.length}; }"""


@pytest.mark.parametrize("size", [(1440, 640), (1100, 560)], ids=["w1440", "w1100"])
def test_a_tall_branch_scrolls_clear_of_the_bars_both_ways(browser, page_file, size):
    pg = browser.new_page(viewport={"width": size[0], "height": size[1]})
    pg.goto(page_file.as_uri())
    pg.wait_for_timeout(2600)
    pg.evaluate("window._altoLanesKids.open('warning', true)")
    pg.wait_for_timeout(1500)
    assert pg.evaluate("document.getElementById('canvas').scrollHeight - document.getElementById('canvas').clientHeight") > 200   # taller than the window
    for _ in range(30):
        pg.evaluate("window._altoLanesVy(-300)")
        pg.wait_for_timeout(50)
    pg.wait_for_timeout(1500)
    e = pg.evaluate(EDGES)
    assert e["n"] >= N and e["top"] >= e["foot"] + 12, e          # the top card whole, under the chip rows and the title
    for _ in range(40):
        pg.evaluate("window._altoLanesVy(300)")
        pg.wait_for_timeout(50)
    pg.wait_for_timeout(1500)
    e = pg.evaluate(EDGES)
    assert e["bot"] <= e["nav"] - 12, e                            # the bottom card whole, over the step bar
    pg.close()


def test_the_keys_bring_a_card_in_clear_of_the_chip_rows(browser, page_file):
    pg = browser.new_page(viewport={"width": 1440, "height": 640})
    pg.goto(page_file.as_uri())
    pg.wait_for_timeout(2600)
    pg.evaluate("window._altoLanesKids.open('warning', true)")
    pg.wait_for_timeout(1500)
    pad = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('canvas')).scrollPaddingTop)")
    foot = pg.evaluate("document.getElementById('nav').getBoundingClientRect().bottom")
    assert pad >= foot + 12, (pad, foot)
    assert pg.evaluate("parseFloat(getComputedStyle(document.getElementById('canvas')).scrollPaddingBottom)") >= 60
    pg.close()
