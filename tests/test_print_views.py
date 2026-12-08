"""Printing a timeline three ways, from two places.

  outline                      the numbered outline (the engine's own print)
  outline + all detail pages   that, then every detail page in outline order
  timeline picture, ink-saver  white paper, black and grey. An outline is re-set in compact columns that
                               fill the number of sheets asked for; any other timeline is its picture, scaled

The page owns the code (alto/build/print_views.py + the `print-views-*` engine
patches). Two things ask it: the notes panel's share dialog (its PRINT list) and
the homepage's Print... dialog, which opens the private page with
`#altoprint=<mode>` and lets the page print itself, so the same code serves both.

The browser tests are skipped without Playwright's Chromium; they stand in for
the account with routes (no network, no real account) and stub window.print so
the staged document can be inspected and rendered to PDF.
"""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.engine_patches import PATCHES  # noqa: E402
from alto.build import print_views  # noqa: E402

OUTLINE = ROOT / "samples" / "outline_brief.json"
LANES = ROOT / "samples" / "lanes_brief.json"           # not an outline: drawn as the picture, not re-flowed
HOME = ROOT / "alto" / "engine" / "home_template.html"


def _build(path=OUTLINE):
    return build_timeline(*load_brief(json.loads(Path(path).read_text(encoding="utf-8"))))


# ── source: wired in, anchored, and named for the user ─────────────────────

def test_the_print_patches_are_registered_and_anchored():
    names = {p["name"]: p for p in PATCHES}
    for n in ("print-views-stage", "print-views-unstage", "print-views-dialog-button"):
        assert n in names and names[n]["count"] == 1      # a moved anchor fails the build


def test_every_page_carries_the_print_views_and_the_dialog_button():
    html, _ = _build()
    assert 'id="alto-print-views-js"' in html
    assert "window._altoInkStage = function" in html
    assert 'data-print="ink">Ink-saver</button>' in html and 'data-print="pic">Picture</button>' in html
    assert 'data-print="full">Card list + detail pages</button>' in html and 'data-print="all">Detail pages only</button>' in html
    assert 'share-dlg-label">PRINT</div>' in html
    assert "if(mode === 'full'){" in html


def test_the_hash_is_read_without_the_word_the_bundler_counts():
    """single_file.py rewrites every `location.hash` (4 in the engine); a fifth
    would break every private page and bundle."""
    js = print_views.PRINT_JS
    assert "location.hash" not in js and "location['hash']" in js
    assert "__altoQuery.hash" in js          # what the private shell hands over
    from alto.build.single_file import private_page
    brief, nodes, conns = load_brief(json.loads(OUTLINE.read_text(encoding="utf-8")))
    page = private_page(brief, build_timeline(brief, nodes, conns)[0])   # raises on a miscount
    assert "alto-print-views-js" in page


def test_the_homepage_offers_print_with_three_named_choices():
    h = HOME.read_text(encoding="utf-8")
    assert "function altoPrintMenu(pg)" in h
    assert "['outline', list," in h and "['full', list + ' + detail pages'," in h
    assert "['all', 'Detail pages only'," in h and "['ink', 'Ink-saver'," in h and "['pic', 'Picture'," in h
    assert "privateHref(pg) + '#altoprint=' + mode" in h
    assert """<button data-a="print">Print…</button>""" in h          # in the share dialog
    assert "btn('Print…', ''" in h                                    # and in the ⋯ menu


# ── in a browser ───────────────────────────────────────────────────────────

pw = pytest.importorskip("playwright.sync_api")

STUB_PRINT = ("window.__printed=0;window.__at=null;window.print=function(){window.__printed++;"
              "window.__at=document.documentElement.className;};")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    html, _ = _build()
    f = tmp_path_factory.mktemp("print") / "page.html"
    f.write_text(html, encoding="utf-8")
    return html, f


@pytest.fixture(scope="module")
def built_lanes(tmp_path_factory):
    html, _ = _build(LANES)
    f = tmp_path_factory.mktemp("print-lanes") / "page.html"
    f.write_text(html, encoding="utf-8")
    return html, f


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:                          # no browser downloaded
            pytest.skip(f"no Chromium: {e}")
        yield b
        b.close()


def _open(browser, f, dark=False, hash_=""):
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    ctx.add_init_script(STUB_PRINT + f"try{{localStorage.setItem('alto-theme-v1','{'dark' if dark else 'light'}')}}catch(e){{}}")
    pg = ctx.new_page()
    pg.goto(f.as_uri() + hash_)
    pg.wait_for_timeout(1200)
    return pg


def _pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", pdf))


GREY_CHECK = """() => {
  const bad = [], grey = c => { const m = /rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/.exec(c); return !m || (m[1] === m[2] && m[2] === m[3]); };
  document.querySelectorAll('#alto-ink-host, #alto-ink-host *').forEach(e => {
    const cs = getComputedStyle(e);
    ['color', 'borderTopColor', 'borderLeftColor', 'outlineColor', 'backgroundColor'].forEach(k => { if(!grey(cs[k])) bad.push(e.tagName + '.' + k + '=' + cs[k]); });
    if(e instanceof SVGElement){ ['fill', 'stroke'].forEach(k => { if(!grey(cs[k])) bad.push(e.tagName + '.' + k + '=' + cs[k]); }); }
    if(cs.backgroundImage !== 'none') bad.push(e.tagName + '.bg-image');
    if(cs.boxShadow !== 'none') bad.push(e.tagName + '.shadow');
    if(cs.backdropFilter && cs.backdropFilter !== 'none') bad.push(e.tagName + '.blur');
  });
  return bad.slice(0, 8);
}"""


@pytest.mark.parametrize("fixture", ["built", "built_lanes"])
@pytest.mark.parametrize("dark", [False, True], ids=["light", "dark"])
def test_the_ink_saver_picture_is_white_and_grey(browser, request, fixture, dark):
    _, f = request.getfixturevalue(fixture)
    pg = _open(browser, f, dark)
    assert pg.evaluate("window._altoInkStage()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    pg.emulate_media(media="print")
    assert pg.evaluate(GREY_CHECK) == []
    # the paper is white and the live canvas is not on it
    assert pg.evaluate("getComputedStyle(document.body).backgroundColor") in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)")
    assert pg.evaluate("getComputedStyle(document.getElementById('canvas')).display") == "none"
    # no pixel anywhere has a colour (when Pillow is here to look)
    try:
        from PIL import Image
        import io
    except ImportError:
        Image = None
    if Image:
        im = Image.open(io.BytesIO(pg.screenshot(full_page=True))).convert("RGB")
        assert all(r == g == b for r, g, b in im.getdata())
    pdf = pg.pdf(prefer_css_page_size=True)
    assert _pages(pdf) >= 1


def test_the_picture_fits_the_sheet_or_goes_across_several(browser, built):
    _, f = built
    pg = _open(browser, f)
    plan = lambda w, h, boxes="[]", segs="[]": pg.evaluate(f"window._altoInkPlan({w},{h},{boxes},{segs})")
    one = plan(900, 500)                                    # small: one sheet, landscape
    assert one["orient"] == "landscape" and len(one["rows"]) == 1 and one["cols"] == 1 and one["s"] >= 0.9
    # a tall picture is still on landscape sheets: one strip running down them, never cut through a card
    tall = plan(1000, 7000, "[{x:0,y:100,w:200,h:100},{x:0,y:900,w:200,h:100}]")
    assert tall["orient"] == "landscape" and len(tall["rows"]) > 3 and tall["s"] >= 0.42 and tall["cols"] == 1
    for _, end in tall["rows"][:-1]:
        assert not (100 < end < 200 or 900 < end < 1000)
    wide = plan(3000, 400)                                  # a long thin picture: a strip across, no more sheets than it needs
    assert wide["orient"] == "landscape" and wide["cols"] == 2 and len(wide["rows"]) == 1


def test_every_sheet_of_a_picture_has_the_same_scale_and_lines_up(browser, built):
    """The pieces tile the picture exactly, and every one is cut at a gap (no card) when there is one."""
    _, f = built
    pg = _open(browser, f)
    boxes = "[" + ",".join(f"{{x:0,y:{y},w:300,h:120}}" for y in range(0, 4000, 200)) + "]"      # cards every 200, gaps of 80
    plan = pg.evaluate(f"window._altoInkPlan(1400, 4100, {boxes}, [])")
    rows = plan["rows"]
    assert rows[0][0] == 0 and abs(rows[-1][1] - 4100) < 1
    for (_, e), (s2, _) in zip(rows, rows[1:]):
        assert e == s2                                              # no gap and no overlap between pieces
    cap = plan["h"] / plan["s"]
    assert all(e - s <= cap + 1 for s, e in rows)                    # every piece fits its sheet
    for _, e in rows[:-1]:
        assert not any(y < e < y + 120 for y in range(0, 4000, 200))   # never through a card
    sizes = [e - s for s, e in rows]
    assert max(sizes) - min(sizes[:-1] or sizes) < cap * 0.5        # even pieces, not one full sheet and a sliver


def test_a_cut_prefers_the_gap_the_fewest_lines_cross(browser, built):
    _, f = built
    pg = _open(browser, f)
    spans = "[[0,600],[700,1200],[1300,1600]]"                # clean gaps at 608/692 and 1208 within one 1250px sheet
    free = pg.evaluate(f"window._altoInkCuts(1600, 1250, {spans}, [])")
    assert abs(free[0][1] - 1208) < 1                          # nothing crosses either: the later gap, a fuller sheet
    busy = "[" + ",".join("[1180,1230]" for _ in range(6)) + "]"   # six lines run across the later gap
    cut = pg.evaluate(f"window._altoInkCuts(1600, 1250, {spans}, {busy})")
    assert abs(cut[0][1] - 692) < 1                            # so the cut moves to the clear one
    assert cut[-1][1] == 1600 and all(cut[i][1] == cut[i + 1][0] for i in range(len(cut) - 1))


def test_a_tall_timeline_prints_across_pages_without_a_blank_one(browser, built_lanes):
    _, f = built_lanes
    for fmt in ("Letter", "A4"):                                  # the two sheets the plan must fit
        pg = _open(browser, f)
        pg.evaluate(f"window._altoInkPaper = '{fmt.lower()}'")       # the sheet follows the locale's paper (1.9.532): each paper its own
        pg.evaluate("window.altoPrint('ink')")
        pg.wait_for_timeout(300)
        plan = pg.evaluate("window._altoInkLast")
        assert plan["orient"] == "landscape" and plan.get("flow")         # a horizontal timeline is re-flowed into sheets, as an outline is (2026-11-26)
        assert pg.evaluate("document.querySelectorAll('.ink-tile').length") == plan["sheets"]
        pg.emulate_media(media="print")
        pdf = pg.pdf(prefer_css_page_size=True, format=fmt)
        assert _pages(pdf) == plan["sheets"], fmt                        # one sheet per tile, none left over


def test_outline_and_all_detail_pages_come_in_outline_order(browser, built):
    _, f = built
    pg = _open(browser, f)
    order = pg.evaluate("NODE_ORDER")
    pg.evaluate("window.altoPrint('full')")
    pg.wait_for_timeout(300)
    assert "print-full" in pg.evaluate("document.documentElement.className")
    got = pg.evaluate("""() => {
      const host = document.getElementById('print-timeline-host'), all = document.getElementById('print-all');
      return {outlineFirst: !!(host.compareDocumentPosition(all) & Node.DOCUMENT_POSITION_FOLLOWING),
              outline: host.textContent.slice(0, 80), isOutline: !!host.querySelector('.print-ol-doc'),
              secs: [...all.querySelectorAll('.print-detail')].map(s => s.textContent)}
    }""")
    assert got["outlineFirst"] and got["isOutline"]            # the heading names the format by its symbol, not the word
    byid = {n["id"]: n["title"] for n in pg.evaluate("NODES")}
    assert len(got["secs"]) == len(order)
    for sec, nid in zip(got["secs"], order):                      # page i is node i of the outline order
        assert byid[nid] in sec[:200]
    pg.emulate_media(media="print")
    pages = _pages(pg.pdf(prefer_css_page_size=True))
    assert pages >= len(order) + 1                               # the outline, then a sheet per page


def test_the_url_asks_the_page_to_print_itself_once(browser, built):
    _, f = built
    for mode, cls in (("outline", "print-timeline"), ("full", "print-full"), ("ink", "print-ink")):
        pg = _open(browser, f, hash_=f"#altoprint={mode}")
        pg.wait_for_function("window.__printed > 0", timeout=20000)
        assert cls in pg.evaluate("window.__at")
        assert "altoprint" not in pg.evaluate("location.href")   # a reload must not print again


def test_the_notes_panel_dialog_offers_the_picture(browser, built):
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("window.AltoShare.open()")
    btn = pg.locator('#share-dialog .print-opt[data-print="ink"]')
    assert btn.inner_text() == "Ink-saver columns"
    btn.click()
    pg.wait_for_function("window.__printed > 0")
    assert "print-ink" in pg.evaluate("window.__at")


def test_printing_from_an_open_detail_page_returns_to_it(browser, built):
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("showDetail('node', NODE_ORDER[2])")
    pg.evaluate("window.altoPrint('ink')")
    pg.wait_for_timeout(300)
    pg.wait_for_function("document.querySelectorAll('.ink-tile').length >= 1", timeout=10000)   # an outline is re-flowed: slow when the machine is busy
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))")     # the print sheet closed
    pg.wait_for_timeout(300)
    assert pg.evaluate("window._currentDetailId") == pg.evaluate("NODE_ORDER[2]")
    assert pg.evaluate("document.getElementById('alto-ink-host')") is None



# ── an outline is re-flowed into the sheets asked for, not cut out of its picture ──

def _stage(pg, sheets, fmt=None):
    pg.evaluate(f"window._altoInkSheets = {sheets}")
    assert pg.evaluate("window._altoInkStage()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    pg.emulate_media(media="print")
    return pg.evaluate("window._altoInkLast")


def test_an_outline_fills_exactly_the_sheets_asked_for_and_is_larger_with_more(browser, built):
    _, f = built
    pg = _open(browser, f)
    scales = []
    for n in (1, 2, 3):
        for fmt in ("Letter", "A4"):                      # printing closes the staged copy (afterprint): stage it for each
            pg.evaluate(f"window._altoInkPaper = '{fmt.lower()}'")
            plan = _stage(pg, n)
            assert plan["h"] == (790 if fmt == "Letter" else 745)
            assert plan["flow"] and plan["sheets"] == n and plan["orient"] == "landscape"
            assert pg.evaluate("document.querySelectorAll('.ink-tile').length") == n
            assert _pages(pg.pdf(prefer_css_page_size=True, format=fmt)) == n, (n, fmt)   # no blank sheet, none spilling over
        scales.append(plan["s"])
    assert scales == sorted(scales) and scales[0] < scales[-1]


def test_nothing_but_the_sheets_is_laid_out_on_paper(browser, built):
    """A lighter preview for the browser to build, and nothing wider than the sheets for it to scale to."""
    _, f = built
    pg = _open(browser, f)
    _stage(pg, 2)
    shown = pg.evaluate("[...document.body.children].filter(e => getComputedStyle(e).display !== 'none').map(e => e.id)")
    assert shown == ["alto-ink-host"]


def test_every_card_is_on_the_sheets_once_inside_its_sheet_and_none_touch(browser, built):
    _, f = built
    pg = _open(browser, f)
    _stage(pg, 2)
    got = pg.evaluate("""() => {
      const out = [];
      document.querySelectorAll('.ink-tile').forEach((t, ti) => {
        const tr = t.getBoundingClientRect();
        t.querySelectorAll('.ink-card').forEach(c => { const r = c.getBoundingClientRect();
          out.push({t: ti, x0: r.left - tr.left, y0: r.top - tr.top, x1: r.right - tr.left, y1: r.bottom - tr.top,
                    w: tr.width, h: tr.height, title: c.querySelector('.node-title').textContent}); });
      });
      return {cards: out, n: NODES.length};
    }""")
    cards = got["cards"]
    assert len(cards) == got["n"] and all(c["title"].strip() for c in cards)       # every card, once
    for c in cards:
        assert c["x0"] >= -0.5 and c["y0"] >= -0.5 and c["x1"] <= c["w"] + 0.5 and c["y1"] <= c["h"] + 0.5
    for i, a in enumerate(cards):
        for b in cards[i + 1:]:
            if a["t"] != b["t"]:
                continue
            apart = a["x1"] <= b["x0"] + 0.5 or b["x1"] <= a["x0"] + 0.5 or a["y1"] <= b["y0"] + 0.5 or b["y1"] <= a["y0"] + 0.5
            assert apart, (a["title"], b["title"])


def test_the_print_is_not_shrunk_to_fit_a_page_wider_than_the_sheet(browser, built, built_lanes):
    """The page sizes <body> as 100vw / zoom: on paper that is wider than the sheet and the browser shrinks the whole print
    to fit it (the first outline sheets came out at 88% of the size asked for, and with the engine's 11mm margin)."""
    for _, f in (built, built_lanes):
        pg = _open(browser, f)
        _stage(pg, 2)
        assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        assert pg.evaluate("getComputedStyle(document.documentElement).zoom") == "1"
        assert pg.evaluate("document.querySelector('.ink-tile').getBoundingClientRect().left") == 24      # a quarter inch in
        # and a quarter inch to spare on the right: Safari scales a print so that the document's width is the paper's, so a sheet
        # that ran to the edge of the document (it did) ran to the edge of the paper
        got = pg.evaluate("""() => { const t = document.querySelector('.ink-tile').getBoundingClientRect(), h = document.getElementById('alto-ink-host').getBoundingClientRect();
          const wide = [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).display !== 'none' && !e.closest('.ink-tile') && e.getBoundingClientRect().right > h.right + 1).length;
          return {gap: h.right - t.right, left: t.left - h.left, wide}; }""")
        assert got["gap"] >= 24 and got["left"] == 24 and got["wide"] == 0       # nothing on the page is wider than the sheets
        assert "margin: 0" in pg.evaluate("document.getElementById('alto-ink-page').textContent").replace("margin:0", "margin: 0")


def test_columns_break_between_branches_and_never_through_a_card(browser, built):
    _, f = built
    pg = _open(browser, f)
    pack = lambda h, d, first, k, cap: pg.evaluate(
        f"window._altoInkPack({h}, {d}, {first}, {k}, {cap}, {{GAP:5, HDR:10}})")
    # two units of four cards: the break falls between the units, not inside one
    cols = pack([100] * 8, [0, 1, 2, 2, 0, 1, 2, 2], [0, 1, 1, 0, 0, 1, 1, 0], 2, 470)
    assert cols == [[0, 4], [4, 8]]
    # a column that could hold three cards: the break is not made right after a parent, leaving it alone at the foot
    cols = pack([100] * 5, [0, 1, 2, 2, 2], [0, 1, 1, 0, 0], 2, 330)
    assert cols == [[0, 3], [3, 5]]
    assert pack([100] * 8, [0] * 8, [0] * 8, 2, 300) is None            # two cards to a column: it will not fit, no answer, not a bad one
    cols = pack([60, 90, 80, 120, 70, 100, 50, 110, 90], [0, 1, 1, 1, 0, 1, 2, 2, 1], [0, 1, 0, 0, 0, 1, 1, 0, 0], 3, 400)
    assert cols[0][0] == 0 and cols[-1][1] == 9 and all(a[1] == b[0] for a, b in zip(cols, cols[1:]))   # in order, whole


def test_a_column_that_starts_inside_a_branch_says_which(browser, built):
    _, f = built
    pg = _open(browser, f)
    _stage(pg, 3)
    texts = pg.evaluate("[...document.querySelectorAll('#alto-ink-host .ink-crumb')].map(e => e.textContent)")
    cols = pg.evaluate("window._altoInkLast.breaks")
    depth = pg.evaluate("""(() => { const P = window._ALTO_OUTLINE.parent || {}, d = id => { let n = 0; while(P[id]){ id = P[id]; n++; } return n; };
      const order = []; const walk = id => { order.push(id); ((window._ALTO_OUTLINE.kids || {})[id] || []).forEach(walk); };
      NODES.filter(n => !P[n.id]).forEach(n => walk(n.id));
      return order.map(d); })()""")
    inside = [c for c in cols if depth[c[0]] > 0]
    assert inside                                          # the sample is small, but not that small
    assert len(texts) == len(inside) and all(t.endswith("(continued)") for t in texts)   # one line for each column that begins mid-branch, none otherwise


def test_links_that_are_not_part_of_the_tree_are_kept_as_see_also(browser, built):
    _, f = built
    pg = _open(browser, f)
    _stage(pg, 2)
    texts = pg.evaluate("[...document.querySelectorAll('#alto-ink-host .ink-see')].map(e => e.textContent)")
    assert texts and all(t.startswith("See also ") and len(t) > 9 for t in texts)
    assert len(texts) >= 4                               # the sample's four cross links, at both ends


def test_a_link_asks_for_the_sheets_and_the_page_keeps_to_them(browser, built):
    _, f = built
    pg = _open(browser, f, hash_="#altoprint=ink&sheets=3")
    pg.wait_for_function("window.__printed > 0", timeout=20000)
    assert pg.evaluate("window._altoInkLast.sheets") == 3
    assert pg.evaluate("document.querySelectorAll('.ink-tile').length") == 3
    pg = _open(browser, f, hash_="#altoprint=ink&sheets=0")        # 0: as few as still read
    pg.wait_for_function("window.__printed > 0", timeout=20000)
    plan = pg.evaluate("window._altoInkLast")
    assert plan["flow"] and plan["s"] >= 0.5 or plan["sheets"] == 8


def test_a_horizontal_timeline_flows_into_the_sheets_asked_for(browser, built_lanes):
    _, f = built_lanes
    pg = _open(browser, f)
    for n in (1, 2):
        plan = _stage(pg, n)
        assert plan.get("flow") and plan["sheets"] <= n
        assert _pages(pg.pdf(prefer_css_page_size=True)) <= n
        pg.evaluate("window._altoInkUnstage()")


def test_the_notes_panel_list_has_the_sheet_choice_and_remembers_it(browser, built):
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("window.AltoShare.open()")
    sel = pg.locator("#share-dialog #ink-sheets")
    assert sel.count() == 1
    sel.select_option("2")
    pg.locator('#share-dialog .print-opt[data-print="ink"]').click()
    pg.wait_for_function("window.__printed > 0")
    assert pg.evaluate("window._altoInkLast.sheets") == 2
    assert pg.evaluate("localStorage.getItem('alto-ink-sheets')") == "2"

# ── the homepage, signed in to a stand-in account, through the private shell ──

CLOUD_STUB = """
const pages = [{key:'K1', tid:'contracts-outline', title:'Law', project:'Law', heading:'Contracts', units:['#4a9eff'], search:[], binned:0}];
window.AltoCloud = {
  enabled:true, known:true, user:{uid:'U1', email:'me@x.test', displayName:'Me'},
  signIn: async()=>{}, signOut: async()=>{}, onAuth(){},
  listPages: async()=>pages, listShared: async()=>[], purgeExpired: async()=>0,
  getPage: async()=>await (await fetch('/__page')).text(), getPageMeta: async()=>({updatedAt:'1'}),
  ensureMeta: async()=>{}, ensureTitle: async()=>{}, markViewed: async()=>{}, setTid(){},
  shareUrl: k=>location.origin+'/s/'+k, binTimeline: async()=>{}, moveTimeline: async()=>({}),
};
setTimeout(()=>{ try{ window.renderAccount && window.renderAccount(); }catch(e){} }, 0);
"""


@pytest.fixture()
def homepage(browser):
    from alto.build.pages import build_home
    from alto.build import private_shell
    from alto.build.single_file import private_page
    from alto.hosted import hosted_home
    brief, nodes, conns = load_brief(json.loads(OUTLINE.read_text(encoding="utf-8")))
    page = private_page(brief, build_timeline(brief, nodes, conns)[0], "Contracts")
    home = hosted_home(build_home([]))
    shell = private_shell.shell()
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    ctx.add_init_script(STUB_PRINT.replace("window.print=function(){",
        "window.print=function(){window.__text=document.body.innerText.slice(0,200);"))
    ctx.add_init_script("try{localStorage.setItem('alto-account-v1',JSON.stringify({provider:'google',name:'Me',email:'me@x.test',ts:'2026-10-06',v:1}))}catch(e){}")

    def route(r):
        u = r.request.url.split("#")[0]
        path = u.split("alto.test", 1)[-1]
        if path in ("/", "") or path.startswith("/?"):
            return r.fulfill(body=home, content_type="text/html")
        if path.startswith("/alto-cloud.js"):
            return r.fulfill(body=CLOUD_STUB, content_type="text/javascript")
        if path.startswith("/pv/"):
            return r.fulfill(body=shell, content_type="text/html")
        if path == "/__page":
            return r.fulfill(body=page, content_type="text/html")
        return r.fulfill(status=404, body="")
    ctx.route("http://alto.test/**", route)
    ctx.route(re.compile(r"^(?!http://alto\.test).*"), lambda r: r.abort())
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto("http://alto.test/")
    pg.wait_for_selector("a.course-tile.live", timeout=15000)
    yield ctx, pg, errors
    ctx.close()


@pytest.mark.parametrize("label,cls", [("Card list", "print-timeline"),
                                       ("Card list + detail pages", "print-full"),
                                       ("Detail pages only", "print-all"),
                                       ("Ink-saver", "print-ink")])
def test_the_homepage_prints_a_private_timeline_through_the_shell(homepage, label, cls):
    ctx, pg, errors = homepage
    pg.locator("a.course-tile.live .tile-share").click()
    pg.locator('.share-menu button[data-a="print"]').click()
    assert pg.locator(".share-menu .sm-title").inner_text() == "Contracts"
    labels = [b.inner_text().split("\n")[0] for b in pg.locator(".share-menu .sm-pick").all()]
    assert labels[:3] == ["Card list", "Card list + detail pages", "Detail pages only"] and labels[3].startswith("Ink-saver")
    with ctx.expect_page() as popup:
        pg.locator(".share-menu .sm-pick", has_text=label).first.click()
    tab = popup.value
    tab.wait_for_function("window.__printed > 0", timeout=30000)
    assert cls in tab.evaluate("window.__at")
    assert "altoprint" not in tab.evaluate("location.href")        # the shell dropped it
    assert pg.url.rstrip("/") == "http://alto.test"                # the user stays where they were
    assert not pg.locator(".share-scrim").count()                   # and the dialog is gone
    assert errors == []


def test_the_dialog_can_be_dismissed_without_opening_anything(homepage):
    ctx, pg, _ = homepage
    pg.locator("a.course-tile.live .tile-more").click()
    pg.locator(".share-menu button", has_text="Print…").click()
    n = len(ctx.pages)
    pg.keyboard.press("Escape")
    assert not pg.locator(".share-scrim").count() and len(ctx.pages) == n


def test_the_homepage_dialog_passes_the_sheet_choice_to_the_page(homepage):
    ctx, pg, errors = homepage
    pg.locator("a.course-tile.live .tile-share").click()
    pg.locator('.share-menu button[data-a="print"]').click()
    pg.locator(".share-menu .sm-sheets select").select_option("2")
    with ctx.expect_page() as popup:
        pg.locator(".share-menu .sm-pick", has_text="Ink-saver").first.click()
    tab = popup.value
    tab.wait_for_function("window.__printed > 0", timeout=30000)
    assert tab.evaluate("window._altoInkLast.sheets") == 2
    assert pg.evaluate("localStorage.getItem('alto-ink-sheets')") == "2"      # and the next print starts from it
    assert errors == []


# ── the print is said to be on its way ──────────────────────────────────────

def test_a_message_with_a_bar_is_up_from_the_click_until_the_print_is_done(browser, built):
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("window.print = function(){ window.__printed++; window.__shown = document.getElementById('alto-print-msg').classList.contains('on'); }; 0")      # (a function it is handed, evaluate would call)
    pg.evaluate("window.altoPrint('ink')")
    # up at once, before anything is staged, with a bar that has started
    assert pg.evaluate("document.getElementById('alto-print-msg').classList.contains('on')")
    assert abs(float(pg.evaluate("getComputedStyle(document.querySelector('#alto-print-msg .apm-bar')).height")[:-2]) - 6) < 0.2
    pg.wait_for_function("window.__printed > 0")
    assert pg.evaluate("window.__shown") is True                       # still up when the browser's own print starts
    assert "eta" in pg.evaluate("document.getElementById('alto-print-msg').className")      # and its bar and countdown keep moving (1.9.534)
    assert pg.evaluate("document.querySelector('#alto-print-msg .apm-s').textContent").startswith("Your browser is building the print preview")
    assert pg.evaluate("document.querySelector('#alto-print-msg .apm-strip').firstChild.textContent").startswith("About ")
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
    assert not pg.evaluate("document.getElementById('alto-print-msg').classList.contains('on')")
    assert not pg.evaluate("document.getElementById('alto-print-msg').offsetParent")


def test_the_message_is_never_on_the_paper(browser, built):
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("window._altoPrep.show(0.5, 'x')")
    pg.emulate_media(media="print")
    assert pg.evaluate("getComputedStyle(document.getElementById('alto-print-msg')).display") == "none"


def test_a_link_that_prints_shows_how_far_it_has_got_while_it_waits(browser, built):
    _, f = built
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    ctx.add_init_script("window.__printed=0;window.print=function(){window.__printed++;};window.__seen=[];"
                        "new MutationObserver(function(){var m=document.getElementById('alto-print-msg');"
                        "if(m&&m.classList.contains('on')){var i=m.querySelector('.apm-bar i');window.__seen.push(m.querySelector('.apm-s').textContent+'|'+(i&&i.style.transform));}"
                        "}).observe(document,{subtree:true,attributes:true,childList:true,characterData:true});")
    pg = ctx.new_page()
    pg.goto(f.as_uri() + "#altoprint=ink&sheets=2")
    pg.wait_for_function("window.__printed > 0", timeout=20000)
    seen = pg.evaluate("window.__seen")
    steps = {s.split("|")[0] for s in seen}
    assert {"Opening\u2026", "Fitting the cards to the sheets\u2026", "Your browser is building the print preview\u2026"} <= steps
    bars = [float(re.search(r"scaleX\(([\d.]+)\)", s.split("|")[1]).group(1)) for s in seen if "scaleX" in s]
    assert bars[0] < bars[-1] and min(bars) >= 0.03 and max(bars) <= 0.9            # it only goes forward
    ctx.close()


def test_safari_is_told_to_choose_landscape_and_chrome_is_not_bothered(browser, built):
    _, f = built
    for ua, says in (("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Safari/605.1.15", True),
                     ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", False)):
        ctx = browser.new_context(viewport={"width": 1400, "height": 900}, user_agent=ua)
        ctx.add_init_script(STUB_PRINT)
        pg = ctx.new_page()
        pg.goto(f.as_uri())
        pg.wait_for_timeout(800)
        pg.evaluate("window.altoPrint('ink')")
        hint = pg.evaluate("document.querySelector('#alto-print-msg .apm-h').textContent")
        assert ("Landscape" in hint) is says, ua
        ctx.close()


def test_the_tab_a_print_opens_in_says_so_at_once_instead_of_sitting_blank(browser):
    """The homepage opens the timeline in a new tab and the shell fetches the page before it can say anything of its own: until
    then the tab used to be the bare backdrop, and nothing looked as if it were happening."""
    from alto.build import private_shell
    shell = private_shell.shell()
    stub = CLOUD_STUB.replace("getPage: async()=>await (await fetch('/__page')).text()", "getPage: () => new Promise(()=>{})")
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    ctx.add_init_script("try{localStorage.setItem('alto-account-v1',JSON.stringify({provider:'google',name:'Me',email:'me@x.test',ts:'2026-10-06',v:1}))}catch(e){}")
    def route(r):
        path = r.request.url.split("#")[0].split("alto.test", 1)[-1]
        if path.startswith("/alto-cloud.js"):
            return r.fulfill(body=stub, content_type="text/javascript")
        if path.startswith("/pv/"):
            return r.fulfill(body=shell, content_type="text/html")
        return r.fulfill(status=404, body="")
    ctx.route("http://alto.test/**", route)
    pg = ctx.new_page()
    pg.goto("http://alto.test/pv/K1/#altoprint=ink&sheets=2")
    pg.wait_for_timeout(700)
    assert "alto-quiet" not in pg.evaluate("document.documentElement.className")      # not the bare backdrop
    assert pg.locator("#gate-body h1").text_content().startswith("Preparing your print")
    assert pg.locator("#gate-body .pbar i").count() == 1
    assert pg.evaluate("getComputedStyle(document.querySelector('#gate .card')).visibility") == "visible"
    pg.wait_for_timeout(1800)                                                           # and it is still there, not "Opening…"
    assert pg.locator("#gate-body h1").text_content().startswith("Preparing your print")
    ctx.close()
    # an ordinary open is untouched
    ctx = browser.new_context(viewport={"width": 1400, "height": 900})
    ctx.add_init_script("try{localStorage.setItem('alto-account-v1',JSON.stringify({provider:'google',name:'Me',email:'me@x.test',ts:'2026-10-06',v:1}))}catch(e){}")
    ctx.route("http://alto.test/**", route)
    pg = ctx.new_page()
    pg.goto("http://alto.test/pv/K1/")
    pg.wait_for_timeout(500)
    assert "alto-quiet" in pg.evaluate("document.documentElement.className")
    ctx.close()


def test_the_print_list_in_a_timeline_gives_the_same_message_and_choice(browser, built):
    """The share button opens the dialog by itself (not through AltoShare.open) and its Print buttons call the engine's own
    function: both used to go without the message and, the first, without the sheets choice."""
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("window.print = function(){ window.__printed++; window.__shown = document.getElementById('alto-print-msg').classList.contains('on'); }; 0")
    pg.evaluate("document.getElementById('notes-share-btn').click(); 0")
    assert pg.locator("#share-dialog #ink-sheets").count() == 1
    pg.locator("#share-dialog #ink-sheets").select_option("2")
    pg.locator('#share-dialog .print-opt[data-print="ink"]').click()
    assert pg.evaluate("document.getElementById('alto-print-msg').classList.contains('on')")        # up the moment it is clicked
    pg.wait_for_function("window.__printed > 0")
    assert pg.evaluate("window.__shown") is True and pg.evaluate("window._altoInkLast.sheets") == 2
    assert pg.evaluate("document.getElementById('share-dialog').classList.contains('visible')") is False   # and the dialog is gone
    for mode in ("timeline",):                              # the other prints get it too (all builds every page: slow under load)
        pg.evaluate("window._altoPrep.hide(); document.getElementById('notes-share-btn').click(); 0")
        pg.locator(f'#share-dialog .print-opt[data-print="{mode}"]').click()
        assert pg.evaluate("document.getElementById('alto-print-msg').classList.contains('on')")


def test_a_print_that_fails_says_so_on_screen(browser, built):
    _, f = built
    pg = _open(browser, f)
    pg.evaluate("window._altoPrep.fail(new Error('boom')); 0")
    assert pg.evaluate("document.querySelector('#alto-print-msg .apm-s').textContent") == "The print could not be prepared."
    assert "boom" in pg.evaluate("document.querySelector('#alto-print-msg .apm-h').textContent")
    assert pg.evaluate("getComputedStyle(document.querySelector('#alto-print-msg .apm-bar')).display") == "none"
    pg.evaluate("window._altoPrep.show(0.5, 'next'); 0")
    assert "err" not in pg.evaluate("document.getElementById('alto-print-msg').className")


# ── a System (hub-and-spoke) page ──────────────────────────────────────────
# Its cards are discs: the text sits in a .sol-body that only shows when a disc is enlarged. The compact sheets must bring the
# number, title and description back out to the card, and keep the case chips inside the bar.

SOLAR_STYLES = {
    "classic": "(()=>{var K=window._altoSolarLook,T=window._altoSolarStyle,L=window._altoHoloLayer;if(L)L.set(false);K.set('hub');T.set('classic');})()",
    "retro": "(()=>{var K=window._altoSolarLook,T=window._altoSolarStyle,L=window._altoHoloLayer;if(L)L.set(false);K.set('stars');T.set('retro');})()",
}


@pytest.fixture(scope="module")
def built_solar(tmp_path_factory):
    d = json.loads(OUTLINE.read_text(encoding="utf-8"))
    d["brief"]["layout"] = "solar"
    html, _ = build_timeline(*load_brief(d))
    f = tmp_path_factory.mktemp("print-solar") / "page.html"
    f.write_text(html, encoding="utf-8")
    return html, f


@pytest.mark.parametrize("style", sorted(SOLAR_STYLES))
def test_a_system_page_prints_each_card_with_its_number_title_and_text_and_its_chips_inside(browser, built_solar, style):
    _, f = built_solar
    pg = _open(browser, f)
    pg.evaluate(SOLAR_STYLES[style])
    pg.wait_for_timeout(600)
    assert pg.evaluate("document.documentElement.classList.contains('alto-solar')")
    _stage(pg, 0)
    got = pg.evaluate("""() => {
      const shown = e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden';
      const rect = e => e.getBoundingClientRect();
      const cards = [...document.querySelectorAll('#alto-ink-host .ink-card')];
      const chips = [];
      const rows = cards.map((c, i) => {
        const r = rect(c), t = c.querySelector('.node-title'), o = c.querySelector('.node-order'), d = c.querySelector('.node-desc');
        c.querySelectorAll('.node-footer > *').forEach(e => { if (shown(e)) { const q = rect(e); chips.push({i, l: q.left, t: q.top, r: q.right, b: q.bottom, cl: r.left, ct: r.top, cr: r.right, cb: r.bottom, pos: getComputedStyle(e).position}); } });
        return {title: t && shown(t) ? t.textContent.trim() : '', num: o && shown(o) ? o.textContent.trim() : '',
                desc: d ? (shown(d) ? d.textContent.trim() : null) : '', l: r.left, t: r.top, r: r.right, b: r.bottom};
      });
      return {rows, chips, n: NODES.length, leftovers: document.querySelectorAll('#alto-ink-host .sol-body, #alto-ink-host .sol-face, #alto-ink-host .sol-scrim, #alto-ink-host .sol-more, #alto-ink-host canvas').length};
    }""")
    rows, chips = got["rows"], got["chips"]
    assert len(rows) == got["n"]
    assert got["leftovers"] == 0                                              # none of the disc's dressing is on the sheet
    for r in rows:
        assert r["title"], r                                                  # the case or concept name is on every bar
        assert r["num"], r                                                    # and its path number
        assert r["desc"] is not None, r                                       # a description is shown, not hidden
    for i, a in enumerate(rows):                                              # no two bars overlap
        for b in rows[i + 1:]:
            assert a["r"] <= b["l"] + 0.5 or b["r"] <= a["l"] + 0.5 or a["b"] <= b["t"] + 0.5 or b["b"] <= a["t"] + 0.5, (a["title"], b["title"])
    assert chips                                                              # the sample's cases are chips
    for c in chips:                                                           # every chip sits inside its own bar, in the flow
        assert c["pos"] == "static", c
        assert c["l"] >= c["cl"] - 0.5 and c["r"] <= c["cr"] + 0.5 and c["t"] >= c["ct"] - 0.5 and c["b"] <= c["cb"] + 0.5, c
    for i, a in enumerate(chips):                                             # and no two chips overlap
        for b in chips[i + 1:]:
            assert a["r"] <= b["l"] + 0.5 or b["r"] <= a["l"] + 0.5 or a["b"] <= b["t"] + 0.5 or b["b"] <= a["t"] + 0.5, (a, b)


def test_an_outline_page_stages_the_same_cards_as_before_the_system_fix(browser, built):
    """The System clean-up is inert on any other page: no disc parts, no inline chip places, a visible text and chips in flow."""
    _, f = built
    pg = _open(browser, f)
    _stage(pg, 0)
    got = pg.evaluate("""() => ({
      parts: document.querySelectorAll('#alto-ink-host [class*="sol-"]').length,
      cards: document.querySelectorAll('#alto-ink-host .ink-card').length,
      kids: [...document.querySelectorAll('#alto-ink-host .ink-card')].map(c => [...c.children].map(k => k.className).join('|'))
    })""")
    assert got["parts"] == 0 and got["cards"] == pg.evaluate("NODES.length")
    assert all(k.split("|")[0] in ("node-order", "node-tag", "node-title") for k in got["kids"])      # as the outline always was
