"""The Memory Atlas's flags arrive before they are wanted (Luke 2026-11-30: "flags in memory atlas are still too slow to load"): the first stop's flag is asked for
while the map is still loading, the chosen card's flag is fetched alone and first (the next stops wait behind it), and the rest of the route follows two at a time, so
a Tour that steps on finds every flag already in the cache. Real WebKit and Chromium; a server that makes every flag file take 400 ms."""
import http.server
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import palace_assets, world_plan as wp  # noqa: E402
from tests.test_world_palace import built  # noqa: E402
from tests.test_world_palace_render import browser  # noqa: E402,F401

LOG = []
PL = {"erie": "Serbia", "hanna": "Mexico", "byrd": "Bolivia", "ms": "Spain", "gj": "France", "sj": "United States"}


@pytest.fixture(scope="module")
def origin():
    html = built(world={"places": {k: wp.resolve(v) for k, v in PL.items()}})[0]

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = self.path.split("?")[0]
            if "/flag-" in path:
                LOG.append((path.split("/")[-1][5:8], time.time(), 0))
                time.sleep(.4)
                LOG.append((path.split("/")[-1][5:8], time.time(), 1))
            hit = (("text/html", html) if path in ("/", "/index.html") else ("text/javascript", "") if path == "/alto-cloud.js" else palace_assets.find(path))
            body = (hit[1] if hit else "no").encode("utf-8")
            self.send_response(200 if hit else 404)
            self.send_header("Content-Type", hit[0] if hit else "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


SIZES = {"d1440": dict(viewport={"width": 1440, "height": 900}),
         "p390": dict(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True),
         "l844": dict(viewport={"width": 844, "height": 390}, device_scale_factor=3, is_mobile=True, has_touch=True)}


@pytest.mark.parametrize("name", list(SIZES))
def test_the_route_s_flags_are_fetched_before_a_step_asks_and_never_more_than_two_behind_the_chosen_one(browser, origin, name):
    LOG.clear()
    cx = browser.new_context(**SIZES[name])
    pg = cx.new_page()
    try:
        pg.goto(origin + "/index.html")
        pg.wait_for_function("window.AltoWorld && document.querySelector('#wpal-root .wp-pin')", timeout=30000)
        pg.wait_for_timeout(2500)                                                      # (no card chosen yet: the whole route is asked for anyway)
        started = {n for n, _, k in LOG if k == 0}
        assert len(started) >= 5, started                                              # (five or six countries on this route)
        flight, peak = 0, 0
        for n, t, k in sorted(LOG, key=lambda r: r[1]):
            flight += 1 if k == 0 else -1
            peak = max(peak, flight)
        assert peak <= 3, peak                                                         # (the first stop's flag, then two at a time: never all at once)
        before = len(LOG)
        pg.evaluate("AltoWorld.tourMode(true)")
        pg.evaluate("AltoWorld.select('gj',{})")
        pg.wait_for_timeout(1200)
        assert len(LOG) == before, "stepping asked the network again"                  # (every flag was already in the cache)
        if name != "p390":                                                            # (the phone's card carries no banner)
            assert pg.evaluate("!!document.querySelector('#wpal-root .wp-enl .wp-ban canvas')")
    finally:
        cx.close()
