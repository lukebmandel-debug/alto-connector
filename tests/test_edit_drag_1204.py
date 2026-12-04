"""Manual edit: a card lands where it is let go, and Extend works only when it is on (B-1204-EDITDRAG, Luke 2026-12-04,
Criminal Law outline, desktop Safari):
  "i'm trying to get 15.b.1.1 right under 15.b.1, but it either lands here or much further away than i want it, please
   fix the core issue with card movement in manual editing"
  "extend seems to be active whether i press the button for it or not, and now I can't get the page to not scroll
   sideways. Please fix so that extend only works if activated"

WebKit, an outline shaped like his unit 15 (tests/edit_drag_fixture.py), the bar's Card switch on:
  * a child dropped just below its parent lands within 12 px of where it was let go, touching nothing, at 100% and
    at a smaller, Retina view; the card held shows that spot; undo, a reload and the built page keep the spot;
  * dropped on another card it is nudged clear, by no more than its own height + 16 px, and is not re-filed;
  * without Extend nothing scrolls sideways: in edit mode, after a drag to the right edge, after Done and a reload,
    and on a page whose stored offsets already stood past the edge; Extend on opens the board, off closes it at once.
Skipped when Playwright or WebKit is not installed."""
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edit_drag_fixture as F  # noqa: E402
from test_outline_branch_drag import FAKE, GEO, _touching  # noqa: E402

from alto.build.builder import build_timeline, load_brief  # noqa: E402

BOX = "(i)=>{var r=document.querySelector('#node-'+i+' .node-card').getBoundingClientRect(); return [r.left,r.top,r.width,r.height];}"
OPS = "(()=>{var k=Object.keys(localStorage).filter(k=>k.indexOf('alto-ed-')===0)[0]; return k ? JSON.parse(localStorage.getItem(k)).ops : {};})()"
WIDE = """(()=>{var c=document.getElementById('canvas'), d=document.scrollingElement||document.documentElement;
  return {cv: c.scrollWidth - c.clientWidth, doc: d.scrollWidth - d.clientWidth, wide: document.documentElement.classList.contains('alto-xwide')};})()"""
P, C = "s21-dur", "s21-mn"


def _serve(tmp, pages):
    from alto.build import backgrounds_import as bi, holo, phone, retro
    for name, data in pages.items():
        (tmp / name).write_text(build_timeline(*load_brief(data))[0], encoding="utf-8")
    for folder, (name, text) in (("holo", holo.holo_asset()), ("retro", retro.retro_asset()), ("phone", phone.phone_asset())):
        (tmp / folder).mkdir(exist_ok=True)
        (tmp / folder / name).write_text(text, encoding="utf-8")
    lib, js = bi.site_file()
    (tmp / lib).write_text(js, encoding="utf-8")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp))
    h.log_message = lambda *a: None
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    socketserver.ThreadingTCPServer.daemon_threads = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    pytest.importorskip("playwright.sync_api")
    stuck = F.brief()
    stuck["brief"]["placement"]["s21-gbmi"] = {"shift": [1500, -1300]}       # stored past the right edge (a page stuck wide)
    srv = _serve(tmp_path_factory.mktemp("editdrag"), {"page.html": F.brief(), "stuck.html": stuck})
    yield f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    pw = pytest.importorskip("playwright.sync_api")
    p = pw.sync_playwright().start()
    try:
        b = p.webkit.launch()
    except Exception as e:      # no browser downloaded
        p.stop()
        pytest.skip(f"no webkit: {e}")
    yield b
    b.close()
    p.stop()


def _open(browser, url, vp=(1400, 900), dsf=1, card=True):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, device_scale_factor=dsf)
    ctx.add_init_script(FAKE)
    if card:
        ctx.add_init_script("try{ localStorage.setItem('alto-drag-moves', 'card'); }catch(e){}")
    pg = ctx.new_page()
    pg.goto(url)
    pg.wait_for_timeout(1500)
    return pg


def _edit(pg):
    pg.click("#alto-edit-pill .aep-manual")
    pg.wait_for_timeout(800)


def _show(pg, i):
    """Card i near the top of the window (clear of the edges, where a held card scrolls the page)."""
    pg.evaluate("(i)=>{ document.getElementById('node-'+i).scrollIntoView({block:'start'}); var c=document.getElementById('canvas'); c.scrollTop-=140; window.scrollBy(0,-140); }", i)
    pg.wait_for_timeout(400)


def _carry(pg, i, tx, ty, grab=0.2):
    """Press card i (its left edge, `grab` of the way down) and carry it so its top-left is at (tx, ty). Left held;
    returns the box drawn for it while held and the words by the pointer."""
    r = pg.evaluate(BOX, i)
    x, y = r[0] + 3, r[1] + r[3] * grab
    pg.mouse.move(x, y)
    pg.wait_for_timeout(200)
    pg.mouse.down()
    pg.mouse.move(x + 10, y + 8)
    pg.wait_for_timeout(80)
    for s in range(1, 11):
        pg.mouse.move(x + (tx - r[0]) * s / 10, y + (ty - r[1]) * s / 10)
        pg.wait_for_timeout(40)
    pg.wait_for_timeout(500)
    return pg.evaluate(BOX, i), pg.evaluate("(document.getElementById('aed-rztip')||{}).textContent||''")


def _drop(pg):
    pg.mouse.up()
    pg.wait_for_timeout(1000)


def _k(pg):
    return pg.evaluate("(()=>{var c=document.querySelector('#node-%s .node-card'); return c.getBoundingClientRect().width/c.offsetWidth;})()" % P)


def _rel(pg):
    """The child's place against its parent's, in the outline's px."""
    g = pg.evaluate(GEO)
    return g[C]["l"] - g[P]["l"], g[C]["t"] - g[P]["t"]


def _below(pg):
    """Where to drop the child: right under its parent, 16 screen px down, centred under it (clear of the cards
    beside it in Luke's layout)."""
    pb, cb = pg.evaluate(BOX, P), pg.evaluate(BOX, C)
    return pb[0] + (pb[2] - cb[2]) / 2, pb[1] + pb[3] + 16


def _off(box, w, tx, ty):
    """How far a card's place is from (tx, ty), its top-left there at width w: by its centre and top (a card under
    the pointer is drawn a little larger about its centre)."""
    return abs(box[0] + box[2] / 2 - tx - w / 2), abs(box[1] - ty)


@pytest.mark.parametrize("vp,dsf", [((1400, 900), 1), ((1050, 760), 2)])
def test_a_card_dropped_under_its_parent_lands_there(browser, site, vp, dsf):
    pg = _open(browser, site + "page.html", vp, dsf)
    _edit(pg)
    _show(pg, P)
    rel0 = _rel(pg)
    tx, ty = _below(pg)
    w = pg.evaluate(BOX, C)[2]
    held, tip = _carry(pg, C, tx, ty)
    assert "Goes" not in tip and "nearest" not in tip, tip                # placed as held, never re-filed under a card
    assert max(_off(held, w, tx, ty)) <= 12, (held, tx, ty, tip)
    _drop(pg)
    got = pg.evaluate(BOX, C)
    assert max(_off(got, w, tx, ty)) <= 12, (got, tx, ty)
    assert max(_off(got, held[2], held[0], held[1])) <= 2, (got, held)     # the drop is what was shown
    assert _touching(pg.evaluate(GEO), 8) == []
    ops = pg.evaluate(OPS)
    assert not [k for k in ops if k.startswith(("rp|", "so|"))], ops
    rel1 = _rel(pg)
    # undo puts it back, redo brings it again
    pg.mouse.move(5, 5)
    pg.keyboard.press("Meta+z")
    pg.wait_for_timeout(800)
    assert max(abs(a - b) for a, b in zip(_rel(pg), rel0)) <= 1
    pg.keyboard.press("Meta+Shift+z")
    pg.wait_for_timeout(800)
    assert max(abs(a - b) for a, b in zip(_rel(pg), rel1)) <= 1
    # a reload keeps it
    pg.reload()
    pg.wait_for_timeout(1800)
    assert max(abs(a - b) for a, b in zip(_rel(pg), rel1)) <= 1
    pg.context.close()


def test_the_built_page_keeps_the_spot(browser, site, tmp_path):
    """The connector folds p|<id>|shift into brief.placement; the page built with it has the card where it was dropped."""
    pg = _open(browser, site + "page.html")
    _edit(pg)
    _show(pg, P)
    tx, ty = _below(pg)
    _carry(pg, C, tx, ty)
    _drop(pg)
    rel1, shift = _rel(pg), pg.evaluate(OPS)["p|%s|shift" % C]["v"]
    pg.context.close()
    d = F.brief()
    d["brief"]["placement"][C]["shift"] = shift
    srv = _serve(tmp_path, {"built.html": d})
    try:
        pg = _open(browser, f"http://127.0.0.1:{srv.server_address[1]}/built.html")
        assert max(abs(a - b) for a, b in zip(_rel(pg), rel1)) <= 1
        assert _touching(pg.evaluate(GEO), 8) == []
        pg.context.close()
    finally:
        srv.shutdown()


def test_a_card_dropped_on_another_is_nudged_clear(browser, site):
    pg = _open(browser, site + "page.html")
    _edit(pg)
    _show(pg, P)
    pb, cb = pg.evaluate(BOX, P), pg.evaluate(BOX, C)
    tx, ty = _below(pg)
    ty -= 36                                                                # on its parent's foot (Luke's shot: it covered the parent)
    held, tip = _carry(pg, C, tx, ty)
    assert "Goes" not in tip, tip
    _drop(pg)
    got = pg.evaluate(BOX, C)
    assert max(_off(got, cb[2], tx, ty)) <= cb[3] + 16, (got, tx, ty, cb)
    assert got[1] >= pb[1] + pb[3] + 8, (got, pb)                           # below its parent, clear of it
    assert max(_off(got, held[2], held[0], held[1])) <= 2, (got, held)
    assert _touching(pg.evaluate(GEO), 8) == []
    assert pg.evaluate("window._ALTO_OUTLINE.parent['%s']" % C) == P
    pg.context.close()


def _narrow(pg):
    w = pg.evaluate(WIDE)
    assert w["cv"] <= 1 and w["doc"] <= 1 and not w["wide"], w


def _to_right_edge(pg):
    rid = pg.evaluate("""(()=>{var best=null,bx=-1e9; document.querySelectorAll('#world .node').forEach(function(el){
      var r=el.querySelector('.node-card').getBoundingClientRect(); if(r.top>90&&r.bottom<innerHeight-90&&r.right>bx){bx=r.right;best=el.id.slice(5);}}); return best;})()""")
    r = pg.evaluate(BOX, rid)
    _carry(pg, rid, pg.viewport_size["width"] - 20, r[1])
    _drop(pg)
    return rid


def test_without_extend_nothing_scrolls_sideways(browser, site):
    pg = _open(browser, site + "page.html")
    _narrow(pg)
    _edit(pg)
    _narrow(pg)
    assert "on" not in pg.get_attribute("#alto-edit-exit .ee-ext", "class").split()
    rid = _to_right_edge(pg)
    _narrow(pg)
    r = pg.evaluate(BOX, rid)
    assert r[0] + r[2] <= pg.evaluate("document.getElementById('canvas').getBoundingClientRect().right") + 1
    assert any(k.startswith("p|" + rid) for k in pg.evaluate(OPS))     # (it did move, as far as the page goes)
    pg.click("#alto-edit-exit .ee-done")
    pg.wait_for_timeout(800)
    _narrow(pg)
    pg.reload()
    pg.wait_for_timeout(1800)
    _narrow(pg)
    pg.context.close()


def test_a_page_stored_wide_is_narrow_without_extend(browser, site):
    pg = _open(browser, site + "stuck.html")
    _narrow(pg)
    g = pg.evaluate(GEO)
    assert g["s21-gbmi"]["l"] + g["s21-gbmi"]["w"] <= 1700
    _edit(pg)
    _narrow(pg)
    pg.context.close()


def test_extend_on_opens_the_board_and_off_closes_it(browser, site):
    pg = _open(browser, site + "page.html")
    _edit(pg)
    pg.click("#alto-edit-exit .ee-ext")
    pg.wait_for_timeout(800)
    assert "on" in pg.get_attribute("#alto-edit-exit .ee-ext", "class").split()
    _to_right_edge(pg)
    _to_right_edge(pg)
    w = pg.evaluate(WIDE)
    assert w["wide"] and w["cv"] > 1, w
    pg.click("#alto-edit-exit .ee-ext")
    pg.wait_for_timeout(800)
    assert "on" not in pg.get_attribute("#alto-edit-exit .ee-ext", "class").split()
    _narrow(pg)
    pg.click("#alto-edit-exit .ee-done")
    pg.wait_for_timeout(800)
    _narrow(pg)
    pg.reload()
    pg.wait_for_timeout(1800)
    _narrow(pg)
    pg.context.close()


# ── the rebuild lands every card where the editor showed it ─────────────────
# Luke's Criminal Law, 2026-12-04 (ORG incident notes crim-law-edits-log-1204.json): in one session he re-filed
# M'Naghten and Irresistible Impulse (rp|) under Durham and MPC, then dragged cards of the unit, two of them 1,038
# and 1,300 px up past the other cards. The page showed the drags over the tree as it was; the fold re-filed the
# cards, the layout laid the unit out afresh, and the same offsets landed elsewhere — on other cards, which the
# collision pass then pushed about. The page now saves where it shows each card of such a unit (pl|at), and the
# layout keeps it (placement `at`).

def _unit(g):
    return {k: v for k, v in g.items() if k.startswith("s21")}


def test_the_rebuilt_page_lands_every_card_where_the_editor_showed_it(browser, tmp_path):
    from alto.edits import fold
    from test_manual_edit import Store
    d = F.brief(unfiled=True)
    srv = _serve(tmp_path, {"inc.html": d})
    try:
        pg = _open(browser, f"http://127.0.0.1:{srv.server_address[1]}/inc.html")
        _edit(pg)
        # re-filed under other cards, as he did, then dragged: one by hand, two far up past the unit's other cards
        assert pg.evaluate("window._altoEditChanges([['rp|s21-mn', 's21-dur']]) && window._altoEditChanges([['rp|s21-ii', 's21-mpc']])")
        pg.wait_for_timeout(900)
        _show(pg, P)
        tx, ty = _below(pg)
        _carry(pg, C, tx, ty)
        _drop(pg)
        for i, dy in (("s21-prac", -1038), ("s21-gbmi", -1300)):
            assert pg.evaluate("(a)=>window._altoEditChanges([['p|' + a[0] + '|shift', [a[1], a[2]]]])", [i, 40, dy])
            pg.wait_for_timeout(700)
        pg.wait_for_timeout(1500)                                            # (saved: the page's snapshot goes with it)
        shown = _unit(pg.evaluate(GEO))
        store = pg.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).filter(k=>k.indexOf('alto-ed-')===0)[0]))")
        assert "pl|at" in store["ops"] and "p|%s|shift" % C in store["ops"], sorted(store["ops"])
        pg.context.close()
        st = Store(d)
        st.edits = store
        r = fold(st, "u", "t1")
        assert r and not r.get("error") and not r["conflicts"], r
        assert {n["id"]: n.get("parent") for n in st.nodes}["s21-mn"] == "s21-dur"
        (tmp_path / "rebuilt.html").write_text(build_timeline(*load_brief({"brief": st.doc["brief"], "nodes": st.nodes, "connections": []}))[0], encoding="utf-8")
        pg = _open(browser, f"http://127.0.0.1:{srv.server_address[1]}/rebuilt.html")
        got = _unit(pg.evaluate(GEO))
        # (by centres: a card in edit mode wears its controls and is drawn taller about the place the layout gives it)
        def mid(g, k):
            return g[k]["l"] + g[k]["w"] / 2, g[k]["t"] + g[k]["h"] / 2
        off = {k: tuple(round(a - b) for a, b in zip(mid(got, k), mid(shown, k))) for k in shown}
        assert all(abs(a) <= 3 and abs(b) <= 3 for a, b in off.values()), off
        assert _touching(got, 8) == []
        _edit(pg)                                                             # and the editor opens on the same page
        again = _unit(pg.evaluate(GEO))
        assert all(max(abs(a - b) for a, b in zip(mid(again, k), mid(shown, k))) <= 3 for k in shown), {k: (mid(again, k), mid(shown, k)) for k in shown}
        pg.context.close()
    finally:
        srv.shutdown()
