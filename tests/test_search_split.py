"""One search result per card (Luke 2026-11-29: "not duplicate detail page and node entries ... a split button that lets you go to that entry's node or
detail page"): a card with a detail page is one row with two halves, the map half and the page half; a card with one of them is a plain row."""
import json
from pathlib import Path

import pytest

from alto.build.builder import build_timeline, load_brief

ROOT = Path(__file__).resolve().parent.parent
try:
    from playwright import sync_api as pw
except ImportError:
    pw = None

IDS = """() => { const S=window._altoSearch, ix=S.build(); const pages={}, cards={};
  ix.forEach(r=>{ if(r.target==='page'&&r.type==='node') pages[r.id]=r; if(r.target==='node') cards[r.id]=r; });
  const both=Object.keys(pages).filter(i=>cards[i]), only=Object.keys(cards).filter(i=>!pages[i]);
  return {both:both.map(i=>cards[i].title), only:only.map(i=>cards[i].title)}; }"""
ROWS = """() => [...document.querySelectorAll('#search-results .sr-split, #search-results > .search-result, #search-results > .search-empty, #m-search-results .sr-split, #m-search-results > .search-result')]
  .map(e=>({split:e.classList.contains('sr-split'), t:(e.querySelector('.sr-title')||e).textContent.trim(), alt:!!e.querySelector('.sr-alt'),
            altH:e.querySelector('.sr-alt')?e.querySelector('.sr-alt').getBoundingClientRect().height:0, altL:e.querySelector('.sr-alt')?e.querySelector('.sr-alt').textContent.trim():'',
            go:(e.querySelector('.sr-go')||{}).textContent||'', kind:(e.querySelector('.sr-kind')||{}).textContent||''}))"""


@pytest.fixture(scope="module")
def page_file(tmp_path_factory):
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    f = tmp_path_factory.mktemp("srsplit") / "t.html"
    f.write_text(build_timeline(*load_brief(d))[0], encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("no Playwright")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b
        b.close()


def _open(browser, f, big, phone=False):
    kw = dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True) if phone else dict(viewport={"width": 1440, "height": 900})
    pg = browser.new_page(**kw)
    pg.goto(f.as_uri() + ("?mobile" if phone else ""))
    pg.evaluate(f"localStorage.setItem('alto-search-big','{1 if big else 0}')")
    pg.reload(); pg.wait_for_timeout(1000)
    return pg


def _type(pg, q, phone):
    if phone:
        pg.click("#m-search-btn, #m-search .m-search-glyph, #m-search")
    else:
        pg.click("#search-glyph")
    pg.wait_for_timeout(250)
    pg.keyboard.type(q); pg.wait_for_timeout(500)


@pytest.mark.parametrize("big", [False, True], ids=["compact", "expanded"])
def test_a_card_with_a_page_is_one_split_row_and_each_half_goes_its_own_way(browser, page_file, big):
    pg = _open(browser, page_file, big)
    ids = pg.evaluate(IDS)
    assert ids["both"]
    title = ids["both"][0]
    _type(pg, title, False)
    rows = [r for r in pg.evaluate(ROWS) if r["t"].lower().endswith(title.lower())]
    sp = [r for r in rows if r["split"]]
    assert len(sp) == 1 and sp[0]["alt"] and not [r for r in rows if r["kind"] == "Details"]   # one result for the card, not a card and a page
    assert {sp[0]["altL"], sp[0]["go"].strip()} == {"On the map", "Detail page"}
    assert pg.evaluate("document.querySelectorAll('#search-results .sr-split mark, #search-results .sr-title mark').length") >= 1 if big else True
    pg.click("#search-results .sr-split .sr-alt"); pg.wait_for_timeout(900)    # the side half
    side_opened_page = pg.evaluate("document.getElementById('detail-page').classList.contains('visible')")
    side_focused = bool(pg.evaluate("window._focusedNodeId"))
    assert side_opened_page != side_focused                                    # exactly one of the two places
    pg.close()


def test_arrows_enter_and_the_side_half(browser, page_file):
    pg = _open(browser, page_file, True)
    title = pg.evaluate(IDS)["both"][0]
    _type(pg, title, False)
    for _ in range(8):                                                         # down to the split row
        pg.keyboard.press("ArrowDown")
        if pg.evaluate("!!document.querySelector('#search-results .sr-split .search-result:not(.sr-alt).sx-active')"):
            break
    assert pg.evaluate("!!document.querySelector('#search-results .sr-split .search-result:not(.sr-alt).sx-active')")
    pg.keyboard.press("ArrowRight")
    assert pg.evaluate("document.querySelector('#search-results .sr-alt').classList.contains('sx-active')")
    pg.keyboard.press("ArrowLeft")
    assert not pg.evaluate("document.querySelector('#search-results .sr-alt').classList.contains('sx-active')")
    pg.keyboard.press("ArrowRight"); pg.keyboard.press("Enter"); pg.wait_for_timeout(900)
    first_default = pg.evaluate("document.getElementById('detail-page').classList.contains('visible')")
    assert first_default or pg.evaluate("!!window._focusedNodeId")
    pg.close()


def test_a_card_without_a_page_is_a_plain_row(browser, page_file):
    pg = _open(browser, page_file, False)
    ids = pg.evaluate(IDS)
    if not ids["only"]:
        pytest.skip("every card of the sample has a page")
    _type(pg, ids["only"][0], False)
    rows = [r for r in pg.evaluate(ROWS) if r["t"].lower().endswith(ids["only"][0].lower())]
    assert rows and not rows[0]["split"] and not rows[0]["alt"]
    pg.close()
