"""A horizontal timeline's ink-saver print, re-flowed like an outline's (Luke 2026-11-26: "please fix horizontal timeline print ink
saver to be like it is for outline"): white sheets of compact columns, each unit a heading with its events under it in page order,
every card nested in an event indented under that event, nothing cut at a sheet's edge, as many sheets as asked for. WebKit,
on a made-up board the size of civ-pro-litigation (297 cards, 7 units, 20 events, Extend on)."""
import sys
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

# A sheet's cards are flowed down ONE multi-column box by the engine (not placed at measured heights); this reads every card's column and box.
SHEETS = """() => { const out = [], L = window._altoInkLast || {};
  const _sh = c => { const w = c.closest('.ink-win'); if(!w) return true; const a = w.getBoundingClientRect(), r = c.getBoundingClientRect(); return r.right > a.left + 0.5 && r.left < a.right - 0.5 && r.bottom > a.top + 0.5 && r.top < a.bottom - 0.5; };
  document.querySelectorAll('.ink-tile').forEach((t, ti) => { const tr = t.getBoundingClientRect(), fd = t.querySelector('.ink-flowdoc'), fr = fd.getBoundingClientRect(),
      pitch = (fd.offsetWidth + L.gap) / L.cols * L.s;
    t.querySelectorAll('.ink-card').forEach(c => { if(!_sh(c)) return; const r = c.getBoundingClientRect();
      out.push({t: ti, col: Math.round((r.left - fr.left) / pitch), x0: r.left - tr.left, y0: r.top - tr.top, x1: r.right - tr.left, y1: r.bottom - tr.top, w: tr.width, h: tr.height,
                unit: c.classList.contains('ink-unit'), title: (c.querySelector('.node-title') || {}).textContent || ''}); }); });
  return {cards: out, n: NODES.length, flow: !!L.flowed, sheets: L.sheets, C: L.cols, tiles: document.querySelectorAll('.ink-tile').length}; }"""


@pytest.fixture(scope="module")
def page():
    if pw is None:
        pytest.skip("no Playwright")
    d = lf.brief()
    s = pm.serve({"l": build_timeline(*load_brief(d))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_context(viewport={"width": 1440, "height": 900}).new_page()
        pg.goto(f"http://127.0.0.1:{s.server_address[1]}/l.html", wait_until="load")
        pg.wait_for_timeout(3500)
        yield pg, d
        b.close()
    s.shutdown()


def _stage(pg, n, extra=""):
    pg.evaluate("window._altoInkUnstage()")                                   # (each print is staged from the screen, as a real one is)
    pg.evaluate("document.documentElement.classList.remove('printing','print-ink')")
    pg.emulate_media(media="screen")
    assert pg.evaluate(f"(() => {{ window._altoInkSheets = {n}; return window._altoInkStage(); }})()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    pg.emulate_media(media="print")
    if extra:
        pg.add_style_tag(content=extra)
    return pg.evaluate(SHEETS)


def _overlaps(cs):
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            if not (a["x1"] <= b["x0"] + 0.5 or b["x1"] <= a["x0"] + 0.5 or a["y1"] <= b["y0"] + 0.5 or b["y1"] <= a["y0"] + 0.5):
                return (a["title"], b["title"])


def _check_flow(r, want_cards):
    cards = [c for c in r["cards"] if not c["unit"]]
    assert r["flow"] and len(cards) == r["n"] == want_cards and r["tiles"] == r["sheets"], {k: r[k] for k in ("flow", "n", "sheets", "tiles")}
    assert _overlaps_by_tile(r["cards"]) is None, _overlaps_by_tile(r["cards"])                       # no box on another
    for c in r["cards"]:
        assert c["x0"] >= -0.5 and c["y0"] >= -0.5 and c["x1"] <= c["w"] + 0.5 and c["y1"] <= c["h"] + 0.5, c   # nothing past a sheet's edge
    by = {}
    for c in r["cards"]:
        by.setdefault((c["t"], c["col"]), []).append(c)
    tallest = max(c["y1"] - c["y0"] for c in r["cards"])
    for (t, col), cs in by.items():
        if t < r["tiles"] - 1:                                                                        # a column on any sheet but the last runs to within a card of the foot
            assert r["cards"][0]["h"] - max(c["y1"] for c in cs) <= tallest * 1.2 + 4, (t, col, max(c["y1"] for c in cs), tallest)


def _overlaps_by_tile(cards):
    for t in {c["t"] for c in cards}:
        o = _overlaps([c for c in cards if c["t"] == t])
        if o:
            return o


@pytest.mark.parametrize("n", [0, 2, 4])
def test_cards_flow_down_full_columns_none_touching_none_cut_off_on_the_sheets_asked_for(page, n):
    pg, d = page
    r = _stage(pg, n)
    _check_flow(r, 297)
    if n:
        L = pg.evaluate("window._altoInkLast")
        assert r["sheets"] <= n or L["short"] or L["spare"], (r["sheets"], n)                     # more only at the type floor, reported (Luke 2026-12-07)
    else:
        assert r["sheets"] <= 3, r["sheets"]                                                          # the old packer's count for this board


@pytest.mark.parametrize("n", [0, 4])
def test_columns_sit_as_far_apart_as_the_boxes_the_cards_wider_and_the_last_column_stays_on_the_sheet(page, n):
    """Luke 2026-12-05: halve the gap between columns so each card widens; 2026-12-07: "shrink the margins between columns to be the same as
    margins between boxes". The five columns still end inside the printable width."""
    pg, d = page
    r = _stage(pg, n)
    L = pg.evaluate("window._altoInkLast")
    assert abs(L["gap"] - 3.5) < 1e-6, L                                                              # the boxes' own 3.5px (was 10 print px, 20 before)
    assert r["sheets"] <= (3 if n == 0 else n), r["sheets"]                                           # never more sheets than before
    _check_flow(r, 297)
    for t in range(r["tiles"]):
        cs = [c for c in r["cards"] if c["t"] == t]
        assert max(c["x1"] for c in cs) <= cs[0]["w"] + 0.5, t                                        # rightmost column's right edge inside the sheet


@pytest.mark.parametrize("n", [0, 4])
def test_a_printer_that_wraps_text_longer_than_the_screen_measure_moves_cards_down_not_over_the_next(page, n):
    """Luke 2026-12-05: Safari's PDF wrapped lines the screen measure had not, and each card's text ran under the next card (cards were
    placed at measured heights). Cards flow now, so the paper's own text sets every height. Here the paper's text is made wider than the measure's."""
    pg, d = page
    r = _stage(pg, n, "@media print{html.printing.print-ink #alto-ink-host .ink-card{letter-spacing:.035em !important;word-spacing:.12em !important;}}")
    assert _overlaps_by_tile(r["cards"]) is None                                                      # (a longer wrap never puts a card on another)


def test_units_head_their_events_in_page_order_and_nested_cards_sit_under_their_event(page):
    pg, d = page
    _stage(pg, 0)
    seq = pg.evaluate("""() => [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup)')].map(c => ({unit: c.classList.contains('ink-unit'),
        t: (() => { const e = c.querySelector('.node-title'); if(!e) return ''; const q = e.cloneNode(true); q.querySelectorAll('.node-order, .ink-kind').forEach(x => x.remove()); return q.textContent.trim(); })()}))""")
    units = [c["t"] for c in seq if c["unit"]]
    assert units == [a["short"] for a in d["brief"]["acts"]], units                               # every unit's label, in order
    title = {n["id"]: n["title"] for n in d["nodes"]}
    order = [c["t"] for c in seq if not c["unit"]]
    events = [title[n["id"]] for n in d["nodes"] if not n.get("nest")]
    assert [t for t in order if t in events] == events                                           # the events in page order
    pos = {t: i for i, t in enumerate(order)}
    for n in d["nodes"]:
        if n.get("nest"):
            assert pos[title[n["id"]]] > pos[title[n["nest"]]], n["id"]                          # under its parent
    # each event follows its own unit's heading
    cur, unit_of = None, {}
    for c in seq:
        if c["unit"]:
            cur = c["t"]
        elif c["t"] in events:
            unit_of[c["t"]] = cur
    for n in d["nodes"]:
        if not n.get("nest"):
            assert unit_of[title[n["id"]]] == d["brief"]["acts"][n["act"]]["short"]


def test_each_card_has_its_units_colour_on_its_left_edge_and_a_unit_heading_all_round_as_borders(page):
    """Luke 2026-12-05: a thin unit-coloured left edge on every card, a whole unit-coloured border on its heading. Borders, not backgrounds,
    so it prints with 'print backgrounds' off."""
    pg, d = page
    _stage(pg, 0)
    r = pg.evaluate("""() => { const cs = [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup)')].map(c => { const s = getComputedStyle(c);
        return {unit: c.classList.contains('ink-unit'), l: s.borderLeftColor, t: s.borderTopColor, r: s.borderRightColor, b: s.borderBottomColor,
                lw: parseFloat(s.borderLeftWidth), bg: s.backgroundColor, u: s.getPropertyValue('--ink-u').trim()}; });
      return {cs, pal: PHASE_META.map(m => m.colorRaw)}; }""")
    cs = r["cs"]
    assert len({c["u"] for c in cs}) == len(d["brief"]["acts"]) == len(set(r["pal"])), (len({c["u"] for c in cs}), r["pal"])   # one colour per unit, the page's own
    assert {c["u"] for c in cs} == set(r["pal"])
    for c in cs:
        assert (c["unit"] or c["lw"] >= 3) and c["l"] not in ("rgb(85, 85, 85)", "rgb(0, 0, 0)"), c                     # the stripe is in colour, about 3px
        assert c["bg"] in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), c                                   # no fills
        if c["unit"]:
            assert c["l"] == c["t"] == c["r"] == c["b"], c                                                 # the heading's whole edge


def test_the_ink_print_numbers_its_units_not_roman_numerals(page):
    """Luke 2026-12-05: '1 Before suit...', not 'I Before suit...', on the heading boxes (the screen keeps its own)."""
    pg, d = page
    _stage(pg, 0)
    r = pg.evaluate("""() => ({u: [...document.querySelectorAll('#alto-ink-host .ink-unit:not(.ink-dup) .node-order')].map(e => e.textContent.trim()),
        h: [...document.querySelectorAll('#alto-ink-host .ink-head')].map(e => e.textContent)})""")
    assert r["u"] == [str(i + 1) for i in range(len(d["brief"]["acts"]))], r["u"]
    assert r["h"] and all(__import__("re").match(r"^\d+ ", x) for x in r["h"]), r["h"]


def test_no_roman_unit_prefix_in_the_ink_print_card_numbers_whatever_the_screen_uses(page):
    """Luke 2026-12-05: 'III.7 Compulsory Counterclaims' in the print; the card numbers are 3.7 (units I-VII on screen)."""
    pg, d = page
    assert pg.evaluate("window._altoUN.set('roman')") is True
    pg.evaluate("window._altoInkUnstage()"); pg.emulate_media(media="screen")
    assert pg.evaluate("window._altoP('3.7')") == 'III.7'                                       # (the screen really is in roman numerals)
    r = pg.evaluate("""() => { window._altoInkSheets = 0; window._altoInkStage();
        return [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup) .node-order')].map(e => e.textContent.trim()); }""")
    pg.evaluate("window._altoInkUnstage()")
    import re
    assert len(r) > 290 and not [x for x in r if re.match(r"^[IVXLCDM]+(?=$|[.\-\s])", x)], [x for x in r if not re.match(r"^\d", x)][:5]
    assert any(re.match(r"^7\.\d", x) for x in r) and all(re.match(r"^\d+(\.|$)", x) for x in r if x), r[:5]
    pg.evaluate("window._altoUN.set('numbers')")
