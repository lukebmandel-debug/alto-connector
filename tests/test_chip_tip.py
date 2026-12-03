"""Chip hover summaries (Luke 2026-12-01): opt-in per page, the one-line summary under the chip's name in the card's hover label."""
import os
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


TIP = """c => { var t=document.getElementById('alto-lbl-tip'); if(!t || t.style.display!=='block') return null;
  var r=t.getBoundingClientRect(), a=c.getBoundingClientRect(), s=t.querySelector('.alto-sum-t');
  return {text:t.textContent, sum:s?s.textContent:'', n:document.querySelectorAll('#alto-lbl-tip').length, pe:getComputedStyle(t).pointerEvents,
          w:r.width, l:r.left, r:r.right, top:r.top, b:r.bottom, above:r.bottom<=a.top+1}; }"""
SHOWN = "() => { var t=document.getElementById('alto-lbl-tip'); return !!t && t.style.display==='block'; }"


@pytest.mark.parametrize("on", [True, False])
def test_hovering_a_chip(tmp_path, on):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(on))
        card = pg.locator(".node-card").first
        before = card.evaluate("c => [c.offsetWidth, c.offsetHeight]")
        chip = _hover(pg)
        t = chip.evaluate(TIP)
        if on:
            assert t["sum"] == SUM and "Carbolic" in t["text"] and t["above"] and t["n"] == 1 and t["pe"] == "none", t
            assert 0 <= t["l"] and t["r"] <= 1440 and t["w"] < 320, t
        else:
            assert not t, t
        assert card.evaluate("c => [c.offsetWidth, c.offsetHeight]") == before
        assert not errs, errs
        b.close()


@pytest.mark.parametrize("how", ["leave", "escape", "click", "wheel", "moved"])
def test_it_closes(tmp_path, how):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(True))
        chip = _hover(pg)
        assert pg.evaluate(SHOWN)
        if how == "leave":
            pg.mouse.move(5, 450)
        elif how == "escape":
            pg.keyboard.press("Escape")
        elif how == "click":
            pg.mouse.click(5, 450)
        elif how == "wheel":
            pg.mouse.wheel(0, 200)
        else:                                      # the view moves under a still pointer: no mouse event at all
            chip.evaluate("c => c.closest('.node').style.marginLeft='400px'")
        pg.wait_for_timeout(500)
        assert not pg.evaluate(SHOWN)
        assert not errs, errs
        b.close()


def test_on_a_touch_screen_the_first_tap_shows_and_a_tap_away_closes(tmp_path):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(True), has_touch=True)
        chip = pg.locator(".node-card .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)[title*='Carbolic']").first
        chip.scroll_into_view_if_needed()
        pg.wait_for_timeout(500)
        chip.tap()
        pg.wait_for_timeout(600)
        assert pg.evaluate(SHOWN) and not pg.evaluate("!!document.querySelector('#detail-page.visible')")
        pg.touchscreen.tap(5, 450)
        pg.wait_for_timeout(400)
        assert not pg.evaluate(SHOWN)
        assert not errs, errs
        b.close()


def test_a_badged_chip_shows_its_summary_with_the_legend_below_in_one_popup(tmp_path):
    d = _both_kinds()
    v = next(v for v in d["brief"]["axes"][0]["values"] if v["id"] == "carbolic")
    v["summary"], v["labels"] = SUM, ["R"]
    d["brief"]["chip_legend"] = [{"label": "R", "meaning": "states the rule"}]
    d["brief"]["chip_tip_summaries"] = True
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _build(d)[0])
        chip = pg.locator(".node-card .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)[data-tn*='Carbolic']").first
        chip.scroll_into_view_if_needed()
        for _ in range(2):
            chip.hover()
            pg.wait_for_timeout(900)
        text = chip.evaluate(TIP)["text"]
        assert text.index(SUM) < text.index("states the rule"), text
        assert not errs, errs
        b.close()


def _system_page():
    import copy
    from test_solar_draw import solar_doc, SMALL
    from alto.build.builder import build_timeline, load_brief
    d = copy.deepcopy(solar_doc(SMALL, "orbit", (), None))
    d["brief"]["axes"] = [{"label": "Provisions", "singular": "Provision", "values": [
        {"id": "rst-3", "name": "\u00a7 3 Agreement", "summary": SUM}, {"id": "rst-4", "name": "\u00a7 4 Promise", "summary": SUM}]}]
    d["brief"]["chip_tip_summaries"] = True
    for n in d["nodes"]:
        n["axis1_values"] = ["rst-3", "rst-4"]
    return build_timeline(*load_brief(d))[0]


@pytest.mark.parametrize("style", ["classic", "retro"])
def test_in_a_system_the_popup_is_at_the_chip_and_on_screen(tmp_path, style):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _system_page())
        pg.evaluate("s => window._altoStyle && window._altoStyle.set(s)", style)
        pg.wait_for_timeout(1500)
        first = "node-u1-p1"
        pg.mouse.move(2, 890)
        pg.evaluate("window.enterFocus('u1-p1')")
        pg.wait_for_timeout(3500)
        chip = pg.locator("#" + first + " .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)").first
        chip.hover()
        pg.wait_for_timeout(900)
        chip.hover()
        pg.wait_for_timeout(900)
        pg.screenshot(path=str(tmp_path / f"system-{style}.png"))
        t = chip.evaluate(TIP)
        g = chip.evaluate(GAP)
        assert g and 4 <= g["gap"] <= 12 and g["cls"] in ("up", "dn"), g
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        assert not pg.evaluate(SHOWN)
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


def test_an_element_chip_shows_its_summary_too(tmp_path, tid):
    r = M.set_entities(tid, [{"id": "intent", "name": "Intent"}])
    assert not r.get("error"), r
    assert not M.set_chip_summaries(tid, {"intent": SUM}, on_hover=True).get("error")
    d = _both_kinds()
    d["brief"]["entities"] = [{"id": "intent", "name": "Intent", "summary": SUM}]
    d["brief"]["chip_tip_summaries"] = True
    for n in d["nodes"]:
        n["entity_ids"] = ["intent"]
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _build(d)[0])
        chip = pg.locator(".node-card .node-footer .csym-btn").first
        chip.scroll_into_view_if_needed()
        for _ in range(2):
            chip.hover()
            pg.wait_for_timeout(900)
        assert chip.evaluate(TIP)["sum"] == SUM
        assert not errs, errs
        b.close()


GAP = """c => { var t=document.getElementById('alto-lbl-tip'); if(!t || t.style.display!=='block') return null;
  var r=t.getBoundingClientRect(), a=c.getBoundingClientRect();
  return {gap: r.bottom<=a.top ? a.top-r.bottom : r.top-a.bottom, off: Math.abs((r.left+r.right)/2-(a.left+a.right)/2), cls:t.className,
          inside: r.left>=0 && r.right<=innerWidth && r.top>=0 && r.bottom<=innerHeight, text:t.textContent}; }"""


@pytest.mark.parametrize("style", ["classic", "retro"])
def test_on_a_detail_page_the_card_is_at_the_chip_with_the_summary_above_the_key(tmp_path, style):
    d = _both_kinds()
    for v in d["brief"]["axes"][0]["values"]:
        v["summary"], v["labels"] = SUM, ["R"]
    d["brief"]["chip_legend"] = [{"label": "R", "meaning": "states the rule"}]
    d["brief"]["chip_tip_summaries"] = True
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _build(d)[0])
        pg.set_viewport_size({"width": 1280, "height": 520})
        pg.evaluate("s => window._altoStyle && window._altoStyle.set(s)", style)
        nid = pg.evaluate("NODES.find(n => (n.envs||[]).length).id")
        pg.evaluate("id => showDetail('node', id)", nid)
        pg.wait_for_timeout(1500)
        chip = pg.locator("#detail-page [onclick*=\"showDetail('env'\"]").last
        for scrolled in (False, True):
            if scrolled:
                pg.mouse.move(2, 500)
                pg.evaluate("document.querySelectorAll('#detail-page, #detail-page *').forEach(e => { e.scrollTop += 60; })")
            chip.scroll_into_view_if_needed()
            pg.wait_for_timeout(500)
            chip.hover()
            pg.wait_for_timeout(700)
            t = chip.evaluate(GAP)
            assert t and 4 <= t["gap"] <= 12 and t["inside"] and t["cls"] in ("up", "dn"), (scrolled, t)
            assert t["text"].index(SUM) < t["text"].index("states the rule"), t
            pg.screenshot(path=str(tmp_path / f"detail-{style}-{int(scrolled)}.png"))
        assert not errs, errs
        b.close()


def test_the_card_is_ten_percent_bigger_than_the_label_bubble_was(tmp_path):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(True))
        chip = _hover(pg)
        t = chip.evaluate(GAP)
        assert t and t["inside"] and 4 <= t["gap"] <= 12, t
        css = pg.evaluate("(()=>{var s=getComputedStyle(document.getElementById('alto-lbl-tip'));return [s.fontSize,s.maxWidth,s.paddingLeft]})()")
        assert css[0] == "13.2px" and css[2] == "11px", css
        pg.screenshot(path=str(tmp_path / "card.png"))
        assert not errs, errs
        b.close()


def _paged(summary=""):
    d = _both_kinds()
    for v in d["brief"]["axes"][0]["values"]:
        if v["id"] == "carbolic":
            v["cite"] = {"p": "412"}
            if summary:
                v["summary"] = summary
    return _build(d)[0]


@pytest.mark.parametrize("look", ["desk", "dark", "retro", "holo", "touch"])
def test_a_chip_with_a_casebook_page_shows_it_on_the_ordinary_popup(tmp_path, look):
    html = _paged()                                     # no summaries, no labels, no Exam: the page alone gets the popup
    assert '_ALTO_CHIPPG={"env:carbolic":"412"}' in html and "_ALTO_CHIPPG=" not in _page(False, "")
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, html, **({"has_touch": True} if look == "touch" else {}))
        if look in ("retro", "holo"):               # the style's class on the page, as its hosted script sets it
            pg.evaluate("l => document.documentElement.classList.add('alto-' + l)", look)
        if look == "dark":
            pg.evaluate("document.documentElement.classList.add('dark')")
        if look == "touch":
            chip = pg.locator(".node-card .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)[title*='Carbolic'], "
                              ".node-card .node-footer :is(.csym-btn,.esym-btn,.tsym-btn)[data-tip*='Carbolic']").first
            chip.scroll_into_view_if_needed()
            pg.wait_for_timeout(500)
            chip.tap()
            pg.wait_for_timeout(700)
            assert not pg.evaluate("!!document.querySelector('#detail-page.visible')")     # the first tap shows, it does not open
        else:
            chip = _hover(pg)
        t = chip.evaluate(TIP)
        assert t and "Carbolic" in t["text"] and "p. 412" in t["text"], t
        shot = {"desk": "rstpage-desk.png", "touch": "rstpage-touch.png"}.get(look)
        out = Path.home() / "Desktop/Terrarium/Alto/ORG/notes-art"
        if shot and os.environ.get("RSTPAGE_SHOTS") and out.is_dir():
            pg.screenshot(path=str(out / shot))
        assert not errs, errs
        b.close()
