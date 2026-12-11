"""Detail pages: text stays in its box, even gutters, text to the screen's foot, edge-tab toggles (B-1204-OVERFLOW, Luke 2026-12-04, iPhone, Civ Pro, Whole view):
"Text sticking out of box" (a bare Cornell LII URL ran past the "Where this text comes from" box; the boxes sat 20 pt from the left and 60 pt from the right),
"Bottom is cutting off text, text should scroll all the way from the very bottom of the phone" (473's opaque dock band), and
"Toggles on mobile detail pages still aren't right, still not attached to the sides missing map and whatever used to be on top right" (MAP gone, MENU had left
the top right for the foot row, the tiles stood 14 pt in).

WebKit, 390x844, Whole view and card view, a detail page holding a long URL and a long unbroken word:
  * no text line and no element inside a detail box reaches past that box's inner right edge (and on desktop at 1280 too);
  * the boxes' left and right gutters differ by at most 4 px;
  * the page box reaches the screen's bottom and, scrolled to its end, the last line sits above the topmost control floating at the foot;
  * MAP, FIND (left) and MENU, MARK, NOTES (right) are edge tabs flush to the screen's sides, MAP and MENU at the top, and none lies on the text."""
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

URL = "https://www.law.cornell.edu/rules/frcp/rule_37"
LOOKS = [("classic", 0), ("holo", 1), ("retro", 1)]


def _data():
    d = tf.brief("Civ Pro")
    n = d["nodes"][0]
    n["sections"] = list(n.get("sections") or []) + [
        {"h": "Where this text comes from", "t": "Looked up at your request. Rule 37 as reproduced by Cornell LII (law.cornell.edu): " + URL},
        {"h": "Notes", "t": "37(a) motion to compel; Supercalifragilisticexpialidociousnessandthensomemoreletters " + URL + "/and/a/much/longer/path/segment_without_breaks"}] + \
        [{"h": "Section %d" % i, "t": "Filler line of text so the page is long enough to scroll well past the controls. " * 4} for i in range(5)]
    return d


@pytest.fixture(scope="module")
def rig():
    if pw is None:
        pytest.skip("no Playwright")
    d = _data()
    srv = pm.serve({"t": tf.page(data=d)}, {}, {})
    p = pw.sync_playwright().start()
    try:
        b = p.webkit.launch()
    except Exception as e:
        p.stop(); srv.shutdown(); pytest.skip(f"no WebKit: {e}")
    yield b, srv.server_address[1], d
    b.close(); p.stop(); srv.shutdown()


def _open(rig, view, look, dark, desk=False):
    b, port, d = rig
    kw = dict(viewport={"width": 1280, "height": 800} if desk else {"width": 390, "height": 844}, color_scheme="dark" if dark else "light")
    if not desk:
        kw.update(is_mobile=True, has_touch=True, device_scale_factor=2, user_agent=pm.UA)
    ctx = b.new_context(**kw)
    ctx.add_init_script("try{localStorage.setItem('alto-theme-v1','%s')}catch(e){}" % ("dark" if dark else "light"))
    pg = ctx.new_page()
    pg.goto(f"http://127.0.0.1:{port}/t.html?style={look}" + ("" if desk else "&view=" + view), wait_until="load"); pg.wait_for_timeout(2200)
    # arrive from another detail page, so "Back to" floats at the foot as it does on Luke's phone
    pg.evaluate(f"showDetail('node',{json.dumps(d['nodes'][1]['id'])})"); pg.wait_for_timeout(900)
    pg.evaluate("document.getElementById('detail-content').click()")
    pg.evaluate(f"showDetail('node',{json.dumps(d['nodes'][0]['id'])})"); pg.wait_for_timeout(1300)
    pg.evaluate("document.documentElement.classList.remove('pmin-idle')"); pg.wait_for_timeout(500)
    return pg


GEO = r"""() => { const vw = innerWidth, vh = innerHeight, de = document.documentElement;
  const dp = document.getElementById('detail-page'), dc = document.getElementById('detail-content'), D = dp.getBoundingClientRect();
  const vis = e => { for (let x = e; x && x !== de; x = x.parentElement) { const c = getComputedStyle(x); if (c.display === 'none' || c.visibility === 'hidden') return false; }
    const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const nm = e => e.id || String(e.className);
  const boxes = [...dc.querySelectorAll('.detail-section,.ds-card,.ds-box')].filter(vis);
  const out = [];
  for (const bx of boxes) { const B = bx.getBoundingClientRect(), inner = B.right - parseFloat(getComputedStyle(bx).borderRightWidth) + 0.5;
    const tw = document.createTreeWalker(bx, NodeFilter.SHOW_TEXT);
    for (let n; (n = tw.nextNode());) { if (!n.textContent.trim() || !vis(n.parentElement)) continue; const rg = document.createRange(); rg.selectNodeContents(n);
      for (const q of rg.getClientRects()) if (q.right > inner) { out.push([nm(bx), q.right - inner, n.textContent.trim().slice(0, 30)]); break; } }
    for (const k of bx.querySelectorAll('*')) if (vis(k) && k.getBoundingClientRect().right > inner) { out.push([nm(bx), nm(k), k.getBoundingClientRect().right - inner]); break; } }
  const wide = boxes.map(e => e.getBoundingClientRect()).filter(b => b.width > vw * 0.5);
  let last = null; const tw = document.createTreeWalker(dc, NodeFilter.SHOW_TEXT);
  for (let n; (n = tw.nextNode());) { if (!n.textContent.trim() || !vis(n.parentElement)) continue; const rg = document.createRange(); rg.selectNodeContents(n); const rs = rg.getClientRects(); if (rs.length) last = rs[rs.length - 1].bottom; }
  const R = id => { const e = document.getElementById(id); if (!e || dp.contains(e) || !vis(e)) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  const tabs = {}; for (const id of ['minimap-toggle', 'search-toggle', 'hamburger-tab', 'hl-mode-btn', 'notes-toggle']) tabs[id] = R(id);
  const foot = ['alto-back-prev', 'node-nav-bar', 'lanes-nav'].map(R).filter(r => r && r[1] > vh / 2);
  const words = []; const tw2 = document.createTreeWalker(dc, NodeFilter.SHOW_TEXT);
  for (let n; (n = tw2.nextNode());) { if (!n.textContent.trim() || !vis(n.parentElement)) continue; const rg = document.createRange(); rg.selectNodeContents(n);
    for (const q of rg.getClientRects()) if (q.bottom > D.top && q.top < Math.min(vh, D.bottom)) words.push([q.left, Math.max(q.top, D.top), q.right, q.bottom]); }
  const onText = Object.entries(tabs).filter(([k, a]) => a && words.some(w => Math.min(a[2], w[2]) - Math.max(a[0], w[0]) > 1 && Math.min(a[3], w[3]) - Math.max(a[1], w[1]) > 1)).map(([k]) => k);
  return {vw, vh, out, nBoxes: boxes.length, gl: wide.length ? Math.min(...wide.map(b => b.left)) : null, gr: wide.length ? vw - Math.max(...wide.map(b => b.right)) : null,
    dpBottom: D.bottom, last, foot, tabs, onText, dock: !!document.getElementById('pmin-dock'), scrollMax: dp.scrollHeight - dp.clientHeight, docW: de.scrollWidth}; }"""


def _scroll(pg, y):
    pg.evaluate(f"document.getElementById('detail-page').scrollTop={y}"); pg.wait_for_timeout(350)
    pg.evaluate("document.documentElement.classList.remove('pmin-idle')"); pg.wait_for_timeout(250)
    return pg.evaluate(GEO)


@pytest.mark.parametrize("view", ["whole", "card"])
@pytest.mark.parametrize("look,dark", LOOKS)
def test_long_strings_wrap_inside_their_box_and_the_gutters_are_even(rig, view, look, dark):
    pg = _open(rig, view, look, dark)
    try:
        m0 = pg.evaluate(GEO)
        for y in (0, m0["scrollMax"] // 3, 2 * m0["scrollMax"] // 3, m0["scrollMax"]):
            m = _scroll(pg, y)
            assert m["nBoxes"] > 0, m
            assert not m["out"], (y, m["out"])
            assert m["gl"] is not None and abs(m["gl"] - m["gr"]) <= 4, (y, m["gl"], m["gr"])
            assert m["docW"] <= m["vw"], m
    finally:
        pg.context.close()


@pytest.mark.parametrize("view", ["whole", "card"])
@pytest.mark.parametrize("look,dark", LOOKS)
def test_the_text_runs_to_the_screens_foot_and_its_last_line_clears_the_controls(rig, view, look, dark):
    pg = _open(rig, view, look, dark)
    try:
        m = pg.evaluate(GEO)
        assert not m["dock"], m                                       # no opaque band at the foot
        assert m["dpBottom"] >= m["vh"] - 0.5, m                      # the scroll box reaches the screen's bottom
        if view == "card":
            assert m["foot"], m                                       # the names pill floats there (B-1211-BACKPILL: "Back to" is in the page's top margin now, in both views)
        m = _scroll(pg, m["scrollMax"])
        if m["foot"]:
            top = min(r[1] for r in m["foot"])
            assert m["last"] is not None and m["last"] <= top - 4, (m["last"], m["foot"])
    finally:
        pg.context.close()


@pytest.mark.parametrize("view", ["whole", "card"])
@pytest.mark.parametrize("look,dark", LOOKS)
def test_the_toggles_are_edge_tabs_with_map_and_menu_at_the_top(rig, view, look, dark):
    pg = _open(rig, view, look, dark)
    try:
        m0 = pg.evaluate(GEO)
        t = m0["tabs"]
        assert all(t.values()), t                                     # MAP, FIND, MENU, MARK, NOTES all there
        for k in ("minimap-toggle", "search-toggle"):
            assert abs(t[k][0]) <= 0.5, (k, t[k])                     # flush to the left edge
        for k in ("hamburger-tab", "hl-mode-btn", "notes-toggle"):
            assert abs(t[k][2] - m0["vw"]) <= 0.5, (k, t[k])          # flush to the right edge
        assert t["minimap-toggle"][1] < m0["vh"] / 3 and t["hamburger-tab"][1] < m0["vh"] / 3, t   # MAP top-left, MENU top-right
        assert t["search-toggle"][1] > m0["vh"] * 2 / 3 and t["notes-toggle"][1] > m0["vh"] * 2 / 3, t
        for y in (0, m0["scrollMax"] // 2, m0["scrollMax"]):
            m = _scroll(pg, y)
            assert not m["onText"], (y, m["onText"])
        pg.tap("#minimap-toggle"); pg.wait_for_timeout(700)          # MAP answers on a detail page
        assert pg.evaluate("(()=>{const w=document.getElementById('minimap-wrap');return !!w&&(w.classList.contains('expanded')||w.classList.contains('open'))})()")
    finally:
        pg.context.close()


def test_desktop_long_strings_wrap_inside_their_box(rig):
    pg = _open(rig, "", "classic", 0, desk=True)
    try:
        pg.set_viewport_size({"width": 700, "height": 800}); pg.wait_for_timeout(500)   # a narrow window: the URL must still wrap
        m = pg.evaluate(GEO)
        assert m["nBoxes"] > 0 and not m["out"], m["out"]
        pg.set_viewport_size({"width": 1280, "height": 800}); pg.wait_for_timeout(500)
        m = pg.evaluate(GEO)
        assert not m["out"], m["out"]
    finally:
        pg.context.close()
