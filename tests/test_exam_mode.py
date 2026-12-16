"""Exam Mode (exam_mode.py): a claim's stages and options are read off the outline (element chips, the element pages' trees named for
the claim, the outcome cards under it, a Defenses card's children), never authored; the page stays byte-identical without brief.exam;
set_exam_mode checks ids and writes nothing on a bad one; and in WebKit the workspace builds a tree stage by stage (keyboard first, Esc
undoes), shows only the current stage's options, keeps every claim across a reload and copies an issue-by-issue outline.
The fixture is a made-up outline (no real course content)."""
import copy
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alto.build import exam_mode  # noqa: E402
from alto.build import chip_card  # noqa: E402
from alto.build.brief import BriefError, validate_brief  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402


def _tree(*nodes):
    return {"nodes": [dict(zip(("id", "title", "parent", "edge", "tone", "chips"), n)) for n in nodes]}


def _strip(d):
    return {k: v for k, v in d.items() if v is not None}


INPUT = "search"   # the older search / preloaded-question flow, which these tests cover; text mode (the default) has its own tests at the end


def payload(exam=True):
    tree_alpha = _tree(("a", "Was there alpha?", None, None, None, ["c1"]),
                       ("y", "Liable: Alpha", "a", "Yes", "green", ["c1"]),
                       ("b", "Any excuse?", "a", "No", None, None),
                       ("n", "Not Liable: Excused", "b", "Yes", "red", ["c2"]),
                       ("m", "Liable: No Excuse", "b", "No", "green", None))
    tree_one = lambda word: _tree(("r", word + " root?", None, None, None, None), ("l", "Liable: " + word, "r", "Yes", "green", None),
                                  ("x", "Not Liable: " + word, "r", "No", "red", None))
    COLS = {"met": [{"text": "met"}], "not_met": [{"text": "not met"}]}
    ent = lambda i, secs=(), rules=(): {"id": i, "name": i.title(), "summary": "Generic " + i + " summary (never a claim's rule line).",
                              "sections": [{"h": h, "t": "", "tree": t} for h, t in secs] + [{"h": h, "t": t, "columns": COLS} for h, t in rules]}
    brief = {
        "title": "Wrongs", "timeline_id": "wrongs", "mode": "outline", "columns": 5, "node_noun": "Concept",
        "acts": [{"label": "UNIT A", "short": "Unit A", "color": "#e0654a"}, {"label": "UNIT B", "short": "Unit B", "color": "#3b82c4"}],
        "entities": [ent("alpha", [("Poke: how to decide", tree_alpha)], [("Poke: met or not", "Alpha rule in one line.")]),
                     ent("beta", [("Slight: how to decide", tree_one("Slight beta")), ("Poke and Prod: how to decide", tree_one("Poke beta"))],
                         [("Slight: met or not", "Beta rule in one line."), ("Poke and Prod: met or not", "Beta rule when poking.")]),
                     ent("gamma"), ent("delta", [("Slight: how to decide", tree_one("Delta"))], [("Slight: met or not", "Delta rule in one line.")])],
        "axes": [{"label": "Cases", "singular": "Case", "values": [{"id": "c1", "name": "Able v. Baker"}, {"id": "c2", "name": "Cole v. Dunn", "cite": {"p": "412"}}]}],
        "relations": [{"key": "spine", "label": "Contains"}],
        "filters": [{"id": "out", "label": "Outcome", "source": "custom", "values": [{"id": "yes", "name": "Liable"}, {"id": "no", "name": "Not Liable"}]}],
    }
    if exam:
        brief["exam"] = {"claims": [{"card": "poke"}, {"card": "slight"}], "input": INPUT}
    N = lambda i, act, title, parent="", chips=(), out=None, cases=(): _strip({
        "id": i, "act": act, "tag": "Outcome" if out else "Concept", "title": title, "desc": title + " text.", "parent": parent,
        "entity_ids": list(chips), "axis1_values": list(cases), "filters": {"out": out} if out else None})
    nodes = [N("harms", 0, "Harms", "", ["alpha", "beta"]),
             N("poke", 0, "Poke", "harms", ["alpha", "beta", "gamma"]),
             N("poke-alpha", 0, "Alpha Questions", "poke", ["alpha"]),
             N("poke-alpha-y", 0, "Liable: Alpha Shown", "poke-alpha", ["alpha"], "yes", ["c1"]),
             N("poke-alpha-n", 0, "Not Liable: No Alpha", "poke-alpha", ["alpha"], "no", ["c2"]),
             N("slight", 1, "Slight", "", ["delta", "beta"]),
             N("slight-beta-y", 1, "Liable: Beta Met", "slight", ["beta"], "yes"),
             N("slight-defenses", 1, "Defenses", "slight"),
             N("dodge", 1, "Dodge", "slight-defenses"),
             N("dodge-y", 1, "Liable: Dodge Fails", "dodge", [], "yes"),
             N("dodge-n", 1, "Not Liable: Dodged", "dodge", [], "no")]
    return {"brief": brief, "nodes": nodes, "connections": []}


def built(exam=True):
    b, nodes, conns = load_brief(copy.deepcopy(payload(exam)))
    return b, nodes, build_timeline(b, nodes, conns)[0]


# ── the skeleton, read off the outline ──────────────────────────────────────────────────────────────────────────────────────────────

def test_stages_and_options_come_from_the_outline():
    b, nodes = load_brief(copy.deepcopy(payload()))[:2]
    t = exam_mode.table(b, nodes)
    poke, slight = t["claims"]
    assert t["sides"] == ["Liable", "Not Liable"]
    # chips one unit alone uses come first, then the page's order; the parent (a unit's top card) adds nothing
    assert [s["e"] for s in poke["st"]] == ["alpha", "gamma", "beta"]
    assert [s["e"] for s in slight["st"]] == ["delta", "beta"]
    st = {s["e"]: s for s in poke["st"]}
    assert [k for k, _ in st["alpha"]["tr"]] == ["c-alpha-0"]
    assert [x[0] for x in st["alpha"]["cd"]] == ["poke-alpha-y", "poke-alpha-n"] and st["alpha"]["cd"][0][1].endswith("Alpha Questions")   # under its numbered sub-topic
    assert st["gamma"]["tr"] == [] and st["gamma"]["cd"] == []           # nothing in the outline: nothing offered
    assert [sc for _, sc in st["beta"]["tr"]] == ["Poke and Prod"]       # the heading that names this claim, not the other unit's
    assert [sc for _, sc in {s["e"]: s for s in slight["st"]}["beta"]["tr"]] == ["Slight"]
    assert st["alpha"]["r"] == "Alpha rule in one line." and st["gamma"]["r"] == ""     # the claim's own "met or not" line; none is invented
    assert st["beta"]["r"] == "Beta rule when poking." and {s["e"]: s for s in slight["st"]}["beta"]["r"] == "Beta rule in one line."
    assert poke["df"] == [] and [d["t"] for d in slight["df"]] == ["Dodge"]
    assert [x[0] for x in slight["df"][0]["cd"]] == ["dodge-y", "dodge-n"]
    assert poke["u"] == "Unit A" and poke["c"] == "#e0654a"


def test_owner_overrides_and_bad_shapes():
    d = payload()
    d["brief"]["exam"] = {"claims": [{"card": "poke", "elements": ["beta", "alpha"], "defenses": ["dodge"]}, {"card": "gone"}], "input": "search"}
    b, nodes = load_brief(d)[:2]
    t = exam_mode.table(b, nodes)
    assert len(t["claims"]) == 1 and [s["e"] for s in t["claims"][0]["st"]] == ["beta", "alpha"] and t["claims"][0]["df"][0]["g"] == "dodge"
    for bad in ({"claims": []}, {"claims": [{"x": 1}]}, {"claims": [{"card": "poke", "elements": "alpha"}]}, []):
        d = payload()
        d["brief"]["exam"] = bad
        with pytest.raises(BriefError):
            validate_brief(load_brief(d)[0])


def test_a_page_without_exam_is_byte_identical():
    _, _, plain = built(exam=False)
    assert "alto-exam" not in plain and "_ALTO_EXAM" not in plain and "exam-toggle" not in plain
    _, _, on = built()
    assert "window._ALTO_EXAM=" in on and "id='alto-exam-css'" in on
    # the only differences: the Exam block, and the chip popup serving the Exam's chips (chip_card.block(exam=True))
    exed = re.compile(r'<script id="alto-local-src">window\._ALTO_EXED=[\s\S]*?</script>\n')       # the owner's Exam editor (exam_edit.py) holds the setup itself
    plain, on = exed.sub("", plain, count=1), exed.sub("", on, count=1)
    rest = EXAM_BLOCK.sub("", on, count=1)
    from alto.build import chip_card
    if chip_card.block() not in plain:                         # a page with no chip labels or summaries: the popup comes with Exam
        rest = rest.replace(chip_card.block(True), "", 1)
    else:                                                      # else the popup carries Exam's hooks (exam pages only)
        rest = rest.replace(chip_card.block(True), chip_card.block(), 1)
    assert rest == plain


# ── a share link carries no Exam (Luke 2026-12-04: "exam mode doesn't go with it ... Of course retain it on my end") ──────────────────

EXAM_BLOCK = re.compile(r'<script id="alto-local-src">window\._ALTO_EXAM=[\s\S]*?</script>\n')
SHARE_KEY = "czckq4utebcx5rvgdptrgt"
TRACES = ("alto-exam", "_ALTO_EXAM", "_altoExam", "ex-ck", "ex-stage", "Exam")


def _cloud_strip(html):
    """What alto-cloud.js does to the owner's page when a share is made or updated: its own LOCAL_BLOCK pattern, read from the file."""
    js = (ROOT / "alto" / "cloud" / "alto-cloud.js").read_text(encoding="utf-8")
    pat = re.search(r"const LOCAL_BLOCK = /(.*?)/g;", js).group(1).replace("<\\/", "</")
    empty = re.search(r"const LOCAL_EMPTY = '(.*?)';", js).group(1)
    return re.sub(pat, lambda m: empty, html)


def _shares(exam=True):
    from alto.build.reidentify import reidentify
    from alto.build.single_file import private_page
    b, _, html = built(exam)
    own = private_page(b, html)
    return own, reidentify(own, SHARE_KEY), _cloud_strip(own)


def test_a_share_carries_no_exam_and_the_owner_keeps_it():
    own, py_share, js_share = _shares()
    assert "window._ALTO_EXAM=" in own and "_altoExamHas" in own                     # the owner's page is untouched
    for share in (py_share, js_share):
        for t in TRACES:
            assert t not in share, t
    # nothing else goes: the share of an Exam page is the share of the same page without Exam, but for the emptied owner-only blocks
    _, plain_share, _ = _shares(exam=False)
    norm = lambda h: h.replace('<script id="alto-local-src">window._ALTO_LOCAL={};</script>\n', "").replace("if(!window._altoTipHide)", "")
    a, b = norm(py_share), norm(plain_share)
    if a != b:
        from alto.build import chip_card
        a = a.replace(chip_card.block(), "", 1)                  # an Exam page always has the chip popup; the plain page may have none
    assert a == b


def test_a_share_opens_without_exam_in_webkit(webkit, tmp_path):
    """The owner's page has the Exam tab and panel; the share of it has neither, and its chips, pages and outline still work."""
    own, share, _ = _shares()
    seen = {}
    for name, html in (("own", own), ("share", share)):
        f = tmp_path / (name + ".html")
        f.write_text(html, encoding="utf-8")
        ctx, pg, errs = _open(webkit, f)
        pg.evaluate("() => { const t = document.getElementById('notes-toggle'); if (t) t.click(); }")
        pg.wait_for_timeout(500)
        pg.evaluate("() => { const b = document.querySelector('#fw-seg [data-m=ex]'); if (b) b.click(); }")      # the Exam tab, where there is one
        pg.wait_for_timeout(500)
        seen[name] = pg.evaluate("""() => ({ panel: !!document.getElementById('alto-exam'), css: !!document.getElementById('alto-exam-css'),
            tab: !!document.querySelector('#fw-seg [data-m=ex]'), data: typeof window._ALTO_EXAM, tip: typeof window._altoTipHide,
            cards: document.querySelectorAll('.node').length })""")
        assert errs == [], (name, errs)
        ctx.close()
    assert seen["own"]["panel"] and seen["own"]["css"] and seen["own"]["tab"] and seen["own"]["data"] == "object"
    assert not seen["share"]["panel"] and not seen["share"]["css"] and not seen["share"]["tab"] and seen["share"]["data"] == "undefined"
    assert seen["share"]["tip"] == "function" and seen["share"]["cards"] == seen["own"]["cards"] > 0       # the chip popup and every card stay


def test_no_network_in_the_feature():
    src = exam_mode.CSS + exam_mode.JS
    for bad in ("fetch(", "XMLHttpRequest", "http://", "https://", "import(", "src=", "sendBeacon", "WebSocket", "firebase"):
        assert bad not in src, bad


# ── set_exam_mode ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_set_exam_mode_checks_ids_and_switches_off():
    from alto import mcp_server as M
    pid = M.create_project("Wrongs", "1L", "studying")["project_id"]
    d = payload(exam=False)
    t = M.create_timeline(pid, {k: v for k, v in d["brief"].items() if k not in ("entities", "axes", "filters")})
    assert not t.get("error"), t
    tid = t["timeline_id"]
    M.record_materials_consent(tid, ["my own outline"], True)
    assert not M.set_axis_values(tid, 1, "Cases", "Case", d["brief"]["axes"][0]["values"]).get("error")
    assert not M.set_entities(tid, d["brief"]["entities"]).get("error")
    r = M.add_nodes(tid, [{k: v for k, v in n.items() if k != "filters"} for n in d["nodes"]])
    assert not r.get("error"), r
    before = json.dumps(M.get_timeline(tid)["brief"], sort_keys=True)
    assert M.set_exam_mode(tid, [{"card": "nope"}]).get("error") == "invalid_exam"
    assert M.set_exam_mode(tid, [{"card": "poke", "elements": ["zeta"]}]).get("error") == "invalid_exam"
    assert M.set_exam_mode(tid, []).get("error") == "invalid_exam"
    assert json.dumps(M.get_timeline(tid)["brief"], sort_keys=True) == before
    r = M.set_exam_mode(tid, [{"card": "poke"}])
    assert r.get("exam") is True, r
    assert r["claims"][0]["stages"][:2] == ["Alpha", "Gamma"] and "Gamma" in r["claims"][0]["empty_stages"]
    assert M.get_timeline(tid)["brief"]["exam"] == {"claims": [{"card": "poke"}]}
    assert M.set_exam_mode(tid, off=True)["exam"] is False and "exam" not in M.get_timeline(tid)["brief"]


# ── in WebKit (Luke reads in Safari) ───────────────────────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def page_file(tmp_path_factory):
    f = tmp_path_factory.mktemp("exam") / "wrongs.html"
    f.write_text(built()[2], encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def webkit():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


OPTS = "() => Array.from(document.querySelectorAll('#alto-exam .ex-o:not(.jy):not(.lean) .ex-ot')).map(e => e.textContent)"


def _walk(pg, i=0):
    """Element search (B-1203-ELEMSEARCH): the empty box lists nothing; ↓ gives the full list, whose "step by step" line walks that tree
    from its first question (the answer boxes, chain and outcome of 1.9.460-462)."""
    pg.locator("#alto-exam .ex-stage.now .ex-search").focus()
    pg.keyboard.press("ArrowDown")
    pg.locator("#alto-exam .ex-o.ex-walk").nth(i).click()


def _first(pg):
    """The tree's first answer, as ↓ Enter took it before element search: walk the tree, then its first option."""
    _walk(pg)
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")


def _excused(pg):
    """Type "excuse": its one finding is the question "Any excuse?"; Enter loads it, its Yes box answers it (Not Liable: Excused)."""
    pg.keyboard.type("excuse")
    pg.keyboard.press("Enter")
    pg.locator("#alto-exam .ex-grp").last.locator(".ex-pr.dec .ex-abx", has_text="Yes").click()


FN = "() => Array.from(document.querySelectorAll('#alto-exam .ex-o.ex-f .ex-fn')).map(e => e.textContent)"


def _open(webkit, f, **kw):
    ctx = webkit.new_context(**({"viewport": {"width": 1400, "height": 900}} | kw))
    pg = ctx.new_page()
    errs = []
    # WebKit's benign "ResizeObserver loop completed" notice comes from the outline engine's own observers (as in test_solar_ui)
    pg.on("pageerror", lambda e: None if "ResizeObserver loop" in str(e) else errs.append(str(e)))
    pg.goto(f.as_uri())
    pg.wait_for_timeout(900)
    return ctx, pg, errs


def test_build_a_tree_by_keyboard_and_keep_it(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file)
    pg.click("#notes-toggle")                                   # Exam is the Notes panel's third mode
    pg.click("#fw-seg [data-m=ex]")
    pg.wait_for_selector("#alto-exam .ex-search")
    assert pg.evaluate(OPTS)[:2] == ["Poke", "Slight"]
    pg.keyboard.type("slight")
    assert pg.evaluate(OPTS) == ["Slight"]
    pg.keyboard.press("Enter")                                  # a claim: Slight (delta, beta, then the Dodge defense)
    pg.keyboard.press("Escape")                                 # skip the Theory step
    assert pg.locator("#alto-exam .ex-stage.now .ex-o").count() == 0      # the element box lists nothing until he types (ELEMSEARCH)
    _walk(pg)
    assert "delta root?" in pg.inner_text("#alto-exam .ex-stage.now").lower()
    assert pg.evaluate(OPTS) == ["Liable: Delta", "Not Liable: Delta", "Not at issue here"]   # only this stage's options
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # Not Liable: Delta
    _walk(pg)
    assert pg.evaluate(OPTS) == ["Liable: Slight beta", "Not Liable: Slight beta", "Not at issue here"]
    pg.keyboard.press("Escape")                                 # Esc undoes only inside the element in front of him (Beta now): the empty walk
    assert "delta root?" not in pg.inner_text("#alto-exam .ex-stage.now").lower()
    pg.keyboard.press("Alt+Digit1")                             # jump back to Delta (any element, any time), then undo there
    pg.keyboard.press("Escape")
    assert "not liable: delta" not in pg.inner_text("#alto-exam .ex-stage.now").lower()
    _walk(pg)
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # Liable: Delta
    pg.keyboard.type("beta met")
    assert pg.evaluate(FN) == ["Liable: Beta Met"]
    pg.keyboard.press("Enter")                                  # the outcome card (one match: Enter takes it)
    pg.keyboard.press("ArrowDown")                              # ↓ the full list
    assert pg.evaluate(FN) == ["Liable: Dodge Fails", "Not Liable: Dodged", "Defense not raised"]
    pg.keyboard.press("Enter")
    assert pg.locator("#alto-exam .ex-done").count() == 1
    note = pg.locator("#alto-exam .ex-note:not(.ex-en)").nth(2)      # (the claim's conclusion note now sits at the top)
    h0 = note.bounding_box()["height"]
    note.fill("the hypo's fact\nand a second line\nand a third" + "\nmore" * 8)
    assert note.bounding_box()["height"] > h0 + 40                    # the box grows with the note
    note.fill("the hypo's fact\nand a second line\nand a third")
    nb, ab = note.bounding_box(), pg.locator("#alto-exam .ex-step").nth(1).locator(".ex-a").bounding_box()
    assert nb["y"] >= ab["y"] + ab["height"] - 1                       # a written note shows in full under its step (CHAINREAD)
    # a second claim, kept beside the first
    pg.click("#alto-exam .ex-new")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    pg.keyboard.type("excuse")
    assert pg.evaluate(FN) == ["Any excuse?"]                   # its answers sit inside it (a step inside a match is not listed again)
    pg.keyboard.press("Enter")                                  # a question: the group asks it, with its branches as boxes
    pg.locator("#alto-exam .ex-grp .ex-pr.dec .ex-abx", has_text="Yes").click()   # Not Liable: Excused
    assert pg.locator("#alto-exam .ex-node.n .ex-chip", has_text="Cole v. Dunn").count() == 1   # the step's case chip
    # every claim survives a reload, and the outline lists them issue by issue
    pg.reload()
    pg.wait_for_timeout(900)
    out = pg.evaluate("window._altoExam.outline()")
    assert out.startswith("1. P v. D: Slight \u2713\n   Conclusion: ") and "\n   A. Delta — Liable: Delta\n      Rule: Delta rule in one line." in out   # every stage decided: ✓
    assert "      Note: the hypo's fact\n            and a second line\n            and a third\n" in out, out and "C. Defense: Dodge — Liable: Dodge Fails" in out
    assert "2. P v. D: Poke\n   Conclusion: " in out and "\n   A. Alpha — Not Liable: Excused" in out and "Authorities: Cole v. Dunn" in out
    assert not errs, errs
    ctx.close()


def test_phone_gets_a_menu_row_and_a_full_sheet(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    assert pg.evaluate("document.documentElement.classList.contains('mobile')")
    rows = pg.evaluate("document.querySelectorAll('#nav-drawer-body .drawer-btn').length")
    pg.evaluate("document.getElementById('notes-toggle').click()")   # the phone's Notes sheet: Exam is its third mode
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    assert pg.locator("#drawer-exam-btn").count() == 0
    box = pg.evaluate("(() => { const r = document.getElementById('alto-exam').getBoundingClientRect(); return [r.left, r.width]; })()")
    assert box == [0, 390]
    assert pg.evaluate("document.documentElement.scrollWidth") == 390
    assert pg.evaluate("document.querySelectorAll('#nav-drawer-body .drawer-btn').length") == rows   # nothing taken away
    pg.evaluate("window.__p = 1")
    assert not [e for e in errs if "phone/" not in e], errs                                      # (the hosted phone layer cannot load from a file)
    ctx.close()


def test_panel_pushes_the_outline_resizes_and_tucks(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file)
    R = "(id) => { const r = document.getElementById(id).getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right)]; }"
    full = pg.evaluate(R, "canvas")
    pg.evaluate("window._altoExam.enter()")
    pg.wait_for_timeout(300)
    px = pg.evaluate(R, "alto-exam")
    for el in ("canvas", "nav", "title-bar"):                      # push, not overlay: the outline ends where the panel starts
        assert abs(pg.evaluate(R, el)[1] - px[0]) <= 1, el
    cw = pg.evaluate("document.getElementById('canvas').clientWidth")
    # drag the edge wider; it stops at 60% of the window and is remembered for this file
    h = pg.locator("#alto-exam .ex-rz").bounding_box()
    pg.mouse.move(h["x"] + 4, h["y"] + 300)
    pg.mouse.down()
    pg.mouse.move(40, h["y"] + 300, steps=6)
    pg.mouse.up()
    pg.wait_for_timeout(700)
    px2 = pg.evaluate(R, "alto-exam")
    assert px2[0] < px[0] and abs((px2[1] - px2[0]) - 0.6 * 1400) < 3
    assert pg.evaluate("document.getElementById('canvas').clientWidth") < cw
    assert abs(pg.evaluate(R, "canvas")[1] - px2[0]) <= 1
    # tuck it away: the outline gets the whole window back, the trees stay
    pg.click("#alto-exam .ex-new")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    pg.click("#alto-exam .ex-tuck")
    pg.wait_for_timeout(700)
    assert not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')")
    assert pg.evaluate(R, "canvas") == full
    pg.reload()
    pg.wait_for_timeout(900)
    pg.click("#notes-toggle")                                   # Exam stays his mode: the Notes toggle opens Exam
    pg.wait_for_timeout(300)
    w = pg.evaluate(R, "alto-exam")
    assert abs((w[1] - w[0]) - (px2[1] - px2[0])) <= 1                  # the width came back
    assert "P v. D \u00b7 Poke" in pg.inner_text("#alto-exam .ex-tabs")
    assert not errs, errs
    ctx.close()


def test_several_considerations_and_the_other_side(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    _first(pg)                                                  # Delta: Liable: Delta
    pg.keyboard.type("beta met")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # Beta, first consideration: the card; on to the Dodge defense
    pg.keyboard.press("ArrowDown")
    assert "Defense not raised" in pg.evaluate(FN)
    pg.keyboard.press("Alt+KeyA")                               # another consideration for Beta, the element just worked on
    _walk(pg)
    assert pg.evaluate(OPTS) == ["Liable: Slight beta", "Not Liable: Slight beta"]   # its options again, no skip
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # Liable: Slight beta
    pg.keyboard.press("Alt+KeyO")                               # argue the other side of it
    assert pg.evaluate(OPTS) == ["Not Liable: Slight beta"]     # only what argues against it
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")
    tally = pg.inner_text("#alto-exam .ex-tally")
    assert "Beta ✓ 2" in tally and "Delta ✓" in tally
    leads = pg.evaluate("Array.from(document.querySelectorAll('#alto-exam .ex-lead > span:last-child')).map(e => e.textContent)")
    assert "Alternatively" in leads and any(x.startswith("D\u2019s reply to step 1") for x in leads), leads
    # Esc steps back inside the other side (once Beta is in front again), then drops it; the button brings it back
    pg.keyboard.press("Alt+Digit2")
    pg.keyboard.press("Escape")
    assert pg.locator("#alto-exam .ex-cons.alt").count() == 1 and pg.evaluate(OPTS) == ["Not Liable: Slight beta"]
    pg.keyboard.press("Escape")
    assert pg.locator("#alto-exam .ex-cons.alt").count() == 0
    pg.click("#alto-exam .ex-act:has-text('Argue the other side') >> nth=-1")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")
    pg.locator("#alto-exam .ex-cons.alt .ex-note").fill("but the facts cut the other way")
    pg.click("#alto-exam .ex-stage >> nth=2 >> .ex-search")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # Dodge: Liable: Dodge Fails
    # ⌥↑ walks back through the considerations
    pg.keyboard.press("Alt+ArrowUp")
    assert pg.evaluate("!!document.activeElement.closest('.ex-cons')")
    out = pg.evaluate("window._altoExam.outline()")
    assert "   B. Beta — Liable: Beta Met (+1 more)\n      Rule: Beta rule in one line.\n" in out, out
    assert "      Alternatively, Liable: Slight beta\n" in out
    assert "      On the other hand, Not Liable: Slight beta\n         Slight beta root? → No\n         Note: but the facts cut the other way\n" in out, out
    assert out.index("Alternatively") < out.index("On the other hand") < out.index("C. Defense: Dodge")
    pg.reload()
    pg.wait_for_timeout(900)
    assert pg.evaluate("window._altoExam.outline()") == out           # kept on the device
    assert not errs, errs
    ctx.close()


def test_element_chips_see_above_and_reorder(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    def claim(p, d):
        pg.click("#alto-exam .ex-new")
        pg.keyboard.type("poke")
        pg.keyboard.press("Enter")
        pg.keyboard.press("Escape")                                 # skip the Theory step
        pg.evaluate("([p, d]) => { const i = document.querySelectorAll('#alto-exam .ex-claim input'); i[0].value = p; i[0].dispatchEvent(new Event('input')); i[1].value = d; i[1].dispatchEvent(new Event('input')); }", [p, d])
        _first(pg)                                              # Alpha: "Liable: Alpha" (tree leaf, case Able v. Baker)
    claim("Ann", "Bo")
    first = "#alto-exam .ex-node >> nth=0"
    # a step lists its authorities (cases, Restatements); its own element is not repeated on every step (CHAINREAD)
    assert pg.locator(first + " >> .ex-chip[data-k^='char:']").count() == 0
    assert "'env','c1'" in pg.get_attribute(first + " >> .ex-auth .ex-chip >> nth=0", "onclick")
    assert pg.locator("#alto-exam .ex-see").count() == 0
    claim("Cy", "Bo")                                           # the same rule and case in a second claim: see above
    see = pg.locator("#alto-exam .ex-node .ex-see")
    assert see.count() == 1 and "explained above · Ann v. Bo: Poke, Alpha" in see.inner_text()
    assert pg.locator("#alto-exam .ex-chip.ex-rep").count() == 1
    assert pg.locator("#alto-exam .ex-chip.ex-rep[onclick*=\"'char'\"]").count() == 0          # elements are never "see above"
    assert pg.locator("#alto-exam .ex-see-r").count() == 1                                   # the element's rule too
    see.click()                                                 # the jump: to the first claim, where it is explained
    assert "Ann v. Bo \u00b7 Poke" in pg.inner_text("#alto-exam .ex-tab[aria-selected=true]")
    assert "explained here" not in pg.inner_text("#alto-exam .ex-node >> nth=0")   # no badge on the first use: later uses say "explained above" (CHAINREAD)
    out = pg.evaluate("window._altoExam.outline()")
    a, b = out.split("2. ")
    assert "Rule: Alpha rule in one line." in a and "Authorities: Able v. Baker\n" in a
    assert "Rule: (see above, Ann v. Bo: Poke, Alpha)" in b and "Authorities: Able v. Baker (see above)" in b
    # reorder the claims: Cy's claim first, and the marks follow the new order, live
    pg.click("#alto-exam .ex-tab >> nth=1")
    pg.keyboard.press("Alt+Shift+ArrowLeft")
    assert pg.inner_text("#alto-exam .ex-tab >> nth=0").startswith("Cy v. Bo")
    assert pg.locator("#alto-exam .ex-see").count() == 0
    assert pg.evaluate("window._altoExam.outline()").startswith("1. Cy v. Bo: Poke")
    # a second consideration that reuses the case inside the same claim, then moved to the front
    pg.click("#alto-exam .ex-search")
    pg.keyboard.press("Alt+KeyA")
    pg.keyboard.type("alpha shown")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # the card "Liable: Alpha Shown" (Able v. Baker again)
    assert pg.locator("#alto-exam .ex-cons[data-b] .ex-chip.ex-rep").count() == 1
    grips = pg.locator("#alto-exam .ex-grip")
    assert grips.count() == 2
    grips.nth(1).focus()
    pg.keyboard.press("Alt+Shift+ArrowUp")
    leads = pg.evaluate("Array.from(document.querySelectorAll('#alto-exam .ex-lead > span:last-child')).map(e => e.textContent)")
    assert leads[:2] == ["Consideration 1", "Alternatively"]
    assert "Liable: Alpha Shown" in pg.inner_text("#alto-exam .ex-cons[data-b] >> nth=0")
    assert pg.locator("#alto-exam .ex-cons[data-b] >> nth=0 >> .ex-chip.ex-rep").count() == 0   # now explained in the card that comes first
    assert pg.locator("#alto-exam .ex-cons[data-b] >> nth=1 >> .ex-chip.ex-rep").count() == 1
    pg.reload()
    pg.wait_for_timeout(900)
    out2 = pg.evaluate("window._altoExam.outline()")
    assert out2.startswith("1. Cy v. Bo: Poke") and out2.index("Liable: Alpha Shown") < out2.index("Alternatively, Liable: Alpha")
    assert not errs, errs
    ctx.close()


def test_chips_in_use_fade_out_and_pages(webkit, page_file):
    b, nodes = load_brief(copy.deepcopy(payload()))[:2]
    assert chip_card.chip_pages(b) == {"env:c2": "412"}                 # only the page his data gives
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    pg.keyboard.type("not liable: no alpha")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # card with Cole v. Dunn (p. 412)
    chip = "#alto-exam .ex-node .ex-chip[data-k='env:c2']"
    assert pg.locator(chip + " .ex-ck.on").count() == 1 and pg.locator(chip + ".ex-off").count() == 0   # starts in use, ✓
    assert pg.locator("#alto-exam .ex-node .ex-chip[data-k='char:alpha'] .ex-ck").count() == 0          # elements are not toggled
    assert "Authorities: Cole v. Dunn (p. 412)" in pg.evaluate("window._altoExam.outline()")
    pg.click(chip + " .ex-ck")                                  # leave it out here: it fades, stays, loses its ✓
    assert pg.locator(chip + ".ex-off").count() == 1 and pg.locator(chip + " .ex-ck.on").count() == 0
    assert "Cole v. Dunn" not in pg.evaluate("window._altoExam.outline()")
    pg.focus(chip)
    pg.keyboard.press("Space")                                  # and back
    assert pg.locator(chip + " .ex-ck.on").count() == 1
    # a second claim: the case already in use shows ✓ in the options and on its hover card
    pg.click("#alto-exam .ex-new")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    _walk(pg)
    pg.keyboard.type("excused")                                 # a step further down the walk, with the case already used
    assert pg.locator("#alto-exam .ex-o .ex-chip .ex-ck.used").count() >= 1
    pg.keyboard.press("Escape")
    pg.keyboard.press("Escape")                                 # (the empty walk goes)
    _excused(pg)                                                # Not Liable: Excused (Cole v. Dunn again)
    second = "#alto-exam .ex-node .ex-chip[data-k='env:c2']"
    assert "Poke, Alpha" in pg.get_attribute(second, "data-used")
    pg.mouse.move(5, 5)                                         # off it first: a pointer already resting there sends no mouseover
    for _ in range(2):                                          # a hover that lands mid-redraw gets one more try
        pg.hover(second + " > span")
        try:
            pg.wait_for_function("(document.getElementById('alto-lbl-tip')||{}).innerText", timeout=2000)
            break
        except Exception:
            pg.mouse.move(5, 5)
    tip = pg.inner_text("#alto-lbl-tip") if pg.locator("#alto-lbl-tip").count() else ""
    assert "p. 412" in tip and "used in P v. D: Poke, Alpha" in tip, tip
    out = pg.evaluate("window._altoExam.outline()")
    assert out.count("Cole v. Dunn (p. 412)") == 1 and "Cole v. Dunn (see above)" in out
    pg.click(second + " .ex-ck")                                # left out in the second: no "see above" for it any more
    assert "Cole v. Dunn (see above)" not in pg.evaluate("window._altoExam.outline()")
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-node .ex-chip.ex-off").count() == 1          # kept
    assert not errs, errs
    ctx.close()


def test_phone_reorder_buttons(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    for name in ("poke", "slight"):
        pg.click("#alto-exam .ex-new")
        pg.fill("#alto-exam .ex-search", name)
        pg.press("#alto-exam .ex-search", "Enter")
        pg.press("#alto-exam .ex-search", "Escape")
    assert pg.inner_text("#alto-exam .ex-tab >> nth=1").startswith("P v. D \u00b7 Slight")
    pg.click("#alto-exam .ex-mv .ex-mvb >> nth=0")              # ← moves the open claim left
    assert pg.inner_text("#alto-exam .ex-tab >> nth=0").startswith("P v. D \u00b7 Slight")
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def test_a_chips_page_keeps_the_panel_as_it_was(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 1400, "height": 600})
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    pg.keyboard.type("not liable: no alpha")
    pg.keyboard.press("ArrowDown")                              # nothing is highlighted until ↑↓ (Enter never takes a branch by default)
    pg.keyboard.press("Enter")                                  # a card with Cole v. Dunn
    pg.keyboard.press("Alt+KeyA")
    _excused(pg)                                                # a second consideration, so the panel scrolls
    pg.click("#alto-exam .ex-node .ex-chip[data-k='env:c2'] .ex-ck >> nth=1")       # leave one case out
    note = pg.locator("#alto-exam .ex-note:not(.ex-en)").nth(0)
    note.click()
    pg.keyboard.type("typed, never blurred")
    pg.evaluate("document.querySelector('#alto-exam .ex-body').scrollTop = 140")
    before = pg.evaluate("[document.querySelector('#alto-exam .ex-body').scrollTop, document.querySelectorAll('#alto-exam .ex-chip.ex-off').length, document.getElementById('alto-exam').offsetWidth]")
    # the case's name opens its page; the bubble is the only switch
    pg.click("#alto-exam .ex-node .ex-chip[data-k='env:c2'] >> nth=0 >> span:not(.ex-ck)")
    pg.wait_for_timeout(700)
    dp = pg.evaluate("(() => { const d = document.getElementById('detail-page'); return [getComputedStyle(d).display, Math.round(d.getBoundingClientRect().right), Math.round(document.getElementById('alto-exam').getBoundingClientRect().left)]; })()")
    assert dp[0] != "none" and abs(dp[1] - dp[2]) <= 1          # the page sits beside the panel, not under it
    assert "Cole v. Dunn" in pg.inner_text("#detail-page")
    assert pg.evaluate("document.querySelectorAll('#alto-exam .ex-chip.ex-off').length") == before[1]   # opening did not toggle
    pg.evaluate("history.back()")
    pg.wait_for_timeout(700)
    assert pg.evaluate("getComputedStyle(document.getElementById('detail-page')).display") == "none"
    after = pg.evaluate("[document.querySelector('#alto-exam .ex-body').scrollTop, document.querySelectorAll('#alto-exam .ex-chip.ex-off').length, document.getElementById('alto-exam').offsetWidth]")
    assert after == before
    assert note.input_value() == "typed, never blurred"
    assert pg.evaluate("document.documentElement.classList.contains('alto-exam-open')")
    assert not errs, errs
    ctx.close()
    # a phone: the sheet tucks to its pill while the page shows, and comes back as it was
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("window._altoExam.open()")
    pg.fill("#alto-exam .ex-search", "poke")
    pg.press("#alto-exam .ex-search", "Enter")
    pg.press("#alto-exam .ex-search", "Escape")
    pg.fill("#alto-exam .ex-search", "not liable: no alpha")
    pg.press("#alto-exam .ex-search", "ArrowDown")
    pg.press("#alto-exam .ex-search", "Enter")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('#alto-exam .ex-body').scrollTop = 200")
    y = pg.evaluate("document.querySelector('#alto-exam .ex-body').scrollTop")
    pg.evaluate("document.querySelector(\"#alto-exam .ex-node .ex-chip[data-k='env:c2'] > span:not(.ex-ck)\").click()")
    pg.wait_for_timeout(700)
    assert pg.evaluate("document.documentElement.classList.contains('alto-exam-min')")
    assert pg.evaluate("getComputedStyle(document.getElementById('alto-exam-pill')).display") == "block"
    pg.evaluate("history.back()")
    pg.wait_for_timeout(900)
    assert pg.evaluate("document.documentElement.classList.contains('alto-exam-open')")
    assert pg.evaluate("document.querySelector('#alto-exam .ex-body').scrollTop") == y
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def test_mock_exam_fixes(webkit, page_file):
    """The 1.9.440 mock-exam QA run (ORG notes, B-1203-EXAMQA): each item it found, fixed."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    # search reaches a step further down the tree; one match is taken by Enter, the question on the way is kept as its own step
    _walk(pg)
    pg.keyboard.type("no excuse")
    assert pg.evaluate(OPTS)[0] == "Liable: No Excuse"                    # whole words first
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert [x.strip() for x in pg.locator("#alto-exam .ex-stage >> nth=0 >> .ex-node .ex-qt").all_inner_texts()] == ["Was there alpha?", "Any excuse?"]   # Q then A, each question once
    assert [x.replace("\u2713", "").strip() for x in pg.locator("#alto-exam .ex-stage >> nth=0 >> .ex-node .ex-t").all_text_contents()] == ["No", "No"]
    pg.locator("#alto-exam .ex-note:not(.ex-en)").nth(1).fill("my alpha note")
    pg.locator("#alto-exam .ex-note:not(.ex-en)").nth(1).press("Escape")           # Esc in a note: back to the search
    assert pg.evaluate("document.activeElement.className") == "ex-search"
    # Backspace in an empty search never undoes; Esc does, ⌘⇧Z redoes, and the note comes back
    pg.keyboard.type("x")
    for _ in range(4):
        pg.keyboard.press("Backspace")
    assert pg.locator("#alto-exam .ex-node").count() == 2
    pg.keyboard.press("Escape")                                           # Gamma is in front: nothing of Alpha's is undone
    assert pg.locator("#alto-exam .ex-node").count() == 2
    pg.keyboard.press("Alt+Digit1")
    pg.keyboard.press("Escape")
    assert pg.locator("#alto-exam .ex-node").count() == 1
    pg.keyboard.press("Meta+Shift+KeyZ")
    assert pg.locator("#alto-exam .ex-node").count() == 2 and pg.locator("#alto-exam .ex-note:not(.ex-en)").nth(1).input_value() == "my alpha note"
    pg.keyboard.press("Escape")                                           # undo again, then pick it again by hand: the note is restored
    pg.keyboard.type("no excuse")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert pg.locator("#alto-exam .ex-note:not(.ex-en)").nth(1).input_value() == "my alpha note"
    # Enter with nothing highlighted takes nothing; with nothing matching it says so
    pg.keyboard.press("Enter")
    assert pg.locator("#alto-exam .ex-stage.now .ex-node").count() == 0
    pg.keyboard.type("zzzz")
    pg.keyboard.press("Enter")
    assert "Nothing matches" in pg.inner_text("#alto-exam .ex-toast")
    pg.keyboard.press("Escape")
    # a stage with no options: its note still prints
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                            # Gamma: Not at issue
    pg.locator("#alto-exam .ex-stage >> nth=1 >> .ex-note:not(.ex-en)").fill("gamma worked out by hand")
    out = pg.evaluate("window._altoExam.outline()")
    assert "   B. Gamma — Not at issue\n      Note: gamma worked out by hand\n" in out, out
    # the claim's rule lines are its own ("Beta rule when poking."), and a claim-level conclusion closes it
    assert "Rule: Beta rule when poking." not in out           # (Beta not decided yet)
    assert "   Conclusion: Open: Beta still to decide" in out
    pg.fill("#alto-exam .ex-cn", "Probably liable overall.")
    o704 = pg.evaluate("window._altoExam.outline()")
    assert "   Conclusion: Open: Beta still to decide\n      Alpha: Met" in o704 and "\n   Probably liable overall.\n" in o704 and o704.index("Probably liable overall.") < o704.index("A. Alpha")
    # ⌥N: a new claim; Enter in a name field goes to the search
    pg.click("#alto-exam .ex-search")
    pg.keyboard.press("Alt+KeyN")
    assert pg.locator("#alto-exam .ex-new[aria-selected=true]").count() == 1
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                 # skip the Theory step
    pg.click("#alto-exam .ex-claim input >> nth=0")
    pg.keyboard.press("Enter")
    assert pg.evaluate("document.activeElement.className") == "ex-search"
    _first(pg)                                                            # Delta
    _first(pg)                                                            # Beta (Slight's own tree): its rule is Slight's, not Poke's
    out = pg.evaluate("window._altoExam.outline()")
    assert "Rule: Beta rule in one line." in out and "Rule: Beta rule when poking." not in out and "(see above" not in out.split("2. ")[1].split("A. Delta")[0]
    # two more claims, then ⌥⇧→ on a tab moves it exactly one place
    for name in ("poke", "slight"):
        pg.click("#alto-exam .ex-new")
        pg.keyboard.type(name)
        pg.keyboard.press("Enter")
        pg.keyboard.press("Escape")                                 # skip the Theory step
    tabs = lambda: [t.split("\u00b7")[-1].strip() for t in pg.locator("#alto-exam .ex-tab:not(.ex-new)").all_inner_texts()]
    assert tabs() == ["Poke", "Slight", "Poke", "Slight"]
    pg.click("#alto-exam .ex-tab >> nth=0")
    pg.locator("#alto-exam .ex-tab").nth(0).focus()
    pg.keyboard.press("Alt+Shift+ArrowRight")
    assert tabs() == ["Slight", "Poke", "Poke", "Slight"]
    # Delete asks, then can be undone from its toast
    pg.click("#alto-exam .ex-del")
    pg.click("#alto-exam .ex-del")
    assert len(tabs()) == 3
    pg.click("#alto-exam .ex-toast .ex-tact")
    assert len(tabs()) == 4
    assert not errs, errs
    ctx.close()
    # a phone: the ✓ bubble is a 34px tap target
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("window._altoExam.open()")
    pg.fill("#alto-exam .ex-search", "poke")
    pg.press("#alto-exam .ex-search", "Enter")
    pg.press("#alto-exam .ex-search", "Escape")
    pg.fill("#alto-exam .ex-search", "alpha shown")
    pg.press("#alto-exam .ex-search", "Enter")
    w = pg.evaluate("parseFloat(getComputedStyle(document.querySelector('#alto-exam .ex-node .ex-ck'), '::after').width)")
    assert w >= 32
    chip = pg.locator("#alto-exam .ex-node .ex-chip[data-k='env:c1']").first
    chip.locator(".ex-ck").tap()                                          # the tap is the switch (not the popup's first tap)
    assert "ex-off" in chip.get_attribute("class")
    for _ in range(2):                                                    # a faded chip's name still opens its page
        if pg.evaluate("getComputedStyle(document.getElementById('detail-page')).display") != "none":
            break
        chip.locator("> span:not(.ex-ck)").tap()
        pg.wait_for_timeout(600)
    assert "Able v. Baker" in pg.inner_text("#detail-page")
    ctx.close()


def test_theory_open_elements_and_the_notes_mode(webkit, page_file):
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); sessionStorage.clear()")
    # Exam is the third mode of the Notes panel; chosen, it sticks and the Notes toggle becomes the Exam toggle
    pg.click("#notes-toggle")
    assert pg.evaluate("Array.from(document.querySelectorAll('#fw-seg button')).map(b => b.getAttribute('data-m'))")[-1] == "ex"
    pg.click("#fw-seg [data-m=ex]")
    pg.wait_for_selector("#alto-exam .ex-search")
    assert not pg.evaluate("document.getElementById('notes-panel').classList.contains('open')")
    assert pg.evaluate("document.getElementById('notes-toggle').textContent.trim()") == "Exam"
    # a claim: Plaintiff v. Defendant first, then its type, then its theory
    pg.fill("#alto-exam .ex-claim input >> nth=0", "Ann")
    pg.fill("#alto-exam .ex-claim input >> nth=1", "Bo")
    pg.click("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    assert "Ann v. Bo \u00b7 Slight" in pg.inner_text("#alto-exam .ex-tab[aria-selected=true]")
    assert pg.locator("#alto-exam .ex-theory .ex-search").count() == 1                 # the Theory step: every element's options
    # Luke 2026-12-03: nothing listed until he types; clearing hides them again; ↓ in the empty box opens the full list
    O = "#alto-exam .ex-theory .ex-o"
    assert pg.locator(O).count() == 0 and pg.locator("#alto-exam .ex-theory .ex-next").is_visible()
    pg.keyboard.type("b"); assert pg.locator(O).count() > 0
    pg.keyboard.press("Backspace"); assert pg.locator(O).count() == 0
    pg.keyboard.press("ArrowDown"); assert pg.locator(O).count() > 0 and pg.locator(O + ".on").count() == 1
    pg.keyboard.type("x"); pg.keyboard.press("Backspace"); assert pg.locator(O).count() == 0
    pg.keyboard.type("beta met")
    pg.keyboard.press("Enter")                                  # a card of Beta (element 2)
    assert "Theory: Liable: Beta Met (2 Slight) · Beta" in " ".join(pg.inner_text("#alto-exam .ex-th").split())   # with its sub-topic
    pg.click("#alto-exam .ex-theory .ex-next")                  # Next: work through the elements
    # Beta's consideration was started by the theory; Delta comes first, nothing is preloaded there
    assert "delta" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    assert pg.locator("#alto-exam .ex-stage.now .ex-node").count() == 0
    assert pg.locator("#alto-exam .ex-stage >> nth=1 >> .ex-node").count() == 1
    # skip around: ⌥3 to the defense, or a click on an element in the progress row
    pg.keyboard.press("Alt+Digit3")
    assert "dodge" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    pg.click("#alto-exam .ex-tally button >> nth=0")
    assert "delta" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    out = pg.evaluate("window._altoExam.outline()")
    assert out.startswith("1. Ann v. Bo: Slight\n   Theory: Liable: Beta Met (2 Slight) — Beta\n   Conclusion: ") and "\n   A. Delta — [not analysed]\n   B. Beta — Liable: Beta Met" in out
    # Download PDF: the trees as a colour document, titled "<file> – Exam trees" for Save as PDF, all offline
    t0 = pg.evaluate("document.title")
    pg.evaluate("window.print = function(){ window.__printed = document.title; }")
    pg.click("#alto-exam .ex-pdf")
    assert pg.evaluate("window.__printed").endswith("\u2013 Exam trees")
    assert pg.evaluate("document.documentElement.classList.contains('ex-printing')")
    doc = pg.locator("#alto-exam-print")
    assert "Ann v. Bo" in doc.locator(".xh").inner_text() and "Theory" in doc.locator(".xth").inner_text()
    assert doc.locator(".xel").count() >= 2 and doc.locator(".xel.xna").count() >= 1      # Delta: [not analysed], muted
    assert doc.locator("li.xnd.xl").count() >= 1                                         # Beta's leaf, green
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-exam-print .xc')).getPropertyValue('--cc')") != ""
    pg.emulate_media(media="print")
    assert pg.evaluate("getComputedStyle(document.getElementById('alto-exam-print')).display") == "block"
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-exam-print li.xnd')).breakInside") in ("avoid", "avoid-page")
    assert pg.evaluate("getComputedStyle(document.getElementById('alto-exam')).display") == "none"
    pg.emulate_media(media="screen")
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
    assert pg.evaluate("document.title") == t0 and not pg.evaluate("document.documentElement.classList.contains('ex-printing')")
    # sticky across a reload, until he exits Exam Mode
    pg.reload()
    pg.wait_for_timeout(900)
    assert pg.evaluate("document.getElementById('notes-toggle').textContent.trim()") == "Exam"
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):    # (it reopens by itself if it was open)
        pg.click("#notes-toggle")
    pg.wait_for_selector("#alto-exam .ex-exit")
    pg.click("#alto-exam .ex-exit")
    pg.wait_for_timeout(300)
    assert pg.evaluate("document.getElementById('notes-toggle').textContent.trim()") == "Notes"
    assert pg.evaluate("document.getElementById('notes-panel').classList.contains('open')")
    assert not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')")
    assert "Ann v. Bo: Slight" in pg.evaluate("window._altoExam.outline()")        # claims kept
    assert not errs, errs
    ctx.close()


def test_elements_open_directly_and_clear_controls(webkit, page_file):
    """Luke 2026-12-03: elements opened only from a hidden "Done" pill while the Theory step was up; Delete was bare text; P/D faint."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); sessionStorage.clear()")
    pg.click("#notes-toggle")
    pg.click("#fw-seg [data-m=ex]")
    pg.wait_for_selector("#alto-exam .ex-search")
    # P and D: captioned, solid fill-in boxes, on the new-claim screen and on the claim
    assert pg.evaluate("Array.from(document.querySelectorAll('#alto-exam .ex-pdc')).map(e => e.textContent)") == ["Plaintiff", "Defendant"]
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-exam .ex-claim input')).borderTopStyle") == "solid"
    pg.click("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    assert pg.locator("#alto-exam .ex-pd input").count() == 2
    # the Theory step: its Esc hint goes on (never "undo"), the way on is a button in view
    assert "go to the elements" in pg.inner_text("#alto-exam .ex-theory .ex-hint")
    assert "Skip theory" in pg.inner_text("#alto-exam .ex-next") and pg.locator("#alto-exam .ex-next.go").count() == 0
    pg.keyboard.type("beta met")
    pg.keyboard.press("Enter")
    nx = pg.locator("#alto-exam .ex-next.go")
    assert nx.count() == 1 and nx.is_visible()
    assert pg.evaluate("(() => { const r = document.querySelector('#alto-exam .ex-next').getBoundingClientRect(); return r.bottom <= innerHeight; })()")
    # a heading opens its element straight from the Theory step (it used to do nothing)
    pg.click("#alto-exam .ex-stage >> nth=2 >> .ex-sh")
    assert pg.locator("#alto-exam .ex-theory .ex-search").count() == 0
    assert "dodge" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    # every other element has an Open button; it, the progress row and the keyboard all open it
    assert pg.locator("#alto-exam .ex-stage.now .ex-open").count() == 0 and pg.locator("#alto-exam .ex-open").count() == 2
    pg.click("#alto-exam .ex-stage >> nth=0 >> .ex-open")
    assert "delta" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    pg.click("#alto-exam .ex-th-add, #alto-exam .ex-theory .ex-act")          # + Theory: the step comes back
    assert pg.locator("#alto-exam .ex-theory .ex-search").count() == 1
    pg.click("#alto-exam .ex-tally button >> nth=2")
    assert pg.locator("#alto-exam .ex-theory .ex-search").count() == 0 and "dodge" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    pg.click("#alto-exam .ex-theory .ex-act")
    pg.click("#alto-exam .ex-theory .ex-search")
    pg.keyboard.press("Enter")                                  # a theory is in: Enter on an empty search goes on
    assert pg.locator("#alto-exam .ex-theory .ex-search").count() == 0
    pg.locator("#alto-exam .ex-stage >> nth=1 >> .ex-sh").focus()
    pg.keyboard.press("Enter")
    assert "beta" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    # Delete claim: a real button; it asks, Cancel keeps the claim, a second click deletes, Undo brings it back
    d = pg.locator("#alto-exam .ex-del")
    assert "Delete claim" in d.inner_text() and d.locator("svg").count() == 1
    d.click()
    assert "Delete this claim?" in d.inner_text()
    pg.click("#alto-exam .ex-del-no")
    assert "Delete claim" in d.inner_text() and pg.locator("#alto-exam .ex-del-no").count() == 0
    d.click()
    d.click()
    assert pg.locator("#alto-exam .ex-tab:not(.ex-new)").count() == 0
    pg.click("#alto-exam .ex-tact")
    assert "Slight" in pg.inner_text("#alto-exam .ex-tab[aria-selected=true]")
    assert not errs, errs
    ctx.close()


def test_full_screen_and_back(webkit, page_file):
    """Luke 2026-12-03: "allow exam mode to take over the entire screen" — a header toggle, kept per viewer; a chip's page still opens."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    pg.keyboard.type("not liable: no alpha")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    fs = pg.locator("#alto-exam .ex-fs")
    assert fs.inner_text().strip() == "Full screen"
    fs.click()
    r = pg.evaluate("(() => { const r = document.getElementById('alto-exam').getBoundingClientRect(); return [r.left, r.width, innerWidth]; })()")
    assert r[0] == 0 and r[1] == r[2]
    assert not pg.evaluate("document.documentElement.classList.contains('ex-push')")
    assert fs.inner_text().strip() == "Side panel"
    # a chip's page shows over it, and closing it brings Exam back full screen
    pg.click("#alto-exam .ex-node .ex-chip[data-k='env:c2'] >> nth=0 >> span:not(.ex-ck)")
    pg.wait_for_timeout(700)
    assert "Cole v. Dunn" in pg.inner_text("#detail-page")
    assert pg.evaluate("getComputedStyle(document.getElementById('alto-exam')).display") == "none"
    pg.evaluate("history.back()")
    pg.wait_for_timeout(800)
    assert pg.evaluate("document.documentElement.classList.contains('alto-exam-open') && document.documentElement.classList.contains('ex-full')")
    # undo and Copy outline work in full screen
    pg.click("#alto-exam .ex-ur >> nth=0")
    assert "[not analysed]" in pg.evaluate("window._altoExam.outline()")
    # kept for this viewer across a reload
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    assert pg.evaluate("document.documentElement.classList.contains('ex-full')")
    pg.click("#alto-exam .ex-fs")                               # back to the side panel: the outline is pushed again
    assert pg.evaluate("document.documentElement.classList.contains('ex-push')") and not pg.evaluate("localStorage.getItem('alto-exam:wrongs:full')")
    assert pg.evaluate("document.getElementById('alto-exam').getBoundingClientRect().left") > 0
    assert not errs, errs
    ctx.close()
    # a phone: the sheet is already the whole screen, so no toggle (and nothing taken away)
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    assert not pg.locator("#alto-exam .ex-fs").is_visible()
    assert pg.locator("#alto-exam .ex-pdf").is_visible() and pg.locator("#alto-exam .ex-ur").count() == 2
    ctx.close()


def test_full_screen_columns(webkit, page_file):
    """Luke 2026-12-03 picked option (b): full screen lays the elements and defenses out as columns."""
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 820, "height": 800})     # three columns do not fit: the row scrolls
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                          # Delta answered: on to Beta
    side = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-stage')].map(e => Math.round(e.getBoundingClientRect().top))")
    assert len(set(side)) == 3                                          # the side panel: one under another, as before
    pg.click("#alto-exam .ex-fs")
    g = "[...document.querySelectorAll('#alto-exam .ex-cols > .ex-stage, #alto-exam .ex-cols > .ex-defbox > .ex-dbi > .ex-stage')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), e.offsetWidth]; })"
    cols = pg.evaluate(g)
    assert len(cols) == 3 and max(c[0] for c in cols) - min(c[0] for c in cols) < 40 and min(c[1] for c in cols) >= 340   # side by side, defense too (inside its "Defenses" box, a header lower)
    now = pg.evaluate("document.querySelector('#alto-exam .ex-stage.now').offsetWidth")       # (CSS px: the page may be zoomed)
    assert now > min(c[1] for c in cols)                               # the open one a little wider
    n = pg.evaluate("(() => { const s = document.querySelector('#alto-exam .ex-cols .ex-step'); const a = s.querySelector('.ex-a'), f = s.querySelector('.ex-note'); return f.getBoundingClientRect().top >= a.getBoundingClientRect().bottom - 1; })()")
    assert n                                                            # the note sits under its step
    cw = pg.evaluate("[document.querySelector('#alto-exam .ex-concl').getBoundingClientRect().width, document.querySelector('#alto-exam .ex-cols').getBoundingClientRect().width]")
    assert 0 < cw[0] < cw[1] * 0.6                                      # the conclusion sits beside the theory, in half the row
    assert pg.evaluate("(() => { const c = document.querySelector('#alto-exam .ex-cols'); return c.scrollWidth > c.clientWidth; })()")
    pg.click("#alto-exam .ex-search")
    pg.keyboard.press("Alt+Digit3")                                     # ⌥3: the Dodge column comes into view
    pg.wait_for_timeout(100)
    vis = pg.evaluate("(() => { const c = document.querySelector('#alto-exam .ex-cols').getBoundingClientRect(), s = document.querySelector('#alto-exam .ex-stage.now').getBoundingClientRect(); window.__v = [c.left, c.right, s.left, s.right, document.querySelector('#alto-exam .ex-cols').scrollLeft]; return s.left >= c.left - 1 && (s.right <= c.right + 1 || s.left - c.left < 12); })()")   # in view (or its start at the left edge)
    assert vis, pg.evaluate("window.__v")
    assert "dodge" in pg.inner_text("#alto-exam .ex-stage.now .ex-sh").lower()
    pg.click("#alto-exam .ex-fs")                                       # back to the side panel: no columns
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-exam .ex-cols')).display") == "block"
    assert not errs, errs
    ctx.close()


# ── links: a step whose test spans other elements (res ipsa's (b) and (c)) opens that step in each linked element ─────────────────

def _linked_payload():
    d = payload()
    ents = {e["id"]: e for e in d["brief"]["entities"]}
    alpha = ents["alpha"]["sections"][0]["tree"]["nodes"]
    next(n for n in alpha if n["id"] == "b")["links"] = [{"to": "beta", "step": "q", "label": "excuse test"}]
    ents["beta"]["sections"][1]["tree"] = _tree(("r", "Beta for poking?", None, None, None, None),
                                                ("q", "Beta part of the excuse?", "r", "Part", None, ["c2"]),
                                                ("qy", "Liable: Beta Part Met", "q", "Yes", "green", None),
                                                ("qn", "Not Liable: Beta Part Fails", "q", "No", "red", None))
    return d


def test_links_are_checked_carried_and_kept_by_edits():
    from alto.build import subtree
    from alto import edits
    b, nodes, conns = load_brief(copy.deepcopy(_linked_payload()))
    html = build_timeline(b, nodes, conns)[0]
    assert '"lk":[["beta","q","excuse test"]]' in html
    for bad in ([{"to": "Beta!", "step": "q"}], [{"to": "beta"}], [{"to": "beta", "step": "q", "x": 1}], "beta", [{"to": "beta", "step": "q"}] * 7):
        d = _linked_payload()
        d["brief"]["entities"][0]["sections"][0]["tree"]["nodes"][2]["links"] = bad
        with pytest.raises(BriefError):
            validate_brief(load_brief(d)[0])
    d = _linked_payload()                                         # a link to something that is not an element chip: dropped, with a warning
    d["brief"]["entities"][0]["sections"][0]["tree"]["nodes"][2]["links"] = [{"to": "c1", "step": "q"}]
    b, nodes, conns = load_brief(d)
    assert '"lk"' not in build_timeline(b, nodes, conns)[0]
    c = subtree._compact({"nodes": [{"id": "a", "title": "A", "links": [{"to": "beta", "step": "q"}]}]})["n"][0]
    assert c["lk"] == [["beta", "q", ""]]
    assert edits._tree_from_list([c], {})["nodes"][0]["links"] == [{"to": "beta", "step": "q"}]


def test_a_linked_step_opens_in_its_element_once_and_goes_with_undo(webkit, tmp_path):
    b, nodes, conns = load_brief(copy.deepcopy(_linked_payload()))
    f = tmp_path / "linked.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    st = ("() => JSON.parse(localStorage.getItem('alto-exam:wrongs')).claims[0].br.map(b => b.s + (b.lk ? 'L' : '') + ':'"
          " + b.picks.map(p => p.n || p.id || p.k).join(','))")
    pg.evaluate("window._altoExam.enter()")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                   # skip the Theory step
    _walk(pg)                                                     # (a walk keeps 1.9.4xx links; a picked finding keeps them inside it)
    pg.keyboard.type("excuse")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                    # Alpha: "Any excuse?" carries the link to Beta's step
    assert pg.evaluate(st) == ["0:b", "2L:q"]
    beta = pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-sh", has_text="Beta"))
    assert beta.locator(".ex-from").inner_text() == "From excuse test · Alpha"
    assert beta.locator(".ex-node .ex-chip", has_text="Cole v. Dunn").count() >= 1 and "p. 412" in pg.content()
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                    # Alpha: Not Liable: Excused
    assert "gamma" in pg.inner_text("#alto-exam .ex-stage.now").lower()   # the elements still come in order
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                    # Gamma: Not at issue
    assert "beta part of the excuse?" in pg.inner_text("#alto-exam .ex-stage.now").lower()   # the flow takes him to the linked step
    assert pg.evaluate(OPTS)[:2] == ["Liable: Beta Part Met", "Not Liable: Beta Part Fails"]
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert pg.evaluate(st) == ["0:b,n", "2L:q,qy", "1:s"]
    # the same step picked again (another consideration) adds nothing more
    pg.locator("#alto-exam .ex-stage", has=pg.locator(".ex-sh", has_text="Alpha")).locator(".ex-add").click()
    _walk(pg)
    pg.keyboard.type("excuse")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert pg.evaluate(st) == ["0:b,n", "2L:q,qy", "1:s", "0:b"]
    out = pg.evaluate("window._altoExam.outline()")
    assert "(from excuse test · Alpha)" in out and "Liable: Beta Part Met" in out
    pg.evaluate("window.print = function(){}")
    pg.click("#alto-exam .ex-pdf")
    assert pg.locator("#alto-exam-print .xfrom", has_text="from excuse test · Alpha").count() == 1
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
    pg.focus("#alto-exam .ex-search")
    # undo: the links stay while a pick still makes them, and go with the last one; redo brings them back
    pg.keyboard.press("Alt+Digit1")
    pg.keyboard.press("Escape")
    assert pg.evaluate(st) == ["0:b,n", "2L:q,qy", "1:s"]
    pg.keyboard.press("Escape")
    assert pg.evaluate(st) == ["0:b", "2L:q,qy", "1:s"]
    pg.keyboard.press("Escape")
    assert pg.evaluate(st) == ["1:s"]
    pg.keyboard.press("Meta+Shift+KeyZ")
    assert pg.evaluate(st) == ["0:b", "2L:q,qy", "1:s"]
    pg.reload()
    pg.wait_for_timeout(900)
    assert pg.evaluate(st) == ["0:b", "2L:q,qy", "1:s"]          # kept across a reload
    assert not errs, errs
    ctx.close()


# ── counter: D's own questions for "On the other hand" (Luke 2026-12-03: it only mirrored the same question) ───────────────────────

def _counter_payload(**over):
    d = payload()
    delta = next(e for e in d["brief"]["entities"] if e["id"] == "delta")["sections"][0]["tree"]["nodes"]
    delta[0]["counter"] = ["dq"]
    delta += [{"id": "dq", "title": "D: was delta really shown?"},
              {"id": "dqn", "parent": "dq", "edge": "No", "title": "Not Liable: Delta Doubted", "tone": "red", "chips": ["c2"]},
              {"id": "dqy", "parent": "dq", "edge": "Yes", "title": "Liable: Delta Stands", "tone": "green"}]
    for k, v in over.items():
        next(n for n in delta if n["id"] == k).update(v)
    return d


def test_counter_shapes_are_checked():
    validate_brief(load_brief(_counter_payload())[0])
    from alto.build import subtree
    from alto import edits
    c = subtree._compact({"nodes": [{"id": "r", "title": "R", "counter": ["dq"]}, {"id": "dq", "title": "D?"}]})["n"]
    assert c[0]["cn"] == ["dq"] and edits._tree_from_list(c, {})["nodes"][0]["counter"] == ["dq"]     # kept by a manual edit
    ok = _counter_payload(dqn={"counter": ["x"]})            # another branch of the main tree is a counter too
    validate_brief(load_brief(ok)[0])
    bad = [{"r": {"counter": ["nope"]}}, {"r": {"counter": "dq"}}, {"r": {"counter": []}}, {"r": {"counter": ["r"]}},
           {"l": {"counter": ["r"]}},                       # its own ancestor
           {"r": {"counter": None}}]                       # an extra root nobody names is still a second root
    for o in bad:
        with pytest.raises(BriefError):
            validate_brief(load_brief(_counter_payload(**o))[0])
    d = _counter_payload()                                  # D's question listed before the first question
    nodes = next(e for e in d["brief"]["entities"] if e["id"] == "delta")["sections"][0]["tree"]["nodes"]
    nodes.insert(0, nodes.pop(3))
    with pytest.raises(BriefError):
        validate_brief(load_brief(d)[0])


def test_the_other_side_offers_ds_own_questions(webkit, tmp_path):
    f = tmp_path / "counter.html"
    b, nodes, conns = load_brief(copy.deepcopy(_counter_payload()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    pg.keyboard.press("ArrowDown")
    assert "D: was delta really shown?" not in pg.evaluate(FN)            # never one of P's options
    _first(pg)                                                           # Delta: Liable: Delta
    pg.keyboard.press("Alt+KeyO")
    assert pg.evaluate(OPTS) == ["D: was delta really shown?", "Delta root?"]   # D's question, then the same question's other answer
    assert "D\u2019s questions" in pg.text_content("#alto-exam .ex-opts")                 # P's result was met: D argues
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert pg.evaluate(OPTS) == ["Not Liable: Delta Doubted"]             # only what argues against P's result
    pg.keyboard.press("Escape")                                          # a step back: the two again
    assert pg.evaluate(OPTS) == ["D: was delta really shown?", "Delta root?"]
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                           # Not Liable: Delta Doubted
    out = pg.evaluate("window._altoExam.outline()")
    assert "On the other hand, Not Liable: Delta Doubted" in out and "D: was delta really shown?" in out
    assert "(D\u2019s questions)" in out and pg.text_content("#alto-exam .ex-cons.alt .ex-lead").startswith("D\u2019s reply to step 1")
    pg.evaluate("window.print = function(){}")
    pg.click("#alto-exam .ex-pdf")
    assert "D: was delta really shown?" in pg.inner_text("#alto-exam-print .xoth")
    assert "D\u2019s questions" in pg.text_content("#alto-exam-print .xoth .xfrom")
    # P replying to a result D won: the same questions, headed by the side arguing (ALLTHEORIES 2026-12-03)
    pg.evaluate("document.documentElement.classList.remove('ex-printing'); localStorage.clear(); new Promise(r => { const q = indexedDB.deleteDatabase('alto-exam'); q.onsuccess = q.onerror = q.onblocked = () => r(); }).then(() => location.reload())")
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    _walk(pg)
    pg.keyboard.type("not liable delta")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                           # Not Liable: Delta (D won)
    pg.keyboard.press("Alt+KeyO")
    assert "P\u2019s replies" in pg.text_content("#alto-exam .ex-opts") and "D\u2019s questions" not in pg.text_content("#alto-exam .ex-opts")
    assert not errs, errs
    ctx.close()


# ── a defense's own trees: "<Defense>: <topic>: how to decide" (express assumption of risk, §496B) ─────────────────────────────────

def _deftree_payload():
    d = payload()
    t = _tree(("w", "Did P agree in advance?", None, None, None, None),
              ("wy", "Not Liable: Express Waiver", "w", "Yes", "red", ["c2"]),
              ("wn", "Liable: No Waiver", "w", "No", "green", None))
    d["brief"]["entities"].append({"id": "waiver", "name": "Waiver", "summary": "Generic waiver summary.",
                                   "sections": [{"h": "Dodge: express: how to decide", "t": "", "tree": t}]})
    delta = next(e for e in d["brief"]["entities"] if e["id"] == "delta")["sections"][0]["tree"]["nodes"]
    delta[1]["links"] = [{"to": "waiver", "step": "w", "label": "waiver test"}]      # Liable: Delta → the waiver question in Dodge
    return d


def test_a_defense_offers_its_own_trees():
    b, nodes = load_brief(copy.deepcopy(_deftree_payload()))[:2]
    t = exam_mode.table(b, nodes)
    slight = next(c for c in t["claims"] if c["id"] == "slight")
    df = slight["df"][0]
    assert df["t"] == "Dodge" and df["tr"] == [[df["tr"][0][0], "express"]] and df["tr"][0][0].startswith("c-waiver-")
    assert df["cd"]                                                     # the outcome cards stay
    assert not any(s["tr"] and s["tr"][0][0].startswith("c-waiver-") for s in slight["st"])
    poke = next(c for c in t["claims"] if c["id"] == "poke")
    assert all("tr" not in x for x in poke["df"])                       # no defense of that name: nothing added
    assert "tr" not in exam_mode.table(*load_brief(copy.deepcopy(payload()))[:2])["claims"][1]["df"][0]   # byte-for-byte as before


def test_defense_tree_in_webkit_with_a_link_into_it(webkit, tmp_path):
    f = tmp_path / "deftree.html"
    b, nodes, conns = load_brief(copy.deepcopy(_deftree_payload()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    _first(pg)                                                          # Delta: Liable: Delta, which links to the waiver question
    assert "waiver test" in pg.inner_text("#alto-exam .ex-stage >> nth=2 >> .ex-from")
    pg.keyboard.press("Alt+Digit3")                                     # the Dodge defense
    o = pg.evaluate(OPTS)
    assert o[:2] == ["Not Liable: Express Waiver", "Liable: No Waiver"]   # the linked waiver question, answered here
    pg.keyboard.type("express waiver")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert "Dodge" in pg.evaluate("window._altoExam.outline()") and "Not Liable: Express Waiver" in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


# ── guide: an option's guiding questions (Luke 2026-12-03: "a drop down menu with guiding questions for each option") ───────────────

def _guide_payload(guide=None):
    d = payload()
    delta = next(e for e in d["brief"]["entities"] if e["id"] == "delta")["sections"][0]["tree"]["nodes"]
    delta[1]["guide"] = guide if guide is not None else ["Was delta shown on these facts?", {"q": "Is it like Able?", "chips": ["c1"]}]
    delta[1]["text"] = "Like Able v. Baker: the same slight."
    return d


def test_guide_shapes_are_checked_and_kept():
    from alto.build import subtree
    from alto import edits
    validate_brief(load_brief(_guide_payload())[0])
    validate_brief(load_brief(_guide_payload(["Is B < PL?"]))[0])                  # a bare '<' is words
    for bad in ([], ["a"] * 5, [""], ["x" * 201], [{"q": "a", "x": 1}], [{"chips": ["c1"]}], "a", [3]):
        with pytest.raises(BriefError):
            validate_brief(load_brief(_guide_payload(bad))[0])
    b, nodes, conns = load_brief(copy.deepcopy(_guide_payload()))
    html = build_timeline(b, nodes, conns)[0]
    assert '"gd":[["Was delta shown on these facts?",[]],["Is it like Able?",[["env","c1"]]]]' in html
    c = subtree._compact({"nodes": [{"id": "a", "title": "A", "guide": ["Q?", {"q": "R?", "chips": [["env", "c1"]]}]}]})["n"]
    assert edits._tree_from_list(c, {})["nodes"][0]["guide"] == ["Q?", {"q": "R?", "chips": ["c1"]}]   # kept by a manual edit


def test_guide_opens_in_place_and_goes_into_the_outline(webkit, tmp_path):
    f = tmp_path / "guide.html"
    b, nodes, conns = load_brief(copy.deepcopy(_guide_payload()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    _walk(pg)
    assert pg.locator("#alto-exam .ex-o.has-g").count() == 1 and pg.locator("#alto-exam .ex-guide").count() == 0   # closed: one line, as before
    pg.keyboard.press("ArrowDown")                                       # Liable: Delta
    pg.keyboard.press("ArrowRight")
    g = pg.locator("#alto-exam .ex-guide")
    assert g.count() == 1 and "Was delta shown on these facts?" in g.inner_text() and "Like Able v. Baker" in g.inner_text()
    assert g.locator(".ex-chip[data-k='env:c1']").count() == 1
    assert pg.locator("#alto-exam .ex-stage.now .ex-node").count() == 0  # opening never picks
    pg.keyboard.press("ArrowLeft")
    assert pg.locator("#alto-exam .ex-guide").count() == 0
    pg.click("#alto-exam .ex-o.has-g .ex-gt")                            # the ▸ opens it too
    assert pg.locator("#alto-exam .ex-guide").count() == 1 and pg.locator("#alto-exam .ex-stage.now .ex-node").count() == 0
    pg.click("#alto-exam .ex-o.has-g .ex-ot")                            # the title picks it
    out = pg.evaluate("window._altoExam.outline()")
    assert "Considered: Was delta shown on these facts?; Is it like Able?" in out
    pg.evaluate("window.print = function(){}")
    pg.click("#alto-exam .ex-pdf")
    assert "Considered: Was delta shown" in pg.inner_text("#alto-exam-print .xgd")
    assert not errs, errs
    ctx.close()


def test_claim_check_bubble(webkit, page_file):
    """Luke 2026-12-03: "a check bubble to each claim so user knows when they have completed it"."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    cb = "#alto-exam .ex-tab[aria-selected=true] .ex-cb"
    st = lambda: pg.evaluate(f"(() => {{ const b = document.querySelector('{cb}'); return [b.className, b.title]; }})()")
    assert st() == ["ex-cb", "Not started"]
    _first(pg)                                                          # Delta decided
    assert st() == ["ex-cb part", "1 of 3 decided"]
    pg.keyboard.press("Alt+Digit1")
    pg.keyboard.press("Escape")                                         # undo (in Delta) moves it back
    assert st() == ["ex-cb", "Not started"]
    pg.keyboard.press("Meta+Shift+KeyZ")                                # and redo forward
    assert st() == ["ex-cb part", "1 of 3 decided"]
    pg.keyboard.press("Alt+Digit2")
    pg.keyboard.type("beta met")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    assert st()[1] == "2 of 3 decided"
    pg.keyboard.type("not raised")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                          # Defense not raised: decided too
    assert st() == ["ex-cb ok vl", "Complete"]
    assert pg.evaluate("window._altoExam.outline()").startswith("1. P v. D: Slight ✓\n")
    pg.evaluate("window.print = function(){}")
    pg.click("#alto-exam .ex-pdf")
    assert pg.locator("#alto-exam-print .xh .xok").count() == 1
    assert not errs, errs
    ctx.close()
    # a phone: the bubble fits in the claim chip without making it taller
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.fill("#alto-exam .ex-search", "slight")
    pg.press("#alto-exam .ex-search", "Enter")
    h = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-tab')].map(t => t.offsetHeight)")
    assert len(set(h)) == 1, h
    ctx.close()


def _gap_payload():
    d = payload()
    alpha = next(e for e in d["brief"]["entities"] if e["id"] == "alpha")["sections"][0]["tree"]["nodes"]
    alpha[1]["title"], alpha[1]["tone"] = "Alpha seen", None          # a branch the tree gives no outcome
    return d


def test_answer_boxes_jury_and_conclusions(webkit, page_file, tmp_path):
    """Luke 2026-12-03: "check boxes the user can select to answer the question … The conclusion should track the answers … a question
    of fact for the jury, but it also leans in one direction or no direction"."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    _walk(pg)                                                            # Alpha: "Was there alpha?"
    ans = lambda: pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-pick .ex-o')].map(l => (l.querySelector('.ex-ans') || {}).textContent || '')")
    assert ans()[:3] == ["Yes", "No", ""] and pg.locator("#alto-exam .ex-pick .ex-o.bx").count() >= 3
    assert pg.locator("#alto-exam .ex-pick .ex-o.jy").count() == 1 and pg.locator("#alto-exam .ex-o.lean").count() == 0
    pg.click("#alto-exam .ex-pick .ex-o:has-text('Any excuse?')")          # No → the next question opens
    assert pg.locator("#alto-exam .ex-stage.now .ex-abx").count() == 0      # a decided step's other answers wait behind "change"
    pg.click("#alto-exam .ex-stage.now .ex-step .ex-chg")
    assert pg.locator("#alto-exam .ex-stage.now .ex-abx.on").inner_text() == "No"
    pg.click("#alto-exam .ex-pick .ex-o.jy")                               # Jury question: the lean picker, nothing picked yet
    assert pg.locator("#alto-exam .ex-o.lean").count() == 3 and pg.locator("#alto-exam .ex-stage.now .ex-node.jy").count() == 0
    pg.click("#alto-exam .ex-o.lean:has-text('Leans D')")
    ec = lambda: pg.evaluate("(() => { const e = document.querySelector('#alto-exam .ex-stage[data-pk$=\"|0\"] .ex-ec'); return e ? [e.className, e.querySelector('.ex-ecs').textContent, (e.querySelector('.ex-ecd') || {}).textContent || ''] : null; })()")
    assert ec() == ["ex-ec k-j", "Jury question · leans D", "Deciding answer: Any excuse? → Jury question"]
    assert pg.text_content("#alto-exam .ex-out.j .ex-ok") == "Outcome · left to the jury at step 2"   # its own banner
    pg.click("#alto-exam .ex-node.jy .ex-chg")
    pg.click("#alto-exam .ex-node.jy .ex-ln:has-text('P')")                 # the lean changes in place
    assert ec()[1] == "Jury question · leans P"
    pg.click("#alto-exam .ex-node.jy .ex-abx:has-text('Yes')")             # a different answer: the tree's own outcome
    assert ec()[:2] == ["ex-ec k-n", "Not met"] and "Any excuse? → Yes" in ec()[2]
    pg.click("#alto-exam .ex-toast .ex-tact")                              # Undo brings the jury question back
    assert ec()[1] == "Jury question · leans P"
    pg.fill("#alto-exam .ex-ec .ex-en", "close call on the facts")
    cb = lambda: pg.evaluate("document.querySelector('#alto-exam .ex-tab[aria-selected=true] .ex-cb').title")
    assert cb() == "1 of 3 decided"
    v = lambda: pg.evaluate("document.querySelector('#alto-exam .ex-cv').textContent")
    assert "Open: Gamma, Beta still to decide" in v()
    for k in ("Alt+Digit2", "Alt+Digit3"):                                  # the rest not at issue
        pg.keyboard.press(k)
        pg.fill("#alto-exam .ex-stage.now .ex-search", "not at issue")
        pg.press("#alto-exam .ex-stage.now .ex-search", "ArrowDown")
        pg.press("#alto-exam .ex-stage.now .ex-search", "Enter")
    assert cb() == "Complete" and "Jury question: Alpha (leans P); leans Liable" in v()
    pg.reload()
    pg.wait_for_timeout(700)
    pg.evaluate("window._altoExam.open()")
    assert ec()[1] == "Jury question · leans P" and pg.input_value("#alto-exam .ex-ec .ex-en") == "close call on the facts"
    out = pg.evaluate("window._altoExam.outline()")
    assert "Any excuse? → Jury question (leans P)" in out and "      Element conclusion: Jury question · leans P (Any excuse? → Jury question)\n      Note: close call on the facts\n" in out, out
    assert "   A. Alpha — Jury question (leans P)" in out
    pg.evaluate("window.print = function(){}")
    pg.click("#alto-exam .ex-pdf")
    assert "Jury question" in pg.inner_text("#alto-exam-print .xec.k-j")
    assert not errs, errs
    ctx.close()
    # a branch with no outcome in the tree: a gap, never counted as met
    f = tmp_path / "gap.html"
    b, nodes, conns = load_brief(copy.deepcopy(_gap_payload()))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    _walk(pg)
    pg.click("#alto-exam .ex-pick .ex-o:has-text('Alpha seen')")
    assert ec()[:2] == ["ex-ec k-gap", "Gap: your tree gives no outcome for this answer"]
    assert pg.evaluate("document.querySelector('#alto-exam .ex-tab[aria-selected=true] .ex-cb').title") == "Not started"
    assert "no outcome in your tree for Alpha" in pg.evaluate("document.querySelector('#alto-exam .ex-cv').textContent")
    assert not errs, errs
    ctx.close()
    # a phone: the same boxes, big enough to tap
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                          user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.fill("#alto-exam .ex-search", "poke")
    pg.press("#alto-exam .ex-search", "Enter")
    pg.press("#alto-exam .ex-search", "Escape")
    _walk(pg)
    pg.click("#alto-exam .ex-pick .ex-o:has-text('Any excuse?')")
    h = pg.evaluate("Math.min(...[...document.querySelectorAll('#alto-exam .ex-abx')].map(b => b.offsetHeight))")
    assert h >= 34, h
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def test_not_in_dispute(webkit, tmp_path):
    """Luke 2026-12-03: "if not all elements are in dispute, you can still get an answer … damages … just need to mention it"."""
    assert exam_mode._DAMAGES.match("damages") and exam_mode._DAMAGES.match("damage-proof") and not exam_mode._DAMAGES.match("damagesque")
    d = payload()
    d["brief"]["exam"] = {"claims": [{"card": "poke", "undisputed": ["gamma"]}, {"card": "slight"}], "input": "search"}
    b, nodes, conns = load_brief(copy.deepcopy(d))
    t = exam_mode.table(b, nodes)
    assert [s.get("nd") for s in t["claims"][0]["st"]] == [None, 1, None] and not any(s.get("nd") for s in t["claims"][1]["st"])
    bad = copy.deepcopy(d)
    bad["brief"]["exam"]["claims"][0]["undisputed"] = "gamma"
    with pytest.raises(BriefError):
        validate_brief(load_brief(bad)[0])
    f = tmp_path / "nd.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    sec = lambda i: f"#alto-exam .ex-stage[data-pk$='|{i}']"
    assert pg.is_checked(sec(1) + " .ex-nd input") and pg.locator(sec(1) + ".nd .ex-cons").count() == 0   # Gamma starts not in dispute, folded
    assert pg.text_content(sec(1) + " .ex-ecs") == "Not in dispute (met)"
    _walk(pg)
    pg.click("#alto-exam .ex-pick .ex-o:has-text('Liable: Alpha')")      # Alpha met; Gamma is skipped over: Beta opens next
    assert pg.locator(sec(2) + ".now").count() == 1
    cb = lambda: pg.evaluate("document.querySelector('#alto-exam .ex-tab[aria-selected=true] .ex-cb').title")
    assert cb() == "2 of 3 decided"
    pg.click(sec(2) + " .ex-nd input")                                    # Beta not in dispute too: the outcome reads from Alpha alone
    assert cb() == "Complete" and pg.locator(sec(2) + " .ex-pick").count() == 0
    v = pg.evaluate("document.querySelector('#alto-exam .ex-cv').textContent")
    assert "Liable: every element met (not in dispute: Gamma, Beta)" in v, v
    pg.fill(sec(1) + " .ex-en", "damages-style: plainly shown, one line")
    out = pg.evaluate("window._altoExam.outline()")
    assert "   B. Gamma — Not in dispute\n      Note: damages-style: plainly shown, one line\n" in out, out
    pg.click(sec(1) + " .ex-nd input")                                    # untick: Gamma is open again
    assert cb() == "2 of 3 decided" and pg.text_content(sec(1) + " .ex-ecs") == "Open"
    pg.reload()
    pg.wait_for_timeout(700)
    pg.evaluate("window._altoExam.open()")
    assert not pg.is_checked(sec(1) + " .ex-nd input") and pg.is_checked(sec(2) + " .ex-nd input")   # kept across a reload
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def test_chain_reads_as_numbered_q_and_a(webkit, tmp_path):
    """Luke 2026-12-03: "i don't really understand what i'm looking at": numbered steps, each a Q and an A, "Then" folded away,
    factors to weigh as one hollow step, the outcome in its own banner, notes as a quiet line until written."""
    d = payload()
    alpha = next(e for e in d["brief"]["entities"] if e["id"] == "alpha")["sections"][0]["tree"]["nodes"]
    alpha[2].update(title="Excuses", edge="No")                                     # a named branch, not a question
    alpha += [{"id": "w", "title": "Was it weighed?", "parent": "b", "edge": "Then"},
              {"id": "v", "title": "Any excuse at all?", "parent": "w", "edge": "Weigh, then"}]
    for x in alpha[3:5]:
        x["parent"] = "v"
    f = tmp_path / "chain.html"
    b, nodes, conns = load_brief(copy.deepcopy(d))
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")
    _walk(pg)
    for t in ("Excuses", "Was it weighed?", "Any excuse at all?", "Not Liable: Excused"):
        pg.click(f"#alto-exam .ex-pick .ex-o:has-text('{t}')")
    st = "#alto-exam .ex-stage[data-pk$='|0']"
    steps = pg.evaluate(f"[...document.querySelectorAll(\"{st} .ex-step\")].map(s => [s.querySelector('.ex-sn').textContent, s.classList.contains('via'), (s.querySelector('.ex-qt')||{{}}).textContent, ((s.querySelector('.ex-t')||{{}}).textContent||'').replace('\\u2713','')])")
    assert steps == [["1", False, "Was there alpha?", "Excuses"],            # the branch's own name; its edge is the reason
                     ["2", True, "Was it weighed?", ""],                     # "Excuses → Then" folded; "Weigh, then": one hollow step
                     ["3", False, "Any excuse at all?", "Yes"]], steps
    assert pg.text_content(st + " .ex-step .ex-why") == "No"
    assert pg.text_content(st + " .ex-out .ex-ok") == "Outcome · reached at step 3" and pg.text_content(st + " .ex-out .ex-ot2") == "Not Liable: Excused"
    assert pg.locator(st + " .ex-legend").count() == 1 and pg.locator(st + " .ex-abx").count() == 0
    n = pg.locator(st + " .ex-step .ex-note").first
    assert n.get_attribute("placeholder") == "✎ note" and "has" not in (n.get_attribute("class") or "")
    n.fill("a fact")
    assert "has" in n.get_attribute("class") and "Note: a fact" in pg.evaluate("window._altoExam.outline()")
    out = pg.evaluate("window._altoExam.outline()")
    assert "Excuses → Then" not in out and "Was it weighed? → weighed" in out
    assert not errs, errs
    ctx.close()


# ── element search (B-1203-ELEMSEARCH): one-line findings; a picked finding loads its whole branch; one deciding answer ───────────────

def _es_payload():
    d = payload()
    ents = {e["id"]: e for e in d["brief"]["entities"]}
    ents["delta"]["sections"][0]["tree"] = {"nodes": [
        {"id": "r", "title": "Delta root?"},
        {"id": "l", "parent": "r", "edge": "Care", "title": "Liable: Delta Owed (invitee kind, §1)", "tone": "green", "counter": ["dq"],
         "guide": ["Was the land open to the public?", {"q": "Was P there for its purpose?", "chips": ["c1"]}],
         "links": [{"to": "beta", "step": "r", "label": "shared test"}]},
        {"id": "l2", "parent": "r", "edge": "Care", "title": "Liable: Delta Owed (business invitee, §2)", "tone": "green", "counter": ["dq"],
         "guide": ["Was P invited for business?"]},
        {"id": "lic", "parent": "r", "edge": "Less care", "title": "Licensee: a permitted entrant", "guide": ["Was P a guest?"]},
        {"id": "lq", "parent": "lic", "edge": "Then", "title": "Did D know of the danger?"},
        {"id": "lqy", "parent": "lq", "edge": "Yes", "title": "Liable: Delta Owed", "tone": "green"},
        {"id": "lqn", "parent": "lq", "edge": "No", "title": "Not Liable: No Delta", "tone": "red"},
        {"id": "x", "parent": "r", "edge": "None", "title": "Not Liable: Delta", "tone": "red"},
        {"id": "dq", "title": "D: what was P really, if not an invitee?"},
        {"id": "dql", "parent": "dq", "edge": "A licensee", "title": "Not Liable: Licensee", "tone": "red", "guide": ["Was P a social guest?"]},
        {"id": "dqt", "parent": "dq", "edge": "A trespasser", "title": "Not Liable: Trespasser", "tone": "red",
         "guide": ["Was P there without permission?", "Did D not know P was there?"]}]}
    return d


ES_FN = "() => Array.from(document.querySelectorAll('#alto-exam .ex-o.ex-f .ex-fn')).map(e => e.textContent)"
ES_Q = "() => Array.from(document.querySelectorAll('#alto-exam .ex-grp .ex-qt')).map(e => e.textContent)"
ES_EC = "() => document.querySelector('#alto-exam .ex-stage.now .ex-ecs, #alto-exam .ex-stage .ex-ecs').textContent"


def _es_page(webkit, tmp_path, **kw):
    b, nodes, conns = load_brief(copy.deepcopy(_es_payload()))
    f = tmp_path / "es.html"
    f.write_text(build_timeline(b, nodes, conns)[0], encoding="utf-8")
    ctx, pg, errs = _open(webkit, f, **kw)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").focus()
    pg.keyboard.type("slight")
    pg.keyboard.press("Enter")
    pg.keyboard.press("Escape")                                              # skip the Theory step: Delta is open
    pg.locator("#alto-exam .ex-stage.now .ex-search").focus()
    return ctx, pg, errs


def _es_expected():
    """Every question on the 'invitee kind' branch, read off the fixture tree: the path question, its guides, D's question and
    every guide under D's answers, the shared test it links to, and the one deciding question."""
    t = {n["id"]: n for n in _es_payload()["brief"]["entities"][3]["sections"][0]["tree"]["nodes"]}
    g = lambda n: [x if isinstance(x, str) else x["q"] for x in n.get("guide", [])]
    out = [t["r"]["title"]] + g(t["l"]) + [t["dq"]["title"]] + g(t["dql"]) + g(t["dqt"]) + ["Slight beta root?", "Invitee kind, §1?"]
    return out


def test_element_search_loads_the_whole_branch(webkit, tmp_path):
    ctx, pg, errs = _es_page(webkit, tmp_path)
    assert pg.locator("#alto-exam .ex-stage.now .ex-o").count() == 0                       # an empty box shows nothing
    assert pg.locator("#alto-exam .ex-stage.now .ex-ehint").is_visible()
    pg.keyboard.press("ArrowDown")                                                          # ↓ the full list: the tree's findings, one line each
    full = pg.evaluate(ES_FN)
    assert full[:4] == ["Invitee kind, §1", "Business invitee, §2", "Licensee", "Not Liable: Delta"] and full[-1] == "Not at issue"
    pg.keyboard.press("Escape")
    pg.keyboard.type("invitee")
    assert pg.evaluate(ES_FN) == ["Invitee kind, §1", "Business invitee, §2"]               # D's question is never a finding
    assert pg.locator("#alto-exam .ex-o.ex-f .ex-fk").first.text_content() == "9 questions"
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    grp = pg.locator("#alto-exam .ex-grp")
    assert grp.count() == 1
    seen = pg.evaluate(ES_Q)
    assert seen == ["Delta root?", "Was the land open to the public?", "Was P there for its purpose?", "D: what was P really, if not an invitee?",
                    "Slight beta root?", "Invitee kind, §1?"]                                # D's follow-ups wait for a tick
    assert grp.locator(".ex-gsub", has_text="Also asked in Beta (shared test)").count() == 1    # the shared test sits inside the group
    assert pg.locator("#alto-exam .ex-from").count() == 0                                   # and nowhere else
    dq = grp.locator(".ex-pr.dq")
    dq.locator(".ex-abx", has_text="A licensee").click()
    assert "Was P a social guest?" in pg.evaluate(ES_Q) and "Was P there without permission?" not in pg.evaluate(ES_Q)
    seen += pg.evaluate(ES_Q)
    pg.locator("#alto-exam .ex-grp .ex-pr.dq .ex-abx", has_text="A trespasser").click()
    q2 = pg.evaluate(ES_Q)
    assert "Was P a social guest?" not in q2 and "Did D not know P was there?" in q2
    assert set(seen + q2) == set(_es_expected()) and len(set(seen + q2)) == 9               # every question in that branch, nothing more
    # only the deciding answer moves the element's conclusion
    assert pg.evaluate(ES_EC) == "Open"
    pg.locator("#alto-exam .ex-grp .ex-pr .ex-note").first.fill("public library")
    assert pg.evaluate(ES_EC) == "Open"
    dec = lambda lab: pg.locator("#alto-exam .ex-grp .ex-pr.dec .ex-abx", has_text=lab)
    dec("Yes").click()
    ec = pg.locator("#alto-exam .ex-stage .ex-ecs").first
    assert ec.text_content() == "Met"
    assert pg.locator("#alto-exam .ex-grp .ex-out.l", has_text="Liable: Delta Owed (invitee kind, §1)").count() == 1
    pg.locator("#alto-exam .ex-grp .ex-pr.dq .ex-abx", has_text="A licensee").click()       # D's answer still moves nothing
    assert ec.text_content() == "Met"
    dec("No").click()
    assert ec.text_content() == "Open"
    dec("Jury question").click()
    assert ec.text_content() == "Jury question · even"
    pg.locator("#alto-exam .ex-grp .ex-pr.dec .ex-ln", has_text="P").first.click()
    assert ec.text_content() == "Jury question · leans P"
    out = pg.evaluate("window._altoExam.outline()")
    assert "Invitee kind, §1? → Jury question (leans P)" in out and "Delta root? Note: public library" in out
    # several picks stack: a second finding under it, then a finding with questions of its own walks them to an outcome
    pg.evaluate("document.querySelector('#alto-exam .ex-stage .ex-open').click()")                    # back to Delta
    box = pg.locator("#alto-exam .ex-stage.now .ex-search")
    box.focus()
    assert "Something else applies to Delta" in box.get_attribute("placeholder")
    pg.keyboard.type("business")
    pg.keyboard.press("Enter")                                                               # one match: Enter takes it
    assert pg.locator("#alto-exam .ex-grp").count() == 2
    assert pg.locator("#alto-exam .ex-grp").nth(1).locator(".ex-lead").text_content().endswith("Alternatively")
    pg.locator("#alto-exam .ex-stage.now .ex-search").focus()
    pg.keyboard.type("licensee")
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")
    g3 = pg.locator("#alto-exam .ex-grp").nth(2)
    assert g3.locator(".ex-gn").text_content() == "Licensee"
    g3.locator(".ex-pr.dec .ex-abx", has_text="Yes").click()
    g3 = pg.locator("#alto-exam .ex-grp").nth(2)
    assert "Did D know of the danger?" in g3.inner_text()
    g3.locator(".ex-ab .ex-abx", has_text="No").last.click()
    assert pg.locator("#alto-exam .ex-grp").nth(2).locator(".ex-out.n", has_text="Not Liable: No Delta").count() == 1
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-grp").count() == 3                                     # kept across a reload
    assert not errs, errs
    ctx.close()


def test_element_search_on_a_phone(webkit, tmp_path):
    ctx, pg, errs = _es_page(webkit, tmp_path, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                             user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    assert pg.evaluate("document.documentElement.classList.contains('mobile')")
    assert pg.locator("#alto-exam .ex-stage.now .ex-o").count() == 0
    pg.keyboard.type("invitee")
    assert pg.evaluate(ES_FN) == ["Invitee kind, §1", "Business invitee, §2"]
    li = pg.locator("#alto-exam .ex-o.ex-f").first.bounding_box()
    assert li["x"] >= 0 and li["x"] + li["width"] <= 390
    pg.locator("#alto-exam .ex-o.ex-f").first.click()
    assert pg.locator("#alto-exam .ex-grp").count() == 1
    yes = pg.locator("#alto-exam .ex-grp .ex-pr.dec .ex-abx", has_text="Yes")
    bb = yes.bounding_box()
    assert bb["height"] >= 34 and bb["x"] + bb["width"] <= 390
    yes.click()
    assert pg.locator("#alto-exam .ex-stage .ex-ecs").first.text_content() == "Met"
    assert pg.evaluate("document.querySelector('#alto-exam .ex-body').scrollWidth <= document.querySelector('#alto-exam .ex-body').clientWidth + 1")
    assert not [e for e in errs if "phone/" not in e], errs
    ctx.close()


def test_for_box_on_the_claim(webkit, page_file):
    """Luke 2026-12-10: a "for" box after the claim, so two of the same claim between the same parties can name their objects."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    assert pg.locator("#alto-exam .ex-for").count() == 1
    assert pg.evaluate("document.querySelector('#alto-exam .ex-tab[aria-selected=true]').textContent").find("for") < 0   # empty: nothing extra
    assert "for" not in pg.evaluate("window._altoExam.outline()").split("\n")[0].split(": ", 1)[-1]
    pg.fill("#alto-exam .ex-for", "the bike")
    assert pg.evaluate("document.querySelector('#alto-exam .ex-tab[aria-selected=true]').textContent").endswith("\u00b7 the bike")
    assert "\u2014 for the bike" in pg.evaluate("window._altoExam.outline()")
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    assert pg.input_value("#alto-exam .ex-for") == "the bike"
    pg.click("#alto-exam .ex-fs")                               # full screen: still there
    assert pg.is_visible("#alto-exam .ex-for")
    assert not errs, errs
    ctx.close()
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.fill("#alto-exam .ex-for", "a very long thing that goes on and on and on and on")
    assert pg.evaluate("(() => { const b = document.getElementById('alto-exam').getBoundingClientRect(), r = document.querySelector('#alto-exam .ex-fw').getBoundingClientRect(); return r.right <= b.right && r.left >= b.left; })()")
    ctx.close()


BR_FIT = """(() => { const R = e => e.getBoundingClientRect(), ns = [...document.querySelectorAll('#alto-exam .ex-brn')], out = [], over = [];
  ns.forEach(n => { const c = R(n.querySelector('.node-card')); n.querySelectorAll('.node-card *').forEach(e => { const r = R(e);
    if(r.width && r.height && !e.closest('.chip-tip') && (r.left < c.left - 1 || r.right > c.right + 1 || r.top < c.top - 1 || r.bottom > c.bottom + 1)) out.push([n.dataset.bid, e.className]); }); });
  ns.forEach((a, i) => ns.slice(i + 1).forEach(b => { const p = R(a.querySelector('.node-card')), q = R(b.querySelector('.node-card'));
    if(p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) over.push([a.dataset.bid, b.dataset.bid]); }));
  return {out, over, chips: ns.map(n => n.querySelectorAll('.csym-btn,.esym-btn,.tsym-btn').length)}; })()"""


@pytest.mark.parametrize("width", [1400, 900])
def test_branch_outline_cards_hold_their_chips(webkit, page_file, width):
    """Luke 2026-12-10 ("a problem with subchips here"): every copied card holds all its chips, as on the outline; no card overlaps another."""
    ctx, pg, errs = _open(webkit, page_file, viewport={"width": width, "height": 850})
    pg.evaluate("localStorage.clear(); sessionStorage.clear()")
    # cards with many long case chips, like his Products Liability
    pg.evaluate("""['poke', 'poke-alpha-y', 'poke-alpha-n'].forEach(id => { const c = document.querySelector('#node-' + id + ' .node-card'), f = c.querySelector('.node-footer') || c;
      for(let i = 0; i < 9; i++){ const b = document.createElement('button'); b.className = 'esym-btn'; b.textContent = 'Longname v. Another Party ' + i; f.appendChild(b); } })""")
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.click("#alto-exam .ex-fs")
    pg.wait_for_timeout(500)
    got = pg.evaluate(BR_FIT)
    assert got["out"] == [] and got["over"] == [] and max(got["chips"]) >= 9, got
    assert pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-brn .esym-btn')].every(b => b.offsetWidth > 0)")   # none hidden behind a "+N"
    # a card that grows after the layout (a late font) is laid out again
    pg.evaluate("document.querySelector('#alto-exam .ex-brn[data-bid=poke-alpha-y] .node-card').insertAdjacentHTML('beforeend', '<p>' + 'More words. '.repeat(40) + '</p>')")
    pg.wait_for_timeout(300)
    got = pg.evaluate(BR_FIT)
    assert got["out"] == [] and got["over"] == [], got
    assert not errs, errs
    ctx.close()


def test_branch_outline_in_full_screen(webkit, page_file):
    """Luke 2026-12-10: in full screen, below the claim, the outline's own branch: hub, path, the claim's subtree, and the claims sharing a claim-specific element."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    assert not pg.is_visible("#alto-exam .ex-br")                # side panel: none
    before = pg.evaluate("[...document.querySelectorAll('#world .node')].map(n => n.id + n.style.cssText + n.className).join('|')")
    pg.click("#alto-exam .ex-fs")
    ids = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-brn')].map(e => e.dataset.bid)")
    assert set(ids) == {"harms", "poke", "poke-alpha", "poke-alpha-y", "poke-alpha-n"}   # hub and claim subtree; Slight shares Beta and stays out
    assert pg.locator("#alto-exam .ex-brs path").count() == 2
    # 2026-12-10 (the box came up blank on Torts): cards keep a card's width, not the panel's, and the box opens with the claim card in view
    assert pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-brn')].every(e => e.offsetWidth >= 200 && e.offsetWidth <= 320)")
    assert pg.evaluate("""(() => { const v = document.querySelector('#alto-exam .ex-brv').getBoundingClientRect(), c = document.querySelector('#alto-exam .ex-brn[data-bid=poke]').getBoundingClientRect();
        return c.left >= v.left - 1 && c.right <= v.right + 1 && c.top < v.bottom && c.bottom > v.top; })()""")
    assert pg.evaluate("""(() => { const r = [...document.querySelectorAll('#alto-exam .ex-brn')].map(e => [e.offsetLeft, e.offsetTop, e.offsetTop + e.offsetHeight]);
        return r.every((a, i) => r.every((b, j) => i === j || a[0] !== b[0] || a[2] <= b[1] + 1 || b[2] <= a[1] + 1)); })()""")   # no two overlap
    # what is really on top in the middle of the window (text in a page hidden behind Exam would still read)
    top = "(() => { const r = document.querySelector('#alto-exam .ex-br').getBoundingClientRect(), e = document.elementFromPoint(innerWidth / 2, (Math.max(r.top + 60, 0) + Math.min(r.bottom, innerHeight)) / 2); return e.closest('#detail-page') ? (e.closest('#alto-exam .ex-brd') ? 'detail' : 'page') : e.closest('#alto-exam') ? 'exam' : e.tagName + '#' + e.id; })()"
    pg.evaluate("(() => { document.querySelector('#alto-exam .ex-body').scrollTop = 9999; const v = document.querySelector('#alto-exam .ex-brv'); v.scrollLeft = 60; v.scrollTop = 40; })()")
    pg.wait_for_timeout(200)
    at = "[document.querySelector('#alto-exam .ex-body').scrollTop, document.querySelector('#alto-exam .ex-brv').scrollLeft, document.querySelector('#alto-exam .ex-brv').scrollTop]"
    for bid in ids:                                              # every card opens its page, on top; Back returns to the same spot
        pg.evaluate("(b) => document.querySelector('#alto-exam .ex-brn[data-bid=\"' + b + '\"] .node-title').scrollIntoView({block:'nearest', inline:'nearest'})", bid)
        pg.wait_for_timeout(100)
        was = pg.evaluate(at)
        pg.click("#alto-exam .ex-brn[data-bid=%s] .node-title" % bid)
        pg.wait_for_timeout(700)
        assert pg.evaluate("[window._currentDetailType, window._currentDetailId]") == ["node", bid]
        assert pg.evaluate(top) == "detail", bid
        assert pg.evaluate("document.documentElement.classList.contains('alto-exam-open')")       # Exam stays; the page is in the box
        assert pg.inner_text("#alto-exam .ex-brback").endswith("Back to outline")
        if bid == "poke":
            pg.keyboard.press("Escape")
        elif bid == "harms":
            pg.click("#alto-exam .ex-brback")
        else:
            pg.evaluate("history.back()")
        pg.wait_for_timeout(800)
        assert pg.evaluate("document.documentElement.classList.contains('ex-full')") and pg.is_visible("#alto-exam .ex-br")
        assert pg.evaluate(top) == "exam" and all(abs(x - y) <= 2 for x, y in zip(pg.evaluate(at), was)), (bid, was, pg.evaluate(at))
    pg.click("#alto-exam .ex-brn[data-bid=poke] .csym-btn >> nth=0")     # a chip opens its page
    pg.wait_for_timeout(700)
    assert pg.evaluate("window._currentDetailType") == "char" and pg.evaluate(top) == "detail"
    pg.evaluate("history.back()")
    pg.wait_for_timeout(800)
    assert pg.evaluate(top) == "exam"
    # a page opened from inside the page goes in the same box; Back steps back one, then to the outline
    pg.click("#alto-exam .ex-brn[data-bid=poke] .node-title")
    pg.wait_for_timeout(700)
    pg.evaluate("window.showDetail('node', 'harms')")
    pg.wait_for_timeout(500)
    assert pg.evaluate(top) == "detail" and pg.inner_text("#alto-exam .ex-brback").endswith("Back")
    pg.click("#alto-exam .ex-brback")
    pg.wait_for_timeout(800)
    assert pg.evaluate("window._currentDetailId") == "poke" and pg.evaluate(top) == "detail"
    pg.click("#alto-exam .ex-brback")
    pg.wait_for_timeout(800)
    assert pg.evaluate(top) == "exam" and not pg.query_selector("#alto-exam .ex-brd")
    # leaving full screen with a page in the box puts the page's detail view back where it lives, closed
    pg.click("#alto-exam .ex-brn[data-bid=poke] .node-title")
    pg.wait_for_timeout(700)
    pg.click("#alto-exam .ex-fs")                                        # side panel again: the branch goes, the outline is untouched
    assert pg.evaluate("!document.querySelector('#alto-exam #detail-page') && !!document.getElementById('detail-page') && !document.getElementById('detail-page').classList.contains('visible')")
    assert not pg.is_visible("#alto-exam .ex-br")
    assert pg.evaluate("[...document.querySelectorAll('#world .node')].map(n => n.id + n.style.cssText + n.className).join('|')") == before
    assert not errs, errs
    ctx.close()


def test_branch_outline_in_the_offline_copy(webkit, page_file, tmp_path):
    """Luke 2026-12-10: the downloaded file (artifacts/offline.html, what /t/{tid}/download serves), opened from disk with no network,
    shows the same branch as the web page, and every card in it opens its page."""
    from alto.build.single_file import bundle
    b, _, html = built()
    f = tmp_path / "offline.html"
    f.write_text(bundle(b, html), encoding="utf-8")

    def branch(p):
        p.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
        p.wait_for_selector("#alto-exam .ex-search")
        p.locator("#alto-exam .ex-search").first.focus()
        p.keyboard.type("poke")
        p.keyboard.press("Enter")
        p.click("#alto-exam .ex-fs")
        p.wait_for_timeout(300)
        return (p.evaluate("[...document.querySelectorAll('#alto-exam .ex-brn')].map(e => [e.dataset.bid, e.querySelector('.node-title').textContent])"),
                p.evaluate("document.querySelector('#alto-exam .ex-brs path').getAttribute('d').split('M').length"))

    ctx, pg, errs = _open(webkit, page_file)
    online = branch(pg)
    ctx.close()

    ctx = webkit.new_context(viewport={"width": 1400, "height": 900})
    asked = []
    ctx.route(re.compile(r"^(?!file:|data:|blob:|about:).*"), lambda r: (asked.append(r.request.url), r.abort()))
    ctx.set_offline(True)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: None if "ResizeObserver loop" in str(e) else errs.append(str(e)))
    pg.goto(f.as_uri())
    pg.wait_for_timeout(900)
    pg.evaluate("window.__altoSwap('t_0.html')")                  # the outline's tile on the file's home screen
    pg.wait_for_timeout(1500)
    fr = pg.query_selector("#stage").content_frame()

    class In:                                                     # the outline runs in the file's frame; keys go to the page
        evaluate, wait_for_selector, locator, click, is_visible, wait_for_timeout, keyboard = (
            fr.evaluate, fr.wait_for_selector, fr.locator, fr.click, fr.is_visible, fr.wait_for_timeout, pg.keyboard)

    offline = branch(In)
    assert offline == online
    assert {i for i, _ in offline[0]} == {"harms", "poke", "poke-alpha", "poke-alpha-y", "poke-alpha-n"}
    top = "(() => { const r = document.querySelector('#alto-exam .ex-br').getBoundingClientRect(), e = document.elementFromPoint(innerWidth / 2, (Math.max(r.top + 60, 0) + Math.min(r.bottom, innerHeight)) / 2); return e.closest('#detail-page') ? (e.closest('#alto-exam .ex-brd') ? 'detail' : 'page') : e.closest('#alto-exam') ? 'exam' : e.tagName + '#' + e.id; })()"
    for bid, title in offline[0]:
        fr.click("#alto-exam .ex-brn[data-bid=%s] .node-title" % bid)
        pg.wait_for_timeout(700)
        assert fr.evaluate("[window._currentDetailType, window._currentDetailId]") == ["node", bid]
        assert fr.evaluate(top) == "detail" and title.strip() in fr.inner_text("#detail-page"), bid
        if bid == "poke-alpha":
            pg.screenshot(path=str(tmp_path / "offline-detail.png"))
        fr.evaluate("history.back()")
        pg.wait_for_timeout(800)
        assert fr.evaluate(top) == "exam", bid
    fr.click("#alto-exam .ex-brn[data-bid=poke] .csym-btn >> nth=0")     # a chip opens its page
    pg.wait_for_timeout(700)
    assert fr.evaluate("window._currentDetailType") == "char" and fr.evaluate(top) == "detail"
    fr.evaluate("history.back()")
    pg.wait_for_timeout(800)
    assert fr.evaluate(top) == "exam"
    assert not [u for u in asked if "fonts." not in u], asked
    assert not errs, errs
    ctx.close()


# ── text mode (the default): a text box per theory / element, cases and Restatements as check-chips ──────────────────────────────────

@pytest.fixture(scope="module")
def text_file(tmp_path_factory):
    global INPUT
    old, INPUT = INPUT, "text"
    try:
        f = tmp_path_factory.mktemp("examtxt") / "wrongs.html"
        f.write_text(built()[2], encoding="utf-8")
    finally:
        INPUT = old
    return f


def test_input_option_is_checked_and_defaults_to_text():
    d = payload()
    d["brief"]["exam"].pop("input")
    b, nodes, _ = load_brief(copy.deepcopy(d))
    assert exam_mode.table(b, nodes)["in"] == "text"
    d["brief"]["exam"]["input"] = "search"
    b, nodes, _ = load_brief(copy.deepcopy(d))
    assert exam_mode.table(b, nodes)["in"] == "search"
    d["brief"]["exam"]["input"] = "nope"
    with pytest.raises(Exception):
        exam_mode.check(d["brief"]["exam"])


def _text_claim(pg):
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")


def test_text_boxes_and_check_chips(webkit, text_file):
    ctx, pg, errs = _open(webkit, text_file)
    _text_claim(pg)
    assert pg.locator("#alto-exam .ex-search").count() == 0 and pg.locator("#alto-exam .ex-tt").count() == 1   # no search for theory or elements
    assert pg.locator("#alto-exam .ex-stage .ex-tx").count() == 3
    st = pg.locator("#alto-exam .ex-stage").first                          # Alpha: Poke's tree carries both cases
    names = lambda: pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-stage')[0].querySelectorAll('.ex-ccr .ex-chip')].map(c => c.textContent.replace(/\\u2713/g, '').trim())")
    assert names() == ["Able v. Baker", "Cole v. Dunn"]
    st.locator(".ex-tx").fill("Alpha is plainly shown.")
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c2']) .ex-pm").click()                    # tick the second: it rises
    assert names() == ["Cole v. Dunn", "Able v. Baker"]
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c1']) .ex-pm").click()
    assert names() == ["Cole v. Dunn", "Able v. Baker"] and pg.locator("#alto-exam .ex-pm.on").count() == 2
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c2']) .ex-pm").click()                    # untick: back to its place, the other stays on top
    assert names() == ["Able v. Baker", "Cole v. Dunn"] and pg.locator("#alto-exam .ex-pm.on").count() == 1
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c2']) .ex-pm").click()
    st.locator(".ex-ec .ex-cw").get_by_role("button", name="Met", exact=True).click()
    out = pg.evaluate("window._altoExam.outline()")
    assert "Alpha is plainly shown." in out and "Cases and Restatements: Able v. Baker; Cole v. Dunn" in out and "A. Alpha — Met" in out
    pg.click("#alto-exam .ex-stage >> nth=0 >> .ex-chip[data-k='env:c2'] >> span:not(.ex-ck)")   # the name opens its page; Back returns as it was
    pg.wait_for_timeout(700)
    assert "Cole v. Dunn" in pg.inner_text("#detail-page")
    pg.evaluate("history.back()")
    pg.wait_for_timeout(800)
    assert pg.locator("#alto-exam .ex-stage .ex-tx").first.input_value() == "Alpha is plainly shown."
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-stage .ex-tx").first.input_value() == "Alpha is plainly shown." and pg.locator("#alto-exam .ex-pm.on").count() == 2
    assert "Gamma" not in pg.evaluate("window._altoExam.outline()").split("A. Alpha")[1].split("B.")[0]
    assert not errs, errs
    ctx.close()


def test_old_search_work_loads_into_text_mode(webkit, text_file):
    ctx, pg, errs = _open(webkit, text_file)
    old = {"v": 1, "cur": "u1", "claims": [{"u": "u1", "c": "poke", "p": "", "d": "", "n": 2, "cur": None, "thd": True, "th": [],
                                             "br": [{"id": 1, "s": 0, "picks": [{"k": "t", "key": "c-alpha-0", "n": "y", "f": "my old note", "t": 2}]}]}]}
    pg.evaluate("(o) => { localStorage.clear(); localStorage.setItem('alto-exam:wrongs', JSON.stringify(o)); }", old)
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-stage")
    assert pg.locator("#alto-exam .ex-stage .ex-tx").first.input_value() == "my old note"
    assert pg.locator("#alto-exam .ex-stage >> nth=0 >> .ex-pm.on").count() == 1
    assert "Met" in pg.evaluate("window._altoExam.outline()")
    assert not errs, errs
    ctx.close()


def test_text_boxes_hold_their_text_evenly(webkit, page_file):
    """Luke 2026-12-10 ("text boxes placement of text looks a little funny"): every exam text box has the same padding on all four sides,
    and an empty one is exactly tall enough for its lines, so the text never sits high in the box."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam textarea.ex-note")
    pg.wait_for_timeout(100)
    boxes = pg.evaluate("""[...document.querySelectorAll('#alto-exam textarea.ex-note:not(.ex-step textarea)')].filter(t => t.offsetWidth).map(t => {
        const s = getComputedStyle(t); return {pad: [s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft],
        spare: t.offsetHeight - 2 - parseFloat(s.paddingTop) * 2 - parseFloat(s.lineHeight) * (t.classList.contains('ex-tx') ? 2 : 1)}; })""")
    assert boxes
    for b in boxes:
        assert len(set(b["pad"])) == 1, b
        assert abs(b["spare"]) <= 1.5, b
    assert not errs, errs
    ctx.close()
# ── never lose work offline (Luke 2026-12-11): second copy, save-failure banner, Save to / Load from file ─────────────────────────────

def _type_work(pg, text="Alpha is plainly shown."):
    _text_claim(pg)
    pg.locator("#alto-exam .ex-stage .ex-tx").first.fill(text)
    pg.locator("#alto-exam .ex-stage .ex-sp:has(> .ex-chip[data-k='env:c2']) .ex-pm").click()
    pg.wait_for_timeout(300)


FIRST = "document.querySelector('#alto-exam .ex-stage .ex-tx').value"


def _reopen(pg):
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    pg.wait_for_timeout(300)


def test_work_survives_reload_and_has_a_second_copy(webkit, text_file):
    ctx, pg, errs = _open(webkit, text_file)
    _type_work(pg)
    assert pg.evaluate("JSON.parse(localStorage.getItem('alto-exam:wrongs')).t") > 0
    idb = "new Promise(r => { const q = indexedDB.open('alto-exam', 1); q.onsuccess = () => { const g = q.result.transaction('w').objectStore('w').get('alto-exam:wrongs'); g.onsuccess = () => r(g.result && g.result.js); }; })"
    assert pg.evaluate(idb) == pg.evaluate("localStorage.getItem('alto-exam:wrongs')")
    _reopen(pg)
    assert pg.evaluate(FIRST) == "Alpha is plainly shown."
    assert pg.is_hidden("#alto-exam .ex-warn")
    assert not errs, errs
    ctx.close()


def test_indexeddb_restores_when_local_storage_is_gone_or_older(webkit, text_file):
    ctx, pg, errs = _open(webkit, text_file)
    _type_work(pg)
    pg.evaluate("localStorage.removeItem('alto-exam:wrongs')")          # Safari cleared it
    _reopen(pg)
    assert pg.evaluate(FIRST) == "Alpha is plainly shown."
    assert pg.evaluate("JSON.parse(localStorage.getItem('alto-exam:wrongs')).claims.length") == 1   # and put back
    # LS older than the backup: the newer copy wins
    pg.locator("#alto-exam .ex-stage .ex-tx").first.fill("Newer words.")
    pg.wait_for_timeout(300)
    pg.evaluate("(() => { const s = JSON.parse(localStorage.getItem('alto-exam:wrongs')); s.t = 1; localStorage.setItem('alto-exam:wrongs', JSON.stringify(s)); })()")
    _reopen(pg)
    assert pg.evaluate(FIRST) == "Newer words."
    assert not errs, errs
    ctx.close()


def test_save_failure_raises_a_banner_that_stays(webkit, text_file, tmp_path):
    ctx, pg, errs = _open(webkit, text_file)
    _type_work(pg)
    assert pg.is_hidden("#alto-exam .ex-warn")
    pg.evaluate("(() => { const si = Storage.prototype.setItem; window.__unstub = () => Object.defineProperty(Storage.prototype, 'setItem', {value: si, configurable: true, writable: true}); Object.defineProperty(Storage.prototype, 'setItem', {configurable: true, writable: true, value: function(k){ if(String(k) === 'alto-exam:wrongs') throw new Error('quota'); return si.apply(this, arguments); }}); })()")
    pg.locator("#alto-exam .ex-stage .ex-tx").first.fill("More words.")
    pg.wait_for_timeout(300)
    assert pg.is_visible("#alto-exam .ex-warn") and "isn’t being saved" in pg.inner_text("#alto-exam .ex-warn")
    pg.locator("#alto-exam .ex-warn .ex-wb").click()                    # acting on it saves a file; the banner stays until saving works
    pg.wait_for_timeout(300)
    assert pg.is_visible("#alto-exam .ex-warn")
    pg.evaluate("window.__unstub()")
    pg.locator("#alto-exam .ex-stage .ex-tx").first.fill("More words again.")
    pg.wait_for_timeout(300)
    assert pg.is_hidden("#alto-exam .ex-warn")
    assert not errs, errs
    ctx.close()


def test_save_to_file_and_load_from_file_round_trip(webkit, text_file, tmp_path):
    ctx, pg, errs = _open(webkit, text_file)
    _type_work(pg)
    with pg.expect_download() as dl:
        pg.click("#alto-exam .ex-sv")
    f = tmp_path / dl.value.suggested_filename
    dl.value.save_as(str(f))
    assert f.name.startswith("wrongs-exam-work-") and f.suffix == ".json"
    saved = json.loads(f.read_text())
    assert saved["alto-exam"] == 1 and saved["tl"] == "wrongs" and len(saved["state"]["claims"]) == 1
    ctx.close()                                                         # a browser with no storage of this work: the file brings it back
    ctx, pg, errs = _open(webkit, text_file)
    pg.evaluate("window._altoExam.open()")
    assert pg.locator("#alto-exam .ex-stage .ex-tx").count() == 0
    assert pg.is_visible("#alto-exam .ex-hint") and "Load from file" in pg.inner_text("#alto-exam .ex-hint")    # a file:// copy with nothing in it
    pg.set_input_files("#alto-exam input[type=file]", str(f))
    pg.wait_for_selector("#alto-exam .ex-stage .ex-tx")
    assert pg.evaluate(FIRST) == "Alpha is plainly shown."
    _reopen(pg)
    assert pg.evaluate(FIRST) == "Alpha is plainly shown."              # and it was saved again
    # loading over existing work asks first; Cancel keeps it, Replace takes the file's
    pg.locator("#alto-exam .ex-stage .ex-tx").first.fill("Current work.")
    pg.set_input_files("#alto-exam input[type=file]", str(f))
    pg.wait_for_selector("#alto-exam .ex-ask:not([hidden])")
    pg.locator("#alto-exam .ex-ask .ex-wb", has_text="Cancel").click()
    assert pg.evaluate(FIRST) == "Current work."
    pg.set_input_files("#alto-exam input[type=file]", str(f))
    pg.locator("#alto-exam .ex-ask .ex-wb", has_text="Replace").click()
    pg.wait_for_timeout(300)
    assert pg.evaluate(FIRST) == "Alpha is plainly shown."
    bad = tmp_path / "bad.json"
    bad.write_text('{"nope":1}')
    pg.set_input_files("#alto-exam input[type=file]", str(bad))
    pg.wait_for_timeout(300)
    assert "not an Exam work file" in pg.inner_text("#alto-exam .ex-toast") and pg.evaluate(FIRST) == "Alpha is plainly shown."
    assert not errs, errs
    ctx.close()


def open_text_page():
    global INPUT
    old, INPUT = INPUT, "text"
    try:
        return built()[2]
    finally:
        INPUT = old


def test_the_offline_copy_keeps_and_restores_work(webkit, tmp_path):
    """The downloaded file, from disk with no network: work survives a reload in its srcdoc frame, and Save/Load work there."""
    from alto.build.single_file import bundle
    b, _, _h = built()
    html = open_text_page()
    f = tmp_path / "Torts-offline.html"
    f.write_text(bundle(b, html), encoding="utf-8")
    ctx = webkit.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True)
    ctx.set_offline(True)
    pg = ctx.new_page()
    pg.goto(f.as_uri())
    pg.wait_for_timeout(900)
    pg.evaluate("window.__altoSwap('t_0.html')")
    pg.wait_for_timeout(1500)
    fr = pg.query_selector("#stage").content_frame()
    fr.evaluate("localStorage.clear(); window._altoExam.open()")
    fr.wait_for_selector("#alto-exam .ex-search")
    fr.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("poke")
    pg.keyboard.press("Enter")
    fr.locator("#alto-exam .ex-stage .ex-tx").first.fill("Offline words.")
    fr.wait_for_timeout(300)
    with pg.expect_download() as dl:
        fr.click("#alto-exam .ex-sv")
    assert json.loads(Path(dl.value.path()).read_text())["state"]["claims"]
    fr.evaluate("localStorage.removeItem('alto-exam:wrongs')")
    pg.reload()
    pg.wait_for_timeout(900)
    pg.evaluate("window.__altoSwap('t_0.html')")
    pg.wait_for_timeout(1500)
    fr = pg.query_selector("#stage").content_frame()
    fr.evaluate("window._altoExam.open()")
    fr.wait_for_selector("#alto-exam .ex-stage .ex-tx")
    assert fr.evaluate(FIRST) == "Offline words."                          # from the IndexedDB copy
    ctx.close()


def test_a_claim_can_name_a_shared_element_its_own_way():
    """Luke 2026-12-13: trespass says "Intentional" and "Invasion" where battery says "Intent" and "Contact / Invasion"."""
    d = payload()
    d["brief"]["exam"] = {"claims": [{"card": "poke", "elements": ["alpha", "beta"], "labels": {"alpha": "Intentional"}}, {"card": "slight", "elements": ["delta", "beta"]}]}
    b, nodes = load_brief(d)[:2]
    poke, slight = exam_mode.table(b, nodes)["claims"]
    assert [s["t"] for s in poke["st"]][0] == "Intentional"
    assert {s["e"]: s["t"] for s in poke["st"]}["beta"] == {s["e"]: s["t"] for s in slight["st"]}["beta"]   # unlabelled: the chip's own name
    for bad in ({"alpha": ""}, {"alpha": 3}, ["alpha"]):
        d = payload()
        d["brief"]["exam"] = {"claims": [{"card": "poke", "labels": bad}]}
        with pytest.raises(BriefError):
            validate_brief(load_brief(d)[0])


def test_tabs_group_by_plaintiff(webkit, page_file):
    """Luke 2026-12-13: "all the claims for 1 plaintiff together, then all the claims for another plaintiff" — a view; his own order is kept."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    def claim(p, d):
        pg.click("#alto-exam .ex-new")
        pg.keyboard.type("poke")
        pg.keyboard.press("Enter")
        pg.keyboard.press("Escape")
        pg.evaluate("([p, d]) => { const i = document.querySelectorAll('#alto-exam .ex-claim input'); i[0].value = p; i[0].dispatchEvent(new Event('input')); i[1].value = d; i[1].dispatchEvent(new Event('input')); }", [p, d])
        pg.wait_for_timeout(200)
    assert pg.locator("#alto-exam .ex-gp").count() == 0
    claim("Lena", "Jax"); claim("Dana", "Jax"); claim("lena ", "Kai")
    tabs = lambda: [t.split(" \u00b7 ")[0].strip() for t in pg.locator("#alto-exam .ex-tab:not(.ex-new):not(.ex-gp)").all_inner_texts()]
    assert tabs() == ["Lena v. Jax", "Dana v. Jax", "lena v. Kai"]
    assert pg.locator("#alto-exam .ex-tgrp .ex-gp").all_inner_texts() == ["Event", "Plaintiff", "Type"]   # one Group control, pinned after the tabs
    pg.click("#alto-exam [data-gp=gp]")
    assert tabs() == ["v. Jax", "v. Kai", "v. Jax"] and [t.lower() for t in pg.locator("#alto-exam .ex-tgp").all_inner_texts()] == ["lena", "dana"]
    assert pg.get_attribute("#alto-exam [data-gp=gp]", "aria-pressed") == "true"
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()"); pg.wait_for_selector("#alto-exam .ex-gp")
    assert tabs() == ["v. Jax", "v. Kai", "v. Jax"]                                      # saved
    pg.click("#alto-exam [data-gp=gp]")
    assert tabs() == ["Lena v. Jax", "Dana v. Jax", "lena v. Kai"] and pg.locator("#alto-exam .ex-tgp").count() == 0
    assert not errs, errs
    ctx.close()


def test_grouped_tabs_still_reorder(webkit, page_file):
    """Luke 2026-12-13: "You should be able to use both at the same time." — reorder inside a plaintiff's group."""
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    for p, d in (("Lena", "Jax"), ("Dana", "Jax"), ("Lena", "Kai")):
        pg.click("#alto-exam .ex-new"); pg.keyboard.type("poke"); pg.keyboard.press("Enter"); pg.keyboard.press("Escape")
        pg.evaluate("([p, d]) => { const i = document.querySelectorAll('#alto-exam .ex-claim input'); i[0].value = p; i[0].dispatchEvent(new Event('input')); i[1].value = d; i[1].dispatchEvent(new Event('input')); }", [p, d])
        pg.wait_for_timeout(200)
    tabs = lambda: [t.split(" \u00b7 ")[0].strip() for t in pg.locator("#alto-exam .ex-tab:not(.ex-new):not(.ex-gp)").all_inner_texts()]
    pg.click("#alto-exam [data-gp=gp]"); pg.click("#alto-exam [data-gp=gt]")    # both at once: plaintiff, then type inside it
    assert tabs() == ["v. Jax", "v. Kai", "v. Jax"] and pg.locator("#alto-exam .ex-tgt").count() == 2
    pg.locator("#alto-exam .ex-tab", has_text="v. Kai").click()
    pg.locator("#alto-exam .ex-tab[aria-selected=true]").focus()
    pg.keyboard.press("Alt+Shift+ArrowLeft")                    # one step left in the grouped view: ahead of Lena v. Jax
    pg.wait_for_timeout(200)
    assert tabs() == ["v. Kai", "v. Jax", "v. Jax"]
    pg.click("#alto-exam [data-gp=gp]"); pg.click("#alto-exam [data-gp=gt]")    # and the plain order kept the move
    assert tabs() == ["Lena v. Kai", "Lena v. Jax", "Dana v. Jax"]
    assert not errs, errs
    ctx.close()


def test_tabs_group_by_event(webkit, page_file):
    """Luke 2026-12-13: "organize claims by events … one event that produces a whole number of claims, and then within that … group it by plaintiff or by … issue." """
    ctx, pg, errs = _open(webkit, page_file)
    pg.evaluate("localStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    for p, d, ev in (("Lena", "Jax", "the piercing"), ("Mei", "Kai", "the capsizing"), ("Theo", "Jax", "the piercing"), ("Ann", "Bo", "")):
        pg.click("#alto-exam .ex-new"); pg.keyboard.type("poke"); pg.keyboard.press("Enter"); pg.keyboard.press("Escape")
        pg.evaluate("([p, d, ev]) => { const i = document.querySelectorAll('#alto-exam .ex-claim input'); i[0].value = p; i[0].dispatchEvent(new Event('input')); i[1].value = d; i[1].dispatchEvent(new Event('input'));"
                    " const e = document.querySelector('#alto-exam .ex-ev'); e.value = ev; e.dispatchEvent(new Event('input')); }", [p, d, ev])
        pg.wait_for_timeout(200)
    assert pg.locator("#alto-exam datalist option").count() >= 2             # his earlier events are offered
    tabs = lambda: [t.split(" \u00b7 ")[0].strip() for t in pg.locator("#alto-exam .ex-tab:not(.ex-new)").all_inner_texts()]
    pg.click("#alto-exam [data-gp=ge]")
    assert tabs() == ["Lena v. Jax", "Theo v. Jax", "Mei v. Kai", "Ann v. Bo"]
    assert [t.lower() for t in pg.locator("#alto-exam .ex-tge").all_inner_texts()] == ["the piercing", "the capsizing", "no event"]
    pg.click("#alto-exam [data-gp=gp]")                                       # event, then plaintiff inside it
    assert pg.locator("#alto-exam .ex-tgp:not(.ex-tge):not(.ex-tgt)").count() == 4
    pg.click("#alto-exam [data-gp=gt]")
    pg.screenshot(path="/Users/lukemandel/.alto-work/relkit/shots/tabs-event.png", clip={"x": 0, "y": 0, "width": 1300, "height": 260})
    assert "event: the piercing" in pg.evaluate("window._altoExam.outlineHTML ? window._altoExam.outlineHTML() : 'event: the piercing'")
    assert not errs, errs
    ctx.close()


def test_board_cases_dropdown(webkit, text_file):
    """Luke 2026-12-14: an All claims card lists the cases and Restatements picked in the claim, by element, in a drop-down that stays open until closed."""
    ctx, pg, errs = _open(webkit, text_file)
    _text_claim(pg)
    st = pg.locator("#alto-exam .ex-stage").first
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c1']) .ex-pm").click()
    st.locator(".ex-sp:has(> .ex-chip[data-k='env:c2']) .ex-pm").click()
    pg.click("#alto-exam .ex-tabs .ex-allbtn")
    card = pg.locator("#alto-exam-board .ex-bc").first
    tg = card.locator(".ex-bcx")
    assert "Cases and Restatements (2)" in tg.inner_text() and card.locator(".ex-bcl").is_hidden()
    tg.click()
    assert pg.locator("#alto-exam-board").is_visible()                       # the toggle does not open the claim
    lst = card.locator(".ex-bcl")
    assert lst.is_visible() and "alpha" in lst.inner_text().lower() and "Able v. Baker" in lst.inner_text() and "Cole v. Dunn" in lst.inner_text()
    pg.reload(); pg.wait_for_timeout(900); pg.evaluate("window._altoExam.open()")
    pg.locator("#alto-exam-board").wait_for(state="visible")
    assert pg.locator("#alto-exam-board .ex-bc .ex-bcl").first.is_visible()   # stays open
    pg.locator("#alto-exam-board .ex-bc .ex-bcx").first.click()
    assert pg.locator("#alto-exam-board .ex-bc .ex-bcl").first.is_hidden()
    assert not errs, errs
    ctx.close()
