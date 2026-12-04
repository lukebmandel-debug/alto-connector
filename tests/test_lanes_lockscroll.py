"""Locked scrolling and nested branches (Luke 2026-12-03: "I just want it to work like a normal outline, but boudning the scrolling only
in that region. If cards start being enlarged, scrolling enlarges the next card in that direction like normal").

Compact view (Luke 2026-12-03, drop-down rows): an open branch is a row under its card; the scroll steps along that row only, one card a
swipe, one camera move a step. In the Expanded view the scroll stays among the branch's cards. A scroll with a card enlarged steps it, bounded the same way. The path to a focused card stays lit.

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


ST = """() => { const K = window._altoLanesKids, c = document.getElementById('canvas'), p = document.getElementById('ln-trail');
  const fam = id => { let x = id, n = 0; while (x && K.nest(x) && n++ < 20) x = K.nest(x); return x; };
  const f = window._focusedNodeId || '', kc = K.cursor(), id = f || kc, n = id && document.querySelector('#node-' + id + ' .node-card');
  const r = n && n.getBoundingClientRect(), pr = p && p.getBoundingClientRect(), nav = document.getElementById('lanes-nav').getBoundingClientRect();
  const op = e => { let o = 1; for (; e && e !== document.body; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };
  const path = []; let q = f; while (q && K.nest(q)) { q = K.nest(q); path.push(op(document.querySelector('#node-' + q + ' .node-card'))); }
  return {f, kc, fam: fam(id), locked: K.locked(), left: c.scrollLeft, top: c.scrollTop, cur: window._altoLanesCurrent(), path,
    mid: r ? [Math.round(r.left + r.width / 2 - innerWidth / 2), Math.round(r.top + r.height / 2 - innerHeight / 2)] : null,
    trail: p && getComputedStyle(p).display !== 'none' ? [...p.querySelectorAll('button')].map(b => b.dataset.id) : []}; }"""

WHEEL = """([dx, dy]) => { const t = document.elementFromPoint(innerWidth / 2, innerHeight / 2) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, clientX: innerWidth / 2, clientY: innerHeight / 2, deltaX: dx, deltaY: dy, deltaMode: 0})); }"""


CLEAR = """() => { const K = window._altoLanesKids, f = window._focusedNodeId, box = s => { const e = document.querySelector(s); if (!e || getComputedStyle(e).display === 'none') return null; const r = e.getBoundingClientRect(); return r.width ? r : null; };
  const hit = (a, b) => !!(a && b && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1);
  const card = box('#node-' + f + ' .node-card'), p = box('#ln-trail'), pa = K.nest(f);
  return {title: pa ? hit(card, box('#node-' + pa + ' .node-title')) : false,
          trail: ['#node-' + f + ' .node-card', '#ln-mm', '#lanes-nav', '#ln-offer'].filter(s => hit(p, box(s)))}; }"""


def _clear_of(pg):
    pg.wait_for_timeout(900)
    got = pg.evaluate(CLEAR)
    assert got == {"title": False, "trail": []}, got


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


# ── Compact: drop-down rows, on the Civ-Pro-sized fixture (nested up to 3 deep) ──
ROW = """() => { const K = window._altoLanesKids, kc = K.cursor(), p = kc && K.nest(kc), c = document.getElementById('canvas');
  const row = p ? [...document.querySelectorAll('#world .node.ln-kid:not(.ln-kid-shut)')].map(n => n.id.slice(5)).filter(i => K.nest(i) === p) : [];
  const box = i => document.querySelector('#node-' + i + ' .node-card').getBoundingClientRect(), r = kc && box(kc), pr = p && box(p);
  return {kc, p, row, open: K.openList(), dx: r ? Math.round(r.left + r.width / 2 - innerWidth / 2) : null, below: r ? Math.abs(r.top - pr.top) > 30 : null,
    off: p ? Math.round(Math.abs((Math.min(...row.map(i => box(i).left)) + Math.max(...row.map(i => box(i).right))) / 2 - (pr.left + pr.right) / 2)) : null,
    parentOp: p ? +getComputedStyle(document.querySelector('#node-' + p + ' .node-card')).opacity : 1, left: c.scrollLeft, top: c.scrollTop}; }"""
MOVES = """() => { const c = document.getElementById('canvas'); window._mv = []; const t0 = performance.now();
  (function f() { window._mv.push([c.scrollLeft, c.scrollTop]); if (performance.now() - t0 < 900) requestAnimationFrame(f); })(); }"""


def _one_move(pg):
    """the camera's way to where it ends never turns back: one eased move, no second one"""
    mv = pg.evaluate("window._mv")
    for ax in (0, 1):
        v = [m[ax] for m in mv]
        d = [b - a for a, b in zip(v, v[1:]) if abs(b - a) > 1.5]
        assert all(x > 0 for x in d) or all(x < 0 for x in d), (pg.evaluate("[window._altoLanesKids.cursor(), window._altoLanesCurrent()]"), ax, [x for i, x in enumerate(v) if not i or x != v[i - 1]])


def test_rows_open_centred_step_inside_their_bounds_and_close_back_to_the_parent(site):
    b, base = site
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{base}/civ.html", wait_until="load")
    pg.wait_for_timeout(3000)
    pg.evaluate("() => document.querySelector('#ln-offer button:last-child')?.click()")
    root, mid = pg.evaluate("""() => { const K = window._altoLanesKids, ids = Object.keys(window._ALTO_LANES.ev);
      const all = ids.filter(i => K.nest(i) && K.nest(K.nest(i)) && !K.nest(K.nest(K.nest(i)))), deep = all[all.length >> 1];      /* mid-timeline: no row is held at the page's left edge */ const m = K.nest(deep); return [K.nest(m), m]; }""")
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1600)

    def key(k):
        pg.evaluate(MOVES)
        pg.keyboard.press(k)
        pg.wait_for_timeout(1100)
        _one_move(pg)
        return pg.evaluate(ROW)

    r = key("ArrowDown")
    assert r["p"] == root and r["kc"] == r["row"][0] and r["below"] and r["off"] <= 4 and r["parentOp"] > .95, r
    if r["kc"] == mid:                                                    # (a row just opened is centred whole: step off and back)
        key("ArrowRight")
        r = key("ArrowLeft")
    while r["kc"] != mid:
        r = key("ArrowRight")
    assert abs(r["dx"]) < 40, r                                          # each step centres its card
    r = key("ArrowDown")                                                 # a deeper row
    assert r["p"] == mid and r["open"][0] == mid and root in r["open"] and r["off"] <= 4, r
    row = r["row"]
    pg.keyboard.press("Enter")                                           # (1204: a row steps by the wheel once Enter locks it; unlocked it pans)
    pg.wait_for_timeout(500)
    assert pg.evaluate("window._altoLanesKids.locked()") == mid
    seen = [r["kc"]]
    for _ in range(len(row) + 2):                                        # a swipe, one card; never out of the row
        _scroll(pg, 0, 30, 4)
        seen.append(pg.evaluate(ROW)["kc"])
    assert seen[:len(row)] == row and set(seen[len(row):]) == {row[-1]}, (seen, row)
    pg.evaluate("(i) => window.enterFocus(i)", row[0])                   # enlarged: the same, bounded to the row
    pg.wait_for_timeout(1200)
    _clear_of(pg)
    got = []
    for _ in range(len(row) + 1):
        _scroll(pg, 0, 30, 4)
        got.append(pg.evaluate("window._focusedNodeId"))
    assert set(got) <= set(row) and got[-1] == row[-1], (got, row)
    s = pg.evaluate(ST)
    assert s["path"] and min(s["path"]) > .95 and s["trail"][:2] == [root, mid], s
    pg.keyboard.press("Escape")                                          # (1204: Esc lets the lock go first)
    pg.wait_for_timeout(500)
    assert not pg.evaluate("window._altoLanesKids.locked()")
    pg.keyboard.press("Escape")                                          # one level up, still enlarged
    pg.wait_for_timeout(1200)
    assert pg.evaluate("window._focusedNodeId") == mid and pg.evaluate("window._altoLanesKids.openList()") == [root]
    pg.evaluate("exitFocus()")
    pg.wait_for_timeout(1200)
    pg.click(f"#ln-trail button[data-id='{root}']")                      # the trail: back to the line, the row folded
    pg.wait_for_timeout(1200)
    r = pg.evaluate(ROW)
    assert not r["kc"] and not r["open"] and pg.evaluate("window._altoLanesCurrent()") == root, r
    assert not pg.evaluate("!!document.getElementById('ln-branch-pop')")
    assert not errs, errs
    ctx.close()
