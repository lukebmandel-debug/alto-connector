"""A part's own checklist (exam_subs.py `checks`): shown only while the part is set to Analyze, ticks saved on the part's row,
printed under the part. Sample text only."""
import copy

import pytest

import test_exam_subsections as S
from test_exam_subsections import _reopen, _start, payload, table, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

CHECKS = {"title": "Narrow duty: all three?", "hint": "Only in this relationship.", "chips": ["k1"],
          "items": [{"label": "Open to the public"}, {"label": "Asked only to permit a phone", "chips": ["k2"]}, {"label": "Imminent threat communicated"}]}


def claim(checks=CHECKS, bal=False):
    d = copy.deepcopy(S.CLAIM)
    it = {"card": "special", "checks": checks}
    if bal:
        it["balance"] = S._bal()
    d["subsections"][1]["gate"]["options"][1]["cards"][2] = it
    return d


def test_shapes():
    c = table(claim())["st"][0]
    sp = next(x for x in c["sub"] if x["i"] == "special")
    assert sp["ks"]["t"] == CHECKS["title"] and [i["l"] for i in sp["ks"]["i"]] == [i["label"] for i in CHECKS["items"]] and sp["ks"]["c"] == ["k1"]
    assert "ks" not in c["sub"][0]
    bads = [{**CHECKS, "items": []}, {**CHECKS, "items": [{"label": "x"}] * 2}, {**CHECKS, "items": [{"label": "x"}] * 13},
            {**CHECKS, "title": ""}, {**CHECKS, "title": "x" * 161}, {**CHECKS, "hint": "x" * 601}, {**CHECKS, "foo": 1},
            {**CHECKS, "items": [{"label": "x" * 401}]}, {**CHECKS, "items": [{"label": "a", "foo": 1}]}, {**CHECKS, "chips": "k1"},
            {"items": [{"label": "a"}]}, "text"]
    for b in bads:
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(b)]})


def test_byte_identical_without_checks():
    plain = payload()
    b, nodes, conns = load_brief(plain)
    base = build_timeline(b, nodes, conns)[0]
    assert "sbCk" not in base and "ex-pck" not in base
    b, nodes, conns = load_brief(payload(claim()))
    assert "sbCk" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("pck") / "w.html"
    b, nodes, conns = load_brief(payload(claim(bal=True)))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = lambda: pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='special']")
    assert part().locator(".ex-pck").count() == 0                     # nothing until Analyze
    part().locator("button", has_text="Analyze").click()
    assert part().locator(".ex-pck li").count() == 3 and "Narrow duty" in part().locator(".ex-pck .ex-sh").text_content()
    order = part().evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-pck") < order.index("ex-bal") < order.index("ex-ec")
    assert pg.locator("#alto-exam .ex-pck").count() == 1               # other parts have none
    part().locator(".ex-pck input").nth(1).check()
    assert part().locator(".ex-pck li.on").count() == 1
    assert part().get_by_role("button", name="Met", exact=True).get_attribute("aria-pressed") == "false"   # decides nothing
    out = pg.evaluate("window._altoExam.outline()")
    assert "[x] Asked only to permit a phone" in out and "Open to the public" not in out
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert part().locator(".ex-pck input").nth(1).is_checked() and not part().locator(".ex-pck input").nth(0).is_checked()
    part().evaluate("e => e.scrollIntoView({block: 'start'})")
    pg.screenshot(path="/Users/lukemandel/.alto-work/part-checks/shot-part-checks.png")
    part().locator("button", has_text="Not relevant").click()
    assert part().locator(".ex-pck").count() == 0 and "Asked only to permit" not in pg.evaluate("window._altoExam.outline()")
    part().locator("button", has_text="Analyze").click()
    assert part().locator(".ex-pck input").nth(1).is_checked()         # work kept
    assert not errs, errs
    ctx.close()


# ---- a LIST of balances, and one card in two gate options with different contents (Board 2026-12-13) ----
def _b(title, a="Factor one", b="Factor two"):
    return {"title": title, "left": {"label": title + " L"}, "right": {"label": title + " R"}, "factors": [a, b]}


def two(mis=None, non=None):
    d = copy.deepcopy(S.CLAIM)
    o = d["subsections"][1]["gate"]["options"]
    o[0]["cards"] = [mis or "acts"]
    o[1]["cards"] = [non or {"card": "acts", "group": "Narrow duty", "checks": CHECKS, "balance": [_b("Soldano or Stangle", "Emergency", "Relationship"), _b("Second test")]}, "undertake"]
    return d


def test_list_and_two_options_shapes():
    c = table(two())["st"][0]
    acts = next(x for x in c["sub"] if x["i"] == "acts")
    assert acts["bl"]["i"] == "duty/acts" and acts["bm"][0]["i"] == "duty/acts#1" and acts["bm"][0]["rw"] == "acts#1" and acts["ks"]["t"] == CHECKS["title"]
    assert "v" not in c["sg"]["o"][1] and c["sg"]["o"][0]["v"] == {"acts": {}}       # mis shows the plain card: its own (empty) version
    for bad in ([], [_b("a")] * 4, [_b("a"), "x"], [{"left": {"label": "a"}}]):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [two(non={"card": "acts", "balance": bad})]})
    one = table(two(non={"card": "acts", "balance": _b("Solo")}))["st"][0]                 # a single object: as before, no list data
    a1 = next(x for x in one["sub"] if x["i"] == "acts")
    assert a1["bl"]["i"] == "duty/acts" and "bm" not in a1 and "rw" not in a1["bl"]
    both = table(two(mis={"card": "acts", "balance": _b("Other")}))["st"][0]               # different balances per option, saved in their own rows
    assert both["sg"]["o"][1]["v"]["acts"]["bl"]["rw"] == "acts~non" and both["sub"][0]["bl"]["i"] == "duty/acts"


@pytest.fixture(scope="module")
def mpage(tmp_path_factory):
    f = tmp_path_factory.mktemp("pckm") / "w.html"
    b, nodes, conns = load_brief(payload(two()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def test_list_and_two_options_in_the_page(webkit, mpage):
    ctx, pg, errs = _start(webkit, mpage)
    sbs = "#alto-exam .ex-sbs[data-sb='duty']"
    part = lambda: pg.locator(sbs + " .ex-sb[data-sub='acts']")
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']" + " .ex-sbg button", has_text="Misfeasance").click()
    part().locator("button", has_text="Analyze").click()                # misfeasance lists the plain part: no checks, no balances
    assert part().locator(".ex-pck").count() == 0 and part().locator(".ex-bal").count() == 0
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']" + " .ex-sbg button", has_text="Nonfeasance").click()           # the part is already on Analyze: its row is shared
    assert part().locator(".ex-pck").count() == 1 and part().locator(".ex-bal").count() == 2
    order = part().evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-pck") < order.index("ex-bal") < order.index("ex-ec")
    assert [x for x in part().locator(".ex-bal").evaluate_all("e => e.map(x => x.getAttribute('data-bal'))")] == ["duty/acts", "duty/acts#1"]
    for n in (0, 1):                                                   # each balance keeps its own work
        part().locator(".ex-bal").nth(n).locator(".ex-fac").nth(0).locator(".ex-segb.s-l").click()
    part().locator(".ex-bal").nth(1).locator(".ex-fac").nth(1).locator(".ex-segb.s-r").click()
    out = pg.evaluate("window._altoExam.outline()")
    assert "Soldano or Stangle" in out and "Second test" in out
    pg.wait_for_timeout(300)
    _reopen(pg)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']" + " .ex-sbg button", has_text="Nonfeasance").click() if part().count() == 0 else None
    assert pg.evaluate("window._altoExam.outline()") == out
    assert not errs, errs
    ctx.close()


def test_two_options_each_its_own(webkit, tmp_path):
    d = two(mis={"card": "acts", "balance": _b("Mis only")})
    f = tmp_path / "w.html"
    b, nodes, conns = load_brief(payload(d))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _start(webkit, f)
    sbs = "#alto-exam .ex-sbs[data-sb='duty']"
    part = lambda: pg.locator(sbs + " .ex-sb[data-sub='acts']")
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']" + " .ex-sbg button", has_text="Nonfeasance").click()
    part().locator("button", has_text="Analyze").click()
    assert part().locator(".ex-bal").count() == 2 and part().locator(".ex-pck").count() == 1
    assert part().locator(".ex-bal").evaluate_all("e => e.map(x => x.getAttribute('data-bal'))") == ["duty/acts~non", "duty/acts~non#1"]
    part().locator(".ex-bal").nth(0).locator(".ex-fac").nth(0).locator(".ex-segb.s-l").click()
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']" + " .ex-sbg button", has_text="Misfeasance").click()           # met: no parts; reopen non
    assert part().locator(".ex-bal").count() == 1 and part().locator(".ex-bal").get_attribute("data-bal") == "duty/acts" and part().locator(".ex-pck").count() == 0
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty']" + " .ex-sbg button", has_text="Nonfeasance").click()
    assert part().locator(".ex-bal").count() == 2
    assert not errs, errs
    ctx.close()


def test_claim_balance_with_part_balances_builds():
    d = two()
    d["balances"] = [{"id": "claim-level", "at": "start", **_b("Claim level")}]
    b, nodes, conns = load_brief(payload(d))
    assert "sbCk" in build_timeline(b, nodes, conns)[0]


# ---- a part's own heading (item `title`, 2026-12-13) ----
def titled(title="Narrow duty (renamed)"):
    d = claim()
    d["subsections"][1]["gate"]["options"][1]["cards"][2]["title"] = title
    return d


def test_part_title_shapes_and_identity():
    for bad_t in ("", "  ", 5, "x" * 161):
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [titled(bad_t)]})
    b, nodes, conns = load_brief(payload(titled()))
    html = build_timeline(b, nodes, conns)[0]
    assert "Narrow duty (renamed)" in html
    b, nodes, conns = load_brief(payload(claim()))
    assert "Narrow duty (renamed)" not in build_timeline(b, nodes, conns)[0]


def test_part_title_in_the_page(webkit, tmp_path):
    f = tmp_path / "w.html"
    b, nodes, conns = load_brief(payload(titled()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _start(webkit, f)
    pg.locator("#alto-exam .ex-sbtop[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='special']")
    assert "Narrow duty (renamed)" in part.locator(".ex-sbt").text_content()
    part.locator("button", has_text="Analyze").click()
    part.locator(".ex-pck input").nth(1).check()                     # saved work is keyed by the card, not the heading
    out = pg.evaluate("window._altoExam.outline()")
    assert "Narrow duty (renamed)" in out and "[x] Asked only to permit a phone" in out
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert part.locator(".ex-pck input").nth(1).is_checked()
    assert not errs, errs
    ctx.close()
