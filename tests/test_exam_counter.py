"""Exam Mode "argue the other side" (Luke 2026-12-11, Build C+): every analysis box is two columns (P will argue / D will argue), D starts as a
dashed box with "No counter", an amber tag marks a part whose D is neither filled nor folded, one case list with split chips (left = P, right = D),
every text box grows downward, Copy outline carries both sides. Sample text only."""
import json
import os

import pytest

import test_exam_mode as T
from test_exam_mode import webkit  # noqa: F401  (fixture)
from test_exam_subsections import page  # noqa: F401  (fixture)

SHOTS = os.environ.get("EXAM_COUNTER_SHOTS", "")
HAND = "#alto-exam .ex-sb[data-sub='hand']"


def _start(webkit, page, **kw):
    ctx, pg, errs = T._open(webkit, page, **kw)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    return ctx, pg, errs


def _analyze(pg, sub="hand"):
    pg.locator(f"#alto-exam .ex-sb[data-sub='{sub}'] button", has_text="Analyze").click()
    pg.wait_for_selector(f"#alto-exam .ex-sb[data-sub='{sub}'] .ex-arg")


def _state(pg):
    return pg.evaluate("(() => { const k = Object.keys(localStorage).find(k => k.startsWith('alto-exam:') && !k.includes(':full') && !k.includes(':hint')); return JSON.parse(localStorage.getItem(k)); })()")


def _reopen(pg):
    pg.reload()
    pg.wait_for_timeout(900)
    if not pg.evaluate("document.documentElement.classList.contains('alto-exam-open')"):
        pg.evaluate("window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-sbs")


def test_old_saved_text_loads_under_p(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    k = pg.evaluate("Object.keys(localStorage).find(k => k.startsWith('alto-exam:') && !k.includes(':full') && !k.includes(':hint'))")
    st = _state(pg)
    c = st["claims"][0]
    for f in ("ed", "ef", "dk"):
        c.pop(f, None)
    c["et"] = {"0": "Old text from before."}                                   # a save made before D's column existed
    pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [k, json.dumps(st)])
    _reopen(pg)
    stage = pg.locator("#alto-exam .ex-stage").first
    assert stage.locator(".ex-pcol .ex-tx").input_value() == "Old text from before."
    assert stage.locator(".ex-dcol .ex-dx").input_value() == "" and stage.locator(".ex-dcol.open").count() == 1
    assert not errs, errs


def test_no_counter_folds_d_and_undo_restores_it(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    stage = pg.locator("#alto-exam .ex-stage").first
    stage.locator(".ex-pcol .ex-tx").fill("P's point.")
    assert stage.locator(".ex-dcol").count() == 1 and stage.locator(".ex-dfold").count() == 0
    stage.locator(".ex-dnc").click()
    assert stage.locator(".ex-dcol").count() == 0 and stage.locator(".ex-args.one").count() == 1
    assert "no counter" in stage.locator(".ex-dfold").text_content() and "Undo" in stage.locator(".ex-dfold").text_content()
    assert stage.locator(".ex-pcol .ex-tx").input_value() == "P's point."          # P's text survives the fold, and takes the full width
    w = stage.evaluate("s => [s.querySelector('.ex-pcol').getBoundingClientRect().width, s.querySelector('.ex-args').getBoundingClientRect().width]")
    assert abs(w[0] - w[1]) < 2
    assert _state(pg)["claims"][0]["ef"] == {"0": 1}
    _reopen(pg)                                                                    # the fold is saved
    stage = pg.locator("#alto-exam .ex-stage").first
    assert stage.locator(".ex-dfold").count() == 1
    stage.locator(".ex-dfold").click()
    assert stage.locator(".ex-dfold").count() == 0 and stage.locator(".ex-dcol.open").count() == 1
    assert "ef" not in _state(pg)["claims"][0] or not _state(pg)["claims"][0]["ef"]
    assert not errs, errs


def test_amber_tag_shows_and_hides(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    stage = pg.locator("#alto-exam .ex-stage").first
    tag = stage.locator(".ex-dtag")
    assert tag.is_visible() and tag.text_content() == "D’s side open"
    bg = tag.evaluate("t => [getComputedStyle(t).backgroundColor, getComputedStyle(t).color]")
    assert bg == ["rgb(252, 235, 199)", "rgb(122, 74, 0)"]
    stage.locator(".ex-dx").fill("D answers.")                                   # typing in D: a normal column, no tag
    assert not tag.is_visible() and stage.locator(".ex-dcol.has").count() == 1
    stage.locator(".ex-dx").fill("")                                              # emptied again: open again
    assert tag.is_visible()
    stage.locator(".ex-dnc").click()                                              # folded: no tag
    assert stage.locator(".ex-dtag").is_hidden()
    stage.locator(".ex-dfold").click()
    assert stage.locator(".ex-dtag").is_visible()
    # a part: only while it is set to Analyze
    assert pg.locator(f"{HAND} .ex-dtag").count() == 0
    _analyze(pg)
    assert pg.locator(f"{HAND} .ex-dtag").is_visible()
    pg.locator(f"{HAND} .ex-dx").fill("D on hand.")
    assert pg.locator(f"{HAND} .ex-dtag").is_hidden()
    pg.locator(f"{HAND} button", has_text="Not relevant").click()
    assert pg.locator(f"{HAND} .ex-dtag").count() == 0 and pg.locator(f"{HAND} .ex-arg").count() == 0
    assert not errs, errs


def test_split_chips_tick_per_side(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    _analyze(pg)
    chip = f"{HAND} .ex-sp .ex-chip"
    assert pg.locator(chip).count() == 1 and pg.locator(f"{HAND} .ex-sp .ex-dm").count() == 1
    pg.locator(f"{HAND} .ex-pm").click()                                          # the left half: P
    assert pg.locator(f"{chip}.pon").count() == 1 and pg.locator(f"{HAND} .ex-dm.on").count() == 0
    bg = pg.locator(chip).evaluate("c => getComputedStyle(c).backgroundColor")
    assert bg == "rgb(184, 74, 51)"
    pg.locator(f"{HAND} .ex-dm").click()                                          # the right half: D, independent
    assert pg.locator(f"{HAND} .ex-dm.on").count() == 1 and pg.locator(f"{HAND} .ex-dm").text_content() == "✓"
    assert pg.locator(f"{HAND} .ex-dm").evaluate("b => getComputedStyle(b).backgroundColor") == "rgb(47, 90, 140)"
    row = _state(pg)["claims"][0]["sb"]["breach"]["r"]["hand"]
    assert row["ck"] == ["k:k2"] or len(row["ck"]) == 1
    assert row["dk"] == row["ck"]
    pg.locator(f"{HAND} .ex-pm").click()                                          # P off, D stays on
    assert pg.locator(f"{chip}.pon").count() == 0 and pg.locator(f"{HAND} .ex-dm.on").count() == 1
    row = _state(pg)["claims"][0]["sb"]["breach"]["r"]["hand"]
    assert "ck" not in row and len(row["dk"]) == 1
    assert not errs, errs


def test_text_boxes_grow_without_a_scrollbar(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    _analyze(pg)
    many = "\n".join(f"line {i} of the argument" for i in range(12))
    for sel in (f"{HAND} .ex-pcol .ex-tx", f"{HAND} .ex-dx"):
        box = pg.locator(sel)
        h0 = box.evaluate("t => t.offsetHeight")
        box.click()
        pg.keyboard.type(many.replace("\n", "\n"))                                 # typed, so the input handler runs
        h1 = box.evaluate("t => t.offsetHeight")
        assert h1 > h0 + 100, (sel, h0, h1)
        assert box.evaluate("t => t.scrollHeight <= t.clientHeight + 2 && getComputedStyle(t).overflowY !== 'scroll'")
    note = pg.locator("#alto-exam .ex-stage").first.locator(".ex-en")
    h0 = note.evaluate("t => t.offsetHeight")
    note.click()
    pg.keyboard.type("a\nb\nc\nd\ne\nf")
    assert note.evaluate("t => t.offsetHeight") > h0 + 40
    _reopen(pg)                                                                    # on load the saved text shows in full
    assert pg.locator(f"{HAND} .ex-pcol .ex-tx").evaluate("t => t.scrollHeight <= t.clientHeight + 2")
    assert pg.locator(f"{HAND} .ex-dx").evaluate("t => t.scrollHeight <= t.clientHeight + 2")
    assert not errs, errs


def test_copy_outline_has_both_sides(webkit, page):
    ctx, pg, errs = _start(webkit, page)
    plain = pg.evaluate("window._altoExam.outline()")
    assert "P will argue" not in plain and "D will respond" not in plain           # a box D never touched prints as before
    _analyze(pg)
    pg.locator(f"{HAND} .ex-pcol .ex-tx").fill("B is less than PL.")
    pg.locator(f"{HAND} .ex-dx").fill("The burden was heavy.")
    pg.locator(f"{HAND} .ex-sp .ex-pm").click()
    pg.locator(f"{HAND} .ex-dm").click()
    stage = pg.locator("#alto-exam .ex-stage").first
    stage.locator(".ex-pcol .ex-tx").fill("Duty is plain.")
    stage.locator(".ex-dnc").click()
    text = pg.evaluate("window._altoExam.outline()")
    assert "P will argue: B is less than PL." in text and "D will respond: The burden was heavy." in text
    assert "P’s cases and Restatements: Case 2 v. Rest" in text and "D’s cases and Restatements: Case 2 v. Rest" in text
    assert "P will argue: Duty is plain." in text and "D: no counter" in text
    pg.evaluate("window.print = () => {}")                                         # Download PDF builds the printable page
    pg.click("#alto-exam .ex-pdf")
    html = pg.evaluate("document.getElementById('alto-exam-print').innerHTML")
    assert "D will respond:" in html and "D:</b> no counter" in html
    assert not errs, errs


def test_phone_stacks_d_under_p(webkit, page):
    ctx, pg, errs = T._open(webkit, page, viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    r = pg.locator("#alto-exam .ex-stage").first.evaluate("s => { const p = s.querySelector('.ex-pcol').getBoundingClientRect(), d = s.querySelector('.ex-dcol').getBoundingClientRect(); return [p.left, d.left, p.bottom, d.top, p.width, d.width]; }")
    assert abs(r[0] - r[1]) < 2 and r[3] >= r[2] - 1 and abs(r[4] - r[5]) < 2             # same left edge, D below P, both full width
    assert pg.locator("#alto-exam .ex-dnc").first.bounding_box()["height"] >= 40          # a finger-sized No counter
    assert not [e for e in errs if "alto-phone" not in e], errs                          # (the hosted phone layer is not served from file://)


# ---- screenshots for review (only when EXAM_COUNTER_SHOTS is a folder) ----
from test_exam_subsections import bpage  # noqa: E402,F401  (fixture)

IPHONE = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
              user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1")


def _fill_parts(pg, ph):
    pg.locator("#alto-exam .ex-sbs[data-sb='duty'] .ex-sbg button", has_text="Nonfeasance").click()
    part = lambda i: pg.locator(f"#alto-exam .ex-sbs[data-sb='duty'] .ex-sb[data-sub='{i}']")
    for i in ("acts", "undertake", "special"):
        part(i).locator("button", has_text="Analyze").click()
    part("acts").locator(".ex-pcol .ex-tx").fill("Came for the purpose the store is open to the public: an invitee, owed reasonable care including inspection.")
    part("acts").locator(".ex-dx").fill("Came to meet a friend: a social guest, a licensee, owed only a warning of known dangers.")
    part("acts").locator(".ex-sp .ex-pm").first.click()
    part("acts").locator(".ex-dm").first.click()
    for i in (0, 1):
        part("acts").locator(".ex-fac").nth(i).locator(".ex-segb.s-l").click()
    part("undertake").locator(".ex-pcol .ex-tx").fill("Custom is evidence of reasonable care, not a defense.")
    part("special").locator(".ex-pcol .ex-tx").fill("But for the spill, P would not have fallen.")
    part("special").locator(".ex-dnc").click()
    return part


@pytest.mark.skipif(not SHOTS, reason="screenshots only on request")
def test_screenshots_desktop(webkit, bpage):
    ctx, pg, errs = T._open(webkit, bpage, viewport={"width": 1400, "height": 1300})
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); window._altoExam.open()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    part = _fill_parts(pg, "")
    pg.wait_for_timeout(400)
    part("acts").scroll_into_view_if_needed()
    part("acts").screenshot(path=os.path.join(SHOTS, "1-desktop-both-sides-chips-balance.png"))
    part("undertake").screenshot(path=os.path.join(SHOTS, "2-d-open-amber-tag.png"))
    part("special").screenshot(path=os.path.join(SHOTS, "3-d-folded.png"))
    pg.screenshot(path=os.path.join(SHOTS, "0-desktop-panel.png"))


@pytest.mark.skipif(not SHOTS, reason="screenshots only on request")
def test_screenshots_phone(webkit, bpage):
    ctx, pg, errs = T._open(webkit, bpage, **IPHONE)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    part = _fill_parts(pg, "")
    pg.wait_for_timeout(400)
    part("acts").evaluate("e => e.scrollIntoView({block: 'start'})")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(SHOTS, "4-phone.png"))


def test_p_tab_mirrors_d_tab(webkit, page):
    """Luke 2026-12-12: the left half is a tab like the right one (not a circle): same size and shape mirrored, "·" when off, coral when P is ticked."""
    ctx, pg, errs = _start(webkit, page)
    _analyze(pg)
    sp = f"{HAND} .ex-sp"
    assert pg.locator(f"{sp} > :first-child").evaluate("e => e.classList.contains('ex-pm')")      # the P tab is left of the label
    assert pg.locator(f"{sp} .ex-chip .ex-ck").count() == 0
    p, d = pg.locator(f"{HAND} .ex-pm"), pg.locator(f"{HAND} .ex-dm")
    assert p.text_content() == "·" and p.get_attribute("aria-pressed") == "false" and "P uses" in p.get_attribute("aria-label")
    bp, bd = p.bounding_box(), d.bounding_box()
    assert abs(bp["width"] - bd["width"]) < 0.5 and abs(bp["height"] - bd["height"]) < 0.5
    p.click()
    assert p.text_content() == "✓" and p.get_attribute("aria-pressed") == "true"
    assert p.evaluate("b => getComputedStyle(b).backgroundColor") == "rgb(184, 74, 51)"
    assert d.text_content() == "·" and not pg.locator(f"{HAND} .ex-dm.on").count()
    pg.locator(f"{sp} .ex-chip").click()                                          # the label still opens the case page, no tick change
    assert pg.locator(f"{HAND} .ex-pm.on").count() <= 1
    assert not errs, errs


_FOUR = """() => { var sp = (document.querySelector('#alto-exam .ex-sb[data-sub="hand"] .ex-ccr .ex-sp') || document.querySelector('#alto-exam .ex-ccr .ex-sp')), row = sp.parentNode, st = [[1,0],[0,1],[1,1],[0,0]];
  st.forEach(function(s, i){ var c = i ? sp.cloneNode(true) : sp; if(i) row.appendChild(c);
    var p = c.querySelector('.ex-pm'), d = c.querySelector('.ex-dm'), ch = c.querySelector('.ex-chip');
    p.classList.toggle('on', !!s[0]); p.textContent = s[0] ? '\\u2713' : '\\u00b7'; d.classList.toggle('on', !!s[1]); d.textContent = s[1] ? '\\u2713' : '\\u00b7';
    ch.classList.toggle('pon', !!s[0]); ch.classList.toggle('ex-off', !s[0] && !s[1]); }); row.style.flexWrap = 'wrap'; row.style.gap = '8px'; }"""


@pytest.mark.skipif(not SHOTS, reason="screenshots only on request")
def test_chip_tab_shots_desktop(webkit, page):
    ctx, pg, errs = _start(webkit, page, device_scale_factor=2)
    _analyze(pg)
    pg.evaluate(_FOUR)
    pg.locator(f"{HAND} .ex-cc").screenshot(path=os.path.join(SHOTS, "chip-tabs-desktop.png"))
    ctx.close()


@pytest.mark.skipif(not SHOTS, reason="screenshots only on request")
def test_chip_tab_shots_phone(webkit, bpage):
    ctx, pg, errs = T._open(webkit, bpage, **IPHONE)
    pg.evaluate("localStorage.clear(); sessionStorage.clear(); document.getElementById('notes-toggle').click()")
    pg.wait_for_timeout(500)
    pg.evaluate("document.querySelector('#fw-seg [data-m=ex]').click()")
    pg.wait_for_selector("#alto-exam .ex-search")
    pg.locator("#alto-exam .ex-search").first.focus()
    pg.keyboard.type("negligence")
    pg.keyboard.press("Enter")
    pg.wait_for_selector("#alto-exam .ex-sbs")
    part = _fill_parts(pg, "")
    pg.wait_for_timeout(400)
    pg.evaluate(_FOUR)
    r = pg.locator("#alto-exam .ex-ccr").first
    r.evaluate("e => e.scrollIntoView({block: 'center'})")
    pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(SHOTS, "chip-tabs-phone.png"))
    ctx.close()
