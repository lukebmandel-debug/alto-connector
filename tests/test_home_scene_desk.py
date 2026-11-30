"""The desktop homepage's Scene button is back where it stood before 1.9.312, alone on the right edge halfway down, 20px or more in,
and the bottom-right row closes up flush to the right edge: no empty slot where Scene was (Luke 2026-11-29: "put scene toggle on desktop
homepage back where it normally is and move the remaining toggles on the bottom right over to the right one spot to take the place of
scene toggle"). Phones keep Scene in their row. WebKit."""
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



GEO = """() => { const vis = e => e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && +getComputedStyle(e).opacity > .5;
  const r = e => { const q = e.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; };
  const s = document.getElementById('bg-toggle');
  const row = [...document.querySelectorAll('#search-btn, #bin-btn, #info-btn, #mode-toggle')].filter(vis).map(e => [e.id, r(e)]).sort((a, b) => a[1][0] - b[1][0]);
  return {w: innerWidth, h: innerHeight, scene: vis(s) ? r(s) : null, row}; }"""


def _open(site, style, size):
    b, base = site
    kw = {"d1440": dict(viewport={"width": 1440, "height": 900}), "d1024": dict(viewport={"width": 1024, "height": 700}),
          "p390": dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA),
          "l844": dict(viewport={"width": 844, "height": 390}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent=UA)}[size]
    ctx = b.new_context(**kw)
    ctx.add_init_script("localStorage.setItem('alto-bg-home-v1-style', '%s')" % style)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/h.html")
    pg.wait_for_timeout(2000)
    g = pg.evaluate(GEO)
    return ctx, pg, g, errs


@pytest.mark.parametrize("size", ["d1440", "d1024"])
@pytest.mark.parametrize("style", ["classic", "retro", "holo"])
def test_on_a_computer_scene_is_alone_on_the_right_edge_and_the_row_is_flush(site, style, size):
    ctx, pg, g, errs = _open(site, style, size)
    try:
        assert not errs, errs
        s, row = g["scene"], g["row"]
        assert s, "the Scene button is shown"
        assert abs((s[1] + s[3]) / 2 - g["h"] / 2) <= 3, ("halfway down", s, g["h"])
        assert g["w"] - s[2] >= 19 and g["w"] - s[2] <= 40, ("20px in from the right edge (19.2 at a zoomed width, as the row)", s)
        assert row, g
        last = row[-1][1]
        assert abs((g["w"] - last[2]) - (g["w"] - s[2])) <= 2, ("the row ends on Scene's right edge line: no empty slot", row, s)
        gaps = [row[i + 1][1][0] - row[i][1][2] for i in range(len(row) - 1)]
        assert not gaps or max(gaps) - min(gaps) <= 2, ("even gaps, no hole in the row", row)
        assert not any(q[1][1] < s[3] and s[1] < q[1][3] for q in row), "Scene is not in the row"
        # the panel opens beside the button, clear of it
        pg.evaluate("() => document.getElementById('bg-toggle').click()")
        pg.wait_for_timeout(600)
        p = pg.evaluate("() => { const q = document.getElementById('bg-panel').getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; }")
        assert p[2] <= s[0] - 4 and p[0] >= 0 and p[1] >= 0 and p[3] <= g["h"], (p, s)
    finally:
        ctx.close()


@pytest.mark.parametrize("style", ["classic", "retro", "holo"])
def test_a_phone_keeps_scene_in_its_row(site, style):
    for size in ("p390", "l844"):
        ctx, pg, g, errs = _open(site, style, size)
        try:
            assert not errs, errs
            s = g["scene"]
            assert s, (size, g)
            if size == "p390":
                assert s[1] < 200, ("in the top row", s)
            else:
                assert any(abs(q[1][1] - s[1]) <= 3 for q in g["row"]), ("in the bottom row on its side", s, g["row"])
        finally:
            ctx.close()
