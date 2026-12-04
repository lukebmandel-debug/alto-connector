"""Detail pages read as a study sheet (Luke 2026-12-03, design D): block-text
sections become cards, "Term:" leads go bold on their own line, source tags sit
as badges, cites go small. Display only: every word stays, in order, and none
is clipped, on desktop and phone (WebKit)."""
import json
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")

from alto.build.builder import build_timeline, load_brief  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = '<span class="ns-src">Class <a class="note-link" href="#" data-src="n1">10/15</a></span>'
SECTIONS = [
    {"h": "Summary", "t": "An offer invites assent; the offeree may close the deal by accepting it."},
    {"h": "Class notes", "prov": "notes", "t":
        '<span class="ns-item"><i>Lucy v. Zehmer</i>: a jest is still an offer if it reasonably looks serious. ' + SRC + '</span>'
        '<span class="ns-item">Restatement (2nd) §24 Offer Defined, a long title that runs well past seventy characters: a manifestation of willingness to bargain. ' + SRC + '</span>'
        '<span class="ns-item">No colon here, just a long plain note line about advertisements and rewards.</span>'},
    {"h": "Holding", "t": "<ul><li>Bound: the court enforced the sale under FRE 606(b) and Rule 12(b)(6)</li><li>Takeaway: objective theory wins</li></ul>"},
    {"h": "Discussion", "t": "Mansfield rule: courts can't use jurors' affidavits (Rules 59 & 61) to overturn a verdict. A second sentence follows here."},
]


@pytest.fixture(scope="module")
def page_file(tmp_path_factory):
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    n = next(n for n in d["nodes"] if n["id"] == "offer")
    n["sections"] = SECTIONS
    d["brief"]["source_docs"] = [{"id": "n1", "name": "Notes 10/15", "url": "https://example.com/n1"}]
    html = build_timeline(*load_brief(d))[0]
    f = tmp_path_factory.mktemp("ds") / "page.html"
    f.write_text(html, encoding="utf-8")
    return f


def _open(p, page_file, phone=False, off=False):
    try:
        b = p.webkit.launch()
    except Exception as e:
        pytest.skip(f"no WebKit: {e}")
    kw = dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True) if phone else dict(viewport={"width": 1400, "height": 900})
    pg = b.new_context(**kw).new_page()
    if off:
        pg.add_init_script("window._altoNoDetailStudy=1")
    pg.goto(page_file.as_uri()); pg.wait_for_timeout(1200)
    pg.evaluate("showDetail('node','offer')"); pg.wait_for_timeout(500)
    return b, pg


TEXT = "document.getElementById('detail-content').textContent"


@pytest.mark.parametrize("phone", [False, True], ids=["desk", "phone"])
def test_every_word_stays_and_nothing_is_clipped(page_file, phone):
    with pw.sync_playwright() as p:
        b, pg = _open(p, page_file, phone, off=True); before = pg.evaluate(TEXT); b.close()
        b, pg = _open(p, page_file, phone)
        try:
            assert pg.evaluate(TEXT) == before
            assert pg.locator("#detail-content .ds-card").count() >= 3
            clipped = pg.evaluate("""() => [...document.querySelectorAll('#detail-content .ds-card, #detail-content .ds-card *')]
              .filter(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible'
                 || e.getBoundingClientRect().right > innerWidth + 1)).map(e => e.className || e.tagName)""")
            assert clipped == []
        finally:
            b.close()


def test_terms_badges_cites_summary_and_callouts(page_file):
    with pw.sync_playwright() as p:
        b, pg = _open(p, page_file)
        try:
            terms = pg.eval_on_selector_all("#detail-content .ds-term", "es => es.map(e => [e.textContent, e.classList.contains('ds-case'), getComputedStyle(e).display, getComputedStyle(e).fontWeight])")
            assert ["Lucy v. Zehmer:", True, "block", "700"] in terms
            assert any(t[0] == "Mansfield rule:" for t in terms) and any(t[0] == "Bound:" for t in terms)
            assert not any("No colon" in t[0] or "Restatement" in t[0] for t in terms)   # the lead is only a short term
            badge = pg.evaluate("""() => { const s = document.querySelector('#detail-content .ds-card .ns-src'); const r = s.getBoundingClientRect(), b = s.previousElementSibling.getBoundingClientRect();
                return [s.previousElementSibling.className, r.left >= b.right - 1, getComputedStyle(s).borderTopStyle]; }""")
            assert badge == ["ds-body", True, "solid"]
            cites = pg.eval_on_selector_all("#detail-content .ds-cite", "es => es.map(e => e.textContent)")
            assert {"§24", "FRE 606(b)", "Rule 12(b)(6)", "(Rules 59 & 61)"} <= set(cites)
            secs = pg.eval_on_selector_all("#detail-content .detail-section", "es => es.map(e => [e.querySelector('h3') && e.querySelector('h3').firstChild.textContent, e.className])")
            cls = {h: c for h, c in secs if h}
            assert "ds-sum" in cls["Summary"] and "ds-call" in cls["Holding"] and "ds-call" not in cls["Class notes"]
            assert pg.evaluate("getComputedStyle(document.querySelector('#detail-content .ds-sum > h3')).display") == "none"
        finally:
            b.close()


def test_a_second_pass_writes_nothing(page_file):
    with pw.sync_playwright() as p:
        b, pg = _open(p, page_file)
        try:
            n = pg.evaluate("""() => new Promise(res => { let k = 0; const o = new MutationObserver(m => k += m.length);
                o.observe(document.getElementById('detail-content'), {subtree: true, childList: true, attributes: true, characterData: true});
                window._altoDetailStudy(); setTimeout(() => { o.disconnect(); res(k); }, 300); })""")
            assert n == 0
        finally:
            b.close()


def test_contains_is_a_card_of_rows_and_the_rest_waits_for_the_flag(page_file):
    q = """() => [...document.querySelectorAll('#detail-content .detail-section')].map(s => [(s.querySelector('h3')||{}).textContent || '', s.className])"""
    with pw.sync_playwright() as p:
        b, pg = _open(p, page_file)
        try:
            cls = dict(pg.evaluate(q))
            assert "ds-contains" in cls["Contains"] and "ds-box" in cls["Contains"]
            assert "ds-box" not in cls["Sits under"]                       # off until Luke picks
            row = pg.evaluate("""() => { const r = document.querySelector('#detail-content .ds-contains .ol-row'), n = r.querySelector('.ol-num'), t = r.querySelector('.ol-name');
                return [getComputedStyle(n).borderTopStyle, getComputedStyle(t).display, getComputedStyle(t).fontWeight, t.getAttribute('data-sd-id')]; }""")
            assert row == ["solid", "block", "700", "revocation"]
            pg.click("#detail-content .ds-contains .ol-name >> nth=0"); pg.wait_for_timeout(400)   # still opens the child
            assert pg.evaluate("document.querySelector('#detail-content .detail-name').textContent").strip().startswith("Revocation")
            pg.evaluate("localStorage.setItem('alto-ds-more','1')"); pg.reload(); pg.wait_for_timeout(1200)
            pg.evaluate("showDetail('node','offer')"); pg.wait_for_timeout(500)
            assert "ds-box" in dict(pg.evaluate(q))["Sits under"]
        finally:
            b.close()
