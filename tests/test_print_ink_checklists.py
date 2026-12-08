"""Run-down checklists after the last card of the ink-saver print (Luke 2026-12-08: "a little checklist for each major section ... the checklist
should point at the number label for nodes to answer it"). brief.ink_checklists; none, the print block is byte-identical. WebKit; a made-up
horizontal timeline."""
import copy, sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lanes_print_fixture as lf  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.print_views import print_views  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = None


def _lanes(on=True):
    d = lf.brief()
    if on:
        a, b = d["nodes"][0]["id"], d["nodes"][1]["id"]
        d["brief"]["ink_checklists"] = [{"title": "First things", "steps": [{"q": "Is it timely?", "nodes": [a]}, {"q": "Both?", "nodes": [a, b]}]},
                                        {"title": "Then", "steps": [{"q": "No card", "nodes": []}]}]
    return d


def test_none_the_print_block_is_unchanged():
    off = print_views(load_brief(copy.deepcopy(_lanes(on=False)))[0])
    assert off == print_views(None) and "@@INKCK@@" not in off and "_ALTO_INKCK" not in off and "alto-ink-ck-css" not in off
    on = print_views(load_brief(copy.deepcopy(_lanes()))[0])
    assert "@@INKCK@@" not in on and "window._ALTO_INKCK=" in on and "alto-ink-ck-css" in on


def test_the_shape_is_checked():
    from alto.build.brief import BriefError, validate_brief
    d = _lanes(); d["brief"]["ink_checklists"] = [{"title": "X", "steps": [{"q": "Y", "nodes": "n1"}]}]
    with pytest.raises(BriefError):
        validate_brief(load_brief(d)[0])


@pytest.fixture(scope="module")
def page():
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"lanes": build_timeline(*load_brief(copy.deepcopy(_lanes())))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
        pg.goto(f"http://127.0.0.1:{s.server_address[1]}/lanes.html", wait_until="load")
        pg.wait_for_timeout(3000)
        yield pg
        b.close()
    s.shutdown()


def test_the_checklists_follow_the_last_card_and_point_at_its_numbers(page):
    page.emulate_media(media="screen")
    assert page.evaluate("window._altoInkStage()") is True
    r = page.evaluate("""() => { const cs = [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup)')];
      const ck = cs.filter(c => c.classList.contains('ink-ck'));
      return {n: ck.length, last: cs.slice(-2).every(c => c.classList.contains('ink-ck')), text: ck.map(c => c.textContent),
              first: [NODE_ORDER_MAP[NODES[0].id], NODE_ORDER_MAP[NODES[1].id]].map(String), screen: document.querySelectorAll('#world .ink-ck').length}; }""")
    page.evaluate("window._altoInkUnstage()")
    assert r["n"] == 2 and r["last"] and r["screen"] == 0, r
    a, b = r["first"]
    assert r["text"][0] == f"✓ First things: 1. Is it timely? → {a}; 2. Both? → {a}, {b}", r
    assert r["text"][1] == "✓ Then: 1. No card", r
