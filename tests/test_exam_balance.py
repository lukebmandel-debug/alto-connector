"""Exam Mode's balancing test (exam_balance.py): a claim's `balance` is weighed below its elements, factors never count as elements,
one claim can cover two cards; a page without it builds byte-identical."""
import copy

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_balance, exam_mode, exam_screens
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

BAL = {"title": "Which one", "left": {"label": "Small", "card": "poke", "says": "Pay for the harm."},
       "right": {"label": "Big", "card": "slight", "says": "Pay the full value."},
       "factors": ["How long", "How bad", "Whose fault"], "override": {"label": "It was destroyed", "side": "right"}}
CLAIM = {"card": "poke", "also": ["slight"], "title": "Small / Big", "elements": ["alpha", "beta"], "balance": BAL}


def _payload(input_="text", claim=CLAIM):
    d = T.payload()
    d["brief"]["exam"] = {"claims": [copy.deepcopy(claim)], "input": input_}
    return d


def _html(d):
    b, nodes, conns = load_brief(d)
    return build_timeline(b, nodes, conns)[0]


def _page(tmp, **kw):
    f = tmp / "balance.html"
    f.write_text(_html(_payload(**kw)), encoding="utf-8")
    return f


def test_one_claim_covers_both_cards():
    b, nodes = load_brief(_payload())[:2]
    c, = exam_mode.table(b, nodes)["claims"]
    assert c["t"] == "Small / Big" and c["al"] == ["slight"]
    assert [s["e"] for s in c["st"]] == ["alpha", "beta"]                       # the factors are no stages
    beta = c["st"][1]
    assert {"Poke and Prod", "Slight"} <= {sc for _, sc in beta["tr"]}          # both cards' trees
    assert "slight-beta-y" in [x[0] for x in beta["cd"]]                         # and the second card's outcome cards
    assert c["df"] and c["df"][0]["t"] == "Dodge"
    assert c["bl"] == {"t": "Which one", "l": {"n": "Small", "c": "poke", "s": "Pay for the harm."},
                       "r": {"n": "Big", "c": "slight", "s": "Pay the full value."}, "f": ["How long", "How bad", "Whose fault"],
                       "o": {"t": "It was destroyed", "s": "r"}}
    d = _payload(claim={k: v for k, v in CLAIM.items() if k not in ("also", "title")})   # the sides' cards count anyway
    b, nodes = load_brief(d)[:2]
    c, = exam_mode.table(b, nodes)["claims"]
    assert c["al"] == ["slight"] and c["t"] == "Poke / Slight"


@pytest.mark.parametrize("bad", [
    {"left": {"label": "a"}, "factors": ["x"]},
    {"left": {"label": "a"}, "right": {"label": ""}, "factors": ["x"]},
    {"left": {"label": "a"}, "right": {"label": "b"}, "factors": []},
    {"left": {"label": "a"}, "right": {"label": "b"}, "factors": ["x", "x"]},
    {"left": {"label": "a"}, "right": {"label": "b"}, "factors": ["x"], "override": {"label": "o", "side": "up"}},
    {"left": {"label": "a"}, "right": {"label": "b"}, "factors": ["x"], "extra": 1},
])
def test_a_bad_balance_is_refused(bad):
    with pytest.raises(BriefError):
        validate_brief(load_brief(_payload(claim={"card": "poke", "balance": bad}))[0])


def test_no_balance_builds_as_before():
    d = T.payload()
    d["brief"]["exam"]["input"] = "text"
    plain = _html(d)
    assert "ex-bal" not in plain and "balRes" not in plain
    assert "balRes" in _html(_payload())


def test_patches_fit_with_and_without_screens():
    for js in (exam_mode.JS, exam_screens.apply(exam_mode.JS, "")[0]):
        out, css = exam_balance.apply(js, "")
        assert out != js and ".ex-bal" in css


def test_set_exam_mode_takes_a_balance():
    from alto import mcp_server as M
    pid = M.create_project("Balance", "1L", "studying")["project_id"]
    d = T.payload(exam=False)
    tid = M.create_timeline(pid, {k: v for k, v in d["brief"].items() if k not in ("entities", "axes", "filters")})["timeline_id"]
    M.record_materials_consent(tid, ["my own outline"], True)
    M.set_axis_values(tid, 1, "Cases", "Case", d["brief"]["axes"][0]["values"])
    M.set_entities(tid, d["brief"]["entities"])
    M.add_nodes(tid, [{k: v for k, v in n.items() if k != "filters"} for n in d["nodes"]])
    bad = copy.deepcopy(CLAIM)
    bad["balance"]["right"]["card"] = "nowhere"
    assert M.set_exam_mode(tid, [bad]).get("error") == "invalid_exam"
    assert M.set_exam_mode(tid, [{**CLAIM, "also": ["nowhere"]}]).get("error") == "invalid_exam"
    assert M.set_exam_mode(tid, [{**CLAIM, "balance": {"factors": []}}]).get("error") == "invalid_exam"
    r = M.set_exam_mode(tid, [CLAIM])
    assert r["claims"][0]["title"] == "Small / Big" and r["claims"][0]["balance"] == {"between": ["Small", "Big"], "factors": 3}, r
    assert M.get_timeline(tid)["brief"]["exam"]["claims"] == [CLAIM]


def _lean(pg, i, k):
    pg.locator("#alto-exam .ex-fac").nth(i).locator(f".ex-segb.s-{k}").click()


def _won(pg):
    return pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-side')].map(s => s.classList.contains('win') ? 'win' : s.classList.contains('lose') ? 'lose' : '')")


def _claim(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("small")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-bal")


def test_weigh_overrule_and_override(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path))
    _claim(pg)
    # below the elements, above the claim's conclusion
    assert pg.evaluate("[...document.querySelector('#alto-exam .ex-bal').parentNode.children].map(e => e.className.split(' ')[0]).filter(c => ['ex-cols','ex-bal','ex-concl'].includes(c))") == ["ex-cols", "ex-bal"]
    assert _won(pg) == ["", ""]
    _lean(pg, 0, "r")
    assert _won(pg) == ["lose", "win"]
    _lean(pg, 1, "l")
    assert _won(pg) == ["", ""]                                                   # a tie lights neither
    _lean(pg, 2, "r")
    pg.locator("#alto-exam .ex-fac").nth(0).locator(".ex-facx").fill("a whole month")
    out = pg.evaluate("window._altoExam.outline()")
    assert "Which one: Small vs. Big" in out and "- How long: Big — a whole month" in out and "Factors lean: Big 2–1–0" in out and "Result: Big — Pay the full value." in out
    assert out.index("   Conclusion:") < out.index("B. Beta") < out.index("Which one:", out.index("B. Beta"))
    # overrule: his call wins and the page says so
    pg.locator("#alto-exam .ex-side-l .ex-sideb").click()
    assert _won(pg) == ["win", "lose"] and pg.locator("#alto-exam .ex-side-r .ex-sideo").inner_text() == "Overruled"
    assert "your call: Small (overrules the factors)" in pg.evaluate("window._altoExam.outline()")
    # the override beats both, and the factors grey out
    pg.locator("#alto-exam .ex-balo input").click()
    assert _won(pg) == ["lose", "win"] and pg.locator("#alto-exam .ex-seg .ex-segb:disabled").count() == 9
    assert "Override applies: Big (It was destroyed)" in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-balo input").click()
    assert _won(pg) == ["win", "lose"]
    # the bubble: two elements, the defense and the result; three factors never count
    assert pg.locator("#alto-exam .ex-tab .ex-cb").get_attribute("title") == "1 of 4 decided"
    assert "element 1 of 2" in pg.locator("#alto-exam .ex-stage .ex-sh").first.inner_text()
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert _won(pg) == ["win", "lose"] and pg.locator("#alto-exam .ex-facx").first.input_value() == "a whole month"
    # tapping the call again gives the factors back
    pg.locator("#alto-exam .ex-side-l .ex-sideb").click()
    assert _won(pg) == ["lose", "win"]
    assert not errs, errs
    ctx.close()


def test_balance_in_search_mode_and_full_screen_outline(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path, input_="search"))
    _claim(pg)
    _lean(pg, 0, "l")
    assert _won(pg) == ["win", "lose"] and "Factors lean: Small 1–0–0 (2 not weighed)" in pg.evaluate("window._altoExam.outline()")
    pg.click("#alto-exam .ex-fs")
    pg.wait_for_selector("#alto-exam .ex-br")
    ids = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-brn')].map(n => n.getAttribute('data-bid'))")
    assert {"poke", "poke-alpha", "slight", "dodge"} <= set(ids), ids
    assert not errs, errs
    ctx.close()


LABELS = [("Extent and duration of D's control", "Brief, limited control", "Long or complete control"),
          ("D's intent to assert a right inconsistent with P's control", "Meant to give it back; used it as allowed", "Acted as owner, in defiance of P, or beyond the use allowed"),
          ("D's good faith", "Honest mistake while trying to return it", "Bad faith or defiance"),
          ("Extent and duration of the interference with P's control", "P kept from it briefly", "P kept from it long or for good"),
          ("Harm done to the chattel", "Damaged, repairable", "Destroyed or as good as taken"),
          ("Inconvenience and expense to P", "Minor", "Substantial")]
LABELLED = {**CLAIM, "balance": {**BAL, "factors": [{"text": t, "left": a, "right": b} for t, a, b in LABELS]}}


def test_factor_answers_in_the_table():
    claim = copy.deepcopy(LABELLED)
    claim["balance"]["factors"][0]["mid"] = "Somewhere between"
    claim["balance"]["factors"].append("Plain one")
    b, nodes = load_brief(_payload(claim=claim))[:2]
    bl = exam_mode.table(b, nodes)["claims"][0]["bl"]
    assert bl["f"] == [t for t, _, _ in LABELS] + ["Plain one"] and "Plain one" not in bl["a"]
    assert bl["a"][LABELS[0][0]] == [LABELS[0][1], LABELS[0][2], "Somewhere between"] and bl["a"][LABELS[1][0]][2] == "Mixed"
    for bad in ({"text": "x", "left": "a"}, {"text": "x", "left": "a", "right": "b" * 81}, {"text": "x", "left": "a", "right": "b", "no": 1}):
        with pytest.raises(BriefError):
            validate_brief(load_brief(_payload(claim={**CLAIM, "balance": {**BAL, "factors": [bad]}}))[0])


def test_plain_factors_build_without_the_answer_code():
    assert "balAns" not in _html(_payload()) and "balAns" in _html(_payload(claim=LABELLED))
    for js in (exam_mode.JS, exam_screens.apply(exam_mode.JS, "")[0]):
        assert "balAns" in exam_balance.apply(js, "", labels=True)[0]


def test_factor_answers_on_the_buttons_and_in_the_outline(webkit, tmp_path):
    claim = copy.deepcopy(LABELLED)
    claim["balance"]["factors"].append("Plain one")
    ctx, pg, errs = T._open(webkit, _page(tmp_path, claim=claim))
    _claim(pg)
    texts = lambda i: pg.locator("#alto-exam .ex-fac").nth(i).locator(".ex-seg .ex-segb").evaluate_all("b => b.map(x => [...x.childNodes].map(n => n.textContent))")
    assert texts(4) == [["Damaged, repairable", "Small"], ["Mixed"], ["Destroyed or as good as taken", "Big"]]
    assert texts(6) == [["Small"], ["Neutral"], ["Big"]]
    _lean(pg, 4, "r")
    _lean(pg, 5, "l")
    _lean(pg, 0, "m")
    _lean(pg, 6, "r")
    out = pg.evaluate("window._altoExam.outline()")
    assert "- Harm done to the chattel: Destroyed or as good as taken (leans Big)" in out and "- Inconvenience and expense to P: Minor (leans Small)" in out
    assert "- Extent and duration of D's control: Mixed" in out and "- Plain one: Big" in out and "Factors lean: Big 2–1–1" in out
    assert not errs, errs
    ctx.close()


def test_an_element_not_met_means_no_winner(webkit, tmp_path):
    ctx, pg, errs = T._open(webkit, _page(tmp_path))
    _claim(pg)
    for i in range(3):
        _lean(pg, i, "l")
    pg.locator("#alto-exam .ex-side-r .ex-sideb").click()                         # a call that overrules the factors
    assert _won(pg) == ["lose", "win"]
    el = lambda name: pg.locator("#alto-exam .ex-stage").nth(1).locator(".ex-cw").get_by_role("button", name=name, exact=True)
    el("Not met").click()
    line = "No liability: Beta not met — the balance only sorts a claim whose elements are met"
    assert _won(pg) == ["lose", "lose"] and pg.locator("#alto-exam .ex-balno").inner_text() == line
    assert pg.locator("#alto-exam .ex-sideb:disabled").count() == 2 and pg.locator("#alto-exam .ex-balo input").is_disabled()
    assert pg.locator("#alto-exam .ex-sidew").count() == 0 and pg.locator("#alto-exam .ex-sidec").all_inner_texts() == ["3", "0"]
    assert line in pg.locator("#alto-exam .ex-tab .ex-cb").get_attribute("title")
    assert pg.locator("#alto-exam .ex-tally .bal").inner_text() == "Which one: No liability"
    out = pg.evaluate("window._altoExam.outline()")
    assert line in out and "Result: No liability" in out and "your call" not in out
    el("Met").click()                                                             # undone: the call is back
    assert _won(pg) == ["lose", "win"] and pg.locator("#alto-exam .ex-balno").count() == 0
    assert "your call: Big (overrules the factors)" in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_branch_outline_takes_in_the_cards_the_claim_names(webkit, tmp_path):
    """Luke: "for trespass to chattels we would want all the trespass to chattels and conversion nodes"."""
    ctx, pg, errs = T._open(webkit, _page(tmp_path))
    _claim(pg)
    pg.click("#alto-exam .ex-fs")
    pg.wait_for_timeout(500)
    ids = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-brn')].map(e => e.dataset.bid)")
    assert set(ids) == {"harms", "poke", "poke-alpha", "poke-alpha-y", "poke-alpha-n", "slight", "slight-beta-y", "slight-defenses", "dodge", "dodge-y", "dodge-n"}
    got = pg.evaluate(T.BR_FIT)
    assert got["out"] == [] and got["over"] == [], got
    assert not errs, errs
    ctx.close()
