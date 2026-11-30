"""The horizontal timeline's minimap (Luke 2026-11-26: "instead of the view whole timeline button in the middle nav controls zooming out,
make a minimap simplified where we usually have them that shows where the user is in the whole thing"). On a computer the bar loses its
whole-timeline button and a minimap sits where every desktop minimap does (minimap_home.py): just above the bottom-right buttons, as wide
as they are. It draws the board (cards, main line), lights the event the steps are on, boxes what the window shows, and a click goes to the
nearest event. A phone (Luke 2026-11-29) has no toggle and always a simpler minimap: the timeline is the bar's slider, a dot per event, travelled
in the accent, the knob where you are, and a unit's name pops up over its first dot ("I like c, but i want it to have a little unit label pop up
when you go over the dot for that unit"). WebKit."""
import pytest

from tests.test_lanes_extend_1125 import UA, _open, site  # noqa: F401  (the fixture)

MM = """() => { const m = document.getElementById('ln-mm'), cs = m && getComputedStyle(m), r = m && m.getBoundingClientRect(), ov = document.querySelector('#lanes-nav .lnv-ov');
  const row = window._altoMmRow && window._altoMmRow(), v = m && m.querySelector('.mm-v'), vr = v && v.getBoundingClientRect(), h = m && m.querySelector('.mm-c.h');
  return {on: !!(m && m.classList.contains('on') && cs.display !== 'none' && +cs.opacity > .9), r: r && [r.left, r.top, r.right, r.bottom], row,
    ovShown: !!(ov && getComputedStyle(ov).display !== 'none'), box: vr && [vr.left, vr.width], lit: !!h, cards: m ? m.querySelectorAll('.mm-c').length : 0,
    line: !!(m && m.querySelector('.mm-l')), cur: window._altoLanesCurrent && window._altoLanesCurrent(), W: innerWidth, H: innerHeight}; }"""


@pytest.mark.parametrize("name", ["on", "plain"])
def test_the_minimap_sits_over_the_bottom_right_buttons_and_the_bar_loses_its_zoom_out(site, name):
    ctx, pg = _open(site, name)
    s = pg.evaluate(MM)
    assert s["on"] and not s["ovShown"], s
    assert abs(s["r"][0] - s["row"][0]) < 1.5 and abs(s["r"][2] - s["row"][2]) < 1.5, s          # as wide as the row, edge on edge
    assert 4 <= s["row"][1] - s["r"][3] <= 20, s                                                    # just above it
    assert s["r"][2] <= s["W"] - 19.5 and s["r"][1] >= 0, s                                          # 20 px from the edge
    assert s["line"] and s["cards"] >= 5 and s["lit"] and s["box"][1] > 2, s
    assert not pg._errs, pg._errs
    ctx.close()


def test_the_box_follows_the_steps_and_a_click_goes_there(site):
    ctx, pg = _open(site, "on")
    a = pg.evaluate(MM)
    pg.keyboard.press("ArrowRight")
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1800)
    b = pg.evaluate(MM)
    assert b["cur"] != a["cur"] and b["box"][0] > a["box"][0] + 1, (a, b)                       # the box went along with the camera
    x, y = b["r"][0] + 10, (b["r"][1] + b["r"][3]) / 2                                            # the start of the map: the first events
    pg.mouse.click(x, y)
    pg.wait_for_timeout(1800)
    c = pg.evaluate(MM)
    assert c["cur"] == a["cur"] and c["box"][0] < b["box"][0] - 1, (a, b, c)
    assert not pg._errs, pg._errs
    ctx.close()


def test_the_whole_timeline_hides_it_and_it_comes_back(site):
    ctx, pg = _open(site, "on", q="?lanesnav=free")
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1200)
    assert not pg.evaluate(MM)["on"]
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1500)
    assert pg.evaluate(MM)["on"]
    ctx.close()


PM = """() => { const n = document.getElementById('lanes-nav'), s = n && n.querySelector('.lnv-pmm'), ov = n && n.querySelector('.lnv-ov'), t = n.querySelector('.lnv-txt');
  const nr = n.getBoundingClientRect(), sr = s.getBoundingClientRect(), tr = t.getBoundingClientRect(), k = s.querySelector('.pmx-knob'), kr = k && k.getBoundingClientRect();
  const old = n.querySelector('.lnv-rail'), L = document.getElementById('lnv-ulab'), lr = L && L.getBoundingClientRect(), lc = L && getComputedStyle(L);
  const cards = [...document.querySelectorAll('#world .node .node-card')].map(c => c.getBoundingClientRect()).filter(r => r.width && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth);
  const units = [...s.querySelectorAll('.pmx-su')].map(c => { const r = c.getBoundingClientRect(); return (r.left + r.right) / 2; });
  return {shown: getComputedStyle(s).display !== 'none' && sr.height >= 14, oldRail: !!(old && getComputedStyle(old).display !== 'none'), ovShown: !!(ov && getComputedStyle(ov).display !== 'none'),
    mm: !!(document.getElementById('ln-mm') || {}).classList?.contains('on'), bar: [nr.left, nr.top, nr.right, nr.bottom], strip: [sr.left, sr.top, sr.right, sr.bottom], txt: [tr.left, tr.top, tr.right, tr.bottom],
    dots: s.querySelectorAll('circle').length, units, knob: kr && (kr.left + kr.right) / 2, done: !!s.querySelector('.pmx-done'),
    label: L && +lc.opacity > .5 ? {r: [lr.left, lr.top, lr.right, lr.bottom], text: L.textContent} : null, under: cards.filter(r => r.bottom > nr.top - 1 && r.right > nr.left && r.left < nr.right).length,
    willChange: [...document.querySelectorAll('#world, #canvas')].map(e => getComputedStyle(e).willChange).filter(v => v && v !== 'auto'),
    cur: window._altoLanesCurrent && window._altoLanesCurrent(), ov: document.getElementById('canvas').classList.contains('ln-ov'), W: innerWidth, H: innerHeight}; }"""


def _clear(a, b):
    return a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]


@pytest.mark.parametrize("w,h", [(390, 844), (844, 390), (375, 667)])
def test_a_phone_has_no_toggle_and_the_timeline_is_its_bars_slider(site, w, h):
    """Luke 2026-11-29: "we don't need the toggle, just always have an even more simplified minimap of timeline near the bottom of the page", then
    of three drafts: "I like c"."""
    ctx, pg = _open(site, "on", w=w, h=h, phone=True, q="?view=whole")
    pg.wait_for_timeout(2000)
    s = pg.evaluate(PM)
    assert s["shown"] and not s["oldRail"] and not s["ovShown"] and not s["mm"], s                 # the rail, not the old slider, no whole-timeline button, no desktop minimap
    assert s["bar"][0] <= s["strip"][0] and s["strip"][2] <= s["bar"][2] and s["bar"][1] <= s["strip"][1] and s["strip"][3] <= s["bar"][3], s   # inside the bar
    assert s["txt"][3] <= s["strip"][1] + 1, s                                                      # under the count
    assert s["bar"][0] >= 20 and s["bar"][2] <= s["W"] - 20 and s["bar"][3] <= s["H"], s
    assert s["dots"] >= 5 and len(s["units"]) >= 2 and s["knob"] is not None and s["under"] == 0, s
    assert not s["willChange"], s
    assert not pg._errs, pg._errs
    ctx.close()


def test_a_tap_on_the_rail_goes_to_that_event_and_the_knob_follows(site):
    ctx, pg = _open(site, "on", w=390, h=844, phone=True, q="?view=whole")
    a = pg.evaluate(PM)
    y = (a["strip"][1] + a["strip"][3]) / 2
    pg.touchscreen.tap(a["strip"][2] - 9, y)                                                        # the end of the rail: the last event
    pg.wait_for_timeout(2200)
    b = pg.evaluate(PM)
    assert b["cur"] != a["cur"] and b["knob"] > a["knob"] + 40 and b["done"], (a, b)
    pg.touchscreen.tap(a["strip"][0] + 9, y)                                                        # and back to the start
    pg.wait_for_timeout(2200)
    c = pg.evaluate(PM)
    assert c["cur"] == a["cur"] and c["knob"] < b["knob"] - 40, (a, b, c)
    assert not pg._errs, pg._errs
    ctx.close()


@pytest.mark.parametrize("w,h", [(390, 844), (844, 390)])
def test_dragging_over_a_units_dot_pops_its_name_above_the_bar_then_it_fades(site, w, h):
    ctx, pg = _open(site, "on", w=w, h=h, phone=True, q="?view=whole")
    pg.wait_for_timeout(2500)                                                                       # (the arrival label has faded)
    a = pg.evaluate(PM)
    assert a["label"] is None, a
    y = (a["strip"][1] + a["strip"][3]) / 2
    ux = a["units"][-1]                                                                             # the last unit's first dot
    pg.mouse.move(a["strip"][0] + 10, y)
    pg.mouse.down()
    for i in range(1, 9):
        pg.mouse.move(a["strip"][0] + 10 + (ux - a["strip"][0] - 10) * i / 8, y)
        pg.wait_for_timeout(60)
    pg.wait_for_timeout(400)
    s = pg.evaluate(PM)
    L = s["label"]
    assert L and L["text"].strip(), s
    assert L["r"][3] <= s["bar"][1], s                                                              # above the bar, so never over the count
    assert _clear(L["r"], s["txt"]), s
    assert L["r"][0] >= 20 - 0.5 and L["r"][2] <= s["W"] - 20 + 0.5, s                              # 20 px off the edges
    assert abs((L["r"][0] + L["r"][2]) / 2 - ux) < 2 or L["r"][0] <= 20.5 or L["r"][2] >= s["W"] - 20.5, (L, ux)   # over its dot unless held off an edge
    pg.mouse.up()
    pg.wait_for_timeout(500)
    assert pg.evaluate(PM)["label"], "still there just after letting go"
    pg.wait_for_timeout(1300)
    assert pg.evaluate(PM)["label"] is None, "faded about a second after letting go"
    assert not pg._errs, pg._errs
    ctx.close()


def test_stepping_onto_a_units_first_event_shows_its_name_briefly(site):
    ctx, pg = _open(site, "on", w=390, h=844, phone=True, q="?view=whole")
    pg.wait_for_timeout(2500)
    seen = None
    for _ in range(14):
        pg.tap("#lanes-nav .lnv-next")
        pg.wait_for_timeout(700)
        s = pg.evaluate(PM)
        if s["label"]:
            seen = s
            break
    assert seen and abs(seen["knob"] - min(seen["units"] + [seen["knob"]], key=lambda x: abs(x - seen["knob"]))) < 1, seen   # it shows on a unit's first event
    pg.wait_for_timeout(2000)
    assert pg.evaluate(PM)["label"] is None
    ctx.close()


def test_nothing_reaches_the_whole_board_zoom_on_a_phone(site):
    """The crash: the zoom-out drew the whole board as one layer at the phone's pixel density. No path starts it on a phone (the bar had the
    only button; the page's own call is refused too), and the bar's steps still work."""
    ctx, pg = _open(site, "on", w=844, h=390, phone=True, q="?view=whole")
    a = pg.evaluate(PM)
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1200)
    s = pg.evaluate(PM)
    assert not s["ov"] and pg.evaluate("window._altoLanesZoom.s()") == 1, s
    pg.tap("#lanes-nav .lnv-next")
    pg.wait_for_timeout(1800)
    assert pg.evaluate(PM)["cur"] != a["cur"]
    assert not pg._errs, pg._errs
    ctx.close()


@pytest.mark.parametrize("style", ["retro", "holo"])
def test_the_rail_and_its_label_in_retro_and_holo(site, style):
    b, base = site
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    ctx.add_init_script("localStorage.setItem('alto-hl-lanes-children-style', '%s')" % style)
    pg = ctx.new_page()
    pg.goto(f"{base}/on.html?view=whole", wait_until="load")
    pg.wait_for_timeout(3500)
    s = pg.evaluate(PM)
    assert pg.evaluate("document.documentElement.classList.contains('alto-%s')" % style)
    assert s["shown"] and not s["oldRail"] and not s["ovShown"] and s["dots"] >= 5 and s["under"] == 0, s
    y = (s["strip"][1] + s["strip"][3]) / 2
    pg.touchscreen.tap(s["units"][-1], y)
    pg.wait_for_timeout(500)
    L = pg.evaluate(PM)["label"]
    assert L and L["r"][3] <= s["bar"][1], L
    ctx.close()


def test_the_desktop_bar_keeps_its_slider_and_has_no_rail(site):
    ctx, pg = _open(site, "on")
    s = pg.evaluate(PM)
    assert s["oldRail"] and not s["shown"] and s["label"] is None, s
    ctx.close()


def test_a_window_too_narrow_for_it_has_no_minimap_over_the_bar(site):
    ctx, pg = _open(site, "on", w=768, h=1024)
    s = pg.evaluate(MM)
    assert not s["on"] and not s["ovShown"], s      # never over the bar; no whole-timeline button on a desktop (Luke 2026-11-27, Board (b)): pinch, ⌘ + scroll, − reach it
    ctx.close()


def test_its_button_in_the_bar_turns_it_off_and_on_and_the_page_remembers(site):
    """Luke 2026-11-26: "should be able to toggle minimap on/off like usual, so bring back that button"."""
    ctx, pg = _open(site, "on")
    btn = "#lanes-nav .lnv-map"
    assert pg.get_attribute(btn, "aria-pressed") == "true" and pg.get_attribute(btn, "aria-label") == "Hide the minimap"
    pg.click(btn)
    pg.wait_for_timeout(600)
    s = pg.evaluate(MM)
    assert not s["on"] and not s["ovShown"], s                                                   # off (the desktop has no whole-timeline button since 2026-11-27)
    assert pg.get_attribute(btn, "aria-pressed") == "false"
    pg.reload(wait_until="load")
    pg.wait_for_timeout(3000)
    assert not pg.evaluate(MM)["on"]                                                              # remembered for this page
    pg.click(btn)
    pg.wait_for_timeout(800)
    s = pg.evaluate(MM)
    assert s["on"] and not s["ovShown"], s
def test_each_unit_has_its_band_divider_and_numeral_on_the_map(site):
    """Luke 2026-11-26: "Add some unit label distinction on minimap"."""
    ctx, pg = _open(site, "on")
    u = pg.evaluate("""() => { const m = document.getElementById('ln-mm'), r = m.getBoundingClientRect();
      const n = [...m.querySelectorAll('.mm-un')].map(e => { const q = e.getBoundingClientRect(); return {x: q.left, t: e.textContent, c: getComputedStyle(e).color, in: q.left >= r.left && q.right <= r.right && q.top >= r.top && q.bottom <= r.bottom}; });
      return {units: document.querySelectorAll('#world .lanes-unit').length, bands: m.querySelectorAll('.mm-ub').length, divs: m.querySelectorAll('.mm-ud').length, n}; }""")
    assert u["units"] >= 2 and u["bands"] == u["units"] and u["divs"] == u["units"] - 1 and len(u["n"]) == u["units"], u
    xs = [q["x"] for q in u["n"]]
    assert xs == sorted(xs) and all(q["in"] and q["t"] for q in u["n"]) and len({q["c"] for q in u["n"]}) > 1, u   # in order, inside the map, each its unit's colour
    assert not pg._errs, pg._errs
    ctx.close()
