"""Luke 2026-12-16, Torts in Safari, System layout, Amber style, the Background panel open: "idk what is up with amber here, why are nodes
square in system?  Also, why does the scene toggle disappear when it is open?"

(1) Amber's card shapes (amber.py CARD_CSS: Lit panel 26px, Poster 0 0 22px 22px, Wireframe 24px 10px) out-ranked solar_draw.py's disc rule,
so a System's suns and planets were drawn as rounded squares. Every body is a disc in every Amber shape, light and dark, at rest and enlarged.
(2) backgrounds.py hid the Scene tab (opacity 0, no clicks) while its panel was open. It stays in place, visible, uncovered, and a second
click shuts the panel, on a timeline, a System and the homepage; a phone keeps its MENU's Scene item.

Run in WebKit (Luke uses Safari)."""
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import amber, backgrounds_import as bi, holo, pages, retro   # noqa: E402
from alto.build.builder import build_timeline, load_brief                     # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None


def _build(name, **over):
    d = json.loads((ROOT / "samples" / f"{name}_brief.json").read_text(encoding="utf-8"))
    d["brief"].update(over)
    brief, nodes, conns = load_brief(d)
    return build_timeline(brief, nodes, conns)[0]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("ambersys")
    (d / "t.html").write_text(_build("outline"), encoding="utf-8")
    (d / "s.html").write_text(_build("outline", layout="solar"), encoding="utf-8")
    (d / "h.html").write_text(pages.build_home([{"name": "Law", "pid": "p", "courses": [
        {"title": "Torts", "href": "t.html", "sub": "3 units", "courseId": "a", "units": ["#4a9eff", "#f43f5e", "#10b981"]}]}]), encoding="utf-8")
    for mod in (retro, amber, holo):
        folder = "holo" if mod is holo else "retro"
        (d / folder).mkdir(exist_ok=True)
        name, text = (mod.amber_asset() if mod is amber else mod.holo_asset() if mod is holo else mod.retro_asset())
        (d / folder / name).write_text(text, encoding="utf-8")
    from alto.build import phone as _phone, phone_minimal as _pm
    (d / "phone").mkdir(exist_ok=True)
    for name, text in (_phone.phone_asset(), _pm.phone_min_asset()):
        (d / "phone" / name).write_text(text, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture(scope="module")
def webkit():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def _open(b, url, dark=False, phone=False):
    ctx = (b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, has_touch=True, is_mobile=True, user_agent=IPHONE) if phone
           else b.new_context(viewport={"width": 1400, "height": 900}))
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    for _ in range(80):      # (a polled evaluate: the page's CSP stops wait_for_function's polling in WebKit)
        if pg.evaluate("!!(window._altoStyle && (!document.documentElement.classList.contains('alto-solar') || window._altoSolarBar || window._altoSolarStyles))"):
            break
        pg.wait_for_timeout(250)
    pg.wait_for_timeout(600)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    return ctx, pg, errors


# every body on screen: its card's four corner radii, as a share of its width (a disc is 50% on each)
BODIES_JS = """(()=>[...document.querySelectorAll('#world .node[data-solar] .node-card')].filter(c=>{const r=c.getBoundingClientRect();
  return r.width>8 && r.right>0 && r.bottom>0 && r.left<innerWidth && r.top<innerHeight;}).map(c=>{const s=getComputedStyle(c),w=c.offsetWidth,h=c.offsetHeight;
  const pc=v=>{v=v.split(' ')[0]; return v.endsWith('%') ? parseFloat(v)/100 : parseFloat(v)/Math.min(w,h);};
  return {id:c.closest('.node').id,kind:c.closest('.node').getAttribute('data-solar'),w,h,
    rad:[s.borderTopLeftRadius,s.borderTopRightRadius,s.borderBottomRightRadius,s.borderBottomLeftRadius].map(pc),
    bt:parseFloat(s.borderTopWidth),bb:parseFloat(s.borderBottomWidth)};}))()"""


@pytest.mark.parametrize("dark", [False, True])
@pytest.mark.parametrize("shape,look", [("a", "system"), ("b", "system"), ("c", "system"), ("a", "3d")])
def test_amber_system_bodies_are_discs_in_every_card_shape(webkit, site, shape, look, dark):
    ctx, pg, errors = _open(webkit, f"{site}/s.html", dark)
    pg.evaluate("(window._altoSolarBar||window._altoSolarStyles).set(%s)" % json.dumps(look))
    pg.wait_for_timeout(500)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(700)
    assert pg.evaluate("document.documentElement.classList.contains('alto-solar') && document.documentElement.classList.contains('alto-amber')")
    pg.evaluate("(s=>{const r=document.documentElement;['a','b','c'].forEach(k=>r.classList.toggle('am-c-'+k,k===s));})(%s)" % json.dumps(shape))
    pg.wait_for_timeout(200)
    for focused in (False, True):
        if focused:     # the sun enlarged, the way a click opens it
            pg.evaluate("(()=>{const n=document.querySelector('#world .node[data-solar=sun]')||document.querySelector('#world .node[data-solar]'); n.classList.add('focused');})()")
            pg.wait_for_timeout(300)
        res = pg.evaluate(BODIES_JS)
        kinds = {b["kind"] for b in res}
        assert len(res) >= 3 and kinds - {"moon", "sat"}, (shape, dark, res)       # suns / planets on screen, not just moons
        for b in res:
            assert all(abs(r - .5) < .02 for r in b["rad"]), (shape, dark, focused, b)  # round on every corner, not a rounded square
            assert abs(b["w"] - b["h"]) <= 1, (shape, dark, focused, b)
            assert b["bt"] - b["bb"] <= 1, (shape, dark, focused, b)                 # (Poster's heavy top rule is an even ring on a disc)
    assert pg.evaluate("document.documentElement.classList.contains('am-c-%s')" % shape)
    assert pg.evaluate("(window._altoSolarBar||window._altoSolarStyles).get()") == look
    assert not errors, errors
    ctx.close()


def test_amber_cards_keep_their_shape_outside_a_system(webkit, site):
    """The disc rule is the System's only: an outline's cards keep Amber's Lit panel radius."""
    ctx, pg, errors = _open(webkit, f"{site}/t.html")
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(700)
    r = pg.evaluate("getComputedStyle(document.querySelector('#world .node .node-card')).borderTopLeftRadius")
    assert r == "26px", r
    assert not errors, errors
    ctx.close()


TOGGLE_JS = """(()=>{const t=document.getElementById('bg-toggle'),p=document.getElementById('bg-panel'),r=t.getBoundingClientRect(),s=getComputedStyle(t);
  const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
  return {open:!!(p && p.classList.contains('open')),op:parseFloat(s.opacity),pe:s.pointerEvents,vis:s.visibility,disp:s.display,w:r.width,h:r.height,
    inView:r.right<=innerWidth && r.left>=0 && r.bottom<=innerHeight && r.top>=0,onTop:!!hit && (hit===t || t.contains(hit)),exp:t.getAttribute('aria-expanded')};})()"""


@pytest.mark.parametrize("style", ["amber", "classic", "holo"])
@pytest.mark.parametrize("page", ["s", "t", "h"])
def test_the_scene_toggle_stays_while_its_panel_is_open_and_shuts_it(webkit, site, page, style):
    ctx, pg, errors = _open(webkit, f"{site}/{page}.html", dark=True)
    if style != "classic":
        pg.evaluate("window._altoStyle && window._altoStyle.set(%s)" % json.dumps(style))
        pg.wait_for_timeout(700)
    shut = pg.evaluate(TOGGLE_JS)
    assert not shut["open"] and shut["op"] > .9, shut
    pg.click("#bg-toggle")
    pg.wait_for_timeout(400)
    m = pg.evaluate(TOGGLE_JS)
    assert m["open"], m
    assert m["op"] > .9 and m["pe"] != "none" and m["vis"] == "visible" and m["disp"] != "none", (page, style, m)
    assert m["w"] > 20 and m["inView"] and m["onTop"], (page, style, m)            # in place, not covered by the panel
    assert m["exp"] == "true", m
    pg.click("#bg-toggle")                                                           # a second click shuts it
    pg.wait_for_timeout(400)
    assert not pg.evaluate(TOGGLE_JS)["open"]
    assert not errors, errors
    ctx.close()


def test_a_phone_keeps_its_menu_scene_item(webkit, site):
    ctx, pg, errors = _open(webkit, f"{site}/t.html", phone=True)
    assert pg.evaluate("document.documentElement.classList.contains('mobile')")
    assert pg.evaluate("!!document.getElementById('drawer-scene-btn')")
    pg.tap("#hamburger-tab"); pg.wait_for_timeout(500)
    pg.tap("#drawer-scene-btn"); pg.wait_for_timeout(700)
    assert pg.evaluate("document.getElementById('bg-panel').classList.contains('open')")
    assert pg.evaluate("getComputedStyle(document.getElementById('bg-toggle')).display") == "none"     # (a phone has no tile; unchanged)
    assert not errors, errors
    ctx.close()
