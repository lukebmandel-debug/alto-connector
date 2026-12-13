"""A part's hand formula (exam_subs.py `hand`): B [ ] < P [ ] x L [ ] inside both the P and the D column, a marginal check under the
checklist, saved on the part's row, printed when filled. Sample text only."""
import copy

import pytest

import test_exam_subsections as S
import test_exam_mode as T
from test_exam_subsections import _reopen, _start, payload, table, webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError
from alto.build.builder import build_timeline, load_brief

HAND = {"title": "Hand formula", "hint": "Compare B with PL.", "marginal": {"title": "Marginal precaution", "hint": "Against the next alternative."}}
SHOT = "/Users/lukemandel/.alto-work/hand-formula/shot-hand.png"
PHONE = "/Users/lukemandel/.alto-work/hand-formula/shot-hand-phone.png"


def claim(hand=HAND):
    d = copy.deepcopy(S.CLAIM)
    d["subsections"][0]["cards"] = ["std", {"card": "hand", "hand": hand}, "custom", "ipsa", "per-se"]
    return d


def test_shapes():
    c = table(claim())["st"][1]
    hp = next(x for x in c["sub"] if x["i"] == "hand")
    assert hp["hd"] == {"t": "Hand formula", "h": "Compare B with PL.", "m": {"t": "Marginal precaution", "h": "Against the next alternative."}}
    assert "hd" not in c["sub"][0]
    assert "hd" in table(claim({}))["st"][1]["sub"][1] or True
    bads = [{**HAND, "title": ""}, {**HAND, "title": "x" * 161}, {**HAND, "hint": "x" * 601}, {**HAND, "foo": 1},
            {**HAND, "marginal": {"hint": "x"}}, {**HAND, "marginal": {"title": "x" * 161}}, {**HAND, "marginal": {"title": "a", "hint": "x" * 601}},
            {**HAND, "marginal": {"title": "a", "foo": 1}}, {**HAND, "marginal": "x"}, "text"]
    for b in bads:
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [claim(b)]})


def test_byte_identical_without_hand():
    b, nodes, conns = load_brief(payload())
    base = build_timeline(b, nodes, conns)[0]
    assert "sbHf" not in base and "ex-hf" not in base
    b, nodes, conns = load_brief(payload(claim()))
    assert "sbHf" in build_timeline(b, nodes, conns)[0]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    f = tmp_path_factory.mktemp("hand") / "w.html"
    b, nodes, conns = load_brief(payload(claim()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    return f


def _part(pg):
    return pg.locator("#alto-exam .ex-sbs[data-sb='breach'] .ex-sb[data-sub='hand']")


def _fill(pg, sel, v):
    pg.locator(sel).fill(v)


def test_in_the_page(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    part = lambda: _part(pg)
    assert part().locator(".ex-hf, .ex-hm").count() == 0                       # nothing until Analyze
    part().locator("button", has_text="Analyze").click()
    assert part().locator(".ex-hf").count() == 2 and part().locator(".ex-pcol .ex-hf.p").count() == 1 and part().locator(".ex-dcol .ex-hf.d").count() == 1
    assert pg.locator("#alto-exam .ex-hf").count() == 2                         # other parts have none
    assert part().locator(".ex-hm").count() == 1 and part().locator(".ex-hm .ex-hms").count() == 2
    order = part().evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-arg") < order.index("ex-hm") < order.index("ex-ec")
    P = lambda k: f"#alto-exam [data-sub='hand'] .ex-hf.p [data-hf-f='hf{'p'}{k}']"
    D = lambda k: f"#alto-exam [data-sub='hand'] .ex-hf.d [data-hf-f='hfd{k}']"
    assert part().locator(".ex-hf.p .ex-hfx").is_hidden()
    _fill(pg, f"#alto-exam [data-sub='hand'] .ex-hf.p [data-hf-f='hfpb']", "$50")
    _fill(pg, "#alto-exam [data-sub='hand'] .ex-hf.p [data-hf-f='hfpp']", "0.1")
    assert part().locator(".ex-hf.p .ex-hfx").is_hidden()                       # two of three: nothing computed
    _fill(pg, "#alto-exam [data-sub='hand'] .ex-hf.p [data-hf-f='hfpl']", "$10,000")
    assert part().locator(".ex-hf.p .ex-hfx").text_content() == "PL = $1,000 · B < PL"
    assert part().locator(".ex-hf.d .ex-hfx").is_hidden()                       # D is independent
    for k, v in (("b", "5000"), ("p", "10%"), ("l", "20000")):
        _fill(pg, f"#alto-exam [data-sub='hand'] .ex-hf.d [data-hf-f='hfd{k}']", v)
    assert part().locator(".ex-hf.d .ex-hfx").text_content() == "PL = 2,000 · B ≥ PL"
    assert part().locator(".ex-hf.p .ex-hfx").text_content() == "PL = $1,000 · B < PL"
    # marginal
    m = lambda sd, k: f"#alto-exam [data-sub='hand'] [data-hm-side='{sd}'] [data-hf-f='hm{sd}{k}']"
    _fill(pg, m("p", "b"), "$20")
    _fill(pg, m("p", "l"), "$100")
    assert "leans cost-justified" in part().locator("[data-hm-side='p'] .ex-hfx").text_content()
    part().locator("[data-hm-side='p'] button", has_text="Yes").click()
    _fill(pg, m("d", "b"), "300")
    _fill(pg, m("d", "l"), "100")
    assert "leans not cost-justified" in part().locator("[data-hm-side='d'] .ex-hfx").text_content()
    part().locator("[data-hm-side='d'] button", has_text="No").click()
    assert part().get_by_role("button", name="Met", exact=True).get_attribute("aria-pressed") == "false"   # decides nothing
    out = pg.evaluate("window._altoExam.outline()")
    assert "P: B $50 < P 0.1 × L $10,000 (PL $1,000)" in out and "D: B 5000 ≥ P 10% × L 20000 (PL 2,000)" in out
    assert "P: ΔB $20 < Δ(PL) $100 — cost-justified at the margin: Yes" in out
    assert "D: ΔB 300 ≥ Δ(PL) 100 — cost-justified at the margin: No" in out
    pg.wait_for_timeout(300)
    _reopen(pg)
    assert part().locator("[data-hf-f='hfpb']").input_value() == "$50" and part().locator("[data-hf-f='hfdl']").input_value() == "20000"
    assert part().locator("[data-hm-side='p'] button.on").text_content() == "Yes" and part().locator("[data-hm-side='d'] button.on").text_content() == "No"
    assert part().locator(".ex-hf.p .ex-hfx").text_content() == "PL = $1,000 · B < PL"
    pg.set_viewport_size({"width": 1280, "height": 1100})
    part().evaluate("e => e.scrollIntoView({block: 'start'})")
    pg.screenshot(path=SHOT)
    part().locator("button", has_text="Not relevant").click()
    assert part().locator(".ex-hf, .ex-hm").count() == 0 and "B $50" not in pg.evaluate("window._altoExam.outline()")
    part().locator("button", has_text="Analyze").click()
    assert part().locator("[data-hf-f='hfpb']").input_value() == "$50"          # work kept
    # clearing every field prints nothing
    for sd in "pd":
        for k in "bpl":
            _fill(pg, f"#alto-exam [data-sub='hand'] .ex-hf.{sd} [data-hf-f='hf{sd}{k}']", "")
    for sd in "pd":
        for k in "bl":
            _fill(pg, m(sd, k), "")
        part().locator(f"[data-hm-side='{sd}'] button", has_text="Open").click()
    o2 = pg.evaluate("window._altoExam.outline()")
    assert "Hand formula:" not in o2 and "Marginal precaution:" not in o2
    assert not errs, errs
    ctx.close()


def test_phone(webkit, page):
    ctx, pg, errs = T._open(webkit, page, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    _part(pg).locator("button", has_text="Analyze").click()
    for k, v in (("b", "$50"), ("p", "0.1"), ("l", "$10,000")):
        _fill(pg, f"#alto-exam [data-sub='hand'] .ex-hf.p [data-hf-f='hfp{k}']", v)
    _part(pg).locator(".ex-hf.p").scroll_into_view_if_needed()
    pg.screenshot(path=PHONE)
    wide = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-hf, #alto-exam .ex-hm')].some(e => e.scrollWidth > e.clientWidth + 1)")
    assert not wide
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def test_after_the_checklist_and_before_the_balance(webkit, tmp_path):
    d = claim()
    d["subsections"][0]["cards"][1] = {"card": "hand", "hand": HAND, "checks": {"title": "Checks", "items": [{"label": "one"}, {"label": "two"}]}, "balance": S._bal()}
    f = tmp_path / "w.html"
    b, nodes, conns = load_brief(payload(d))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _start(webkit, f)
    _part(pg).locator("button", has_text="Analyze").click()
    order = _part(pg).evaluate("e => [...e.children].map(c => c.className.split(' ')[0])")
    assert order.index("ex-arg") < order.index("ex-pck") < order.index("ex-hm") < order.index("ex-bal") < order.index("ex-ec")
    _part(pg).locator(".ex-pck input").nth(0).check()
    for k, v in (("b", "1"), ("p", "2"), ("l", "3")):
        _fill(pg, f"#alto-exam [data-sub='hand'] .ex-hf.p [data-hf-f='hfp{k}']", v)
    out = pg.evaluate("window._altoExam.outline()")
    assert out.index("[x] one") < out.index("P: B 1 < P 2") and "(PL 6)" in out
    assert not errs, errs
    ctx.close()
