"""Bulleted notes on a detail page (a case's Holding written as <ul><li>) read
like the paragraphs around them: same family and size, a little air between
points, on desktop, phone and in the Holographic look (Luke 2026-12-01: "why
are cases a wall of text instead of bullet points?")."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = (ROOT / "alto" / "engine" / "timeline_template.html").read_text()


def test_both_template_copies_match():
    assert (ROOT / "engine" / "timeline_template.html").read_text() == TPL


def test_section_lists_take_the_paragraph_size_everywhere():
    assert ".detail-section > :is(ul,ol){font-size:17px;" in TPL
    assert "html:not(.mobile) #detail-content .detail-section > :is(ul,ol){ font-size:17.5px;" in TPL
    assert "html.mobile #detail-content .detail-section > :is(ul,ol) { font-size: 15px;" in TPL
    # points are spaced, not run together
    assert re.search(r"\.detail-section > :is\(ul,ol\) > li\{margin:0 0 \.5em;", TPL)


def test_holo_lists_match_holo_paragraphs():
    holo = (ROOT / "alto" / "build" / "holo.py").read_text()
    assert "#detail-page .detail-section > :is(ul,ol):not(#_):not(#__){font-size:19px;" in holo


def test_the_sanitizer_keeps_lists_in_section_text():
    from alto.build import sanitize
    src = (ROOT / "alto" / "build" / "sanitize.py").read_text()
    assert '"ul", "ol", "li"' in src
    assert sanitize is not None


def test_nested_points_sit_under_their_lead_point():
    assert ".detail-section li > :is(ul,ol){margin:.35em 0 0;padding-left:1.25em;" in TPL
    assert ".detail-section li > ul > li{list-style-type:circle;}" in TPL
