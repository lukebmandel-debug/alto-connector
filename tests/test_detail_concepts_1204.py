"""Detail pages: the Concepts section and its debate rows in the Study sheet look (B-1204-CONCEPTS, Luke 2026-12-04: "Yes, extend it").

An element page's Concepts section (numbered concepts, nested sub-concepts, Debate leaves with a case line) and the other
list-row sections (members, How they connect) become 467's cards: number badge, bold sans title, dashed dividers, nesting
as an indent plus a thin rule, debates as tinted sub-cards with the name as a bold lead in the case it is written in.

WebKit, desktop 1440 and phone 390 (Whole and card view), Classic / Retro / Holo dark:
  * every word of the page stays, in order (pass off == pass on);
  * no text and no element runs past its card's inner right edge, and the page never scrolls sideways;
  * concept, debate and case links still open their pages."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(Path(__file__).resolve().parent)]
try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    import torts_fixture as tf
    import concepts_fixture as cf
    pm._playwright()
except Exception:      # pragma: no cover
    pw = None

CASES = [("desk", "classic", 0), ("whole", "classic", 0), ("card", "classic", 0), ("whole", "holo", 1), ("desk", "retro", 1)]


@pytest.fixture(scope="module")
def rig():
    if pw is None:
        pytest.skip("no Playwright")
    srv = pm.serve({"t": tf.page(data=cf.brief())}, {}, {})
    p = pw.sync_playwright().start()
    try:
        b = p.webkit.launch()
    except Exception as e:
        p.stop(); srv.shutdown(); pytest.skip(f"no WebKit: {e}")
    yield b, srv.server_address[1]
    b.close(); p.stop(); srv.shutdown()


def _open(rig, view, look, dark, off=False):
    b, port = rig
    desk = view == "desk"
    kw = dict(viewport={"width": 1440, "height": 900} if desk else {"width": 390, "height": 844}, color_scheme="dark" if dark else "light")
    if not desk:
        kw.update(is_mobile=True, has_touch=True, device_scale_factor=2, user_agent=pm.UA)
    ctx = b.new_context(**kw)
    ctx.add_init_script("try{localStorage.setItem('alto-theme-v1','%s')}catch(e){}" % ("dark" if dark else "light"))
    if off:
        ctx.add_init_script("window._altoNoDetailStudy=1")
    pg = ctx.new_page()
    pg.goto(f"http://127.0.0.1:{port}/t.html?style={look}" + ("" if desk else "&view=" + view), wait_until="load"); pg.wait_for_timeout(2000)
    pg.evaluate("showDetail('char','formation')"); pg.wait_for_timeout(1200)
    return pg


SEC = "[...document.querySelectorAll('#detail-content .detail-section')].find(s => /^Concepts/.test((s.querySelector('h3')||{}).textContent||''))"
TEXT = "(() => { const s = %s; return s ? s.textContent : null; })()" % SEC
FIT = """() => { const s = %s, vis = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && getComputedStyle(e).visibility !== 'hidden'; };
  const out = [], boxes = [s, ...s.querySelectorAll('.el-out')];
  for (const bx of boxes) { const inner = bx.getBoundingClientRect().right - parseFloat(getComputedStyle(bx).borderRightWidth) + 0.5;
    const tw = document.createTreeWalker(bx, NodeFilter.SHOW_TEXT);
    for (let n; (n = tw.nextNode());) { if (!n.textContent.trim() || !vis(n.parentElement)) continue; const rg = document.createRange(); rg.selectNodeContents(n);
      for (const q of rg.getClientRects()) if (q.right > inner) { out.push([bx.className, n.textContent.trim().slice(0, 30), q.right - inner]); break; } }
    for (const k of bx.querySelectorAll('*')) if (vis(k) && k.getBoundingClientRect().right > inner) { out.push([bx.className, String(k.className), k.getBoundingClientRect().right - inner]); break; } }
  return {out, cls: s.className, docW: document.documentElement.scrollWidth, vw: innerWidth}; }""" % SEC


@pytest.mark.parametrize("view,look,dark", CASES)
def test_every_word_stays_and_nothing_runs_out_of_its_box(rig, view, look, dark):
    pg = _open(rig, view, look, dark, off=True); before = pg.evaluate(TEXT); pg.context.close()
    pg = _open(rig, view, look, dark)
    try:
        assert before and pg.evaluate(TEXT) == before
        assert all(d[2] in before and d[3].replace('<i>', '').replace('</i>', '') in before for d in cf.DEBATES)
        m = pg.evaluate(FIT)
        assert "ds-box" in m["cls"] and "ds-concepts" in m["cls"], m
        assert not m["out"], m["out"]
        assert m["docW"] <= m["vw"], m
    finally:
        pg.context.close()


def test_the_look_matches_the_study_sheet(rig):
    pg = _open(rig, "desk", "classic", 0)
    try:
        st = pg.evaluate("""() => { const s = %s, cs = e => getComputedStyle(e);
          const rows = [...s.querySelectorAll('.el-row')], v = [...s.querySelectorAll('.el-verdict')];
          return {rad: cs(s).borderRadius, rows: rows.map(r => [r.dataset.d, r.getBoundingClientRect().left, cs(r).borderLeftWidth]),
                  num: cs(s.querySelector('.el-num')).borderRadius, title: cs(s.querySelector('.el-title')).fontWeight,
                  verdict: v.map(e => [e.textContent, cs(e).textTransform, cs(e).display, cs(e).fontWeight]),
                  out: cs(s.querySelector('.el-out')).backgroundColor, cases: cs(s.querySelector('.el-cases [data-sd-type="env"]')).fontStyle,
                  sub: cs(s.querySelector('.doc-meta')).fontSize}; }""" % SEC)
        assert st["rad"] == "12px" and st["num"] == "99px" and st["title"] == "700" and st["cases"] == "italic", st
        lefts = {d: l for d, l, _ in st["rows"]}
        assert 0 < float(lefts["1"]) - float(lefts["0"]) <= 20, st["rows"]           # a small indent, not deep offsets
        assert all((w != "0px") == (d != "0") for d, _, w in st["rows"]), st["rows"]   # a thin rule on nested rows only
        for t, tt, disp, fw in st["verdict"]:
            assert tt == "none" and disp == "block" and fw == "700", st["verdict"]     # no forced caps; the name as written
        assert [v[0] for v in st["verdict"]] == [d[2] for d in cf.DEBATES]
        assert st["out"] not in ("rgba(0, 0, 0, 0)", "transparent") and st["sub"] == "13px", st
    finally:
        pg.context.close()


@pytest.mark.parametrize("sel,kind,target", [(".el-title[data-sd-id='revocation']", "node", "Revocation"),
                                             (".el-verdict[data-sd-id='d2']", "node", "Supremacy of the market's balance of interests"),
                                             (".el-cases [data-sd-type='env']", "env", "Lucy v. Zehmer")])
@pytest.mark.parametrize("view", ["desk", "whole"])
def test_links_still_open_their_pages(rig, sel, kind, target, view):
    pg = _open(rig, view, "classic", 0)
    try:
        el = pg.locator("#detail-content .ds-concepts " + sel).first
        el.scroll_into_view_if_needed(); pg.wait_for_timeout(300)
        el.click(); pg.wait_for_timeout(1000)
        name = pg.evaluate("(document.querySelector('#detail-content .detail-name')||{}).textContent||''")
        assert target in name, (sel, name)
    finally:
        pg.context.close()
