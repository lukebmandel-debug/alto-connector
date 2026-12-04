"""Locked scrolling and nested branches (Luke 2026-12-03: "I just want it to work like a normal outline, but boudning the scrolling only
in that region. If cards start being enlarged, scrolling enlarges the next card in that direction like normal").

The scroll walks the main line only until a branch is entered (a click on its card, the arrows, or the pop-up by the open branch); inside,
it stays among that branch's cards. A scroll with a card enlarged steps it, bounded the same way. The path to a focused card stays lit.

Offline, silent: the repo's lanes fixture (tests/lanes_print_fixture.py), desktop WebKit."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SHOTS = Path(__import__("os").environ.get("ALTO_SHOTS") or __import__("tempfile").mkdtemp())
for p in (ROOT, ROOT / "tests", ROOT / "tools"):
    sys.path.insert(0, str(p))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = pm = None


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("no Playwright")
    import lanes_print_fixture as F
    s = pm.serve({"civ": build_timeline(*load_brief(F.brief(True)))[0]}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{s.server_address[1]}"
        b.close()
    s.shutdown()


ST = """() => { const K = window._altoLanesKids, c = document.getElementById('canvas'), p = document.getElementById('ln-branch-pop');
  const fam = id => { let x = id, n = 0; while (x && K.nest(x) && n++ < 20) x = K.nest(x); return x; };
  const f = window._focusedNodeId || '', kc = K.cursor(), id = f || kc, n = id && document.querySelector('#node-' + id + ' .node-card');
  const r = n && n.getBoundingClientRect(), pr = p && p.getBoundingClientRect(), nav = document.getElementById('lanes-nav').getBoundingClientRect();
  const op = e => { let o = 1; for (; e && e !== document.body; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const path = []; let q = f; while (q && K.nest(q)) { q = K.nest(q); path.push(op(document.querySelector('#node-' + q + ' .node-card'))); }
  return {f, kc, fam: fam(id), locked: K.locked(), left: c.scrollLeft, top: c.scrollTop, cur: window._altoLanesCurrent(), path,
    mid: r ? [Math.round(r.left + r.width / 2 - innerWidth / 2), Math.round(r.top + r.height / 2 - innerHeight / 2)] : null,
    pop: p && getComputedStyle(p).display !== 'none' ? {way: p.dataset.way, root: p.dataset.root, clear: pr.bottom <= nav.top && pr.right <= innerWidth} : null}; }"""

WHEEL = """([dx, dy]) => { const t = document.elementFromPoint(innerWidth / 2, innerHeight / 2) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, clientX: innerWidth / 2, clientY: innerHeight / 2, deltaX: dx, deltaY: dy, deltaMode: 0})); }"""


CLEAR = """() => { const K = window._altoLanesKids, f = window._focusedNodeId, box = s => { const e = document.querySelector(s); if (!e || getComputedStyle(e).display === 'none') return null; const r = e.getBoundingClientRect(); return r.width ? r : null; };
  const hit = (a, b) => !!(a && b && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1);
  const card = box('#node-' + f + ' .node-card'), p = box('#ln-branch-pop'), pa = K.nest(f);
  return {title: pa ? hit(card, box('#node-' + pa + ' .node-title')) : false,
          pop: ['#node-' + f + ' .node-card', '#ln-mm', '#lanes-nav', '#ln-offer'].filter(s => hit(p, box(s)))}; }"""


def _clear_of(pg):
    pg.wait_for_timeout(900)
    got = pg.evaluate(CLEAR)
    assert got == {"title": False, "pop": []}, got


def _scroll(pg, dx, dy, n=14):
    for _ in range(n):
        pg.evaluate(WHEEL, [dx, dy])
        pg.wait_for_timeout(10)
    pg.wait_for_timeout(1500)


@pytest.fixture()
def page(site):
    b, base = site
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/civ.html", wait_until="load")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1800)
    fams = pg.evaluate("() => window._altoLanesGeo.fams")
    root = max(fams, key=lambda r: len(fams[r]))
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1800)
    yield pg, root, fams[root]
    assert not errs, errs
    ctx.close()


def test_the_scroll_stays_on_the_line_until_a_branch_is_entered_then_inside_it(page, tmp_path):
    pg, root, fam = page
    a = pg.evaluate(ST)
    assert a["pop"] == {"way": "in", "root": root, "clear": True} and not a["locked"], a
    pg.screenshot(path=str(SHOTS / "lockscroll-1-enter-button.png"))
    _scroll(pg, 0, 12, 5)                                              # not entered: a scroll travels the line, never up or down
    b = pg.evaluate(ST)
    assert abs(b["top"] - a["top"]) < 1.5 and b["left"] > a["left"] + 20, (a, b)
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1800)
    pg.click("#ln-branch-pop")
    pg.wait_for_timeout(900)
    c = pg.evaluate(ST)
    assert c["locked"] == root and c["kc"] in fam and c["pop"]["way"] == "out", c
    assert abs(c["mid"][0]) < 40 and abs(c["mid"][1]) < 90, c          # the card it lands on is centred
    pg.screenshot(path=str(SHOTS / "lockscroll-2-entered.png"))
    for d in (60, -60):                                                # to either end, and no further
        _scroll(pg, d, d, 60)
        e1 = pg.evaluate(ST)
        _scroll(pg, d, d, 10)
        e2 = pg.evaluate(ST)
        assert abs(e1["left"] - e2["left"]) < 1.5 and abs(e1["top"] - e2["top"]) < 1.5, (e1, e2)
        assert e2["locked"] == root and e2["cur"] in [root] + fam, e2
    pg.screenshot(path=str(SHOTS / "lockscroll-3-branch-end.png"))
    pg.click("#ln-branch-pop")
    pg.wait_for_timeout(1800)
    f = pg.evaluate(ST)
    assert not f["locked"] and not f["kc"] and f["cur"] == root and f["pop"]["way"] == "in", f
    pg.screenshot(path=str(SHOTS / "lockscroll-4-back.png"))


def test_a_scroll_steps_the_enlarged_card_inside_its_region_with_the_path_lit(page):
    pg, root, fam = page
    pg.evaluate("(i) => window.enterFocus(i)", fam[0])
    pg.wait_for_timeout(1200)
    _clear_of(pg)                                                              # the first child: its parent's title in view
    seen = [pg.evaluate(ST)]
    assert seen[0]["locked"] == root, seen
    for _ in range(len(fam) + 3):
        _scroll(pg, 0, 30, 4)
        seen.append(pg.evaluate(ST))
    ids = [s["f"] for s in seen]
    assert len(set(ids)) >= 3 and all(i in fam for i in ids), (ids, fam)       # stepped, never out of the branch
    assert ids[-1] == ids[-2], ids                                             # and stops at its last
    s = seen[-1]
    pg.screenshot(path=str(SHOTS / "lockscroll-5-enlarged-path-lit.png"))
    assert s["path"] and min(s["path"]) > 0.95, s                              # parent and every card between: fully lit
    assert abs(s["mid"][0]) < 420, s                                           # centred, or moved aside off its parent
    _clear_of(pg)
    assert pg.inner_text("#lanes-nav .lnv-txt").startswith("Branch "), pg.inner_text("#lanes-nav .lnv-txt")
    pg.screenshot(path=str(SHOTS / "lockscroll-5-enlarged-path-lit.png"))
    for _ in range(len(fam) + 3):
        _scroll(pg, 0, -30, 4)
    assert pg.evaluate(ST)["f"] in fam                                         # a scroll back never leaves by itself
    pg.keyboard.press("Escape")                                                # the way back, a card still enlarged
    pg.wait_for_timeout(1200)
    e = pg.evaluate(ST)
    assert not e["locked"] and e["f"] in ("", root), e
    pg.evaluate("(i) => window.enterFocus(i)", root)                           # on the main line: scroll goes event to event
    pg.wait_for_timeout(1200)
    _scroll(pg, 0, 30, 4)
    assert not pg.inner_text("#lanes-nav .lnv-txt").startswith("Branch ")      # the line's own count again
    m = pg.evaluate(ST)
    assert m["f"] and m["f"] != root and m["f"] == m["fam"] and not m["locked"], m
