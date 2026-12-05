"""Detail-page zoom (B-1205-DETAILZOOM, engine_patches.py overview-zooms-alone): an open detail page owns every zoom
gesture wherever it lands -- Safari's gesture events, ctrl+wheel and the keyboard on a Mac, two fingers on a phone --
and the words under the fingers stay there. Over the bars it used to enlarge a card on the hidden timeline instead;
on a phone a pinch could slide to the next item. WebKit, desktop and phone."""
import functools
import http.server
import socketserver
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.engine_patches import PATCHES  # noqa: E402
from alto.engine import template as engine_template  # noqa: E402
from test_study_browser import _brief  # noqa: E402


def _page():
    d = _brief()
    d["nodes"][0]["sections"].insert(0, {"h": "Long read", "t": " ".join(
        ["Offer and acceptance form the agreement; the objective theory looks to outward expression."] * 12)})
    return build_timeline(*load_brief(d))[0]


def test_the_swipe_anchor_matches_the_engine_once():
    p = next(x for x in PATCHES if x["name"] == "overview-zooms-alone-detail-swipe")
    assert engine_template("timeline_template.html").count(p["old"]) == 1


def test_the_detail_page_takes_zoom_gestures_before_anyone_else():
    html = _page()
    i = html.index('<script id="alto-overview-zoom">')
    body = html[i:html.index("</script>", i)]
    for ev in ("gesturestart", "gesturechange", "gestureend"):
        assert f"window.addEventListener('{ev}'" in body
    assert "{passive:wPassive, capture:true}" in body                 # Safari's wheel stays passive (gesture events pinch there)
    assert "if(!document.documentElement.classList.contains('mobile')) return;" not in body   # pinch on every touch page
    assert i < html.index('<script id="alto-focus-mode">')


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    root = tmp_path_factory.mktemp("dzoom")
    (root / "page.html").write_text(_page(), encoding="utf-8")
    h = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(h, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/page.html"
    srv.shutdown()


@pytest.fixture(scope="module")
def webkit():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


HELP = r"""window.__pz = {
 st(){ const dc=document.getElementById('detail-content'), dp=document.getElementById('detail-page');
   const m=/scale\(([\d.]+)\)/.exec(dc.style.transform); return {k: m ? +m[1] : 1, focus: window._focusedNodeId||null,
   sl: dp.scrollLeft, st: dp.scrollTop, item: window._currentDetailId, tx: dp.style.transform||''}; },
 mark(x,y){ this.m=this.loc(x,y); return this.m && [this.m[0],this.m[1]]; },
 loc(x,y){ const c=document.getElementById('detail-content'), r=c.getBoundingClientRect(), cs=getComputedStyle(c), v=r.width/c.offsetWidth;
   return [(x-r.left)/v-parseFloat(cs.paddingLeft), (y-r.top)/v-parseFloat(cs.paddingTop), v]; },
 err(x,y){ if(!this.m) return null; const n=this.loc(x,y); return (Math.hypot(n[0]-this.m[0], n[1]-this.m[1])*n[2]); },
 gest(t,x,y,s){ const tg=document.elementFromPoint(x,y), e=new Event(t,{bubbles:true,cancelable:true});
   for(const [k,v] of [['scale',s],['rotation',0],['clientX',x],['clientY',y]]) Object.defineProperty(e,k,{value:v}); tg.dispatchEvent(e); },
 touch(t,pts,tg){ tg=tg||document.elementFromPoint(pts[0][0],pts[0][1]); const ts=pts.map((p,i)=>({identifier:i,target:tg,clientX:p[0],clientY:p[1]}));
   const e=new Event(t,{bubbles:true,cancelable:true}), on=t==='touchend'?[]:ts;
   for(const [k,v] of [['touches',on],['targetTouches',on],['changedTouches',ts]]) Object.defineProperty(e,k,{value:v}); tg.dispatchEvent(e); }
};"""
TEXT = """() => { const e=document.querySelector('#detail-content .detail-section p'); e.scrollIntoView({block:'center'});
  const r=e.getBoundingClientRect(); return [Math.round(r.left+180), Math.round(r.top+14)]; }"""


IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
          "Version/18.0 Mobile/15E148 Safari/604.1")


def _open(webkit, url, phone, ua=None):
    vp = {"width": 390, "height": 844} if phone else {"width": 1400, "height": 900}
    ctx = webkit.new_context(viewport=vp, has_touch=phone, is_mobile=phone, **({"user_agent": ua} if ua else {}))
    pg = ctx.new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(1300)
    pg.evaluate(HELP)
    pg.evaluate("showDetail('node','formation')")
    pg.wait_for_timeout(700)
    return ctx, pg


def _pinch(pg, x, y, s=2.0):
    pg.evaluate("([x,y])=>__pz.gest('gesturestart',x,y,1)", [x, y])
    for k in (1.2, 1.5, s):
        pg.evaluate("([x,y,s])=>__pz.gest('gesturechange',x,y,s)", [x, y, k])
    pg.evaluate("([x,y,s])=>__pz.gest('gestureend',x,y,s)", [x, y, s])


def test_desktop_pinch_anywhere_zooms_the_page_and_holds(webkit, url):
    ctx, pg = _open(webkit, url, False)
    try:
        x, y = pg.evaluate(TEXT)
        pg.evaluate("([x,y])=>__pz.mark(x,y)", [x, y])
        _pinch(pg, x, y)
        s = pg.evaluate("__pz.st()")
        assert s["k"] == pytest.approx(2, abs=.01) and s["focus"] is None
        assert pg.evaluate("([x,y])=>__pz.err(x,y)", [x, y]) < 4            # the words stay under the fingers
        # the bars and the margin: still the page, never a card on the timeline behind it
        for bx, by in ([700, 20], [700, 96], [30, 560]):
            pg.keyboard.press("Meta+0"); pg.wait_for_timeout(300)
            assert pg.evaluate("__pz.st()")["k"] == 1
            _pinch(pg, bx, by, 1.5)
            s = pg.evaluate("__pz.st()")
            assert s["k"] == pytest.approx(1.5, abs=.01) and s["focus"] is None, (bx, by, s)
        # ctrl+wheel (a mouse with ctrl in Safari, a pinch in Chrome)
        pg.keyboard.press("Meta+0"); pg.wait_for_timeout(300)
        x, y = pg.evaluate(TEXT)
        pg.evaluate("([x,y])=>__pz.mark(x,y)", [x, y])
        pg.mouse.move(x, y); pg.keyboard.down("Control")
        for _ in range(6):
            pg.mouse.wheel(0, -3); pg.wait_for_timeout(25)
        pg.keyboard.up("Control"); pg.wait_for_timeout(150)
        s = pg.evaluate("__pz.st()")
        assert s["k"] == pytest.approx(1.03 ** 6, abs=.02) and s["focus"] is None   # each notch once, nothing behind it
        # pan, re-render the same item: no snap back; another item: reset
        for _ in range(5):
            pg.mouse.wheel(60, 80); pg.wait_for_timeout(30)
        a = pg.evaluate("__pz.st()")
        pg.evaluate("showDetail('node','formation')"); pg.wait_for_timeout(1500)
        b = pg.evaluate("__pz.st()")
        assert b["k"] == a["k"] and a["sl"] > 0 and abs(b["sl"] - a["sl"]) < 2
        pg.keyboard.press("Meta+Equal"); pg.wait_for_timeout(60)
        mid = pg.evaluate("__pz.st()")["k"]
        pg.wait_for_timeout(300)
        end = pg.evaluate("__pz.st()")["k"]
        assert end == pytest.approx(b["k"] * 1.25, abs=.01) and mid < end   # ⌘+ glides
        pg.evaluate("navNode(1)"); pg.wait_for_timeout(600)
        assert pg.evaluate("__pz.st()")["k"] == 1
        assert not pg.errs, pg.errs
    finally:
        ctx.close()


def _swipe(pg):
    tg = "document.getElementById('detail-content')"
    pg.evaluate(f"(p)=>__pz.touch('touchstart',p,{tg})", [[300, 600]])
    for xx in (260, 180, 90, 40):
        pg.evaluate(f"(p)=>__pz.touch('touchmove',p,{tg})", [[xx, 600]])
    pg.evaluate(f"(p)=>__pz.touch('touchend',p,{tg})", [[40, 600]]); pg.wait_for_timeout(700)


# html.mobile (the phone's card view, iPhone UA) and a desktop page at phone size (as the whole-view phone page is)
@pytest.mark.parametrize("ua", [IPHONE, None], ids=["card-view", "whole-view"])
def test_phone_pinch_zooms_and_never_swipes_to_the_next_item(webkit, url, ua):
    ctx, pg = _open(webkit, url, True, ua)
    try:
        assert pg.evaluate("document.documentElement.classList.contains('mobile')") == bool(ua)
        if ua:                                                         # unzoomed, a sideways swipe still turns the page
            _swipe(pg)
            assert pg.evaluate("__pz.st()")["item"] != "formation"
            pg.evaluate("showDetail('node','formation')"); pg.wait_for_timeout(600)
        x, y = pg.evaluate(TEXT)
        x = 190
        pg.evaluate("([x,y])=>__pz.mark(x,y)", [x, y])
        item = pg.evaluate("__pz.st()")["item"]
        pts = lambda d: [[x - d, y - d * .5], [x + d, y + d * .5]]
        pg.evaluate("(p)=>__pz.touch('touchstart',p)", pts(40))
        for d in (50, 62, 80):
            pg.evaluate("(p)=>__pz.touch('touchmove',p)", pts(d))
        assert pg.evaluate("([x,y])=>__pz.err(x,y)", [x, y]) < 4
        pg.evaluate("(p)=>__pz.touch('touchend',p)", pts(80)); pg.wait_for_timeout(400)
        s = pg.evaluate("__pz.st()")
        assert s["k"] == pytest.approx(2, abs=.02) and s["tx"] in ("", "translateX(0px)") and s["item"] == item
        # zoomed: a sideways finger pans the page, it does not slide to the next item
        _swipe(pg)
        s = pg.evaluate("__pz.st()")
        assert s["item"] == item and s["k"] > 1.9 and s["tx"] in ("", "translateX(0px)")
        assert pg.evaluate("getComputedStyle(document.getElementById('detail-page')).touchAction") in ("pan-x pan-y", "auto")
        assert not pg.errs, pg.errs
    finally:
        ctx.close()
