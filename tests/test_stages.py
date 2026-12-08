"""Stages over units and nest-numbered cards on a horizontal timeline (stages.py; Luke 2026-12-05, Civ Pro: one numbered unit
per event, in lawsuit order, under its stage of the lawsuit; cards numbered 3, 3.1, 3.1.2).

A page without stages / nest_numbers is built exactly as before. With them: the stage rules on the board, the stage over the
first unit's header on the phone, a stage heading row in the ink print, and the same numbers from the build, the tools and the page.
"""
import copy
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lanes_print_fixture as lf  # noqa: E402
from alto.build import stages  # noqa: E402
from alto.build.brief import BriefError, validate_brief  # noqa: E402
from alto.build.builder import build_timeline, card_numbers, load_brief  # noqa: E402

STAGES = [{"label": "Opening", "summary": "The first part.", "from": 0},
          {"label": "Middle stage", "summary": "", "from": 2},
          {"label": "Closing", "from": 5}]


def _d(stg=None, nest=None, extend=True):
    d = lf.brief(extend=extend)
    if stg is not None:
        d["brief"]["stages"] = copy.deepcopy(stg)
    if nest is not None:
        d["brief"]["nest_numbers"] = nest
    return d


def _build(d):
    return build_timeline(*load_brief(copy.deepcopy(d)))


@pytest.fixture(scope="module")
def plain_page():
    return _build(_d())[0]


@pytest.fixture(scope="module")
def staged():
    d = _d(STAGES, True)
    return d, _build(d)[0]


# ── a page without them is the page it was ──────────────────────────────────────────────────────────────────────────

def test_a_page_without_stages_or_nest_numbers_is_untouched(plain_page):
    assert "alto-stages" not in plain_page and "_ALTO_NEST_NUMS" not in plain_page and "_altoStageBands" not in plain_page
    assert "|| `${actIdx+1}.${seqIdx+1}`;" in plain_page                          # the engine's own numbers
    b, ns, _c = load_brief(_d())
    assert stages.patch_page(plain_page, b, ns) is plain_page


def test_empty_stages_and_nest_numbers_off_build_the_same_page(plain_page):
    assert _build(_d([], False))[0] == plain_page


def test_unit_place_numbers_stay_when_nest_numbers_is_off():
    b, ns, _c = load_brief(_d(STAGES))
    nums = card_numbers(b, ns)
    assert nums["ev0"] == "1.1" and nums["ev0-c0"] == "1.2"


# ── the brief ───────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("bad, why", [
    ([{"label": "A", "from": 1}], "start at unit 0"),
    ([{"label": "A", "from": 0}, {"label": "B", "from": 4}, {"label": "C", "from": 3}], "before the stage above"),
    ([{"label": "", "from": 0}], "needs a label"),
    ([{"label": "A", "from": 0, "color": "#fff"}], "label, summary"),
    ([{"label": "A", "from": 0}, {"label": "B", "from": 99}], "unit index"),
    ([{"label": "A", "from": "0"}], "unit index"),
])
def test_bad_stages_are_refused(bad, why):
    b, _n, _c = load_brief(_d(bad))
    with pytest.raises(BriefError, match=why):
        validate_brief(b)


def test_stages_and_nest_numbers_need_a_horizontal_timeline():
    for k, v in (("stages", STAGES), ("nest_numbers", True)):
        d = _d()
        d["brief"][k] = v
        d["brief"]["mode"] = "timeline"
        d["brief"].pop("extend", None)
        b, _n, _c = load_brief(d)
        with pytest.raises(BriefError, match="lanes"):
            validate_brief(b)


def test_a_stage_emptied_by_a_unit_taken_out_is_allowed_and_shows_nothing():
    d = _d([{"label": "A", "from": 0}, {"label": "Gone", "from": 3}, {"label": "C", "from": 3}])
    b, _n, _c = load_brief(d)
    validate_brief(b)
    from alto.build.brief import stage_spans
    assert [(s["label"], a0, a1) for s, a0, a1 in stage_spans(b)] == [("A", 0, 2), ("C", 3, 6)]


# ── nest numbers ────────────────────────────────────────────────────────────────────────────────────────────────────

def _outline_style(d, b, ns):
    """What an outline's path_numbers gives for the same placed cards and parents (the convention nest numbers follow)."""
    from alto.build.numbering import path_numbers
    by = {n.id: n for n in ns}
    from alto.build.lanes import _nest_of
    par = {n.id: _nest_of(n, by) for n in ns}
    kids = {}
    for n in ns:
        if par[n.id]:
            kids.setdefault(par[n.id], []).append(n.id)
    seqs = [[n.id for n in ns if n.act == a] for a in range(len(b.acts))]
    return path_numbers(seqs, kids, par)


def test_nest_numbers_follow_the_nesting_in_the_outline_path_style():
    d = _d(None, True)
    b, ns, _c = load_brief(copy.deepcopy(d))
    nums = card_numbers(b, ns)
    b2, ns2, _c2 = load_brief(copy.deepcopy(d))
    card_numbers(b2, ns2)
    assert nums == _outline_style(d, b2, ns2)
    par = {n["id"]: n.get("nest") for n in d["nodes"]}
    for i, n in nums.items():
        if par[i]:
            assert n.startswith(nums[par[i]]) and n != nums[par[i]], (i, n)
    assert len(set(nums.values())) == len(nums)                                    # every number once
    assert any(re.fullmatch(r"\d+\.[a-z]+\.\d+", n) for n in nums.values())     # 2.c.4, not 2.3.4
    assert not any(re.fullmatch(r"\d+\.\d+(\.\d+)*", n) for n in nums.values())


def test_one_event_per_unit_reads_3_3a_3a1():
    d = lf.brief()
    keep = [n for n in d["nodes"] if n["id"] in ("ev0", "ev3") or (n.get("nest") or "").startswith(("ev0", "ev3"))]
    for n in keep:
        n["act"] = 0 if n["id"].startswith("ev0") else 1
    d["nodes"], d["brief"]["acts"] = keep, d["brief"]["acts"][:2]
    d["brief"]["nest_numbers"] = True
    b, ns, _c = load_brief(d)
    nums = card_numbers(b, ns)
    assert nums["ev0"] == "1" and nums["ev3"] == "2"
    kids = [n["id"] for n in keep if n.get("nest") == "ev3"]
    assert [nums[k] for k in kids] == [f"2.{chr(97 + j)}" for j in range(len(kids))]
    deep = [n for n in keep if n.get("nest") in kids]
    assert deep and all(re.fullmatch(r"2\.[a-z]\.\d+", nums[n["id"]]) for n in deep)


def test_a_units_own_number_leads_the_path():
    d = _d(None, True)
    d["brief"]["acts"][2]["number"] = 9
    b, ns, _c = load_brief(d)
    nums = card_numbers(b, ns)
    third = [n["id"] for n in d["nodes"] if n["act"] == 2]
    assert all(nums[i].split(".")[0] == "9" for i in third)


# ── the built page ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_page_carries_the_stages_and_the_numbers(staged):
    d, html = staged
    m = re.search(r"window\._ALTO_STAGES=(\[.*?\]);", html)
    assert json.loads(m.group(1)) == [{"label": "Opening", "from": 0}, {"label": "Middle stage", "from": 2}, {"label": "Closing", "from": 5}]
    assert "The first part." not in html.split('<script id="alto-stages">')[1][:2000]   # summaries stay in the brief (the Overview has the prose)
    m = re.search(r"window\._ALTO_NEST_NUMS=(\{.*?\});", html)
    b, ns, _c = load_brief(copy.deepcopy(d))
    assert json.loads(m.group(1)) == card_numbers(b, ns)
    for _old, new in stages._REQUIRED + stages._OPTIONAL:
        assert new in html, new[:70]


def test_stages_without_nest_numbers_keep_the_engine_numbers():
    html = _build(_d(STAGES, False))[0]
    assert "window._ALTO_STAGES=" in html and "_ALTO_NEST_NUMS=" not in html


def test_stage_labels_are_text():
    html = _build(_d([{"label": "<b>Bold</b> & co", "from": 0}]))[0]
    m = re.search(r"window\._ALTO_STAGES=(\[.*?\]);", html)
    assert "<b>" not in json.loads(m.group(1))[0]["label"]


# ── in WebKit ───────────────────────────────────────────────────────────────────────────────────────────────────────

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:                                   # CI has no Playwright
    pw = None


@pytest.fixture(scope="module")
def wk(staged):
    if pw is None:
        pytest.skip("no Playwright")
    d, html = staged
    s = pm.serve({"l": html}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{s.server_address[1]}/l.html", wait_until="load")
        pg.wait_for_timeout(3500)
        pg._alto = (b, f"http://127.0.0.1:{s.server_address[1]}/l.html")
        yield pg, d, errs
        b.close()
    s.shutdown()


def test_the_board_draws_one_rule_per_stage_over_its_units_above_every_card(wk):
    pg, d, errs = wk
    assert not errs, errs
    r = pg.evaluate("""() => { const w = document.getElementById('world'), out = [];
      document.querySelectorAll('.alto-stage').forEach(s => out.push({t: s.textContent, l: parseFloat(s.style.left), r: parseFloat(s.style.left) + parseFloat(s.style.width),
        b: s.getBoundingClientRect().bottom}));
      const top = Math.min(...[...document.querySelectorAll('#world .node .node-card')].map(c => c.getBoundingClientRect()).filter(q => q.height).map(q => q.top));
      return {s: out, top: top}; }""")
    assert [s["t"] for s in r["s"]] == ["Opening", "Middle stage", "Closing"]
    for a, b in zip(r["s"], r["s"][1:]):
        assert a["r"] <= b["l"] + 0.5                                               # side by side, never overlapping
    assert all(s["b"] <= r["top"] + 0.5 for s in r["s"])                             # above every card


def test_the_page_numbers_match_the_build_and_the_card_labels(wk):
    pg, d, errs = wk
    b, ns, _c = load_brief(copy.deepcopy(d))
    want = card_numbers(b, ns)
    got = pg.evaluate("() => Object.assign({}, NODE_ORDER_MAP)")
    assert {k: got.get(k) for k in want} == want
    assert pg.evaluate("() => window._altoLanesNums()") == want                    # the page's own walk agrees (edit mode uses it)
    lab = pg.evaluate("() => [...document.querySelectorAll('#world .node')].slice(0, 30).map(n => [n.id.slice(5), (n.querySelector('.node-order') || {}).textContent])")
    assert all(want[i] == t for i, t in lab if i in want and t), lab


def test_the_ink_print_heads_each_stage_before_its_first_unit(wk):
    pg, d, errs = wk
    pg.evaluate("window._altoInkUnstage && window._altoInkUnstage()")
    pg.emulate_media(media="screen")
    assert pg.evaluate("(() => { window._altoInkSheets = 0; return window._altoInkStage(); })()") is True
    seq = pg.evaluate("""() => [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup).ink-unit')].map(c => [c.classList.contains('ink-stage'),
        (c.querySelector('.node-title') || {}).textContent])""")
    pg.evaluate("window._altoInkUnstage()")
    heads = [t for st, t in seq if st]
    assert heads == ["Opening", "Middle stage", "Closing"]
    pos = [i for i, (st, _t) in enumerate(seq) if st]
    units = [t for st, t in seq if not st]
    assert len(units) == 7
    assert [seq[i + 1][1] for i in pos] == [units[0], units[2], units[5]]             # each right before its first unit


def test_the_phone_card_carries_its_stage_over_its_unit(wk):
    pg0, d, errs = wk
    b, url = pg0._alto
    ctx = b.new_context(viewport={"width": 402, "height": 874}, user_agent=pm.UA, is_mobile=True, has_touch=True, device_scale_factor=2)
    pg = ctx.new_page()
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(4500)
    k = pg.evaluate("""() => [...document.querySelectorAll('#world .node')].map(n => [n.id.slice(5), ((n.querySelector('.node-unit .alto-stg-k') || {}).textContent) || ''])""")
    ctx.close()
    act = {n["id"]: n["act"] for n in d["nodes"]}
    want = lambda a: "Closing" if a >= 5 else "Middle stage" if a >= 2 else "Opening"
    assert k and all(t == want(act[i]) for i, t in k if i in act), k[:10]
