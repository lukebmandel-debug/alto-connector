"""A unit's own number (Act.number, alto/build/unit_no.py; Luke, 2026-12-04: "have the number/numeral label follow the
book section we are in, even if not concurrent").

Units stay in their placed order; a unit with a number shows it instead of place + 1 everywhere (band numeral, card
path numbers, minimap / unit jump, search, print, Exam panel, the tools) and a typed number parses back to it. Numbers
are unique; a unit without one keeps place + 1 and a clash is refused. A page that sets none is built byte for byte as
before. The browser part runs in WebKit (Luke uses Safari), one process."""
import copy
import http.server
import json
import re
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto.build import palace_assets, unit_no                              # noqa: E402
from alto.build.brief import BriefError, settle_unit_numbers, unit_nos, validate_brief   # noqa: E402
from alto.build.builder import build_timeline, card_numbers, load_brief   # noqa: E402
from alto.build.numbering import num_js, NUM_JS, parse_num, path_numbers   # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

BOOK = [1, 2, 3, 4, 6, 8, 9]


def _sample(name):
    return json.loads((ROOT / "samples" / f"{name}_brief.json").read_text(encoding="utf-8"))


def _seven(numbers=BOOK, **brief):
    """The sample outline with two more units (seven), numbered `numbers` (None: by place)."""
    d = _sample("outline")
    b = d["brief"]
    b["acts"] += [{"label": "UNIT SIX — IMPOSSIBILITY", "color": "#0ea5e9"},
                  {"label": "UNIT SEVEN — THIRD PARTIES", "color": "#d946ef"}]
    d["nodes"] += [{"id": "impossibility", "act": 5, "tag": "Impossibility", "title": "Impossibility",
                    "desc": "Performance excused when it becomes objectively impossible."},
                   {"id": "commercial-impracticability", "act": 5, "tag": "Impossibility", "title": "Impracticability",
                    "desc": "An unforeseen event makes performance far more costly.", "parent": "impossibility"},
                   {"id": "third-parties", "act": 6, "tag": "Third parties", "title": "Third Parties",
                    "desc": "Who besides the parties may enforce the contract."},
                   {"id": "assignment", "act": 6, "tag": "Third parties", "title": "Assignment",
                    "desc": "A party's rights pass to another.", "parent": "third-parties"}]
    for i, n in enumerate(numbers or []):
        b["acts"][i]["number"] = n
    b.update(brief)
    return d


def _build(d):
    return build_timeline(*load_brief(copy.deepcopy(d)))[0]


# ── the brief ───────────────────────────────────────────────────────────────

def test_numbers_may_skip_and_run_out_of_order():
    b = load_brief(_seven())[0]
    validate_brief(b)
    assert unit_nos(b) == BOOK
    validate_brief(load_brief(_seven([9, 2, 0, 4, 6, 8, 1]))[0])
    assert unit_nos(load_brief(_seven(None))[0]) is None
    assert unit_nos(load_brief(_seven([1, 2, 3]))[0]) is None        # the same as their places: nothing to do


@pytest.mark.parametrize("nums, why", [
    ([1, 2, 3, 4, 6, 6, 9], "used twice"),
    ([1, 2, 7], "would be 7 by its place"),          # unit 6 (index 6) has no number, so it is 7: taken
    ([1, 2, -1], "whole number"),
    ([1, 2, 2.5], "whole number"),
    ([1, 2, True], "whole number"),
    ([1, 2, "3"], "whole number"),
])
def test_bad_numbers_are_refused_with_a_reason(nums, why):
    with pytest.raises(BriefError, match=why):
        validate_brief(load_brief(_seven(nums))[0])


def test_edit_mode_units_keep_the_number_the_page_showed():
    acts = [{"label": "A", "number": 2}, {"label": "B"}, {"label": "C"}]
    assert settle_unit_numbers(acts) and acts[1]["number"] == 3 and acts[2]["number"] == 4
    plain = [{"label": "A"}, {"label": "B"}]
    assert not settle_unit_numbers(plain) and "number" not in plain[1]


# ── the numbers ─────────────────────────────────────────────────────────────

def test_path_numbers_take_the_units_number():
    seqs, kids = [["a"], ["b", "b1", "b11"]], {"b": ["b1"], "b1": ["b11"]}
    parent = {"b1": "b", "b11": "b1"}
    assert path_numbers(seqs, kids, parent) == {"a": "1", "b": "2", "b1": "2.a", "b11": "2.a.1"}
    assert path_numbers(seqs, kids, parent, [15, 21]) == {"a": "15", "b": "21", "b1": "21.a", "b11": "21.a.1"}
    assert parse_num("21.b.1.1") == (21, [1, 0, 0]) and parse_num("0.a") == (0, [0])
    assert num_js(None) == NUM_JS and "_altoUnitNo" in num_js([1, 3])


def test_the_page_and_the_tools_carry_the_numbers():
    d = _seven()
    html = _build(d)
    pm = re.search(r"const PHASE_META = \[[\s\S]*?\n\];", html).group(0)
    assert re.findall(r"numeral:'([^']*)'", pm) == ["I", "II", "III", "IV", "VI", "VIII", "IX"]
    assert re.findall(r", no:(\d+)\}", pm) == [str(n) for n in BOOK]
    out = json.loads(re.search(r"window\._ALTO_OUTLINE=\{num:(\{[^}]*\})", html).group(1))
    assert out["impossibility"] == "8" and out["commercial-impracticability"] == "8.a" and out["assignment"] == "9.a"
    assert out["formation"] == "1"
    assert '<script id="alto-uno">' in html and "window._altoUnitNo(a)" in html
    b, nodes, _ = load_brief(copy.deepcopy(d))
    assert card_numbers(b, nodes)["third-parties"] == "9"
    # a timeline numbers its cards unit.place: the engine's line is rewritten for this page only
    t = _sample("contracts")
    t["brief"]["acts"][0]["number"], t["brief"]["acts"][1]["number"] = 21, 3
    th = _build(t)
    assert "${window._altoUnitNo(actIdx)}.${seqIdx+1}" in th and "numeral:'XXI'" in th
    b, nodes, _ = load_brief(copy.deepcopy(t))
    assert sorted({v.split(".")[0] for v in card_numbers(b, nodes).values()}) == ["21", "3"]


def test_the_exam_panel_numbers_by_the_unit():
    from alto.build import exam_mode
    from alto.build.numbering import outline_numbers
    b, nodes, _ = load_brief(_seven())
    assert outline_numbers(nodes, len(b.acts), unit_nos(b))[0]["assignment"] == "9.a"
    assert "outline_numbers(nodes, len(brief.acts), unit_nos(brief))" in Path(exam_mode.__file__).read_text()


def test_every_patch_still_finds_its_line():
    """Each place unit_no.PATCHES rewrites is in a page that has it (a renamed line would silently stop numbering)."""
    import test_world_palace as _wld
    pages = [_build(_sample("contracts")), _build(_sample("outline")), _build(_sample("lanes"))]
    b = {"title": "City", "timeline_id": "cityx", "mode": "palace", "columns": 5, "node_noun": "Concept",
         "period_noun": "Unit", "acts": [{"label": "A", "color": "#5b6cff"}, {"label": "B", "color": "#9b5de5"}]}
    pages.append(build_timeline(*load_brief({"brief": b, "nodes": json.loads(json.dumps(_wld.NODES))}))[0])
    for old, new in unit_no.PATCHES:
        assert any(old in h for h in pages), old


@pytest.mark.parametrize("name", ["contracts", "outline", "lanes", "lanes_v2"])
def test_a_page_with_no_numbers_is_built_exactly_as_before(name):
    d = _sample(name)
    plain = _build(d)
    assert "alto-uno" not in plain and "_altoUnitNo" not in plain
    assert ", no:" not in re.search(r"const PHASE_META = \[[\s\S]*?\n\];", plain).group(0)
    for i, a in enumerate(d["brief"]["acts"]):
        a["number"] = i + 1                      # numbers that are their places change nothing
    assert _build(d) == plain


def test_set_units_sets_clears_and_refuses(tmp_path):
    from alto import mcp_server as srv
    from alto.store.local import LocalStore
    srv.set_store(LocalStore(tmp_path))
    try:
        d = _seven(None)
        pid = srv.create_project("Law School", "1L year", "studying")["project_id"]
        tid = srv.create_timeline(pid, d["brief"])["timeline_id"]
        srv.record_materials_consent(tid, [{"id": "n1", "name": "notes 1", "kind": "notes"}], True)
        srv.set_entities(tid, d["brief"].get("entities") or [])
        assert "error" not in srv.add_nodes(tid, d["nodes"])
        r = srv.set_units(tid, update=[{"act": 4, "number": 6}, {"act": 5, "number": 8}, {"act": 6, "number": 9}])
        assert r["ok"] and [u.get("number") for u in r["units"]] == [None, None, None, None, 6, 8, 9], r
        bad = srv.set_units(tid, update=[{"act": 0, "number": 8}])
        assert bad["error"] == "invalid_units" and "used twice" in bad["message"]
        bad = srv.set_units(tid, update=[{"act": 6, "number": 3}])
        assert bad["error"] == "invalid_units" and "by its place" in bad["message"]
        r = srv.set_units(tid, add=[{"label": "UNIT EIGHT — REMEDIES", "number": 12}])
        assert r["ok"] and r["units"][-1]["number"] == 12
        r = srv.set_units(tid, update=[{"act": 6, "number": None}])
        assert r["ok"] and "number" not in r["units"][6]
        assert "number" not in srv._timeline_or_error(tid)[0]["brief"]["acts"][6]
    finally:
        srv.set_store(None)


# ── in a browser (WebKit) ───────────────────────────────────────────────────

PAGES = {}


@pytest.fixture(scope="module")
def site():
    if pw is None:
        pytest.skip("Playwright is not installed")
    PAGES.update({"book": _build(_seven()), "book-roman": _build(_seven(unit_numbers="roman", unit_numbers_at=1)),
                  "book-plain": _build(_seven(unit_numbers="numbers", unit_numbers_at=1))})

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            path = self.path.split("?")[0]
            name = path.strip("/").removesuffix(".html")
            hit = (("text/html", PAGES[name]) if path.endswith(".html") and name in PAGES
                   else ("text/javascript", "") if path == "/alto-cloud.js" else palace_assets.find(path))
            body = hit[1] if hit else "no"
            body = body if isinstance(body, bytes) else body.encode("utf-8")
            self.send_response(200 if hit else 404)
            self.send_header("Content-Type", hit[0] if hit else "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture(scope="module")
def browser():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


def _open(browser, site, name, phone=False):
    ctx = browser.new_context(viewport={"width": 390, "height": 844} if phone else {"width": 1440, "height": 900},
                              has_touch=phone, is_mobile=phone, device_scale_factor=2 if phone else 1)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{site}/{name}.html")
    pg.wait_for_timeout(2200)
    return pg, ctx, [e for e in errors if "ResizeObserver" not in e]


@pytest.mark.parametrize("name, want", [("book", ["I", "II", "III", "IV", "VI", "VIII", "IX"]),
                                        ("book-roman", ["I", "II", "III", "IV", "VI", "VIII", "IX"]),
                                        ("book-plain", ["1", "2", "3", "4", "6", "8", "9"])])
def test_the_page_shows_the_units_numbers(browser, site, name, want):
    pg, ctx, errors = _open(browser, site, name)
    r = pg.evaluate("""() => ({
      numerals: [...document.querySelectorAll('.phase-numeral')].map(e => e.textContent),
      order: NODE_ORDER_MAP["commercial-impracticability"], card: (document.querySelector('#node-commercial-impracticability .node-order') || {}).textContent,
      u: [0, 1, 2, 3, 4, 5, 6].map(a => window._altoUnitNo(a)), w: window._altoU(5), no: window._altoUnitNo(6),
      parse: window._altoParseNum('8.a'),
      live: JSON.stringify(window._altoPathNums(ACT_SEQS, window._ALTO_OUTLINE.kids, window._ALTO_OUTLINE.parent)) === JSON.stringify(window._ALTO_OUTLINE.num)})""")
    assert sorted(r["numerals"]) == sorted(want)          # (the bands are in the page bottom-up)
    assert r["order"] == "8.a" and r["card"] == "8.a"
    assert r["u"] == BOOK and r["no"] == 9 and r["w"] == ("VI" if name == "book-roman" else "6")
    assert r["parse"] == {"unit": 8, "idx": [0]}
    assert r["live"]                                     # edit mode's live renumber agrees with the build
    assert not errors, errors
    ctx.close()


def test_the_phone_shows_the_units_numbers(browser, site):
    pg, ctx, errors = _open(browser, site, "book-plain", phone=True)
    r = pg.evaluate("() => ({order: NODE_ORDER_MAP['assignment'], u: window._altoU(7, 'roman')})")
    assert r == {"order": "9.a", "u": "9"}               # the page's choice (plain) wins over the default
    assert not errors, errors
    ctx.close()
