"""A shared copy picks up the owner's update without a reload (B-1205-SHARELIVE).

Fake store only: the shell's AltoCloud.getShare reads a fixture the test changes the way
the owner's sharePush would. WebKit (the engine Luke's Safari uses); skipped without it.

* Back from a detail page after the owner moved the share: the new copy shows, at the
  viewer's scroll position, with a quiet "Updated" toast.
* Nothing newer: nothing visible happens (same frame, no toast).
* Revoked: the page that is open stays exactly as it is.
* Never while a detail page is open: a newer copy found then waits for the return.
* The shell still reads only shares/{its key}, and writes nothing.
"""
import copy
import json
import os
from pathlib import Path

import pytest

try:
    import playwright.sync_api as pw
except Exception:  # pragma: no cover
    pw = None

from alto.build.builder import build_timeline, load_brief
from alto.build.share_shell import shell

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "http://alto.test"
KEY = "sk-live-000000000000001"
MARK = "OwnerEditMark"
SHOTS = os.environ.get("ALTO_SHARE_LIVE_SHOTS", "")


@pytest.fixture(scope="module")
def pages():
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    v1 = build_timeline(*load_brief(copy.deepcopy(d)))[0]
    d["nodes"][0]["title"] += " " + MARK
    v2 = build_timeline(*load_brief(d))[0]
    assert MARK not in v1 and MARK in v2
    return v1, v2


FAKE = """
(function(){
  window.__reads = [];
  window.AltoCloud = {
    enabled: true, configured: true, known: true, user: null,
    getShare: async function(k){
      window.__reads.push(k);
      var r = await fetch('/__fixture/' + encodeURIComponent(k) + '.json');
      if(!r.ok) return null;
      var d = await r.json();
      // the real client hands back a Firestore Timestamp
      var u = d.updatedAt; d.updatedAt = { seconds: u, nanoseconds: 0, toMillis: function(){ return u * 1000; } };
      return d;
    },
    signIn: async function(){ throw new Error('no'); },
    saveShare: async function(){ throw new Error('no writes here'); },
    refreshShared: async function(){ window.__wrote = 1; return true; }
  };
})();
"""


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


class Owner:
    """The share document as the owner's client leaves it."""
    def __init__(self, html):
        self.doc = {"title": "Contracts", "html": html, "updatedAt": 1000}

    def push(self, html):
        self.doc = dict(self.doc, html=html, updatedAt=self.doc["updatedAt"] + 60)

    def revoke(self):
        self.doc = None


def _open(browser, owner):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    seen = []

    def handle(route):
        path = route.request.url[len(ORIGIN):].split("?")[0].split("#")[0]
        seen.append(path)
        if path == f"/s/{KEY}/":
            return route.fulfill(status=200, body=shell(), content_type="text/html")
        if path == "/alto-cloud.js":
            return route.fulfill(status=200, body=FAKE, content_type="text/javascript")
        if path == f"/__fixture/{KEY}.json" and owner.doc is not None:
            return route.fulfill(status=200, body=json.dumps(owner.doc), content_type="application/json")
        route.fulfill(status=404, body="")      # nothing leaves the machine
    ctx.route("**/*", handle)
    pg = ctx.new_page()
    pg.on("dialog", lambda d: d.dismiss())
    pg.goto(f"{ORIGIN}/s/{KEY}/")
    pg.wait_for_selector("#stage.on", timeout=15000)
    pg.wait_for_timeout(2500)
    fr = _frame(pg)
    fr.wait_for_function("(window._unitBarYRanges||[]).length>0", timeout=15000)
    fr.evaluate("window.__first = 1")
    return ctx, pg, seen


def _frame(pg):
    h = pg.query_selector("#stage")
    return h.content_frame()


def _detail(fr, open_):
    if open_:
        fr.evaluate("showDetail('node', document.querySelector('.node').id.replace(/^node-/, ''))")
        fr.wait_for_function("document.documentElement.classList.contains('detail-open')")
    else:
        fr.evaluate("showTimeline()")
        fr.wait_for_function("!document.documentElement.classList.contains('detail-open')")


def _shot(pg, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(Path(SHOTS) / name))


def test_back_from_detail_shows_the_owners_update_in_place(browser, pages):
    v1, v2 = pages
    owner = Owner(v1)
    ctx, pg, seen = _open(browser, owner)
    try:
        fr = _frame(pg)
        fr.evaluate("document.getElementById('canvas').scrollTop = 640")
        pg.wait_for_timeout(1200)
        before = fr.evaluate("document.getElementById('canvas').scrollTop")
        assert before > 300
        _shot(pg, "1-before.png")
        known = set(seen)          # what the shell and the page fetch on a normal open
        _detail(fr, True)
        owner.push(v2)
        _detail(fr, False)
        pg.wait_for_selector("#upd.on", timeout=12000)
        _shot(pg, "2-updated-toast.png")
        fr = _frame(pg)
        assert fr.evaluate("!window.__first")                     # a new copy
        assert MARK in fr.evaluate("document.body.innerText")
        after = fr.evaluate("document.getElementById('canvas').scrollTop")
        assert abs(after - before) <= 2, (before, after)
        assert pg.evaluate("document.querySelectorAll('iframe').length") == 1
        assert pg.evaluate("document.getElementById('stage').getAttribute('sandbox')") == "allow-scripts"
        pg.wait_for_timeout(2600)
        assert not pg.query_selector("#upd.on")                    # the toast leaves by itself
        assert abs(_frame(pg).evaluate("document.getElementById('canvas').scrollTop") - before) <= 2
        _shot(pg, "3-after.png")
        assert set(pg.evaluate("window.__reads")) == {KEY}
        assert pg.evaluate("window.__wrote") is None
        assert set(seen) <= known, set(seen) - known                 # nothing new is fetched
    finally:
        ctx.close()


def test_nothing_newer_changes_nothing(browser, pages):
    owner = Owner(pages[0])
    ctx, pg, _ = _open(browser, owner)
    try:
        fr = _frame(pg)
        n = len(pg.evaluate("window.__reads"))
        _detail(fr, True)
        _detail(fr, False)
        pg.wait_for_timeout(2500)
        assert len(pg.evaluate("window.__reads")) == n + 1          # it did check
        assert _frame(pg).evaluate("window.__first") == 1          # same frame
        assert not pg.query_selector("#upd")
    finally:
        ctx.close()


def test_a_revoked_share_leaves_the_open_page_alone(browser, pages):
    owner = Owner(pages[0])
    ctx, pg, _ = _open(browser, owner)
    try:
        fr = _frame(pg)
        _detail(fr, True)
        owner.revoke()
        _detail(fr, False)
        pg.wait_for_timeout(2500)
        assert _frame(pg).evaluate("window.__first") == 1
        assert pg.evaluate("document.getElementById('gate').classList.contains('off')")
        assert pg.evaluate("document.getElementById('stage').classList.contains('on')")
        assert not pg.query_selector("#upd")
        _shot(pg, "4-revoked-stays.png")
    finally:
        ctx.close()


def test_never_while_a_detail_page_is_open_and_tab_return_is_throttled(browser, pages):
    v1, v2 = pages
    owner = Owner(v1)
    ctx, pg, _ = _open(browser, owner)
    try:
        fr = _frame(pg)
        _detail(fr, True)
        owner.push(v2)
        vis = "document.dispatchEvent(new Event('visibilitychange'))"
        pg.evaluate(vis)                                           # back to the tab
        pg.wait_for_timeout(3000)
        assert _frame(pg).evaluate("window.__first") == 1          # held: detail page open
        assert not pg.query_selector("#upd")
        n = len(pg.evaluate("window.__reads"))
        pg.evaluate(vis)                                           # within the minute
        pg.wait_for_timeout(300)
        assert len(pg.evaluate("window.__reads")) == n
        _detail(fr, False)
        pg.wait_for_selector("#upd.on", timeout=12000)
        assert MARK in _frame(pg).evaluate("document.body.innerText")
    finally:
        ctx.close()
