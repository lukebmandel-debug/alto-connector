"""The "▾ n inside" tab on a horizontal timeline card (lanes.py .ln-chip; Luke, 2026-12-05: "the list pop out things on each event are too
hard to see here, please fix" — Amber light drew it as amber ink on no plate, over the page's scene).

Held here, in WebKit, on the nested sample with Extend on, in every style (Classic, Retro, Holographic, Amber with no background and with
each of its eight), light and dark, a computer and a phone width: the tab is a solid plate (no see-through fill for a scene to show
through), its label meets WCAG AA (4.5:1) on that plate, and the plate stands off the card it hangs from (2:1; Classic light's own violet tab on its white card is 2.4:1 and reads by its hue, left as it is)."""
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

from alto.build import amber, amber_backgrounds as ab, backgrounds_import as bi, holo, retro   # noqa: E402
from alto.build.builder import build_timeline, load_brief                                      # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

STYLES = [("classic", ""), ("retro", ""), ("holo", ""), ("amber", "")] + [("amber", b[0]) for b in ab.AMBER_BGS]

# the tab's own colours and the card's, as the browser resolved them (a gradient card gives both its ends)
PROBE_JS = r"""(()=>{
  const rgb=s=>{const m=String(s).match(/rgba?\(([^)]+)\)/); if(!m) return null; const v=m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return [v[0],v[1],v[2],v.length>3?v[3]:1];};
  const t=[...document.querySelectorAll('#world .ln-chip')].find(e=>{const r=e.getBoundingClientRect(); return r.width>4 && r.height>4;});
  if(!t) return null;
  const s=getComputedStyle(t), c=getComputedStyle(t.closest('.node-card'));
  const ends=(c.backgroundImage.match(/rgba?\([^)]+\)/g)||[]).map(rgb);
  return {fg:rgb(s.webkitTextFillColor||s.color), plate:rgb(s.backgroundColor), card:ends.length?ends:[rgb(c.backgroundColor)], h:t.getBoundingClientRect().height, txt:t.textContent};
})()"""


def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return .2126 * ch(c[0]) + .7152 * ch(c[1]) + .0722 * ch(c[2])


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("insidetab")
    b = json.loads((ROOT / "samples" / "lanes_children_brief.json").read_text())
    b["brief"]["extend"] = True
    (d / "l.html").write_text(build_timeline(*load_brief(copy.deepcopy(b)))[0], encoding="utf-8")
    for folder, mod in (("retro", retro), ("retro", amber), ("holo", holo)):
        (d / folder).mkdir(exist_ok=True)
        name, text = (mod.amber_asset() if mod is amber else mod.holo_asset() if mod is holo else mod.retro_asset())
        (d / folder / name).write_text(text, encoding="utf-8")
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
    yield f"http://127.0.0.1:{srv.server_address[1]}/l.html"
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


def test_the_amber_tab_is_a_filled_plate_in_its_own_tokens():
    css = amber.css()
    assert ".ln-chip" in css and "--am-on" in css
    for theme in ("light", "dark"):
        t = amber.TOKENS[theme]
        assert contrast(_hex(t["on"]), _hex(t["ac"])) >= 4.5, theme


def _hex(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


@pytest.mark.parametrize("phone", [False, True], ids=["computer", "phone"])
@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
def test_the_inside_tab_reads_and_stands_off_its_card_in_every_style(webkit, site, dark, phone):
    ctx = webkit.new_context(viewport={"width": 390, "height": 844} if phone else {"width": 1400, "height": 900}, has_touch=phone, is_mobile=phone)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(site)
    pg.wait_for_timeout(900)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    bad, seen = [], 0
    for sty, bg in STYLES:
        pg.evaluate("window._altoStyle.set(%s)" % json.dumps(sty))
        pg.wait_for_timeout(450)
        if bg:
            pg.evaluate("window._altoBg.choose(%s)" % json.dumps(bg))
            pg.wait_for_timeout(300)
        r = pg.evaluate(PROBE_JS)
        if r is None:
            continue                                   # (a phone shows one card at a time: its tab may be off this card)
        seen += 1
        name = f"{sty}{'/' + bg if bg else ''}"
        if r["plate"][3] < .98:
            bad.append((name, "see-through plate", r["plate"]))
            continue
        tx = contrast(r["fg"], r["plate"])
        if tx < 4.5:
            bad.append((name, "label %.2f:1" % tx, r))
        off = min(contrast(r["plate"], c) for c in r["card"] if c)
        if off < 2:
            bad.append((name, "plate vs card %.2f:1" % off, r))
        assert 16 <= r["h"] <= 24, (name, r["h"])      # (its size is untouched)
    assert seen >= (1 if phone else len(STYLES)), seen
    assert not bad, json.dumps(bad, default=str)[:1500]
    assert not errors, errors
    ctx.close()
