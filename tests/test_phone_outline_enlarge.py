"""Outline whole view on a phone: a tap enlarges a card (Luke 2026-11-29: "in outline whole view mobile there doesn't seem to be a way to enlarge nodes"). A tap on a
small card brings the board to full size round it and enlarges it (its words show); a tap on the enlarged card opens its page; a tap on the empty board puts it back and the
board returns to the size it had. WebKit, iPhone 13, a finger's taps."""
import pytest
from phone_detail_h import Rig, ROOT

pytest.importorskip("playwright")


@pytest.fixture(scope="module")
def rig():
    with Rig() as r:
        yield r


def _open(rig, look="classic", vp=(390, 844)):
    d = dict(rig.dev); d["viewport"] = {"width": vp[0], "height": vp[1]}; d["screen"] = {"width": vp[0], "height": vp[1]}
    pg = rig.b.new_context(**d).new_page()
    pg.goto(f"http://127.0.0.1:{rig.srv.server_address[1]}/outline.html?view=whole&ix=0", wait_until="load"); pg.wait_for_timeout(2500)
    if look != "classic":
        pg.evaluate(f"window._altoStyle.set('{look}')"); pg.wait_for_timeout(1200)
    return pg


NODE = """() => { const ns = [...document.querySelectorAll('#world .node')].filter(n => { const r = n.getBoundingClientRect(); return r.width > 20 && r.top > 120 && r.bottom < innerHeight - 120 && r.left > 0 && r.right < innerWidth; });
  const n = ns[0]; if(!n) return null; const r = n.getBoundingClientRect(); return {id: n.id.slice(5), x: r.left + r.width / 2, y: r.top + r.height / 2}; }"""
STATE = """() => { const id = window._focusedNodeId, n = id && document.getElementById('node-' + id), c = n && n.querySelector('.node-card');
  return {whole: document.documentElement.classList.contains('phone-whole'), focus: id || null, focused: !!(n && n.classList.contains('focused')),
          desc: !!(c && c.querySelector('.node-desc') && getComputedStyle(c.querySelector('.node-desc')).display !== 'none'),
          detail: document.documentElement.classList.contains('detail-open'), zoom: document.getElementById('world').style.zoom || ''}; }"""


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
def test_a_tap_enlarges_a_card_a_second_opens_it_and_an_empty_tap_puts_it_back(rig, look):
    pg = _open(rig, look)
    s0 = pg.evaluate(STATE); assert s0["whole"] and not s0["focus"], s0
    n = pg.evaluate(NODE); assert n, "no card in view"
    pg.touchscreen.tap(n["x"], n["y"]); pg.wait_for_timeout(1500)
    s1 = pg.evaluate(STATE)
    assert s1["focus"] and s1["focused"] and s1["desc"] and not s1["detail"], s1               # enlarged, its words showing, its page not opened
    assert s1["zoom"] in ("", "1"), s1                                                          # the board came to full size round it
    pg.screenshot(path=f"/tmp/enlarge-{look}.png")
    pg.touchscreen.tap(6, 500); pg.wait_for_timeout(1200)                                      # the empty board: back
    s2 = pg.evaluate(STATE)
    assert not s2["focus"] and not s2["detail"], s2
    assert s2["zoom"] == s0["zoom"] or abs(float(s2["zoom"] or 1) - float(s0["zoom"] or 1)) < 0.02, (s0, s2)   # the board's size as it was


def test_a_second_tap_on_the_enlarged_card_opens_its_page(rig):
    pg = _open(rig)
    n = pg.evaluate(NODE)
    pg.touchscreen.tap(n["x"], n["y"]); pg.wait_for_timeout(1500)
    r = pg.evaluate("(() => { const b = document.getElementById('node-' + window._focusedNodeId).getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; })()")
    pg.touchscreen.tap(*r); pg.wait_for_timeout(1200)
    assert pg.evaluate(STATE)["detail"]
