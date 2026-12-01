"""The homepage print preload (Luke 2026-11-30, "Yes, try it"): the page a print will show is fetched while the print box is open, in the homepage tab's
memory, and the tab Print opens takes it through window.opener instead of fetching again. WebKit, the real private shell (private_shell.py) and the real
preload block of home_template.html, with a stand-in alto-cloud.js whose getPage is one counted, slow request."""
import functools
import http.server
import re
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alto.build import private_shell  # noqa: E402

pw = pytest.importorskip("playwright.sync_api")
TEMPLATE = (ROOT / "alto/engine/home_template.html").read_text(encoding="utf-8")
BLOCK = re.search(r"const altoPrintPre = \(function\(\)\{.*?\n\}\)\(\);\nwindow\.__altoPrintPre = [^\n]*\nwindow\.addEventListener\('alto-auth'[^\n]*\n", TEMPLATE, re.S).group(0)

PAGE = "<!doctype html><html><head><meta charset=utf-8></head><body><script>window.__shown=1</script>page<!--" + "x" * 1_000_000 + "--></body></html>"
STUB = """(function(){
  var cur = function(){ var u = localStorage.getItem('stubuid'); return u ? {uid: u} : null; };
  window.AltoCloud = {enabled: true, known: true, get user(){ return cur(); },
    getPageMeta: function(k){ return Promise.resolve({updatedAt: +(localStorage.getItem('stubver') || 7)}); },
    getPage: function(k){ return fetch('/api/page/' + k).then(function(r){ return r.text(); }); },
    ensureMeta: function(){ return Promise.resolve(); }, ensureTitle: function(){ return Promise.resolve(); }, markViewed: function(){ return Promise.resolve(); },
    setTid: function(){}};
  setTimeout(function(){ if(window.renderAccount) window.renderAccount(); }, 0);
})();"""
HOME = "<!doctype html><title>home</title><script>" + STUB + "</script><script>" + BLOCK + "</script>"


@pytest.fixture()
def site():
    hits, delay = [], {"ms": 600}
    shell = private_shell.shell()

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            p = self.path.split("?")[0]
            if p.startswith("/api/page/"):
                hits.append(p)
                time.sleep(delay["ms"] / 1000)
                body, ct = PAGE, "text/html"
            elif p.startswith("/pv/"):
                body, ct = shell, "text/html"
            elif p == "/alto-cloud.js":
                body, ct = STUB, "text/javascript"
            else:
                body, ct = HOME, "text/html"
            b = body.encode()
            self.send_response(200); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.end_headers()
            self.wfile.write(b)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", hits, delay
    srv.shutdown()


@pytest.fixture(scope="module")
def wk():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b
        b.close()


def _home(wk, base, uid="U1"):
    ctx = wk.new_context()
    pg = ctx.new_page()
    pg.goto(base + "/")
    pg.evaluate(f"localStorage.setItem('stubuid', '{uid}')")
    return ctx, pg


def _print_tab(pg, base, key="k1", mode="outline"):
    t0 = time.time()
    with pg.expect_popup() as pop:
        pg.evaluate(f"window.open('{base}/pv/{key}/#altoprint={mode}', '_blank')")
    tab = pop.value
    tab.wait_for_function("window.__shown", timeout=20000)
    return tab, time.time() - t0


@pytest.mark.parametrize("mode", ["outline", "ink", "pic"])
def test_the_preloaded_page_is_reused_and_nothing_is_fetched_twice(wk, site, mode):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1')")
    pg.wait_for_timeout(1500)                                   # the fetch has finished: the print box was open a while
    assert len(hits) == 1
    pg.evaluate("altoPrintPre.keep()")
    _, took = _print_tab(pg, base, mode=mode)
    assert len(hits) == 1, hits                                  # the print tab did not fetch
    assert took < 0.55, took                                     # and did not wait the 600 ms the fetch takes
    ctx.close()


def test_a_pick_while_the_preload_is_still_on_its_way_waits_for_it_not_a_second_fetch(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.keep()")
    _print_tab(pg, base)
    assert len(hits) == 1, hits
    ctx.close()


def test_without_a_preload_the_print_tab_fetches_as_before(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    _, took = _print_tab(pg, base)
    assert len(hits) == 1 and took >= 0.6, (hits, took)
    ctx.close()


def test_signing_out_or_switching_account_drops_the_preload(wk, site):
    base, hits, delay = site
    for change in ("localStorage.removeItem('stubuid')", "localStorage.setItem('stubuid', 'U2')"):
        hits.clear()
        ctx, pg = _home(wk, base)
        pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.keep()")
        pg.wait_for_timeout(900)
        pg.evaluate(change + "; window.dispatchEvent(new CustomEvent('alto-auth'))")
        assert pg.evaluate("altoPrintPre.take('k1', 'U1')") is None
        assert pg.evaluate("altoPrintPre.take('k1', 'U2')") is None
        ctx.close()


def test_a_preload_is_only_ever_handed_to_the_same_account_and_timeline(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1')")
    assert pg.evaluate("altoPrintPre.take('k2', 'U1')") is None
    assert pg.evaluate("altoPrintPre.take('k1', 'U2')") is None
    assert pg.evaluate("altoPrintPre.take('k1', 'U1') !== null")       # consumed once
    assert pg.evaluate("altoPrintPre.take('k1', 'U1')") is None
    ctx.close()


def test_closing_the_box_without_a_pick_drops_it_and_a_signed_out_start_fetches_nothing(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.drop()")
    assert pg.evaluate("altoPrintPre.take('k1', 'U1')") is None
    pg.evaluate("localStorage.removeItem('stubuid'); altoPrintPre.start('k1')")
    pg.wait_for_timeout(300)
    assert len(hits) == 1                                        # only the first start fetched
    ctx.close()


def test_the_opener_exposes_only_take(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    assert pg.evaluate("Object.keys(window.__altoPrintPre).join()") == "take"
    assert pg.evaluate("Object.isFrozen(window.__altoPrintPre)")
    ctx.close()


def test_a_tab_with_no_usable_opener_falls_back_to_its_own_fetch(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.keep()")
    pg.wait_for_timeout(900)
    with pg.expect_popup() as pop:                                       # noopener: window.opener is null
        pg.evaluate(f"window.open('{base}/pv/k1/#altoprint=outline', '_blank', 'noopener')")
    pop.value.wait_for_function("window.__shown", timeout=20000)
    assert len(hits) == 2, hits                                          # the preload, then the tab's own fetch
    ctx.close()
    hits.clear()
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.keep()")
    pg.wait_for_timeout(900)
    pg.evaluate("Object.defineProperty(window, '__altoPrintPre', {get(){ throw new Error('no'); }})")       # an opener that throws
    _print_tab(pg, base)
    assert len(hits) == 2, hits
    ctx.close()


def test_the_uid_is_the_print_tabs_own_not_the_openers(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base, "U1")
    pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.keep()")
    pg.wait_for_timeout(900)
    pg.evaluate("localStorage.setItem('stubuid', 'U2')")                 # the tab is another account; the opener has not heard yet
    _print_tab(pg, base)
    assert len(hits) == 2, hits                                          # nothing of U1's was handed to U2
    ctx.close()


def test_a_page_edited_since_the_preload_is_fetched_again(wk, site):
    base, hits, delay = site
    ctx, pg = _home(wk, base)
    pg.evaluate("altoPrintPre.start('k1'); altoPrintPre.keep()")
    pg.wait_for_timeout(900)
    pg.evaluate("localStorage.setItem('stubver', '8')")                  # saved or edited somewhere since
    _print_tab(pg, base)
    assert len(hits) == 2, hits
    ctx.close()
