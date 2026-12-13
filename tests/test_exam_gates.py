"""Exam Mode's gates (exam_gates.py): steps tied to no element chip, several balancing tests placed anywhere in a claim, a test that
marks a gate Met / Not met, and a conclusion that needs every gate. Sample text only."""
import copy
import re

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_gates, exam_mode, exam_screens
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

# a threshold test first, then two elements, then a notes box
ACT = {"card": "poke", "title": "Risky activity", "elements": ["alpha", "beta"],
       "steps": [{"id": "define", "title": "Define the activity", "gate": False, "at": "start", "chips": ["c1"], "hint": "Say what D was doing."},
                 {"id": "risky", "title": "Is it that kind of activity", "at": "after:test"},
                 {"id": "def-notes", "title": "Defense notes", "gate": False}],
       "balances": [{"id": "test", "title": "Six-factor test", "at": "start", "sets": {"step": "risky", "met": "left"},
                     "left": {"label": "That kind", "says": "The claim goes on."}, "right": {"label": "Not that kind", "says": "No claim here."},
                     "factors": ["Factor one", "Factor two", "Factor three"], "override": {"label": "Rare override", "side": "left"}}]}
# a chain of gates, no element chips
BOSS = {"card": "slight", "title": "Boss pays", "elements": [],
        "steps": [{"id": "tort", "title": "Worker did a wrong", "at": "start"},
                  {"id": "servant", "title": "Servant", "at": "start"},
                  {"id": "exc", "title": "Contractor exceptions", "kind": "checklist", "at": "after:kind",
                   "items": [{"label": "Duty that cannot be handed off", "chips": ["c2"]}, {"label": "Special danger"}]},
                  {"id": "scope", "title": "Within the job", "at": "after:exc"},
                  {"id": "apparent", "title": "Side route: looked authorised", "gate": False, "at": "after:trip"}],
        "balances": [{"id": "kind", "title": "Servant or contractor", "at": "after:servant", "sets": {"step": "servant", "met": "left", "unless": "exc"},
                      "left": {"label": "Servant"}, "right": {"label": "Contractor"}, "factors": ["Who controls", "Who owns the tools", "How paid"]},
                     {"id": "trip", "title": "Frolic or detour", "at": "after:scope", "sets": {"step": "scope", "met": "left"},
                      "left": {"label": "Detour"}, "right": {"label": "Frolic"}, "factors": ["How far", "How long"]}]}


def _payload(claims=(BOSS,), input_="text"):
    d = T.payload()
    d["brief"]["exam"] = {"claims": [copy.deepcopy(c) for c in claims], "input": input_}
    return d


def _html(d):
    b, nodes, conns = load_brief(d)
    return build_timeline(b, nodes, conns)[0]


def _claims(*claims):
    b, nodes = load_brief(_payload(claims))[:2]
    validate_brief(b)
    return exam_mode.table(b, nodes)["claims"]


def _shown(c):
    st = (c.get("sc") or []) + c["st"] + c["df"]
    return [st[i].get("e", st[i].get("t")) if k == "s" else i for k, i in c["or"]]


def test_the_page_order():
    act, boss = _claims(ACT, BOSS)
    assert _shown(act) == ["define", "test", "risky", "alpha", "beta", "def-notes"]
    assert boss["st"] == [] and _shown(boss) == ["tort", "servant", "kind", "exc", "scope", "trip", "apparent", "Dodge"]
    assert {f["i"]: f["g"] for f in boss["fs"]} == {"tort": 1, "servant": 1, "exc": 0, "scope": 1, "apparent": 0}   # an `unless` list is no gate
    assert boss["bs"][0]["set"] == {"s": "servant", "m": "l", "u": "exc"}
    mid, = _claims({**ACT, "steps": ACT["steps"] + [{"id": "between", "title": "Between", "at": "after:alpha"}]})
    assert _shown(mid) == ["define", "test", "risky", "alpha", "between", "beta", "def-notes"]


def test_the_single_balance_still_works():
    plain = {"card": "poke", "elements": ["alpha"], "balance": {"left": {"label": "a"}, "right": {"label": "b"}, "factors": ["x"]}}
    b, nodes = load_brief(_payload([plain]))[:2]
    c, = exam_mode.table(b, nodes)["claims"]
    assert "bl" in c and "or" not in c                                           # alone: exactly as before
    c = _claims(plain, BOSS)[0]                                                   # beside a gated claim: the same thing, still under everything
    assert "bl" not in c and c["bs"][0]["tail"] == 1 and c["or"][-1] == ["b", "bal"]
    both = _claims({**plain, "steps": [{"id": "n", "title": "N"}]})[0]
    assert both["or"] == [["s", 0], ["f", "n"], ["b", "bal"]]


def _with(**kw):
    c = copy.deepcopy(BOSS)
    c.update(kw)
    return c


def _sets(s):
    c = copy.deepcopy(BOSS)
    c["balances"][0]["sets"] = s
    return c


@pytest.mark.parametrize("bad", [
    _with(steps=[{"id": "a b", "title": "x"}], balances=[]),
    _with(steps=[{"id": "a", "title": ""}], balances=[]),
    _with(steps=[{"id": "a", "title": "x", "kind": "checklist"}], balances=[]),
    _with(steps=[{"id": "a", "title": "x", "items": [{"label": "y"}]}], balances=[]),
    _with(steps=[{"id": "a", "title": "x"}, {"id": "a", "title": "y"}], balances=[]),
    _with(steps=[{"id": "a", "title": "x", "at": "before:b"}], balances=[]),
    _with(steps=[{"id": "a", "title": "x", "at": "after:nothing"}], balances=[]),
    _with(steps=[{"id": "a", "title": "x", "at": "after:b"}, {"id": "b", "title": "y", "at": "after:a"}], balances=[]),
    _sets({"step": "apparent", "met": "left"}),                                   # no Met / Not met there
    _sets({"step": "nothing", "met": "left"}),
    _sets({"step": "servant", "met": "up"}),
    _sets({"step": "servant", "met": "left", "unless": "tort"}),                   # not a checklist
    _sets({"step": "scope", "met": "left"}),                                      # two tests, one gate
])
def test_a_bad_setup_is_refused(bad):
    with pytest.raises(BriefError):
        validate_brief(load_brief(_payload([bad]))[0])


def test_pages_without_gates_are_untouched():
    d = T.payload()
    assert "gOrd" not in _html(d) and "ex-checks" not in _html(d)
    assert "gOrd" in _html(_payload())
    for js in (exam_mode.JS, exam_screens.apply(exam_mode.JS, "")[0]):
        for labels in (False, True):
            assert "gOrd" in exam_gates.apply(js, "", labels=labels)[0]


def test_set_exam_mode_takes_steps_and_balances():
    from alto import mcp_server as M
    pid = M.create_project("Gates", "1L", "studying")["project_id"]
    d = T.payload(exam=False)
    tid = M.create_timeline(pid, {k: v for k, v in d["brief"].items() if k not in ("entities", "axes", "filters")})["timeline_id"]
    M.record_materials_consent(tid, ["my own outline"], True)
    M.set_axis_values(tid, 1, "Cases", "Case", d["brief"]["axes"][0]["values"])
    M.set_entities(tid, d["brief"]["entities"])
    M.add_nodes(tid, [{k: v for k, v in n.items() if k != "filters"} for n in d["nodes"]])
    assert M.set_exam_mode(tid, [_with(steps=[{"id": "a", "title": "x", "chips": ["nowhere"]}], balances=[])]).get("error") == "invalid_exam"
    assert M.set_exam_mode(tid, [_sets({"step": "nowhere", "met": "left"})]).get("error") == "invalid_exam"
    r = M.set_exam_mode(tid, [ACT, BOSS])
    assert r.get("exam"), r
    assert r["claims"][0]["stages"] == ["Notes: Define the activity", "Balance: Six-factor test", "Gate: Is it that kind of activity",
                                       "Alpha", "Beta", "Notes: Defense notes"]
    assert M.get_timeline(tid)["brief"]["exam"]["claims"] == [ACT, BOSS]


def _open(webkit, tmp, claims, word, input_="text", ready="#alto-exam .ex-free", **kw):
    f = tmp / "gates.html"
    f.write_text(_html(_payload(claims, input_)), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f, **kw)
    if kw.get("is_mobile"):      # the phone's Notes sheet: Exam is its third mode
        pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
        pg.wait_for_timeout(500)
        pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    else:
        pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    if kw.get("is_mobile"):
        pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type(word)
    pg.keyboard.press("Enter")
    pg.wait_for_selector(ready, **({"state": "attached"} if kw else {}))
    return ctx, pg, errs


def _lean(pg, bal, i, k):
    pg.locator(f'#alto-exam .ex-bal[data-bal="{bal}"] .ex-fac').nth(i).locator(f".ex-segb.s-{k}").click()


def _step(pg, i, name):
    pg.locator(f'#alto-exam [data-fs="{i}"] .ex-cw').get_by_role("button", name=name, exact=True).click()


def _is(pg, i):
    return pg.locator(f'#alto-exam [data-fs="{i}"] .ex-cw .on').inner_text()


def _verdict(pg):
    return pg.locator("#alto-exam .ex-cv").evaluate("e => e.childNodes[1].textContent")


def _dom_order(pg):
    return pg.evaluate("[...document.querySelector('#alto-exam .ex-cols').children].map(e => e.dataset.fs || e.dataset.bal || e.querySelector('.ex-sh span').textContent)")


def test_a_chain_of_gates(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, [BOSS], "boss")
    assert _dom_order(pg) == ["tort", "servant", "kind", "exc", "scope", "trip", "apparent", "Defense: Dodge"]
    assert _verdict(pg) == "Open: Worker did a wrong, Servant, Within the job still to decide"
    bubble = lambda: pg.locator("#alto-exam .ex-tab .ex-cb").get_attribute("title")
    _step(pg, "tort", "Met")
    assert bubble() == "1 of 4 decided"                                          # three gates and the defense: no balance, no notes
    # the test sets its gate, both ways
    _lean(pg, "kind", 0, "r")
    assert _is(pg, "servant") == "Not met" and _verdict(pg) == "Not Liable: Servant not met"
    assert "Set by the balancing test" in pg.locator('#alto-exam [data-fs="servant"] .ex-setby').inner_text()
    # an exception keeps it Met while the test still says contractor
    pg.locator('#alto-exam [data-fs="exc"] input').first.click()
    assert _is(pg, "servant") == "Met" and pg.locator('#alto-exam [data-fs="servant"] .ex-setby').inner_text().startswith("An exception applies: Duty that cannot be handed off")
    pg.locator('#alto-exam [data-fs="exc"] input').first.click()
    assert _is(pg, "servant") == "Not met"
    _lean(pg, "kind", 1, "l")
    _lean(pg, "kind", 2, "l")
    assert _is(pg, "servant") == "Met"
    # the reader's own call on the test carries into the gate; tapping it again gives the factors back
    pg.locator('#alto-exam .ex-bal[data-bal="kind"] .ex-side-r .ex-sideb').click()
    assert _is(pg, "servant") == "Not met"
    pg.locator('#alto-exam .ex-bal[data-bal="kind"] .ex-side-r .ex-sideb').click()
    assert _is(pg, "servant") == "Met"
    # the reader's own answer on the gate beats the test; Open follows the test again
    _step(pg, "servant", "Not met")
    assert _is(pg, "servant") == "Not met" and "the balancing test says Met" in pg.locator('#alto-exam [data-fs="servant"] .ex-setby').inner_text()
    _step(pg, "servant", "Open")
    assert _is(pg, "servant") == "Met"
    assert _verdict(pg) == "Open: Within the job still to decide"
    _lean(pg, "trip", 0, "r")
    assert _verdict(pg) == "Not Liable: Within the job not met"
    _lean(pg, "trip", 0, "l")
    assert _verdict(pg).startswith("Liable: every step met")
    assert bubble() == "3 of 4 decided"
    # an earlier gate not met: the later test has no winner, the earlier one keeps its own
    _step(pg, "tort", "Not met")
    assert pg.locator('#alto-exam .ex-bal[data-bal="trip"] .ex-balno').inner_text().startswith("No liability: Worker did a wrong not met")
    assert _verdict(pg) == "Not Liable: Worker did a wrong not met"
    _step(pg, "tort", "Met")
    assert _verdict(pg).startswith("Liable")
    # Copy outline: the page's order
    pg.locator('#alto-exam [data-fs="apparent"] textarea').fill("Looked like staff")
    out = pg.evaluate("window._altoExam.outline()")
    marks = ["Worker did a wrong — Met", "Servant — Met (set by the balancing test)", "Servant or contractor: Servant vs. Contractor", "Contractor exceptions",
             "Within the job — Met (set by the balancing test)", "Frolic or detour: Detour vs. Frolic", "Side route: looked authorised", "Looked like staff", "Defense: Dodge"]
    assert out.index("   Conclusion: Liable") < out.index(marks[0])      # the conclusion now follows the theory
    out = re.sub(r"   Conclusion:.*\n(      .*\n)*", "", out, count=1)
    at = [out.index(m) for m in marks]
    assert at == sorted(at), out
    # kept
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert _is(pg, "servant") == "Met" and pg.locator('#alto-exam [data-fs="apparent"] textarea').input_value() == "Looked like staff"
    assert not errs, errs
    ctx.close()


@pytest.mark.parametrize("input_", ["text", "search"])
def test_a_threshold_test_before_the_elements(webkit, tmp_path, input_):
    ctx, pg, errs = _open(webkit, tmp_path, [ACT], "risky", input_)
    assert _dom_order(pg) == ["define", "test", "risky", "Alpha", "Beta", "def-notes"]
    assert pg.locator('#alto-exam [data-fs="define"] .ex-cw').count() == 0       # notes: no Met / Not met
    assert pg.locator('#alto-exam [data-fs="define"] .ex-chip').count() == 1
    _lean(pg, "test", 0, "r")
    assert _is(pg, "risky") == "Not met" and _verdict(pg) == "Not Liable: Is it that kind of activity not met"
    pg.locator('#alto-exam .ex-bal[data-bal="test"] .ex-balo input').click()       # the override
    assert _is(pg, "risky") == "Met" and _verdict(pg).startswith("Open: Alpha")
    if input_ == "text":
        el = lambda n, name: pg.locator("#alto-exam .ex-cols > .ex-stage:not(.ex-free)").nth(n).locator(".ex-cw").get_by_role("button", name=name, exact=True).click()
        el(0, "Met")
        el(1, "Met")
        assert _verdict(pg).startswith("Liable: every step met")
        el(1, "Not met")                                                          # a later element: the threshold test still stands
        assert _is(pg, "risky") == "Met" and _verdict(pg) == "Not Liable: Beta not met"
    out = re.sub(r"   Conclusion:.*\n(      .*\n)*", "", pg.evaluate("window._altoExam.outline()"), count=1)
    at = [out.index(m) for m in ["Define the activity", "Six-factor test: That kind vs. Not that kind", "Is it that kind of activity — Met", "A. Alpha", "B. Beta", "Defense notes"]]
    assert at == sorted(at), out
    pg.click("#alto-exam .ex-fs")
    pg.wait_for_selector("#alto-exam .ex-br")
    assert not errs, errs
    ctx.close()


def test_a_balance_can_set_an_element(webkit, tmp_path):
    claim = {"card": "poke", "title": "Sets element", "elements": ["alpha", "beta"],
             "balances": [{"id": "t", "sets": {"step": "beta", "met": "right"}, "left": {"label": "L"}, "right": {"label": "R"}, "factors": ["x"]}],
             "steps": [{"id": "n", "title": "Notes", "gate": False, "at": "start"}]}
    ctx, pg, errs = _open(webkit, tmp_path, [claim], "sets")
    _lean(pg, "t", 0, "l")
    assert _verdict(pg) == "Not Liable: Beta not met"
    _lean(pg, "t", 0, "r")
    assert _verdict(pg) == "Open: Alpha still to decide"
    assert "B. Beta — Met (set by the balancing test)" in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


# a balance with a `guide`: one factor alone is not enough, several usually are, not all are required (Restatement §520 cmt. f). Sample text only.
GUIDED = {"card": "poke", "title": "Guided", "elements": ["alpha"],
          "balances": [{"id": "t", "title": "Six-factor test", "at": "start", "sets": {"step": "alpha", "met": "left"},
                        "left": {"label": "Risky kind", "says": "Pays whatever the care."}, "right": {"label": "Ordinary", "says": "Ordinary rules."},
                        "factors": [f"Factor {n}" for n in range(1, 7)],
                        "guide": {"side": "left", "min": 2, "below": "One factor alone is not enough (cmt. f).",
                                  "decide": "Several usually needed, not all required. Is the risk so unusual that D should pay even with all reasonable care?"}}]}


def _guided(**g):
    c = copy.deepcopy(GUIDED)
    c["balances"][0]["guide"] = g
    return c


@pytest.mark.parametrize("g", [{"side": "up", "min": 1}, {"side": "left", "min": 0}, {"side": "left", "min": 7}, {"side": "left", "min": True},
                               {"side": "left", "min": "2"}, {"side": "left", "min": 2, "below": "x" * 201},
                               {"side": "left", "min": 2, "extra": 1}, {"min": 2}])
def test_a_bad_guide_is_refused(g):
    with pytest.raises(BriefError):
        _claims(_guided(**g))


def test_a_guide_is_carried_and_plain_balances_are_unchanged():
    assert _claims(GUIDED)[0]["bs"][0]["gu"]["m"] == 2
    plain = copy.deepcopy(GUIDED)
    del plain["balances"][0]["guide"]
    assert "gu" not in _claims(plain)[0]["bs"][0]
    assert "balGuide" not in _html(_payload([plain])) and "balGuide" in _html(_payload([GUIDED]))
    one = {"card": "poke", "title": "One", "elements": ["alpha"], "balance": {**copy.deepcopy(GUIDED["balances"][0]), "id": None}}
    one["balance"].pop("id"), one["balance"].pop("sets"), one["balance"].pop("at")
    assert "balGuide" in _html(_payload([one]))


def test_a_guided_balance(webkit, tmp_path):
    import os
    shots = os.environ.get("BALSHOTS")
    ctx, pg, errs = _open(webkit, tmp_path, [GUIDED], "guided", ready="#alto-exam .ex-bal")
    bal = '#alto-exam .ex-bal[data-bal="t"]'

    def state():
        return pg.evaluate("(b) => { const s = document.querySelector(b); return {win: [...s.querySelectorAll('.ex-side')].map(e => e.classList.contains('win')), "
                           "g: (s.querySelector('.ex-balg') || {}).innerText, cls: (s.querySelector('.ex-balg') || {}).className} }", bal)

    def shot(n):
        if shots:
            pg.locator(bal).scroll_into_view_if_needed()
            pg.locator("#alto-exam").screenshot(path=f"{shots}/{n}.png")
    s = state()      # nothing tapped: no lean, no below text, the gate stays open, just the count
    assert s["win"] == [False, False] and s["g"].strip() == "0 of 6 factors lean Risky kind" and _verdict(pg).startswith("Open")
    _lean(pg, "t", 3, "m")      # a neutral tap counts as weighing: the below-min lean starts
    assert state()["win"] == [False, True]
    _lean(pg, "t", 3, "m")
    assert state()["win"] == [False, False]
    _lean(pg, "t", 0, "l")
    s = state()
    assert s["win"] == [False, True] and "1 of 6 factors lean Risky kind" in s["g"] and "One factor alone is not enough" in s["g"]
    assert _verdict(pg).startswith("Not Liable")      # the lean marks the gate Not met
    shot("1-one-factor")
    _lean(pg, "t", 1, "l")
    _lean(pg, "t", 2, "l")
    s = state()
    assert s["win"] == [False, False] and "3 of 6 factors lean Risky kind" in s["g"] and "decide" in s["cls"] and "reasonable care" in s["g"]
    assert _verdict(pg).startswith("Open")      # no gate marked by a head count
    shot("2-three-factors")
    pg.locator(f"{bal} .ex-side-l .ex-sideb").click()
    assert state()["win"] == [True, False]
    shot("3-user-tapped-left")
    pg.locator(f"{bal} .ex-side-l .ex-sideb").click()     # untap: back to no winner
    assert state()["win"] == [False, False]
    pg.locator(f"{bal} .ex-side-r .ex-sideb").click()     # a tapped side always wins, even against the count
    assert state()["win"] == [False, True]
    assert "Guide: 3 of 6 factors lean Risky kind" in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


_PHONE = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
              user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")


@pytest.mark.parametrize("name,kw,cls", [("4-phone", _PHONE, ""), ("5-dark", {}, "dark"), ("5-retro", {}, "alto-retro")])
def test_guided_balance_looks_right(webkit, tmp_path, name, kw, cls):
    """Screenshots only (set BALSHOTS to a folder); the layout checks are the page's own."""
    import os
    shots = os.environ.get("BALSHOTS")
    if not shots:
        pytest.skip("screenshots only")
    ctx, pg, errs = _open(webkit, tmp_path, [GUIDED], "guided", ready="#alto-exam .ex-bal", **kw)
    if cls:
        pg.evaluate("c => document.documentElement.classList.add(c)", cls)
    for i in (0, 1, 2):
        pg.locator(f'#alto-exam .ex-bal[data-bal="t"] .ex-fac').nth(i).locator(".ex-segb.s-l").evaluate("e => e.click()")
    pg.locator("#alto-exam .ex-bal").scroll_into_view_if_needed()
    pg.screenshot(path=f"{shots}/{name}.png")
    assert not [e for e in errs if "phone/" not in e], errs      # (the hosted phone layer cannot load from a file)
    ctx.close()
