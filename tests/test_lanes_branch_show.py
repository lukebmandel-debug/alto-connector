"""A branch opened on a phone held sideways eases into view (Luke 2026-12-03, landscape navigation; Board B-1203-451).

On a sideways phone the room between the 44 pt header row and the step bar holds a card and little more, so a branch opened below
the line put its first children under the step bar (and one above the line put them under the header). Opening a branch on the dot
you are on now eases the view up or down (lanes_nav lockShow) so the child next to its parent stands whole between the header and
the step bar (clear of the unit label that shows over the bar for a moment); the parent stays in view as far as the room allows.
The rest of the branch is read by swiping up and down, as before. Upright phones and the desktop are untouched.

Offline, silent: the repo's civ-pro-sized lanes fixture (tests/lanes_print_fixture.py), WebKit with a phone's UA and touch."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.lanes import lanes_ext_js  # noqa: E402
from alto.build.lanes_nav import NAV_JS  # noqa: E402

# the unit label over the step bar is cleared once v1.9.450 (alto-landnav-landscape) is under this branch; before it, the bar alone
CLEAR = 36 if "q.top-8-(ph && window.innerWidth>window.innerHeight ? 28 : 0)" in lanes_ext_js("x") else 8

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")


def test_only_a_sideways_phone_eases_to_an_opened_branch():
    assert "function lockShow(root){" in NAV_JS
    assert "if(!LOCK || !phone() || window.innerWidth<=window.innerHeight || !on() || _ov || window._focusedNodeId) return;" in NAV_JS


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    import lanes_print_fixture as F
    s = pm.serve({"civ": build_timeline(*load_brief(F.brief(True)))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


NEXT = """() => { const cur = document.querySelector('#world .node.ln-cur'), c = cur.querySelector('.node-card').getBoundingClientRect(),
  nav = document.getElementById('lanes-nav').getBoundingClientRect(), up = cur.classList.contains('ln-sd-1'), id = cur.id;
  const ks = [...document.querySelectorAll('#world .node.ln-kid')].filter(n => getComputedStyle(n).display !== 'none' && n.id.startsWith(id + '-'))
    .map(n => n.querySelector('.node-card').getBoundingClientRect());
  const k = ks.reduce((a, r) => !a || (up ? r.bottom > a.bottom : r.top < a.top) ? r : a, null);
  return {up, kid: k && [k.top, k.bottom], parent: [c.top, c.bottom], nav: nav.top, open: cur.classList.contains('ln-open')}; }"""


@pytest.mark.parametrize("w,h", [(844, 390), (932, 430)])
@pytest.mark.parametrize("steps", [1, 4], ids=["below", "above"])
def test_a_branch_opened_sideways_shows_its_first_child_whole(site, w, h, steps):
    b, base = site
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    try:
        pg.goto(f"{base}/civ.html", wait_until="load")
        pg.wait_for_timeout(3000)
        for i in range(steps):
            pg.locator("#lanes-nav .lnv-next").tap()
            pg.wait_for_timeout(1300)
        pg.locator("#world .node.ln-cur .ln-chip").first.tap()
        pg.wait_for_timeout(2200)
        s = pg.evaluate(NEXT)
        assert s["open"] and s["kid"], s
        assert s["up"] == (steps == 4), s
        assert s["kid"][0] >= 44 and s["kid"][1] <= s["nav"] - CLEAR, s                 # whole, clear of the header and the bar (and its unit label)
        assert s["parent"][1] > 44 and s["parent"][0] < s["nav"], s                   # the parent is still in view
        assert errs == []
    finally:
        ctx.close()
