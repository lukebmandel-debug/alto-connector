"""Server-side layout: column assignment, baseY hints, lane feasibility,
mobile grid.

The baseY resolver is a verbatim Python port of the engine's initLayout()
(engine/FROZEN/terrarium_glass.html ~l.2387): Pass A per-act collision
resolution, Pass B act-boundary enforcement, outer loop to fixpoint, then the
act-1 LABEL_RESERVE shift. The engine re-runs the same algorithm in the
browser over real DOM heights, so these positions are hints that must already
be a fixpoint under the ESTIMATED heights — the browser then only makes small
adjustments for real text metrics.

NOTE the y-model quirk mirrored from the engine: positions are treated as card
CENTERS in the vgap formula but as card TOPS in the topGap formula; the push
writes max(center-model, top-model) exactly as the patched engine does.
"""
from __future__ import annotations

from .brief import COL_SETS
from .estimate import card_height

CARD_W = 285
GAP = 40
LABEL_RESERVE = 184
BOTTOM_PAD = 40
ACT_BOUNDARY_GAP = 210
RHYTHM_STEP = 90          # median inter-node cascade step in the reference build
HUB_DROP = RHYTHM_STEP    # outline (flow): a child's top sits at least this far below its hub's

# Lane-feasibility constants (verify_terrarium.py §D2)
WORLD_W, HALF, HALF_CENTER, CLR, EDGE = 1700, 135, 145, 24, 8

MOBILE_STEP = 200
MOBILE_OX = 80
MOBILE_OY = 400
MOBILE_WORLD_W = 960


class LayoutError(ValueError):
    pass


def check_columns(columns: int):
    """Port of verify §D2: the grid must be symmetric about 850 and leave ≥4
    mirror-paired free vertical lanes ≥24px for the offset-lane router."""
    colx = COL_SETS[columns]
    xs = sorted(colx.values())
    for a, b in zip(xs, reversed(xs)):
        if a + b != 2 * 850:
            raise LayoutError(f"column set not symmetric about 850: {xs}")
    bands = sorted((x - (HALF_CENTER if k == "center" else HALF) - CLR,
                    x + (HALF_CENTER if k == "center" else HALF) + CLR)
                   for k, x in colx.items())
    merged = []
    for lo, hi in bands:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    free, cur = [], EDGE
    for lo, hi in merged:
        if lo > cur:
            free.append((cur, min(lo, WORLD_W - EDGE)))
        cur = max(cur, hi)
    if cur < WORLD_W - EDGE:
        free.append((cur, WORLD_W - EDGE))
    free = [g for g in free if g[1] - g[0] >= 24]
    if len(free) < 4:
        raise LayoutError(f"only {len(free)} free lanes: {free}")
    for a, b in zip(free, reversed(free)):
        if not (abs((a[0] + b[1]) - 1700) <= 2 and abs((a[1] + b[0]) - 1700) <= 2):
            raise LayoutError(f"lanes not mirror-paired about 850: {free}")
    return free


def assign_columns(nodes, columns: int):
    """Fill in missing node.col values: center for each act's first node, then
    a deterministic zig-zag, spilling to far columns (5-col) when one side runs
    ≥120px deeper than the alternative. Claude normally assigns cols itself;
    this is the fallback."""
    colx = COL_SETS[columns]
    inner = ["left", "right"]
    outer = ["far-left", "far-right"] if columns == 5 else inner
    bottoms = {k: 0.0 for k in colx}
    side = 0
    last_act = None
    for n in nodes:
        h = card_height(n.desc, n.title)
        if not n.col:
            if n.act != last_act:
                n.col = "center"
            else:
                cand = inner[side % 2]
                # spill outward if the inner column is much deeper
                if columns == 5 and bottoms[cand] - bottoms[outer[side % 2]] >= 120:
                    cand = outer[side % 2]
                n.col = cand
                side += 1
        last_act = n.act
        bottoms[n.col] += h + GAP


def _initial_positions(nodes, heights):
    """Sequential cascade: each node starts RHYTHM_STEP below the previous
    node's top, clamped so no estimated overlap exists with any earlier node in
    a horizontally-conflicting column. Positions are card CENTERS."""
    colx = None  # set per call below
    positions = {}
    prev_top = None
    for n in nodes:
        h = heights[n.id]
        top = LABEL_RESERVE if prev_top is None else prev_top + RHYTHM_STEP
        positions[n.id] = top + h / 2
        prev_top = top
    return positions


def resolve(nodes, columns: int, act_count: int, parent: dict = None):
    """Compute baseY hints. Returns (positions, heights, world_height, report).
    nodes must be in narrative order (ACT_SEQS order); node.col must be set.

    `parent` (an outline laid out as flow rather than a tree: child id → hub
    id) adds Pass C, which keeps every hub above its own children. Without it
    a hub in `center` is pushed down by the tall hubs before it while its
    leaves, out in `left`/`right`, collide with nothing and stay put — so the
    leaves ride up beside or above the hub and its spokes have to double back
    (ALTO-001). The engine's initLayout carries the same pass
    (engine_patches: outline-hub-above-children)."""
    colx = COL_SETS[columns]
    heights = {n.id: card_height(n.desc, n.title) for n in nodes}
    act_seqs = [[] for _ in range(act_count)]
    for n in nodes:
        act_seqs[n.act].append(n.id)
    node_by_id = {n.id: n for n in nodes}

    positions = _initial_positions(nodes, heights)

    # ── verbatim port of the engine resolver ──
    def run_resolver():
        outer_changed, outer_passes = True, 0
        while outer_changed and outer_passes < 100:
            outer_changed = False
            outer_passes += 1
            # Pass A: per-act collision resolution
            for ids in act_seqs:
                act_nodes = [node_by_id[i] for i in ids]
                changed, passes = True, 0
                while changed and passes < 500:
                    changed = False
                    passes += 1
                    act_nodes.sort(key=lambda x: positions[x.id])
                    for i in range(len(act_nodes)):
                        for j in range(i + 1, len(act_nodes)):
                            a, b = act_nodes[i], act_nodes[j]
                            dx = abs(colx[a.col] - colx[b.col])
                            hA, hB = heights[a.id], heights[b.id]
                            vgap = (positions[b.id] - hB / 2) - (positions[a.id] + hA / 2)
                            top_gap = positions[b.id] - (positions[a.id] + hA)
                            if dx < CARD_W + GAP and (vgap < GAP or top_gap < 16):
                                positions[b.id] = max(
                                    positions[a.id] + hA / 2 + GAP + hB / 2 + 2,
                                    positions[a.id] + hA + 16)
                                changed = True
                                nonlocal_changed[0] = True
            # Pass B: act boundary enforcement
            for ai in range(len(act_seqs) - 1):
                ids_a, ids_b = act_seqs[ai], act_seqs[ai + 1]
                if not ids_a or not ids_b:
                    continue
                bottom_a = max(positions[i] + heights[i] / 2 for i in ids_a)
                top_b = min(positions[i] - heights[i] / 2 for i in ids_b)
                needed = bottom_a + ACT_BOUNDARY_GAP
                if top_b < needed:
                    shift = needed - top_b
                    for bi in range(ai + 1, len(act_seqs)):
                        for i in act_seqs[bi]:
                            positions[i] += shift
                    nonlocal_changed[0] = True
            # Pass C (outline): a hub sits above every direct child. Pushes
            # only downward, like A and B, so the outer loop still converges.
            for cid, pid in (parent or {}).items():
                if cid not in positions or pid not in positions:
                    continue
                need = (positions[pid] - heights[pid] / 2 + HUB_DROP
                        + heights[cid] / 2)
                if positions[cid] < need - 0.5:
                    positions[cid] = need
                    nonlocal_changed[0] = True
            if nonlocal_changed[0]:
                outer_changed = True
                nonlocal_changed[0] = False

    nonlocal_changed = [False]
    run_resolver()

    # Act-1 LABEL_RESERVE shift
    if act_seqs and act_seqs[0]:
        top_b = min(positions[i] - heights[i] / 2 for i in act_seqs[0])
        deficit = LABEL_RESERVE - top_b
        if deficit > 0:
            for i in positions:
                positions[i] += deficit

    world_h = max(positions[i] + heights[i] / 2 for i in positions) + BOTTOM_PAD

    # Fixpoint audit: re-run the resolver; nothing should move.
    snapshot = dict(positions)
    nonlocal_changed[0] = False
    run_resolver()
    moved = [i for i in positions if abs(positions[i] - snapshot[i]) > 0.01]
    report = {
        "world_height": round(world_h),
        "moved_on_recheck": moved,
        "per_column": {
            k: sum(1 for n in nodes if n.col == k) for k in colx
        },
    }
    if moved:
        raise LayoutError(f"resolver not at fixpoint: {moved}")
    return positions, heights, round(world_h), report


def _siblings_in_order(ks: list, placement: dict) -> list:
    """A parent's children, in the order the material gives them except that a
    child with a placement `order` n sits n-th (1 = first). Applied in
    ascending n, so "Cause in Fact: 4" means exactly that."""
    want = [(placement[k.id]["order"], j, k) for j, k in enumerate(ks)
            if (placement.get(k.id) or {}).get("order")]
    if not want:
        return ks
    moved = {id(k) for _, _, k in want}
    out = [k for k in ks if id(k) not in moved]
    for pos, _, k in sorted(want, key=lambda t: t[:2]):
        out.insert(min(pos - 1, len(out)), k)
    return out


def outline_order_and_columns(nodes, columns: int, placement: dict = None) -> None:
    """Order and place an outline's concepts from its containment tree.

    Ordering is depth-first per band — a hub, then each child's whole subtree,
    children in the order the material gives them (or the placement `order`
    the author set) — which is simply outline reading order, so it also fixes
    the outline numerals, ACT_SEQS, the prev/next hop and the mobile grid for
    free.

    `col` follows one rule: **a concept that contains others sits in `center`;
    a leaf sits out to one side.** Mobile lays its grid out from it; desktop
    places an outline as a tree instead (outline_tree).

    Authored `col` is ignored in outline mode: the geometry is structural, not
    editorial, and letting a brief pin a hub off-centre would break the shape
    the whole mode is for.
    """
    inner = ["left", "right"]
    outer = ["far-left", "far-right"] if columns == 5 else inner

    kids: dict[str, list] = {}
    roots = []
    by_id = {n.id: n for n in nodes}
    for n in nodes:
        if n.parent and n.parent in by_id:
            kids.setdefault(n.parent, []).append(n)
        else:
            roots.append(n)
    if placement:
        for pid in kids:
            kids[pid] = _siblings_in_order(kids[pid], placement)

    ordered = []

    def walk(node):
        children = kids.get(node.id, [])
        node.col = "center" if children else None      # filled below for leaves
        ordered.append(node)
        i = 0
        for c in children:
            if kids.get(c.id):
                walk(c)
            else:
                c.col = (outer if i >= 2 and columns == 5 else inner)[i % 2]
                ordered.append(c)
                i += 1

    for root in sorted(roots, key=lambda n: n.act):
        walk(root)

    # Anything the walk never reached (a parent outside the node set — verify
    # rejects it at build, but validation may still be mid-upsert) keeps its
    # place rather than vanishing from the page.
    seen = {id(n) for n in ordered}
    ordered += [n for n in nodes if id(n) not in seen]
    for n in ordered:
        if not n.col:
            n.col = inner[0]
    nodes[:] = ordered


# ── outline tree ────────────────────────────────────────────────────────────
# A desktop outline reads as a tree growing down from each band's root:
#
#                       [Intentional Torts]
#              [Battery]                    [Trespass]
#   (L)-[Intent and Volition]-(NL)   (L)-[Trespass to Land]-(NL)
#   (L)-[Minimum Requirements]-(NL)      [Trespass to Chattels]
#   (L)-[Consent and Limits]-(NL)    (L)-[Conversion]-(NL)
#
# Every node is a LEAF (no children), a CONCEPT (children, all leaves) or a
# SECTION (at least one child with children of its own). Left to itself the
# tree sets a root's sections side by side as BRANCHES, two to a row; its other
# children form one more branch hanging straight off the root. A branch is one
# vertical spine: its section on top, then its children in order, a nested
# section starting a new run of the same spine. A concept's first two leaves
# flank it on its own row (left, right), narrower than a spine card so six
# lanes fit the 1700px world with a clear margin (MARGIN) at each edge; further
# leaves take rows of their own below it, in the same narrow flank lanes. Rows
# are centred, so every concept-to-flank line is a straight horizontal run.
#
# That is only the default. brief.placement overrides it one card at a time
# (see outline_plan): a card's children can be set side by side in a ROW or
# stacked in a COLUMN, and any card can be moved, nudged, taken out of the
# flow, or reordered among its siblings. The layout is a small program over
# (x, width) fixed by structure alone and the cards' heights, which are only
# known in the browser: outline_plan writes the program, run_plan and the page's
# _altoTree (detail_extras.TREE_GLUE) both run it over the heights they have.
# Mobile keeps its own single-column grid (mobile_grid, col).
TREE = {
    "CX": 850, "BRANCH_X": [470, 1230], "FLANK_DX": 265, "FLANK_W": 180,
    "TOP": LABEL_RESERVE, "ROOT_GAP": 70, "HEAD_GAP": 56, "ROW_GAP": 40,
    "GROUP_GAP": 90, "ACT_GAP": ACT_BOUNDARY_GAP,
    # a spine card, and the clear margin kept at each edge of the world
    "CARD_W": 270, "MARGIN": 115,
    # `arrange: row`: a band of at most MAX_ROW cards, PITCH_MAX apart at most,
    # BAND_GAP clear between neighbours in a row (closer than that they stagger
    # into two rows, STAGGER_GAP apart), progeny cards none narrower than MIN_W
    "MAX_ROW": 7, "PITCH_MAX": 420, "BAND_GAP": 30, "STAGGER_GAP": 28, "MIN_W": 180,
    # a lower row of a band sits at least STAGGER_DROP under the upper one;
    # outcome cards under a parent are OUT_GAP apart
    "STAGGER_DROP": 80, "OUT_GAP": 20, "MIN_OUT_W": 140,
    # a parent's lines turn on one bus halfway down the gap to its nearest
    # child, unless that gap is longer than BUS_SPAN: then the bus runs
    # BUS_ABOVE over the children, so the long drop is in the parent's own column
    "BUS_SPAN": 160, "BUS_ABOVE": 50,
    # a root with this many concepts/leaves and no sections splits them over two spines
    "SPLIT_DIRECT": 5,
}


def outline_kids(nodes) -> dict:
    by_id = {n.id for n in nodes}
    kids: dict[str, list] = {}
    for n in nodes:
        if n.parent and n.parent in by_id:
            kids.setdefault(n.parent, []).append(n.id)
    return kids


def _roots(nodes) -> set:
    by_id = {n.id for n in nodes}
    return {n.id for n in nodes if not (n.parent and n.parent in by_id)}


def outline_flanks(nodes) -> set:
    """Ids of the leaves that flank their concept (the narrow cards) when the
    tree is left to itself. A band's root is never flanked: its own leaves hang
    down its spine."""
    kids = outline_kids(nodes)
    roots = _roots(nodes)
    flanks = set()
    for pid, ks in kids.items():
        if pid not in roots and ks and all(not kids.get(k) for k in ks):
            flanks.update(ks)
    return flanks


def _fit_pair(k: int, bx: float, world: float = WORLD_W):
    """(card width, centres, flanks fit) for one or two columns side by side,
    centred on bx and kept clear of the page edges: the tree's own branch
    spacing, with the room a flanked concept needs."""
    T = TREE
    w, reach = T["CARD_W"], T["FLANK_DX"] + T["FLANK_W"] / 2
    pitch = T["BRANCH_X"][1] - T["BRANCH_X"][0]
    xs = [bx] if k == 1 else [bx - pitch / 2, bx + pitch / 2]
    lo, hi = T["MARGIN"] + reach, world - T["MARGIN"] - reach
    shift = max(0, lo - min(xs)) - max(0, max(xs) - hi)
    return w, [round(v + shift, 2) for v in xs], True


def _band(k: int, bx: float, width: float = None, world: float = WORLD_W, ext: bool = True):
    """(xs, card width, progeny width, staggered) for a band of k >= 3 cards
    centred on bx. The cards keep their full width (or the `width` asked for:
    a narrower card leaves a wider pitch): when that leaves them closer than
    BAND_GAP they stagger into two rows instead (neighbours alternate), so a
    column can run straight down between the cards of the other row. The
    progeny hanging from the band are as wide as the pitch allows."""
    T = TREE
    usable = WORLD_W - 2 * T["MARGIN"]
    w = width or T["CARD_W"]
    # Cards keep their width, and so does what hangs from them: they are never squeezed or
    # stacked into two rows to fit the page. A band wider than the page widens the world,
    # and the reader scrolls sideways (a `tier` hint still sets rows by hand).
    pitch = min(T["PITCH_MAX"], (usable - w) / (k - 1))
    if not ext:
        # Extend off (the page as it was before Extend): a band that does not fit the page
        # narrows its pitch and staggers into two rows. In one row a column is as wide as
        # the pitch leaves; staggered, it is sized to clear the other row's cards by half
        # the gap each side, so it never has to wait for a tall neighbour.
        xs = [bx + (j - (k - 1) / 2) * pitch for j in range(k)]
        lo, hi = T["MARGIN"] + w / 2, WORLD_W - T["MARGIN"] - w / 2
        shift = max(0, lo - min(xs)) - max(0, max(xs) - hi)
        stagger = pitch < w + T["BAND_GAP"]
        cw = int(max(T["MIN_W"], min(w, (2 * (pitch - w / 2 - T["BAND_GAP"] / 2)) if stagger
                                     else pitch - T["BAND_GAP"])))
        return [round(v + shift, 2) for v in xs], w, cw, stagger
    pitch = max(pitch, w + T["BAND_GAP"])
    xs = [bx + (j - (k - 1) / 2) * pitch for j in range(k)]
    lo, hi = T["MARGIN"] + w / 2, world - T["MARGIN"] - w / 2
    shift = max(0, lo - min(xs)) - max(0, max(xs) - hi)
    stagger = False
    cw = int(w)
    return [round(v + shift, 2) for v in xs], w, cw, stagger


def sized_placement(brief) -> dict:
    """brief.placement with each sized card's width (brief.card_size) as its
    `w` hint, which is how the tree lays a card of its own width out."""
    pl = {k: dict(v) for k, v in (brief.placement or {}).items()}
    for nid, sz in (getattr(brief, "card_size", None) or {}).items():
        if isinstance(sz, dict) and sz.get("w"):
            pl.setdefault(nid, {})["w"] = sz["w"]
    return pl


def outline_plan(nodes, act_count: int, placement: dict = None,
                 lines: str = "fan", outcomes: str = "stack", extend: bool = False) -> dict:
    """The tree's layout as a program, from the nodes' structure and the
    brief's placement hints alone (no card heights needed).

    Returns {x, w, acts, etx, top, act_gap, row_gap, warnings}: every card's
    centre x and width; for each act, the ops that stack its roots top to
    bottom; and the fanned lines' end points. The ops run over card heights
    (run_plan here, TREE_GLUE in the page) and are arrays:

      ["card", id, gap, dy?]      one card, then `gap`; `dy` more space above
      ["row", [ids], gap, dy?]    cards on one row, as tall as the tallest
      ["seq", [ops]]              one after another
      ["par", [ops], gap]         side by side from the same top; ends at the
                                  lowest, then `gap`
      ["band", [[id, lo, hi, row, dy]], [[lo, hi, op]], rowgap, gap, drop, auto?]
                                  a band of cards, then the blocks that hang
                                  from them. Cards go in rows (`row`, 0 first,
                                  each at least `drop` under the one before); a
                                  card starts at the top, or `rowgap` under
                                  the lowest earlier card it overlaps in width
                                  (lo..hi). With `auto` the cards alternate rows
                                  and the page keeps whichever of the two
                                  alternations makes the shorter band (or, if
                                  equal, keeps the other cards higher). Each
                                  block (its width lo..hi) starts at the top, or
                                  `gap` under the lowest card or block already
                                  placed that shares any of its width
      ["float", op, top?, "mid"?] op placed where the flow is (or at `top` on
                                  the page), which does not move on: it takes
                                  no room. With "mid" (op a "card") `top` is
                                  the card's centre, not its top

    Hints (brief.placement, {id: {...}}) all optional:
      arrange  how this card's children sit under it. "auto": a band's root
               sets its sections side by side as branches and the rest of its
               children in one spine; any other card stacks its children down
               its own spine. "column": all children down the spine, sections
               and all. "row": the children are a BAND directly under the card,
               placed first, with whatever hangs from them packed in beneath.
               Up to five fit one row at full width; six or seven stagger into
               two rows (neighbours alternate, and the page keeps the alternation
               that makes the shorter band); more wrap into further bands. Each
               child's progeny hang straight below it in a column the stagger
               leaves room for, and a block too wide for its column (a child that
               is itself a row) settles below its neighbours rather than across
               them. A concept's outcomes stack under it instead of flanking it.
               "branches": the root rule, wherever it is wanted.
      tier     which row of the band this child sits in (1 = upper, the
               default). Left alone the band staggers by itself; set tiers to
               choose. Neighbours sharing a row that overlap sideways are warned
               about and stacked. The notes' order is untouched.
      x, dx    the card's centre, absolute or as a nudge. Everything under it
               hangs from wherever it ends up.
      y        the card's top, on the page. Pins it there whatever else moves;
               its progeny flow from it. With x, any card can go anywhere.
      dy       more (or less) room above the card; what follows moves with it.
      w        the card's width.
      child_w  the width of this card's children when it is a row (a band's
               cards shrink to fit more in one row; its progeny follow).
      float    leave the card and its progeny at the flow's current top,
               pushing nothing down: for setting a subtree beside another.
    A concept's outcome that has its own y, dy or float leaves the concept's
    row and is placed on its own. (order is applied earlier, to the nodes:
    outline_order_and_columns.)

    `outcomes` ("stack", or "beside" from brief.outcomes): with "beside" every
    outcome card (a leaf whose tag differs from its parent's: Liable / Not
    Liable) is taken out of its parent's stack. Where the parent has room across
    the page it flanks the parent, as a concept's outcomes always have; where
    it does not (a column of a band) they sit side by side directly under it.
    With "beside", a card left on auto that has two or more concept children
    with progeny of their own puts them in a row under it first (over their
    outcome pairs), not down a column.
    A parent whose children are outcomes AND other concepts treats them as
    equals: all of its children are one row under it (three of them, in a band
    column, are cards of the band itself, packed with the other heads).
    """
    T = TREE
    H = placement or {}
    kids = outline_kids(nodes)
    roots = _roots(nodes)
    leaf = lambda i: not kids.get(i)
    concept = lambda i: bool(kids.get(i)) and all(leaf(k) for k in kids[i])
    hint = lambda i, k, d=None: (H.get(i) or {}).get(k, d)
    x, w, spine, floated, warns = {}, {}, {}, set(), []
    by_id = {n.id: n for n in nodes}
    # The world a unit is laid out in: W_["w"] wide, its centre line W_["o"] right
    # of the page's own (a unit whose bands need more than the page's width is
    # laid out in a wider world, then moved back so its root stays on the page's
    # centre line; the page opens the room the cards stand in, as its Extend
    # switch does). `need` is how much wider a band asked for.
    W_ = {"w": WORLD_W, "o": 0}
    # Extend (the owner's page switch, brief.extend): rows keep their cards' width and every
    # child's subtree hangs straight below it, side by side; a unit wider than the page is
    # scrolled sideways on its own (detail_extras.EDGE_GLUE). Off: the page as it was.
    if extend:
        outcomes = "stack"   # (in Extend a card's outcomes stack under it, as row-subtrees round 5 was approved; flanks beside would only widen the rows)
    rowy = extend and any(hint(n.id, "arrange", "auto") == "row" for n in nodes)    # some unit sets its children side by side
    need, ext_room, wide_r, open_at = [0.0], [0.0], [0.0], []
    LAST = {}

    def carried(i):
        """A band's `child_w` carries down to every card under it (the nearest
        band's wins; a card's own `w` wins over it), so a level has one width."""
        if not extend:
            return 1e9
        p_ = by_id[i].parent if i in by_id else None
        while p_:
            v = hint(p_, "child_w")
            if v:
                return v
            p_ = by_id[p_].parent if p_ in by_id else None
        return 1e9

    def at(i, bx, ww, reach=None):
        """Card i's centre: the slot's, else the hint's, plus dx; held inside
        the margins (reach = how far its row extends each side)."""
        ww = hint(i, "w", min(ww, carried(i)))
        reach = ww / 2 if reach is None else reach
        hx = hint(i, "x")
        cx = (bx if hx is None else hx + W_["o"]) + hint(i, "dx", 0)
        lo, hi = T["MARGIN"] + reach, W_["w"] - T["MARGIN"] - reach
        if not lo <= cx <= hi:
            if i in H:
                warns.append(f"placement: {i} moved to x={min(max(cx, lo), hi) - W_['o']:.0f}"
                             " to keep clear of the page edge")
            cx = min(max(cx, lo), hi)
        x[i], w[i] = cx, ww
        return cx

    def card(i, gap):
        dy = hint(i, "dy", 0)
        return ["card", i, gap] + ([dy] if dy else [])

    def settled(i, frag):
        """Card i's ops: in the flow, unless its hints float or pin them."""
        top = hint(i, "y")
        if hint(i, "float") or top is not None:
            floated.add(i)
            return [["float", ["seq", frag]] + ([top] if top is not None else [])]
        return frag

    def stack(ids, bx, ww, wide):
        ops = []
        for i in ids:
            ops += item(i, bx, ww, wide)
        return ops

    def detached(l):
        """An outcome that is placed on its own rather than in its concept's row."""
        return bool(hint(l, "float")) or hint(l, "y") is not None or bool(hint(l, "dy"))

    outcome = lambda k: (outcomes == "beside" and leaf(k) and k in by_id
                         and by_id[k].parent in by_id
                         and by_id[k].tag != by_id[by_id[k].parent].tag)

    def mixed(p):
        """A concept whose outcomes sit among other concepts (Liable, Not Liable
        and a sub-concept): spatially they are equals, one row of children."""
        ks_ = kids.get(p, [])
        return any(outcome(k) for k in ks_) and any(not outcome(k) for k in ks_)

    # an outcome that is set apart as a pair: not one of a mixed parent's row
    paired = lambda k: outcome(k) and not mixed(by_id[k].parent)
    # a mixed parent with exactly three children: its row is a compact head
    # (cards no wider than an outcome's, packed beside the other heads)
    small = lambda p: mixed(p) and len(kids[p]) == 3 and hint(p, "arrange", "auto") == "auto"

    def wants_row(p):
        """Concepts that have progeny of their own go in a row under their
        parent first, and their outcomes and sub-concepts fan out from that row,
        not down one long column (with outcomes 'beside', a card left on auto)."""
        return (outcomes == "beside" and p not in roots and not mixed(p)
                and hint(p, "arrange", "auto") == "auto"
                and sum(1 for k in kids.get(p, []) if not paired(k) and kids.get(k)) >= 2)

    def flank_head(i, bx, ww, beside):
        """Card i with `beside` (its outcomes) on either side of it, two to a row
        (the first two flank it on its own row, further ones take rows below, in
        the same narrow lanes). Returns (centre, head ops). An outcome with its
        own y, dy or float leaves the row and is placed on its own."""
        rows = [[l for l in beside[k:k + 2] if not detached(l)]
                for k in range(0, len(beside), 2)]
        reach = (T["FLANK_DX"] + T["FLANK_W"] / 2) if any(rows[0]) else None
        cx = at(i, bx, ww, reach)
        alone = []
        for j, l in enumerate(beside):
            at(l, cx + (-1 if j % 2 == 0 else 1) * T["FLANK_DX"],
               T["FLANK_W"], T["FLANK_W"] / 2)
            if detached(l):
                alone += settled(l, [card(l, 0)])
        first = ["row", [i] + rows[0], T["ROW_GAP"]] + (
            [hint(i, "dy")] if hint(i, "dy") else [])
        return cx, alone + [first] + [["row", r, T["ROW_GAP"]] for r in rows[1:] if r]

    def under(cx, beside, ow=None):
        """Outcomes side by side directly under their parent, two to a row and
        centred on it, held inside the margins as a pair; a last odd one sits
        centred on its own. `ow` is each card's width (narrower than the flank
        width when a band's pairs would otherwise not fit across the page)."""
        ow = ow or T["FLANK_W"]
        step = (ow + T["OUT_GAP"]) / 2
        ops = []
        for k in range(0, len(beside), 2):
            chunk = beside[k:k + 2]
            half = ow / 2 + (step if len(chunk) == 2 else 0)
            mid = min(max(cx, T["MARGIN"] + half), W_["w"] - T["MARGIN"] - half)
            ids, alone = [], []
            for j, l in enumerate(chunk):
                off = 0 if len(chunk) == 1 else (-step if j == 0 else step)
                at(l, mid + off, ow, ow / 2)
                if detached(l):
                    alone += settled(l, [card(l, 0)])
                else:
                    ids.append(l)
            # top-aligned (a `par` of cards, not a centred `row`), so a pair of
            # different heights shares an edge for the lines to meet
            ops += alone + ([["par", [["card", l, T["ROW_GAP"]] for l in ids],
                              T["ROW_GAP"]]] if ids else [])
        return ops

    def item(i, bx, ww, wide):
        """Card i on the axis bx and everything under it, as ops."""
        if leaf(i):
            at(i, bx, ww)
            return settled(i, [card(i, T["ROW_GAP"])])
        mine = [k for k in kids[i] if paired(k)]
        if concept(i) and wide and hint(i, "arrange", "auto") == "auto":
            cx, head = flank_head(i, bx, ww, kids[i])
            return settled(i, head)
        if mine and wide and hint(i, "arrange", "auto") == "auto":
            # a section with outcomes of its own: they flank it, the rest below
            cx, head = flank_head(i, bx, ww, mine)
            return settled(i, head + children(i, cx, ww, wide, skip=mine))
        cx = at(i, bx, ww)
        return settled(i, [card(i, T["HEAD_GAP"])]
                       + children(i, cx, ww, wide))

    def children(p, bx, ww, wide, skip=(), lean=0, ow=None, parts=False):
        """The ops for p's children, below p's own card. `lean` slides the
        outcome pair sideways and `ow` sizes its cards (see band). With `parts`
        the pair and the rest come back separately: (pair ops, other ops)."""
        every = [k for k in kids.get(p, []) if k not in skip]
        mine = [k for k in every if paired(k)]
        ks = [k for k in every if k not in mine]
        lead = under(bx + lean, mine, ow) if mine else []
        mode = hint(p, "arrange", "auto")
        if mode == "auto":
            mode = "branches" if p in roots else "column"
            if mixed(p):
                mode = "row"
        implicit = False
        if mode == "column" and wants_row(p):
            mode, implicit = "row", True
        # (only a card's own outcomes, leaves of another kind than it, stay a short stack under
        # it: a row of them would only widen the page; every other sibling goes side by side)
        elif extend and mode == "column" and hint(p, "arrange") is None and len(ks) >= 2 and not stack_only(p, ks) and inband(p):
            mode = "inband"
        if mode == "column":
            spine[p] = ks
            body = stack(ks, bx, ww, wide)
        elif mode == "branches":
            br = [[k] for k in ks if not leaf(k) and not concept(k)]
            direct = [k for k in ks if leaf(k) or concept(k)]
            sidewise = []
            if direct and rowy and len(direct) >= 2 and hint(p, "arrange", "auto") == "auto":
                # a page that sets any unit's children side by side does so in every unit:
                # a hub's concepts stand in a row too, not down a column
                sidewise, direct = direct, []
            if direct:
                spine[p] = direct
                # A root whose children are all concepts and leaves (no sections
                # to set side by side) would otherwise be ONE long column: nine
                # concepts ran 3,600 px down the middle with an empty page either
                # side. From SPLIT_DIRECT cards up they take two spines, the
                # first half left and the rest right, in the notes' order.
                if len(direct) >= T["SPLIT_DIRECT"] and hint(p, "arrange", "auto") == "auto":
                    half = -(-len(direct) // 2)
                    br += [direct[:half], direct[half:]]
                else:
                    br.append(direct)
            br.sort(key=lambda b: ks.index(b[0]))
            body = []
            for g in range(0, len(br), 2):
                grp = br[g:g + 2]
                xs = ([v + W_["o"] for v in T["BRANCH_X"]] if len(grp) == 2
                      else [T["CX"] + W_["o"]])
                body.append(columns([["seq", stack(b, cx, T["CARD_W"], True)]
                                     for b, cx in zip(grp, xs)], T["GROUP_GAP"]))
            if sidewise:
                n = len(sidewise)
                bands = -(-n // T["MAX_ROW"])
                start = 0
                for r in range(bands):
                    size = n // bands + (1 if r < n % bands else 0)
                    chunk, start = sidewise[start:start + size], start + size
                    body += band(p, chunk, bx, None, True)
        elif mode == "inband":
            n = len(ks)
            bands = -(-n // T["MAX_ROW"])
            body, start = [], 0
            for r in range(bands):
                size = n // bands + (1 if r < n % bands else 0)
                chunk, start = ks[start:start + size], start + size
                body += band(p, chunk, bx, None, True)
        else:
            # row: the children are a BAND directly under p, ahead of anything
            # that hangs from them (see band); more than MAX_ROW make several
            n = len(ks)
            bands = -(-n // T["MAX_ROW"]) if n else 0
            body, start = [], 0
            for r in range(bands):
                size = n // bands + (1 if r < n % bands else 0)
                chunk, start = ks[start:start + size], start + size
                body += (band(p, chunk, bx, ww if implicit else None)
                         if size > 2 or implicit else pair(chunk, bx))
        return (lead, body) if parts else lead + body

    def stack_only(p, ks):
        """p's children are all outcomes: leaves of another kind than p (Liable, Not Liable)."""
        return all(leaf(k) and k in by_id and by_id[k].tag != by_id[p].tag for k in ks)

    def inband(p):
        """p hangs somewhere under a card whose children are a band (arrange
        row): at every level of that subtree siblings sit side by side."""
        if rowy:
            return True
        q = by_id[p].parent if p in by_id else None
        while q:
            if hint(q, "arrange", "auto") == "row":
                return True
            q = by_id[q].parent if q in by_id else None
        return False

    def pair(chunk, bx):
        """One or two children side by side, each a column of its own: wide
        enough for a concept's outcomes to flank it."""
        cw, xs, flanks = _fit_pair(len(chunk), bx, W_["w"])
        return [columns([["seq", item(c, cx, cw, flanks)] for c, cx in zip(chunk, xs)],
                        T["GROUP_GAP"])]

    def columns(cols, gap):
        """Columns side by side from one top: a plain `par`, unless two of them
        share some width (a wide block of progeny inside one), when they pack
        instead and the wider settles below rather than across the other."""
        ext = []
        for o in cols:
            ids = ids_of(o)
            if ids:
                ext.append((round(min(x[i] - w[i] / 2 for i in ids), 2),
                            round(max(x[i] + w[i] / 2 for i in ids), 2), o))
        spans = sorted(ext)
        if all(b[0] >= a[1] - 0.5 for a, b in zip(spans, spans[1:])):
            return ["par", cols, gap]
        ext.sort(key=lambda t: t[1] - t[0])
        return ["band", [], [[lo, hi, o] for lo, hi, o in ext], T["STAGGER_GAP"], gap, 0]

    def ids_of(op):
        if op[0] == "card":
            return [op[1]]
        if op[0] == "row":
            return list(op[1])
        if op[0] in ("seq", "par"):
            return [i for o in op[1] for i in ids_of(o)]
        if op[0] == "band":
            return [c[0] for c in op[1]] + [i for _, _, o in op[2] for i in ids_of(o)]
        return []                                   # float: takes no room

    def pairs_across(chunk, cxs, bw, row_of):
        """Where the outcome pairs under a band's cards go, jointly. Returns
        ({card: slide}, card width). A pair is wider than its column, so beside
        its neighbours' pairs and any card of a LOWER row (only those reach down
        into the space it hangs in) it cannot stay centred: left alone it would
        overlap, and then wait for the whole of what it overlaps to end, leaving
        the outcomes far below their parent. So the cards narrow (down to
        MIN_OUT_W) until the band's pairs fit across the page, then each slides
        just far enough to clear the others, from the layout alone, no heights
        needed. Pairs that still cannot fit stay put and wait their turn."""
        T_ = T
        outs = [len(kids[c]) if small(c) else sum(1 for k in kids.get(c, []) if paired(k))
                for c in chunk]
        idx = [i for i, n in enumerate(outs) if n]
        if not idx:
            return {}, None
        usable = W_["w"] - 2 * T_["MARGIN"]
        gap, ow = T_["OUT_GAP"], T_["FLANK_W"]

        def halves(w_):
            return {i: (outs[i] * w_ + (outs[i] - 1) * gap) / 2 for i in idx}

        def need(w_):
            return sum(2 * h for h in halves(w_).values()) + (len(idx) - 1) * gap
        while ow > T_["MIN_OUT_W"] and need(ow) > usable:
            ow -= 2
        hs = halves(ow)
        pad = T_["BAND_GAP"] / 2
        p = {i: min(max(cxs[i], T_["MARGIN"] + hs[i]), W_["w"] - T_["MARGIN"] - hs[i])
             for i in idx}
        if need(ow) > usable:                           # cannot all fit: leave them centred
            return {chunk[i]: p[i] - cxs[i] for i in idx}, None
        # the bounds a lower-row card puts on each pair (none if it is hemmed in
        # on both sides: it cannot clear them, so it stays and waits instead)
        bounds = {}
        for i in idx:
            lo = hi = None
            for j in range(len(chunk)):
                if row_of[chunk[j]] <= row_of[chunk[i]]:
                    continue
                L, R = cxs[j] - bw / 2 - pad, cxs[j] + bw / 2 + pad
                if L < p[i] + hs[i] and p[i] - hs[i] < R:
                    if (L + R) / 2 < cxs[i]:
                        lo = max(lo or 0, R + hs[i])
                    else:
                        hi = min(hi if hi is not None else W_["w"], L - hs[i])
            # a bound that would push the head out past the margin cannot be kept:
            # it stays where it is and waits for the card instead
            if lo is not None and lo > W_["w"] - T_["MARGIN"] - hs[i]:
                lo = None
            if hi is not None and hi < T_["MARGIN"] + hs[i]:
                hi = None
            bounds[i] = (None, None) if (lo is not None and hi is not None) else (lo, hi)
        for _ in range(len(idx) + 2):
            moved = False
            for a_, i in enumerate(idx):                # left to right: slide right
                lo = max(T_["MARGIN"] + hs[i], bounds[i][0] or 0)
                if a_:
                    j = idx[a_ - 1]
                    lo = max(lo, p[j] + hs[j] + hs[i] + gap)
                if p[i] < lo - 1e-9:
                    p[i], moved = lo, True
            for a_ in range(len(idx) - 1, -1, -1):      # right to left: slide left
                i = idx[a_]
                hi = min(W_["w"] - T_["MARGIN"] - hs[i],
                         bounds[i][1] if bounds[i][1] is not None else W_["w"])
                if a_ < len(idx) - 1:
                    j = idx[a_ + 1]
                    hi = min(hi, p[j] - hs[j] - hs[i] - gap)
                if p[i] > hi + 1e-9:
                    p[i], moved = hi, True
            if not moved:
                break
        for i in idx:                                   # whatever happened: inside the margins
            p[i] = min(max(p[i], T_["MARGIN"] + hs[i]), W_["w"] - T_["MARGIN"] - hs[i])
        return {chunk[i]: p[i] - cxs[i] for i in idx}, ow

    def row_xs(c, cx, ms, mw, lane_cards):
        """Centres for a row of concepts that sit over their outcome pairs (130
        wide), left to right from the margin, clear of the connector of any wide
        row hanging from a card to the right of c (that line runs down the page
        past this row). None if the row does not fit across the page."""
        lanes = [bx_ for bx_, d in lane_cards if d != c and bx_ > cx]
        txs, right = [], T["MARGIN"]
        for m_ in ms:
            n_ = sum(1 for k in kids.get(m_, []) if paired(k))
            h_ = (n_ * 130 + (n_ - 1) * T["OUT_GAP"]) / 2 if n_ else mw / 2
            t_ = right + h_
            for ln in lanes:
                if t_ - h_ < ln + 20 and t_ + h_ > ln - 20:
                    t_ = ln + 20 + h_
            txs.append(round(t_, 2))
            right = t_ + h_ + T["OUT_GAP"]
        return txs if right - T["OUT_GAP"] <= W_["w"] - T["MARGIN"] else None

    def band_once(p, chunk, bx, tight=None, shifts=None, packed=False):
        """Three or more children as a band: the cards first, in one row if they
        fit and in two staggered rows if not (a `tier` hint picks a card's row),
        then everything that hangs from them packs in beneath, each block straight
        under its parent. Narrowest blocks are placed first, so a wide one (a
        child that is itself a band) settles below its neighbours' instead of
        across them."""
        k_ = len(chunk)
        tw = max(T["MIN_W"], min(tight or 0, T["CARD_W"]))
        step = tw + T["BAND_GAP"]
        if packed:
            # a level of a band child's subtree: edge to edge, a gap apart, in the card's
            # own width (the page widens for what does not fit; it is never squeezed)
            bw = int(min(hint(p, "child_w") or carried(chunk[0]) if (hint(p, "child_w") or carried(chunk[0]) < 1e8)
                         else T["CARD_W"], T["CARD_W"]))
            stp = bw + T["BAND_GAP"]
            xs = [bx + (j - (k_ - 1) / 2) * stp for j in range(k_)]
            sh = (max(0, T["MARGIN"] + bw / 2 - min(xs))
                  - max(0, max(xs) - (W_["w"] - T["MARGIN"] - bw / 2)))
            xs, cw, stagger = [round(v + sh, 2) for v in xs], bw, False
        elif tight and (k_ - 1) * step + tw <= W_["w"] - 2 * T["MARGIN"]:
            # an implicit row under a card: packed edge to edge under it, in the
            # width its column has, not spread across the page
            lo_, hi_ = T["MARGIN"] + tw / 2, W_["w"] - T["MARGIN"] - tw / 2
            xs = [bx + (j - (k_ - 1) / 2) * step for j in range(k_)]
            sh = max(0, lo_ - min(xs)) - max(0, max(xs) - hi_)
            xs, bw, cw, stagger = [round(v + sh, 2) for v in xs], tw, tw, False
        else:
            bw_ = hint(p, "child_w") or (carried(chunk[0]) if carried(chunk[0]) < 1e8 else None)
            xs, bw, cw, stagger = _band(k_, bx, bw_, W_["w"], extend)
        if shifts:
            xs = [round(v + s_, 2) for v, s_ in zip(xs, shifts)]
        given = [hint(c, "tier") for c in chunk]
        if any(given):
            tiers = sorted({hint(c, "tier", 1) for c in chunk})
            row_of = {c: tiers.index(hint(c, "tier", 1)) for c in chunk}
        else:
            row_of = {c: (j % 2 if stagger else 0) for j, c in enumerate(chunk)}
        pre, cards, blocks = [], [], []
        cxs = [at(c, slot, bw) for c, slot in zip(chunk, xs)]
        slide, ow = pairs_across(chunk, cxs, bw, row_of)
        leads, rests, rows_a, leads2 = [], [], [], []
        flat, foot = [], {}
        lane_cards = [(cxs[j], d) for j, d in enumerate(chunk) if hint(d, "arrange") == "row"]
        for c, cx in zip(chunk, cxs):
            lead, body = children(c, cx, cw, False, lean=slide.get(c, 0), ow=ow, parts=True)
            if hint(c, "float") or hint(c, "y") is not None:
                pre += settled(c, [card(c, T["ROW_GAP"])] + lead + body)
                continue
            members = None
            fids = [i for part in (lead, body) for o in part for i in ids_of(o)]
            if ow is not None and small(c):
                members, mw, mid = kids[c], ow, cx + slide.get(c, 0)
            elif wants_row(c):
                ms = [k for k in kids[c] if not paired(k)]
                mw = max(T["MIN_W"], min(cw, T["CARD_W"]))
                laid = row_xs(c, cx, ms, mw, lane_cards)
                if len(ms) <= T["MAX_ROW"] and laid:
                    members, mid = ms, cx
            if members:
                # a card's equals (its outcomes and sub-concepts, or the concepts
                # that have progeny of their own) are cards of the band itself, in
                # one row directly under it and ahead of every block; what hangs
                # from them goes in the blocks as usual
                step = mw + (T["OUT_GAP"] if small(c) else T["BAND_GAP"])
                k_ = len(members)
                txs = [mid + (j - (k_ - 1) / 2) * step for j in range(k_)]
                sh = (max(0, T["MARGIN"] + mw / 2 - min(txs))
                      - max(0, max(txs) - (W_["w"] - T["MARGIN"] - mw / 2)))
                txs = [round(v + sh, 2) for v in txs]
                for m_, tx in zip(members, txs):
                    at(m_, tx, mw, mw / 2)
                if small(c):
                    sl2, ow2 = pairs_across(members, txs, mw, {m_: 0 for m_ in members})
                else:
                    # a row of concepts sits over its outcome pairs, left to right,
                    # clear of the connector of any wide row hanging from a card to
                    # its right (that line runs down the page past this row)
                    txs, ow2, sl2 = laid, 130, {}
                    for m_, tx in zip(members, txs):
                        at(m_, tx, mw, mw / 2)
                lead, body = [], []
                row_ = []
                for m_, tx in zip(members, txs):
                    # an outcome-and-concept row is cards of the band; a row of
                    # concepts is a block of its own (after the heads, before the
                    # outcomes under it) so it cannot hold a neighbour's heads down
                    (flat if small(c) else row_).append(
                        [m_, round(tx - mw / 2, 2), round(tx + mw / 2, 2), 0,
                         hint(m_, "dy", 0) + (T["GROUP_GAP"] - T["STAGGER_GAP"] if small(c) else 0)]
                        + ([c] if small(c) else []))
                    lk, bk = children(m_, tx, mw, False, lean=sl2.get(m_, 0), ow=ow2, parts=True)
                    fids += [m_] + [i for part in (lk, bk) for o in part for i in ids_of(o)]
                    for part, into in ((lk, leads if small(c) else leads2), (bk, rests)):
                        ids = [i for o in part for i in ids_of(o)]
                        if ids:
                            into.append((round(min(x[i] - w[i] / 2 for i in ids), 2),
                                         round(max(x[i] + w[i] / 2 for i in ids), 2), part))
            if members and row_:
                rows_a.append((min(r[1] for r in row_), max(r[2] for r in row_),
                               [["band", row_, [], T["STAGGER_GAP"], T["GROUP_GAP"], 0]]))
            if fids:
                foot[c] = (min(x[i] - w[i] / 2 for i in fids), max(x[i] + w[i] / 2 for i in fids))
            half = w[c] / 2
            cards.append([c, round(cx - half, 2), round(cx + half, 2), row_of[c],
                          hint(c, "dy", 0)])
            # a card's outcome pair and the rest of what hangs from it are separate
            # blocks: a wide descendant must not hold the narrow pair above it down.
            # Pairs go first (then the rest, which starts under its own pair).
            for part, into in ((lead, leads), (body, rests)):
                ids = [i for o in part for i in ids_of(o)]
                if ids:
                    into.append((round(min(x[i] - w[i] / 2 for i in ids), 2),
                                 round(max(x[i] + w[i] / 2 for i in ids), 2), part))
        leads.sort(key=lambda t: t[1] - t[0])
        rests.sort(key=lambda t: t[1] - t[0])
        for part_ in (rows_a, leads2):
            part_.sort(key=lambda t: t[1] - t[0])
        blocks = leads + rows_a + leads2 + rests
        cards += flat
        for r in {cd[3] for cd in cards if len(cd) < 6}:
            line = sorted((cd for cd in cards if cd[3] == r and len(cd) < 6),
                          key=lambda cd: cd[1])
            for a_, b_ in zip(line, line[1:]):
                if b_[1] < a_[2] - 1:
                    warns.append(f"placement: {a_[0]} and {b_[0]} share tier {r + 1} "
                                 "but overlap sideways, so one is set below the other"
                                 " — give neighbours different tiers")
        auto = stagger and not any(given)
        LAST["foot"] = foot
        LAST["rows"] = bool(stagger or any(given))
        LAST["cards"] = [(x[c] - w[c] / 2, x[c] + w[c] / 2) for c in chunk]
        return pre + ([["band", cards, [[lo, hi, ["seq", b]] for lo, hi, b in blocks],
                        T["STAGGER_GAP"], T["GROUP_GAP"], T["STAGGER_DROP"]]
                       + ([True] if auto else [])] if cards else [])

    def band(p, chunk, bx, tight=None, packed=False):
        """band_once, with each child's progeny kept clear of its neighbours'.
        A child's progeny hang straight below it, side by side with the
        others' (never one subtree stacked below another): where they would
        overlap sideways the children are moved apart, left to right, as far as
        they need, and the band stays centred on its parent. If the subtrees
        together are wider than the world the layout asks for more room
        (`need`; the unit is laid out again in a wider world)."""
        if tight or not extend:
            return band_once(p, chunk, bx, tight)
        shifts, mark, need0 = None, len(warns), need[0]
        for tries in range(3):
            del warns[mark:]
            need[0] = need0
            ops = band_once(p, chunk, bx, tight, shifts, packed)
            foot = LAST["foot"]
            add, top, run = [], None, 0.0
            for c in chunk:
                if c in foot:
                    flo, fhi = foot[c]
                    if top is not None and flo + run < top + 8:
                        run = max(run, top + T["BAND_GAP"] - flo)
                    top = fhi + run if top is None else max(top, fhi + run)
                add.append(run)
            if not any(add):
                cl_, cr_ = zip(*LAST["cards"])
                lo0 = min([min(cl_)] + [f[0] for f in foot.values()])
                hi0 = max([max(cr_)] + [f[1] for f in foot.values()])
                if hi0 - lo0 > W_["w"] - 2 * T["MARGIN"] + 1:
                    need0 = max(need0, hi0 - lo0 - (W_["w"] - 2 * T["MARGIN"]))
                break
            # centred again on the parent, and held between the margins
            cl, cr = zip(*LAST["cards"])
            lo_ = min([f[0] + a_ for f, a_ in zip((foot.get(c, (1e9, 0)) for c in chunk), add)]
                      + [v + a_ for v, a_ in zip(cl, add)])
            hi_ = max([f[1] + a_ for f, a_ in zip((foot.get(c, (-1e9, -1e9)) for c in chunk), add)]
                      + [v + a_ for v, a_ in zip(cr, add)])
            room = W_["w"] - 2 * T["MARGIN"]
            d = bx - (lo_ + hi_) / 2
            if hi_ - lo_ <= room:
                d = min(max(d, T["MARGIN"] - lo_), W_["w"] - T["MARGIN"] - hi_)
            else:
                need0 = max(need0, hi_ - lo_ - room)
            shifts = [round((s_ or 0) + a_ + d, 2) for s_, a_ in zip(shifts or [0] * len(chunk), add)]
        need[0] = max(need[0], need0)
        # each branch centred over its own subtree (the card alone moves; what hangs
        # from it stays), where the cards beside it in its row leave it room
        foot = LAST.get("foot") or {}
        band_op = next((o for o in reversed(ops) if o[0] == "band"), None)
        if band_op is not None and len(foot) >= 1 and not LAST.get("rows"):   # (cards in two rows overlap sideways on purpose)
            cards_ = band_op[1]
            for cd in cards_:
                c = cd[0]
                if c not in foot or c not in chunk or hint(c, "x") is not None or hint(c, "dx"):
                    continue
                want = (foot[c][0] + foot[c][1]) / 2
                if abs(want - x[c]) <= 1:
                    continue
                lo_, hi_ = want - w[c] / 2, want + w[c] / 2
                if lo_ < T["MARGIN"] or hi_ > W_["w"] - T["MARGIN"]:
                    continue
                if any(o_[3] == cd[3] and len(o_) < 6 and o_[0] != c and o_[1] < hi_ + 8 and lo_ - 8 < o_[2]
                       for o_ in cards_):
                    continue
                x[c] = round(want, 2)
                cd[1], cd[2] = round(lo_, 2), round(hi_, 2)
        return ops

    acts = []
    for a in range(act_count):
        ops = []
        for r in (n.id for n in nodes if n.act == a and n.id in roots):
            ext, ids_r, mark_w = 0.0, [], len(warns)
            q = [r]
            while q:
                c_ = q.pop()
                ids_r.append(c_)
                q += kids.get(c_, [])
            for _ in range(8 if extend else 1):
                W_["w"], W_["o"] = WORLD_W + ext, (ext / 2 if ext else 0)
                need[0] = 0.0
                del warns[mark_w:]
                cx = at(r, T["CX"] + W_["o"], T["CARD_W"])
                one = settled(r, [card(r, T["ROOT_GAP"])]
                              + children(r, cx, T["CARD_W"], True))
                if need[0] < 1 or not extend:
                    break
                ext += 2 * -(-need[0] // 2)
            # moved back by the room opened on the left, then right until the leftmost
            # card is clear of the left margin: the board only ever opens to the right
            ids_x = [i_ for i_ in ids_r if i_ in x]
            left = min(x[i_] - w[i_] / 2 for i_ in ids_x) - W_["o"]
            sh_ = max(0.0, T["MARGIN"] - left) if extend else 0.0
            for i_ in (ids_x if (W_["o"] or sh_) else ()):
                x[i_] = round(x[i_] - W_["o"] + sh_, 2)
            if ext or sh_:
                # the hub centred over its branch row
                row_ = [k for k in kids.get(r, []) if k in x and k not in floated]
                if row_ and hint(r, "x") is None and not hint(r, "dx"):
                    x[r] = round((min(x[k] for k in row_) + max(x[k] for k in row_)) / 2, 2)
                right = max(x[i_] + w[i_] / 2 for i_ in ids_x)
                wide_r[0] = max(wide_r[0], right + T["MARGIN"] - WORLD_W)
                if not open_at:
                    open_at.append(r)
            ext_room[0] = max(ext_room[0], ext)
            W_["w"], W_["o"] = WORLD_W, 0
            ops += one
        acts.append(ops)

    # Fan: the k children down a spine meet the top of its first card at k
    # equally spaced points (the first at the centre, the rest alternating left,
    # right, further left…) and each line drops from its point to its own child.
    # Offsets stay inside the card (the spacing scales with its width; at the
    # spine card's 270 it is 40-80 px, so the router has room for its 20px
    # corners). A child off the spine's axis, or floated, gets an ordinary line.
    etx = {}
    if lines == "fan":
        groups = []
        for p, ks in spine.items():
            ks = [k for k in ks if k not in floated]
            while ks:                       # one fan per spine the children sit on
                col = [k for k in ks if abs(x[k] - x[ks[0]]) < 1]
                ks = [k for k in ks if k not in col]
                groups.append((p, col))
        for p, ks in groups:
            if len(ks) < 2:
                continue
            half = -(-(len(ks) - 1) // 2)
            s = (w[ks[0]] / 2 - 20) / 115 * max(40, min(80, 115 / half))
            # Every lane must end INSIDE its own child's width as well as the
            # first card's, or the line stops in empty space beside the card
            # (a root with 9 children spaced 40 px apart reached 160 px out on
            # 270 px cards). Squeeze the spacing to fit; past a hair's width
            # the rest keep ordinary straight lines rather than poke out.
            lim = min(w[k] for k in ks) / 2 - 20
            s = min(s, lim / half)
            if s < 8:
                continue
            for j, k in enumerate(ks[1:], 1):
                etx[f"{p}|{k}"] = round(x[ks[0]] + -(-j // 2) * s * (-1 if j % 2 else 1), 2)
    out = {"x": x, "w": w, "acts": acts, "etx": etx, "top": T["TOP"],
           "act_gap": T["ACT_GAP"], "row_gap": T["ROW_GAP"], "cx": T["CX"], "room": ROOM,
           "bus_span": T["BUS_SPAN"], "bus_above": T["BUS_ABOVE"], "warnings": warns,
           "extend": ext_room[0], "wide": max(0, round(wide_r[0])), "open": open_at[0] if open_at else ""}
    for hk in ("shift", "slide", "at"):
        hv = {i: [float(q) for q in h[hk]] for i, h in H.items()
              if i in by_id and isinstance(h, dict) and h.get(hk)}
        if hv:
            out[hk] = hv
    return out


def plan_js(plan: dict) -> dict:
    """The part of a plan the page needs (it measures heights itself)."""
    out = {k: plan[k] for k in ("x", "w", "acts", "etx", "top", "act_gap", "row_gap", "cx",
                                "bus_span", "bus_above")}
    if plan.get("room"):
        out["room"] = plan["room"]
    for hk in ("shift", "slide", "at"):
        if plan.get(hk):
            out[hk] = plan[hk]
    if plan.get("wide"):
        out["wide"] = plan["wide"]
        out["open"] = plan.get("open", "")
    return out


# The least room kept between a card placed by hand and the cards around it (px,
# each way). The page drops a dragged card only where it is this clear of every
# other card (manual_edit.py), so make_room and separate — which keep the same
# room — have nothing to move, and the build lands every card where the page
# showed it. (Rows the layout stacks itself stay ROW_GAP apart.)
ROOM = 12


def shift_offsets(shift: dict, parent: dict, slide: dict = None) -> dict:
    """Each card's total move from `shift` hints: its own plus every
    ancestor's, so a moved card carries its progeny with it — plus its own
    `slide` (a card slid along its line: it moves alone). {id: (dx, dy)} for
    every card that moves; TREE_GLUE computes the same in the page."""
    out = {}
    shift, slide = shift or {}, slide or {}
    for i in parent.keys() | shift.keys() | slide.keys():
        dx = dy = 0.0
        cur, seen = i, set()
        while cur and cur not in seen:
            seen.add(cur)
            s_ = shift.get(cur)
            if s_:
                dx += s_[0]
                dy += s_[1]
            cur = parent.get(cur) or ""
        s_ = slide.get(i)
        if s_:
            dx += s_[0]
            dy += s_[1]
        if dx or dy:
            out[i] = (dx, dy)
    return out


ROOM_HGAP = 12
CARD_DRAWN_W = 290        # the engine's .node-card width where the plan sets none (TREE CARD_W)


def drawn_w(w: dict, i) -> float:
    """A card's width as the page draws it: one the plan leaves at CARD_W is
    CARD_DRAWN_W wide. make_room and separate measure cards so."""
    v = w.get(i) or TREE["CARD_W"]
    return CARD_DRAWN_W if v == TREE["CARD_W"] else v


def make_room(y: dict, x: dict, h: dict, w: dict, ids: list, moved: set,
              parent: dict, gap: float, top: float) -> bool:
    """Cards a dragged card lands on step out of its way (`moved`: the dragged
    cards, which stay where they were put). Worked out afresh from the unit's
    own layout every time, so a card that made room goes back to its place once
    the dragged card is moved elsewhere. TREE_GLUE's _altoMakeRoom is the same.

    A card whose centre is above the dragged card it meets moves up, with the
    cards on its row, if nothing hangs under them and the unit has room above;
    any other card it meets moves down below it, with everything under it. A card that moved is in the way of
    the rest in turn. `ids` are the unit's cards, `top` its first card's top."""
    if not moved:
        return False
    free = [i for i in ids if i not in moved and i in y]
    if not free:
        return False
    y0 = dict(y)
    ww = lambda i: drawn_w(w, i)
    kids: dict = {}
    for i in free:
        p = parent.get(i)
        if p:
            kids.setdefault(p, []).append(i)
    fset = set(free)

    def rowroot(i):
        while True:
            p = parent.get(i)
            if p in fset and abs(y0[p] - y0[i]) < 1:
                i = p
            else:
                return i

    def _under_moved(i):
        c, n = parent.get(i), 0
        while c and n < 99:
            if c in moved:
                return True
            c, n = parent.get(c), n + 1
        return False

    def unit(i, whole):
        """i and the cards on its row (whole: and everything under them)."""
        out, q = [], [i]
        while q:
            c = q.pop(0)
            out.append(c)
            q += [k for k in kids.get(c, []) if whole or abs(y0[k] - y0[c]) < 1]
        return out

    def near(i, ti, j, tj):
        return (abs(x[i] - x[j]) < (ww(i) + ww(j)) / 2 + ROOM_HGAP
                and ti < tj + h[j] + gap and ti + h[i] + gap > tj)

    def hits(i, t, j):
        # two cards the unit's own layout set this close are left as they were
        if j not in moved and near(i, y0[i] - h[i] / 2, j, y0[j] - h[j] / 2):
            return False
        return near(i, t, j, y[j] - h[j] / 2)

    obst = [i for i in ids if i in moved and i in y]
    order = sorted(free, key=lambda i: (y0[i] - h[i] / 2, x[i], i))
    done, changed = set(), False
    # up: what sits above a dragged card's centre, from the lowest up
    for i in sorted(free, key=lambda i: (-(y0[i] + h[i] / 2), x[i], i)):
        r = rowroot(i)
        if r in done:
            continue
        grp = unit(r, False)
        if len(unit(r, True)) > len(grp):
            continue                # cards hang under it: they all go down together
        if any(_under_moved(k) for k in grp):
            continue                # a dragged card's own progeny never go up past it
        t = {k: y[k] - h[k] / 2 for k in grp}
        lift = 0.0
        again = True
        while again:
            again = False
            for k in grp:
                for j in obst:
                    if j not in grp and y0[k] < y[j] and hits(k, t[k] - lift, j):
                        lift = max(lift, t[k] - (y[j] - h[j] / 2 - gap - h[k]))
                        again = True
        if (lift > 0 and min(t.values()) - lift >= top - 0.5
                and not any(hits(k, t[k] - lift, j) for k in grp for j in obst if j not in grp)):
            for k in grp:
                y[k] -= lift
            obst += grp
            done.update(grp)
            changed = True
    # down: everything else in the way, top first, with what hangs under it
    for i in order:
        if i in done:
            continue
        r = rowroot(i)
        if r in done:
            continue
        if not any(hits(k, y[k] - h[k] / 2, j) for k in unit(r, False) for j in obst
                   if j != k):
            continue
        grp = [k for k in unit(r, True) if k not in done]
        drop, again = 0.0, True
        while again:
            again = False
            for k in grp:
                tk = y[k] - h[k] / 2 + drop
                for j in obst:
                    if j not in grp and hits(k, tk, j):
                        drop += y[j] + h[j] / 2 + gap - tk
                        again = True
                        break
        if drop > 0:
            for k in grp:
                y[k] += drop
            obst += grp
            done.update(grp)
            changed = True
    return changed


def separate(y: dict, x: dict, h: dict, w: dict, ids: list, y0: dict, x0: dict,
             parent: dict, gap: float) -> bool:
    """No two cards of a unit touch once cards have been dragged: after the
    drag and make_room, any two still closer than `gap` (ROOM_HGAP across)
    are parted. The lower one goes down below the other, with what hangs
    under it and the cards on its row (which may move the next one in turn);
    if the other is one of those, it goes alone. A pair that keeps the place
    the unit's own layout gave them, one to the other, is left alone (the
    layout set them so). TREE_GLUE's _altoSeparate is the same."""
    ids = [i for i in ids if i in y]
    ww = lambda i: drawn_w(w, i)
    kids: dict = {}
    for i in ids:
        if parent.get(i):
            kids.setdefault(parent[i], []).append(i)

    def kept(i, j):
        return (abs((y[i] - y[j]) - (y0[i] - y0[j])) < 0.5
                and abs((x[i] - x[j]) - (x0[i] - x0[j])) < 0.5)

    def group(j):
        out, q = [], [j]
        while q:
            c = q.pop(0)
            if c in out:
                continue
            out.append(c)
            q += kids.get(c, [])
            q += [k for k in ids if k not in out and abs(y[k] - y[c]) < 0.5 and kept(c, k)]
        return out

    changed = False
    for _ in range(len(ids) * len(ids) + 1):
        order = sorted(ids, key=lambda i: (y[i] - h[i] / 2, x[i], i))
        hit = None
        for a, i in enumerate(order):
            for j in order[a + 1:]:
                if (abs(x[i] - x[j]) < (ww(i) + ww(j)) / 2 + ROOM_HGAP
                        and y[j] - h[j] / 2 < y[i] + h[i] / 2 + gap and not kept(i, j)):
                    hit = (i, j)
                    break
            if hit:
                break
        if not hit:
            break
        i, j = hit
        g = group(j)
        if i in g:
            g = [j]
        d = y[i] + h[i] / 2 + gap + h[j] / 2 - y[j]
        for k in g:
            y[k] += d
        changed = True
    return changed


def run_plan(plan: dict, nodes, heights: dict):
    """Run a plan over card heights. Returns (centres, xs, world_height);
    centres are card-centre y like resolve()'s positions. The page's _altoTree
    (detail_extras.TREE_GLUE) does exactly this."""
    h, y, x = heights, {}, dict(plan["x"])
    bottom = [0.0]
    row_gap = plan["row_gap"]

    def put(i, top, row_h=None):
        y[i] = top + (row_h if row_h is not None else h[i]) / 2
        bottom[0] = max(bottom[0], y[i] + h[i] / 2)

    def run(op, c):
        kind = op[0]
        if kind == "card":
            c += op[3] if len(op) > 3 else 0
            put(op[1], c)
            return c + h[op[1]] + op[2]
        if kind == "row":
            c += op[3] if len(op) > 3 else 0
            rh = max(h[i] for i in op[1])
            for i in op[1]:
                put(i, c, rh)
            return c + rh + op[2]
        if kind == "seq":
            for o in op[1]:
                c = run(o, c)
            return c
        if kind == "par":
            ends = [run(o, c) - row_gap for o in op[1]]
            return max(ends) + op[2] if ends else c
        if kind == "band":
            cards, blocks, rg, gap, drop = op[1], op[2], op[3], op[4], op[5]

            def lay(flip):
                tops, sky = {}, []                       # sky: (lo, hi, bottom)
                # a card with an `after` (6th entry) hangs from that card: it comes
                # once the rest are placed, no earlier than `rowgap` under it
                dep = lambda k: len(cards[k]) > 5
                for k in sorted(range(len(cards)),
                                key=lambda k: (9 if dep(k) else cards[k][3] ^ flip, k)):
                    i, lo, hi, _, dy = cards[k][:5]
                    base = c if dep(k) else c + (cards[k][3] ^ flip) * drop
                    under_ = [tops[cards[k][5]] + h[cards[k][5]] + rg] if dep(k) else []
                    tops[i] = max([base] + under_
                                  + [b + rg for l, r_, b in sky if l < hi and lo < r_]) + dy
                    sky.append((lo, hi, tops[i] + h[i]))
                return tops, sky
            tops, sky = lay(0)
            if len(op) > 6:
                alt = lay(1)
                # the shorter band; when equally short, the one that keeps the
                # other cards higher (a tall card on the lower row holds nothing up)
                score = lambda t, s_: (max(b for _, _, b in s_), sum(t.values()))
                a0, a1 = score(tops, sky), score(*alt)
                if a1[0] < a0[0] - 1e-9 or (abs(a1[0] - a0[0]) <= 1e-9 and a1[1] < a0[1] - 1e-9):
                    tops, sky = alt
            for i, t in tops.items():
                put(i, t)
            for lo, hi, o in blocks:
                top = max([c] + [b + gap for l, h, b in sky if l < hi and lo < h])
                sky.append((lo, hi, run(o, top) - row_gap))
            return max(b for _, _, b in sky) + gap
        # float / pinned; a 4th entry "mid" pins a card's CENTRE, whatever its
        # height (solar.solar_tree_plan: circles at their orbit positions)
        mid = len(op) > 3 and op[3] == "mid" and op[1][0] == "card"
        run(op[1], (op[2] if len(op) > 2 else c) - (h[op[1][1]] / 2 if mid else 0))
        return c

    # `shift` hints move a card and its progeny after its unit is laid out:
    # nothing else in the unit moves, and the units below start under it.
    # Cards they land on make room (make_room); the units below start under it.
    par = {n.id: n.parent for n in nodes}
    off = (shift_offsets(plan.get("shift"), par, plan.get("slide"))
           if plan.get("shift") or plan.get("slide") else {})
    act_of = {n.id: n.act for n in nodes}
    cur = plan["top"]
    for a, ops in enumerate(plan["acts"]):
        if a and ops:
            cur = bottom[0] + plan["act_gap"]
        start = cur
        for op in ops:
            cur = run(op, cur)
        # `at`: where the owner's page showed a card (before its shifts), in place of the layout's own
        anchored = [i for i, v in (plan.get("at") or {}).items() if act_of.get(i) == a and i in y]
        # (the layout's own places: an anchored card that now touches another, a card grown taller say, is
        # separated from it like a dragged one)
        pre = {n.id: (y[n.id], x[n.id]) for n in nodes if n.act == a and n.id in y} if anchored else None
        for i in anchored:
            x[i], y[i] = plan["at"][i][0], start + plan["at"][i][1]
        if anchored:
            bottom[0] = max(y[i] + h[i] / 2 for i in y)
        moved = [i for i in off if act_of.get(i) == a and i in y]
        # (a card whose shifts are the ones it had where the page showed it already stands clear: placed, not moved)
        ats = plan.get("at") or {}
        placed = [i for i in moved if i in ats and len(ats[i]) == 4 and abs(off[i][0] - ats[i][2]) < 0.5
                  and abs(off[i][1] - ats[i][3]) < 0.5]
        moved = [i for i in moved if i not in placed]
        for i in placed:
            x[i] += off[i][0]
            y[i] += off[i][1]
        if moved or anchored:
            mine = [n.id for n in nodes if n.act == a and n.id in y]
            y0, x0 = {i: y[i] for i in mine}, {i: x[i] for i in mine}
            if pre:
                y0, x0 = {i: pre[i][0] for i in mine}, {i: pre[i][1] for i in mine}
            for i in moved:
                x[i] += off[i][0]
                y[i] += off[i][1]
            room = plan.get("room") or row_gap
            make_room(y, x, h, plan.get("w") or {}, mine, set(moved), par,
                      room, start)
            separate(y, x, h, plan.get("w") or {}, mine, y0, x0, par, room)
            bottom[0] = max(y[i] + h[i] / 2 for i in y)
    # anything outside the tree (verify rejects it; still never drop a card)
    for n in nodes:
        if n.id not in y:
            x[n.id] = TREE["CX"]
            put(n.id, bottom[0] + row_gap)
    return y, x, round(bottom[0] + BOTTOM_PAD)


def outline_tree(nodes, act_count: int, heights: dict, placement: dict = None,
                 plan: dict = None):
    """Tree placement for an outline (see TREE). Returns (centres, xs,
    world_height); centres are card-centre y like resolve()'s positions."""
    plan = plan or outline_plan(nodes, act_count, placement)
    return run_plan(plan, nodes, heights)


def placement_check(nodes, plan: dict, y: dict, x: dict, heights: dict) -> dict:
    """What a layout got wrong, for the author to correct with hints: cards
    that overlap, and cards closer to the page edge than the margin."""
    T = TREE
    boxes = [(n.id, x[n.id] - plan["w"].get(n.id, T["CARD_W"]) / 2,
              y[n.id] - heights[n.id] / 2,
              x[n.id] + plan["w"].get(n.id, T["CARD_W"]) / 2,
              y[n.id] + heights[n.id] / 2) for n in nodes if n.id in y]
    boxes.sort(key=lambda b: b[2])
    overlaps = []
    for i, (a, ax0, ay0, ax1, ay1) in enumerate(boxes):
        for b, bx0, by0, bx1, by1 in boxes[i + 1:]:
            if by0 >= ay1 - 2:
                break
            if min(ax1, bx1) - max(ax0, bx0) > 2:
                overlaps.append([a, b])
    # (a unit whose subtrees were wider than the page stands in the room the page
    # opens for it: plan["extend"] wider, half each side)
    ex = plan.get("wide") or 0
    off = [b[0] for b in boxes
           if b[1] < T["MARGIN"] - 1 or b[3] > WORLD_W - T["MARGIN"] + ex + 1]
    return {"overlaps": overlaps[:20], "overlap_count": len(overlaps),
            "off_margin": off[:20]}


def outline_has_categories(nodes) -> bool:
    """Whether an outline's structure gives a tree something to show: a
    concept with outcomes of its own to flank it, or a root that splits into
    at least two sections. A flat list under one root is just a column."""
    kids = outline_kids(nodes)
    roots = _roots(nodes)
    leaf = lambda i: not kids.get(i)
    concept = lambda i: bool(kids.get(i)) and all(leaf(k) for k in kids[i])
    if any(concept(i) for i in kids if i not in roots):
        return True
    return any(sum(1 for k in kids.get(r, []) if not leaf(k) and not concept(k)) >= 2
               for r in roots)


def line_crossings(edges, xs: dict, ys: dict, heights: dict, tree: bool) -> int:
    """How many times the drawn lines cross each other, on the router's basic
    shapes: a vertical when both ends share a column, a straight run when they
    share a row, else down–across–down. A flowing layout turns halfway between
    the ends; a tree turns on one shared elbow under each parent (the
    engine's _altoTreeMid). Lines that meet at a card they share are not a
    crossing, and neither are lines running along one another."""
    mid = {}
    if tree:
        for s, t in edges:
            if ys[t] - heights[t] / 2 > ys[s] + heights[s] / 2:
                mid[s] = min(mid.get(s, float("inf")), ys[t] - heights[t] / 2)
    segs = []
    for k, (s, t) in enumerate(edges):
        sx, sy, tx, ty = xs[s], ys[s], xs[t], ys[t]
        if abs(sx - tx) < 10:
            pts = [(sx, sy), (sx, ty)]
        elif abs(sy - ty) < 1:
            pts = [(sx, sy), (tx, ty)]
        else:
            if tree and s in mid:
                pb = sy + heights[s] / 2
                m = (mid[s] - TREE["BUS_ABOVE"] if mid[s] - pb > TREE["BUS_SPAN"]
                     else pb + (mid[s] - pb) / 2)
            else:
                m = (sy + ty) / 2
            pts = [(sx, sy), (sx, m), (tx, m), (tx, ty)]
        for a, b in zip(pts, pts[1:]):
            segs.append((k, s, t, a, b))
    n = 0
    for i, (k1, s1, t1, a1, b1) in enumerate(segs):
        for k2, s2, t2, a2, b2 in segs[i + 1:]:
            if k1 == k2 or {s1, t1} & {s2, t2}:
                continue
            v, h = ((a1, b1), (a2, b2)) if a1[0] == b1[0] else ((a2, b2), (a1, b1))
            if v[0][0] != v[1][0] or h[0][1] != h[1][1]:
                continue           # both vertical or both horizontal: not a crossing
            x, y = v[0][0], h[0][1]
            if (min(h[0][0], h[1][0]) + 0.5 < x < max(h[0][0], h[1][0]) - 0.5
                    and min(v[0][1], v[1][1]) + 0.5 < y < max(v[0][1], v[1][1]) - 0.5):
                n += 1
    return n


def outline_spokes(nodes, connections: list) -> list:
    """parent → child edges, as `spine` connections.

    Generated at build rather than authored, so the tree stays the single
    source of truth: an authored copy could disagree with `parent` and nothing
    would catch it. An edge the brief already declares wins, keeping its own
    relation and label.
    """
    authored = {(c[0], c[1]) for c in (connections or []) if len(c) >= 2}
    by_id = {n.id for n in nodes}
    spokes = [[n.parent, n.id, "spine"] for n in nodes
              if n.parent and n.parent in by_id
              and (n.parent, n.id) not in authored]
    return spokes + list(connections or [])


def mobile_grid(nodes, columns: int):
    """[colIndex, row] per node in narrative order: ordinal column mapping,
    monotone row counter (+1 normally, +2 when the same mobile column repeats,
    +3 at act boundaries) — mimics the reference build's spacing."""
    order5 = ["far-left", "left", "center", "right", "far-right"]
    if columns == 5:
        cmap = {k: i for i, k in enumerate(order5)}
    else:
        cmap = {"left": 1, "center": 2, "right": 3}
    grid = {}
    row = 0
    prev_col = None
    prev_act = None
    for n in nodes:
        ci = cmap[n.col]
        if prev_act is None:
            row = 0
        elif n.act != prev_act:
            row += 3
        elif ci == prev_col:
            row += 2
        else:
            row += 1
        grid[n.id] = [ci, row]
        prev_col, prev_act = ci, n.act
    world_h = MOBILE_OY + MOBILE_STEP * (row if grid else 0) + 600
    return grid, world_h
