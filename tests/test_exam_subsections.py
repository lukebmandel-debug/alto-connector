"""Exam Mode's subsections (exam_subs.py): an element opens into its outline card's child concept cards, each Not relevant or Analyze with
its own text, its own cases and Restatements and its own Met / Not met; a gate (misfeasance / nonfeasance) shows the parts first. Sample text only."""
import copy
import os

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

BREACH = ["std", "hand", "custom", "ipsa", "per-se"]
DUTY = ["acts", "undertake", "special", "land"]
SHOTS = os.environ.get("SUBS_SHOTS", "/tmp/subs-shots-")
CLAIM = {"card": "neg", "title": "Negligence", "elements": ["duty", "breach"], "subsections": [
    {"element": "breach", "card": "breach-card", "cards": BREACH},
    {"element": "duty", "card": "duty-card", "gate": {"title": "Misfeasance or nonfeasance?", "options": [
        {"id": "mis", "label": "Misfeasance", "met": True},
        {"id": "non", "label": "Nonfeasance", "cards": ["acts", "undertake", "special", {"card": "land", "group": "Land track"}]}]}}]}


def payload(claim=CLAIM):
    d = T.payload()
    b = d["brief"]
    b["entities"] += [{"id": "duty", "name": "Duty", "summary": "Duty.", "sections": []}, {"id": "breach", "name": "Breach", "summary": "Breach.", "sections": []}]
    b["axes"][0]["values"] += [{"id": f"k{i}", "name": f"Case {i} v. Rest"} for i in range(1, 8)]
    b["exam"] = {"claims": [copy.deepcopy(claim)], "input": "text"}
    N = lambda i, title, parent="", chips=(), out=None, cases=(): T._strip({
        "id": i, "act": 0, "tag": "Outcome" if out else "Concept", "title": title, "desc": title + " text.", "parent": parent,
        "entity_ids": list(chips), "axis1_values": list(cases), "filters": {"out": out} if out else None})
    ns = [N("neg", "Negligence", "harms", ["duty", "breach"]), N("breach-card", "Breach", "neg", ["breach"]), N("duty-card", "Duty", "neg", ["duty"])]
    for n, i in enumerate(BREACH, 1):
        ns += [N(i, f"Way {i}", "breach-card", ["breach"], cases=[f"k{n}"]),
               N(i + "-y", "Liable: " + i, i, ["breach"], "yes", [f"k{n}"]), N(i + "-n", "Not Liable: " + i, i, ["breach"], "no")]
    for n, i in enumerate(DUTY, 1):
        ns += [N(i, f"Exception {i}", "duty-card", ["duty"], cases=[f"k{n}"]), N(i + "-y", "Liable: " + i, i, ["duty"], "yes")]
    d["nodes"] += ns
    return d


def table(claim=CLAIM):
    b, nodes = load_brief(payload(claim))[:2]
    validate_brief(b)
    return exam_mode.table(b, nodes)["claims"][0]


def test_parts_come_from_the_card_and_skip_outcomes():
    c = table()
    duty, breach = c["st"]
    assert [x["i"] for x in breach["sub"]] == BREACH and "sg" not in breach
    assert [x["i"] for x in duty["sub"]] == ["acts", "undertake", "special", "land"] and duty["sub"][3]["g"] == "Land track"
    assert duty["sg"]["o"][0] == {"i": "mis", "l": "Misfeasance", "m": 1, "c": []} and duty["sg"]["o"][1]["c"] == ["acts", "undertake", "special", "land"]
    d = copy.deepcopy(CLAIM)
    d["subsections"] = [{"element": "breach"}]                              # nothing named: the shallowest carrying card's concept children
    assert [x["i"] for x in table(d)["st"][1]["sub"]] == BREACH
    d["subsections"] = [{"element": "breach", "cards": ["ipsa", "std"]}]    # a list orders and limits
    assert [x["i"] for x in table(d)["st"][1]["sub"]] == ["ipsa", "std"]


def test_bad_shapes_and_unchanged_pages():
    for bad in ([], [{"element": "x", "gate": {"options": [{"id": "a", "label": "A"}]}}], [{"element": "x", "foo": 1}], [{"element": "x"}, {"element": "x"}],
                [{"element": "nope"}]):
        d = copy.deepcopy(CLAIM)
        d["subsections"] = bad
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [d]})
    plain = {k: v for k, v in CLAIM.items() if k != "subsections"}
    b, nodes, conns = load_brief(payload(plain))
    assert "sbEl" not in build_timeline(b, nodes, conns)[0]
    b, nodes, conns = load_brief(payload())
    assert "sbEl" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("subs") / "wrongs.html"
    b, nodes, conns = load_brief(payload())
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _start(webkit, page, **kw):
    ctx, pg, errs = T._open(webkit, page, **kw)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    return ctx, pg, errs


def _reopen(pg):
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-sbs")


def test_subsections_work_and_persist(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    br = pg.locator("#alto-exam .ex-sbs[data-sb='breach']")
    assert br.locator(".ex-sb").count() == 5 and br.locator(".ex-sb .ex-tx").count() == 0   # all collapsed until chosen
    for i in ("hand", "ipsa"):
        br.locator(f".ex-sb[data-sub='{i}'] button", has_text="Analyze").click()
    for i in ("std", "custom", "per-se"):
        br.locator(f".ex-sb[data-sub='{i}'] button", has_text="Not relevant").click()
    assert br.locator(".ex-sb.off").count() == 3 and br.locator(".ex-sb.open").count() == 2
    hand = br.locator(".ex-sb[data-sub='hand']")
    hand.locator(".ex-tx").fill("B < PL, so breach.")
    names = lambda r: r.evaluate("e => [...e.querySelectorAll('.ex-ccr .ex-chip')].map(c => c.textContent.replace(/\\u2713/g, '').trim())")
    assert names(hand) == ["Case 2 v. Rest"] and names(br.locator(".ex-sb[data-sub='ipsa']")) == ["Case 4 v. Rest"]   # only its own card's chips
    hand.locator(".ex-ck").first.click()
    hand.get_by_role("button", name="Met", exact=True).click()
    # the gate: nothing until answered; nonfeasance shows the exceptions and the land track; misfeasance marks duty Met
    du = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert du.locator(".ex-sb").count() == 0
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    du = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert du.locator(".ex-sb").count() == 4 and du.locator(".ex-sbgrp").text_content() == "Land track"
    assert pg.evaluate("window._altoExam.outline()").count("Duty — Open") == 1
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Misfeasance").click()
    du = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert du.locator(".ex-sb").count() == 0 and "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()            # back: the automatic Met goes with it
    assert "Duty — Open" in pg.evaluate("window._altoExam.outline()")
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts'] button", has_text="Analyze").click()
    pg.wait_for_timeout(300)
    out = pg.evaluate("window._altoExam.outline()")
    assert "B < PL, so breach." in out and "Way hand — Met" in out and "Way std — not relevant" in out and "Case 2 v. Rest" in out
    _reopen(pg)                                                                # survives a reload
    br = pg.locator("#alto-exam .ex-sbs[data-sb='breach']")
    assert br.locator(".ex-sb[data-sub='hand'] .ex-tx").input_value() == "B < PL, so breach."
    assert br.locator(".ex-sb.off").count() == 3 and br.locator(".ex-sb[data-sub='hand'] .ex-ck.on").count() == 1
    assert pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb").count() == 4
    pg.evaluate("localStorage.clear()")                                         # and comes back from the IndexedDB copy
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert pg.locator("#alto-exam .ex-sbs[data-sb='breach'] .ex-sb[data-sub='hand'] .ex-tx").input_value() == "B < PL, so breach."
    assert not errs, errs
    ctx.close()


# ---- a balance inside a part (Luke 2026-12-11: "keep balancing tests within the element") ----
def _bal(**kw):
    return {"title": "Invitee or licensee?", "left": {"label": "Invitee"}, "right": {"label": "Licensee"}, "sets": "part",
            "factors": [{"text": "Business purpose", "left": "For the owner's business", "right": "Social only"}, "Invited in", "Area open to the public"], **kw}


def _with_balance(sets="part"):
    d = copy.deepcopy(CLAIM)
    non = d["subsections"][1]["gate"]["options"][1]
    non["cards"][0] = {"card": "acts", "balance": _bal(**({} if sets else {"sets": None}))}
    if not sets:
        del non["cards"][0]["balance"]["sets"]
    return d


def test_part_balance_shapes():
    c = table(_with_balance())
    acts = next(x for x in c["st"][0]["sub"] if x["i"] == "acts")
    assert acts["bl"]["i"] == "duty/acts" and acts["bl"]["sb"] == 1 and acts["bl"]["ps"] == 1 and "bl" not in c["st"][0]["sub"][1]
    assert acts["bl"]["a"]["Business purpose"][:2] == ["For the owner's business", "Social only"]
    assert "ps" not in next(x for x in table(_with_balance(None))["st"][0]["sub"] if x["i"] == "acts")["bl"]
    for bad in ({"card": "acts", "balance": {"left": {"label": "a"}}}, {"card": "acts", "balance": _bal(sets="claim")},
                {"card": "acts", "bal": 1}, {"card": "acts", "balance": _bal(factors=[])}):
        d = copy.deepcopy(CLAIM)
        d["subsections"][1]["gate"]["options"][1]["cards"][0] = bad
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [d]})
    from alto.build.exam_subs import card_ids
    d = _with_balance()
    d["subsections"][1]["gate"]["options"][1]["cards"][0]["balance"]["left"]["card"] = "std"
    assert "std" in card_ids(d) and "acts" in card_ids(d)


@pytest.fixture(scope="module")
def bpage(tmp_path_factory):
    f = tmp_path_factory.mktemp("subsbal") / "wrongs.html"
    b, nodes, conns = load_brief(payload(_with_balance()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_part_balance_in_the_page(webkit, bpage):
    ctx, pg, errs = _start(webkit, bpage)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = lambda: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts']")
    assert part().locator(".ex-bal").count() == 0                       # not until Analyze
    part().locator("button", has_text="Analyze").click()
    bal = part().locator(".ex-bal")
    assert bal.count() == 1 and bal.get_attribute("data-bal") == "duty/acts" and pg.locator("#alto-exam .ex-bal").count() == 1
    order = part().evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-bal") < order.index("ex-ec")                 # above Met / Not met
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='undertake'] button", has_text="Analyze").click()
    assert pg.locator("#alto-exam .ex-bal").count() == 1                # a part without a balance has none
    for i in (0, 1):
        part().locator(".ex-fac").nth(i).locator(".ex-segb.s-l").click()
    assert "For the owner" in part().locator(".ex-fac").nth(0).locator(".ex-segb.s-l").text_content()
    assert part().locator(".ex-side-l.win").count() == 1
    assert part().get_by_role("button", name="Met", exact=True).get_attribute("aria-pressed") == "true"   # sets: part, left = Met
    assert "Set by the balancing test" in part().locator(".ex-setby").text_content()
    part().evaluate("e => e.scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOTS + "1-duty-option-part-balance.png", full_page=False)
    out = pg.evaluate("window._altoExam.outline()")
    assert "Invitee or licensee?: Invitee vs. Licensee" in out and "Exception acts — Met" in out and "Business purpose" in out
    part().get_by_role("button", name="Not met", exact=True).click()   # the reader's own answer wins
    assert "tap Open to follow it" in part().locator(".ex-setby").text_content()
    part().get_by_role("button", name="Open", exact=True).click()
    assert part().get_by_role("button", name="Met", exact=True).get_attribute("aria-pressed") == "true"
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts'] .ex-side-l.win").count() == 1
    pg.evaluate("localStorage.clear()")                                 # and the IndexedDB copy
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts'] .ex-side-l.win").count() == 1
    part().locator("button", has_text="Not relevant").click()          # hidden while Not relevant, work kept
    assert part().locator(".ex-bal").count() == 0 and "Invitee or licensee" not in pg.evaluate("window._altoExam.outline()")
    part().evaluate("e => e.scrollIntoView({block: 'center'})")
    pg.screenshot(path=SHOTS + "2-part-not-relevant.png", full_page=False)
    part().locator("button", has_text="Analyze").click()
    assert part().locator(".ex-side-l.win").count() == 1
    assert not errs, errs
    ctx.close()


def test_part_balance_phone(webkit, bpage):
    ctx, pg, errs = T._open(webkit, bpage, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='acts'] button", has_text="Analyze").click()
    pg.locator("#alto-exam .ex-sb[data-sub='acts'] .ex-fac").nth(0).locator(".ex-segb.s-r").click()
    pg.locator("#alto-exam .ex-sb[data-sub='acts'] .ex-bal").scroll_into_view_if_needed()
    pg.screenshot(path=SHOTS + "3-phone.png", full_page=False)
    assert pg.locator("#alto-exam .ex-sb[data-sub='acts'] .ex-side-r.win").count() == 1 and pg.locator("#alto-exam .ex-sb[data-sub='acts'] .ex-bal").count() == 1
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()
