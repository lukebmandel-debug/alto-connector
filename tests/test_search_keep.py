"""Search boxes keep the last query (Luke 2026-12-05: "keep the last thing typed there until the user types something else, even if it closes in
between. It should immediately erase what the previous request was once the user starts typing, unless they explicitly click the cursor somewhere in
the text"). Reopened, the box shows the old query selected; a key replaces it, a click inside it places the caret."""
import json
from pathlib import Path

import pytest

from alto.build import search_keep
from alto.build.builder import build_timeline, load_brief
from alto.build.pages import build_home, build_reports

ROOT = Path(__file__).resolve().parent.parent
try:
    from playwright import sync_api as pw
except ImportError:
    pw = None

PHONE = dict(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
DESK = dict(viewport={"width": 1440, "height": 900})
SEL = "() => { const i=document.activeElement; return {v:i.value, s:i.selectionStart, e:i.selectionEnd, id:i.id}; }"


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    d = tmp_path_factory.mktemp("skeep")
    b = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    (d / "t.html").write_text(build_timeline(*load_brief(b))[0], encoding="utf-8")
    (d / "h.html").write_text(build_home([{"name": "Law", "pid": "p", "courses": [
        {"title": "Contracts", "href": "c.html", "sub": "4 units", "courseId": "c", "units": []}]}]), encoding="utf-8")
    return d


def test_every_page_with_a_search_box_carries_the_layer(files):
    t = (files / "t.html").read_text(encoding="utf-8")
    assert t.count("window._altoSearchKeep=1") == 1
    for page in ((files / "h.html").read_text(encoding="utf-8"), build_reports([], "")):
        assert page.count("window._altoSearchKeep=1") == 1
    # copy/paste stays the browser's: the layer only notes Escape, never prevents a key
    js = search_keep.JS
    assert "keydown" in js and "Escape" in js and "metaKey" not in js and "ctrlKey" not in js
    assert js.count("preventDefault") == 1 and "mouseup" in js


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


# where each page opens its search, how it closes, and its results box
CASES = {
    "timeline-desktop": ("t.html", DESK, "#search-glyph", "Escape", "#search-results"),
    "timeline-phone": ("t.html?mobile", PHONE, "#m-search-glyph", "close", "#m-search-results"),
    "home-desktop": ("h.html", DESK, "#search-btn", "Escape", "#search-results"),
    "home-phone": ("h.html", PHONE, "#search-btn", "Escape", "#search-results"),
}


def _open(pg, opener):
    pg.click(opener); pg.wait_for_timeout(300)


def _close(pg, how, opener):
    if how == "Escape":
        pg.keyboard.press("Escape")
    else:
        pg.evaluate("window._mSearchClose()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.activeElement.tagName") != "INPUT"


@pytest.mark.parametrize("case", list(CASES))
def test_reopen_selects_the_last_query_and_a_key_replaces_it_a_click_adds(browser, files, case):
    url, kw, opener, how, results = CASES[case]
    pg = browser.new_page(**kw)
    pg.goto((files / url.split("?")[0]).as_uri() + ("?" + url.split("?")[1] if "?" in url else ""))
    pg.wait_for_timeout(1200)
    _open(pg, opener)
    pg.keyboard.type("contract"); pg.wait_for_timeout(500)
    _close(pg, how, opener)
    # reopened: the query is back, fully selected, with its results
    _open(pg, opener)
    s = pg.evaluate(SEL)
    assert (s["v"], s["s"], s["e"]) == ("contract", 0, 8), s
    pg.wait_for_timeout(400)
    assert pg.evaluate(f"(document.querySelector('{results}')||{{}}).innerHTML||''") != ""
    pg.keyboard.type("x")
    assert pg.evaluate(SEL)["v"] == "x"
    # "x" is now the last query; a click inside the text puts the caret there
    pg.keyboard.press("Backspace"); pg.keyboard.type("torts"); pg.wait_for_timeout(300)
    _close(pg, how, opener)
    _open(pg, opener)
    box = pg.evaluate("(() => { const r=document.activeElement.getBoundingClientRect(); return [r.x, r.y, r.width, r.height]; })()")
    assert pg.evaluate(SEL)["v"] == "torts"
    # a click right after the visible text's start: caret, not a selection
    pg.mouse.click(box[0] + box[2] - 4, box[1] + box[3] / 2); pg.wait_for_timeout(150)
    s = pg.evaluate(SEL)
    assert s["s"] == s["e"], s
    pg.keyboard.press("End"); pg.keyboard.type(" law")
    assert pg.evaluate(SEL)["v"] == "torts law"
    # and it survives a reload of the page (sessionStorage, per page)
    pg.reload(); pg.wait_for_timeout(1200)
    _open(pg, opener)
    assert pg.evaluate(SEL)["v"] == "torts law"
    pg.close()


def test_a_cleared_box_stays_clear(browser, files):
    pg = browser.new_page(**DESK)
    pg.goto((files / "t.html").as_uri()); pg.wait_for_timeout(1200)
    _open(pg, "#search-glyph"); pg.keyboard.type("neg"); pg.wait_for_timeout(200)
    pg.keyboard.press("Meta+a"); pg.keyboard.press("Backspace"); pg.wait_for_timeout(200)
    _close(pg, "Escape", "#search-glyph"); _open(pg, "#search-glyph")
    assert pg.evaluate(SEL)["v"] == ""
    pg.close()


def test_a_palace_page_carries_the_layer():
    import copy
    import importlib.util
    spec = importlib.util.spec_from_file_location("_pc", ROOT / "tests" / "test_palace_chrome.py")
    pc = importlib.util.module_from_spec(spec); spec.loader.exec_module(pc)
    html, _ = build_timeline(*load_brief(copy.deepcopy(pc.bundle())))
    assert html.count("window._altoSearchKeep=1") == 1 and ".pm-q" in html
