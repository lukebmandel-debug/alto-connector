"""Ink-saver titles and unit headings, short on paper (Luke 2026-12-08). Screen and stored text are untouched."""
import json, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from alto.build.builder import build_timeline, load_brief  # noqa: E402
try:
    from playwright import sync_api as pw
except Exception:
    pw = None

CASES = [
    ("Before Suit: The Arbitration Clause", True, "Before Suit: Arbitration Clause"),
    ("Choosing the Court & Filing the Complaint", True, "Choosing Court & Filing Complaint"),
    ("Federal Rule vs. State Law: Direct Conflict or Silence", False, "Fed. R. vs. State Law: Direct Conflict or Silence"),
    ("Alternative & Inconsistent Pleading; Separate Counts", False, "Alt. & Inconsistent Pleading; Separate Counts"),
    ("No Asset Freeze Without State Law (Grupo Mexicano)", False, "No Asset Freeze w/o State Law (Grupo Mexicano)"),
    ("Judgment as a Matter of Law (Rule 50(a))", True, "JMOL (R. 50(a))"),
    ("Renewed Judgment as a Matter of Law", False, "Renewed JMOL"),
    ("More Definite Statement & Motion to Strike (12(e), 12(f))", False, "More Definite Stmt. & Motion to Strike (12(e), 12(f))"),
    ("Timeliness, Jurisdiction & the Government's Right", False, "Timeliness, Jurisdiction & the Gov.'s Right"),
    ("Real Party in Interest, Capacity & Standing (Rule 17)", False, "Real Party in Interest, Capacity & Standing (R. 17)"),
    ("Federal Rules vs. State Law (Hanna & the Rules Enabling Act)", False, "Fed. R. vs. State Law (Hanna & the Rules Enabling Act)"),
    ("Federal-to-State Preclusion (Semtek)", False, "Fed.-to-State Preclusion (Semtek)"),
    ("Choosing the Court", False, "Choosing the Court"),                       # a card title keeps its articles
]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    if pw is None:
        pytest.skip("no Playwright")
    html, _ = build_timeline(*load_brief(json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))))
    f = tmp_path_factory.mktemp("titles") / "page.html"
    f.write_text(html, encoding="utf-8")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        pg = b.new_page()
        pg.goto(f.as_uri())
        pg.wait_for_timeout(800)
        yield pg
        b.close()


@pytest.mark.parametrize("src,unit,want", CASES)
def test_titles_are_short_on_paper(page, src, unit, want):
    assert page.evaluate("([t, u]) => window._altoInkTitle(t, u)", [src, unit]) == want
