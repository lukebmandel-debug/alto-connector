"""A little sketch of the sheet each print option makes (print_sketches.py; Luke 2026-11-30), in both print boxes, on a desktop and a phone."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alto.build import print_sketches as ps  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402

pw = pytest.importorskip("playwright.sync_api")


def test_every_print_option_in_both_boxes_has_a_sketch_and_the_bytes_are_small():
    src = (ROOT / "alto/engine/timeline_template.html").read_text()
    page_opts = set(re.findall(r'class="print-opt"[^>]*?data-print="(\w+)"', src)) | {"full", "ink", "pic"}      # the engine patch adds the card list + detail pages, ink-saver and picture buttons
    assert page_opts == {"timeline", "full", "current", "all", "ink", "pic"}
    for o in page_opts:
        assert f'.print-opt[data-print="{o}"]::before' in ps.PAGE_CSS, o
    for o in ("outline", "full", "all", "ink", "pic"):
        assert f'.sm-pick[data-print="{o}"]::before' in ps.HOME_CSS, o
    assert len(ps.PAGE_CSS) <= 4000 and len(ps.HOME_CSS) <= 4200


def _built_page(tmp_path, name):
    html, _ = build_timeline(*load_brief(json.loads((ROOT / "samples" / name).read_text(encoding="utf-8"))))
    assert "#share-dialog .print-opt::before" in html
    f = tmp_path / "p.html"
    f.write_text(html, encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def wk():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b
        b.close()


PROBE = """() => [...document.querySelectorAll('%s')].map(e => { const c = getComputedStyle(e, '::before'), r = e.getBoundingClientRect();
  return {dp: e.dataset.print, pk: e.dataset.pk || '', bg: c.backgroundImage.slice(0, 22), w: parseFloat(c.width), h: parseFloat(c.height), bh: e.offsetHeight,
          fits: e.scrollWidth <= e.clientWidth + 1}; })"""


@pytest.mark.parametrize("sample,pk", [("outline_brief.json", "cols"), ("lanes_brief.json", "cols")])
@pytest.mark.parametrize("vp", [(1440, 900), (390, 844), (844, 390)], ids=["d1440", "p390", "l844"])
def test_the_timeline_pages_print_list_shows_a_sketch_beside_each_option(wk, tmp_path, sample, pk, vp):
    f = _built_page(tmp_path, sample)
    pg = wk.new_page(viewport={"width": vp[0], "height": vp[1]})
    pg.goto(f.as_uri())
    pg.wait_for_timeout(1200)
    pg.evaluate("window.AltoShare.open()")
    rows = pg.evaluate(PROBE % "#share-dialog .print-opt")
    assert {r["dp"] for r in rows} == {"timeline", "full", "current", "all", "ink", "pic"}
    for r in rows:
        if not r["bh"]:                                            # "This page" is hidden until a detail page is open
            assert r["dp"] == "current"
            continue
        assert r["bg"].startswith('url("data:image/svg'), r
        assert abs(r["w"] - 48) < 0.1 and abs(r["h"] - 36) < 0.1 and r["bh"] >= 44 and r["fits"], r
    assert [r["pk"] for r in rows if r["dp"] in ("ink", "pic")] == ["", ""]          # the same two sketches for every format
    pg.close()


@pytest.mark.parametrize("fmt,pk,study", [("outline", "", ""), ("lanes", "", ""), ("timeline", "", ""), ("system", "", "study"),
                                          ("palace", "", "study"), ("world", "", "study"), ("building", "", "study")])
@pytest.mark.parametrize("vp", [(1440, 900), (390, 844)], ids=["d1440", "p390"])
def test_the_homepage_print_dialog_sketches_follow_the_format(wk, fmt, pk, study, vp):
    from alto.build.pages import build_home
    from alto.hosted import hosted_home
    pg = wk.new_page(viewport={"width": vp[0], "height": vp[1]})
    pg.route(re.compile(r"^https?://"), lambda r: r.abort())
    pg.set_content(hosted_home(build_home([])))
    pg.evaluate(f"altoPrintMenu({{heading:'Contracts', fmt:'{fmt}', key:'k'}})")
    rows = {r["dp"]: r for r in pg.evaluate(PROBE % ".share-menu .sm-pick[data-print]")}
    assert set(rows) == {"outline", "full", "all", "ink", "pic"}
    for r in rows.values():
        assert r["bg"].startswith('url("data:image/svg') and abs(r["w"] - 48) < 0.1 and abs(r["h"] - 36) < 0.1 and r["bh"] >= 44, r
    assert rows["ink"]["pk"] == pk == rows["pic"]["pk"] and rows["outline"]["pk"] == study == rows["full"]["pk"]
    pg.close()


def test_a_tiny_pages_ink_print_still_stages(wk, tmp_path):
    """The auto ink fit rejects too-few-sheet counts with one layout (print_views.py bestFor); a page with fewer cards than sheets (two cards here) must still stage in compact columns."""
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    d["brief"]["acts"] = d["brief"]["acts"][:2]
    a0 = [n for n in d["nodes"] if n["act"] == 0][:1]
    d["nodes"] = a0 + [n for n in d["nodes"] if n["act"] == 1][:1]
    ids = {n["id"] for n in d["nodes"]}
    for n in d["nodes"]:
        if n.get("parent") not in ids:
            n.pop("parent", None)
    d["nodes"][0].pop("parent", None)
    d["connections"] = []
    for n in d["nodes"]:
        n["desc"] = ("A long description that keeps the card from fitting a sheet at the smallest readable size. " * 400)[:20000]   # no sheet count reaches the floor
    html, _ = build_timeline(*load_brief(d))
    f = tmp_path / "small.html"
    f.write_text(html, encoding="utf-8")
    pg = wk.new_page(viewport={"width": 1440, "height": 900})
    pg.add_init_script("window.print = function(){ window.__printed = 1; };")
    pg.goto(f.as_uri())
    pg.wait_for_timeout(1200)
    pg.evaluate("window.altoPrint('ink')")
    pg.wait_for_function("window.__printed", timeout=15000)
    st = pg.evaluate("window._altoInkLast")
    assert st and st.get("flow") and st["sheets"] >= 1, st      # the compact columns, not the picture the page falls back to
