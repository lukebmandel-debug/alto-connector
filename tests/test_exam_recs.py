"""Exam Mode recs for the Torts final (recs.md in relkit/final-2025): P10 Duplicate claim, and the items stacked on it.
Built on the made-up fixture in test_exam_mode.py (no real course content). Text mode, WebKit."""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_exam_mode as T  # noqa: E402
from test_exam_mode import _open, webkit  # noqa: E402,F401
from alto.build.builder import build_timeline, load_brief  # noqa: E402

SHOTS = Path.home() / ".alto-work/relkit/shots"


def build_page(tmp_path_factory, name, mut=None, mode="text"):
    old, T.INPUT = T.INPUT, mode
    try:
        d = T.payload()
        d["brief"]["entities"][0]["name"] = "Duty"
        d["brief"]["entities"][1]["name"] = "Breach"
        d["brief"]["entities"][2]["name"] = "Causation"
        if mut:
            mut(d)
        b, nodes, conns = load_brief(copy.deepcopy(d))
        f = tmp_path_factory.mktemp(name) / "wrongs.html"
        f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
        return f
    finally:
        T.INPUT = old


@pytest.fixture(scope="module")
def page_a(tmp_path_factory):
    return build_page(tmp_path_factory, "recs")


def new_claim(pg, p="Lena", d="Jax", fo="the foot", ev="the fall"):
    pg.click("#alto-exam .ex-new")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    pg.evaluate("""([p, d, fo, ev]) => { const set = (e, v) => { e.value = v; e.dispatchEvent(new Event('input')); };
        const i = document.querySelectorAll('#alto-exam .ex-claim input'); set(i[0], p); set(i[1], d);
        set(document.querySelector('#alto-exam .ex-for'), fo); set(document.querySelector('#alto-exam .ex-ev'), ev); }""", [p, d, fo, ev])
    pg.wait_for_timeout(150)


def state(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).filter(k => k.startsWith('alto-exam:'))[0]))")


def open_exam(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")


def test_duplicate_for_a_new_defendant(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    pg.fill("#alto-exam .ex-cn", "Lena wins v. Jax")
    pg.evaluate("() => { document.querySelectorAll('#alto-exam .ex-stage')[0].querySelector('.ex-ln:nth-child(2)').click(); }")  # Duty: Met
    pg.evaluate("() => { document.querySelectorAll('#alto-exam .ex-stage')[1].querySelector('.ex-ln:nth-child(2)').click(); }")  # Causation: Met
    pg.wait_for_timeout(150)
    pg.click("#alto-exam .ex-dupw .ex-dup")
    pg.get_by_role("button", name="New defendant").click()
    pg.wait_for_timeout(250)
    s = state(pg)
    a, b = s["claims"]
    assert s["cur"] == b["u"] and a["u"] != b["u"]
    assert (b["p"], b["d"], b["fo"], b["ev"]) == ("Lena", "", "the foot", "the fall")
    assert "cn" not in b and a["cn"] == "Lena wins v. Jax"
    assert b["mo"] == a["mo"] and a.get("rc") is None
    assert sorted(b["rc"]) == ["0", "2"]                                      # Duty and Breach turn on D (stages: Duty, Causation, Breach)
    assert pg.evaluate("document.activeElement.getAttribute('aria-label')") == "Defendant"
    assert pg.locator("#alto-exam .ex-rc").count() == 2
    assert pg.locator("#alto-exam .ex-tab .ex-cb.ok").count() == 0
    # the first touch clears one flag, and only that one
    pg.locator("#alto-exam .ex-stage").nth(0).locator(".ex-ln").nth(1).click()
    pg.wait_for_timeout(200)
    assert sorted(state(pg)["claims"][1]["rc"]) == ["2"] and pg.locator("#alto-exam .ex-rc").count() == 1
    pg.screenshot(path=str(SHOTS / "recs-p10.png"))
    assert not errs, errs
    ctx.close()


def test_duplicate_for_a_new_plaintiff_and_old_saves(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    pg.click("#alto-exam .ex-dupw .ex-dup")
    pg.get_by_role("button", name="New plaintiff").click()
    pg.wait_for_timeout(250)
    a, b = state(pg)["claims"]
    assert (b["p"], b["d"]) == ("", "Jax")
    assert sorted(b["rc"]) == ["0", "1"]                                      # Causation and Duty; Breach stays
    assert pg.evaluate("document.activeElement.getAttribute('aria-label')") == "Plaintiff"
    pg.click("#alto-exam .ex-dupw .ex-dup")
    pg.get_by_role("button", name="Cancel").last.click()
    assert len(state(pg)["claims"]) == 2
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-tab:not(.ex-new)").count() == 2 and pg.locator("#alto-exam .ex-rc").count() == 2
    assert not errs, errs
    ctx.close()


def test_duplicate_on_a_phone(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a, viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    open_exam(pg)
    new_claim(pg)
    pg.click("#alto-exam .ex-dupw .ex-dup")
    box = pg.locator("#alto-exam .ex-dupw").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 376
    pg.screenshot(path=str(SHOTS / "recs-p10-phone.png"))
    pg.get_by_role("button", name="New defendant").click()
    pg.wait_for_timeout(250)
    assert len(state(pg)["claims"]) == 2
    assert not errs, errs
    ctx.close()


# ── P9 "Also consider" and P11 Open as a claim ────────────────────────────────────────────────────────────────────

def _also(d):
    cl = d["brief"]["exam"]["claims"]
    cl[0]["consider"] = [
        {"id": "slt", "if": "Something slight touched?", "name": "Slight", "why": "fails without a touch; an accident is not slight.", "open": "slight"},
        {"id": "emp", "if": "Someone worked for another?", "name": "Boss", "why": "the boss answers only for a worker.", "open": "slight", "blank_d": True},
        {"id": "nop", "if": "A sign?", "name": "Waiver", "why": "a warning, not a waiver."}]


@pytest.fixture(scope="module")
def page_also(tmp_path_factory):
    return build_page(tmp_path_factory, "also", _also)


def test_consider_shapes_are_checked():
    from alto.build import exam_mode
    from alto.build.brief import BriefError
    ok = {"claims": [{"card": "a", "consider": [{"id": "x", "if": "i", "name": "n", "why": "w", "open": "b"}]}, {"card": "b"}]}
    exam_mode.check(ok)
    for bad in ({"id": "x", "if": "i", "name": "n"}, {"id": "x", "if": "i", "name": "n", "why": "w", "extra": 1},
                {"id": "x", "if": "i", "name": "n", "why": "w", "open": "zzz"}, {"id": "x", "if": "i", "name": "n", "why": "w", "open": "a"},
                {"id": "x", "if": "", "name": "n", "why": "w"}, {"id": "x", "if": "i", "name": "n", "why": "w", "blank_d": False}):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [{"card": "a", "consider": [bad]}, {"card": "b"}]})
    with pytest.raises(BriefError):
        exam_mode.check({"claims": [{"card": "a", "consider": [{"id": "x", "if": "i", "name": "n", "why": "w"}] * 2}]})


def test_set_aside_prints_and_open_carries_only_the_parties(webkit, page_also):
    ctx, pg, errs = _open(webkit, page_also)
    open_exam(pg)
    new_claim(pg)
    assert pg.locator("#alto-exam .ex-acb").inner_text().endswith("Also consider (3)")
    assert pg.locator("#alto-exam .ex-acl").is_visible()                     # open by default (Luke 2026-12-14)
    pg.click("#alto-exam .ex-acb"); assert pg.locator("#alto-exam .ex-acl").is_hidden(); pg.click("#alto-exam .ex-acb")   # folds and reopens
    assert pg.locator("#alto-exam .ex-acr").count() == 3
    pg.locator("#alto-exam .ex-acr").nth(2).get_by_role("button", name="Set aside").click()
    ta = pg.locator("#alto-exam .ex-act2")
    assert ta.input_value() == "Waiver: a warning, not a waiver."
    ta.fill("Waiver: a warning, not a waiver. Edited.")
    pg.wait_for_timeout(150)
    assert state(pg)["claims"][0]["ac"]["nop"] == {"k": "s", "t": "Waiver: a warning, not a waiver. Edited."}
    assert pg.locator("#alto-exam .ex-acb").inner_text().endswith("(2)")
    assert "Set aside: Waiver: a warning, not a waiver. Edited." in pg.evaluate("window._altoExam.outline()")
    # Open as a claim: parties, for, event cross; nothing else does
    pg.locator("#alto-exam .ex-acr").nth(0).get_by_role("button", name="Open as a claim").click()
    pg.wait_for_timeout(300)
    s = state(pg)
    a, b = s["claims"]
    assert s["cur"] == b["u"] and b["c"] == "slight"
    assert (b["p"], b["d"], b["fo"], b["ev"]) == ("Lena", "Jax", "the foot", "the fall") and not b["br"] and "cn" not in b and "mo" not in b
    assert a["ac"]["slt"] == {"k": "o", "u": b["u"]}
    # the employer line leaves the defendant blank
    pg.locator("#alto-exam .ex-tab").first.click()
    assert pg.locator("#alto-exam .ex-acl").is_visible()                     # stays open across a switch
    pg.locator("#alto-exam .ex-acr").nth(1).get_by_role("button", name="Open as a claim").click()
    pg.wait_for_timeout(300)
    c3 = state(pg)["claims"][1]
    assert (c3["p"], c3["d"]) == ("Lena", "")
    # and the first claim now reads Opened / Set aside, and nothing is left untouched
    pg.locator("#alto-exam .ex-tab").first.click()
    txt = pg.locator("#alto-exam .ex-acl").inner_text()
    assert txt.count("Opened as its own claim") == 2 and "Set aside" in txt
    assert not errs, errs
    ctx.close()


def test_consider_on_a_phone_and_without_config(webkit, page_also, page_a):
    ctx, pg, errs = _open(webkit, page_also, viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    open_exam(pg)
    new_claim(pg)
    pass  # open by default
    pg.screenshot(path=str(SHOTS / "recs-p9-phone.png"))
    box = pg.locator("#alto-exam .ex-acl").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 376
    ctx.close()
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    assert pg.locator("#alto-exam .ex-ac").count() == 0                      # no config, no row
    assert not errs, errs
    ctx.close()


def test_consider_screenshot(webkit, page_also):
    ctx, pg, errs = _open(webkit, page_also)
    open_exam(pg)
    new_claim(pg)
    pass  # open by default
    pg.locator("#alto-exam .ex-acr").nth(2).get_by_role("button", name="Set aside").click()
    pg.locator("#alto-exam .ex-concl").scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p9.png"))
    ctx.close()


# ── P13: a one-line reason under every part marked Not relevant ──────────────────────────────────────────────────

def _subs_page(tmp_path_factory):
    import test_exam_subsections as ST
    f = tmp_path_factory.mktemp("p13") / "wrongs.html"
    b, nodes, conns = load_brief(ST.payload())
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def page_subs(tmp_path_factory):
    return _subs_page(tmp_path_factory)


def _start_neg(webkit, page, **kw):
    ctx, pg, errs = _open(webkit, page, **kw)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    return ctx, pg, errs


def test_not_relevant_part_asks_why(webkit, page_subs):
    ctx, pg, errs = _start_neg(webkit, page_subs)
    br = pg.locator("#alto-exam .ex-sbs[data-sb='breach']")
    assert br.locator(".ex-why-i").count() == 0
    br.locator(".ex-sb[data-sub='per-se'] button", has_text="Not relevant").click()
    why = br.locator(".ex-sb[data-sub='per-se'] .ex-why-i")
    assert why.get_attribute("placeholder") == "Why not relevant (one line)…"
    why.fill("No statute is mentioned.")
    pg.wait_for_timeout(150)
    s = state(pg)
    assert s["claims"][0]["sb"]["breach"]["r"]["per-se"]["nr"] == "No statute is mentioned."
    assert "not relevant: No statute is mentioned." in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-sbs[data-sb='breach']").scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p13.png"))
    br.locator(".ex-sb[data-sub='per-se'] button", has_text="Analyze").click()
    assert br.locator(".ex-why-i").count() == 0                              # gone with Analyze; the reason stays saved
    assert not errs, errs
    ctx.close()


# ── P12: "Not [rival], because ___" under a picked category ─────────────────────────────────────────────────────

def test_rival_shapes_are_checked():
    from alto.build import exam_balance, exam_subs
    from alto.build.brief import BriefError
    import test_exam_balance as B
    ok = {**B.CLAIM, "balance": {**B.BAL, "rival": True}}
    exam_balance.check(ok)
    with pytest.raises(BriefError):
        exam_balance.check({**B.CLAIM, "balance": {**B.BAL, "rival": "yes"}})
    import test_exam_subsections as ST
    c = copy.deepcopy(ST.CLAIM)
    c["subsections"][1]["gate"]["options"][1]["rival"] = "Misfeasance"
    exam_subs.check(c)
    c["subsections"][1]["gate"]["options"][1]["rival"] = ""
    with pytest.raises(BriefError):
        exam_subs.check(c)


def test_balance_rival_line(webkit, tmp_path):
    import test_exam_balance as B
    claim = {**B.CLAIM, "balance": {**B.BAL, "rival": True}}
    f = tmp_path / "rv.html"
    f.write_text(B._html(B._payload(claim=claim)), encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    B._claim(pg)
    assert pg.locator("#alto-exam .ex-nb").count() == 0                       # nothing until a side wins
    B._lean(pg, 0, "r"); B._lean(pg, 1, "r")
    assert pg.locator("#alto-exam .ex-nbl").inner_text() == "Not Small, because"
    pg.locator("#alto-exam .ex-nbi").fill("It was kept for good.")
    pg.wait_for_timeout(150)
    assert state(pg)["claims"][0]["bv"] == {"r": "It was kept for good."}
    assert "Not Small, because It was kept for good." in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-bal").scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p12.png"))
    pg.locator("#alto-exam .ex-side-l .ex-sideb").click()                    # the other side wins: its own (blank) line
    assert pg.locator("#alto-exam .ex-nbl").inner_text() == "Not Big, because" and pg.locator("#alto-exam .ex-nbi").input_value() == ""
    pg.locator("#alto-exam .ex-nbi").fill("")
    assert not errs, errs
    ctx.close()


def test_gate_rival_line(webkit, tmp_path_factory):
    import test_exam_subsections as ST
    def mut(d):
        pass
    claim = copy.deepcopy(ST.CLAIM)
    claim["subsections"][1]["gate"]["options"][1]["rival"] = "Misfeasance"
    d = ST.payload(claim)
    b, nodes, conns = load_brief(d)
    f = tmp_path_factory.mktemp("p12g") / "g.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _start_neg(webkit, f)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Misfeasance").click()
    assert pg.locator("#alto-exam .ex-nb").count() == 0                       # that option names no rival
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    assert pg.locator("#alto-exam .ex-nbl").inner_text() == "Not Misfeasance, because"
    pg.locator("#alto-exam .ex-nbi").fill("She did nothing at all.")
    pg.wait_for_timeout(150)
    assert state(pg)["claims"][0]["sb"]["duty"]["rn"] == {"non": "She did nothing at all."}
    assert "Not Misfeasance, because She did nothing at all." in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']").scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p12-gate.png"))
    assert not errs, errs
    ctx.close()


# ── P1: Add another harm ────────────────────────────────────────────────────────────────────────────────────────

def test_another_harm_has_its_own_causation_and_shares_the_rest(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    assert pg.locator("#alto-exam .ex-hms").count() == 0
    pg.get_by_role("button", name="+ Add another harm").click()
    pg.fill("#alto-exam .ex-hmi", "Wrist")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(250)
    sec = pg.locator("#alto-exam .ex-hms .ex-stage")
    assert sec.count() == 1 and "wrist — causation" in sec.first.locator(".ex-sh").inner_text().lower()   # duty and breach are not repeated
    sec.first.locator(".ex-ln").nth(1).click()                                # Met, for the wrist only
    sec.first.locator("textarea.ex-note").first.fill("Wrist: the fall caused it.")
    pg.wait_for_timeout(200)
    s = state(pg)["claims"][0]
    assert s["hm"][0]["l"] == "Wrist" and s["hm"][0]["mo"] == {"1": "l"} and "1" not in (s.get("mo") or {})
    assert pg.locator("#alto-exam .ex-tab .ex-cb.ok").count() == 0           # the harm's elements count toward the bubble
    out = pg.evaluate("window._altoExam.outline()")
    assert "Harm: Wrist" in out and out.index("Harm: Wrist") < out.index("Wrist: the fall caused it.")
    pg.locator("#alto-exam .ex-hms").scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p1.png"))
    # a duplicate carries the harm; saved work reloads; Remove asks twice
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-hms .ex-stage").count() == 1
    pg.get_by_role("button", name="Remove this harm").click()
    pg.get_by_role("button", name="Remove it and its work?").click()
    pg.wait_for_timeout(200)
    assert "hm" not in state(pg)["claims"][0] and pg.locator("#alto-exam .ex-hms").count() == 0
    assert not errs, errs
    ctx.close()


def test_another_harm_on_a_phone(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a, viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    open_exam(pg)
    new_claim(pg)
    pg.get_by_role("button", name="+ Add another harm").click()
    pg.fill("#alto-exam .ex-hmi", "Wrist")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(250)
    pg.locator("#alto-exam .ex-hms").scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p1-phone.png"))
    assert pg.evaluate("document.querySelector('#alto-exam .ex-hms').scrollWidth <= document.querySelector('#alto-exam').clientWidth + 2")
    assert not errs, errs
    ctx.close()


# ── P2: a Jury question on a balance shows both sides' follow-on ────────────────────────────────────────────────

@pytest.fixture(scope="module")
def page_jury(tmp_path_factory):
    from test_exam_side_checks import SIDED, claim, payload
    d = claim(SIDED, bal=True)
    d["subsections"][1]["gate"]["options"][1]["cards"][2]["balance"]["jury"] = True
    b, nodes, conns = load_brief(payload(d))
    f = tmp_path_factory.mktemp("p2") / "w.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_jury_shape():
    from alto.build import exam_balance
    from alto.build.brief import BriefError
    import test_exam_balance as B
    exam_balance.check({**B.CLAIM, "balance": {**B.BAL, "jury": True}})
    with pytest.raises(BriefError):
        exam_balance.check({**B.CLAIM, "balance": {**B.BAL, "jury": "yes"}})


def test_jury_question_shows_both_sides(webkit, page_jury):
    ctx, pg, errs = _start_neg(webkit, page_jury)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = lambda: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='special']")
    part().locator("button", has_text="Analyze").click()
    assert part().locator(".ex-pcs").count() == 4 and part().locator(".ex-ifh").count() == 0        # undecided: tagged items, as before
    part().locator(".ex-jury").click()
    assert part().locator(".ex-ifh").count() == 2 and part().locator(".ex-pcs").count() == 0
    heads = [h.title() for h in part().locator(".ex-ifh").all_inner_texts()]
    assert heads[0].startswith("If Invitee") and heads[1].startswith("If Licensee")
    assert part().locator(".ex-pck li").count() == 7                                                  # always item, 2 headings, 4 sided items
    assert "Depends on" in part().locator(".ex-dep").inner_text()
    assert "Jury question: depends on" in pg.evaluate("window._altoExam.outline()")
    part().scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "recs-p2.png"))
    assert state(pg)["claims"][0]["sb"]["duty"]["r"]["special"]["bl"]["bj"] == 1
    part().locator(".ex-fac").nth(0).locator(".ex-segb.s-l").click()
    part().locator(".ex-side-l .ex-sideb").click()                                                    # tapping a side leaves the jury call
    assert part().locator(".ex-ifh").count() == 0 and part().locator(".ex-jury.on").count() == 0
    assert not errs, errs
    ctx.close()


# ── Tabs step A: tighter strip ──────────────────────────────────────────────────────────────────────────────────

def test_short_tab_labels_and_pinned_controls(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    for p, d in (("Lena", "Jax"), ("Dana", "Jax")):
        new_claim(pg, p, d, fo="the foot")
    tab = lambda i: pg.locator("#alto-exam .ex-tab:not(.ex-new)").nth(i)
    assert tab(0).inner_text() == "Lena v. Jax · Poke · the foot"
    assert "for the foot" in tab(0).get_attribute("title") and tab(0).get_attribute("aria-label") == "Lena v. Jax: Poke — for the foot"
    assert tab(0).bounding_box()["width"] <= 152
    pg.click("#alto-exam [data-gp=gp]"); pg.click("#alto-exam [data-gp=gt]")
    assert tab(0).inner_text() == "v. Jax · the foot"                                      # the group labels already say who and what type
    # the controls are pinned: with many tabs they stay in view at the right edge
    for i in range(8):
        new_claim(pg, f"Pl{i}", "Jax", fo="the foot")
    pg.evaluate("document.querySelector('#alto-exam .ex-tabs').scrollLeft = 0")
    box = pg.locator("#alto-exam .ex-tpin").bounding_box(); tb = pg.locator("#alto-exam .ex-tabs").bounding_box()
    assert box["x"] + box["width"] <= tb["x"] + tb["width"] + 1 and box["x"] >= tb["x"]
    assert pg.locator("#alto-exam .ex-new").is_visible() and pg.locator("#alto-exam .ex-tgrp").is_visible()
    pg.screenshot(path=str(SHOTS / "recs-tabs.png"), clip={"x": 940, "y": 0, "width": 460, "height": 140})
    assert not errs, errs
    ctx.close()


def test_tick_takes_the_verdict_colour(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg)
    for i in range(3):
        pg.evaluate("(i) => document.querySelectorAll('#alto-exam .ex-stage')[i].querySelector('.ex-ln:nth-child(2)').click()", i)
        pg.wait_for_timeout(100)
    assert pg.locator("#alto-exam .ex-tab .ex-cb.ok.vl").count() == 1                    # every element Met: liable, green
    pg.evaluate("document.querySelectorAll('#alto-exam .ex-stage')[1].querySelector('.ex-ln:nth-child(3)').click()")
    pg.wait_for_timeout(100)
    assert pg.locator("#alto-exam .ex-tab .ex-cb.ok.vn").count() == 1                    # one Not met: red
    ctx.close()


def test_tabs_on_a_phone(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a, viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True,
                           user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    open_exam(pg)
    new_claim(pg, "Lena", "Jax"); new_claim(pg, "Dana", "Jax")
    pg.screenshot(path=str(SHOTS / "recs-tabs-phone.png"), clip={"x": 0, "y": 0, "width": 375, "height": 260})
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-exam .ex-tpin')).position") == "static"
    pg.evaluate("document.querySelector('#alto-exam .ex-tabs').scrollLeft = 9999")
    assert pg.locator("#alto-exam .ex-new").is_visible()                                 # the sideways row still reaches them
    assert pg.locator("#alto-exam .ex-new").bounding_box()["height"] >= 24
    ctx.close()


# ── P3: the Sweep ───────────────────────────────────────────────────────────────────────────────────────────────

def test_sweep_list(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    assert pg.locator("#alto-exam .ex-swl").is_hidden() and "(10)" in pg.locator("#alto-exam .ex-sweep .ex-swb").inner_text()
    pg.click("#alto-exam .ex-sweep .ex-swb")
    assert pg.locator("#alto-exam .ex-swr").count() == 10
    pg.locator("#alto-exam .ex-swr").nth(2).get_by_role("button", name="No").click()
    assert "(9)" in pg.locator("#alto-exam .ex-sweep .ex-swb").inner_text() and pg.locator("#alto-exam .ex-swr.n").count() == 1
    new_claim(pg)
    row0 = pg.locator("#alto-exam .ex-swr").nth(0)
    row0.get_by_role("button", name="Yes: add a claim").click()                                          # drops a box + Open a new claim
    assert row0.locator("textarea").count() == 1 and row0.get_by_role("button", name="Open a new claim").count() == 1
    row0.locator("textarea").fill("Lena v. Jax for the foot")
    assert state(pg)["sw"] == {"2": "n", "0": "y"} and state(pg)["swt"] == {"0": "Lena v. Jax for the foot"}
    for i in (7, 9):                                                                                     # statutes, instructions: a box, no yes / no
        r = pg.locator("#alto-exam .ex-swr").nth(i)
        assert r.get_by_role("button").count() == 0 and r.locator("textarea").count() == 1
    pg.locator("#alto-exam .ex-swr").nth(7).locator("textarea").fill("Vehicle Code 21950")
    assert "(7)" in pg.locator("#alto-exam .ex-sweep .ex-swb").inner_text()
    pg.screenshot(path=str(SHOTS / "recs-p3.png"))
    pg.locator("#alto-exam .ex-swr").nth(0).get_by_role("button", name="Open a new claim").click()       # the New claim screen
    assert pg.locator("#alto-exam .ex-search").is_visible() and state(pg)["cur"] is None
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()")
    assert "(7)" in pg.locator("#alto-exam .ex-sweep .ex-swb").inner_text()                            # saved
    assert not errs, errs
    ctx.close()


# ── All claims board (Luke 2026-12-14): a read-only overview over the whole page, grouped like the tabs ────────────

def test_all_claims_board(webkit, page_a):
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg, "Lena", "Jax", fo="the foot", ev="the fall")
    new_claim(pg, "Dana", "Rex", fo="the arm", ev="the fall")
    btn = pg.locator("#alto-exam .ex-tabs .ex-allbtn")
    assert btn.count() == 1 and "ex-tab" not in (btn.get_attribute("class") or "").split()
    assert pg.locator("#alto-exam .ex-tab:not(.ex-new)").count() == 2                       # the toggle is not a tab
    pg.click("#alto-exam [data-gp=gp]")
    btn.click()
    board = pg.locator("#alto-exam-board")
    board.wait_for(state="visible")
    bb = board.bounding_box(); vp = pg.viewport_size
    assert bb["x"] <= 0 and bb["y"] <= 0 and bb["width"] >= vp["width"] - 1 and bb["height"] >= vp["height"] - 1   # covers the whole page
    assert state(pg).get("bd") == 1
    assert board.locator(".ex-bgh").count() == 2 and "1 claim" in board.locator(".ex-bgh").nth(0).inner_text()
    cards = board.locator(".ex-bc")
    assert cards.count() == 2
    t = cards.nth(0).inner_text() + cards.nth(1).inner_text()
    for w in ("Lena v. Jax", "Dana v. Rex", "for the foot", "for the arm", "event: the fall", "Open"):
        assert w in t, (w, t)
    assert cards.nth(0).locator(".el").count() >= 3 and cards.nth(0).locator(".vd").count() == 1   # element outcomes + the claim's conclusion
    pg.screenshot(path=str(SHOTS / "allclaims-panel.png"))
    pg.keyboard.press("Escape")
    assert not board.is_visible() and not state(pg).get("bd")
    btn.click(); board.wait_for(state="visible")
    cards.nth(1).click()
    assert not board.is_visible()
    assert "Rex" in pg.locator("#alto-exam .ex-tab[aria-selected=true]").inner_text()
    # full screen
    btn.click(); board.wait_for(state="visible")
    pg.keyboard.press("Escape")
    pg.click("#alto-exam .ex-fs"); pg.wait_for_function("document.documentElement.classList.contains('ex-full')")
    btn.click(); board.wait_for(state="visible")
    pg.screenshot(path=str(SHOTS / "allclaims-full.png"))
    assert not errs, errs
    ctx.close()


# ── Duplicate as another claim type (consider copy: true) ─────────────────────────────────────────────────────────

def _dup(d):
    cl = d["brief"]["exam"]["claims"]
    cl[0]["elements"] = ["gamma", "alpha"]
    cl[1]["elements"] = ["gamma", "delta"]
    cl[0]["consider"] = [{"id": "sl", "if": "Slight?", "name": "Slight", "why": "no.", "open": "slight", "copy": True},
                         {"id": "pl", "if": "Plain?", "name": "Plain", "why": "no.", "open": "slight"}]


@pytest.fixture(scope="module")
def page_dup(tmp_path_factory):
    return build_page(tmp_path_factory, "dup", _dup)


def test_copy_flag_shape():
    from alto.build import exam_mode
    bad = {"id": "x", "if": "i", "name": "n", "why": "w", "copy": True}
    with pytest.raises(Exception):
        exam_mode.check({"claims": [{"card": "a", "consider": [bad]}, {"card": "b"}]})
    exam_mode.check({"claims": [{"card": "a", "consider": [{**bad, "open": "b"}]}, {"card": "b"}]})


def test_duplicate_as_another_type_carries_only_identical_stages(webkit, page_dup):
    ctx, pg, errs = _open(webkit, page_dup)
    open_exam(pg)
    new_claim(pg)
    st = state(pg)["claims"][0]
    assert st["c"] == "poke"
    # answer both stages by writing the saved state through the page's own buttons
    pg.evaluate("""() => { const b = [...document.querySelectorAll('#alto-exam button')].filter(x => x.textContent.trim() === 'Met'); b.forEach(x => x.click()); }""")
    pg.wait_for_timeout(200)
    a = state(pg)["claims"][0]
    assert sorted(a["mo"]) == ["0", "1"], a
    pass  # open by default
    labels = [t.strip() for t in pg.locator("#alto-exam .ex-acr .ex-acbtn").all_inner_texts()]
    assert "Duplicate as Slight" in labels and "Open as a claim" in labels
    pg.locator("#alto-exam .ex-acr").nth(0).get_by_role("button", name="Duplicate as Slight").click()
    pg.wait_for_timeout(300)
    s = state(pg)
    a, b = s["claims"]
    assert s["cur"] == b["u"] and b["c"] == "slight"
    assert (b["p"], b["d"], b["fo"], b["ev"]) == ("Lena", "Jax", "the foot", "the fall")
    assert b["mo"] == {"0": "l"}, b                      # gamma (shared) came, alpha did not; delta is untouched
    assert b["rc"] == {"0": 1}                          # Causation turns on the specific defect: recheck
    assert "cn" not in b and "ac" not in b
    assert a["ac"]["sl"] == {"k": "o", "u": b["u"]}
    pg.locator("#alto-exam .ex-tab").first.click()
    assert "Opened as its own claim" in pg.locator("#alto-exam .ex-acl").inner_text()
    assert not errs, errs
    ctx.close()


def test_sweep_bar_autofill_and_also_open(webkit, page_a):
    """Luke 2026-12-14: a Sweep bar on every claim and on the board; names / for / events offered as you type; Also consider open by default."""
    ctx, pg, errs = _open(webkit, page_a)
    open_exam(pg)
    new_claim(pg, "Lena", "Jax", fo="the foot", ev="the fall")
    new_claim(pg, "Dana", "Rex", fo="the arm", ev="the fall")
    bar = pg.locator("#alto-exam .ex-body .ex-swbar")
    assert bar.count() == 1 and pg.locator("#alto-exam .ex-swl").is_hidden()
    bar.click()
    assert pg.locator("#alto-exam .ex-swl").is_visible()
    opts = pg.evaluate("""(() => { const r = {}; document.querySelectorAll('#alto-exam .ex-claim input[list]').forEach(i => {
        const d = document.getElementById(i.getAttribute('list')); r[i.getAttribute('aria-label')] = d ? [...d.options].map(o => o.value) : []; }); return r; })()""")
    assert "Lena" in opts.get("Plaintiff", []) and "Jax" in opts.get("Defendant", []) and "the foot" in opts.get("What this claim is for", []) and "the fall" in opts.get("Event", []), opts
    pg.click("#alto-exam .ex-tabs .ex-allbtn")
    assert pg.locator("#alto-exam-board .ex-swbar").count() == 1
    pg.locator("#alto-exam-board .ex-swbar").click()
    assert not pg.locator("#alto-exam-board").is_visible() and pg.locator("#alto-exam .ex-swl").is_visible()
    assert not errs, errs
    ctx.close()


def test_two_tabs_never_overwrite_each_other(webkit, page_a):
    """Luke 2026-12-14 ("I don't want … all of a sudden all my claims are gone"): the outline open in two tabs — each adopts the other's saves, so neither writes an old copy back."""
    ctx, pg, errs = _open(webkit, page_a)
    pg2 = ctx.new_page(); pg2.goto(page_a.as_uri()); pg2.wait_for_timeout(900)
    open_exam(pg); open_exam(pg2)
    new_claim(pg, "Ada", "Bo")
    pg2.wait_for_timeout(400)
    new_claim(pg2, "Cy", "Di")
    pg.wait_for_timeout(400)
    raw = pg.evaluate("Object.keys(localStorage).filter(k => /^alto-exam:[^:]*$/.test(k)).map(k => localStorage.getItem(k))[0]")
    assert raw.count('"p":"Ada"') == 1 and raw.count('"p":"Cy"') == 1, raw[:300]
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()"); pg.wait_for_selector("#alto-exam .ex-body")
    assert pg.locator("#alto-exam .ex-tab:not(.ex-new)").count() >= 2
    assert not errs, errs
    ctx.close()
