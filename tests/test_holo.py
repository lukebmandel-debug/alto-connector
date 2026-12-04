"""Holographic (alto/build/holo.py): the third style, after Classic and Retro (Luke, 2026-10-28: "On holographic style, i like B, but make
sure that text is not blending into the background too much.").

The hard condition is WCAG AA on every page, light and dark. Here: (1) every token pair the rules can put together is computed against the
floor (4.5:1 text, 3:1 a line), (2) the sheet carries no Retro leftovers, (3) a page holds only the switch, and (4) in a browser the
computed colour of every piece of text on a real timeline page is measured against what is really under it, in both themes.
The browser parts are skipped when Playwright is not installed."""
import http.server
import json
import re
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import backgrounds_import as bi, holo, holo_backgrounds as hb, pages, palace_assets, retro   # noqa: E402
from alto.build.builder import build_timeline, load_brief       # noqa: E402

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
def outline():
    return _build("outline")


# ── the floor, by arithmetic ────────────────────────────────────────────────

@pytest.mark.parametrize("theme", ["dark", "light"])
def test_every_token_pair_meets_wcag_aa(theme):
    t = holo.TOKENS[theme]
    bad = [(f, b, round(holo.contrast(t[f], t[b]), 2), need) for f, b, need in holo.PAIRS if holo.contrast(t[f], t[b]) < need]
    assert not bad, bad


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_every_unit_hue_reads_on_every_plate(theme):
    t, u = holo.TOKENS[theme], holo.UNITS[theme]
    bad = [(i, b, round(holo.contrast(u[i], t[b]), 2)) for i, b, need in holo.UNIT_PAIRS if holo.contrast(u[i], t[b]) < need]
    assert not bad, bad


def test_the_contrast_arithmetic_is_wcag():
    assert round(holo.contrast("#000000", "#ffffff"), 2) == 21.0
    assert round(holo.contrast("#777777", "#ffffff"), 2) == 4.48            # the classic just-failing grey


def test_the_sheet_is_retro_re_inked_with_no_gold_and_no_frame():
    c = holo.css()
    assert "html.alto-holo" in c and "html.alto-holo.dark" in c
    for gone in ("#d9ae55", "#efe6cf", "#b9b2a0", "217,174,85", "#sk-frame", "#sk-mark", "font-family", "X ", "FONT"):
        assert gone not in c, gone
    for anchor in ("#world .node-card", "#river-svg path", "#detail-page", "#lanes-svg .ln-main", ".pal-svg .pl-tube", "#bldg-root", "#wpal-root", ".lu-chip",
                   "#title-bar", "#nav .nav-btn", "#pmin-find"):
        assert anchor in c, anchor
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", holo.ink(retro.HOME_CSS))   # the homepage's Retro plates are all re-inked
    assert "#mode-toggle" in c and "X #mode-toggle:not(#_):not(#__){display:none !important;}" in holo.HOLO_CSS   # dark only like Retro, a phone's too (2026-11-13); the chip keeps its square look (Art, fix 1)
    assert re.search(r"#mode-toggle[^{]*\{[^}]*border-radius:0", c)


# ── what a page carries ─────────────────────────────────────────────────────

def test_the_look_is_a_hosted_script_and_the_page_holds_only_its_hook(outline):
    name, text = holo.holo_asset()
    assert holo.PATH == "/holo/" + name and ("holo", name, text) in palace_assets.assets()
    assert palace_assets.find(holo.PATH)[1] == text
    head = re.search(r'<script id="alto-bg-head">(.*?)</script>', outline, re.S).group(1)
    assert json.dumps(holo.PATH) in head and "-style" in head
    assert "alto-holo-css" not in outline and "html.alto-holo" not in outline


def test_the_system_and_the_homepage_carry_the_layer_too():
    page = _build("outline", layout="solar")
    head = re.search(r'<script id="alto-bg-head">(.*?)</script>', page, re.S).group(1)
    assert "_altoHoloLayer" in head and json.dumps(holo.PATH) in head
    assert "Holographic" in page and "_altoHoloLayer" in page               # the System's own switch


def test_the_picker_offers_holographic():
    js = bi.lib_js()
    assert "'Holographic'" in js and "'Retro'" in js


# ── in a browser ───────────────────────────────────────────────────────────

# every element with text of its own: its colour against what is really under it (backgrounds composited up the tree; an image or a
# gradient is read as its own colour where it is a plain one, else the nearest solid below it), WCAG's 4.5 (3 for large text)
AUDIT_JS = r"""(function(){
function parse(c){ var m=c.match(/rgba?\(([^)]+)\)/); if(!m) return null; var p=m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; }
function over(t,u){ var a=t.a+u.a*(1-t.a); return a? {r:(t.r*t.a+u.r*u.a*(1-t.a))/a,g:(t.g*t.a+u.g*u.a*(1-t.a))/a,b:(t.b*t.a+u.b*u.a*(1-t.a))/a,a:a}:{r:0,g:0,b:0,a:0}; }
function lum(c){ var f=function(v){ v/=255; return v<=.03928? v/12.92 : Math.pow((v+.055)/1.055,2.4); }; return .2126*f(c.r)+.7152*f(c.g)+.0722*f(c.b); }
function bgOf(el){ var stack=[]; for(var e=el;e&&e.nodeType===1;e=e.parentElement){ var s=getComputedStyle(e), c=parse(s.backgroundColor); if(c&&c.a>0) stack.push(c); if(c&&c.a>=.99) break; }
  var acc={r:255,g:255,b:255,a:1}; if(!stack.length||stack[stack.length-1].a<.99){ var h=parse(getComputedStyle(document.documentElement).backgroundColor); if(h&&h.a>0) acc=h; }
  for(var i=stack.length-1;i>=0;i--) acc=over(stack[i],acc); return acc; }
var bad=[], seen=0;
document.querySelectorAll('body *').forEach(function(el){
  if(!el.childNodes) return; var own=''; el.childNodes.forEach(function(n){ if(n.nodeType===3) own+=n.nodeValue; }); own=own.trim(); if(!own) return;
  if(/^(SCRIPT|STYLE|NOSCRIPT|TITLE)$/.test(el.tagName)) return;
  var s=getComputedStyle(el), r=el.getBoundingClientRect();
  if(s.visibility==='hidden'||s.display==='none'||+s.opacity===0||r.width<2||r.height<2||r.bottom<0||r.right<0||r.top>innerHeight||r.left>innerWidth) return;
  for(var p=el;p;p=p.parentElement){ var ps=getComputedStyle(p); if(ps.display==='none'||ps.visibility==='hidden'||+ps.opacity===0) return; }
  seen++; var fg=parse(s.color); if(!fg) return; var bg=bgOf(el), op=1; for(var q=el;q&&q.nodeType===1;q=q.parentElement) op*=+getComputedStyle(q).opacity;
  fg.a=fg.a*op; var f=over(fg,bg), L1=lum(f), L2=lum(bg), ratio=(Math.max(L1,L2)+.05)/(Math.min(L1,L2)+.05);
  var fs=parseFloat(s.fontSize), large=fs>=24||(fs>=18.66&&+s.fontWeight>=700), need=large?3:4.5;
  if(ratio<need) bad.push({t:own.slice(0,40), ratio:Math.round(ratio*100)/100, need:need, fg:s.color, bg:'rgb('+Math.round(bg.r)+','+Math.round(bg.g)+','+Math.round(bg.b)+')',
    el:el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+(el.className&&el.className.baseVal===undefined?'.'+String(el.className).trim().split(/\s+/).join('.'):'')});
});
return {seen:seen, bad:bad}; })()"""


HOME = [{"name": "Law", "pid": "p", "courses": [
    {"title": "Torts", "href": "t.html", "sub": "3 units", "courseId": "a", "units": ["#4a9eff", "#f43f5e", "#10b981"]},
    {"title": "Contracts", "href": "t.html", "sub": "0 units", "courseId": "b", "units": []}]}]


@pytest.fixture(scope="module")
def site(outline, tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("holosite")
    (d / "t.html").write_text(outline, encoding="utf-8")
    (d / "h.html").write_text(pages.build_home(HOME), encoding="utf-8")
    (d / "s.html").write_text(_build("outline", layout="solar"), encoding="utf-8")
    (d / "r.html").write_text(pages.build_reports([], ""), encoding="utf-8")
    (d / "holo").mkdir()
    (d / "retro").mkdir()
    name, text = holo.holo_asset()
    (d / "holo" / name).write_text(text, encoding="utf-8")
    name, text = retro.retro_asset()
    (d / "retro" / name).write_text(text, encoding="utf-8")
    from alto.build import phone as _phone       # (the Whole view's hosted script)
    name, text = _phone.phone_asset()
    (d / "phone").mkdir(exist_ok=True)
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


@pytest.fixture(params=["chromium", "webkit"])
def browser(request):
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = getattr(p, request.param).launch()
        except Exception as e:
            pytest.skip(f"no {request.param}: {e}")
        yield b
        b.close()


@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("size", [(1400, 900), (390, 844)])
def test_text_on_a_timeline_page_meets_aa_in_both_themes_and_sizes(browser, site, dark, size):
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, has_touch=size[0] < 500, is_mobile=size[0] < 500)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(500)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.documentElement.classList.contains('alto-holo') && !!document.getElementById('alto-holo-css')")
    assert pg.evaluate("window._altoStyle.get()") == "holo"
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    pg.wait_for_timeout(300)
    res = pg.evaluate(AUDIT_JS)
    assert res["seen"] > 8, res
    assert not res["bad"], res["bad"][:12]
    # square, like Retro: the cards and the bar's chips have no round corners
    assert pg.evaluate("[...document.querySelectorAll('#world .node-card')].every(c => getComputedStyle(c).borderTopLeftRadius === '0px')")
    # remembered per timeline, and Classic comes back clean
    pg.evaluate("window._altoStyle.set('classic')")
    assert not pg.evaluate("document.documentElement.classList.contains('alto-holo')")
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("size", [(1400, 900), (390, 844)])
def test_text_on_the_homepage_meets_aa_in_both_themes_and_sizes(browser, site, dark, size):
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, has_touch=size[0] < 500, is_mobile=size[0] < 500)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site + "/h.html")
    pg.wait_for_timeout(500)
    pg.evaluate("localStorage.clear()")
    assert pg.evaluate("window._altoStyle.list") == ["classic", "retro", "holo", "amber"]   # the homepage offers all four (alto-home: Classic | Retro)
    pg.evaluate("window._altoStyle.set('holo')")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    pg.wait_for_timeout(1200)   # (the colours ease over; measure once they have settled)
    assert pg.evaluate("document.documentElement.classList.contains('alto-holo') && !document.documentElement.classList.contains('alto-retro')")
    res = pg.evaluate(AUDIT_JS)
    assert res["seen"] > 4, res
    assert not res["bad"], res["bad"][:12]
    # square cards, like Retro's homepage (retro.HOME_CSS re-inked)
    assert pg.evaluate("[...document.querySelectorAll('.course-tile:not(.new-tile)')].every(c => getComputedStyle(c).borderTopLeftRadius === '0px')")
    pg.evaluate("window._altoStyle.set('retro')")
    assert pg.evaluate("document.documentElement.classList.contains('alto-retro') && !document.documentElement.classList.contains('alto-holo')")
    assert not errors, errors


def test_the_bars_follow_the_top_bar_rule(browser, site):
    """clear_top.py: no bar backgrounds where the page clears its top (html.ct-on: a desktop timeline); where it keeps them (a detail page,
    a phone: no ct-on) Holographic's bars are solid."""
    clear = ("rgba(0, 0, 0, 0)", "transparent")
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(400)
    pg.evaluate("localStorage.clear(); window._altoStyle.set('holo')")
    pg.wait_for_timeout(400)
    css = lambda sel, p: pg.evaluate("getComputedStyle(document.querySelector(%r)).%s" % (sel, p))
    assert pg.evaluate("document.documentElement.classList.contains('ct-on')")
    assert css("#title-bar", "backgroundColor") in clear and css("#nav", "backgroundColor") in clear
    assert css("#title-text", "backgroundColor") not in clear            # the name keeps its own solid plate instead
    assert css("#glass-slab", "borderTopWidth") == "0px"                  # no unit-colour sheet running up under the cleared bars
    pg.evaluate("document.documentElement.classList.add('detail-open')")
    pg.wait_for_timeout(300)
    assert not pg.evaluate("document.documentElement.classList.contains('ct-on')")
    assert css("#title-bar", "backgroundColor") not in clear
    ctx.close()


PHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"


def test_the_phone_whole_view_detail_page_is_the_readout_too(browser, site):
    """Integration brief (Art PASS on 50de9edf + Luke's 3A pick + L-1105-160112): the Whole view (the desktop page on a phone, html.phone-whole) gets the
    readout, not the older boxed look; the column is the Whole view's own (its gutters clear the edge tabs), no sideways scroll; light (portrait) and dark (landscape)."""
    for w, h in ((390, 844), (844, 390)):
        ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True, user_agent=PHONE_UA)
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(site + "/t.html")
        pg.wait_for_timeout(300)
        pg.evaluate("localStorage.clear()")
        pg.goto(site + "/t.html?view=whole")
        pg.wait_for_timeout(700)
        pg.evaluate("window._altoStyle.set('holo')")
        pg.wait_for_timeout(400)
        assert pg.evaluate("document.documentElement.classList.contains('phone-whole')") is True
        pg.evaluate("showDetail('node', 'offer')")
        pg.wait_for_timeout(600)
        q = lambda sel, prop: pg.evaluate("getComputedStyle(document.querySelector(%r)).%s" % (sel, prop))
        assert q("#detail-content .detail-header", "flexDirection") == "column" and q("#detail-content .detail-header", "textAlign") == "center"
        assert 0.9 < float(q("#detail-content .detail-section", "borderLeftWidth")[:-2]) < 1.5
        assert q("#detail-content .detail-section", "backgroundColor") in ("rgba(0, 0, 0, 0)", "transparent") and q("#detail-content .detail-section", "boxShadow") == "none"
        assert 70 < float(q("#detail-content .detail-symbol", "width")[:-2]) < 100
        geo = pg.evaluate("(function(){ var p=document.getElementById('detail-page'), r=document.querySelector('#detail-content .detail-section').getBoundingClientRect();"
                          " return [p.scrollWidth - p.clientWidth, r.left, innerWidth - r.right, r.width]; })()")
        assert geo[0] <= 0 and geo[1] >= 14 and geo[2] >= 14 and geo[3] >= 240, geo
        res = pg.evaluate(AUDIT_JS)
        assert res["seen"] > 3 and not res["bad"], res["bad"][:4]
        assert not errors, errors
        ctx.close()


def test_a_detail_page_is_a_readout_column_on_a_computer_and_on_a_phone(browser, site):
    """Luke, 2026-11-05 (item 3, option A; "Yes to all phone" and the standing phone rule): no boxes, one centred column, a lit line beside each
    section and a lit diamond for the symbol, on an outline page and a case page, text still at AA. A phone gets the same skin on the layout it
    has: the same order, its own padding, no horizontal scroll."""
    for w, h in ((1400, 900), (390, 844)):
        phone = w < 500
        ctx = browser.new_context(viewport={"width": w, "height": h}, has_touch=phone, is_mobile=phone, **({"user_agent": PHONE_UA} if phone else {}))
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(site + "/t.html")
        pg.wait_for_timeout(400)
        pg.evaluate("localStorage.clear(); window._altoStyle.set('holo')")
        pg.wait_for_timeout(400)
        assert pg.evaluate("document.documentElement.classList.contains('mobile')") == phone
        for typ, ident in (("node", "offer"), ("env", "lucy-v-zehmer")):
            pg.evaluate("showDetail(%r, %r)" % (typ, ident))
            pg.wait_for_timeout(500)
            q = lambda sel, prop, i=0: pg.evaluate("getComputedStyle(document.querySelectorAll(%r)[%d]).%s" % (sel, i, prop))
            assert pg.evaluate("document.querySelectorAll('#detail-content .detail-section').length") >= 3
            if phone:
                assert q("#detail-content .detail-header", "flexDirection") == "column"
                assert q("#detail-content .detail-header", "textAlign") == "center"
                assert 0.9 < float(q("#detail-content .detail-section", "borderLeftWidth")[:-2]) < 1.5
                assert q("#detail-content .detail-section", "backgroundColor") in ("rgba(0, 0, 0, 0)", "transparent")
                assert q("#detail-content .detail-section", "boxShadow") == "none"
                assert 70 < float(q("#detail-content .detail-symbol", "width")[:-2]) < 100        # a smaller diamond than a computer's 124
                assert pg.evaluate("[...document.querySelectorAll('#detail-content .detail-header, #detail-content .detail-section')].map(e => e.className.split(' ')[0]).slice(0, 2)") == ["detail-header", "detail-section"]
                geo = pg.evaluate("(function(){ var p=document.getElementById('detail-page'); var r=document.querySelector('#detail-content .detail-section').getBoundingClientRect();"
                                  " return [p.scrollWidth - p.clientWidth, r.left, innerWidth - r.right]; })()")
                assert geo[0] <= 0 and geo[1] >= 14 and geo[2] >= 14, geo                        # no sideways scroll; nothing near the page edge
            else:
                assert q("#detail-content .detail-header", "flexDirection") == "column"
                assert q("#detail-content .detail-header", "textAlign") == "center"
                assert 0.9 < float(q("#detail-content .detail-section", "borderLeftWidth")[:-2]) < 1.5
                assert q("#detail-content .detail-section", "backgroundColor") in ("rgba(0, 0, 0, 0)", "transparent")   # no box
                assert q("#detail-content .detail-section", "boxShadow") == "none"
                assert float(q("#detail-content .detail-symbol", "width")[:-2]) > 100
                col = pg.evaluate("(function(){ var r=document.getElementById('detail-content').getBoundingClientRect(); return [r.width, r.left+r.width/2]; })()")
                assert col[0] <= 1400 and abs(col[1] - w / 2) < 3     # one centred column
            res = pg.evaluate(AUDIT_JS)
            assert res["seen"] > 8, res
            assert not [b for b in res["bad"] if "detail" in b["el"] or b["el"].startswith(("h3", "p", "span.ol", "div.ol", "div.detail"))], res["bad"][:12]
        assert not errors, errors
        ctx.close()


@pytest.mark.parametrize("width", [700, 1100, 1440])
def test_the_wide_detail_band_never_scrolls_sideways_on_a_computer(browser, site, width):
    """Art look on 17-B (11 Nov 2026): the soft side fades of the wide band live in the column's own padding, so the page never scrolls sideways at any window
    width (the first build's plate reached 132 px past the column: 12 px of scroll at 1100, 67 at 700), on a Holo background (where the plate is drawn) and on plain ground."""
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(400)
    pg.evaluate("localStorage.clear(); window._altoStyle.set('holo')")
    pg.wait_for_timeout(400)
    for bg in (None, "h-grid-horizon"):
        if bg:
            pg.evaluate("window._altoBg.choose(%r)" % bg)
            pg.wait_for_timeout(300)
        pg.evaluate("showDetail('env', 'lucy-v-zehmer')")
        pg.wait_for_timeout(600)
        pg.evaluate("document.getElementById('detail-page').scrollLeft = 500")
        got = pg.evaluate("(function(){ var p=document.getElementById('detail-page'); return [p.scrollWidth - p.clientWidth, p.scrollLeft, document.documentElement.scrollWidth - innerWidth]; })()")
        assert got[0] <= 0 and got[1] == 0 and got[2] <= 0, (width, bg, got)
        if bg:
            assert pg.evaluate("document.documentElement.classList.contains('alto-bg-h')")
            plate = pg.evaluate("getComputedStyle(document.getElementById('detail-content'), '::before').backgroundImage")
            assert "clamp(" in plate or "linear-gradient" in plate, plate
    assert not errors, errors
    ctx.close()


def test_a_system_keeps_its_planets_round(browser, site):
    """Luke, 2026-10-30: "we don't want square planets": Holographic squares the cards, never a System's bodies."""
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    pg.goto(site + "/s.html")
    pg.wait_for_timeout(500)
    pg.evaluate("localStorage.clear(); (window._altoSolarStyles||window._altoStyle).set('holo')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.documentElement.classList.contains('alto-holo')")
    radii = pg.evaluate("[...document.querySelectorAll('#world .node[data-solar] .node-card')].map(c => getComputedStyle(c).borderTopLeftRadius)")
    assert radii and all(r == "50%" for r in radii), radii
    ctx.close()



# ── the style's own backgrounds (holo_backgrounds.py) ──────────────────────

def test_each_holographic_background_keeps_its_ground_under_the_text_tokens():
    """Text sits on solid plates, but the free labels' ink must still read on each scene's ground (top, middle, bottom), light and dark."""
    e = hb.client_entries()
    assert len(e) == 11 and all(v["k"] == "h" and v["g"] == "Holographic" for v in e.values())
    for hid, v in e.items():
        for theme, key in (("light", "l"), ("dark", "d")):
            grounds = re.findall(r"#[0-9a-f]{6}", v[key]["b"].rsplit("linear-gradient", 1)[1])
            assert len(grounds) == 3, hid
            for g in grounds:
                for ink in ("tx", "mu", "ac"):
                    assert holo.contrast(holo.TOKENS[theme][ink], g) >= 4.5, (hid, theme, ink, g)


def test_the_backgrounds_ride_in_the_hosted_script_not_the_page(outline):
    assert "h-neon-rain" in holo.ASSET and "h-neon-rain" not in outline


def test_holographic_backgrounds_are_offered_only_in_holographic(browser, site):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(400)
    pg.evaluate("localStorage.clear()")
    heads = "[...document.querySelectorAll('#bg-panel .bg-h')].map(h => h.textContent)"
    pg.click("#bg-toggle")
    pg.wait_for_timeout(400)
    assert "Holographic" not in pg.evaluate(heads)                       # Classic: not offered
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(500)
    assert "Holographic" in pg.evaluate(heads)                           # Holographic: its own section
    pg.click('.bg-tile[data-bg="h-neon-rain"]')
    pg.wait_for_timeout(400)
    cls = "document.documentElement.classList"
    assert pg.evaluate(cls + ".contains('alto-bg-h')")
    assert "data:image/svg+xml" in pg.evaluate("getComputedStyle(document.getElementById('page-bg'), '::before').backgroundImage")
    assert pg.evaluate("getComputedStyle(document.getElementById('page-bg'), '::before').display") != "none"
    pg.evaluate("window._altoStyle.set('classic')")                      # back in Classic: no background, no section; the choice is kept
    pg.wait_for_timeout(400)
    assert not pg.evaluate(cls + ".contains('alto-bg')") and "Holographic" not in pg.evaluate(heads)
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(400)
    assert pg.evaluate(cls + ".contains('alto-bg-h')")
    assert pg.evaluate(heads).count("Holographic") == 1
    assert not errors, errors
    ctx.close()


# what a non-Holographic background chosen (or saved earlier) looks like in Holographic, and what the picker offers there (Luke, 2026-11-05: "with the
# non-holo backgrounds, it reverts to a default background, which cuts off when you scroll down. Only the holo backgrounds should be available as well")
PICKER_JS = ("[...document.querySelectorAll('#bg-panel .bg-sec')].filter(s => getComputedStyle(s).display !== 'none' && s.querySelector('.bg-tile'))"
             ".map(s => [(s.querySelector('.bg-h') || {}).textContent || '', [...s.querySelectorAll('.bg-tile')].map(t => t.getAttribute('data-bg'))])")


@pytest.mark.parametrize("page,phone", [("t.html", False), ("h.html", False), ("r.html", False), ("h.html", True), ("r.html", True)])
def test_the_holographic_picker_lists_only_the_holographic_backgrounds_and_keeps_a_saved_choice(browser, site, page, phone):
    """(Luke's standing phone rule, L-1105-160112@Board: a phone's picker follows too.)"""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True) if phone else browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site + "/" + page)
    pg.wait_for_timeout(500)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("window._altoBg.choose('moraine-lake')")                 # a saved photograph
    pg.evaluate("document.getElementById('bg-toggle').click()")
    pg.wait_for_timeout(300)
    classic = pg.evaluate(PICKER_JS)
    assert any(h == "Space" for h, _ in classic) and any(h == "Colors" for h, _ in classic)       # Classic: the whole list, as before
    pg.evaluate("window._altoStyle.set('holo')") if page == "t.html" else pg.evaluate(
        "(localStorage.setItem('alto-bg-home-v1-style','holo'), window._altoStyle && window._altoStyle.set('holo'))")
    pg.wait_for_timeout(700)
    pg.evaluate("document.getElementById('bg-panel').classList.contains('open') || document.getElementById('bg-toggle').click()")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.documentElement.classList.contains('alto-holo')")
    holo_list = pg.evaluate(PICKER_JS)
    tiles = [t for h, ts in holo_list if h != "Yours" for t in ts]       # "Yours" is the Import tile's section, never removed (CEO ruling C-1107-0135)
    assert [h for h, _ in holo_list if h] == ["Holographic", "Yours"], holo_list
    assert tiles and all(t == "" or t.startswith("h-") for t in tiles), tiles
    assert pg.evaluate("window._altoBg.read()") == "moraine-lake"        # not deleted
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(500)
    pg.evaluate("document.getElementById('bg-panel').classList.contains('open') || document.getElementById('bg-toggle').click()")
    pg.wait_for_timeout(300)
    back = pg.evaluate(PICKER_JS)
    assert any(h == "Space" for h, _ in back) and pg.evaluate("window._altoBg.read()") == "moraine-lake"
    assert pg.evaluate("document.documentElement.classList.contains('alto-bg')")
    assert not errors, errors
    ctx.close()


def test_a_non_holographic_background_leaves_the_holographic_ground_over_the_whole_scroll(browser, psite):
    """The fallback ground (the grid) lives on the fixed page-bg layer, not on the body (whose box ends at the first screen)."""
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h45.html")
    pg.wait_for_timeout(1200)
    pg.evaluate("window._altoBg.choose('moraine-lake')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("window._altoBg.read()") == "moraine-lake"
    pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.documentElement.scrollHeight") > 1800 and pg.evaluate("scrollY") > 900
    r = pg.evaluate("""()=>{const pb=document.getElementById('page-bg'), cs=getComputedStyle(pb), b=pb.getBoundingClientRect(), bs=getComputedStyle(document.body);
        return {pos:cs.position, top:b.top, bottom:b.bottom, w:b.width, img:cs.backgroundImage.slice(0,40), body:bs.backgroundImage + '|' + bs.backgroundColor,
                before:getComputedStyle(pb,'::before').display}}""")
    assert r["pos"] == "fixed" and r["top"] <= 0 and r["bottom"] >= 900 and r["w"] >= 1400, r
    assert r["img"].startswith("repeating-linear-gradient"), r
    assert r["body"].endswith("rgba(0, 0, 0, 0)") and r["body"].startswith("none"), r
    assert r["before"] == "none"                                           # no photograph under Holographic
    ctx.close()


@pytest.mark.parametrize("width", [1440, 1024])
def test_back_sits_on_the_clef_line_and_clear_of_the_header_line(browser, site, width):
    """Luke, 2026-11-01 (Holographic CASES index): Back sat lower than the name and wordmark with its bottom edge on the header line. Retro lowers
    the whole header row 8px and Back with it; Holographic keeps the row where Classic has it, so Back must not carry the shift."""
    ctx = browser.new_context(viewport={"width": width, "height": 900})
    pg = ctx.new_page()
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(500)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(400)
    pg.evaluate("showDetail('node', NODE_ORDER[0])")
    pg.wait_for_timeout(900)
    r = pg.evaluate("""()=>{const q=s=>document.querySelector(s).getBoundingClientRect(), b=q('#desk-back'), m=q('#title-bar .brand-mark'), t=q('#title-bar'), w=q('#title-bar .brand-word');
      return {bc:b.top+b.height/2, mc:m.top+m.height/2, wc:w.top+w.height/2, bb:b.bottom, barb:t.bottom, on:document.documentElement.classList.contains('alto-holo'),
              disp:getComputedStyle(document.getElementById('desk-back')).display}}""")
    assert r["on"] and r["disp"] != "none", r
    assert abs(r["bc"] - r["mc"]) < 0.6 and abs(r["bc"] - r["wc"]) < 0.6, r
    assert r["bb"] <= r["barb"] - 4, r
    ctx.close()


# ── the homepage's Projector (PROJ_CSS, Art's SPEC-holo-home-A) ──────────────────────────────────────────────────

FMTS = ["timeline", "lanes", "outline", "system", "palace", "building", "world"]


def _live_home(n):
    """The homepage with n live cards (the cloud stub), one format each in turn."""
    pageset = [dict(key=f"k{i}", title=f"T{i}", heading=f"Course {i}", project="Law", fmt=FMTS[i % 7], tid=f"t{i}", units=["#4a9eff", "#e8a87c"][: i % 2 + 1]) for i in range(n)]
    stub = ("<script>window.AltoCloud={enabled:true,known:true,user:{uid:'u1',email:'a@b.c',displayName:'A'},listPages:()=>Promise.resolve(%s),"
            "listShared:()=>Promise.resolve([]),signOut:()=>Promise.resolve(),createTimeline:()=>Promise.resolve({}),signIn:()=>Promise.resolve(),"
            "getPage:()=>Promise.resolve(''),forgetShare:()=>Promise.resolve()};</script>" % json.dumps(pageset))
    return pages.build_home([]).replace("<head>", "<head>" + stub, 1)


@pytest.fixture(scope="module")
def psite(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("holoproj")
    (d / "h7.html").write_text(_live_home(7), encoding="utf-8")
    (d / "h45.html").write_text(_live_home(45), encoding="utf-8")
    (d / "holo").mkdir()
    (d / "retro").mkdir()
    name, text = holo.holo_asset()
    (d / "holo" / name).write_text(text, encoding="utf-8")
    name, text = retro.retro_asset()
    (d / "retro" / name).write_text(text, encoding="utf-8")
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


def test_the_projector_css_is_compositor_only_and_has_a_reduced_motion_still():
    css = holo.css()
    kf = re.findall(r"@keyframes (ho-\w+)\{(.*?)\}\}?(?=@keyframes|\s*@media|\s*html|\s*$|\})", css)
    assert {k for k, _ in kf} == {"ho-turn", "ho-pulse", "ho-scan", "ho-logo", "ho-edge"}
    body = "".join(re.findall(r"@keyframes ho-\w+\{.*?\}\}", css))
    assert body and not re.search(r"filter|box-shadow|background-position|width|height|top|left|margin", body), body
    rm = css[css.index("@media (prefers-reduced-motion:reduce)"):]
    assert "animation:none" in rm and "rotateY(14deg)" in rm
    assert holo.JS.count("HOMEB") == 1 and "_altoRetroHome" in holo.ASSET and "hp-stage" in holo.ASSET


@pytest.mark.parametrize("dark", [True, False])
def test_the_homepage_projector_draws_three_layers_and_off_restores_the_plate(browser, psite, dark):
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(800)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    grab = "()=>document.getElementById('projects-wrap').innerHTML"
    classic = pg.evaluate(grab)
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(1200)
    got = pg.evaluate("""()=>[...document.querySelectorAll('.course-tile:not(.new-tile)')].map(t=>{const e=t.querySelector('.tile-emblem'), cs=getComputedStyle(e.querySelector('.hp-spin'));
        return {layers:e.querySelectorAll('svg.hp-l').length, role:e.getAttribute('role'), label:e.getAttribute('aria-label'), tab:e.getAttribute('tabindex'), tip:e.querySelector('.hp-tip').textContent,
                anim:cs.animationName, dur:cs.animationDuration, scan:getComputedStyle(t.querySelector('.hp-scan i')).animationName, fmt:t.getAttribute('data-fmt'), noFlat:getComputedStyle(e.querySelector(':scope > svg')).display}})""")
    names = ["Timeline", "Timeline · Horizontal", "Outline", "System", "Memory Map", "Memory Blueprint", "Memory Atlas"]
    assert [g["label"] for g in got] == names and [g["tip"] for g in got] == names
    assert all(g["layers"] == 7 and g["role"] == "img" and g["tab"] == "0" and g["anim"] == "ho-turn" and g["dur"] == "9s" and g["scan"] == "ho-scan" and g["noFlat"] == "none" for g in got), got[:2]
    # light AND dark: every word on the new plates meets AA
    res = pg.evaluate(AUDIT_JS)
    assert res["seen"] > 10 and not res["bad"], res["bad"][:10]
    # the tooltip shows on hover and on focus
    pg.hover(".course-tile .tile-emblem")
    pg.wait_for_timeout(350)
    assert pg.evaluate("+getComputedStyle(document.querySelector('.hp-tip')).opacity") == 1
    pg.mouse.move(5, 5)
    pg.focus(".course-tile .tile-emblem")
    pg.keyboard.press("Shift+Tab")
    pg.keyboard.press("Tab")
    pg.wait_for_timeout(350)
    assert pg.evaluate("document.activeElement.classList.contains('tile-emblem')") and pg.evaluate("+getComputedStyle(document.querySelector('.hp-tip')).opacity") == 1
    # Holographic -> Retro keeps Retro's plate and drops the projector; -> Classic restores the cards exactly
    pg.evaluate("window._altoStyle.set('retro')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.querySelectorAll('.hp-stage').length") == 0 and pg.evaluate("document.querySelectorAll('.t-main').length") == 7
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.querySelectorAll('.hp-stage').length") == 7
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(500)
    assert pg.evaluate(grab) == classic
    assert not errors, errors
    pg.close()


def test_the_homepage_projector_reduced_motion_and_phone(browser, psite):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(1200)
    r = pg.evaluate("""()=>{const cs=getComputedStyle(document.querySelector('.hp-spin'));
        return [cs.animationName, cs.transform, getComputedStyle(document.querySelector('.hp-scan')).display, getComputedStyle(document.querySelector('.hp-base i + i')).display]}""")
    assert r[0] == "none" and r[2] == "none" and r[3] == "none"
    m = re.search(r"matrix3d\(([^,]+),\s*[^,]+,\s*([^,]+),", r[1])
    assert abs(float(m.group(1)) - 0.9703) < .001 and abs(float(m.group(2)) + 0.2413) < .001      # rotateY(14deg) rotateX(4deg): still, front face readable, solid
    ctx.close()
    ph = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = ph.new_page()
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(1200)
    assert pg.evaluate("document.documentElement.classList.contains('alto-holo')")
    assert pg.evaluate("document.querySelectorAll('.hp-stage,.hp-tip,.hp-scan').length") == 0       # a phone's page: no moving projector
    assert pg.evaluate("document.querySelectorAll('.t-main').length") == 7       # ... but the plate itself, as in Retro (the skin's padding and grid are written for it: Sim 1110b, the title sat on the card's edge)
    ph.close()


def test_a_big_homepage_turns_the_first_forty_and_pauses_what_is_off_screen(browser, psite):
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h45.html")
    pg.wait_for_timeout(1500)
    n = pg.evaluate("[document.querySelectorAll('.course-tile.hp').length, document.querySelectorAll('.course-tile.hp-still').length, document.querySelectorAll('.course-tile.hp-off').length]")
    assert n[0] == 45 and n[1] == 5 and n[2] > 20, n                       # (the 5 after the 40th are a still frame; the tiles below the fold are paused)
    assert pg.evaluate("getComputedStyle(document.querySelector('.course-tile.hp-off .hp-spin')).animationPlayState") == "paused"
    assert pg.evaluate("getComputedStyle(document.querySelector('.course-tile.hp-still .hp-spin')).animationName") == "none"
    pg.close()


@pytest.mark.parametrize("style", ["retro", "holo"])
def test_the_home_plate_leaves_the_page_alone_once_drawn(browser, psite, style):
    """(Retro home B rewrote its own numbers every frame, waking its observer about 1,700 times a second at rest.)"""
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','%s')}catch(e){}" % style)
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(1500)
    pg.evaluate("window.__m=0; new MutationObserver(r=>{window.__m+=r.length}).observe(document.documentElement,{childList:true,subtree:true,characterData:true})")
    pg.wait_for_timeout(1500)
    assert pg.evaluate("window.__m") == 0
    pg.close()


# ── the Alto marks and dark only (Luke, 2026-11-01) ──

def test_the_logo_turns_on_the_same_motion_budget_and_holds_still_under_reduced_motion():
    css = holo.css()
    kf = re.search(r"@keyframes ho-logo\{(.*?)\}\}", css).group(1)
    assert "transform" in kf and not re.search(r"filter|box-shadow|width|height|top|left|margin|opacity", kf), kf
    assert "ho-logo 10s linear infinite" in css  # the 10 s period, even, starting facing front (CHANGED 1.9.266: was eased -2.5s)
    # a FULL turn (CHANGED 1.9.266: was a 55deg swing, never edge-on): 0 > 90 (front), -90 > 90 (the back, read the right way round), -90 > 0; the jumps are edge-on to edge-on, so never mirrored
    assert kf.replace(" ", "") == "0%,100%{transform:perspective(260px)rotateY(0deg)}25%{transform:perspective(260px)rotateY(90deg)}25.01%{transform:perspective(260px)rotateY(-90deg)}75%{transform:perspective(260px)rotateY(90deg)}75.01%{transform:perspective(260px)rotateY(-90deg)"
    assert "scaleX(-1)" not in kf and "rotateY(180" not in kf and "rotateY(270" not in kf
    assert re.search(r"prefers-reduced-motion:reduce\)\{[^@]*brand-mark[^}]*animation:none", css)
    assert re.search(r"hp-hid #title-bar svg\.brand-mark[^{]*\{animation-play-state:paused", css)   # a hidden tab stops it (the phone clef too)
    assert "@keyframes ho-logo-p{0%,100%{transform:translateY(-50%) perspective(260px) rotateY(0deg)}25%{transform:translateY(-50%) perspective(260px) rotateY(90deg)}25.01%{transform:translateY(-50%) perspective(260px) rotateY(-90deg)}75%{transform:translateY(-50%) perspective(260px) rotateY(90deg)}75.01%{transform:translateY(-50%) perspective(260px) rotateY(-90deg)}}" in css   # the phone clef keeps its centring while it turns


@pytest.mark.parametrize("page", ["t", "h"])
def test_the_alto_marks_wear_the_light_and_the_clef_turns_on_a_computer_and_a_phone(browser, site, page):
    js = """()=>{var m=document.querySelector('.brand-mark'),w=document.querySelector('.brand-word'),a=m&&getComputedStyle(m);
      return {anim:a&&a.animationName,fill:w&&getComputedStyle(w.querySelector('.alto-word')||w).fill,ghost:a&&a.filter.indexOf('255, 95, 210')>-1}}"""
    for size, touch in (((1400, 900), False), ((390, 844), True)):
        ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, has_touch=touch, is_mobile=touch)
        pg = ctx.new_page()
        pg.goto(site + "/" + page + ".html")
        pg.wait_for_timeout(400)
        pg.evaluate("window._altoStyle.set('holo')")
        pg.wait_for_timeout(900)
        r = pg.evaluate(js)
        # the clef's turn is the tube's now (holo_trace.py, tests/test_holo_trace.py): the page's own glyph is hidden under it and no longer turns
        assert r["anim"] == "none" and r["fill"] != 'url("#altoWordG")', (size, r)
        assert pg.evaluate("document.querySelectorAll('.ho-tube').length") == 1 and pg.evaluate("getComputedStyle(document.querySelector('.ho-tube .sp')).animationName") == "ho-tube", size
        pg.evaluate("window._altoStyle.set('classic')")
        pg.wait_for_timeout(300)
        r = pg.evaluate(js)
        assert r["anim"] == "none" and r["fill"].startswith("url"), (size, r)
        ctx.close()
    ctx = browser.new_context(viewport={"width": 1400, "height": 900}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(site + "/" + page + ".html")
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(700)
    assert pg.evaluate("getComputedStyle(document.querySelector('.brand-mark')).animationName") == "none"
    ctx.close()


@pytest.mark.parametrize("page", ["t", "h"])
def test_holographic_is_dark_only_on_a_computer_and_the_readers_theme_comes_back(browser, site, page):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    pg.goto(site + "/" + page + ".html")
    pg.wait_for_timeout(400)
    pg.evaluate("localStorage.clear(); document.documentElement.classList.remove('dark')")
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.documentElement.classList.contains('dark')")
    assert pg.evaluate("getComputedStyle(document.getElementById('mode-toggle')).display") == "none"
    pg.evaluate("document.documentElement.classList.remove('dark')")            # anything that tries the light theme
    pg.wait_for_timeout(200)
    assert pg.evaluate("document.documentElement.classList.contains('dark')")
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(300)
    assert not pg.evaluate("document.documentElement.classList.contains('dark')")   # the theme the reader had
    assert pg.evaluate("getComputedStyle(document.getElementById('mode-toggle')).display") != "none"
    pg.evaluate("window._altoStyle.set('holo')")                                    # and Retro to Holographic keeps it dark
    pg.evaluate("window._altoStyle.set('retro')")
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.documentElement.classList.contains('dark')")
    ctx.close()


def test_holographic_on_a_phone_is_dark_only_too_and_the_saved_choice_is_kept(browser, site):
    # Luke 2026-11-13: "also i noticed light mode is still available incorrectly on mobile holo"
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(400)
    pg.evaluate("localStorage.clear(); localStorage.setItem('alto-theme-v1','light'); document.documentElement.classList.remove('dark')")
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.documentElement.classList.contains('dark')")
    assert pg.evaluate("getComputedStyle(document.getElementById('mode-toggle')).display") == "none"
    assert pg.evaluate("localStorage.getItem('alto-theme-v1')") == "light"
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(300)
    assert not pg.evaluate("document.documentElement.classList.contains('dark')")   # Classic: the saved light theme and its button
    assert pg.evaluate("getComputedStyle(document.getElementById('mode-toggle')).display") != "none"
    ctx.close()


# ── the toggles' one edge (Luke, 2026-11-01, Art's sheet) ──

TOGGLES = "#search-btn,#info-btn,#account-btn,.alto-edit-pill,#tab-rail>button"


def test_the_toggle_edge_rule_is_for_a_computer_only_and_has_no_glow():
    css = holo.css()
    i = css.index("--ho-edge:#2fa79d")
    block = css[css.rindex("@media (min-width:641px)", 0, i):i + 1400]
    assert "box-shadow:0 0 0 1px var(--ho-edge)" in block and "glow" not in block
    assert ":not(.mobile):not(.pmin)" in block


def test_every_toggle_wears_the_same_glass_on_a_computer_and_a_phone_keeps_its_own(browser, site):
    js = """(sel)=>[...document.querySelectorAll(sel)].filter(e=>e.getBoundingClientRect().width).map(e=>getComputedStyle(e).boxShadow)"""
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    pg = ctx.new_page()
    pg.goto(site + "/t.html")
    pg.wait_for_timeout(400)
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(700)
    got = pg.evaluate(js, TOGGLES)
    assert len(got) >= 4 and len(set(got)) == 1 and "rgb(47, 167, 157) 0px 0px 0px 1px" not in got[0] and "inset" in got[0], got       # S1 Glass (1.9.233): no outline, one glass shadow, every one
    assert pg.evaluate("getComputedStyle(document.querySelector('.alto-edit-pill .aep-half')).boxShadow") == "none"
    ctx.close()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
    pg = ctx.new_page()
    pg.goto(site + "/t.html?mobile")
    pg.wait_for_timeout(400)
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(700)
    assert "rgb(47, 167, 157) 0px 0px 0px 1px" not in pg.evaluate(js, "button,#search-btn,#info-btn")   # a phone's controls are as they were
    ctx.close()


def test_short_viewports_get_the_firmer_toggle_frost_and_nothing_else_changes():
    """Art 1111: #bg-toggle measured 2.60-2.86 against 3:1 at 874x402; 60% there (3.17-3.40), the picked 46% everywhere taller"""
    src = (ROOT / "alto" / "build" / "holo.py").read_text(encoding="utf-8")
    # one variable carries the frost for the toggles and the top label tab (Luke 2026-11-11): 46% by default, 60% on a short window
    assert "X.alto-home{--ho-frost:.46;}" in src
    assert re.search(r"@media \(max-height:500px\)\{ X\.alto-home\{--ho-frost:\.60;\} \}", src), "no short-viewport frost"
    assert src.count("rgba(var(--ho-bgrgb),var(--ho-frost))") == 4    # the toggles (plain and chosen), the tab and the home row's chips (#home-row, 1.9.225), no literal beside it
    assert "rgba(var(--ho-bgrgb),.46)" not in src and "rgba(var(--ho-bgrgb),.60)" not in src


def test_holographic_menu_has_no_dark_light_tile_but_the_other_styles_keep_it():
    """Holographic is dark only (Luke, 2026-11-13, the phone MENU still showed Dark / Light): the tile is hidden in that style's sheet, on a
    phone and on a computer; Classic and Retro's own sheets never hide it."""
    assert re.search(r"html\.alto-holo[^{]*#drawer-mode-btn[^{]*\{[^}]*display:none", holo.css())
    assert "#drawer-mode-btn" not in retro.CHROME_CSS + retro.FORMAT_CSS or "display:none" not in re.findall(r"[^}]*#drawer-mode-btn[^{]*\{[^}]*\}", retro.CHROME_CSS + retro.FORMAT_CSS)[0]


# ── Holo 3D glyph (Board L-1119-HOLO3D, 1.9.251) ──
def test_the_glyph_turns_a_full_even_360_never_mirrored_and_has_depth_layers_in_the_css():
    # CHANGED 1.9.266 (Luke: "make them spin all the way around, while still being 3d"): was "sways, never edge-on" (yaw <= 45). Now edge-on to edge-on, three legs: front 0 > 90,
    # back -90 > 90 (the face read the right way round), front -90 > 0; the jumps at 25% and 75% are edge-on to edge-on
    css = holo.css()
    m = re.search(r"@keyframes ho-turn\{(.*)\}\}", css)
    kf = m.group(1)
    yaws = [float(x) for x in re.findall(r"rotateY\((-?[\d.]+)deg\)", kf)]
    assert yaws == [0, 90, -90, 0, 90, -90], yaws                           # a full turn: 0 > 90 | -90 > 0 > 90 | -90 > 0
    assert all(abs(y) <= 90 for y in yaws) and "rotateY(360" not in kf and "perspective" not in kf and "scaleX(-1)" not in kf   # never past edge-on: x never flipped
    assert re.search(r"\.hp-spin\{[^}]*animation:ho-turn 9s linear infinite", css)
    assert re.search(r"\.hp-edge\{[^}]*animation:ho-edge 9s linear infinite", css) and "@keyframes ho-edge{0%,16%{opacity:0}25%{opacity:1}" in css   # lit bar at edge-on (25% and 75%): never a vanishing line
    assert re.search(r"hp-still \.hp-edge\{display:none", css) and re.search(r"reduce\)\{[^@]*\.hp-edge\{display:none", css)
    zs = sorted(int(z) for z in re.findall(r"\.hp-l\d\{[^}]*translateZ\((-?\d+)px\)", css))
    assert len(zs) == 7 and zs[0] <= -8 and zs[-1] >= 8 and len(set(zs)) == 7, zs     # thickness: seven slices


def test_the_plate_has_a_lit_rim_of_z_spaced_slices():
    # 1.9.266 (Board B-1120-SHOTS266): at 45 degrees the plate must read as a slab, so ten border-only slices, 2px apart in Z, brighter than the face
    assert re.search(r"\.hp-spin \.hp-rim\{[^}]*border:2px solid var\(--ho-ac2\)", holo.css())
    m = re.search(r"for\(var z=(-?\d+);z<=(\d+);z\+=(\d+)\)\{ var rm=pel\('hp-rim'\)", holo.JS)
    z0, z1, dz = (int(x) for x in m.groups())
    assert len(range(z0, z1 + 1, dz)) >= 4 and 1 <= dz <= 2 and "translateZ(" in holo.JS


@pytest.mark.parametrize("dark", [True, False])
def test_the_rim_slices_are_in_every_projector_at_distinct_depths(browser, psite, dark):
    pg = browser.new_page(viewport={"width": 1440, "height": 900})
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(1200)
    r = pg.evaluate("""()=>[...document.querySelectorAll('.course-tile.hp .hp-spin')].map(s=>[...s.querySelectorAll('.hp-rim')].map(e=>new DOMMatrix(getComputedStyle(e).transform).m43))""")
    assert len(r) >= 7 and all(len(set(z)) >= 4 and len(z) == len(set(z)) for z in r), r[:1]
    pg.close()


def test_the_projector_glyph_is_solid_still_front_and_over_the_cone(browser, psite):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(1200)
    r = pg.evaluate("""()=>{const t=document.querySelector('.course-tile.hp'), sp=t.querySelector('.hp-spin'), b=t.querySelector('.hp-beam').getBoundingClientRect(), g=sp.getBoundingClientRect();
        return {z:[...sp.querySelectorAll('.hp-l')].map(l=>getComputedStyle(l).transform), anim:getComputedStyle(sp).animationName, bx:b.left+b.width/2, gx:g.left+g.width/2}}""")
    assert r["anim"] == "none" and len(set(r["z"])) == 7        # Still: no motion; seven distinct depths
    assert abs(r["bx"] - r["gx"]) < 3, r                        # the cone is centred under the glyph
    ctx.close()
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.add_init_script("try{localStorage.setItem('alto-bg-home-v1-style','holo')}catch(e){}")
    pg.goto(psite + "/h7.html")
    pg.wait_for_timeout(1200)
    cs = pg.evaluate("""async()=>{const sp=document.querySelector('.hp-spin'), out=[];
        for(let i=0;i<24;i++){ const m=new DOMMatrix(getComputedStyle(sp).transform); out.push(m.m11); await new Promise(r=>setTimeout(r,400)); }
        return out}""")
    assert all(c >= -0.001 for c in cs), cs                      # never mirrored (x never flipped) all the way round (CHANGED 1.9.266: was cos yaw > 0.7, a sway)
    assert max(cs) > 0.95 and min(cs) < 0.45, cs                 # and it really turns: face-on and nearly edge-on within one 9 s turn
    ctx.close()
