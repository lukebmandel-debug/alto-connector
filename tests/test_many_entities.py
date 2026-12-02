"""Up to 32 entities (Luke 2026-12-02: 26 Civ Pro element chips): the cap, distinct colours, and a chip bar that scrolls."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto.build.brief import ENTITY_PALETTE, MAX_ENTITIES, PALETTE, BriefError  # noqa: E402
from test_subtree import _build, _both_kinds  # noqa: E402


def _page(n):
    d = _both_kinds()
    d["brief"]["entities"] = [{"id": f"el{i}", "name": f"Element number {i}"} for i in range(n)]
    for k, node in enumerate(d["nodes"]):
        node["entity_ids"] = [f"el{k % n}"]
    return _build(d)[0]


def test_the_palette_never_repeats_and_keeps_the_first_twelve():
    assert len(ENTITY_PALETTE) == MAX_ENTITIES == 32
    assert len({c.lower() for c in ENTITY_PALETTE}) == 32 and ENTITY_PALETTE[:12] == PALETTE and len(PALETTE) == 12


def test_32_build_and_33_do_not():
    assert "Element number 31" in _page(32)
    with pytest.raises(BriefError, match="at most 32 entities"):
        _page(33)


def _bar(pg):
    return pg.evaluate("""()=>{var n=document.getElementById('nav'),r=n.getBoundingClientRect();
      var b=[...n.querySelectorAll('button')].filter(e=>e.offsetWidth).map(e=>Math.round(e.getBoundingClientRect().top));
      var c=document.querySelector('#node-formation .node-card')||document.querySelector('.node-card');
      var t=document.querySelector('#title-bar').getBoundingClientRect();
      return {rows:Math.max(...b)-Math.min(...b), h:r.height, top:r.top, bottom:r.bottom, l:r.left, r:r.right, over:document.documentElement.classList.contains('cb-over'),
              title:t.bottom, card:c.getBoundingClientRect().top, more:n.scrollWidth-n.clientWidth, x:n.scrollLeft}}""")


@pytest.mark.parametrize("n,width", [(12, 1440), (26, 1440), (32, 1440), (12, 1024), (26, 1024), (32, 1024)])
def test_the_chip_bar_is_one_line_that_scrolls(n, width, tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    f = tmp_path / "t.html"
    f.write_text(_page(n), encoding="utf-8")
    with sync_api.sync_playwright() as p:
        b = p.webkit.launch()
        pg = b.new_context(viewport={"width": width, "height": 800}).new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(2000)
        s = _bar(pg)
        assert s["rows"] <= 4 and s["h"] <= 60 and s["l"] >= 0 and s["r"] <= width, s
        assert s["top"] >= s["title"] - 14 and s["card"] >= s["bottom"] - 1, s
        assert s["over"] == (s["more"] > 1), s
        if s["over"]:
            pg.locator(".cb-arrow.r").click()
            pg.wait_for_timeout(900)
            a = _bar(pg)["x"]
            assert a > 100 and pg.locator(".cb-arrow.l").is_visible()
            pg.mouse.move(width / 2, (s["top"] + s["bottom"]) / 2)
            pg.mouse.wheel(0, -2000)
            pg.wait_for_timeout(500)
            assert _bar(pg)["x"] < a
            pg.screenshot(path=str(tmp_path / f"bar-{n}-{width}.png"))
        assert not errs, errs
        b.close()


def test_a_phone_keeps_its_own_chips(tmp_path):
    sync_api = pytest.importorskip("playwright.sync_api")
    f = tmp_path / "t.html"
    f.write_text(_page(26), encoding="utf-8")
    with sync_api.sync_playwright() as p:
        b = p.webkit.launch()
        pg = b.new_context(**p.devices["iPhone 13"]).new_page()
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1500)
        assert not pg.evaluate("document.documentElement.classList.contains('chipline')")
        assert pg.evaluate("[...document.querySelectorAll('#nav-drawer button')].filter(b=>/Element number/.test(b.textContent)).length") == 26
        b.close()
