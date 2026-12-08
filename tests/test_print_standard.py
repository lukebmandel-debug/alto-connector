"""Two print options for every format (Luke 2026-11-30, "standardizing the ink saver printing across all formats").

  Ink-saver  one look for every format: white paper, no fills, every card once in reading order with its units and nesting, in the
             compact columns the outline and the horizontal timeline use (same fit search).
  Picture    the page's own main view, in its own colours, enlarged to the sheet (the better of portrait and landscape; cut across sheets
             only when it would be too small to read on one). Not a redraw. A card view (timeline, outline, horizontal) goes on white paper
             with its big fills as tints (test_print_picture_ink.py).

Runs in WebKit (the browser Luke prints from); window.print is stubbed, no network.
"""
import copy
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

pw = pytest.importorskip("playwright.sync_api")
HOME = ROOT / "alto" / "engine" / "home_template.html"
FORMATS = ["timeline", "outline", "lanes", "system", "palace", "world", "building"]


def _sample(name):
    return build_timeline(*load_brief(json.loads((ROOT / "samples" / name).read_text(encoding="utf-8"))))[0]


def _html(fmt):
    import test_study_sheet as ts
    return {"timeline": lambda: _sample("contracts_brief.json"), "outline": lambda: _sample("outline_brief.json"),
            "lanes": lambda: _sample("lanes_brief.json"), "system": lambda: ts._outline(), "palace": lambda: ts._city(),
            "world": lambda: ts._world(), "building": lambda: ts._building()}[fmt]()


@pytest.fixture(scope="module")
def wk():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b
        b.close()


_cache = {}


def _staged(wk, tmp_path_factory, fmt, mode, ps=1):
    """Open the page of a format, stage the print, hand back a summary of what is on the sheets (and keep nothing open)."""
    if (fmt, mode, ps) in _cache:
        return _cache[(fmt, mode, ps)]
    f = tmp_path_factory.mktemp(f"std-{fmt}") / "p.html"
    f.write_text(_html(fmt), encoding="utf-8")
    pg = wk.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("window.print = function(){ window.__printed = (window.__printed || 0) + 1; };")
    pg.goto(f.as_uri())
    pg.wait_for_function("document.querySelectorAll('#world .node').length > 0", timeout=20000)
    pg.wait_for_timeout(900)
    live = pg.evaluate("""() => { const w = document.getElementById('world');
      const c = document.querySelector('#world .node-card'); return {nodes: NODES.length, ids: [...w.querySelectorAll('.node')].map(e => e.id || e.getAttribute('data-id') || ''),
        titles: [...w.querySelectorAll('.node .node-title')].map(e => e.textContent.trim()), bg: c ? getComputedStyle(c).backgroundColor : '', bgs: [...w.querySelectorAll('.node-card')].map(e => getComputedStyle(e).backgroundColor),
        W: w.offsetWidth, H: w.offsetHeight, rects: Object.fromEntries([...w.querySelectorAll('.node')].slice(0, 400).map(e => { const q = e.getBoundingClientRect(), wr = w.getBoundingClientRect(), k = wr.width / w.offsetWidth; return [e.id || e.getAttribute('data-id') || e.textContent.trim().slice(0, 24), [Math.round(q.width / k), Math.round(q.height / k)]]; }))}; }""")
    if mode == "pic":
        pg.evaluate(f"window._altoPicSheets = {ps}")
    pg.evaluate(f"window.altoPrint('{mode}')")
    pg.wait_for_function("window.__printed > 0", timeout=30000)
    if mode == "ink": pg.emulate_media(media="print")                # the paper rules decide the ink-saver colours
    out = pg.evaluate("""() => { const host = document.getElementById('alto-ink-host'), L = window._altoInkLast || {};
      if(!host) return {fallback: true, cls: document.documentElement.className};
      const tiles = [...host.querySelectorAll('.ink-tile')];
      const cards = [...host.querySelectorAll('.ink-card')];
      const gray = c => { const m = /rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/.exec(c); return !m || (m[1] === m[2] && m[2] === m[3]); };
      const bad = []; host.querySelectorAll('*').forEach(e => { const cs = getComputedStyle(e);
        if(!gray(cs.color) || (!gray(cs.borderTopColor) && !e.classList.contains('ink-unit')) || !gray(cs.backgroundColor)) bad.push(e.className && e.className.baseVal === undefined ? e.className : e.tagName);
        if(cs.backgroundImage !== 'none') bad.push('bg-image'); });
      const w = host.querySelector('.ink-world'), wc = w && w.querySelector('.node-card');
      const inner = host.querySelector('.ink-in');
      return {cls: document.documentElement.className, L: {orient: L.orient, flow: !!L.flow, pic: !!L.pic, light: !!L.light, s: L.s, w: L.w, h: L.h, fill: L.fill, minFont: L.minFont, sheets: L.flow ? L.sheets : (L.cols || 1) * ((L.rows || [0]).length)},
        tiles: tiles.length, tile: tiles[0] ? [parseFloat(tiles[0].style.width), parseFloat(tiles[0].style.height)] : null, cards: cards.length,
        cardTitles: cards.map(c => (c.querySelector('.node-title') || {textContent: ''}).textContent.replace(/\\s+/g, ' ').trim()),
        inkOrder: cards.map(c => (c.querySelector('.node-order') || {textContent: ''}).textContent.trim()),
        units: host.querySelectorAll('.ink-unit').length, bad: bad.slice(0, 5),
        worldNodes: w ? w.querySelectorAll('.node').length : 0, worldTitles: w ? [...w.querySelectorAll('.node .node-title')].map(e => e.textContent.trim()) : [],
        picBg: wc ? getComputedStyle(wc).backgroundColor : '', picBgs: w ? [...w.querySelectorAll('.node-card')].map(e => getComputedStyle(e).backgroundColor) : [], picScale: inner ? (/scale\\(([\\d.]+)\\)/.exec(inner.style.transform) || [0, 0])[1] : null,
        hostCls: host.className}; }""")
    geo = None
    if mode == "pic" and not out.get("fallback"):
        pg.emulate_media(media="print")
        geo = pg.evaluate("""() => { const cut = [], seen = [], L0 = window._altoInkLast.s;
          document.querySelectorAll('#alto-ink-host .ink-tile').forEach((t, ti) => { const tr = t.querySelector('.ink-clip').getBoundingClientRect(), n = {items: 0};
            t.querySelectorAll('.ink-world *').forEach(e => {
              if(e.closest('defs, mask, clipPath, marker')) return;
              const cs = getComputedStyle(e); if(cs.display === 'none' || cs.visibility === 'hidden') return;
              const own = [...e.childNodes].some(c => c.nodeType === 3 && /\\S{2}/.test(c.nodeValue));
              const svg = e instanceof SVGElement; let r = e.getBoundingClientRect(); if(!(r.width > 0 && r.height > 0)) return;
              if(own && !e.classList.contains('node')){                              // a label: its words, not the strip under them
                const q = [...e.childNodes].filter(c => c.nodeType === 3 && /\\S/.test(c.nodeValue)).map(c => { const g = document.createRange(); g.selectNodeContents(c); return g.getBoundingClientRect(); }).filter(g => g.width > 0);
                if(q.length) r = {left: Math.min(...q.map(g => g.left)), right: Math.max(...q.map(g => g.right)), top: Math.min(...q.map(g => g.top)), bottom: Math.max(...q.map(g => g.bottom)), width: 1, height: 1}; }
              const solid = e.classList.contains('node') || own ||
                (svg && /^(path|rect|circle|ellipse|polygon|polyline|use|text|image)$/.test(e.tagName) && cs.fill !== 'none' && !e.closest('.node') && r.width >= 10 * L0 && r.height >= 10 * L0 && r.width < 0.4 * tr.width && r.height < 0.4 * tr.height && e.tagName !== 'svg');
              if(!solid) return;
              const ix = Math.min(r.right, tr.right) - Math.max(r.left, tr.left), iy = Math.min(r.bottom, tr.bottom) - Math.max(r.top, tr.top);
              if(ix <= 1 || iy <= 1) return;                                                       // wholly outside this sheet
              n.items++; if(e.classList.contains('node') && r.left >= tr.left - 1.5 && r.right <= tr.right + 1.5 && r.top >= tr.top - 1.5 && r.bottom <= tr.bottom + 1.5) seen.push(e.id || (e.textContent || '').trim().slice(0, 30));
              if(r.left < tr.left - 1.5 || r.right > tr.right + 1.5 || r.top < tr.top - 1.5 || r.bottom > tr.bottom + 1.5)
                cut.push([ti, e.id || '', (e.textContent || '').trim().slice(0, 24), Math.round(r.width), Math.round(r.height), Math.round(r.left - tr.left), Math.round(r.right - tr.right), Math.round(r.top - tr.top), Math.round(r.bottom - tr.bottom)]); }); });
          return {cut: cut.slice(0, 6), seen: seen, marks: [...document.querySelectorAll('#alto-ink-host .ink-mark')].map(m => m.textContent)}; }""")
    pg.close()
    assert [e for e in errs if "access control" not in e and "ResizeObserver" not in e] == []      # hosted map scripts cannot load from a file page
    res = {"live": live, "out": out, "geo": geo}
    _cache[(fmt, mode, ps)] = res
    return res


@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("mode", ["ink", "pic"])
def test_every_format_stages_both_options(wk, tmp_path_factory, fmt, mode):
    r = _staged(wk, tmp_path_factory, fmt, mode)
    if r["out"].get("fallback"):                                    # a blueprint cannot draw without its hosted script: the card list prints instead
        assert fmt == "building" and mode == "pic" and "print-timeline" in r["out"]["cls"].split()
        return
    cls = r["out"]["cls"].split()
    assert ("print-ink" in cls and "printing" in cls) if mode == "ink" else ("print-pic" in cls and "printing" not in cls)   # the Picture keeps the page's colours
    assert r["out"]["tiles"] >= 1


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_ink_saver_is_the_same_compact_columns_for_every_format(wk, tmp_path_factory, fmt):
    o = _staged(wk, tmp_path_factory, fmt, "ink")["out"]
    live = _staged(wk, tmp_path_factory, fmt, "ink")["live"]
    assert o["L"]["flow"] and o["L"]["orient"] == "landscape" and o["hostCls"] == "ink-flow"      # the columns, never the picture
    assert o["tile"] == [o["L"]["w"], o["L"]["h"]] == [1066, 790]                                  # the same sheet for every format (Letter: the test browser is en-US)
    assert o["cards"] - o["units"] == live["nodes"]                                                # every card once (units head them)
    assert o["bad"] == []                                                                          # no colour, fill or image


def test_the_ink_saver_reads_in_the_pages_own_order_under_its_units(wk, tmp_path_factory):
    """Cards come in the order the page numbers them (a unit, then its cards), for a format that was never set in columns before."""
    o = _staged(wk, tmp_path_factory, "timeline", "ink")["out"]
    nums = [[int(x) for x in re.findall(r"\d+", n)] for n in o["inkOrder"] if re.search(r"\d", n)]
    assert nums and nums == sorted(nums)
    assert o["units"] >= 1


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_picture_is_the_main_view_in_its_own_colours_enlarged(wk, tmp_path_factory, fmt):
    r = _staged(wk, tmp_path_factory, fmt, "pic")
    o, live = r["out"], r["live"]
    if o.get("fallback"):
        return
    assert o["L"]["pic"] and not o["L"]["flow"] and o["L"]["orient"] in ("landscape", "portrait")
    assert o["worldNodes"] >= live["nodes"] and o["worldTitles"][:len(live["titles"])] == live["titles"]      # a copy of the view, every card, same order
    if o["L"]["light"]:                                                       # a card view on white paper: each card a near-white tint, opaque
        assert len(o["picBgs"]) >= len(live["bgs"]) and all(re.match(r"rgb\((2[2-5]\d), (2[2-5]\d), (2[2-5]\d)\)$", c) for c in o["picBgs"]), o["picBgs"][:5]
    else:
        assert o["picBgs"][:len(live["bgs"])] == live["bgs"]                                                                      # its own colours, not grey
    assert o["cards"] == 0                                                                                   # not the re-flowed cards
    s = o["L"]["s"]
    assert abs(float(o["picScale"]) - s) < 1e-6


def test_a_wide_view_is_set_across(wk, tmp_path_factory):
    wide = _staged(wk, tmp_path_factory, "lanes", "pic")["out"]["L"]
    assert wide["orient"] == "landscape" and (wide["w"], wide["h"]) == (1066, 745)


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_picture_is_one_sheet_filling_the_paper_with_no_size_threshold(wk, tmp_path_factory, fmt):
    out = _staged(wk, tmp_path_factory, fmt, "pic")["out"]
    if out.get("fallback"):
        return
    L = out["L"]
    assert L["sheets"] == 1 and out["tiles"] == 1, L                         # the whole view on one sheet, however small its writing comes out
    assert L["fill"] >= 0.85, L                                              # the content box fills the printable width or height


@pytest.mark.parametrize("fmt,ps", [(f, p) for f in FORMATS for p in (1, 2, 4)])
def test_the_picture_cuts_no_card_label_or_building_at_any_sheet_edge_and_repeats_no_card(wk, tmp_path_factory, fmt, ps):
    r = _staged(wk, tmp_path_factory, fmt, "pic", ps)
    if r["out"].get("fallback"):
        return
    assert r["geo"]["cut"] == [], json.dumps(r["geo"]["cut"]) + json.dumps({k: r["out"]["L"].get(k) for k in ("orient", "s", "sheets", "w", "h")})
    n = r["out"]["L"]["sheets"]
    assert 1 <= n <= ps and r["out"]["tiles"] == n
    assert (r["geo"]["marks"] == [f"Sheet {i + 1} of {n}" for i in range(n)]) if n > 1 else r["geo"]["marks"] == []
    assert len(r["geo"]["seen"]) == len(set(r["geo"]["seen"])), r["geo"]["seen"]        # a card whole on one sheet only


@pytest.mark.parametrize("fmt", ["timeline", "outline"])
def test_more_sheets_blow_the_picture_up_larger(wk, tmp_path_factory, fmt):
    one = _staged(wk, tmp_path_factory, fmt, "pic", 1)["out"]["L"]
    four = _staged(wk, tmp_path_factory, fmt, "pic", 4)["out"]["L"]
    assert four["s"] > one["s"] * 1.3 and 1 < four["sheets"] <= 4, (one["s"], four)


def test_the_picture_plan_is_one_sheet_by_default_and_cuts_in_gaps_when_asked(wk):
    from alto.build import print_views as pv
    pg = wk.new_page()
    pg.set_content("<html><body></body></html>")
    html = pv.print_views()
    js = html.split('<script id="alto-print-views-js">', 1)[1].split("</script>", 1)[0]
    pg.evaluate(js)
    small = pg.evaluate("window._altoPicPlan(900, 500, [[0, 900]], [[0, 500]], 1)")
    assert small["sheets"] == 1 and small["orient"] == "landscape" and small["fill"] >= 0.99
    tall = pg.evaluate("window._altoPicPlan(500, 900, [[0, 500]], [[0, 900]], 1)")
    assert tall["sheets"] == 1 and tall["orient"] == "portrait"
    huge = pg.evaluate("window._altoPicPlan(6000, 700, [[0, 6000]], [[0, 700]], 1)")
    assert huge["sheets"] == 1 and huge["s"] < 0.2                           # no threshold: a picture
    items = [[i * 200, i * 200 + 150] for i in range(30)]
    four = pg.evaluate("window._altoPicPlan(6000, 700, %s, [[0, 700]], 4)" % json.dumps(items))
    assert 1 < four["sheets"] <= 4 and four["s"] > huge["s"] * 2
    assert all(not (b[0] < c[0] < b[1]) for c in four["colCuts"][1:] for b in items)
    pg.close()


@pytest.mark.parametrize("fmt", FORMATS)
def test_the_homepage_print_box_offers_both_for_every_format_and_asks_for_them(wk, fmt):
    from alto.build.pages import build_home
    from alto.hosted import hosted_home
    pg = wk.new_page(viewport={"width": 1440, "height": 900})
    pg.route(re.compile(r"^https?://"), lambda r: r.abort())
    pg.set_content(hosted_home(build_home([])))
    pg.evaluate(f"altoPrintMenu({{heading:'T', fmt:'{fmt}', key:'k'}})")
    d = dict(pg.evaluate("[...document.querySelectorAll('.share-menu .sm-pick')].map(b => [b.dataset.print, b.firstChild.textContent])"))
    assert d["ink"] == "Ink-saver" and d["pic"] == "Picture"                      # the same two words for every format
    assert pg.evaluate("[...document.querySelectorAll('.share-menu .sm-sheets')].map(l => l.firstChild.textContent.trim())") == ["Ink-saver: fit to", "Picture: sheets"]
    assert pg.evaluate("[altoPrintUrl({key:'k', fmt:'x'}, 'pic'), altoPrintUrl({key:'k', fmt:'x'}, 'ink')].map(u => u.split('#')[1])") == ["altoprint=pic&picsheets=0", "altoprint=ink&sheets=0"]   # the Picture: as few sheets as still read
    pg.close()


def test_a_building_page_with_its_blueprint_drawn_prints_the_picture(wk, tmp_path_factory):
    """The blueprint needs its hosted renderer and plan (a bare file page falls back to the card list, which is why the building fixture above does). With
    both served, as on the real site, the Picture is the blueprint on one sheet, nothing cut."""
    from alto.build import building_schema as bs, palace_assets
    from test_building_palace_tools import built
    import http.server
    import threading
    html = built()[0]
    pname, ptext = bs.hosted_json(bs.fixture())

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = self.path.split("?")[0]
            hit = palace_assets.find(path, building_plans={pname: ptext}) if path.startswith("/bldg/") else None
            if path in ("/", "/index.html"):
                ctype, body = "text/html", html
            elif path == "/alto-cloud.js":
                ctype, body = "text/javascript", ""
            elif hit:
                ctype, body = hit
            else:
                self.send_response(404); self.end_headers(); return
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{srv.server_address[1]}"
    pg = wk.new_page(viewport={"width": 1440, "height": 900})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("window.print = function(){ window.__printed = (window.__printed || 0) + 1; };")
    pg.goto(origin + "/index.html")
    pg.wait_for_selector("#bldg-root .bl-tab", timeout=20000)
    pg.wait_for_timeout(800)
    pg.evaluate("window.altoPrint('pic')")
    pg.wait_for_function("window.__printed > 0", timeout=30000)
    L = pg.evaluate("window._altoInkLast")
    cls = pg.evaluate("document.documentElement.className").split()
    assert "print-pic" in cls and "print-timeline" not in cls, cls                 # the picture, not the card list
    assert L and L["pic"] and L["sheets"] == 1 and L["fill"] >= 0.85, L
    pg.emulate_media(media="print")
    vis = pg.evaluate("[...document.querySelectorAll('#alto-ink-host .ink-world .bl-room')].filter(e => e.getBoundingClientRect().width > 20).length")
    assert vis >= 2, vis                                                                                   # the blueprint's rooms are really on the sheet, not hidden
    assert pg.evaluate("[...document.querySelectorAll('#alto-ink-host .bl-ui')].every(e => getComputedStyle(e).display === 'none')")   # and its controls are not
    pg.emulate_media(media="screen")
    import os
    shot = os.environ.get("ALTO_PIC_SHOT")
    if shot:                                                                      # (for the notes: ALTO_PIC_SHOT=<png path>)
        pg.set_viewport_size({"width": int(L["w"]) + 48, "height": int(L["h"]) + 30}); pg.emulate_media(media="print"); pg.wait_for_timeout(400)
        pg.query_selector("#alto-ink-host .ink-tile").screenshot(path=shot)
    pg.close()
    srv.shutdown()
    assert [e for e in errs if "ResizeObserver" not in e] == []
