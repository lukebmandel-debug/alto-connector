"""Exam Mode in the page's edit modes (exam_edit.py; Luke 2026-12-16): "make exam mode an option in manual edit and claude edit mode that
shows a hint for where it is when notes panel is open. When used in manual edit mode, everything we built should be able to be created
manually".

Every shape set_exam_mode takes is built here through the editor's own controls (a reader's clicks, typing and menus, in real WebKit),
saved as one manual-edit op, folded into the draft with set_exam_mode's own checks and rebuilt. Sample text only (§0: no real outline).
Live check of the same path on the owner's real 9-claim setup: rebuilt from nothing through the editor, identical after the fold
(scratch, not in the repo)."""
import copy
import functools
import http.server
import json
import socketserver
import threading

import pytest

import test_exam_mode as T
from test_manual_edit import Store
from alto import edits
from alto.build import exam_edit
from alto.build.brief import BriefError, validate_brief
from alto.build.builder import build_timeline, load_brief

BAL = lambda **kw: {"left": {"label": "Left side"}, "right": {"label": "Right side"}, "factors": ["One factor"], **kw}
SINK = {"input": "text", "claims": [
  {"card": "poke", "title": "Poke claim", "short": "Poke", "also": ["harms"], "elements": ["alpha", "beta"], "labels": {"alpha": "Alpha, as labelled"},
   "screens": ["gamma"], "undisputed": ["beta"],
   "steps": [{"id": "s1", "title": "Threshold", "hint": "A hint.", "chips": ["c1"], "at": "start", "gate": False},
             {"id": "ck", "title": "Exceptions", "kind": "checklist", "items": [{"label": "One", "chips": ["c2"], "when": {"element": "beta", "option": ["o1", "o2"]}}, {"label": "Two"}],
              "results": {"met": "Met", "not": "Not", "split": "Split"}},
             {"id": "ck2", "title": "Undo the exceptions", "kind": "checklist", "items": [{"label": "Undo"}], "undoes": "ck"},
             {"id": "gate1", "title": "Gate", "alt": {"label": "Third way", "met": True}},
             {"id": "inner", "title": "Inside alpha", "in": "alpha"}],
   "balances": [{"id": "bt", "at": "after:gate1", "with": "gate1", "sets": {"step": "gate1", "met": "left", "unless": "ck"}, "title": "The test",
                 "left": {"label": "L", "card": "poke", "says": "Left says."}, "right": {"label": "R", "says": "Right says."},
                 "factors": ["Plain factor", {"text": "Answered factor", "left": "Yes", "right": "No", "mid": "Some", "chips": ["c1"]}],
                 "override": {"label": "A rule decides it", "side": "right"}, "guide": {"side": "left", "min": 1, "below": "Below.", "decide": "Decide."},
                 "skip": False, "rival": True, "jury": True}],
   "subsections": [{"element": "alpha", "card": "poke-alpha", "cards": ["poke-alpha-y", {"card": "poke-alpha-n", "group": "A group", "title": "Part title",
                     "checks": {"title": "Checks", "hint": "h", "chips": ["c1"], "items": [{"label": "Tick", "side": "left", "chips": ["c2"]}]},
                     "hand": {"title": "Hand", "hint": "h", "marginal": {"title": "Margin", "hint": "h"}},
                     "routes": {"title": "Routes", "hint": "h", "options": [{"id": "r1", "label": "Route A"}, {"id": "r2", "label": "Route B", "hint": "h", "chips": ["c2"]}]},
                     "balance": [BAL(sets="part"), BAL(title="Second")]}],
                    "balance": BAL(title="Lead"), "note": {"text": "A note", "chips": ["c1"]}},
                   {"element": "beta", "gate": {"title": "Which one?", "options": [{"id": "o1", "label": "One", "met": True, "chips": ["c1"], "rival": "Two"},
                                                                                   {"id": "o2", "label": "Two", "cards": [{"card": "poke-alpha-y", "balance": BAL()}]}]}}],
   "consider": [{"id": "k1", "if": "If slight?", "name": "Slight", "why": "Why it fails.", "open": "slight", "blank_d": True, "copy": True}]},
  {"card": "slight", "elements": ["delta", "beta"], "defenses": ["dodge"],
   "steps": [{"id": "u1", "title": "Underlying tort"}], "underlying": {"step": "u1", "claims": ["poke"]},
   "balance": BAL(title="Single"),
   "negates": [{"defense": "dodge", "option": "An option", "elements": "all", "label": "Negates", "limits": {"label": "Limits", "note": "A note"}},
               {"defense": "dodge", "elements": ["delta"]}],
   "defense_checks": [{"defense": "dodge", "option": "o", "title": "Check", "hint": "h", "chips": ["c1"], "sets": {"when": "all", "result": "bars"},
                       "items": [{"label": "Item", "hint": "h", "chips": ["c2"]}]}],
   "defense_scales": [{"defense": "dodge", "title": "Scale", "hint": "h", "chips": ["c1"], "pct": True,
                       "stops": [{"id": "a", "label": "A", "says": "A says", "bar": "any", "chips": ["c1"]}, {"id": "b", "label": "B", "says": "B says", "bar": "never"}]}]}]}


def payload(exam=None):
    d = T.payload()
    if exam is None:
        d["brief"].pop("exam", None)
    else:
        d["brief"]["exam"] = copy.deepcopy(exam)
    return d


def page(exam=None):
    from alto.build.single_file import private_page
    b, nodes, conns = load_brief(payload(exam))
    return private_page(b, build_timeline(b, nodes, conns)[0], "x")


# ── the build and the fold ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def test_the_sink_is_a_setup_set_exam_mode_takes():
    d = payload(SINK)
    b, nodes, _ = load_brief(d)
    validate_brief(b)
    assert exam_edit.checked(SINK, {"brief": d["brief"]}, d["nodes"]) == SINK


def test_the_editor_rides_only_in_the_owners_block_and_a_share_drops_it():
    from alto.build.reidentify import strip_local
    html = page(SINK)
    blk = html[html.index("window._ALTO_EXED="):]
    assert html.rfind('<script id="alto-local-src">', 0, html.index("window._ALTO_EXED=")) > html.rfind("</script>", 0, html.index("window._ALTO_EXED="))
    assert '"Answered factor"' in blk[:blk.index("</script>")]          # the setup itself, to edit
    shared = strip_local(html)
    assert "_ALTO_EXED=" not in shared and "Answered factor" not in shared
    assert "alto-exed-css" in blk[:blk.index("</script>")] and "ee-exam" in blk[:blk.index("</script>")]      # style and code ride in the same owner-only script


def test_the_signature_is_the_built_setup():
    html = page(SINK)
    data = json.loads(html[html.index("window._ALTO_EXED=") + 18:html.index(";\n(function(){var s=", html.index("window._ALTO_EXED="))])
    assert data["s"] == exam_edit.sig(SINK) and data["x"] == SINK
    off = page(None)
    data = json.loads(off[off.index("window._ALTO_EXED=") + 18:off.index(";\n(function(){var s=", off.index("window._ALTO_EXED="))])
    assert data["x"] is None and data["s"] == exam_edit.sig(None)


def test_formats_exam_mode_does_not_run_on_get_no_editor():
    class B:
        mode, timeline_id, exam = "palace", "t", None
    assert exam_edit.block(B()) == ""
    B.mode = "lanes"
    assert exam_edit.block(B()) == ""


def _fold(exam_before, v, base=None):
    st = Store(payload(exam_before))
    st.edits = {"v": 1, "ops": {"ex|exam": {"b": exam_edit.sig(exam_before) if base is None else base, "v": v, "t": 1}}}
    return st, edits.fold(st, "u", "t1")


def test_a_setup_made_on_the_page_folds_into_the_draft():
    st, rep = _fold(None, SINK)
    assert rep["folded"] == 1 and rep["exam"].startswith("Exam Mode set up") and not rep["conflicts"]
    assert st.doc["brief"]["exam"] == SINK
    b, nodes, conns = load_brief({"brief": st.doc["brief"], "nodes": st.nodes, "connections": []})
    assert "window._ALTO_EXAM=" in build_timeline(b, nodes, conns)[0]
    assert edits.published(st, "u", "t1") == 1 and st.edits["ops"]["ex|exam"]["done"]


def test_a_change_and_turning_it_off_fold():
    two = copy.deepcopy(SINK)
    two["claims"][1]["title"] = "Slight, renamed"
    st, rep = _fold(SINK, two)
    assert rep["folded"] == 1 and st.doc["brief"]["exam"]["claims"][1]["title"] == "Slight, renamed"
    st, rep = _fold(SINK, None)
    assert rep["folded"] == 1 and "exam" not in st.doc["brief"] and "turned off" in rep["exam"]


def test_a_setup_changed_meanwhile_is_a_conflict_and_the_draft_wins():
    st, rep = _fold(SINK, None, base=exam_edit.sig({"claims": [{"card": "poke"}]}))
    assert rep["conflicts"] == ["ex|exam"] and st.doc["brief"]["exam"] == SINK


def test_what_set_exam_mode_would_refuse_is_not_folded():
    bad = copy.deepcopy(SINK)
    bad["claims"][0]["elements"] = ["alpha", "nope"]
    st, rep = _fold(None, bad)
    assert rep["conflicts"] == ["ex|exam"] and "nope" in rep["exam_refused"] and "exam" not in st.doc["brief"]
    bad = copy.deepcopy(SINK)
    bad["claims"][0]["balances"][0]["guide"]["min"] = 9                 # a shape check (exam_balance.check)
    st, rep = _fold(None, bad)
    assert rep["conflicts"] == ["ex|exam"] and "guide" in rep["exam_refused"]
    assert edits.published(st, "u", "t1") == 0                          # never marked done: it stays on the page to fix


def test_set_exam_mode_and_the_fold_share_one_id_check():
    claims = copy.deepcopy(SINK["claims"])
    claims[0]["subsections"][0]["cards"][0] = "gone-card"
    claims[1]["defenses"] = ["gone-defense"]
    d = payload()
    known = {n["id"] for n in d["nodes"]}
    chips = {e["id"] for e in d["brief"]["entities"]}
    vals = {v["id"] for a in d["brief"]["axes"] for v in a["values"]}
    assert set(exam_edit.unknown_ids(claims, known, chips, vals)) == {"gone-card", "gone-defense"}
    with pytest.raises(BriefError):
        exam_edit.checked({"claims": claims}, {"brief": d["brief"]}, d["nodes"])


# ── in the browser (WebKit) ──────────────────────────────────────────────────────────────────────────────────────────────────────────

pw = pytest.importorskip("playwright.sync_api")
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
FAKE = """(function(){ var store=null; window.__puts=0;
 var C={enabled:true, known:true, user:{uid:'u1', email:'tester@example.com'}, getEdits:function(){ return Promise.resolve(store); },
  putEdits:function(t,d){ store=JSON.parse(JSON.stringify(d)); window.__store=store; window.__puts++; return Promise.resolve(); }, watchEdits:function(){ return function(){}; }};
 Object.defineProperty(window,'AltoCloud',{get:function(){return C;}, set:function(){}, configurable:true}); })();"""
# A reader's hands on the editor: clicks on its buttons and menus, typing into its boxes, Enter in its chip boxes.
DRIVER = r"""// Builds a whole Exam Mode setup through the editor's own controls (clicks, typing, menus), the way a reader would.
// window.__exBuild(target) -> {steps, errors}
(function(){
  function X(){ return document.getElementById('exd'); }
  function q(sel){ return X().querySelector(sel); }
  function cq(s){ return String(s).replace(/["\\]/g, '\\$&'); }
  function P(p){ return '[data-p="' + cq(p) + '"]'; }
  var n = 0, errs = [];
  function ev(el, type){ el.dispatchEvent(new Event(type, {bubbles: true})); n++; }
  function click(el){ el.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true})); n++; }
  function enter(el){ el.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true, cancelable: true})); n++; }
  function setVal(p, v){
    var el = q('input' + P(p) + ',textarea' + P(p) + ',select' + P(p));
    if(!el){ errs.push(['no control', p, v]); return; }
    if(el.tagName === 'SELECT'){
      var k = el.getAttribute('data-k');
      el.value = k === 'bool3' || k === 'bool' ? (v ? '1' : '0') : String(v); ev(el, 'change');
    } else { el.value = String(v); ev(el, 'input'); ev(el, 'change'); }
  }
  function openItem(p){ var it = q('.exd-it' + P(p)); if(!it){ errs.push(['no item', p]); return; } if(!it.classList.contains('open')) click(it.querySelector('.exd-ih .exd-it-t')); }
  function conv(p, to){ var b = q('.exd-conv' + P(p) + '[data-to="' + to + '"]'); if(!b){ errs.push(['no conv', p, to]); return false; } click(b); return true; }
  function ensure(op, k){
    if(q('.exd-r' + P(op + '.' + k))) return;
    var s = q('select.exd-addf' + P(op)); if(!s){ errs.push(['no add', op, k]); return; }
    s.value = k; ev(s, 'change');
    if(!q('.exd-r' + P(op + '.' + k))) errs.push(['add failed', op, k]);
  }
  function cur(p){ return at(window._altoExed.model(), p); }
  function at(o, p){ p.split('.').forEach(function(k){ o = o == null ? null : o[k]; }); return o; }
  function fill(p, v){
    var c = cur(p);
    if(Array.isArray(v)){
      if(!Array.isArray(c)){ conv(p, 'b'); c = cur(p); }
      if(q('.exd-toks' + P(p))){
        v.forEach(function(x){ var inp = q('.exd-tokin' + P(p)); inp.value = x; ev(inp, 'input'); enter(inp); });
        return;
      }
      v.forEach(function(x, i){
        if(i >= (cur(p) || []).length){ var b = q('.exd-ladd' + P(p)); if(!b){ errs.push(['no ladd', p]); return; } click(b); }
        openItem(p + '.' + i);
        fill(p + '.' + i, x);
      });
      return;
    }
    if(v && typeof v === 'object'){
      if(q('.exd-mapk' + P(p))){
        Object.keys(v).forEach(function(k){ var mk = q('.exd-mapk' + P(p)); mk.value = k; ev(mk, 'input'); enter(mk); setVal(p + '.' + k, v[k]); });
        return;
      }
      if(c == null || typeof c !== 'object' || Array.isArray(c)) conv(p, 'b');
      Object.keys(v).forEach(function(k){
        if(p.split('.').length === 2 && k === 'card'){ setVal(p + '.card', v[k]); return; }
        ensure(p, k); fill(p + '.' + k, v[k]);
      });
      return;
    }
    if(typeof v === 'string' && c && typeof c === 'object' && Array.isArray(c) && v === 'all'){ conv(p, 'a'); return; }
    if(v === 'all' && c === 'all') return;
    if(v === true && cur(p) === true && !q('select' + P(p))) return;       // a fixed "true"
    if(typeof cur(p) === 'object' && cur(p) !== null){ conv(p, 'a'); }
    setVal(p, v);
  }
  window.__exBuild = function(target){
    n = 0; errs = [];
    var on = q('.exd-onb'); if(on) click(on);
    if(target.input){ var s = q('.exd-input'); s.value = target.input; ev(s, 'change'); }
    target.claims.forEach(function(c, i){
      if(i > 0) click(q('.exd-side .exd-cadd'));
      Object.keys(c).forEach(function(k){
        if(k === 'card'){ setVal('claims.' + i + '.card', c.card); return; }
        ensure('claims.' + i, k); fill('claims.' + i + '.' + k, c[k]);
      });
    });
    return {steps: n, errors: errs.slice(0, 30), nerr: errs.length};
  };
})();
"""


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    root = tmp_path_factory.mktemp("exed")
    (root / "off.html").write_text(page(None), "utf-8")
    (root / "on.html").write_text(page(SINK), "utf-8")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root)); h.log_message = lambda *a: None
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", 0), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def webkit():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:      # noqa: BLE001
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


def _open(webkit, url, phone=False, signed_in=True):
    ctx = webkit.new_context(viewport={"width": 390, "height": 844} if phone else {"width": 1440, "height": 900}, is_mobile=phone, has_touch=phone,
                             user_agent=UA if phone else None, device_scale_factor=2 if phone else 1)
    if signed_in:
        ctx.add_init_script(FAKE)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url); pg.wait_for_timeout(1800)
    return ctx, pg, errs


def test_every_part_is_made_by_hand_saved_and_folded(webkit, server):
    ctx, pg, errs = _open(webkit, server + "/off.html")
    pg.click("#alto-edit-pill .aep-manual"); pg.wait_for_timeout(500)
    pg.click("#alto-edit-exit .ee-exam"); pg.wait_for_timeout(300)
    assert pg.is_visible("#exd .exd-onb")                                  # off on this page: one button sets it up
    pg.add_script_tag(content=DRIVER)
    r = pg.evaluate("t => window.__exBuild(t)", SINK)
    assert r["nerr"] == 0, r
    assert pg.evaluate("window._altoExed.check()") == []
    assert exam_edit.canon(pg.evaluate("window._altoExed.model()")) == exam_edit.canon(SINK)
    pg.click("#exd .exd-save"); pg.wait_for_timeout(1200)
    assert "Saved" in pg.inner_text("#exd .exd-msg")
    op = pg.evaluate("window.__store.ops['ex|exam']")
    assert op["b"] == exam_edit.sig(None) and exam_edit.canon(op["v"]) == exam_edit.canon(SINK)
    pg.evaluate("window._altoManual.undo()")                                # one step of undo takes it back
    assert pg.evaluate("window._altoManual.ops()['ex|exam'].v") is None
    pg.evaluate("window._altoManual.redo()")
    assert errs == [], errs
    ctx.close()
    st = Store(payload(None))
    st.edits = {"v": 1, "ops": {"ex|exam": op}}
    rep = edits.fold(st, "u", "t1")
    assert rep["folded"] == 1 and st.doc["brief"]["exam"] == SINK


def test_an_existing_setup_opens_as_built_and_a_bad_one_is_not_saved(webkit, server):
    ctx, pg, errs = _open(webkit, server + "/on.html")
    pg.click("#alto-edit-pill .aep-manual"); pg.wait_for_timeout(500)
    pg.click("#alto-edit-exit .ee-exam"); pg.wait_for_timeout(300)
    assert exam_edit.canon(pg.evaluate("window._altoExed.model()")) == exam_edit.canon(SINK)
    assert [t.strip() for t in pg.locator("#exd .exd-side .exd-ct span").all_text_contents()] == ["Poke claim", "Slight"]
    pg.fill("#exd input[data-p='claims.0.card']", "")
    pg.click("#exd .exd-save"); pg.wait_for_timeout(300)
    assert "Not saved" in pg.inner_text("#exd .exd-msg") and pg.evaluate("!!document.querySelector('#exd input.exd-bad[data-p=\"claims.0.card\"]')")
    assert "ex|exam" not in pg.evaluate("window._altoManual.ops()")
    pg.fill("#exd input[data-p='claims.0.card']", "poke")
    pg.click("#exd .exd-ct[data-ci='1']")
    pg.select_option("#exd select.exd-addf[data-p='claims.1']", "short")
    pg.fill("#exd input[data-p='claims.1.short']", "Slight")
    pg.click("#exd .exd-save"); pg.wait_for_timeout(300)
    v = pg.evaluate("window._altoManual.ops()['ex|exam']")
    assert v["b"] == exam_edit.sig(SINK) and v["v"]["claims"][1]["short"] == "Slight"
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    assert not pg.is_visible("#exd")
    assert errs == [], errs
    ctx.close()


def test_the_star_offers_exam_mode_with_claude(webkit, server):
    ctx, pg, errs = _open(webkit, server + "/on.html")
    pg.evaluate("() => { window.__c = []; window._altoEditTimeline = () => window.__c.push('plain'); window._altoAskClaude = t => window.__c.push(t); }")
    pg.click("#alto-edit-pill .aep-claude"); pg.wait_for_timeout(200)
    assert pg.locator("#aed-exmenu.show button").count() == 2
    pg.click("#aed-exmenu button[data-m='exam']"); pg.wait_for_timeout(200)
    pg.click("#alto-edit-pill .aep-claude"); pg.wait_for_timeout(200)
    pg.click("#aed-exmenu button[data-m='all']"); pg.wait_for_timeout(200)
    c = pg.evaluate("window.__c")
    assert len(c) == 2 and "set_exam_mode" in c[0] and c[1] == "plain"
    pg.click("#alto-edit-pill .aep-manual"); pg.wait_for_timeout(500)    # and the editing bar's star, after saving what is pending
    pg.click("#alto-edit-exit .ee-claude"); pg.wait_for_timeout(200)
    pg.click("#aed-exmenu button[data-m='exam']"); pg.wait_for_timeout(400)
    assert len(pg.evaluate("window.__c")) == 3 and "set_exam_mode" in pg.evaluate("window.__c[2]")
    assert errs == [], errs
    ctx.close()


HINT = "(()=>{const h=document.getElementById('aed-exhint');return !!h&&getComputedStyle(h).display!=='none'&&h.getBoundingClientRect().width>0})()"


def test_the_notes_panel_says_where_exam_mode_is(webkit, server):
    ctx, pg, errs = _open(webkit, server + "/off.html")
    assert not pg.evaluate(HINT)
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(500)
    assert pg.evaluate(HINT)
    assert pg.evaluate("document.querySelector('#fw-seg + #aed-exhint, #notes-header + #aed-exhint') !== null")
    t = pg.text_content("#aed-exhint")
    assert "Exam" in t and "Exam Mode with Claude" in t
    pg.click("#aed-exhint .exh-go"); pg.wait_for_timeout(100)
    assert pg.evaluate("document.getElementById('alto-edit-pill').classList.contains('exh-pulse')")
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(400)
    assert not pg.evaluate(HINT)                                           # only while the panel is open
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(400)
    pg.click("#aed-exhint .exh-x"); pg.wait_for_timeout(100)
    assert not pg.evaluate(HINT)
    pg.reload(); pg.wait_for_timeout(1800)
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(500)
    assert not pg.evaluate(HINT)                                           # hidden for good once the owner says so
    assert errs == [], errs
    ctx.close()
    ctx, pg, errs = _open(webkit, server + "/off.html", signed_in=False)    # someone who cannot edit: no hint
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(500)
    assert not pg.evaluate(HINT)
    ctx.close()


def test_a_phone_has_it_too(webkit, server):
    ctx, pg, errs = _open(webkit, server + "/on.html", phone=True)
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(600)
    assert pg.evaluate(HINT) and "Edit this page" in pg.text_content("#aed-exhint")
    pg.evaluate("window.toggleNotes()"); pg.wait_for_timeout(400)
    pg.evaluate("showDetail('node', 'poke');0"); pg.wait_for_timeout(900)
    pill = pg.locator(".alto-edit-pill.in-page .aep-manual")
    pill.scroll_into_view_if_needed(); pill.click(); pg.wait_for_timeout(600)
    assert pg.is_visible("#alto-edit-exit .ee-exam")
    tap = pg.evaluate("""(()=>{const e=document.querySelector('#alto-edit-exit .ee-exam'), d=document.querySelector('#alto-edit-exit .ee-done'), s=getComputedStyle(e,'::before');
      return [e.getBoundingClientRect().height, d.getBoundingClientRect().height, s.content, parseFloat(s.top), parseFloat(s.bottom)]})()""")
    assert tap[0] == tap[1] and tap[2] != "none" and tap[0] - tap[3] - tap[4] >= 44      # drawn like its neighbours, tapped as 44pt (B-1116-1925)
    pg.click("#alto-edit-exit .ee-exam"); pg.wait_for_timeout(400)
    r = pg.evaluate("(()=>{const r=document.querySelector('#exd .exd-box').getBoundingClientRect();return [r.left,r.width,innerWidth,document.documentElement.scrollWidth]})()")
    assert r[0] == 0 and r[1] == r[2] and r[3] <= r[2]
    assert pg.is_visible("#exd .exd-csel") and not pg.is_visible("#exd .exd-side")
    pg.select_option("#exd .exd-csel", "1"); pg.wait_for_timeout(100)
    assert pg.input_value("#exd input[data-p='claims.1.card']") == "slight"
    assert errs == [], errs
    ctx.close()
