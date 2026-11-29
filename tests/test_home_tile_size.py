"""One card size on the phone homepage (Luke 2026-11-29: "Try to standardize file boxes in mobile homepage, different ones are different sizes
currently"). Each project's grid made its rows as tall as its tallest card, so a project with a long title had taller cards than the next one.
On a phone (or any window up to 900 px wide) every card is now one size for its look, a title runs to at most three lines, and the card's
title, count and buttons all stay inside it. A computer's homepage is as it was. WebKit."""
import functools
import http.server
import json
import threading

import pytest

from alto.build import holo, pages, retro

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")
U = ["#4a9eff", "#e8a87c", "#a78bfa"]
PS = [dict(key="k1", title="Civ Pro", heading="Civil Procedure", project="Law", fmt="palace", tid="t1", units=U),
      dict(key="k2", title="Con Law", heading="Constitutional Law: Separation of Powers, Federalism and the Commerce Clause", project="Law", fmt="outline", tid="t2", units=U[:1]),
      dict(key="k3", title="Sys", heading="The Solar System", project="Law", fmt="system", tid="t3", units=[]),
      dict(key="k4", title="Torts", heading="Torts", project="Law", fmt="lanes", tid="t4", units=U, shareKey="s4"),
      dict(key="k5", title="Gatsby", heading="The Great Gatsby", project="Books", fmt="timeline", tid="t5", units=U),
      dict(key="k6", title="Evidence", heading="Evidence — Hearsay and its Exceptions", project="Books", fmt="world", tid="t6", units=U[:2])]
STUB = ("<script>window.AltoCloud={enabled:true,known:true,user:{uid:'u1',email:'a@b.c',displayName:'A'},listPages:()=>Promise.resolve(%s),"
        "listShared:()=>Promise.resolve([]),signOut:()=>Promise.resolve(),createTimeline:()=>Promise.resolve({}),signIn:()=>Promise.resolve(),"
        "getPage:()=>Promise.resolve(''),forgetShare:()=>Promise.resolve()};</script>" % json.dumps(PS))
COURSES = [{"name": "Course", "pid": "pc", "courses": [{"title": "Property", "href": "a.html", "sub": "3 units", "courseId": "a", "units": U},
           {"title": "Criminal Law and Procedure: the Fourth, Fifth and Sixth Amendments", "href": "b.html", "sub": "5 units", "courseId": "b", "units": U[:2]}]}]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("no Playwright")
    d = tmp_path_factory.mktemp("home")
    (d / "h.html").write_text(pages.build_home(COURSES).replace("<head>", "<head>" + STUB, 1), encoding="utf-8")
    for fn, sub in ((retro.retro_asset, "retro"), (holo.holo_asset, "holo")):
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
        yield b, f"http://127.0.0.1:{srv.server_address[1]}/h.html"
        b.close()
    srv.shutdown()


TILES = """() => [...document.querySelectorAll('.course-grid > .course-tile')].filter(t => t.getClientRects().length).map(t => {
  const r = t.getBoundingClientRect(), ti = t.querySelector('.tile-title'), lh = parseFloat(getComputedStyle(ti).lineHeight) || 20;
  const kids = [...t.querySelectorAll('.tile-title, .tile-sub, .t-units, .unit-strip, .tile-share, .tile-reports, .tile-more, .t-actions')].filter(e => e.getClientRects().length && getComputedStyle(e).display !== 'none').map(e => { const q = e.getBoundingClientRect(); return [e.className, q.top - r.top, r.bottom - q.bottom, q.left - r.left, r.right - q.right]; });
  return {t: ti.textContent.slice(0, 20), w: Math.round(r.width), h: Math.round(r.height), lines: Math.round(ti.getBoundingClientRect().height / lh), out: kids.filter(k => Math.min(k[1], k[2], k[3], k[4]) < -0.5)}; })"""


@pytest.mark.parametrize("style", ["classic", "retro", "holo"])
@pytest.mark.parametrize("w,h", [(390, 844), (844, 390), (375, 667)])
def test_every_card_on_a_phone_homepage_is_one_size(site, style, w, h):
    b, url = site
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)
    ctx.add_init_script("localStorage.setItem('alto-bg-home-v1-style', '%s')" % style)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(2500)
    t = pg.evaluate(TILES)
    ctx.close()
    assert not errs, errs
    assert len(t) >= 8, t                                                    # both kinds of card: a project's own and a signed-in page's
    assert len({(x["w"], x["h"]) for x in t}) == 1, sorted({(x["w"], x["h"], x["t"]) for x in t})
    assert all(x["lines"] <= 3 for x in t), [(x["t"], x["lines"]) for x in t]
    assert any(x["lines"] == 3 for x in t), t                                # (the long titles are held to three lines, not dropped)
    assert all(not x["out"] for x in t), [(x["t"], x["out"]) for x in t if x["out"]]
