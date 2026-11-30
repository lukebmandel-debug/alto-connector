"""Hold a homepage tile to read its whole title (tile_hold.py, B-1129-TILE-HOLD): a long press (450 ms) shows the full title in a popup that keeps
20 px from the edges; lifting closes it and opens nothing; a plain tap still opens the tile; a moving finger (a scroll) never starts it; no iOS
callout or selection; Classic, Retro and Holo; a computer is unchanged. WebKit (pw12, one process, env -u ALTO_ENV). The touches are synthetic
events with the page's own shape (Playwright has no long-press), the plain tap is a real one."""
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

LONG = "Civil Procedure: Personal Jurisdiction, Venue, Pleading, Joinder and the Erie Doctrine in the Federal Courts"
HOME = {"name": "Law School", "pid": "p", "courses": [{"title": t, "href": f"t{i}.html", "sub": "3 units", "courseId": f"c{i}", "units": []}
                                                     for i, t in enumerate([LONG, "Torts", "Contracts I"])]}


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



# a synthetic touch with the fields tile_hold.py reads
TOUCH = """([type, x, y]) => { const t = type === 'touchend' ? (window._thT || document.body) : document.elementFromPoint(x, y); window._thT = t;
  const e = new Event(type, {bubbles: true, cancelable: true}); const p = [{clientX: x, clientY: y, target: t}];
  Object.defineProperty(e, 'touches', {value: type === 'touchend' ? [] : p}); Object.defineProperty(e, 'changedTouches', {value: p});
  t.dispatchEvent(e); return e.defaultPrevented; }"""
POP = "(() => { const p = document.getElementById('th-pop'); if(!p || !p.classList.contains('on')) return null; const r = p.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, text: p.textContent}; })()"


def _open(env, size, look="classic", desktop=False):
    url, b, dev = env
    kw = {"viewport": {"width": size[0], "height": size[1]}} if desktop else {**dev, "viewport": {"width": size[0], "height": size[1]}}
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    pg.goto(url, wait_until="load")
    pg.evaluate(f"localStorage.setItem('alto-bg-home-v1-style', '{look}')")
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1500)
    return ctx, pg


def _centre(pg, i=0):
    # a point on the title's first word (in Retro and Holo the middle of the title's box lies under the tile's buttons)
    return pg.evaluate("i => { const t = document.querySelectorAll('.course-grid > .course-tile.live')[i]; t.scrollIntoView({block: 'center'}); const r = t.querySelector('.tile-title').getBoundingClientRect(); return [r.left + 12, r.top + 10]; }", i)


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("size", [(390, 844), (844, 390)])
def test_a_hold_shows_the_whole_title_and_its_lift_opens_nothing(env, look, size):
    ctx, pg = _open(env, size, look)
    try:
        url = pg.url
        x, y = _centre(pg)
        pg.wait_for_timeout(1200)                                        # (the runway's own scroll settles: a scroll cancels a hold)
        assert pg.evaluate("(() => { const e = document.querySelector('.course-grid > .course-tile.live .tile-title'); return e.scrollHeight > e.clientHeight + 1; })()")   # it is clamped
        pg.evaluate(TOUCH, ["touchstart", x, y])
        pg.wait_for_timeout(250)
        assert pg.evaluate(POP) is None                                  # not yet: a tap is shorter
        pg.wait_for_timeout(400)
        p = pg.evaluate(POP)
        assert p and p["text"] == LONG, p
        bg = pg.evaluate("getComputedStyle(document.getElementById('th-pop')).backgroundColor")
        assert bg.startswith("rgb(") or bg.endswith(", 1)"), bg          # fully opaque: the titles under it never read through
        assert p["l"] >= 19.5 and p["r"] <= size[0] - 19.5 and p["t"] >= 19.5 and p["b"] <= size[1] - 19.5, p
        assert pg.evaluate(TOUCH, ["touchend", x, y])                    # the lift is eaten ...
        pg.evaluate("document.querySelector('.course-grid > .course-tile.live').click()")   # ... and so is the click WebKit may still send
        pg.wait_for_timeout(500)
        assert pg.url == url and pg.evaluate(POP) is None
    finally:
        ctx.close()


@pytest.mark.parametrize("look", ["classic", "retro", "holo"])
@pytest.mark.parametrize("size", [(390, 844), (844, 390)])
def test_a_plain_tap_still_opens_the_tile(env, size, look):
    ctx, pg = _open(env, size, look)
    try:
        x, y = _centre(pg)
        pg.wait_for_timeout(1200)                                        # (the runway's own scroll settles: a scroll cancels a hold)
        pg.touchscreen.tap(x, y)
        pg.wait_for_url("**/t0.html", timeout=5000)
    finally:
        ctx.close()


def test_a_moving_finger_never_starts_it_and_a_scroll_closes_it(env):
    ctx, pg = _open(env, (390, 844))
    try:
        x, y = _centre(pg)
        pg.wait_for_timeout(1200)                                        # (the runway's own scroll settles: a scroll cancels a hold)
        pg.evaluate(TOUCH, ["touchstart", x, y])
        pg.evaluate(TOUCH, ["touchmove", x, y + 30])
        pg.wait_for_timeout(700)
        assert pg.evaluate(POP) is None
        assert not pg.evaluate(TOUCH, ["touchend", x, y + 30])
        pg.evaluate(TOUCH, ["touchstart", x, y])
        pg.wait_for_timeout(650)
        assert pg.evaluate(POP)
        pg.evaluate("document.getElementById('projects-wrap').dispatchEvent(new Event('scroll'))")
        pg.wait_for_timeout(100)
        assert pg.evaluate(POP) is None
    finally:
        ctx.close()


def test_a_tile_has_no_callout_or_selection_on_a_phone_and_a_computer_is_unchanged(env):
    # (the callout is an iOS-only property: WebKit on a Mac drops it while parsing, so the phone rule's own text is read, under its media query)
    q = """(() => { const s = getComputedStyle(document.querySelector('.course-tile.live')), src = document.getElementById('th-css').textContent;
      const co = matchMedia('(hover:none) and (pointer:coarse)').matches && /\\.course-tile:not\\(#_\\)\\{-webkit-touch-callout:none;/.test(src);
      return [co ? 'none' : '', s.webkitUserSelect || s.userSelect]; })()"""
    ctx, pg = _open(env, (390, 844))
    try:
        assert pg.evaluate(q) == ["none", "none"]
    finally:
        ctx.close()
    ctx, pg = _open(env, (1440, 900), desktop=True)
    try:
        assert pg.evaluate(q)[1] != "none"
        x, y = _centre(pg)
        pg.evaluate(TOUCH, ["touchstart", x, y])
        pg.wait_for_timeout(650)
        assert pg.evaluate(POP) is None
    finally:
        ctx.close()
