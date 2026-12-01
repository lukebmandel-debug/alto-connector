"""The homepage and Reports pages say "New", not "New timeline" (Luke 2026-11-12). Non-browser: what the two templates carry."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = (ROOT / "alto" / "engine" / "home_template.html").read_text(encoding="utf-8")
REPORTS = (ROOT / "alto" / "engine" / "reports_template.html").read_text(encoding="utf-8")


def test_no_new_timeline_anywhere():
    for t in (HOME, REPORTS):
        assert "New timeline" not in t and "NEW TIMELINE" not in t and "newTimelineTile" not in t


def test_the_tile_label_is_exactly_new():
    assert '<span class="nt-label">New</span>' in HOME and "function newTile(" in HOME


def test_the_new_dialog_heads_are_new_and_new_project():
    assert 'id="nt-head">New<' in HOME
    assert "projectName ? 'New' : 'New project'" in HOME
    assert "Name it." in HOME and "Name the timeline." not in HOME


def test_the_info_panel_names_no_timelines():
    assert "timelines and outlines" not in HOME and "opens a timeline" not in HOME
    assert "(<em>&#65291; New</em> or <em>Start new project</em>)" in HOME


def test_menus_and_fallbacks_drop_the_noun():
    for s in ("Rename timeline", "Delete timeline", "Untitled timeline", "Shared timeline", "Timeline name"):
        assert s not in HOME and s not in REPORTS
    assert "btn('Rename…'" in HOME and "btn('Delete…'" in HOME and "thisOne(pg.fmt)" in HOME
    assert "const FMT_NOUN" in HOME and "memory atlas" in HOME


def test_the_timeline_format_name_stays():
    assert '"timeline":["Timeline"' in HOME and '"lanes":["Timeline · Horizontal"' in HOME


# ── the Board's four settled strings (12 Nov) ──
TIMELINE = (ROOT / "alto" / "engine" / "timeline_template.html").read_text(encoding="utf-8")
PRINT_VIEWS = (ROOT / "alto" / "build" / "print_views.py").read_text(encoding="utf-8")
PAGES = (ROOT / "alto" / "build" / "pages.py").read_text(encoding="utf-8")


def test_every_format_has_the_same_two_picture_options():
    """Luke 2026-11-30: one Ink-saver and one Picture for every format, not one named for each."""
    assert "printInkLabel" not in HOME and "['ink', 'Ink-saver'," in HOME and "['pic', 'Picture'," in HOME
    assert "Timeline picture" not in HOME
    assert "INKNAME" not in PRINT_VIEWS and "ink.textContent !== 'Ink-saver'" in PRINT_VIEWS


def test_unknown_search_kind_shows_no_word():
    assert "kind:'', fmt:'generic'" in PAGES and "kind:'Timeline'" not in PAGES
    assert "if(k === 'generic') return GENERIC_SYM;" in HOME


def test_save_to_account_button_names_the_format():
    assert 'data-save="timeline">Timeline</button>' not in TIMELINE
    assert "btn(_pageFmtName(), 'data-save', 'timeline')" in TIMELINE


def test_lanes_reads_horizontal_wherever_users_see_it():
    from alto import entitlements
    assert entitlements.LABELS["lanes"] == "Horizontal"
    assert "['lanes', 'Horizontal', '']" in HOME and "Horizontal timeline" not in HOME


def test_the_blueprint_tile_and_guide_do_not_promise_a_walk():
    """The first-person walk is switched off (Luke L-1101-222655, Art 4700-a): the tile, the hand-off line and the guide say so."""
    guide = (ROOT / "alto" / "interview_guide.md").read_text(encoding="utf-8")
    assert "a blueprint then a walk" not in HOME and "a blueprint, then a walk through its rooms" not in HOME
    assert "a blueprint plus a walk through its rooms" not in HOME
    assert "Your outline inside one real building, floor by floor." in HOME      # the Blueprint picture tile (14 Nov): no walk promised
    assert "walk through?" not in guide and "which building do you want your" in guide
