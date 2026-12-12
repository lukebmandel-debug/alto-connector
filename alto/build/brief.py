"""Build-brief data model — the validated object the interview produces.

Kept dependency-light (dataclasses + explicit validation) so the build library
runs anywhere; the MCP layer wraps this with its own schema. Follows the spec
(ALTO_CONNECTOR_INTERVIEW_SPEC.md): everything about the timeline's structure
is user-defined; §0 (closed knowledge container) is enforced at the tool layer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

ID_RE = re.compile(r"^[a-z][a-z0-9-]{0,47}$")
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Per-field ceilings. Without these a single oversized value produces a page no
# browser can open and can wedge the layout resolver long before any of the
# count-based quotas in mcp_server.py would trigger.
MAX_LEN = {
    "title": 300, "subject": 500, "label": 300, "short": 300, "tag": 200,
    "name": 200, "role": 500, "singular": 200, "node_noun": 100,
    "desc": 20_000, "section_h": 300, "section_t": 100_000,
    "overview_html": 200_000, "symbol_svg": 20_000, "owner": 300,
    "persona_prompt": 5_000, "summary": 4_000, "flag_name": 80,
}
MAX_FLAGS = 12
MAX_BRIEF_BYTES = 4_000_000
MAX_SECTIONS = 24


def _check_len(value, kind, what) -> str:
    limit = MAX_LEN[kind]
    s = value or ""
    if len(s) > limit:
        raise BriefError(
            f"{what}: {len(s)} characters exceeds the {limit}-character limit")
    return s

# A pleasant default palette assigned to entities/acts when colors are omitted.
PALETTE = ["#4a9eff", "#e8a87c", "#a78bfa", "#f43f5e", "#10b981", "#fb923c",
           "#94a3b8", "#7dd3fc", "#f472b6", "#a3e635", "#fbbf24", "#2dd4bf"]

# The entity axis holds more than twelve (26 doctrinal elements on one course),
# so it goes on to deeper shades past PALETTE: the first twelve are unchanged,
# and no colour repeats. PALETTE itself still cycles for acts and lines.
MAX_ENTITIES = 32
ENTITY_PALETTE = PALETTE + [
    "#2563eb", "#b45309", "#7c3aed", "#be123c", "#047857", "#c2410c",
    "#475569", "#0369a1", "#be185d", "#4d7c0f", "#a16207", "#0f766e",
    "#ef4444", "#6366f1", "#d946ef", "#65a30d", "#0891b2", "#8b5e3c",
    "#9d7f9f", "#808000"]

_ROMAN_PARTS = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
                (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
                (5, "V"), (4, "IV"), (1, "I"))


def unit_nos(b) -> list | None:
    """Each unit's number, in unit order, when any unit has its own (Act.number);
    None when every unit is numbered by its place, so a page with no numbers
    set builds exactly as it always did."""
    acts = getattr(b, "acts", None) or []
    nos = [a.number if a.number is not None else i + 1 for i, a in enumerate(acts)]
    return nos if nos != list(range(1, len(acts) + 1)) else None


def unit_numeral(n: int) -> str:
    """A unit's Roman numeral; a unit numbered 0 has none, so it shows 0."""
    return roman(n) if n >= 1 else "0"


def roman(n: int) -> str:
    """Roman numeral for a 1-based band number. Generated rather than
    tabulated: a timeline carries as many bands as the user's own material
    has, so there is no fixed set to enumerate."""
    if n < 1:
        raise BriefError(f"roman({n}): band numbers start at 1")
    out = []
    for value, sym in _ROMAN_PARTS:
        while n >= value:
            out.append(sym)
            n -= value
    return "".join(out)

# Domain-appropriate name for the periodization axis (the horizontal bands).
# The engine determines it: an explicit brief.period_noun wins; otherwise it is
# derived from the project kind; otherwise "Unit" (studying is Alto's primary
# use). A novel's bands read "Acts", a course's "Units", history's "Eras".
_PERIOD_BY_KIND = {"studying": "Unit", "writing": "Act", "research": "Phase"}


def period_words(kind: str = "", override: str = "") -> "tuple[str, str]":
    """(singular, plural) label for the periodization axis. Explicit override
    wins; else derived from the project kind; else 'Unit'."""
    sing = (override or "").strip() or _PERIOD_BY_KIND.get(
        (kind or "").strip().lower(), "Unit")
    return sing, sing + "s"

COL_SETS = {
    3: {"left": 450, "center": 850, "right": 1250},
    5: {"far-left": 210, "left": 450, "center": 850, "right": 1250,
        "far-right": 1490},
}


class BriefError(ValueError):
    pass


def _check_id(s, what):
    if not ID_RE.match(s or ""):
        raise BriefError(f"{what} id {s!r}: must be a lowercase slug "
                         "(a-z, 0-9, hyphens, ≤48 chars)")
    return s


def _check_hex(s, what, default):
    if s is None:
        return default
    if not HEX_RE.match(s):
        raise BriefError(f"{what}: color {s!r} is not #rrggbb")
    return s


@dataclass
class Section:
    h: str          # heading, user-defined (e.g. "Holding", "Why It Matters")
    t: str          # verbatim user-material text (may contain inline HTML)
    # Where the text stands relative to the material (ALTO-014): "quoted" —
    # the source's own words; "notes" — the user's notes, restated; "summary"
    # — a condensation. Shown beside the heading. A section headed "Text"
    # (or "Rule text", "Quote"…) claims to be primary text, so validation
    # warns unless it is marked quoted.
    prov: str = ""
    # A decision tree drawn inside this section, under its text (subtree.py):
    # {nodes: [{id, title, parent?, text?, tag?, edge?, tone?, link?,
    # chips?, sections?}], layout?, open?, fold_below?, label?}. Empty: no tree.
    tree: dict = field(default_factory=dict)
    # Flash cards / a quiz drawn inside this section (study.py): {cards: [{id?,
    # front, back}], shuffle?, label?} and {questions: [{id?, q, choices,
    # answer: int | [int], explain?}], label?}. A section carries one of tree,
    # cards, quiz. Empty: none.
    cards: dict = field(default_factory=dict)
    quiz: dict = field(default_factory=dict)
    # Pictures drawn inside this section as a row under its text (photos.py):
    # {items: [{id?, ref, caption?, alt?}], label?}. `ref` names a picture of the
    # owner's own, kept off the page. A section carries one of tree, cards, quiz,
    # photos. Empty: none.
    photos: dict = field(default_factory=dict)
    # Key figures drawn inside this section like a Deadlines box (figures.py): {items: [{id?, figure, label?, detail?, quote?, cite?}]}.
    # One of tree / cards / quiz / photos / figures. Empty: none.
    figures: dict = field(default_factory=dict)
    # A Met / Not met two-column block (columns.py): {met: [{text, chips?}], not_met: [{text, chips?}], met_label?, not_met_label?}.
    # One of tree / cards / quiz / photos / figures / columns. Empty: none.
    columns: dict = field(default_factory=dict)


PROVENANCE = {"quoted": "Quoted", "notes": "From your notes",
              "summary": "Summary"}
# Headings that read as the primary source's own words.
PRIMARY_TEXT_HEADINGS = {"text", "rule text", "statutory text", "quote",
                         "quotation", "verbatim"}


@dataclass
class Entity:
    id: str
    name: str
    role: str = ""
    color: str = ""            # #rrggbb; auto-assigned when empty
    symbol_svg: str = ""       # inline SVG glyph; fallback glyph when empty
    sections: list[Section] = field(default_factory=list)   # entity detail page
    aliases: list[str] = field(default_factory=list)   # other names prose uses
    sources: list[str] = field(default_factory=list)   # Brief.source_docs ids
    label: str = ""            # shorthand for one tag; folded into `labels` at build
    labels: list[str] = field(default_factory=list)   # up to 2 badges on the chip ("O", "★"); meanings in Brief.chip_legend
    summary: str = ""          # one line that jogs memory of a (starred) case; printed under the card in ink-saver (chip_summaries.py)


@dataclass
class AxisValue:
    id: str
    name: str
    symbol_svg: str = ""
    label: str = ""            # shorthand for one tag; folded into `labels` at build
    labels: list[str] = field(default_factory=list)   # up to 2 badges on the chip ("O", "★"); meanings in Brief.chip_legend
    summary: str = ""          # one line that jogs memory of a (starred) case; printed under the card in ink-saver (chip_summaries.py)
    color: str = ""
    role: str = ""
    sections: list[Section] = field(default_factory=list)
    # Other names the material uses for this value ("Carroll Towing" for
    # "United States v. Carroll Towing Co."); running text naming any of them
    # links to this value's page. Short forms are generated at build as well —
    # these are the ones generation cannot guess.
    aliases: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)   # Brief.source_docs ids
    # Where the value is found in a book: {ch?, p?, note?}. `ch` is the
    # chapter as the material names it ("Chapter 3 — Negligence"); `note`
    # stands alone when there is no page ("not in the casebook").
    cite: dict = field(default_factory=dict)
    # A hide_nav axis whose values fall into named families gets one Index chip
    # per family in the top bar instead of one for the whole axis — a law
    # outline's statutes, say: "Federal Rules of Civil Procedure" and
    # "28 U.S.C.", each chip opening the sections of its own. Empty: the value
    # sits under the axis's own chip.
    group: str = ""
    # Time limits the page's own text sets (a statute or rule): a big box at the
    # top of the detail page. [{period: "21 days", what, trigger?, quote, cite}],
    # at most MAX_DEADLINES; every word is the owner's, from the quoted text.
    deadlines: list = field(default_factory=list)


@dataclass
class Axis:
    """A filter axis mapped onto one of the engine's two extra slots."""
    label: str                 # plural, e.g. "Environments" / "Doctrines"
    singular: str              # e.g. "Environment"
    values: list[AxisValue] = field(default_factory=list)
    # Drop this axis from the top nav bar, the mobile drawer and the legend,
    # while KEEPING its chips on the cards and its detail pages reachable.
    # For a large uncapped axis — a course's cases — a nav row listing every
    # value is unusable, but the per-card chips are exactly how you reach the
    # one you want. Distinct from FilterSpec.replace_nav, which also strips the
    # card chips because a filter-only axis has no pages worth opening.
    hide_nav: bool = False
    # A section for this axis in the Filter panel. None = the default: on for
    # an axis in the nav, off for a hide_nav axis, which gets an index page
    # of its own instead (ALTO-006).
    filter: bool | None = None
    sources: list[str] = field(default_factory=list)   # shown on its index page
    # Turns each value's `cite` into a link (ALTO-012):
    # {label?: "Casebook", url: "https://…/{sec}#page-{p}", sections: {"3": id}}.
    # `{sec}` is looked up by the chapter number in cite.ch; a chapter with no
    # entry prints unlinked. Without `{sec}` the template is used as-is.
    cite_link: dict = field(default_factory=dict)
    # The index page (hide_nav axes). nav_label: the button's name when the
    # plural label is too long for the nav row ("Restatement"). index_blurb:
    # which section headings, in order of preference, give each row's one-line
    # excerpt (default: the first section). index_sections: {h, t} shown at
    # the top of the index, e.g. where its page numbers come from.
    nav_label: str = ""
    index_blurb: list[str] = field(default_factory=list)
    index_sections: list[Section] = field(default_factory=list)


@dataclass
class FilterValue:
    id: str
    name: str


@dataclass
class FilterSpec:
    """A canvas filter mapped onto one of the engine's two scalar filter
    slots (first filter → 'era', second → 'weight'). Filter chips dim
    non-matching nodes; they never navigate. Where values come from:
      entity / axis1 / axis2 — mirror that axis's values; a node's filter
        value is its first value on that axis (multi-valued nodes warn).
      acts   — one value per act; nodes filter by the act they sit in.
      coverage — derived Solid/Thin from how much the student authored on each
        node (Thin = a stub with no detail sections). §0-safe: it measures the
        shape of the student's own notes, so it surfaces gaps without inventing.
      depth — derived from how deep each node sits in the structure the
        connections describe: Level 1 for the roots of each band, Level 2 for
        their children, Level 3+ for everything below. §0-safe for the same
        reason — it measures the shape of the student's own outline. The one a
        concept outline actually wants: show just the skeleton for a review
        pass, then drill.
      custom — caller-defined `values`, assigned per node via Node.filters.
    `replace_nav` makes a mirrored axis1/axis2 **filter-only**: its
    navigation chips, drawer section, legend dot, and per-node card/detail
    chips are all suppressed, so the dimension exists solely as filter chips
    (no reachable detail pages, no identical fallback glyphs on cards) —
    recommended for axes whose detail pages carry no authored sections. For
    source 'entity' it only swaps the nav chips: entity chips stay on cards
    because they are the nodes' color identity."""
    id: str
    label: str                 # chip-group label, e.g. "Filter by Type"
    source: str = "custom"     # entity | axis1 | axis2 | acts | coverage | custom
    values: list[FilterValue] = field(default_factory=list)  # custom only
    replace_nav: bool = False  # entity/axis1/axis2 sources only


FILTER_SOURCES = ("entity", "axis1", "axis2", "acts", "coverage", "depth",
                  "custom")

MODES = ("linear", "outline", "lanes", "palace")
UNIT_NUMBERS = ("", "roman", "numbers")
LAYOUTS = ("auto", "tree", "flow", "solar")
TREE_LINES = ("fan", "trunk")
# A System's two looks of the same content and the same geometry (an
# outline laid out 'solar'; one plan, solar.py; a toggle in the page flips
# them; Luke, round 7): "stars" — the Star chart: the orbit rings with the
# planets, moons and satellites round what they orbit, drawn as a space scene
# with flights between bodies; "hub" — System: the same rings, spokes and
# circles in Alto's own glass styling, no space graphics, no flights. Both
# orbit (the page's Orbit switch). brief.hub_look is the one a viewer sees
# first; a stored "plain" (1.9.108's still look) reads as "hub".
HUB_LOOKS = ("stars", "hub")
# A Memory Palace's view, chosen at build (the page carries one or the other):
# "city" — buildings on a real city's map; "building" — the Memory Blueprint: a
# blueprint and a first-person view inside ONE building (building_schema.py;
# the plan is brief.building). (1.9.105's "stars" view, the Star chart, is now
# the Star chart look of a System: migrate_brief turns such a brief into one.)
# "world" — the Memory Atlas: the world map, cards on countries (and states or
# cities), no first-person view (world_plan.py; the places are brief.world).
PALACE_VIEWS = ("city", "building", "world")
# Keys a stored brief may still carry from before System had two looks
# (1.9.105: hub_style; convert_timeline's stash). Loading accepts them and
# migrate_brief drops them; palace_view stays (city / building) unless it is
# the old "stars", which migrate_brief turns into the System it now is.
LEGACY_KEYS = ("hub_style", "stash")
# The roles of a solar outline's levels, top down: a unit's top concept is its
# sun, then planets, moons, satellites. A fifth level has no body to be.
SOLAR_ROLES = ("sun", "planet", "moon", "sat")
# How an outline's outcome cards (Liable / Not Liable: a leaf whose tag differs
# from its parent's) sit. "stack": down the parent's spine like any child.
# "beside": on either side of the parent when there is room, else side by side
# directly under it.
OUTCOME_LAYOUTS = ("stack", "beside")
# Placement hints (layout.outline_plan): how a card's children are arranged,
# and where one card goes. PLACE_WORLD_W mirrors layout.WORLD_W (layout imports
# this module, so it cannot be imported here; a test holds the two equal).
ARRANGEMENTS = ("auto", "column", "row", "branches")
PLACE_KEYS = ("arrange", "x", "dx", "y", "dy", "w", "child_w", "float", "order", "tier",
              "shift", "slide", "at", "line_from")
PLACE_WORLD_W = 1700
PLACE_MAX_SHIFT = 2000
PLACE_MAX_Y = 40000
PLACE_WIDTHS = (120, 420)
CARD_SIZE_W = (160, 520)
CARD_SIZE_H = (40, 1400)


@dataclass
class Act:
    label: str                 # band label, e.g. "ACT ONE — ARRIVAL"
    short: str = ""            # detail-page form, e.g. "Act One — Arrival"
    color: str = ""            # #rrggbb; band tint + numeral color
    # The Overview's paragraph for this section, drawn from the user's own
    # materials. Empty: an outline's Overview composes one from the section's
    # hub description and its concepts (detail_extras.outline_overview).
    summary: str = ""
    # Set on a unit added in the page (manual edit mode): the page's own name
    # for it, so a page built with the unit does not add it a second time.
    id: str = ""
    # The unit's own number, when it is not its place (Luke, 2026-12-04: "have
    # the number/numeral label follow the book section we are in, even if not
    # concurrent"). None: position + 1. It replaces position + 1 everywhere a
    # unit number shows (band numeral, card path numbers, minimap, search,
    # print, Exam panel) and where one is read back (unit_nos, unit_no.py).
    number: int | None = None


@dataclass
class Relation:
    key: str                   # connection vocabulary key, e.g. "overrules"
    label: str = ""
    color: str = ""            # #rrggbb; "spine" key always renders neutral
    # The entity this relation's lines follow (a story's per-character lines).
    # Defaults to the entity whose id equals `key`; an uncoloured relation that
    # follows an entity takes that entity's colour, so the line and the chip
    # read as one thing.
    entity: str = ""


@dataclass
class Node:
    id: str
    act: int                   # 0-based act index
    tag: str                   # small header chip text
    title: str
    desc: str                  # card text — verbatim user material
    col: str = ""              # column key; auto-assigned when empty
    entity_ids: list[str] = field(default_factory=list)
    axis1_values: list[str] = field(default_factory=list)
    axis2_values: list[str] = field(default_factory=list)
    filters: dict = field(default_factory=dict)   # custom-filter id → value id
    # Brief.flags ids this node carries. Unlike `filters` (one value per node)
    # a node may carry several: a case can be pivotal AND overruled.
    flags: list[str] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)   # detail page
    color: str = ""            # css color ref; defaults to first entity's var
    base_y: int = 0            # filled by layout
    # Outline mode: the concept that CONTAINS this one. "" makes it the root of
    # its band. Single-valued and stored on the child, matching how every other
    # reference in this model works (entity_ids, axis*_values) — and upsert-safe,
    # since adding a child touches exactly one record. A stored outline *path*
    # ("I.A.2") would be silently invalidated by inserting a sibling, so the
    # numbering is derived at build and never stored.
    parent: str = ""
    # Lanes mode (lanes.py): the line this event is on ("" = the main line:
    # on the page) and when it happened, in the material's own words ("1842",
    # "Day 3"). A main-line event also says who is on the page at it
    # (`present`, line ids) and, when the story tells it out of time, which
    # flashback it is in (`flash`, a Brief.flashbacks id).
    line: str = ""
    when: str = ""
    present: list[str] = field(default_factory=list)
    flash: str = ""
    # Lanes mode: how long after the event before it this one happens, as the material
    # says it (lanes.GAPS: moments / hours / day / days / weeks / months / years) —
    # a fast stretch of the story is drawn close together. Left out = an ordinary step.
    gap: str = ""
    # Lanes mode: the event this one is NESTED under (lanes.py "child nodes"): same moment,
    # clearly derived from it, on the same line, so it hangs beyond its parent on the parent's
    # own side of the line. Only ever set on the user's yes (Edit mode "Nest under…", or a
    # request to Claude / Bass); nothing nests by itself and a child is only ever the user's own entry.
    nest: str = ""
    # Brief.source_docs ids this node was built from. In outline mode a node
    # with none inherits its nearest ancestor's (ALTO-011).
    sources: list[str] = field(default_factory=list)
    # Pictures of the owner's own on this card (photos.py): [{id?, ref, caption?, alt?}],
    # drawn as a small picture with a +n on the card and beside it when it is enlarged.
    photos: list[dict] = field(default_factory=list)


@dataclass
class Brief:
    title: str
    subject: str = ""
    acts: list[Act] = field(default_factory=list)
    entities: list[Entity] = field(default_factory=list)
    entity_axis_label: str = "Characters"       # plural
    entity_axis_singular: str = "Character"
    axes: list[Axis] = field(default_factory=list)          # 0-2 extra axes
    filters: list[FilterSpec] = field(default_factory=list)  # 0-2 canvas filters
    relations: list[Relation] = field(default_factory=list)
    columns: int = 5
    node_noun: str = "Event"                    # detail badge, e.g. "Case"
    period_noun: str = ""                        # bands label override, e.g. "Unit"
    accent: str = "#a78bfa"
    overview_html: str = ""
    timeline_id: str = "timeline"               # tid: keys + URLs
    owner_name: str = ""
    owner_email: str = ""
    # "linear" — nodes flow through the bands in sequence (the original shape).
    # "outline" — nodes are concepts that CONTAIN one another: each band holds
    # one family, its root centred with its children radiating out, and Node
    # .parent carries the structure. Same engine and same geometry either way;
    # what changes is where the cards sit and what a detail page shows.
    mode: str = "linear"
    # How the desktop map is arranged. "auto" lets the builder pick the clearest
    # arrangement: an outline whose concepts really do group (sections, or
    # concepts with outcomes of their own) becomes a tree (layout.outline_tree)
    # when that crosses no more lines than the flowing cascade does; anything
    # else — a linear story, a flat list — flows. "tree" / "flow" force one.
    # "solar" (outline only, never chosen by auto): System — each unit a
    # still solar system, its top concept the sun, its children planets on
    # rings in outline order, theirs moons, theirs satellites (solar.py).
    layout: str = "auto"
    # System only (HUB_LOOKS): the look a viewer sees first, "stars" (the
    # Star chart, the default) or "hub" (System); the page's toggle flips it.
    hub_look: str = "stars"
    # System only, a sample (Luke, 2026-10-20, his torts System): the page's wallpaper runs up behind
    # the two top bars, their glass gone, their buttons and text where they are (solar_draw.py).
    wallpaper_top: bool = False
    # Memory Palace only (PALACE_VIEWS): "city" (the default), "building" or "world".
    palace_view: str = "city"
    # Memory Blueprint only (palace_view "building"; building_schema.py):
    # {name, plan_z (the packed plan), plan_h (its hash), mode: "room"|"anchor",
    # assign: {node id: room / art slot / fixture id} (the caller's overrides),
    # made}. set_up_building writes it. The page names the plan by its hash and
    # loads the hosted file (/bldg/plan-<hash>.json).
    building: dict = field(default_factory=dict)
    # Memory Atlas only (palace_view "world"; world_plan.py): {level: "country"|"deep",
    # places: {node id: a place set_up_world resolved, "r": 1 when the notes name it},
    # regions: [a region per unit, "" for the route's own]}. set_up_world writes it;
    # the map itself is hosted (/world/, world_geo.py).
    world: dict = field(default_factory=dict)
    # A tree's lines down a branch's spine. "fan": a section's lines spread
    # across the top of its first card and drop to each child at its own point,
    # so every child has a line of its own to hover and follow; "trunk": one
    # shared line straight down the spine.
    tree_lines: str = "fan"
    # Where a tree puts an outline's outcome cards (OUTCOME_LAYOUTS). An author
    # who wants every Liable / Not Liable beside its concept sets "beside" once
    # rather than placing each card.
    outcomes: str = "stack"
    # Extend (the owner's choice, per page; Luke 2026-11-25): an outline's rows keep
    # their cards' width and each unit wider than the window scrolls sideways on its
    # own, instead of cramming or stacking downward. Readers then get a switch to fold
    # it back into the window. Off (the default): the page as it was before Extend.
    extend: bool = False
    # Stages over units (stages.py; Luke 2026-12-05, Civ Pro: "put things in the right order in their stage in the lawsuit"):
    # [{label, summary?, from}] — a header over a run of units, from unit `from` (0-based act index) to the next stage's.
    # Empty (the default): no stage headers, and the page is built exactly as before. Horizontal timelines only.
    stages: list = field(default_factory=list)
    # A horizontal timeline numbers its cards by their nesting (stages.py): an event is its unit's number, the cards nested in
    # it 3.1, 3.1.2 … Off (the default): unit.place, as the engine always has.
    nest_numbers: bool = False
    # A chip's hover label also shows its one-line summary (set_chip_summaries, chip_summaries.py), on a computer.
    # The owner's choice per page, from Claude or the editing bar's switch; off by default.
    chip_tip_summaries: bool = False
    # Ink-saver print writes each card's considerations (its entities) out as text, with a key of their roles after the last card
    # (ink_considerations.py; Luke 2026-12-08). Off by default: the print is as it was.
    ink_considerations: bool = False
    # Their short names on paper, {name: short} ("Minimum Contacts / Purposeful Availment" -> "Min. Contacts"; Luke 2026-12-08). The screen keeps the names.
    ink_names: dict = field(default_factory=dict)
    # Run-down checklists after the last card of the ink-saver print, one per major section (ink_checklists.py; Luke 2026-12-08):
    # [{title, steps: [{q, nodes: [node id, ...]}]}]. None (the default): no checklists, the print is as it was.
    ink_checklists: list | None = None
    # Exam Mode (exam_mode.py; Luke 2026-12-02): {claims: [{card, title?, also?, elements?, screens?, defenses?, balance?}]} — the claim cards a reader can build a decision
    # tree for while reading a hypo. None (the default): no Exam on the page. Set by set_exam_mode.
    exam: dict | None = None
    # Where individual cards go, {node id: hints} (layout.outline_plan). The
    # tree's own arrangement is the default; a hint overrides it for one card
    # and the cards under it follow. `arrange` says how a card's children sit
    # ("auto", "column", "row", "branches") and `tier` which line of a row a
    # child goes on; `x` / `dx` and `y` / `dy` move the card (its progeny hang
    # from wherever it ends up; `y` pins its top to the page, `dy` is relative)
    # and `w` sets its width; `float` takes it out of the flow so it does not
    # push what follows down; `order` is its place among its siblings (1 =
    # first). Kept apart from the nodes on purpose: add_nodes replaces a node
    # whole, so a hint stored on one would vanish with an edit.
    placement: dict = field(default_factory=dict)
    # A card's size, set by its owner in manual edit mode: {node id: {w, h}}
    # in page pixels — its width, and the least height it takes (its words
    # always fit: a card is never shorter than they need). Any timeline, on a
    # computer; a phone keeps its own column of cards.
    card_size: dict = field(default_factory=dict)
    # The "Filter · Lines" chips in the nav bar isolate one relation's lines.
    # A useful working tool for an author (or a law outline's "Overrules"), and
    # noise on a story where lines just follow characters — so it is a choice.
    line_filter: bool = True
    # The Filter toggle carries a section for every kind of sub-chip a card has
    # (characters, environments, themes, doctrines…), so any of them can be
    # filtered by. Set false for a timeline that should not offer that.
    chip_filters: bool = True
    # What each chip label means, [{label, meaning}] — "H" history, "R" modern rule,
    # "O" overruled. A chip carries its label (Entity.label / AxisValue.label); the
    # legend is on the page's Key and in the badge's tooltip. At most 12.
    chip_legend: list[dict] = field(default_factory=list)
    # The user's own marks in their notes, [{id, name}] — "pivotal", "not
    # tested", "revisit"… The interview asks which marks they want. Each gets
    # a chip in the Filter toggle's "Flags" section; a node carries any number
    # (Node.flags), so it shows under every flag it has.
    flags: list[dict] = field(default_factory=list)
    # The documents the material came from, [{id, name, url?, local?}] — the
    # source map every node and sub-chip's `sources` point into, rendered as a
    # "Source notes" section on its page. Filled from the consent manifest
    # (record_materials_consent) for every entry that carries an id. `local`
    # is the file's path on the author's own computer: a copy opened from
    # disk opens it in place of `url` when there is no internet, and offers it
    # beside every link to that source (detail_extras.LOCAL_SOURCES).
    source_docs: list[dict] = field(default_factory=list)
    # The nav group that holds the index buttons of hide_nav axes.
    index_label: str = "Index"
    # Which kinds of page are linked by name in running text (ALTO-010):
    # "char" (entities), "env" (axis 1), "theme" (axis 2). A story whose
    # settings and themes are ordinary words ("Control", "Love") links its
    # characters only. autolink_overview=False keeps the Overview unlinked.
    autolink: list[str] = field(default_factory=lambda: ["env", "theme"])
    autolink_overview: bool = True
    # A node's detail page never shows less than its card: the card's number
    # and summary line open the page (a "Summary" lead) ahead of everything
    # else. False keeps the older page for a timeline whose authored sections
    # already restate every card in full.
    card_on_detail: bool = True
    # How unit numbers are written (unit_numbers.py): "roman" (I, II, III),
    # "numbers" (1, 2, 3) or "" (never chosen: each format keeps its own look,
    # Roman band numerals and arabic card / outline numbers). Only the unit
    # level changes: Roman gives "X.a.1", numbers "10.a.1". unit_numbers_at is
    # when it was set (ms), so the newer of it and a choice made in the page wins.
    unit_numbers: str = ""
    unit_numbers_at: int = 0
    # The study companion (guide §G): {name, prompt}. Not rendered on any page;
    # get_timeline hands it back so the conversation that picks the timeline up
    # again speaks as it. Its prompt must restate the closed-system rule.
    persona: dict = field(default_factory=dict)
    # The student's study plan (plan_check.py): {v, exam_date, days_per_week, minutes_per_day, items: [{node, day, why, signal}]}.
    # Written by the connector's set_study_plan or by Bass; empty = no plan, and the page is built exactly as it was.
    study_plan: dict = field(default_factory=dict)
    # Filters the owner took out of the Filter panel (manual edit mode): a
    # whole section by its key ("entity", "axis1", "axis2", "flags", "lines",
    # "filter:<filter id>") or one chip in it ("<section key>:<chip id>").
    # The build leaves them out of the panel; nothing else changes.
    filters_off: list[str] = field(default_factory=list)
    # Files on the owner's computer that page text links to, [{id, name,
    # local}] (manual edit mode: "a file on this computer"). Joined to the
    # source map at load (load_brief), so `src:<id>` links them like any
    # other source with a local copy, without touching source_docs — which,
    # when empty, the consent manifest fills.
    linked_files: list[dict] = field(default_factory=list)
    # Lanes mode (lanes.py): the characters / places / threads, each a line
    # while it is off the page, [{id, label, color?, side?, from?, to?}]
    # (from/to: legacy branch / join points); the main line's own label
    # ("" = none); and the flashbacks, [{id, label}] — labelled past detours
    # of the main line that node.flash puts events in.
    lines: list[dict] = field(default_factory=list)
    main_line: str = ""
    flashbacks: list[dict] = field(default_factory=list)
    # Lanes mode: time flags, [{id, label, at?, to?, node?, color?}] — markers pinned to a
    # point in story time along the time axis (`at`, a date or number as node.when;
    # `to` ends an era; or `node`, an event whose place they take). Not nodes: no page.
    time_flags: list[dict] = field(default_factory=list)
    # Lanes mode: box tags, [{id, label, glyph?, on?, at?, node?, side?}] — plain labelled boxes
    # on the board (on a line, or on the time axis) that are not nodes: no page, no step, no click.
    box_tags: list[dict] = field(default_factory=list)
    # Lanes mode: how the camera moves (Luke 2026-11-30, "Remember the current way of doing things in case i want to revert back").
    # "locked" (the default, "" too): no zoom of the board, a zoom gesture enlarges the card nearest the pointer as the outline
    # does; up and down stays on the spine unless a nested branch is open, and then only within it. "free": the way it was
    # before 2026-11-30 (pinch / ctrl + scroll zoom the board, the whole-timeline view, up and down as far as the lanes go).
    lanes_nav: str = ""
    # Memory Palace mode (palace.py): the city — {place, area?, bbox, districts:
    # [{unit, name, bounds}], majors, landmarks, scale, data_z (the fetched map
    # and its lots, packed; set_up_palace writes it)}.
    palace: dict = field(default_factory=dict)


MAX_DEADLINES = 12
DEADLINE_KEYS = {"period": 40, "what": 200, "trigger": 200, "quote": 2000, "cite": 120}


_NUM_WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen".split())}
_NUM_WORDS.update({"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
                   "eighty": 80, "ninety": 90})


def _deadline_tokens(text: str) -> list:
    """Words of `text` for the closed-system check: tags and entities gone, hyphens as spaces, number words as digits
    ("thirty", "twenty-one" -> 30, 21), a plural unit as its singular ("days" -> "day")."""
    import html as _h
    t = re.sub(r"<[^>]*>", " ", _h.unescape(text or "")).lower().replace("\u2010", "-")
    toks = re.findall(r"\d+|[a-z]+", t)
    out, i = [], 0
    while i < len(toks):
        w = toks[i]
        if w in _NUM_WORDS and _NUM_WORDS[w] >= 20 and i + 1 < len(toks) and 1 <= _NUM_WORDS.get(toks[i + 1], 99) <= 9:
            out.append(str(_NUM_WORDS[w] + _NUM_WORDS[toks[i + 1]]))
            i += 2
            continue
        if w in _NUM_WORDS:
            out.append(str(_NUM_WORDS[w]))
        elif w.isdigit():
            out.append(str(int(w)))
        else:
            out.append(w[:-1] if len(w) > 3 and w.endswith("s") else w)
        i += 1
    return out


def _period_in_quote(period: str, quote: str) -> bool:
    p, q = _deadline_tokens(period), _deadline_tokens(quote)
    return bool(p) and any(q[i:i + len(p)] == p for i in range(len(q) - len(p) + 1))


def _check_deadlines(dl, what) -> None:
    if not dl:
        return
    if not isinstance(dl, list):
        raise BriefError(f"{what}: deadlines must be a list of "
                         "{period, what, trigger?, quote, cite}")
    if len(dl) > MAX_DEADLINES:
        raise BriefError(f"{what}: {len(dl)} deadlines exceeds the {MAX_DEADLINES} limit")
    for i, d in enumerate(dl):
        w = f"{what} deadline {i+1}"
        if not isinstance(d, dict):
            raise BriefError(f"{w}: must be {{period, what, trigger?, quote, cite}}")
        if set(d) - set(DEADLINE_KEYS):
            raise BriefError(f"{w}: keys are {', '.join(DEADLINE_KEYS)}")
        for k, cap in DEADLINE_KEYS.items():
            v = d.get(k, "")
            if not isinstance(v, str):
                raise BriefError(f"{w}: {k} must be text")
            if len(v) > cap:
                raise BriefError(f"{w}: {k} is {len(v)} characters, over the {cap} limit")
            if k != "trigger" and not v.strip():
                raise BriefError(f"{w}: {k} is required")
        if not _period_in_quote(d["period"], d["quote"]):
            raise BriefError(f"{w}: the period {d['period']!r} does not appear in the quote. A deadline may only state "
                             "a limit the quoted words themselves state (\"one year\" matches \"1 year\", \"day\" matches "
                             "\"days\"); fix the period or the quote")


def _check_sections(sections, what, warnings=None) -> None:
    if len(sections or []) > MAX_SECTIONS:
        raise BriefError(f"{what}: {len(sections)} sections exceeds the "
                         f"{MAX_SECTIONS}-section limit")
    for i, s in enumerate(sections or []):
        _check_len(s.h, "section_h", f"{what} section {i+1} heading")
        _check_len(s.t, "section_t", f"{what} section {i+1} text")
        if s.prov and s.prov not in PROVENANCE:
            raise BriefError(f"{what} section {i+1}: prov {s.prov!r} must be "
                             f"one of {sorted(PROVENANCE)}")
        if s.tree:
            from .subtree import check_tree
            check_tree(s.tree, f"{what} section {i+1}")
        if s.cards or s.quiz:
            from .study import check_cards, check_quiz
            if sum(1 for x in (s.tree, s.cards, s.quiz) if x) > 1:
                raise BriefError(f"{what} section {i+1}: a section carries one of `tree`, "
                                 "`cards` or `quiz` — put each in its own section")
            check_cards(s.cards, f"{what} section {i+1}")
            check_quiz(s.quiz, f"{what} section {i+1}")
        if s.photos:
            from .photos import check_photos
            if any((s.tree, s.cards, s.quiz)):
                raise BriefError(f"{what} section {i+1}: a section carries one of `tree`, "
                                 "`cards`, `quiz` or `photos` — put each in its own section")
            check_photos(s.photos, f"{what} section {i+1}")
        if s.figures:
            from .figures import check_figures
            if any((s.tree, s.cards, s.quiz, s.photos)):
                raise BriefError(f"{what} section {i+1}: a section carries one of `tree`, "
                                 "`cards`, `quiz`, `photos` or `figures` — put each in its own section")
            check_figures(s.figures, f"{what} section {i+1}")
        if s.columns:
            from .columns import check_columns
            if any((s.tree, s.cards, s.quiz, s.photos, s.figures)):
                raise BriefError(f"{what} section {i+1}: a section carries one of `tree`, `cards`, "
                                 "`quiz`, `photos`, `figures` or `columns` — put each in its own section")
            check_columns(s.columns, f"{what} section {i+1}")
        if (warnings is not None and s.t and s.prov != "quoted"
                and (s.h or "").strip().lower() in PRIMARY_TEXT_HEADINGS):
            warnings.append(
                f"{what} section {i+1} is headed {s.h!r}, which reads as the "
                "source's own words — mark it prov:'quoted' only if it is a "
                "quote present in the material; otherwise head it for what it "
                "is (e.g. 'From your notes', prov:'notes')")


_TEXT_WARN = re.compile(r"^(.+) section \d+ is headed '([^']*)', which reads as")
_EMPTY_WARN = re.compile(r"^entity (\S+) \(.*\): no sections of its own")


def _collapse(warnings: list) -> list:
    """One line per new provenance / empty-element finding, not one per item
    (a Restatement axis can hold dozens)."""
    text, empty, out = [], [], []
    for w in warnings:
        m, e = _TEXT_WARN.match(w), _EMPTY_WARN.match(w)
        if m:
            text.append(m.group(1))
        elif e:
            empty.append(e.group(1))
        else:
            out.append(w)
    def ids(xs):
        return ", ".join(xs[:6]) + (f" and {len(xs) - 6} more" if len(xs) > 6 else "")
    if text:
        out.append(
            f"{len(text)} section(s) are headed like primary text ('Text', "
            f"'Quote'…) but not marked prov:'quoted' ({ids(text)}) — mark them "
            "quoted only if the words are a quote present in the material; "
            "otherwise head them for what they are (e.g. 'From your notes', "
            "prov:'notes')")
    if empty:
        out.append(
            f"{len(empty)} element page(s) have no sections of their own "
            f"({ids(empty)}) — each will list its concepts but not how it is "
            "satisfied; add sections from the material where it says")
    return out


def _check_refs(refs, doc_ids, what, warnings) -> None:
    for r in refs or []:
        if r not in doc_ids:
            warnings.append(f"{what}: source {r!r} is not in source_docs — "
                            "it will not be shown")


# A source's copy on the author's own computer: absolute (POSIX or a Windows
# drive) or under ~. No control characters, no URL schemes — it becomes a
# file:// URL only at click time, inside a copy opened from disk.
from ..drive_common import _ID as _DRIVE_ID  # noqa: E402
LOCAL_PATH = re.compile(r"^(?:/|~/|[A-Za-z]:[\\/])[^\x00-\x1f]{1,1000}$")


FILTER_OFF_RE = re.compile(r"^(entity|axis1|axis2|flags|lines|filter:[a-z0-9][a-z0-9-]{0,47})"
                           r"(:[A-Za-z0-9][A-Za-z0-9_.~-]{0,79})?$")
MAX_LINKED_FILES = 300


def _check_filters_off(b) -> None:
    if not isinstance(b.filters_off, list) or len(b.filters_off) > 200:
        raise BriefError("filters_off: a list of at most 200 filter keys")
    for k in b.filters_off:
        if not isinstance(k, str) or not FILTER_OFF_RE.match(k):
            raise BriefError(f"filters_off: {k!r} is not a filter key "
                             "('entity', 'axis1', 'lines', 'filter:<id>', "
                             "or one of those + ':<chip id>')")


def _check_linked_files(b) -> None:
    if not isinstance(b.linked_files, list) or len(b.linked_files) > MAX_LINKED_FILES:
        raise BriefError(f"linked_files: a list of at most {MAX_LINKED_FILES}")
    seen = set()
    for f in b.linked_files:
        if isinstance(f, dict) and f.get("kind") == "drive":      # a reference to a Drive file (drive_common): {id, kind, drive_id, name, share}
            if set(f) - {"id", "kind", "drive_id", "name", "share"} or not _DRIVE_ID.match(f.get("drive_id") or "") or not isinstance(f.get("share"), bool):
                raise BriefError("linked_files: a Drive entry is {id, kind:'drive', drive_id, name, share}")
            _check_id(f.get("id", ""), "linked file")
            if f["id"] in seen:
                raise BriefError(f"linked_files: duplicate id {f['id']!r}")
            seen.add(f["id"])
            _check_len(f.get("name", ""), "name", f"linked file {f['id']} name")
            continue
        if not isinstance(f, dict) or set(f) - {"id", "name", "local"}:
            raise BriefError("linked_files: each is {id, name, local}")
        _check_id(f.get("id", ""), "linked file")
        if f["id"] in seen:
            raise BriefError(f"linked_files: duplicate id {f['id']!r}")
        seen.add(f["id"])
        _check_len(f.get("name", ""), "name", f"linked file {f['id']} name")
        if not LOCAL_PATH.match(f.get("local") or ""):
            raise BriefError(f"linked file {f['id']}: local must be a full path")


def _check_sources(b) -> set:
    ids = set()
    for d in b.source_docs:
        if not isinstance(d, dict) or not d.get("id"):
            raise BriefError("source_docs: every entry needs an id")
        _check_id(d["id"], "source doc")
        _check_len(d.get("name", ""), "name", f"source doc {d['id']} name")
        u = d.get("url") or ""
        if u and not u.startswith("https://"):
            raise BriefError(f"source doc {d['id']}: url must be https://")
        loc = d.get("local") or ""
        if loc and not LOCAL_PATH.match(loc):
            raise BriefError(f"source doc {d['id']}: local must be a full path "
                             "to the file on this computer ('/…', '~/…' or "
                             "'C:\\…')")
        ids.add(d["id"])
    return ids


_PERSONA_KEYS = {"name", "prompt"}
# Words a prompt restating §0 cannot avoid: it has to say the companion works
# only from the user's own material.
_CLOSED_WORDS = ("only", "never")
_MATERIAL_WORDS = ("material", "notes", "outline", "sources", "§0")


def _check_persona(p, warnings) -> None:
    if not p:
        return
    if not isinstance(p, dict) or set(p) - _PERSONA_KEYS:
        raise BriefError("persona must be {name, prompt}")
    for k in _PERSONA_KEYS:
        if not isinstance(p.get(k, ""), str):
            raise BriefError(f"persona.{k} must be text")
    _check_len(p.get("name", ""), "name", "persona name")
    _check_len(p.get("prompt", ""), "persona_prompt", "persona prompt")
    low = (p.get("prompt") or "").lower()
    if not (any(w in low for w in _CLOSED_WORDS)
            and any(w in low for w in _MATERIAL_WORDS)):
        warnings.append("persona prompt does not restate the closed-system "
                        "rule (§0): say it answers only from the user's own "
                        "material and never adds outside facts")


STAR = "\u2605"


def clean_label(x) -> str:
    """A chip tag: one or two letters or digits, upper-cased, or the critical-case star ("" when none)."""
    x = str(x or "").strip()
    if x == STAR:
        return STAR
    return re.sub(r"[^0-9A-Za-z]", "", x)[:2].upper()


def tags_of(label, labels) -> list[str]:
    """The tags a chip wears: `label` (shorthand) then `labels`, cleaned, no repeats, at most two."""
    out: list[str] = []
    for x in [label] + list(labels or []):
        c = clean_label(x)
        if c and c not in out:
            out.append(c)
    out = out[:2]
    return sorted(out, key=lambda x: x != STAR)           # the critical star first


def _check_chip_labels(b) -> None:
    def one(owner, o):
        if not isinstance(o.summary, str) or len(o.summary) > 240:
            raise BriefError(f"{owner} summary: text of at most 240 characters")
        raw = ([o.label] if o.label else []) + list(o.labels or [])
        if len(raw) > 2 or any(clean_label(x) != x or not x for x in raw):
            raise BriefError(f"{owner} labels {raw!r}: at most two tags, each one or two letters or digits (or {STAR})")
    for e in b.entities:
        one(f"entity {e.id}", e)
    for ax in b.axes:
        for v in ax.values:
            one(f"axis value {v.id}", v)
    if not isinstance(b.chip_legend, list) or len(b.chip_legend) > 12:
        raise BriefError("chip_legend: a list of at most 12 {label, meaning}")
    seen = set()
    for r in b.chip_legend:
        if not isinstance(r, dict) or clean_label(r.get("label")) != r.get("label") or not r.get("label"):
            raise BriefError(f"chip_legend entry {r!r}: needs a label of one or two letters or digits")
        if r["label"] in seen:
            raise BriefError(f"chip_legend: label {r['label']!r} appears twice")
        seen.add(r["label"])
        if len(str(r.get("meaning") or "")) > 60:
            raise BriefError(f"chip_legend {r['label']}: meaning is at most 60 characters")


def _check_unit_numbers(acts) -> None:
    """Act.number: a whole number 0 or more, unique in the page; a unit without
    one keeps its place + 1, which must not be another unit's number (refused,
    never renumbered behind the author's back). Order is free: 1, 2, 3, 4, 6, 8, 9."""
    if all(a.number is None for a in acts):
        return
    seen: dict = {}
    for i, a in enumerate(acts):
        n = a.number
        if n is not None and (isinstance(n, bool) or not isinstance(n, int) or n < 0):
            raise BriefError(f"unit {i} ({a.label!r}): number must be a whole number, 0 or more (got {n!r})")
        if n is not None and n in seen:
            raise BriefError(f"unit number {n} is used twice: unit {seen[n]} ({acts[seen[n]].label!r}) and "
                             f"unit {i} ({a.label!r}). Every unit needs its own number.")
        if n is not None:
            seen[n] = i
    for i, a in enumerate(acts):
        if a.number is None and (i + 1) in seen:
            j = seen[i + 1]
            raise BriefError(f"unit {i} ({a.label!r}) has no number of its own, so it would be {i + 1} by its place, "
                             f"but unit {j} ({acts[j].label!r}) is numbered {i + 1}. Give unit {i} a number "
                             f"(set_units update [{{act: {i}, number: …}}]) or change unit {j}'s.")


def _check_stages(b) -> None:
    """Brief.stages: [{label, summary?, from}] in unit order. The first starts at unit 0; each `from` is a unit index,
    never before the one above it (two stages may share a start only when a unit was taken out in edit mode: the
    emptied one shows nothing). nest_numbers: true or false. Horizontal timelines only."""
    if not isinstance(b.nest_numbers, bool):
        raise BriefError("nest_numbers: must be true or false")
    if b.nest_numbers and b.mode != "lanes":
        raise BriefError("nest_numbers needs mode 'lanes' (an outline numbers by its tree already)")
    st = b.stages
    if not st:
        if st not in ([], None):
            raise BriefError("stages: must be a list")
        return
    if not isinstance(st, list):
        raise BriefError("stages: must be a list")
    if b.mode != "lanes":
        raise BriefError("stages need mode 'lanes' (a horizontal timeline)")
    prev = -1
    for i, s in enumerate(st):
        if not isinstance(s, dict) or set(s) - {"label", "summary", "from"}:
            raise BriefError(f"stage {i + 1}: must be {{label, summary?, from}}")
        if not isinstance(s.get("label"), str) or not s["label"].strip():
            raise BriefError(f"stage {i + 1}: needs a label")
        _check_len(s["label"], "label", f"stage {i + 1} label")
        if not isinstance(s.get("summary", ""), str):
            raise BriefError(f"stage {i + 1}: summary must be text")
        _check_len(s.get("summary", ""), "summary", f"stage {i + 1} summary")
        f = s.get("from")
        if isinstance(f, bool) or not isinstance(f, int) or not 0 <= f <= len(b.acts):
            raise BriefError(f"stage {i + 1} ({s['label']!r}): from must be a unit index, 0-{len(b.acts) - 1} (got {f!r})")
        if i == 0 and f != 0:
            raise BriefError(f"stage 1 ({s['label']!r}) must start at unit 0, or the first units have no stage")
        if f < prev:
            raise BriefError(f"stage {i + 1} ({s['label']!r}) starts at unit {f}, before the stage above it ({prev})")
        prev = f


def stage_spans(b) -> list:
    """[(stage, first unit, last unit)] for every stage that covers at least one unit."""
    st, n, out = b.stages or [], len(b.acts), []
    for i, s in enumerate(st):
        a0, a1 = s["from"], (st[i + 1]["from"] if i + 1 < len(st) else n) - 1
        if a0 <= a1 and a0 < n:
            out.append((s, a0, min(a1, n - 1)))
    return out


def settle_unit_numbers(acts: list) -> bool:
    """Stored acts (dicts) after units were added or taken out in edit mode: a unit with no number whose place + 1
    is now another unit's number takes the number the page showed it with (unit_no.HEAD_JS: the next free one), so
    the page still builds and its numbers do not move. True when one was given."""
    if not any(isinstance(a, dict) and a.get("number") is not None for a in acts):
        return False
    used, changed = {a["number"] for a in acts if isinstance(a, dict) and a.get("number") is not None}, False
    for i, a in enumerate(acts):
        if not isinstance(a, dict) or a.get("number") is not None:
            continue
        n = i + 1
        while n in used:
            n += 1
        used.add(n)
        if n != i + 1:
            a["number"], changed = n, True
    return changed


def validate_brief(b: Brief) -> list[str]:
    """Raise BriefError on hard violations; return soft warnings."""
    warnings = []
    if not (b.title or "").strip():
        raise BriefError("title is required")
    _check_len(b.title, "title", "title")
    _check_len(b.subject, "subject", "subject")
    _check_len(b.overview_html, "overview_html", "overview_html")
    _check_len(b.entity_axis_label, "label", "entity_axis_label")
    _check_len(b.entity_axis_singular, "singular", "entity_axis_singular")
    _check_len(b.node_noun, "node_noun", "node_noun")
    _check_len(b.owner_name, "owner", "owner_name")
    _check_len(b.owner_email, "owner", "owner_email")
    if b.study_plan:
        from .plan_check import check_plan
        check_plan(None, b.study_plan)                       # fields, dates, the why's size and the signal; nodes are checked where the nodes are
    _check_persona(b.persona, warnings)
    # No upper bound: the engine builds bands in a runtime loop over PHASE_META
    # and takes each band's colour from its own entry, so it renders as many as
    # the brief carries. A course with eleven units gets eleven bands.
    # A System may be one system for the whole outline, a Memory Blueprint
    # one building: one unit.
    if len(b.acts) < (1 if (solar_style(b) or building_view(b) or world_view(b)) else 2):
        raise BriefError(f"{len(b.acts)} acts: a timeline needs at least 2 "
                         "(with one band there is no periodization to show)")
    _check_chip_labels(b)
    for flag in ("line_filter", "chip_filters"):
        if not isinstance(getattr(b, flag), bool):
            raise BriefError(f"{flag}: must be true or false")
    if b.mode not in MODES:
        raise BriefError(f"mode {b.mode!r}: must be one of {MODES}")
    if b.layout not in LAYOUTS:
        raise BriefError(f"layout {b.layout!r}: must be one of {LAYOUTS}")
    if b.tree_lines not in TREE_LINES:
        raise BriefError(f"tree_lines {b.tree_lines!r}: must be one of {TREE_LINES}")
    if not isinstance(b.chip_tip_summaries, bool):
        raise BriefError(f"chip_tip_summaries {b.chip_tip_summaries!r}: must be true or false")
    if not isinstance(b.ink_considerations, bool):
        raise BriefError(f"ink_considerations {b.ink_considerations!r}: must be true or false")
    if not isinstance(b.ink_names, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in b.ink_names.items()):
        raise BriefError("ink_names: must be {name: short name}")
    from .ink_checklists import check as _check_ck
    _check_ck(b.ink_checklists)
    from .exam_mode import check as _check_exam
    _check_exam(b.exam)
    if b.exam:
        from .exam_balance import check_factor_chips
        check_factor_chips(b.exam, {getattr(e, "id", None) or (e.get("id") if isinstance(e, dict) else None) for e in b.entities or []}
                           | {(v.get("id") if isinstance(v, dict) else getattr(v, "id", None)) for a in b.axes or [] for v in (a.get("values") if isinstance(a, dict) else getattr(a, "values", None)) or []})
    if not isinstance(b.extend, bool):
        raise BriefError(f"extend {b.extend!r}: must be true or false")
    if b.outcomes not in OUTCOME_LAYOUTS:
        raise BriefError(f"outcomes {b.outcomes!r}: must be one of {OUTCOME_LAYOUTS}")
    if b.unit_numbers not in UNIT_NUMBERS:
        raise BriefError(f"unit_numbers {b.unit_numbers!r}: must be one of {UNIT_NUMBERS[1:]}")
    if not isinstance(b.unit_numbers_at, int) or isinstance(b.unit_numbers_at, bool) or b.unit_numbers_at < 0:
        raise BriefError("unit_numbers_at: must be a whole number of milliseconds")
    if b.outcomes == "beside" and b.mode != "outline":
        raise BriefError("outcomes 'beside' needs mode 'outline': outcomes are "
                         "the leaves of an outline's tree")
    if b.layout == "tree" and b.mode != "outline":
        raise BriefError("layout 'tree' needs mode 'outline': a tree is drawn "
                         "from the nodes' parents")
    if b.hub_look not in HUB_LOOKS:
        raise BriefError(f"hub_look {b.hub_look!r}: must be one of {HUB_LOOKS} (the Star chart "
                         "look or the System look)")
    if b.palace_view not in PALACE_VIEWS:
        raise BriefError(f"palace_view {b.palace_view!r}: must be one of {PALACE_VIEWS} (the Star "
                         "chart is a look of a System now: mode 'outline', layout 'solar')")
    if b.palace_view != "city" and b.mode != "palace":
        raise BriefError(f"palace_view {b.palace_view!r} needs mode 'palace': the Memory Blueprint "
                         "is a Memory Palace view")
    if b.layout == "solar" and b.mode != "outline":
        raise BriefError("layout 'solar' needs mode 'outline': a solar system is "
                         "drawn from the nodes' parents (a unit's top concept is "
                         "its sun)")
    _check_placement(b, warnings)
    _check_card_size(b)
    from .lanes import check_lines
    check_lines(b, warnings)
    from .palace import check_palace
    check_palace(b, warnings)
    from .building_schema import check_building
    check_building(b, warnings)
    if b.world and not world_view(b):
        raise BriefError("world needs mode 'palace' and palace_view 'world': it is the Memory Atlas's places")
    if world_view(b):
        from .world_plan import validate as _vw
        try:
            _vw(b.world)
        except ValueError as e:
            raise BriefError(str(e))
    if b.mode == "outline" and b.columns == 3:
        warnings.append(
            "outline mode with 3 columns: depth has nowhere to spread — "
            "5 columns give a hub's children their own lanes")
    if b.columns not in COL_SETS:
        raise BriefError(f"columns={b.columns}: engine grids are 3 or 5 columns")
    if len(b.axes) > 2:
        raise BriefError("at most 2 extra filter axes (plus the entity axis)")
    if len(b.entities) > MAX_ENTITIES:
        raise BriefError(f"at most {MAX_ENTITIES} entities")
    if not b.entities:
        warnings.append("no entities defined — cards will carry no chips")
    _check_id(b.timeline_id, "timeline")
    _check_hex(b.accent, "accent", None)
    doc_ids = _check_sources(b)
    _check_filters_off(b)
    _check_linked_files(b)
    if not isinstance(b.autolink, list) or set(b.autolink) - {"char", "env", "theme"}:
        raise BriefError("autolink: a list drawn from 'char', 'env', 'theme'")
    if not isinstance(b.autolink_overview, bool):
        raise BriefError("autolink_overview: must be true or false")

    seen = {}                                   # id -> where it lives, so a collision names the slot that holds it
    for i, e in enumerate(b.entities):
        _check_id(e.id, "entity")
        if e.id in seen:
            raise BriefError(f"duplicate entity id {e.id!r}")
        seen[e.id] = "the entity list"
        _check_len(e.name, "name", f"entity {e.id} name")
        _check_len(e.role, "role", f"entity {e.id} role")
        _check_len(e.symbol_svg, "symbol_svg", f"entity {e.id} symbol_svg")
        _check_sections(e.sections, f"entity {e.id}", warnings)
        _check_refs(e.sources, doc_ids, f"entity {e.id}", warnings)
        for a in e.aliases:
            _check_len(a, "name", f"entity {e.id} alias")
        if b.mode == "outline" and not any(s.t for s in e.sections):
            # ALTO-015: the page then shows only the concept list.
            warnings.append(
                f"entity {e.id} ({e.name}): no sections of its own — its page "
                "will list its concepts but not how it is satisfied; add "
                "sections from the material if it says")
        e.color = _check_hex(e.color or None, f"entity {e.id}",
                             ENTITY_PALETTE[i % len(ENTITY_PALETTE)])
    for slot, ax in enumerate(b.axes, 1):
        _check_len(ax.label, "label", "axis label")
        _check_len(ax.singular, "singular", "axis singular")
        if ax.filter is not None and not isinstance(ax.filter, bool):
            raise BriefError(f"axis {ax.label!r}: filter must be true, false or omitted")
        _check_refs(ax.sources, doc_ids, f"axis {ax.label!r}", warnings)
        _check_len(ax.nav_label, "label", f"axis {ax.label!r} nav_label")
        _check_sections(ax.index_sections, f"axis {ax.label!r} index", warnings)
        if ax.cite_link:
            u = ax.cite_link.get("url") or ""
            if not u.startswith("https://") or "{p}" not in u:
                raise BriefError(f"axis {ax.label!r}: cite_link.url must be an "
                                 "https:// template containing {p}")
            if not isinstance(ax.cite_link.get("sections", {}), dict):
                raise BriefError(f"axis {ax.label!r}: cite_link.sections must map "
                                 "chapter numbers to section ids")
        for v in ax.values:
            _check_id(v.id, f"axis {ax.label!r} value")
            if v.id in seen:
                raise BriefError(f"axis value id {v.id!r} (axis slot {slot}, {ax.label!r}) collides with another id: "
                                 f"{seen[v.id]} already holds it")
            seen[v.id] = f"axis slot {slot} ({ax.label!r})"
            _check_len(v.name, "name", f"axis value {v.id} name")
            _check_len(v.role, "role", f"axis value {v.id} role")
            _check_len(v.symbol_svg, "symbol_svg", f"axis value {v.id} symbol_svg")
            _check_sections(v.sections, f"axis value {v.id}", warnings)
            _check_deadlines(v.deadlines, f"axis value {v.id}")
            _check_refs(v.sources, doc_ids, f"axis value {v.id}", warnings)
            for a in v.aliases:
                _check_len(a, "name", f"axis value {v.id} alias")
            if v.cite and not isinstance(v.cite, dict):
                raise BriefError(f"axis value {v.id}: cite must be {{ch?, p?, note?}}")
            if set(v.cite) - {"ch", "p", "note", "short"}:
                raise BriefError(f"axis value {v.id}: cite keys are ch, p, note, short")
    for i, a in enumerate(b.acts):
        if a.id:
            _check_id(a.id, f"act {i+1}")
        _check_len(a.label, "label", f"act {i+1} label")
        _check_len(a.short, "short", f"act {i+1} short")
        _check_len(a.summary, "summary", f"act {i+1} summary")
        a.color = _check_hex(a.color or None, f"act {i+1}",
                             PALETTE[i % len(PALETTE)])
        if not a.short:
            a.short = a.label.title()
    _check_unit_numbers(b.acts)
    _check_stages(b)
    if not isinstance(b.flags, list) or len(b.flags) > MAX_FLAGS:
        raise BriefError(f"flags: a list of at most {MAX_FLAGS} {{id, name}}")
    flag_ids = set()
    for fl in b.flags:
        if not isinstance(fl, dict):
            raise BriefError("flags: each flag is {id, name}")
        _check_id(fl.get("id", ""), "flag")
        if fl["id"] in flag_ids:
            raise BriefError(f"duplicate flag id {fl['id']!r}")
        flag_ids.add(fl["id"])
        if not (fl.get("name") or "").strip():
            raise BriefError(f"flag {fl['id']}: needs a name")
        _check_len(fl["name"], "flag_name", f"flag {fl['id']} name")
    if len(b.filters) > 2:
        raise BriefError("at most 2 filters (the engine has two filter slots)")
    f_ids, f_sources = set(), set()
    for f in b.filters:
        _check_id(f.id, "filter")
        if f.id in f_ids:
            raise BriefError(f"duplicate filter id {f.id!r}")
        f_ids.add(f.id)
        _check_len(f.label, "label", f"filter {f.id} label")
        if f.source not in FILTER_SOURCES:
            raise BriefError(f"filter {f.id}: source {f.source!r} must be one "
                             f"of {FILTER_SOURCES}")
        if f.source != "custom":
            if f.source in f_sources:
                raise BriefError(f"two filters share source {f.source!r}")
            f_sources.add(f.source)
            if f.values:
                raise BriefError(f"filter {f.id}: values are only for "
                                 "source 'custom' — derived sources mirror "
                                 "the axis they name")
        if f.source == "entity" and not b.entities:
            raise BriefError(f"filter {f.id}: source 'entity' needs entities")
        if f.source == "axis1" and len(b.axes) < 1:
            raise BriefError(f"filter {f.id}: source 'axis1' needs an extra axis")
        if f.source == "axis2" and len(b.axes) < 2:
            raise BriefError(f"filter {f.id}: source 'axis2' needs two extra axes")
        if f.source == "custom":
            if not 2 <= len(f.values) <= 10:
                raise BriefError(f"filter {f.id}: custom filters need 2-10 values")
            v_ids = set()
            for v in f.values:
                _check_id(v.id, f"filter {f.id} value")
                if v.id in v_ids:
                    raise BriefError(f"filter {f.id}: duplicate value {v.id!r}")
                v_ids.add(v.id)
                _check_len(v.name, "name", f"filter {f.id} value {v.id} name")
        if f.replace_nav and f.source in ("acts", "coverage", "custom"):
            warnings.append(f"filter {f.id}: replace_nav has no effect for "
                            f"source {f.source!r} (nothing to replace)")
        # A filter that mirrors the act bands or the (still-navigable) entity
        # chips re-expresses a dimension already on screen — a cross-cutting
        # filter (coverage, a custom dimension, an era) helps more.
        if f.source == "acts" or (f.source == "entity" and not f.replace_nav):
            mirror = "the act bands" if f.source == "acts" else "the nav chips"
            warnings.append(
                f"filter {f.id}: source {f.source!r} mostly repeats {mirror} — "
                f"a cross-cutting filter (e.g. 'coverage' or a custom dimension) "
                f"would add more than a dimension already on screen")
    rel_keys = set()
    non_spine = 0
    for r in b.relations:
        _check_id(r.key, "relation")
        if r.key in rel_keys:
            raise BriefError(f"duplicate relation key {r.key!r}")
        rel_keys.add(r.key)
        if r.key != "spine":
            # Non-spine relations get distinct palette colors by default —
            # the line renderer's merge/de-overlap legibility ("cross-colour
            # parallels stay clearly distinct", and a merged ride is only
            # readable as a separate line past its fork when it has its own
            # color) assumes relation types are distinguishable. Offset past
            # the entity assignments so lines and chips don't pool colors.
            ents = {e.id: e for e in b.entities}
            if r.entity and r.entity not in ents:
                # Relations arrive in create_timeline, entities after it.
                warnings.append(f"relation {r.key}: entity {r.entity!r} is not "
                                "on the entity axis (yet) — its lines keep a "
                                "palette color until it is")
            follows = ents.get(r.entity or r.key)
            if r.color:
                _check_hex(r.color, f"relation {r.key}", None)
            elif follows is not None:
                r.color = follows.color
            else:
                r.color = PALETTE[(len(b.entities) + non_spine) % len(PALETTE)]
            non_spine += 1
    if "spine" not in rel_keys:
        warnings.append("no 'spine' relation — the neutral main-thread line "
                        "style is unused")
    return _collapse(warnings)


def _check_card_size(b: Brief) -> None:
    cs = b.card_size
    if not isinstance(cs, dict):
        raise BriefError("card_size: must be an object {node id: {w, h}}")
    for nid, v in cs.items():
        if not isinstance(v, dict) or not v or set(v) - {"w", "h"}:
            raise BriefError(f"card_size {nid}: must be {{w, h}} (either or both)")
        for key, (lo, hi) in (("w", CARD_SIZE_W), ("h", CARD_SIZE_H)):
            x = v.get(key)
            if x is not None and (isinstance(x, bool) or not isinstance(x, (int, float)) or not lo <= x <= hi):
                raise BriefError(f"card_size {nid}: {key} must be a number from {lo} to {hi}, not {x!r}")


def _check_placement(b: Brief, warnings: list[str]) -> None:
    """The shape of the placement hints: each is a known key with a value the
    layout can use. Which nodes they name is checked once the nodes are known
    (_validate_outline_tree); a typo'd key fails here, loudly, because a hint
    that silently does nothing looks exactly like one that worked."""
    pl = b.placement
    if not isinstance(pl, dict):
        raise BriefError("placement: must be an object {node id: {hint: value}}")
    if not pl:
        return
    if b.mode == "palace":
        for nid, hints in pl.items():
            if isinstance(hints, dict) and hints.get("shape") is not None:
                from .palace_claim import check_shape
                check_shape(hints["shape"], f"placement {nid}: shape")          # BriefError: a footprint a node stands on
            if (not isinstance(hints, dict) or set(hints) - {"lot", "fno", "out", "shape"} or not isinstance(hints.get("lot", ""), str)
                    or not (hints.get("fno") is None or (isinstance(hints["fno"], int) and not isinstance(hints["fno"], bool)
                                                         and 2 <= hints["fno"] <= 250))):
                raise BriefError(f"placement {nid}: a Memory Palace places a building by "
                                 "{\"lot\": \"<block>.<lot>\"}; a tower's floor may also carry "
                                 "{\"fno\": its real floor number} and {\"out\": true} (let out of the tower); "
                                 "a building may carry {\"shape\": {x, y, a, w, h, r}} instead (the footprint of a background building it stands on)")
        return
    if b.mode != "outline":
        raise BriefError("placement needs mode 'outline': it positions the "
                         "cards of a tree")

    def number(nid, key, v, lo, hi):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise BriefError(f"placement {nid}: {key} must be a number from "
                             f"{lo} to {hi}, not {v!r}")

    for nid, hints in pl.items():
        if not isinstance(hints, dict):
            raise BriefError(f"placement {nid}: must be an object of hints, "
                             f"e.g. {{\"arrange\": \"row\"}}")
        for key, v in hints.items():
            if key not in PLACE_KEYS:
                raise BriefError(f"placement {nid}: unknown hint {key!r}; use "
                                 f"one of {', '.join(PLACE_KEYS)}")
            if key == "arrange" and v not in ARRANGEMENTS:
                raise BriefError(f"placement {nid}: arrange {v!r} must be one "
                                 f"of {ARRANGEMENTS}")
            elif key == "x":
                number(nid, key, v, 0, PLACE_WORLD_W)
            elif key in ("dx", "dy"):
                number(nid, key, v, -PLACE_MAX_SHIFT, PLACE_MAX_SHIFT)
            elif key == "y":
                number(nid, key, v, 0, PLACE_MAX_Y)
            elif key in ("w", "child_w"):
                number(nid, key, v, *PLACE_WIDTHS)
            elif key in ("shift", "slide"):
                # [dx, dy]: a card dragged on the page (manual edit mode). It
                # and its progeny move after the unit is laid out (shift), or
                # it alone, slid along its line (slide); nothing else in the
                # unit moves but what makes room.
                if not isinstance(v, (list, tuple)) or len(v) != 2:
                    raise BriefError(f"placement {nid}: {key} must be [dx, dy]")
                number(nid, f"{key} dx", v[0], -PLACE_WORLD_W, PLACE_WORLD_W)
                number(nid, f"{key} dy", v[1], -PLACE_MAX_Y, PLACE_MAX_Y)
            elif key == "at":
                # [x, y]: where the owner's page showed the card (manual edit mode), before its own and its
                # ancestors' shift: x on the board, y down from its unit's top. It stands in for the place the
                # layout would give it, so a rebuild lands it where the page showed it (B-1204-EDITDRAG).
                # [x, y, dx, dy]: and the shifts it had there (a card still at them is placed, not moved again)
                if not isinstance(v, (list, tuple)) or len(v) not in (2, 4):
                    raise BriefError(f"placement {nid}: at must be [x, y] or [x, y, dx, dy]")
                number(nid, "at x", v[0], -PLACE_WORLD_W, 2 * PLACE_WORLD_W)
                number(nid, "at y", v[1], -PLACE_MAX_Y, PLACE_MAX_Y)
                for q in v[2:]:
                    number(nid, "at shift", q, -PLACE_MAX_Y, PLACE_MAX_Y)
            elif key == "line_from" and v is not None and not isinstance(v, str):
                raise BriefError(f"placement {nid}: line_from must be a card id (or null to remove it)")
            elif key == "float" and not isinstance(v, bool):
                raise BriefError(f"placement {nid}: float must be true or false")
            elif key in ("order", "tier") and (isinstance(v, bool) or not isinstance(v, int) or v < 1):
                raise BriefError(f"placement {nid}: {key} must be a whole number "
                                 "from 1" + (" (first among its siblings)" if key == "order"
                                             else " (the first line of its parent's row)"))
    if b.layout in ("flow", "solar") and any(set(h) - {"order", "line_from"} for h in pl.values()):
        warnings.append(f"placement: layout is {b.layout!r}, which ignores everything "
                        "but `order` — use layout 'auto' or 'tree' to see the rest")


def _validate_outline_tree(b: Brief, nodes: list[Node]) -> list[str]:
    """Outline mode's containment tree: every hard rule the geometry depends on.

    Returns soft warnings; raises BriefError on anything that would produce a
    page that cannot be laid out or read.

    A dangling parent is only a *warning* here on purpose. `add_nodes` is an
    idempotent batch upsert, so a child legitimately arrives before its parent
    during an interview; it becomes a hard failure at build time, in
    verify_data, once the node set is final. That is the same split
    `add_connections` already uses for act coverage.
    """
    warnings: list[str] = []
    ids = {n.id for n in nodes}
    by_id = {n.id: n for n in nodes}

    stray = sorted(set(b.placement or {}) - ids)
    if stray:
        warnings.append("placement names " + ", ".join(stray[:6])
                        + (" …" if len(stray) > 6 else "")
                        + ": not nodes in this one, so ignored")

    for k, h in (b.placement or {}).items():
        lf = h.get("line_from") if isinstance(h, dict) else None
        if lf and (lf == k or lf not in ids):
            warnings.append(f"placement {k}: line_from {lf!r} is "
                            + ("the card itself" if lf == k else "not a node in this one")
                            + ", so the normal line is drawn")
    for n in nodes:
        if not n.parent:
            continue
        if n.parent == n.id:
            raise BriefError(f"node {n.id}: parent is itself")
        if n.parent not in ids:
            warnings.append(
                f"node {n.id}: parent {n.parent!r} is not a node yet — add it "
                "before building")
            continue
        if by_id[n.parent].act != n.act:
            raise BriefError(
                f"node {n.id} (unit {n.act + 1}) has parent {n.parent!r} "
                f"(unit {by_id[n.parent].act + 1}). A concept and its "
                "sub-concepts live in the same unit — a different family of "
                "concepts gets its own unit")

    # Cycles. Walk each chain to its end; revisiting a node inside one walk is
    # a loop, and a loop makes depth and layout meaningless.
    for n in nodes:
        seen, cur = {n.id}, n
        while cur.parent and cur.parent in by_id:
            if cur.parent in seen:
                raise BriefError(
                    f"node {n.id}: parent chain loops back on itself "
                    f"({' → '.join(list(seen)[:4])}). A concept cannot "
                    "contain one of its own ancestors")
            seen.add(cur.parent)
            cur = by_id[cur.parent]

    # Exactly one root per band — the hub the rest of the band radiates from.
    # (A System may have several: each root is a sun of its own, and the
    # numbers go 2.a, 2.b under the unit — numbering.path_numbers.)
    roots_by_act: dict[int, list[str]] = {}
    for n in nodes:
        if not n.parent:
            roots_by_act.setdefault(n.act, []).append(n.id)
    acts_with_nodes = {n.act for n in nodes}
    for act_i in range(len(b.acts)):
        roots = roots_by_act.get(act_i, [])
        label = b.acts[act_i].short or b.acts[act_i].label
        if act_i not in acts_with_nodes:
            # Nothing authored for this unit yet. During an interview the units
            # fill one at a time, so demanding a hub here would reject every
            # add_nodes call until the last one. The empty unit is caught at
            # build instead, by verify_data's act-coverage gate.
            continue
        if not roots:
            raise BriefError(
                f"unit {act_i + 1} ({label!r}) has no top-level concept — "
                "every unit needs exactly one hub with no parent")
        if len(roots) > 1 and b.layout != "solar":
            raise BriefError(
                f"unit {act_i + 1} ({label!r}) has {len(roots)} top-level "
                f"concepts ({', '.join(sorted(roots)[:4])}) — a unit has one "
                "hub. Give each its own unit, or make the others its "
                "sub-concepts")
    if b.layout == "solar":
        _check_solar_depth(b, nodes)
    return warnings


def building_view(b) -> bool:
    """True for a Memory Blueprint (a Memory Palace in its "building" view): one building's blueprint and first-person view."""
    return getattr(b, "mode", "") == "palace" and getattr(b, "palace_view", "city") == "building"


def world_view(b) -> bool:
    """True for a Memory Atlas (a Memory Palace in its "world" view): the world map, cards on countries, no first-person view."""
    return getattr(b, "mode", "") == "palace" and getattr(b, "palace_view", "city") == "world"


def solar_style(b) -> str:
    """"orbit" for a System (an outline laid out 'solar': both its looks
    draw the one orbit plan), "" for anything else."""
    if getattr(b, "mode", "") == "outline" and getattr(b, "layout", "") == "solar":
        return "orbit"
    return ""


def migrate_brief(d: dict) -> tuple[dict, dict]:
    """A stored brief as this version reads it: (the brief, what it set aside).

    Star chart was a Memory Palace view in 1.9.105 (mode 'palace' + palace_view
    'stars'); it is now the Star chart look of a System. Such a brief
    loads as mode 'outline' + layout 'solar', look 'stars' — its nodes,
    parents, flags, sections, entities, axes, sources are all in the brief or
    beside it and are kept as they are; the numbers become path-style. What an
    outline cannot hold — the palace's city data and its lot / floor placement
    — is returned in the second value (the caller keeps it beside the brief,
    never discards it); an outline's own settings that convert_timeline had
    parked in `stash` come back. hub_style and stash are dropped from every
    brief (hub_style 'spoke' becomes the System look, as does 1.9.108's
    hub_look 'plain'); palace_view is kept as it
    is ("city", "building" — 1.9.107's Memory Blueprint) except the old "stars",
    which goes with the migration. The input is not changed."""
    if not isinstance(d, dict):
        return d, {}
    out = dict(d)
    aside: dict = {}
    legacy = {k: out.pop(k) for k in LEGACY_KEYS if k in out}
    stash = legacy.get("stash") if isinstance(legacy.get("stash"), dict) else {}
    if isinstance(stash.get("palace"), dict) and stash["palace"]:
        aside["stash_palace"] = stash["palace"]          # a city convert_timeline had set aside
    if out.get("palace_view") == "stars":
        legacy["palace_view"] = out.pop("palace_view")
    if out.get("mode") == "palace" and legacy.get("palace_view") == "stars":
        back = stash.get("outline") if isinstance(stash.get("outline"), dict) else {}
        pal = out.pop("palace", None)
        if pal:
            aside["palace"] = pal
        pl = out.pop("placement", None) or {}
        keep = {k: {"order": h["order"]} for k, h in pl.items()
                if isinstance(h, dict) and isinstance(h.get("order"), int) and not isinstance(h.get("order"), bool)
                and h["order"] >= 1}
        rest = {k: {x: y for x, y in h.items() if x != "order"} for k, h in pl.items() if isinstance(h, dict)}
        rest = {k: h for k, h in rest.items() if h}
        if rest:
            aside["placement"] = rest
        for k in ("tree_lines", "outcomes", "placement"):
            if k in back:
                out[k] = back[k]
        if keep:
            out["placement"] = {**(out.get("placement") or {}), **keep}
        out["mode"] = "outline"
        out["layout"] = "solar"
        out["hub_look"] = "stars"
        aside["from"] = "palace stars view (1.9.105 Star chart)"
    elif legacy.get("hub_style") == "spoke" and "hub_look" not in out:
        out["hub_look"] = "hub"
    if out.get("hub_look") == "plain":
        out["hub_look"] = "hub"                           # 1.9.108's still look: now the System look
    return out, aside


def migrate_doc(doc):
    """A stored timeline document with its brief migrated (migrate_brief).
    Whatever the brief set aside is kept on the document under "legacy" — a
    later save writes it back, so nothing the user had is lost. A document
    that needs nothing is returned as it is (same object)."""
    if not isinstance(doc, dict) or not isinstance(doc.get("brief"), dict):
        return doc
    if not any(k in doc["brief"] for k in LEGACY_KEYS) and doc["brief"].get("palace_view") != "stars":
        return doc
    brief, aside = migrate_brief(doc["brief"])
    out = {**doc, "brief": brief}
    if aside:
        legacy = dict(out.get("legacy") or {})
        for k, v in aside.items():
            legacy.setdefault(k, v)
        out["legacy"] = legacy
    return out


def _check_solar_depth(b: Brief, nodes: list[Node]) -> None:
    """A solar outline has four levels — sun, planets, moons, satellites. A
    concept deeper than a satellite has nothing to orbit as, and flattening it
    would quietly change the outline, so it is the author's to restructure."""
    by_id = {n.id: n for n in nodes}
    deep = []
    for n in nodes:
        chain, cur = [n.id], n
        while cur.parent and cur.parent in by_id and len(chain) <= len(nodes):
            cur = by_id[cur.parent]
            chain.append(cur.id)
        if len(chain) > len(SOLAR_ROLES):
            deep.append(list(reversed(chain)))
    if deep:
        deep.sort(key=lambda c: (-len(c), c))
        path = " → ".join(deep[0])
        more = (f" ({len(deep)} concepts are that deep: "
                + ", ".join(c[-1] for c in deep[:6]) + (" …" if len(deep) > 6 else "") + ")"
                if len(deep) > 1 else "")
        raise BriefError(
            f"node {deep[0][-1]} is {len(deep[0])} levels deep ({path}), but a System "
            "layout has four: a unit's top concept is the sun, its children planets, "
            "theirs moons, theirs satellites" + more + ". Restructure the outline — "
            f"move {deep[0][-1]} up under {deep[0][-3]} (or higher), give its branch a "
            "unit of its own, or use layout 'tree'")



# ── cited authorities ───────────────────────────────────────────────────────
# A law outline's notes cite statutes and court rules by name ("28 U.S.C. §
# 1367", "Rule 4(h)"). Each one belongs on the timeline as a section of its
# own (guide §C3). This finds the explicit citations so that, as more notes come
# in, the ones that have no section yet are named in the build/add_nodes
# warnings and the next step is obvious. A bare "§ 8A" names no source, so it
# is not matched.
_USC_CITE = re.compile(
    r"\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?\s*(?:§§?|sec(?:tion)?s?\.?)\s*"
    r"(\d+[A-Za-z]?)((?:\s*(?:,|&|and)\s*\d+[A-Za-z]?(?![\dA-Za-z]|\s*U\.?\s?S\.?\s?C))*)")
_RULE_CITE = re.compile(
    r"\b(?:Federal |Fed\.\s?R\.\s?Civ\.\s?P\.\s?|FRCP\s)Rule\s(\d+[A-Z]?)((?:\([a-z0-9]+\))*)"
    r"|\bRule\s(\d+[A-Z]?)((?:\([a-z0-9]+\))*)"
    r"|\bFed\.\s?R\.\s?Civ\.\s?P\.\s?(\d+[A-Z]?)((?:\([a-z0-9]+\))*)")


def _auth_key(text: str) -> str:
    t = re.sub(r"\s+", " ", (text or "").lower()).strip()
    t = re.sub(r"fed\.?\s?r\.?\s?civ\.?\s?p\.?\s?", "rule ", t)
    t = re.sub(r"\bfederal rule( of civil procedure)?\s", "rule ", t)
    t = re.sub(r"(\d+)\s*u\.?\s?s\.?\s?c\.?\s*§§?\s*", r"\1 u.s.c. § ", t)
    return t.replace("rule  ", "rule ").strip()


def cited_authorities(b: Brief, nodes: list) -> dict:
    """{display cite: [node ids]} for each explicitly cited statute section or
    rule that no axis value names (by name or alias) and no covered value
    contains or extends — Rule 12(b)(6) is covered by "Rule 12(b)", and Rule 4
    by any "Rule 4(x)"."""
    have = set()
    for ax in b.axes:
        for v in ax.values:
            have.add(_auth_key(v.name))
            have.update(_auth_key(a) for a in v.aliases)
    for e in b.entities:
        have.add(_auth_key(e.name))
        have.update(_auth_key(a) for a in e.aliases)

    def covered(key: str) -> bool:
        for h in have:
            if h == key or h.startswith(key + "(") or key.startswith(h + "("):
                return True
        return False

    found: dict = {}
    for n in nodes:
        text = " ".join([n.title or "", n.desc or ""]
                        + [f"{s.h} {s.t}" for s in n.sections])
        text = re.sub(r"<[^>]+>", " ", text)
        for m in _USC_CITE.finditer(text):
            title = m.group(1)
            nums = [m.group(2)] + re.findall(r"\d+[A-Za-z]?", m.group(3) or "")
            for num in nums:
                cite = f"{title} U.S.C. § {num}"
                if not covered(_auth_key(cite)):
                    found.setdefault(cite, [])
                    if n.id not in found[cite]:
                        found[cite].append(n.id)
        for m in _RULE_CITE.finditer(text):
            num = next(g for g in (m.group(1), m.group(3), m.group(5)) if g)
            sub = (m.group(2) or m.group(4) or m.group(6) or "")
            cite = f"Rule {num}{sub}"
            if not covered(_auth_key(cite)):
                found.setdefault(cite, [])
                if n.id not in found[cite]:
                    found[cite].append(n.id)
    return found


def _authority_warnings(b: Brief, nodes: list) -> list:
    found = cited_authorities(b, nodes)
    if not found:
        return []
    items = [f"{c} ({', '.join(ids[:3])})" for c, ids in list(found.items())[:14]]
    more = f" and {len(found) - 14} more" if len(found) > 14 else ""
    return ["statutes/rules cited in the notes with no section page yet — "
            + "; ".join(items) + more + ". Add each as a section of the "
            "Statutes & Rules axis (guide §C3: group per source, aliases, and — "
            "if the user wants — the official text quoted with a summary)"]


def validate_nodes(b: Brief, nodes: list[Node]) -> list[str]:
    warnings = []
    entity_ids = {e.id for e in b.entities}
    ax1 = {v.id for v in b.axes[0].values} if len(b.axes) > 0 else set()
    ax2 = {v.id for v in b.axes[1].values} if len(b.axes) > 1 else set()
    col_keys = set(COL_SETS[b.columns])
    seen = set()
    for n in nodes:
        _check_id(n.id, "node")
        if n.id in seen:
            raise BriefError(f"duplicate node id {n.id!r}")
        seen.add(n.id)
        if not 0 <= n.act < len(b.acts):
            raise BriefError(f"node {n.id}: act {n.act} out of range "
                             f"(0-{len(b.acts)-1})")
        if n.col and n.col not in col_keys:
            raise BriefError(f"node {n.id}: col {n.col!r} not in "
                             f"{sorted(col_keys)}")
        for eid in n.entity_ids:
            if eid not in entity_ids:
                raise BriefError(f"node {n.id}: unknown entity {eid!r}")
        for vid in n.axis1_values:
            if vid not in ax1:
                raise BriefError(f"node {n.id}: unknown axis-1 value {vid!r}")
        for vid in n.axis2_values:
            if vid not in ax2:
                raise BriefError(f"node {n.id}: unknown axis-2 value {vid!r}")
        _check_len(n.title, "title", f"node {n.id} title")
        _check_len(n.tag, "tag", f"node {n.id} tag")
        _check_len(n.desc, "desc", f"node {n.id} desc")
        _check_sections(n.sections, f"node {n.id}", warnings)
        if n.photos:
            from .photos import check_items
            check_items(n.photos, f"node {n.id}", 12)
        if not (n.desc or "").strip():
            warnings.append(f"node {n.id}: empty desc (sparse by design?)")

    if b.mode == "outline":
        warnings += _validate_outline_tree(b, nodes)
    from .lanes import check_nodes
    check_nodes(b, nodes, warnings)
    from .palace import check_nodes as palace_nodes
    palace_nodes(b, nodes, warnings)
    doc_ids = {d.get("id") for d in b.source_docs if isinstance(d, dict)}
    for n in nodes:
        _check_refs(n.sources, doc_ids, f"node {n.id}", warnings)

    flag_ids = {fl.get("id") for fl in b.flags if isinstance(fl, dict)}
    for n in nodes:
        for fid in n.flags:
            if fid not in flag_ids:
                raise BriefError(f"node {n.id}: unknown flag {fid!r} "
                                 "(declare it in the brief's flags first)")
    custom_vals = {f.id: {v.id for v in f.values}
                   for f in b.filters if f.source == "custom"}
    for n in nodes:
        for fid, vid in (n.filters or {}).items():
            if fid not in custom_vals:
                raise BriefError(f"node {n.id}: filters key {fid!r} is not a "
                                 "custom filter id (derived filters assign "
                                 "automatically)")
            if vid not in custom_vals[fid]:
                raise BriefError(f"node {n.id}: filter {fid}: unknown value "
                                 f"{vid!r}")
    for f in b.filters:
        multi_attr = {"entity": "entity_ids", "axis1": "axis1_values",
                      "axis2": "axis2_values"}.get(f.source)
        if multi_attr:
            multi = [n.id for n in nodes if len(getattr(n, multi_attr)) > 1]
            if multi:
                warnings.append(
                    f"filter {f.id}: {len(multi)} node(s) carry several "
                    f"{f.source} values ({', '.join(multi[:4])}) — the filter "
                    "uses the first")
        if f.source == "custom":
            missing = [n.id for n in nodes if f.id not in (n.filters or {})]
            if missing:
                warnings.append(
                    f"filter {f.id}: {len(missing)} node(s) unassigned "
                    f"({', '.join(missing[:4])}) — they dim whenever this "
                    "filter is active")
    if b.mode == "outline":
        warnings += _authority_warnings(b, nodes)
    return _collapse(warnings)


def unknown_keys(doc: dict) -> dict:
    """Keys a stored page carries that this Alto does not know ({"brief": [...], "node": [...]}), i.e. what a NEWER Alto saved. Saving the page from this one would
    drop them (and the setting each carries), so the write tools refuse instead (mcp_server._newer_refusal). Keys starting with "_" are Alto's own bookkeeping."""
    import dataclasses
    kb = {f.name for f in dataclasses.fields(Brief)}
    kn = {f.name for f in dataclasses.fields(Node)}
    bad_b = sorted(k for k in ((doc or {}).get("brief") or {}) if k not in kb and not str(k).startswith("_"))
    bad_n = sorted({k for n in ((doc or {}).get("nodes") or []) if isinstance(n, dict) for k in n if k not in kn and not str(k).startswith("_")})
    return {"brief": bad_b, "node": bad_n}
