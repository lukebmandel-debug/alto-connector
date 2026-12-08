"""The scrolling chip bar's ends (Luke, 2026-12-08, Safari): the fade softens the end chips only sideways, never their top or bottom, and the
x and the ‹ › arrows sit on the chips' own middle. WebKit draws a masked box only to its whole-pixel height, so a chip 22.65px tall lost its
bottom border once faded: chip_bar.whole() holds each chip to a whole height. The arrows were centred on the bar, whose padding is 6px over 8px."""
import functools
import http.server
import socketserver
import struct
import sys
import threading
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto.build import amber, backgrounds_import as bi, holo, retro  # noqa: E402
from test_many_entities import _page  # noqa: E402

pw = pytest.importorskip("playwright.sync_api")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    d = tmp_path_factory.mktemp("chipbar")
    (d / "t.html").write_text(_page(26), encoding="utf-8")
    for folder, (name, text) in (("retro", amber.amber_asset()), ("retro", retro.retro_asset()), ("holo", holo.holo_asset())):
        (d / folder).mkdir(exist_ok=True)
        (d / folder / name).write_text(text, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(d)))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/t.html"
    srv.shutdown()
    srv.server_close()


def _png(b):
    w, h = struct.unpack(">II", b[16:24])
    bpp = 4 if b[25] == 6 else 3
    i, dat = 8, b""
    while i < len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        if b[i + 4:i + 8] == b"IDAT":
            dat += b[i + 8:i + 8 + n]
        i += 12 + n
    raw, st, rows, prev, p = zlib.decompress(dat), w * bpp, [], bytearray(w * bpp), 0
    for _ in range(h):
        f, line = raw[p], bytearray(raw[p + 1:p + 1 + st])
        p += 1 + st
        for x in range(st):
            a = line[x - bpp] if x >= bpp else 0
            up, c = prev[x], (prev[x - bpp] if x >= bpp else 0)
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + up) & 255
            elif f == 3:
                line[x] = (line[x] + (a + up) // 2) & 255
            elif f == 4:
                q = a + up - c
                pa, pb, pc = abs(q - a), abs(q - up), abs(q - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else up if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return bpp, rows


STATE = """()=>{var n=document.getElementById('nav');
  var ch=[...n.querySelectorAll(':scope>button')].filter(e=>e.offsetWidth&&getComputedStyle(e).visibility!='hidden'&&e.getBoundingClientRect().right>0&&e.getBoundingClientRect().left<innerWidth)
    .map(e=>{var r=e.getBoundingClientRect();return {m:!!e.style.maskImage&&e.style.maskImage.includes('90deg'),l:r.left,r:r.right,top:r.top,bot:r.bottom,h:parseFloat(getComputedStyle(e).height)}});
  function m(q){var r=document.querySelector(q).getBoundingClientRect();return (r.top+r.bottom)/2}
  return {x:m('#ct-chips'),l:m('.cb-arrow.l'),r:m('.cb-arrow.r'),ch:ch}}"""


@pytest.mark.parametrize("style,dark", [("classic", False), ("classic", True), ("amber", False), ("amber", True)])
def test_the_end_chips_keep_their_edges_and_the_arrows_sit_on_their_middle(site, style, dark):
    with pw.sync_playwright() as p:
        b = p.webkit.launch()
        pg = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2).new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(site)
        pg.wait_for_timeout(800)
        pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
        if style != "classic":
            pg.evaluate(f"window._altoStyle.set('{style}')")
        pg.wait_for_timeout(1500)
        pg.evaluate("document.getElementById('nav').scrollLeft=300")
        pg.wait_for_timeout(800)
        s = pg.evaluate(STATE)
        bpp, img = _png(pg.screenshot())
        b.close()
    ch = s["ch"]
    assert all(abs(c["h"] - round(c["h"])) < .02 for c in ch), [c["h"] for c in ch]
    mid = sum((c["top"] + c["bot"]) / 2 for c in ch) / len(ch)
    for k in ("x", "l", "r"):
        assert abs(s[k] - mid) < 1, (k, s[k], mid)
    faded = [c for c in ch if c["m"]]
    assert len(faded) >= 2, ch

    def edges(c, x):   # the darkest pixel across the chip's top edge and across its bottom edge, in one column of its unfaded part
        xs = int(x * 2) * bpp
        dark_of = lambda a, z: min(sum(img[y][xs:xs + 3]) for y in range(int(a * 2), int(z * 2)))
        return dark_of(c["top"] - 1.5, c["top"] + 1.5), dark_of(c["bot"] - 1.5, c["bot"] + 1.5)
    ref = [c for c in ch if not c["m"]][2]
    rt, rb = edges(ref, ref["l"] + 25)
    for c, x in ((faded[0], faded[0]["r"] - 25), (faded[-1], faded[-1]["l"] + 25)):
        t, bt = edges(c, x)
        assert abs(bt - t) <= abs(rb - rt) + 24, (style, dark, (t, bt), (rt, rb))   # the bottom edge drawn as the top one is
    assert not errs, errs
