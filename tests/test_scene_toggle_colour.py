"""The Scene button looks like its neighbours (Luke 2026-11-29: "Stop making scene toggle different color/highlight everywhere"). It was
marked active whenever a background other than the default was chosen, so it wore the accent (Classic), a lit plate (Holo) or the
gold fill of an active rail button (Retro) for as long as that background stayed. Now it is lit only while its sheet is open, as its
neighbours are. A background is chosen as a person would, through the picker; then the button is read beside every button of its
own group: the side rail's on a timeline, the corner row's on the homepage. WebKit."""
import functools
import http.server
import json
import threading
from pathlib import Path

import pytest

from alto.build import holo, pages, phone, phone_minimal, retro
from alto.build.builder import build_timeline, load_brief

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")
BRIEF = json.loads((Path(__file__).resolve().parent.parent / "samples" / "outline_brief.json").read_text())
TID = BRIEF["brief"]["timeline_id"]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("no Playwright")
    d = tmp_path_factory.mktemp("scene")
    (d / "t.html").write_text(build_timeline(*load_brief(json.loads(json.dumps(BRIEF))))[0], encoding="utf-8")
    (d / "h.html").write_text(pages.build_home([{"name": "Law", "pid": "p", "courses": [
        {"title": "Torts", "href": "t.html", "sub": "3 units", "courseId": "a", "units": ["#4a9eff"]}]}]), encoding="utf-8")
    for fn, sub in ((phone.phone_asset, "phone"), (phone_minimal.phone_min_asset, "phone"), (retro.retro_asset, "retro"), (holo.holo_asset, "holo")):
        (d / sub).mkdir(exist_ok=True)
        n, t = fn()
        (d / sub / n).write_text(t, encoding="utf-8")
    quiet = type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a, **k: None})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(d)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{srv.server_address[1]}"
        b.close()
    srv.shutdown()


LOOK = """() => { const s = document.getElementById('bg-toggle'); const vis = e => e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && +getComputedStyle(e).opacity > .5;
  const grp = s.parentNode.id === 'tab-rail' ? [...s.parentNode.children] : [...document.querySelectorAll('#search-btn, #info-btn, #mode-toggle, #account-btn, #bin-btn')];
  const k = e => { const c = getComputedStyle(e); return {color: c.color, border: c.borderTopColor, bg: c.backgroundColor, img: c.backgroundImage}; };
  return {chosen: window._altoBgId || null, active: s.classList.contains('active'), shown: !!vis(s), scene: k(s),
    nbs: grp.filter(b => b !== s && b.tagName === 'BUTTON' && vis(b) && !b.matches('.active,.on,.open,[aria-pressed=true],[aria-expanded=true],.expanded')).map(b => [b.id, k(b)])}; }"""


@pytest.mark.parametrize("page,style,size", [(pg, st, sz) for pg in ("t", "h") for st in ("classic", "retro", "holo") for sz in ("d1440", "p390")
                                             if sz != "p390" or pg not in ("t", "h")])   # (a phone timeline and, since B-1129-HOMEBAR, a phone homepage have no Scene button: Scene is a MENU row)
def test_a_chosen_background_leaves_the_scene_button_like_its_neighbours(site, page, style, size):
    b, base = site
    kw = dict(viewport={"width": 1440, "height": 900}) if size == "d1440" else dict(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                                                                         is_mobile=True, has_touch=True, user_agent=UA)
    ctx = b.new_context(**kw)
    ctx.add_init_script("localStorage.setItem('%s', '%s')" % (f"alto-hl-{TID}-style" if page == "t" else "alto-bg-home-v1-style", style))
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/{page}.html")
    pg.wait_for_timeout(2500)
    pg.evaluate("() => document.getElementById('bg-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("""() => { const ts = [...document.querySelectorAll('#bg-panel .bg-tile[data-bg]')].filter(x => !x.classList.contains('active') && !/^(r:off|c:)$/.test(x.dataset.bg));
                           (ts[1] || ts[0]).click(); }""")
    pg.wait_for_timeout(600)
    pg.evaluate("() => document.getElementById('bg-close').click()")
    pg.wait_for_timeout(500)
    pg.mouse.move(5, 450)
    pg.wait_for_timeout(300)
    s = pg.evaluate(LOOK)
    ctx.close()
    assert not errs, errs
    assert s["shown"] and not s["active"], s
    if not (page == "h" and style == "retro"):                  # (Retro's homepage is plain black: nothing to choose)
        assert s["chosen"], s
    assert s["nbs"], s
    # the light / dark switch on the Classic homepage wears the text colour, every other corner button the muted one: Scene goes with the many
    nbs = [(i, n) for i, n in s["nbs"] if not (page == "h" and style == "classic" and i == "mode-toggle")]
    assert nbs, s
    for i, n in nbs:
        assert n == s["scene"], (i, n, s["scene"])
