"""The phone homepage's controls behind one Menu (home_bar.py, B-1129-HOMEBAR): upright a wide Search + a Menu tile, on its side one round button;
the sheet reaches every control (nothing is removed), its rows are 44 pt+, it keeps 20 px from the edges, it takes and gives back focus, and every
row does what its control does. The desktop page is untouched. Runs as an iPhone in WebKit (pw12, one process, env -u ALTO_ENV)."""
import http.server
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alto.build import palace_assets            # noqa: E402
from alto.build.pages import build_home         # noqa: E402
from alto.hosted import hosted_home             # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

HOME = {"name": "Law School", "pid": "p", "courses": [{"title": t, "href": f"t{i}.html", "sub": "3 units", "courseId": f"c{i}", "units": []}
                                                     for i, t in enumerate(["Contracts I", "Torts", "Civil Procedure"])]}
ALL = ["account-btn", "search-btn", "bg-toggle", "info-btn", "mode-toggle", "download-all", "hb-menu"]


@pytest.fixture(scope="module")
def env():
    if pw is None:
        pytest.skip("Playwright is not installed")
    page = hosted_home(build_home([HOME]))

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            p = self.path.split("?")[0]
            hit = ("text/html", page) if p == "/h.html" else ("text/javascript", "") if p == "/alto-cloud.js" else palace_assets.find(p)
            body = (hit[1] if hit else "no").encode("utf-8")
            self.send_response(200 if hit else 404)
            self.send_header("Content-Type", hit[0] if hit else "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        dev = dict(p.devices["iPhone 13"])
        dev.pop("default_browser_type", None)
        yield f"http://127.0.0.1:{srv.server_address[1]}/h.html", b, dev
        b.close()
    srv.shutdown()
    srv.server_close()


_SEEN = """(ids) => Object.fromEntries(ids.map(i => { const e = document.getElementById(i); if(!e) return [i, null]; const r = e.getBoundingClientRect();
  return [i, r.width > 0 && getComputedStyle(e).visibility != 'hidden' ? {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height} : null]; }))"""


def _open(env, size, look="classic", dark=False, desktop=False):
    url, b, dev = env
    kw = {"viewport": {"width": size[0], "height": size[1]}} if desktop else {**dev, "viewport": {"width": size[0], "height": size[1]}}
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    pg.goto(url, wait_until="load")
    pg.evaluate(f"localStorage.setItem('alto-theme-v1', '{'dark' if dark else 'light'}'); localStorage.setItem('alto-bg-home-v1-style', '{look}')")
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1500)
    return ctx, pg


def _seen(pg):
    return pg.evaluate(_SEEN, ALL)


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("size", [(390, 844), (375, 667)])
def test_upright_is_search_and_menu(env, look, size):
    ctx, pg = _open(env, size, look)
    try:
        s = _seen(pg)
        assert [k for k, v in s.items() if v] == ["search-btn", "hb-menu"], s
        m, q = s["hb-menu"], s["search-btn"]
        assert abs(m["w"] - 44) < .6 and abs(m["h"] - 44) < .6
        assert abs(size[0] - m["r"] - 20) < .6 and abs(q["l"] - 20) < .6, (m, q)
        assert q["h"] >= 43.5 and abs(q["t"] - m["t"]) < .6 and m["l"] - q["r"] >= 7.5, (m, q)
    finally:
        ctx.close()


@pytest.mark.parametrize("look,want", [("classic", ["account", "scene", "info", "mode"]), ("retro", ["account", "scene", "info"]),
                                       ("holo", ["account", "scene", "info"])])
@pytest.mark.parametrize("size", [(390, 844), (844, 390)])
def test_sheet_reaches_every_control_with_room(env, look, want, size):
    land = size[0] > size[1]
    ctx, pg = _open(env, size, look)
    try:
        pg.tap("#hb-menu")
        pg.wait_for_timeout(300)
        got = pg.evaluate("[...document.querySelectorAll('#hb-sheet button')].map(b => b.dataset.hb)")
        assert got == (["search", "account", "download"] + want[1:] if land else want), got
        assert pg.evaluate("document.activeElement.dataset.hb") == got[0]
        assert pg.get_attribute("#hb-menu", "aria-expanded") == "true"
        rows = pg.evaluate("[...document.querySelectorAll('#hb-sheet button')].map(b => { const r = b.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; })")
        for l, r, t, bt in rows:
            assert bt - t >= 44 and l >= 20 and r <= size[0] - 20 and t >= 0 and bt <= size[1] - 20, (l, r, t, bt)
        assert pg.evaluate("getComputedStyle(document.getElementById('hb-scrim')).display") == "block"
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        assert not pg.evaluate("document.documentElement.classList.contains('hb-open')")
        assert pg.evaluate("document.activeElement.id") == "hb-menu"
        pg.tap("#hb-menu")
        pg.wait_for_timeout(300)
        pg.mouse.click(10, size[1] // 2)                                          # the scrim closes it too
        pg.wait_for_timeout(200)
        assert not pg.evaluate("document.documentElement.classList.contains('hb-open')")
    finally:
        ctx.close()


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
def test_landscape_one_round_button(env, look):
    ctx, pg = _open(env, (844, 390), look)
    try:
        s = _seen(pg)
        assert [k for k, v in s.items() if v] == ["hb-menu"], s
        m = s["hb-menu"]
        assert m["w"] >= 44 and m["h"] >= 44 and abs(844 - m["r"] - 20) < .6 and abs(390 - m["b"] - 20) < .6, m
    finally:
        ctx.close()


@pytest.mark.parametrize("size", [(390, 844), (844, 390)])
def test_search_opens_and_finds(env, size):
    ctx, pg = _open(env, size)
    try:
        if size[0] < size[1]:
            pg.tap("#search-btn")
        else:
            pg.tap("#hb-menu")
            pg.wait_for_timeout(300)
            pg.tap("#hb-sheet [data-hb=search]")
        pg.wait_for_timeout(500)
        assert pg.evaluate("document.getElementById('search-btn').classList.contains('expanded')")
        assert pg.evaluate("document.activeElement.id") == "search-input"
        pg.keyboard.type("tort")
        pg.wait_for_timeout(600)
        assert pg.evaluate("document.getElementById('search-results').classList.contains('has-results')")
        r = _seen(pg)["search-btn"]
        assert r and r["l"] >= 19.5 and r["r"] <= size[0] - 19.5, r
    finally:
        ctx.close()


@pytest.mark.parametrize("size", [(390, 844), (844, 390)])
def test_each_row_does_its_job(env, size):
    ctx, pg = _open(env, size)
    try:
        checks = {"account": "document.getElementById('account-scrim').classList.contains('open')",
                  "scene": "document.getElementById('bg-panel').classList.contains('open')",
                  "info": "document.getElementById('info-btn').classList.contains('expanded')",
                  "mode": "document.documentElement.classList.contains('dark')"}
        for k, js in checks.items():
            pg.tap("#hb-menu")
            pg.wait_for_timeout(300)
            pg.tap(f"#hb-sheet [data-hb={k}]")
            pg.wait_for_timeout(500)
            assert pg.evaluate(js), k
            pg.reload(wait_until="load")
            pg.evaluate("localStorage.setItem('alto-theme-v1', 'light')")
            pg.reload(wait_until="load")
            pg.wait_for_timeout(1200)
    finally:
        ctx.close()


def test_dark_label_follows_the_page(env):
    ctx, pg = _open(env, (390, 844), dark=True)
    try:
        pg.tap("#hb-menu")
        pg.wait_for_timeout(300)
        assert pg.inner_text("#hb-sheet [data-hb=mode] small") == "Dark"
    finally:
        ctx.close()


def test_desktop_is_untouched(env):
    ctx, pg = _open(env, (1440, 900), desktop=True)
    try:
        s = _seen(pg)
        assert s["hb-menu"] is None
        assert all(s[i] for i in ["account-btn", "search-btn", "info-btn", "mode-toggle", "bg-toggle"]), s
    finally:
        ctx.close()


@pytest.mark.parametrize("size", [(390, 844), (844, 390)])
def test_recently_deleted_joins_the_sheet_when_there_is_any(env, size):
    ctx, pg = _open(env, size)
    try:
        pg.evaluate("""() => { const b = document.createElement('button'); b.id = 'bin-btn'; b.setAttribute('aria-label', 'Recently deleted (2)');
          b.onclick = () => b.classList.toggle('open'); document.body.appendChild(b); }""")      # (home_look.py draws it only for a signed-in owner with binned pages)
        assert pg.evaluate("document.getElementById('bin-btn').getBoundingClientRect().width") == 0
        pg.tap("#hb-menu")
        pg.wait_for_timeout(300)
        assert pg.inner_text("#hb-sheet [data-hb=bin]") == "Recently deleted (2)"
        pg.tap("#hb-sheet [data-hb=bin]")
        pg.wait_for_timeout(300)
        r = _seen(pg)
        b = pg.evaluate("document.getElementById('bin-btn').getBoundingClientRect().toJSON()")
        assert b["width"] >= 43.5 and abs(size[0] - b["right"] - 20) < .6, b          # open, it takes the menu's spot as its own close control
        assert r["hb-menu"] is None or pg.evaluate("getComputedStyle(document.getElementById('hb-menu')).visibility") == "hidden"
    finally:
        ctx.close()


@pytest.mark.parametrize("vw,vh", [(375, 667), (430, 932)])
@pytest.mark.parametrize("scheme", ["dark", "light"])
def test_search_row_meets_top_bar_when_scrolled(env, vw, vh, scheme):
    """The Search pill and Menu tile sit flush under the HOME bar: no strip of scrolling page shows between them, at rest and scrolled."""
    url, b, dev = env
    ctx = b.new_context(**{**dev, "viewport": {"width": vw, "height": vh}, "color_scheme": scheme})
    pg = ctx.new_page()
    pg.goto(url)
    pg.wait_for_timeout(800)
    pg.evaluate(f"()=>document.documentElement.classList.toggle('dark', {str(scheme == 'dark').lower()})")
    for y in (0, 200):
        pg.evaluate(f"()=>{{document.body.style.minHeight='3000px';window.scrollTo(0,{y})}}")
        pg.wait_for_timeout(200)
        r = pg.evaluate("()=>{const t=document.querySelector('#title-bar').getBoundingClientRect().bottom;"
                        "return ['#search-btn','#hb-menu'].map(q=>document.querySelector(q).getBoundingClientRect().top-t)}")
        assert all(abs(d) <= 1 for d in r), (vw, scheme, y, r)
    ctx.close()
