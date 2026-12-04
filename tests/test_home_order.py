"""The homepage's order holds still (Luke 2026-12-03: "the homepage has files always changing order for no apparent reason when reloading or
going back"). A project's cards stand by name, so publishing a timeline again moves nothing; what a later answer adds slots in without
moving what is on screen; coming Back shows the same order a reload would.

Offline, silent: the built homepage in WebKit with a stand-in account."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "tools"):
    sys.path.insert(0, str(p))

from alto.build.pages import build_home  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None

# the account's answer comes from localStorage 'fx-server', 300 ms after load, as Firestore's does after sign-in
STUB = """window.AltoCloud={enabled:true,known:false,user:null,binDays:30,
  listPages:()=>Promise.resolve(JSON.parse(localStorage.getItem('fx-server')||'[]')),
  listShared:()=>Promise.resolve([]), purgeExpired:()=>Promise.resolve(0)};
setTimeout(()=>{ window.AltoCloud.known=true; window.AltoCloud.user={uid:'u1'}; renderAccount(); window.__done=1; }, 300);"""


def _pg(key, project, heading, updated, added=100, viewed=0):
    return {"key": key, "title": project, "project": project, "heading": heading, "tid": key, "units": [], "fmt": "outline",
            "plan": None, "search": [], "shareKey": "", "added": added, "binned": 0, "viewedAt": viewed, "updatedAt": updated}


PAGES = [_pg("k1", "Torts", "Torts outline", 900), _pg("k2", "Torts", "Torts hub and spoke", 800),
         _pg("k3", "Civ Pro", "Civ Pro", 700, 200), _pg("k4", "Civ Pro", "Civ Pro litigation", 600, 200),
         _pg("k5", "Contracts", "Contracts", 500, 0), _pg("k6", "Property", "Property", 400, 0)]

ORDER = """() => [...document.querySelectorAll('.private-slab')].map(s => [s.dataset.project, ...[...s.querySelectorAll('.course-tile')].map(t => t.dataset.key)])"""
REPUBLISH = """k => { const l = JSON.parse(localStorage.getItem('fx-server')); l.forEach(p => { if(p.key === k) p.updatedAt = Date.now(); });
  l.sort((a, b) => b.updatedAt - a.updatedAt); localStorage.setItem('fx-server', JSON.stringify(l)); }"""


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"home": build_home([])}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


def _open(site, mode=None):
    b, base = site
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.route("**/alto-cloud.js", lambda r: r.fulfill(body=STUB, content_type="text/javascript"))
    ctx.route("**/pv/**", lambda r: r.fulfill(content_type="text/html", body="""<script>var m=JSON.parse(localStorage.getItem('alto-viewed-v1')||'{}');
      m[location.pathname.split('/')[2]]=Math.floor(Date.now()/1000); localStorage.setItem('alto-viewed-v1', JSON.stringify(m));</script>opened"""))
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/home.html")
    pg.evaluate("""([p, m]) => { localStorage.setItem('alto-account-v1', JSON.stringify({uid: 'u1', name: 'A'}));
      localStorage.setItem('fx-server', JSON.stringify(p)); if(m) localStorage.setItem('alto-home-sort-v1', JSON.stringify({v: m, t: 1})); }""", [PAGES, mode])
    return ctx, pg, errs


def _load(pg, how="reload"):
    getattr(pg, how)()
    pg.wait_for_function("window.__done === 1 && document.querySelector('.private-slab')")
    pg.wait_for_timeout(150)
    return pg.evaluate(ORDER)


@pytest.mark.parametrize("mode", [None, "added", "alpha"])
def test_ten_reloads_and_republishing_move_nothing(site, mode):
    ctx, pg, errs = _open(site, mode)
    first = _load(pg)
    seen = []
    for i in range(10):
        pg.evaluate(REPUBLISH, PAGES[(i * 5 + 1) % len(PAGES)]["key"])
        seen.append(_load(pg))
    assert all(o == first for o in seen), (first, seen)
    assert not errs, errs
    ctx.close()


def test_back_shows_what_a_reload_shows_ten_times(site):
    ctx, pg, errs = _open(site)
    _load(pg)
    for i in range(10):
        pg.click(f".course-tile[data-key='{PAGES[i % len(PAGES)]['key']}'] .tile-title")
        pg.wait_for_url("**/pv/**")
        pg.go_back()
        pg.wait_for_function("document.querySelector('.private-slab')")
        pg.wait_for_timeout(700)
        back = pg.evaluate(ORDER)
        again = _load(pg)
        assert back == again, (i, back, again)
        pg.wait_for_timeout(1000)
    assert not errs, errs
    ctx.close()


def test_a_later_answer_slots_new_things_in_without_moving_the_rest(site):
    ctx, pg, errs = _open(site)
    first = _load(pg)
    late = PAGES + [_pg("k7", "Evidence", "Evidence", 999, 999, 999999999), _pg("k8", "Torts", "Torts flash", 998)]
    # another device viewed Property since the list this browser kept: the account's answer says so, after the cards are on screen
    late = [dict(p, viewedAt=999999998) if p["key"] == "k6" else p for p in late]
    pg.evaluate("l => localStorage.setItem('fx-server', JSON.stringify(l))", late)
    pg.evaluate("renderPrivate()")
    pg.wait_for_timeout(200)
    now = pg.evaluate(ORDER)
    assert [o[0] for o in now if o[0] != "Evidence"] == [o[0] for o in first], (first, now)
    assert any(o[0] == "Evidence" for o in now), now
    torts = next(o for o in now if o[0] == "Torts")
    assert [k for k in torts[1:] if k != "k8"] == next(o for o in first if o[0] == "Torts")[1:], now
    assert not errs, errs
    ctx.close()
