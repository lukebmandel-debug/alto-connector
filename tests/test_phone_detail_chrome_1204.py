"""A phone detail page's chrome, in the card view and the Whole view (B-1204-PHONEDETAIL, Luke 2026-12-04: "incorrectly floating toggles, missing
toggles, missing alto logo and cutoff glyph", and "bottom bar has returned somehow").

On every look (Classic, Retro, Holographic; light and dark) at 390x844 and 430x932, WebKit, a detail page open and read at three scroll depths:
  * no control (FIND, MARK, NOTES, MENU, the names pill or strip, "Back to") lies on the page's visible text, and none reaches past the screen;
  * the page is never wider than the screen (a closed drawer or NOTES panel waiting at +100vw made the body twice its width);
  * the clef and the whole "Alto" wordmark show (the computer's chip line had faded them as overflowing chips in the Whole view);
  * the full set is there: back, FIND, MARK, NOTES, MENU, clef, wordmark; and MENU opens the drawer;
  * the foot row is a dock: the page box stops above it and #pmin-dock carries the page's own ground under the row and on under Safari's bar,
    and the root colour Safari tints its bars with is theme-color's."""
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


CTL = "#search-toggle,#hl-mode-btn,#notes-toggle,#hamburger-tab,#node-nav-bar,#alto-back-prev,#detail-back-fixed,#nav .brand-mark,#nav svg.brand-word"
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
            m = pg.evaluate(GEO, CTL)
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
        need = {"search-toggle", "hl-mode-btn", "notes-toggle", "hamburger-tab", "brand-mark", "brand-word"}
        got = {n.split()[0] if n else n for n in m["shown"]}
        assert need <= got, (need - got, m["shown"])
        assert {"detail-back-fixed", "alto-back-prev"} & got or pg.evaluate("!!document.querySelector('#nav button')"), m["shown"]
        pg.tap("#hamburger-tab"); pg.wait_for_timeout(700)                                     # MENU answers on a detail page: the look, dark / light, filter, map
        assert pg.evaluate("document.getElementById('nav-drawer').classList.contains('open')")
    finally:
        pg.context.close()


@pytest.mark.parametrize("view", ["whole", "card"])
@pytest.mark.parametrize("look,dark", LOOKS)
def test_the_foot_dock_carries_the_page_ground_under_safaris_bar(rig, view, look, dark):
    pg = _open(rig, view, look, dark)
    try:
        m = pg.evaluate(GEO, CTL)
        d = m["dock"]
        assert d, m
        assert abs(d["top"] - m["dpBottom"]) <= 1.5, m                                         # the page box stops where the dock starts
        assert d["l"] <= 0.5 and d["r"] >= m["vw"] - 0.5, m
        if m["rw"]:
            assert d["bottom"] >= m["bodyBottom"] + 100, m                                     # on through the runway under Safari's bar
        assert d["bg"] == m["dpBg"] and d["bf"] == m["dpBf"], m                                # the page's own ground, not the raw board picture
        if not (look == "classic" and view == "card"):      # (Classic's card view: the runway shows #page-bg's own pixels, the shell leaves the root as it was)
            assert m["theme"] and m["theme"].lower() == _hex(m["root"]), m                     # Safari's tint is the root's colour
        a = m["dpBg"]
        if a.startswith("rgb(") or (a.startswith("rgba(") and float(a.rsplit(",", 1)[1].strip(" )")) > 0.9):
            assert _hex(m["root"]) == _hex(a), m                                               # an opaque page: the root is that ground
    finally:
        pg.context.close()
