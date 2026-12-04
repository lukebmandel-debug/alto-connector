"""Child nodes on the horizontal timeline (node.nest, lanes.py): an event nested under another of the same
line. Only ever on the user's yes (Edit mode "Nest under…", or a request to Claude / Bass): no switch, never
by itself. Compact view: tucked behind the parent ("▾ n inside"), Down opens and lands on the first child, Up
returns. Expanded view: always shown, outline-style beyond the parent on the far side of the line. The data and
the edits run everywhere; the drawing is checked in a real browser (WebKit here; skipped without Playwright)."""
import copy
import json
from pathlib import Path

import pytest

from alto.build.brief import BriefError, validate_brief, validate_nodes
from alto.build.builder import build_timeline, load_brief
from alto.build.lanes import LANES_CSS, LANES_JS, _nest_of, tidy
from tests.test_lanes import _payload, _rebuilds, _store

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "samples" / "lanes_children_brief.json"


def _d():
    return json.loads(SAMPLE.read_text())


def _check(d):
    b, nodes, _ = load_brief(copy.deepcopy(d))
    return validate_brief(b) + validate_nodes(b, nodes)


def _node(d, i):
    return next(n for n in d["nodes"] if n["id"] == i)


# ── the data ─────────────────────────────────────────────────────────────────

def test_the_sample_validates_and_the_payload_carries_each_parent():
    d = _d()
    assert not [w for w in _check(d) if "nest" in w]
    ev = _payload(d)["ev"]
    assert {k: v["p"] for k, v in ev.items() if v.get("p")} == {
        "warn-terms": "warning", "warn-lamp": "warn-terms", "warn-rock": "warn-terms",
        "council-vote": "council", "council-ada": "council", "log-1870": "logbooks"}
    assert all("p" not in v for k, v in ev.items() if k in ("arrive", "warning", "council"))


@pytest.mark.parametrize("mutate,msg", [
    (lambda d: _node(d, "warn-terms").update(nest="warn-terms"), "nest is itself"),
    (lambda d: (_node(d, "warning").pop("present"), _node(d, "warning").update(nest="warn-lamp")), "loops back"),
    (lambda d: _node(d, "log-1870").update(nest="warning"), "different line"),
    (lambda d: _node(d, "warn-terms").update(present=["ada"]), "no `present`"),
    (lambda d: _node(d, "warn-terms").update(flash="storm"), "no `present`"),
    (lambda d: _node(d, "warn-terms").update(nest=7), "id of the event"),
])
def test_a_child_that_crosses_the_line_or_loops_is_refused(mutate, msg):
    d = _d()
    mutate(d)
    with pytest.raises(BriefError, match=msg):
        _check(d)


def test_a_parent_that_is_not_an_event_yet_is_a_warning_and_the_child_stands_alone():
    d = _d()
    _node(d, "warn-terms")["nest"] = "not-yet"
    assert any("not-yet" in w and "not an event yet" in w for w in _check(d))
    assert "p" not in _payload(d)["ev"]["warn-terms"]


def test_nest_needs_the_horizontal_timeline():
    d = json.loads((ROOT / "samples" / "contracts_brief.json").read_text())
    d["nodes"][0]["nest"] = d["nodes"][1]["id"]
    b, nodes, _ = load_brief(d)
    with pytest.raises(BriefError, match="need mode 'lanes'"):
        validate_nodes(b, nodes)


def test_a_loop_or_a_cross_line_nest_draws_as_an_event_of_its_own():
    class N:
        def __init__(self, i, nest="", line=""):
            self.id, self.nest, self.line = i, nest, line
    by = {x.id: x for x in (N("a", "b"), N("b", "a"), N("c", "a", "l2"), N("d", "a"))}
    assert _nest_of(by["a"], by) == "" and _nest_of(by["c"], by) == ""
    assert _nest_of(by["d"], by) == ""        # its parent's chain loops


def test_the_page_never_puts_a_child_on_the_line():
    assert "function placeKids" in LANES_JS and "isKid(id)" in LANES_JS
    assert ".ln-kid-shut{display:none" in LANES_CSS
    # the one-card phone page keeps the engine's card view: nothing of this runs there; a phone's whole view nests (test_lanes_phone_nest)
    assert "function kidsOn(){ return !de.classList.contains('mobile'); }" in LANES_JS


# ── manual edit mode: n|id|nest folds into the brief ─────────────────────────

def test_nest_and_un_nest_fold_into_the_draft():
    from alto.edits import fold
    st = _store(_d())
    st.edits = {"v": 1, "ops": {
        "n|council-vote|nest": {"b": "council", "v": "", "t": 1},
        "n|arrive|nest": {"b": "", "v": "warning", "t": 2}}}
    r = fold(st, "u", "t1")
    assert not r["conflicts"] and not r.get("error"), r
    by = {n["id"]: n for n in st.nodes}
    assert "nest" not in by["council-vote"] and by["arrive"]["nest"] == "warning"
    _rebuilds(st)


def test_a_nest_the_page_could_not_have_made_is_a_conflict():
    from alto.edits import fold
    st = _store(_d())
    st.edits = {"v": 1, "ops": {"n|warning|nest": {"b": "", "v": "warn-lamp", "t": 1}}}      # under its own child: a loop
    assert fold(st, "u", "t1")["conflicts"] == ["n|warning|nest"]
    st = _store(_d())
    st.edits = {"v": 1, "ops": {"n|logbooks|nest": {"b": "", "v": "warning", "t": 1}}}        # another line
    assert fold(st, "u", "t1")["conflicts"] == ["n|logbooks|nest"]
    st = _store(_d())
    st.edits = {"v": 1, "ops": {"n|warn-lamp|nest": {"b": "council", "v": "", "t": 1}}}       # changed since
    assert fold(st, "u", "t1")["conflicts"] == ["n|warn-lamp|nest"]
    st = _store(_d())
    st.edits = {"v": 1, "ops": {"n|warn-lamp|nest": {"b": "warn-terms", "v": "warn-terms", "t": 1}}}
    r = fold(st, "u", "t1")
    assert not r["conflicts"] and not r.get("error")


def test_a_nested_card_taken_to_another_line_or_a_parent_deleted_un_nests_its_children():
    from alto.edits import fold
    st = _store(_d())
    st.edits = {"v": 1, "ops": {"n|council|line": {"b": "", "v": "ben", "t": 1}}}
    r = fold(st, "u", "t1")
    assert not r["conflicts"], r
    by = {n["id"]: n for n in st.nodes}
    assert by["council"]["line"] == "ben" and "nest" not in by["council-vote"] and "nest" not in by["council-ada"]
    assert by["warn-terms"]["nest"] == "warning"                   # untouched
    d = _d()
    nodes = [n for n in d["nodes"] if n["id"] != "warning"]
    changed = tidy(d["brief"], nodes)
    assert "warn-terms" in changed and "nest" not in _node({"nodes": nodes}, "warn-terms")
    assert _node({"nodes": nodes}, "warn-lamp")["nest"] == "warn-terms"      # the rest of the family keeps its shape


def test_a_nest_edit_drops_nothing_it_was_not_asked_to():
    from alto.edits import fold
    st = _store(_d())
    st.edits = {"v": 1, "ops": {"n|arrive|present": {"b": ["ada"], "v": [], "t": 1}, "n|arrive|nest": {"b": "", "v": "warning", "t": 2}}}
    r = fold(st, "u", "t1")
    assert not r["conflicts"], r
    n = next(x for x in st.nodes if x["id"] == "arrive")
    assert n["nest"] == "warning" and not n.get("present")


# ── the chat's way in: add_nodes carries `nest`, and only the user's yes puts it there ──

def test_add_nodes_accepts_nest_and_refuses_a_child_across_the_line(tmp_path):
    from alto import mcp_server as srv
    from alto.store.local import LocalStore
    srv.set_store(LocalStore(tmp_path))
    try:
        d = _d()
        pid = srv.create_project("Stories", "a novel", "writing")["project_id"]
        base = [n for n in d["nodes"] if not n.get("nest")]
        tid = srv.create_timeline(pid, d["brief"])["timeline_id"]
        srv.record_materials_consent(tid, [{"name": "notes.pdf", "kind": "notes"}], True)
        assert "error" not in srv.add_nodes(tid, base)
        kid = _node(d, "warn-terms")
        r = srv.add_nodes(tid, [kid])
        assert "error" not in r, r
        bad = dict(_node(d, "log-1870"), nest="warning")
        r = srv.add_nodes(tid, [bad])
        assert r["error"] == "invalid_nodes" and "different line" in r["message"], r
        assert "ONLY when the user said yes" in srv.add_nodes.__doc__
    finally:
        srv.set_store(None)


def test_the_guide_says_to_offer_never_to_default():
    g = (ROOT / "alto" / "interview_guide.md").read_text()
    i = g.index("**Child nodes (`nest`)**")
    seg = g[i:i + 1600]
    for s in ("an offer, never a default", "same date", "clearly derived", "only on the user's yes", "never written for the purpose"):
        assert s in seg, s


# ── in a browser ─────────────────────────────────────────────────────────────

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None


@pytest.fixture(params=["chromium", "webkit"])
def browser(request):
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = getattr(p, request.param).launch()
        except Exception as e:
            try:
                if request.param != "chromium":
                    raise e
                b = p.chromium.launch(channel="chrome")
            except Exception:
                pytest.skip(f"no {request.param}: {e}")
        yield b
        b.close()


FAKE = """(function(){ var store=null;
 var C={enabled:true, known:true, user:{uid:'u1'}, getEdits:function(){ return Promise.resolve(store); },
  putEdits:function(t,d){ store=JSON.parse(JSON.stringify(d)); return Promise.resolve(); }, watchEdits:function(){ return function(){}; }};
 Object.defineProperty(window,'AltoCloud',{get:function(){return C;}, set:function(){}, configurable:true}); })();"""


def _open(browser, d, tmp_path, name="lc.html", viewport=(1600, 1000), phone=False, edit=False, settle=2600):
    html, _ = build_timeline(*load_brief(copy.deepcopy(d)))
    f = tmp_path / name
    f.write_text(html, encoding="utf-8")
    if phone:
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                  user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
                                             "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    else:
        ctx = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
    if edit:
        ctx.add_init_script(FAKE)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: "/phone/" in str(e) or errs.append(str(e)))
    if edit:                       # manual edit mode only runs on an http(s) page: serve the built page from a fake origin
        body = html.encode("utf-8")
        pg.route("http://alto.test/**", lambda r: r.fulfill(status=200, content_type="text/html", body=body)
                 if r.request.url.endswith(".html") else r.fulfill(status=200, content_type="text/javascript", body=""))
        pg.goto("http://alto.test/lc.html")
    else:
        pg.goto(f.as_uri())
    pg.wait_for_timeout(settle)
    return pg, errs


FAMS = {"warning": ["warn-terms", "warn-lamp", "warn-rock"], "council": ["council-vote", "council-ada"], "logbooks": ["log-1870"]}


def test_compact_tucks_the_children_behind_the_parent_and_the_line_is_untouched(browser, tmp_path):
    d = _d()
    pg, errs = _open(browser, d, tmp_path)
    r = pg.evaluate("""()=>{
      var G=window._altoLanesGeo, chips={}; document.querySelectorAll('.ln-chip').forEach(function(c){ chips[c.getAttribute('data-root')]=c.textContent; });
      var shut=[].slice.call(document.querySelectorAll('.node.ln-kid-shut')).map(function(n){ return n.id.slice(5)+':'+getComputedStyle(n).display; });
      var lines=G.lines.map(function(l){ return [l.id, Math.round(l.y)]; });
      return {fams:G.fams, chips:chips, shut:shut, onLine:Object.keys(G.x).filter(function(i){ return /^(warn-|council-|log-)/.test(i); }),
        lines:lines, x:G.x, H:G.H, view:document.getElementById('ln-view').getAttribute('aria-pressed'),
        tuck:getComputedStyle(document.getElementById('node-warning'),'::before').content, stops:window._altoLanesTravel && 1}
    }""")
    assert r["fams"] == FAMS
    assert r["chips"] == {"warning": "▾ 3 inside", "council": "▾ 2 inside", "logbooks": "▾ 1 inside"}
    assert sorted(r["shut"]) == sorted(f"{k}:none" for v in FAMS.values() for k in v)
    assert r["onLine"] == [], "a child is never an event of the line (no dot, no stem, no step)"
    assert r["view"] == "false" and r["tuck"] not in ("none", "normal", ""), r["tuck"]
    # the same board without the children at all: every event and every line where it was
    bare = copy.deepcopy(d)
    gone = {k for v in FAMS.values() for k in v}
    bare["nodes"] = [n for n in bare["nodes"] if n["id"] not in gone]
    pg2, _ = _open(browser, bare, tmp_path, "bare.html")
    r2 = pg2.evaluate("()=>({lines:window._altoLanesGeo.lines.map(function(l){ return [l.id, Math.round(l.y)]; }), x:window._altoLanesGeo.x, H:window._altoLanesGeo.H})")
    assert r["lines"] == r2["lines"] and r["H"] == r2["H"]
    assert {k: round(v) for k, v in r["x"].items()} == {k: round(v) for k, v in r2["x"].items()}
    assert not errs, errs


def test_the_chip_and_down_open_a_family_and_up_closes_it_again(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    kids = "()=>[].slice.call(document.querySelectorAll('.node.ln-kid-shut')).length"
    assert pg.evaluate(kids) == 6
    pg.click(".ln-chip[data-root=council]")
    pg.wait_for_timeout(500)
    assert pg.evaluate(kids) == 4
    assert pg.evaluate("()=>document.querySelector('.ln-chip[data-root=council]').textContent") == "▴ hide"
    assert not pg.evaluate("()=>window._focusedNodeId"), "the chip does not enlarge the card"
    pg.click(".ln-chip[data-root=council]")
    pg.wait_for_timeout(500)
    assert pg.evaluate(kids) == 6
    assert not errs, errs


def test_the_key_toward_the_branch_opens_it_steps_through_and_back_and_left_right_carry_on(browser, tmp_path):
    """(Luke 2026-11-27: the key toward a branch's side of the line steps into it; the key back steps out, one card at a time, then onto the parent.)"""
    pg, errs = _open(browser, _d(), tmp_path)
    kids = "()=>[].slice.call(document.querySelectorAll('.node.ln-kid-shut')).length"
    pg.mouse.move(800, 990)
    pg.evaluate("window._altoLanesStep('warning')")          # (the first Right now goes past it: the opening's first two events share one view)
    pg.wait_for_timeout(1500)
    assert pg.evaluate("()=>window._altoLanesCurrent()") == "warning"
    into, out = _side_key(pg, "warning")
    pg.keyboard.press(into)
    pg.wait_for_timeout(700)
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == "warn-terms" and pg.evaluate(kids) == 3
    fam = pg.evaluate("()=>window._altoLanesGeo.fams.warning")
    pg.keyboard.press(into)
    pg.keyboard.press(into)
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == fam[2]
    pg.keyboard.press(out)                               # back one card
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == fam[1]
    pg.keyboard.press(out)
    pg.keyboard.press(out)                               # past the first: onto the parent on the line
    pg.wait_for_timeout(900)
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == "" and pg.evaluate("()=>window._altoLanesCurrent()") == "warning"
    pg.keyboard.press(into)
    pg.wait_for_timeout(400)
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == "warn-terms"
    pg.keyboard.press("ArrowRight")                      # inside a branch the arrows stay in it (Luke 2026-12-03: bounded to that region)
    pg.wait_for_timeout(700)
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == "warn-terms"
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(900)
    pg.keyboard.press("ArrowRight")                      # back on the line: on along it
    pg.wait_for_timeout(1500)
    assert pg.evaluate("()=>window._altoLanesKids.cursor()") == "" and pg.evaluate("()=>window._altoLanesCurrent()") == "great-storm"
    pg.evaluate("window._altoLanesKids.open('warning', false)")             # (Esc no longer tucks them away)
    pg.wait_for_timeout(500)
    assert pg.evaluate(kids) == 6
    assert not errs, errs


def test_expanded_shows_every_child_outline_style_on_the_far_side_and_nothing_overlaps(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    c = pg.evaluate("()=>({mainY:window._altoLanesGeo.mainY, lines:window._altoLanesGeo.lines.map(function(l){ return Math.round(l.y-window._altoLanesGeo.mainY); })})")
    pg.click("#ln-view")
    pg.wait_for_timeout(900)
    r = pg.evaluate("""()=>{
      var G=window._altoLanesGeo, P=WORLD_PAD_TOP, out={bad:[], n:0};
      var box=function(id){ var e=document.querySelector('#node-'+id+' .node-card'), r=e.getBoundingClientRect(); return {x0:r.left,x1:r.right,y0:r.top,y1:r.bottom,cx:(r.left+r.right)/2,cy:(r.top+r.bottom)/2}; };
      Object.keys(G.fams).forEach(function(root){
        var rb=box(root);
        var ry=G.y[root]-G.mainY, sd=ry>0?1:-1;
        G.fams[root].forEach(function(k){ out.n++;
          var n=document.getElementById('node-'+k), cs=getComputedStyle(n);
          if(cs.display==='none') out.bad.push(k+' hidden');
          var ky=G.kids[k].y-G.mainY;
          if(Math.sign(ky)!==sd) out.bad.push(k+' crosses the line');
          if(Math.abs(ky)<=Math.abs(ry)) out.bad.push(k+' is not beyond its parent');
          var kb=box(k); if(kb.x0<rb.x0-1) out.bad.push(k+' starts left of its parent');
        });
      });
      var ids=[].slice.call(document.querySelectorAll('#world .node')).filter(function(n){ return getComputedStyle(n).display!=='none' && n.querySelector('.node-card'); }).map(function(n){ return n.id.slice(5); });
      for(var i=0;i<ids.length;i++) for(var j=i+1;j<ids.length;j++){ var a=box(ids[i]), b=box(ids[j]);
        if(a.x0<b.x1-2 && b.x0<a.x1-2 && a.y0<b.y1-2 && b.y0<a.y1-2) out.bad.push('overlap '+ids[i]+' / '+ids[j]); }
      out.chips=document.querySelectorAll('.ln-chip').length; out.lines=G.lines.map(function(l){ return Math.round(l.y-G.mainY); });
      out.pressed=document.getElementById('ln-view').getAttribute('aria-pressed'); out.shut=document.querySelectorAll('.ln-kid-shut').length;
      out.paths=document.querySelectorAll('#lanes-svg .ln-kidline').length;
      return out;
    }""")
    assert r["bad"] == [], r["bad"]
    assert r["n"] == 6 and r["shut"] == 0 and r["chips"] == 0 and r["paths"] == 6 and r["pressed"] == "true"
    assert r["lines"] == c["lines"], "the cap is on the lines: the lines sit where they did"
    pg.click("#ln-view")
    pg.wait_for_timeout(700)
    assert pg.evaluate("()=>document.querySelectorAll('.ln-kid-shut').length") == 6
    assert not errs, errs


def test_the_parents_filter_dims_its_children_and_a_hit_inside_a_tucked_parent_opens_it(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    pg.click(".ln-chip[data-root=warning]")
    pg.wait_for_timeout(500)
    r = pg.evaluate("""()=>{
      var c=document.querySelector('#node-warning .node-card'); c.classList.add('ent-dimmed'); return new Promise(function(ok){ setTimeout(function(){
        ok({kids:FAM.map(function(k){ return document.querySelector('#node-'+k+' .node-card').classList.contains('ln-kid-dim'); }),
            other:document.querySelector('#node-warn-terms .node-card').classList.contains('ln-kid-dim')});
      }, 200); });
    }""".replace("FAM", json.dumps(FAMS["warning"])))
    assert r["kids"] == [True, True, True]
    pg.evaluate("document.querySelector('#node-warning .node-card').classList.remove('ent-dimmed')")
    pg.wait_for_timeout(200)
    assert pg.evaluate("()=>document.querySelectorAll('.ln-kid-dim').length") == 0
    for fam in FAMS:
        pg.evaluate("f => window._altoLanesKids.open(f, false)", fam)
    pg.wait_for_timeout(500)
    # search: the engine's own landing enlarges the card by its id; a child tucked behind its parent opens first
    assert pg.evaluate("()=>document.getElementById('node-council-vote').classList.contains('ln-kid-shut')")
    pg.evaluate("window._altoSearch.land('council-vote')")
    pg.wait_for_timeout(900)
    assert not pg.evaluate("()=>document.getElementById('node-council-vote').classList.contains('ln-kid-shut')")
    assert pg.evaluate("()=>window._focusedNodeId") == "council-vote"
    assert not errs, errs


def test_print_shows_the_children_in_the_expanded_view_and_puts_the_screen_back(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    shut = "()=>document.querySelectorAll('.node.ln-kid-shut').length"
    assert pg.evaluate(shut) == 6
    pg.evaluate("window.dispatchEvent(new Event('beforeprint'))")
    pg.wait_for_timeout(600)
    assert pg.evaluate(shut) == 0 and pg.evaluate("()=>document.querySelectorAll('.ln-chip').length") == 0
    pg.evaluate("window.dispatchEvent(new Event('afterprint'))")
    pg.wait_for_timeout(600)
    assert pg.evaluate(shut) == 6
    assert not errs, errs


def test_edit_mode_shows_every_child_and_offers_nest_under(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path, edit=True)
    assert pg.evaluate("!!(window._altoManual && window._altoManual.canEdit && window._altoManual.canEdit())")
    pg.evaluate("window._altoManual.enter()")
    pg.wait_for_timeout(900)
    assert pg.evaluate("()=>document.querySelectorAll('.node.ln-kid-shut').length") == 0
    pg.evaluate("window._altoManual.change('n|arrive|nest', 'warning')")
    pg.wait_for_timeout(700)
    r = pg.evaluate("()=>({fams:window._altoLanesGeo.fams, on:Object.keys(window._altoLanesGeo.x).indexOf('arrive')})")
    assert r["fams"]["warning"][0] == "arrive" or "arrive" in r["fams"]["warning"], r
    assert r["on"] == -1, "a nested card leaves the line"
    pg.evaluate("window._altoManual.undo()")
    pg.wait_for_timeout(700)
    assert "arrive" in pg.evaluate("()=>Object.keys(window._altoLanesGeo.x)")
    pg.evaluate("window._altoManual.exit()")
    assert not errs, errs


def test_a_phone_keeps_the_engines_card_view(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path, phone=True)
    r = pg.evaluate("()=>({chips:document.querySelectorAll('.ln-chip').length, view:!!document.getElementById('ln-view'), shut:document.querySelectorAll('.ln-kid-shut').length, lanes:document.documentElement.classList.contains('alto-lanes')})")
    assert r == {"chips": 0, "view": False, "shut": 0, "lanes": False}, r
    assert not errs, errs


def test_edit_mode_menu_offers_nest_under_and_taking_it_out():
    import alto.build.manual_edit as me
    src = Path(me.__file__).read_text()
    for t in ("'Nest under…'", "'Take it out of “'", "'n|' + id + '|nest'", "Only entries on the same line"):
        assert t in src, t


# ── Art, 2026-11-05: the Expanded / Edit board fits the window, top AND bottom; the chip and the pressed switch read; square in Retro / Holographic ──
_EXTENT = """()=>{ var top=1e9, bot=-1e9;
  document.querySelectorAll('#world .node').forEach(function(n){ if(getComputedStyle(n).display==='none') return; var c=n.querySelector('.node-card'); if(!c) return;
    var r=c.getBoundingClientRect(); if(!r.width) return; top=Math.min(top, r.top); bot=Math.max(bot, r.bottom); });
  var nav=document.getElementById('lanes-nav'), nt=nav ? nav.getBoundingClientRect().top : innerHeight;
  return {top:top, bottom:bot, vh:innerHeight, navTop:nt}; }"""


@pytest.mark.parametrize("viewport", [(1600, 1000), (1440, 900)])
@pytest.mark.parametrize("mode", ["expanded", "edit"])
def test_the_whole_stack_fits_the_window_top_and_bottom(browser, tmp_path, viewport, mode):
    pg, errs = _open(browser, _d(), tmp_path, viewport=viewport, edit=(mode == "edit"))
    if mode == "expanded":
        pg.click("#ln-view")
    else:
        pg.evaluate("window._altoManual.enter()")
    pg.wait_for_timeout(1500)
    r = pg.evaluate(_EXTENT)
    assert r["top"] >= 125, r                                # the highest card clear of the header band, not cut off at the top (was -72 / -66)
    assert r["bottom"] <= r["vh"] - 109, r                   # the lowest above the player bar / nav, not under it or off the bottom (was 1116 / 1006)
    assert not errs, errs


_INK = """(sel)=>{ var lum=function(m){ var a=m.map(function(v){ v/=255; return v<=.03928 ? v/12.92 : Math.pow((v+.055)/1.055,2.4); }); return .2126*a[0]+.7152*a[1]+.0722*a[2]; };
  var rgb=function(c){ return c.match(/[\\d.]+/g).map(Number).slice(0,3); };
  var e=document.querySelector(sel), c=getComputedStyle(e), x=lum(rgb(c.color)), y=lum(rgb(c.backgroundColor));
  return {cr:(Math.max(x,y)+.05)/(Math.min(x,y)+.05), radius:c.borderTopLeftRadius}; }"""


@pytest.mark.parametrize("style,dark", [("classic", False), ("classic", True), ("retro", False), ("holo", False), ("holo", True)])
def test_the_chip_and_the_pressed_switch_read_and_are_square_in_retro_and_holo(browser, tmp_path, style, dark):
    import http.server
    import socketserver
    import threading
    from alto.build import palace_assets
    html, _ = build_timeline(*load_brief(copy.deepcopy(_d())))

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            p = self.path.split("?")[0]
            if p == "/lc.html":
                ct, body = "text/html", html.encode()
            else:
                hit = palace_assets.find(p)
                if not hit:
                    self.send_response(404)
                    self.end_headers()
                    return
                ct, body = hit[0], hit[1]
                body = body.encode() if isinstance(body, str) else body
            self.send_response(200)
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    srv = S(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        ctx = browser.new_context(viewport={"width": 1600, "height": 1000})
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/lc.html")
        pg.wait_for_timeout(2200)
        if style != "classic":
            pg.evaluate(f"window._altoStyle.set('{style}')")
            pg.wait_for_timeout(900)
        if style != "retro":
            pg.evaluate(f"document.documentElement.classList.toggle('dark', {str(dark).lower()})")
            pg.wait_for_timeout(300)
        chip = pg.evaluate(_INK, ".node-card .ln-chip")
        pg.click("#ln-view")
        pg.wait_for_timeout(900)
        sw = pg.evaluate(_INK, "#ln-view")                     # pressed: Expanded
        for name, r in (("chip", chip), ("switch", sw)):
            assert r["cr"] >= 4.5, (name, r)
            if style == "retro" or (style == "holo" and name == "chip"):
                assert r["radius"] == "0px", (name, r)
            if style == "holo" and name == "switch":
                assert r["radius"] == "999px", (name, r)                       # a rail tab: Holographic's glass lens (holo.py S1, #tab-rail>button)
        assert chip["radius"] != "0px" if style == "classic" else True
        ctx.close()
    finally:
        srv.shutdown()


# ── a nested branch set out as an outline (the second tag) ───────────────────

def _fam_geo(pg, root):
    return pg.evaluate("""(root)=>{ var G=window._altoLanesGeo, K=G.kids, ids=G.fams[root]||[], w=document.getElementById('world');
      var rn=document.getElementById('node-'+root).querySelector('.node-card').getBoundingClientRect();
      return {ids:ids, W:w.offsetWidth, kids:ids.map(function(i){ return Object.assign({id:i}, K[i]); }),
        tags:[].slice.call(document.querySelectorAll('.ln-chip,.ln-otag')).map(function(c){ var r=c.getBoundingClientRect(); return {cls:c.className, root:c.getAttribute('data-root'), t:c.textContent, h:r.height, pr:c.getAttribute('aria-pressed')}; })}; }""", root)


def _rects(pg):
    return pg.evaluate("""()=>[].slice.call(document.querySelectorAll('#world .node')).filter(function(n){ return getComputedStyle(n).display!=='none' && n.querySelector('.node-card'); }).map(function(n){
      var r=n.querySelector('.node-card').getBoundingClientRect(); return {id:n.id.slice(5), x0:r.left, x1:r.right, y0:r.top, y1:r.bottom}; })""")


def _overlaps(rs, tol=1):
    bad = []
    for i, a in enumerate(rs):
        for b in rs[i + 1:]:
            if a["x0"] < b["x1"] - tol and b["x0"] < a["x1"] - tol and a["y0"] < b["y1"] - tol and b["y0"] < a["y1"] - tol:
                bad.append((a["id"], b["id"]))
    return bad


def test_the_outline_tag_is_only_on_an_open_branch_and_the_outline_follows_its_plan(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    shut = _fam_geo(pg, "warning")
    assert not [t for t in shut["tags"] if "ln-otag" in t["cls"]]          # shut: the hide/show tag only, no outline tag
    pg.evaluate("window._altoLanesKids.open('warning', true)")
    pg.wait_for_timeout(700)
    g = _fam_geo(pg, "warning")
    otags = [t for t in g["tags"] if "ln-otag" in t["cls"]]
    assert [t["root"] for t in otags] == ["warning"] and otags[0]["pr"] == "false" and "outline" in otags[0]["t"]
    pg.evaluate("window._altoLanesKids.outline('warning', true)")
    pg.wait_for_timeout(900)
    g = _fam_geo(pg, "warning")
    assert [t["t"] for t in g["tags"] if "ln-otag" in t["cls"]] == ["☰ list"]
    plan = pg.evaluate("()=>window._ALTO_LANES.out.warning")
    k = {q["id"]: q for q in g["kids"]}
    ref = "warn-terms"
    for i, (dx, dy, w, par) in plan.items():
        assert abs((k[i]["x"] - k[ref]["x"]) - (dx - plan[ref][0])) < 1.5, i        # the plan's own places (up to one shift of the whole fan)
        assert abs(abs(k[i]["y"] - k[ref]["y"]) - (dy - plan[ref][1])) < 1.5, i   # (dy is the distance out from the root's card: up, for a branch over the line)
        assert k[i]["w"] == w
    assert k["warn-lamp"]["x"] < k["warn-terms"]["x"] < k["warn-rock"]["x"]      # a card's two children side by side under it
    assert not _overlaps(_rects(pg))
    assert min(q["x"] - q["w"] / 2 for q in g["kids"]) >= 20 and max(q["x"] + q["w"] / 2 for q in g["kids"]) <= g["W"] - 20
    assert not errs


def test_an_outline_never_runs_under_another_open_family_of_its_row(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    pg.evaluate("()=>{ var K=window._altoLanesKids; ['warning','council','logbooks'].forEach(function(r){ K.open(r,true); K.outline(r,true); }); }")
    pg.wait_for_timeout(1000)
    assert not _overlaps(_rects(pg))
    assert not errs


def test_a_branch_moved_by_hand_falls_back_to_the_column(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    pg.evaluate("()=>{ var K=window._altoLanesKids; K.open('warning', true); K.outline('warning', true); }")
    pg.wait_for_timeout(800)
    assert any("ln-otag" in t["cls"] for t in _fam_geo(pg, "warning")["tags"])
    pg.evaluate("()=>{ window._ALTO_LANES.ev['warn-rock'].p='warning'; window._altoLanesKids.open('warning', true); }")   # a card moved under another parent
    pg.wait_for_timeout(800)
    g = _fam_geo(pg, "warning")
    assert not [t for t in g["tags"] if "ln-otag" in t["cls"]]
    assert len({round(q["x"] - q["w"] / 2) for q in g["kids"] if q["parent"] == "warning"}) == 1      # one column again
    assert not _overlaps(_rects(pg), 3)      # (the column's rows close up to 58px under a tight fit: the old rule, 2px under the 60px cards)


def test_the_outline_collapses_cleanly_with_its_branch(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    before = _rects(pg)
    pg.evaluate("()=>{ var K=window._altoLanesKids; K.open('warning', true); K.outline('warning', true); }")
    pg.wait_for_timeout(800)
    pg.evaluate("()=>window._altoLanesKids.open('warning', false)")
    pg.wait_for_timeout(800)
    g = _fam_geo(pg, "warning")
    assert not [t for t in g["tags"] if "ln-otag" in t["cls"]] and not [q for q in g["kids"] if "x" in q]
    assert pg.evaluate("()=>window._altoLanesKids.outline('warning')") is False              # the choice is forgotten with the branch
    assert pg.evaluate("()=>document.querySelectorAll('.node.ln-kid:not(.ln-kid-shut)').length") == 0
    pg.evaluate("window._altoLanesKids.open('warning', true)")
    pg.wait_for_timeout(700)
    assert not [t for t in _fam_geo(pg, "warning")["tags"] if "ln-otag" in t["cls"] and t["pr"] == "true"]     # reopened as the column
    assert not errs


_NAV = """() => ({kc: window._altoLanesKids.cursor(), cur: window._altoLanesCurrent(), f: window._focusedNodeId || ''})"""


def _side_key(pg, root):
    below = not pg.evaluate("(r) => document.getElementById('node-' + r).classList.contains('ln-sd-1')", root)
    return ("ArrowDown", "ArrowUp") if below else ("ArrowUp", "ArrowDown")


def test_the_key_toward_a_branch_steps_into_it_and_the_key_back_steps_out(browser, tmp_path):
    """Luke 2026-11-27: "if you go down/up, it gets you into the nested branch"."""
    pg, errs = _open(browser, _d(), tmp_path)
    for root in ("warning", "council"):
        into, out = _side_key(pg, root)
        pg.evaluate("(r) => window._altoLanesStep(r)", root)
        pg.wait_for_timeout(900)
        pg.keyboard.press(into)
        pg.wait_for_timeout(500)
        n = pg.evaluate(_NAV)
        assert n["kc"] and pg.evaluate("(k) => window._altoLanesKids.nest(k)", n["kc"]) == root, (root, n)   # into the branch, on its first card
        pg.keyboard.press(out)
        pg.wait_for_timeout(900)
        n = pg.evaluate(_NAV)
        assert not n["kc"] and n["cur"] == root, (root, n)                              # and back onto its parent on the line
    assert not errs


def test_inside_an_outline_the_arrows_and_step_bar_stay_in_the_branch_until_back_on_the_line(browser, tmp_path):
    """Luke 2026-11-27: "with in outline mode on nested branch, the arrow key navigation only works within that branch instead of on the
    timeline until returned to timeline"."""
    pg, errs = _open(browser, _d(), tmp_path)
    root = "warning"
    fam = pg.evaluate("(r) => (window._altoLanesGeo.fams || {})[r] || []", root)
    pg.evaluate("(r) => { const K = window._altoLanesKids; K.open(r, true); K.outline(r, true); window._altoLanesStep(r); }", root)
    pg.wait_for_timeout(1200)
    fam = pg.evaluate("(r) => window._altoLanesGeo.fams[r]", root)
    into, out = _side_key(pg, root)
    pg.keyboard.press(into)
    pg.wait_for_timeout(500)
    seen = set()
    for k in ["ArrowRight"] * 4 + ["ArrowLeft"] * 6 + [into] * 3 + ["ArrowRight"] * 3:
        pg.keyboard.press(k)
        pg.wait_for_timeout(350)
        n = pg.evaluate(_NAV)
        assert n["kc"] in fam, (k, n)                                                    # never off the branch
        seen.add(n["kc"])
    assert len(seen) >= 3
    for d in (1, 1, 1, -1, -1, -1, -1, -1):                                              # the step bar's ‹ ›: through the branch too
        pg.evaluate("(d) => window._altoLanesStep(d)", d)
        pg.wait_for_timeout(300)
        assert pg.evaluate(_NAV)["kc"] in fam
    pg.keyboard.press("Escape")                                                          # Esc: back on the line
    pg.wait_for_timeout(900)
    n = pg.evaluate(_NAV)
    assert not n["kc"] and n["cur"] == root, n
    pg.keyboard.press(into)                                                              # in again, and out by the keys past the first level
    pg.wait_for_timeout(400)
    for _ in range(6):                                                                   # (only until it is back: one more would cross to the next line)
        if not pg.evaluate(_NAV)["kc"]:
            break
        pg.keyboard.press(out)
        pg.wait_for_timeout(300)
    pg.wait_for_timeout(700)
    n = pg.evaluate(_NAV)
    assert not n["kc"] and n["cur"] == root, n
    pg.keyboard.press("ArrowRight")                                                      # on the line, the arrows travel it again
    pg.wait_for_timeout(1200)
    assert pg.evaluate(_NAV)["cur"] != root
    assert not errs


def test_an_enlarged_card_in_an_outline_moves_within_its_branch(browser, tmp_path):
    pg, errs = _open(browser, _d(), tmp_path)
    root = "warning"
    pg.evaluate("(r) => { const K = window._altoLanesKids; K.open(r, true); K.outline(r, true); }", root)
    pg.wait_for_timeout(900)
    fam = pg.evaluate("(r) => window._altoLanesGeo.fams[r]", root)
    first = [k for k in fam if pg.evaluate("(k) => window._altoLanesKids.nest(k)", k) == root][0]
    pg.evaluate("(k) => window.enterFocus(k)", first)
    pg.wait_for_timeout(900)
    for k in ("ArrowRight", "ArrowRight", "ArrowLeft"):
        pg.keyboard.press(k)
        pg.wait_for_timeout(700)
        assert pg.evaluate("window._focusedNodeId") in fam, k


def test_in_the_expanded_view_one_switch_sets_every_branch_out_as_an_outline_and_each_tag_still_flips_its_own(browser, tmp_path):
    """Luke 2026-11-27: "please add the ability when extend mode is on for all in horizontal timeline, to also turn all the nested branches into outline format"."""
    pg, errs = _open(browser, _d(), tmp_path)
    assert not pg.evaluate("!!document.getElementById('ln-olall')")                  # Compact: no switch
    pg.click("#ln-view")
    pg.wait_for_timeout(900)
    sw = "()=>{ var a=document.getElementById('ln-olall'), v=document.getElementById('ln-view'); return a && {pr:a.getAttribute('aria-pressed'), after:v.nextElementSibling===a, w:a.getBoundingClientRect().width}; }"
    a = pg.evaluate(sw)
    assert a and a["pr"] == "false" and a["after"] and a["w"] >= 30, a                # beside the view switch, the rail's size
    # the rail settles (Scene's own seat-keeper in backgrounds.py and the view's in lanes.py once chased each other for ever: the page hung)
    rail = pg.evaluate("()=>{ var r=document.getElementById('tab-rail'); return r && [].map.call(r.children, function(e){ return e.id; }); }")
    if rail and "ln-view" in rail:
        assert rail.index("ln-olall") == rail.index("ln-view") + 1, rail
        assert "bg-toggle" not in rail or rail.index("bg-toggle") == rail.index("ln-view") - 1, rail
    roots = pg.evaluate("()=>Object.keys(window._ALTO_LANES.out||{})")
    assert len(roots) >= 2
    pg.click("#ln-olall")
    pg.wait_for_timeout(1000)
    st = "(rs)=>rs.map(function(r){ return window._altoLanesKids.outline(r); })"
    assert pg.evaluate(st, roots) == [True] * len(roots) and pg.evaluate(sw)["pr"] == "true"
    assert not _overlaps(_rects(pg))
    tags = pg.evaluate("()=>[].slice.call(document.querySelectorAll('.ln-otag')).map(function(t){ return [t.getAttribute('data-root'), t.textContent]; })")
    assert sorted(t[0] for t in tags) == sorted(roots) and all(t[1] == "☰ list" for t in tags)
    pg.click(f".ln-otag[data-root={roots[0]}]")                                        # one branch back to its column
    pg.wait_for_timeout(900)
    assert pg.evaluate(st, roots) == [False] + [True] * (len(roots) - 1)
    assert not _overlaps(_rects(pg), 3)
    pg.reload()                                                                        # remembered like the view
    pg.wait_for_timeout(1500)
    assert pg.evaluate(sw)["pr"] == "true" and all(pg.evaluate(st, roots))
    pg.click("#ln-olall")                                                              # every one a column again
    pg.wait_for_timeout(900)
    assert not any(pg.evaluate(st, roots)) and pg.evaluate(sw)["pr"] == "false"
    pg.click("#ln-view")                                                               # back to Compact: the switch goes
    pg.wait_for_timeout(900)
    assert not pg.evaluate("!!document.getElementById('ln-olall')")
    assert not errs


def _civ():
    """Civ-pro-litigation-like: every event on the line holds a branch two levels deep (Luke's board: an event per stage, his cards nested)."""
    d = _d()
    mains = [n for n in d["nodes"] if not n.get("nest")]
    for m in mains:
        base = {k: v for k, v in m.items() if k not in ("id", "nest", "title", "desc", "present", "flash")}
        for a in range(2):
            i = f"{m['id']}-s{a}"
            d["nodes"].append(dict(base, id=i, nest=m["id"], title=f"Section {a + 1} of {m['title']}", desc="A section."))
            for b in range(2):
                d["nodes"].append(dict(base, id=f"{i}-{b}", nest=i, title=f"Point {b + 1} under section {a + 1}", desc="A point."))
    return d


def test_every_branch_as_an_outline_at_once_runs_into_nothing(browser, tmp_path):
    """Luke 2026-11-27: "make sure that when multiple nested branches are open in outline mode, they don't run into each other and still
    look relatively normal": with every branch an outline, no card on another, none across the main line or on a unit's label, and a branch
    with clear room beside it stays right under its own card (no staircase)."""
    pg, errs = _open(browser, _civ(), tmp_path)
    pg.evaluate("() => { window._altoLanesKids.view('expanded'); }")
    pg.wait_for_timeout(900)
    pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
    pg.wait_for_timeout(1200)
    roots = pg.evaluate("() => Object.keys(window._altoLanesGeo.fams || {})")
    assert len(roots) >= 8 and all(pg.evaluate("(rs) => rs.map(r => window._altoLanesKids.outline(r))", roots))
    rs = _rects(pg)
    assert len(rs) >= 60 and not _overlaps(rs), _overlaps(rs)[:6]
    g = pg.evaluate("""() => { const p = document.querySelector('#lanes-svg path.ln-main').getBoundingClientRect(),
        kids = [...document.querySelectorAll('#world .node.ln-kid:not(.ln-kid-shut) .node-card')].map(c => c.getBoundingClientRect()),
        chips = [...document.querySelectorAll('#lanes-ulabels .lu-chip')].map(c => c.getBoundingClientRect());
      const hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
      return {line: kids.filter(k => k.top < p.top + p.height / 2 && k.bottom > p.top + p.height / 2).length,
              chips: kids.filter(k => chips.some(c => hit(k, c))).length,
              vo: Object.values(window._altoLanesGeo.VO || {}).filter(v => v === 0).length}; }""")
    assert g["line"] == 0 and g["chips"] == 0, g
    assert g["vo"] >= 2, g                                                            # families with room stay right under their card
    assert not errs


def _civ_wide():
    """_civ with one WIDE outline: the second event holds seven sections of two points, so its outline (four columns of the tree) fans far
    wider than the step between events."""
    d = _civ()
    m = [n for n in d["nodes"] if not n.get("nest")][1]
    base = {k: v for k, v in m.items() if k not in ("id", "nest", "title", "desc", "present", "flash")}
    for a in range(2, 7):
        i = f"{m['id']}-s{a}"
        d["nodes"].append(dict(base, id=i, nest=m["id"], title=f"Section {a + 1} of {m['title']}", desc="A section."))
        for b in range(2):
            d["nodes"].append(dict(base, id=f"{i}-{b}", nest=i, title=f"Point {b + 1} under section {a + 1}", desc="A point."))
    return d


_STRIPS = """() => { const G = window._altoLanesGeo, F = G.fams || {}, R = e => e.getBoundingClientRect(), card = i => R(document.querySelector('#node-' + i + ' .node-card'));
  const T = Object.keys(F).map(r => { const c = card(r), ks = F[r].map(card), b = {l: Math.min(...ks.map(k => k.left)), r: Math.max(...ks.map(k => k.right)), t: Math.min(...ks.map(k => k.top)), b: Math.max(...ks.map(k => k.bottom))};
    return {root: r, w: b.r - b.l, gap: Math.max(b.t - c.bottom, c.top - b.b), off: Math.abs((b.l + b.r) / 2 - (c.left + c.right) / 2), left: b.l - R(document.getElementById('world')).left,
            l: Math.min(b.l, c.left), r: Math.max(b.r, c.right), t: Math.min(b.t, c.top), b: Math.max(b.b, c.bottom), fl: b.l, fr: b.r, ft: b.t, fb: b.b}; });
  const mains = [...document.querySelectorAll('#world .node:not(.ln-kid) .node-card')].map(c => ({id: c.closest('.node').id.slice(5), r: R(c)})).filter(m => m.r.width > 2);
  let tangled = [], under = [];
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const a = T[i], b = T[j]; if (a.l < b.r - 1 && b.l < a.r - 1 && a.t < b.b - 1 && b.t < a.b - 1) tangled.push([a.root, b.root]); }
  const ly = (p => p.top + p.height / 2)(R(document.querySelector('#lanes-svg path.ln-main')));
  T.forEach(a => mains.forEach(m => { if (m.id !== a.root && ((a.ft + a.fb) / 2 > ly) === ((m.r.top + m.r.bottom) / 2 > ly) && a.fl < m.r.right - 1 && m.r.left < a.fr - 1 && ((a.ft >= m.r.bottom - 1 && a.ft - m.r.bottom < 400) || (a.fb <= m.r.top + 1 && m.r.top - a.fb < 400))) under.push([a.root, m.id]); }));
  const k = document.getElementById('world').getBoundingClientRect().width / document.getElementById('world').offsetWidth;
  return {n: T.length, wide: Math.max(...T.map(a => a.w)) / k, tangled, under, far: T.filter(a => a.gap / k > 80).map(a => [a.root, Math.round(a.gap / k)]),
          off: Math.max(...T.map(a => a.off)) / k, left: Math.min(...T.map(a => a.left)) / k, xs: mains.map(m => Math.round((m.r.left + m.r.right) / 2 / k))}; }"""


def test_an_outline_owns_the_strip_under_its_card_and_the_line_stretches_to_make_the_room(browser, tmp_path):
    """Luke 2026-11-28: "on outlines in extended mode for horizontal timelines, i'd like different nested branches not to overlap" — and of the
    three ways shown: "A: stretch the line". One wide outline among narrow ones: no two branches entangled (a card and its branch, taken as one
    box, never meet another's), none far from its own card, none spread under another event's card, each card over the middle of its outline
    and the fan inside the board. The line is longer only while the outlines are out: back as lists, every card is where it was."""
    pg, errs = _open(browser, _civ_wide(), tmp_path)
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1000)
    lists = pg.evaluate(_STRIPS)
    pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
    pg.wait_for_timeout(1400)
    o = pg.evaluate(_STRIPS)
    assert o["n"] >= 8 and o["wide"] >= 780, (o["n"], o["wide"])                       # the fixture: one outline far wider than a step
    assert o["tangled"] == [] and o["far"] == [] and o["under"] == [], o
    assert o["off"] <= 2 and o["left"] >= 23, (o["off"], o["left"])                    # card over the middle; 24px inside the left edge
    assert max(o["xs"]) > max(lists["xs"]) + 300, (max(lists["xs"]), max(o["xs"]))     # the line made the room
    assert not _overlaps(_rects(pg)) and pg.evaluate(_THROUGH)["through"] == 0
    pg.evaluate("() => window._altoLanesKids.outlineAll(false)")
    pg.wait_for_timeout(1400)
    assert pg.evaluate(_STRIPS)["xs"] == lists["xs"]                                   # lists again: nothing moved for good
    assert not errs


def test_an_enlarged_card_is_solid_in_classic_so_no_card_reads_through_it(browser, tmp_path):
    """Board 2026-11-27: "Enlarged card on Classic... cards behind it read through it... The enlarged card must be opaque, so there's no text
    under text." Light and dark both."""
    pg, errs = _open(browser, _d(), tmp_path)
    nid = pg.evaluate("() => Object.keys(window._ALTO_LANES.ev).find(i => !window._altoLanesKids.nest(i))")
    for dark in (False, True):
        pg.evaluate("(d) => document.documentElement.classList.toggle('dark', d)", dark)
        pg.evaluate("(id) => window.enterFocus(id)", nid)
        pg.wait_for_timeout(1500)
        bg = pg.evaluate("""() => { const c = document.querySelector('#world .node.focused .node-card'), s = getComputedStyle(c);
          return {bg: s.backgroundColor, bf: s.backdropFilter || s.webkitBackdropFilter || 'none'}; }""")
        a = bg["bg"].replace(" ", "")
        assert a.startswith("rgb(") or a.endswith(",1)"), (dark, bg)                 # no alpha: nothing behind it shows
        assert bg["bf"] == "none", (dark, bg)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(700)
    assert not errs


_THROUGH = """() => { const cards = [...document.querySelectorAll('#world .node .node-card')].filter(c => { const r = c.getBoundingClientRect(), s = getComputedStyle(c.closest('.node'));
      return r.width > 2 && s.display !== 'none' && s.visibility !== 'hidden'; }).map(c => c.getBoundingClientRect());
  const ps = [...document.querySelectorAll('#lanes-svg .ln-kids .ln-kidline')]; let through = 0, off = 0;
  const pt = (p, L) => { const m = p.getScreenCTM(), q = p.getPointAtLength(L); return {x: m.a*q.x + m.c*q.y + m.e, y: m.b*q.x + m.d*q.y + m.f}; };
  const ed = (q, r) => Math.hypot(Math.max(r.left - q.x, 0, q.x - r.right), Math.max(r.top - q.y, 0, q.y - r.bottom));
  ps.forEach(p => { const L = p.getTotalLength(); if (!L) return; const a = pt(p, 0), b = pt(p, L);
    if (Math.min(...cards.map(r => ed(a, r))) > 4 || Math.min(...cards.map(r => ed(b, r))) > 4) off++;
    for (let k = 1; k < 20; k++) { const q = pt(p, L * k / 20); if (cards.some(r => q.x > r.left + 3 && q.x < r.right - 3 && q.y > r.top + 3 && q.y < r.bottom - 3)) { through++; break; } } });
  return {lines: ps.length, through, off}; }"""


def test_no_branch_connector_runs_through_a_card_in_any_view(browser, tmp_path):
    """Board 2026-11-27 (civ-pro, Outline all: 111 connectors through cards): where an outline stacks a parent's children in one column, each one
    below a sibling is joined from that sibling's foot, as a list is; every connector still runs from its parent to its card. Compact draws none;
    Expanded and Outline all draw one per child, none through a card."""
    d = _civ()
    for n in [n for n in d["nodes"] if n.get("nest") and n["nest"].endswith("-s0")]:
        d["nodes"].append(dict(n, id=n["id"] + "x", title=n["title"] + " (more)"))
    pg, errs = _open(browser, d, tmp_path)
    assert pg.evaluate(_THROUGH)["lines"] == 0                                           # Compact: tucked, no connectors
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1200)
    kids = pg.evaluate("() => Object.keys(window._altoLanesGeo.kids || {}).length")
    e = pg.evaluate(_THROUGH)
    assert e["lines"] == kids and e["through"] == 0 and e["off"] == 0, ("expanded", kids, e)
    pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
    pg.wait_for_timeout(1400)
    o = pg.evaluate(_THROUGH)
    assert o["lines"] == kids and o["through"] == 0 and o["off"] == 0, ("outline", kids, o)


def _xref_brief():
    """Civ-pro-like: every event holds a branch two levels deep, with cross-references between nested cards of different events."""
    d = _civ()
    ids = [n["id"] for n in d["nodes"] if n.get("nest") and "-s" in n["id"] and n["id"].count("-s") == 1 and n["id"][-2:] in ("-0", "-1")]
    d["connections"] = [[ids[i], ids[i + 3], "xref", f"Note {i}"] for i in range(0, min(len(ids) - 3, 24), 2)]
    rel = d["brief"].setdefault("relations", [])
    if not any(r.get("key") == "xref" for r in rel):
        rel.append({"key": "xref", "label": "Connects"})
    return d


_XR = """() => { const svg = document.getElementById('lanes-svg'), gs = [...svg.querySelectorAll('g.ln-xrefs g.ln-xref')];
  const vis = n => { if (!n || n.classList.contains('ln-kid-shut')) return null; const c = n.querySelector('.node-card'), r = c && c.getBoundingClientRect(); return r && r.width > 2 ? r : null; };
  const cards = [...document.querySelectorAll('#world .node[id^="node-"]')].map(n => [n.id.slice(5), vis(n)]).filter(x => x[1]);
  const owed = (CONNECTIONS || []).filter(c => c[2] !== 'spine' && cards.some(x => x[0] === c[0]) && cards.some(x => x[0] === c[1])).length;
  const pt = (p, L) => { const m = p.getScreenCTM(), q = p.getPointAtLength(L); return {x: m.a*q.x + m.c*q.y + m.e, y: m.b*q.x + m.d*q.y + m.f}; };
  const ed = (q, r) => Math.hypot(Math.max(r.left - q.x, 0, q.x - r.right), Math.max(r.top - q.y, 0, q.y - r.bottom));
  let off = 0, through = 0, loud = 0, hug = 0;
  const tabs = [...document.querySelectorAll('#world .ln-otag, #world .ln-chip')].map(t => t.getBoundingClientRect()).filter(r => r.width > 2);
  const k1 = (() => { const m = svg.getScreenCTM(); return m ? Math.hypot(m.a, m.b) : 1; })();      // screen px a board px takes
  gs.forEach(g => { const p = g.querySelector('.ln-xline'), L = p.getTotalLength(), a = g.getAttribute('data-a'), b = g.getAttribute('data-b');
    const ra = cards.find(x => x[0] === a)[1], rb = cards.find(x => x[0] === b)[1], s0 = pt(p, 0), s1 = pt(p, L);
    if (Math.min(ed(s0, ra), ed(s0, rb)) > 2 || Math.min(ed(s1, ra), ed(s1, rb)) > 2) off++;
    for (let k = 1; k < 40; k++) { const q = pt(p, L * k / 40); if (cards.some(([id, r]) => q.x > r.left + 2 && q.x < r.right - 2 && q.y > r.top + 2 && q.y < r.bottom - 2)) { through++; break; } }
    if (+getComputedStyle(p).strokeOpacity > 0.4) loud++;
    for (let k = 1; k < 80; k++) { const q = pt(p, L * k / 80), endD = Math.min(Math.hypot(q.x - s0.x, q.y - s0.y), Math.hypot(q.x - s1.x, q.y - s1.y));
      const near = cards.filter(([id, r]) => !((id === a || id === b) && endD < 24)).map(x => x[1]).concat(tabs).some(r => ed(q, r) < 5.5 * k1);
      if (near) { hug++; break; } } });
  return {owed, drawn: gs.length, off, through, loud, hug}; }"""


def test_cross_references_join_their_cards_in_the_open_views_quietly_and_light_with_their_card(browser, tmp_path):
    """Luke 2026-11-27: "please make sure the connecting lines are functional as usual in horizontal timeline with nested branches expanded and
    in outline format". In Expanded and Outline all every cross-reference whose two cards show is drawn edge to edge, never through a card,
    quiet at rest and full while one of its cards is hovered; Compact draws none (its ends are tucked)."""
    pg, errs = _open(browser, _xref_brief(), tmp_path)
    assert pg.evaluate(_XR)["drawn"] == 0                                                 # Compact: as it was
    pg.evaluate("() => { const K = window._altoLanesKids; K.view('expanded'); Object.keys(window._altoLanesGeo.fams || {}).forEach(r => K.open(r, true)); }")
    pg.wait_for_timeout(1500)
    for state in ("expanded", "outline"):
        if state == "outline":
            pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
            pg.wait_for_timeout(1500)
        x = pg.evaluate(_XR)
        assert x["owed"] >= 6 and x["drawn"] == x["owed"] and x["off"] == 0 and x["through"] == 0 and x["loud"] == 0, (state, x)
        assert x["hug"] == 0, (state, x)                                                  # 6 px off every card and tab: never reads as a frame
    a = pg.evaluate("() => document.querySelector('#lanes-svg g.ln-xref').getAttribute('data-a')")
    pg.hover(f"#node-{a} .node-card")
    pg.wait_for_timeout(400)
    lit = pg.evaluate("(a) => [...document.querySelectorAll('#lanes-svg g.ln-xref.ln-xon')].map(g => [g.getAttribute('data-a'), g.getAttribute('data-b')])", a)
    assert lit and all(a in p for p in lit), lit                                          # its card's lines, and only those, drawn full
    assert pg.evaluate("() => +getComputedStyle(document.querySelector('#lanes-svg g.ln-xref.ln-xon .ln-xline')).strokeOpacity") > 0.8
    assert pg.evaluate("() => !!document.querySelector('#lanes-svg g.ln-xref title')")    # the other end and the note as its tooltip
    assert not errs


# ── following a connecting line ──────────────────────────────────────────────

# a clear spot on line i (of every connector and cross-reference drawn), `frac` of the way along it: on the empty board, in the window, and
# nearer this line than any other; with the two cards it joins and the one farther from the spot
_SPOT = """([i, frac]) => { const ps = [...document.querySelectorAll('#lanes-svg .ln-kids path.ln-kidline[data-k], #lanes-svg g.ln-xref .ln-xline')], p = ps[i];
  if (!p) return null; const w = p.parentNode, a = p.getAttribute('data-p') || w.getAttribute('data-a'), b = p.getAttribute('data-k') || w.getAttribute('data-b');
  const M = p.getScreenCTM(), L = p.getTotalLength(), ctr = id => { const r = document.querySelector('#node-' + id + ' .node-card').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; };
  for (const f of [0, .04, -.04, .08, -.08, .12, -.12, .2, -.2]) { const t = frac + f; if (t < .02 || t > .98) continue; const q = p.getPointAtLength(L * t), x = M.a*q.x + M.c*q.y + M.e, y = M.b*q.x + M.d*q.y + M.f;
    if (x < 30 || y < 140 || x > innerWidth - 90 || y > innerHeight - 120) continue;
    const e = document.elementFromPoint(x, y); if (!e || !e.closest('#canvas') || e.closest('.node,button,a,.ln-otag,.ln-chip,.lanes-tag')) continue;
    const at = window._altoLanesLineAt(x, y); if (!at || at[0] !== a || at[1] !== b) continue;
    const da = Math.hypot(ctr(a)[0] - x, ctr(a)[1] - y), db = Math.hypot(ctr(b)[0] - x, ctr(b)[1] - y); if (Math.abs(da - db) < 30) continue;
    return {x, y, a, b, far: da > db ? a : b, xref: !p.hasAttribute('data-k'), n: ps.length}; }
  return {n: ps.length, a, b}; }"""
_SEEN = """(id) => { const n = document.getElementById('node-' + id), r = n.querySelector('.node-card').getBoundingClientRect();
  return {focused: window._focusedNodeId || '', big: n.classList.contains('focused'), inView: r.left < innerWidth && r.right > 0 && r.top < innerHeight && r.bottom > 0
    && r.left + r.width/2 > 0 && r.left + r.width/2 < innerWidth && r.top + r.height/2 > 0 && r.top + r.height/2 < innerHeight}; }"""


def test_a_click_on_a_connecting_line_takes_you_to_the_card_at_its_far_end(browser, tmp_path):
    """Luke 2026-11-28: "connecting lines in horizontal timeline extended outline mode still aren't working right, clicking on them does not
    take you over to the next connection". As in the vertical timeline, a click on a line enlarges the card at its far end (the end farther
    from the click), from either side: an event's line to a branch card, a branch card's to the card under it (list and outline), and a
    cross-reference. The line in reach of the pointer is drawn full under a hand. A click on a card is still the card's, however near a line
    it is; Compact follows no line."""
    d = _xref_brief()
    d["brief"]["extend"] = True                                                           # his board: full spacing, taller than the window
    pg, errs = _open(browser, d, tmp_path, viewport=(1440, 900))
    assert pg.evaluate("() => window._altoLanesLineAt(700, 450)") is None                 # Compact: as it was
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1500)

    see = """(id) => { let r = id; while (window._altoLanesKids.nest(r)) r = window._altoLanesKids.nest(r); window._altoLanesStep(r); }"""
    lift = """(id) => { const r = document.querySelector('#node-' + id + ' .node-card').getBoundingClientRect(), c = document.getElementById('canvas'),
      k = (c.offsetHeight && c.getBoundingClientRect().height / c.offsetHeight) || 1; window._altoLanesVy((r.top + r.height/2 - innerHeight/2) / k); }"""

    def rest():
        last = None
        for _ in range(30):
            pg.wait_for_timeout(200)
            now = pg.evaluate("""() => { const c = document.getElementById('canvas'), r = document.querySelector('#world .node .node-card').getBoundingClientRect();
              return [c.scrollLeft, c.scrollTop, r.left, r.top, r.width]; }""")
            if now == last:
                return
            last = now

    def show(id):
        pg.evaluate(see, id)
        rest()
        pg.evaluate(lift, id)
        rest()

    def follow(state):
        n = pg.evaluate(_SPOT, [0, .5])["n"]
        done = {"kid": 0, "sub": 0, "xref": 0, "up": 0, "down": 0}
        roots = set(pg.evaluate("() => Object.keys(window._altoLanesGeo.fams || {})"))
        for i in range(n):
            if min(done["kid"], done["sub"], done["up"], done["down"]) >= 2 and done["xref"] >= 2:
                break
            probe = pg.evaluate(_SPOT, [i, .5])
            kind = "xref" if i >= n - pg.evaluate("() => document.querySelectorAll('#lanes-svg g.ln-xref').length") else ("kid" if probe["a"] in roots else "sub")
            if done[kind] >= 3:
                continue
            show(probe["b"])
            for frac in (.2, .8):
                s = pg.evaluate(_SPOT, [i, frac])
                if not s or "x" not in s:
                    continue
                pg.mouse.move(s["x"] + 40, s["y"] + 40)
                pg.mouse.move(s["x"], s["y"], steps=4)
                pg.wait_for_timeout(250)
                lit = pg.evaluate("""() => ({hot: document.querySelectorAll('#lanes-svg .ln-khot, #lanes-svg g.ln-xhov').length, hand: getComputedStyle(document.getElementById('canvas')).cursor})""")
                assert lit == {"hot": 1, "hand": "pointer"}, (state, s, lit)             # the line in reach: drawn full, under a hand
                assert pg.evaluate("([x, y]) => window._altoLanesLineAt(x, y)", [s["x"], s["y"]]) == [s["a"], s["b"]], (state, s)
                pg.mouse.click(s["x"], s["y"])
                pg.wait_for_timeout(400)
                rest()
                seen = pg.evaluate(_SEEN, s["far"])
                assert seen == {"focused": s["far"], "big": True, "inView": True}, (state, json.dumps(s), seen, done)
                done[kind] += 1
                done["up" if s["far"] == s["a"] else "down"] += 1
                pg.evaluate("() => window.exitFocus && window.exitFocus()")
                pg.wait_for_timeout(500)
                show(s["b"])
        assert done["kid"] >= 2 and done["sub"] >= 2 and done["xref"] >= 1 and done["up"] >= 2 and done["down"] >= 2, (state, done)

    follow("expanded")
    pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
    pg.wait_for_timeout(1600)
    follow("outline")
    # a card keeps its own click: 5 px inside a branch card, right where its connector arrives, enlarges THAT card
    k = pg.evaluate("() => document.querySelector('#lanes-svg .ln-kids path.ln-kidline[data-k]').getAttribute('data-k')")
    show(k)
    e = pg.evaluate("""(k) => { const p = document.querySelector('#lanes-svg .ln-kids path.ln-kidline[data-k="' + k + '"]'), M = p.getScreenCTM(), q = p.getPointAtLength(p.getTotalLength());
      const x = M.a*q.x + M.c*q.y + M.e, y = M.b*q.x + M.d*q.y + M.f, r = document.querySelector('#node-' + k + ' .node-card').getBoundingClientRect();
      return {x: Math.min(Math.max(x, r.left + 5), r.right - 5), y: Math.min(Math.max(y, r.top + 5), r.bottom - 5)}; }""", k)
    pg.mouse.click(e["x"], e["y"])
    pg.wait_for_timeout(1000)
    assert pg.evaluate("() => window._focusedNodeId") == k
    assert pg.evaluate("() => window._altoLanesLineAt(700, 450)") is None                 # nothing to follow while a card is enlarged
    assert not errs


def test_a_phone_follows_no_line(browser, tmp_path):
    """Phones are as they were: no branch lines there, and no line to follow."""
    pg, errs = _open(browser, _xref_brief(), tmp_path, phone=True)
    assert pg.evaluate("() => window._altoLanesLineAt ? window._altoLanesLineAt(195, 420) : null") is None
    assert pg.evaluate("() => document.querySelectorAll('#lanes-svg .ln-kids path.ln-kidline').length") == 0
    assert not errs


# ── no two lines on one track ────────────────────────────────────────────────

# pairs of lines that run together: side by side within 4 px for 15 px or more. Connectors of one parent share its trunk and bus by design,
# and a card's line in meets its lines out at the card; any other pair reads as one line. Cross-references against every connector.
_SHARED = """() => { const svg = document.getElementById('lanes-svg');
  const samp = p => { const L = p.getTotalLength(), n = Math.max(2, Math.ceil(L / 3)), a = []; for (let k = 0; k <= n; k++) { const q = p.getPointAtLength(L * k / n); a.push([q.x, q.y]); } return a; };
  const cs = [...svg.querySelectorAll('.ln-kids path.ln-kidline[data-k]')].map(p => ({k: p.getAttribute('data-k'), par: p.getAttribute('data-p'), s: samp(p)}));
  const xs = [...svg.querySelectorAll('g.ln-xref .ln-xline')].map(p => ({x: 1, k: p.parentNode.getAttribute('data-a') + '>' + p.parentNode.getAttribute('data-b'), s: samp(p)}));
  const grid = new Map(); cs.forEach((l, i) => l.s.forEach(q => { const key = Math.floor(q[0] / 8) + ',' + Math.floor(q[1] / 8); let a = grid.get(key); if (!a) grid.set(key, a = []); a.push([i, q[0], q[1]]); }));
  const near = (q, ok) => { const gx = Math.floor(q[0] / 8), gy = Math.floor(q[1] / 8); for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) { const a = grid.get((gx + dx) + ',' + (gy + dy)); if (a) for (const e of a) if (ok(e[0]) && Math.hypot(e[1] - q[0], e[2] - q[1]) < 4) return e[0]; } return -1; };
  const run = (l, ok) => { let r = 0, at = null, who = -1; for (const q of l.s) { const o = near(q, ok); if (o >= 0) { r++; if (r >= 6) { at = q; who = o; break; } } else r = 0; } return at ? [who, Math.round(at[0]), Math.round(at[1])] : null; };
  const conn = [], xref = [], seen = {};
  cs.forEach((l, i) => { const h = run(l, j => j !== i && cs[j].par !== l.par && cs[j].k !== l.par && cs[j].par !== l.k); if (h) { const key = [Math.min(i, h[0]), Math.max(i, h[0])].join('|'); if (!seen[key]) { seen[key] = 1; conn.push([l.k, cs[h[0]].k, h[1], h[2]]); } } });
  xs.forEach(l => { const h = run(l, j => true); if (h) xref.push([l.k, cs[h[0]].k, h[1], h[2]]); });
  return {lines: cs.length, xrefs: xs.length, conn, xref}; }"""


def _deep():
    """Civ-pro-like chains: every event holds two sections, each with two points, each point with a note under it: three levels, which an
    outline stacks in one column, with cross-references between branches."""
    d = _xref_brief()
    for n in [n for n in d["nodes"] if n.get("nest") and n["id"].count("-s") == 1 and n["id"][-2:] in ("-0", "-1")]:
        d["nodes"].append(dict(n, id=n["id"] + "-n", nest=n["id"], title="A note under " + n["title"], desc="A note."))
    return d


def test_no_two_lines_run_on_one_track(browser, tmp_path):
    """Board 2026-11-28 (civ-pro, Outline all: 81 pairs of connectors from different parents on one gutter track, 16 to 24 cross-references
    lying along a connector): each level of a branch has its own track beside a column, and a cross-reference steps aside from a
    connector. Lists, every branch an outline, and one outline among lists: no pair of lines runs together; nothing through a card."""
    pg, errs = _open(browser, _deep(), tmp_path)
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1500)
    roots = pg.evaluate("() => Object.keys(window._altoLanesGeo.fams || {})")
    kids = pg.evaluate("() => Object.keys(window._altoLanesGeo.kids || {}).length")

    def check(state):
        s = pg.evaluate(_SHARED)
        assert s["lines"] == kids and s["xrefs"] >= 6, (state, s["lines"], s["xrefs"])
        assert s["conn"] == [] and s["xref"] == [], (state, s["conn"][:6], s["xref"][:6])
        t = pg.evaluate(_THROUGH)
        assert t["through"] == 0 and t["off"] == 0, (state, t)
        x = pg.evaluate(_XR)
        assert x["drawn"] == x["owed"] and x["off"] == 0 and x["through"] == 0 and x["hug"] == 0, (state, x)

    check("lists")
    pg.evaluate("(r) => window._altoLanesKids.outline(r, true)", roots[1])
    pg.wait_for_timeout(1400)
    check("one outline")
    pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
    pg.wait_for_timeout(1600)
    check("outline all")
    assert not errs


def _shapes():
    """Nested sets of every build: a fork at the top, a fork only two cards down, one card holding many, many holding a few, three levels."""
    chain = {"r": ["a"], "a": ["b"], "b": ["c", "d"]}
    many = {"r": ["h"], "h": [f"k{i}" for i in range(9)]}
    wide = {"r": [f"s{i}" for i in range(8)], **{f"s{i}": [f"s{i}p{j}" for j in range(3)] for i in range(8)}}
    deep = {"r": ["s0", "s1"], "s0": ["p0", "p1"], "s1": ["p2", "p3"], "p0": ["n0"], "p1": ["n1"], "p2": ["n2"], "p3": ["n3"]}
    pair = {"r": ["a", "b"]}
    return {"chain": chain, "many": many, "wide": wide, "deep": deep, "pair": pair}


@pytest.mark.parametrize("name", ["chain", "many", "wide", "deep", "pair"])
def test_an_outline_branches_wherever_a_card_holds_two_or_more(name):
    """Luke 2026-12-02, in Safari on Civ Pro (Judgment, Preclusion): "I'm seeing no significant difference in mode nested branches between
    list and outline. For some of them outline does look right, but outline should not be a straight line". Any nested set with a fork is
    set out over two columns or more, wherever the fork is; every card is under its parent's row, no card on another, and it never grows
    past six columns."""
    from alto.build.lanes import NEST_COLS, NEST_W, _nest_tree
    kids = _shapes()[name]
    n = sum(len(v) for v in kids.values())
    pos = _nest_tree("r", kids, n)
    assert len(pos) == n
    xs = sorted({round(x) for x, _ in pos.values()})
    assert len(xs) >= 2 and xs[-1] - xs[0] <= (NEST_COLS - 1) * (NEST_W + 24), (name, xs)
    ps = list(pos.items())
    assert not [(a, b) for q, (a, (ax, ay)) in enumerate(ps) for b, (bx, by) in ps[q + 1:] if abs(ax - bx) < NEST_W and abs(ay - by) < 60]
    for p, ks in kids.items():
        for k in ks:
            assert pos[k][1] > (pos[p][1] if p != "r" else -1), (p, k)                 # a card is below the card that holds it
    assert max(y for _, y in pos.values()) < n * 100                                    # and shorter than the same cards in one list


def test_a_single_file_set_stays_one_column_and_the_page_carries_the_tree():
    """Nothing to branch: a card under a card under a card stays one column. The page's plan carries the same tree for a real brief."""
    from alto.build.lanes import _nest_tree
    pos = _nest_tree("r", {"r": ["a"], "a": ["b"], "b": ["c"]}, 3)
    assert len({x for x, _ in pos.values()}) == 1 and len({y for _, y in pos.values()}) == 3
    out = _payload(_deep())["out"]
    assert len(out) >= 8
    for r, f in out.items():
        assert len({v[0] for v in f.values()}) >= 2, (r, f)


_COLS = """() => { const G = window._altoLanesGeo, F = G.fams || {}, w = document.getElementById('world').getBoundingClientRect(), sl = document.getElementById('canvas').getBoundingClientRect();
  const R = i => document.querySelector('#node-' + i + ' .node-card').getBoundingClientRect();
  const k = w.width / document.getElementById('world').offsetWidth;
  return {fams: Object.keys(F).map(r => ({root: r, n: F[r].length, span: (Math.max(...F[r].map(i => R(i).left)) - Math.min(...F[r].map(i => R(i).left))) / k})),
          left: (Math.min(...Object.values(F).flat().map(i => R(i).left)) - w.left) / k}; }"""


def test_every_open_outline_is_a_tree_on_the_page_and_a_list_is_still_a_list(browser, tmp_path):
    """The same on the page in WebKit: Outline all, and every branch with a fork stands over two columns or more, no card on another,
    nothing through a card, no card nearer than 20px to the board's left edge. As lists, each branch is one column, as before."""
    pg, errs = _open(browser, _deep(), tmp_path)
    pg.evaluate("() => window._altoLanesKids.view('expanded')")
    pg.wait_for_timeout(1500)
    lists = pg.evaluate(_COLS)
    assert len(lists["fams"]) >= 8 and all(f["span"] < 180 for f in lists["fams"]), lists     # a list: one column, each level a step in
    pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
    pg.wait_for_timeout(1800)
    tree = pg.evaluate(_COLS)
    assert all(f["span"] >= 200 for f in tree["fams"] if f["n"] >= 2), tree                # an outline: columns a whole card apart
    assert tree["left"] >= 20, tree["left"]
    rs = _rects(pg)
    assert not _overlaps(rs), _overlaps(rs)[:6]
    t = pg.evaluate(_THROUGH)
    assert t["through"] == 0 and t["off"] == 0, t
    assert not errs


# the cross-references' own tracks, in svg px: no run lies along a branch line (within 6 px, side by side 12 px or more), none along another
# cross-reference that joins neither of its cards (within 3 px), none through a card
_TRACKS = r"""() => { const svg = document.getElementById('lanes-svg'), inv = svg.getScreenCTM().inverse(), pt = svg.createSVGPoint();
  const loc = r => { pt.x = r.left; pt.y = r.top; const a = pt.matrixTransform(inv); pt.x = r.right; pt.y = r.bottom; const b = pt.matrixTransform(inv); return [a.x, a.y, b.x, b.y]; };
  const cards = {}; document.querySelectorAll('#world .node[id^="node-"]').forEach(n => { if (n.classList.contains('ln-kid-shut') || getComputedStyle(n).display === 'none') return;
    const c = n.querySelector('.node-card'), r = c && c.getBoundingClientRect(); if (r && r.width > 2) cards[n.id.slice(5)] = loc(r); });
  const rails = []; svg.querySelectorAll('.ln-kids path.ln-kidline').forEach(p => (p._seg || []).forEach(q => rails.push(q)));
  const par = (a, b, tol, min) => [0, 1].some(c => { if (Math.abs(a[c] - a[c+2]) > .01 || Math.abs(b[c] - b[c+2]) > .01 || Math.abs(a[c] - b[c]) >= tol) return false;
    const o = 1 - c; return Math.min(Math.max(a[o], a[o+2]), Math.max(b[o], b[o+2])) - Math.max(Math.min(a[o], a[o+2]), Math.min(b[o], b[o+2])) >= min; });
  const xs = [...svg.querySelectorAll('g.ln-xref')].map(w => { const p = w.querySelector('.ln-xline').getAttribute('d').replace(/^M/, '').split(' L').map(t => t.trim().split(/\s+/).map(Number)), s = [];
    for (let i = 1; i < p.length; i++) s.push([p[i-1][0], p[i-1][1], p[i][0], p[i][1]]); return {a: w.getAttribute('data-a'), b: w.getAttribute('data-b'), s}; });
  const ride = xs.filter(x => x.s.some(q => rails.some(t => par(q, t, 6, 12)))).map(x => x.a + '|' + x.b);
  const through = xs.filter(x => x.s.some(q => Object.entries(cards).some(([id, r]) => id !== x.a && id !== x.b && Math.max(q[0], q[2]) > r[0] + 2 && Math.min(q[0], q[2]) < r[2] - 2
    && Math.max(q[1], q[3]) > r[1] + 2 && Math.min(q[1], q[3]) < r[3] - 2))).length;
  let shared = 0; for (let i = 0; i < xs.length; i++) for (let j = i + 1; j < xs.length; j++) if (![xs[j].a, xs[j].b].some(z => z === xs[i].a || z === xs[i].b)
    && xs[i].s.some(q => xs[j].s.some(t => par(q, t, 3, 12)))) shared++;
  return {drawn: xs.length, ride, through, shared}; }"""


@pytest.mark.parametrize("state", ["expanded", "outline"])
def test_a_cross_reference_keeps_a_track_of_its_own_never_along_a_branch_line(browser, tmp_path, state):
    """Board 2026-12-02: with every branch a tree (1.9.434) six of civ-pro's cross-references lay along a branch line in Outline all: in a
    tree each gutter holds a branch line, so a line routed through one rode it. Routed off every branch line and every cross-reference already
    drawn, from whichever side of its cards leaves it a clear way."""
    pg, errs = _open(browser, _xref_brief(), tmp_path)
    pg.evaluate("() => { const K = window._altoLanesKids; K.view('expanded'); Object.keys(window._altoLanesGeo.fams || {}).forEach(r => K.open(r, true)); }")
    pg.wait_for_timeout(1500)
    if state == "outline":
        pg.evaluate("() => window._altoLanesKids.outlineAll(true)")
        pg.wait_for_timeout(1800)
    x = pg.evaluate(_TRACKS)
    assert x["drawn"] >= 6 and x["ride"] == [] and x["through"] == 0 and x["shared"] == 0, (state, x)
    assert not errs


# ── Luke, 2026-12-03: "the non-enlarged nested nodes sticking out behind their parents" ──
# the "more inside" slabs are drawn on the card's wrapper, so they have to go wherever the card is dimmed
_SLABS = """id=>{ var n=document.getElementById('node-'+id); return ['::before','::after'].map(function(p){
  var s=getComputedStyle(n,p); return (s.content==='none'||s.content==='normal') ? 0 : parseFloat(s.opacity); }); }"""


@pytest.mark.parametrize("style", ["classic", "retro", "holo"])
def test_a_dimmed_cards_slabs_are_gone_with_it(browser, tmp_path, style):
    pg, errs = _open(browser, _d(), tmp_path)
    pg.evaluate("s=>window._altoStyle && window._altoStyle.set(s)", style)
    pg.wait_for_timeout(900)

    def slabs(i="council"):
        pg.wait_for_timeout(450)
        return pg.evaluate(_SLABS, i)

    def card(js):
        pg.evaluate("document.querySelector('#node-council .node-card')." + js)

    assert min(slabs()) > 0, "at rest the card still shows that it holds more"
    for cls in ("dimmed", "ent-dimmed", "rel-dimmed", "ln-kid-dim"):
        card(f"classList.add('{cls}')")
        assert slabs() == [0, 0], cls
        card(f"classList.remove('{cls}')")
    assert min(slabs()) > 0
    pg.evaluate("document.getElementById('canvas').classList.add('ln-dimline')")        # a line is picked: every other line's card dims
    assert slabs() == [0, 0]
    pg.evaluate("document.getElementById('node-council').classList.add('ln-on')")
    assert min(slabs()) > 0
    pg.evaluate("document.getElementById('canvas').classList.remove('ln-dimline'); document.getElementById('node-council').classList.remove('ln-on')")
    pg.evaluate("enterFocus('arrive')")                                                 # another card enlarged
    pg.wait_for_timeout(1200)
    assert [slabs(f) for f in FAMS] == [[0, 0]] * 3
    pg.evaluate("enterFocus('council')")                                                # the stacked card itself enlarged
    pg.wait_for_timeout(1200)
    assert slabs() == [0, 0]
    pg.evaluate("exitFocus()")
    pg.wait_for_timeout(1200)
    assert min(slabs()) > 0
    assert not errs, errs
