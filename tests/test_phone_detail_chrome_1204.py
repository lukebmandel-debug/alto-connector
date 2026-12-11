"""A phone detail page's chrome, in the card view and the Whole view (B-1204-PHONEDETAIL, Luke 2026-12-04: "incorrectly floating toggles, missing
toggles, missing alto logo and cutoff glyph", and "bottom bar has returned somehow").

On every look (Classic, Retro, Holographic; light and dark) at 390x844 and 430x932, WebKit, a detail page open and read at three scroll depths:
  * no control (FIND, MARK, NOTES, MENU, the names pill or strip, "Back to") lies on the page's visible text, and none reaches past the screen;
  * the page is never wider than the screen (a closed drawer or NOTES panel waiting at +100vw made the body twice its width);
  * the clef and the whole "Alto" wordmark show (the computer's chip line had faded them as overflowing chips in the Whole view);
  * the full set is there: back, FIND, MARK, NOTES, MENU, clef, wordmark; and MENU opens the drawer;
  * (B-1204-OVERFLOW) the page box runs to the screen's foot, with no opaque dock band: the text scrolls on under the floating "Back to" / names pill, and its
    last line scrolls up clear of them; the root colour Safari tints its bars with is theme-color's."""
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

SIZES = {"p390": (390, 844), "p430": (430, 932)}
LOOKS = [("classic", 0), ("classic", 1), ("retro", 1), ("holo", 0), ("holo", 1)]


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


def _open(rig, view, look, dark, size="p390"):
    b, port = rig
    w, h = SIZES[size]
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, device_scale_factor=2, user_agent=pm.UA,
                        color_scheme="dark" if dark else "light")
    ctx.add_init_script("try{localStorage.setItem('alto-theme-v1','%s')}catch(e){}" % ("dark" if dark else "light"))
    pg = ctx.new_page()
    pg.goto(f"http://127.0.0.1:{port}/t.html?style={look}&view={view}", wait_until="load"); pg.wait_for_timeout(2200)
    nid = pg.evaluate("(()=>{const n=[...document.querySelectorAll('.node[id^=node-]')];return n[0].id.slice(5);})()")
    pg.evaluate(f"showDetail('node',{json.dumps(nid)})"); pg.wait_for_timeout(1300)
    pg.evaluate("document.documentElement.classList.remove('pmin-idle')"); pg.wait_for_timeout(500)
    return pg


CTL = "#minimap-toggle,#search-toggle,#hl-mode-btn,#notes-toggle,#hamburger-tab,#node-nav-bar,#alto-back-prev,#detail-back-fixed,#nav .brand-mark,#nav svg.brand-word"
# what floats at the foot ("Back to", the card view's names pill) lies over the text mid-page by design (B-1204-OVERFLOW); the edge tabs never do
RAILS = "#minimap-toggle,#search-toggle,#hl-mode-btn,#notes-toggle,#hamburger-tab,#detail-back-fixed,#nav .brand-mark,#nav svg.brand-word"
GEO = r"""(sel) => { const vw = innerWidth, vh = innerHeight, de = document.documentElement;
  const vis = e => { for (let x = e; x && x !== de; x = x.parentElement) { const c = getComputedStyle(x); if (c.display === 'none' || c.visibility === 'hidden') return false; }
    const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2; };
  const nm = e => e.id || e.getAttribute('class');
  const dp = document.getElementById('detail-page'), D = dp.getBoundingClientRect(), dc = getComputedStyle(dp);
  const box = {l: D.left + dp.clientLeft, t: D.top + dp.clientTop, r: D.left + dp.clientLeft + dp.clientWidth, b: D.top + dp.clientTop + dp.clientHeight};
  const ctl = [...document.querySelectorAll(sel)].filter(e => !dp.contains(e) && vis(e));
  const words = []; const tw = document.createTreeWalker(document.getElementById('detail-content'), NodeFilter.SHOW_TEXT);
  for (let n; (n = tw.nextNode());) { if (!n.textContent.trim() || !vis(n.parentElement)) continue; const rg = document.createRange(); rg.selectNodeContents(n);
    for (const q of rg.getClientRects()) { const l = Math.max(q.left, box.l), t = Math.max(q.top, box.t), r = Math.min(q.right, box.r), b = Math.min(q.bottom, box.b);
      if (r - l > 1 && b - t > 1) words.push([l, t, r, b, n.textContent.trim().slice(0, 20)]); } }
  const over = [], off = [];
  for (const c of ctl) { const a = c.getBoundingClientRect();
    if (a.left < -0.5 || a.top < -0.5 || a.right > vw + 0.5 || a.bottom > vh + 0.5) off.push([nm(c), [a.left, a.top, a.right, a.bottom]]);
    for (const w of words) if (Math.min(a.right, w[2]) - Math.max(a.left, w[0]) > 1 && Math.min(a.bottom, w[3]) - Math.max(a.top, w[1]) > 1) { over.push([nm(c), w[4]]); break; } }
  const dk = document.getElementById('pmin-dock'), K = dk && dk.getBoundingClientRect(), kc = dk && getComputedStyle(dk), B = document.body.getBoundingClientRect();
  const meta = document.querySelector('meta[name=theme-color]'), word = document.querySelector('#nav svg.brand-word');
  return {vw, vh, over, off, shown: ctl.map(nm), docW: de.scrollWidth, ox: getComputedStyle(document.body).overflowX, words: words.length,
    dpBottom: D.bottom, dpBg: dc.backgroundColor, dpBf: dc.backdropFilter || dc.webkitBackdropFilter || 'none', rw: de.classList.contains('rw'),
    dock: dk && kc.display !== 'none' ? {top: K.top, bottom: K.bottom, l: K.left, r: K.right, bg: kc.backgroundColor, bf: kc.backdropFilter || kc.webkitBackdropFilter || 'none'} : null,
    bodyBottom: B.bottom, root: getComputedStyle(de).backgroundColor, theme: meta && meta.content,
    wordMask: word ? (word.style.maskImage || word.style.webkitMaskImage || '') : null, wordR: word && word.getBoundingClientRect().right,
    scrollMax: dp.scrollHeight - dp.clientHeight}; }"""


def _hex(rgb):
    v = [int(float(x)) for x in rgb[rgb.index("(") + 1:rgb.index(")")].split(",")[:3]]
    return "#%02x%02x%02x" % tuple(v)


CASES = [(v, lk, dk, s) for v in ("whole", "card") for lk, dk in LOOKS for s in ("p390",)] + [(v, "holo", 1, "p430") for v in ("whole", "card")] + [("whole", "classic", 1, "p430")]


@pytest.mark.parametrize("view,look,dark,size", CASES)
def test_no_control_lies_on_the_text_or_past_the_screen(rig, view, look, dark, size):
    pg = _open(rig, view, look, dark, size)
    try:
        m0 = pg.evaluate(GEO, CTL)
        for y in (0, 400, m0["scrollMax"]):
            pg.evaluate(f"document.getElementById('detail-page').scrollTop={y}"); pg.wait_for_timeout(350)
            pg.evaluate("document.documentElement.classList.remove('pmin-idle')"); pg.wait_for_timeout(250)
            m = pg.evaluate(GEO, CTL if y == m0["scrollMax"] else CTL.replace(",#alto-back-prev", "") if view == "whole" else RAILS)
            assert m["words"] > 0, m
            assert not m["over"], (y, m["over"])
            assert not m["off"], (y, m["off"])
        assert m["docW"] <= m["vw"] and m["ox"] == "clip", m
    finally:
        pg.context.close()


@pytest.mark.parametrize("view", ["whole", "card"])
@pytest.mark.parametrize("look,dark", LOOKS)
def test_the_logo_is_whole_and_the_full_set_is_there(rig, view, look, dark):
    pg = _open(rig, view, look, dark)
    try:
        m = pg.evaluate(GEO, CTL)
        assert m["wordMask"] in ("", "none") and m["wordR"] <= m["vw"], m                      # "Alto" whole, never faded to "Al"
        need = {"minimap-toggle", "search-toggle", "hl-mode-btn", "notes-toggle", "hamburger-tab", "brand-mark", "brand-word"}
        got = {n.split()[0] if n else n for n in m["shown"]}
        assert need <= got, (need - got, m["shown"])
        assert {"detail-back-fixed", "alto-back-prev"} & got or pg.evaluate("!!document.querySelector('#nav button')"), m["shown"]
        pg.tap("#hamburger-tab"); pg.wait_for_timeout(700)                                     # MENU answers on a detail page: the look, dark / light, filter, map
        assert pg.evaluate("document.getElementById('nav-drawer').classList.contains('open')")
    finally:
        pg.context.close()


@pytest.mark.parametrize("view", ["whole", "card"])
@pytest.mark.parametrize("look,dark", LOOKS)
def test_the_page_runs_to_the_screens_foot_with_no_dock_band(rig, view, look, dark):
    pg = _open(rig, view, look, dark)
    try:
        m = pg.evaluate(GEO, CTL)
        assert m["dock"] is None, m                                                            # no opaque band over the foot (Luke 10:18)
        assert m["dpBottom"] >= m["vh"] - 0.5, m                                               # the text runs to the screen's bottom
        if not (look == "classic" and view == "card"):      # (Classic's card view: the runway shows #page-bg's own pixels, the shell leaves the root as it was)
            assert m["theme"] and m["theme"].lower() == _hex(m["root"]), m                     # Safari's tint is the root's colour
        a = m["dpBg"]
        if a.startswith("rgb(") or (a.startswith("rgba(") and float(a.rsplit(",", 1)[1].strip(" )")) > 0.9):
            assert _hex(m["root"]) == _hex(a), m                                               # an opaque page: the root is that ground
    finally:
        pg.context.close()


@pytest.mark.parametrize("view", ["whole", "card"])
def test_back_to_pill_is_in_the_pages_top_margin_not_floating_over_text(rig, view):
    """B-1211-BACKPILL (Luke: "Bottom bar is back incorrectly"): "Back to <name>" sits in the page's top margin and scrolls away; it never floats over the text."""
    pg = _open(rig, view, "classic", 0)
    try:
        ids = pg.evaluate("[...document.querySelectorAll('.node[id^=node-]')].map(n=>n.id.slice(5))")
        pg.evaluate("document.getElementById('detail-content').dispatchEvent(new MouseEvent('click',{bubbles:true}))")
        pg.evaluate(f"showDetail('node',{json.dumps(ids[-1])})"); pg.wait_for_timeout(1200)
        pg.evaluate("document.documentElement.classList.remove('pmin-idle')")
        m = pg.evaluate("""(()=>{const b=document.getElementById('alto-back-prev'),dp=document.getElementById('detail-page');if(!b||b.hidden)return null;
          const c=getComputedStyle(b),t=document.querySelector('#detail-content .detail-name').getBoundingClientRect(),r=b.getBoundingClientRect();
          return {inPage:dp.contains(b),pos:c.position,bottom:r.bottom,titleTop:t.top,vh:innerHeight,top:r.top}})()""")
        assert m, "a hop from a detail page must offer Back to"
        assert m["inPage"] and m["pos"] == "absolute", m
        assert m["bottom"] <= m["titleTop"] + 1 and m["top"] < m["vh"] / 2, m
        b0 = pg.evaluate("document.getElementById('alto-back-prev').getBoundingClientRect().top")
        pg.evaluate("document.getElementById('detail-page').scrollTop=1e5"); pg.wait_for_timeout(300)
        assert pg.evaluate("document.getElementById('alto-back-prev').getBoundingClientRect().top") < b0 - 4     # it scrolls away with the page
    finally:
        pg.context.close()
