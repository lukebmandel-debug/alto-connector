"""Exam Mode chip list under subtopic headers (Luke 2026-12-13): the cases and Restatements of an analysis box are grouped under the outline card
(below the box's own card) that carries them; 6+ chips in 2+ groups only; ticked chips stay on top and name their subtopic. Made-up outline."""
import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import test_exam_mode as tm  # noqa: E402
from test_exam_mode import _open, _text_claim, webkit  # noqa: E402,F401
from alto.build.builder import build_timeline, load_brief  # noqa: E402


def _page(tmp, many=True, extra=False):
    d = tm.payload()
    d["brief"]["exam"]["input"] = "text"
    vals = d["brief"]["axes"][0]["values"]
    for i in range(3, 9):
        vals.append({"id": "c%d" % i, "name": "Case %d v. Z" % i})
    N = lambda i, parent, title, chips, cases, out=None: {"id": i, "act": 0, "tag": "Outcome" if out else "Concept", "title": title, "desc": title + " text.",
                                                        "parent": parent, "entity_ids": ["alpha"], "axis1_values": cases, **({"filters": {"out": out}} if out else {})}
    if many:
        d["nodes"] += [N("sub1", "poke-alpha", "Affirmative Acts", 1, ["c3", "c4"]), N("sub1-y", "sub1", "Liable: Acts", 1, ["c5"], "yes"),
                       N("sub2", "poke-alpha", "Undertakings", 1, ["c6", "c7", "c3"]), N("sub3", "poke-alpha", "Special Relationships", 1, ["c8"])]
    if extra:   # c1: on the element's own outcome card AND a child card; c9: only on a card outside the subtree; c10: only on the element's own card
        d["brief"]["axes"][0]["values"] += [{"id": "c9", "name": "Far v. Away"}, {"id": "c10", "name": "Own v. Only"}]
        for n in d["brief"]["entities"][0]["sections"][0]["tree"]["nodes"]:
            if n["id"] == "m":
                n["chips"] = ["c9", "c10"]
        for n in d["nodes"]:
            if n["id"] == "sub1":
                n["axis1_values"] = ["c3", "c4", "c1"]
            if n["id"] == "poke-alpha":
                n["axis1_values"] = ["c10"]
        d["nodes"].append(N("far", "harms", "Far Card", 1, ["c9"]))
    b, nodes, conns = load_brief(copy.deepcopy(d))
    f = tmp / "wrongs.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


GROUPS = """(() => { const st = document.querySelectorAll('#alto-exam .ex-stage')[0], o = [];
  for (const e of st.querySelector('.ex-cc').children) {
    if (e.classList.contains('ex-cch')) o.push('H:' + e.textContent);
    else if (e.classList.contains('ex-ccr')) o.push((e.classList.contains('ex-cct') ? 'T:' : 'R:') + [...e.querySelectorAll('.ex-chip')].map(c => c.textContent.replace(/[\\u2713]/g, '').trim() + (c.closest('.ex-spw') ? '@' + c.closest('.ex-spw').querySelector('.ex-sg').textContent : '')).join('|')); }
  return o; })()"""


def test_groups_tick_and_reload(webkit, tmp_path):
    f = _page(tmp_path)
    ctx, pg, errs = _open(webkit, f, viewport={"width": 1400, "height": 900})
    _text_claim(pg)
    g = pg.evaluate(GROUPS)
    assert g[0] == "R:Able v. Baker|Cole v. Dunn", g                       # chips only on the element's card / its outcome cards: first, unheaded
    assert g[1:] == ["H:Affirmative Acts", "R:Case 5 v. Z|Case 3 v. Z|Case 4 v. Z", "H:Undertakings", "R:Case 6 v. Z|Case 7 v. Z",
                     "H:Special Relationships", "R:Case 8 v. Z"], g       # Case 3 only under the first; outcome Case 5 rolls up
    st = pg.locator("#alto-exam .ex-stage").first
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c7']) .ex-pm").click()
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c4']) .ex-dm").click()
    g = pg.evaluate(GROUPS)
    assert g[0] == "T:Case 7 v. Z@Undertakings|Case 4 v. Z@Affirmative Acts", g
    assert "Case 7 v. Z" not in "".join(g[1:]) and "Case 4 v. Z" not in "".join(g[1:]), g
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c8']) .ex-pm").click()   # a header with no unticked chip left goes away
    assert "H:Special Relationships" not in pg.evaluate(GROUPS)
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    pg.wait_for_timeout(300)
    assert pg.evaluate(GROUPS)[0].startswith("T:Case 7 v. Z@Undertakings") and pg.locator("#alto-exam .ex-pm.on").count() == 2
    st = pg.locator("#alto-exam .ex-stage").first
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c7']) .ex-pm").click()   # untick: back under its header
    g = pg.evaluate(GROUPS)
    assert "R:Case 6 v. Z|Case 7 v. Z" in g and g[g.index("H:Undertakings") + 1] == "R:Case 6 v. Z|Case 7 v. Z", g
    pg.locator("#alto-exam").screenshot(path=str(Path.home() / ".alto-work/chip-groups/shot-chip-groups.png"))
    assert not errs, errs
    ctx.close()


def test_below_threshold_is_flat(webkit, tmp_path):
    f = _page(tmp_path, many=False)
    ctx, pg, errs = _open(webkit, f)
    _text_claim(pg)
    assert pg.locator("#alto-exam .ex-cch, #alto-exam .ex-spw").count() == 0
    assert pg.evaluate(GROUPS) == ["R:Able v. Baker|Cole v. Dunn"]
    assert not errs, errs
    ctx.close()


def test_chip_on_own_and_child_and_outside_card(webkit, tmp_path):
    f = _page(tmp_path, extra=True)
    ctx, pg, errs = _open(webkit, f, viewport={"width": 1400, "height": 900})
    _text_claim(pg)
    g = pg.evaluate(GROUPS)
    assert g[0] == "R:Cole v. Dunn|Own v. Only", g                       # only on the element's own card / its outcome cards: unheaded
    assert g[1] == "H:Affirmative Acts" and "Able v. Baker" in g[2], g   # on the own card's outcome and a child card: the child's header wins
    assert g[-2:] == ["H:Far Card", "R:Far v. Away"], g                  # only on a card outside the subtree: that card's header, after the in-subtree groups
    assert "Able v. Baker" not in g[0] and not errs, (g, errs)
    ctx.close()
