"""Retro's scenery grounds (retro_scenery.py, the eight Art Deco nights): text never sits on bare art (Board B-1203-RETROBG-SCEN).

Every visible text node of a Retro page with a scenery ground chosen (outline, timeline and the Exam panel; desk 1440x900 and phone 390x844;
each of the eight scenes) passes one of two checks: an opaque or near-opaque plate behind it (an ancestor with a background colour of
alpha .85 or more), or its own contrast against the rendered pixels under it (the page shot with every glyph made transparent) at
WCAG AA, 4.5:1, measured against the worst pixel in each line box. Any label that fails gets its own plate (retro.py), never a darker
scene. WebKit (Luke's Safari)."""
import base64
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
sys.path.insert(0, str(ROOT / "tests"))

from alto.build import backgrounds_import as bi, holo, retro, retro_backgrounds as rb   # noqa: E402
from alto.build.builder import build_timeline, load_brief       # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None


def _build(d):
    b, n, c = load_brief(d)
    return build_timeline(b, n, c)[0]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    import test_exam_mode as tem
    d = tmp_path_factory.mktemp("rscene")
    (d / "o.html").write_text(_build(json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))), encoding="utf-8")
    (d / "t.html").write_text(_build(json.loads((ROOT / "samples" / "contracts_brief.json").read_text(encoding="utf-8"))), encoding="utf-8")
    (d / "e.html").write_text(_build(copy.deepcopy(tem.payload())), encoding="utf-8")
    (d / "retro").mkdir()
    name, text = retro.retro_asset()
    (d / "retro" / name).write_text(text, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")
    (d / "holo").mkdir()
    hn, ht = holo.holo_asset()
    (d / "holo" / hn).write_text(ht, encoding="utf-8")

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


# every visible text line box: its rect, its colour, and whether an ancestor plates it
_TEXTS = r"""() => {
  const out = [], W = innerWidth, H = innerHeight, rng = document.createRange();
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const alpha = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return 0; const p = m[1].split(/[ ,\/]+/).filter(Boolean); return p.length > 3 ? parseFloat(p[3]) : 1; };
  const rgb = c => { const m = c.match(/rgba?\(([^)]+)\)/); return m ? m[1].split(/[ ,\/]+/).filter(Boolean).slice(0, 3).map(Number) : null; };
  let n;
  while ((n = tw.nextNode())) {
    if (!n.textContent.trim()) continue;
    const el = n.parentElement; if (!el || el.closest('script,style,noscript,title')) continue;
    let vis = true, plated = null;
    for (let a = el; a && a !== document.documentElement; a = a.parentElement) {
      const cs = getComputedStyle(a);
      if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < .05) { vis = false; break; }
      if (!plated && alpha(cs.backgroundColor) >= .85) plated = a.id || a.className.toString().slice(0, 40) || a.tagName;
    }
    if (!vis) continue;
    const cs = getComputedStyle(el), col = rgb(el instanceof SVGElement ? (cs.fill.startsWith('rgb') ? cs.fill : cs.color) : cs.color);
    if (!col || alpha(el instanceof SVGElement ? cs.fill : cs.color) < .2) continue;
    rng.selectNodeContents(n);
    for (const r of rng.getClientRects()) {
      if (r.width < 2 || r.height < 4 || r.right <= 0 || r.bottom <= 0 || r.left >= W || r.top >= H) continue;
      const hit = document.elementFromPoint(Math.min(W - 1, Math.max(0, r.left + r.width / 2)), Math.min(H - 1, Math.max(0, r.top + r.height / 2)));
      if (hit && hit !== el && !el.contains(hit) && !hit.contains(el)) continue;   // covered by something else (a panel over it)
      out.push({t: n.textContent.trim().slice(0, 40), sel: (el.id ? '#' + el.id : el.tagName.toLowerCase() + (el.classList[0] ? '.' + el.classList[0] : '')),
                x: Math.max(0, r.left), y: Math.max(0, r.top), w: Math.min(W, r.right) - Math.max(0, r.left), h: Math.min(H, r.bottom) - Math.max(0, r.top),
                col, plated});
    }
  }
  return out;
}"""

# the worst contrast of each unplated text box against the shot with every glyph transparent
_CONTRAST = r"""async ([png, items, dpr]) => {
  const img = new Image(); img.src = 'data:image/png;base64,' + png; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0);
  const lin = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
  const L = (r, gg, b) => .2126 * lin(r) + .7152 * lin(gg) + .0722 * lin(b);
  return items.map(it => {
    const x0 = Math.floor(it.x * dpr), y0 = Math.floor(it.y * dpr), w = Math.max(1, Math.floor(it.w * dpr)), h = Math.max(1, Math.floor(it.h * dpr));
    const d = g.getImageData(x0, y0, w, h).data, lt = L(...it.col); let lo = 1, hi = 0;
    for (let i = 0; i < d.length; i += 4) { const l = L(d[i], d[i + 1], d[i + 2]); if (l < lo) lo = l; if (l > hi) hi = l; }
    const worst = lt > (lo + hi) / 2 ? hi : lo;          // light text: the brightest pixel under it; dark text: the darkest
    return (Math.max(lt, worst) + .05) / (Math.min(lt, worst) + .05);
  });
}"""

_HIDE = ("*,*::before,*::after{color:transparent !important;-webkit-text-fill-color:transparent !important;text-shadow:none !important;"
         "caret-color:transparent !important;} svg text,svg tspan{fill:transparent !important;stroke:transparent !important;}")

PAGES = {"outline": "o.html", "timeline": "t.html", "exam": "e.html"}
SIZES = {"desk": (1440, 900), "phone": (390, 844)}


@pytest.mark.parametrize("size", list(SIZES))
@pytest.mark.parametrize("page", list(PAGES))
def test_no_text_sits_on_bare_scenery_art(webkit, site, page, size):
    w, h = SIZES[size]
    phone = size == "phone"
    ctx = webkit.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=phone, has_touch=phone)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{site}/{PAGES[page]}")
    pg.wait_for_timeout(500)
    pg.evaluate("window._altoStyle.set('retro')")
    pg.wait_for_timeout(700)
    if page == "exam":
        pg.evaluate("window._altoExam.open()")
        pg.wait_for_timeout(600)
    bad = []
    for bid in rb.SCENERY_IDS:
        pg.evaluate("(id) => window._altoBg.choose(id)", bid)
        pg.wait_for_timeout(500)
        assert pg.evaluate("document.documentElement.classList.contains('alto-bg-h') && window._altoBgId") == bid
        items = pg.evaluate(_TEXTS)
        assert items, "no text found"
        free = [it for it in items if not it["plated"]]
        print(f"{page} {size} {bid[8:]}: {len(items)} text boxes, {len(free)} unplated measured")
        if not free:
            continue
        hide = pg.add_style_tag(content=_HIDE)
        pg.wait_for_timeout(120)
        shot = base64.b64encode(pg.screenshot()).decode()
        hide.evaluate("s => s.remove()")
        ratios = pg.evaluate(_CONTRAST, [shot, free, 1])
        bad += [(bid, it["sel"], it["t"], round(r, 2)) for it, r in zip(free, ratios) if r < 4.5]
    ctx.close()
    assert not errors, errors
    assert not bad, "text on bare scenery art below AA: " + "; ".join(f"{b[0][8:]} {b[1]} '{b[2]}' {b[3]}" for b in sorted(set(bad))[:25])
