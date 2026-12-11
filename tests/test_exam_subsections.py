"""Exam Mode's subsections (exam_subs.py): an element opens into its outline card's child concept cards, each Not relevant or Analyze with
its own text, its own cases and Restatements and its own Met / Not met; a gate (misfeasance / nonfeasance) shows the parts first. Sample text only."""
import copy

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

BREACH = ["std", "hand", "custom", "ipsa", "per-se"]
DUTY = ["acts", "undertake", "special", "land"]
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
    du.locator(".ex-sbg button", has_text="Nonfeasance").click()
    du = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert du.locator(".ex-sb").count() == 4 and du.locator(".ex-sbgrp").text_content() == "Land track"
    assert pg.evaluate("window._altoExam.outline()").count("Duty — Open") == 1
    du.locator(".ex-sbg button", has_text="Misfeasance").click()
    du = pg.locator("#alto-exam .ex-sbs[data-sb='duty']")
    assert du.locator(".ex-sb").count() == 0 and "Duty — Met" in pg.evaluate("window._altoExam.outline()")
    du.locator(".ex-sbg button", has_text="Nonfeasance").click()            # back: the automatic Met goes with it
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
