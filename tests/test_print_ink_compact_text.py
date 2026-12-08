"""A horizontal timeline's ink-saver sheets, made shorter (Luke 2026-12-07, his 5-sheet Civ Pro PDF "is clearly too long"):
- no kind word (EVENT, DOCTRINE, RULE, ...) on a card ("Lets cut those labels out entirely for ink saver print");
- the gap between columns is the gap between boxes ("shrink the margins between columns to be the same as margins between boxes");
- the cases-and-rules line starts on the description's last line when the WHOLE first name fits there, never on the title line, and no name is
  ever split over two lines ("you can't do it on the node title or if it would break apart the text");
- Fed. R. Civ. P. 15(a)(2) prints as R. 15(a)(2) and 28 U.S.C. § 1332 as § 1332 (paper only: the screen keeps the long forms);
- and, as before, no card is cut off at a sheet's edge and the type is never under the floor.
WebKit and Chrome, on the made-up board the size of civ-pro-litigation (297 cards), with rule and case chips of every length."""
import copy, sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lanes_print_fixture as lf  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:                                   # CI has no Playwright
    pw = None

CHIPS = [("r16", "Fed. R. Civ. P. 16"), ("r15", "Fed. R. Civ. P. 15(a)(2)"), ("u1332", "28 U.S.C. § 1332"), ("u1441", "28 USC 1441(b)(2)"),
         ("ins", "International Shoe Co. v. Washington"), ("sh", "Shady Grove Orthopedic Associates, P.A. v. Allstate Insurance Co."),
         ("r23", "Federal Rule of Civil Procedure 23(b)(3)")]


def _board():
    d = lf.brief()
    d["brief"]["axes"] = [{"label": "Authorities", "singular": "Authority", "hide_nav": True, "values": [{"id": i, "name": n} for i, n in CHIPS]}]
    for k, n in enumerate(d["nodes"]):
        n["axis1_values"] = [CHIPS[(k + j) % len(CHIPS)][0] for j in range(k % 3)]            # none, one or two chips, every length
        if k % 5 == 0:
            n["desc"] += " See Fed. R. Civ. P. 12(b)(6) and 28 U.S.C. § 1367(a)."
        if k % 17 == 3:
            n["desc"] = ""                                                                    # no description: the chips keep their own line
    d["nodes"][1]["title"] = "Federal court with summary judgment"                              # a title keeps its words
    d["nodes"][1]["desc"] = 'Federal court with personal jurisdiction; "the court with evidence" stays; Hanna v. Plumer with the court.'
    return d


@pytest.fixture(scope="module", params=["webkit", "chrome"])
def page(request):
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"l": build_timeline(*load_brief(copy.deepcopy(_board())))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch() if request.param == "webkit" else p.chromium.launch(channel="chrome")
        except Exception as e:
            pytest.skip(f"no {request.param}: {e}")
        pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
        pg.goto(f"http://127.0.0.1:{s.server_address[1]}/l.html", wait_until="load")
        pg.wait_for_timeout(3500)
        yield pg
        b.close()
    s.shutdown()


def _stage(pg, n=4, extra=""):
    pg.evaluate("window._altoInkUnstage()")
    pg.evaluate("document.documentElement.classList.remove('printing','print-ink')")
    pg.emulate_media(media="screen")
    assert pg.evaluate(f"(() => {{ window._altoInkSheets = {n}; return window._altoInkStage(); }})()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    if extra:
        pg.add_style_tag(content=extra)
    pg.emulate_media(media="print")
    pg.evaluate("window.dispatchEvent(new Event('beforeprint'))")


# the cards a reader sees (inside their sheet's window), as in test_print_ink_overflow
OWN = """(() => { const own = []; document.querySelectorAll('#alto-ink-host .ink-tile').forEach(t => { const w = t.querySelector('.ink-win'), wr = w.getBoundingClientRect();
  t.querySelectorAll('.ink-card:not(.ink-unit)').forEach(c => { const r = c.getBoundingClientRect();
    if(r.right > wr.left + 0.5 && r.left < wr.right - 0.5 && r.bottom > wr.top + 0.5 && r.top < wr.bottom - 0.5) own.push(c); }); }); return own; })()"""


def test_no_kind_word_on_any_card(page):
    _stage(page)
    r = page.evaluate(f"""() => {{ const own = {OWN};
      return {{n: own.length, kinds: own.filter(c => c.querySelector('.node-tag, .ink-kind')).length,
              words: own.filter(c => /\\b(EVENT|DOCTRINE|RULE|CASE|TEST)\\b/.test((c.querySelector('.node-title') || {{}}).innerText || '')).length,
              screen: document.querySelectorAll('#world .node-card .node-tag').length}}; }}""")
    assert r["n"] >= 297 and r["kinds"] == 0 and r["words"] == 0, r
    assert r["screen"] > 0, r                                                                  # the screen keeps them


def test_the_gap_between_columns_is_the_gap_between_boxes(page):
    _stage(page)
    r = page.evaluate("""() => { const L = window._altoInkLast, t = document.querySelector('#alto-ink-host .ink-tile'), w = t.querySelector('.ink-win');
      const k = w.getBoundingClientRect().width / w.offsetWidth, cards = [...t.querySelectorAll('.ink-flowdoc .ink-card')].map(c => c.getBoundingClientRect());   // (the boxes themselves: a unit heading's group holds two)
      const lefts = [...new Set(cards.map(r => Math.round(r.left * 10) / 10))].sort((a, b) => a - b), r0 = cards.filter(r => Math.abs(r.left - lefts[0]) < 0.2);
      let box = 1e9; for(let i = 1; i < r0.length; i++) box = Math.min(box, r0[i].top - r0[i - 1].bottom);
      return {gapL: L.gap, gapPx: L.gapPx, s: L.s, col: (lefts[1] - lefts[0]) - r0[0].width, box: box, k: k}; }""")
    assert abs(r["gapL"] - 3.5) < 1e-6 and abs(r["gapPx"] - 3.5 * r["s"]) < 1e-6, r            # 3.5 layout px = the cards' own margin
    assert abs(r["col"] - r["box"]) < 0.25, r                                                  # measured on the sheet: the same space


def test_chips_run_in_only_when_the_whole_first_name_fits_and_never_split(page):
    _stage(page)
    r = page.evaluate(f"""() => {{ const own = {OWN}, bad = [], seen = {{runin: 0, own: 0, sameLine: 0, newLine: 0}};
      own.forEach(c => {{ const run = c.querySelector('.ink-run'); if(!run) return;
        const pcs = [...run.querySelectorAll('.ink-pc')], title = c.querySelector('.node-title').getBoundingClientRect();
        pcs.forEach(pc => {{ const nm = pc.querySelector('.ink-nm'), lines = new Set([...nm.getClientRects()].map(q => Math.round(q.top)));
          if(lines.size > 1 && nm.getBoundingClientRect().width < run.closest('.ink-card').clientWidth - 12) bad.push(['split', nm.textContent]);
          if(pc.getBoundingClientRect().top < title.bottom - 0.5) bad.push(['title line', nm.textContent]); }});
        if(!run.classList.contains('ink-runin')){{ seen.own++; return; }}
        seen.runin++;
        // the description's last line: where its last character before the chips sits, and the room to its right
        const host = run.parentNode, rg = document.createRange(); let tn = run.previousSibling;
        while(tn && !(tn.nodeType === 3 && /\\S/.test(tn.nodeValue)) && !(tn.nodeType === 1 && /\\S/.test(tn.textContent))) tn = tn.previousSibling;
        if(tn && tn.nodeType === 1){{ const w = document.createTreeWalker(tn, NodeFilter.SHOW_TEXT); let x, last = null; while((x = w.nextNode())) if(/\\S/.test(x.nodeValue)) last = x; tn = last; }}
        if(!tn) return;
        const v = tn.nodeValue.replace(/\\s+$/, ''); rg.setStart(tn, v.length - 1); rg.setEnd(tn, v.length);
        const end = rg.getBoundingClientRect(), first = pcs[0].getBoundingClientRect(), cs = getComputedStyle(host), hr = host.getBoundingClientRect();
        const right = hr.right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth);
        const same = first.top < end.bottom - 1 && first.bottom > end.top + 1;
        if(same){{ seen.sameLine++; if(first.right > right + 0.5) bad.push(['overflow', pcs[0].textContent]); }}
        else {{ seen.newLine++; if(first.width + 6 < right - end.right) bad.push(['should run in', pcs[0].textContent, right - end.right, first.width]); }}   // (6: the space before it, with room)
      }});
      return {{bad: bad.slice(0, 8), nbad: bad.length, seen}}; }}""")
    assert r["nbad"] == 0, r
    s = r["seen"]
    assert s["sameLine"] > 20 and s["newLine"] > 5 and s["own"] > 0, r                     # all three cases are really exercised


def test_rule_and_usc_print_short_on_paper_only(page):
    _stage(page)
    r = page.evaluate(f"""() => {{ const own = {OWN}, txt = own.map(c => c.innerText).join('\\n');
      return {{long: (txt.match(/Fed\\.? ?R\\.? ?Civ\\.? ?P\\.?\\s*\\d|Federal Rule of Civil Procedure \\d|28 ?U\\.?S\\.?C\\.?/g) || []).length,
              r16: (txt.match(/R\\. 16\\b/g) || []).length, r15: /R\\. 15\\(a\\)\\(2\\)/.test(txt), r23: /R\\. 23\\(b\\)\\(3\\)/.test(txt), r12: /See R\\. 12\\(b\\)\\(6\\) & § 1367\\(a\\)\\./.test(txt),
              u1332: /§ 1332/.test(txt), u1441: /§ 1441\\(b\\)\\(2\\)/.test(txt),
              screen: /Fed\\. R\\. Civ\\. P\\. 12\\(b\\)\\(6\\) and 28 U\\.S\\.C\\. § 1367/.test(document.querySelector('#world').textContent)}}; }}""")
    assert r["long"] == 0, r
    assert r["r16"] > 0 and r["r15"] and r["r23"] and r["r12"] and r["u1332"] and r["u1441"], r
    assert r["screen"], r                                                                      # the screen card is untouched


WIDER = "@media print{html.printing.print-ink #alto-ink-host .ink-card{letter-spacing:.035em !important;word-spacing:.12em !important;}}"
SEEN = """() => { const L = window._altoInkLast || {}, out = [];
  document.querySelectorAll('#alto-ink-host .ink-tile').forEach((t, ti) => { const tr = t.getBoundingClientRect(), w = t.querySelector('.ink-win') || t, wr = w.getBoundingClientRect();
    t.querySelectorAll('.ink-card:not(.ink-unit)').forEach(c => { const r = c.getBoundingClientRect();
      if(r.right <= wr.left + 0.5 || r.left >= wr.right - 0.5 || r.bottom <= wr.top + 0.5 || r.top >= wr.bottom - 0.5) return;
      out.push({t: ti, id: (c.querySelector('.node-order') || {}).textContent + '|' + ((c.querySelector('.node-title') || {}).textContent || ''),
                cut: r.left < Math.max(tr.left, wr.left) - 0.5 || r.right > Math.min(tr.right, wr.right) + 0.5 || r.bottom > Math.min(tr.bottom, wr.bottom) + 0.5}); }); });
  return {seen: out, n: NODES.length, tiles: document.querySelectorAll('#alto-ink-host .ink-tile').length, sheets: L.sheets, s: L.s, floor: L.floor || 0, short: L.short || 0, spare: !!L.spare, chrome: /Chrome\\//.test(navigator.userAgent)}; }"""


@pytest.mark.parametrize("n,extra", [(3, ""), (4, ""), (4, WIDER)])
def test_every_card_once_none_cut_and_type_not_under_the_floor(page, n, extra):
    _stage(page, n, extra)
    r = page.evaluate(SEEN)
    ids = [c["id"] for c in r["seen"]]
    assert len(ids) == len(set(ids)) == r["n"], (len(ids), len(set(ids)), r["n"])
    assert not [c for c in r["seen"] if c["cut"]]
    assert r["tiles"] == r["sheets"], r
    assert r["floor"] > 0 and r["s"] >= r["floor"] - 1e-9, r
    assert r["sheets"] <= n or r["short"] > 0 or r["spare"], r
    if r["spare"] and not r["short"] and not r["chrome"]:
        assert r["tiles"] == n + 1, r                                                            # WebKit/Safari: the reserve sheet is kept
    else:
        assert {c["t"] for c in r["seen"]} == set(range(r["tiles"])), r["tiles"]                 # Chrome: no blank sheet


def test_the_reserve_sheet_is_kept_in_webkit_and_dropped_in_chrome(page):
    """Cards that fit the sheets asked for but not the 3% paper reserve: Safari gets the reserve sheet (a card cut off is worse than an extra
    page), Chrome prints exactly the sheets asked for. The reserve is made bigger than any free room, so 4 sheets land in that window."""
    n = 4
    page.evaluate("window._altoInkPaperSpare = 0.99")
    try:
        _stage(page, n)
        r = page.evaluate(SEEN)
    finally:
        page.evaluate("window._altoInkPaperSpare = null")
    assert r["spare"] and not r["short"], r
    if r["chrome"]:
        assert r["tiles"] == r["sheets"] <= n and {c["t"] for c in r["seen"]} == set(range(r["tiles"])), r["tiles"]   # no blank sheet
    else:
        assert r["tiles"] == r["sheets"] == n + 1, r["tiles"]
    ids = [c["id"] for c in r["seen"]]
    assert len(ids) == len(set(ids)) == r["n"] and not [c for c in r["seen"] if c["cut"]]


# the summary's word short forms (Luke 2026-12-07, "ya, ink saver only"): one case per swap, and the spans left alone
WORDS = [("Under Rule 12(b)(6) it fails.", "Under R. 12(b)(6) it fails."), ("the rule of law", "the rule of law"),
         ("a federal claim", "a fed. claim"), ("Federal claims", "Fed. claims"), ("the court held", "the ct. held"), ("The Court held", "The Ct. held"),
         ("grants summary judgment", "grants SJ"), ("Summary judgement is", "SJ is"), ("a judgment as a matter of law", "a JMOL"),
         ("final judgment.", "final J."), ("the judgement", "the J."), ("no personal jurisdiction", "no PJ"),
         ("subject matter jurisdiction", "SMJ"), ("subject-matter jurisdiction", "SMJ"), 
         ("Jurisdiction lies", "Juris. lies"), ("without notice", "w/o notice"), ("With leave", "W/ leave"), ("with leave", "w/ leave"),
         ("new evidence", "new evid."), ("complete diversity", "complete div."), ("the complaint", "the compl."), ("ends at court.", "ends at ct."),
         ("withdraw within judgmental courtship complaintive", "withdraw within judgmental courtship complaintive"),             # whole words only
         # Luke 2026-12-08: and, information, because, and the plurals of approved words
         ("notice and hearing", "notice & hearing"), ("And then", "& then"), ("android candid sandy Andrew band and-so", "android candid sandy Andrew band and-so"),
         ("more information", "more info"), ("Information is", "Info is"), ("informational misinformation", "informational misinformation"),
         ("because it fails", "b/c it fails"), ("Because it fails", "B/c it fails"),
         ("state courts", "state cts."), ("Courts split", "Cts. split"), ("prior judgments", "prior Js."), ("prior judgements", "prior Js."),
         ("both jurisdictions", "both juris."), ("Jurisdictions differ", "Juris. differ"), ("the complaints", "the compls."), ("Complaints are", "Compls. are"),
         ("federal courts", "fed. cts."),
         # Luke 2026-12-08 (R10)
         ("the question is", "the Q is"), ("Questions of law", "Qs of law"), ("two questions", "two Qs"), ("broad discovery", "broad disc."),
         ("Discovery closes", "Disc. closes"), ("general jurisdiction", "gen. juris."), ("a general rule", "a gen. rule"),
         ("the interest of", "the int. of"), ("specific jurisdiction", "spec. juris."), ("civil procedure", "civil proc."),
         ("procedural rules", "proc. rules"), ("claim preclusion", "claim precl."), ("same transaction", "same trans."),
         ("adequate representation", "adequate rep."), ("supplemental jurisdiction", "supp. juris."), ("statutory text", "stat. text"),
         ("substantive law", "subst. law"), ("arbitration clause", "arb. clause"), ("class certification", "class cert."),
         ("generally interested specifically transactional questionable procedures preclusions", "generally interested specifically transactional questionable procedures preclusions"),
         ("the Attorney General sued", "the Attorney General sued"), ("General Motors", "General Motors"), ("Federal Rules apply", "Federal Rules apply"),
         ("The Court held", "The Ct. held"), ("General jurisdiction is", "Gen. juris. is"), ("Smith and Jones v. Brown and the court", "Smith and Jones v. Brown & the ct."),
         ('he said "the court with jurisdiction" then', 'he said "the court with jurisdiction" then'),                            # quotes
         ("\u201cthe court with\u201d, the court", "\u201cthe court with\u201d, the ct."),
         ("In Hanna v. Plumer the court", "In Hanna v. Plumer the ct."),                                                           # case names
         ("Mullane v. Central Hanover Bank & Trust Co. with notice", "Mullane v. Central Hanover Bank & Trust Co. w/ notice"),
         ("International Shoe Co. v. Washington, the court with", "International Shoe Co. v. Washington, the ct. w/")]


@pytest.mark.parametrize("src,want", WORDS)
def test_each_word_short_form_in_a_summary(page, src, want):
    assert page.evaluate("t => window._altoInkWords(t)", src) == want


def test_the_word_short_forms_are_in_the_printed_summary_only(page):
    _stage(page)
    r = page.evaluate(f"""() => {{ const own = {OWN}, c = own.find(x => /Hanna v\\. Plumer/.test(x.textContent));
      return {{desc: c.querySelector('.node-desc').innerText.replace(/\\s+/g, ' '), title: c.querySelector('.node-title').innerText,
              screen: [...document.querySelectorAll('#world .node-desc')].some(e => /^Federal court with personal jurisdiction/.test(e.textContent.trim()))}}; }}""")
    assert r["desc"].startswith('Fed. ct. w/ PJ; "the court with evidence" stays; Hanna v. Plumer w/ the ct.'), r
    assert "Fed. court with summary judgment" in r["title"], r                                 # titles keep the summary's words; only INK_TITLE's (Luke 2026-12-08)
    assert r["screen"], r                                                                      # the screen card is untouched
