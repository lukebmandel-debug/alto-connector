"""Exam Mode: while reading an exam hypo, build one decision tree per claim, stage by stage, from the page's own outline.

Luke, 2026-12-02: "It will be a hybrid of search and manually building a decision tree. Say i am reading a hypo on an exam, and I see a
negligence claim, the engine would be preloaded to build a decision tree going through each of the five elements. i would be able to do this
for every possible claim I find in the hypo without losing any of the trees. It will need to work with no internet when the file is
downloaded. ... Search results should only show the options at the stage in the tree you are at." ("don't forget about other units")

Nothing here is legal content. A page whose owner switched Exam Mode on (brief.exam, set_exam_mode) names its CLAIM cards; everything else is
read off the outline at build time:
  * a claim's STAGES are its card's element chips (Node.entity_ids, the tort's checklist), plus its parent's when the parent is not a unit's
    top card (Trespass → Trespass to Land), ordered as the page orders its chips, with the chips only one unit uses first (Defect before Duty);
  * an element's OPTIONS are (a) the element page's decision trees for this claim (the entity's sections that carry a tree, matched to the
    claim by their heading, "Negligence: land occupiers: how to decide") and (b) the outcome cards (cards with a value of the page's
    outcome filter, Liable / Not Liable) under the claim that carry that element's chip;
  * DEFENSE stages are the children of a "Defenses" card under the claim (each child's outcome cards are its options), or cards the owner
    names.
At run time the trees come from window._ALTO_DT (subtree.py), the cards from NODES_SRC and the chips from CHARS / ENVS / THEMES, so the page
carries only a small table of ids. The work is kept in this browser (localStorage), never sent anywhere; no network, no hosted script, so a
downloaded page works offline. A page without brief.exam is byte-identical to one built before Exam Mode.
"""
from __future__ import annotations

import re

from . import exam_balance, exam_consider, exam_defbox, exam_defchecks, exam_defscale, exam_gates, exam_subs, exam_under
from .sanitize import js_json

_STOP = {"with", "from", "that", "this", "into", "their", "what", "when", "does", "your", "only", "more", "than", "them", "have"}
_SCOPE_END = re.compile(r"\s*:\s*(how to decide|met or not)\s*$", re.I)
_DEFENSES = re.compile(r"^\s*defen[cs]es?\b", re.I)
MAX_CLAIMS = 40


def _stems(s: str) -> set:
    return {w[:4] for w in re.findall(r"[a-z]+", (s or "").lower()) if len(w) >= 4 and w not in _STOP}


def _g(o, k, d=None):
    return o.get(k, d) if isinstance(o, dict) else getattr(o, k, d)


_DAMAGES = re.compile(r"^damages?(?:$|[-_])", re.I)


def check(exam) -> None:
    """Shape only (brief validation); card ids are checked against the nodes by the tool and skipped at build."""
    from .brief import BriefError
    if exam is None:
        return
    if not isinstance(exam, dict) or not isinstance(exam.get("claims"), list) or not 1 <= len(exam["claims"]) <= MAX_CLAIMS:
        raise BriefError(f"exam: {{claims: [{{card, title?, also?, elements?, screens?, defenses?, balance?, balances?, steps?}}]}} with 1-{MAX_CLAIMS} claims")
    if exam.get("input", "text") not in ("text", "search"):
        raise BriefError("exam.input: 'text' (a text box per element; the default) or 'search' (search and preloaded questions)")
    for c in exam["claims"]:
        if not isinstance(c, dict) or not isinstance(c.get("card"), str) or not c["card"]:
            raise BriefError("exam.claims: each claim is {card: node id, elements?: [chip ids], screens?: [chip ids], defenses?: [node ids], undisputed?: [chip ids]}")
        for k in ("elements", "screens", "defenses", "undisputed"):
            if k in c and not (isinstance(c[k], list) and all(isinstance(x, str) for x in c[k]) and len(c[k]) <= 30):
                raise BriefError(f"exam.claims {c['card']}: {k} is a list of ids")
        if "short" in c and not (isinstance(c["short"], str) and c["short"].strip() and len(c["short"]) <= 14):
            raise BriefError(f"exam.claims {c['card']}: short is the claim type's short name on its tab, 1-14 characters")
        lb = c.get("labels")
        if lb is not None and not (isinstance(lb, dict) and len(lb) <= 30 and all(isinstance(k, str) and isinstance(v, str) and v.strip() and len(v) <= 80 for k, v in lb.items())):
            raise BriefError(f"exam.claims {c['card']}: labels is {{element chip id: label shown for that element in this claim}}")
        exam_balance.check(c)
        exam_gates.check(c)
        exam_subs.check(c)
        exam_under.check(c)
        exam_defbox.check(c)
        exam_defchecks.check(c)
        exam_defscale.check(c)
        exam_consider.check(c)
    exam_under.check_exam(exam)
    exam_consider.check_exam(exam)


def table(brief, nodes) -> dict | None:
    exam = getattr(brief, "exam", None)
    if not exam or getattr(brief, "mode", "") not in ("", "outline", "timeline"):
        return None
    by = {n.id: n for n in nodes}
    kids: dict = {}
    for n in nodes:
        kids.setdefault(n.parent or "", []).append(n)
    ents = {e.id: e for e in brief.entities}
    eorder = {e.id: i for i, e in enumerate(brief.entities)}
    flt = next((f for f in (brief.filters or []) if len(_g(f, "values") or []) == 2), None)
    fid = _g(flt, "id") if flt else ""
    fvals = [_g(v, "id") for v in (_g(flt, "values") or [])] if flt else []

    def side(n):
        v = (n.filters or {}).get(fid) if fid else None
        return "" if v is None else "l" if v == fvals[0] else "n" if v == fvals[1] else ""

    def under(root):
        out, stack = [], list(kids.get(root.id, []))
        while stack:
            n = stack.pop(0)
            out.append(n)
            stack[0:0] = kids.get(n.id, [])
        return out

    def chain(n):
        out, p = [], by.get(n.parent)
        while p is not None and len(out) < 20:
            out.append(p)
            p = by.get(p.parent)
        return out

    from .numbering import outline_numbers
    from .sanitize import plain_text
    try:
        from .brief import unit_nos
        nums = outline_numbers(nodes, len(brief.acts), unit_nos(brief))[0]
    except Exception:
        nums = {}

    def ctx(n):   # the sub-topic a card sits under, as the outline numbers it: "2.a.3 Affirmative Acts: …"
        p = by.get(n.parent)
        return ((nums.get(p.id, "") + " ") if nums.get(p.id) else "") + p.title if p is not None else ""

    # an element's trees, by the section's heading (before ": how to decide")
    trees, rules, mcs = {}, {}, {}
    for e in brief.entities:
        for i, s in enumerate(e.sections or []):
            scope = _SCOPE_END.sub("", s.h or "").strip() or e.name
            if getattr(s, "tree", None) and (s.tree or {}).get("nodes"):
                trees.setdefault(e.id, []).append((f"c-{e.id}-{i}", scope, _stems(scope)))
            elif getattr(s, "columns", None) and (s.t or "").strip():
                # the element in one line FOR THAT TORT (the element page's "<Tort>: met or not" section): a claim's rule line
                lead = re.sub(r'<span class="(?:amc|adt)-slot"[^>]*hidden>.*?</span>', '', s.t, flags=re.S)   # (not the hidden search words columns.py adds)
                rules.setdefault(e.id, []).append((" ".join(plain_text(lead).split()), scope, _stems(scope)))
                mcs.setdefault(e.id, []).append((f"c-{e.id}-{i}", scope, _stems(scope)))   # its Met / Not met lists (columns.py)
    # a defense's trees: every entity section headed "<Defense>: <topic>: how to decide" whose first part is the defense
    # group's title (case and punctuation aside), labelled by the rest ("express"); the outcome cards stay as they are
    def _norm(t):
        return " ".join(re.sub(r"[^a-z0-9§]+", " ", (t or "").lower()).split())

    def deftrees(title):
        want, out = _norm(title), []
        if not want:
            return out
        for e in brief.entities:
            for k, scope, _ in trees.get(e.id, []):
                head, _, rest = scope.partition(":")
                if _norm(head) == want:
                    out.append([k, rest.strip() or scope])
        return out

    # chips only one unit uses come first in a claim's checklist (Defect before Duty)
    units_of: dict = {}
    for n in nodes:
        for c in n.entity_ids or []:
            units_of.setdefault(c, set()).add(n.act)

    wanted = [c for c in exam.get("claims") or [] if c.get("card") in by]
    claims = []
    gated = any(exam_gates.used(c) or exam_subs.has_balance(c) for c in wanted)
    for spec in wanted:
        card = by[spec["card"]]
        anc = chain(card)
        # the claim's other cards (a second card, a balance's two sides: exam_balance.py): their chips, trees and cards are the claim's too
        also = [by[x] for x in exam_balance.card_ids(spec) if x in by]
        if spec.get("elements") or (exam_gates.used(spec) and "elements" in spec):   # steps alone: elements: [] means none
            els = [x for x in spec["elements"] if x in ents]
        else:
            els = list(card.entity_ids or [])
            if anc and anc[0].parent:      # the parent, unless it is a unit's top card
                els += [x for x in anc[0].entity_ids or [] if x not in els]
            els += [x for a in also for x in a.entity_ids or []]
            els = sorted((x for x in dict.fromkeys(els) if x in ents),
                         key=lambda x: (len(units_of.get(x, ())) != 1, eorder[x]))
        # prerequisite screens (exam_screens.py): worked before the elements, and never one of them
        scr = list(dict.fromkeys(x for x in spec.get("screens") or [] if x in ents))
        els = [x for x in els if x not in scr]
        sibs = [by[c["card"]] for c in wanted if c["card"] != card.id and by[c["card"]].parent == card.parent]
        mine = _stems(card.title) | set().union(*(_stems(a.title) for a in anc)) if anc else _stems(card.title)
        clash = set().union(*(_stems(s.title) for s in sibs)) - mine if sibs else set()
        inside = [n for n in under(card)]
        for a in also:
            inside += [n for n in [a] + under(a) if n.id != card.id and n not in inside]
        stages = []
        def best(pool):
            out = best_for(pool, [card] + anc)
            for a in also:
                out += [x for x in best_for(pool, [a] + chain(a)) if x not in out]
            return out
        def best_for(pool, levels):
            for li, lv in enumerate(levels):
                own = _stems(lv.title)
                if not own:
                    continue
                cand = [(len(own & st) / len(own), k, sc) for k, sc, st in pool if own & st and not (li and clash & st)]
                if cand:
                    top = max(c[0] for c in cand)
                    return [[k, sc] for s_, k, sc in cand if s_ == top]
            return []
        for el in scr + els:
            pick = best(trees.get(el, []))
            # the claim's own rule line: the "met or not" section of the tree it uses, else the one that names the claim; never another tort's
            rl = [r for r, sc, _ in rules.get(el, []) if pick and sc == pick[0][1]] or [k for k, _ in best(rules.get(el, []))]
            cards = [[n.id, ctx(n)] for n in inside if side(n) and el in (n.entity_ids or [])]
            # labels: this claim's own name for a shared element (Luke 2026-12-13: "Intentional", not "Intent", for trespass)
            st = {"e": el, "t": ((spec.get("labels") or {}).get(el) or "").strip() or ents[el].name, "r": rl[0] if rl else "", "tr": pick, "cd": cards}
            # element search (B-1203-ELEMSEARCH) also reads the claim's "met or not" lists: the ones beside its trees, else the best named
            scs = {x[1] for x in pick}
            mc = [[k, sc] for k, sc, _ in mcs.get(el, []) if sc in scs] or best(mcs.get(el, []))
            if mc:
                st["mc"] = mc
            # starts "Not in dispute" (Luke 2026-12-03: damages is never in dispute, just mentioned): the claim's own list, else a damages element by id
            if el not in scr and (el in (spec.get("undisputed") or []) or ("undisputed" not in spec and _DAMAGES.match(el))):
                st["nd"] = 1
            sb = next((x for x in spec.get("subsections") or [] if x.get("element") == el), None)
            if sb and el not in scr:      # the element opens into its outline card's child concept cards (exam_subs.py)
                st.update(exam_subs.stage_data(sb, el, inside, kids, by, side, lambda n: len(chain(n))))
            stages.append(st)
        dfs = []
        groups = [by[x] for x in spec.get("defenses") or [] if x in by]
        if not groups:
            for n in inside:
                if _DEFENSES.match(n.title or ""):
                    groups += kids.get(n.id, [])
        for gnode in groups:
            cards = [[n.id, ctx(n)] for n in ([gnode] + under(gnode)) if side(n)]
            dtr = deftrees(gnode.title)
            if cards or dtr:
                dfs.append({"g": gnode.id, "t": gnode.title, "cd": cards, **({"tr": dtr} if dtr else {})})
        act = brief.acts[card.act] if 0 <= card.act < len(brief.acts) else None
        title = (spec.get("title") or "").strip() or " / ".join([card.title] + [a.title for a in also])
        extra = {"al": [a.id for a in also]} if also else {}
        if gated:      # steps or several balances anywhere on the page (exam_gates.py)
            extra.update(exam_gates.data(spec, by, scr, els, len(dfs)))
        elif spec.get("balance"):
            extra["bl"] = exam_balance.data(spec["balance"], by)
        if spec.get("negates"):       # a defense that negates elements / limits recovery (exam_defbox.py)
            extra.update(exam_defbox.data(spec, dfs, stages[len(scr):]))
        if spec.get("defense_checks"):    # a checklist inside a defense's box (exam_defchecks.py)
            extra.update(exam_defchecks.data(spec, dfs))
        if spec.get("consider"):       # "Also consider" lines in the Conclusion box (exam_consider.py)
            extra["co"] = exam_consider.data(spec)
        if spec.get("defense_scales"):    # a rule scale inside a defense's box (exam_defscale.py)
            extra.update(exam_defscale.data(spec, dfs))
        if (spec.get("short") or "").strip():
            extra["sh"] = spec["short"].strip()      # the claim type's short name on its tab
        claims.append({"id": card.id, "t": title, "u": act.short if act else "", "c": act.color if act else "",
                       "st": stages[len(scr):], "df": dfs, **({"sc": stages[:len(scr)]} if scr else {}), **extra})
    for cl in claims:
        spec = next(x for x in wanted if x["card"] == cl["id"])
        if exam_under.has(spec):
            cl["un"] = exam_under.data(spec, claims)
    if not claims:
        return None
    names = [_g(v, "name") for v in (_g(flt, "values") or [])] if flt else []
    return {"tl": brief.timeline_id, "in": "search" if exam.get("input") == "search" else "text", "sides": names[:2], "fv": fvals[:2], "claims": claims}


def block(brief, nodes) -> str:
    """The Exam workspace (data, style, script) on a page that has Exam Mode on; nothing otherwise."""
    t = table(brief, nodes) if brief is not None else None
    if not t:
        return ""
    # Owner-only (Luke 2026-12-04: "if i share a file that has exam mode in it, exam mode doesn't go with it"): data, style and script ride in
    # ONE script tagged as the page's owner-only block (detail_extras.LOCAL_BLOCK_ID), which every share snapshot empties
    # (reidentify.strip_local here, _reidentify in alto-cloud.js) — so a share link carries no Exam byte, while the owner's own page,
    # preview and offline copy keep it whole. The style is put back where the <style> stood, just before this script.
    css = CSS[CSS.index(">") + 1:CSS.rindex("</style>")]
    js = JS
    if any(c.get("sc") for c in t["claims"]):
        from .exam_screens import apply
        js, css = apply(js, css)
    pb = exam_subs.table_balances(t)     # a part's own balance (exam_subs.py) runs on the gates' balance code
    if any(c.get("or") for c in t["claims"]) or pb:
        allb = pb + [b for c in t["claims"] for b in c.get("bs") or []]
        js, css = exam_gates.apply(js, css, labels=any(b.get("a") for b in allb), guide=any(b.get("gu") for b in allb),
                                  when=any(it.get("w") for c in t["claims"] for f in c.get("fs") or [] for it in f.get("it") or []),
                                  frame=any(c.get("fr") for c in t["claims"]), chips=any(b.get("q") for b in allb))
        if any(f.get("un") or f.get("cr") or f.get("alt") for c in t["claims"] for f in c.get("fs") or []):   # the exception chain (exam_chain.py)
            from . import exam_chain
            js, css = exam_chain.apply(js, css)
    elif any(c.get("bl") or c.get("al") for c in t["claims"]):
        js, css = exam_balance.apply(js, css, labels=any((c.get("bl") or {}).get("a") for c in t["claims"]),
                                     guide=any((c.get("bl") or {}).get("gu") for c in t["claims"]),
                                     chips=any((c.get("bl") or {}).get("q") for c in t["claims"]))
    if any(s.get("sub") is not None for c in t["claims"] for s in c["st"]):
        js, css = exam_subs.apply(js, css, gate=any(not s.get("sub") and s.get("sg") or o.get("ch") for c in t["claims"] for s in c["st"] for o in (s.get("sg") or {}).get("o", [])) or any(not s.get("sub") and s.get("lb") for c in t["claims"] for s in c["st"]),
                                      not_met=any(o.get("n") for c in t["claims"] for s in c["st"] for o in (s.get("sg") or {}).get("o", [])),
                                      checks=exam_subs.table_checks(t), multi=exam_subs.table_multi(t), hand=exam_subs.table_hand(t), lead=exam_subs.table_lead(t), routes=exam_subs.table_routes(t), side=exam_subs.table_side(t), note=exam_subs.table_note(t),
                                      decl=any(s.get("sub") is not None and s.get("sg") for c in t["claims"] for s in c["st"]))
    if any(c.get("un") for c in t["claims"]):       # an underlying tort picked inside a claim (exam_under.py)
        js, css = exam_under.apply(js, css)
    if any(f.get("in") for c in t["claims"] for f in c.get("fs") or []):       # a check inside an element's box (exam_inel.py)
        from . import exam_inel
        js, css = exam_inel.apply(js, css)
        if any(f.get("rs") for c in t["claims"] for f in c.get("fs") or []):   # marks that roll up into the element (exam_split.py)
            from . import exam_split
            js, css = exam_split.apply(js, css)
    from . import exam_mirror      # a chip ticked inside an element's box shows in its own list (exam_mirror.py)
    if exam_mirror.used(t):
        js, css = exam_mirror.apply(js, css, lead=exam_subs.table_lead(t), routes=exam_subs.table_routes(t), note=exam_subs.table_note(t))
    if exam_defbox.used(t):       # a defense that negates elements or limits recovery (exam_defbox.py)
        js, css = exam_defbox.apply(js, css)
    if exam_defchecks.used(t):    # a checklist inside a defense's box (exam_defchecks.py)
        js, css = exam_defchecks.apply(js, css)
    if exam_defscale.used(t):     # a rule scale inside a defense's box (exam_defscale.py)
        js, css = exam_defscale.apply(js, css)
    from . import exam_jury      # a Jury question on a balance shows both sides (exam_jury.py)
    if exam_jury.used(t):
        js, css = exam_jury.apply(js, css)
    js = _lean(js)
    js = js[js.index(">") + 1:js.rindex("</script>")]
    return (owner_open() + "window._ALTO_EXAM=" + js_json(t, separators=(",", ":")) + ";\n"
            + "(function(){var s=document.createElement('style'),m=document.currentScript;s.id='alto-exam-css';s.textContent="
            + js_json(css) + ";if(m&&m.parentNode)m.parentNode.insertBefore(s,m);else(document.head||document.documentElement).appendChild(s);})();"
            + js + "</script>\n")


def owner_open() -> str:
    """The opening tag of an owner-only script: a share snapshot replaces the whole element with an empty _ALTO_LOCAL map."""
    from .detail_extras import LOCAL_BLOCK_ID
    return f'<script id="{LOCAL_BLOCK_ID}">'


def _lean(js: str) -> str:
    return "\n".join(l for l in js.split("\n") if not l.strip().startswith("//"))


CSS = r"""<style id="alto-exam-css">
#alto-exam{position:fixed;z-index:9000;top:0;right:0;bottom:0;width:var(--ex-w,560px);box-sizing:border-box;display:none;flex-direction:column;
  background:var(--surface,#fff);
  border-left:1px solid var(--border);box-shadow:-12px 0 32px rgba(0,0,0,.14);color:var(--text);font:14px/1.42 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;}
html.alto-exam-open #alto-exam{display:flex;}
/* full screen: Exam over the whole page, one wide readable column; Side panel puts it back beside the outline. A phone's sheet already is
   the whole screen, so the toggle is desktop only */
/* full screen as columns: one per element and defense, at least 340px; too many scroll sideways with snap, the open one a little wider;
   each Note sits under its step; the conclusion spans the width below */
html.ex-full:not(.mobile) .ex-body{padding-left:24px !important;padding-right:24px !important;}
html.ex-full:not(.mobile) .ex-tabs{padding-left:24px !important;}
html.ex-full:not(.mobile) .ex-cols.snap{scroll-snap-type:x proximity;}
html.ex-full:not(.mobile) .ex-cols{display:flex;gap:14px;overflow-x:auto;overflow-y:hidden;overscroll-behavior-x:contain;padding:2px 2px 12px;margin:0 0 6px;}
html.ex-full:not(.mobile) .ex-cols>.ex-stage{flex:1 0 340px;min-width:0;scroll-snap-align:start;box-sizing:border-box;padding:12px 12px 14px 30px;
  border:1px solid var(--border);border-radius:14px;background:color-mix(in srgb,var(--surface,#fff) 85%,transparent);}
html.ex-full:not(.mobile) .ex-cols>.ex-stage.now{flex:1.25 0 400px;border-color:var(--ecol,var(--muted));box-shadow:0 0 0 1px var(--ecol,var(--muted));}
html.ex-full:not(.mobile) .ex-cols>.ex-stage::before{display:none;}
html.ex-full:not(.mobile) .ex-cols>.ex-stage:last-child{scroll-snap-align:end;}   /* the row's end is a snap point too: the last columns can be brought in */
html.ex-full:not(.mobile) .ex-cols .ex-dot{left:10px;top:15px;}
html.ex-full:not(.mobile) .ex-cols .ex-row{flex-direction:column;gap:4px;}
html.ex-full:not(.mobile) .ex-cols .ex-note{flex:none;width:100%;}
html.ex-full:not(.mobile) #alto-exam{left:0;width:auto;border-left:0;box-shadow:none;}
html.ex-full:not(.mobile) :is(.ex-rz,.ex-tuck){display:none;}
html.ex-full:not(.mobile) .ex-body{padding-left:max(16px,calc((100% - 980px) / 2));padding-right:max(14px,calc((100% - 980px) / 2));}
html.ex-full:not(.mobile) .ex-tabs{padding-left:max(16px,calc((100% - 980px) / 2));}
html.ex-full:not(.mobile) .ex-note{flex-basis:260px;}
.ex-fs{display:inline-flex;align-items:center;gap:5px;}
.ex-fs svg{width:13px;height:13px;flex:none;}
html.mobile .ex-fs{display:none;}
/* a phone has no tooltips: undo and redo say so */
html.mobile .ex-ur[aria-label="Undo a step"]::after{content:" Undo";font-size:12.5px;}
html.mobile .ex-ur[aria-label="Redo"]::after{content:" Redo";font-size:12.5px;}
/* push, not overlay: the outline, its chip bar and title row end at the panel's edge, so every card can be brought beside it */
html.ex-push:not(.mobile) #canvas{right:var(--ex-dock,0px) !important;width:auto !important;}
html.ex-push:not(.mobile) :is(#nav,#title-bar){right:var(--ex-dock,0px) !important;width:auto !important;}
html.ex-push:not(.mobile) #world::after{display:none;}
html.ex-push:not(.mobile) #detail-page{right:var(--ex-dock,0px) !important;width:auto !important;max-width:none !important;}
.ex-rz{position:absolute;left:-4px;top:0;bottom:0;width:9px;cursor:col-resize;z-index:2;touch-action:none;}
.ex-rz::after{content:"";position:absolute;left:3px;top:0;bottom:0;width:2px;background:transparent;transition:background .15s;}
.ex-rz:hover::after,html.ex-drag .ex-rz::after{background:var(--accent,var(--muted));}
html.ex-drag:not(.mobile) :is(#canvas,#nav,#title-bar,#tab-rail){transition:none !important;}
html.ex-drag,html.ex-drag *{cursor:col-resize !important;user-select:none !important;-webkit-user-select:none !important;}
.ex-tuck{position:absolute;left:-23px;top:112px;width:23px;height:56px;padding:0;z-index:3;border:1px solid var(--border) !important;border-right:none !important;
  border-radius:8px 0 0 8px;background:var(--surface,#fff);color:var(--muted);font-size:17px !important;line-height:1;box-shadow:-4px 0 10px rgba(0,0,0,.08);}
.ex-tuck:hover{color:var(--text);}
html.mobile :is(.ex-rz,.ex-tuck){display:none;}
html.alto-retro .ex-tuck{border-radius:0 !important;}
html.mobile #alto-exam{left:0;width:auto;border-left:0;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px);background:var(--bg,var(--surface));}
#alto-exam button{font:inherit;color:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent;}
.ex-head{display:flex;align-items:center;gap:6px;padding:12px 12px 8px 16px;}
.ex-h{font-size:11px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);flex:1;}
.ex-btn{font-size:12px !important;line-height:1;padding:7px 11px;border-radius:999px;border:1px solid var(--border);background:transparent;white-space:nowrap;}
.ex-btn:hover{border-color:var(--muted);}
.ex-head{flex-wrap:wrap;row-gap:6px;}
.ex-warn,.ex-ask,.ex-hint{display:flex;align-items:center;gap:10px;margin:0 12px 8px 16px;padding:9px 12px;border-radius:10px;font-size:13px;line-height:1.35;}
.ex-warn[hidden],.ex-ask[hidden],.ex-hint[hidden]{display:none;}
.ex-warn{background:#b3261e;color:#fff;font-weight:600;border:2px solid #7f1a15;}
.ex-warn .ex-btn{border-color:#fff;color:#fff;font-weight:700;}
.ex-ask,.ex-hint{border:1px solid var(--border);background:var(--surface,transparent);color:var(--text);}
.ex-warn .ex-wd,.ex-ask .ex-wd,.ex-hint .ex-wd{flex:1;}
html.alto-retro :is(.ex-warn,.ex-ask,.ex-hint){border-radius:0;}
.ex-x{width:30px;height:30px;padding:0;border-radius:50%;border:1px solid var(--border);background:transparent;font-size:16px !important;line-height:1;}
html.mobile .ex-btn{padding:9px 13px;font-size:13px !important;}
html.mobile .ex-x{width:38px;height:38px;}
.ex-tabs{display:flex;gap:6px;padding:0 12px 10px 16px;overflow-x:auto;scrollbar-width:none;border-bottom:1px solid var(--border);flex:none;}
.ex-tabs::-webkit-scrollbar{display:none;}
.ex-tab,.ex-gp{flex:none;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12.5px !important;padding:6px 11px;border-radius:10px;
  border:1px solid var(--border);background:transparent;border-left:3px solid var(--exc,var(--border));}
.ex-tab[aria-selected=true]{background:var(--surface);font-weight:600;border-color:var(--muted);border-left-color:var(--exc,var(--muted));}
.ex-tab:not([aria-selected=true]):not(.ex-new){border-top-color:transparent;border-right-color:transparent;border-bottom-color:transparent;color:var(--muted);}
#alto-exam-board{position:fixed;inset:0;z-index:9600;display:none;flex-direction:column;background:var(--surface,#fff);color:var(--text);font:14px/1.4 -apple-system,system-ui,sans-serif;}
html.alto-exam-open #alto-exam-board.on{display:flex;}
.ex-bdh{flex:none;display:flex;align-items:center;gap:12px;padding:12px 18px;border-bottom:1px solid var(--border);} .ex-bdh b{font-size:16px;flex:1;} .ex-bdh span{color:var(--muted);font-size:12.5px;}
.ex-bdx{border:1px solid var(--border);background:transparent;color:var(--text);border-radius:10px;padding:6px 14px;font-size:13px;cursor:pointer;}
.ex-bdb{flex:1;overflow-y:auto;padding:6px 18px 40px;-webkit-overflow-scrolling:touch;}
.ex-bgh{margin:18px 0 8px;font-weight:700;color:var(--text);display:flex;gap:8px;align-items:baseline;} .ex-bgh i{font-style:normal;font-weight:600;font-size:12px;color:var(--muted);}
.ex-bgh.l1{font-size:17px;border-bottom:2px solid var(--border);padding-bottom:4px;} .ex-bgh.l2{font-size:15px;} .ex-bgh.l3{font-size:13.5px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em;}
.ex-bgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:12px;}
.ex-bc{text-align:left;display:block;font:inherit;color:var(--text);cursor:pointer;border:1px solid var(--border);border-left:4px solid var(--exc,var(--border));border-radius:12px;background:var(--surface,#fff);padding:11px 13px;}
.ex-bc:hover,.ex-bc:focus-visible{border-color:var(--muted);box-shadow:0 1px 8px rgba(0,0,0,.12);}
.ex-bc .pd{font-weight:700;font-size:14.5px;} .ex-bc .fo,.ex-bc .ev,.ex-bc .ty{font-size:12.5px;color:var(--muted);}
.ex-bc .els{margin:8px 0 6px;display:flex;flex-direction:column;gap:2px;} .ex-bc .el{display:flex;justify-content:space-between;gap:10px;font-size:12.5px;} .ex-bc .el em{font-style:normal;font-weight:600;white-space:nowrap;}
.ex-bcx{display:inline-block;margin:8px 0 0;font-size:12px;font-weight:600;color:var(--muted);cursor:pointer;} .ex-bcx:hover,.ex-bcx:focus-visible{color:var(--text);}
.ex-bcl{margin:4px 0 0;padding:6px 0 0;border-top:1px solid var(--border);font-size:12px;line-height:1.4;cursor:default;} .ex-bcr{margin:0 0 4px;} .ex-bcr b{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);}
.ex-bc .dl{font-size:10.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);margin-top:5px;}
.ex-bc .k-l em{color:#1e8e4e;} .ex-bc .k-nd em{color:#1e8e4e;} .ex-bc .k-n em{color:#c0392b;} .ex-bc .k-j em{color:#8a5a00;} .ex-bc .k-gap em{color:#c0392b;} .ex-bc .k-open em,.ex-bc .k-s em{color:var(--muted);font-weight:400;}
html.dark .ex-bc .k-l em,html.dark .ex-bc .k-nd em{color:#5fd391;} html.dark .ex-bc .k-n em,html.dark .ex-bc .k-gap em{color:#ff8a7a;} html.dark .ex-bc .k-j em{color:#f0b54a;}
.ex-bc .vd{border-top:1px solid var(--border);padding-top:6px;font-size:12.5px;font-weight:700;} .ex-bc .vd.vl{color:#1e8e4e;} .ex-bc .vd.vn{color:#c0392b;} .ex-bc .vd.vj{color:#8a5a00;}
html.dark .ex-bc .vd.vl{color:#5fd391;} html.dark .ex-bc .vd.vn{color:#ff8a7a;} html.dark .ex-bc .vd.vj{color:#f0b54a;}
.ex-bc .cn{font-size:12px;color:var(--muted);margin-top:3px;white-space:pre-wrap;}
.ex-tpin{position:sticky;right:0;flex:none;display:flex;align-items:center;gap:6px;margin-left:auto;padding-left:8px;background:var(--surface,#fff);}
html.mobile .ex-tpin{position:static;margin-left:0;} /* a phone's strip is too narrow to pin anything: the controls scroll with the row, as before */
.ex-tgrp{display:inline-flex;align-items:center;gap:2px;font-size:12px;} .ex-grl{font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);margin-right:4px;}
.ex-tgrp .ex-gp{max-width:none;border:0 !important;background:transparent;padding:4px 6px;border-radius:6px;font-size:12px !important;} .ex-tgrp .ex-gp.on{font-weight:700;color:var(--text);text-decoration:underline;text-underline-offset:3px;}
.ex-cb.vn{border-color:#c0392b;background:#c0392b;} .ex-cb.vj{border-color:#d97706;background:#d97706;}
/* the claim's check bubble: a ring, a part-filled ring (n of N decided), a green ✓ when every stage is decided */
.ex-cb{display:inline-flex;align-items:center;justify-content:center;width:12px;height:12px;margin:0 5px -1px 0;border-radius:50%;box-sizing:border-box;
  border:1.5px solid color-mix(in srgb,var(--text) 40%,transparent);vertical-align:-1px;font:700 8px/1 system-ui,sans-serif;color:#fff;flex:none;}
.ex-cb.part{border-color:#1e8e4e;background:conic-gradient(#1e8e4e var(--p,0%),transparent 0);}
.ex-cb.ok{border-color:#1e8e4e;background:#1e8e4e;}
html.mobile .ex-cb{width:13px;height:13px;}
.ex-tab.ex-new{border-style:dashed;border-left-width:1px;color:var(--muted);}
.ex-gp{border-style:dashed !important;border-left-width:1px !important;color:var(--muted);} .ex-gp.on{color:var(--text);border-style:solid;}
.ex-tgp.ex-tge{color:var(--text);border-left:2px solid var(--text);} .ex-tgp.ex-tgt{font-weight:600;text-transform:none;letter-spacing:0;border-left:0;font-style:italic;padding-left:4px;}
.ex-tgp{flex:none;align-self:center;font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);padding:0 2px 0 8px;margin-left:4px;border-left:1px solid var(--border);}
.ex-body{flex:1;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:12px 14px 40px 16px;}
.ex-claim{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 6px;margin:2px 0 6px;font-size:16px;font-weight:600;}
.ex-claim{align-items:flex-end;}
/* P and D: captioned fill-in boxes, solid and tinted so they read as fields (Luke 2026-12-03) */
.ex-fw{display:inline-flex;align-items:center;gap:6px;min-width:0;flex:1 1 180px;max-width:100%;}
.ex-fl{font-size:13px;font-style:italic;color:var(--muted);}
.ex-claim .ex-for,.ex-claim .ex-ev{flex:1 1 auto;min-width:0;width:100%;box-sizing:border-box;}
html.ex-full:not(.mobile) .ex-fw{flex:0 1 340px;}
.ex-tx{display:block;width:100%;box-sizing:border-box;}
#alto-exam .ex-tx{min-height:calc(2.8em + 24px);}
.ex-dx{display:block;width:100%;box-sizing:border-box;} #alto-exam .ex-dx{min-height:calc(2.8em + 24px);}
.ex-arg{margin:0;}
.ex-args{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr));gap:10px;align-items:start;}
.ex-args.one{grid-template-columns:minmax(0,1fr);}
.ex-pcol,.ex-dcol{display:flex;flex-direction:column;gap:6px;min-width:0;box-sizing:border-box;}
.ex-pcol .ex-note,.ex-dcol .ex-note{flex:none;}
.ex-pcol{border-top:4px solid #B84A33;padding-top:7px;}
.ex-dcol.has{border-top:4px solid #2F5A8C;padding-top:7px;}
.ex-dcol.open{border:1.5px dashed #2F5A8C;border-radius:10px;padding:7px 8px 4px;}
.ex-who{font-size:12px;font-weight:600;line-height:1.2;} .ex-who.p{color:#B84A33;} .ex-who.d{color:#2F5A8C;}
html.dark .ex-who.p{color:#e58a74;} html.dark .ex-who.d{color:#8fb3de;}
.ex-dcol.open .ex-dx{background:var(--surface,#fff);border-color:#B9C9DD;border-style:solid;}
.ex-dcol.has .ex-dnc{display:none;}
.ex-dnc{align-self:flex-start;border:0;background:transparent;color:#2F5A8C;font:inherit;font-size:12.5px !important;font-weight:600;padding:5px 0;min-height:30px;cursor:pointer;}
html.dark .ex-dnc{color:#8fb3de;} html.mobile .ex-dnc{font-size:14px !important;min-height:40px;}
.ex-dfold{display:flex;justify-content:space-between;width:100%;box-sizing:border-box;margin:6px 0 0;border:0;border-top:1px solid #DCE5F0;background:#F6F9FC;color:#2F5A8C;font:inherit;font-size:12.5px !important;padding:8px 10px;border-radius:8px;cursor:pointer;min-height:36px;text-align:left;}
html.dark .ex-dfold{background:color-mix(in srgb,#2F5A8C 18%,transparent);border-top-color:#2F5A8C;color:#8fb3de;}
html.mobile .ex-dfold{font-size:14px !important;min-height:44px;}
.ex-dtag{margin-left:auto;font-size:11px;font-weight:600;letter-spacing:.01em;text-transform:none;color:#7A4A00;background:#FCEBC7;border-radius:999px;padding:3px 10px;white-space:nowrap;}
.ex-dtag[hidden]{display:none;}
.ex-sbh .ex-dtag{order:2;margin-left:0;}
.ex-ccg{font-size:11.5px;color:var(--muted);margin:-2px 0 6px;} .ex-ccg b.p{color:#B84A33;} .ex-ccg b.d{color:#2F5A8C;}
html.dark .ex-ccg b.p{color:#e58a74;} html.dark .ex-ccg b.d{color:#8fb3de;}
.ex-sp{display:inline-flex;align-items:stretch;max-width:100%;}
.ex-sp>.ex-chip{border-radius:0;border-left-width:0;border-right-width:0;min-width:0;}
.ex-sp>.ex-chip.pon{background:#B84A33 !important;color:#fff !important;border-color:#B84A33 !important;}
.ex-dm{flex:none;min-width:28px;border:1px solid #D9D3C7;border-radius:0 999px 999px 0;background:#F2F5F9;color:#6F86A3;font:inherit;font-size:12px !important;line-height:1.25;padding:0 8px;cursor:pointer;}
html.dark .ex-dm{background:color-mix(in srgb,#2F5A8C 14%,transparent);border-color:color-mix(in srgb,#2F5A8C 55%,transparent);color:#8fb3de;}
.ex-pm{flex:none;min-width:28px;border:1px solid #D9D3C7;border-radius:999px 0 0 999px;background:#FAF2EF;color:#B58176;font:inherit;font-size:12px !important;line-height:1.25;padding:0 8px;cursor:pointer;}
html.dark .ex-pm{background:color-mix(in srgb,#B84A33 14%,transparent);border-color:color-mix(in srgb,#B84A33 55%,transparent);color:#e0a193;}
.ex-pm.on{background:#B84A33 !important;border-color:#B84A33 !important;color:#fff !important;font-weight:700;}
.ex-pm.ruf:not(.on){border-style:dotted;} .ex-pm.ru{font-size:11px !important;}
html.mobile .ex-pm{min-width:40px;font-size:14px !important;}
.ex-dm.on{background:#2F5A8C !important;border-color:#2F5A8C !important;color:#fff !important;font-weight:700;}
.ex-dm.ruf:not(.on){border-style:dotted;} .ex-dm.ru{font-size:11px !important;}
html.mobile .ex-dm{min-width:40px;font-size:14px !important;}
.ex-ccl{font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:10px 0 6px;}
.ex-ccr{display:flex;flex-wrap:wrap;gap:6px;}
.ex-cch{font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:12px 0 5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%;}
.ex-sel{margin:6px 0 8px;padding:4px 10px 8px;border:1.5px solid color-mix(in srgb,var(--accent) 55%,var(--border));border-radius:10px;background:color-mix(in srgb,var(--accent) 5%,transparent);} html.alto-retro .ex-sel{border-radius:0 !important;} .ex-selt{font-size:11px;font-weight:700;color:var(--text);margin:6px 0 0;} .ex-sel .ex-cch{margin:8px 0 4px;}
.ex-seld{display:flex;align-items:center;gap:8px;margin:8px 0 0;font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);white-space:nowrap;} .ex-seld::after{content:'';flex:1;border-top:1px solid var(--muted);opacity:.5;}
.ex-cct{margin-bottom:2px;} .ex-spw{display:inline-flex;flex-direction:column;align-items:flex-start;max-width:100%;min-width:0;}
.ex-sg{font-size:9.5px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);margin:0 0 2px 4px;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.ex-txt .ex-ur{display:none;}
.ex-cw{display:inline-flex;gap:4px;flex-wrap:wrap;margin-left:6px;}
.ex-br{display:none;}
html.ex-full:not(.mobile) .ex-br{display:block;margin:22px 0 28px;}
.ex-brh{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;margin:0 0 8px;font-size:13px;color:var(--muted);} .ex-brh b{font-size:14px;color:var(--text);}
.ex-brv{position:relative;overflow:auto;max-height:min(86vh,1100px);border:1px solid var(--border);border-radius:14px;background:color-mix(in srgb,var(--surface) 55%,transparent);cursor:grab;overscroll-behavior-x:contain;}
.ex-brv.drag{cursor:grabbing;user-select:none;}
.ex-brw{position:relative;margin:0;transform-origin:0 0;}
.ex-brz{position:relative;margin:0 auto;}
.ex-brc{margin-left:auto;display:inline-flex;align-items:center;gap:4px;} .ex-brc .ex-btn{min-width:30px;padding:2px 8px;} .ex-brc .ex-brp{min-width:42px;text-align:center;font-variant-numeric:tabular-nums;}
.ex-br{position:relative;}
.ex-br.ex-brin .ex-brv{visibility:hidden;}
.ex-brd{position:absolute;left:0;right:0;z-index:20;display:flex;flex-direction:column;box-sizing:border-box;border:1px solid var(--border);border-radius:14px;overflow:hidden;background:var(--bg,var(--surface,#fff));}
.ex-brbar{flex:none;display:flex;padding:8px 10px;border-bottom:1px solid var(--border);background:var(--surface,#fff);}
#alto-exam .ex-brback{font-weight:700;}
#alto-exam .ex-brd #detail-page{position:relative !important;flex:1 1 auto;min-height:0;top:auto !important;left:auto !important;right:auto !important;bottom:auto !important;width:auto !important;max-width:none !important;margin:0 !important;padding:22px 32px 40px !important;overflow-y:auto !important;transform:none !important;background:transparent !important;}
.ex-brs{position:absolute;left:0;top:0;pointer-events:none;overflow:visible;}
.ex-brs .ex-brl{fill:none;stroke:color-mix(in srgb,var(--text) 62%,var(--bg,#888));stroke-width:4.2;stroke-linecap:round;stroke-linejoin:round;opacity:.9;}
.ex-brs .ex-brsh{fill:none;stroke:color-mix(in srgb,var(--surface,#fff) 70%,transparent);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round;}
.ex-brw .ex-brn{position:absolute !important;margin:0 !important;transform:none !important;cursor:pointer;}
.ex-brw .ex-brn::before,.ex-brw .ex-brn::after{display:none !important;}
#alto-exam .ex-brw .ex-brn .node-card{width:100% !important;box-sizing:border-box;height:auto !important;}
.ex-brw .ex-brn.ex-brt .node-card{box-shadow:0 0 0 2px var(--exc,var(--muted));}
.ex-pd{display:inline-flex;flex-direction:column;gap:2px;cursor:text;}
.ex-pdc{font-size:10px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);padding-left:2px;}
.ex-claim input{font:inherit;color:inherit;width:6.5em;min-width:3em;padding:4px 8px;border:1.5px solid color-mix(in srgb,var(--text) 32%,transparent);border-radius:8px;
  background:color-mix(in srgb,var(--text) 6%,var(--surface,#fff));box-shadow:inset 0 1px 2px rgba(0,0,0,.06);}
.ex-claim input::placeholder{color:color-mix(in srgb,var(--text) 45%,transparent);font-weight:500;}
.ex-claim input:hover{border-color:color-mix(in srgb,var(--text) 50%,transparent);}
.ex-v{padding-bottom:5px;}
.ex-claim .ex-ct{padding-bottom:5px;}
.ex-claim .ex-ct{color:var(--exc,var(--text));}
/* Delete claim: a bordered button with a bin; red once it asks, with Cancel beside it */
.ex-del{margin-left:auto;align-self:center;display:inline-flex;align-items:center;gap:5px;font-size:12px !important;font-weight:600;line-height:1;padding:6px 10px;border-radius:999px;
  border:1px solid color-mix(in srgb,#c0392b 40%,var(--border));background:transparent;color:#c0392b;}
.ex-del svg{width:14px;height:14px;flex:none;}
.ex-del:hover,.ex-del:focus-visible{background:color-mix(in srgb,#c0392b 10%,transparent);border-color:#c0392b;}
.ex-del.sure{background:#c0392b;border-color:#c0392b;color:#fff;}
.ex-hmadd{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 2px;} .ex-hmi{flex:1 1 160px;min-width:0;font:inherit;font-size:13px;color:inherit;background:transparent;border:1px solid var(--border);border-radius:8px;padding:5px 8px;}
.ex-hms{margin-top:14px;border-top:2px solid var(--border);padding-top:8px;} .ex-hmh{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;margin:10px 0 4px;font-size:14px;} .ex-hmn{font-size:12px;color:var(--muted);flex:1 1 180px;}
.ex-acbtn.sure{background:#c0392b;border-color:#c0392b;color:#fff;}
@media print{.ex-hmadd{display:none !important;}}
.ex-swb{font-size:12px !important;font-weight:600;padding:4px 0;border:0;background:transparent;color:var(--muted);cursor:pointer;} .ex-swb:hover,.ex-swb:focus-visible{color:var(--text);}
.ex-sweep{padding:2px 16px 0;flex:none;} .ex-swbar{display:block;width:100%;text-align:left;margin:0 0 8px;padding:6px 10px;border:0;border-left:3px solid #c77d12;border-radius:6px;background:color-mix(in srgb,#f0a020 13%,transparent);color:var(--text);font:inherit;font-size:12.5px;font-weight:600;cursor:pointer;} .ex-swbar-bd{width:auto;margin:10px 16px 0;} .ex-swbar:hover,.ex-swbar:focus-visible{background:color-mix(in srgb,#f0a020 22%,transparent);} @media print{.ex-swbar{display:none !important;}} .ex-swl{padding:2px 0 8px;max-height:min(55vh,460px);overflow-y:auto;overscroll-behavior:contain;} .ex-swr{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;padding:5px 0;border-top:1px solid var(--border);font-size:12.5px;line-height:1.35;} .ex-swr.n .ex-swt{color:var(--muted);text-decoration:line-through;}
.ex-swt{flex:1 1 220px;min-width:0;} .ex-swd{flex:1 0 100%;display:flex;flex-wrap:wrap;align-items:flex-start;gap:6px;padding:4px 0 2px 12px;} .ex-swr .ex-swn{flex:1 1 220px;min-width:0;} .ex-acbtn.on{background:var(--surface);border-color:var(--text);}
@media print{.ex-sweep{display:none !important;}}
.ex-nb{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 8px;margin:6px 0;} .ex-nbl{font-size:12px;font-weight:600;color:var(--muted);flex:none;} .ex-nbi{flex:1 1 200px;min-width:0;font:inherit;font-size:13px;color:inherit;background:transparent;border:1px solid var(--border);border-radius:8px;padding:5px 8px;}
.ex-ac{margin-top:8px;} .ex-acb{font-size:12px !important;font-weight:600;padding:4px 0;border:0;background:transparent;color:var(--muted);cursor:pointer;} .ex-acb:hover,.ex-acb:focus-visible{color:var(--text);}
.ex-acr{margin:6px 0 8px;padding:6px 0 0;border-top:1px solid var(--border);font-size:12.5px;line-height:1.4;} .ex-acw{color:var(--muted);} .ex-acy{color:var(--text);}
.ex-acs{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:5px;} .ex-acs .ex-note{flex:1 1 220px;min-width:0;}
.ex-acbtn{font-size:12px !important;font-weight:600;line-height:1;padding:6px 10px;border-radius:999px;border:1px solid var(--border);background:transparent;color:var(--text);cursor:pointer;} .ex-acbtn:hover,.ex-acbtn:focus-visible{border-color:var(--muted);background:var(--surface);}
.ex-acd{font-size:12px;font-weight:600;color:var(--muted);} html.mobile .ex-acbtn{padding:9px 12px;font-size:13px !important;}
@media print{.ex-ac{display:none !important;}}
.ex-dupw{margin-left:auto;align-self:center;display:inline-flex;align-items:center;gap:6px;flex-wrap:wrap;} .ex-dupw + .ex-del{margin-left:6px;}
.ex-dup{font-size:12px !important;font-weight:600;line-height:1;padding:6px 10px;border-radius:999px;border:1px solid var(--border);background:transparent;color:var(--text);cursor:pointer;} .ex-dup:hover,.ex-dup:focus-visible{border-color:var(--muted);background:var(--surface);}
.ex-dupq{font-size:12px;color:var(--muted);}
.ex-rc{display:inline-flex;align-items:center;gap:4px;font-size:11px;font-weight:600;color:#b45309;margin-left:8px;} .ex-rc::before{content:"";width:8px;height:8px;border-radius:50%;background:#d97706;display:inline-block;}
html.mobile .ex-dup{padding:9px 12px;font-size:13px !important;}
@media print{.ex-dupw,.ex-rc{display:none !important;}}
.ex-del-no{align-self:center;font-size:12px !important;line-height:1;padding:6px 10px;border-radius:999px;border:1px solid var(--border);background:transparent;}
html.dark .ex-del:not(.sure){color:#ff8a7a;border-color:color-mix(in srgb,#ff8a7a 45%,transparent);}
html.mobile .ex-del,html.mobile .ex-del-no{padding:9px 12px;font-size:13px !important;}
.ex-tally{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 12px;}
.ex-tally span{font-size:11px;padding:2px 7px;border-radius:999px;border:1px solid var(--border);color:var(--muted);}
#alto-exam .ex-tally .l{color:#1e8e4e;border-color:color-mix(in srgb,#1e8e4e 45%,transparent);}
#alto-exam .ex-tally .n{color:#c0392b;border-color:color-mix(in srgb,#c0392b 45%,transparent);}
#alto-exam .ex-tally .cur{color:var(--text);border-color:var(--text);}
.ex-stage{position:relative;padding:0 0 14px 22px;}
.ex-stage::before{content:"";position:absolute;left:6px;top:20px;bottom:0;width:1.5px;background:color-mix(in srgb,var(--text) 22%,transparent);}
.ex-stage:last-child::before{display:none;} .ex-cols>.ex-stage:last-child::before{display:block;}
.ex-dot{position:absolute;left:0;top:4px;width:13px;height:13px;border-radius:50%;box-sizing:border-box;border:2px solid var(--ecol,var(--muted));background:var(--surface,#fff);}
.ex-stage.done .ex-dot{background:var(--ecol,var(--muted));}
.ex-stage.todo{opacity:.48;}
.ex-sh{display:flex;align-items:center;gap:6px;font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--ecol,var(--muted));margin:0 0 6px;}
.ex-sh svg{width:13px;height:13px;}
.ex-sh .ex-k{font-weight:500;letter-spacing:.04em;text-transform:none;color:var(--muted);}
.ex-node{border:1px solid var(--border);border-radius:12px;padding:8px 10px;margin:0 0 6px;background:color-mix(in srgb,var(--surface) 70%,transparent);}
.ex-node.l{border-left:4px solid #1e8e4e;}
.ex-node.n{border-left:4px solid #c0392b;}
.ex-node.q{border-style:dashed;}
.ex-q{font-size:12.5px;color:var(--muted);}
.ex-edge{display:inline-block;margin:3px 0 0;font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:1px 8px;border-radius:999px;border:1px solid var(--border);color:var(--muted);}
.ex-t{font-weight:600;margin-top:2px;}
.ex-node.l .ex-t{color:#1e8e4e;} .ex-node.n .ex-t{color:#c0392b;}
html.dark .ex-node.l .ex-t,html.dark #alto-exam .ex-tally .l{color:#5fd391;} html.dark .ex-node.n .ex-t,html.dark #alto-exam .ex-tally .n{color:#ff8a7a;}
.ex-x2{font-size:12.5px;color:var(--muted);margin-top:3px;}
.ex-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;}
.ex-chip{display:inline-flex;align-items:center;gap:4px;font-size:11.5px;line-height:1.25;padding:2px 8px;border-radius:999px;border:1px solid;cursor:pointer;max-width:100%;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.ex-chip svg{width:11px;height:11px;flex:none;}
.ex-row{display:flex;align-items:stretch;gap:8px;margin:0 0 6px;}
.ex-row>.ex-node{flex:1 1 auto;min-width:0;margin:0;}
.ex-note,.ex-swn{flex:0 0 172px;box-sizing:border-box;min-height:calc(1.4em + 24px);resize:none;overflow:hidden;field-sizing:content;font:inherit;font-size:12.5px;line-height:1.4;color:inherit;padding:11px;border-radius:10px;
  border:1px dashed var(--border);background:color-mix(in srgb,#ffd84d 9%,transparent);}
html.dark .ex-note,html.dark .ex-swn{background:color-mix(in srgb,#ffd84d 6%,transparent);}
html.mobile .ex-row{flex-direction:column;gap:4px;}
html.mobile .ex-note,html.mobile .ex-swn{flex:none;width:100%;font-size:16px;}
.ex-note:focus,.ex-search:focus,.ex-claim input:focus{outline:none;border-color:var(--accent,var(--muted));border-style:solid;}
.ex-cons{position:relative;margin:0 0 8px;}
.ex-grip{display:inline-block;width:14px;margin:0 3px 0 -2px;cursor:grab;color:var(--muted);font-size:13px;line-height:1;text-align:center;border-radius:4px;}
.ex-grip:focus{outline:1px solid var(--accent,var(--muted));}
.ex-lead{display:flex;align-items:center;}
.ex-cons.ex-dragging,.ex-tab.ex-dragging{opacity:.45;}
.ex-cons.ex-over{box-shadow:0 -3px 0 var(--accent,var(--muted));}
.ex-tab.ex-over{box-shadow:-3px 0 0 var(--accent,var(--muted));}
.ex-chip.ex-rep{border-style:dashed !important;}
.ex-chip.ex-off{opacity:.4;}
.ex-ck{display:inline-flex;align-items:center;justify-content:center;flex:none;width:13px;height:13px;margin:0 1px 0 -4px;border-radius:50%;box-sizing:border-box;
  border:1px solid currentColor;font:700 9px/1 system-ui,sans-serif;font-style:normal;cursor:pointer;opacity:.85;}
.ex-th-add{margin:0 0 8px;}
.ex-theory{margin:0 0 10px;padding:8px 10px;border:1px solid var(--border);border-radius:12px;background:color-mix(in srgb,var(--exc,var(--muted)) 6%,transparent);}
.ex-th{font-size:13px;margin:0 0 8px;} .ex-thl{display:flex;align-items:baseline;gap:4px;} .ex-tht{flex:1;}
.ex-th .ex-chips{margin:3px 0 0;}
.ex-thx{border:0;background:none;color:var(--muted);font-size:13px !important;padding:0 4px;}
.ex-tally button{font:inherit;font-size:11px !important;padding:2px 7px;border-radius:999px;border:1px solid var(--border);background:transparent;color:var(--muted);cursor:pointer;}
#alto-exam .ex-tally .todo{border-style:dashed;}
#alto-exam .ex-tally .cur{color:var(--text);border-color:var(--text);border-style:solid;font-weight:600;}
html.mobile .ex-tally button{font-size:12.5px !important;padding:6px 10px;}
.ex-sh{cursor:pointer;border-radius:6px;}
.ex-sh:focus-visible{outline:2px solid var(--accent,var(--muted));outline-offset:2px;}
.ex-stage.todo{opacity:.8;}
/* every element but the one open says it opens: an Open pill on its heading */
.ex-open{margin-left:auto;font-size:11px !important;font-weight:700;letter-spacing:.02em;text-transform:none;line-height:1;padding:4px 10px;border-radius:999px;
  border:1px solid color-mix(in srgb,var(--ecol,var(--muted)) 55%,transparent);background:color-mix(in srgb,var(--ecol,var(--muted)) 10%,transparent);color:var(--ecol,var(--text));}
.ex-sh:hover .ex-open,.ex-open:hover{background:var(--ecol,var(--muted));color:#fff;border-color:var(--ecol,var(--muted));}
html.mobile .ex-open{padding:8px 12px;font-size:12.5px !important;}
/* the Theory step: its list stays short so the way on is always in view, and the way on is one solid button */
.ex-theory.open .ex-opts{max-height:min(340px,42vh);}
html.mobile .ex-theory.open .ex-opts{max-height:34vh;}
.ex-next{display:block;width:100%;margin:10px 0 2px;font-size:13.5px !important;font-weight:700;padding:10px 14px;border-radius:12px;border:1.5px solid var(--border);background:var(--surface,#fff);text-align:center;}
.ex-next:hover{border-color:var(--muted);}
.ex-next.go{background:var(--exc,var(--accent,#3b82c4));border-color:var(--exc,var(--accent,#3b82c4));color:#fff !important;box-shadow:0 3px 10px rgba(0,0,0,.14);}
.ex-next.go:hover{filter:brightness(1.07);}
html.mobile .ex-next{font-size:15px !important;padding:13px 14px;}
.ex-exit{color:var(--muted) !important;}
html.mobile .ex-head{flex-wrap:wrap;row-gap:8px;} html.mobile .ex-head .ex-x{order:1;} html.mobile .ex-head .ex-btn{order:2;}
.ex-topw{margin:0 0 10px;}
.ex-top{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,255px),1fr));gap:10px;align-items:start;}   /* two halves from a 520px panel, stacked below it */
.ex-top>*{margin:0 !important;min-width:0;overflow-wrap:anywhere;}
.ex-cel{margin:2px 0 8px;padding:6px 8px;border:1px solid var(--border);border-radius:10px;display:flex;flex-direction:column;gap:2px;}
.ex-cell{font-size:10.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-bottom:2px;}
.ex-cr{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 8px;width:100%;text-align:left;font:inherit;font-size:12.5px;padding:4px 6px;border:0;border-radius:7px;background:transparent;color:var(--text);cursor:pointer;}
.ex-cr:hover,.ex-cr:focus-visible{background:color-mix(in srgb,var(--text) 7%,transparent);}
.ex-crn{min-width:0;overflow-wrap:anywhere;} .ex-crs{font-weight:600;color:var(--muted);overflow-wrap:anywhere;}
#alto-exam .ex-cr.k-l .ex-crs{color:#1e8e4e;} #alto-exam .ex-cr.k-n .ex-crs{color:#c0392b;} #alto-exam .ex-cr.k-j .ex-crs{color:#b7791f;}
#alto-exam .ex-cr.k-open .ex-crs,#alto-exam .ex-cr.k-gap .ex-crs{font-style:italic;font-weight:500;}
html.dark #alto-exam .ex-cr.k-l .ex-crs{color:#5fd391;} html.dark #alto-exam .ex-cr.k-n .ex-crs{color:#ff8a7a;} html.dark #alto-exam .ex-cr.k-j .ex-crs{color:#f0b95a;}
.ex-defbox{border:1.5px solid color-mix(in srgb,var(--text) 28%,transparent);border-radius:16px;padding:8px 10px 2px;margin:2px 0 10px;min-width:0;}
.ex-dbh{font-size:11px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);margin:0 0 8px 2px;}
.ex-dbi{min-width:0;}
html.ex-full:not(.mobile) .ex-cols>.ex-defbox{flex:var(--dn,1) 0 calc(var(--dn,1) * 354px + 12px);min-width:0;box-sizing:border-box;margin:0;scroll-snap-align:start;display:flex;flex-direction:column;}
html.ex-full:not(.mobile) .ex-dbi{display:flex;gap:14px;flex:1;padding-bottom:10px;}
html.ex-full:not(.mobile) .ex-dbi>.ex-stage{flex:1 0 340px;min-width:0;box-sizing:border-box;padding:12px 12px 14px 30px;border:1px solid var(--border);border-radius:14px;background:color-mix(in srgb,var(--surface,#fff) 85%,transparent);}
html.ex-full:not(.mobile) .ex-dbi>.ex-stage.now{border-color:var(--ecol,var(--muted));box-shadow:0 0 0 1px var(--ecol,var(--muted));}
html.ex-full:not(.mobile) .ex-dbi>.ex-stage::before{display:none;}
.ex-concl{margin:6px 0 10px 22px;padding:9px 11px;border:1px solid var(--border);border-radius:12px;font-size:13px;}
.ex-cv{margin-bottom:6px;} .ex-cn{width:100%;}
/* answer boxes (Luke 2026-12-03): a question's answers as tick boxes; Jury question opens a lean picker */
.ex-bx{flex:none;display:inline-block;width:13px;height:13px;border:1.6px solid color-mix(in srgb,var(--text) 45%,transparent);border-radius:3.5px;margin-right:7px;vertical-align:-2px;background:var(--bg,transparent);}
.ex-o.bx,.ex-o.lean{display:flex;flex-wrap:wrap;align-items:baseline;} .ex-ah{flex:none;display:inline-flex;align-items:baseline;} .ex-o.bx .ex-ot,.ex-o.lean .ex-ot{flex:1 1 0;min-width:0;}
.ex-o.bx>.ex-os,.ex-o.bx>.ex-chips,.ex-o.bx>.ex-guide,.ex-o.lean>.ex-os{flex:1 0 100%;padding-left:20px;box-sizing:border-box;} .ex-o.bx.on .ex-bx,.ex-o.bx:hover .ex-bx{border-color:var(--exc,var(--text));}
.ex-ans{font-weight:700;margin-right:6px;letter-spacing:.01em;}
.ex-o.jy .ex-ot{font-weight:600;color:#8a5a00;} html.dark .ex-o.jy .ex-ot{color:#f0b54a;}
.ex-o.jy.jo .ex-bx{background:#d08a00;border-color:#d08a00;}
.ex-o.lean{margin-left:22px;padding-top:5px;padding-bottom:5px;}
.ex-lnb{display:inline-block;width:11px;height:11px;border-radius:50%;border:1.6px solid currentColor;margin-right:7px;vertical-align:-1px;opacity:.7;}
.ex-o.ln-p .ex-ot{color:#1e8e4e;} .ex-o.ln-d .ex-ot{color:#c0392b;} html.dark .ex-o.ln-p .ex-ot{color:#5fd391;} html.dark .ex-o.ln-d .ex-ot{color:#ff8a7a;}
.ex-ab{display:flex;flex-wrap:wrap;gap:5px;margin:5px 0 4px;align-items:center;}
.ex-abx{display:inline-flex;align-items:center;font:inherit;font-size:12px;line-height:1.25;padding:3px 9px 3px 6px;border-radius:7px;border:1px solid var(--border);background:transparent;color:var(--text);cursor:pointer;text-align:left;max-width:100%;}
.ex-abx .ex-bx{width:12px;height:12px;margin-right:6px;}
.ex-abx:hover:not(:disabled){border-color:color-mix(in srgb,var(--text) 40%,transparent);}
.ex-abx.on{font-weight:700;border-color:var(--exc,var(--text));background:color-mix(in srgb,var(--exc,var(--text)) 9%,transparent);cursor:default;}
.ex-abx.on .ex-bx{background:var(--exc,var(--text));border-color:var(--exc,var(--text));position:relative;}
.ex-abx.on .ex-bx::after{content:"";position:absolute;left:3.2px;top:.4px;width:3px;height:6.5px;border:solid #fff;border-width:0 1.8px 1.8px 0;transform:rotate(45deg);}
.ex-abx.l.on{--exc:#1e8e4e;} .ex-abx.n.on{--exc:#c0392b;} .ex-abx.jy.on{--exc:#d08a00;}
.ex-abx:disabled{opacity:.6;cursor:default;}
.ex-lean{display:inline-flex;align-items:center;gap:3px;margin-left:2px;padding:2px 3px 2px 8px;border-radius:999px;background:color-mix(in srgb,#d08a00 12%,transparent);}
.ex-lc{font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#8a5a00;margin-right:2px;} html.dark .ex-lc{color:#f0b54a;}
.ex-ln{font:inherit;font-size:11.5px;padding:2px 9px;border-radius:999px;border:1px solid transparent;background:transparent;color:var(--text);cursor:pointer;}
.ex-ln.on{background:#d08a00;color:#fff;font-weight:700;}
.ex-node.jy{border-left-color:#d08a00;}
html.mobile .ex-abx{font-size:14px;padding:7px 12px 7px 9px;min-height:36px;} html.mobile .ex-ln{font-size:14px;padding:7px 12px;}
html.mobile .ex-o.lean{margin-left:14px;}
/* an element's conclusion, worked out from its answers, with a note beside it */
.ex-nd{display:flex;align-items:center;gap:6px;margin-top:6px;font-size:12px;font-weight:600;cursor:pointer;width:max-content;max-width:100%;}
.ex-nd input{width:15px;height:15px;margin:0;accent-color:#1e8e4e;cursor:pointer;}
html.mobile .ex-nd{font-size:14px;min-height:36px;} html.mobile .ex-nd input{width:20px;height:20px;}
.ex-ndh{font-size:12px;color:var(--muted);margin:2px 0 0;font-style:italic;}
.ex-ec.k-nd{border-style:solid;border-color:color-mix(in srgb,#1e8e4e 35%,transparent);} .ex-ec.k-nd .ex-ecs{color:#1e8e4e;} html.dark .ex-ec.k-nd .ex-ecs{color:#5fd391;}
.ex-ec{display:flex;gap:8px;align-items:flex-start;margin:8px 0 4px 0;padding:7px 9px;border-radius:10px;border:1px dashed var(--border);}
.ex-ecv{flex:1 1 55%;min-width:0;font-size:12.5px;} .ex-ec .ex-en{flex:1 1 45%;min-width:0;}
.ex-ecl{font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin-right:7px;}
.ex-ecs{font-weight:700;} .ex-ecd{color:var(--muted);font-size:11.5px;margin-top:2px;}
.ex-ec.k-l{border-style:solid;border-color:color-mix(in srgb,#1e8e4e 45%,transparent);} .ex-ec.k-l .ex-ecs{color:#1e8e4e;}
.ex-ec.k-n{border-style:solid;border-color:color-mix(in srgb,#c0392b 45%,transparent);} .ex-ec.k-n .ex-ecs{color:#c0392b;}
.ex-ec.k-j{border-style:solid;border-color:color-mix(in srgb,#d08a00 50%,transparent);} .ex-ec.k-j .ex-ecs{color:#8a5a00;}
.ex-ec.k-gap .ex-ecs{color:#c0392b;font-weight:600;}
html.dark .ex-ec.k-l .ex-ecs{color:#5fd391;} html.dark .ex-ec.k-n .ex-ecs{color:#ff8a7a;} html.dark .ex-ec.k-j .ex-ecs{color:#f0b54a;}
html.mobile .ex-ec,html.ex-full .ex-cols .ex-ec{flex-direction:column;align-items:stretch;} html.mobile .ex-ec .ex-en,html.ex-full .ex-cols .ex-ec .ex-en{width:100%;flex:none;height:auto;}
.ex-ck{position:relative;}
html.mobile .ex-ck::after{content:"";position:absolute;left:50%;top:50%;width:34px;height:34px;transform:translate(-50%,-50%);}   /* a 34px tap target around the bubble */
.ex-ck.on{background:currentColor;-webkit-text-fill-color:#fff;}
.ex-ck.used:not(.on){border-style:dashed;}
.ex-ck.ru{font-size:9px;letter-spacing:-.02em;}
.ex-ck.ruf:not(.on){opacity:1;border-style:dotted;width:9px;height:9px;margin:0 3px 0 -2px;border-style:dotted;}
html.mobile .ex-ck.ruf{width:16px;height:16px;}
.ex-o .ex-ck{width:11px;height:11px;font-size:8px;cursor:default;}
html.mobile .ex-ck{width:22px;height:22px;font-size:13px;}
.ex-mv{display:inline-flex;gap:4px;margin-left:6px;}
.ex-lead .ex-mvb{display:none;}
html.mobile .ex-grip{display:none;}
html.mobile .ex-mv{display:inline-flex;} html.mobile .ex-lead .ex-mvb{display:inline-flex;}
.ex-mvb{align-items:center;justify-content:center;min-width:30px;height:28px;padding:0 6px;border-radius:8px;border:1px solid var(--border);background:transparent;font-size:14px !important;}
.ex-lead .ex-mvb{min-width:26px;height:24px;margin-left:4px;font-size:12px !important;}
.ex-chip .ex-up{font-weight:700;margin-left:2px;cursor:pointer;}
.ex-chip .ex-times{font-weight:600;font-size:.9em;opacity:.75;margin-left:2px;}
.ex-see{display:inline-block;margin-top:6px;font-size:11px !important;font-weight:600;padding:2px 8px;border-radius:999px;border:1px solid var(--border);background:transparent;color:var(--muted);}
.ex-see:hover{color:var(--text);border-color:var(--muted);}
.ex-see-r{margin:0 0 0 6px;padding:1px 7px;font-size:10px !important;letter-spacing:0;text-transform:none;}
.ex-here{margin-top:5px;font-size:11px;color:var(--muted);font-style:italic;}
@keyframes exflash{0%{box-shadow:0 0 0 3px var(--accent,#f5c84c);}100%{box-shadow:0 0 0 0 transparent;}}
.ex-node.ex-flash,.ex-stage.ex-flash>.ex-sh{animation:exflash 1.6s ease-out;}
.ex-cons+.ex-cons{padding-top:4px;}
.ex-cons.alt{margin-left:14px;padding-left:10px;border-left:2px dashed color-mix(in srgb,var(--text) 22%,transparent);}
.ex-from{display:inline-block;margin:0 0 5px;font-size:11px;font-weight:600;padding:1px 8px;border-radius:999px;border:1px dashed color-mix(in srgb,var(--text) 30%,transparent);color:var(--muted);}
.ex-lead{font-size:10.5px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);margin:2px 0 5px;}
.ex-cons.alt>.ex-lead{color:var(--text);}
.ex-act{font-size:11.5px !important;padding:4px 10px;margin:0 0 4px;border-radius:999px;border:1px dashed var(--border);background:transparent;color:var(--muted);}
.ex-act:hover{color:var(--text);border-color:var(--muted);}
.ex-add{margin-top:2px;}
html.mobile .ex-act{font-size:13px !important;padding:8px 12px;}
.ex-pick{border:1px solid var(--muted);border-radius:14px;padding:8px;background:var(--surface);box-shadow:0 6px 18px rgba(0,0,0,.08);}
.ex-search{display:block;width:100%;box-sizing:border-box;font:inherit;font-size:14px;color:inherit;padding:8px 11px;border-radius:10px;border:1px solid var(--border);background:transparent;}
html.mobile .ex-search{font-size:16px;}
.ex-hint{font-size:11px;color:var(--muted);margin:6px 2px 4px;display:flex;gap:8px;flex-wrap:wrap;}
.ex-hint b{font-weight:600;}
.ex-opts:empty{display:none;}
.ex-opts{list-style:none;margin:4px 0 0;padding:0;max-height:max(320px,calc(100vh - 300px));overflow-y:auto;overscroll-behavior:contain;}
html.mobile .ex-opts{max-height:none;}
.ex-g{font-size:10.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);padding:8px 6px 3px;}
.ex-o{padding:7px 8px;border-radius:9px;cursor:pointer;border-left:3px solid transparent;}
.ex-o.l{border-left-color:#1e8e4e;} .ex-o.n{border-left-color:#c0392b;}
.ex-o.on,.ex-o:hover{background:color-mix(in srgb,var(--text) 8%,transparent);}
.ex-o .ex-ot{font-weight:600;font-size:13.5px;}
.ex-o.l .ex-ot{color:#1e8e4e;} .ex-o.n .ex-ot{color:#c0392b;}
html.dark .ex-o.l .ex-ot{color:#5fd391;} html.dark .ex-o.n .ex-ot{color:#ff8a7a;}
.ex-o .ex-os{font-size:12px;color:var(--muted);}
.ex-o .ex-chips{margin-top:3px;pointer-events:none;}
.ex-o .ex-chip{font-size:10.5px;padding:1px 6px;}
/* an option's guiding questions: ▸ opens them in place (never picks); its text line (the analogies) follows */
.ex-gt{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;margin:0 4px 0 -2px;padding:0;border:0;border-radius:5px;background:transparent;
  color:var(--muted);font-size:11px !important;line-height:1;vertical-align:1px;}
.ex-gt:hover,.ex-o.on .ex-gt{background:color-mix(in srgb,var(--text) 10%,transparent);color:var(--text);}
html.mobile .ex-gt{width:30px;height:30px;font-size:14px !important;}
.ex-guide{margin:6px 0 2px 16px;padding:7px 10px;border-left:2px solid color-mix(in srgb,var(--text) 22%,transparent);background:color-mix(in srgb,var(--text) 4%,transparent);
  border-radius:0 8px 8px 0;font-size:12.5px;color:var(--text);cursor:default;}
.ex-gh{font-size:10px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);margin:0 0 3px;}
.ex-gq{margin:0 0 0 16px;padding:0;} .ex-gq li{margin:0 0 3px;} .ex-gq .ex-chips{margin-top:3px;pointer-events:auto;}
.ex-gx{margin-top:5px;color:var(--muted);white-space:pre-line;}
.ex-none{font-size:12.5px;color:var(--muted);padding:8px 6px;}
.ex-done{font-size:13px;color:var(--muted);padding:6px 0 0;}
.ex-empty{color:var(--muted);font-size:13.5px;padding:18px 4px;}
.ex-toast.act{pointer-events:auto;}
#alto-exam .ex-tact{font:inherit;font-weight:700;margin-left:6px;padding:2px 10px;border-radius:999px;border:0;background:var(--surface,#fff);color:var(--text,#111);cursor:pointer;}
.ex-ur{padding:6px 9px !important;font-size:14px !important;}
.ex-toast{position:absolute;left:50%;bottom:18px;transform:translateX(-50%);background:var(--text);color:var(--bg,#fff);font-size:12.5px;padding:7px 13px;border-radius:999px;opacity:0;transition:opacity .2s;pointer-events:none;}
.ex-toast.on{opacity:.92;}
#alto-exam-pill{display:none;position:fixed;z-index:8999;right:12px;bottom:calc(60px + env(safe-area-inset-bottom,0px));font:600 13px -apple-system,system-ui,sans-serif;padding:10px 15px;border-radius:999px;
  border:1px solid var(--border);background:var(--card-glass-bg,var(--surface));-webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px);color:var(--text);box-shadow:0 6px 18px rgba(0,0,0,.18);}
html.mobile.alto-exam-min #alto-exam-pill{display:block;}
/* Retro: square, ink lines; Holo: the glass rim */
html.alto-retro #alto-exam{border-radius:0;box-shadow:none;}
html.alto-retro .ex-brd{border-radius:0 !important;}
html.alto-retro :is(.ex-next,.ex-open,.ex-dup,.ex-acbtn,.ex-del,.ex-del-no,.ex-claim input,.ex-node,.ex-pick,.ex-tab,.ex-gp,.ex-search,.ex-note,.ex-btn,.ex-o,.ex-chip,.ex-x,.ex-wb){border-radius:0 !important;}
html.alto-holo #alto-exam{border-left-color:var(--ho-ac,var(--border));box-shadow:-1px 0 0 var(--ho-ac,transparent),-14px 0 36px rgba(0,0,0,.25);}
html.alto-holo :is(.ex-pick){border-color:var(--ho-ac,var(--muted));}
/* Download PDF: the completed trees as a colour document (Luke 2026-12-02) */
#alto-exam-print{display:none;}
@media print{
  @page{margin:14mm 13mm;}
  html.ex-printing,html.ex-printing body{background:#fff !important;zoom:1 !important;overflow:visible !important;height:auto !important;}
  html.ex-printing body>*:not(#alto-exam-print){display:none !important;}
  html.ex-printing #alto-exam-print{display:block !important;position:static;color:#1d2230;background:#fff;font:10.5pt/1.4 -apple-system,"Helvetica Neue",Arial,sans-serif;
    -webkit-print-color-adjust:exact;print-color-adjust:exact;}
  #alto-exam-print *{-webkit-print-color-adjust:exact;print-color-adjust:exact;box-sizing:border-box;}
  #alto-exam-print svg{width:1em;height:1em;vertical-align:-.12em;margin-right:3pt;}
  #alto-exam-print .xdoc{display:flex;align-items:baseline;justify-content:space-between;border-bottom:2pt solid #1d2230;padding-bottom:4pt;margin-bottom:10pt;}
  #alto-exam-print h1{font:700 17pt/1.2 Georgia,serif;margin:0;} #alto-exam-print h1 span{font-weight:400;color:#5a6478;}
  #alto-exam-print .xdate{color:#5a6478;font-size:9pt;}
  #alto-exam-print .xcl{margin:0 0 16pt;} #alto-exam-print .xcl+.xcl{break-before:auto;}
  #alto-exam-print .xh{break-inside:avoid;break-after:avoid;background:#f2f4f8;border-radius:6pt;padding:7pt 10pt;margin-bottom:8pt;display:flex;flex-wrap:wrap;align-items:center;gap:4pt 10pt;}
  #alto-exam-print .xnum{background:#1d2230;color:#fff;border-radius:50%;width:18pt;height:18pt;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:9.5pt;}
  #alto-exam-print .xfor{font:italic 11pt Georgia,serif;margin-left:8pt;} #alto-exam-print .xpd{font:13pt/1.2 Georgia,serif;} #alto-exam-print .xpd b{font-weight:700;}
  #alto-exam-print .xct{font-weight:700;color:#fff;background:var(--uc);border-radius:999px;padding:1pt 9pt;font-size:10pt;}
  #alto-exam-print .xct small{font-weight:400;opacity:.85;}
  #alto-exam-print .xth{flex-basis:100%;font-size:9.5pt;color:#1d2230;} #alto-exam-print .xth b{color:#5a6478;text-transform:uppercase;font-size:8pt;letter-spacing:.06em;margin-right:4pt;}
  #alto-exam-print .xth small{color:#5a6478;}
  #alto-exam-print .xel{margin:0 0 9pt 4pt;padding-left:10pt;border-left:3pt solid var(--ec);}
  #alto-exam-print .xel h3{break-after:avoid;font-size:11pt;margin:0 0 3pt;color:var(--ec);display:flex;align-items:center;gap:5pt;flex-wrap:wrap;}
  #alto-exam-print .xl0{color:#fff;background:var(--ec);border-radius:3pt;padding:0 4pt;font-size:9pt;}
  #alto-exam-print .xres{color:#1d2230;font-weight:600;background:#eef0f4;border-radius:999px;padding:0 7pt;font-size:9.5pt;}
  #alto-exam-print .xel.xl .xres,#alto-exam-print .xconc.xl{background:#e1f2e7;color:#145c32;}
  #alto-exam-print .xel.xn .xres,#alto-exam-print .xconc.xn{background:#f8e1de;color:#8e2318;}
  #alto-exam-print .xel.xna{border-left-style:dashed;opacity:.6;} #alto-exam-print .xel.xna .xres{font-weight:400;font-style:italic;}
  #alto-exam-print .xrule{break-inside:avoid;font-size:9.5pt;color:#333a48;margin:0 0 4pt;} #alto-exam-print .xrule b{color:var(--ec);margin-right:3pt;}
  #alto-exam-print .xcons{margin:3pt 0 6pt;} #alto-exam-print .xcons.xoth{margin-left:14pt;}
  #alto-exam-print .xfrom{display:inline-block;font-size:8.5pt;color:#5a6478;border:1px dashed #9aa3b2;border-radius:8pt;padding:0 5pt;margin-bottom:2pt;}
  #alto-exam-print .xlead{font-style:italic;color:#5a6478;font-size:9.5pt;margin-bottom:2pt;}
  #alto-exam-print ol.xtree{list-style:none;margin:0;padding:0 0 0 12pt;position:relative;}
  #alto-exam-print ol.xtree:before{content:"";position:absolute;left:4pt;top:2pt;bottom:10pt;border-left:1.5pt solid color-mix(in srgb,var(--ec) 55%,#fff);}
  #alto-exam-print li.xnd{break-inside:avoid;position:relative;margin:0 0 4pt;padding:4pt 7pt;border:1pt solid #dde1e8;border-radius:5pt;background:#fff;}
  #alto-exam-print li.xnd:before{content:"";position:absolute;left:-8pt;top:10pt;width:8pt;border-top:1.5pt solid color-mix(in srgb,var(--ec) 55%,#fff);}
  #alto-exam-print li.xnd.xl{border-color:#9fd0b0;background:#f3faf5;} #alto-exam-print li.xnd.xn{border-color:#e6aaa2;background:#fdf4f3;}
  #alto-exam-print li.xr{opacity:.55;background:#f6f6f6;border-style:dashed;}
  #alto-exam-print .xq{font-size:8.5pt;color:#5a6478;} #alto-exam-print .xt{font-weight:600;}
  #alto-exam-print .xedge{color:var(--ec);font-weight:700;} #alto-exam-print .xx{font-size:9.5pt;color:#333a48;margin-top:1pt;}
  #alto-exam-print .xgd{font-size:9pt;color:#5a6478;margin-top:1pt;}
  #alto-exam-print .xok{color:#fff;background:#1e8e4e;border-radius:50%;width:15pt;height:15pt;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:9pt;}
  #alto-exam-print .xsee{font-size:8.5pt;color:#7a808c;font-style:italic;}
  #alto-exam-print .xcs{display:flex;flex-wrap:wrap;gap:3pt;margin-top:3pt;}
  #alto-exam-print .xc{font-size:8.5pt;border-radius:999px;padding:0 6pt;border:1pt solid color-mix(in srgb,var(--cc) 45%,#fff);background:color-mix(in srgb,var(--cc) 12%,#fff);color:color-mix(in srgb,var(--cc) 70%,#000);}
  #alto-exam-print .xc.xe{background:var(--cc);color:#fff;border-color:var(--cc);} #alto-exam-print .xc.xe svg{fill:currentColor;}
  #alto-exam-print .xc i{font-style:normal;opacity:.75;margin-left:2pt;} #alto-exam-print .xc.xr{opacity:.5;filter:grayscale(1);border-style:dashed;}
  #alto-exam-print .xnote{break-inside:avoid;margin-top:3pt;padding:3pt 6pt;background:#fff8dc;border-left:2.5pt solid #e0b43a;border-radius:2pt;font-size:9.5pt;color:#3d3420;}
  #alto-exam-print .xconc{display:inline-block;font-weight:700;font-size:9.5pt;border-radius:999px;padding:0 8pt;margin-left:12pt;background:#eef0f4;}
  #alto-exam-print .xec{break-inside:avoid;margin:4pt 0 2pt 12pt;font-size:9.5pt;} #alto-exam-print .xec small{color:#5a6478;margin-left:4pt;}
  #alto-exam-print .xec.k-l b{color:#145c32;} #alto-exam-print .xec.k-n b{color:#8e2318;} #alto-exam-print .xec.k-j b{color:#8a5a00;}
  #alto-exam-print .xvl{list-style:none;margin:4pt 0 0;padding:0;font-size:9.5pt;} #alto-exam-print .xvl li{display:flex;justify-content:space-between;gap:8pt;} #alto-exam-print .xvl b{font-weight:600;}
  #alto-exam-print .xdefh{font-size:8.5pt;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#5a6478;margin:6pt 0 2pt;border-bottom:.75pt solid #aab;}
  #alto-exam-print .xverd{break-inside:avoid;margin:6pt 0 8pt;padding:6pt 10pt;border:1.5pt solid #1d2230;border-radius:6pt;font-size:10.5pt;}
  #alto-exam-print .xverd>b{text-transform:uppercase;font-size:8.5pt;letter-spacing:.06em;color:#5a6478;margin-right:4pt;}
}

/* ── the chain (Luke 2026-12-03, CHAINREAD): numbered steps, Q then A, one outcome banner, one colour code ── */
.ex-legend{display:flex;flex-wrap:wrap;gap:2px 12px;font-size:11px;color:var(--muted);margin:2px 0 8px 22px;}
.ex-lg{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:-1px;background:var(--text);}
.ex-lg.l{background:#1e8e4e;} .ex-lg.n{background:#c0392b;} .ex-lg.j{background:#d08a00;}
.ex-row.ex-step{display:flex;gap:9px;align-items:flex-start;margin:0;position:relative;padding:0 0 10px;}
.ex-row.ex-step::after{content:"";position:absolute;left:10.5px;top:24px;bottom:2px;width:1px;background:color-mix(in srgb,var(--text) 18%,transparent);}
.ex-sn{flex:none;width:22px;height:22px;border-radius:50%;background:var(--text);color:var(--surface,#fff);font:700 11.5px/22px system-ui,sans-serif;text-align:center;position:relative;z-index:1;}
.ex-step.via .ex-sn{background:var(--surface,#fff);color:var(--muted);border:1px solid color-mix(in srgb,var(--text) 25%,transparent);width:20px;height:20px;line-height:20px;}
.ex-step>.ex-node{flex:1 1 auto;min-width:0;margin:0;padding:1px 0 0;border:0 !important;background:none;border-radius:0;}
.ex-step .ex-q{font-size:13px;color:var(--text);font-weight:600;line-height:1.35;}
.ex-ql{font:700 10.5px system-ui,sans-serif;letter-spacing:.06em;color:var(--muted);margin-right:6px;}
.ex-step .ex-a{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 7px;margin-top:4px;}
.ex-pill{display:inline-flex;align-items:center;gap:5px;padding:2px 9px;border-radius:7px;background:var(--text);color:var(--surface,#fff) !important;font-weight:600;margin:0;line-height:1.35;}
.ex-pill.l{background:#1e8e4e;} .ex-pill.n{background:#c0392b;} .ex-pill.j{background:#d08a00;} .ex-pill.s{background:color-mix(in srgb,var(--text) 45%,transparent);}
.ex-tick{font-size:11px;}
.ex-why{color:var(--muted);font-size:12px;}
.ex-way{font-size:10.5px;color:var(--muted);border:1px dashed color-mix(in srgb,var(--text) 25%,transparent);border-radius:999px;padding:0 6px;}
.ex-chg{margin-left:auto;font:inherit;font-size:11.5px;color:#4a5ad0;background:none;border:0;padding:0 2px;cursor:pointer;text-decoration:underline;text-underline-offset:2px;} html.dark .ex-chg{color:#9aa6ff;}
.ex-step .ex-ab{margin:6px 0 2px;}
.ex-auth{margin-top:4px;font-size:11.5px;color:var(--muted);line-height:1.5;}
.ex-auth .ex-chips{display:inline;margin:0;}
.ex-auth .ex-chip{display:inline-block;max-width:100%;border:0 !important;background:none !important;padding:0;margin:0;font-size:11.5px;color:var(--text) !important;text-decoration:underline dotted color-mix(in srgb,var(--text) 45%,transparent);text-underline-offset:2px;border-radius:0;}
.ex-auth .ex-chip+.ex-chip::before{content:" · ";color:var(--muted);text-decoration:none;display:inline-block;margin:0 3px;}
.ex-auth .ex-chip .alto-lbl:not(#_):not(#_),.ex-auth .ex-chip .ex-times{display:none;}
.ex-auth .ex-chip:not(#_){white-space:normal;overflow:visible;text-overflow:clip;max-width:none;height:auto;} .ex-auth .ex-chip>span:not(#_){white-space:normal;overflow:visible;text-overflow:clip;max-width:none;} .ex-auth .ex-ck:not(#_){margin-left:0;flex:none;}
.ex-auth .ex-chip.ex-off{opacity:.5;text-decoration:line-through;}
.ex-auth .ex-ck{width:10px;height:10px;font-size:7px;margin-right:3px;vertical-align:1px;}
.ex-auth .ex-up{font-weight:500;color:var(--muted);margin-left:3px;cursor:pointer;} .ex-auth .ex-up::before{content:"(cited above)";} .ex-auth .ex-up{font-size:0;} .ex-auth .ex-up::before{font-size:11px;}
.ex-step .ex-see{display:inline-block;margin-top:3px;font-size:11px;}
.ex-step .ex-note{min-height:calc(1.4em + 14px);display:block;flex:none;width:100%;margin-top:3px;padding:6px;border:1px solid transparent;background:none;color:var(--text);font-size:12px;}
.ex-step .ex-note:not(.has):not(:focus){color:var(--muted);}
.ex-step .ex-note::placeholder{color:#8a7a2a;opacity:.85;}
.ex-step .ex-note.has,.ex-step .ex-note:focus{border:1px dashed var(--border);background:color-mix(in srgb,#ffd84d 9%,transparent);border-radius:8px;}
.ex-out{margin:0 0 10px 31px;border-radius:10px;padding:7px 11px;color:#fff;background:#1e8e4e;}
.ex-out.n{background:#c0392b;} .ex-out.j{background:#d08a00;} .ex-out.s,.ex-out.gap{background:color-mix(in srgb,var(--text) 55%,transparent);}
.ex-ok{font:700 10.5px system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;opacity:.88;}
.ex-ot2{font-weight:700;font-size:14px;line-height:1.3;} .ex-os2{font-size:12px;opacity:.93;margin-top:1px;}
.ex-out.oth{padding:5px 10px;} .ex-out.oth .ex-ot2{font-size:13px;}
.ex-cons.alt{margin-left:31px;padding-left:12px;border-left:3px solid #c0392b;}
.ex-cons.alt:has(.ex-out.l),.ex-cons.alt.pside{border-left-color:#1e8e4e;}
.ex-cons.alt .ex-sn{background:#c0392b;} .ex-cons.alt:has(.ex-out.l) .ex-sn{background:#1e8e4e;}
.ex-cons.alt>.ex-lead{color:#c0392b;}
.ex-ec.slim{border:0;padding:2px 0;margin:2px 0 0;align-items:center;}
.ex-ec.slim .ex-ecv{display:flex;align-items:center;gap:10px;flex-wrap:wrap;} .ex-ec.slim .ex-nd{margin:0;}
.ex-ec.slim .ex-en:not(:focus):placeholder-shown{border-color:transparent;background:none;}
html.ex-full:not(.mobile) .ex-cols .ex-row.ex-step{flex-direction:row;gap:9px;}
html.mobile .ex-row.ex-step{flex-direction:row;}
html.mobile .ex-step .ex-q{font-size:15px;} html.mobile .ex-pill{font-size:15px;padding:4px 11px;} html.mobile .ex-chg{font-size:14px;padding:6px 4px;}
/* element search (B-1203-ELEMSEARCH): one line per finding; a picked finding is a group of its questions with one deciding answer */
#alto-exam .ex-ehint{font-size:12px;color:var(--muted);margin:6px 2px 2px;}
#alto-exam .ex-ehint[hidden]{display:none;}
#alto-exam .ex-o.ex-f{display:flex;align-items:baseline;gap:8px;padding:8px 10px;}
#alto-exam .ex-f .ex-fn{flex:0 1 auto;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
#alto-exam .ex-fc{color:var(--muted);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 1 auto;}
#alto-exam .ex-fc::before{content:"\00b7\00a0";}
#alto-exam .ex-fk{margin-left:auto;flex:none;font-size:11px;color:var(--muted);border:1px solid var(--border);border-radius:999px;padding:0 7px;white-space:nowrap;}
html.mobile #alto-exam .ex-o.ex-f{flex-wrap:wrap;} html.mobile #alto-exam .ex-f .ex-fn{white-space:normal;flex:1 1 0;}
html.mobile #alto-exam .ex-f .ex-fc{order:3;flex:1 0 100%;white-space:normal;}
#alto-exam .ex-cons.ex-grp{padding:10px 12px 4px;border:1px solid var(--border);border-radius:12px;margin:0 0 12px;}
#alto-exam .ex-gh2{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap;margin:0 0 10px;}
#alto-exam .ex-gn{font-weight:700;font-size:14.5px;min-width:0;}
#alto-exam .ex-gh2 .ex-fk{margin-left:auto;} #alto-exam .ex-gh2 .ex-gx2{margin-left:2px;}
#alto-exam .ex-gsub{font-size:10.5px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:4px 0 8px 31px;}
#alto-exam .ex-pr .ex-way{margin-left:6px;white-space:nowrap;}
#alto-exam .ex-pr.dq .ex-sn{background:#c0392b;}
#alto-exam .ex-pr.dec .ex-sn{background:var(--exc,var(--text));box-shadow:0 0 0 3px color-mix(in srgb,var(--exc,var(--text)) 22%,transparent);}
#alto-exam .ex-dk{border-style:solid;color:var(--text);font-weight:600;}
#alto-exam .ex-grp .ex-out{margin-left:31px;} #alto-exam .ex-gauth{margin:-4px 0 10px 31px;}
</style>
"""

JS = r"""<script id="alto-exam-js">
(function(){
  var X = window._ALTO_EXAM; if(!X || !X.claims) return;
  var de = document.documentElement, KEY = 'alto-exam:' + (X.tl || ''), CL = {}, S, box, body, tabsEl, sel = 0, opts = [], toastT = 0;
  X.claims.forEach(function(c){ CL[c.id] = c; });
  var TXT = X['in'] !== 'search';   // a text box per theory / element with its cases and Restatements as check-chips (Luke 2026-12-10); 'search' keeps the older flow
  var PRO = (X.sides && X.sides[0]) || 'Liable', CON = (X.sides && X.sides[1]) || 'Not Liable';
  function mobile(){ return de.classList.contains('mobile'); }
  function el(tag, cls, txt){ var e = document.createElement(tag); if(cls) e.className = cls; if(txt != null) e.textContent = txt; return e; }
  // ── saved on this device only ──
  function norm(St){
    if(!St || !Array.isArray(St.claims)) St = {v:1, cur:null, claims:[]};
    St.claims = St.claims.filter(function(c){ return c && CL[c.c]; }); S = St; S.claims.forEach(migrate); S.claims.forEach(links); if(TXT) S.claims.forEach(function(c){ try{ txMigrate(c); }catch(e){} }); }
  function load(){ var St = null; try{ St = JSON.parse(localStorage.getItem(KEY) || 'null'); }catch(e){ St = null; } norm(St); }
  // ── never lose work (Luke 2026-12-11: the downloaded copy, used offline in Safari) ──
  // every save goes to localStorage AND a second copy in IndexedDB; a write that throws or reads back wrong raises a red banner that stays
  // until work is saved to a file (or a later write works); Save to file / Load from file move the whole state through a .json file;
  // pagehide / visibilitychange write the state once more. No network anywhere.
  var TWO = 0, lsOK = true, wBar = null, idbQ = null, idbBusy = false;
  function idbOpen(cb){ try{ var r = indexedDB.open('alto-exam', 1); r.onupgradeneeded = function(){ try{ r.result.createObjectStore('w'); }catch(e){} }; r.onsuccess = function(){ cb(r.result); }; r.onerror = r.onblocked = function(){ cb(null); }; }catch(e){ cb(null); } }
  function idbPut(js, t){ idbQ = {js:js, t:t}; if(idbBusy) return; idbBusy = true;
    idbOpen(function(db){ var q = idbQ; idbQ = null; if(!db){ idbBusy = false; return; }
      try{ var tx = db.transaction('w', 'readwrite'); tx.objectStore('w').put(q, KEY); tx.oncomplete = tx.onerror = tx.onabort = function(){ db.close(); idbBusy = false; if(idbQ) idbPut(idbQ.js, idbQ.t); }; }catch(e){ try{ db.close(); }catch(x){} idbBusy = false; } }); }
  function idbGet(cb){ idbOpen(function(db){ if(!db) return cb(null); try{ var g = db.transaction('w').objectStore('w').get(KEY); g.onsuccess = function(){ db.close(); cb(g.result || null); }; g.onerror = function(){ db.close(); cb(null); }; }catch(e){ cb(null); } }); }
  function persist(bump){ if(!S) return; if(bump) S.t = Date.now(); var js = JSON.stringify(S), ok = false;
    try{ localStorage.setItem(KEY, js); ok = localStorage.getItem(KEY) === js; }catch(e){ ok = false; }
    lsOK = ok; warn(); idbPut(js, S.t || 0); }
  function save(){ S.claims.forEach(links); persist(true); }
  function warn(){ if(!wBar) return; var hn = box && box.querySelector('.ex-hint'); if(hn && S && S.claims.length) hn.hidden = true; if(lsOK){ wBar.hidden = true; return; } wBar.hidden = false; }
  function restoreCopy(){ if(!S) load(); var raw = null; try{ raw = localStorage.getItem(KEY); }catch(e){}
    idbGet(function(r){ if(!r || !r.js) return; var lt = (S && S.t) || 0; if(!(raw === null || r.t > lt) || r.js === JSON.stringify(S)) return;
      var St = null; try{ St = JSON.parse(r.js); }catch(e){} if(!St || !Array.isArray(St.claims) || !St.claims.length) return;
      norm(St); persist(false); if(drawn) draw(false); if(box) toast('Restored your work from the backup copy'); }); }
  function stamp(){ var d = new Date(), z = function(n){ return (n < 10 ? '0' : '') + n; }; return d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate()) + '-' + z(d.getHours()) + z(d.getMinutes()); }
  function saveFile(){ if(!S) load();
    var js = JSON.stringify({'alto-exam':1, tl:X.tl || '', saved:new Date().toISOString(), state:S}, null, 1);
    var a = el('a'); a.download = ((X.tl || 'outline') + '-exam-work-' + stamp() + '.json').replace(/[^\w.\-]+/g, '-');
    try{ a.href = URL.createObjectURL(new Blob([js], {type:'application/json'})); document.body.appendChild(a); a.click(); setTimeout(function(){ a.remove(); try{ URL.revokeObjectURL(a.href); }catch(e){} }, 4000); }catch(e){ toast('This browser blocked the download'); return; }
    if(wBar && !lsOK){ wBar.querySelector('.ex-wd').textContent = 'Saved to a file. Keep it safe: it is your only copy until saving works again.'; }
    toast('Saved ' + S.claims.length + (S.claims.length === 1 ? ' claim' : ' claims') + ' to a file'); }
  function applyFile(St){ norm(St); if(!S.cur && S.claims.length) S.cur = S.claims[S.claims.length - 1].u; persist(true); if(drawn) draw(false); toast('Loaded ' + S.claims.length + (S.claims.length === 1 ? ' claim' : ' claims') + ' from the file'); }
  function loadFile(f){ if(!f) return; var rd = new FileReader();
    rd.onerror = function(){ toast('Could not read that file'); };
    rd.onload = function(){ var o = null; try{ o = JSON.parse(String(rd.result)); }catch(e){}
      var St = o && o['alto-exam'] && o.state; if(!St || !Array.isArray(St.claims)){ toast('That is not an Exam work file'); return; }
      if(o.tl && X.tl && o.tl !== X.tl){ toast('That file is from a different outline'); return; }
      if(!S) load();
      if(!S.claims.length){ applyFile(St); return; }
      var n = St.claims.length, ask = box.querySelector('.ex-ask'); ask.textContent = '';
      ask.appendChild(el('span', 'ex-wd', 'Replace your ' + S.claims.length + (S.claims.length === 1 ? ' claim' : ' claims') + ' here with the ' + n + ' in the file?'));
      var y = el('button', 'ex-btn ex-wb', 'Replace'), no = el('button', 'ex-btn ex-wb', 'Cancel'); y.type = no.type = 'button';
      y.onclick = function(){ ask.hidden = true; applyFile(St); }; no.onclick = function(){ ask.hidden = true; };
      ask.appendChild(y); ask.appendChild(no); ask.hidden = false; }; rd.readAsText(f); }
  function fileProto(){ try{ return (window.top || window).location.protocol; }catch(e){ return location.protocol; } }
  // a step whose Restatement test spans other elements (tree step `links`, subtree.py: res ipsa's (b) and (c)) opens that step in each
  // linked element's stage, labelled "from …". Kept in step with the picks on every change: one per target however often it is picked,
  // gone when no pick links to it any more (undo, un-pick); its seeded steps (k0) are not undone on their own.
  function own(b){ return b.picks.length - (b.k0 || 0); }
  function links(c){
    var want = {}, st = stages(c);
    c.br.forEach(function(b){ if(b.gp) return; b.picks.forEach(function(p, pi){ if(pi < (b.k0 || 0) || (p.k !== 'q' && p.k !== 't')) return; var tn = tnode(p.key, p.n);
      (tn && tn.lk || []).forEach(function(L){
        var si = -1, key = null; st.forEach(function(S0, i){ if(si < 0 && S0.k === 'e' && S0.s.e === L[0]) si = i; });
        if(si < 0) st.forEach(function(S0, i){ if(si < 0 && S0.k === 'd' && (S0.s.tr || []).some(function(tr){ return tr[0].indexOf('c-' + L[0] + '-') === 0 && tnode(tr[0], L[1]); })) si = i; });
        if(si < 0) return;
        (st[si].s.tr || []).forEach(function(tr){ if(!key && tnode(tr[0], L[1])) key = tr[0]; });
        if(!key) Object.keys(window._ALTO_DT || {}).forEach(function(k){ if(!key && k.indexOf('c-' + L[0] + '-') === 0 && tnode(k, L[1])) key = k; });
        var id = key && si + '|' + key + '|' + L[1]; if(key && !want[id]) want[id] = {s:si, key:key, n:L[1], fr:(L[2] || tn.e || tn.t) + (st[b.s] ? ' \u00b7 ' + st[b.s].s.t : '')}; }); }); });
    var have = {};
    c.br = c.br.filter(function(b){ if(!b.lk) return true; if(want[b.lk] && !have[b.lk]){ have[b.lk] = 1; b.fr = want[b.lk].fr; return true; } return false; });
    var ids = {}; c.br.forEach(function(b){ ids[b.id] = 1; }); c.br = c.br.filter(function(b){ return !b.of || ids[b.of]; });
    if(c.cur != null && !ids[c.cur]) c.cur = null;
    Object.keys(want).forEach(function(id){ if(have[id]) return; var w = want[id], via = [];
      for(var x = tnode(w.key, w.n); x && x.p; x = tnode(w.key, x.p)) via.unshift(x.i);
      var b = {id:++c.n, s:w.s, lk:id, fr:w.fr, picks:[]};
      via.forEach(function(nid){ b.picks.push({k:nid === w.n && !kidsOf(w.key, nid).length ? 't' : 'q', key:w.key, n:nid, f:'', t:++c.n}); });
      if(!via.length) b.st = {key:w.key, n:w.n};
      b.k0 = b.picks.length; c.br.push(b); });
  }
  function cur(){ for(var i = 0; i < S.claims.length; i++) if(S.claims[i].u === S.cur) return S.claims[i]; return null; }
  // ── the page's own data ──
  function card(id){ try{ for(var i = 0; i < NODES_SRC.length; i++) if(NODES_SRC[i].id === id) return NODES_SRC[i]; }catch(e){} return null; }
  function tree(k){ return (window._ALTO_DT || {})[k] || null; }
  function tnode(k, id){ var t = tree(k); if(!t) return null; for(var i = 0; i < t.n.length; i++) if(t.n[i].i === id) return t.n[i]; return null; }
  function kidsOf(k, id){ var t = tree(k); return t ? t.n.filter(function(n){ return (n.p || null) === (id || null); }) : []; }
  // a tree's first question(s): its main root, never D's counter questions (extra roots a step names in `cn`, subtree.py)
  function cset(k){ var t = tree(k), o = {}; (t ? t.n : []).forEach(function(n){ (n.cn || []).forEach(function(id){ o[id] = 1; }); }); return o; }
  function roots(k){ var cs = cset(k); return kidsOf(k, null).filter(function(n){ return !cs[n.i]; }); }
  // the counter questions for a result: its own `cn`, else the nearest step above it that has one
  function counterOf(k, id){ for(var n = tnode(k, id); n; n = n.p ? tnode(k, n.p) : null) if(n.cn && n.cn.length) return n.cn.filter(function(x){ return tnode(k, x); }); return []; }
  function reg(t){ try{ return t === 'char' ? CHARS : t === 'env' ? ENVS : THEMES; }catch(e){ return {}; } }
  function nodeSide(n){ var t = (n.t || '').toLowerCase();
    if(t.indexOf(CON.toLowerCase() + ':') === 0 || t === CON.toLowerCase()) return 'n';
    if(t.indexOf(PRO.toLowerCase() + ':') === 0 || t === PRO.toLowerCase()) return 'l';
    return n.c === 'green' ? 'l' : n.c === 'red' ? 'n' : ''; }
  var FV = X.fv || ['liable', 'not-liable'];
  function cardSide(c){ return c && c.era && c.era === FV[0] ? 'l' : c && c.era && c.era === FV[1] ? 'n' : ''; }
  function cardChips(c){ var q = []; if(!c) return q;
    (c.chars || []).forEach(function(i){ q.push(['char', i]); }); (c.envs || []).forEach(function(i){ q.push(['env', i]); }); (c.themes || []).forEach(function(i){ q.push(['theme', i]); });
    return q; }
  function chipName(q){ var v = reg(q[0])[q[1]]; return v ? v.name : ''; }
  var PG = window._ALTO_CHIPPG || {}, USED = {};
  function off(p, q){ return !!(p && p.x && p.x.indexOf(q[0] + ':' + q[1]) >= 0); }
  // a case or Restatement in a step: in (the default, ✓) or faded out; Luke 2026-12-02
  function toggle(p, k){ REDO = {}; p.x = p.x || []; var i = p.x.indexOf(k); if(i >= 0) p.x.splice(i, 1); else p.x.push(k); if(!p.x.length) delete p.x;
    save(); var y = body.scrollTop, f = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('data-ck'); draw(false); body.scrollTop = y;
    if(f){ var e = body.querySelector('[data-ck="' + f + '"]'); if(e) e.focus({preventScroll:true}); } }
  function chipsEl(list, R, pk, p){
    var row = el('div', 'ex-chips');
    (list || []).forEach(function(q){
      var v = reg(q[0])[q[1]]; if(!v) return;
      var col = (!v.color || v.color === '#8888aa') ? (q[0] === 'env' ? 'var(--env-color,var(--muted))' : q[0] === 'theme' ? 'var(--theme-color,var(--muted))' : 'var(--muted)') : v.color;
      var c = el('span', 'ex-chip'); c.setAttribute('role', 'link'); c.tabIndex = 0;
      c.setAttribute('onclick', "showDetail('" + q[0] + "','" + String(q[1]).replace(/[^\w.:-]/g, '') + "')");
      c.style.color = col; c.style.borderColor = 'color-mix(in srgb,' + col + ' 35%,transparent)'; c.style.background = 'color-mix(in srgb,' + col + ' 8%,transparent)';
      c.innerHTML = (q[0] === 'char' ? (v.symbol || '') : '') + '<span></span>'; c.lastChild.textContent = v.name;
      var L = window._altoChipLbl && window._altoChipLbl.get(q[0], q[1]);           // the chip's own badges (chip_labels.py): ★, A, R…
      if(L && L.length){ L.forEach(function(l){ var b = el('i', 'alto-lbl' + (l === '\u2605' ? ' star' : ''), l); b.setAttribute('aria-hidden', 'true'); c.appendChild(b); }); c.setAttribute('data-lbl', L.join(' ')); }
      var ck = q[0] + ':' + q[1]; c.setAttribute('data-k', ck);
      if(q[0] !== 'char' && USED[ck] && !(p && !off(p, q) && USED[ck].length === 1 && USED[ck][0].pk === pk)) c.setAttribute('data-used', USED[ck].map(function(u){ return u.where; }).filter(function(w, i, a){ return a.indexOf(w) === i; }).join('; '));
      if(p && q[0] !== 'char'){
        var on = !off(p, q), bb = el('i', 'ex-ck' + (on ? ' on' : USED[ck] ? ' used' : ''), on ? '\u2713' : USED[ck] ? '\u2713' : '');
        bb.setAttribute('role', 'checkbox'); bb.setAttribute('aria-checked', on ? 'true' : 'false');
        bb.title = on ? 'Using it here: click to leave it out' : 'Left out here: click to use it' + (USED[ck] ? ' (used in ' + c.getAttribute('data-used') + ')' : '');
        bb.onclick = function(e){ e.stopPropagation(); e.preventDefault(); toggle(p, ck); };
        c.insertBefore(bb, c.firstChild); c.setAttribute('data-ck', pk + '|' + ck);
        if(!on) c.classList.add('ex-off');
        c.addEventListener('keydown', function(e){ if(e.key === ' '){ e.preventDefault(); e.stopPropagation(); toggle(p, ck); } else if(e.key === 'Enter'){ e.preventDefault(); c.click(); } });
      } else if(!p && q[0] !== 'char' && USED[ck]){ var ub = el('i', 'ex-ck used', '\u2713'); ub.title = 'Used in ' + USED[ck][0].where; c.insertBefore(ub, c.firstChild); }
      var ri = R && pk && q[0] !== 'char' ? R['q|' + pk + '|' + q[0] + ':' + q[1]] : null;     // cases and Restatements: explained once, then "see above"
      if(ri && ri.rep){ c.classList.add('ex-rep'); var up = el('b', 'ex-up', '\u2191'); up.title = 'See above: ' + ri.rep.where; up.setAttribute('role', 'link');
        up.onclick = function(e){ e.stopPropagation(); e.preventDefault(); jump(ri.rep); }; c.appendChild(up); c.title = v.name + ' \u2014 explained above (' + ri.rep.where + ')'; }
      else if(ri && ri.n > 1){ var x = el('b', 'ex-times', '\u00d7' + ri.n); x.title = 'Explained here; used ' + ri.n + ' times'; c.appendChild(x); }
      row.appendChild(c);
    });
    return row.firstChild ? row : null;
  }
  // a node's chips: its elements first (the stage's own, then any other on the card or option), then cases and Restatements
  function pickChips(c, p, si, withEl){
    var st = stages(c)[si], q = [], seen = {};
    function add(x){ var k = x[0] + ':' + x[1]; if(!seen[k]){ seen[k] = 1; q.push(x); } }
    var src = p.k === 'm' ? ((mcItem(p) || {x:{}}).x.q || []) : p.k === 'c' ? cardChips(card(p.id)) : p.k === 't' || p.k === 'q' ? ((tnode(p.key, p.n) || {}).q || []) : [];
    if(withEl){ if(st && st.k === 'e') add(['char', st.s.e]); src.forEach(function(x){ if(x[0] === 'char') add(x); }); }
    src.forEach(function(x){ if(x[0] !== 'char') add(x); });
    return q;
  }
  // the answer's order: claims as ordered, stages, considerations (each then its other side), steps. The first use of a rule
  // (an outline card or tree option, or an element's rule line), a case or a Restatement section is where it is explained;
  // every later use is "see above". Elements themselves never are.
  function citeable(c, p, si){ return pickChips(c, p, si, false).filter(function(q){ return p.k !== 'q' || q[0] === 'theme'; }); }
  // the claim in one line, from the results he picked (never anything else): which element fails, what is still open, which defense bars it
  // the claim's conclusion rolls up from its elements' (a jury question names its lean; a gap is never counted as met)
  // the status of every stage that counts toward the claim's conclusion, in the claim's order (Luke 2026-12-13); gates and balances add theirs
  function rowTxt(s, oc){ var d = s.k === 'd';
    return oc.set ? ocTxt(s, oc) : oc.k === 'nd' ? 'Not in dispute' : oc.k === 'l' ? (d ? 'Does not bar' : 'Met') : oc.k === 'n' ? (d ? 'Bars the claim' : 'Not met') : oc.k === 's' ? (d ? 'Not raised' : 'Not at issue')
      : oc.k === 'j' ? 'Jury question' + (oc.ln ? ' · ' + leanTxt(oc.ln) : '') : oc.k === 'gap' ? 'No outcome' : 'Open'; }
  function topRows(c){ return stages(c).map(function(s, i){ var oc = outcome(c, i);
    return {t:(s.k === 'd' ? 'Defense: ' : '') + s.s.t, k:oc.k, x:rowTxt(s, oc), si:i, go:function(){ goStage(c, i); }}; }); }
  // the claim's defense stages in ONE outer box, "Defenses", wrapping them where they stand (Luke 2026-12-13)
  function defBox(cols){
    var ds = [].filter.call(cols.children, function(e){ return e.classList.contains('ex-dstg'); }); if(!ds.length) return;
    var bx = el('div', 'ex-defbox'), hd = el('div', 'ex-dbh', 'Defenses'), inn = el('div', 'ex-dbi');
    bx.setAttribute('role', 'group'); bx.setAttribute('aria-label', 'Defenses'); bx.style.setProperty('--dn', ds.length);
    cols.insertBefore(bx, ds[0]); bx.appendChild(hd); bx.appendChild(inn); ds.forEach(function(e){ inn.appendChild(e); });
  }
  function topEl(c){
    var rows = topRows(c); if(!rows.length) return null;
    var w = el('div', 'ex-cel'); w.setAttribute('role', 'group'); w.setAttribute('aria-label', 'Elements'); w.appendChild(el('div', 'ex-cell', 'Elements'));
    rows.forEach(function(r){ var b = el('button', 'ex-cr k-' + r.k); b.type = 'button'; b.title = 'Go to ' + r.t; b.setAttribute('aria-label', r.t + ': ' + r.x + '. Go to it');
      b.appendChild(el('span', 'ex-crn', r.t)); b.appendChild(el('span', 'ex-crs', r.x)); b.onclick = function(){ r.go(); }; w.appendChild(b); });
    return w; }
  // "Not [rival], because ___" (recs P12): the one-line reason a category was picked over its nearest rival, shown under the pick in the same look as P9's Set aside.
  // get = the saved text, set(text) saves it; printed by the caller (balance, gate) beside its result; blank prints nothing.
  function nbEl(rival, val, set, label){
    var w = el('div', 'ex-nb'), lb = el('span', 'ex-nbl', 'Not ' + rival + ', because'), inp = el('input', 'ex-note ex-nbi'); inp.type = 'text'; inp.maxLength = 200; inp.autocomplete = 'off';
    inp.value = val || ''; inp.placeholder = '\u2026'; inp.setAttribute('aria-label', label); inp.oninput = function(){ set(inp.value); };
    inp.onkeydown = function(ev){ if(ev.key === 'Enter' || ev.key === 'Escape'){ ev.preventDefault(); inp.blur(); } };
    w.appendChild(lb); w.appendChild(inp); return w; }
  // "Also consider" (recs P9, P11; exam_consider.py): neighbouring claims the facts may point at, in a folded row of the claim's Conclusion box. Set aside keeps an editable
  // sentence that prints under the conclusion; Open as a claim starts a claim of that type with the same plaintiff, defendant, "for" and event, and nothing else.
  var ACO = {};   // the row open or folded, per claim: display only, never saved
  function acList(c){ var d = CL[c.c]; return (d && d.co) || []; }
  function acSt(c, id){ return (c.ac || {})[id] || null; }
  function acPut(c, id, v){ c.ac = c.ac || {}; if(v) c.ac[id] = v; else delete c.ac[id]; if(!Object.keys(c.ac).length) delete c.ac; save(); }
  function acOpen(c, x){
    var nc = {u:'c' + Date.now().toString(36), c:x.o, p:c.p || '', d:x.b ? '' : (c.d || ''), n:0, cur:null, br:[], th:[], thd:false};
    while(S.claims.some(function(y){ return y.u === nc.u; })) nc.u += 'x';
    if((c.fo || '').trim()) nc.fo = c.fo; if((c.ev || '').trim()) nc.ev = c.ev;
    S.claims.splice(S.claims.indexOf(c) + 1, 0, nc); acPut(c, x.i, {k:'o', u:nc.u}); S.cur = nc.u; save(); sel = -1; draw(true);
    var ins = body.querySelectorAll('.ex-claim input'); var f = x.b ? ins[1] : null; if(f) try{ f.focus({preventScroll:true}); }catch(e){}
    toast('Opened ' + (CL[x.o] || {t:x.n}).t + (x.b ? ': add the defendant' : '')); }
  // Duplicate as another claim type (consider `copy: true`; Luke 2026-12-14: "most of the things carry over"): a new claim of type x.o with everything done in each stage whose
  // definition is IDENTICAL in both types (JSON of k + s), nothing in the others. Stage-indexed fields are remapped to the new index (et ck mo ml en nd ed ef dk dq, dp/dd keys
  // "stage.list.item", br[].s / .lk, th[].s, at, and the same fields inside each extra harm c.hm[]); element-keyed sb follows its element; steps (fs), balances (bx, and the old
  // bl fields bf bn bp bd bo bc bj bv) and the underlying tort (em, ep) carry only when their definition is equal in both types. Claim-wide fields stay (p d fo ev tt thd n cur);
  // c.cn, c.ac and c.rc are cleared. The copy sits right after its source; the line shows "Opened as its own claim".
  var DUPMAP = ['et', 'ck', 'mo', 'ml', 'en', 'nd', 'ed', 'ef', 'dk', 'dq'];
  function dupMap(o, rm, nk){ var r = {}; Object.keys(o || {}).forEach(function(k){ var j = nk ? nk(k) : rm(+k); if(j != null && j !== '') r[j] = o[k]; }); return Object.keys(r).length ? r : null; }
  function dupState(a, rm){
    DUPMAP.forEach(function(f){ if(a[f]){ var m = dupMap(a[f], rm); if(m) a[f] = m; else delete a[f]; } });
    ['dp', 'dd'].forEach(function(f){ if(a[f]){ var m = dupMap(a[f], rm, function(k){ var d = k.indexOf('.'), j = rm(+k.slice(0, d)); return j == null ? null : j + k.slice(d); }); if(m) a[f] = m; else delete a[f]; } });
    if(Array.isArray(a.br)){ var keep = {}; a.br = a.br.filter(function(b){ if(b.of != null && !keep[b.of]) return false; if(rm(b.s) == null) return false; keep[b.id] = 1; return true; });
      a.br.forEach(function(b){ b.s = rm(b.s); if(b.lk && b.lk.indexOf('|') >= 0) b.lk = b.s + b.lk.slice(b.lk.indexOf('|')); });
      if(a.cur != null && !a.br.some(function(b){ return b.id === a.cur; })) a.cur = null; }
    if(Array.isArray(a.th)) a.th = a.th.filter(function(t){ return rm(t.s) != null && (!t.b || a.br.some(function(b){ return b.id === t.b; })); }).map(function(t){ t.s = rm(t.s); return t; });
    if(a.at != null) a.at = rm(a.at); }
  function dupClaimAs(c, x){
    var d0 = CL[c.c], d1 = CL[x.o]; if(!d0 || !d1) return;
    var sa = stages(c), sb = stages({c:x.o}), sig = function(s){ return JSON.stringify([s.k, s.s]); }, used = {}, map = {};
    sa.forEach(function(s, i){ var g = sig(s); for(var j = 0; j < sb.length; j++) if(!used[j] && sig(sb[j]) === g){ used[j] = 1; map[i] = j; break; } });
    function rm(i){ return i != null && map[i] != null ? map[i] : null; }
    var nc = JSON.parse(JSON.stringify(c)), u0 = 'c' + Date.now().toString(36), u = u0, k = 0;
    while(S.claims.some(function(y){ return y.u === u; })) u = u0 + (++k);
    nc.u = u; nc.c = x.o; delete nc.cn; delete nc.tt; delete nc.ac; delete nc.rc; delete nc.sk; if(x.b) nc.d = '';
    var n = 0; sa.forEach(function(s, i){ if(map[i] == null) return; var has = DUPMAP.some(function(f){ return c[f] && c[f][i] != null; }) || (c.br || []).some(function(b){ return b.s === i; }); if(has) n++; });
    var el0 = {}; sa.forEach(function(s, i){ if(s.k === 'e' && map[i] != null) el0[s.s.e] = 1; });
    if(nc.sb){ var q = {}; Object.keys(nc.sb).forEach(function(e){ if(el0[e]) q[e] = nc.sb[e]; }); if(Object.keys(q).length) nc.sb = q; else delete nc.sb; }
    function same(f, id, key){ var a = (d0[f] || []).filter(function(v){ return v[key] === id; })[0], b = (d1[f] || []).filter(function(v){ return v[key] === id; })[0]; return !!a && !!b && JSON.stringify(a) === JSON.stringify(b); }
    ['fs:fs', 'bx:bs'].forEach(function(p){ var f = p.split(':'); if(!nc[f[0]]) return; Object.keys(nc[f[0]]).forEach(function(id){ if(!same(f[1], id, 'i')) delete nc[f[0]][id]; }); if(!Object.keys(nc[f[0]]).length) delete nc[f[0]]; });
    if(JSON.stringify(d0.bl || null) !== JSON.stringify(d1.bl || null) || !d0.bl) ['bf', 'bn', 'bp', 'bd', 'bo', 'bc', 'bj', 'bv'].forEach(function(f){ delete nc[f]; });
    if(!d0.un || JSON.stringify(d0.un) !== JSON.stringify(d1.un)){ delete nc.em; delete nc.ep; }
    dupState(nc, rm);
    (nc.hm || []).forEach(function(h){ dupState(h, rm); if(h.sb){ var q2 = {}; Object.keys(h.sb).forEach(function(e){ if(el0[e]) q2[e] = h.sb[e]; }); if(Object.keys(q2).length) h.sb = q2; else delete h.sb; } });
    if(typeof hmFix === 'function') hmFix(nc);
    var rc = {}; sa.forEach(function(s, i){ if(map[i] != null && /caus/i.test((s.s.e || '') + ' ' + (s.s.t || ''))) rc[map[i]] = 1; });   // cause in fact turns on the specific defect: recheck it
    if(Object.keys(rc).length) nc.rc = rc;
    if(typeof skeys === 'function') nc.sk = skeys(d1);
    S.claims.splice(S.claims.indexOf(c) + 1, 0, nc); acPut(c, x.i, {k:'o', u:nc.u}); S.cur = nc.u; save(); sel = -1; draw(true);
    toast('Duplicated as ' + d1.t + ': ' + n + ' part' + (n === 1 ? '' : 's') + ' carried over' + (nc.rc ? ', ' + Object.keys(nc.rc).length + ' to recheck' : '')); }
  function acEl(c){
    var L = acList(c); if(!L.length) return null;
    var w = el('div', 'ex-ac'), hb = el('button', 'ex-acb'); hb.type = 'button';
    var ls = el('div', 'ex-acl'); ls.hidden = ACO[c.u] === false;   // open unless he folded it (Luke 2026-12-14)
    function paint(){
      var n = L.filter(function(x){ return !acSt(c, x.i); }).length; var op = ACO[c.u] !== false; hb.textContent = (op ? '\u25be ' : '\u25b8 ') + 'Also consider (' + n + ')'; hb.setAttribute('aria-expanded', op ? 'true' : 'false');
      ls.hidden = !op; ls.textContent = '';
      L.forEach(function(x){ var r = el('div', 'ex-acr'), st = acSt(c, x.i);
        r.appendChild(el('span', 'ex-acw', x.w)); r.appendChild(document.createTextNode(' ')); r.appendChild(el('b', 'ex-acn', x.n)); r.appendChild(el('span', 'ex-acy', ': ' + x.y));
        var bs = el('div', 'ex-acs');
        if(st && st.k === 's'){
          var t = el('textarea', 'ex-note ex-act2'); t.rows = 1; t.value = st.t || ''; t.setAttribute('aria-label', 'Set aside: ' + x.n);
          t.oninput = function(){ st.t = t.value; save(); grow(t); }; setTimeout(function(){ grow(t); }, 0);
          bs.appendChild(el('span', 'ex-acd', 'Set aside')); bs.appendChild(t);
          var u = el('button', 'ex-acbtn', 'Undo'); u.type = 'button'; u.onclick = function(){ acPut(c, x.i, null); paint(); }; bs.appendChild(u); }
        else if(st && st.k === 'o'){
          bs.appendChild(el('span', 'ex-acd', 'Opened as its own claim'));
          if(S.claims.some(function(y){ return y.u === st.u; })){ var g = el('button', 'ex-acbtn', 'Go to it'); g.type = 'button'; g.onclick = function(){ S.cur = st.u; save(); draw(true); }; bs.appendChild(g); } }
        else {
          var a = el('button', 'ex-acbtn', 'Set aside'); a.type = 'button'; a.title = 'Add this sentence under your conclusion (you can edit it)';
          a.onclick = function(){ acPut(c, x.i, {k:'s', t:x.n + ': ' + x.y}); paint(); var tx = ls.querySelectorAll('textarea'); };
          bs.appendChild(a);
          if(x.o && CL[x.o] && x.cp){ var dp = el('button', 'ex-acbtn', 'Duplicate as ' + CL[x.o].t); dp.type = 'button'; dp.title = 'A new ' + CL[x.o].t + ' claim with everything you did in the stages that are the same in both';
            dp.onclick = function(){ dupClaimAs(c, x); }; bs.appendChild(dp); }
          else if(x.o && CL[x.o]){ var o = el('button', 'ex-acbtn', 'Open as a claim'); o.type = 'button'; o.title = 'A new ' + CL[x.o].t + ' claim with the same plaintiff' + (x.b ? ' (add the defendant)' : ', defendant') + ', "for" and event';
            o.onclick = function(){ acOpen(c, x); }; bs.appendChild(o); } }
        r.appendChild(bs); ls.appendChild(r); }); }
    hb.onclick = function(){ ACO[c.u] = ACO[c.u] === false; paint(); };
    w.appendChild(hb); w.appendChild(ls); paint(); return w; }
  function acOut(c, L, H, esc){
    acList(c).forEach(function(x){ var st = acSt(c, x.i); if(!st || st.k !== 's' || !(st.t || '').trim()) return;
      L.push('   Set aside: ' + st.t.trim().replace(/\s*\n\s*/g, ' ')); H.push('<div class="xnote"><b>Set aside</b> ' + esc(st.t.trim()) + '</div>'); }); }
  function topOut(c, L, H, esc, noteH){
    var v = verdict(c), rows = topRows(c); L.push('   Conclusion: ' + v);
    rows.forEach(function(r){ L.push('      ' + r.t + ': ' + r.x); });
    if(c.cn && c.cn.trim()) L.push('   ' + c.cn.trim().replace(/\s*\n\s*/g, '\n   '));
    acOut(c, L, H, esc);
    H.push('<div class="xverd"><b>Conclusion</b> ' + esc(v) + noteH(c.cn)
      + (rows.length ? '<ul class="xvl">' + rows.map(function(r){ return '<li class="k-' + esc(r.k) + '"><span>' + esc(r.t) + '</span><b>' + esc(r.x) + '</b></li>'; }).join('') + '</ul>' : '') + '</div>'); }
  function verdict(c){
    var st = stages(c), fail = [], open = [], gap = [], bars = [], jury = [], keeps = [], skip = [], nd = [];
    st.forEach(function(s, i){ var oc = outcome(c, i), o = oc.o, t = s.s.t;
      if(oc.k === 'nd'){ nd.push(t); return; }   // the outcome reads from the disputed elements alone
      if(oc.k === 'open'){ if(s.k === 'e') open.push(t); return; }
      if(oc.k === 'gap'){ gap.push(t); return; }
      if(oc.k === 'j'){ jury.push((s.k === 'd' ? 'Defense: ' : '') + t + ' (' + (oc.ln ? leanTxt(oc.ln) : 'even') + ')'); return; }
      if(s.k === 'e'){ if(oc.k === 'n') fail.push(t); else if(oc.k === 's') skip.push(t); }
      else if(oc.k === 'n') bars.push(t); else if(oc.k === 'l' && o) keeps.push(t + ': ' + resTitle(o)); });
    var ndT = nd.length ? ' (not in dispute: ' + nd.join(', ') + ')' : '';
    if(fail.length) return CON + ': ' + fail.join(', ') + ' not met';
    if(open.length || gap.length) return 'Open: ' + open.concat(gap).join(', ') + ' still to decide' + (gap.length ? ' (no outcome in your tree for ' + gap.join(', ') + ')' : '');
    if(bars.length) return CON + ': ' + bars.join(', ') + ' bars the claim';
    if(jury.length){ var ls = jury.map(function(x){ return /leans P\)$/.test(x) ? 'p' : /leans D\)$/.test(x) ? 'd' : 'e'; }), all = ls.every(function(x){ return x === ls[0]; });
      return 'Jury question: ' + jury.join(', ') + (all && ls[0] !== 'e' ? '; leans ' + (ls[0] === 'p' ? PRO : CON) : '') + '; every other element ' + (skip.length ? 'at issue ' : '') + 'met' + ndT; }
    return PRO + ': every element ' + (skip.length ? 'at issue ' : '') + 'met' + (skip.length ? ' (not at issue: ' + skip.join(', ') + ')' : '') + ndT + (keeps.length ? '; ' + keeps.join('; ') : '');
  }
  function reuse(){
    var first = {}, inst = {}; USED = {};
    function hit(key, ik, ref){ var f = first[key]; if(!f){ first[key] = {ref:ref, n:1}; inst[ik] = {key:key}; } else { f.n++; inst[ik] = {key:key, rep:f.ref}; } }
    S.claims.forEach(function(c){ if(!CL[c.c]) return; migrate(c);
      stages(c).forEach(function(s, si){
        var list = inStage(c, si).filter(function(b){ return b.picks.some(function(p){ return p.k !== 's'; }); });
        if(!list.length) return;
        var where = label(c) + ', ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t;
        if(s.k === 'e' && s.s.r) hit('rule:' + s.s.r, 'r|' + c.u + '|' + si, {u:c.u, pk:'s|' + c.u + '|' + si, where:where});
        list.forEach(function(b){ b.picks.forEach(function(p, i){ if(p.k === 's') return;
          var pk = c.u + '|' + b.id + '|' + i, ref = {u:c.u, pk:pk, where:where};
          hit(c.c + '|' + (p.k === 'c' ? 'card:' + p.id : (p.k === 'j' ? 'j:' : 't:') + p.key + ':' + p.n), 'p|' + pk, ref);
          citeable(c, p, si).forEach(function(q){ if(off(p, q)) return; var k = q[0] + ':' + q[1];
            (USED[k] = USED[k] || []).push(ref); hit(k, 'q|' + pk + '|' + k, ref); });
        }); });
      });
    });
    Object.keys(inst).forEach(function(ik){ var x = inst[ik]; if(!x.rep) x.n = first[x.key].n; });
    return inst;
  }
  function jump(ref){
    S.cur = ref.u; save(); draw(false);
    var t = body.querySelector('[data-pk="' + ref.pk + '"]'); if(!t) return;
    t.scrollIntoView({block:'center'}); t.classList.remove('ex-flash'); void t.offsetWidth; t.classList.add('ex-flash');
  }
  // ── a claim's stages; each stage holds considerations (branches), each a path through that stage's options ──
  // claim: {u, c, p, d, n: counter, cur: branch id or null, br: [{id, s: stage, of?: the consideration it argues against, st?: {key, n} where it starts, picks: [...]}]}
  function stages(c){ var d = CL[c.c]; if(!d) return [];
    return d.st.map(function(s){ return {k:'e', s:s}; }).concat(d.df.map(function(s){ return {k:'d', s:s}; })); }
  function migrate(c){
    if(Array.isArray(c.br)) return;
    c.br = []; c.n = 0; var by = {};
    (c.picks || []).forEach(function(p){ var b = by[p.s]; if(!b){ b = by[p.s] = {id:++c.n, s:p.s, picks:[]}; c.br.push(b); }
      var q = {}; for(var k in p) if(k !== 's') q[k] = p[k]; q.t = ++c.n; b.picks.push(q); });
    delete c.picks; c.cur = null;
  }
  // who argues an other side that opened on the tree's counter questions: D against a result P won, P replying to one D won (ALLTHEORIES)
  function sideLab(c, b){ if(!b || !b.cq) return ''; var m = bById(c, b.of); return pickSide(m && bres(m)) === 'n' ? 'P\u2019s replies' : 'D\u2019s questions'; }
  function bById(c, id){ for(var i = 0; i < c.br.length; i++) if(c.br[i].id === id) return c.br[i]; return null; }
  function last(b){ return b && b.picks.length ? b.picks[b.picks.length - 1] : null; }
  function bdone(b){ var l = last(b); return !!l && l.k !== 'q' && l.k !== 'gn'; }   // a finding set aside (No) is no result
  function bres(b){ return bdone(b) ? last(b) : null; }
  function bpos(b){ var l = last(b); return l ? (l.k === 'q' ? {key:l.key, n:l.n} : null) : (b.st || null); }
  // a stage's considerations in reading order: each one, then the other side argued against it
  function inStage(c, i){ var mains = c.br.filter(function(b){ return b.s === i && !b.of; }), out = [];
    mains.forEach(function(m){ out.push(m); c.br.forEach(function(b){ if(b.of === m.id) out.push(b); }); }); return out; }
  function mainsDone(c, i){ return c.br.filter(function(b){ return b.s === i && !b.of && bdone(b); }); }
  function stageDone(c, i){ return c.br.some(function(b){ return b.s === i && bdone(b); }); }
  function active(c){
    var b = c.cur != null ? bById(c, c.cur) : null;
    if(b && !bdone(b) && !b.gp) return {s:b.s, b:b};
    var st = stages(c);
    if(c.at != null && st[c.at] && !ndOf(c, c.at)){ var o2 = c.br.filter(function(x){ return x.s === c.at && !bdone(x) && !x.gp; })[0]; return {s:c.at, b:o2 || null}; }   // the element he chose (Luke: skip around freely)
    for(var i = 0; i < st.length; i++) if(ndOf(c, i)) continue; else if(!stageDone(c, i) || c.br.some(function(x){ return x.s === i && x.lk && !bdone(x); })){
      var open = c.br.filter(function(x){ return x.s === i && !bdone(x) && !x.gp; })[0];
      return {s:i, b:open || null};
    }
    return null;
  }
  // an element tab, heading, Open button, ⌥1-9 or a theory's → opens that element straight away, closing the Theory step if it is open
  // (Luke 2026-12-03: elements only opened from the "Done" pill)
  function goStage(c, i){ var st = stages(c); if(!st[i]) return; if(ndOf(c, i)){ toast(st[i].s.t + ' is not in dispute: untick it to work on it'); return; } c.at = i; c.cur = null; c.thd = true; save(); sel = -1; draw(true); }
  function toElements(c){ c.thd = true; save(); sel = -1; draw(true); }
  function latest(c){ var best = null, t = -1; c.br.forEach(function(b){ var l = last(b); if(l && own(b) > 0 && l.t > t){ t = l.t; best = b; } }); return best; }
  function addCons(c, s){ REDO[c.u] = []; var b = {id:++c.n, s:s, picks:[]}; c.br.push(b); c.cur = b.id; save(); sel = -1; draw(true); }
  function argue(c, m){
    var r = bres(m); if(!r) return;
    var st = null, cq = null; if(r.k === 't'){ var tn = tnode(r.key, r.n); if(tn && tn.p) st = {key:r.key, n:tn.p};
      var cn = counterOf(r.key, r.n); if(cn.length) cq = {key:r.key, ids:cn, sib:tn && tn.p || null}; }   // D's own questions first (Luke 2026-12-03)
    REDO[c.u] = []; var b = {id:++c.n, s:m.s, of:m.id, st:cq ? null : st, picks:[]}; if(cq) b.cq = cq; c.br.push(b); c.cur = b.id; save(); sel = -1; draw(true);
  }
  // Esc: a step back in the consideration you are in; an empty extra consideration is dropped; otherwise the last step taken anywhere
  function drop(c, b){ c.br = c.br.filter(function(x){ return x !== b && x.of !== b.id; }); c.cur = null; }
  var REDO = {}, STASH = {}, TRASH = null, NP = {};
  function snap(c){ return JSON.stringify({br:c.br, cur:c.cur, n:c.n}); }
  function pkey(c, b, p){ return c.u + '|' + b.s + '|' + (b.of ? 'o' : '') + '|' + p.k + '|' + (p.key || '') + '|' + (p.n || '') + '|' + (p.id || ''); }
  function restore(c, b, p){ var k = pkey(c, b, p), f = STASH[k] || ''; delete STASH[k]; return f; }
  function redo(c){ var r = REDO[c.u]; if(!r || !r.length){ toast('Nothing to redo'); return; }
    var x = JSON.parse(r.pop()); c.br = x.br; c.cur = x.cur; c.n = x.n; save(); sel = -1; draw(true); }
  function undo(c){
    (REDO[c.u] = REDO[c.u] || []).push(snap(c));
    var a = active(c), b = a && a.b, eg = null, lt = -1;
    if(a && !b) c.br.forEach(function(x){ if(x.s === a.s){ if(x.gp && !x.picks.length && (!eg || x.t0 > eg.t0)) eg = x; x.picks.forEach(function(p){ if(p.t > lt) lt = p.t; }); } });
    if(eg && eg.t0 > lt){ drop(c, eg); save(); sel = -1; draw(true); return; }    // the finding just picked
    var wasLk = b && !own(b) && b.lk; if(wasLk) b = null;   // a linked step waiting for an answer: undo the last step taken instead
    if(b && !own(b)){ drop(c, b); }
    else {
      if(!b && a){ var inS = c.br.filter(function(x){ return x.s === a.s && own(x) > 0; }), t0 = -1;
        inS.forEach(function(x){ var l = last(x); if(l.t > t0){ t0 = l.t; b = x; } });
        if(!b && !wasLk){ REDO[c.u].pop(); toast('Nothing to undo in ' + stages(c)[a.s].s.t); return; } }
      if(!b) b = latest(c);
      if(!b){ REDO[c.u].pop(); return; }
      var gone = b.picks.pop(); if(gone && gone.f) STASH[pkey(c, b, gone)] = gone.f;
      if(!own(b) && !b.of && !b.lk && !b.gp) drop(c, b); else c.cur = b.gp ? null : b.id;
    }
    save(); sel = -1; draw(true);
  }
  function pickSide(p){ if(!p) return ''; if(p.k === 'c') return cardSide(card(p.id)); if(p.k === 'm'){ var mi = mcItem(p); return mi ? (mi.col.s === 'met' ? 'l' : mi.col.s === 'not_met' ? 'n' : '') : ''; } if(p.k === 't'){ var n = tnode(p.key, p.n); return n ? nodeSide(n) : ''; } return ''; }
  function leanTxt(ln){ return ln === 'p' ? 'leans P' : ln === 'd' ? 'leans D' : 'no lean'; }
  function resTitle(p){ return !p ? 'open' : p.k === 'gn' ? 'Does not apply' : p.k === 'm' ? ((mcItem(p) || {x:{}}).x.t || '') : p.k === 's' ? 'Not at issue' : p.k === 'j' ? 'Jury question (' + leanTxt(p.ln) + ')' : p.k === 'c' ? ((card(p.id) || {}).title || '') : ((tnode(p.key, p.n) || {}).t || ''); }
  // an element's conclusion, worked out from its answers (Luke 2026-12-03): met / not met / a jury question and its lean / not at issue;
  // still a question → open; a result the tree gives no side → a gap, never guessed
  // an element not in dispute: met without its questions (folded away), noted in a line; damages starts so (stage nd, exam_mode.table)
  function ndOf(c, i){ var s = stages(c)[i]; if(!s || s.k !== 'e') return false; return c.nd && c.nd[i] != null ? !!c.nd[i] : !!s.s.nd; }
  function setNd(c, i, on){ c.nd = c.nd || {}; c.nd[i] = on ? 1 : 0; if(on && c.at === i) c.at = null; if(on){ var b = c.cur != null ? bById(c, c.cur) : null; if(b && b.s === i) c.cur = null; }
    save(); var y = body.scrollTop; draw(false); body.scrollTop = y; }
  function outcome(c, i){ if(ndOf(c, i)) return {k:'nd'};
    if(TXT){ var m = (c.mo || {})[i]; return m === 'j' || m === 's' ? {k:m, ln:(c.ml || {})[i] || ''} : m ? {k:m} : {k:'open'}; }
    var md = mainsDone(c, i), o = md.length ? bres(md[0]) : null;
    if(!o){ var pend = c.br.filter(function(b){ return b.s === i && !b.of && last(b) && last(b).k === 'q'; })[0], lq = pend && last(pend);
      return {k:'open', q:lq ? tnode(lq.key, lq.n) : null}; }
    if(o.k === 's') return {k:'s', o:o}; if(o.k === 'j') return {k:'j', o:o, ln:o.ln || ''};
    var sd = pickSide(o); return {k:sd || 'gap', o:o}; }
  function decided(oc){ return oc.k !== 'open' && oc.k !== 'gap'; }   // not in dispute counts as decided (met)
  function ocTxt(s, oc){ var d = s.k === 'd';
    return oc.k === 'nd' ? 'Not in dispute (met)' : oc.k === 'l' ? (d ? 'Does not bar the claim' : 'Met') : oc.k === 'n' ? (d ? 'Bars the claim' : 'Not met') : oc.k === 's' ? (d ? 'Not raised' : 'Not at issue')
      : oc.k === 'j' ? 'Jury question · ' + (oc.ln ? leanTxt(oc.ln) : 'even') : oc.k === 'gap' ? 'Gap: your tree gives no outcome for this answer' : 'Open'; }
  function decider(oc){ var o = oc.o; if(!o) return oc.q ? oc.q.t + ' (still to answer)' : '';
    if(o.dz){ var gn0 = o.k === 'm' ? (mcItem(o) || {x:{}}).x.t : fname(tnode(o.key, o.n)); if(gn0) return gn0 + '? → ' + (o.k === 'j' ? 'Jury question' : 'Yes'); }
    if(o.k === 'j'){ var q = tnode(o.key, o.n); return q ? q.t + ' → Jury question' : ''; }
    if(o.k === 't'){ var tn = tnode(o.key, o.n), par = tn && tn.p ? tnode(o.key, tn.p) : null; return par ? par.t + ' → ' + (tn.e || tn.t) : tn ? tn.t : ''; }
    return o.k === 'c' ? ((card(o.id) || {}).title || '') : ''; }
  // a question's answers as boxes: one per branch the tree gives it (its edge, "Yes" / "No", else the branch's own words), and Jury question
  var JOPEN = {};
  function ansOf(key, qid){ return kidsOf(key, qid).map(function(k){ return {n:k, lab:k.e || k.t, leaf:!kidsOf(key, k.i).length}; }); }
  // the answer to a question already taken, changed in the trail: what came after it closes (Undo brings it back)
  function reanswer(c, b, i, np){
    var was = snap(c), old = b.picks[i];
    b.picks.slice(i).forEach(function(x){ if(x.f) STASH[pkey(c, b, x)] = x.f; });
    b.picks.splice(i); var p = {}; for(var k in np) p[k] = np[k]; p.f = old && old.f || ''; p.t = ++c.n; b.picks.push(p);
    delete CHG[c.u + '|' + b.id + '|' + i];   // the new answer shows as decided; "change" opens the boxes again
    c.cur = p.k === 'q' ? b.id : null; if(p.k === 'q') c.at = b.s; REDO[c.u] = []; save(); sel = -1; draw(true);
    toast('Answer changed', 'Undo', function(){ var x = JSON.parse(was); c.br = x.br; c.cur = x.cur; c.n = x.n; save(); draw(true); });
  }
  function boxRow(c, b, i, key, qid, p){
    var row = el('div', 'ex-ab'), live = i >= (b.k0 || 0);   // steps carried in from another element's test stay as they are
    row.setAttribute('role', 'group'); row.setAttribute('aria-label', 'Answer');
    function bx(lab, on, cls, fn, tip){ var t = el('button', 'ex-abx' + (on ? ' on' : '') + (cls ? ' ' + cls : '')); t.type = 'button';
      t.appendChild(el('span', 'ex-bx')); t.appendChild(el('span', '', lab)); t.setAttribute('aria-pressed', on ? 'true' : 'false'); if(tip) t.title = tip;
      if(live && fn) t.onclick = function(e){ e.stopPropagation(); fn(); }; else t.disabled = !live; row.appendChild(t); return t; }
    ansOf(key, qid).forEach(function(a){ var on = p.k !== 'j' && p.n === a.n.i;
      bx(a.lab, on, a.leaf ? nodeSide(a.n) : '', on ? null : function(){ reanswer(c, b, i, {k:a.leaf ? 't' : 'q', key:key, n:a.n.i}); }, a.n.e ? a.n.t : ''); });
    var jy = p.k === 'j';
    bx('Jury question', jy, 'jy', jy ? null : function(){ reanswer(c, b, i, {k:'j', key:key, n:qid, ln:''}); }, 'A question of fact for the jury');
    if(jy){ var lw = el('span', 'ex-lean'); lw.appendChild(el('span', 'ex-lc', 'Leans'));
      [['p', 'P'], ['d', 'D'], ['', 'Neither']].forEach(function(x){ var t = el('button', 'ex-ln' + ((p.ln || '') === x[0] ? ' on' : ''), x[1]); t.type = 'button';
        t.setAttribute('aria-pressed', (p.ln || '') === x[0] ? 'true' : 'false'); t.title = x[0] ? 'Leans toward ' + (x[0] === 'p' ? 'the plaintiff' : 'the defendant') : 'No lean either way';
        if(live) t.onclick = function(e){ e.stopPropagation(); if((p.ln || '') === x[0]) return; if(x[0]) p.ln = x[0]; else delete p.ln; save(); var y = body.scrollTop; draw(false); body.scrollTop = y; };
        else t.disabled = true; lw.appendChild(t); });
      row.appendChild(lw); }
    return row;
  }
  // ── the options at the step you are at ──
  function options(c, query){
    var a = active(c), out = []; if(!a) return out;
    var S0 = stages(c)[a.s], pos = a.b ? bpos(a.b) : null, main = a.b && a.b.of ? bById(c, a.b.of) : null, mr = main && bres(main), ms = pickSide(mr);
    function fromTree(key, parentId, group){
      var par = parentId ? tnode(key, parentId) : null;
      kidsOf(key, parentId).forEach(function(n){
        var leaf = !kidsOf(key, n.i).length;
        out.push({g:group, lab:n.t, ans:n.e || '', bx:1, side:leaf ? nodeSide(n) : '', q:n.q || [], txt:(n.x || '') + ' ' + (n.e || '') + ' ' + (par ? par.t : ''),
          p:{k:leaf ? 't' : 'q', key:key, n:n.i}});
      });
      if(parentId && kidsOf(key, parentId).length){ var jk = key + '|' + parentId;   // every question can be left to the jury, with its lean
        out.push({g:group, lab:'Jury question', sub:JOPEN[jk] ? '' : 'a question of fact: then say which way it leans', bx:1, jy:jk, side:'', q:[], txt:'jury fact lean', p:{k:'x'}});
        if(JOPEN[jk]) [['p', 'Leans P', 'toward the plaintiff'], ['d', 'Leans D', 'toward the defendant'], ['', 'No lean', 'even']].forEach(function(x){
          out.push({g:group, lab:x[1], sub:x[2], lean:x[0] || 'e', side:'', q:[], txt:'jury lean', p:{k:'j', key:key, n:parentId, ln:x[0]}}); }); }
    }
    // a search reaches the steps further down the same trees too (the Hand formula behind "Did D violate a statute? → No → …"):
    // picking one walks the questions on the way, each as its own step
    function deeper(key, fromId, group){
      var seen = {}, q0 = [];
      kidsOf(key, fromId).forEach(function(n){ q0.push([n, []]); });
      while(q0.length){
        var it = q0.shift(), n = it[0], path = it[1]; if(seen[n.i]) continue; seen[n.i] = 1;
        var kids = kidsOf(key, n.i), via = path.concat([n.i]);
        kids.forEach(function(k){
          var leaf = !kidsOf(key, k.i).length, first = tnode(key, via[0]);
          var trail = (first && first.e ? first.e + ' → ' : '') + via.map(function(id, j){ var x = tnode(key, id), nx = tnode(key, via[j + 1] || k.i); return x.t + ' → ' + (nx && nx.e ? nx.e : ''); }).join(' · ');
          out.push({g:group + ' · further down', lab:k.t, sub:trail,
            side:leaf ? nodeSide(k) : '', q:k.q || [], txt:(k.x || ''), deep:1, p:{k:leaf ? 't' : 'q', key:key, n:k.i, via:via}});
          q0.push([k, via]);
        });
      }
    }
    if(a.b && a.b.cq && !a.b.picks.length){   // the other side, where the tree gives D its own questions: those, then the same question's other answer as one option
      var cq = a.b.cq;
      cq.ids.forEach(function(id){ var n = tnode(cq.key, id); if(!n) return; var leaf = !kidsOf(cq.key, id).length;
        out.push({g:sideLab(c, a.b), lab:n.t, sub:'', side:leaf ? nodeSide(n) : '', q:n.q || [], txt:n.x || '', p:{k:leaf ? 't' : 'q', key:cq.key, n:id}});
        if(query && !leaf) deeper(cq.key, id, n.t); });
      var sq = cq.sib && tnode(cq.key, cq.sib);
      if(sq) out.push({g:'The same question', lab:sq.t, sub:'its other answer', side:'', q:[], txt:sq.x || '', p:{k:'q', key:cq.key, n:cq.sib}});
      return out;
    }
    if(pos){ var pn = tnode(pos.key, pos.n); fromTree(pos.key, pos.n, pn ? pn.t : ''); if(query) deeper(pos.key, pos.n, pn ? pn.t : ''); }
    else {
      (S0.s.tr || []).forEach(function(tr){   // an element's trees, and a defense's own ("Assumption of Risk: express: how to decide")
        roots(tr[0]).forEach(function(r){ if(kidsOf(tr[0], r.i).length){ fromTree(tr[0], r.i, r.t); if(query) deeper(tr[0], r.i, r.t); }
          else out.push({g:tr[1], lab:r.t, side:nodeSide(r), q:r.q || [], txt:r.x || '', p:{k:'t', key:tr[0], n:r.i}}); });
      });
      // his cards, under the sub-topic each sits in ("2.a.3 Affirmative Acts: …")
      (S0.s.cd || []).forEach(function(x){ var k = card(x[0]); if(!k) return;
        out.push({g:x[1] || 'Your cards', lab:k.title, sub:'', side:cardSide(k), q:cardChips(k).filter(function(q){ return q[0] !== 'char'; }), txt:(k.desc || '') + ' ' + (x[1] || ''), p:{k:'c', id:x[0]}}); });
    }
    if(main){   // the other side: only what argues against the consideration's result; a card's own counterpart (same sub-topic) first
      out = out.filter(function(o){ return !(ms && o.side === ms) && !(mr && o.p.k === mr.k && o.p.id === mr.id && o.p.n === mr.n && o.p.key === mr.key); });
      if(mr && mr.k === 'c'){ var g0 = ''; ((S0.s.cd || []).filter(function(x){ return x[0] === mr.id; })[0] || [])[1] && (g0 = (S0.s.cd.filter(function(x){ return x[0] === mr.id; })[0][1]));
        out.sort(function(x, y){ return (y.g === g0 && y.p.k === 'c' ? 1 : 0) - (x.g === g0 && x.p.k === 'c' ? 1 : 0); }); }
    } else if(!stageDone(c, a.s)){
      out.push({g:'', lab:pos ? 'Not at issue here' : (S0.k === 'd' ? 'Defense not raised' : 'Not at issue'), sub:'skip to the next stage', side:'', q:[], txt:'', p:{k:'s'}, skip:1});
    }
    return out;
  }
  function theoryOptions(c, q){
    var out = [];
    stages(c).forEach(function(S0, si){
      var stg = (S0.k === 'd' ? 'Defense: ' : '') + S0.s.t;
      (S0.s.tr || []).forEach(function(tr){
        roots(tr[0]).forEach(function(r){
          var stack = kidsOf(tr[0], r.i).map(function(n){ return [n, []]; });
          while(stack.length){ var it = stack.shift(), n = it[0], via = it[1], kids = kidsOf(tr[0], n.i);
            out.push({g:stg, lab:n.t, sub:[r.t].concat(via.map(function(id){ return tnode(tr[0], id).t; })).join(' \u2192 ') + ' \u2192 ' + (n.e || ''), side:kids.length ? '' : nodeSide(n), q:n.q || [], txt:(n.x || ''), th:1, s:si,
              p:{k:kids.length ? 'q' : 't', key:tr[0], n:n.i, via:via}});
            kids.forEach(function(k){ stack.push([k, via.concat([n.i])]); }); }
        });
      });
      (S0.s.cd || []).forEach(function(x){ var k = card(x[0]); if(!k) return;
        out.push({g:stg + (x[1] ? ' \u00b7 ' + x[1] : ''), lab:k.title, sub:'', side:cardSide(k), q:cardChips(k).filter(function(q){ return q[0] !== 'char'; }), txt:(k.desc || '') + ' ' + (x[1] || ''), th:1, s:si, p:{k:'c', id:x[0]}}); });
    });
    return out;
  }
  // a theory starts that element's consideration (and nothing else: no other element is preloaded or suggested)
  function addTheory(c, o){
    var b = {id:++c.n, s:o.s, picks:[]}; c.br.push(b);
    (o.p.via || []).forEach(function(id){ b.picks.push({k:'q', key:o.p.key, n:id, f:'', t:++c.n, w:1}); });
    var p = {}; for(var k in o.p) if(k !== 'via') p[k] = o.p[k]; p.f = ''; p.t = ++c.n; b.picks.push(p);
    // its label says what it is: a card with its sub-topic, a tree answer with its question
    var ctx = o.p.k === 'c' && o.g.indexOf(' \u00b7 ') > 0 ? o.g.split(' \u00b7 ').slice(1).join(' \u00b7 ') : '';
    var par = o.p.k !== 'c' ? tnode(o.p.key, (tnode(o.p.key, o.p.n) || {}).p) : null;
    var lab = o.lab + (ctx ? ' (' + ctx + ')' : par && o.p.k === 't' ? ' (' + par.t + ')' : '');
    (c.th = c.th || []).push({s:o.s, b:b.id, lab:lab, q:o.q}); c.cur = null; REDO[c.u] = []; save(); sel = -1; draw(true); toast('Theory added: ' + o.lab);
  }
  // every word must appear; the option's own title ranks first, then its group or path, then its text and chips
  function rank(o, q){
    if(!q) return 0;
    var ws = q.toLowerCase().split(/[^a-z0-9§.]+/).filter(Boolean), parts = [o.lab, o.g + ' ' + (o.sub || ''), o.txt + ' ' + o.q.map(chipName).join(' ')].map(function(t){ return ' ' + t.toLowerCase().replace(/[^a-z0-9§.]+/g, ' ') + ' '; }), worst = 0, loose = 0;
    for(var i = 0; i < ws.length; i++){
      var w = ws[i], r = 0;
      for(var j = 0; j < 3 && !r; j++){ if(parts[j].indexOf(' ' + w + ' ') >= 0) r = j + 1; else if(parts[j].indexOf(' ' + w) >= 0){ r = j + 1; loose++; } }
      if(!r) return -1; worst = Math.max(worst, r);
    }
    return worst + loose * 0.1 + (o.deep ? 0.05 : 0);   // each word must start a word; whole words, the title, and steps at this level rank first
  }
  function match(o, q){ return rank(o, q) >= 0; }
  // ── element search (B-1203-ELEMSEARCH, Luke 2026-12-03): "just search the thing/things they think apply to that element and answer the
  // associated questions". The element box lists nothing until he types (↓ the full list); a result is one finding in a line with its
  // question count; picking it loads that whole branch as a group: the questions on the way (answered by the pick), its guiding questions,
  // D's question (each answer's follow-ups once it is ticked) and a test it shares with another element. Those are prompts with a note;
  // only the group's one deciding answer ("Invitee?" Yes / No / Jury question) moves the element's conclusion (Luke's decisions on the mock).
  function words(s){ return ' ' + String(s || '').toLowerCase().replace(/[^a-z0-9§.]+/g, ' ') + ' '; }
  function score(fields, ws){ var worst = 0; for(var i = 0; i < ws.length; i++){ var r = 0;
      for(var j = 0; j < fields.length && !r; j++) if(fields[j].indexOf(' ' + ws[i]) >= 0) r = j + 1;
      if(!r) return -1; worst = Math.max(worst, r); } return worst; }
  function rxe(s){ return String(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  // a finding's name, in the tree's own words: "Liable: Duty Owed (public invitee, §332)" → "Public invitee, §332"; a question → the
  // answer that leads to it; "Licensee: a social guest…" → "Licensee"
  function fname(n){ if(!n) return ''; var t = n.t || '', m = new RegExp('^(?:' + rxe(PRO) + '|' + rxe(CON) + ')\\s*:[^(]*\\(([^)]+)\\)\\s*$', 'i').exec(t);
    if(m) return m[1].charAt(0).toUpperCase() + m[1].slice(1);
    if(isQ(t) && n.e && !/^(yes|no|then)\b/i.test(n.e)) return n.e;
    if(!isQ(t) && !nodeSide(n) && /^[^:]{3,40}: /.test(t)) return t.split(':')[0];
    return t; }
  function mcItem(p){ var cols = (window._ALTO_MC || {})[p.mc || p.key] || [], col = cols[p.ci]; return col && col.n && col.n[p.ni] ? {col:col, x:col.n[p.ni]} : null; }
  // the tree a shared test points into (a [element, node, label] link), as links() finds it
  function lkKey(c, L){ var key = null; stages(c).forEach(function(S0){ if(!key && S0.k === 'e' && S0.s.e === L[0]) (S0.s.tr || []).forEach(function(tr){ if(!key && tnode(tr[0], L[1])) key = tr[0]; }); });
    if(!key) Object.keys(window._ALTO_DT || {}).forEach(function(k){ if(!key && k.indexOf('c-' + L[0] + '-') === 0 && tnode(k, L[1])) key = k; });
    return key; }
  function elName(id){ var v = reg('char')[id]; return v ? v.name : id; }
  // every question on a finding's branch, in order; `cond` = shown only once D's answer [question, answer] is ticked
  function gItems(c, fd){
    var out = [], seen = {};
    if(fd.mc){ var mi = mcItem(fd); return {items:out, nq:1, name:mi ? mi.x.t : '', leaf:true}; }
    var key = fd.key, n = tnode(key, fd.n); if(!n) return null;
    function gds(x, how, k2, cond){ (x.gd || []).forEach(function(g, j){ var id = (k2 || key) + ':' + x.i + '#' + j; if(seen[id] || g[0] === x.t) return; seen[id] = 1; out.push({k:'g', id:id, t:g[0], q:g[1] || [], how:how, cond:cond}); }); }
    var path = []; for(var p = n; p && p.p; p = tnode(key, p.p)) path.unshift(p);
    path.forEach(function(ch){ var par = tnode(key, ch.p); if(isQ(par.t)) out.push({k:'pq', id:key + ':' + par.i, t:par.t, a:ch.e || ch.t}); else gds(par, 'on the way'); });
    gds(n, '');
    var leaf = !kidsOf(key, n.i).length, sub = isQ(n.t) && !leaf ? 1 : 0, lks = [];
    path.concat([n]).forEach(function(x){ (x.lk || []).forEach(function(L){ lks.push(L); }); });
    if(!leaf) (function walk(x){ kidsOf(key, x.i).forEach(function(k){ if(kidsOf(key, k.i).length) sub++; (k.lk || []).forEach(function(L){ lks.push(L); }); walk(k); }); })(n);
    counterOf(key, n.i).forEach(function(cid, ci){ var cq = tnode(key, cid); if(!cq) return;
      if(!ci) out.push({k:'h', t:'D’s side'});
      out.push({k:'dq', id:key + ':' + cid, t:cq.t, key:key, qid:cid});
      kidsOf(key, cid).forEach(function(ch){ gds(ch, 'if “' + (ch.e || ch.t) + '”', key, [key + ':' + cid, ch.i]); }); });
    var lseen = {};
    lks.forEach(function(L){ var k2 = lkKey(c, L), ln = k2 && tnode(k2, L[1]); if(!ln || lseen[k2 + L[1]]) return; lseen[k2 + L[1]] = 1;
      out.push({k:'h', t:'Also asked in ' + elName(L[0]) + (L[2] ? ' (' + L[2] + ')' : '')});
      var lc = [];
      (function walk(x){ if(kidsOf(k2, x.i).length && !seen[k2 + ':' + x.i]){ seen[k2 + ':' + x.i] = 1; out.push({k:'lq', id:k2 + ':' + x.i, t:x.t}); }
        gds(x, '', k2); (x.cn || []).forEach(function(id){ lc.push(id); }); kidsOf(k2, x.i).forEach(walk); })(ln);
      lc.forEach(function(id){ var cq = tnode(k2, id); if(cq && !seen[k2 + ':' + id]){ seen[k2 + ':' + id] = 1; out.push({k:'lq', id:k2 + ':' + id, t:cq.t}); } }); });
    var nq = out.filter(function(x){ return x.k !== 'h'; }).length + sub + (isQ(n.t) && !leaf ? 0 : 1);
    return {items:out, nq:nq, name:fname(n), leaf:leaf, n:n, key:key};
  }
  // the element's findings for what he typed: its trees' steps (a step inside a better match is left out: picking that one loads it), its
  // "met or not" lists, his cards, lines of its page's notes; every typed word must start a word (no synonyms: only the outline's own words)
  function noteLines(e){ var pg = null, out = []; try{ pg = CHAR_PAGES[e]; }catch(x){}
    ((pg && pg.sections) || []).forEach(function(sec){ if(!sec.t) return;
      var h = String(sec.t).replace(/<span class="a(?:mc|dt)-slot"[^>]*hidden>[\s\S]*?<\/span>/g, '').replace(/<\/(?:li|p|div|h\d|tr)>|<br\s*\/?>/gi, '\n'), tp = document.createElement('template'); tp.innerHTML = h;
      String(tp.content.textContent || '').split(/\n+|(?:[.!?;])\s+(?=[A-Z(§"“])/).forEach(function(l){ l = l.replace(/\s+/g, ' ').trim(); if(l.length > 3) out.push({t:l, h:sec.h || ''}); }); });
    return out; }
  function findings(c, si, q){
    var S0 = stages(c)[si]; if(!S0) return [];
    var ws = (q || '').toLowerCase().split(/[^a-z0-9§.]+/).filter(Boolean), out = [];
    function sc(f){ return ws.length ? score(f.map(words), ws) : 0; }
    (S0.s.tr || []).forEach(function(tr, ti){ var k = tr[0], ctx = tr[1].replace(/^[^:]+:\s*/, '');
      roots(k).forEach(function(r){
        function add(n){ var s = sc([n.t + ' ' + (n.e || '') + ' ' + fname(n), (n.gd || []).map(function(g){ return g[0]; }).join(' ') + ' ' + (n.x || ''), (n.q || []).map(chipName).join(' ')]);
          if(s >= 0) out.push({fd:{key:k, n:n.i}, s:s, ti:ti, lab:fname(n), sub:ctx, side:kidsOf(k, n.i).length ? '' : nodeSide(n)}); }
        if(!kidsOf(k, r.i).length){ add(r); return; }
        // the tree itself, walked from its first question one answer at a time (the step-by-step chain, 1.9.460-462)
        var ws0 = sc([r.t, r.x || '', '']); if(ws0 >= 0) out.push({walk:{key:k, n:r.i}, s:ws0 + 0.2, ti:ti, lab:r.t, sub:ctx, side:'', badge:'step by step'});
        (function walk(pid){ kidsOf(k, pid).forEach(function(n){ add(n); walk(n.i); }); })(r.i); });
    });
    function inside(f, g){ if(!f.fd || !g.fd || f.fd.key !== g.fd.key) return false; for(var p = tnode(f.fd.key, (tnode(f.fd.key, f.fd.n) || {}).p); p; p = p.p ? tnode(f.fd.key, p.p) : null) if(p.i === g.fd.n) return true; return false; }
    out = out.filter(function(f){ return !out.some(function(g){ return g !== f && g.s <= f.s && inside(f, g); }); });
    // two results with the same words get the words that tell them apart (their tree's own)
    out.forEach(function(f){ if(out.some(function(g){ return g !== f && g.lab === f.lab && g.sub === f.sub; })){ var n = tnode(f.fd.key, f.fd.n); if(n && n.t !== f.lab) f.lab += ' — ' + n.t; } });
    (S0.s.mc || []).forEach(function(m){ var ctx = m[1].replace(/^[^:]+:\s*/, '');
      ((window._ALTO_MC || {})[m[0]] || []).forEach(function(col, ci){ (col.n || []).forEach(function(x, ni){
        var s = sc([x.t, x.x || '', (x.q || []).map(chipName).join(' ')]);
        if(s >= 0) out.push({fd:{mc:m[0], ci:ci, ni:ni}, s:s + 0.4, ti:99, lab:x.t, sub:ctx + ' · ' + (col.h || col.s).toLowerCase(), side:col.s === 'met' ? 'l' : col.s === 'not_met' ? 'n' : '', badge:col.s === 'not_met' ? 'not met' : 'met'}); }); }); });
    (S0.s.cd || []).forEach(function(x){ var k = card(x[0]); if(!k) return;
      var s = sc([k.title, (k.desc || '') + ' ' + (x[1] || ''), cardChips(k).map(chipName).join(' ')]);
      if(s >= 0) out.push({p:{k:'c', id:x[0]}, s:s + 0.6, ti:99, lab:k.title, sub:'your card' + (x[1] ? ' · ' + x[1] : ''), side:cardSide(k), badge:'card', q:cardChips(k).filter(function(q){ return q[0] !== 'char'; })}); });
    if(ws.length && S0.k === 'e'){ var nseen = {}, nn = 0;
      noteLines(S0.s.e).forEach(function(l){ if(nn >= 6 || nseen[l.t]) return; var s = score([words(l.t)], ws);
        if(s >= 0){ nseen[l.t] = 1; nn++; out.push({nt:{e:S0.s.e}, s:s + 0.8, ti:99, lab:l.t.length > 150 ? l.t.slice(0, 147) + '…' : l.t, sub:'your notes' + (l.h ? ' · ' + l.h.replace(/:\s*(how to decide|met or not)\s*$/i, '') : ''), side:'', badge:'notes'}); } }); }
    if(!stageDone(c, si) && !c.br.some(function(b){ return b.s === si && b.gp; })){ var sk = S0.k === 'd' ? 'Defense not raised' : 'Not at issue';
      if(!ws.length || score([words(sk)], ws) >= 0) out.push({p:{k:'s'}, skip:1, s:9, ti:99, lab:sk, sub:'skip to the next stage', side:''}); }
    out.forEach(function(f, i){ f._i = i; f.g = ''; f.q = f.q || []; f.txt = ''; if(f.fd && !f.fd.mc){ var gi = gItems(c, f.fd); f.nq = gi ? gi.nq : 0; } });
    // the tree's findings first (they bring the questions), then the met-or-not lines, his cards, his notes; the best match first within each
    function kind(f){ return f.fd && !f.fd.mc ? 0 : f.walk ? 1 : f.fd ? 2 : f.p && f.p.k === 'c' ? 3 : f.nt ? 4 : 5; }
    out.sort(function(a, b){ return kind(a) - kind(b) || a.s - b.s || a.ti - b.ti || a._i - b._i; });
    return out;
  }
  function addGroup(c, o){
    var a = active(c); if(!a) return;
    var b = a.b && !a.b.picks.length && !a.b.of && !a.b.st && !a.b.cq ? a.b : null;
    if(!b){ b = {id:++c.n, s:a.s, picks:[]}; c.br.push(b); }
    b.gp = o.fd; b.ga = {}; b.t0 = ++c.n; c.at = a.s; c.cur = null; REDO[c.u] = []; save(); sel = -1; draw(true);
  }
  function startWalk(c, o){ var a = active(c); if(!a) return;
    var b = a.b && !a.b.picks.length && !a.b.of && !a.b.cq ? a.b : null; if(!b){ b = {id:++c.n, s:a.s, picks:[]}; c.br.push(b); }
    b.st = {key:o.walk.key, n:o.walk.n}; c.at = a.s; c.cur = b.id; REDO[c.u] = []; save(); sel = -1; draw(true); }
  function openNotes(nt){ if(mobile() || full()){ keepY = body.scrollTop; keepF = document.activeElement; de.classList.add('alto-exam-min'); de.classList.remove('alto-exam-open'); }
    try{ showDetail('char', nt.e); }catch(e){} }
  // a group's deciding answer; its walk (a finding with questions under it): each answer pushed as a step, the tree's "Then" passed through
  function pendQ(b){ var g = b.gp, l = last(b), id = l ? (l.k === 'q' ? l.n : null) : (isQ((tnode(g.key, g.n) || {}).t) ? g.n : null); if(id == null) return null;
    var via = [], kk = kidsOf(g.key, id);
    while(kk.length === 1 && passEdge(kk[0].e) && kidsOf(g.key, kk[0].i).length){ via.push(kk[0].i); id = kk[0].i; kk = kidsOf(g.key, id); }
    return {id:id, via:via}; }
  function gPush(c, b, picks, keepWalk){
    if(!keepWalk) b.picks = []; picks.forEach(function(p){ p.f = p.f || ''; p.t = ++c.n; b.picks.push(p); });
    var lp = last(b);   // decided, and no other finding here waits for its answer: on to the next element, as a picked result always did
    if(bdone(b) && c.at === b.s && !c.br.some(function(x){ return x.s === b.s && x.gp && x !== b && !bdone(x) && !(last(x) && last(x).k === 'gn'); })) c.at = null;
    REDO[c.u] = []; save(); var y = body.scrollTop; draw(false); body.scrollTop = y; }
  function groupEl(c, b, si, R, host){
    var g = b.gp, gi = gItems(c, g) || {items:[], nq:0, name:''}, num = 0, ga = b.ga || {};
    var hd = el('div', 'ex-gh2'); hd.appendChild(el('span', 'ex-gn', gi.name));
    var ctxT = g.mc ? ((stages(c)[si].s.mc || []).filter(function(m){ return m[0] === g.mc; })[0] || ['', ''])[1] : ((stages(c)[si].s.tr || []).filter(function(t){ return t[0] === g.key; })[0] || ['', ''])[1];
    if(ctxT) hd.appendChild(el('span', 'ex-fc', ctxT.replace(/^[^:]+:\s*/, '')));
    hd.appendChild(el('span', 'ex-fk', gi.nq + ' question' + (gi.nq === 1 ? '' : 's')));
    var x = el('button', 'ex-thx ex-gx2', '×'); x.type = 'button'; x.title = 'Take this finding off (Undo brings it back)'; x.setAttribute('aria-label', 'Take ' + gi.name + ' off');
    x.onclick = function(){ var was = snap(c); drop(c, b); save(); draw(false); toast('Took off ' + gi.name, 'Undo', function(){ var s0 = JSON.parse(was); c.br = s0.br; c.cur = s0.cur; c.n = s0.n; save(); draw(false); }); };
    hd.appendChild(x); host.appendChild(hd);
    function note(n, id, t){ var o = ga[id] || {}, holder = {f:o.f || ''}, f = noteEl(holder);
      f.addEventListener('input', function(){ b.ga = b.ga || {}; var e = b.ga[id] = b.ga[id] || {}; e.t = t; if(f.value) e.f = f.value; else delete e.f; if(!e.f && e.a == null) delete b.ga[id]; save(); });
      n.appendChild(f); }
    function row(t, cls){ var r = el('div', 'ex-row ex-step ex-pr' + (cls ? ' ' + cls : '')), n = el('div', 'ex-node q'); r.appendChild(el('span', 'ex-sn', String(++num)));
      var q = el('div', 'ex-q'); q.appendChild(el('b', 'ex-ql', 'Q')); q.appendChild(el('span', 'ex-qt', t)); n.appendChild(q); r.appendChild(n); host.appendChild(r); return {n:n, q:q}; }
    function box(row0, lab, on, cls, fn){ var t = el('button', 'ex-abx' + (on ? ' on' : '') + (cls ? ' ' + cls : '')); t.type = 'button';
      t.appendChild(el('span', 'ex-bx')); t.appendChild(el('span', '', lab)); t.setAttribute('aria-pressed', on ? 'true' : 'false'); t.onclick = function(e){ e.stopPropagation(); fn(); }; row0.appendChild(t); return t; }
    function leanRow(p, ab){ var lw = el('span', 'ex-lean'); lw.appendChild(el('span', 'ex-lc', 'Leans'));
      [['p', 'P'], ['d', 'D'], ['', 'Neither']].forEach(function(z){ var t = el('button', 'ex-ln' + ((p.ln || '') === z[0] ? ' on' : ''), z[1]); t.type = 'button'; t.setAttribute('aria-pressed', (p.ln || '') === z[0] ? 'true' : 'false');
        t.onclick = function(e){ e.stopPropagation(); if((p.ln || '') === z[0]) return; if(z[0]) p.ln = z[0]; else delete p.ln; save(); var y = body.scrollTop; draw(false); body.scrollTop = y; }; lw.appendChild(t); }); ab.appendChild(lw); }
    gi.items.forEach(function(it){
      if(it.k === 'h'){ host.appendChild(el('div', 'ex-gsub', it.t)); return; }
      if(it.cond && ((ga[it.cond[0]] || {}).a) !== it.cond[1]) return;      // D's follow-ups: only under the answer he ticked
      var r = row(it.t, it.k === 'dq' ? 'dq' : '');
      if(it.k === 'pq'){ var a = el('div', 'ex-a'); a.appendChild(el('b', 'ex-ql', 'A')); var pill = el('span', 'ex-t ex-pill'); pill.appendChild(el('span', 'ex-tick', '✓')); pill.appendChild(document.createTextNode(it.a)); a.appendChild(pill);
        a.appendChild(el('span', 'ex-way', 'answered by your pick')); r.n.appendChild(a); }
      else if(it.k === 'g'){ r.q.appendChild(el('span', 'ex-way', it.how ? it.how : 'guiding question')); var ch = it.q.length && chipsEl(it.q); if(ch) r.n.appendChild(ch); }
      else if(it.k === 'lq') r.q.appendChild(el('span', 'ex-way', 'shared test'));
      else if(it.k === 'dq'){ var ab = el('div', 'ex-ab'); ab.setAttribute('role', 'group'); ab.setAttribute('aria-label', 'D’s answer');
        kidsOf(it.key, it.qid).forEach(function(k){ var on = (ga[it.id] || {}).a === k.i;
          box(ab, k.e || k.t, on, '', function(){ b.ga = b.ga || {}; var e = b.ga[it.id] = b.ga[it.id] || {}; e.t = it.t; if(on) delete e.a; else e.a = k.i; save(); var y = body.scrollTop; draw(false); body.scrollTop = y; }); });
        r.n.appendChild(ab); }
      note(r.n, it.id, it.t);
    });
    // the deciding answer: the only one that moves the element's conclusion
    var p0 = b.picks[0], fn0 = g.mc ? null : tnode(g.key, g.n), qFind = fn0 && isQ(fn0.t) && !gi.leaf, start = 0;
    if(!qFind){ var dr = row(g.mc ? gi.name + ': does it apply here?' : gi.name + '?', 'dec'); dr.q.appendChild(el('span', 'ex-way ex-dk', 'decides ' + stages(c)[si].s.t));
      var ab0 = el('div', 'ex-ab'); ab0.setAttribute('role', 'group'); ab0.setAttribute('aria-label', 'Deciding answer');
      var yes = p0 && p0.dz && (p0.k === 't' || p0.k === 'q' || p0.k === 'm'), no = p0 && p0.k === 'gn', jy = p0 && p0.dz && p0.k === 'j';
      var sd = g.mc ? (mcItem(g) || {col:{}}).col.s === 'met' ? 'l' : 'n' : gi.leaf ? nodeSide(fn0) : '';
      box(ab0, 'Yes', yes, sd, function(){ if(yes) return; gPush(c, b, [g.mc ? {k:'m', key:g.mc, mc:g.mc, ci:g.ci, ni:g.ni, n:g.ci + '.' + g.ni, dz:1} : {k:gi.leaf ? 't' : 'q', key:g.key, n:g.n, dz:1}]); });
      box(ab0, 'No', no, '', function(){ if(no) return; gPush(c, b, [{k:'gn', key:g.mc || g.key, n:g.mc ? g.ci + '.' + g.ni : g.n, dz:1}]); });
      box(ab0, 'Jury question', jy, 'jy', function(){ if(jy) return; gPush(c, b, [{k:'j', key:g.mc || g.key, n:g.mc ? g.ci + '.' + g.ni : g.n, ln:'', dz:1}]); });
      if(jy) leanRow(p0, ab0);
      dr.n.appendChild(ab0); if(p0){ var hold = p0; dr.n.appendChild(noteEl(hold)); } start = 1; }
    // a finding with questions under it: after Yes (or straight away, for a question), the tree's own steps to an outcome
    if(!g.mc && !gi.leaf && (qFind || (p0 && p0.k === 'q'))){
      if(!qFind) host.appendChild(el('div', 'ex-gsub', 'Then, to reach the outcome'));
      for(var i = start; i < b.picks.length; i++){ var pk = b.picks[i], info = stepInfo(c, pk, si); if(info.pass && !pk.f) continue;
        if(info.pass){ var vr = row(info.q, 'via'); vr.n.appendChild(noteEl(pk)); continue; }
        var se = stepEl(c, pk, si, b, i, R, ++num, info); host.appendChild(se); }
      var pq = !bdone(b) && pendQ(b);
      if(pq){ var qn = tnode(g.key, pq.id), wr = row(qn.t, qFind && !b.picks.length ? 'dec' : ''); if(qFind && !b.picks.length) wr.q.appendChild(el('span', 'ex-way ex-dk', 'decides ' + stages(c)[si].s.t));
        var ab1 = el('div', 'ex-ab'); ab1.setAttribute('role', 'group'); ab1.setAttribute('aria-label', 'Answer');
        var pre = pq.via.map(function(id){ return {k:'q', key:g.key, n:id}; });
        kidsOf(g.key, pq.id).forEach(function(k){ var lf = !kidsOf(g.key, k.i).length;
          box(ab1, k.e || k.t, false, lf ? nodeSide(k) : '', function(){ gPush(c, b, pre.concat([{k:lf ? 't' : 'q', key:g.key, n:k.i}]), true); }); });
        box(ab1, 'Jury question', false, 'jy', function(){ gPush(c, b, pre.concat([{k:'j', key:g.key, n:pq.id, ln:''}]), true); });
        wr.n.appendChild(ab1); }
    }
    var o = bres(b), lp = last(b);
    if(o){ var osd = o.k === 'j' ? 'j' : pickSide(o), bn = el('div', 'ex-out ' + (osd || 'gap'));
      bn.appendChild(el('div', 'ex-ok', 'Outcome · ' + (o.k === 'j' ? 'left to the jury' : 'decides ' + stages(c)[si].s.t)));
      bn.appendChild(el('div', 'ex-ot2', o.k === 'j' ? 'Jury question, ' + (o.ln ? leanTxt(o.ln) : 'no lean') : resTitle(o)));
      var tn = o.k === 't' ? tnode(o.key, o.n) : null, sub = osd === 'l' ? 'Helps P' : osd === 'n' ? 'Helps D' : o.k === 'j' ? '' : 'Your tree gives this answer no side';
      if(tn && tn.x) sub += (sub ? ' · ' : '') + tn.x; if(sub) bn.appendChild(el('div', 'ex-os2', sub)); host.appendChild(bn);
      var pkk = c.u + '|' + b.id + '|' + (b.picks.length - 1), au = chipsEl(pickChips(c, o, si, false), R, pkk, o);
      if(au){ var aw = el('div', 'ex-auth ex-gauth'); aw.appendChild(el('span', 'ex-al', 'Authorities: ')); aw.appendChild(au); host.appendChild(aw); } }
    else if(lp && lp.k === 'gn'){ var bs = el('div', 'ex-out s'); bs.appendChild(el('div', 'ex-ok', 'Set aside')); bs.appendChild(el('div', 'ex-ot2', gi.name + ' does not apply here')); bs.appendChild(el('div', 'ex-os2', 'It does not count toward the conclusion')); host.appendChild(bs); }
    host.classList.add('ex-grp'); host.setAttribute('data-pk', c.u + '|' + b.id + '|g');
    return num;
  }
  // ── drawing ──
  function toast(t, act, fn){ var e = box.querySelector('.ex-toast'); e.textContent = t; e.classList.toggle('act', !!act);
    if(act){ var b = el('button', 'ex-tact', act); b.type = 'button'; b.onclick = function(){ e.classList.remove('on'); fn(); }; e.appendChild(document.createTextNode(' ')); e.appendChild(b); }
    e.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function(){ e.classList.remove('on'); }, act ? 9000 : 1600); }
  // P and D read as fill-in fields: a small caption over a solid box (Luke 2026-12-03: "P/D boxes don't stand out enough")
  function pdField(inp, cap){ var w = el('label', 'ex-pd'); w.appendChild(el('span', 'ex-pdc', cap)); inp.type = 'text'; inp.setAttribute('autocomplete', 'off'); w.appendChild(inp); return w; }
  var BIN = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 4.5h10M6.5 4.5V3h3v1.5M4.5 4.5l.6 8.5h5.8l.6-8.5M7 7v4M9 7v4" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function label(c){ var d = CL[c.c], f = (c.fo || '').trim(); return ((c.p || '').trim() || 'P') + ' v. ' + ((c.d || '').trim() || 'D') + ': ' + (d ? d.t : '') + (f ? ' \u2014 for ' + f : ''); }
  function gpP(c){ return ((c.p || '').trim() || 'P').replace(/\s+/g, ' ').toLowerCase(); }
  function gpT(c){ var d = CL[c.c]; return (d && d.u) || ''; }
  function gpE(c){ return (c.ev || '').trim().replace(/\s+/g, ' ').toLowerCase(); }
  function gpKey(c){ return (S.ge ? gpE(c) : '') + '\u0001' + (S.gp ? gpP(c) : '') + '\u0001' + (S.gt ? gpT(c) : ''); }
  function moveClaim(c, d){ var i = S.claims.indexOf(c), j = i + d; if(i < 0 || j < 0 || j >= S.claims.length) return;
    // grouped: step past the next claim as shown (same group), so grouped and plain views reorder the same way
    if(S.ge || S.gp || S.gt){ var k = gpKey(c), same = S.claims.filter(function(x){ return gpKey(x) === k; }), n = same.indexOf(c) + d; if(n < 0 || n >= same.length) return; j = S.claims.indexOf(same[n]); }
    S.claims.splice(i, 1); S.claims.splice(j, 0, c); save(); draw(false); var t = tabsEl.querySelector('[aria-selected=true]'); if(t) t.focus(); }
  // Duplicate claim (recs P10; Luke 2026-12-14): the same claim against a new defendant or for a new plaintiff. Everything he decided comes across (answers, marks, notes,
  // ticks, balances, the event and the "for" field, the party that is not changing); the changing party's name and the written conclusion (c.cn) are cleared; the elements
  // that turn on the new party are flagged (c.rc[stage]) for a recheck: a flagged element does not count as decided until he touches it. The copy sits right after its source.
  var RCK = {p:/duty|caus|damage|proximate|foresee/i, d:/duty|breach/i};
  function dupClaim(c, who){
    var nc = JSON.parse(JSON.stringify(c)), u0 = 'c' + Date.now().toString(36), u = u0, k = 0;
    while(S.claims.some(function(x){ return x.u === u; })) u = u0 + (++k);
    nc.u = u; delete nc.cn; delete nc.rc; if(who === 'd') nc.d = ''; else nc.p = '';
    var rc = {}; stages(nc).forEach(function(s, i){ var t = (s.s.e || '') + ' ' + (s.s.t || '');
      if(s.k === 'd'){ if(who === 'p') rc[i] = 1; } else if((who === 'p' ? RCK.p : RCK.d).test(t)) rc[i] = 1; });
    if(Object.keys(rc).length) nc.rc = rc;
    S.claims.splice(S.claims.indexOf(c) + 1, 0, nc); S.cur = nc.u; save(); draw(true);
    var ins = body.querySelectorAll('.ex-claim input'); var f = ins[who === 'd' ? 1 : 0]; if(f) try{ f.focus({preventScroll:true}); }catch(e){ f.focus(); }
    toast('Duplicated for a new ' + (who === 'd' ? 'defendant' : 'plaintiff') + (nc.rc ? ': ' + Object.keys(nc.rc).length + ' to recheck' : '')); }
  // the recheck dot on an element's conclusion; the first touch anywhere in the element clears it (written only when it was set)
  function rcDot(c, i, sec, ecv){
    if(!(c.rc && c.rc[i])) return;
    var dot = el('span', 'ex-rc', 'recheck'); dot.title = 'Copied from another claim: this turns on the new party. Touch it to confirm or change it.'; ecv.appendChild(dot);
    var go = function(){ if(!(c.rc && c.rc[i])) return; delete c.rc[i]; if(!Object.keys(c.rc).length) delete c.rc; save(); if(dot.parentNode) dot.remove(); drawTabs(); };
    ['input', 'click', 'change'].forEach(function(t){ sec.addEventListener(t, go, true); }); }
  // a claim's progress (Luke 2026-12-03: "a check bubble to each claim so user knows when they have completed it"): every element and
  // defense with a result or marked not at issue is complete
  function prog(c){ var st = stages(c), n = 0; st.forEach(function(s, i){ if(decided(outcome(c, i))) n++; }); return {n:n, t:st.length, ok:st.length > 0 && n === st.length}; }
  function bubble(c){ var g = prog(c), b = el('span', 'ex-cb' + (g.ok ? ' ok' : g.n ? ' part' : ''), g.ok ? '\u2713' : '');
    var t = g.ok ? 'Complete' : g.n ? g.n + ' of ' + g.t + ' decided' : 'Not started'; b.title = t; b.setAttribute('role', 'img'); b.setAttribute('aria-label', t);
    if(!g.ok && g.n) b.style.setProperty('--p', Math.round(g.n / g.t * 100) + '%'); return b; }
  // the short tab label (recs 2b step A): what the group label already says is left out; the full label stays in the tooltip and aria-label
  function shortT(d){ if(!d) return ''; if(d.sh) return d.sh; var t = (d.t || '').trim(); return t.length <= 11 ? t : t.split(/[\s\/]+/)[0]; }
  function tabLab(c){ var d = CL[c.c], f = (c.fo || '').trim(), dd = (c.d || '').trim() || 'D', p = (c.p || '').trim() || 'P', o = [S.gp ? 'v. ' + dd : p + ' v. ' + dd];
    if(!S.gt && d) o.push(shortT(d)); if(f) o.push(f); return o.join(' \u00b7 '); }
  // The Sweep (recs P3): a fixed, collapsible issue-spotting list above the tabs. Each line is a yes / no: Yes opens the New claim screen to add it; No greys the line.
  // Saved as S.sw = {line no.: 'y' | 'n'}; folded by default. Structure only: a checklist built from how the 2025 model answer was headed, no doctrine.
  var SWEEP = ['Each injury, to the body and to property: is each actor who contributed to it a defendant?',
    'Each later injury: are the earlier wrongdoers liable too (intervening cause, rescue, aid)?',
    'Anyone working for someone else (respondeat superior, independent contractor)?',
    'Any product that failed: every injured person, including the buyer?',
    'Anyone hurt on another\u2019s land (the entrant\u2019s status)?',
    'Anyone who saw it and did nothing (duty to aid)?',
    'Anything that crossed a boundary (trespass; usually fails on intent, then negligence)?',
    'Statutes mentioned (negligence per se):',
    'A sign, warning or release mentioned (assumption of risk; express or implied)?',
    'What the instructions include or exclude:'];
  // Luke 2026-12-14: lines that only record facts (statutes, instructions) are a box with no yes / no; "Yes: add a claim" drops a box to write the claim and
  // an "Open a new claim" button instead of jumping straight to the New claim screen. Text saved as S.swt = {line no.: text}.
  var SWS = {7:1, 9:1};
  var SWO = false;
  function sweepEl(){
    var w = el('div', 'ex-sweep'), hb = el('button', 'ex-swb'); hb.type = 'button'; var ls = el('div', 'ex-swl');
    function txt(i){ return ((S && S.swt) || {})[i] || ''; }
    function putTxt(i, v){ if(!S) load(); S.swt = S.swt || {}; if(v.trim()) S.swt[i] = v; else delete S.swt[i]; if(!Object.keys(S.swt).length) delete S.swt; save(); }
    function box(i, ph, lab){ var t = el('textarea', 'ex-swn'); t.rows = 1; t.value = txt(i); t.placeholder = ph; t.setAttribute('aria-label', lab);
      t.oninput = function(){ putTxt(i, t.value); grow(t); hb.textContent = head(); }; setTimeout(function(){ grow(t); }, 0); return t; }
    function head(){ var sw = (S && S.sw) || {}, n = SWEEP.filter(function(x, i){ return SWS[i] ? !txt(i).trim() : !sw[i]; }).length;
      return (SWO ? '\u25be ' : '\u25b8 ') + 'Sweep: any claim hiding? (' + n + ')'; }
    function paint(){
      var sw = (S && S.sw) || {};
      hb.textContent = head(); hb.setAttribute('aria-expanded', SWO ? 'true' : 'false'); ls.hidden = !SWO; ls.textContent = '';
      SWEEP.forEach(function(t, i){ var r = el('div', 'ex-swr' + (sw[i] && !SWS[i] ? ' ' + sw[i] : '')); r.appendChild(el('span', 'ex-swt', t));
        if(SWS[i]){ r.appendChild(box(i, 'Write it here\u2026', t)); ls.appendChild(r); return; }
        [['y', 'Yes: add a claim'], ['n', 'No']].forEach(function(q){ var b = el('button', 'ex-acbtn' + (sw[i] === q[0] ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', sw[i] === q[0] ? 'true' : 'false');
          b.onclick = function(){ if(!S) load(); S.sw = S.sw || {}; if(S.sw[i] === q[0]) delete S.sw[i]; else S.sw[i] = q[0]; if(!Object.keys(S.sw).length) delete S.sw; save(); paint();
            if(q[0] === 'y' && S.sw && S.sw[i] === 'y'){ var f = ls.querySelectorAll('.ex-swr')[i].querySelector('textarea'); if(f) try{ f.focus({preventScroll:true}); }catch(e){} } };
          r.appendChild(b); });
        if(sw[i] === 'y'){ var dd = el('div', 'ex-swd'); dd.appendChild(box(i, 'Which claim? Who v. whom, for what\u2026', 'The claim for: ' + t));
          var o = el('button', 'ex-acbtn', 'Open a new claim'); o.type = 'button'; o.title = 'The New claim screen';
          o.onclick = function(){ S.cur = null; save(); draw(true); paint(); }; dd.appendChild(o); r.appendChild(dd); }
        ls.appendChild(r); }); }
    hb.onclick = function(){ SWO = !SWO; paint(); }; w.appendChild(hb); w.appendChild(ls); w._paint = paint; return w; }
  // All claims board (Luke 2026-12-14: "a collapsible thing that would take over the whole page ... the elemental outcomes ... and just show the groupings a little bit better"):
  // a read-only overview over the whole page, one card per claim, grouped as the tabs are (event, plaintiff, type); a card opens its claim; saved as S.bd
  var boardEl = null;
  function tabRow(){
    var row = S.claims;
    if(S.ge || S.gp || S.gt){ var es = [], ps = [], ts = []; S.claims.forEach(function(c){ if(es.indexOf(gpE(c)) < 0) es.push(gpE(c)); if(ps.indexOf(gpP(c)) < 0) ps.push(gpP(c)); if(ts.indexOf(gpT(c)) < 0) ts.push(gpT(c)); });
      var rk = function(c){ return [S.ge ? (gpE(c) ? es.indexOf(gpE(c)) : es.length) : 0, S.gp ? ps.indexOf(gpP(c)) : 0, S.gt ? ts.indexOf(gpT(c)) : 0, S.claims.indexOf(c)]; };
      row = S.claims.slice().sort(function(a, b){ var x = rk(a), y = rk(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2] || x[3] - y[3]; }); }
    return row;
  }
  // Luke 2026-12-14: names, "for" and events already typed in any claim are offered as you type (a plain datalist: works offline). Names pool plaintiffs and defendants.
  function sugg(inp, keys, self, host){
    var dl = el('datalist'), seen = {}; dl.id = 'ex-sg-' + keys.join('') + '-' + Math.random().toString(36).slice(2, 8);
    S.claims.forEach(function(x){ if(x === self) return; keys.forEach(function(k){ var t = (x[k] || '').trim(); if(t && !seen[t.toLowerCase()]){ seen[t.toLowerCase()] = 1; var o = el('option'); o.value = t; dl.appendChild(o); } }); });
    if(!dl.firstChild) return; inp.setAttribute('list', dl.id); inp.setAttribute('autocomplete', 'off'); (host || inp.parentNode || body).appendChild(dl); }
  function boardCard(c){
    migrate(c); var d = CL[c.c], b = el('div', 'ex-bc'); b.setAttribute('role', 'button'); b.tabIndex = 0; b.setAttribute('aria-label', 'Open ' + label(c)); if(d && d.c) b.style.setProperty('--exc', d.c);
    b.appendChild(el('div', 'pd', ((c.p || '').trim() || 'P') + ' v. ' + ((c.d || '').trim() || 'D')));
    if((c.fo || '').trim()) b.appendChild(el('div', 'fo', 'for ' + c.fo.trim())); if((c.ev || '').trim()) b.appendChild(el('div', 'ev', 'event: ' + c.ev.trim())); b.appendChild(el('div', 'ty', d ? d.t : ''));
    var st = stages(c), els = el('div', 'els'), dls = el('div', 'els');
    st.forEach(function(s, i){ var oc = outcome(c, i); if(s.k === 'd' && (oc.k === 'open' || oc.k === 's')) return;
      var r = el('div', 'el k-' + oc.k); r.appendChild(el('span', '', s.s.t)); r.appendChild(el('em', '', ocTxt(s, oc).replace(/^Gap:.*/, 'Gap').replace(/^Jury question.*/, 'Jury question'))); (s.k === 'd' ? dls : els).appendChild(r); });
    b.appendChild(els); if(dls.firstChild){ b.appendChild(el('div', 'dl', 'Defenses')); b.appendChild(dls); }
    var vd = verdict(c), cls = vd.indexOf(PRO + ':') === 0 ? 'vl' : vd.indexOf(CON + ':') === 0 ? 'vn' : /^Jury/.test(vd) ? 'vj' : '';
    b.appendChild(el('div', 'vd' + (cls ? ' ' + cls : ''), vd)); if((c.cn || '').trim()) b.appendChild(el('div', 'cn', c.cn.trim()));
    var cr = boardCases(c), n = cr.reduce(function(a, x){ return a + x[1].length; }, 0);
    if(n){ var on = !!(S.bdo || {})[c.u], tg = el('span', 'ex-bcx', (on ? '\u25be ' : '\u25b8 ') + 'Cases and Restatements (' + n + ')'); tg.setAttribute('role', 'button'); tg.tabIndex = 0; tg.setAttribute('aria-expanded', on ? 'true' : 'false');
      var ls = el('div', 'ex-bcl'); ls.hidden = !on;
      cr.forEach(function(x){ var r = el('div', 'ex-bcr'); r.appendChild(el('b', '', x[0])); r.appendChild(el('span', '', x[1].join('; '))); ls.appendChild(r); });
      var flip = function(ev){ ev.stopPropagation(); ev.preventDefault(); S.bdo = S.bdo || {}; if(S.bdo[c.u]) delete S.bdo[c.u]; else S.bdo[c.u] = 1; if(!Object.keys(S.bdo).length) delete S.bdo; save();
        var o = !!(S.bdo || {})[c.u]; ls.hidden = !o; tg.textContent = (o ? '\u25be ' : '\u25b8 ') + 'Cases and Restatements (' + n + ')'; tg.setAttribute('aria-expanded', o ? 'true' : 'false'); };
      tg.onclick = flip; tg.onkeydown = function(ev){ if(ev.key === 'Enter' || ev.key === ' ') flip(ev); };
      ls.onclick = function(ev){ ev.stopPropagation(); };
      b.appendChild(tg); b.appendChild(ls); }
    b.onclick = function(){ delete S.bd; S.cur = c.u; save(); paintBoard(); draw(true); };
    b.onkeydown = function(ev){ if(ev.target === b && (ev.key === 'Enter' || ev.key === ' ')){ ev.preventDefault(); b.onclick(); } };
    return b;
  }
  // Luke 2026-12-14: the cases and Restatements he picked in a claim, by element, in an optional drop-down on its All claims card (open state saved as S.bdo).
  // Read from Copy outline's own text for that claim alone, so it lists exactly what the outline lists.
  function boardCases(c){
    var keep = S.claims, t; try{ S.claims = [c]; t = outline().text; } catch(e){ t = ''; } finally { S.claims = keep; }
    var out = [], cur = null, seen = {};
    t.split('\n').forEach(function(l){
      var m = /^   [A-Z]\. (.+?) \u2014 /.exec(l); if(m){ cur = [m[1], []]; seen = {}; out.push(cur); return; }
      var k = l.indexOf('Cases and Restatements: '); if(k < 0 || !cur) return;
      l.slice(k + 24).split('; ').forEach(function(x){ x = x.replace(/ \u2014 .*$/, '').trim(); if(x && !seen[x]){ seen[x] = 1; cur[1].push(x); } }); });
    return out.filter(function(x){ return x[1].length; }); }
  function paintBoard(focus){
    if(!boardEl){ boardEl = el('div'); boardEl.id = 'alto-exam-board'; boardEl.setAttribute('role', 'dialog'); boardEl.setAttribute('aria-label', 'All claims'); document.body.appendChild(boardEl);
      window.addEventListener('keydown', function(e){ if(e.key === 'Escape' && S.bd && boardEl.classList.contains('on')){ e.preventDefault(); e.stopPropagation(); delete S.bd; save(); paintBoard(); try{ var t = tabsEl.querySelector('.ex-allbtn'); if(t) t.focus({preventScroll:true}); }catch(x){} } }, true); }
    var on = !!S.bd && S.claims.length > 0; boardEl.classList.toggle('on', on); if(!on){ boardEl.textContent = ''; return; }
    boardEl.textContent = '';
    var hd = el('div', 'ex-bdh'); hd.appendChild(el('b', '', 'All claims')); hd.appendChild(el('span', '', S.claims.length + (S.claims.length === 1 ? ' claim' : ' claims') + ' \u00b7 click one to open it'));
    var cx = el('button', 'ex-bdx', 'Collapse \u2715'); cx.type = 'button'; cx.setAttribute('aria-label', 'Close All claims'); cx.onclick = function(){ delete S.bd; save(); paintBoard(); }; hd.appendChild(cx); boardEl.appendChild(hd);
    var swb2 = el('button', 'ex-swbar ex-swbar-bd', 'Anything hiding? Glance over the Sweep \u25b8'); swb2.type = 'button';   // the same prompt on the board (Luke 2026-12-14)
    swb2.onclick = function(){ delete S.bd; save(); paintBoard(); SWO = true; if(swpEl){ swpEl._paint(); try{ swpEl.scrollIntoView({block:'nearest'}); }catch(e){} } };
    boardEl.appendChild(swb2);
    var bd = el('div', 'ex-bdb'), row = tabRow(), grid = null, lastE = null, lastP = null, lastT = null, started = false;
    var same = function(c, lv){ return S.claims.filter(function(x){ return (!lv[0] || gpE(x) === gpE(c)) && (!lv[1] || gpP(x) === gpP(c)) && (!lv[2] || gpT(x) === gpT(c)); }).length; };
    var hdr = function(cls, txt, n){ var h = el('div', 'ex-bgh ' + cls); h.appendChild(el('span', '', txt)); h.appendChild(el('i', '', n + (n === 1 ? ' claim' : ' claims'))); h.setAttribute('data-bg', cls); bd.appendChild(h); grid = null; };
    if(!(S.ge || S.gp || S.gt)){ grid = el('div', 'ex-bgrid'); bd.appendChild(grid); }
    row.forEach(function(c){ var d = CL[c.c];
      if(S.ge && (!started || gpE(c) !== lastE)){ lastE = gpE(c); lastP = lastT = null; hdr('l1', (c.ev || '').trim() || 'No event', same(c, [1, 0, 0])); }
      if(S.gp && (!started || gpP(c) !== lastP || lastP === null)){ lastP = gpP(c); lastT = null; hdr(S.ge ? 'l2' : 'l1', (c.p || '').trim() || 'P', same(c, [S.ge, 1, 0])); }
      if(S.gt && (!started || gpT(c) !== lastT || lastT === null)){ lastT = gpT(c); hdr(S.ge || S.gp ? (S.ge && S.gp ? 'l3' : 'l2') : 'l1', (d && d.u) || 'Other', same(c, [S.ge, S.gp, 1])); }
      started = true; if(!grid){ grid = el('div', 'ex-bgrid'); bd.appendChild(grid); } grid.appendChild(boardCard(c)); });
    boardEl.appendChild(bd); if(focus){ try{ cx.focus({preventScroll:true}); }catch(x){} }
  }
  function drawTabs(){
    tabsEl.textContent = ''; var dragU = null;
    // group the tabs by plaintiff and/or by type of claim (its unit heading) (Luke 2026-12-13: "all the claims for 1 plaintiff together", "group by type of claim and also by plaintiff",
    // "You should be able to use both at the same time"): a view only; groups in the order they first appear, his own order kept inside each; a claim naming two plaintiffs
    // is its own group; both on = plaintiff, then type inside it; saved as S.gp / S.gt
    var row = S.claims, tg = [];
    if(S.claims.length > 1) [['ge', 'Event', 'event'], ['gp', 'Plaintiff', 'plaintiff'], ['gt', 'Type', 'type of claim']].forEach(function(q){ var on = !!S[q[0]], b = el('button', 'ex-gp' + (on ? ' on' : ''), q[1]);
      b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('data-gp', q[0]); b.title = on ? 'Grouped by ' + q[2] + ' \u00b7 click to stop' : 'Group the claims by ' + q[2];
      b.onclick = function(){ if(S[q[0]]) delete S[q[0]]; else S[q[0]] = 1; save(); draw(false); var t = tabsEl.querySelector('[data-gp="' + q[0] + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(x){} }; tg.push(b); });
    // event outermost, then plaintiff, then type; claims with no event come last, under "No event"
    if(S.ge || S.gp || S.gt){ var es = [], ps = [], ts = []; S.claims.forEach(function(c){ if(es.indexOf(gpE(c)) < 0) es.push(gpE(c)); if(ps.indexOf(gpP(c)) < 0) ps.push(gpP(c)); if(ts.indexOf(gpT(c)) < 0) ts.push(gpT(c)); });
      var ei0 = function(c){ var k = gpE(c); return k ? es.indexOf(k) : es.length; };
      var rk = function(c){ return [S.ge ? ei0(c) : 0, S.gp ? ps.indexOf(gpP(c)) : 0, S.gt ? ts.indexOf(gpT(c)) : 0, S.claims.indexOf(c)]; };
      row = S.claims.slice().sort(function(a, b){ var x = rk(a), y = rk(b); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2] || x[3] - y[3]; }); }
    var lastE = null, lastP = null, lastT = null;
    row.forEach(function(c){ var d = CL[c.c], b = el('button', 'ex-tab', tabLab(c));
      if(S.ge && gpE(c) !== lastE){ lastE = gpE(c); lastP = lastT = null; tabsEl.appendChild(el('span', 'ex-tgp ex-tge', (c.ev || '').trim() || 'No event')); }
      if(S.gp && gpP(c) !== lastP){ lastP = gpP(c); lastT = null; tabsEl.appendChild(el('span', 'ex-tgp', (c.p || '').trim() || 'P')); }
      if(S.gt && gpT(c) !== lastT){ lastT = gpT(c); tabsEl.appendChild(el('span', 'ex-tgp ex-tgt', (d && d.u) || 'Other')); }
      b.type = 'button'; b.setAttribute('role', 'tab'); migrate(c); b.insertBefore(bubble(c), b.firstChild); b.setAttribute('aria-label', label(c));
      if(b.firstChild.classList.contains('ok')){ var vd = verdict(c); b.firstChild.classList.add(vd.indexOf(PRO + ':') === 0 ? 'vl' : vd.indexOf(CON + ':') === 0 ? 'vn' : /^Jury/.test(vd) ? 'vj' : 'vl'); }
      b.setAttribute('aria-selected', c.u === S.cur ? 'true' : 'false'); if(d && d.c) b.style.setProperty('--exc', d.c);
      b.title = label(c) + ' \u2014 drag, or \u2325\u21e7\u2190 / \u2192, to reorder claims';
      b.onclick = function(){ S.cur = c.u; save(); draw(true); };
      b.onkeydown = function(e){ if(e.altKey && e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ e.preventDefault(); e.stopPropagation(); S.cur = c.u; moveClaim(c, e.key === 'ArrowLeft' ? -1 : 1); } };
      b.draggable = true;
      b.addEventListener('dragstart', function(e){ dragU = c.u; e.dataTransfer.effectAllowed = 'move'; try{ e.dataTransfer.setData('text/plain', label(c)); }catch(x){} b.classList.add('ex-dragging'); });
      b.addEventListener('dragend', function(){ b.classList.remove('ex-dragging'); });
      b.addEventListener('dragover', function(e){ if(dragU && dragU !== c.u){ e.preventDefault(); b.classList.add('ex-over'); } });
      b.addEventListener('dragleave', function(){ b.classList.remove('ex-over'); });
      b.addEventListener('drop', function(e){ e.preventDefault(); b.classList.remove('ex-over'); var from = S.claims.filter(function(x){ return x.u === dragU; })[0];
        if(from && from !== c){ var to = S.claims.indexOf(c); S.claims.splice(S.claims.indexOf(from), 1); S.claims.splice(to, 0, from); save(); draw(false); } dragU = null; });
      tabsEl.appendChild(b); });
    // pinned at the right so they never scroll away (recs 2b step A): + New claim, and one small Group control (Event \u00b7 Plaintiff \u00b7 Type)
    var pin = el('div', 'ex-tpin'), n = el('button', 'ex-tab ex-new', '+'); n.type = 'button'; n.setAttribute('aria-selected', S.cur ? 'false' : 'true'); n.title = 'New claim'; n.setAttribute('aria-label', 'New claim');
    n.onclick = function(){ S.cur = null; save(); draw(true); }; pin.appendChild(n);
    if(S.claims.length){ var ab = el('button', 'ex-gp ex-allbtn', 'All claims'); ab.type = 'button'; ab.title = 'See every claim at once: who, what for, and each element\u2019s outcome, grouped'; ab.setAttribute('aria-haspopup', 'dialog');
      ab.onclick = function(){ S.bd = 1; save(); paintBoard(true); }; pin.appendChild(ab); }
    if(tg.length){ var gw = el('span', 'ex-tgrp'); gw.setAttribute('role', 'group'); gw.setAttribute('aria-label', 'Group the claims'); gw.appendChild(el('span', 'ex-grl', 'Group')); tg.forEach(function(b){ gw.appendChild(b); }); pin.appendChild(gw); }
    tabsEl.appendChild(pin);
    var a = tabsEl.querySelector('[aria-selected=true]'); if(a && a.scrollIntoView) try{ tabsEl.scrollLeft = a.offsetLeft - 16; }catch(e){}
  }
  // considerations within an element: mains move among themselves (each keeps its other side right after it)
  function moveCons(c, b, d){
    if(b.of) b = bById(c, b.of); if(!b) return;
    var mains = c.br.filter(function(x){ return x.s === b.s && !x.of; }), i = mains.indexOf(b), j = i + d; if(i < 0 || j < 0 || j >= mains.length) return;
    var other = mains[j], ia = c.br.indexOf(b), ib = c.br.indexOf(other); c.br[ia] = other; c.br[ib] = b; save(); draw(false);
    var t = body.querySelector('.ex-cons[data-b="' + b.id + '"] .ex-grip'); if(t) t.focus();
  }
  // ── the chain (Luke 2026-12-03: "i don't really understand what i'm looking at"): numbered steps, each a Q and an A, then one outcome banner ──
  var CHG = {};
  function isQ(t){ return /\?\s*(\([^)]*\))?\s*$/.test(t || ''); }
  function passEdge(e){ return /^(then|weigh,? then)$/i.test((e || '').trim()); }
  // what a pick says: the question it answers, the answer in a word or the branch's own name, the edge's rule text as a reason
  function stepInfo(c, p, si){
    if(p.k === 'j'){ var jq = tnode(p.key, p.n); return {q:jq ? jq.t : '', a:'Jury question · ' + (p.ln ? leanTxt(p.ln) : 'no lean'), side:'j', key:p.key, qid:p.n}; }
    if(p.k === 'c'){ var k = card(p.id), ctx = ''; ((stages(c)[si] || {s:{}}).s.cd || []).forEach(function(x){ if(x[0] === p.id) ctx = x[1]; });
      return {q:ctx ? 'From your outline: ' + ctx : 'From your outline', a:k ? k.title : p.id, side:cardSide(k), card:k}; }
    if(p.k === 's') return {q:'', a:'Not at issue', side:'s'};
    var tn = tnode(p.key, p.n), par = tn && tn.p ? tnode(p.key, tn.p) : null; if(!tn) return {q:'', a:'', side:''};
    var leaf = !kidsOf(p.key, tn.i).length, e = tn.e || '', a, why = '';
    if(par && passEdge(e)) return {pass:1, q:par.t, qq:isQ(par.t), key:p.key, qid:par.i};
    if(p.k === 'q' && (!par || p.open)) return {pass:1, q:tn.t, qq:false, open:1};
    if(isQ(tn.t)) a = e || tn.t;
    else if(leaf && /^(yes|no)\b/i.test(e)) a = e;
    else { a = tn.t; why = e; }
    return {q:par ? par.t : '', a:a, why:why, side:leaf ? nodeSide(tn) : '', key:p.key, qid:par ? par.i : null, tn:tn, leaf:leaf};
  }
  function noteEl(p, lab){   // a step's note: a quiet "✎ note" line until written; a written note shows in full
    var f = el('textarea', 'ex-note' + (p.f ? ' has' : '')); f.rows = 1; f.placeholder = '✎ note'; f.value = p.f || ''; f.setAttribute('aria-label', lab || 'Note on this step');
    function grow(){ f.style.height = 'auto'; f.style.height = Math.max(f.scrollHeight + 2, 26) + 'px'; }
    f.oninput = function(){ p.f = f.value; f.classList.toggle('has', !!f.value); save(); grow(); };
    f.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); home(); } };
    setTimeout(grow, 0); return f;
  }
  function stepEl(c, p, si, b, i, R, num, info){
    var row = el('div', 'ex-row ex-step'), sn = el('span', 'ex-sn', String(num)), n = el('div', 'ex-node'), pk = c.u + '|' + b.id + '|' + i, ri = R ? R['p|' + pk] : null, rep = ri && ri.rep;
    row.appendChild(sn);
    if(info.q){ var q = el('div', 'ex-q'); q.appendChild(el('b', 'ex-ql', 'Q')); q.appendChild(el('span', 'ex-qt', info.q)); n.appendChild(q); }
    var a = el('div', 'ex-a'); a.appendChild(el('b', 'ex-ql', 'A'));
    var pill = el('span', 'ex-t ex-pill' + (info.side ? ' ' + info.side : '')); pill.appendChild(el('span', 'ex-tick', '✓')); pill.appendChild(document.createTextNode(info.a)); a.appendChild(pill);
    if(info.why) a.appendChild(el('span', 'ex-why', info.why));
    if(p.w) a.appendChild(el('span', 'ex-way', 'added on the way'));
    var live = i >= (b.k0 || 0);
    if(info.qid != null && info.key && live){ var ch = el('button', 'ex-chg', CHG[pk] ? 'done' : 'change'); ch.type = 'button'; ch.setAttribute('aria-expanded', CHG[pk] ? 'true' : 'false');
      ch.title = 'See every answer to this question and pick another (what came after it closes; Undo brings it back)';
      ch.onclick = function(){ if(CHG[pk]) delete CHG[pk]; else CHG[pk] = 1; var y = body.scrollTop; draw(false); body.scrollTop = y; }; a.appendChild(ch); }
    n.appendChild(a);
    if(CHG[pk] && info.qid != null) n.appendChild(boxRow(c, b, i, info.key, info.qid, p));
    if(p.k === 'c' && info.card && info.card.desc && !rep) n.appendChild(el('div', 'ex-x2', info.card.desc));
    if(p.k !== 's'){ var r = chipsEl(pickChips(c, p, si, false), R, pk, p); if(r){ var au = el('div', 'ex-auth'); au.appendChild(el('span', 'ex-al', 'Authorities: ')); au.appendChild(r); n.appendChild(au); } }
    if(rep){ var sa = el('button', 'ex-see', 'explained above · ' + rep.where); sa.type = 'button'; sa.title = 'Explained the first time it came up; jump there';
      sa.onclick = function(){ jump(rep); }; n.appendChild(sa); n.classList.add('ex-repn'); }
    n.setAttribute('data-pk', pk);
    if(info.side) n.classList.add(info.side === 's' ? 'q' : info.side); if(p.k === 'q') n.classList.add('q'); if(p.k === 'j') n.classList.add('jy');
    n.appendChild(noteEl(p)); row.appendChild(n);
    return row;
  }
  // a run of steps the tree only passes through ("Then", "Weigh, then"): after a named branch it folds away; factors to weigh become one hollow step
  function viaEl(num, qq){ var row = el('div', 'ex-row ex-step via'), n = el('div', 'ex-node q'); row.appendChild(el('span', 'ex-sn', String(num)));
    var q = el('div', 'ex-q'); q.appendChild(el('b', 'ex-ql', 'Q')); var qt = el('span', 'ex-qt'); q.appendChild(qt); n.appendChild(q);
    var a = el('div', 'ex-a'); a.appendChild(el('b', 'ex-ql', 'A')); a.appendChild(el('span', 'ex-why', qq ? 'Factors to weigh: no single answer. Noted, go on.' : 'Then, on to the next question')); n.appendChild(a); row.appendChild(n);
    return {row:row, n:n, qt:qt, qs:[]}; }
  // the other side, said plainly: whose reply, to which step of which consideration
  function replyLab(c, b){ var m = bById(c, b.of), r = m && bres(m), n = m ? chainCount(c, m) : 0;
    var who = sideLab(c, b) ? (pickSide(r) === 'n' ? 'P' : 'D') : (pickSide(r) === 'n' ? 'P' : 'D');
    return who + '\u2019s reply' + (n ? ' to step ' + n : '') + (r ? ' (' + resTitle(r) + ')' : ''); }
  function chainCount(c, b){ var n = 0, via = false; b.picks.forEach(function(p){ var info = stepInfo(c, p, b.s); if(info.pass){ if(!info.qq && !p.f) return; if(!via || p.f || !info.qq) n++; via = info.qq; return; } via = false; n++; }); return n; }
  function legendEl(){ var g = el('div', 'ex-legend');
    [['', 'Q question \u00b7 A your answer'], ['l', 'helps P'], ['n', 'helps D'], ['j', 'jury question']].forEach(function(x){ var s = el('span', ''); s.appendChild(el('i', 'ex-lg ' + x[0])); s.appendChild(document.createTextNode(x[1])); g.appendChild(s); });
    return g; }
  function chainEl(c, b, si, R, host){
    var num = 0, via = null;
    b.picks.forEach(function(p, i){
      var info = stepInfo(c, p, si);
      if(info.pass){
        if(!info.qq && !p.f) return;                       // a question opened, or "→ Then" after a named branch: the next step asks it                       // "Express consent → Then": nothing was answered here
        if(!via || p.f || !info.qq){ via = viaEl(++num, info.qq); host.appendChild(via.row); via.n.setAttribute('data-pk', c.u + '|' + b.id + '|' + i); via.n.appendChild(noteEl(p)); }
        via.qs.push(info.q); via.qt.textContent = via.qs.join(' · '); if(!info.qq) via = null; return;
      }
      via = null; host.appendChild(stepEl(c, p, si, b, i, R, ++num, info));
    });
    var o = bres(b);
    if(o){ var info = stepInfo(c, o, si), sd = o.k === 'j' ? 'j' : o.k === 's' ? 's' : pickSide(o), oth = !!b.of;
      var bn = el('div', 'ex-out ' + (sd || 'gap') + (oth ? ' oth' : ''));
      var who = oth ? (sideLab(c, b) ? sideLab(c, b).replace(/ (questions|replies)$/, '') : (sd === 'n' ? 'D’s' : sd === 'l' ? 'P’s' : 'This side’s')) : '';
      bn.appendChild(el('div', 'ex-ok', (oth ? who + ' outcome' : 'Outcome') + ' · ' + (o.k === 'j' ? 'left to the jury at step ' : 'reached at step ') + num));
      bn.appendChild(el('div', 'ex-ot2', o.k === 'j' ? 'Jury question, ' + (o.ln ? leanTxt(o.ln) : 'no lean') : resTitle(o)));
      var tn = o.k === 't' ? tnode(o.key, o.n) : null, sub = sd === 'l' ? 'Helps P' : sd === 'n' ? 'Helps D' : o.k === 'j' ? 'A question of fact: the steps after it are not reached' : o.k === 's' ? '' : 'Your tree gives this answer no side';
      if(tn && tn.x) sub += (sub ? ' · ' : '') + tn.x;
      if(sub) bn.appendChild(el('div', 'ex-os2', sub));
      host.appendChild(bn); }
    return num;
  }
  // ⌥A another consideration for the element you just worked on, ⌥O argue the other side of it, ⌥↑ / ⌥↓ move between considerations
  function home(){ var t = box.querySelector('.ex-search') || box.querySelector('.ex-done'); if(t) try{ t.focus({preventScroll:true}); }catch(x){ t.focus(); } }
  function keys(e, c){
    if(e.altKey && !e.shiftKey && e.code === 'KeyN'){ S.cur = null; save(); sel = -1; draw(true); return true; }
    if(!c || !e.altKey) return false;
    var dg = /^Digit([1-9])$/.exec(e.code || '');
    if(dg && !e.shiftKey){ goStage(c, +dg[1] - 1); return true; }
    if(!e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ var aa = active(c), n0 = stages(c).length; goStage(c, ((aa ? aa.s : 0) + (e.key === 'ArrowLeft' ? -1 : 1) + n0) % n0); return true; }
    if(e.code === 'KeyA'){ var b = latest(c), a = active(c); addCons(c, b ? b.s : a ? a.s : 0); return true; }
    if(e.code === 'KeyO'){ var m = latest(c); if(m && m.of) m = bById(c, m.of);
      if(m && bdone(m) && !m.gp && pickSide(bres(m)) && !c.br.some(function(x){ return x.of === m.id; })) argue(c, m); else toast('Nothing to argue the other way yet'); return true; }
    if(e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ moveClaim(c, e.key === 'ArrowLeft' ? -1 : 1); return true; }
    if(e.shiftKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown')){
      var host = e.target.closest ? e.target.closest('.ex-cons[data-b]') : null, bb = host ? bById(c, +host.getAttribute('data-b')) : latest(c);
      if(bb) moveCons(c, bb, e.key === 'ArrowUp' ? -1 : 1); return true;
    }
    if(e.key === 'ArrowUp' || e.key === 'ArrowDown'){
      var all = [].slice.call(body.querySelectorAll('.ex-cons')), at = e.target.closest ? e.target.closest('.ex-cons') : null, i = all.indexOf(at);
      var j = i < 0 ? (e.key === 'ArrowUp' ? all.length - 1 : 0) : i + (e.key === 'ArrowUp' ? -1 : 1);
      var t = all[Math.max(0, Math.min(all.length - 1, j))]; if(t){ var f = t.querySelector('.ex-search') || t.querySelector('.ex-note'); if(f){ f.focus({preventScroll:true}); t.scrollIntoView({block:'nearest'}); } }
      return true;
    }
    return false;
  }
  var GOPEN = {};
  function guideOf(o){ var p = o && o.p; if(!p || (p.k !== 't' && p.k !== 'q')) return null; var n = tnode(p.key, p.n);
    return n && ((n.gd && n.gd.length) || n.x) ? {k:p.key + '|' + p.n, n:n} : null; }
  function guideEl(n){
    var g = el('div', 'ex-guide'); g.onclick = function(e){ e.stopPropagation(); }; g.onmousedown = function(e){ e.stopPropagation(); };
    if(n.gd && n.gd.length){ g.appendChild(el('div', 'ex-gh', 'Guiding questions')); var ol = el('ol', 'ex-gq');
      n.gd.forEach(function(x){ var li = el('li', '', x[0]); var r = x[1] && x[1].length && chipsEl(x[1]); if(r) li.appendChild(r); ol.appendChild(li); }); g.appendChild(ol); }
    if(n.x) g.appendChild(el('div', 'ex-gx', n.x));
    return g;
  }
  function drawPicker(c, host, keep, mode){
    var wrap = el('div', 'ex-pick'), inp = el('input', 'ex-search'), ul = el('ul', 'ex-opts');
    var S1 = mode === 'el' && active(c) ? stages(c)[active(c).s] : null, more = S1 && c.br.some(function(b){ return b.s === active(c).s && b.gp; });
    inp.type = 'search'; inp.placeholder = S1 ? (more ? 'Something else applies to ' : 'What applies to ') + S1.s.t + '? Type it…' : c ? 'Search this step’s options…' : 'Which claim? Search…'; inp.setAttribute('aria-label', inp.placeholder);
    inp.setAttribute('autocomplete', 'off'); inp.setAttribute('autocorrect', 'off'); inp.setAttribute('spellcheck', 'false');
    if(keep) inp.value = keep;
    // only the keys that work at this step (the Theory step's Esc goes on to the elements; it never undoes)
    var hint = el('div', 'ex-hint'); hint.innerHTML = mode === 'th'
      ? '<span><b>↑↓</b> choose</span><span><b>Enter</b> add a theory</span><span><b>Esc</b> go to the elements</span><span><b>⌥1–9</b> open an element</span>'
      : mode === 'el' ? '<span><b>↓</b> full list</span><span><b>Enter</b> add it</span><span><b>Esc</b> undo a step</span><span><b>⌘⇧Z</b> redo</span><span><b>⌥N</b> new claim</span>'
      : '<span><b>↑↓</b> choose</span><span><b>Enter</b> add</span><span><b>Esc</b> ' + (c ? 'undo a step' : 'clear') + '</span>'
      + (c ? '<span><b>⌘⇧Z</b> redo</span><span><b>⌥A</b> another consideration</span><span><b>⌥O</b> other side</span>' : '') + '<span><b>⌥N</b> new claim</span>';
    var eh = mode === 'el' ? el('div', 'ex-ehint', 'Type what you think applies: every question on that branch comes with it.') : null;
    wrap.appendChild(inp); if(!mobile()) wrap.appendChild(hint); if(eh) wrap.appendChild(eh); wrap.appendChild(ul); host.appendChild(wrap);
    // the Theory step lists nothing until the student types (or presses ↓ in the empty box): Luke 2026-12-03
    var listOn = false;
    function hidden(){ return (mode === 'th' || mode === 'el') && !inp.value.trim() && !listOn; }
    function fill(){
      if(eh) eh.hidden = !hidden();
      if(hidden()){ opts = []; sel = -1; ul.textContent = ''; return; }
      if(mode === 'el'){ fillEl(); return; }
      var q = inp.value.trim(), all = mode === 'th' ? theoryOptions(c, q) : c ? options(c, q) : X.claims.map(function(d){ return {g:d.u, lab:d.t, sub:d.st.map(function(s){ return s.t; }).join(' · '), side:'', q:[], txt:'', claim:d.id}; });
      all.forEach(function(o, i){ o._r = rank(o, q); o._i = i; });
      opts = all.filter(function(o){ return o._r >= 0; });
      if(q){   // best matches first, but each group stays together under one heading
        var best = {}; opts.forEach(function(o){ var k = o.g || ''; best[k] = Math.min(best[k] == null ? 99 : best[k], o._r); });
        opts.sort(function(x, y){ var gx = x.g || '', gy = y.g || ''; return (gx === gy ? 0 : (best[gx] - best[gy]) || (gx < gy ? -1 : 1)) || x._r - y._r || x._i - y._i; });
        opts.forEach(function(o){ if(o.skip) o._z = 1; }); opts.sort(function(x, y){ return (x._z || 0) - (y._z || 0); });
      }
      // at a stage nothing is highlighted until ↑↓ (Enter never takes a branch by default); a search down to one match is the only exception
      sel = c ? (q && opts.length === 1 ? 0 : Math.min(sel, opts.length - 1)) : Math.min(Math.max(sel, 0), Math.max(0, opts.length - 1));
      ul.textContent = ''; var g = null;
      if(!opts.length) ul.appendChild(el('li', 'ex-none', inp.value ? 'Nothing at this step matches. Esc clears.' : 'Your outline has nothing more for this step. Esc drops it.'));
      else if(c && !inp.value && opts.length === 1 && opts[0].skip) ul.appendChild(el('li', 'ex-none', 'Your outline has no options for this step. Note the facts and move on.'));
      opts.forEach(function(o, i){
        if(o.g !== g && o.g){ g = o.g; ul.appendChild(el('li', 'ex-g', g)); } else if(!o.g && g !== ''){ g = ''; }
        var li = el('li', 'ex-o' + (o.side ? ' ' + o.side : '') + (o.bx ? ' bx' : '') + (o.jy ? ' jy' + (JOPEN[o.jy] ? ' jo' : '') : '') + (o.lean ? ' lean ln-' + o.lean : '') + (i === sel ? ' on' : '')); li.setAttribute('role', 'option');
        var gk = guideOf(o), ot = el('div', 'ex-ot', o.lab);
        if(o.bx || o.lean){ var ah = el('span', 'ex-ah'); ah.appendChild(el('span', o.lean ? 'ex-lnb' : 'ex-bx')); if(o.ans) ah.appendChild(el('b', 'ex-ans', o.ans)); li.appendChild(ah); }   // the box, the answer it gives, then where it leads
        if(gk){ var open = !!GOPEN[gk.k], gb = el('button', 'ex-gt', open ? '\u25be' : '\u25b8'); gb.type = 'button'; gb.tabIndex = -1;
          gb.setAttribute('aria-expanded', open ? 'true' : 'false'); gb.setAttribute('aria-label', (open ? 'Hide' : 'Show') + ' guiding questions');
          gb.title = 'Guiding questions (\u2192 / Space to open, \u2190 to close)';
          gb.onmousedown = function(e){ e.preventDefault(); }; gb.onclick = function(e){ e.stopPropagation(); sel = i; guideToggle(gk.k); };
          ot.insertBefore(gb, ot.firstChild); li.classList.add('has-g'); }
        li.appendChild(ot); if(o.sub) li.appendChild(el('div', 'ex-os', o.sub));
        var r = o.q.length && chipsEl(o.q.slice(0, 6)); if(r){ r.querySelectorAll('[onclick]').forEach(function(x){ x.removeAttribute('onclick'); }); li.appendChild(r); }
        if(gk && GOPEN[gk.k]) li.appendChild(guideEl(gk.n));
        li.onmousedown = function(e){ e.preventDefault(); };
        li.onclick = function(){ sel = i; choose(); };
        ul.appendChild(li);
      });
    }
    // element search: one line per finding (its name, where it is from, how many questions it brings)
    function fillEl(){
      var a0 = active(c), q = inp.value.trim(); opts = a0 ? findings(c, a0.s, q) : [];
      sel = q && opts.length === 1 ? 0 : Math.min(sel, opts.length - 1);
      ul.textContent = '';
      if(!opts.length) ul.appendChild(el('li', 'ex-none', q ? 'Nothing in this element matches. Esc clears.' : 'Your outline has nothing for this element. Esc drops it.'));
      opts.forEach(function(o, i){
        var li = el('li', 'ex-o ex-f' + (o.side ? ' ' + o.side : '') + (o.walk ? ' ex-walk' : '') + (i === sel ? ' on' : '')); li.setAttribute('role', 'option');
        li.appendChild(el('span', 'ex-ot ex-fn', o.lab)); if(o.sub) li.appendChild(el('span', 'ex-fc', o.sub));
        var k = o.fd && !o.fd.mc ? o.nq + ' question' + (o.nq === 1 ? '' : 's') : o.badge || ''; if(k) li.appendChild(el('span', 'ex-fk', k));
        li.onmousedown = function(e){ e.preventDefault(); }; li.onclick = function(){ sel = i; choose(); }; ul.appendChild(li); });
    }
    // an option's guiding questions, then its own text (the "Like X: why" analogies), opened in place; opening never picks it
    function guideToggle(k, to){ var was = !!GOPEN[k], now = to == null ? !was : !!to; if(now === was) return;
      if(now) GOPEN[k] = 1; else delete GOPEN[k]; var y = ul.scrollTop; fill(); ul.scrollTop = y; mark(); }
    function mark(){ var on = ul.querySelectorAll('.ex-o'); for(var i = 0; i < on.length; i++) on[i].classList.toggle('on', i === sel);
      var s = on[sel]; if(s){ var a = s.offsetTop - ul.offsetTop, b = a + s.offsetHeight; if(a < ul.scrollTop) ul.scrollTop = a - 24; else if(b > ul.scrollTop + ul.clientHeight) ul.scrollTop = b - ul.clientHeight; } }
    function choose(){
      var o = opts[sel];
      if(!o && mode === 'th' && !inp.value.trim() && (c.th || []).length){ toElements(c); return; }   // a theory is in: Enter on an empty search goes on
      if(!o){ toast(hidden() ? 'Type to search ' + (mode === 'el' ? 'what applies' : 'the theories') + ', or ↓ for the full list' : opts.length ? '↑↓ to choose, then Enter' : 'Nothing matches here: Esc clears the search'); return; }
      if(o.claim){ var u = 'c' + Date.now().toString(36); S.claims.push({u:u, c:o.claim, p:NP.p || '', d:NP.d || '', n:0, cur:null, br:[], th:[], thd:false}); NP = {}; S.cur = u; save(); sel = -1; draw(true); return; }
      if(o.th){ addTheory(c, o); return; }
      if(o.fd){ addGroup(c, o); return; }
      if(o.walk){ startWalk(c, o); return; }
      if(o.nt){ openNotes(o.nt); return; }
      if(o.jy){ var jo = !JOPEN[o.jy]; if(jo) JOPEN[o.jy] = 1; else delete JOPEN[o.jy]; var y = ul.scrollTop; fill(); ul.scrollTop = y; if(jo){ sel = Math.min(sel + 1, opts.length - 1); } mark(); return; }   // the lean picker, in place
      var a = active(c); if(!a) return;
      var b = a.b; if(!b){ b = {id:++c.n, s:a.s, picks:[]}; c.br.push(b); }
      (o.p.via || []).forEach(function(id){ b.picks.push({k:'q', key:o.p.key, n:id, f:restore(c, b, {k:'q', key:o.p.key, n:id}), t:++c.n, w:1}); });   // the questions on the way (marked: he did not answer them one by one)
      var p = {}; for(var k in o.p) if(k !== 'via') p[k] = o.p[k]; p.f = restore(c, b, p); p.t = ++c.n;
      if(b.cq && !b.picks.length && p.k === 'q') p.open = 1;   // D's question opened: it is the next step's Q
      b.picks.push(p); c.cur = p.k === 'q' ? b.id : null; if(p.k !== 'q' && c.at === b.s) c.at = null; REDO[c.u] = []; save(); sel = -1; draw(true);
    }
    inp.oninput = function(){ if(!inp.value.trim()) listOn = false; sel = c ? -1 : 0; fill(); };
    inp.onkeydown = function(e){
      if(keys(e, c)){ e.preventDefault(); return; }
      if(c && (e.metaKey || e.ctrlKey) && ((e.shiftKey && e.code === 'KeyZ') || e.code === 'KeyY') && !inp.value){ e.preventDefault(); redo(c); return; }
      var gs = mode !== 'el' && sel >= 0 && opts[sel] ? guideOf(opts[sel]) : null;
      if(gs && ((e.key === 'ArrowRight' && inp.selectionStart === inp.value.length) || (e.key === ' ' && !inp.value))){ e.preventDefault(); guideToggle(gs.k, e.key === ' ' ? null : true); return; }
      if(gs && e.key === 'ArrowLeft' && GOPEN[gs.k]){ e.preventDefault(); guideToggle(gs.k, false); return; }
      if(e.key === 'ArrowDown'){ e.preventDefault(); if(hidden()){ listOn = true; fill(); } if(sel < opts.length - 1){ sel++; mark(); } }
      else if(e.key === 'ArrowUp'){ e.preventDefault(); if(sel > 0){ sel--; mark(); } else if(sel < 0 && opts.length){ sel = -1; mark(); } }
      else if(e.key === 'Enter'){ e.preventDefault(); choose(); }
      else if(e.key === 'Escape'){
        e.preventDefault(); e.stopPropagation();
        if(inp.value){ inp.value = ''; sel = c ? -1 : 0; fill(); }
        else if(mode === 'th'){ c.thd = true; save(); sel = -1; draw(true); }
        else if(c && c.br.length){ undo(c); }
        else if(e.key === 'Escape' && !c && S.claims.length){ S.cur = S.claims[S.claims.length - 1].u; save(); draw(true); }
      }
    };
    fill();
    return inp;
  }
  function draw(focus){
    if(!box) return;
    if(BR.page){ var now = cur(); if(!now || now.c !== BR.page.cc) brLeave(true); }
    drawTabs(); if(swpEl) swpEl._paint(); paintBoard(); body.textContent = '';
    var c = cur(), inp = null;
    if(!c){
      var h = el('div', 'ex-empty', S.claims.length ? 'Add another claim you spot in the hypo.' : 'Spot a claim in the hypo, then pick it here. Each claim gets its own tree; you can add as many as you find, and none is lost.');
      body.appendChild(h);
      var nh = el('div', 'ex-claim'), np = el('input'), nd = el('input');
      np.placeholder = 'Plaintiff'; nd.placeholder = 'Defendant'; np.value = NP.p || ''; nd.value = NP.d || ''; np.setAttribute('aria-label', 'Plaintiff'); nd.setAttribute('aria-label', 'Defendant');
      np.oninput = function(){ NP.p = np.value; }; nd.oninput = function(){ NP.d = nd.value; };
      np.onkeydown = nd.onkeydown = function(e){ if(e.key === 'Enter'){ e.preventDefault(); var t = body.querySelector('.ex-search'); if(t) t.focus(); } };
      nh.appendChild(pdField(np, 'Plaintiff')); nh.appendChild(el('span', 'ex-v', 'v.')); nh.appendChild(pdField(nd, 'Defendant')); body.appendChild(nh); sugg(np, ['p', 'd'], null, nh); sugg(nd, ['p', 'd'], null, nh);
      inp = drawPicker(null, body);
    } else {
      var d = CL[c.c], st = stages(c), a = active(c), R = reuse();
      if(d.c) box.style.setProperty('--exc', d.c);
      // Luke 2026-12-14: a slim, always-there prompt at the top of every claim to glance over the Sweep (no count, nothing to answer); one click opens it
      var swb = el('button', 'ex-swbar', 'Anything hiding? Glance over the Sweep \u25b8'); swb.type = 'button';
      swb.onclick = function(){ SWO = true; if(swpEl){ swpEl._paint(); try{ swpEl.scrollIntoView({block:'nearest'}); var f = swpEl.querySelector('.ex-swl'); if(f) f.scrollTop = 0; }catch(e){} } };
      body.appendChild(swb);
      var hd = el('div', 'ex-claim'), pi = el('input'), di = el('input');
      pi.value = c.p || ''; di.value = c.d || ''; pi.placeholder = 'Plaintiff'; di.placeholder = 'Defendant'; pi.setAttribute('aria-label', 'Plaintiff'); di.setAttribute('aria-label', 'Defendant');
      pi.oninput = function(){ c.p = pi.value; save(); drawTabs(); }; di.oninput = function(){ c.d = di.value; save(); drawTabs(); };
      pi.onkeydown = di.onkeydown = function(e){ if(e.key === 'Enter'){ e.preventDefault(); home(); } };
      hd.appendChild(pdField(pi, 'Plaintiff')); hd.appendChild(el('span', 'ex-v', 'v.')); hd.appendChild(pdField(di, 'Defendant')); hd.appendChild(el('span', 'ex-ct', ': ' + d.t));
      sugg(pi, ['p', 'd'], c, hd); sugg(di, ['p', 'd'], c, hd);
      var fi = el('input', 'ex-for'); fi.type = 'text'; fi.setAttribute('autocomplete', 'off'); fi.value = c.fo || ''; fi.placeholder = 'what this claim is about \u2014 e.g. the bike'; fi.setAttribute('aria-label', 'What this claim is for');
      fi.oninput = function(){ c.fo = fi.value; save(); drawTabs(); }; fi.onkeydown = function(e){ if(e.key === 'Enter'){ e.preventDefault(); home(); } };
      var fw = el('label', 'ex-fw'); fw.appendChild(el('span', 'ex-fl', 'for')); fw.appendChild(fi); hd.appendChild(fw); sugg(fi, ['fo'], c, fw);
      // the event in the hypo that gave rise to it (Luke 2026-12-13: "one event that produces a whole number of claims"): saved as c.ev; groups the tabs By event
      var ei = el('input', 'ex-ev');
      ei.type = 'text'; ei.setAttribute('autocomplete', 'off'); ei.value = c.ev || ''; ei.placeholder = 'the event in the hypo \u2014 e.g. the capsizing'; ei.setAttribute('aria-label', 'Event');
      ei.oninput = function(){ if(ei.value.trim()) c.ev = ei.value; else delete c.ev; save(); drawTabs(); }; ei.onkeydown = function(e){ if(e.key === 'Enter'){ e.preventDefault(); home(); } };
      var ew = el('label', 'ex-fw'); ew.appendChild(el('span', 'ex-fl', 'event')); ew.appendChild(ei); sugg(ei, ['ev'], c, ew); hd.appendChild(ew);
      // Delete claim: a real button (bin + words); the first click asks, Cancel or a second click deletes, and Undo brings it back
      var del = el('button', 'ex-del'); del.type = 'button'; del.innerHTML = BIN + '<span>Delete claim</span>'; del.title = 'Delete this claim and its tree (you can undo)';
      var no = el('button', 'ex-del-no', 'Cancel'); no.type = 'button'; no.onclick = function(){ del.classList.remove('sure'); del.lastChild.textContent = 'Delete claim'; no.remove(); };
      del.onclick = function(){ if(!del.classList.contains('sure')){ del.classList.add('sure'); del.lastChild.textContent = 'Delete this claim?'; del.parentNode.insertBefore(no, del.nextSibling); try{ no.focus({preventScroll:true}); }catch(e){} return; }
        TRASH = {c:c, i:S.claims.indexOf(c)}; S.claims = S.claims.filter(function(x){ return x !== c; }); S.cur = S.claims.length ? S.claims[S.claims.length - 1].u : null; save(); draw(true);
        toast('Deleted ' + label(c), 'Undo', function(){ if(!TRASH) return; S.claims.splice(Math.min(TRASH.i, S.claims.length), 0, TRASH.c); S.cur = TRASH.c.u; TRASH = null; save(); draw(true); }); };
      if(S.claims.length > 1){ var mv = el('span', 'ex-mv');   // a phone: no keys to reorder with, so buttons
        [['\u2190', -1, 'Move this claim left'], ['\u2192', 1, 'Move this claim right']].forEach(function(x){ var bt = el('button', 'ex-mvb', x[0]); bt.type = 'button'; bt.setAttribute('aria-label', x[2]); bt.onclick = function(){ moveClaim(c, x[1]); }; mv.appendChild(bt); });
        hd.appendChild(mv); }
      var dw = el('span', 'ex-dupw'), dup = el('button', 'ex-dup', 'Duplicate'); dup.type = 'button'; dup.title = 'Copy this claim for a new defendant or a new plaintiff';
      dup.onclick = function(){ dw.textContent = ''; dw.classList.add('ask'); dw.appendChild(el('span', 'ex-dupq', 'Duplicate for a'));
        [['d', 'New defendant'], ['p', 'New plaintiff']].forEach(function(x){ var b = el('button', 'ex-dup', x[1]); b.type = 'button'; b.onclick = function(){ dupClaim(c, x[0]); }; dw.appendChild(b); });
        var cx = el('button', 'ex-del-no', 'Cancel'); cx.type = 'button'; cx.onclick = function(){ dw.classList.remove('ask'); dw.textContent = ''; dw.appendChild(dup); try{ dup.focus({preventScroll:true}); }catch(e){} }; dw.appendChild(cx);
        var f1 = dw.querySelector('.ex-dup'); if(f1) try{ f1.focus({preventScroll:true}); }catch(e){} };
      dw.appendChild(dup); hd.appendChild(dw);
      hd.appendChild(del); body.appendChild(hd);
      var thd = c.thd !== false;
      var topw = el('div', 'ex-topw'), top = el('div', 'ex-top'); topw.appendChild(top); body.appendChild(topw);   // Theory left, Conclusion right (stacked on a narrow panel)
      if(TXT){ var tt = txTheory(c); top.appendChild(tt); if(focus && !(c.tt || '').trim()) inp = tt.querySelector('textarea'); }
      else if((c.th || []).length || !thd){
        var tw = el('div', 'ex-theory');
        (c.th || []).forEach(function(t, ti){
          var row = el('div', 'ex-th'), line = el('div', 'ex-thl'), tx = el('span', 'ex-tht');
          tx.appendChild(el('b', '', 'Theory: ')); tx.appendChild(document.createTextNode(t.lab + ' \u00b7 ' + ((stages(c)[t.s] || {s:{}}).s.t || ''))); line.appendChild(tx);
          var gx = el('button', 'ex-thx', '\u2192'); gx.type = 'button'; gx.title = 'Go to it'; gx.onclick = function(){ goStage(c, t.s); }; line.appendChild(gx);
          var rx = el('button', 'ex-thx', '\u00d7'); rx.type = 'button'; rx.title = 'Take this theory off the top (its steps stay)'; rx.onclick = function(){ c.th.splice(ti, 1); save(); draw(false); }; line.appendChild(rx);
          row.appendChild(line); var r2 = chipsEl(t.q.slice(0, 5)); if(r2) row.appendChild(r2);
          tw.appendChild(row);
        });
        if(!thd){
          tw.appendChild(el('div', 'ex-lead', 'Theory of the claim'));
          tw.appendChild(el('div', 'ex-x2', 'Search every element of this claim for the theory you will argue (res ipsa, Hand formula, negligence per se…). Add one or more, or skip.'));
          inp = drawPicker(c, tw, '', 'th'); tw.classList.add('open');
          // the way on is one solid button right under the list (the list is kept short so it is always in view); a picked theory makes it the main one
          var has = (c.th || []).length, go = el('button', 'ex-next' + (has ? ' go' : ''), has ? 'Next: work through the elements \u2192' : 'Skip theory: go to the elements \u2192'); go.type = 'button';
          go.title = (has ? 'Enter on an empty search, or Esc' : 'Esc') + ' also goes on; any element below opens it too';
          go.onclick = function(){ toElements(c); }; tw.appendChild(go);
        } else { var at2 = el('button', 'ex-act', '+ Theory'); at2.type = 'button'; at2.onclick = function(){ c.thd = false; save(); sel = -1; draw(true); }; tw.appendChild(at2); }
        top.appendChild(tw);
      } else { var at3 = el('button', 'ex-act ex-th-add', '+ Theory'); at3.type = 'button'; at3.title = 'Add a theory of the claim (searches every element)';   // skipped earlier: add one later
        at3.onclick = function(){ c.thd = false; save(); sel = -1; draw(true); }; top.appendChild(at3); }
      var ty = el('div', 'ex-tally');
      st.forEach(function(s, i){ var md = mainsDone(c, i), o = md.length ? bres(md[0]) : null, sd = pickSide(o), cnt = md.length > 1 ? ' ' + md.length : '';
        if(TXT){ var oq = outcome(c, i); sd = oq.k === 'l' || oq.k === 'n' ? oq.k : ''; o = sd ? {} : null; cnt = ''; }
        var t = el('button', (sd || (o ? 'dec' : 'todo')) + (a && i === a.s ? ' cur' : ''), s.s.t + (ndOf(c, i) ? ' ✓' : sd === 'l' ? ' ✓' : sd === 'n' ? ' ✗' : o && o.k === 's' ? ' –' : o && o.k === 'j' ? ' ⚖' : o ? ' ?' : '') + cnt);
        t.type = 'button'; t.onclick = function(){ goStage(c, i); };
        t.title = (sd === 'l' ? PRO : sd === 'n' ? CON : o && o.k === 's' ? 'Not at issue' : o && o.k === 'j' ? resTitle(o) : o ? 'No outcome in your tree' : '') + (cnt ? ' · ' + md.length + ' considerations' : ''); ty.appendChild(t); });
      body.appendChild(ty);
      var cols = el('div', 'ex-cols');   // the stages; full screen lays them out as columns (Luke 2026-12-03, option b)
      if(TXT) txStages(c, cols);
      (TXT ? [] : st).forEach(function(s, i){
        var done = stageDone(c, i), now = a && a.s === i;
        var sec = el('div', 'ex-stage' + (now ? ' now' : done ? ' done' : ' todo') + (s.k === 'd' ? ' ex-dstg' : '')), ch = s.k === 'e' ? reg('char')[s.s.e] : null;
        if(ch && ch.color) sec.style.setProperty('--ecol', ch.color);
        sec.appendChild(el('span', 'ex-dot'));
        var sh = el('div', 'ex-sh'); if(ch && ch.symbol) sh.innerHTML = ch.symbol; sh.onclick = function(e){ if(!(e.target.closest && e.target.closest('button'))) goStage(c, i); }; sh.title = 'Work on this one (\u2325' + (i + 1) + ')'; sh.appendChild(el('span', '', s.k === 'e' ? s.s.t : 'Defense: ' + s.s.t));
        if(s.k === 'e') sh.appendChild(el('span', 'ex-k', '· ' + (i === 0 ? 'element ' : '') + (i + 1) + ' of ' + d.st.length));
        sh.setAttribute('role', 'button'); sh.tabIndex = 0; sh.onkeydown = function(e){ if((e.key === 'Enter' || e.key === ' ') && e.target === sh){ e.preventDefault(); goStage(c, i); } };
        if(!(thd && now)){ var op = el('button', 'ex-open', 'Open \u203a'); op.type = 'button'; op.setAttribute('aria-label', 'Open ' + s.s.t);
          op.onclick = function(){ goStage(c, i); }; sh.appendChild(op); }
        var rr = R['r|' + c.u + '|' + i]; sec.setAttribute('data-pk', 's|' + c.u + '|' + i);
        if(rr && rr.rep){ var rs = el('button', 'ex-see ex-see-r', 'rule \u2191 see above'); rs.type = 'button'; rs.title = 'This element\u2019s rule is set out at ' + rr.rep.where; rs.onclick = function(){ jump(rr.rep); }; sh.appendChild(rs); }
        sec.appendChild(sh);
        var ndi = ndOf(c, i), list = ndi ? [] : inStage(c, i), mains = list.filter(function(b){ return !b.of; }), k = 0, NUM = {};   // not in dispute: its questions fold away
        if(list.some(function(b){ return b.picks.length; })) sec.appendChild(legendEl());
        if(ndi){ sec.classList.add('nd'); var fh = el('div', 'ex-ndh', 'Not in dispute: its questions are folded away. Mention it in a line below.'); sec.appendChild(fh); }
        list.forEach(function(b){
          var lead = b.of ? replyLab(c, b) : (k++ ? 'Alternatively' : (mains.length > 1 ? 'Consideration 1' : ''));
          var box2 = el('div', 'ex-cons' + (b.of ? ' alt' : '')); box2.setAttribute('data-b', b.id);
          if(lead){ var ld = el('div', 'ex-lead');
            if(!b.of && mains.length > 1){   // drag the grip, or ⌥⇧↑ / ↓, to put the considerations in the order you will argue them
              var gr = el('span', 'ex-grip', '\u2807'); gr.tabIndex = 0; gr.setAttribute('role', 'button'); gr.title = 'Drag, or \u2325\u21e7\u2191 / \u2193, to reorder'; gr.setAttribute('aria-label', 'Reorder this consideration');
              gr.onkeydown = function(e){ if(e.altKey && e.shiftKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown')){ e.preventDefault(); e.stopPropagation(); moveCons(c, b, e.key === 'ArrowUp' ? -1 : 1); } };
              gr.draggable = true;
              gr.addEventListener('dragstart', function(e){ dragB = {c:c, b:b}; e.dataTransfer.effectAllowed = 'move'; try{ e.dataTransfer.setData('text/plain', lead); }catch(x){} box2.classList.add('ex-dragging'); });
              gr.addEventListener('dragend', function(){ box2.classList.remove('ex-dragging'); dragB = null; });
              ld.appendChild(gr);
              [['\u2191', -1, 'Move this consideration up'], ['\u2193', 1, 'Move this consideration down']].forEach(function(x){ var bt = el('button', 'ex-mvb', x[0]); bt.type = 'button'; bt.setAttribute('aria-label', x[2]); bt.onclick = function(){ moveCons(c, b, x[1]); }; ld.appendChild(bt); });
              box2.addEventListener('dragover', function(e){ if(dragB && dragB.c === c && dragB.b !== b && dragB.b.s === b.s){ e.preventDefault(); box2.classList.add('ex-over'); } });
              box2.addEventListener('dragleave', function(){ box2.classList.remove('ex-over'); });
              box2.addEventListener('drop', function(e){ box2.classList.remove('ex-over'); if(!dragB || dragB.b === b || dragB.b.s !== b.s) return; e.preventDefault();
                var m = c.br.filter(function(x){ return x.s === b.s && !x.of; }), from = m.indexOf(dragB.b), to = m.indexOf(b);
                var keep = c.br.filter(function(x){ return !(x.s === b.s && !x.of); }); m.splice(from, 1); m.splice(to, 0, dragB.b);
                c.br = m.concat(keep); dragB = null; save(); draw(false); });
            }
            ld.appendChild(el('span', '', lead)); box2.appendChild(ld); }
          if(b.gp){ NUM[b.id] = groupEl(c, b, i, R, box2); sec.appendChild(box2); return; }
          if(b.lk){ var fm = el('div', 'ex-from', 'From ' + b.fr); fm.title = 'Part of a test you chose in another element; undo that step there and this goes too'; box2.appendChild(fm); }
          NUM[b.id] = chainEl(c, b, i, R, box2);
          if(thd && a && a.b === b) inp = drawPicker(c, box2, '', !b.picks.length && !b.of && !b.st && !b.cq && !b.lk ? 'el' : undefined);
          if(bdone(b) && !b.of && !b.gp && pickSide(bres(b)) && !c.br.some(function(x){ return x.of === b.id; })){
            var ar = el('button', 'ex-act', '⇄ Argue the other side'); ar.type = 'button'; ar.title = 'Add the opposing path for this consideration (⌥O)';
            ar.onclick = function(){ argue(c, b); }; box2.appendChild(ar);
          }
          sec.appendChild(box2);
        });
        if(thd && now && !a.b){ var nb = el('div', 'ex-cons' + (list.length ? '' : ' first')); if(list.length) nb.appendChild(el('div', 'ex-lead', list.some(function(x){ return x.gp; }) ? 'Add another finding' : 'Alternatively')); inp = drawPicker(c, nb, '', 'el'); sec.appendChild(nb); }
        var oc = outcome(c, i), en = (c.en || {})[i] || '';
        if(list.length || en || s.k === 'e'){   // the element's own conclusion, worked out from the answers, with a note beside it
          var ec = el('div', 'ex-ec k-' + oc.k + (!list.length && !en && !ndi ? ' slim' : '')), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));
          if(s.k === 'e'){ var ndl = el('label', 'ex-nd'), ndc = el('input'); ndc.type = 'checkbox'; ndc.checked = ndi; ndc.setAttribute('aria-label', s.s.t + ' not in dispute');
            (function(i){ ndc.onchange = function(){ setNd(c, i, ndc.checked); }; })(i);
            ndl.appendChild(ndc); ndl.appendChild(el('span', '', 'Not in dispute')); ndl.title = 'Met without working through its questions; say so in the note'; ecv.appendChild(ndl); }
          ecv.appendChild(el('span', 'ex-ecs', ocTxt(s, oc))); rcDot(c, i, sec, ecv); var dc = decider(oc); if(dc) ecv.appendChild(el('div', 'ex-ecd', (oc.o ? 'Deciding answer: ' : 'Open: ') + dc));
          var ef = el('textarea', 'ex-note ex-en'); ef.rows = 1; ef.placeholder = !list.length && !en && !ndi ? '\u270e note' : 'Note on this conclusion'; ef.value = en; ef.setAttribute('aria-label', 'Note on the conclusion for ' + s.s.t);
          (function(ef, i){ function g(){ ef.style.height = 'auto'; ef.style.height = Math.max(ef.scrollHeight + 2, 34) + 'px'; }
            ef.oninput = function(){ c.en = c.en || {}; if(ef.value) c.en[i] = ef.value; else delete c.en[i]; save(); g(); };
            ef.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); home(); } }; setTimeout(g, 0); })(ef, i);
          ec.appendChild(ecv); ec.appendChild(ef); sec.appendChild(ec); }
        if(done && !ndi && !(a && a.s === i)){ var add = el('button', 'ex-act ex-add', '+ Add consideration'); add.type = 'button'; add.title = 'Argue this element another way too (⌥A)';
          add.onclick = function(){ addCons(c, i); }; sec.appendChild(add); }
        cols.appendChild(sec);
      });
      body.appendChild(cols); hmBlock(c); defBox(cols);
      // the row snaps only while he scrolls it himself (WebKit re-snaps a programmatic place back to the first column otherwise)
      ['wheel', 'touchstart', 'pointerdown'].forEach(function(t){ cols.addEventListener(t, function(){ if(!cols.classList.contains('snap')) cols.classList.add('snap'); }, {passive:true}); });
      var cc = el('div', 'ex-concl'), cv = el('div', 'ex-cv'); cv.appendChild(el('b', '', 'Conclusion ')); cv.appendChild(document.createTextNode(verdict(c)));
      var cn = el('textarea', 'ex-note ex-cn'); cn.rows = 1; cn.placeholder = 'Your conclusion'; cn.value = c.cn || ''; cn.setAttribute('aria-label', 'Conclusion on this claim');
      function cgrow(){ cn.style.height = 'auto'; cn.style.height = Math.max(cn.scrollHeight + 2, 34) + 'px'; }
      cn.oninput = function(){ c.cn = cn.value; save(); cgrow(); };
      cn.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); home(); } };
      cc.setAttribute('role', 'region'); cc.setAttribute('aria-label', 'Conclusion'); cc.appendChild(cv); var cel = topEl(c); if(cel) cc.appendChild(cel); cc.appendChild(cn); var aco = acEl(c); if(aco) cc.appendChild(aco); setTimeout(cgrow, 0); top.appendChild(cc);
      if(!a && !TXT){ var dn = el('div', 'ex-done', 'Every stage is done. Copy outline puts all your trees in your answer’s order; Esc undoes the last step, ⌥A argues the last element another way.'); body.appendChild(dn);
        dn.tabIndex = -1; dn.onkeydown = function(e){ if(keys(e, c)){ e.preventDefault(); return; } if((e.metaKey || e.ctrlKey) && ((e.shiftKey && e.code === 'KeyZ') || e.code === 'KeyY')){ e.preventDefault(); redo(c); return; } if(e.key === 'Escape'){ e.preventDefault(); undo(c); } }; inp = dn; }
      brDraw(c);
    }
    growAll(); setTimeout(growAll, 80);
    colView(); if(full()) setTimeout(colView, 0);   // again after the notes grow (their layout made WebKit re-snap the row to its start)
    if(focus && inp){ try{ inp.focus({preventScroll:true}); }catch(e){ inp.focus(); }
      var nw = (inp.closest && inp.closest('.ex-cons')) || body.querySelector('.ex-stage.now') || inp;
      if(nw && c){ var r = nw.getBoundingClientRect(), br = body.getBoundingClientRect(); if(r.top < br.top || r.top > br.bottom - 160) body.scrollTop += r.top - br.top - 60; } }
  }
  // full screen: the row of columns scrolls sideways; the open element's column is brought into view (written only when it moves)
  function colView(){
    if(!full() || mobile()) return; var cs = body.querySelector('.ex-cols'), nw = cs && cs.querySelector('.ex-stage.now'); if(!nw) return;
    var l = nw.offsetLeft - cs.offsetLeft, r = l + nw.offsetWidth, x = cs.scrollLeft, w = cs.clientWidth, to = x;
    if(l < x || r > x + w) to = l - 2;   // its start, where the snap holds it (aligning its end let the snap pull it back, clipped)
    to = Math.max(0, Math.min(Math.round(to), cs.scrollWidth - cs.clientWidth)); if(to !== x) cs.scrollLeft = to;
  }
  // ── text mode (Luke 2026-12-10): a plain text box for the theory and for each element / defense, with every case and Restatement the
  // outline holds for it as a check-chip underneath; a ticked chip rises to the top block in the order ticked. The older search and
  // preloaded-question flow is kept below, behind brief.exam.input = "search" (see ORG/notes-art/exam-mode-spec.md).
  function grow(t){ t.style.height = 'auto'; t.style.height = Math.max(t.scrollHeight + 2, 34) + 'px'; }
  function txBox(cls, ph, val, lab, set){
    var t = el('textarea', 'ex-note ' + cls); t.rows = 2; t.placeholder = ph; t.value = val || ''; t.setAttribute('aria-label', lab);
    t.oninput = function(){ set(t.value); save(); grow(t); };
    t.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); t.blur(); } };
    setTimeout(function(){ grow(t); }, 0); return t;
  }
  function keepDraw(){ var y = body.scrollTop, cs = body.querySelector('.ex-cols'), x = cs ? cs.scrollLeft : 0; draw(false); body.scrollTop = y; cs = body.querySelector('.ex-cols'); if(cs && x) cs.scrollLeft = x; }
  function txTheory(c){
    var w = el('div', 'ex-theory open'); w.appendChild(el('div', 'ex-lead', 'Theory of the claim'));
    w.appendChild(el('div', 'ex-x2', 'The theory you will argue (res ipsa, Hand formula, negligence per se…). Leave it empty to skip.'));
    w.appendChild(txBox('ex-tx ex-tt', 'Your theory of the claim', c.tt, 'Theory of the claim', function(v){ c.tt = v; })); return w;
  }
  // every case and Restatement the outline holds for a stage: its element page's trees and Met / Not met lists, the outcome cards under the claim
  // that carry the element, and the claim's own cards that carry it; a defense reads its group's cards and trees the same way
  function txChips(c, i){
    var st = stages(c)[i], q = [], seen = {}; if(!st) return q;
    function add(x){ if(!x || x[0] === 'char') return; var k = x[0] + ':' + x[1]; if(!seen[k] && reg(x[0])[x[1]]){ seen[k] = 1; q.push([x[0], x[1]]); } }
    var s = st.s, T = brTree();
    (s.tr || []).forEach(function(t){ var tr = tree(t[0]); if(tr) tr.n.forEach(function(n){ (n.q || []).forEach(add); }); });
    (s.mc || []).forEach(function(m){ ((window._ALTO_MC || {})[m[0]] || []).forEach(function(col){ (col.n || []).forEach(function(x){ (x.q || []).forEach(add); }); }); });
    (s.cd || []).forEach(function(x){ cardChips(card(x[0])).forEach(add); });
    (function dn(id, g){ (T.k[id] || []).forEach(function(j){ var k = card(j); if(k && (st.k === 'd' || (k.chars || []).indexOf(s.e) >= 0)) cardChips(k).forEach(add); if(g < 40) dn(j, g + 1); }); })(st.k === 'd' ? s.g : c.c, 0);
    return q;
  }
  // reuse counter (Luke 2026-12-11): claims are worked in tab order; a case or Restatement ticked in an earlier claim shows its use count
  // (2, 3…) in a later claim that ticks it, a faint marker in a later claim that does not, and Copy outline says "see above (claim)"
  function tickSet(c, sd){ var o = {}, K = sd === 'd' ? 'dk' : 'ck'; function add(a){ (a || []).forEach(function(k){ o[k] = 1; }); }
    Object.keys(c[K] || {}).forEach(function(i){ add(c[K][i]); });
    Object.keys(c.fs || {}).forEach(function(id){ var m = (c.fs[id] || {})[K] || {}; Object.keys(m).forEach(function(i){ add(m[i]); }); });   // steps and checklist items (exam_gates.py)
    if(sd !== 'd' && typeof gFS === 'function') gFS(c).forEach(function(f){ if(!f.it) return; var on = ((c.fs || {})[f.i] || {}).on || [];   // a ticked checklist item: every chip on it is used
      f.it.forEach(function(it){ if(on.indexOf(it.t) >= 0) gQ(it.ch).forEach(function(q){ if(q[0] !== 'char') o[q[0] + ':' + q[1]] = 1; }); }); });
    Object.keys(c.sb || {}).forEach(function(e){ var r = (c.sb[e] || {}).r || {}; Object.keys(r).forEach(function(id){ add(r[id][K]); }); }); return o; }
  // the counter runs per side (Luke 2026-12-11): P's ticks count against earlier P ticks, D's against earlier D ticks
  function reuseOf(c, k, sd){ var n = 0, first = null, mine = false;
    for(var i = 0; i < S.claims.length; i++){ var x = S.claims[i]; if(!CL[x.c]) continue; var has = !!tickSet(x, sd)[k];
      if(x === c){ mine = has; if(has) n++; break; } if(has){ n++; if(!first) first = x; } }
    return {n: n, first: first, mine: mine}; }
  function seeAbove(c, k, sd){ if(S.claims.indexOf(c) < 0) return ''; var u = reuseOf(c, k, sd); return u.first ? 'see above (' + label(u.first) + ')' : ''; }
  function reuseMark(c, k, bb, chip, on, sd){ if(S.claims.indexOf(c) < 0) return; var u = reuseOf(c, k, sd); if(!u.first) return; var w = (sd === 'd' ? 'D used it above in ' : 'Used above in ') + label(u.first);
    if(on){ bb.classList.add('ru'); bb.textContent = String(u.n); bb.title = w + ' (use ' + u.n + '): click to leave it out'; if(sd !== 'd') chip.title = w; }
    else { bb.classList.add('ruf'); bb.title = w + ': click to use it here too'; if(sd !== 'd') chip.title = w; } }
  // ── argue the other side (Luke 2026-12-11, "Build C+"): every analysis box is two columns, P will argue (coral) and D will argue (slate blue) ──
  // the old text is P's. D's column is a dashed box until it is typed in or folded with "No counter" (a thin line, P takes the full width); until
  // then the part's header shows an amber "D's side open" tag. One case / Restatement list per box, each chip split: the left half ticks for P,
  // the right half for D. Balancing tests and Met / Not met stay single. Saved with the box: ed / ef / dk (a claim), dt / df / dk (a part or step).
  function fld(rd, wr, k, m, i){   // a saved field: o[k], or o[k][i] when m is set; falsy / empty is not stored
    function R(){ var o = rd(); return o ? (m ? (o[m] || {})[i] : o[k]) : undefined; }
    return {get: R, set: function(v){ var o = wr(), z = !v || (Array.isArray(v) && !v.length);
      if(m){ if(z){ if(o[m]) delete o[m][i]; } else { o[m] = o[m] || {}; o[m][i] = v; } } else if(z) delete o[k]; else o[k] = v; }}; }
  function argFlds(rd, wr, X){ var o = {}; ['t', 'd', 'f', 'p', 'q'].forEach(function(n){ o[n] = fld(rd, wr, X[n][0], X[n][1], X[n][2]); }); return o; }
  // ── subtopic headers over the chip list (Luke 2026-12-13) ──
  // a chip's subtopic is (1) the shallowest outline card below the box's own card that carries it (an outcome card counts as its parent concept card), even if the box's own card carries it too;
  // else (2) the shallowest card elsewhere in the outline that carries it (never the box's own card, its ancestors or the claim's top card), in outline order;
  // chips carried only by the box's own card / its ancestors, or by no card, stay in the first, unheaded group. Group order: step-1 groups in outline order, then step-2 groups in outline order.
  var CGC = {};
  function chipGroups(aid, list, own){
    if(!aid || list.length < 6) return null;
    var ck = aid + '|' + (own && own.c || ''), m = CGC[ck]; if(!m){ m = CGC[ck] = {of:{}, g:[]}; var T = brTree(), seen = {}, best = {}, b2 = {}, ix = {}, n = 0, ex = {}, ids = {}, ids2 = {};
      function keys(k, f){ cardChips(card(k)).forEach(function(q){ if(q[0] !== 'char') f(q[0] + ':' + q[1]); }); }
      (function dn(id, d){ (T.k[id] || []).forEach(function(j){ if(seen[j]) return; seen[j] = 1; var c = card(j); if(!c) return; ix[j] = n++;
        var roll = cardSide(c) && T.p[j], up = roll ? T.p[j] : j, ud = roll ? d - 1 : d;
        if(up !== aid) keys(j, function(key){ if(!best[key] || ud < best[key].d) best[key] = {d:ud, o:up}; }); if(d < 40) dn(j, d + 1); }); })(aid, 1);
      for(var x = aid, g = 0; x && g < 40; x = T.p[x], g++) ex[x] = 1;
      if(own && own.c) ex[own.c] = 1;
      NODES_SRC.forEach(function(nd){ var j = nd.id, c = card(j); if(!c || seen[j] || ex[j]) return;
        var roll = cardSide(c) && T.p[j], up = roll ? T.p[j] : j; if(seen[up] || ex[up] || !card(up)) return;
        var d = 0; for(var y = up; T.p[y] && d < 40; y = T.p[y]) d++;
        keys(j, function(key){ var o = b2[key], u = T.ix[up] || 0; if(!o || d < o.d || (d === o.d && u < o.u)) b2[key] = {d:d, o:up, u:u}; }); });
      Object.keys(best).forEach(function(key){ ids[best[key].o] = 1; });
      Object.keys(b2).forEach(function(key){ if(!best[key]) ids2[b2[key].o] = 1; });
      function add(set, ixf){ Object.keys(set).sort(function(a, b){ return ixf(a) - ixf(b); }).forEach(function(o){ set[o] = m.g.length; m.g.push({id:o, t:card(o).title}); }); }
      add(ids, function(o){ return ix[o] == null ? 1e9 : ix[o]; }); add(ids2, function(o){ return T.ix[o] || 0; });
      Object.keys(best).forEach(function(key){ m.of[key] = ids[best[key].o]; });
      Object.keys(b2).forEach(function(key){ if(!best[key]) m.of[key] = ids2[b2[key].o]; });
    }
    var used = {}; list.forEach(function(q){ var gi = m.of[q[0] + ':' + q[1]]; used[gi == null ? -1 : gi] = 1; });
    return Object.keys(used).length < 2 ? null : m;
  }
  // the element's own card: the shallowest concept card under the claim's card that carries the element (never an outcome card)
  function stageAnchor(c, s){
    if(s.g) return s.g; if(!s.e) return null; var T = brTree(), hit = null, seen = {};
    (function dn(id, d){ (T.k[id] || []).forEach(function(j){ if(seen[j]) return; seen[j] = 1; var k = card(j); if(!k) return;
      if(!cardSide(k) && (k.chars || []).indexOf(s.e) >= 0 && (!hit || d < hit.d)) hit = {id:j, d:d}; if(d < 40) dn(j, d + 1); }); })(c.c, 1);
    return hit ? hit.id : null;
  }
  function ccBlock(F, all, own, anchor){
    var wrap = el('div', 'ex-cc'), have = {}, pk = (F.p.get() || []).slice(), dk = (F.q.get() || []).slice(), list = [], seen = {};
    all.forEach(function(q){ have[q[0] + ':' + q[1]] = q; });
    function put(k){ if(seen[k]) return; var j = k.indexOf(':'), q = have[k] || [k.slice(0, j), k.slice(j + 1)]; if(reg(q[0])[q[1]]){ seen[k] = 1; list.push(q); } }
    pk.forEach(put); dk.forEach(put); all.forEach(function(q){ put(q[0] + ':' + q[1]); });
    if(!list.length){ wrap.style.display = 'none'; return wrap; }
    var cg = chipGroups(anchor, list, own);   // subtopic headers (Luke 2026-12-13): null unless there are 6+ chips in 2+ groups
    wrap.appendChild(el('div', 'ex-ccl', 'Cases and Restatements · tick the ones you will use'));
    var leg = el('div', 'ex-ccg'); leg.innerHTML = '<b class="p">P</b> left · <b class="d">D</b> right'; wrap.appendChild(leg);
    var row = el('div', 'ex-chips ex-ccr'), tops = {}, nsel = 0, rows = {};
    function addOne(q, cp){   // cp: the second pass, which builds the ticked chips again for the Selected block
      var k = q[0] + ':' + q[1], on = pk.indexOf(k) >= 0, don = dk.indexOf(k) >= 0, one = chipsEl([q]); if(!one) return; var chip = one.firstChild, sp = el('span', 'ex-sp');
      var bb = el('button', 'ex-pm' + (on ? ' on' : ''), on ? '✓' : '·'); bb.type = 'button'; bb.setAttribute('aria-pressed', on ? 'true' : 'false');
      bb.setAttribute('aria-label', 'P uses ' + chipName(q)); bb.title = on ? 'P is using it: click to leave it out' : 'Click to use it for P (it moves to the top)';
      var dm = el('button', 'ex-dm' + (don ? ' on' : ''), don ? '✓' : '·'); dm.type = 'button'; dm.setAttribute('aria-pressed', don ? 'true' : 'false');
      dm.setAttribute('aria-label', 'D uses ' + chipName(q)); dm.title = don ? 'D is using it: click to leave it out' : 'Click to use it for D';
      function tog(F2, sd){ var a = (F2.get() || []).slice(), x = a.indexOf(k); if(x >= 0) a.splice(x, 1); else a.push(k); F2.set(a); save();
        var nb = ccBlock(F, all, own, anchor); if(wrap.parentNode) wrap.parentNode.replaceChild(nb, wrap);
        var f = nb.querySelector('[data-k="' + k + '"]'); if(f && sd) f = f.parentNode.querySelector(sd === 'd' ? '.ex-dm' : '.ex-pm'); if(f) try{ f.focus({preventScroll:true}); }catch(e){} }
      bb.onclick = function(e){ e.stopPropagation(); e.preventDefault(); tog(F.p, 'p'); };
      dm.onclick = function(e){ e.stopPropagation(); e.preventDefault(); tog(F.q, 'd'); };
      if(on) chip.classList.add('pon'); if(!on && !don) chip.classList.add('ex-off'); reuseMark(own, k, bb, chip, on, 'p');
      if(own && S.claims.indexOf(own) >= 0){ var u = reuseOf(own, k, 'd'); if(u.first){ var w = 'D used it above in ' + label(u.first); dm.classList.add(don ? 'ru' : 'ruf'); if(don) dm.textContent = String(u.n); dm.title = w + (don ? ' (use ' + u.n + '): click to leave it out' : ': click to use it here too'); } }
      chip.addEventListener('keydown', function(e){ if(e.key === ' '){ e.preventDefault(); e.stopPropagation(); tog(F.p, ''); } });
      sp.appendChild(bb); sp.appendChild(chip); sp.appendChild(dm);
      if(!cg){ row.appendChild(sp); return; }
      var gi = cg.of[k], g = gi != null ? cg.g[gi] : null;
      var gk = gi == null ? -1 : gi;
      if(cp){   // Selected block (Luke 2026-12-13): the ticked chips under ONE copy of each category heading; the full list below keeps every chip in place
        if(on || don){ (tops[gk] = tops[gk] || el('div', 'ex-chips ex-ccr')).appendChild(sp); nsel++; }
        return; }
      (rows[gk] = rows[gk] || el('div', 'ex-chips ex-ccr')).appendChild(sp); }
    var base = list;
    if(cg){   // the full list keeps the order it always had (ticked chips only lead the Selected block)
      var rk = {}; all.forEach(function(q, i){ rk[q[0] + ':' + q[1]] = i; });
      base = list.map(function(q, i){ return {q: q, r: rk[q[0] + ':' + q[1]] == null ? 1e6 + i : rk[q[0] + ':' + q[1]]}; }).sort(function(x, y){ return x.r - y.r; }).map(function(x){ return x.q; });
    }
    base.forEach(function(q){ addOne(q, false); });
    if(cg){
      list.forEach(function(q){ addOne(q, true); });
      if(nsel){
        var sel = el('div', 'ex-sel'); sel.setAttribute('role', 'group'); sel.setAttribute('aria-label', 'Selected');
        sel.appendChild(el('div', 'ex-selt', 'Selected (' + nsel + ')'));
        if(tops[-1]) sel.appendChild(tops[-1]);
        cg.g.forEach(function(g, i){ if(!tops[i]) return; var h = el('div', 'ex-cch', g.t); h.title = g.t; sel.appendChild(h); sel.appendChild(tops[i]); });
        wrap.appendChild(sel); wrap.appendChild(el('div', 'ex-seld', 'All cases and Restatements'));
      }
      if(rows[-1]) wrap.appendChild(rows[-1]);
      cg.g.forEach(function(g, i){ if(!rows[i]) return; var h = el('div', 'ex-cch', g.t); h.title = g.t; wrap.appendChild(h); wrap.appendChild(rows[i]); });
      return wrap;
    }
    wrap.appendChild(row); return wrap;
  }
  // one analysis box: P's and D's columns, the fold line, the tag in the part's header (cfg.hdr), and the shared chip list
  function argBox(cfg){
    var F = cfg.F, w = el('div', 'ex-arg'), tag = null;
    if(cfg.hdr){ tag = el('span', 'ex-dtag', 'D’s side open'); tag.setAttribute('data-dtag', '1'); cfg.hdr.appendChild(tag); }
    function folded(){ return !!F.f.get() && !(F.d.get() || ''); }
    function tagSync(){ if(tag) tag.hidden = !!(F.d.get() || '') || folded(); }
    function paint(){
      while(w.firstChild) w.removeChild(w.firstChild);
      var cols = el('div', 'ex-args' + (folded() ? ' one' : '')), pc = el('div', 'ex-pcol');
      pc.appendChild(el('div', 'ex-who p', 'P will argue'));
      pc.appendChild(txBox('ex-tx', cfg.ph, F.t.get(), cfg.lab, function(v){ F.t.set(v); }));
      cols.appendChild(pc);
      if(!folded()){
        var dc = el('div', 'ex-dcol'), has = function(){ return !!(F.d.get() || ''); }, hd = el('div', 'ex-who d');
        function look(){ dc.classList.toggle('has', has()); dc.classList.toggle('open', !has()); hd.textContent = has() ? 'D will argue' : 'D’s side'; }
        dc.appendChild(hd);
        dc.appendChild(txBox('ex-dx', 'D’s argument…', F.d.get(), 'D’s analysis of ' + cfg.t, function(v){ F.d.set(v); look(); tagSync(); }));
        var nc = el('button', 'ex-dnc', 'No counter'); nc.type = 'button'; nc.onclick = function(){ F.f.set(1); save(); paint(); tagSync(); };
        dc.appendChild(nc); look(); cols.appendChild(dc);
      }
      w.appendChild(cols);
      if(folded()){ var fl = el('button', 'ex-dfold'); fl.type = 'button'; fl.innerHTML = '<span><b>D:</b> no counter</span><span>Undo</span>'; fl.setAttribute('aria-label', 'D: no counter. Undo');
        fl.onclick = function(){ F.f.set(0); save(); paint(); tagSync(); var t = w.querySelector('.ex-dx'); if(t) try{ t.focus({preventScroll:true}); }catch(e){} }; w.appendChild(fl); }
      w.appendChild(ccBlock(F, cfg.all, cfg.own, cfg.anchor));
    }
    paint(); tagSync(); return w;
  }
  // Copy outline / Print for a box whose D side was touched: P's text, D's text (a folded D prints "D: no counter"), then the cases each side used.
  // A box whose D side was never touched prints exactly as before.
  function argNames(c, a, sd){ return (a || []).map(function(k){ var j = k.indexOf(':'), nm = chipName([k.slice(0, j), k.slice(j + 1)]), sa = seeAbove(c, k, sd); return nm ? nm + (sa ? ' — ' + sa : '') : ''; }).filter(Boolean); }
  function argPlan(c, pt, pk, dt, fold, dk, ind, esc){
    pt = (pt || '').trim(); dt = (dt || '').trim(); var pq = argNames(c, pk, 'p'), dq = argNames(c, dk, 'd'); fold = fold && !dt;
    if(!dt && !fold && !dq.length) return null;
    var L = [], H = [], sp = '\n' + ind + '   ';
    if(pt){ L.push(ind + 'P will argue: ' + pt.replace(/\s*\n\s*/g, sp)); H.push('<div class="xnote"><b>P will argue:</b> ' + esc(pt).replace(/\n/g, '<br>') + '</div>'); }
    if(dt){ L.push(ind + 'D will respond: ' + dt.replace(/\s*\n\s*/g, sp)); H.push('<div class="xnote"><b>D will respond:</b> ' + esc(dt).replace(/\n/g, '<br>') + '</div>'); }
    else if(fold){ L.push(ind + 'D: no counter'); H.push('<div class="xnote"><b>D:</b> no counter</div>'); }
    if(pq.length){ L.push(ind + 'P’s cases and Restatements: ' + pq.join('; ')); H.push('<div class="xnote"><i>P’s cases and Restatements: ' + esc(pq.join('; ')) + '</i></div>'); }
    if(dq.length){ L.push(ind + 'D’s cases and Restatements: ' + dq.join('; ')); H.push('<div class="xnote"><i>D’s cases and Restatements: ' + esc(dq.join('; ')) + '</i></div>'); }
    return {L: L, H: H.join('')};
  }
  // every text box grows downward with its text (no inner scrollbar); also run when the panel opens, redraws, or changes width
  function growAll(){ if(!box) return; [].forEach.call(box.querySelectorAll('textarea.ex-note'), function(t){ if(!t.offsetHeight && !t.offsetWidth) return; t.style.height = 'auto'; if(t.scrollHeight) t.style.height = (t.scrollHeight + 2) + 'px'; }); }
  // Another harm (recs P1; Luke 2026-12-14, the model's "Foot: ... Wrist: ..."): one plaintiff hurt in several ways by one D's conduct runs Duty and Breach once and the elements
  // that turn on the injury (cause in fact, proximate cause, damages) once per injury. Each extra harm is c.hm[k] = {k, l: label, ...a claim's own per-element work (mo, et, ed, ef, ck, dk,
  // en, nd, sb)}: drawn by the same txStages as the claim, kept to those elements, in a block under the claim's own stages. Old saves have no c.hm.
  var HMRX = /caus|foresee|proxim|damage/i;
  function hmIs(s){ return s.k === 'e' && HMRX.test((s.s.e || '') + ' ' + (s.s.t || '')); }
  function hmIdx(c){ var o = []; stages(c).forEach(function(s, i){ if(hmIs(s)) o.push(i); }); return o; }
  function hmFix(c){ (c.hm || []).forEach(function(h){ h.c = c.c; h.u = c.u + '~h' + h.k; if(!Array.isArray(h.br)) h.br = []; if(h.n == null) h.n = 0; if(!Array.isArray(h.th)) h.th = []; h.tm = 1; }); }
  function hmAdd(c, lab){ c.hm = c.hm || []; var k = Date.now().toString(36) + c.hm.length; c.hm.push({k:k, l:(lab || '').trim() || 'Harm ' + (c.hm.length + 2)}); hmFix(c); save(); keepDraw(); }
  function hmBtn(c){
    var w = el('div', 'ex-hmadd'), b = el('button', 'ex-acbtn', '+ Add another harm'); b.type = 'button'; b.title = 'Another injury from the same conduct: its own cause in fact, proximate cause and damages; duty and breach stay shared';
    b.onclick = function(){ w.textContent = ''; var i = el('input', 'ex-note ex-hmi'); i.type = 'text'; i.maxLength = 60; i.placeholder = 'Which injury? e.g. Wrist'; i.setAttribute('aria-label', 'Name of the other harm');
      var ok = el('button', 'ex-acbtn', 'Add'); ok.type = 'button'; ok.onclick = function(){ hmAdd(c, i.value); };
      var no = el('button', 'ex-acbtn', 'Cancel'); no.type = 'button'; no.onclick = function(){ w.textContent = ''; w.appendChild(b); try{ b.focus({preventScroll:true}); }catch(e){} };
      i.onkeydown = function(e){ if(e.key === 'Enter'){ e.preventDefault(); hmAdd(c, i.value); } else if(e.key === 'Escape'){ e.preventDefault(); no.onclick(); } };
      w.appendChild(i); w.appendChild(ok); w.appendChild(no); try{ i.focus({preventScroll:true}); }catch(e){} };
    w.appendChild(b); return w; }
  function hmBlock(c){
    if(!TXT) return; var ix = hmIdx(c); if(!ix.length) return; hmFix(c);
    var first = body.querySelector('[data-pk="s|' + c.u + '|' + ix[0] + '"]'); if(first && !first.querySelector('.ex-hmadd')) first.appendChild(hmBtn(c));   // right under Cause in fact
    if(!(c.hm || []).length) return;
    var w = el('div', 'ex-hms');
    c.hm.forEach(function(h){
      var hd = el('div', 'ex-hmh'); hd.appendChild(el('b', '', 'Harm: ' + h.l)); hd.appendChild(el('span', 'ex-hmn', 'cause in fact, proximate cause and damages for this injury; duty and breach are shared'));
      var rm = el('button', 'ex-acbtn', 'Remove this harm'); rm.type = 'button';
      rm.onclick = function(){ if(!rm.classList.contains('sure')){ rm.classList.add('sure'); rm.textContent = 'Remove it and its work?'; return; } c.hm = c.hm.filter(function(x){ return x !== h; }); if(!c.hm.length) delete c.hm; save(); keepDraw(); };
      hd.appendChild(rm); w.appendChild(hd);
      var cs = el('div', 'ex-cols ex-hmc'); txStages(h, cs);
      [].slice.call(cs.children).forEach(function(k){ var m = /\|(\d+)$/.exec(k.getAttribute('data-pk') || ''), i = m ? +m[1] : -1;
        if(ix.indexOf(i) < 0){ k.remove(); return; }
        var t = k.querySelector('.ex-sh > span:not(.ex-k):not(.ex-open)'); if(t) t.textContent = h.l + ' \u2014 ' + t.textContent; var kk = k.querySelector('.ex-sh > .ex-k'); if(kk) kk.remove(); });
      w.appendChild(cs); });
    body.appendChild(w); }
  function hmOut(c, one, L, H, esc){
    var ix = hmIdx(c); if(!ix.length || !(c.hm || []).length) return; hmFix(c);
    c.hm.forEach(function(h){ L.push('   Harm: ' + h.l); H.push('<div class="xdefh">Harm: ' + esc(h.l) + '</div>');
      var st = stages(h); ix.forEach(function(i){ one(h, st[i], i); }); }); }
  function txStages(c, cols){
    var st = stages(c), d = CL[c.c];
    st.forEach(function(s, i){
      var ndi = ndOf(c, i), oc = outcome(c, i), isD = s.k === 'd', ch = !isD ? reg('char')[s.s.e] : null;
      var sec = el('div', 'ex-stage ' + (decided(oc) ? 'done' : 'todo') + (ndi ? ' nd' : '') + (isD ? ' ex-dstg' : '')); if(ch && ch.color) sec.style.setProperty('--ecol', ch.color);
      sec.setAttribute('data-pk', 's|' + c.u + '|' + i); sec.appendChild(el('span', 'ex-dot'));
      var sh = el('div', 'ex-sh'); if(ch && ch.symbol) sh.innerHTML = ch.symbol; sh.appendChild(el('span', '', isD ? 'Defense: ' + s.s.t : s.s.t));
      if(!isD) sh.appendChild(el('span', 'ex-k', '· ' + (i === 0 ? 'element ' : '') + (i + 1) + ' of ' + d.st.length)); sec.appendChild(sh);
      if(ndi) sec.appendChild(el('div', 'ex-ndh', 'Not in dispute: mention it in a line below.'));
      else { var cf = function(){ return c; };
        sec.appendChild(argBox({F: argFlds(cf, cf, {t:[null, 'et', i], d:[null, 'ed', i], f:[null, 'ef', i], p:[null, 'ck', i], q:[null, 'dk', i]}), ph: 'Your analysis of ' + s.s.t + '…', lab: 'Your analysis of ' + s.s.t, t: s.s.t, all: txChips(c, i), own: c, hdr: sh, anchor: stageAnchor(c, s.s)})); }
      var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));
      if(!isD){ var ndl = el('label', 'ex-nd'), ndc = el('input'); ndc.type = 'checkbox'; ndc.checked = ndi; ndc.setAttribute('aria-label', s.s.t + ' not in dispute');
        ndc.onchange = function(){ setNd(c, i, ndc.checked); }; ndl.appendChild(ndc); ndl.appendChild(el('span', '', 'Not in dispute')); ecv.appendChild(ndl); }
      if(!ndi){ var cw = el('span', 'ex-cw'); cw.setAttribute('role', 'group'); cw.setAttribute('aria-label', 'Conclusion on ' + s.s.t);
        [['', 'Open'], ['l', isD ? 'Does not bar' : 'Met'], ['n', isD ? 'Bars the claim' : 'Not met']].forEach(function(x){ var on = ((c.mo || {})[i] || '') === x[0] || (!x[0] && !(c.mo || {})[i]);
          var b = el('button', 'ex-ln' + (on ? ' on' : ''), x[1]); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false');
          b.onclick = function(){ c.mo = c.mo || {}; if(x[0]) c.mo[i] = x[0]; else delete c.mo[i]; save(); keepDraw(); }; cw.appendChild(b); });
        ecv.appendChild(cw); }
      rcDot(c, i, sec, ecv);
      var en = (c.en || {})[i] || '', ef = el('textarea', 'ex-note ex-en'); ef.rows = 1; ef.placeholder = '✎ note'; ef.value = en; ef.setAttribute('aria-label', 'Note on the conclusion for ' + s.s.t);
      ef.oninput = function(){ c.en = c.en || {}; if(ef.value) c.en[i] = ef.value; else delete c.en[i]; save(); grow(ef); };
      ef.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); ef.blur(); } }; setTimeout(function(){ grow(ef); }, 0);
      ec.appendChild(ecv); ec.appendChild(ef); sec.appendChild(ec); cols.appendChild(sec);
    });
  }
  // saved work from the search flow: each stage's notes become its text, its cited cases and Restatements come up ticked, its result is kept
  function txMigrate(c){
    if(c.tm) return; c.tm = 1; if(!Array.isArray(c.br) || !c.br.length) return;
    c.mo = c.mo || {}; c.et = c.et || {}; c.ck = c.ck || {}; var t0 = TXT;
    stages(c).forEach(function(s, i){
      var oc = {k:'open'}; TXT = false; try{ oc = outcome(c, i); }catch(e){} TXT = t0;
      if(oc.k === 'l' || oc.k === 'n' || oc.k === 's' || oc.k === 'j'){ c.mo[i] = oc.k; if(oc.ln){ c.ml = c.ml || {}; c.ml[i] = oc.ln; } }
      var notes = [], keys = [];
      c.br.forEach(function(b){ if(b.s !== i) return; b.picks.forEach(function(p){ if(p.f && p.f.trim()) notes.push(p.f.trim());
        try{ pickChips(c, p, i, false).forEach(function(q){ var k = q[0] + ':' + q[1]; if(q[0] !== 'char' && !off(p, q) && keys.indexOf(k) < 0) keys.push(k); }); }catch(e){} }); });
      if(notes.length && !c.et[i]) c.et[i] = notes.join('\n'); if(keys.length && !c.ck[i]) c.ck[i] = keys;
    });
    if((c.th || []).length && !c.tt) c.tt = c.th.map(function(t){ return t.lab + ' · ' + ((stages(c)[t.s] || {s:{}}).s.t || ''); }).join('\n');
  }
  // ── the branch outline (Luke 2026-12-10), full screen only: below the claim, a severed piece of the real outline for the claim in front ──
  // The claim card's unit hub, the cards between, the claim card and everything under it, plus the same for any other card the claim's own
  // config names (`also`, a balance's two sides). Nothing is inferred from shared elements (Luke: "only showing the relevant branch/branches"). The cards are copies of the
  // page's own, laid out afresh; a click is handed to the real card or chip, so the detail pages, their Back and the chips all behave as on the page.
  var BR = {box:null, key:'', sx:0, sy:0};
  function brTree(){   // the outline's containment, read off the page's spine lines (parent -> child), children in the page's card order
    var p = {}, k = {}, ix = {};
    try{ NODES_SRC.forEach(function(n, i){ ix[n.id] = i; }); CONNECTIONS.forEach(function(e){ if(e[2] === 'spine' && !p[e[1]] && e[0] !== e[1]){ p[e[1]] = e[0]; (k[e[0]] = k[e[0]] || []).push(e[1]); } }); }catch(x){}
    Object.keys(k).forEach(function(id){ k[id].sort(function(a, b){ return (ix[a] || 0) - (ix[b] || 0); }); });
    return {p:p, k:k, ix:ix};
  }
  function brIds(c){
    var T = brTree(), inc = {}, tg = {}, named = [c.c].concat((CL[c.c] && CL[c.c].al) || []);
    named.forEach(function(id){ tg[id] = 1;
      for(var x = id, g = 0; x && g < 40; x = T.p[x], g++) inc[x] = 1;
      (function dn(i, g2){ inc[i] = 1; if(g2 < 40) (T.k[i] || []).forEach(function(j){ dn(j, g2 + 1); }); })(id, 0); });
    return {T:T, inc:inc, tg:tg, named:named};
  }
  function brBuild(c, B){
    var T = B.T, live = {}, roots = [];
    Object.keys(B.inc).forEach(function(id){ if(document.getElementById('node-' + id)) live[id] = 1; });
    if(!live[c.c]) return null;
    Object.keys(live).forEach(function(id){ var x = T.p[id]; while(x && !live[x]) x = T.p[x]; if(!x) roots.push(id); });
    var top = c.c; while(T.p[top]){ var up = T.p[top]; while(up && !live[up]) up = T.p[up]; if(!up) break; top = up; }
    roots.sort(function(a, b){ return (b === top) - (a === top) || (T.ix[a] || 0) - (T.ix[b] || 0); });   // the claim in front's tree on top
    var sec = el('section', 'ex-br'), hd = el('div', 'ex-brh'), vp = el('div', 'ex-brv'), wd = el('div', 'ex-brw'), NS = 'http:' + '//www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
    hd.appendChild(el('b', '', 'In your outline')); var nm = B.named.map(function(id){ var k = card(id); return k ? k.title : ''; }).filter(Boolean);
    hd.appendChild(el('span', '', nm.join(' \u00b7 '))); sec.appendChild(hd);
    svg.setAttribute('class', 'ex-brs'); wd.appendChild(svg); var zs = el('div', 'ex-brz'); zs.appendChild(wd); vp.appendChild(zs); sec.appendChild(vp);
    // zoom: the whole map scales as one picture (cards, text and lines together); the sizer keeps the scrollbars true to the scaled size
    var Z = 1, ZA = 0, ZW = 0, ZH = 0, ZK = 'alto-exam-brz';
    try{ var zv = parseFloat(localStorage.getItem(ZK)); if(zv >= .2 && zv <= 2) Z = zv; }catch(x){}
    var zc = el('span', 'ex-brc'), zb = function(t, ti, f){ var b = el('button', 'ex-btn', t); b.type = 'button'; b.title = ti; b.addEventListener('click', f); zc.appendChild(b); return b; },
        zo = zb('\u2212', 'Zoom out', function(){ zoom(Z / 1.25); }), zf = zb('Fit', 'Fit the whole map in the box', function(){ zoom(fit()); }), zi = zb('+', 'Zoom in', function(){ zoom(Z * 1.25); }), zp = el('span', 'ex-brp', '100%');
    zc.insertBefore(zp, zf); hd.appendChild(zc);
    function zapply(){
      var w = wd.offsetWidth || ZW, h = wd.offsetHeight || ZH;
      if(Z !== ZA){ ZA = Z; wd.style.transform = Z === 1 ? '' : 'scale(' + Z + ')'; zp.textContent = Math.round(Z * 100) + '%'; }
      var sw = Math.round(w * Z) + 'px', sh = Math.round(h * Z) + 'px';
      if(zs.style.width !== sw) zs.style.width = sw; if(zs.style.height !== sh) zs.style.height = sh; }
    function fit(){ var w = wd.offsetWidth, h = wd.offsetHeight; if(!w || !h) return 1; return Math.min(1, (vp.clientWidth - 2) / w, (vp.clientHeight - 2) / h); }
    // zoom to nz keeping the screen point (ax, ay) over the same spot of the picture (default: the middle of the box)
    function zoom(nz, ax, ay){
      nz = Math.max(.2, Math.min(2, Math.round(nz * 1000) / 1000)); if(nz === Z) return;
      var vr = vp.getBoundingClientRect(); if(ax == null){ ax = vr.left + vp.clientWidth / 2; ay = vr.top + vp.clientHeight / 2; }
      var sr = zs.getBoundingClientRect(), wx = (ax - sr.left) / Z, wy = (ay - sr.top) / Z;
      Z = nz; zapply(); try{ localStorage.setItem(ZK, String(Z)); }catch(x){}
      var nr = zs.getBoundingClientRect(); vp.scrollLeft += nr.left + wx * Z - ax; vp.scrollTop += nr.top + wy * Z - ay; }
    sec._zoom = zoom; sec._z = function(){ return Z; };
    // ctrl/cmd + wheel and a trackpad pinch (which the browser reports as ctrl + wheel); Safari's own pinch is a gesture event
    vp.addEventListener('wheel', function(e){ if(!(e.ctrlKey || e.metaKey)) return; e.preventDefault(); zoom(Z * Math.exp(-Math.max(-60, Math.min(60, e.deltaY)) * (e.deltaMode ? .05 : .01)), e.clientX, e.clientY); }, {passive:false});
    var g0 = 1;
    vp.addEventListener('gesturestart', function(e){ e.preventDefault(); g0 = Z; });
    vp.addEventListener('gesturechange', function(e){ e.preventDefault(); zoom(g0 * e.scale, e.clientX, e.clientY); });
    vp.addEventListener('gestureend', function(e){ e.preventDefault(); });
    // two fingers on a touch screen
    var t0 = null;
    function td(t){ return Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY); }
    vp.addEventListener('touchstart', function(e){ if(e.touches.length === 2) t0 = {d:td(e.touches) || 1, z:Z}; else t0 = null; }, {passive:true});
    vp.addEventListener('touchmove', function(e){ if(!t0 || e.touches.length !== 2) return; e.preventDefault(); var t = e.touches; zoom(t0.z * td(t) / t0.d, (t[0].clientX + t[1].clientX) / 2, (t[0].clientY + t[1].clientY) / 2); }, {passive:false});
    ['touchend', 'touchcancel'].forEach(function(n){ vp.addEventListener(n, function(e){ if(e.touches.length < 2) t0 = null; }, {passive:true}); });
    var els = {}, kids = {};
    Object.keys(live).forEach(function(id){
      var src = document.getElementById('node-' + id), k = src.cloneNode(true); k.removeAttribute('id'); k.removeAttribute('style');
      Array.prototype.forEach.call(k.querySelectorAll('[id]'), function(e){ e.removeAttribute('id'); });
      // the card as the outline draws it, chips and all, minus whatever state the page's own copy is in (a filter's dimming, a focus)
      k.classList.remove('focused', 'crisp', 'search-flash');
      Array.prototype.forEach.call(k.querySelectorAll('.node-card'), function(e){ e.classList.remove('dimmed'); e.removeAttribute('style'); });
      k.classList.add('ex-brn'); if(B.tg[id]) k.classList.add('ex-brt'); k.setAttribute('data-bid', id); els[id] = k; wd.appendChild(k);
      var x = T.p[id]; while(x && !live[x]) x = T.p[x]; if(x) (kids[x] = kids[x] || []).push(id); });
    // lay out once it is on screen, and again if a card's height changes (a late font): depth across, a parent centred on its children.
    // Cards are at the outline's own size, never scaled, and each takes the room it really needs
    var ids = Object.keys(els), GX = 30, GY = 14, PAD = 18;
    function deep(id){ var n = 0; (kids[id] || []).forEach(function(k){ n = Math.max(n, deep(k) + 1); }); return n; }
    var cols = 1 + Math.max.apply(null, roots.map(deep));
    function lay(){ if(!vp.clientWidth) return;
    // the outline's card width, a little narrower if that is all it takes to fit the box without scrolling sideways
    var W = Math.max(236, Math.min(270, Math.floor((vp.clientWidth - 2 * PAD - (cols - 1) * GX) / cols))), H = {};
    ids.forEach(function(id){ if(els[id].style.width !== W + 'px') els[id].style.width = W + 'px'; });
    ids.forEach(function(id){ H[id] = els[id].offsetHeight; });
    var sig = W + ':' + ids.map(function(id){ return H[id]; }).join(','), first = !sec._sig;
    if(sig === sec._sig) return; sec._sig = sig;
    var pos = {};
    function stack(ks){ var t = -GY; ks.forEach(function(k){ t += tall(k) + GY; }); return t; }
    function tall(id){ return Math.max(H[id], stack(kids[id] || [])); }
    function put(id, d, top){ var ks = kids[id] || [], all = tall(id), y = top + (all - H[id]) / 2;
      if(ks.length){ var at = top + (all - stack(ks)) / 2;
        ks.forEach(function(k){ put(k, d + 1, at); at += tall(k) + GY; });
        var a = ks[0], z = ks[ks.length - 1]; y = (pos[a].top + H[a] / 2 + pos[z].top + H[z] / 2) / 2 - H[id] / 2; y = Math.max(top, Math.min(y, top + all - H[id])); }
      pos[id] = {x:d, top:Math.round(y)}; }
    var at0 = PAD; roots.forEach(function(r){ put(r, 0, at0); at0 += tall(r) + 2 * GY; });
    var w = PAD * 2 + cols * W + (cols - 1) * GX, h = at0 - 2 * GY + PAD;
    wd.style.width = w + 'px'; wd.style.height = h + 'px'; svg.setAttribute('width', w); svg.setAttribute('height', h); ZW = w; ZH = h; zapply();
    var d = '';
    ids.forEach(function(id){ var q = pos[id], left = PAD + q.x * (W + GX), e = els[id];
      e.style.left = left + 'px'; e.style.top = q.top + 'px';
      (kids[id] || []).forEach(function(k){ var r = pos[k], x1 = left + W, y1 = q.top + H[id] / 2, x2 = PAD + r.x * (W + GX), y2 = r.top + H[k] / 2, mid = x1 + GX / 2, rr = Math.min(12, Math.abs(y2 - y1) / 2), sg = y2 > y1 ? 1 : -1;
        d += Math.abs(y2 - y1) < 1 ? 'M' + x1 + ' ' + y1 + 'H' + x2 : 'M' + x1 + ' ' + y1 + 'H' + (mid - rr) + 'Q' + mid + ' ' + y1 + ' ' + mid + ' ' + (y1 + sg * rr) + 'V' + (y2 - sg * rr) + 'Q' + mid + ' ' + y2 + ' ' + (mid + rr) + ' ' + y2 + 'H' + x2; }); });
    while(svg.firstChild) svg.removeChild(svg.firstChild);
    ['ex-brl', 'ex-brsh'].forEach(function(cl){ var pth = document.createElementNS(NS, 'path'); pth.setAttribute('d', d); pth.setAttribute('class', cl); svg.appendChild(pth); });
    if(!first) return;
    // it opens on the claim in front
    var mr = els[c.c].getBoundingClientRect(), vr = vp.getBoundingClientRect();
    vp.scrollLeft += (mr.left + mr.width / 2) - (vr.left + vr.width / 2); vp.scrollTop += (mr.top + mr.height / 2) - (vr.top + vr.height / 2);
    BR.sx = vp.scrollLeft; BR.sy = vp.scrollTop; }
    if(window.ResizeObserver){ var due = 0, ro = new ResizeObserver(function(){ if(!due) due = requestAnimationFrame(function(){ due = 0; zapply(); lay(); }); });
      ro.observe(vp); ro.observe(wd); ids.forEach(function(id){ ro.observe(els[id]); }); }
    sec._lay = lay;
    // interactive: a click on a card opens its page (as on the outline); a chip is handed to the real chip on the page
    sec.addEventListener('click', function(e){
      var nd = e.target.closest && e.target.closest('.ex-brn'); if(!nd) return;
      var id = nd.getAttribute('data-bid'), src = document.getElementById('node-' + id), b = e.target.closest('button');
      e.stopPropagation(); e.preventDefault(); if(!src) return;
      BR.wait = Date.now();
      if(b && nd.contains(b)){ var path = [], x = b; while(x && x !== nd){ path.unshift(Array.prototype.indexOf.call(x.parentNode.children, x)); x = x.parentNode; }
        var o = src; path.forEach(function(i){ o = o && o.children[i]; }); if(o && o.click){ o.click(); brPage(); return; } }
      try{ window.showDetail('node', id); }catch(x2){}
      brPage();
    }, true);
    vp.addEventListener('scroll', function(){ BR.sx = vp.scrollLeft; BR.sy = vp.scrollTop; }, {passive:true});
    // drag the background to move around it
    var dr = null;
    vp.addEventListener('pointerdown', function(e){ if(e.button || e.pointerType !== 'mouse' || (e.target.closest && e.target.closest('.ex-brn'))) return; dr = {x:e.clientX, y:e.clientY, l:vp.scrollLeft, t:vp.scrollTop}; vp.classList.add('drag'); try{ vp.setPointerCapture(e.pointerId); }catch(x){} });
    vp.addEventListener('pointermove', function(e){ if(!dr) return; vp.scrollLeft = dr.l - (e.clientX - dr.x); vp.scrollTop = dr.t - (e.clientY - dr.y); });
    ['pointerup', 'pointercancel'].forEach(function(t){ vp.addEventListener(t, function(){ dr = null; vp.classList.remove('drag'); }); });
    return sec;
  }
  function brBack(){ if(BR.box && BR.box.isConnected){ var v = BR.box.querySelector('.ex-brv'); if(v){ v.scrollLeft = BR.sx; v.scrollTop = BR.sy; } } }
  function brDraw(c){
    if(!full() || mobile() || !CL[c.c]){ return; }
    var B = brIds(c), key = c.c + '|' + Object.keys(B.inc).sort().join(',');
    if(!BR.box || BR.key !== key){ BR.box = brBuild(c, B); BR.key = key; BR.sx = BR.sy = 0; }
    if(!BR.box) return;
    if(BR.box.parentNode !== body || BR.box !== body.lastChild){ body.appendChild(BR.box); }
    if(BR.box._lay) BR.box._lay();
    brBack();
  }
  // ── Copy outline / Print: every tree, issue by issue (IRAC); considerations in order, "Alternatively," / "On the other hand," ──
  function outline(){
    var L = [], H = [], n = 0, R = reuse();
    function esc(s){ return String(s).replace(/[&<>"]/g, function(m){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]; }); }
    function sideCls(sd){ return sd === 'l' ? ' xl' : sd === 'n' ? ' xn' : ''; }
    function chipCol(q, v){ return (!v.color || v.color === '#8888aa') ? (q[0] === 'env' ? 'var(--env-color,#5a6478)' : q[0] === 'theme' ? 'var(--theme-color,#5a6478)' : '#5a6478') : v.color; }
    // the PDF's chips: elements, then the cases and Restatements in use (left-out ones are dropped, as in Copy outline)
    function chipsH(c, p, si, pk){ var out = '';
      pickChips(c, p, si, true).forEach(function(q){ var v = reg(q[0])[q[1]]; if(!v) return;
        if(q[0] !== 'char' && (off(p, q) || (p.k === 'q' && q[0] !== 'theme'))) return;
        var ri = q[0] !== 'char' ? R['q|' + pk + '|' + q[0] + ':' + q[1]] : null, pg = PG[q[0] + ':' + q[1]], rep = ri && ri.rep;
        out += '<span class="xc' + (q[0] === 'char' ? ' xe' : '') + (rep ? ' xr' : '') + '" style="--cc:' + esc(chipCol(q, v)) + '">' + (q[0] === 'char' ? (v.symbol || '') : '') + esc(v.name)
          + (rep ? ' <i>↑ see above</i>' : pg ? ' <i>p. ' + esc(pg) + '</i>' : '') + '</span>'; });
      return out ? '<div class="xcs">' + out + '</div>' : ''; }
    function noteH(t){ return t && t.trim() ? '<div class="xnote">' + esc(t.trim()).replace(/\n/g, '<br>') + '</div>' : ''; }
    function txOut(c, s, i){ txOut0(c, s, i); if(!c.c || !c.hm) return; var ix = hmIdx(c); if(ix.length && i === ix[ix.length - 1]) hmOut(c, txOut0, L, H, esc); }
    function txOut0(c, s, i){   // text mode: his text box and only the chips he ticked, in the order he ticked them
      var L0 = String.fromCharCode(65 + i), ch = s.k === 'e' ? reg('char')[s.s.e] : null, oc = outcome(c, i), concl = ocTxt(s, oc), sd = oc.k === 'l' || oc.k === 'n' ? oc.k : '';
      var tx = ((c.et || {})[i] || '').trim(), en = ((c.en || {})[i] || '').trim(), ndi = oc.k === 'nd', qs = [];
      if(!ndi) ((c.ck || {})[i] || []).forEach(function(k){ var j = k.indexOf(':'), q = [k.slice(0, j), k.slice(j + 1)], v = reg(q[0])[q[1]]; if(v) qs.push([q, v]); });
      var ap = ndi ? null : argPlan(c, tx, (c.ck || {})[i], (c.ed || {})[i], (c.ef || {})[i], (c.dk || {})[i], '      ', esc);
      L.push('   ' + L0 + '. ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t + ' \u2014 ' + concl);
      H.push('<section class="xel' + sideCls(sd) + (tx || qs.length || ndi ? '' : ' xna') + '" style="--ec:' + esc((ch && ch.color) || '#5a6478') + '"><h3><span class="xl0">' + L0 + '</span>' + (ch && ch.symbol ? ch.symbol : '')
        + esc((s.k === 'd' ? 'Defense: ' : '') + s.s.t) + '<span class="xres">' + esc(concl) + '</span></h3>');
      if(ap){ ap.L.forEach(function(l){ L.push(l); }); H.push(ap.H); }
      else if(tx && !ndi){ L.push('      ' + tx.replace(/\s*\n\s*/g, '\n      ')); H.push(noteH(tx)); }
      if(qs.length && !ap){ L.push('      Cases and Restatements: ' + qs.map(function(x){ var sa = seeAbove(c, x[0][0] + ':' + x[0][1]); return x[1].name + (sa ? ' \u2014 ' + sa : ''); }).join('; '));
        H.push('<div class="xcs">' + qs.map(function(x){ var sa = seeAbove(c, x[0][0] + ':' + x[0][1]); return '<span class="xc' + (sa ? ' xr' : '') + '" style="--cc:' + esc(chipCol(x[0], x[1])) + '">' + esc(x[1].name) + (sa ? ' <i>' + esc(sa) + '</i>' : '') + '</span>'; }).join('') + '</div>'); }
      if(en){ L.push('      Note: ' + en.replace(/\s*\n\s*/g, '\n            ')); H.push(noteH(en)); }
      H.push('</section>');
    }
    S.claims.forEach(function(c){
      var d = CL[c.c]; if(!d) return; n++; migrate(c);
      var okc = prog(c).ok; L.push(n + '. ' + label(c) + (okc ? ' \u2713' : ''));
      H.push('<section class="xcl"><header class="xh"><span class="xnum">' + n + '</span><span class="xpd"><b>' + esc((c.p || '').trim() || 'Plaintiff') + '</b> v. <b>' + esc((c.d || '').trim() || 'Defendant') + '</b></span>'
        + ((c.fo || '').trim() ? '<span class="xfor">for ' + esc(c.fo.trim()) + '</span>' : '')
        + ((c.ev || '').trim() ? '<span class="xfor">event: ' + esc(c.ev.trim()) + '</span>' : '')
        + '<span class="xct" style="--uc:' + esc(d.c || '#5a6478') + '">' + esc(d.t) + (d.u && d.u !== d.t ? ' <small>' + esc(d.u) + '</small>' : '') + '</span>'
        + (okc ? '<span class="xok" title="Complete">\u2713</span>' : ''));
      if((c.th || []).length){ var tl = 'Theory: ' + c.th.map(function(t){ return t.lab + ' — ' + ((stages(c)[t.s] || {s:{}}).s.t || ''); }).join('; ');
        L.push('   ' + tl); H.push('<div class="xth"><b>Theory</b> ' + c.th.map(function(t){ return esc(t.lab) + ' <small>— ' + esc((stages(c)[t.s] || {s:{}}).s.t || '') + '</small>'; }).join('<br>') + '</div>'); }
      if(TXT && (c.tt || '').trim()){ L.push('   Theory: ' + c.tt.trim().replace(/\s*\n\s*/g, '\n           ')); H.push('<div class="xth"><b>Theory</b> ' + esc(c.tt.trim()).replace(/\n/g, '<br>') + '</div>'); }
      H.push('</header>'); topOut(c, L, H, esc, noteH);   // the conclusion and its element list print right after the theory
      stages(c).forEach(function(s, i){
        if(s.k === 'd' && i === d.st.length){ L.push('   Defenses:'); H.push('<div class="xdefh">Defenses</div>'); }
        if(TXT){ txOut(c, s, i); return; }
        var list = inStage(c, i).filter(function(b){ return b.picks.length; }), md = mainsDone(c, i), L0 = String.fromCharCode(65 + i);
        if(ndOf(c, i)) list = [];
        var first = md.length && !ndOf(c, i) ? bres(md[0]) : (list[0] ? bres(list[0]) : null), oc = outcome(c, i), concl = oc.k === 'nd' ? 'Not in dispute' : list.length ? resTitle(first) + (oc.k === 'gap' ? ' (no outcome in your tree)' : '') : '[not analysed]', sd = pickSide(first);
        var more = md.length > 1 ? ' (+' + (md.length - 1) + ' more)' : '', ch = s.k === 'e' ? reg('char')[s.s.e] : null;
        L.push('   ' + L0 + '. ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t + ' — ' + concl + more);
        H.push('<section class="xel' + sideCls(sd) + (list.length || oc.k === 'nd' ? '' : ' xna') + '" style="--ec:' + esc((ch && ch.color) || '#5a6478') + '"><h3><span class="xl0">' + L0 + '</span>' + (ch && ch.symbol ? ch.symbol : '')
          + esc((s.k === 'd' ? 'Defense: ' : '') + s.s.t) + '<span class="xres">' + esc(concl + more) + '</span></h3>');
        body(); var en = ((c.en || {})[i] || '').trim();
        if(list.length && !(oc.k === 's' && list.length === 1)){ var dc = decider(oc); L.push('      Element conclusion: ' + ocTxt(s, oc) + (dc && oc.o ? ' (' + dc + ')' : ''));
          H.push('<div class="xec k-' + oc.k + '"><b>Conclusion</b> ' + esc(ocTxt(s, oc)) + (dc && oc.o ? ' <small>' + esc(dc) + '</small>' : '') + '</div>'); }
        if(en){ L.push('      Note: ' + en.replace(/\s*\n\s*/g, '\n            ')); H.push(noteH(en)); }
        H.push('</section>');
        function body(){
        if(!list.length) return;
        function notes(b, pad){ b.picks.forEach(function(p){ if(p.f && p.f.trim()){ var x = 'Note: ' + p.f.trim().replace(/\s*\n\s*/g, '\n' + pad + '      ');
          L.push(pad + x); H.push(noteH(p.f)); } }); }
        if(list.length === 1 && first && first.k === 's'){ notes(list[0], '      '); return; }   // a skipped stage still prints its notes
        var rule = s.k === 'e' ? s.s.r : '', rr = R['r|' + c.u + '|' + i];
        if(rule && rr && rr.rep) rule = '(see above, ' + rr.rep.where + ')';
        if(rule){ L.push('      Rule: ' + rule); H.push('<div class="xrule' + (rr && rr.rep ? ' xr' : '') + '"><b>Rule</b> ' + esc(rule) + '</div>'); }
        var k = 0;
        list.forEach(function(b){
          var o = bres(b), lead = b.of ? 'On the other hand, ' : (k++ ? 'Alternatively, ' : ''), pad = lead ? '         ' : '      ', auth = [], app = [], nodes = [];
          if(o && o.k === 's'){ notes(b, '      '); return; }
          if(lead) L.push('      ' + lead + resTitle(o));
          if(b.lk) L.push(pad + '(from ' + b.fr + ')');
          if(sideLab(c, b)) L.push(pad + '(' + sideLab(c, b) + ')');
          function cite(q, pk, p){ var nm = chipName(q), ri = R['q|' + pk + '|' + q[0] + ':' + q[1]]; if(!nm || off(p, q)) return;
            var pg = PG[q[0] + ':' + q[1]], t = nm + (ri && ri.rep ? ' (see above)' : pg ? ' (p. ' + pg + ')' : ''); if(!auth.some(function(x){ return x === nm || x.indexOf(nm + ' (') === 0; })) auth.push(t); }
          b.picks.forEach(function(p, pi4){
            var pk = c.u + '|' + b.id + '|' + pi4, rp = R['p|' + pk], rep = rp && rp.rep, nh = '', ns = '';
            if(p.k === 'c'){ var kc = card(p.id); if(kc){ if(rep) app.push(kc.title + ' (see above)'); else if(kc.desc) app.push(kc.desc);
              cardChips(kc).forEach(function(q){ if(q[0] !== 'char') cite(q, pk, p); });
              ns = cardSide(kc); nh = '<div class="xt">' + esc(kc.title) + '</div>' + (rep ? '<div class="xsee">↑ see above · ' + esc(rep.where) + '</div>' : kc.desc ? '<div class="xx">' + esc(kc.desc) + '</div>' : ''); } }
            if(p.k === 'm'){ var mi = mcItem(p); if(mi){ app.push(mi.x.t + ' (' + (mi.col.h || mi.col.s) + ')'); (mi.x.q || []).forEach(function(q){ if(q[0] !== 'char') cite(q, pk, p); });
              ns = pickSide(p); nh = '<div class="xt">' + esc(mi.x.t) + '</div>'; } }
            if(p.k === 'gn') return;
            if(p.k === 'j' && p.dz){ var jn = fname(tnode(p.key, p.n)) || (mcItem(p) || {x:{}}).x.t; app.push(jn + '? → ' + resTitle(p)); nh = '<div class="xq">' + esc(jn + '?') + '</div><div class="xt"><span class="xedge">Jury</span> ' + esc(p.ln ? leanTxt(p.ln) : 'no lean') + '</div>'; }
            else if(p.k === 'j'){ var jq = tnode(p.key, p.n); if(jq){ app.push(jq.t + ' → ' + resTitle(p) + (rep ? ' (see above)' : ''));
              nh = '<div class="xq">' + esc(jq.t) + '</div><div class="xt"><span class="xedge">Jury</span> ' + esc(p.ln ? leanTxt(p.ln) : 'no lean') + '</div>'; } }
            if(p.k === 'q' || p.k === 't'){ var tn = tnode(p.key, p.n), par = tn && tn.p ? tnode(p.key, tn.p) : null;
              if(par && !(passEdge(tn.e) && !isQ(par.t))) app.push(par.t + ' → ' + (passEdge(tn.e) ? 'weighed' : tn.e || tn.t) + (rep ? ' (see above)' : '')); if(p.k === 't' && tn && tn.x && !rep) app.push(tn.x);
              var cons = tn && tn.gd && tn.gd.length && !rep ? 'Considered: ' + tn.gd.map(function(x){ return x[0]; }).join('; ') : '';
              if(cons) app.push(cons);
              (tn && tn.q || []).forEach(function(q){ if(q[0] !== 'char' && (p.k !== 'q' || q[0] === 'theme')) cite(q, pk, p); });
              if(tn){ ns = p.k === 't' ? nodeSide(tn) : ''; nh = (par ? '<div class="xq">' + esc(par.t) + '</div>' : '') + '<div class="xt">' + (par && tn.e ? '<span class="xedge">' + esc(tn.e) + '</span> ' : '') + esc(p.k === 't' || !par ? tn.t : (tn.e ? tn.t : tn.t)) + '</div>'
                + (rep ? '<div class="xsee">↑ see above · ' + esc(rep.where) + '</div>' : p.k === 't' && tn.x ? '<div class="xx">' + esc(tn.x) + '</div>' : '')
                + (cons ? '<div class="xgd">' + esc(cons) + '</div>' : ''); } }
            if(p.f && p.f.trim()) app.push('Note: ' + p.f.trim().replace(/\s*\n\s*/g, '\n' + pad + '      '));
            if(nh) nodes.push('<li class="xnd' + sideCls(ns) + (rep ? ' xr' : '') + '">' + nh + chipsH(c, p, i, pk) + noteH(p.f) + '</li>');
          });
          if(b.gp) Object.keys(b.ga || {}).forEach(function(id){ var e = b.ga[id]; if(!e || !e.f || !e.f.trim()) return;   // the group's prompts he wrote a note on
            app.push(e.t + ' Note: ' + e.f.trim().replace(/\s*\n\s*/g, '\n' + pad + '      ')); nodes.push('<li class="xnd"><div class="xq">' + esc(e.t) + '</div>' + noteH(e.f) + '</li>'); });
          app.forEach(function(x){ L.push(pad + x); });
          if(auth.length) L.push(pad + 'Authorities: ' + auth.join('; '));
          L.push(pad + 'Conclusion: ' + resTitle(o));
          H.push('<div class="xcons' + (b.of ? ' xoth' : '') + '">' + (lead ? '<div class="xlead">' + esc(lead.replace(/, $/, '')) + '</div>' : '') + (b.lk ? '<div class="xfrom">from ' + esc(b.fr) + '</div>' : '') + (sideLab(c, b) ? '<div class="xfrom">' + esc(sideLab(c, b)) + '</div>' : '') + '<ol class="xtree">' + nodes.join('') + '</ol>'
            + '<div class="xconc' + sideCls(pickSide(o)) + '">→ ' + esc(resTitle(o)) + '</div></div>');
        });
        }
      });
      var v = verdict(c);
      H.push('</section>');
      L.push('');
    });
    return {text:L.join('\n').trim() + '\n', html:H.join('')};
  }
  function copy(){
    var t = outline().text; if(!S.claims.length){ toast('No claims yet'); return; }
    function fallback(){ var a = el('textarea'); a.value = t; a.style.cssText = 'position:fixed;left:-9999px;top:0;'; document.body.appendChild(a); a.select();
      var ok = false; try{ ok = document.execCommand('copy'); }catch(e){} a.remove(); toast(ok ? 'Outline copied' : 'Copy blocked: select and copy from Print'); }
    try{ if(navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(function(){ toast('Outline copied'); }, fallback); else fallback(); }catch(e){ fallback(); }
  }
  var PT0 = null;
  function print(){
    if(!S.claims.length){ toast('No claims yet'); return; }
    var p = document.getElementById('alto-exam-print'); if(!p){ p = el('div'); p.id = 'alto-exam-print'; document.body.appendChild(p); }
    if(PT0 === null) PT0 = document.title;      // a second click before the dialog closes keeps the real title
    var t0 = PT0, nm = (t0 || 'Exam').replace(/\s*[–—|-]\s*Alto\s*$/i, '').trim() || 'Exam', dt = new Date();
    p.innerHTML = '<div class="xdoc"><h1>' + nm.replace(/[&<>]/g, '') + ' <span>Exam trees</span></h1><div class="xdate">' + dt.toLocaleDateString() + '</div></div>' + outline().html;
    document.title = nm + ' – Exam trees';
    de.classList.add('ex-printing'); var gone = false, done = function(){ if(gone) return; gone = true; de.classList.remove('ex-printing'); document.title = t0; PT0 = null; window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done); window.print(); setTimeout(function(){ window.addEventListener('focus', done, {once:true}); setTimeout(done, 60000); }, 500);
  }
  // ── the workspace ──
  function dock(open){
    var d = open && !mobile() && !full() && box ? box.offsetWidth : 0, was = de.classList.contains('ex-push');
    function apply(){
      de.classList.toggle('np-docked', d > 0); de.classList.toggle('ex-push', d > 0);
      de.style.setProperty('--np-dock', Math.round(d) + 'px'); de.style.setProperty('--ex-dock', Math.round(d) + 'px');
      if(window._altoAlignInfo) try{ window._altoAlignInfo(); }catch(e){}
    }
    apply();
    // the outline's own width changed: let the page re-measure (the chip bar's arrows, the fly-to and centring read #canvas); the Notes
    // panel's own resize handler clears the shared dock, so it is set again after the page has had its turn
    if(was !== (d > 0) || settle){ try{ window.dispatchEvent(new Event('resize')); }catch(e){} apply(); }
    settle = false;
  }
  var settle = false, W0 = 560, dragB = null;
  function zk(){ var r = box && box.offsetWidth && box.getBoundingClientRect(); return r ? r.width / box.offsetWidth : (parseFloat(getComputedStyle(de).zoom) || 1); }   // visual px per CSS px (the page is zoomed)
  function maxW(){ return Math.max(360, Math.round(window.innerWidth / (zk() || 1) * 0.6)); }
  function setW(w, keep){
    w = Math.max(360, Math.min(maxW(), Math.round(w || W0)));
    box.style.setProperty('--ex-w', w + 'px');
    if(!keep) try{ localStorage.setItem(KEY + ':w', String(w)); }catch(e){}
  }
  function build(){
    if(box) return;
    box = el('aside'); box.id = 'alto-exam'; box.setAttribute('aria-label', 'Exam'); box.setAttribute('data-alto-select', ''); if(TXT) box.classList.add('ex-txt');   // its text selects and copies (select_guard opt-in; Luke 2026-12-05)
    try{ if(window.ResizeObserver){ var rt = 0; new ResizeObserver(function(){ clearTimeout(rt); rt = setTimeout(growAll, 40); }).observe(box); } }catch(e){}   // a text box regrows when its width changes
    var hd = el('div', 'ex-head'); hd.appendChild(el('span', 'ex-h', 'Exam'));
    var cp = el('button', 'ex-btn', 'Copy outline'); cp.type = 'button'; cp.onclick = copy; cp.title = 'Every claim’s tree as an issue-by-issue outline, to paste into your answer';
    var pr = el('button', 'ex-btn ex-pdf', 'Download PDF'); pr.type = 'button'; pr.onclick = print; pr.title = 'Your completed trees as a colour PDF: choose Save as PDF in the print dialog';
    var x = el('button', 'ex-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close Exam'); x.onclick = function(){ setOpen(false); };
    var un = el('button', 'ex-btn ex-ur', '\u21b6'); un.type = 'button'; un.title = 'Undo a step (Esc in the search)'; un.setAttribute('aria-label', 'Undo a step');
    un.onclick = function(){ var c = cur(); if(c && c.br.length) undo(c); else toast('Nothing to undo'); };
    var re = el('button', 'ex-btn ex-ur', '\u21b7'); re.type = 'button'; re.title = 'Redo (\u2318\u21e7Z in the search)'; re.setAttribute('aria-label', 'Redo');
    re.onclick = function(){ var c = cur(); if(c) redo(c); };
    var ex = el('button', 'ex-btn ex-exit', 'Exit exam'); ex.type = 'button'; ex.title = 'Leave Exam Mode: the Notes toggle comes back (your claims are kept)'; ex.onclick = exitExam;
    // full screen (Luke 2026-12-03: "allow exam mode to take over the entire screen"): one toggle, its words say where it goes; kept per viewer
    fsb = el('button', 'ex-btn ex-fs'); fsb.type = 'button'; fsb.onclick = function(){ setFull(!full()); };
        var sv = el('button', 'ex-btn ex-sv', 'Save to file'); sv.type = 'button'; sv.onclick = saveFile; sv.title = 'Download all your claims as a small file: works with no internet, and is your backup';
    var ld = el('button', 'ex-btn ex-ld', 'Load from file'); ld.type = 'button'; ld.title = 'Bring back claims you saved to a file';
    var fi = el('input'); fi.type = 'file'; fi.accept = '.json,application/json'; fi.hidden = true; fi.setAttribute('aria-hidden', 'true'); fi.tabIndex = -1;
    ld.onclick = function(){ fi.value = ''; fi.click(); }; fi.onchange = function(){ var f0 = fi.files && fi.files[0]; fi.value = ''; loadFile(f0); };
    hd.appendChild(un); hd.appendChild(re); hd.appendChild(fsb); hd.appendChild(cp); hd.appendChild(pr); hd.appendChild(sv); hd.appendChild(ld); hd.appendChild(fi); hd.appendChild(ex); hd.appendChild(x);
    wBar = el('div', 'ex-warn'); wBar.setAttribute('role', 'alert'); wBar.hidden = true;
    wBar.appendChild(el('span', 'ex-wd', 'Your work isn\u2019t being saved on this device. Use Save to file now.'));
    var wb = el('button', 'ex-btn ex-wb', 'Save to file'); wb.type = 'button'; wb.onclick = saveFile; wBar.appendChild(wb);
    var ask = el('div', 'ex-ask'); ask.hidden = true; ask.setAttribute('role', 'alert');
    var hint = el('div', 'ex-hint'); hint.hidden = true; hint.appendChild(el('span', 'ex-wd', 'Opened a different copy? Use Load from file to bring your work back.'));
    var hx = el('button', 'ex-btn ex-wb', 'Got it'); hx.type = 'button'; hint.appendChild(hx);
    hx.onclick = function(){ hint.hidden = true; try{ localStorage.setItem(KEY + ':hint', '1'); }catch(e){} };
    tabsEl = el('div', 'ex-tabs'); tabsEl.setAttribute('role', 'tablist');
    body = el('div', 'ex-body');
    box.appendChild(hd); box.appendChild(wBar); box.appendChild(ask); box.appendChild(hint); swpEl = sweepEl(); box.appendChild(swpEl); box.appendChild(tabsEl); box.appendChild(body); box.appendChild(el('div', 'ex-toast')); warn();
    // desktop: drag the left edge to resize (360 px to 60% of the window, kept for this file); the tab on it tucks the panel away
    var rz = el('div', 'ex-rz'); rz.setAttribute('role', 'separator'); rz.setAttribute('aria-orientation', 'vertical'); rz.title = 'Drag to resize';
    var tuck = el('button', 'ex-tuck', '\u203a'); tuck.type = 'button'; tuck.title = 'Tuck Exam away (your trees stay)'; tuck.setAttribute('aria-label', 'Tuck Exam away');
    tuck.onclick = function(){ setOpen(false); };
    var drag = null;
    rz.addEventListener('pointerdown', function(e){ drag = {x:e.clientX, w:box.offsetWidth, k:zk()}; try{ rz.setPointerCapture(e.pointerId); }catch(x){} de.classList.add('ex-drag'); e.preventDefault(); });
    rz.addEventListener('pointermove', function(e){ if(!drag) return; setW(drag.w + (drag.x - e.clientX) / (drag.k || 1), true); dock(true); });
    function end(){ if(!drag) return; drag = null; de.classList.remove('ex-drag'); setW(box.offsetWidth); settle = true; dock(true); }
    rz.addEventListener('pointerup', end); rz.addEventListener('pointercancel', end);
    rz.addEventListener('dblclick', function(){ setW(W0); settle = true; dock(true); });
    box.appendChild(rz); box.appendChild(tuck);
    var sw = 0; try{ sw = parseFloat(localStorage.getItem(KEY + ':w')) || 0; }catch(e){}
    // a phone: a chip's page needs the whole screen, so the sheet tucks to its pill and comes back, as it was, when the page closes
    box.addEventListener('click', function(e){ var c = e.target.closest && e.target.closest('.ex-chip[onclick]');
      if(c && (mobile() || full()) && !(e.target.closest && e.target.closest('.ex-ck,.ex-up'))) tuckForPage(); });
    box.addEventListener('keydown', function(e){ if(!(e.target.closest && e.target.closest('.ex-search,.ex-done')) && keys(e, cur())){ e.preventDefault(); return; } });
    box.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !(e.target.closest && e.target.closest('.ex-search,.ex-done'))){ e.stopPropagation(); if(e.target.blur) e.target.blur(); } });
    document.body.appendChild(box); setW(sw || W0, true);
    var pill = el('button', '', 'Exam'); pill.id = 'alto-exam-pill'; pill.type = 'button'; pill.onclick = function(){ setOpen(true); }; document.body.appendChild(pill);
  }
  // Reopening (the rail tab, the pill, coming back from a chip's page) shows the panel exactly as it was: same claim, scroll, focus,
  // notes, width; only the first opening of the page draws it.
  var swpEl = null, drawn = false, keepY = 0, keepF = null, fsb = null;
  function tuckForPage(){ brLeave(false); keepY = body.scrollTop; keepF = document.activeElement; de.classList.add('alto-exam-min'); de.classList.remove('alto-exam-open'); }
  // a click in the branch outline (Luke 2026-12-10: "only take up the outline box and have an easy button to get back"): once its page is up
  // (a chip may open it a moment later), the page's own detail view is moved into the box, over the outline, with a Back bar. Links and chips
  // inside it open the next page in the same box; Back (or Esc) steps back one, then to the outline, which stays as it was underneath.
  function brPage(){ var dp = document.getElementById('detail-page');
    if(!BR.wait || Date.now() - BR.wait > 1500 || !full() || !de.classList.contains('alto-exam-open') || !dp || !dp.classList.contains('visible')) return;
    BR.wait = 0; brEnter(dp); }
  function brIdx(){ try{ return window._altoNav.state().idx; }catch(e){ return null; } }
  function brEnter(dp){
    if(BR.page || !BR.box || !BR.box.isConnected) return;
    var vp = BR.box.querySelector('.ex-brv'), host = el('div', 'ex-brd'), bar = el('div', 'ex-brbar'), bk = el('button', 'ex-btn ex-brback', '\u2190 Back to outline'), y = body.scrollTop;
    var cur0 = cur(), idx = brIdx();
    BR.page = {host:host, dp:dp, home:dp.parentNode, next:dp.nextSibling, cc:cur0 && cur0.c, base:idx === null ? null : idx - 1, bk:bk};
    bk.type = 'button'; bk.onclick = brStep; bar.appendChild(bk); host.appendChild(bar);
    vp.style.minHeight = Math.round(Math.min(520, window.innerHeight * .7)) + 'px';
    BR.box.classList.add('ex-brin'); BR.box.appendChild(host); host.style.top = vp.offsetTop + 'px'; host.style.height = vp.offsetHeight + 'px';
    host.appendChild(dp); dp.scrollTop = 0; body.scrollTop = y; brBack();
    // the whole box on screen, its Back button first
    var r = host.getBoundingClientRect(), v = body.getBoundingClientRect(); if(r.bottom > v.bottom || r.top < v.top) host.scrollIntoView({block:'nearest'});
    BR.page.mo = new MutationObserver(brLabel); var dc = document.getElementById('detail-content'); if(dc) BR.page.mo.observe(dc, {childList:true});
  }
  function brDeep(){ var i = brIdx(), P = BR.page; return P && P.base !== null && i !== null ? i - P.base : 1; }
  function brLabel(){ var P = BR.page; if(!P) return; var t = brDeep() > 1 ? '\u2190 Back' : '\u2190 Back to outline'; if(P.bk.textContent !== t) P.bk.textContent = t; P.dp.scrollTop = 0; }
  function brStep(){ if(!BR.page) return; if(BR.page.base !== null && brDeep() >= 1) window.history.back(); else window.showTimeline(); }
  // put the page back where it lives; `away`: also close it (the outline is what's showing again)
  function brLeave(away){
    var P = BR.page; if(!P) return; BR.page = null;
    if(P.mo) P.mo.disconnect();
    P.home.insertBefore(P.dp, P.next && P.next.parentNode === P.home ? P.next : null); P.host.remove();
    if(BR.box){ BR.box.classList.remove('ex-brin'); var v = BR.box.querySelector('.ex-brv'); if(v) v.style.minHeight = ''; brBack(); }
    if(away && P.dp.classList.contains('visible')) try{ window.showTimeline(); }catch(e){}
  }
  var FS_IN = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 6V2.5H6M10 2.5h3.5V6M13.5 10v3.5H10M6 13.5H2.5V10" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var FS_OUT = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6 2.5V6H2.5M13.5 6H10V2.5M10 13.5V10h3.5M2.5 10H6v3.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function full(){ return de.classList.contains('ex-full'); }
  function setFull(on, keep){
    if(full() !== !!on) de.classList.toggle('ex-full', !!on);
    if(fsb){ var h = (on ? FS_OUT : FS_IN) + '<span>' + (on ? 'Side panel' : 'Full screen') + '</span>'; if(fsb.innerHTML !== h) fsb.innerHTML = h;
      fsb.title = on ? 'Back to the side panel beside your outline' : 'Exam over the whole screen (your outline is a click away: Side panel)'; fsb.setAttribute('aria-pressed', on ? 'true' : 'false'); }
    if(!on) brLeave(true);
    if(!keep) try{ if(on) localStorage.setItem(KEY + ':full', '1'); else localStorage.removeItem(KEY + ':full'); }catch(e){}
    if(de.classList.contains('alto-exam-open')){ settle = true; dock(true); if(body){ colView(); var bc = cur(); if(bc) brDraw(bc); } }
  }
  function setOpen(on){
    build(); if(!S) load();
    if(!on) brLeave(true);
    if(on){ var wf = false; try{ wf = localStorage.getItem(KEY + ':full') === '1'; }catch(e){} setFull(wf, true); }
    var wasMin = de.classList.contains('alto-exam-min');
    de.classList.toggle('alto-exam-open', !!on); de.classList.remove('alto-exam-min');
    var t = document.getElementById('exam-toggle'); if(t) t.setAttribute('aria-pressed', on ? 'true' : 'false');
    if(on){ closeNotes();
      if(!drawn){ drawn = true; if(!S.cur && S.claims.length) S.cur = S.claims[S.claims.length - 1].u; draw(!mobile()); }
      var hn = box.querySelector('.ex-hint'), seen = false; try{ seen = !!localStorage.getItem(KEY + ':hint'); }catch(e){}
      if(hn) hn.hidden = !(!S.claims.length && fileProto() === 'file:' && !seen);   // a downloaded copy with nothing in it: maybe the work is in another copy (Luke 2026-12-11)
      else if(wasMin){ body.scrollTop = keepY; brBack(); if(keepF && keepF.isConnected) try{ keepF.focus({preventScroll:true}); }catch(e){} } }
    if(on) setTimeout(growAll, 0);
    dock(on); if(on) setTimeout(function(){ if(de.classList.contains('alto-exam-open')) dock(true); }, 450);
    try{ sessionStorage.setItem(KEY + ':open', on ? '1' : ''); }catch(e){}
  }
  function tipLines(c){ var k = c.getAttribute && c.getAttribute('data-k'), out = [];
    if(!k || !(c.closest && c.closest('#alto-exam'))) return out;
    var u = c.getAttribute('data-used'); if(u) out.push('\u2713 used in ' + u);
    return out; }
  window._altoExamHas = function(c){ return tipLines(c).length > 0; };
  window._altoExamTip = function(c, b){ tipLines(c).forEach(function(t, i){ var d = document.createElement('div'); d.className = 'alto-sum-t ex-tipl'; d.textContent = t; b.appendChild(d); }); };   // right after the name and summary (chip_card's fill adds the key and the pointer after)
  // a duplicated claim's flagged elements (c.rc) do not count as decided until touched (recs P10); wrapped here so the patches that rewrite prog() keep their anchor
  prog = (function(p0){ return function(c){ var g = p0(c); if(!(c && c.rc)) return g; var back = 0;
    stages(c).forEach(function(s, i){ if(c.rc[i] && decided(outcome(c, i))) back++; }); if(!back) return g; return {n:g.n - back, t:g.t, ok:false}; }; })(prog);
  // another harm's elements count toward the claim's bubble (recs P1)
  prog = (function(p0){ return function(c){ var g = p0(c); if(!(c && c.hm && c.hm.length) || !TXT) return g; var ix = hmIdx(c), n = g.n, t = g.t; hmFix(c);
    c.hm.forEach(function(h){ ix.forEach(function(i){ t++; if(decided(outcome(h, i))) n++; }); }); return {n:n, t:t, ok:t > 0 && n === t && g.ok !== false}; }; })(prog);
  window._altoExam = {enter:function(){ enterExam(); }, exit:function(){ exitExam(); }, open:function(){ setOpen(true); }, close:function(){ setOpen(false); }, outline:function(){ if(!S) load(); return outline().text; }};
  // Exam lives in the Notes panel (Luke 2026-12-03): a third mode after Notes and Freewrite. Chosen, it sticks for this file (the right
  // rail's Notes toggle reads "Exam" and opens Exam) until he exits Exam Mode; exiting gives back the Notes toggle and his last mode.
  var SKEY = KEY + ':exam';
  function sticky(){ try{ return localStorage.getItem(SKEY) === '1'; }catch(e){ return false; } }
  function setSticky(on){ try{ if(on) localStorage.setItem(SKEY, '1'); else localStorage.removeItem(SKEY); }catch(e){} relabel(); }
  function relabel(){
    var t = document.getElementById('notes-toggle'); if(!t) return;
    var on = sticky();
    (function walk(n){ for(var c = n.firstChild; c; c = c.nextSibling){ if(c.nodeType === 3){
        if(on && /notes/i.test(c.nodeValue)){ c.__exOrig = c.nodeValue; c.nodeValue = c.nodeValue.replace(/notes/i, function(m){ return m === 'NOTES' ? 'EXAM' : m === 'notes' ? 'exam' : 'Exam'; }); }
        else if(!on && c.__exOrig != null){ c.nodeValue = c.__exOrig; c.__exOrig = null; } }
      else if(c.nodeType === 1 && c.tagName !== 'svg') walk(c); } })(t);
    t.classList.toggle('ex-on', on); t.setAttribute('aria-label', on ? 'Exam' : 'Notes'); if(on) t.title = 'Exam'; else t.removeAttribute('title');
  }
  function closeNotes(){ var np = document.getElementById('notes-panel'); if(!np || !np.classList.contains('open')) return;
    var x = document.getElementById('notes-close'); if(x) x.click(); else if(window.toggleNotes) try{ window.toggleNotes(); }catch(e){} }
  function enterExam(){ setSticky(true); closeNotes(); setOpen(true); }
  function exitExam(){ setSticky(false); setOpen(false); setTimeout(function(){ var np = document.getElementById('notes-panel'); if(window.toggleNotes && !(np && np.classList.contains('open'))) try{ window.toggleNotes(); }catch(e){} }, 0); }
  function seg(){
    var g = document.getElementById('fw-seg'); if(!g || g.querySelector('[data-m=ex]')) return;
    var b = el('button', '', 'Exam'); b.type = 'button'; b.setAttribute('role', 'tab'); b.setAttribute('data-m', 'ex'); b.setAttribute('aria-selected', 'false');
    b.title = 'Exam: build a decision tree for each claim in a hypo';
    b.addEventListener('click', function(e){ e.stopPropagation(); enterExam(); }); g.appendChild(b);
  }
  function tab(){ seg(); relabel(); }
  function start(){
    tab(); setTimeout(tab, 900);
    restoreCopy();
    // every change already saves; on leaving, write again only if the last write failed (never over what another tab may have saved)
    window.addEventListener('pagehide', function(){ if(!lsOK) persist(false); });
    // two tabs on one outline: each adopts the other's saves at once, so neither writes back an old copy over the other (Luke 2026-12-14: "I don't want … all my claims are gone")
    window.addEventListener('storage', function(e){ if(e.key !== KEY || e.newValue == null) return; var St = null; try{ St = JSON.parse(e.newValue); }catch(x){ return; }
      if(!St || !Array.isArray(St.claims) || (St.t || 0) < ((S && S.t) || 0)) return; norm(St); if(drawn) draw(false);
      if(box && !box.hidden && !TWO){ TWO = 1; toast('This outline is open in another tab too: your work is kept in both, but use just one'); } });
    document.addEventListener('visibilitychange', function(){ if(document.visibilityState === 'hidden' && !lsOK) persist(false); });
    // while Exam is his mode, the Notes toggle is the Exam toggle
    document.addEventListener('click', function(e){ var t = e.target.closest && e.target.closest('#notes-toggle');
      if(t && sticky()){ e.preventDefault(); e.stopPropagation(); setOpen(!de.classList.contains('alto-exam-open')); } }, true);
    window.addEventListener('resize', function(e){ if(de.classList.contains('alto-exam-open') && e.isTrusted){ if(!mobile() && box.offsetWidth > maxW()) setW(maxW(), true); requestAnimationFrame(function(){ dock(true); }); } });
    // the Notes panel and Exam share the right edge: opening one closes the other
    var dp = document.getElementById('detail-page');
    if(dp) new MutationObserver(function(){ if(BR.page){ if(!dp.classList.contains('visible')) brLeave(false); } else if(de.classList.contains('alto-exam-min') && getComputedStyle(dp).display === 'none') setOpen(true); else brPage(); })
      .observe(dp, {attributes:true, attributeFilter:['class', 'style']});
    window.addEventListener('keydown', function(e){ if(e.key !== 'Escape' || !BR.page || (e.target.closest && e.target.closest('input,textarea,[contenteditable=true]'))) return; e.preventDefault(); e.stopPropagation(); brStep(); }, true);
    var np = document.getElementById('notes-panel');
    if(np) new MutationObserver(function(){ seg(); if(np.classList.contains('open') && de.classList.contains('alto-exam-open')) setOpen(false); }).observe(np, {attributes:true, attributeFilter:['class']});
    try{ if(sessionStorage.getItem(KEY + ':open')) setOpen(true); }catch(e){}
  }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(start, 0); }); else setTimeout(start, 0);
  window.addEventListener('load', tab);
})();
</script>"""
