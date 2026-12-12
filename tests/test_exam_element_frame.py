"""Exam Mode's element frame (exam_gates.py `with`): a step or balance that belongs to an element's analysis keeps its place but is drawn inside one
shared frame with that element (or step), labelled with its title; Copy outline / Print group it. Sample text only."""
import copy
import os
import pathlib

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from alto.build import exam_mode
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

SHOTS = pathlib.Path(os.environ.get("FRAME_SHOTS", "/tmp/frame-shots"))
BAL = {"left": {"label": "Risky kind", "says": "The claim goes on."}, "right": {"label": "Ordinary", "says": "No claim."}, "factors": ["Factor one", "Factor two"]}
# mirrors an abnormally-dangerous-activity claim: the definition and the factor test frame the first element, the harm check frames the second
ACT = {"card": "poke", "title": "Risky activity", "elements": ["alpha", "beta"],
       "steps": [{"id": "define", "title": "Define the activity", "gate": False, "at": "start", "with": "alpha"},
                 {"id": "harm", "title": "Harm within the risk", "gate": False, "at": "after:alpha", "with": "beta"}],
       "balances": [{"id": "s520", "title": "Factor test", "at": "after:define", "with": "alpha", "sets": {"step": "alpha", "met": "left"}, **BAL}]}
# a step as the anchor: the balance that decides the step is framed with it
BOSS = {"card": "slight", "title": "Boss pays", "elements": [],
        "steps": [{"id": "tort", "title": "Worker did a wrong", "at": "start"}, {"id": "servant", "title": "Servant", "at": "start"},
                  {"id": "scope", "title": "Within the job", "at": "after:kind"}],
        "balances": [{"id": "kind", "title": "Servant or contractor", "at": "after:servant", "with": "servant", "sets": {"step": "servant", "met": "left"}, **BAL}]}


def _payload(claims):
    d = T.payload()
    d["brief"]["exam"] = {"claims": [copy.deepcopy(c) for c in claims], "input": "text"}
    return d


def _html(claims):
    b, nodes, conns = load_brief(_payload(claims))
    return build_timeline(b, nodes, conns)[0]


def _claims(*claims):
    b, nodes = load_brief(_payload(claims))[:2]
    validate_brief(b)
    return exam_mode.table(b, nodes)["claims"]


def _plain(c):
    c = copy.deepcopy(c)
    for x in c.get("steps", []) + c.get("balances", []):
        x.pop("with", None)
    return c


def test_frames_are_ranges_and_nothing_moves():
    act, boss = _claims(ACT, BOSS)
    plain, pboss = _claims(_plain(ACT), _plain(BOSS))
    assert act["or"] == plain["or"] and boss["or"] == pboss["or"]                     # same order with and without
    assert act["or"] == [["f", "define"], ["b", "s520"], ["s", 0], ["f", "harm"], ["s", 1]] + act["or"][5:]
    assert act["fr"] == [[0, 2, 2], [3, 4, 4]]                                      # define + factor test + element 1 ; harm check + element 2
    assert boss["fr"] == [[2, 3, 2]] or boss["fr"] == [[1, 2, 1]]
    assert "fr" not in plain and "fr" not in pboss


def test_bad_withs_are_refused():
    def bad(mut):
        c = copy.deepcopy(ACT)
        mut(c)
        with pytest.raises(BriefError):
            exam_mode.check({"claims": [c]})
    bad(lambda c: c["steps"][0].update({"with": "nope"}))                             # no such anchor
    bad(lambda c: c["steps"][0].update({"with": "beta"}))                             # not next to it: element 1 sits between
    bad(lambda c: c["balances"][0].update({"at": "end"}))                             # moved away from its anchor
    bad(lambda c: c["steps"][0].update({"in": "alpha"}))                              # with and in
    bad(lambda c: c["steps"][0].update({"with": "define"}))                           # with itself
    bad(lambda c: c["steps"][0].update({"with": "harm"}))                             # an anchor that is itself framed
    bad(lambda c: c["steps"][0].update({"with": 5}))
    exam_mode.check({"claims": [copy.deepcopy(ACT), copy.deepcopy(BOSS)]})


def test_pages_without_with_carry_no_frame_code():
    assert "gFrames" not in _html([_plain(ACT), _plain(BOSS)]) and "ex-frame" not in _html([_plain(ACT)])
    assert "gFrames" in _html([ACT])


def _open(webkit, tmp, claims, word, **kw):
    f = tmp / "frame.html"
    f.write_text(_html(claims), encoding="utf-8")
    ctx, pg, errs = T._open(webkit, f, **kw)
    if kw.get("is_mobile"):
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
    pg.wait_for_selector("#alto-exam .ex-frame", state="attached")
    return ctx, pg, errs


_KIDS = "f => [...f.children].slice(1).map(e => e.dataset.fs || e.dataset.bal || e.querySelector('.ex-sh span').textContent)"


def _check(pg, expect_frames):
    frames = pg.locator("#alto-exam .ex-frame")
    assert frames.count() == len(expect_frames)
    for n, (label, kids) in enumerate(expect_frames):
        f = frames.nth(n)
        assert f.get_attribute("data-frame") == label and f.locator(".ex-frame-l").text_content() == label
        assert f.evaluate(_KIDS) == kids
        fb = f.bounding_box()
        for k in range(len(kids)):                                                   # every framed box lies inside the frame
            kb = f.locator(":scope > :not(.ex-frame-l)").nth(k).bounding_box()
            assert fb["x"] <= kb["x"] + 1 and kb["x"] + kb["width"] <= fb["x"] + fb["width"] + 1 and fb["y"] <= kb["y"] + 1 and kb["y"] + kb["height"] <= fb["y"] + fb["height"] + 1


def test_desktop_frames_and_print(webkit, tmp_path):
    SHOTS.mkdir(parents=True, exist_ok=True)
    ctx, pg, errs = _open(webkit, tmp_path, [ACT], "risky")
    _check(pg, [("Alpha", ["define", "s520", "Alpha"]), ("Beta", ["harm", "Beta"])])
    # the whole column order is what it was without frames
    order = pg.evaluate("[...document.querySelectorAll('#alto-exam .ex-cols .ex-stage, #alto-exam .ex-cols .ex-bal')].map(e => e.dataset.fs || e.dataset.bal || e.querySelector('.ex-sh span').textContent)")
    assert order[:5] == ["define", "s520", "Alpha", "harm", "Beta"], order
    # inner boxes keep their own look; the frame is a thin outline
    assert pg.locator("#alto-exam .ex-frame").first.evaluate("e => getComputedStyle(e).borderTopWidth") == "1px"
    pg.screenshot(path=str(SHOTS / "desktop-ada-frames.png"))
    pg.get_by_role("button", name="Full screen").click()
    pg.wait_for_timeout(600)
    assert pg.locator("#alto-exam .ex-frame").count() == 2
    _check(pg, [("Alpha", ["define", "s520", "Alpha"]), ("Beta", ["harm", "Beta"])])      # side-by-side columns inside the frames
    pg.screenshot(path=str(SHOTS / "desktop-ada-frames-fullscreen.png"))
    # nothing about the conclusion changed: the balance still decides Alpha
    pg.locator('#alto-exam .ex-bal[data-bal="s520"] .ex-fac').nth(0).locator(".ex-segb.s-l").click()
    assert pg.locator("#alto-exam .ex-frame").count() == 2
    # Copy outline: heading, then the framed items indented under it
    out = pg.evaluate("window._altoExam.outline()")
    lines = out.split("\n")
    h = lines.index("   ▸ Alpha")
    assert lines[h + 1].startswith("      Define the activity") and any(l.startswith("      Factor test") for l in lines[h:])
    assert any(l.startswith("      A. Alpha") or l.startswith("      Alpha") or "Alpha" in l and l.startswith("      ") for l in lines[h + 1:h + 12])
    assert "   ▸ Beta" in lines and lines.index("   ▸ Beta") > h
    assert [out.index(m) for m in ("Define the activity", "Factor test", "▸ Beta", "Harm within the risk")] == sorted(out.index(m) for m in ("Define the activity", "Factor test", "▸ Beta", "Harm within the risk"))
    # Print: the same grouping, balanced tags
    pg.evaluate("window.print = function(){}")
    pg.evaluate("[...document.querySelectorAll('#alto-exam button')].filter(b => /print/i.test(b.textContent + (b.title || '') + (b.getAttribute('aria-label') || '')))[0].click()")
    html = pg.evaluate("document.getElementById('alto-exam-print').innerHTML")
    assert html.count('class="xframe"') == 2 and html.count('<div class="xfl">') == 2
    box = pg.evaluate("""() => [...document.querySelectorAll('#alto-exam-print .xframe')].map(f => [f.querySelector('.xfl').textContent, [...f.querySelectorAll('h3')].map(h => h.textContent.replace(/\\s+/g, ' ').trim().slice(0, 14))])""")
    assert box[0][0] == "Alpha" and len(box[0][1]) == 3 and box[1][0] == "Beta" and len(box[1][1]) == 2, box
    assert not errs, errs
    ctx.close()


def test_step_anchor_frame(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, [BOSS], "boss")
    _check(pg, [("Servant", ["servant", "kind"])])
    out = pg.evaluate("window._altoExam.outline()")
    assert out.index("▸ Servant") < out.index("Servant or contractor")
    assert not errs, errs
    ctx.close()


def test_phone_frames(webkit, tmp_path):
    SHOTS.mkdir(parents=True, exist_ok=True)
    ctx, pg, errs = _open(webkit, tmp_path, [ACT], "risky", viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    assert pg.locator("#alto-exam .ex-frame").count() == 2
    fb = pg.locator("#alto-exam .ex-frame").first.bounding_box()
    assert fb["x"] >= 0 and fb["x"] + fb["width"] <= 391
    pg.locator("#alto-exam .ex-frame").first.scroll_into_view_if_needed()
    pg.screenshot(path=str(SHOTS / "phone-ada-frames.png"))
    assert not errs, errs
    ctx.close()
