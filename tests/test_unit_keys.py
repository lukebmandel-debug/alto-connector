"""Keys 1-9 go to unit N (Luke 2026-12-02)."""
import pytest

from test_chip_tip import _open, _page, tid  # noqa: F401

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
        assert not errs, errs
        b.close()
