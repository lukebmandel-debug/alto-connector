"""The dots on a horizontal timeline's lines are nav buttons (B-1130-LANES-DOT-NAV).

Luke (2026-11-30): "also make the horizontal timeline node dots on the line functional nav buttons".
A click or tap on an event's dot glides the camera there (the step nav's glide) and lands on it: main-line,
character-line and flashback dots alike, locked and free, on a desktop and in the phone's whole view. Each
dot has an invisible target of at least 44px, role=button and "Go to <title>"; a drag that starts on a dot
still pans. WebKit, The Lighthouse sample (samples/lanes_v2_brief.json).
"""
import copy
import json
from pathlib import Path

import pytest

from tests.test_lanes_extend_1125 import UA, _page, pm, pw  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
LH = json.loads((ROOT / "samples" / "lanes_v2_brief.json").read_text(encoding="utf-8"))


def _free(d):
    d = copy.deepcopy(d)
    d["brief"]["lanes_nav"] = "free"
    return d


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"lock": _page(LH), "free": _page(_free(LH))}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


SIZES = {"d1440": (1440, 900, False, ""), "p390": (390, 844, True, "?view=whole"), "l844": (844, 390, True, "?view=whole")}


def _open(site, name, size):
    b, base = site
    w, h, ph, q = SIZES[size]
    kw = dict(viewport={"width": w, "height": h})
    if ph:
        kw.update(is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/{name}.html{q}", wait_until="load")
    pg.wait_for_timeout(3000)
    pg._errs, pg._ph = errs, ph
    return ctx, pg


# the dots that can be pressed right now: on screen, 20px clear of its edges, nothing over their centre
DOTS = """() => { const L=_ALTO_LANES, W=innerWidth, H=innerHeight, cur=_altoLanesCurrent();
  return [...document.querySelectorAll('#lanes-svg .ln-dothit')].map(d => { const r=d.getBoundingClientRect(), x=(r.left+r.right)/2, y=(r.top+r.bottom)/2, id=d.getAttribute('data-id'), e=L.ev[id]||{};
      return {id, x, y, w:r.width, h:r.height, kind: e.flash ? 'flash' : (e.l && e.l!=='main' ? 'char' : 'main'), top: document.elementFromPoint(x, y)===d, cur: id===cur}; })
    .filter(d => d.x>20 && d.x<W-20 && d.y>20 && d.y<H-20); }"""
# a phone's portrait whole view shows about one dot at a time: pan half a screen on, and look again
AHEAD = "() => { const c=document.getElementById('canvas'); c.scrollLeft+=innerWidth/2; return new Promise(r => setTimeout(r, 400)); }"
XAT = "(id) => { const r=document.querySelector('#lanes-svg .ln-dothit[data-id=\"'+id+'\"]').getBoundingClientRect(); return (r.left+r.right)/2; }"
ST = "() => { const c=document.getElementById('canvas'); return {cur:_altoLanesCurrent(), l:c.scrollLeft, ml:c.scrollWidth-c.clientWidth, t:c.scrollTop, moving:!!(_altoLanesTravel() && _altoLanesTravel().moving)}; }"


def _passes(pg):
    """the dots at rest (not the one it is on), then again half a screen on (read only then: the board has moved)"""
    yield from [x for x in pg.evaluate(DOTS) if not x["cur"]]
    pg.evaluate(AHEAD)
    yield from pg.evaluate(DOTS)


def _press(pg, d):
    if pg._ph:
        pg.touchscreen.tap(d["x"], d["y"])
    else:
        pg.mouse.click(d["x"], d["y"])
    pg.wait_for_timeout(1500)


def test_every_dot_is_a_labelled_button_with_a_44px_target():
    from alto.build.builder import build_timeline, load_brief
    html = build_timeline(*load_brief(copy.deepcopy(LH)))[0]
    assert "ln-dothit" in html and "'Go to '+tt" in html and "role:'button'" in html


@pytest.mark.parametrize("name", ["lock", "free"])
@pytest.mark.parametrize("size", list(SIZES))
def test_pressing_a_dot_glides_there_and_lands_on_it(site, name, size):
    ctx, pg = _open(site, name, size)
    assert pg.evaluate("window._altoLanesCam") == ("locked" if name == "lock" else "free")
    ids = pg.evaluate("() => [...document.querySelectorAll('#lanes-svg .ln-dothit')].map(d => [d.getAttribute('data-id'), d.getAttribute('role'), d.getAttribute('aria-label'), d.getAttribute('tabindex')])")
    assert len(ids) == len(LH["nodes"])
    for i, role, lab, tab in ids:
        title = next(n["title"] for n in LH["nodes"] if n["id"] == i)
        assert role == "button" and tab == "0" and lab == "Go to " + " ".join(title.split()), (i, lab)
    pg.evaluate("() => window._altoLanesStep('first')")
    pg.wait_for_timeout(1400)
    t0 = pg.evaluate(ST)["t"]
    done, stops = set(), pg.evaluate("_altoLanesTravel().ids")
    for s in stops + [stops[0]]:
        pg.evaluate("(id) => window._altoLanesStep(id)", s)
        pg.wait_for_timeout(1400)
        for d in _passes(pg):
            assert d["w"] >= 43.5 and d["h"] >= 43.5, d                               # a 44px target whatever the board's zoom
            if d["kind"] in done or not d["top"]:
                continue
            _press(pg, d)
            st = pg.evaluate(ST)
            assert st["cur"] == d["id"] and not st["moving"], (size, name, d, st)
            x = pg.evaluate(XAT, d["id"])
            assert abs(x - SIZES[size][0] / 2) < 2 or st["l"] <= 0.5 or st["l"] >= st["ml"] - 1, (size, name, d, x, st)   # landed: centred on it
            if name == "lock":
                assert abs(st["t"] - t0) < 0.5, (size, d, st["t"], t0)                 # locked: across only, never up or down
            done.add(d["kind"])
            break
    assert {"main", "flash"} <= done, (size, name, done)
    if size == "d1440":
        assert "char" in done, done
    assert not pg._errs
    ctx.close()


@pytest.mark.parametrize("size", ["d1440", "p390"])
def test_a_drag_that_starts_on_a_dot_still_pans(site, size):
    ctx, pg = _open(site, "lock", size)
    d = next(x for x in pg.evaluate(DOTS) if x["top"])
    before = pg.evaluate(ST)
    if pg._ph:
        pg.evaluate("""([x, y]) => new Promise(res => { const t=document.elementFromPoint(x, y), o={bubbles:true, cancelable:true, pointerId:7, pointerType:'touch', isPrimary:true, clientY:y};
          t.dispatchEvent(new PointerEvent('pointerdown', Object.assign({clientX:x, buttons:1}, o))); let i=0;
          (function mv(){ i++; const px=x-18*i; document.elementFromPoint(px, y).dispatchEvent(new PointerEvent('pointermove', Object.assign({clientX:px, buttons:1}, o)));
            if(i<10) setTimeout(mv, 16); else { const e=document.elementFromPoint(px, y); e.dispatchEvent(new PointerEvent('pointerup', Object.assign({clientX:px, buttons:0}, o))); e.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true, clientX:px, clientY:y})); res(); } })(); })""", [d["x"], d["y"]])
    else:
        pg.mouse.move(d["x"], d["y"]); pg.mouse.down()
        for i in range(1, 11):
            pg.mouse.move(d["x"] - 18 * i, d["y"]); pg.wait_for_timeout(16)
        pg.mouse.up()
    pg.wait_for_timeout(1600)
    after = pg.evaluate(ST)
    assert after["l"] > before["l"] + 20, (before, after)                              # it panned onward
    assert after["cur"] != d["id"] or d["id"] == before["cur"]                         # and the press was not a click on that dot
    assert not pg._errs
    ctx.close()


def test_enter_on_a_focused_dot_goes_there(site):
    ctx, pg = _open(site, "lock", "d1440")
    d = next(x for x in pg.evaluate(DOTS) if not x["cur"])
    pg.evaluate("(id) => document.querySelector('#lanes-svg .ln-dothit[data-id=\"'+id+'\"]').focus()", d["id"])
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(1500)
    assert pg.evaluate(ST)["cur"] == d["id"]
    ctx.close()
