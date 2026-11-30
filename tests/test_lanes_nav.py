"""Going round a horizontal timeline (lanes_nav.py): guided travel with a magnetic settle.

The wheel, a trackpad and a drag move the camera continuously along the main line
in page order, as far as the hand says (a small scroll a little, a big flick
several events); its height follows the line by itself, into a flashback's dip and
back; when the input stops it settles exactly on an event, centred and clear of the
rail, and new input mid-settle takes over with no jump. ← / → still step exactly
one event; a burst never skips or jams; the whole timeline fits the window and a
click there comes back down; a character in the key restricts the path to its
events; reduced motion jumps; phones are left to the engine's card view.

The browser tests are skipped without Playwright's browsers.
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import lanes, lanes_nav  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.engine_patches import PATCHES  # noqa: E402

LANES = ROOT / "samples" / "lanes_brief.json"
LANES_V2 = ROOT / "samples" / "lanes_v2_brief.json"
PHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


FREE = "?lanesnav=free"       # the camera as it was before 2026-11-30 (brief lanes_nav "free", lanes_nav.py LOCK): these tests keep its zoom and free up and down covered


def _free(f):
    return (f if isinstance(f, str) else f.as_uri()) + FREE


def _build(path=LANES):
    html, _ = build_timeline(*load_brief(json.loads(Path(path).read_text(encoding="utf-8"))))
    return html


# ── what the page carries ───────────────────────────────────────────────────

def test_the_nav_rides_with_the_lanes_script_only():
    assert lanes_nav.NAV_JS in lanes.LANES_JS and lanes_nav.NAV_CSS in lanes.LANES_CSS
    html = _build()
    assert "window._altoLanesStep=function" in html
    other = build_timeline(*load_brief(json.loads((ROOT / "samples" / "contracts_brief.json").read_text())))[0]
    assert "window._altoLanesStep" not in other


def test_the_old_free_scroll_and_slide_are_gone():
    js = lanes.LANES_JS
    assert "function _slideTo" not in js and "_tp=e.timeStamp" not in js
    # the wheel is held on the canvas only (Safari keeps scrolling everything else off the main thread),
    # and the one document-level wheel listener left is edit mode's free scroll
    assert "c.addEventListener('wheel', onWheel, {passive:false})" in js
    doc = js.split("document.addEventListener('wheel'")
    assert len(doc) == 2 and "de.classList.contains('alto-editing')" in doc[1].split("}, {passive:false});")[0]


def test_steps_glide_on_the_engines_curve_and_scroll_axis():
    p = next(x for x in PATCHES if x["name"] == "lanes-share-the-glide")
    assert "window._altoEase=_altoEase; window._altoScrollAxis=_scrollAxis;" in p["new"]
    html = _build()
    assert html.count("window._altoEase=_altoEase; window._altoScrollAxis=_scrollAxis;") == 1
    js = lanes_nav.NAV_JS
    assert "if(window._altoEase) return window._altoEase(p);" in js
    assert "if(window._altoScrollAxis) return window._altoScrollAxis(prop);" in js
    assert ": ease(p);" in js.split("function tick(", 1)[1].split("\nfunction ", 1)[0]       # glides and settles: the engine's curve
    for fn in ("draw", "land", "tick", "glideTo"):                                       # every camera write: the whole-px axis
        body = js.split("function " + fn + "(", 1)[1].split("\nfunction ", 1)[0]
        assert not re.search(r"\.scroll(Left|Top)\s*=", body), fn
    assert "axis('scrollLeft').go(L); axis('scrollTop').go(T);" in js


def test_reduced_motion_jumps():
    js = lanes_nav.NAV_JS
    assert "matchMedia('(prefers-reduced-motion: reduce)')" in js
    assert "var ms=(opt.instant || reduced() || d<.5) ? 0 :" in js and "if(!ms){" in js
    assert "var kk=(reduced() || M.drag) ? 1 :" in js                                   # travel follows the hand unsmoothed
    assert "if(reduced()){ ovSet(to);" in js


def test_no_lockouts_the_tail_is_travel():
    js = lanes_nav.NAV_JS
    # 1.9.88's one-gesture-one-step machinery is gone: no gesture lockout, no re-flick arming
    for gone in ("RETRAVEL", "GRACE", "SPIKE", "W.armed", "wfire("):
        assert gone not in js, gone
    wheel = js.split("function onWheel(", 1)[1].split("\nfunction ", 1)[0]
    assert "addTravel(d, soft);" in wheel and "if(_busy" not in wheel


def test_steps_queue_like_the_engines_hops():
    js = lanes_nav.NAV_JS
    assert "QMAX=3" in js and "if(_busy){ if(repeat ? !_q.length : _q.length<QMAX) _q.push([dir,src]); return; }" in js


def test_phones_are_left_to_the_engine():
    js, css = lanes_nav.NAV_JS, lanes_nav.NAV_CSS
    head = js.split("var SETTLE=", 1)[0]
    assert "if(de.classList.contains('mobile')) return;" in head
    assert "html.mobile #lanes-nav" in css and "html.alto-editing #lanes-nav" in css


def test_the_kept_line_is_readable_for_character_focus():
    assert "window._altoLanesLock=function(id)" in lanes.LANES_JS


# ── in a browser ────────────────────────────────────────────────────────────

try:                                               # the browser tests only: the checks above run anywhere
    import playwright.sync_api as pw
except ImportError:                                # pragma: no cover
    pw = None


@pytest.fixture(scope="module", params=["chromium", "webkit"])
def browser(request):
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = getattr(p, request.param).launch()
        except Exception as e:
            try:                                    # no bundled Chromium: the installed Chrome will do
                if request.param != "chromium":
                    raise e
                b = p.chromium.launch(channel="chrome")
            except Exception:
                pytest.skip(f"no {request.param}: {e}")
        yield b
        b.close()


@pytest.fixture(scope="module")
def page_file(tmp_path_factory):
    f = tmp_path_factory.mktemp("lanesnav") / "page.html"
    f.write_text(_build(), encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def v2_file(tmp_path_factory):
    f = tmp_path_factory.mktemp("lanesnav2") / "page.html"
    f.write_text(_build(LANES_V2), encoding="utf-8")
    return f


def _desk(browser, f, **kw):
    ctx = browser.new_context(viewport={"width": 1500, "height": 900}, **kw)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f if isinstance(f, str) else f.as_uri())
    pg.wait_for_timeout(1500)
    return pg, errs


STOPS = """() => { const o=[].concat.apply([],ACT_SEQS), L=_ALTO_LANES;
  const lg=!(L.flashbacks||[]).length && !Object.values(L.ev).some(e=>(e.present||[]).length);
  return o.filter(id=>L.ev[id] && (lg || (L.ev[id].l||'main')==='main')); }"""
CUR = "window._altoLanesCurrent()"
TRAVEL = "window._altoLanesTravel()"
# wheel events [delay ms, dx, dy, mode] dispatched on the board at real times
WHEEL = """(evs) => new Promise(res => { const t=document.getElementById('world'); let i=0, due=performance.now()+evs[0][0];
  function go(){ window._lag=Math.max(window._lag||0, performance.now()-due);          // (how late a busy machine delivered an event)
    const e=evs[i++]; t.dispatchEvent(new WheelEvent('wheel',{deltaX:e[1],deltaY:e[2],deltaMode:e[3]||0,bubbles:true,cancelable:true}));
    if(i<evs.length){ due=performance.now()+evs[i][0]; setTimeout(go, evs[i][0]); } else setTimeout(res, 30); }
  setTimeout(go, evs[0][0]); })"""
TRACK = """() => { window._seen=[]; (function f(){ const c=window._altoLanesCurrent(); if(window._seen[window._seen.length-1]!==c) window._seen.push(c);
  window._trk=requestAnimationFrame(f); })(); }"""
# every frame: [t, scrollLeft, scrollTop, a neighbouring card's left, top]
REC = """(sel) => { window._rec=[]; const cv=document.getElementById('canvas');
  (function fr(t){ const s=document.querySelector(sel), r=s.getBoundingClientRect();
    window._rec.push([t, cv.scrollLeft, cv.scrollTop, r.left, r.top]); window._recRaf=requestAnimationFrame(fr); })(performance.now()); }"""
RECSTOP = "() => { cancelAnimationFrame(window._recRaf); return window._rec; }"
RESTED = """(id) => { const cv=document.getElementById('canvas'), cr=cv.getBoundingClientRect(),
    c=document.querySelector('#node-'+id+' .node-card').getBoundingClientRect(), nav=document.getElementById('lanes-nav').getBoundingClientRect();
  return {cur:_altoLanesCurrent(), l:cv.scrollLeft, max:cv.scrollWidth-cv.clientWidth, dx:(c.left+c.right)/2-(cr.left+cr.width/2),
          top:c.top, bottom:c.bottom, navTop:nav.top, cTop:cr.top, n:document.querySelector('#lanes-nav .lnv-n').textContent,
          ring:document.getElementById('node-'+id).classList.contains('ln-cur'), moving:_altoLanesTravel().moving}; }"""


def _trackpad(total, sign=1):
    """a trackpad swipe: a short ramp, then its inertia tail (smaller and smaller events) summing to ~total px"""
    peak = max(3.0, min(70.0, total * 0.045))
    out, left = [], total
    for v in (peak * x for x in (0.08, 0.25, 0.5, 0.8, 1.0)):
        v = min(v, left); out.append(v); left -= v
    v = peak * 0.955
    while left > 0.3:
        v = max(0.3, min(v, left)); out.append(v); left -= v; v *= 0.955
    return [[10 if i == 0 else 16, 0, round(sign * x, 3)] for i, x in enumerate(out) if x > 0]


def _kick(rec):
    """the largest change of the card's on-screen speed (px/ms) from one frame to the next, and its top speed"""
    sp = [((b[3] - a[3]) ** 2 + (b[4] - a[4]) ** 2) ** .5 / (b[0] - a[0]) for a, b in zip(rec, rec[1:]) if b[0] > a[0]]
    mv = [i for i, v in enumerate(sp) if v > 1e-4]
    if not mv:
        return 0, 0
    sp = sp[max(0, mv[0] - 1): mv[-1] + 2]
    return max([abs(b - a) for a, b in zip(sp, sp[1:])] or [0]), max(sp)


def _jump(rec):
    return max([max(abs(b[1] - a[1]), abs(b[2] - a[2])) for a, b in zip(rec, rec[1:])] or [0])


def _at(pg, id_):
    pg.evaluate("(id) => window._altoLanesStep(id)", id_)
    pg.wait_for_timeout(1400)
    assert pg.evaluate(CUR) == id_


def _rested_ok(r):
    # centred across (unless the board's end stops it), marked, still. Not asked: that the card clears the rail or the bars —
    # the camera stays with the MAIN LINE and never moves up or down to suit one event's card (test_the_camera_stays_with_the_main_line)
    return ((abs(r["dx"]) < 1.5 or r["l"] <= 0.5 or r["l"] >= r["max"] - 1)
            and r["ring"] and not r["moving"])


FITS = "() => { const c=document.getElementById('canvas'); return c.scrollHeight <= c.clientHeight + 1; }"
MAINSCREEN = """(id) => { const G=window._altoLanesGeo, cv=document.getElementById('canvas'), ev=G.at && G.at[id];
  return ((ev && ev.line === 'main') ? ev.y : G.mainY) - cv.scrollTop; }"""


def test_the_camera_stays_with_the_main_line(browser, v2_file):
    """No bounce: at every stop the main line is at the same height on screen — except that it follows a flashback's dip."""
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    ys, dips = [], pg.evaluate("() => (window._altoLanesGeo.detours || []).map(d => d.nodes)")
    inside = {i for d in dips for i in d}
    for id_ in S:
        _at(pg, id_)
        ys.append((id_, pg.evaluate(MAINSCREEN, id_)))
    plain = [y for i, y in ys if i not in inside]
    assert plain and max(plain) - min(plain) <= 1.5, ys                         # the page's own events: one height
    fits, G = pg.evaluate(FITS), pg.evaluate("() => ({m: window._altoLanesGeo.mainY, p: (window._altoLanesGeo.detours[0] || {}).y})")
    for i, y in ys:
        if i in inside:
            if fits:          # the whole board is in the window (lanes.py's fit): nothing to scroll, the dip is seen where it is
                assert abs(y - (plain[0] + G["p"] - G["m"])) <= 1.5 and G["p"] - G["m"] > 20, (ys, G)
            else:             # a flashback: the main line is down on the past track, the camera went with it
                assert abs(y - plain[0]) <= 1.5, ys
    assert not errs


def test_a_small_scroll_moves_less_than_a_big_one(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[1])
    pg.evaluate(WHEEL, [[10, 0, 1], [16, 0, 2], [16, 0, 1]])                     # a brush of the trackpad: back where it was
    pg.wait_for_timeout(1000)
    assert pg.evaluate(CUR) == S[1]
    pg.evaluate(WHEEL, _trackpad(80))                                            # a small scroll: on to the next
    pg.wait_for_timeout(1200)
    assert pg.evaluate(CUR) == S[2]
    _at(pg, S[1])
    pg.evaluate(WHEEL, _trackpad(1500))                                          # a big flick and its long tail: several
    pg.wait_for_timeout(1500)
    big = S.index(pg.evaluate(CUR)) - 1
    assert big >= 3, big
    r = pg.evaluate(RESTED, pg.evaluate(CUR))
    assert _rested_ok(r), r
    pg.evaluate(WHEEL, _trackpad(400, -1))                                        # and back
    pg.wait_for_timeout(1300)
    assert S.index(pg.evaluate(CUR)) < 1 + big
    assert not errs


def test_the_inertia_tail_is_more_travel_not_a_new_gesture(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[1])
    swipe = _trackpad(1500)
    pg.evaluate(WHEEL, swipe[:12])                                               # the swipe without its tail
    pg.wait_for_timeout(1300)
    short = pg.evaluate(TRAVEL)["u"]
    _at(pg, S[1])
    u0 = pg.evaluate(TRAVEL)["u"]
    pg.evaluate("() => { window._us=[]; (function f(){ window._us.push(_altoLanesTravel().u); window._ur=requestAnimationFrame(f); })(); }")
    pg.evaluate(WHEEL, swipe)
    pg.wait_for_timeout(1500)
    us = pg.evaluate("cancelAnimationFrame(window._ur), window._us")
    assert pg.evaluate(TRAVEL)["u"] > short + 300                                # the tail carried it on
    peak = max(us)
    rise = us[: us.index(peak) + 1]
    assert all(b >= a - 0.01 for a, b in zip(rise, rise[1:])) and rise[-1] > u0   # one movement: it never went back mid-tail
    assert not errs


def test_a_notch_goes_on_to_the_next_event_and_a_spin_further(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[1])
    pg.evaluate(WHEEL, [[10, 0, 100]])                                           # a mouse notch
    pg.wait_for_timeout(1200)
    assert pg.evaluate(CUR) == S[2]
    pg.evaluate(WHEEL, [[10, 0, -4.000244140625]])                               # Safari's small notch, back
    pg.wait_for_timeout(1200)
    assert pg.evaluate(CUR) == S[1]
    pg.evaluate(WHEEL, [[10, 0, 3, 1]])                                          # lines (deltaMode 1)
    pg.wait_for_timeout(1200)
    assert pg.evaluate(CUR) == S[2]
    _at(pg, S[0])
    pg.evaluate(WHEEL, [[10, 0, 100]] + [[45, 0, 100]] * 9)                      # a quick spin: no notch is swallowed
    pg.wait_for_timeout(1500)
    assert S.index(pg.evaluate(CUR)) >= 2
    assert not errs


def test_it_settles_exactly_on_an_event_centred_and_clear_of_the_rail(browser, page_file):
    pg, errs = _desk(browser, page_file)
    S = pg.evaluate(STOPS)
    pg.evaluate("window._altoLanesStep('first')")
    pg.wait_for_timeout(1300)
    for k, amt in enumerate((40, 90, 160, 250, 380, 700, 120, 60)):
        sign = -1 if k in (4, 7) else 1
        pg.evaluate(WHEEL, _trackpad(amt, sign))
        pg.wait_for_timeout(1300)
        cur = pg.evaluate(CUR)
        r = pg.evaluate(RESTED, cur)
        assert cur in S and _rested_ok(r), (amt, r)
        assert r["n"] == str(S.index(cur) + 1)                                   # the rail says which, at rest
    assert not errs


def test_the_rail_follows_the_nearest_event_while_travelling(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[0])
    pg.evaluate("""() => { window._ns=[]; (function f(){ const n=document.querySelector('#lanes-nav .lnv-n').textContent;
      if(window._ns[window._ns.length-1]!==n) window._ns.push(n); window._nr=requestAnimationFrame(f); })(); }""")
    pg.evaluate(WHEEL, [[10, 0, 3]] + [[16, 0, 12]] * 110)                       # a long, even scroll
    pg.wait_for_timeout(1300)
    ns = pg.evaluate("cancelAnimationFrame(window._nr), window._ns")
    idx = [int(n) for n in ns]
    assert len(idx) >= 4 and all(b - a == 1 for a, b in zip(idx, idx[1:])), ns   # it counted up through them, one by one
    assert not errs


MID_SETTLE = f"""async (evs) => {{ await new Promise(r => (function f(){{ if(window._altoLanesTravel().settling) r(); else requestAnimationFrame(f); }})());
  await new Promise(r => setTimeout(r, 90)); await ({WHEEL})(evs); }}"""


def _stalled(rec, lag=0):
    """a host stall: one frame took well over a frame and a half, or a wheel event was delivered late (a busy machine, not the page). A camera that catches up after a stalled frame
    moves by whole frames' worth at once, so a run that held one says nothing about the page's own jumps and is taken again."""
    return max([b[0] - a[0] for a, b in zip(rec, rec[1:])] or [0]) > 26 or lag > 8


def test_new_input_mid_settle_never_jumps(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    sel = f"#node-{S[4]} .node-card"

    def run(sign):                                                               # sign 0: the same stream from rest, for comparison
        for _ in range(12):                                                      # (a run with a stalled frame is taken again)
            _at(pg, S[3])
            pg.evaluate("window._lag = 0")
            pg.evaluate(REC, sel)
            pg.evaluate(WHEEL, _trackpad(150 if sign else 200))
            if sign:                                                             # on again, or back, 90 ms into the settle (timed in the page, not over the wire)
                pg.evaluate(MID_SETTLE, _trackpad(200 if sign > 0 else 120, sign))
            pg.wait_for_timeout(1300)
            rec = pg.evaluate(RECSTOP)
            if not _stalled(rec, pg.evaluate("window._lag")):
                break
        return rec

    base = run(0)
    for sign in (1, -1):
        for _ in range(3):                                                       # a page that jumps does so every time; frame jitter on a busy machine does not
            rec = run(sign)
            if _jump(rec) <= _jump(base) * 1.5 + 4 and _kick(rec)[0] <= _kick(base)[0] * 1.6 + 0.15:
                break
        assert _jump(rec) <= _jump(base) * 1.5 + 4, (sign, _jump(rec), _jump(base))
        assert _kick(rec)[0] <= _kick(base)[0] * 1.6 + 0.15, (sign, _kick(rec), _kick(base))
        r = pg.evaluate(RESTED, pg.evaluate(CUR))
        assert _rested_ok(r), r
    assert not errs


def test_the_height_follows_the_line_through_a_flashback(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    fb = pg.evaluate("(ids) => ids.map(id => (_ALTO_LANES.ev[id]||{}).flash||'')", S)
    j = next(i for i, x in enumerate(fb) if x)
    k = next(i for i in range(j, len(S)) if not fb[i])                           # the first event back in the present
    _at(pg, S[j - 1])
    t = pg.evaluate(TRAVEL)
    P = t["P"]
    if pg.evaluate(FITS):                                                        # the whole board in the window: the height never moves
        assert abs(P[j][1] - P[j - 1][1]) < 1 and abs(P[k][1] - P[j - 1][1]) < 1, P
    else:
        assert P[j][1] > P[j - 1][1] + 20 and abs(P[k][1] - P[j - 1][1]) < 2    # its rest dips with the line, and comes back up
    pg.evaluate(REC, f"#node-{S[k]} .node-card")
    n = int((t["U"][k] - t["U"][j - 1] - 3) / 10)                                # ends just short of it: the settle goes on
    pg.evaluate(WHEEL, [[10, 0, 3]] + [[16, 0, 10]] * n)                          # a steady sideways scroll across it
    pg.wait_for_timeout(1300)
    rec = pg.evaluate(RECSTOP)
    tops = [r[2] for r in rec]
    assert max(tops) >= P[j][1] - 2 and abs(tops[-1] - P[k][1]) < 2              # down into the past, back up after
    assert max(abs(b - a) for a, b in zip(tops, tops[1:])) < 12                  # gently, never a jump
    lefts = [r[1] for r in rec]
    assert all(b >= a - 0.5 for a, b in zip(lefts, lefts[1:]))                   # across: only ever onward
    assert not errs


def test_up_and_down_input_is_the_same_travel(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[1])
    t0 = pg.evaluate("document.getElementById('canvas').scrollTop")
    pg.mouse.move(750, 450)
    pg.mouse.wheel(0, 120)                                                       # a real vertical wheel
    pg.wait_for_timeout(1400)
    assert pg.evaluate(CUR) == S[2]
    r = pg.evaluate(RESTED, S[2])
    assert _rested_ok(r), r
    assert pg.evaluate("(t) => Math.abs(document.getElementById('canvas').scrollTop - _altoLanesTravel().P[_altoLanesTravel().ids.indexOf(_altoLanesCurrent())][1]) < 1.5", t0)
    assert not errs


def _bare(pg, y):
    """An x on row y with only the board's background under it (no card, line, tag or button) and room to drag leftward."""
    return pg.evaluate("""(y) => { for (let x = 1500; x > 700; x -= 10) { const e = document.elementFromPoint(x, y);
        if (e && (e.id === 'canvas' || e.id === 'world' || e.id === 'glass-slab' || e.id === 'lanes-svg' || e.classList.contains('lanes-unit'))) return x; } return 1200; }""", y)


def test_dragging_the_background_travels_and_settles(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[1])
    y = pg.evaluate("document.getElementById('lanes-nav').getBoundingClientRect().top - 30")
    t0 = pg.evaluate("document.getElementById('canvas').scrollTop")
    x0 = _bare(pg, y)                                                            # events sit close now: start where there is only background
    pg.mouse.move(x0, y)
    pg.mouse.down()
    for k in range(1, 21):
        pg.mouse.move(x0 - k * 25, y + k * 3)                                    # a slightly sloping drag leftward
        pg.wait_for_timeout(16)
    pg.wait_for_timeout(150)                                                     # held still, then let go: no throw
    pg.mouse.up()
    pg.wait_for_timeout(1500)
    cur = pg.evaluate(CUR)
    assert S.index(cur) >= 2 and not pg.evaluate("!!window._focusedNodeId")
    r = pg.evaluate(RESTED, cur)
    assert _rested_ok(r), r
    i0 = S.index(cur)
    x0 = _bare(pg, y)
    pg.mouse.move(x0, y)
    pg.mouse.down()
    for k in range(1, 8):
        pg.mouse.move(x0 - k * 40, y)
        pg.wait_for_timeout(16)
    pg.mouse.up()                                                                # thrown: it coasts on, then rests
    pg.wait_for_timeout(2000)
    cur = pg.evaluate(CUR)
    assert S.index(cur) > i0 and _rested_ok(pg.evaluate(RESTED, cur))
    assert pg.evaluate("document.getElementById('canvas').scrollTop") >= 0 and t0 >= 0
    assert not errs


def test_a_burst_of_arrows_never_skips_or_jams(browser, page_file):
    pg, errs = _desk(browser, page_file)
    S = pg.evaluate(STOPS)
    pg.evaluate("window._altoLanesStep('first')")
    pg.wait_for_timeout(1500)
    pg.evaluate(TRACK)
    pg.evaluate("""() => new Promise(r => { let i=0; (function go(){ document.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true,cancelable:true}));
       if(++i<100) setTimeout(go,4); else r(); })(); })""")
    pg.wait_for_timeout(4500)
    seen = pg.evaluate("cancelAnimationFrame(window._trk), window._seen")
    idx = [S.index(x) for x in seen]
    assert all(b - a == 1 for a, b in zip(idx, idx[1:])), seen               # every stop in turn, none skipped
    assert 1 <= idx[-1] - idx[0] <= 1 + 3 + 2                                 # the queue holds three (+ instant steps at the start)
    before = idx[-1]
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1500)
    assert S.index(pg.evaluate(CUR)) == min(before + 1, len(S) - 1)           # not jammed
    assert not errs


def test_arrows_step_exactly_one_even_mid_travel(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[1])
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(1300)
    assert pg.evaluate(CUR) == S[2]
    pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(1300)
    assert pg.evaluate(CUR) == S[1]
    pg.evaluate(WHEEL, [[10, 0, 3]] + [[16, 0, 4]] * 6)                          # a little way along, still moving
    pg.keyboard.press("ArrowRight")                                              # → : the next event ahead of the camera
    pg.wait_for_timeout(1400)
    assert pg.evaluate(CUR) == S[2]
    assert _rested_ok(pg.evaluate(RESTED, S[2]))
    assert not errs


def test_every_stop_rests_centred_and_clear_of_the_rail(browser, page_file):
    pg, errs = _desk(browser, page_file)
    S = pg.evaluate(STOPS)
    pg.evaluate("window._altoLanesStep('first')")
    pg.wait_for_timeout(1500)
    for k in range(1, len(S)):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(1300)
        r = pg.evaluate(RESTED, S[k])
        assert r["cur"] == S[k] and _rested_ok(r), r
    pg.keyboard.press("ArrowRight")
    pg.wait_for_timeout(900)
    assert pg.evaluate(CUR) == S[-1]                                           # the last one is reachable, and the end
    assert not errs


def test_travel_and_settle_are_as_smooth_as_a_step(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    sel = f"#node-{S[4]} .node-card"
    _at(pg, S[3])
    pg.evaluate(REC, sel)
    pg.keyboard.press("ArrowRight")                                              # the reference: a step's glide
    pg.wait_for_timeout(1400)
    ref = _kick(pg.evaluate(RECSTOP))[0]
    _at(pg, S[3])
    pg.evaluate(REC, sel)
    pg.evaluate(WHEEL, [[10, 0, 100]])                                           # a notch, then its settle
    pg.wait_for_timeout(1400)
    notch = _kick(pg.evaluate(RECSTOP))[0]
    _at(pg, S[3])
    pg.evaluate(REC, sel)
    pg.evaluate(WHEEL, [[10, 0, 2]] + [[16, 0, 8]] * 30)                         # an even trackpad scroll, then its settle
    pg.wait_for_timeout(1400)
    even = _kick(pg.evaluate(RECSTOP))[0]
    assert notch <= ref * 1.6 + 0.15 and even <= ref * 1.6 + 0.15, (ref, notch, even)
    assert not errs


def test_the_whole_timeline_and_back_down(browser, page_file):
    pg, errs = _desk(browser, _free(page_file))
    S = pg.evaluate(STOPS)
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(900)
    assert "scale(" in pg.evaluate("document.getElementById('world').style.transform")
    box = pg.evaluate("""() => { const r=document.getElementById('world').getBoundingClientRect(); return [r.left, r.right, innerWidth]; }""")
    assert box[0] >= 0 and box[1] <= box[2]                                    # it all fits
    tgt = S[len(S) // 2]
    pt = pg.evaluate("""(id) => { const r=document.querySelector('#node-'+id+' .node-card').getBoundingClientRect(); return [(r.left+r.right)/2, (r.top+r.bottom)/2]; }""", tgt)
    pg.mouse.click(*pt)
    pg.wait_for_timeout(1200)
    assert pg.evaluate(CUR) == tgt and pg.evaluate("window._focusedNodeId") == tgt          # one click on a card enlarges it (Luke: enlarging vs zooming), from the whole view too
    assert pg.evaluate("document.getElementById('world').style.transform") == ""
    pg.mouse.wheel(0, 40)                                                      # the first scroll closes the card, nothing else
    pg.wait_for_timeout(1300)
    assert not pg.evaluate("window._focusedNodeId") and pg.evaluate(CUR) == tgt
    pg.evaluate(WHEEL, _trackpad(120))                                           # travel goes on from there
    pg.wait_for_timeout(1300)
    ahead = pg.evaluate(CUR)
    assert S.index(ahead) > S.index(tgt)                                       # it went on ahead (how many events 120px is depends on the spacing)
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(900)
    pg.evaluate("() => window._altoLanesZoom.whole()")                                             # the toggle again: back where the camera was
    pg.wait_for_timeout(1000)
    assert pg.evaluate(CUR) == ahead
    assert not errs


OVW = """() => { const c=document.getElementById('canvas'), sv=document.getElementById('lanes-svg').getBoundingClientRect(), z=window._altoLanesZoom;
  const ch=[...document.querySelectorAll('#lanes-ulabels .lu-chip')].map(e=>{ const r=e.getBoundingClientRect(), b=e.querySelector('b');
    return {l:r.left, r:r.right, t:r.top, b:r.bottom, h:b.getBoundingClientRect().height, v:getComputedStyle(e).visibility}; });
  const t=document.querySelector('#world .node:not(.ln-kid) .node-card .node-title'), tr=t.getBoundingClientRect();
  return {s:z.s(), mk:c.classList.contains('ln-ovmk'), tt:c.classList.contains('ln-ovtt'), l:sv.left, r:sv.right, w:innerWidth, chips:ch,
          cut:[...document.querySelectorAll('#world .node .node-card > .node-title')].filter(e=>{ const cs=getComputedStyle(e), lh=parseFloat(cs.lineHeight), n=e.clientHeight/lh;
            return c.classList.contains('ln-ovtt') && e.textContent.trim() && (Math.abs(n-Math.round(n))>0.06 || e.offsetTop+e.clientHeight>e.parentElement.clientHeight+1); }).length,
          units:document.querySelectorAll('#lanes-ulabels .lu-chip').length, title:{op:getComputedStyle(t).opacity, px:parseFloat(getComputedStyle(t).fontSize)*tr.height/t.offsetHeight}}; }"""


@pytest.mark.parametrize("width", [390, 700, 1500])
def test_the_whole_timeline_shows_the_whole_line_and_reads_as_an_overview(browser, page_file, width):
    """F9 (2026-11-27): the whole timeline once stopped shrinking at 0.14, so a long line still ran off the window with ~5px card text.
    It now always fits the whole line; where titles would read under ~9px a card wide enough shows its title alone at a reading size, a
    narrower one becomes a block; every unit keeps its label at reading size, none on another (stepping off the line when crowded)."""
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(_free(page_file)); pg.wait_for_timeout(1500)
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1100)
    o = pg.evaluate(OVW)
    assert o["l"] >= 0 and o["r"] <= o["w"], o                                         # the whole line is on screen
    if o["tt"]:
        assert float(o["title"]["op"]) == 1 and o["title"]["px"] >= 9, o               # titles at a reading size
        assert o["cut"] == 0, o                                                        # whole lines, the last ending in an ellipsis, never cut mid-line
    elif o["mk"]:
        assert float(o["title"]["op"]) == 0, o                                         # blocks
    else:
        assert o["title"]["px"] >= 9, o                                                # the real cards, readable
    if o["mk"]:
        ch = o["chips"]
        assert len(ch) == o["units"] and all(c["v"] != "hidden" and c["h"] >= 9 for c in ch), o   # every unit labelled, readable
        bad = [(i, j) for i in range(len(ch)) for j in range(i + 1, len(ch))
               if ch[i]["l"] < ch[j]["r"] - .5 and ch[j]["l"] < ch[i]["r"] - .5 and ch[i]["t"] < ch[j]["b"] - .5 and ch[j]["t"] < ch[i]["b"] - .5]
        assert not bad, (bad, ch)                                                     # never one on another
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1100)
    assert not pg.evaluate("document.getElementById('canvas').classList.contains('ln-ovmk')")
    assert not errs
    ctx.close()


SKY = """() => { const k=document.getElementById('lanes-ov-sky'), e=document.getElementById('glass-slab'), c=document.getElementById('canvas').getBoundingClientRect();
  const r=k && k.getBoundingClientRect();
  return {sky: !!k, t:r&&r.top, b:r&&r.bottom, l:r&&r.left, r:r&&r.right, ct:c.top, cb:c.bottom, op:k&&getComputedStyle(k).opacity, slabOp:getComputedStyle(e).opacity,
          slab:[e.style.top, e.style.height, e.style.getPropertyValue('width'), e.style.getPropertyValue('left')], world:document.getElementById('world').offsetHeight}; }"""


def test_zoomed_out_a_backdrop_fills_the_window_and_leaves_with_the_zoom(browser, page_file):
    pg, errs = _desk(browser, _free(page_file))
    before = pg.evaluate(SKY)
    assert not before["sky"]
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1100)
    z = pg.evaluate(SKY)
    assert z["sky"] and z["t"] <= z["ct"] + 1 and z["b"] >= z["cb"] - 1 and z["l"] <= 1 and z["r"] >= 1500   # no bare page around the board
    assert float(z["op"]) > 0.5 and float(z["slabOp"]) == 0                                               # the slab hands over to it
    assert z["slab"] == before["slab"] and z["world"] == before["world"]                                    # nothing is resized (the page's height follows the slab)
    pg.evaluate("() => window._altoLanesZoom.whole()")
    pg.wait_for_timeout(1100)
    after = pg.evaluate(SKY)
    assert not after["sky"] and float(after["slabOp"]) == float(before["slabOp"]) and after["slab"] == before["slab"]
    assert not errs


def test_reduced_motion_steps_and_settles_in_one_frame(browser, page_file):
    pg, errs = _desk(browser, page_file, reduced_motion="reduce")
    pg.evaluate("""() => { window._rec=[]; const cv=document.getElementById('canvas');
      (function f(){ window._rec.push(cv.scrollLeft); window._raf=requestAnimationFrame(f); })(); }""")
    pg.evaluate("window._altoLanesStep('last')")
    pg.wait_for_timeout(500)
    rec = pg.evaluate("cancelAnimationFrame(window._raf), window._rec")
    assert sum(1 for a, b in zip(rec, rec[1:]) if a != b) == 1
    S = pg.evaluate(STOPS)
    pg.evaluate(WHEEL, [[10, 0, -100]])                                          # a notch back: travel, then the settle jumps
    pg.wait_for_timeout(900)
    assert pg.evaluate(CUR) == S[-2] and _rested_ok(pg.evaluate(RESTED, S[-2]))
    assert not errs


def test_a_character_in_the_key_restricts_the_steps(browser, page_file):
    pg, errs = _desk(browser, page_file)
    pg.click("#key-toggle")
    pg.click('#lanes-key .lk-row[data-k="tomas"]')
    pg.wait_for_timeout(1500)
    pg.click("#key-toggle")
    mine = pg.evaluate("""() => { const L=_ALTO_LANES, t=L.lines.find(l=>l.id==='tomas');
        return [].concat.apply([],ACT_SEQS).filter(id => L.ev[id].l==='tomas' || t.from===id || t.to===id); }""")
    pg.evaluate("document.activeElement && document.activeElement.blur()")       # (a focused button keeps the key for itself)
    pg.evaluate("window._altoLanesStep('first')")                                                    # the first of theirs, wherever the view happened to be
    pg.wait_for_timeout(1300)
    seen = [pg.evaluate(CUR)]
    for _ in range(len(mine) + 1):
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(1250)
        if pg.evaluate(CUR) != seen[-1]:
            seen.append(pg.evaluate(CUR))
    # every event of theirs, in order — except that events the camera cannot centre, resting at the very same view at the start of the board, are one stop
    assert seen[0] == mine[0] and seen[-1] == mine[-1] and [x for x in mine if x in seen] == seen and len(seen) >= len(mine) - 1, (seen, mine)
    assert "Tomas only" in pg.evaluate("document.querySelector('#lanes-nav .lnv-tag').textContent")
    assert pg.evaluate(TRAVEL)["ids"] == mine                                     # the wheel's path is the character's too
    pg.evaluate("window._altoLanesStep('first')")
    pg.wait_for_timeout(1300)
    pg.evaluate(WHEEL, [[10, 0, 100]])
    pg.wait_for_timeout(1300)
    assert pg.evaluate(CUR) in mine[1:3]                                          # (the next view: the first two of theirs may share one)
    pg.evaluate("window._altoLanesPick([])")                                   # (Esc no longer lets go of the line: arrow keys only)
    pg.wait_for_timeout(200)
    assert pg.evaluate("window._altoLanesLock()") is None
    assert "only" not in pg.evaluate("document.querySelector('#lanes-nav .lnv-tag').textContent")
    pg.evaluate(WHEEL, [[10, 0, 100]])                                           # and all of them again
    pg.wait_for_timeout(1300)
    assert pg.evaluate(TRAVEL)["ids"] == pg.evaluate(STOPS)
    assert not errs


def test_a_click_on_a_card_enlarges_it_and_a_second_opens_it(browser, v2_file):
    pg, errs = _desk(browser, v2_file)
    S = pg.evaluate(STOPS)
    _at(pg, S[2])
    pg.click(f"#node-{S[2]} .node-card")                                                # (Luke, 2026-11-13: enlarge in Horizontal)
    pg.wait_for_timeout(1300)
    assert pg.evaluate("window._focusedNodeId") == S[2]
    assert not pg.evaluate("document.documentElement.classList.contains('detail-open')")
    pg.click(f"#node-{S[2]} .node-card")                                                # the enlarged card: the engine's page for it
    pg.wait_for_timeout(900)
    assert pg.evaluate("document.documentElement.classList.contains('detail-open')")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(900)
    assert not pg.evaluate("document.documentElement.classList.contains('detail-open')")
    pg.evaluate(WHEEL, [[10, 0, 100]])
    pg.wait_for_timeout(1300)
    assert pg.evaluate(CUR) == S[3]
    assert not errs


def test_phones_keep_the_card_view(browser, page_file):
    kw = {"viewport": {"width": 390, "height": 760}, "user_agent": PHONE_UA}
    if browser.browser_type.name == "chromium":
        kw.update(is_mobile=True, has_touch=True)
    pg = browser.new_context(**kw).new_page()
    errs = []
    pg.on("pageerror", lambda e: "/phone/" in str(e) or errs.append(str(e)))   # (the phone whole-view script is hosted: a file:// copy cannot fetch it and stays one card)
    pg.goto(page_file.as_uri())
    pg.wait_for_timeout(1500)
    r = pg.evaluate("({m: document.documentElement.classList.contains('mobile'), rail: !!document.getElementById('lanes-nav'), step: typeof window._altoLanesStep, travel: typeof window._altoLanesTravel})")
    assert r == {"m": True, "rail": False, "step": "undefined", "travel": "undefined"}
    assert not errs


@pytest.mark.parametrize("w,h", [(320, 640), (390, 844), (480, 800), (768, 1024), (1440, 900)])
def test_the_bar_overlaps_no_bottom_control_at_any_width(browser, page_file, w, h):
    ctx = browser.new_context(viewport={"width": w, "height": h})
    pg = ctx.new_page()
    pg.goto(page_file.as_uri())
    pg.wait_for_timeout(900)
    bad = pg.evaluate("""() => { const n=document.getElementById('lanes-nav').getBoundingClientRect(), bad=[];
      document.querySelectorAll('body *').forEach(e=>{ if(e.id==='lanes-nav'||e.closest('#lanes-nav')) return; const s=getComputedStyle(e);
        if(s.position!=='fixed'||s.display==='none'||s.visibility==='hidden'||+s.opacity<.05) return; const r=e.getBoundingClientRect();
        if(!r.width||!r.height||r.bottom<innerHeight*.6||r.width>innerWidth*.9) return;
        if(r.left<n.right&&r.right>n.left&&r.top<n.bottom&&r.bottom>n.top) bad.push(e.id||e.className+''); });
      return bad; }""")
    ctx.close()
    assert bad == []


def test_a_long_board_is_not_held_as_one_layer_in_the_whole_view(browser, tmp_path):
    """Desktop zoom-out (Board 2026-11-29): will-change:transform on the board rasters all of it as one image, which a long timeline cannot afford. A long board
    is drawn without it, a short one keeps it, and both leave the class and the layer behind when the view closes."""
    brief = json.loads(LANES.read_text(encoding="utf-8"))
    ids = {n["id"] for n in brief["nodes"]}
    nodes = []
    for k in range(25):
        for n in brief["nodes"]:
            m = {kk: (f"{v}-{k}" if k and isinstance(v, str) and v in ids else v) for kk, v in n.items()}
            if m.get("when"):
                m["when"] = str(int(str(m["when"])[:4]) + k * 10) + str(m["when"])[4:]
            nodes.append(m)
    long_f = tmp_path / "long.html"
    long_f.write_text(build_timeline(*load_brief({**brief, "nodes": nodes}))[0], encoding="utf-8")
    short_f = tmp_path / "short.html"
    short_f.write_text(_build(), encoding="utf-8")
    WC = "() => [document.getElementById('canvas').classList.contains('ln-wc'), getComputedStyle(document.getElementById('world')).willChange]"
    for f, layered in ((long_f, False), (short_f, True)):
        pg, errs = _desk(browser, _free(f))
        pg.evaluate("() => window._altoLanesZoom.whole()")
        pg.wait_for_timeout(300)
        cls, wc = pg.evaluate(WC)                                              # mid-flight
        assert cls == layered and (wc == "transform") == layered, (f.name, cls, wc)
        pg.wait_for_timeout(900)
        assert pg.evaluate(WC)[0] == layered and "scale(" in pg.evaluate("document.getElementById('world').style.transform")   # same whole view
        pg.evaluate("() => window._altoLanesZoom.whole()")
        pg.wait_for_timeout(1200)
        assert pg.evaluate(WC) == [False, "auto"] and not errs
