"""Ink-saver print writes a card's considerations (its entities) out as text (Luke 2026-12-08, later: no key; "i would want
considerations written out in text instead of symbol, with the key giving the summary of the consideration"). Per page: brief.ink_considerations
(set_chip_summaries(ink_considerations=true)); off, the print block is byte-identical. WebKit; a made-up board (outline + horizontal timeline)."""
import copy, json, sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import lanes_print_fixture as lf  # noqa: E402
from alto.build.builder import build_timeline, load_brief  # noqa: E402
from alto.build.print_views import PRINT_CSS, PRINT_JS, print_views  # noqa: E402

try:
    from playwright import sync_api as pw
    import phone_matrix as pm
    pm._playwright()
except Exception:
    pw = None

ROOT = Path(__file__).resolve().parent.parent
ROLES = {"Timely": "A deadline decides it.", "Consent": "A party agreed to the court's power.", "Unused": "On no card: not in the key."}


def _board(d, on=True):
    b = d["brief"]
    b["entities"] = [{"id": "c%d" % i, "name": k, "role": v} for i, (k, v) in enumerate(ROLES.items())]
    if on:
        b["ink_considerations"] = True
    for n in d["nodes"]:
        n["entity_ids"] = []
    d["nodes"][0]["entity_ids"] = ["c0", "c1"]
    d["nodes"][1]["entity_ids"] = ["c1"]
    return d


def _outline(on=True):
    return _board(json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8")), on)


def _lanes(on=True):
    return _board(lf.brief(), on)


def test_off_the_print_block_is_byte_identical():
    for mk in (_outline, _lanes):
        b_off, _, _ = load_brief(copy.deepcopy(mk(on=False)))
        b_on, _, _ = load_brief(copy.deepcopy(mk(on=True)))
        off = print_views(b_off)
        assert "@@INKCONS" not in off and "_ALTO_INKCONS" not in off and "consOn" not in off and "alto-ink-cons-css" not in off
        assert off == print_views(None) == PRINT_CSS + PRINT_JS.replace("      @@INKSUM@@\n", "").replace("      @@INKCONS0@@\n", "").replace(
            "      @@INKCONS1@@\n", "").replace("      @@INKCONS2@@\n", "").replace("    @@INKCONS3@@\n", "").replace("    @@INKCK@@\n", "") + "\n"
        on = print_views(b_on)
        assert "@@INKCONS" not in on and "window._ALTO_INKCONS=" in on and "alto-ink-cons-css" in on


def test_the_flag_must_be_a_boolean():
    from alto.build.brief import BriefError, validate_brief
    d = _outline(); d["brief"]["ink_considerations"] = "yes"
    with pytest.raises(BriefError):
        validate_brief(load_brief(d)[0])


@pytest.fixture(scope="module")
def pages():
    if pw is None:
        pytest.skip("no Playwright")
    boards = {"outline": _outline(), "lanes": _lanes(), "lanes_off": _lanes(on=False)}
    s = pm.serve({k: build_timeline(*load_brief(copy.deepcopy(v)))[0] for k, v in boards.items()}, {}, {})
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        out = {}
        for k in boards:
            pg = ctx.new_page()
            pg.goto(f"http://127.0.0.1:{s.server_address[1]}/{k}.html", wait_until="load")
            pg.wait_for_timeout(3000)
            out[k] = pg
        yield out
        b.close()
    s.shutdown()


def _stage(pg):
    pg.evaluate("window._altoInkUnstage()")
    pg.emulate_media(media="screen")
    assert pg.evaluate("window._altoInkStage()") is True
    pg.evaluate("document.documentElement.classList.add('printing','print-ink')")
    pg.emulate_media(media="print")
    return pg.evaluate("""() => { const cs = [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup):not(.ink-key):not(.ink-unit)')];
      return {cons: cs.map(c => [...c.querySelectorAll('.ink-cons .ink-cn')].map(e => e.textContent)).filter(a => a.length),
              line: (cs.map(c => c.querySelector('.ink-cons')).filter(Boolean)[0] || {}).textContent,
              inTitle: cs.filter(c => c.querySelector('.node-title .ink-cons')).length, inRun: cs.filter(c => c.querySelector('.ink-cons.ink-rn')).length,
              glyphs: document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup) .csym-btn').length,
              head: [...document.querySelectorAll('#alto-ink-host .ink-unit:not(.ink-dup) .node-title')].map(e => e.textContent).pop(),
              key: [...document.querySelectorAll('#alto-ink-host .ink-key:not(.ink-dup)')].map(e => e.textContent),
              keyLast: (() => { const a = [...document.querySelectorAll('#alto-ink-host .ink-card:not(.ink-dup)')]; return !!a.length && a[a.length - 1].classList.contains('ink-key'); })(),
              sheets: window._altoInkLast.sheets, short: window._altoInkLast.short}; }""")


@pytest.mark.parametrize("fmt", ["outline", "lanes"])
def test_considerations_are_written_out_with_no_key(pages, fmt):
    r = _stage(pages[fmt])
    assert r["cons"] == [["Timely", "Consent"], ["Consent"]], r      # each card's own, in its order, as text; no glyph left
    assert r["line"].replace(" ", " ") == "Timely · Consent", r
    assert r["glyphs"] == 0, r
    assert r["inTitle"] + r["inRun"] == (2 if fmt == "lanes" else 0), r   # compact sheets: with the subchips (or the summary's end, else the title); an outline: a line under the card
    assert r["head"] != "Considerations", r
    assert r["key"] == [] and not r["short"], r                                   # no key (Luke 2026-12-08: "just keep them in the nodes")


def test_off_no_text_and_no_key(pages):
    r = _stage(pages["lanes_off"])
    assert r["cons"] == [] and r["key"] == [] and r["head"] != "Considerations", r


def test_short_print_names_come_from_the_brief():
    from alto.build import ink_considerations as ic
    from types import SimpleNamespace as N
    b = N(ink_considerations=True, ink_names={"Minimum Contacts / Purposeful Availment": "Min. Contacts"},
          entities=[N(name="Minimum Contacts / Purposeful Availment", role=""), N(name="Timely", role="")])
    assert ic.table(b) == {"Minimum Contacts / Purposeful Availment": "Min. Contacts", "Timely": "Timely"}
    assert ic.table(N(ink_considerations=False, entities=b.entities)) == {}
