"""Luke's 2026-12-09 phone round on the horizontal timeline's dock (lanes_dock.py): every dock text reads at 4.5:1 in light and dark (the prev/next
labels, the card number, Open, the count), the "Line" pill is one clean outline and not clipped, the pill and the card sit a little lower under the title,
and the search / MENU buttons sit inside the dock box (both corner designs). Offline, silent, WebKit with a phone's UA."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for d in (ROOT, ROOT / "tests", ROOT / "tools"):
    sys.path.insert(0, str(d))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None

UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
      "Version/18.0 Mobile/15E148 Safari/604.1")


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    import json
    import lanes_print_fixture as F
    from alto.build import palace_assets
    man = {f: "/%s/%s" % (f, n) for f, n, _t in palace_assets.assets() if f in ("retro", "holo")}
    html = build_timeline(*load_brief(F.brief(True)))[0]
    i = html.rfind("</body>")
    html = html[:i] + pm.LOADER % json.dumps(man) + html[i:]
    j = html.find('<script id="alto-shell-js">')
    html = html[:j] + pm.SEED + html[j:]
    s = pm.serve({"civ": html}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


def _open(site, w, h, theme, look, btn="a"):
    b, base = site
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=True, has_touch=True, user_agent=UA, device_scale_factor=2)
    ctx.add_init_script("try{localStorage.setItem('alto-theme-v1',%r)}catch(e){}" % theme)
    pg = ctx.new_page()
    pg.errs = []
    pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(f"{base}/civ.html?dock=1&dockbtn={btn}" + ("&style=retro" if look == "retro" else ""), wait_until="load")
    pg.wait_for_timeout(2500)
    if look == "amber":
        pg.evaluate("window._altoStyle.set('amber')")
        pg.wait_for_timeout(1200)
        pg.evaluate("window._altoBg.choose('am-vault')")
        pg.wait_for_timeout(700)
    pg.click("#lnd-row button[data-a=next]")
    pg.click("#lnd-row button[data-a=next]")
    pg.wait_for_timeout(700)
    return ctx, pg


LOOKS = [("classic", "light"), ("classic", "dark"), ("retro", "dark"), ("amber", "light"), ("amber", "dark")]

CONTRAST = """() => {
  const rgb = x => { const m = /rgba?\\(\\s*([\\d.]+)[ ,]+([\\d.]+)[ ,]+([\\d.]+)(?:[ ,/]+([\\d.]+))?/.exec(x); return m ? [+m[1], +m[2], +m[3], m[4] == null ? 1 : +m[4]] : null; };
  const L = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const cr = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const dark = document.documentElement.classList.contains('dark');
  const flat = (e) => { let under = dark ? [30, 22, 18, 1] : [255, 255, 255, 1], chain = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) chain.push(n);
    for (const n of chain.reverse()) { const c = rgb(getComputedStyle(n).backgroundColor); if (c && c[3] > 0) under = [c[0]*c[3]+under[0]*(1-c[3]), c[1]*c[3]+under[1]*(1-c[3]), c[2]*c[3]+under[2]*(1-c[3]), 1]; } return under; };
  const out = {};
  for (const [k, s] of Object.entries({num: '.lnd-num', open: '.lnd-open', cnt: '.lnd-cnt', tag: '.lnd-tag', title: '.lnd-title', desc: '.lnd-desc', peekL: '#lnd-peek button:first-child span', peekR: '#lnd-peek button:last-child span', pill: '#lnd-trail button span'})) {
    const e = document.querySelector(s); if (!e) { out[k] = null; continue; }
    const c = rgb(getComputedStyle(e).color), op = parseFloat(getComputedStyle(e).opacity); let a = c[3] * op;
    out[k] = Math.round(cr([c[0]*a + flat(e)[0]*(1-a), c[1]*a + flat(e)[1]*(1-a), c[2]*a + flat(e)[2]*(1-a)], flat(e)) * 100) / 100;
  }
  return out; }"""


@pytest.mark.parametrize("look,theme", LOOKS)
def test_every_dock_text_reads_at_aa(site, look, theme):
    ctx, pg = _open(site, 402, 874, theme, look)
    c = pg.evaluate(CONTRAST)
    ctx.close()
    assert not pg.errs, pg.errs
    low = {k: v for k, v in c.items() if v is not None and v < 4.5}
    assert not low, f"{look}/{theme}: below 4.5:1 {low} of {c}"
    assert c["num"] and c["open"] and c["peekL"] and c["peekR"], c


@pytest.mark.parametrize("look,theme", LOOKS)
def test_the_line_pill_is_one_outline_and_not_clipped(site, look, theme):
    ctx, pg = _open(site, 402, 874, theme, look)
    r = pg.evaluate("""() => { const s = document.querySelector('#lnd-trail button[data-lv="0"] span'), c = getComputedStyle(s), b = s.closest('button'), cb = getComputedStyle(b);
      return {h: s.getBoundingClientRect().height, sh: s.scrollHeight, ch: s.clientHeight, bw: parseFloat(c.borderTopWidth), shadow: c.boxShadow, bbw: cb.borderTopWidth, bbs: cb.boxShadow, bout: cb.outlineStyle,
        inner: s.clientHeight - parseFloat(getComputedStyle(s).lineHeight)}; }""")
    ctx.close()
    assert r["sh"] <= r["ch"] + 1 and r["inner"] >= -1, f"text clipped: {r}"
    assert r["bw"] <= 2 and r["shadow"] == "none" and r["bbw"] == "0px" and r["bbs"] == "none", f"a second outline: {r}"


@pytest.mark.parametrize("w,h", [(402, 874), (375, 667), (375, 812), (430, 932)])
def test_pill_and_card_sit_lower_and_still_clear_the_dock(site, w, h):
    ctx, pg = _open(site, w, h, "light", "classic")
    r = pg.evaluate("""() => { const R = s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return r.width ? {t: r.top, b: r.bottom} : null; };
      const t = ['#header .title', '.title', '#page-title', '#header'].map(R).find(x => x && x.b > 0 && x.b < innerHeight / 2);
      return {title: t, pill: R('#lnd-trail'), card: R('#lnd-card'), peek: R('#lnd-peek button span'), dock: R('#lnd-dock')}; }""")
    ctx.close()
    assert r["pill"]["t"] >= r["title"]["b"] + 14, f"pill too close to the top bar: {r}"
    assert r["card"]["b"] <= r["dock"]["t"] + 0.5, f"card over the dock: {r}"
    assert r["peek"] is None or r["peek"]["b"] <= r["dock"]["t"] + 0.5, f"peek over the dock: {r}"


@pytest.mark.parametrize("btn", ["a", "b", "c", "d"])
@pytest.mark.parametrize("w,h", [(402, 874), (375, 667)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_search_and_menu_sit_inside_the_dock_box(site, btn, w, h, theme):
    ctx, pg = _open(site, w, h, theme, "amber", btn)
    r = pg.evaluate("""() => { const R = s => { const r = document.querySelector(s).getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; };
      const g = e => ({svg: (() => { const s = document.querySelector(e + ' svg').getBoundingClientRect(), b = document.querySelector(e).getBoundingClientRect(); return [s.left + s.width/2 - (b.left + b.width/2), s.top + s.height/2 - (b.top + b.height/2)]; })()});
      return {dock: R('#lnd-dock'), find: R('#pmin-find'), menu: R('#hamburger-tab'), fg: g('#pmin-find'), mg: g('#hamburger-tab')}; }""")
    ctx.close()
    d = r["dock"]
    for k in ("find", "menu"):
        b = r[k]
        assert b["l"] >= d["l"] - 0.5 and b["r"] <= d["r"] + 0.5 and b["t"] >= d["t"] - 0.5 and b["b"] <= d["b"] + 0.5, f"{k} outside the dock box: {b} vs {d}"
        assert b["w"] >= 43.5 and b["h"] >= 43.5, f"{k} too small to tap: {b}"
    for k in ("fg", "mg"):
        assert all(abs(v) <= 1 for v in r[k]["svg"]), f"icon not centred: {r[k]}"


NEW = """() => {
  const R = e => { const r = e.getBoundingClientRect(); return {l: r.left, t: r.top, r: r.right, b: r.bottom}; };
  const all = s => [...document.querySelectorAll(s)].filter(e => e.getBoundingClientRect().width).map(R);
  const rgb = x => { const m = /rgba?\\(\\s*([\\d.]+)[ ,]+([\\d.]+)[ ,]+([\\d.]+)(?:[ ,/]+([\\d.]+))?/.exec(x); return m ? [+m[1], +m[2], +m[3], m[4] == null ? 1 : +m[4]] : null; };
  const L = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const dark = document.documentElement.classList.contains('dark');
  const flat = (e, pseudo) => { let under = dark ? [30, 22, 18, 1] : [255, 255, 255, 1], chain = []; for (let n = e; n && n.nodeType === 1; n = n.parentElement) chain.push(n);
    const bgs = chain.reverse().map(n => getComputedStyle(n).backgroundColor); if (pseudo) bgs.push(getComputedStyle(e, '::before').backgroundColor);
    for (const x of bgs) { const c = rgb(x); if (c && c[3] > 0) under = [c[0]*c[3]+under[0]*(1-c[3]), c[1]*c[3]+under[1]*(1-c[3]), c[2]*c[3]+under[2]*(1-c[3]), 1]; } return under; };
  const cls = document.documentElement.className, v = /ln-btn-(\\w)/.exec(cls)[1];
  const out = {v, btn: {}, op: {}, cr: {}};
  for (const [k, s] of [['find', '#pmin-find'], ['menu', '#hamburger-tab']]) {
    const e = document.querySelector(s); out.btn[k] = R(e); out.op[k] = parseFloat(getComputedStyle(e).opacity) * parseFloat(getComputedStyle(e.querySelector('svg')).opacity);
    const under = flat(v === 'c' || v === 'd' ? document.querySelector('#lnd-dock') : e, v === 'e'), fg = rgb(getComputedStyle(e).color);
    const a = L(fg), b = L(under); out.cr[k] = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
  }
  out.dock = R(document.querySelector('#lnd-dock')); out.view = [innerWidth, innerHeight];
  out.avoid = {counter: all('#lnd-row .lnd-n, #lnd-row button'), dots: all('#lnd-dock .lnd-dot, #lnd-dock .lnd-knob'), lab: all('#lnd-lab'), trail: all('#lnd-trail button, #lnd-trail span'),
    card: all('#lnd-card'), peek: all('#lnd-peek button:not([hidden]) span')};
  return out; }"""


def _hit(a, b):
    return a["l"] < b["r"] - 0.5 and b["l"] < a["r"] - 0.5 and a["t"] < b["b"] - 0.5 and b["t"] < a["b"] - 0.5


@pytest.mark.parametrize("btn", ["c", "d", "e", "f"])
@pytest.mark.parametrize("w,h", [(402, 874), (375, 667), (430, 932)])
@pytest.mark.parametrize("theme", ["light", "dark"])
def test_new_button_designs_clear_everything(site, btn, w, h, theme):
    ctx, pg = _open(site, w, h, theme, "amber", btn)
    r = pg.evaluate(NEW)
    ctx.close()
    assert r["v"] == btn
    for k in ("find", "menu"):
        b = r["btn"][k]
        assert b["r"] - b["l"] >= 43.5 and b["b"] - b["t"] >= 43.5, f"{k} too small: {b}"
        assert b["l"] >= 0 and b["r"] <= r["view"][0] and b["t"] >= 0 and b["b"] <= r["view"][1], f"{k} off screen: {b}"
        assert r["op"][k] == 1, f"{k} faded: {r['op']}"
        assert r["cr"][k] >= 4.5, f"{k} contrast {r['cr']}"
        for name, rects in r["avoid"].items():
            for q in rects:
                assert not _hit(b, q), f"{k} overlaps {name} {q}: {b}"
        if btn in ("c", "d"):
            d = r["dock"]
            assert b["l"] >= d["l"] - 0.5 and b["r"] <= d["r"] + 0.5 and b["t"] >= d["t"] - 0.5 and b["b"] <= d["b"] + 0.5, f"{k} outside the box: {b} vs {d}"
    assert not _hit(r["btn"]["find"], r["btn"]["menu"]), r["btn"]


@pytest.mark.parametrize("btn", ["c", "d", "e", "f"])
@pytest.mark.parametrize("look,theme", [("classic", "light"), ("classic", "dark"), ("retro", "dark")])
def test_new_button_designs_in_other_looks(site, btn, look, theme):
    ctx, pg = _open(site, 402, 874, theme, look, btn)
    r = pg.evaluate(NEW)
    ctx.close()
    assert not pg.errs, pg.errs
    for k in ("find", "menu"):
        assert r["op"][k] == 1 and r["cr"][k] >= 4.5, f"{look}/{theme} {k}: {r['cr']} {r['op']}"
        for name, rects in r["avoid"].items():
            assert not any(_hit(r["btn"][k], q) for q in rects), f"{look}/{theme} {k} overlaps {name}"
