"""Keys 1-9 go to unit N (Luke 2026-12-02)."""
import copy

import pytest

from test_chip_tip import _open, _page, tid  # noqa: F401
from alto.build.builder import build_timeline, load_brief

sync_api = pytest.importorskip("playwright.sync_api")

OFF = ("(i)=>{var b=[].slice.call(document.querySelectorAll('#world .phase-band')).sort((p,q)=>p.offsetTop-q.offsetTop);"
       "return b.length<2?null:[Math.round(b[i].getBoundingClientRect().top-b[0].getBoundingClientRect().top), Math.round(document.getElementById('canvas').scrollTop), "
       "document.getElementById('canvas').scrollHeight-document.getElementById('canvas').clientHeight]}")


def test_a_number_scrolls_to_its_unit_and_never_steals_a_typed_one(tmp_path):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _page(False, ""))
        want, top, room = pg.evaluate(OFF, 1)
        assert top == 0
        pg.keyboard.press("Meta+2")
        pg.keyboard.press("9")
        pg.evaluate("var i=document.createElement('input');i.id='uk';document.body.appendChild(i);i.focus()")
        pg.keyboard.press("2")
        pg.wait_for_timeout(600)
        assert pg.evaluate(OFF, 1)[1] == 0 and pg.input_value("#uk") == "2"
        pg.evaluate("document.getElementById('uk').remove()")
        pg.keyboard.press("2")
        pg.wait_for_timeout(1200)
        assert abs(pg.evaluate(OFF, 1)[1] - min(want, room)) <= 2
        pg.keyboard.press("1")
        pg.wait_for_timeout(1200)
        assert pg.evaluate(OFF, 1)[1] <= 2
        pg.screenshot(path=str(tmp_path / "outline-1.png"))
        pg.keyboard.press("2")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=str(tmp_path / "outline-2.png"))
        assert not errs, errs
        b.close()


def _other(kind):
    if kind == "system":
        from test_solar_layout import civpro_shape
        return build_timeline(*civpro_shape("orbit"), [])[0]
    if kind == "lanes":
        from test_lanes_nav import _build
        return _build()
    from test_palace_chrome import bundle
    return build_timeline(*load_brief(copy.deepcopy(bundle())))[0]


STATE = ("(()=>{var c=document.getElementById('canvas'),g=window._altoSolarGeo&&window._altoSolarGeo();"
         "var w=document.getElementById('world').getBoundingClientRect();"
         "return [window._focusedNodeId||'', Math.round(c.scrollLeft), Math.round(c.scrollTop), Math.round(w.left), Math.round(w.top), Math.round(w.width)]})()")


@pytest.mark.parametrize("kind", ["system", "lanes", "city"])
def test_a_number_moves_the_view_in_the_other_formats(tmp_path, kind):
    with sync_api.sync_playwright() as p:
        b, pg, errs = _open(p, tmp_path, _other(kind))
        pg.wait_for_timeout(1500)
        pg.screenshot(path=str(tmp_path / f"{kind}-0.png"))
        before = pg.evaluate(STATE)
        pg.keyboard.press("2")
        pg.wait_for_timeout(3500)
        pg.screenshot(path=str(tmp_path / f"{kind}-2.png"))
        after = pg.evaluate(STATE)
        assert after != before, (before, after)
        assert not errs, errs
        b.close()
