"""The print message's countdown and bar (Luke, 2026-12-08: a long print must never look broken).

The countdown and the bar are CSS animations sized to an estimate learned on the device (localStorage, per engine): opening the page,
laying out (ms a card) and the browser's preview (ms a node on the page, beforeprint to afterprint). They are animations, not a script's
timer, so they keep moving while the browser has the page stopped. Runs in WebKit (Luke prints in Safari)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    from playwright import sync_api as pw
except Exception:                                   # CI has no Playwright
    pw = None

OUTLINE = ROOT / "samples" / "outline_brief.json"

# the browser's print: beforeprint, the page stopped while the preview is built (1.5 s), afterprint; what the message said when it began
STUB = """window.__states = []; window.print = function(){
  var m = document.getElementById('alto-print-msg'), st = m.querySelector('.apm-strip'), i = m.querySelector('.apm-bar i');
  window.__states.push({on: m.classList.contains('on'), text: m.querySelector('.apm-s').textContent,
    first: st.firstChild ? st.firstChild.textContent : '', lines: st.children.length,
    strip: st.style.animation, bar: i.style.animation});
  window.dispatchEvent(new Event('beforeprint'));
  var t = performance.now(); while(performance.now() - t < 1500){}
  window.dispatchEvent(new Event('afterprint'));
};"""


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    if pw is None:
        pytest.skip("no Playwright")
    html, _ = build_timeline(*load_brief(json.loads(OUTLINE.read_text(encoding="utf-8"))))
    f = tmp_path_factory.mktemp("eta") / "page.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        ctx = b.new_context(viewport={"width": 1400, "height": 900})
        ctx.add_init_script(STUB)
        pg = ctx.new_page()
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1200)
        yield pg
        b.close()


def _print(pg):
    n = pg.evaluate("window.__states.length")
    pg.evaluate("window.altoPrint('ink')")
    pg.wait_for_function(f"window.__states.length > {n}", timeout=20000)
    pg.wait_for_timeout(300)
    return pg.evaluate("window.__states[window.__states.length - 1]")


def test_the_countdown_reads_as_time_left():
    js = Path(ROOT / "alto" / "build" / "print_views.py").read_text(encoding="utf-8")
    assert "function etaText(sec)" in js


def test_the_message_counts_down_and_the_bar_runs_to_the_estimate_then_learns(page):
    pg = page
    pg.evaluate("localStorage.removeItem('alto-print-eta-v1')")
    s = _print(pg)
    assert s["on"] and "preview" in s["text"]                                       # the step it is on
    assert s["first"].startswith("About ") and s["first"].endswith(" left")          # "About 25 seconds left"
    assert s["lines"] >= 2                                                           # ... down to "Almost done"
    assert "apmEta" in s["strip"] and "linear" in s["strip"]                         # moved by an animation (the compositor), not a timer
    assert "apmEta" in s["bar"] and "60s" in s["bar"]                                # the bar runs to the estimate, then creeps
    learned = pg.evaluate("JSON.parse(localStorage.getItem('alto-print-eta-v1'))")["w"]
    assert learned["card"] and learned["node"]                                       # this device's own times, kept
    assert not pg.evaluate("document.getElementById('alto-print-msg').classList.contains('on')")   # afterprint: gone
    # the next print's estimate is the learned one: 1.5 s of preview here, not the seed
    s2 = _print(pg)
    secs = s2["lines"] - 1
    assert 1 <= secs <= 3, s2


def test_the_countdown_moves_one_line_a_second(page):
    pg = page
    r = pg.evaluate("""(async () => {
      window._altoPrep.eta(10000, 'Testing');
      const st = document.querySelector('#alto-print-msg .apm-strip');
      const first = st.firstChild.textContent;
      await new Promise(r => setTimeout(r, 2300));
      const y = new DOMMatrix(getComputedStyle(st).transform).m42, lh = st.firstChild.getBoundingClientRect().height;
      const shown = st.children[Math.round(-y / lh)].textContent;
      window._altoPrep.hide();
      return {first, shown, y, lh};
    })()""")
    assert r["first"] == "About 10 seconds left"
    assert r["shown"] in ("About 8 seconds left", "About 7 seconds left"), r


def test_a_cancelled_print_does_not_teach_a_short_preview(page):
    pg = page
    v = pg.evaluate("""(() => { const E = window._altoPrep._eta; localStorage.setItem(E.key, JSON.stringify({w: {node: [2.0]}}));
      E.put('node', 0.1); return E.get('node'); })()""")
    assert v == 2.0
