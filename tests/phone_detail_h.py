"""Shared harness for the phone detail-page tests: the outline and the horizontal-timeline samples on an iPhone 13 (WebKit), a detail page open."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(Path(__file__).resolve().parent)]
from alto.build.builder import build_timeline, load_brief  # noqa: E402
try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = None
SAMPLES = {"outline": "outline_brief", "lanes": "lanes_v2_brief"}
VPS = {"p390": (390, 844), "l844": (844, 390)}


def boards():
    return {k: build_timeline(*load_brief(json.loads((ROOT / "samples" / f"{f}.json").read_text(encoding="utf-8"))))[0] for k, f in SAMPLES.items()}


class Rig:
    def __init__(self, extra=None):
        self.extra = extra or {}

    def __enter__(self):
        if pw is None:
            import pytest; pytest.skip("no Playwright")
        self.srv = pm.serve({**boards(), **self.extra}, {}, {})
        self.p = pw.sync_playwright().start()
        try:
            self.b = self.p.webkit.launch()
        except Exception as e:
            self.p.stop(); import pytest; pytest.skip(f"no WebKit: {e}")
        self.dev = dict(self.p.devices["iPhone 13"]); self.dev.pop("default_browser_type", None)
        return self

    def __exit__(self, *a):
        self.b.close(); self.p.stop(); self.srv.shutdown()

    def detail(self, fmt, vp="p390", look="classic", node=2):
        w, h = VPS[vp]
        d = dict(self.dev); d["viewport"] = {"width": w, "height": h}; d["screen"] = {"width": w, "height": h}
        pg = self.b.new_context(**d).new_page()
        pg.goto(f"http://127.0.0.1:{self.srv.server_address[1]}/{fmt}.html", wait_until="load"); pg.wait_for_timeout(1200)
        if look != "classic":
            pg.evaluate(f"window._altoStyle.set('{look}')"); pg.wait_for_timeout(900)
        nid = pg.evaluate(f"NODES[{node}].id"); pg.evaluate(f"showDetail('node','{nid}')"); pg.wait_for_timeout(900)
        return pg
