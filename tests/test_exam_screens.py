"""Exam Mode's prerequisite screen (exam_screens.py): `screens` on a claim are worked before its elements, marked as a screen, never
counted as one; a page without them builds byte-identical; saved work follows its stage when a chip moves from elements to screens."""
import copy

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode, exam_screens
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief


def _payload(input_="text", screens=("alpha",)):
    d = T.payload()
    d["brief"]["exam"] = {"claims": [{"card": "poke", "screens": list(screens)}, {"card": "slight"}], "input": input_}
    return d


def _page(tmp, **kw):
    b, nodes, conns = load_brief(_payload(**kw))
    f = tmp / "screens.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_a_screen_is_not_an_element():
    b, nodes = load_brief(_payload())[:2]
    poke, slight = exam_mode.table(b, nodes)["claims"]
    assert [s["e"] for s in poke["sc"]] == ["alpha"] and poke["sc"][0]["tr"] and "nd" not in poke["sc"][0]
    assert [s["e"] for s in poke["st"]] == ["gamma", "beta"]
    assert "sc" not in slight
    d = _payload()
    d["brief"]["exam"]["claims"][0]["elements"] = ["alpha", "beta"]       # listed in both: a screen only
    b, nodes = load_brief(d)[:2]
    assert [s["e"] for s in exam_mode.table(b, nodes)["claims"][0]["st"]] == ["beta"]
    with pytest.raises(BriefError):
        d = _payload()
        d["brief"]["exam"]["claims"][0]["screens"] = "alpha"
        validate_brief(load_brief(d)[0])


def test_no_screens_builds_as_before():
    def html(d):
        b, nodes, conns = load_brief(d)
        return build_timeline(b, nodes, conns)[0]
    d = T.payload()
    d["brief"]["exam"]["input"] = "text"
    plain = html(d)
    assert html(_payload(screens=())) == plain
    assert "ex-scr" not in plain and "rekey" not in plain
    assert "ex-scr" in html(_payload()) and "rekey" in html(_payload())


def test_every_patch_still_fits():
    js, css = exam_screens.apply(exam_mode.JS, "")
    assert js != exam_mode.JS and ".ex-sct" in css


def test_set_exam_mode_takes_screens():
    from alto import mcp_server as M
    pid = M.create_project("Screens", "1L", "studying")["project_id"]
    d = T.payload(exam=False)
    tid = M.create_timeline(pid, {k: v for k, v in d["brief"].items() if k not in ("entities", "axes", "filters")})["timeline_id"]
    M.record_materials_consent(tid, ["my own outline"], True)
    M.set_axis_values(tid, 1, "Cases", "Case", d["brief"]["axes"][0]["values"])
    M.set_entities(tid, d["brief"]["entities"])
    M.add_nodes(tid, [{k: v for k, v in n.items() if k != "filters"} for n in d["nodes"]])
    assert M.set_exam_mode(tid, [{"card": "poke", "screens": ["zeta"]}]).get("error") == "invalid_exam"
    r = M.set_exam_mode(tid, [{"card": "poke", "screens": ["alpha"]}])
    assert r["claims"][0]["stages"] == ["Screen: Alpha", "Gamma", "Beta"], r
    assert M.get_timeline(tid)["brief"]["exam"]["claims"] == [{"card": "poke", "screens": ["alpha"]}]


HEADS = "() => [...document.querySelectorAll('#alto-exam .ex-stage .ex-sh')].map(h => h.textContent.replace(/Open \\u203a|\\u25c6|D\\u2019s side open/g, ''))"


def test_screen_first_in_text_mode(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path))
    T._text_claim(pg)
    heads = pg.evaluate(HEADS)
    assert heads[0] == "ScreenAlpha· before the elements", heads
    assert "element 1 of 2" in heads[1] and "2 of 2" in heads[2]
    scr = pg.locator("#alto-exam .ex-stage").first
    assert "ex-scr" in scr.get_attribute("class") and scr.locator(".ex-ec").count() == 0 and scr.locator(".ex-tx").count() == 1
    assert pg.locator("#alto-exam .ex-tally button").first.inner_text().startswith("Screen: Alpha")
    scr.locator(".ex-tx").fill("This is the right claim.")
    scr.locator(".ex-sp:has(> .ex-chip[data-k='env:c2']) .ex-pm").click()
    assert scr.locator(".ex-ccr .ex-chip").first.get_attribute("data-k") == "env:c2"
    out = pg.evaluate("window._altoExam.outline()")
    assert "Screen (before the elements): Alpha\n      This is the right claim.\n      Cases and Restatements: Cole v. Dunn" in out
    assert "A. Gamma" in out and "B. Beta" in out and out.index("Screen (") < out.index("A. Gamma")
    assert "Alpha" not in out.split("Conclusion: Open")[-1]
    # the bubble counts the two elements only
    for i in (1, 2):
        pg.locator("#alto-exam .ex-stage").nth(i).locator(".ex-cw").get_by_role("button", name="Met", exact=True).click()
    assert pg.locator("#alto-exam .ex-tab .ex-cb.ok").count() == 1
    assert "every element met" in pg.evaluate("window._altoExam.outline()")
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-stage .ex-tx").first.input_value() == "This is the right claim."
    assert not errs, errs
    ctx.close()


def test_saved_work_follows_a_chip_that_became_a_screen(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path))
    # saved when Alpha was the claim's last element: Gamma, Beta, Alpha
    old = {"v": 1, "cur": "u1", "claims": [{"u": "u1", "c": "poke", "p": "", "d": "", "n": 0, "cur": None, "thd": True, "th": [], "br": [], "tm": 1,
                                             "et": {"0": "gamma words", "2": "alpha words"}, "mo": {"0": "l"}}]}
    pg.evaluate("(o) => { localStorage.clear(); localStorage.setItem('alto-exam:wrongs', JSON.stringify(o)); }", old)
    for _ in range(2):                                                     # renumbered once, not again on the next load
        pg.reload()
        pg.wait_for_timeout(900)
        pg.evaluate("window._altoExam.open()")
        pg.wait_for_selector("#alto-exam .ex-stage")
        assert pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-stage .ex-tx')].map(t => t.value)") == ["alpha words", "gamma words", ""]
        assert "A. Gamma — Met" in pg.evaluate("window._altoExam.outline()")
        pg.locator("#alto-exam .ex-tt").fill("t")
    assert not errs, errs
    ctx.close()


def test_screen_first_in_search_mode(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path, input_="search"))
    T._text_claim(pg)
    pg.wait_for_timeout(300)
    pg.keyboard.press("Escape")                                            # past the Theory step
    pg.wait_for_selector("#alto-exam .ex-stage.now .ex-search")
    assert "ex-scr" in pg.locator("#alto-exam .ex-stage.now").get_attribute("class")
    assert pg.evaluate(HEADS)[0].startswith("ScreenAlpha· before the elements")
    T._first(pg)                                                           # the same options an element gets: its tree
    out = pg.evaluate("window._altoExam.outline()")
    assert "Screen (before the elements): Alpha — Liable: Alpha" in out and "A. Gamma" in out
    assert not errs, errs
    ctx.close()
