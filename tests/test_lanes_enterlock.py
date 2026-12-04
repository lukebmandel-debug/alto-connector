"""Desktop lanes: free scroll with branches open, Enter to lock (Luke 2026-12-04: "bring back free scrolling with nested branches open on
desktop, but give the user the option to lock in on a specific branch by pressing enter, and enter again to exit. Other than that, when no
branches open, normal navigation without vertical scroll").

No branch open: the wheel steps event to event, no vertical scroll. A branch open, nothing locked: the wheel pans the board both ways and
never moves the focus or the lit path. Enter locks the row of the focused card (steps stay in the row, the ends hold, a pill shows); Enter,
Esc or the pill let it go; a click on a card in another row lets it go and moves there; a deeper branch moves the lock; closing the locked
row lets it go. Enter in a text field does nothing. Phones are unchanged.

Offline, silent: the repo's 3-deep lanes fixture (tests/lanes_print_fixture.py), WebKit."""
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


ST = """() => { const K = window._altoLanesKids, c = document.getElementById('canvas'), kc = K.cursor(), pill = document.getElementById('ln-lock');
  const lit = [...document.querySelectorAll('#world .node.ln-cur, #world .node.ln-kc, #world .node.ln-path, #world .node.focused')].map(n => n.id + ':' + n.className.split(' ').filter(x => /^(ln-cur|ln-kc|ln-path|focused)$/.test(x)).sort().join(',')).sort();
  const row = kc && K.nest(kc) ? [...document.querySelectorAll('#world .node.ln-kid:not(.ln-kid-shut)')].map(n => n.id.slice(5)).filter(i => K.nest(i) === K.nest(kc)) : [];
  return {kc, f: window._focusedNodeId || '', locked: K.locked(), free: window._altoLanesFree(), open: K.openList(), cur: window._altoLanesCurrent(), row,
    left: Math.round(c.scrollLeft), top: Math.round(c.scrollTop), lit, moving: !!(window._altoLanesTravel() || {}).moving,
    pill: pill && getComputedStyle(pill).display !== 'none' ? pill.textContent : ''}; }"""

WHEEL = """([dx, dy]) => { const t = document.elementFromPoint(innerWidth / 2, innerHeight / 2) || document.body;
  t.dispatchEvent(new WheelEvent('wheel', {bubbles: true, cancelable: true, clientX: innerWidth / 2, clientY: innerHeight / 2, deltaX: dx, deltaY: dy, deltaMode: 0})); }"""


def _scroll(pg, dx, dy, n=14, settle=1500):
    for _ in range(n):
        pg.evaluate(WHEEL, [dx, dy])
        pg.wait_for_timeout(10)
    pg.wait_for_timeout(settle)


def _open(site, w=1440, h=900, q="", phone=False):
    b, base = site
    kw = {"viewport": {"width": w, "height": h}}
    if phone:
        kw.update(is_mobile=True, has_touch=True, device_scale_factor=3,
                  user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    pg._errs = []
    pg.on("pageerror", lambda e: pg._errs.append(str(e)))
    pg.goto(f"{base}/civ.html{q}", wait_until="load")
    pg.wait_for_timeout(3000)
    return ctx, pg


def _ids(pg):
    """a main-line event mid-timeline with a branch whose row holds a card with a row of its own"""
    return pg.evaluate("""() => { const K = window._altoLanesKids, ids = Object.keys(window._ALTO_LANES.ev);
      const all = ids.filter(i => K.nest(i) && K.nest(K.nest(i)) && !K.nest(K.nest(K.nest(i)))), deep = all[all.length >> 1];
      const m = K.nest(deep), root = K.nest(m), bare = ids.find(i => !K.nest(i) && !ids.some(j => K.nest(j) === i));
      return [root, m, bare]; }""")


def test_free_scroll_enter_locks_and_every_way_out(site):
    ctx, pg = _open(site)
    pg.evaluate("() => document.querySelector('#ln-offer button:last-child')?.click()")
    root, mid, bare = _ids(pg)

    # no branch open: the wheel steps event to event, the height never changes
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1600)
    a = pg.evaluate(ST)
    assert a["cur"] == root and not a["free"] and not a["open"], a
    _scroll(pg, 0, 30, 6)
    b = pg.evaluate(ST)
    assert b["cur"] != root and not b["moving"] and abs(b["top"] - a["top"]) <= 1, (a, b)

    # a branch open, nothing locked: free in both directions, the focus and the lit path stay
    pg.evaluate("(i) => window._altoLanesStep(i)", root)
    pg.wait_for_timeout(1600)
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(1200)
    o = pg.evaluate(ST)
    assert o["free"] and not o["locked"] and o["open"] == [root] and K_in(o["kc"], o["row"]), o
    _scroll(pg, 0, 40, 8, 300)
    _scroll(pg, 40, 0, 8, 300)
    p1 = pg.evaluate(ST)
    pg.wait_for_timeout(1400)
    p2 = pg.evaluate(ST)
    assert p1["top"] != o["top"] and p1["left"] != o["left"], (o, p1)              # it moved both ways
    assert (p2["left"], p2["top"]) == (p1["left"], p1["top"]) and not p2["moving"], (p1, p2)   # no settle, no snap
    assert (p2["kc"], p2["cur"], p2["lit"]) == (o["kc"], o["cur"], o["lit"]), (o, p2)          # focus and lit path untouched
    assert not p2["pill"]
    pg.screenshot(path=str(SHOTS / "enterlock-free.png"))
    pg.keyboard.press("ArrowRight")                                               # a key still steps in the row
    pg.wait_for_timeout(900)
    k = pg.evaluate(ST)
    assert k["kc"] == o["row"][1] and not k["locked"], k

    # Enter locks: steps stay in the row and stop at its ends, the pill shows
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(700)
    L = pg.evaluate(ST)
    assert L["locked"] == root and "Enter to exit" in L["pill"], L
    pg.screenshot(path=str(SHOTS / "enterlock-locked.png"))
    row, seen = L["row"], [L["kc"]]
    for _ in range(len(row) + 2):
        _scroll(pg, 0, 30, 4)
        seen.append(pg.evaluate(ST)["kc"])
    assert set(seen) <= set(row) and seen[-1] == row[-1] and seen[-2] == row[-1], (seen, row)
    for _ in range(len(row) + 2):
        _scroll(pg, 0, -30, 4)
    e = pg.evaluate(ST)
    assert e["kc"] == row[0] and e["locked"] == root, e

    # Enter again, Esc and the pill each let it go (the row stays open)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    u = pg.evaluate(ST)
    assert not u["locked"] and u["free"] and u["open"] == [root] and not u["pill"], u
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(500)
    u = pg.evaluate(ST)
    assert not u["locked"] and u["open"] == [root], u
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    pg.click("#ln-lock")
    pg.wait_for_timeout(500)
    u = pg.evaluate(ST)
    assert not u["locked"] and u["open"] == [root], u

    # Enter in a text field does nothing
    pg.evaluate("() => { const i = document.createElement('input'); i.id = 'tmp-in'; i.style.cssText = 'position:fixed;left:8px;top:8px;z-index:99999'; document.body.appendChild(i); }")
    pg.focus("#tmp-in")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    assert not pg.evaluate(ST)["locked"]
    pg.evaluate("() => { document.getElementById('tmp-in').remove(); const c = document.querySelector('#node-' + window._altoLanesKids.cursor() + ' .node-card'); c && c.focus({preventScroll: true}); }")

    # a deeper branch moves the lock; closing the locked row lets it go
    while pg.evaluate(ST)["kc"] != mid:
        pg.keyboard.press("ArrowRight")
        pg.wait_for_timeout(500)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert pg.evaluate(ST)["locked"] == root
    pg.keyboard.press("ArrowDown")
    pg.wait_for_timeout(1100)
    d = pg.evaluate(ST)
    assert d["locked"] == mid and K_in(d["kc"], d["row"]) and mid in d["open"], d
    assert d["pill"].count("›") == 1, d                                         # Event › its card
    pg.screenshot(path=str(SHOTS / "enterlock-deeper.png"))
    pg.keyboard.press("ArrowUp")
    pg.wait_for_timeout(1100)
    c = pg.evaluate(ST)
    assert not c["locked"] and c["kc"] == mid and c["open"] == [root], c

    # a click on a card in another row lets the lock go and moves there
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(500)
    assert pg.evaluate(ST)["locked"] == root
    pg.click(f"#node-{root} .node-card")
    pg.wait_for_timeout(1200)
    x = pg.evaluate(ST)
    assert not x["locked"] and (x["f"] == root or x["cur"] == root), x
    assert not pg._errs, pg._errs
    ctx.close()


def K_in(kc, row):
    return bool(kc) and kc in row


@pytest.mark.parametrize("q", ["", "?view=whole"])
def test_a_phone_never_goes_free_and_enter_never_locks(site, q):
    ctx, pg = _open(site, 390, 844, q, phone=True)
    root, mid, _ = _ids(pg)
    pg.evaluate("(r) => window._altoLanesKids.open(r)", root)
    pg.wait_for_timeout(800)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(400)
    s = pg.evaluate("() => [window._altoLanesFree(), window._altoLanesKids.locked(), !!document.getElementById('ln-lock') && getComputedStyle(document.getElementById('ln-lock')).display !== 'none']")
    assert s == [False, "", False], s
    assert not pg._errs, pg._errs
    ctx.close()
