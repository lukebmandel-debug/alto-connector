"""Decision trees inside a page (Section.tree, alto/build/subtree.py)."""
import copy
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.brief import BriefError  # noqa: E402
from alto.build.subtree import check_tree, MAX_TREE_NODES  # noqa: E402

OUTLINE = ROOT / "samples" / "outline_brief.json"

TREE = {"label": "Is there an offer?", "nodes": [
    {"id": "q", "title": "Was a definite promise communicated?", "tag": "Question"},
    {"id": "no", "parent": "q", "edge": "No", "title": "No offer", "tone": "red",
     "text": "An invitation to deal."},
    {"id": "yes", "parent": "q", "edge": "Yes", "title": "Offer", "tone": "green",
     "link": "definiteness",
     "sections": [{"h": "Why", "t": "The terms are <em>definite</em>."}]},
]}


def _d(tree=TREE, t="Follow the answers."):
    d = json.loads(OUTLINE.read_text(encoding="utf-8"))
    d["nodes"][0]["sections"].append({"h": "Decision tree", "t": t, "tree": copy.deepcopy(tree)})
    return d


def _build(d):
    return build_timeline(*load_brief(d))


def _data(html):
    m = re.search(r'<script id="alto-dt-data">window._ALTO_DT=(.*?);</script>', html)
    return json.loads(m.group(1).replace("<\\/", "</"))


def test_a_page_without_a_tree_has_an_empty_registry():
    """The renderer is on every page (manual edit mode can add a tree to any
    section), but with no tree it has nothing to draw and no page has a slot."""
    d = json.loads(OUTLINE.read_text(encoding="utf-8"))
    html, _ = _build(d)
    assert _data(html) == {}
    assert '\\u003cspan class="adt-slot"' not in html     # no slot in any page's data


def test_a_tree_section_gets_a_slot_and_its_data():
    html, rep = _build(_d())
    data = _data(html)
    key = "n-formation-1"
    assert list(data) == [key]
    assert f'data-adt="{key}"' in html
    steps = {n["i"]: n for n in data[key]["n"]}
    assert steps["no"]["e"] == "No" and steps["no"]["c"] == "red" and steps["no"]["p"] == "q"
    # the link is resolved to the page it names
    assert steps["yes"]["l"] == ["node", "definiteness"]
    assert steps["yes"]["s"][0]["t"] == "The terms are <em>definite</em>."
    assert data[key]["label"] == "Is there an offer?"
    assert '<script id="alto-dt">' in html and '<style id="alto-dt-css">' in html
    assert not any("tree" in w for w in rep["warnings"])


def test_the_trees_words_are_in_the_page_text_for_search():
    html, _ = _build(_d())
    slot = re.search(r'<span class=\\?"adt-slot\\?"[^>]*>(.*?)</span>',
                     html.replace("\\u003c", "<"))
    assert slot and "Was a definite promise communicated?" in slot.group(1)
    assert "No offer" in slot.group(1)


def test_a_tree_with_no_text_still_shows_its_section():
    html, _ = _build(_d(t=""))
    assert 'data-adt="n-formation-1"' in html


def test_an_unknown_link_is_dropped_with_a_warning():
    tree = copy.deepcopy(TREE)
    tree["nodes"][2]["link"] = "no-such-page"
    html, rep = _build(_d(tree))
    steps = {n["i"]: n for n in _data(html)["n-formation-1"]["n"]}
    assert "l" not in steps["yes"]
    assert any("no-such-page" in w for w in rep["warnings"])


def test_markup_in_card_fields_is_stripped():
    tree = copy.deepcopy(TREE)
    tree["nodes"][0]["title"] = "Offer? <script>alert(1)</script>"
    tree["nodes"][2]["sections"][0]["t"] = 'ok <img src=x onerror="alert(1)">'
    html, _ = _build(_d(tree))
    steps = {n["i"]: n for n in _data(html)["n-formation-1"]["n"]}
    assert "<" not in steps["q"]["t"]
    assert "onerror" not in steps["yes"]["s"][0]["t"]


def test_entity_pages_can_carry_a_tree_too():
    d = json.loads(OUTLINE.read_text(encoding="utf-8"))
    d["brief"]["entities"][0].setdefault("sections", []).append(
        {"h": "Tree", "t": "", "tree": copy.deepcopy(TREE)})
    html, _ = _build(d)
    assert any(k.startswith("c-") for k in _data(html))


@pytest.mark.parametrize("bad, msg", [
    ({"nodes": []}, "non-empty"),
    ({"nodes": [{"id": "a", "title": "A"}, {"id": "b", "title": "B"}]}, "exactly one step"),
    ({"nodes": [{"id": "a", "title": "A"}, {"id": "b", "title": "B", "parent": "zz"}]}, "not a step"),
    ({"nodes": [{"id": "a", "title": "A"}, {"id": "a", "title": "B", "parent": "a"}]}, "used twice"),
    ({"nodes": [{"id": "a", "title": "A", "tone": "pink"}]}, "tone"),
    ({"nodes": [{"id": "a", "title": ""}]}, "needs a title"),
    ({"nodes": [{"id": "a", "title": "A", "colour": "red"}]}, "unknown key"),
    ({"nodes": [{"id": "a", "title": "A"}], "layout": "radial"}, "layout"),
    ({"nodes": [{"id": "A b", "title": "A"}]}, "slug"),
    ({"nodes": [{"id": f"s{i}", "title": "x", "parent": f"s{i-1}" if i else ""}
                for i in range(12)]}, "levels deep"),
    ({"nodes": [{"id": f"s{i}", "title": "x", "parent": "s0" if i else ""}
                for i in range(MAX_TREE_NODES + 1)]}, "step limit"),
])
def test_bad_trees_are_refused(bad, msg):
    with pytest.raises(BriefError, match=msg):
        check_tree(bad, "node x section 1")


def test_a_cycle_is_refused():
    with pytest.raises(BriefError):
        check_tree({"nodes": [{"id": "r", "title": "R"},
                              {"id": "a", "title": "A", "parent": "b"},
                              {"id": "b", "title": "B", "parent": "a"}]}, "x")


def test_build_refuses_a_bad_tree():
    tree = copy.deepcopy(TREE)
    tree["nodes"][1]["parent"] = "nowhere"
    with pytest.raises(BriefError):
        _build(_d(tree))


def test_the_renderer_ships_only_with_a_tree_and_is_stamped():
    from alto.build.fingerprint import _TIMELINE_SOURCES
    assert "subtree.py" in _TIMELINE_SOURCES


# ── in a real browser (skipped where Playwright has no browser) ──────────────

def test_the_tree_draws_folds_and_opens_in_a_browser(tmp_path):
    pw = pytest.importorskip("playwright.sync_api")
    html, _ = _build(_d())
    f = tmp_path / "page.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:
            pytest.skip(f"no Chromium: {e}")
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1000)
        pg.evaluate("showDetail('node','formation')")
        pg.wait_for_timeout(500)
        assert pg.evaluate("document.querySelectorAll('#detail-content .adt').length") == 1
        assert pg.evaluate("document.querySelectorAll('.adt-lines path').length") == 2
        assert pg.evaluate("!!document.querySelector('.adt').closest('p')") is False
        pg.click('.adt-card[data-i="yes"] .adt-t')
        pg.wait_for_timeout(300)
        assert "definite" in pg.evaluate("document.querySelector('.adt-panel').innerText")
        pg.click('.adt-fold[data-fold="q"]')
        pg.wait_for_timeout(200)
        assert pg.evaluate("document.querySelectorAll('.adt-lines path').length") == 0
        pg.click('.adt-card[data-i="q"]')            # no link, no page: nothing happens
        pg.click('.adt-fold[data-fold="q"]')
        pg.click('.adt-card[data-i="yes"] [data-go]')
        pg.wait_for_timeout(300)
        assert pg.evaluate("window._currentDetailId") == "definiteness"
        b.close()
        assert errs == []


def test_building_never_changes_the_stored_tree():
    """load_brief shares the stored node's dicts; a cleaned tree (links
    resolved to [type, id]) once leaked back and broke the next build."""
    d = _d()
    before = copy.deepcopy(d)
    first, _ = _build(d)
    assert d == before
    second, _ = _build(d)
    assert _data(first) == _data(second)


def _chip_brief(chips):
    d = _d()                                   # the sample has a case axis ("carbolic") and entities
    d["nodes"][0]["sections"][-1]["tree"]["nodes"][2]["chips"] = chips
    return d


def test_a_steps_chips_are_resolved_to_their_pages_and_a_stranger_is_left_off():
    html, rep = _build(_chip_brief(["carbolic", "carbolic", "consideration", "no-such-case", "definiteness"]))
    steps = {n["i"]: n for n in _data(html)["n-formation-1"]["n"]}
    assert steps["yes"]["q"] == [["env", "carbolic"], ["char", "consideration"]]
    assert "q" not in steps["no"]
    left = [w for w in rep["warnings"] if "left off" in w]
    assert any("no-such-case" in w for w in left) and any("definiteness" in w for w in left)


def _both_kinds():
    """One step with a case chip and a Restatement chip: a second axis added to the sample."""
    d = _chip_brief(["carbolic", "rst-24"])
    d["brief"]["axes"].append({"label": "Restatement Provisions", "singular": "Provision", "values": [
        {"id": "rst-24", "name": "\u00a7 24 Offer defined", "symbol_svg": "",
         "sections": [{"h": "Rule", "t": "A manifestation of willingness to bargain."}]}]})
    return d


def test_one_step_takes_chips_from_both_axes():
    html, rep = _build(_both_kinds())
    steps = {n["i"]: n for n in _data(html)["n-formation-1"]["n"]}
    assert steps["yes"]["q"] == [["env", "carbolic"], ["theme", "rst-24"]]
    assert not any("left off" in w for w in rep["warnings"])


def test_chips_must_be_a_list_of_ids_and_survive_a_hand_edit_round_trip():
    from alto.edits import _tree_from_list
    with pytest.raises(BriefError, match="chips must be a list"):
        check_tree({"nodes": [{"id": "q", "title": "Q", "chips": "carbolic"}]}, "x")
    back = _tree_from_list([{"i": "q", "t": "Q", "q": [["char", "carbolic"]]}], {})
    assert back["nodes"][0]["chips"] == ["carbolic"]


def _wide_tree():
    nodes = [{"id": "q", "title": "Is there a duty of care?", "tag": "Question"}]
    for i in range(8):
        nodes.append({"id": f"a{i}", "parent": "q", "edge": f"Case {i + 1}", "title": f"A relationship of kind {i + 1} between the parties"})
        for j in range(2):
            nodes.append({"id": f"a{i}b{j}", "parent": f"a{i}", "edge": "Yes" if j else "No", "title": f"An outcome {j + 1} that the court reached"})
    return {"label": "Duty", "layout": "tree", "nodes": nodes}


@pytest.mark.parametrize("width", [900, 390])
def test_list_view_starts_at_its_left_edge_and_never_scrolls_sideways(tmp_path, width):
    """Board 2026-12-02 (torts Duty in WebKit): the wide tree scrolls sideways; switched to List view it kept that offset, so the list's
    left was cut off. A list starts at 0 and wraps to the page's width; back in Tree view the tree is centred on its root again."""
    pw = pytest.importorskip("playwright.sync_api")
    html, _ = _build(_d(_wide_tree()))
    f = tmp_path / "page.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_page(viewport={"width": width, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1000)
        pg.evaluate("showDetail('node','formation')")
        pg.wait_for_timeout(800)
        S = "() => { const s = document.querySelector('#detail-content .adt-scroll'), b = document.querySelector('#detail-content .adt'); return {list: b.classList.contains('list'), sl: s.scrollLeft, over: s.scrollWidth - s.clientWidth, ox: getComputedStyle(s).overflowX, sx: s.getBoundingClientRect().left, cx: Math.min(...[...s.querySelectorAll('.adt-card')].map(c => c.getBoundingClientRect().left))}; }"
        a = pg.evaluate(S)
        assert not a["list"] and a["over"] > 100, a                      # a tree wider than the page
        pg.evaluate("() => { const s = document.querySelector('#detail-content .adt-scroll'); s.scrollLeft = s.scrollWidth; }")
        pg.wait_for_timeout(200)
        assert pg.evaluate(S)["sl"] > 100
        btn = "#detail-content .adt-bar .adt-btn:text-matches('List view')"
        pg.click(btn)
        pg.wait_for_timeout(400)
        c = pg.evaluate(S)
        assert c["list"] and c["sl"] == 0 and c["over"] <= 1 and c["ox"] == "hidden" and c["cx"] >= c["sx"], c
        pg.click("#detail-content .adt-bar .adt-btn:text-matches('Tree view')")
        pg.wait_for_timeout(400)
        t = pg.evaluate(S)
        assert not t["list"] and t["over"] > 100 and t["ox"] == "auto", t
        b.close()
        assert errs == []


LT = "Is B < PL, with custom as evidence?"


def _lt_tree():
    t = copy.deepcopy(TREE)
    t["label"] = "Breach: B < PL"
    t["nodes"][0].update(title=LT, tag="B < PL", text="Hand formula: B < P × L, so x > y")
    t["nodes"][1].update(edge="B < PL")
    t["nodes"][2]["sections"][0]["h"] = "If B < PL"
    t["nodes"][2]["text"] = "Kept: a < b, c > d. Gone: <b>bold</b>, <scr<b>ipt>alert(1)</scr<b>ipt> and a<b"
    return t


def test_a_bare_less_than_in_tree_words_is_kept_and_real_tags_are_not():
    """Board 2026-12-02 (torts Breach): "Is B < PL, with custom as evidence?" was cut to "Is B " — the sanitizer took the bare '<' for
    a tag. Tree words keep it; real tags still go."""
    html, _ = _build(_d(_lt_tree()))
    T = _data(html)["n-formation-1"]
    steps = {n["i"]: n for n in T["n"]}
    assert T["label"] == "Breach: B < PL"
    assert steps["q"]["t"] == LT and steps["q"]["g"] == "B < PL" and steps["q"]["x"] == "Hand formula: B < P × L, so x > y"
    assert steps["no"]["e"] == "B < PL" and steps["yes"]["s"][0]["h"] == "If B < PL"
    assert steps["yes"]["x"] == "Kept: a < b, c > d. Gone: bold, alert(1) and ab"
    assert "Is B &lt; PL, with custom as evidence?" in html          # the search slot: escaped, whole
    assert "<script>alert" not in html and "<b>bold" not in html


@pytest.mark.parametrize("view", ["tree", "list"])
def test_a_less_than_in_a_step_shows_as_text_in_webkit(tmp_path, view):
    pw = pytest.importorskip("playwright.sync_api")
    t = _lt_tree()
    t["nodes"][1]["text"] = 'B < PL <img src=x onerror="window.__x=1">'
    html, _ = _build(_d(t))
    f = tmp_path / "page.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_page(viewport={"width": 1200, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1000)
        pg.evaluate("showDetail('node','formation')")
        pg.wait_for_timeout(600)
        if view == "list":
            pg.click("#detail-content .adt-bar .adt-btn:text-matches('List view')")
            pg.wait_for_timeout(300)
        got = pg.evaluate("""() => { const q = s => [...document.querySelectorAll('#detail-content ' + s)].map(e => e.textContent);
          return {t: q('.adt-card[data-i="q"] .adt-t'), g: q('.adt-card[data-i="q"] .adt-tag'), e: q('.adt-edge span'), name: q('.adt-name'),
                  no: q('.adt-card[data-i="no"] .adt-x'), img: document.querySelectorAll('#detail-content .adt img').length, x: window.__x || 0}; }""")
        assert got["t"] == [LT] and got["g"] == ["B < PL"] and "B < PL" in got["e"], got
        assert got["name"] == ["Breach: B < PL"], got
        assert [x.strip() for x in got["no"]] == ["B < PL"] and got["img"] == 0 and got["x"] == 0, got
        pg.click('#detail-content .adt-card[data-i="yes"] .adt-t')
        pg.wait_for_timeout(300)
        assert "If B < PL" in pg.evaluate("document.querySelector('#detail-content .adt-panel').textContent")
        b.close()
        assert errs == []


_BAD = ['<script>window.__x=1</script>s', '<img src=x onerror="window.__x=2">i', '<svg onload="window.__x=3">v',
        'B < PL <svg onload=window.__x=4', 'B < PL <img src=x onerror=window.__x=5 ', 'B < PL <img src=x onerror=window.__x=7 a<> tail']


def _bad_tree(timeline=False):
    if timeline:
        t = {"label": _BAD[0] + _BAD[3], "layout": "timeline", "nodes": [
            {"id": "a", "title": _BAD[1] + _BAD[3], "when": "1199", "text": _BAD[2] + _BAD[4], "tag": _BAD[0]},
            {"id": "f", "kind": "flag", "title": _BAD[2] + _BAD[3], "when": "1199", "to": "1216"},
            {"id": "b", "kind": "box", "title": _BAD[0] + _BAD[4], "when": "1215"},
            {"id": "c", "title": _BAD[5], "when": "1216", "text": _BAD[5]}]}
    else:
        t = copy.deepcopy(TREE)
        t["label"] = _BAD[0] + _BAD[3]
        t["nodes"][0].update(title=_BAD[1] + _BAD[3], tag=_BAD[2], text=_BAD[0] + _BAD[4])
        t["nodes"][1].update(edge=_BAD[2] + _BAD[3], title=_BAD[4], text=_BAD[1])
        t["nodes"][2]["sections"][0]["h"] = _BAD[0] + _BAD[4]
        t["nodes"][2]["title"] = _BAD[2] + _BAD[3]
        t["nodes"][2]["text"] = _BAD[5]
    return t


def test_the_renderer_writes_tree_words_only_as_text():
    """The second layer behind tree_text: every card word goes through el(), which sets textContent; no step field reaches innerHTML."""
    src = (ROOT / "alto" / "build" / "subtree.py").read_text(encoding="utf-8")
    assert "function el(tag, cls, txt){ var e = document.createElement(tag); if(cls) e.className = cls; if(txt != null) e.textContent = txt;" in src
    for m in re.finditer(r"innerHTML\s*=\s*([^;]+);", src):
        assert not re.search(r"\bn\.(t|x|g|e|w|z)\b|T\.label|s\.h\b", m.group(1)), m.group(0)


@pytest.mark.parametrize("view", ["tree", "list", "timeline"])
def test_script_img_and_svg_in_tree_words_stay_inert_in_every_view(tmp_path, view):
    """Board 2026-12-02 (1.9.439): tree words keep a bare '<' now, so prove a <script>, an <img onerror> and an <svg onload> — closed
    or left open — never become elements or run, in the tree, the list, a step's panel, a mini timeline and the search slot."""
    pw = pytest.importorskip("playwright.sync_api")
    html, _ = _build(_d(_bad_tree(view == "timeline")))
    T = _data(html)["n-formation-1"]
    blob = json.dumps(T)
    assert not re.search(r"<[A-Za-z!?/]", blob.replace("<em>definite</em>", "")), blob   # nothing in the words can open a tag
    assert "B < PL" in blob and "img src=x onerror=window.__x=7 a<> tail" in blob    # left as words only
    slot = re.search(r'class="adt-slot" data-adt="n-formation-1" hidden>(.*?)\\u003c/span>', html).group(1)
    assert "<" not in slot                                                                  # the search slot is escaped
    f = tmp_path / "page.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_page(viewport={"width": 1200, "height": 900})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1000)
        pg.evaluate("showDetail('node','formation')")
        pg.wait_for_timeout(600)
        if view == "list":
            pg.click("#detail-content .adt-bar .adt-btn:text-matches('List view')")
            pg.wait_for_timeout(300)
        CHECK = """() => { const box = document.querySelector('#detail-content .adt, #detail-content .amt');
          const bad = [...document.querySelectorAll('#detail-content script, #detail-content img, #detail-content [onload], #detail-content [onerror]')]
            .concat([...document.querySelectorAll('#detail-content svg')].filter(s => !s.closest('.adt-lines, .amt-lines, button, .adt-btn') && s.parentElement && /adt-(t|x|tag|pt|name|edge)|amt-/.test(s.parentElement.className + ' ' + (s.closest('[class]') || {}).className)));
          return {box: !!box, bad: bad.map(e => e.outerHTML.slice(0, 80)), x: window.__x || 0,
                  words: box ? box.textContent : ''}; }"""
        a = pg.evaluate(CHECK)
        assert a["box"] and a["bad"] == [] and a["x"] == 0, a
        assert "B < PL" in a["words"], a                                            # the open ones show as words
        card = '#detail-content .amt-i[data-i="a"]' if view == "timeline" else '#detail-content .adt-card[data-i="yes"] .adt-t'
        if pg.locator(card).count():
            pg.click(card)
            pg.wait_for_timeout(400)
            c = pg.evaluate(CHECK)
            assert c["bad"] == [] and c["x"] == 0, c
        pg.wait_for_timeout(300)
        assert pg.evaluate("window.__x || 0") == 0
        b.close()
        assert errs == []
