"""An enlarged System body's case chips end in an ellipsis inside the circle, the case-key badge whole beside the name, in every System style
(Luke 2026-12-02, torts System, Retro: "Vaughn Ford, Inc. v. R" was cut mid-letter, its box into the rim: "it shouldn't be cut off like that,
do the normal thing with cutoffs"). The full name stays in the chip's tip (its title, or data-tn once it wears a badge)."""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from alto.build.builder import build_timeline, load_brief  # noqa: E402
from test_solar_draw import SMALL, SMALL_LINKS, _open, browser, solar_doc  # noqa: E402,F401
from test_solar_pool import GEO  # noqa: E402

NAMES = ["Pearson v. Dodd", "Vaughn Ford, Inc. v. Rexford Machinery Holdings Corp.", "Russell-Vaughn Ford, Inc. v. Rouse",
         "Moore v. Regents of the University of California"]
CHIPS = """() => [...document.querySelectorAll('#node-u1-p2 .node-card > .node-footer > button')].filter(b => getComputedStyle(b).display !== 'none').map(b => {
  const nm = b.querySelector('.sol-nm'), lb = b.querySelector('.alto-lbl'), r = b.getBoundingClientRect(), q = lb && lb.getBoundingClientRect();
  return {title: b.title || b.getAttribute('data-tn'), txt: b.classList.contains('sol-txt'), cut: b.scrollWidth > b.clientWidth + 1, ell: nm && getComputedStyle(nm).textOverflow,
          long: nm && nm.scrollWidth > nm.clientWidth + 1, badge: !q || (q.left >= r.left - .5 && q.right <= r.right + .5)}; })"""


def _page(tmp_path):
    d = solar_doc(SMALL, "orbit", SMALL_LINKS)
    d["brief"]["axes"] = [{"label": "Cases", "singular": "Case", "hide_nav": True,
                           "values": [{"id": f"c{k}", "name": n, "label": ["R", "H", "", ""][k]} for k, n in enumerate(NAMES)]}]
    d["brief"]["chip_legend"] = [{"label": "R", "meaning": "states the rule"}, {"label": "H", "meaning": "history"}]
    for n in d["nodes"]:
        if n["id"] == "u1-p2":
            n["axis1_values"] = [f"c{k}" for k in range(len(NAMES))]
            n["desc"] = "Liable for the full value of the chattel."
    html, _ = build_timeline(*load_brief(copy.deepcopy(d)))
    f = tmp_path / "cut.html"
    f.write_text(html, encoding="utf-8")
    return f


@pytest.mark.parametrize("sty", ["system", "chart", "retro", "3d"])
def test_long_case_names_end_in_an_ellipsis_inside_the_circle(browser, tmp_path, sty):
    pg, errs = _open(browser, _page(tmp_path), wait=1500)
    pg.evaluate(f"(window._altoSolarStyles || window._altoSolarBar).set('{sty}')")
    pg.wait_for_timeout(1200)
    pg.evaluate("(id) => window.enterFocus(id)", "u1-p2")
    pg.wait_for_timeout(1500)
    g, ch = pg.evaluate(GEO, "u1-p2"), pg.evaluate(CHIPS)
    assert ch and all(c["txt"] for c in ch), ch                           # named chips, badge or not
    assert not any(c["cut"] for c in ch), ch                              # no chip clips its own content
    assert all(c["ell"] == "ellipsis" and c["badge"] for c in ch), ch     # the words take the ellipsis, the badge stays whole
    assert any(c["long"] for c in ch)                                     # (the long names are indeed shortened)
    assert {c["title"] for c in ch} <= set(NAMES)                         # the whole name in the tip
    assert all(c["edge"] >= 11.5 for c in g["chips"]), [round(c["edge"], 1) for c in g["chips"]]   # inside the rim
    assert not errs, errs
