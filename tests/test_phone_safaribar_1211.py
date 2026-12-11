"""B-1211-SAFARIBAR (Luke 2026-12-11, iPhone: "the bottom Safari bar" stays on, "the page cuts off early").

Safari (iOS 26 on) shows the page's own pixels under its toolbar, and collapses it as the page is scrolled, only when nothing position:fixed / sticky sits on the
screen's bottom edge; a fixed piece there makes it paint a flat strip with the page cut off at its top edge (engine_patches.py mobile-runway-behind-bars).
The phone layer put its edge tabs and the names row back to fixed over the runway's absolute. WebKit emulation cannot show Safari's chrome, so this asserts what
makes it happen: on a phone page the DOCUMENT is the scroller (the runway) and nothing visible is fixed or sticky within 90 pt of the bottom edge, on the
home card view, the Whole view and a detail page, Classic and Retro."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(Path(__file__).resolve().parent)]
try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    import torts_fixture as tf
    pm._playwright()
except Exception:      # pragma: no cover
    pw = None


@pytest.fixture(scope="module")
def rig():
    if pw is None:
        pytest.skip("no Playwright")
    srv = pm.serve({"t": tf.page()}, {}, {})
    p = pw.sync_playwright().start()
    try:
        b = p.webkit.launch()
    except Exception as e:
        p.stop(); srv.shutdown(); pytest.skip(f"no WebKit: {e}")
    yield b, srv.server_address[1]
    b.close(); p.stop(); srv.shutdown()


@pytest.mark.parametrize("detail", [0, 1])
@pytest.mark.parametrize("view", ["card", "whole"])
@pytest.mark.parametrize("look", ["classic", "retro"])
def test_nothing_fixed_at_the_bottom_edge_and_the_document_is_the_scroller(rig, look, view, detail):
    b, port = rig
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2, user_agent=pm.UA)
    pg = ctx.new_page()
    try:
        pg.goto(f"http://127.0.0.1:{port}/t.html?style={look}&view={view}", wait_until="load"); pg.wait_for_timeout(2200)
        if detail:
            i = pg.evaluate("[...document.querySelectorAll('.node[id^=node-]')][0].id.slice(5)")
            pg.evaluate(f"showDetail('node',{json.dumps(i)})"); pg.wait_for_timeout(1300)
        pg.evaluate("document.documentElement.classList.remove('pmin-idle')"); pg.wait_for_timeout(400)
        m = pg.evaluate("""(()=>{const vh=innerHeight,bad=[];for(const e of document.querySelectorAll('body *')){const c=getComputedStyle(e);
          if(c.position!=='fixed'&&c.position!=='sticky')continue;if(c.display==='none'||c.visibility==='hidden')continue;
          const r=e.getBoundingClientRect();if(r.width<2||r.height<2)continue;if(r.bottom>vh-90)bad.push((e.id||String(e.className))+' '+c.position+' '+Math.round(r.bottom));}
          const de=document.documentElement,dp=document.getElementById('detail-page');
          return {bad,rw:de.classList.contains('rw'),docScroll:de.scrollHeight-innerHeight,oy:getComputedStyle(de).overflowY,dpPos:dp&&getComputedStyle(dp).position}})()""")
        assert m["rw"] and m["oy"] == "scroll" and m["docScroll"] > 0, m       # the document scrolls (the runway), not an inner box that ends above the bar
        assert not m["bad"], m                                                    # nothing fixed at the foot: Safari shows the page under its toolbar
        assert m["dpPos"] in (None, "absolute"), m
    finally:
        ctx.close()
