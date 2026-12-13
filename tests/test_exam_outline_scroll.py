"""Luke 2026-12-13: scrolling inside the full-screen "In your outline" box got stuck at its top; it must hand on to the panel."""
import test_exam_mode as T
from test_exam_mode import webkit, page_file  # noqa: F401  (fixtures)


def _box(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.click("#alto-exam .ex-fs")
    pg.wait_for_timeout(500)
    # a tall branch, like Torts, so the box scrolls on its own; and room in the panel above it
    pg.evaluate("""(() => { const w = document.querySelector('#alto-exam .ex-brw'); w.style.minHeight = '3000px';
        const v = document.querySelector('#alto-exam .ex-brv'); v.style.maxHeight = '400px'; })()""")
    pg.wait_for_timeout(100)


S = "[document.querySelector('#alto-exam .ex-body').scrollTop, document.querySelector('#alto-exam .ex-brv').scrollTop]"


def _over_box(pg):
    r = pg.evaluate("(() => { const r = document.querySelector('#alto-exam .ex-brv').getBoundingClientRect(); return [r.left + r.width / 2, Math.max(r.top, 0) + Math.min(r.height, innerHeight - Math.max(r.top, 0)) / 2]; })()")
    pg.mouse.move(*r)


def test_wheel_at_the_box_top_scrolls_the_panel(webkit, page_file):
    ctx, pg, errs = T._open(webkit, page_file)
    _box(pg)
    pg.evaluate("document.querySelector('#alto-exam .ex-brv').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(200)
    body0, box0 = pg.evaluate(S)
    assert body0 > 50, body0                     # the panel has room to go up
    pg.evaluate("document.querySelector('#alto-exam .ex-brv').scrollTop = 200")
    _over_box(pg)
    pg.mouse.wheel(0, -100)                      # inside first: the box itself goes up
    pg.wait_for_timeout(400)
    body1, box1 = pg.evaluate(S)
    assert box1 < 200, (box1, body1)
    for _ in range(12):                          # past its top, the panel takes over
        pg.mouse.wheel(0, -150)
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(500)
    body2, box2 = pg.evaluate(S)
    assert box2 == 0 and body2 < body0 - 50, (body0, body2, box2)
    assert not errs, errs
    ctx.close()


def test_wheel_inside_still_scrolls_the_box_down(webkit, page_file):
    ctx, pg, errs = T._open(webkit, page_file)
    _box(pg)
    pg.evaluate("document.querySelector('#alto-exam .ex-brv').scrollIntoView({block:'center'})")
    pg.wait_for_timeout(200)
    body0, _ = pg.evaluate(S)
    _over_box(pg)
    pg.mouse.wheel(0, 200)
    pg.wait_for_timeout(400)
    body1, box1 = pg.evaluate(S)
    assert box1 > 0 and abs(body1 - body0) < 2, (body0, body1, box1)   # the box scrolls, not the panel
    assert not errs, errs
    ctx.close()
