"""Build orchestrator: Brief + nodes + connections → verified timeline HTML."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .brief import Brief, Node, Act, Axis, AxisValue, Entity, FilterSpec, \
    FilterValue, Relation, Section, validate_brief, validate_nodes, solar_style, migrate_brief, building_view, world_view
from .blocks import timeline_blocks, connections_block, ID_PATTERNS
from . import exam_mode
from . import exam_edit
from . import backgrounds, chip_bar, chip_card, chip_ink, chip_labels, chip_summaries, clear_top, unit_keys, unit_numbers, focus_branch, focus_holes, format_symbols, hover_lines, select_guard, title_tab
JUMP_WITHOUT_REASON = 3   # places a line may skip before it needs a stated reason
from .emit import emit
from .engine_patches import apply_patches
from .layout import assign_columns, resolve, mobile_grid, sized_placement, \
    outline_order_and_columns, outline_spokes, outline_tree, outline_plan, \
    placement_check, outline_has_categories, line_crossings, run_plan, TREE
from .brief import COL_SETS
from .estimate import card_height
from .sanitize import sanitize_brief, sanitize_connections, js_json
from ..engine import template as engine_template
from .verify import verify_data, verify_output, verify_scripts, VerifyError


def load_brief(d: dict) -> tuple[Brief, list[Node], list]:
    """Parse the JSON build-brief bundle {brief, nodes, connections}."""
    # (a brief stored by an older version reads as this one: brief.migrate_brief)
    bd, _aside = migrate_brief(dict(d.get("brief") or {}))
    bd["acts"] = [Act(**a) for a in bd.get("acts", [])]
    bd["entities"] = [
        Entity(**{**e, "sections": [Section(**s) for s in e.get("sections", [])]})
        for e in bd.get("entities", [])]
    bd["axes"] = [
        Axis(label=ax["label"], singular=ax["singular"],
             hide_nav=bool(ax.get("hide_nav", False)),
             filter=ax.get("filter"), sources=list(ax.get("sources") or []),
             cite_link=dict(ax.get("cite_link") or {}),
             nav_label=ax.get("nav_label") or "",
             index_blurb=list(ax.get("index_blurb") or []),
             index_sections=[Section(**s) for s in ax.get("index_sections") or []],
             values=[AxisValue(**{**v, "sections": [Section(**s) for s in v.get("sections", [])]})
                     for v in ax.get("values", [])])
        for ax in bd.get("axes", [])]
    bd["relations"] = [Relation(**r) for r in bd.get("relations", [])]
    bd["filters"] = [
        FilterSpec(**{**f, "values": [FilterValue(**v)
                                      for v in f.get("values", [])]})
        for f in bd.get("filters", [])]
    brief = Brief(**bd)
    # Files the owner linked from the page are sources like any other (one
    # already in the map keeps its own entry).
    have = {d.get("id") for d in brief.source_docs if isinstance(d, dict)}
    extra = [{"id": f["id"], "name": f.get("name") or f["id"], "url": "",
              "local": f.get("local") or ""}
             for f in brief.linked_files or []
             if isinstance(f, dict) and f.get("id") and f["id"] not in have and f.get("kind") != "drive"]
    # (a Drive chip, drive_common, is NOT added here: it is a reference, never a source Alto or Claude can read; sanitize.source_map draws it from linked_files)
    if extra:
        brief.source_docs = list(brief.source_docs) + extra
    nodes = [
        Node(**{**n, "sections": [Section(**s) for s in n.get("sections", [])]})
        for n in d.get("nodes", [])]
    connections = d.get("connections", [])
    return brief, nodes, connections


def consent_source_docs(doc: dict) -> list:
    """The consent manifest's entries that carry an id: the source map node
    and sub-chip `sources` point into (ALTO-011), and the local copies
    detail_extras.local_sources opens. Every path that builds a stored
    timeline fills Brief.source_docs from here — the publish rebuild once
    did not, and shipped every private page without its source links."""
    out = []
    for s in (doc.get("consent") or {}).get("sources") or []:
        if isinstance(s, dict) and s.get("id"):
            out.append({"id": s["id"], "name": s.get("name") or s["id"],
                        "url": s.get("url") or "", "local": s.get("local") or ""})
    return out


def stored_brief(doc: dict) -> dict:
    """A stored timeline's brief as the build must see it: with the source
    map filled in from the consent manifest unless the brief carries one."""
    brief = dict(doc["brief"])
    if not brief.get("source_docs"):
        brief["source_docs"] = consent_source_docs(doc)
    return brief


def place(brief: Brief, nodes: list[Node]) -> None:
    """Order and column-assign nodes for the brief's mode. Idempotent."""
    if brief.mode == "outline":
        outline_order_and_columns(nodes, brief.columns, brief.placement)
    else:
        assign_columns(nodes, brief.columns)


def card_numbers(brief: Brief, nodes: list[Node]) -> dict:
    """id → the number the page shows on each card, in its arabic path form
    ("8.g", "2.e.6.2-1c"; a timeline's "3.4", a Memory Palace's "3.4-2") —
    the same code the build uses, on the same placed order. Mutates `nodes`
    (ordering, columns) as a build would, so pass a fresh load."""
    from .numbering import outline_numbers
    if brief.mode == "palace" and not (building_view(brief) or world_view(brief)):
        from .palace import apply_towers
        apply_towers(brief, nodes)
    place(brief, nodes)
    seqs: list = [[] for _ in brief.acts]
    for n in nodes:
        if 0 <= n.act < len(seqs):
            seqs[n.act].append(n.id)
    from .brief import unit_nos
    nos = unit_nos(brief) or list(range(1, len(seqs) + 1))
    num = {i: f"{nos[a]}.{k + 1}" for a, ids in enumerate(seqs) for k, i in enumerate(ids)}
    if brief.mode == "outline":
        num.update(outline_numbers(nodes, len(brief.acts), unit_nos(brief))[0])
    elif brief.mode == "lanes" and getattr(brief, "nest_numbers", False):
        from .stages import nest_numbers
        num.update(nest_numbers(brief, nodes))
    elif brief.mode == "palace":
        from .palace import structure, numbers
        units, floors, _of = structure(brief, nodes)
        fn = None
        if not (building_view(brief) or world_view(brief)):
            from .palace_towers import tower_data
            fn = tower_data(brief, units, floors)[1]
        num.update(numbers(units, floors, fn, unit_nos(brief)))
    return num


def run_layout(brief: Brief, nodes: list[Node], connections: list = None):
    """Column assignment + desktop arrangement + mobile grid. Returns layout
    info; report["layout"] says which arrangement the desktop map uses.

    An outline can be a tree or flow (brief.layout). "auto" takes the tree
    when the outline has real categories to show and the tree's lines cross
    no more often than flow's, or when the author has placed cards (only a
    tree can honour that); the counts are in report["line_crossings"].
    `col` drives the mobile grid either way."""
    place(brief, nodes)
    flow_parent = ({n.id: n.parent for n in nodes if n.parent}
                   if brief.mode == "outline" else None)
    positions, heights, world_h, report = resolve(nodes, brief.columns,
                                                  len(brief.acts), flow_parent)
    report["layout"] = "flow"
    if solar_style(brief):
        # System (an outline laid out 'solar'): every root a solar
        # system (solar.py), one plan drawn in two looks — the Star chart and
        # System. Only ever by the author's choice: "auto" never lands
        # here. Its centres go through the tree's own plan runner, so the page
        # sees ordinary positions.
        from .solar import solar_plan, solar_tree_plan, solar_heights, solar_summary
        sp = solar_plan(brief, nodes)
        heights = solar_heights(sp)
        positions, _sx, _ = run_plan(solar_tree_plan(sp, nodes), nodes, heights)
        world_h = sp["world"]["h"]
        report = {"world_height": world_h, "moved_on_recheck": [], "per_column": {},
                  "layout": "solar", "solar": solar_summary(sp)}
        report["solar"]["look"] = brief.hub_look
        if sp["warnings"]:
            report["solar"]["warnings"] = sp["warnings"]
        mgrid, mobile_h = mobile_grid(nodes, brief.columns)
        return positions, heights, world_h, mgrid, mobile_h, report
    if brief.mode == "outline" and brief.layout != "flow":
        plan = outline_plan(nodes, len(brief.acts), sized_placement(brief),
                            brief.tree_lines, brief.outcomes, False)   # (Extend never re-flows an outline: blocks.py)
        th = {n.id: max(card_height(n.desc, n.title, plan["w"].get(n.id, TREE["CARD_W"])),
                        (brief.card_size.get(n.id) or {}).get("h") or 0)
              for n in nodes}
        ty, tx, tworld = outline_tree(nodes, len(brief.acts), th, plan=plan)
        edges = [(c[0], c[1]) for c in outline_spokes(nodes, connections or [])
                 if c[0] in ty and c[1] in ty]
        colx = COL_SETS[brief.columns]
        fx = {n.id: colx[n.col] for n in nodes}
        crossings = {"tree": line_crossings(edges, tx, ty, th, True),
                     "flow": line_crossings(edges, fx, positions, heights, False)}
        categories = outline_has_categories(nodes)
        placed = (brief.outcomes == "beside"
                  or any(set(h) - {"order", "line_from"} for h in (brief.placement or {}).values()))
        if brief.layout == "tree" or placed or (
                categories and crossings["tree"] <= crossings["flow"]):
            positions, heights, world_h = ty, th, tworld
            report = {"world_height": world_h, "moved_on_recheck": [],
                      "per_column": {}, "layout": "tree"}
            if brief.placement:
                check = placement_check(nodes, plan, ty, tx, th)
                report["placement"] = {"hinted": len(brief.placement),
                                       "warnings": plan["warnings"], **check}
        report["line_crossings"] = crossings
        report["categories"] = categories
    mgrid, mobile_h = mobile_grid(nodes, brief.columns)
    return positions, heights, world_h, mgrid, mobile_h, report


def _placement_warnings(pl: dict = None) -> list[str]:
    """What a placed layout got wrong, as plain sentences for the author."""
    if not pl:
        return []
    out = list(pl.get("warnings") or [])
    if pl.get("overlap_count"):
        pairs = ", ".join(f"{a}/{b}" for a, b in pl["overlaps"][:4])
        out.append(f"placement: {pl['overlap_count']} cards overlap ({pairs}"
                   f"{' …' if pl['overlap_count'] > 4 else ''}) — move one with "
                   "x, dx or dy, or float it")
    if pl.get("off_margin"):
        out.append("placement: " + ", ".join(pl["off_margin"][:4])
                   + " sit closer to the page edge than the margin — narrow or move")
    return out


def _bg_noun(brief) -> str:
    """The format's own name, for the Background tab's "This ..." label."""
    k = format_symbols.key_of(brief)
    return "timeline" if k in ("timeline", "lanes") else format_symbols.name(k)


def build_timeline(brief: Brief, nodes: list[Node], connections: list,
                   *, reports_href: str = None) -> tuple[str, dict]:
    """Returns (html, report). Raises VerifyError/BriefError on any failure."""
    warnings = validate_brief(brief)
    warnings += validate_nodes(brief, nodes)
    if not (building_view(brief) or world_view(brief)):   # (a Building or Memory Atlas draws no city, so no towers)
        from .palace import apply_towers      # a unit assigned to a skyscraper: its buildings become its floors
        warnings += apply_towers(brief, nodes)

    # Validation first (it reads raw values and fills defaults), then make the
    # content inert. Everything downstream of here — blocks.py, emit, the
    # engine's innerHTML sinks — may assume text is already escaped. Sanitize
    # also rewrites overview deep links and reports unknown-node demotions.
    warnings += sanitize_brief(brief, nodes)
    # Decision trees inside pages: a slot in each section's text, and the data.
    from .subtree import prepare as _prepare_trees
    trees = _prepare_trees(brief, nodes)
    from .study import prepare as _prepare_study
    study = _prepare_study(brief, nodes)
    from .photos import prepare as _prepare_photos
    photos = _prepare_photos(brief, nodes)
    from .figures import prepare as _prepare_figures
    figures = _prepare_figures(brief, nodes)
    from .columns import prepare as _prepare_columns
    columns = _prepare_columns(brief, nodes)
    connections, _cw = sanitize_connections(brief, nodes, connections)
    warnings += _cw

    # A line between neighbours is continuity and needs no explaining. One that
    # jumps well ahead is a claim about the material, so it should carry its
    # reason (the fourth element), which the node's page shows as "How they
    # connect".
    _pos = {n.id: i for i, n in enumerate(nodes)}
    for c in connections:
        if len(c) >= 3 and c[0] in _pos and c[1] in _pos:
            gap = _pos[c[1]] - _pos[c[0]]
            if gap > JUMP_WITHOUT_REASON and not (len(c) == 4 and c[3].strip()):
                warnings.append(
                    f"connection {c[0]} → {c[1]} jumps {gap} places ahead with no "
                    "explanation — add how they connect, or redraw the line")

    place(brief, nodes)
    # The tree is the single source of truth for structure, so the parent→child
    # spokes are derived here rather than authored — an authored copy could
    # disagree with `parent` and nothing would catch it.
    if brief.mode == "outline":
        connections = outline_spokes(nodes, connections)
    failures = verify_data(brief, nodes, connections)
    if failures:
        raise VerifyError(failures)

    positions, heights, world_h, mgrid, mobile_h, layout_report = \
        run_layout(brief, nodes, connections)
    warnings += _placement_warnings(layout_report.get("placement"))
    warnings += (layout_report.get("solar") or {}).get("warnings") or []

    regions, tokens = timeline_blocks(
        brief, nodes, positions, heights, mgrid, mobile_h,
        reports_href=reports_href, connections=connections,
        warnings=warnings, tree=layout_report.get("layout") == "tree",
        solar=layout_report.get("layout") == "solar")
    regions["connections"] = connections_block(connections)

    template = engine_template("timeline_template.html")
    html = apply_patches(emit(template, regions, tokens))
    from .. import drive_common
    if drive_common.DriveConfig.from_env().available:      # a Drive build only: the link panel is placed by the enlarge safe box (engine_patches.share_safe_box)
        from .engine_patches import share_safe_box
        html = share_safe_box(html)
    html = _add_tail(html, brief, nodes, warnings, trees, study, photos, figures, columns)
    html = _add_background_head(html, brief)
    if phone_mode(brief) != "phone":
        from .phone import phone_scripts
        html = phone_scripts(html)
    from .stages import patch_page as _stages_patch   # stage headers / nest numbers (stages.py); the page as it was without them
    html = _stages_patch(html, brief, nodes)
    from .unit_no import patch_page        # a unit's own number (Act.number); the page as it was when no unit has one
    html = patch_page(html, brief)

    # Deep links that survived sanitize (unknown ones were demoted) must reach
    # the output as engine chip markup — assert each one did.
    deeplink_ids = re.findall(
        r"onclick=\"showDetail\('node','([a-z][a-z0-9-]{0,47})'\)\"",
        brief.overview_html or "")
    failures = verify_output(html, deeplink_ids)
    if failures:
        raise VerifyError(failures)

    # Parse-gate every emitted script: a SyntaxError must abort, not ship silent.
    js_failures, js_warnings = verify_scripts(html, "timeline")
    if js_failures:
        raise VerifyError(js_failures)
    warnings += js_warnings

    report = {
        "warnings": warnings,
        "layout": layout_report,
        "bytes": len(html.encode("utf-8")),
        "nodes": len(nodes),
        "connections": len(connections),
    }
    return html, report


def _add_background_head(html: str, brief: Brief) -> str:
    """The script that applies this timeline's chosen background before first
    paint (backgrounds.py). Its key is spelled with the page's own hl key, so a
    share, which re-stamps that, keeps its own choice apart from the master's."""
    key = ID_PATTERNS["hl_key"].format(tid=brief.timeline_id) + "-bg"
    anchor = '<meta name="theme-color" id="meta-theme" content="#ffc59e">'
    if html.count(anchor) != 1:
        raise VerifyError(["page has no single theme-color tag for the background script"])
    # ahead of the tag, not after it: engine_patches appends the mobile runway
    # right behind it and every patch's text must stay in one piece
    city = brief.mode == "palace" and not (building_view(brief) or world_view(brief))     # a Building or Memory Atlas has no maps to offer
    retro = brief.layout != "solar"                                # a System keeps its own styles (solar_draw.py)
    from .phone import head_block as phone_head
    from .phone_minimal import head_block as phone_min_head
    from .phone_shell import head_block as phone_shell_head
    auto = brief.mode == "palace" or solar_style(brief) == "orbit"     # an Atlas, a Blueprint, a city map and a System make their own background
    return html.replace(anchor, unit_numbers.head_block(ID_PATTERNS["hl_key"].format(tid=brief.timeline_id), brief) + backgrounds.head_block(key, palace=city, retro=retro, own=not retro, auto=auto) + "\n" + phone_head(phone_mode(brief)) + phone_min_head()
                        + "\n" + phone_shell_head() + "\n" + anchor, 1)


def phone_mode(brief: Brief) -> str:
    """How a phone opens this page (phone.py; Luke, 2026-10-23: "timeline and outline start in phone design default.
    Other modes don't have that default option at all"):
      "card"  a timeline or an outline: the phone design (one card), the whole view a switch in the MENU drawer;
      "whole" a System or a horizontal timeline: the whole view, under the phone design's own tiles and drawer;
      "phone" a Memory Palace (map, blueprint, atlas): the phone design as it was before the whole view, its map
              (the Memory Map's Apple-Maps page, the blueprint, the atlas) drawn under it, so nothing of phone.py."""
    if brief.mode == "palace":
        return "phone"
    return "whole" if brief.layout == "solar" or brief.mode == "lanes" else "card"


def _add_tail(html: str, brief: Brief, nodes: list, warnings=None,
              trees: dict = None, study: dict = None, photos: tuple = None, figures: dict = None, columns: dict = None) -> str:
    """Detail-page extras that must wrap showDetail last (back-to-previous,
    banner clearance, auto-linking), placed just before the page's closing
    body tag. Every page gets them: they were gated to outline and index
    pages only while private pages were stored uncompressed and Terrarium sat
    at the cap (see private_shell.MAX_PAGE_BYTES)."""
    from . import detail_extras as dx
    from .notes_v2 import notes_v2
    from .freewrite import freewrite
    from .search import search_config
    from .subtree import tree_block
    from .study import study_block_for
    from .study_plan import study_plan_block
    from .photos import block as photos_block
    from .figures import block as figures_block
    from .columns import block as columns_block
    from .manual_edit import manual_edit
    from .print_views import print_views
    from .study_sheet import study_sheet
    from .history_nav import history_nav
    from .phone import card_block
    from .detail_study import block as detail_study
    table = dx.autolink_table(brief, nodes)
    # Sources with a copy on the author's computer (empty when none have one).
    local, local_warnings = dx.local_sources(brief)
    if warnings is not None:
        warnings += local_warnings
    tail = (local + "<script>window._ALTO_AUTOLINK="
            + js_json(table)
            + ";</script>\n" + dx.AUTOLINK + "\n" + dx.BANNER_CLEARANCE
            + "\n" + dx.BACK_PREV + "\n" + dx.FOCUS_SETTLE + "\n" + dx.BOOK_JUMP + "\n" + search_config(brief)
            + "\n" + dx.edit_tile(brief) + dx.notes_trash(brief) + notes_v2(brief) + freewrite(brief)
            + tree_block(trees or {}) + study_block_for(brief, study or {}) + photos_block(*(photos or ({}, {}))) + figures_block(figures or {}, css=".dl-box{" not in html)
            + columns_block(columns or {})
            + study_plan_block(brief, nodes)
            + chip_card.with_card(chip_labels.block(brief) + chip_summaries.tip_block(brief), exam=bool(exam_mode.table(brief, nodes)), brief=brief)
            + exam_edit.block(brief, nodes) + manual_edit(brief, nodes) + print_views(brief) + study_sheet(brief) + exam_mode.block(brief, nodes)
            + backgrounds.ui_block("This " + _bg_noun(brief), rail=True) + unit_numbers.panel_block() + hover_lines.block() + unit_keys.block()
            + (focus_holes.block() if brief.mode != "palace" else "")   # Focus mode: no line through a faded card (Luke 2026-12-03)
            + (focus_branch.block() if brief.mode == "outline" and not solar_style(brief) else "")   # focus on a branch: the normal outline only (Luke L-1114-focus: not the timeline, the horizontal timeline or any other format)
            + clear_top.block(sheet=brief.mode != "palace" and not solar_style(brief), hl_key=ID_PATTERNS["hl_key"].format(tid=brief.timeline_id))
            + (chip_bar.block() if brief.mode != "palace" else "")   # the header chips: one line that scrolls
            + select_guard.block() + chip_ink.block()
            + title_tab.block(format_symbols.key_of(brief))
            + detail_study() + card_block(phone_mode(brief)) + history_nav())   # last: the outermost wrapper of showDetail / showTimeline
    at = html.rfind("</body>")
    if at < 0:
        raise VerifyError(["page has no </body> for the detail extras"])
    return html[:at] + tail + html[at:]


def build_from_file(path: str) -> tuple[str, dict]:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    brief, nodes, connections = load_brief(d)
    return build_timeline(brief, nodes, connections)
