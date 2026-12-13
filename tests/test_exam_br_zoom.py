"""Luke 2026-12-13: the full-screen "In your outline" map zooms like a picture (cards, text and lines together); Fit shows it whole."""
import test_exam_mode as T
from test_exam_mode import webkit, page_file  # noqa: F401  (fixtures)

SHOTS = __import__("pathlib").Path.home() / ".alto-work/relkit/shots"


def _box(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.click("#alto-exam .ex-fs")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#alto-exam .ex-brv').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(200)


M = """(() => { const w = document.querySelector('#alto-exam .ex-brw'), c = w.querySelector('.ex-brn'), t = c.querySelector('.node-card, *');
  const r = w.getBoundingClientRect(), cr = c.getBoundingClientRect(), v = document.querySelector('#alto-exam .ex-brv');
  return {w: r.width, h: r.height, cw: cr.width, font: parseFloat(getComputedStyle(c.querySelector('h3,.node-title,.title,span,div') || c).fontSize),
          sh: v.scrollHeight, sw: v.scrollWidth, pct: document.querySelector('#alto-exam .ex-brp').textContent}; })()"""


def _btn(pg, t):
    return pg.locator("#alto-exam .ex-brc button", has_text=t).first


def test_zoom_out_shrinks_the_picture_as_one(webkit, page_file):
    ctx, pg, errs = T._open(webkit, page_file)
    _box(pg)
    a = pg.evaluate(M)
    assert a["pct"] == "100%"
    pg.screenshot(path=str(SHOTS / "br-zoom-100.png"))
    for _ in range(3):
        _btn(pg, "−").click()
    b = pg.evaluate(M)
    k = 1 / 1.25 ** 3
    assert b["pct"] == str(round(k * 100)) + "%"
    assert abs(b["w"] / a["w"] - k) < .02 and abs(b["h"] / a["h"] - k) < .02, (a, b)
    assert abs(b["cw"] / a["cw"] - k) < .02, (a, b)           # text and cards shrink by the same ratio
    assert b["sw"] <= a["sw"] and b["sh"] <= a["sh"]          # the scroll area follows
    pg.screenshot(path=str(SHOTS / "br-zoom-40.png"))
    assert pg.evaluate("localStorage.getItem('alto-exam-brz')") is not None
    assert not errs, errs
    ctx.close()


def test_click_a_card_at_50_percent_opens_it(webkit, page_file):
    ctx, pg, errs = T._open(webkit, page_file)
    _box(pg)
    for _ in range(3):
        _btn(pg, "−").click()
    pg.locator("#alto-exam .ex-brn").first.click(position={"x": 20, "y": 12})
    pg.wait_for_timeout(500)
    assert pg.evaluate("!!document.querySelector('#alto-exam .ex-brd')")
    assert not errs, errs
    ctx.close()


def test_fit_shows_the_whole_map_and_ctrl_wheel_zooms(webkit, page_file):
    ctx, pg, errs = T._open(webkit, page_file)
    _box(pg)
    pg.evaluate("document.querySelector('#alto-exam .ex-brv').style.maxHeight = '200px'")
    pg.wait_for_timeout(200)
    _btn(pg, "Fit").click()
    pg.wait_for_timeout(200)
    f = pg.evaluate("""(() => { const v = document.querySelector('#alto-exam .ex-brv'), w = document.querySelector('#alto-exam .ex-brw').getBoundingClientRect(), r = v.getBoundingClientRect();
        return [w.left >= r.left - 1, w.right <= r.right + 1, w.top >= r.top - 1, w.bottom <= r.bottom + 1]; })()""")
    assert all(f), f
    z0 = pg.evaluate("document.querySelector('#alto-exam .ex-brp').textContent")
    pg.evaluate("""(() => { const v = document.querySelector('#alto-exam .ex-brv'), r = v.getBoundingClientRect();
        v.dispatchEvent(new WheelEvent('wheel', {deltaY: -100, ctrlKey: true, clientX: r.left + 50, clientY: r.top + 50, bubbles: true, cancelable: true})); })()""")
    pg.wait_for_timeout(100)
    assert pg.evaluate("document.querySelector('#alto-exam .ex-brp').textContent") != z0
    assert not errs, errs
    ctx.close()


def test_375_wide_screenshot(webkit, page_file):
    ctx, pg, errs = T._open(webkit, page_file, viewport={"width": 375, "height": 800})
    pg.screenshot(path=str(SHOTS / "br-zoom-375.png"))
    assert not errs, errs
    ctx.close()
