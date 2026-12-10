"""Ink-saver print: a spacing slider and a checklist of what to include (Luke 2026-12-09: "a density slider on ink saver printing, with the least dense
being how it was before we started seriously shrinking it", then "not just a sliding scale, but a checklist of what a user wants to include").
Slider (print_views.INK_LEVELS): column gap, heading padding, type growth above the floor, run-in chips. Level 4 = 1.9.538 (the default), level 0 = 1.9.502.
Checklist (INK_INC): units, numbers, kind words, summaries, case/rule names, star notes, considerations, checklists, short forms (3), short names.
WebKit; the made-up board the size of civ-pro-litigation (297 cards) with rule and case chips, considerations and run-down checklists."""
import copy, sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lanes_print_fixture as lf  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.print_views import PRINT_JS, print_views  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:                                   # CI has no Playwright
    pw = None

CHIPS = [("r16", "Fed. R. Civ. P. 16"), ("u1332", "28 U.S.C. § 1332"), ("ins", "International Shoe Co. v. Washington")]
ROLES = {"Timely": "A deadline decides it.", "Consent": "A party agreed to the court's power."}


def _board(outline=False):
    d = lf.brief()
    b = d["brief"]
    b["axes"] = [{"label": "Authorities", "singular": "Authority", "hide_nav": True, "values": [{"id": i, "name": n} for i, n in CHIPS]}]
    b["entities"] = [{"id": "c%d" % i, "name": k, "role": v} for i, (k, v) in enumerate(ROLES.items())]
    b["ink_considerations"] = True
    b["ink_names"] = {"Timely": "Tmly"}
    a, c = d["nodes"][0]["id"], d["nodes"][1]["id"]
    b["ink_checklists"] = [{"title": "First things", "steps": [{"q": "Is it timely?", "nodes": [a]}, {"q": "Both?", "nodes": [a, c]}]}]
    for k, n in enumerate(d["nodes"]):
        n["axis1_values"] = [CHIPS[(k + j) % 3][0] for j in range(1 + k % 2)]
        n["entity_ids"] = ["c0", "c1"][: k % 3] if k < 40 else []
        if k % 5 == 0:
            n["desc"] += " See Fed. R. Civ. P. 12(b)(6) and 28 U.S.C. § 1367(a)."
    d["nodes"][1]["title"] = "Federal court with summary judgment"
    d["nodes"][1]["desc"] = "Federal court with personal jurisdiction in the court with evidence."
    return d


@pytest.fixture(scope="module")
def page():
    if pw is None:
        pytest.skip("no Playwright")
    s = pm.serve({"l": build_timeline(*load_brief(copy.deepcopy(_board())))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        pg = b.new_context(viewport={"width": 1440, "height": 900}, locale="en-US").new_page()
        pg.goto(f"http://127.0.0.1:{s.server_address[1]}/l.html", wait_until="load")
        pg.wait_for_timeout(3500)
        yield pg
        b.close()
    s.shutdown()


def _stage(pg, level="null", inc="null", sheets=4):
    pg.evaluate("window._altoInkUnstage()")
    pg.evaluate("document.documentElement.classList.remove('printing','print-ink')")
    pg.emulate_media(media="screen")
    assert pg.evaluate(f"(() => {{ window._altoInkSheets = {sheets}; window._altoInkDensity = {level}; window._altoInkInclude = {inc}; return window._altoInkStage(); }})()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    pg.emulate_media(media="print")
    pg.evaluate("window.dispatchEvent(new Event('beforeprint'))")


SEEN = """(() => { const L = window._altoInkLast, tiles = [...document.querySelectorAll('#alto-ink-host .ink-tile')], ids = new Set(); let cut = 0;
  tiles.forEach(t => { const tr = t.getBoundingClientRect(), w = t.querySelector('.ink-win'), wr = w.getBoundingClientRect();
    t.querySelectorAll('.ink-card:not(.ink-unit)').forEach(c => { const r = c.getBoundingClientRect();
      if(r.right <= wr.left + 0.5 || r.left >= wr.right - 0.5 || r.bottom <= wr.top + 0.5 || r.top >= wr.bottom - 0.5) return;
      ids.add((c.querySelector('.node-order') || {}).textContent + '|' + (c.querySelector('.node-title') || {}).textContent);
      if(r.left < Math.max(tr.left, wr.left) - 0.5 || r.right > Math.min(tr.right, wr.right) + 0.5 || r.bottom > Math.min(tr.bottom, wr.bottom) + 0.5) cut++; }); });
  return {sheets: tiles.length, s: L.s, gapPx: L.gap * L.s, cut: cut, n: ids.size, floor: L.floor}; })()"""

PROBE = """(() => { const h = document.querySelector('#alto-ink-host'), t = h.innerText, cards = [...h.querySelectorAll('.ink-tile:first-child .ink-flowdoc .ink-card, .ink-tile .ink-flowdoc .ink-card')];
  const q = s => [...h.querySelectorAll(s)].filter(e => !e.closest('.ink-dup')).length;
  const n1 = [...h.querySelectorAll('.ink-card .node-title')].map(e => e.textContent).filter(x => /court with summary judgment/i.test(x))[0] || '';
  return {units: q('.ink-card.ink-unit'), nums: q('.ink-card:not(.ink-unit) .node-order'), kinds: q('.ink-kind'), sums: q('.ink-card:not(.ink-ck) .node-desc'), chips: q('.ink-nm'),
          cons: q('.ink-cn'), ck: q('.ink-ck'), longrule: (t.match(/Fed\\. R\\. Civ\\. P\\. \\d|28 U\\.S\\.C\\./g) || []).length, shortrule: (t.match(/(?<!Fed\\. )\\bR\\. 16|(?<!U\\.S\\.C\\. )§ 1332/g) || []).length,
          ct: (t.match(/\\bct\\.|\\bw\\//g) || []).length, longw: (t.match(/\\bcourt\\b/g) || []).length, title: n1.replace(/^[\\d.]+\\s*/, ''),
          tmly: (t.match(/Tmly/g) || []).length, timely: (t.match(/Timely/g) || []).length}; })()"""


def test_default_is_the_print_as_it_was_and_the_levels_are_what_the_table_says(page):
    _stage(page)
    d = page.evaluate(SEEN)
    _stage(page, "4", "{}")
    e = page.evaluate(SEEN)
    assert d == e and d["cut"] == 0 and d["s"] == pytest.approx(0.509) and d["gapPx"] == pytest.approx(3.5 * 0.509), (d, e)
    assert page.evaluate("window._altoInkLevels.map(l => [l.gap, l.gm, l.cap])") == [[20, 0, 1e9], [12, 0, 1.12], [7.5, 0, 1.04], [0, 2.5, 1], [0, 1, 1]]
    p = page.evaluate(PROBE)
    assert p["units"] > 0 and p["nums"] > 0 and p["kinds"] == 0 and p["sums"] > 0 and p["chips"] > 0 and p["cons"] > 0 and p["ck"] > 0, p   # all in, but the kind word
    assert p["longrule"] == 0 and p["shortrule"] > 0 and p["ct"] > 0 and p["tmly"] > 0 and p["timely"] == 0 and p["title"].startswith("Fed."), p


def test_every_level_keeps_type_at_or_above_the_floor_and_cuts_no_card(page):
    prev = None
    for lv in range(4, -1, -1):
        _stage(page, str(lv))
        r = page.evaluate(SEEN)
        assert r["cut"] == 0 and r["s"] >= 0.509 - 1e-9 and r["n"] == 298, (lv, r)
        assert page.evaluate("window._altoInkLast.floor") == pytest.approx(0.509)
        if prev is not None:
            assert r["gapPx"] >= prev["gapPx"] - 1e-9 and r["sheets"] >= prev["sheets"], (lv, r, prev)       # roomier: wider gap, never fewer sheets
        prev = r


def test_loosest_level_is_the_1_9_502_look(page):
    # level 0 with the paper-only wording off and the kind word on: the gap between columns 20 print px, as 1.9.502, the unit headings' own box, no short forms
    _stage(page, "0", '{"kinds":1,"srule":0,"swords":0,"stitles":0,"snames":0}')
    r = page.evaluate(SEEN)
    p = page.evaluate(PROBE)
    snug = page.evaluate("[...document.querySelectorAll('#alto-ink-host .ink-unit')].filter(e => e.classList.contains('ink-snug')).length")
    pad = page.evaluate("getComputedStyle(document.querySelector('#alto-ink-host .ink-unit')).paddingTop")
    assert r["gapPx"] == pytest.approx(20) and r["cut"] == 0 and r["s"] >= 0.509 - 1e-9, r
    assert snug == 0 and pad == "6px", (snug, pad)
    assert p["kinds"] > 100 and p["longrule"] > 0 and p["shortrule"] == 0 and p["ct"] == 0 and p["longw"] > 0 and p["title"].startswith("Federal") and p["timely"] > 0, p
    ink_run = page.evaluate("document.querySelectorAll('#alto-ink-host .ink-runin').length")
    assert ink_run == 0                                                                  # and the cases on a line of their own, as then


def test_each_box_off_removes_exactly_that_item(page):
    _stage(page)
    base = page.evaluate(PROBE)
    flips = {"units": ("units", lambda b, p: p["units"] == 0 and p["nums"] == b["nums"]),
             "nums": ("nums", lambda b, p: p["nums"] == 0 and p["units"] == b["units"]),
             "sums": ("sums", lambda b, p: p["sums"] == 0 and p["chips"] == b["chips"]),
             "chips": ("chips", lambda b, p: p["chips"] == 0 and p["sums"] == b["sums"]),
             "cons": ("cons", lambda b, p: p["cons"] == 0 and p["chips"] == b["chips"]),
             "ck": ("ck", lambda b, p: p["ck"] == 0 and p["cons"] == b["cons"]),
             "srule": ("srule", lambda b, p: p["shortrule"] == 0 and p["longrule"] > 0),
             "swords": ("swords", lambda b, p: p["ct"] == 0 and p["longw"] > b["longw"] and abs(p["shortrule"] - b["shortrule"]) <= 5),
             "stitles": ("stitles", lambda b, p: p["title"].startswith("Federal") and p["ct"] == b["ct"]),
             "snames": ("snames", lambda b, p: p["tmly"] == 0 and p["timely"] > 0 and p["cons"] == b["cons"])}
    for k, (key, ok) in flips.items():
        _stage(page, "null", '{"%s":0}' % key)
        r = page.evaluate(SEEN)
        p = page.evaluate(PROBE)
        assert ok(base, p), k + " " + str({a: (base[a], p[a]) for a in base}).replace(" ", "")
        assert r["cut"] == 0 and r["n"] >= 290, (k, r)
    _stage(page, "null", '{"kinds":1}')                                              # the one that is off by default
    assert page.evaluate(PROBE)["kinds"] > 100


def test_summaries_and_checklists_off_free_the_room(page):
    _stage(page, "0", '{"sums":0,"ck":0}')
    r0 = page.evaluate(SEEN)
    _stage(page, "0")
    r1 = page.evaluate(SEEN)
    _stage(page, "4")
    r4 = page.evaluate(SEEN)
    assert r0["cut"] == r1["cut"] == r4["cut"] == 0 and r0["s"] > r1["s"] >= 0.509 - 1e-9 and r4["sheets"] == 3, (r0, r4, r1)   # (a set sheet count: the room goes to type)


def test_the_choices_are_remembered_and_a_set_value_wins(page):
    _stage(page)
    page.evaluate("localStorage.setItem('alto-ink-density', '1'); localStorage.setItem('alto-ink-include', JSON.stringify({kinds: 1, sums: 0}))")
    page.evaluate("window._altoInkDensity = null; window._altoInkInclude = null; window._altoInkUnstage()")
    _stage(page)                                                                         # (no window value: the device's own)
    r = page.evaluate(SEEN)
    p = page.evaluate(PROBE)
    assert r["gapPx"] == pytest.approx(12) and p["kinds"] > 100 and p["sums"] == 0, (r, p)
    page.evaluate("localStorage.removeItem('alto-ink-density'); localStorage.removeItem('alto-ink-include')")
    _stage(page)
    assert page.evaluate(SEEN)["gapPx"] == pytest.approx(3.5 * 0.509)


def _open_dialog(pg):
    pg.evaluate("window.AltoShare && window.AltoShare.open && window.AltoShare.open()")
    pg.wait_for_selector("#share-dialog #ink-sheets", state="attached", timeout=4000)


def test_the_slider_and_the_checklist_sit_with_ink_saver_only_and_are_saved(page):
    page.evaluate("localStorage.clear(); window._altoInkDensity = null; window._altoInkInclude = null")
    _open_dialog(page)
    d = page.evaluate("""(() => { const dlg = document.getElementById('share-dialog'), box = document.getElementById('ink-density-box'), inc = document.getElementById('ink-include-box'),
      ink = dlg.querySelector('.print-opt[data-print="ink"]'), pic = dlg.querySelector('#pic-sheets');
      const order = [...dlg.querySelectorAll('.print-opt, .print-sheets, .print-density, .print-include')].map(e => e.className.split(' ')[0] + ':' + (e.getAttribute('data-print') || ''));
      return {box: !!box, hidden: box.hidden, incHidden: inc.hidden, order: order, name: box.querySelector('.pd-name').textContent, value: box.querySelector('input').value,
              labels: [...inc.querySelectorAll('label:not([hidden]) span')].map(e => e.textContent), boxes: inc.querySelectorAll('input').length,
              nearInk: ink.nextElementSibling.className, scrollW: box.scrollWidth <= box.clientWidth + 1 && inc.scrollWidth <= inc.clientWidth + 1, align: getComputedStyle(box).textAlign}; })()""")
    assert d["box"] and not d["hidden"] and not d["incHidden"] and d["name"] == "Densest" and d["value"] == "4" and d["scrollW"] and d["align"] == "center", d
    assert d["boxes"] == 12 and len(d["labels"]) == 11 and "★ case summaries" not in d["labels"], d          # (no star notes on this board: its box is hidden)
    assert "Considerations" in d["labels"] and "Run-down checklists" in d["labels"] and "Kind of each card (EVENT, RULE ...)" in d["labels"], d
    order = d["order"]
    assert order.index("print-density:") > order.index("print-opt:ink") and order.index("print-density:") < order.index("print-opt:pic"), order   # in the Ink-saver group, never Picture's
    page.evaluate("(() => { const r = document.querySelector('#ink-density'); r.value = '2'; r.dispatchEvent(new Event('input', {bubbles: true})); r.dispatchEvent(new Event('change', {bubbles: true})); })()")
    for k, v in (("kinds", "true"), ("sums", "false")):
        page.evaluate(f"""(() => {{ const c = document.querySelector('#ink-include-box input[data-inc="{k}"]'); c.checked = {v}; c.dispatchEvent(new Event('change', {{bubbles: true}})); }})()""")
    assert page.evaluate("localStorage.getItem('alto-ink-density')") == "2"
    assert page.evaluate("JSON.parse(localStorage.getItem('alto-ink-include')).kinds") == 1
    assert page.evaluate("JSON.parse(localStorage.getItem('alto-ink-include')).sums") == 0
    assert page.evaluate("document.querySelector('#ink-density-box .pd-name').textContent") == "Balanced"
    page.evaluate("localStorage.clear(); window._altoInkDensity = null; window._altoInkInclude = null")


def test_homepage_box_has_them_and_passes_them_in_the_link():
    html = (Path(__file__).resolve().parent.parent / "alto" / "engine" / "home_template.html").read_text(encoding="utf-8")
    assert "alto-ink-density" in html and "alto-ink-include" in html and "'&density=' + altoInkDensity()" in html and "'&inc=' + ch.join" in html
    assert "pg.fmt !== 'outline'" in html and "sm-density" in html and "sm-include" in html
    assert "[#&]density=" in PRINT_JS and "[#&]inc=" in PRINT_JS


def test_slider_and_checklist_are_not_in_the_dialog_of_other_options(page):
    # the slider's words are the Ink-saver group's: nothing about it in the Picture choice's own select
    _open_dialog(page)
    assert page.evaluate("document.getElementById('pic-sheets').parentNode.querySelector('#ink-density') === null")
