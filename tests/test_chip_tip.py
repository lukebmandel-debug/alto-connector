"""Chip hover summaries (Luke 2026-12-01): opt-in per page, the one-line summary under the chip's name in the card's hover label."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto import mcp_server as M  # noqa: E402
from alto.build import palace_assets  # noqa: E402
from test_set_chip_labels import tid, _brief  # noqa: E402,F401
from test_subtree import _build, _both_kinds  # noqa: E402

SUM = "Advert with a deposit was an offer; using the smoke ball as directed accepted it, no notice needed."
FAKE = ("window.AltoCloud={enabled:true,known:true,user:{uid:'u1'},getEdits:function(){return Promise.resolve(null);},putEdits:function(t,d){return Promise.resolve();},"
        "watchEdits:function(){return function(){};}};")


def test_the_tool_switches_it_and_leaves_it_when_not_asked(tid):
    r = M.set_chip_summaries(tid, {"erie": "State law governs."})
    assert r["on_hover"] is False and "chip_tip_summaries" not in _brief(tid)
    r = M.set_chip_summaries(tid, {}, on_hover=True)
    assert r["on_hover"] is True and _brief(tid)["chip_tip_summaries"] is True
    assert M.set_chip_summaries(tid, {"erie": "x"})["on_hover"] is True
    assert M.set_chip_summaries(tid, {}, on_hover=False)["on_hover"] is False and "chip_tip_summaries" not in _brief(tid)


def _page(on, summary=SUM):
    d = _both_kinds()
    for v in d["brief"]["axes"][0]["values"]:
        if summary and v["id"] == "carbolic":
            v["summary"] = summary
    if on:
        d["brief"]["chip_tip_summaries"] = True
    return _build(d)[0]


def test_only_a_page_with_summaries_carries_it_and_it_is_off_by_default():
    assert "alto-chiptip" not in _page(False, "")
    assert "_ALTO_CHIPTIP=0;" in _page(False) and "_ALTO_CHIPTIP=1;" in _page(True)


sync_api = pytest.importorskip("playwright.sync_api")


def _serve(r, html):
    path = r.request.url.split("alto.test", 1)[1]
    if path.endswith("/t.html"):
        return r.fulfill(body=html, content_type="text/html")
    hit = palace_assets.find(path)             # the hosted style scripts (/retro/, /holo/)
    return r.fulfill(body=hit[1], content_type="text/javascript") if hit else r.abort()


def _open(p, tmp_path, html, **kw):
    b = p.webkit.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, **kw)
    ctx.add_init_script(FAKE)
    pg = ctx.new_page()
    pg.route("https://alto.test/**", lambda r: _serve(r, html))
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto("https://alto.test/t.html")
    pg.wait_for_timeout(1500)
    return b, pg, errs


def _hover(pg):
    chip = pg.locator(".node-card .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)[title*='Carbolic'], "
                      ".node-card .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)[data-tip*='Carbolic']").first
    chip.scroll_into_view_if_needed()
    chip.hover()
    pg.wait_for_timeout(700)
    chip.hover()                    # the card grows under the pointer: go to where the chip now is
    pg.wait_for_timeout(1000)
    return chip


TIP = """c => { var t=c.closest('.node-footer').querySelector(':scope > .chip-tip'); if(!t) return null;
  var r=t.getBoundingClientRect(), a=c.getBoundingClientRect(), s=t.querySelector('.alto-sum-t');
  return {text:t.textContent, sum:s?s.textContent:'', op:+getComputedStyle(t).opacity, w:r.width, l:r.left, r:r.right, top:r.top,
          above:r.bottom<=a.top+1}; }"""


@pytest.mark.parametrize("on", [True, False])
def test_hovering_a_chip(tmp_path, on):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(on))
        card = pg.locator(".node-card").first
        before = card.evaluate("c => [c.offsetWidth, c.offsetHeight]")
        chip = _hover(pg)
        t = chip.evaluate(TIP)
        if on:
            assert t["sum"] == SUM and "Carbolic" in t["text"] and t["op"] == 1 and t["above"], t
            assert 0 <= t["l"] and t["r"] <= 1440 and t["w"] < 320, t
        else:
            assert not t or not t["sum"], t
        assert card.evaluate("c => [c.offsetWidth, c.offsetHeight]") == before
        assert not errs, errs
        b.close()


def test_the_owner_switches_it_in_the_edit_bar(tmp_path):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(False))
        pg.evaluate("window._altoManual.enter()")
        pg.wait_for_timeout(800)
        btn = pg.locator("#alto-edit-exit .ee-tip")
        assert btn.is_visible() and btn.get_attribute("aria-pressed") == "false"
        btn.click()
        assert pg.evaluate("window._ALTO_CHIPTIP") == 1 and btn.get_attribute("aria-pressed") == "true"
        assert "pg|chiptip" in str(pg.evaluate("window._altoManual.ops()"))
        pg.evaluate("window._altoManual.undo()")
        assert pg.evaluate("window._ALTO_CHIPTIP") == 0
        assert not errs, errs
        b.close()
