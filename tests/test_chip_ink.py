"""B-1208-CONTRAST-1 (Luke 2026-12-08, Safari): on Civ Pro's detail pages the "14th Amendment Due Process" chip was pale green on a pale
green fill, and the prev/next labels under the chip row ("Fed. R. Civ. P. 14") were almost invisible. Every chip and prev/next label on a
detail page reaches WCAG AA (4.5:1) on its own fill and on the page, hovered too, for every consideration colour the engine assigns (and
pale ones an author picks), light and dark, in Classic, Amber and on a chosen colour background. Text that already reads keeps its colour.
The page checks run in WebKit, offline, and skip without Playwright."""
import copy
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import amber, chip_ink, retro  # noqa: E402
from alto.build.brief import ENTITY_PALETTE  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402

PALE = ["#86efac", "#bbf7d0", "#a7f3d0", "#fde68a", "#c4b5fd", "#e5e7eb", "#d9f99d", "#ffffff", "#111111"]
COLS = ENTITY_PALETTE + PALE
TID = "ink-test"


def _brief():
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    b = d["brief"]
    b["timeline_id"] = TID
    b["entities"] = [{"id": f"e{i}", "name": f"Consideration {i}", "role": "x", "color": c} for i, c in enumerate(COLS[:32])]
    for i, v in enumerate(b["axes"][0]["values"]):
        v["color"] = COLS[32 + i] if 32 + i < len(COLS) else COLS[i]
    ids = [e["id"] for e in b["entities"]]
    for i, n in enumerate(d["nodes"]):
        n["entity_ids"] = ids if i < 3 else [ids[i % 32]]
    return d


def _html():
    out = build_timeline(*load_brief(copy.deepcopy(_brief())))
    return out if isinstance(out, str) else out[0]


def test_every_page_carries_the_ink_layer_once():
    html = _html()
    assert html.count('<script id="alto-chip-ink">') == 1
    assert "#detail-page .char-chip" in chip_ink.block() and "#nav-prev-label" in chip_ink.block()


pw = pytest.importorskip("playwright.sync_api")

MEASURE = r"""() => {
 function parse(s){ var m=/^rgba?\(([^)]+)\)/.exec(s||''),k=1; if(!m){ m=/^color\(srgb ([^)]+)\)/.exec(s||''); k=255; } if(!m) return null;
  var p=m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat); return [p[0]*k,p[1]*k,p[2]*k,p.length>3?p[3]:1]; }
 function over(a,b){ var t=a[3]; return [a[0]*t+b[0]*(1-t),a[1]*t+b[1]*(1-t),a[2]*t+b[2]*(1-t),1]; }
 function lum(c){ return [0,1,2].reduce(function(s,i){ var v=c[i]/255; v=v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4); return s+v*[.2126,.7152,.0722][i]; },0); }
 function cr(a,b){ var x=lum(a),y=lum(b); return (Math.max(x,y)+.05)/(Math.min(x,y)+.05); }
 var R=document.documentElement, dark=R.classList.contains('dark'), root=parse(getComputedStyle(R).backgroundColor)||[0,0,0,0];
 var base=over(root, dark?[28,28,30,1]:[255,255,255,1]);
 function back(el){ var st=[]; for(var e=el;e&&e!==R;e=e.parentElement){ var c=parse(getComputedStyle(e).backgroundColor); if(c&&c[3]>0){ st.push(c); if(c[3]>0.99) break; } }
   var bg=base; for(var i=st.length-1;i>=0;i--) bg=over(st[i],bg); return bg; }
 var out=[];
 document.querySelectorAll('#detail-page .char-chip, #nav-prev-label, #nav-next-label').forEach(function(el){
   if(el.querySelector('.wrap-pill')||!(el.textContent||'').trim()) return;
   var t=parse(getComputedStyle(el).color), op=1; for(var e=el;e&&e!==R;e=e.parentElement) op*=parseFloat(getComputedStyle(e).opacity);
   if(el.classList.contains('char-chip')) op*=0.75;                 // its hover fade
   var own=parse(getComputedStyle(el).backgroundColor)||[0,0,0,0], bg=back(el), tt=[t[0],t[1],t[2],t[3]*op];
   var r=cr(over(tt,bg),bg); if(own[3]<0.5) r=Math.min(r, cr(over(tt,base),base));
   out.push({k:el.id||'chip', t:(el.textContent||'').trim().slice(0,40), r:+r.toFixed(2), inked:el.style.getPropertyPriority('color')==='important'});
 });
 return out; }"""


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("inksite")
    (d / "t.html").write_text(_html(), encoding="utf-8")
    (d / "retro").mkdir()
    for name, text in (amber.amber_asset(), retro.retro_asset()):
        (d / "retro" / name).write_text(text, encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/t.html"
    srv.shutdown()
    srv.server_close()


@pytest.fixture(scope="module")
def webkit():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


def _open(webkit, site, dark, look):
    ctx = webkit.new_context(viewport={"width": 1440, "height": 900})
    init = "localStorage.setItem('alto-theme-v1',%s);" % json.dumps("dark" if dark else "light")
    if look.startswith("c-"):
        init += "localStorage.setItem(%s,JSON.stringify({v:%s}));" % (json.dumps(f"alto-hl-{TID}-bg"), json.dumps(look))
    ctx.add_init_script(init)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_timeout(1000)
    if look == "amber":
        pg.evaluate("window._altoStyle.set('amber')")
        pg.wait_for_timeout(600)
        assert "alto-amber" in pg.evaluate("document.documentElement.className")
    pg.evaluate("c=>NODES.forEach((n,i)=>n.color=c[i%c.length])", COLS)    # the prev/next labels wear the neighbour's colour
    return ctx, pg, errors


def _pages(pg):
    rows = []
    shows = ([("node", n) for n in pg.evaluate("[1,2,5,9,14].map(i=>NODES[i].id)")]
             + [("env", v) for v in pg.evaluate("Object.keys(ENVS).slice(1,5)")] + [("char", c) for c in ("e9", "e10", "e18", "e19")])
    for kind, i in shows:
        pg.evaluate("([k,i])=>showDetail(k,i)", [kind, i])
        pg.wait_for_timeout(250)
        rows += [dict(r, page=f"{kind}:{i}") for r in pg.evaluate(MEASURE)]
    return rows


@pytest.mark.parametrize("look", ["classic", "amber", "c-sand"])
@pytest.mark.parametrize("dark", [False, True])
def test_every_chip_and_prev_next_label_reads_at_aa(webkit, site, dark, look):
    ctx, pg, errors = _open(webkit, site, dark, look)
    rows = _pages(pg)
    assert len([r for r in rows if r["k"] == "chip"]) > 40 and len([r for r in rows if r["k"] != "chip"]) > 15
    low = [r for r in rows if r["r"] < 4.5]
    assert not low, low[:6]
    assert not errors, errors
    ctx.close()


def test_a_chip_that_already_reads_keeps_its_colour_and_its_fill_keeps_the_hue(webkit, site):
    """Dark Classic: a light pastel already reads, so it is left exactly as it was; a deep slate is lifted, its fill and border untouched."""
    ctx, pg, errors = _open(webkit, site, True, "classic")
    pg.evaluate("showDetail('node', NODES[1].id)")
    pg.wait_for_timeout(300)
    got = pg.evaluate("""(()=>{ const o={}; document.querySelectorAll('#detail-page .char-chip').forEach(e=>{
        o[e.textContent.trim().replace(/^\\S+\\s/,'')]={inl:e.getAttribute('style'), col:getComputedStyle(e).color, imp:e.style.getPropertyPriority('color')}; }); return o; })()""")
    pastel = got["Consideration 7"]                      # #7dd3fc on dark: reads already
    assert pastel["imp"] == "" and pastel["col"] == "rgb(125, 211, 252)", pastel
    slate = got["Consideration 18"]                      # #475569 on dark: lifted
    assert slate["imp"] == "important" and slate["col"] != "rgb(71, 85, 105)", slate
    assert "border-color: rgba(71, 85, 105, 0.267)" in slate["inl"] and "background: rgba(71, 85, 105, 0.067)" in slate["inl"]
    assert not errors, errors
    ctx.close()


def test_the_ink_follows_a_theme_switch(webkit, site):
    """The same chip is deepened in light and given its own colour back (or lifted) after switching to dark, without a reload."""
    ctx, pg, errors = _open(webkit, site, False, "classic")
    pg.evaluate("showDetail('node', NODES[1].id)")
    pg.wait_for_timeout(300)
    before = _pages(pg)
    assert not [r for r in before if r["r"] < 4.5]
    pg.evaluate("document.documentElement.classList.add('dark')")
    pg.wait_for_timeout(300)
    after = pg.evaluate(MEASURE)
    assert not [r for r in after if r["r"] < 4.5], [r for r in after if r["r"] < 4.5][:5]
    assert not errors, errors
    ctx.close()
