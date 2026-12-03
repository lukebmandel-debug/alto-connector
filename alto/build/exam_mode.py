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

from .sanitize import js_json

_STOP = {"with", "from", "that", "this", "into", "their", "what", "when", "does", "your", "only", "more", "than", "them", "have"}
_SCOPE_END = re.compile(r"\s*:\s*(how to decide|met or not)\s*$", re.I)
_DEFENSES = re.compile(r"^\s*defen[cs]es?\b", re.I)
MAX_CLAIMS = 40


def _stems(s: str) -> set:
    return {w[:4] for w in re.findall(r"[a-z]+", (s or "").lower()) if len(w) >= 4 and w not in _STOP}


def _g(o, k, d=None):
    return o.get(k, d) if isinstance(o, dict) else getattr(o, k, d)


def check(exam) -> None:
    """Shape only (brief validation); card ids are checked against the nodes by the tool and skipped at build."""
    from .brief import BriefError
    if exam is None:
        return
    if not isinstance(exam, dict) or not isinstance(exam.get("claims"), list) or not 1 <= len(exam["claims"]) <= MAX_CLAIMS:
        raise BriefError(f"exam: {{claims: [{{card, elements?, defenses?}}]}} with 1-{MAX_CLAIMS} claims")
    for c in exam["claims"]:
        if not isinstance(c, dict) or not isinstance(c.get("card"), str) or not c["card"]:
            raise BriefError("exam.claims: each claim is {card: node id, elements?: [chip ids], defenses?: [node ids]}")
        for k in ("elements", "defenses"):
            if k in c and not (isinstance(c[k], list) and all(isinstance(x, str) for x in c[k]) and len(c[k]) <= 30):
                raise BriefError(f"exam.claims {c['card']}: {k} is a list of ids")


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

    def ctx(n):
        p = by.get(n.parent)
        return p.title if p is not None else ""

    # an element's trees, by the section's heading (before ": how to decide")
    trees = {}
    for e in brief.entities:
        for i, s in enumerate(e.sections or []):
            if getattr(s, "tree", None) and (s.tree or {}).get("nodes"):
                scope = _SCOPE_END.sub("", s.h or "").strip() or e.name
                trees.setdefault(e.id, []).append((f"c-{e.id}-{i}", scope, _stems(scope)))
    # chips only one unit uses come first in a claim's checklist (Defect before Duty)
    units_of: dict = {}
    for n in nodes:
        for c in n.entity_ids or []:
            units_of.setdefault(c, set()).add(n.act)

    wanted = [c for c in exam.get("claims") or [] if c.get("card") in by]
    claims = []
    for spec in wanted:
        card = by[spec["card"]]
        anc = chain(card)
        if spec.get("elements"):
            els = [x for x in spec["elements"] if x in ents]
        else:
            els = list(card.entity_ids or [])
            if anc and anc[0].parent:      # the parent, unless it is a unit's top card
                els += [x for x in anc[0].entity_ids or [] if x not in els]
            els = sorted((x for x in dict.fromkeys(els) if x in ents),
                         key=lambda x: (len(units_of.get(x, ())) != 1, eorder[x]))
        sibs = [by[c["card"]] for c in wanted if c["card"] != card.id and by[c["card"]].parent == card.parent]
        mine = _stems(card.title) | set().union(*(_stems(a.title) for a in anc)) if anc else _stems(card.title)
        clash = set().union(*(_stems(s.title) for s in sibs)) - mine if sibs else set()
        inside = [n for n in under(card)]
        stages = []
        for el in els:
            pick, levels = [], [card] + anc
            for li, lv in enumerate(levels):
                own = _stems(lv.title)
                if not own:
                    continue
                cand = [(len(own & st) / len(own), k, sc) for k, sc, st in trees.get(el, []) if own & st
                        and not (li and clash & st)]
                if cand:
                    top = max(c[0] for c in cand)
                    pick = [[k, sc] for s_, k, sc in cand if s_ == top]
                    break
            cards = [[n.id, ctx(n)] for n in inside if side(n) and el in (n.entity_ids or [])]
            stages.append({"e": el, "t": ents[el].name, "r": (ents[el].summary or "").strip(), "tr": pick, "cd": cards})
        dfs = []
        groups = [by[x] for x in spec.get("defenses") or [] if x in by]
        if not groups:
            for n in inside:
                if _DEFENSES.match(n.title or ""):
                    groups += kids.get(n.id, [])
        for gnode in groups:
            cards = [[n.id, ctx(n)] for n in ([gnode] + under(gnode)) if side(n)]
            if cards:
                dfs.append({"g": gnode.id, "t": gnode.title, "cd": cards})
        act = brief.acts[card.act] if 0 <= card.act < len(brief.acts) else None
        claims.append({"id": card.id, "t": card.title, "u": act.short if act else "", "c": act.color if act else "",
                       "st": stages, "df": dfs})
    if not claims:
        return None
    names = [_g(v, "name") for v in (_g(flt, "values") or [])] if flt else []
    pages = {}
    for ai, ax in enumerate((brief.axes or [])[:2]):
        kind = ("env", "theme")[ai]
        for v in ax.values:
            p = str((getattr(v, "cite", None) or {}).get("p") or "").strip()
            if not p:
                m = re.search(r"casebookconnect\.com/[^\"'\s]*#page-(\d+)", " ".join((sec.t or "") for sec in v.sections or []))
                p = m.group(1) if m else ""
            if p:
                pages[kind + ":" + v.id] = p
    return {"tl": brief.timeline_id, "sides": names[:2], "fv": fvals[:2], "pg": pages, "claims": claims}


def block(brief, nodes) -> str:
    """The Exam workspace (data, style, script) on a page that has Exam Mode on; nothing otherwise."""
    t = table(brief, nodes) if brief is not None else None
    if not t:
        return ""
    return ("<script>window._ALTO_EXAM=" + js_json(t, separators=(",", ":")) + ";</script>\n" + CSS + _lean(JS) + "\n")


def _lean(js: str) -> str:
    return "\n".join(l for l in js.split("\n") if not l.strip().startswith("//"))


CSS = r"""<style id="alto-exam-css">
#exam-toggle{width:34px;box-sizing:border-box;display:flex;align-items:center;justify-content:center;padding:12px 0;writing-mode:vertical-rl;font-size:11px;letter-spacing:.08em;
  color:var(--muted);background:var(--card-glass-bg,var(--surface));-webkit-backdrop-filter:blur(18px) saturate(190%);backdrop-filter:blur(18px) saturate(190%);
  border:1px solid var(--border);border-right:none;border-radius:6px 0 0 6px;cursor:pointer;font-family:inherit;}
#exam-toggle:hover,#exam-toggle[aria-pressed=true]{color:var(--text);border-color:var(--muted);}
html.alto-exam-open:not(.mobile) #exam-toggle{opacity:0;pointer-events:none;}
#alto-exam{position:fixed;z-index:9000;top:0;right:0;bottom:0;width:var(--ex-w,560px);box-sizing:border-box;display:none;flex-direction:column;
  background:var(--surface,#fff);
  border-left:1px solid var(--border);box-shadow:-12px 0 32px rgba(0,0,0,.14);color:var(--text);font:14px/1.42 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;}
html.alto-exam-open #alto-exam{display:flex;}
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
.ex-x{width:30px;height:30px;padding:0;border-radius:50%;border:1px solid var(--border);background:transparent;font-size:16px !important;line-height:1;}
html.mobile .ex-btn{padding:9px 13px;font-size:13px !important;}
html.mobile .ex-x{width:38px;height:38px;}
.ex-tabs{display:flex;gap:6px;padding:0 12px 10px 16px;overflow-x:auto;scrollbar-width:none;border-bottom:1px solid var(--border);flex:none;}
.ex-tabs::-webkit-scrollbar{display:none;}
.ex-tab{flex:none;max-width:240px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12.5px !important;padding:6px 11px;border-radius:10px;
  border:1px solid var(--border);background:transparent;border-left:3px solid var(--exc,var(--border));}
.ex-tab[aria-selected=true]{background:var(--surface);font-weight:600;border-color:var(--muted);border-left-color:var(--exc,var(--muted));}
.ex-tab.ex-new{border-style:dashed;border-left-width:1px;color:var(--muted);}
.ex-body{flex:1;overflow-y:auto;overscroll-behavior:contain;-webkit-overflow-scrolling:touch;padding:12px 14px 40px 16px;}
.ex-claim{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 6px;margin:2px 0 6px;font-size:16px;font-weight:600;}
.ex-claim input{font:inherit;color:inherit;width:6.5em;min-width:3em;padding:1px 5px;border:1px dashed var(--border);border-radius:6px;background:transparent;}
.ex-claim .ex-ct{color:var(--exc,var(--text));}
.ex-del{margin-left:auto;font-size:11.5px !important;border:0;background:none;color:var(--muted);padding:2px 4px;}
.ex-del.sure{color:#c0392b;font-weight:600;}
.ex-tally{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 12px;}
.ex-tally span{font-size:11px;padding:2px 7px;border-radius:999px;border:1px solid var(--border);color:var(--muted);}
.ex-tally .l{color:#1e8e4e;border-color:color-mix(in srgb,#1e8e4e 45%,transparent);}
.ex-tally .n{color:#c0392b;border-color:color-mix(in srgb,#c0392b 45%,transparent);}
.ex-tally .cur{color:var(--text);border-color:var(--text);}
.ex-stage{position:relative;padding:0 0 14px 22px;}
.ex-stage::before{content:"";position:absolute;left:6px;top:20px;bottom:0;width:1.5px;background:color-mix(in srgb,var(--text) 22%,transparent);}
.ex-stage:last-child::before{display:none;}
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
html.dark .ex-node.l .ex-t,html.dark .ex-tally .l{color:#5fd391;} html.dark .ex-node.n .ex-t,html.dark .ex-tally .n{color:#ff8a7a;}
.ex-x2{font-size:12.5px;color:var(--muted);margin-top:3px;}
.ex-chips{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;}
.ex-chip{display:inline-flex;align-items:center;gap:4px;font-size:11.5px;line-height:1.25;padding:2px 8px;border-radius:999px;border:1px solid;cursor:pointer;max-width:100%;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.ex-chip svg{width:11px;height:11px;flex:none;}
.ex-row{display:flex;align-items:stretch;gap:8px;margin:0 0 6px;}
.ex-row>.ex-node{flex:1 1 auto;min-width:0;margin:0;}
.ex-note{flex:0 0 172px;box-sizing:border-box;min-height:34px;resize:none;overflow:hidden;font:inherit;font-size:12.5px;line-height:1.38;color:inherit;padding:6px 8px;border-radius:10px;
  border:1px dashed var(--border);background:color-mix(in srgb,#ffd84d 9%,transparent);}
html.dark .ex-note{background:color-mix(in srgb,#ffd84d 6%,transparent);}
html.mobile .ex-row{flex-direction:column;gap:4px;}
html.mobile .ex-note{flex:none;width:100%;font-size:16px;}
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
.ex-ck.on{background:currentColor;-webkit-text-fill-color:#fff;}
.ex-ck.used:not(.on){border-style:dashed;}
.ex-o .ex-ck{width:11px;height:11px;font-size:8px;cursor:default;}
html.mobile .ex-ck{width:17px;height:17px;font-size:11px;}
.ex-mv{display:none;gap:4px;margin-left:6px;}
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
.ex-opts{list-style:none;margin:4px 0 0;padding:0;max-height:min(48vh,440px);overflow-y:auto;overscroll-behavior:contain;}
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
.ex-none{font-size:12.5px;color:var(--muted);padding:8px 6px;}
.ex-done{font-size:13px;color:var(--muted);padding:6px 0 0;}
.ex-empty{color:var(--muted);font-size:13.5px;padding:18px 4px;}
.ex-toast{position:absolute;left:50%;bottom:18px;transform:translateX(-50%);background:var(--text);color:var(--bg,#fff);font-size:12.5px;padding:7px 13px;border-radius:999px;opacity:0;transition:opacity .2s;pointer-events:none;}
.ex-toast.on{opacity:.92;}
#alto-exam-pill{display:none;position:fixed;z-index:8999;right:12px;bottom:calc(60px + env(safe-area-inset-bottom,0px));font:600 13px -apple-system,system-ui,sans-serif;padding:10px 15px;border-radius:999px;
  border:1px solid var(--border);background:var(--card-glass-bg,var(--surface));-webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px);color:var(--text);box-shadow:0 6px 18px rgba(0,0,0,.18);}
html.mobile.alto-exam-min #alto-exam-pill{display:block;}
/* Retro: square, ink lines; Holo: the glass rim */
html.alto-retro #alto-exam{border-radius:0;box-shadow:none;}
html.alto-retro :is(.ex-act,.ex-node,.ex-pick,.ex-tab,.ex-search,.ex-note,.ex-btn,.ex-o,.ex-chip,.ex-x){border-radius:0 !important;}
html.alto-holo #alto-exam{border-left-color:var(--ho-ac,var(--border));box-shadow:-1px 0 0 var(--ho-ac,transparent),-14px 0 36px rgba(0,0,0,.25);}
html.alto-holo :is(.ex-pick){border-color:var(--ho-ac,var(--muted));}
/* print: the outline of every claim, nothing else */
#alto-exam-print{display:none;}
@media print{
  html.ex-printing body>*:not(#alto-exam-print){display:none !important;}
  html.ex-printing #alto-exam-print{display:block !important;position:static;color:#000;background:#fff;font:11pt/1.4 Georgia,serif;}
  #alto-exam-print h2{font-size:13pt;margin:14pt 0 4pt;} #alto-exam-print h3{font-size:11pt;margin:8pt 0 2pt;}
  #alto-exam-print p{margin:1pt 0 1pt 14pt;} #alto-exam-print .l{color:#145c32;} #alto-exam-print .n{color:#8e2318;}
}
</style>
"""

JS = r"""<script id="alto-exam-js">
(function(){
  var X = window._ALTO_EXAM; if(!X || !X.claims) return;
  var de = document.documentElement, KEY = 'alto-exam:' + (X.tl || ''), CL = {}, S, box, body, tabsEl, sel = 0, opts = [], toastT = 0;
  X.claims.forEach(function(c){ CL[c.id] = c; });
  var PRO = (X.sides && X.sides[0]) || 'Liable', CON = (X.sides && X.sides[1]) || 'Not Liable';
  function mobile(){ return de.classList.contains('mobile'); }
  function el(tag, cls, txt){ var e = document.createElement(tag); if(cls) e.className = cls; if(txt != null) e.textContent = txt; return e; }
  // ── saved on this device only ──
  function load(){ try{ S = JSON.parse(localStorage.getItem(KEY) || 'null'); }catch(e){ S = null; }
    if(!S || !Array.isArray(S.claims)) S = {v:1, cur:null, claims:[]};
    S.claims = S.claims.filter(function(c){ return c && CL[c.c]; }); S.claims.forEach(migrate); }
  function save(){ try{ localStorage.setItem(KEY, JSON.stringify(S)); }catch(e){} }
  function cur(){ for(var i = 0; i < S.claims.length; i++) if(S.claims[i].u === S.cur) return S.claims[i]; return null; }
  // ── the page's own data ──
  function card(id){ try{ for(var i = 0; i < NODES_SRC.length; i++) if(NODES_SRC[i].id === id) return NODES_SRC[i]; }catch(e){} return null; }
  function tree(k){ return (window._ALTO_DT || {})[k] || null; }
  function tnode(k, id){ var t = tree(k); if(!t) return null; for(var i = 0; i < t.n.length; i++) if(t.n[i].i === id) return t.n[i]; return null; }
  function kidsOf(k, id){ var t = tree(k); return t ? t.n.filter(function(n){ return (n.p || null) === (id || null); }) : []; }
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
  var PG = X.pg || {}, USED = {};
  function off(p, q){ return !!(p && p.x && p.x.indexOf(q[0] + ':' + q[1]) >= 0); }
  // a case or Restatement in a step: in (the default, ✓) or faded out; Luke 2026-12-02
  function toggle(p, k){ p.x = p.x || []; var i = p.x.indexOf(k); if(i >= 0) p.x.splice(i, 1); else p.x.push(k); if(!p.x.length) delete p.x;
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
    var src = p.k === 'c' ? cardChips(card(p.id)) : p.k === 't' || p.k === 'q' ? ((tnode(p.key, p.n) || {}).q || []) : [];
    if(withEl){ if(st && st.k === 'e') add(['char', st.s.e]); src.forEach(function(x){ if(x[0] === 'char') add(x); }); }
    src.forEach(function(x){ if(x[0] !== 'char') add(x); });
    return q;
  }
  // the answer's order: claims as ordered, stages, considerations (each then its other side), steps. The first use of a rule
  // (an outline card or tree option, or an element's rule line), a case or a Restatement section is where it is explained;
  // every later use is "see above". Elements themselves never are.
  function reuse(){
    var first = {}, inst = {}; USED = {};
    function hit(key, ik, ref){ var f = first[key]; if(!f){ first[key] = {ref:ref, n:1}; inst[ik] = {key:key}; } else { f.n++; inst[ik] = {key:key, rep:f.ref}; } }
    S.claims.forEach(function(c){ if(!CL[c.c]) return; migrate(c);
      stages(c).forEach(function(s, si){
        var list = inStage(c, si).filter(function(b){ return b.picks.some(function(p){ return p.k !== 's'; }); });
        if(!list.length) return;
        var where = label(c) + ', ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t;
        if(s.k === 'e' && s.s.r) hit('el:' + s.s.e, 'r|' + c.u + '|' + si, {u:c.u, pk:'s|' + c.u + '|' + si, where:where});
        list.forEach(function(b){ b.picks.forEach(function(p, i){ if(p.k === 's') return;
          var pk = c.u + '|' + b.id + '|' + i, ref = {u:c.u, pk:pk, where:where};
          hit(p.k === 'c' ? 'card:' + p.id : 't:' + p.key + ':' + p.n, 'p|' + pk, ref);
          pickChips(c, p, si, false).forEach(function(q){ if(off(p, q)) return; var k = q[0] + ':' + q[1];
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
  function bById(c, id){ for(var i = 0; i < c.br.length; i++) if(c.br[i].id === id) return c.br[i]; return null; }
  function last(b){ return b && b.picks.length ? b.picks[b.picks.length - 1] : null; }
  function bdone(b){ var l = last(b); return !!l && l.k !== 'q'; }
  function bres(b){ return bdone(b) ? last(b) : null; }
  function bpos(b){ var l = last(b); return l ? (l.k === 'q' ? {key:l.key, n:l.n} : null) : (b.st || null); }
  // a stage's considerations in reading order: each one, then the other side argued against it
  function inStage(c, i){ var mains = c.br.filter(function(b){ return b.s === i && !b.of; }), out = [];
    mains.forEach(function(m){ out.push(m); c.br.forEach(function(b){ if(b.of === m.id) out.push(b); }); }); return out; }
  function mainsDone(c, i){ return c.br.filter(function(b){ return b.s === i && !b.of && bdone(b); }); }
  function stageDone(c, i){ return c.br.some(function(b){ return b.s === i && bdone(b); }); }
  function active(c){
    var b = c.cur != null ? bById(c, c.cur) : null;
    if(b && !bdone(b)) return {s:b.s, b:b};
    var st = stages(c);
    for(var i = 0; i < st.length; i++) if(!stageDone(c, i)){
      var open = c.br.filter(function(x){ return x.s === i && !bdone(x); })[0];
      return {s:i, b:open || null};
    }
    return null;
  }
  function latest(c){ var best = null, t = -1; c.br.forEach(function(b){ var l = last(b); if(l && l.t > t){ t = l.t; best = b; } }); return best; }
  function addCons(c, s){ var b = {id:++c.n, s:s, picks:[]}; c.br.push(b); c.cur = b.id; save(); sel = 0; draw(true); }
  function argue(c, m){
    var r = bres(m); if(!r) return;
    var st = null; if(r.k === 't'){ var tn = tnode(r.key, r.n); if(tn && tn.p) st = {key:r.key, n:tn.p}; }
    var b = {id:++c.n, s:m.s, of:m.id, st:st, picks:[]}; c.br.push(b); c.cur = b.id; save(); sel = 0; draw(true);
  }
  // Esc: a step back in the consideration you are in; an empty extra consideration is dropped; otherwise the last step taken anywhere
  function drop(c, b){ c.br = c.br.filter(function(x){ return x !== b && x.of !== b.id; }); c.cur = null; }
  function undo(c){
    var a = active(c), b = a && a.b;
    if(b && !b.picks.length){ drop(c, b); }
    else {
      if(!b) b = latest(c);
      if(!b) return;
      b.picks.pop();
      if(!b.picks.length && !b.of) drop(c, b); else c.cur = b.id;
    }
    save(); sel = 0; draw(true);
  }
  function pickSide(p){ if(!p) return ''; if(p.k === 'c') return cardSide(card(p.id)); if(p.k === 't'){ var n = tnode(p.key, p.n); return n ? nodeSide(n) : ''; } return ''; }
  function resTitle(p){ return !p ? 'open' : p.k === 's' ? 'Not at issue' : p.k === 'c' ? ((card(p.id) || {}).title || '') : ((tnode(p.key, p.n) || {}).t || ''); }
  // ── the options at the step you are at ──
  function options(c){
    var a = active(c), out = []; if(!a) return out;
    var S0 = stages(c)[a.s], pos = a.b ? bpos(a.b) : null, main = a.b && a.b.of ? bById(c, a.b.of) : null, mr = main && bres(main), ms = pickSide(mr);
    function fromTree(key, parentId, group){
      var par = parentId ? tnode(key, parentId) : null;
      kidsOf(key, parentId).forEach(function(n){
        var leaf = !kidsOf(key, n.i).length;
        out.push({g:group, lab:n.t, sub:(n.e ? n.e : ''), side:leaf ? nodeSide(n) : '', q:n.q || [], txt:(n.x || '') + ' ' + (par ? par.t : ''),
          p:{k:leaf ? 't' : 'q', key:key, n:n.i}});
      });
    }
    if(pos){ var pn = tnode(pos.key, pos.n); fromTree(pos.key, pos.n, pn ? pn.t : ''); }
    else {
      if(S0.k === 'e') (S0.s.tr || []).forEach(function(tr){
        kidsOf(tr[0], null).forEach(function(r){ if(kidsOf(tr[0], r.i).length) fromTree(tr[0], r.i, r.t); else out.push({g:tr[1], lab:r.t, side:nodeSide(r), q:r.q || [], txt:r.x || '', p:{k:'t', key:tr[0], n:r.i}}); });
      });
      (S0.s.cd || []).forEach(function(x){ var k = card(x[0]); if(!k) return;
        out.push({g:'Your cards', lab:k.title, sub:x[1], side:cardSide(k), q:cardChips(k).filter(function(q){ return q[0] !== 'char'; }), txt:k.desc || '', p:{k:'c', id:x[0]}}); });
    }
    if(main){   // the other side: only what argues against the consideration's result
      out = out.filter(function(o){ return !(ms && o.side === ms) && !(mr && o.p.k === mr.k && o.p.id === mr.id && o.p.n === mr.n && o.p.key === mr.key); });
    } else if(!stageDone(c, a.s)){
      out.push({g:'', lab:pos ? 'Not at issue here' : (S0.k === 'd' ? 'Defense not raised' : 'Not at issue'), sub:'skip to the next stage', side:'', q:[], txt:'', p:{k:'s'}, skip:1});
    }
    return out;
  }
  function match(o, q){
    if(!q) return true;
    var hay = (o.g + ' ' + o.lab + ' ' + (o.sub || '') + ' ' + o.txt + ' ' + o.q.map(chipName).join(' ')).toLowerCase();
    return q.toLowerCase().split(/\s+/).every(function(w){ return !w || hay.indexOf(w) >= 0; });
  }
  // ── drawing ──
  function toast(t){ var e = box.querySelector('.ex-toast'); e.textContent = t; e.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(function(){ e.classList.remove('on'); }, 1600); }
  function label(c){ var d = CL[c.c]; return (c.p || 'P') + ' v. ' + (c.d || 'D') + ': ' + (d ? d.t : ''); }
  function moveClaim(c, d){ var i = S.claims.indexOf(c), j = i + d; if(i < 0 || j < 0 || j >= S.claims.length) return;
    S.claims.splice(i, 1); S.claims.splice(j, 0, c); save(); draw(false); var t = tabsEl.querySelector('[aria-selected=true]'); if(t) t.focus(); }
  function drawTabs(){
    tabsEl.textContent = ''; var dragU = null;
    S.claims.forEach(function(c){ var d = CL[c.c], b = el('button', 'ex-tab', label(c)); b.type = 'button'; b.setAttribute('role', 'tab');
      b.setAttribute('aria-selected', c.u === S.cur ? 'true' : 'false'); if(d && d.c) b.style.setProperty('--exc', d.c);
      b.title = 'Drag, or \u2325\u21e7\u2190 / \u2192, to reorder claims';
      b.onclick = function(){ S.cur = c.u; save(); draw(true); };
      b.onkeydown = function(e){ if(e.altKey && e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')){ e.preventDefault(); S.cur = c.u; moveClaim(c, e.key === 'ArrowLeft' ? -1 : 1); } };
      b.draggable = true;
      b.addEventListener('dragstart', function(e){ dragU = c.u; e.dataTransfer.effectAllowed = 'move'; try{ e.dataTransfer.setData('text/plain', label(c)); }catch(x){} b.classList.add('ex-dragging'); });
      b.addEventListener('dragend', function(){ b.classList.remove('ex-dragging'); });
      b.addEventListener('dragover', function(e){ if(dragU && dragU !== c.u){ e.preventDefault(); b.classList.add('ex-over'); } });
      b.addEventListener('dragleave', function(){ b.classList.remove('ex-over'); });
      b.addEventListener('drop', function(e){ e.preventDefault(); b.classList.remove('ex-over'); var from = S.claims.filter(function(x){ return x.u === dragU; })[0];
        if(from && from !== c){ var to = S.claims.indexOf(c); S.claims.splice(S.claims.indexOf(from), 1); S.claims.splice(to, 0, from); save(); draw(false); } dragU = null; });
      tabsEl.appendChild(b); });
    var n = el('button', 'ex-tab ex-new', '+ New claim'); n.type = 'button'; n.setAttribute('aria-selected', S.cur ? 'false' : 'true');
    n.onclick = function(){ S.cur = null; save(); draw(true); }; tabsEl.appendChild(n);
    var a = tabsEl.querySelector('[aria-selected=true]'); if(a && a.scrollIntoView) try{ tabsEl.scrollLeft = a.offsetLeft - 16; }catch(e){}
  }
  // considerations within an element: mains move among themselves (each keeps its other side right after it)
  function moveCons(c, b, d){
    if(b.of) b = bById(c, b.of); if(!b) return;
    var mains = c.br.filter(function(x){ return x.s === b.s && !x.of; }), i = mains.indexOf(b), j = i + d; if(i < 0 || j < 0 || j >= mains.length) return;
    var other = mains[j], ia = c.br.indexOf(b), ib = c.br.indexOf(other); c.br[ia] = other; c.br[ib] = b; save(); draw(false);
    var t = body.querySelector('.ex-cons[data-b="' + b.id + '"] .ex-grip'); if(t) t.focus();
  }
  function nodeEl(c, p, si, b, i, R){
    var n = el('div', 'ex-node'), side = pickSide(p), pk = b ? c.u + '|' + b.id + '|' + i : '', ri = R && pk ? R['p|' + pk] : null, rep = ri && ri.rep;
    if(p.k === 'q' || p.k === 't'){
      var tn = tnode(p.key, p.n), par = tn && tn.p ? tnode(p.key, tn.p) : null;
      if(par){ n.appendChild(el('div', 'ex-q', par.t)); if(tn.e) n.appendChild(el('span', 'ex-edge', tn.e)); }
      n.appendChild(el('div', 'ex-t', tn ? tn.t : '')); if(p.k === 'q') n.classList.add('q');
      if(tn && tn.x && p.k === 't' && !rep) n.appendChild(el('div', 'ex-x2', tn.x));
    } else if(p.k === 'c'){
      var k = card(p.id); n.appendChild(el('div', 'ex-t', k ? k.title : p.id));
      var ctx = ''; ((stages(c)[si] || {s:{}}).s.cd || []).forEach(function(x){ if(x[0] === p.id) ctx = x[1]; });
      if(ctx) n.insertBefore(el('div', 'ex-q', ctx), n.firstChild);
      if(k && k.desc && !rep) n.appendChild(el('div', 'ex-x2', k.desc));
    } else { n.appendChild(el('div', 'ex-t', 'Not at issue')); n.classList.add('q'); }
    if(p.k !== 's'){ var r = chipsEl(pickChips(c, p, si, true), R, pk, pk ? p : null); if(r) n.appendChild(r); }
    if(rep){ var sa = el('button', 'ex-see', '\u2191 see above \u00b7 ' + rep.where); sa.type = 'button'; sa.title = 'Explained the first time it came up; jump there';
      sa.onclick = function(){ jump(rep); }; n.appendChild(sa); n.classList.add('ex-repn'); }
    else if(ri && ri.n > 1) n.appendChild(el('div', 'ex-here', 'explained here (used ' + ri.n + '\u00d7)'));
    if(pk) n.setAttribute('data-pk', pk);
    if(side) n.classList.add(side);
    // the node's note box, beside it (Luke 2026-12-02: "each node in the tree to have a little note box next to it"): free text, grows as you write
    var row = el('div', 'ex-row'), f = el('textarea', 'ex-note'); f.rows = 1; f.placeholder = 'Note'; f.value = p.f || ''; f.setAttribute('aria-label', 'Note on this step');
    function grow(){ f.style.height = 'auto'; f.style.height = Math.max(f.scrollHeight + 2, 34) + 'px'; }
    f.oninput = function(){ p.f = f.value; save(); grow(); };
    f.onkeydown = function(e){ if(e.key === 'Escape' || (e.key === 'Enter' && (e.metaKey || e.ctrlKey))){ e.preventDefault(); e.stopPropagation(); var s = box.querySelector('.ex-search'); if(s) s.focus(); else f.blur(); } };
    row.appendChild(n); row.appendChild(f); setTimeout(grow, 0);
    return row;
  }
  // ⌥A another consideration for the element you just worked on, ⌥O argue the other side of it, ⌥↑ / ⌥↓ move between considerations
  function keys(e, c){
    if(!c || !e.altKey) return false;
    if(e.code === 'KeyA'){ var b = latest(c), a = active(c); addCons(c, b ? b.s : a ? a.s : 0); return true; }
    if(e.code === 'KeyO'){ var m = latest(c); if(m && m.of) m = bById(c, m.of);
      if(m && bdone(m) && pickSide(bres(m)) && !c.br.some(function(x){ return x.of === m.id; })) argue(c, m); else toast('Nothing to argue the other way yet'); return true; }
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
  function drawPicker(c, host, keep){
    var wrap = el('div', 'ex-pick'), inp = el('input', 'ex-search'), ul = el('ul', 'ex-opts');
    inp.type = 'search'; inp.placeholder = c ? 'Search this step’s options…' : 'Which claim? Search…'; inp.setAttribute('aria-label', inp.placeholder);
    inp.setAttribute('autocomplete', 'off'); inp.setAttribute('autocorrect', 'off'); inp.setAttribute('spellcheck', 'false');
    if(keep) inp.value = keep;
    var hint = el('div', 'ex-hint'); hint.innerHTML = '<span><b>↑↓</b> choose</span><span><b>Enter</b> add</span><span><b>Esc</b> ' + (c ? 'undo a step' : 'clear') + '</span>'
      + (c ? '<span><b>⌥A</b> another consideration</span><span><b>⌥O</b> other side</span>' : '');
    wrap.appendChild(inp); if(!mobile()) wrap.appendChild(hint); wrap.appendChild(ul); host.appendChild(wrap);
    function fill(){
      var all = c ? options(c) : X.claims.map(function(d){ return {g:d.u, lab:d.t, sub:d.st.map(function(s){ return s.t; }).join(' · '), side:'', q:[], txt:'', claim:d.id}; });
      opts = all.filter(function(o){ return match(o, inp.value.trim()); });
      sel = Math.min(sel, Math.max(0, opts.length - 1));
      ul.textContent = ''; var g = null;
      if(!opts.length) ul.appendChild(el('li', 'ex-none', inp.value ? 'Nothing at this step matches. Esc clears.' : 'Your outline has nothing more for this step. Esc drops it.'));
      else if(c && !inp.value && opts.length === 1 && opts[0].skip) ul.appendChild(el('li', 'ex-none', 'Your outline has no options for this step. Note the facts and move on.'));
      opts.forEach(function(o, i){
        if(o.g !== g && o.g){ g = o.g; ul.appendChild(el('li', 'ex-g', g)); } else if(!o.g && g !== ''){ g = ''; }
        var li = el('li', 'ex-o' + (o.side ? ' ' + o.side : '') + (i === sel ? ' on' : '')); li.setAttribute('role', 'option');
        li.appendChild(el('div', 'ex-ot', o.lab)); if(o.sub) li.appendChild(el('div', 'ex-os', o.sub));
        var r = o.q.length && chipsEl(o.q.slice(0, 6)); if(r){ r.querySelectorAll('[onclick]').forEach(function(x){ x.removeAttribute('onclick'); }); li.appendChild(r); }
        li.onmousedown = function(e){ e.preventDefault(); };
        li.onclick = function(){ sel = i; choose(); };
        ul.appendChild(li);
      });
    }
    function mark(){ var on = ul.querySelectorAll('.ex-o'); for(var i = 0; i < on.length; i++) on[i].classList.toggle('on', i === sel);
      var s = on[sel]; if(s){ var a = s.offsetTop - ul.offsetTop, b = a + s.offsetHeight; if(a < ul.scrollTop) ul.scrollTop = a - 24; else if(b > ul.scrollTop + ul.clientHeight) ul.scrollTop = b - ul.clientHeight; } }
    function choose(){
      var o = opts[sel]; if(!o) return;
      if(o.claim){ var u = 'c' + Date.now().toString(36); S.claims.push({u:u, c:o.claim, p:'P', d:'D', n:0, cur:null, br:[]}); S.cur = u; save(); sel = 0; draw(true); return; }
      var a = active(c); if(!a) return;
      var b = a.b; if(!b){ b = {id:++c.n, s:a.s, picks:[]}; c.br.push(b); }
      var p = {}; for(var k in o.p) p[k] = o.p[k]; p.f = ''; p.t = ++c.n;
      b.picks.push(p); c.cur = p.k === 'q' ? b.id : null; save(); sel = 0; draw(true);
    }
    inp.oninput = function(){ sel = 0; fill(); };
    inp.onkeydown = function(e){
      if(keys(e, c)){ e.preventDefault(); return; }
      if(e.key === 'ArrowDown'){ e.preventDefault(); if(sel < opts.length - 1){ sel++; mark(); } }
      else if(e.key === 'ArrowUp'){ e.preventDefault(); if(sel > 0){ sel--; mark(); } }
      else if(e.key === 'Enter'){ e.preventDefault(); choose(); }
      else if(e.key === 'Escape' || (e.key === 'Backspace' && !inp.value)){
        e.preventDefault(); e.stopPropagation();
        if(inp.value){ inp.value = ''; sel = 0; fill(); }
        else if(c && c.br.length){ undo(c); }
        else if(e.key === 'Escape' && !c && S.claims.length){ S.cur = S.claims[S.claims.length - 1].u; save(); draw(true); }
      }
    };
    fill();
    return inp;
  }
  function draw(focus){
    if(!box) return;
    drawTabs(); body.textContent = '';
    var c = cur(), inp = null;
    if(!c){
      var h = el('div', 'ex-empty', S.claims.length ? 'Add another claim you spot in the hypo.' : 'Spot a claim in the hypo, then pick it here. Each claim gets its own tree; you can add as many as you find, and none is lost.');
      body.appendChild(h); inp = drawPicker(null, body);
    } else {
      var d = CL[c.c], st = stages(c), a = active(c), R = reuse();
      if(d.c) box.style.setProperty('--exc', d.c);
      var hd = el('div', 'ex-claim'), pi = el('input'), di = el('input');
      pi.value = c.p || 'P'; di.value = c.d || 'D'; pi.setAttribute('aria-label', 'Plaintiff'); di.setAttribute('aria-label', 'Defendant');
      pi.oninput = function(){ c.p = pi.value; save(); drawTabs(); }; di.oninput = function(){ c.d = di.value; save(); drawTabs(); };
      hd.appendChild(pi); hd.appendChild(el('span', '', 'v.')); hd.appendChild(di); hd.appendChild(el('span', 'ex-ct', ': ' + d.t));
      var del = el('button', 'ex-del', 'Delete'); del.type = 'button';
      del.onclick = function(){ if(!del.classList.contains('sure')){ del.classList.add('sure'); del.textContent = 'Delete this tree?'; return; }
        S.claims = S.claims.filter(function(x){ return x !== c; }); S.cur = S.claims.length ? S.claims[S.claims.length - 1].u : null; save(); draw(true); };
      if(S.claims.length > 1){ var mv = el('span', 'ex-mv');   // a phone: no keys to reorder with, so buttons
        [['\u2190', -1, 'Move this claim left'], ['\u2192', 1, 'Move this claim right']].forEach(function(x){ var bt = el('button', 'ex-mvb', x[0]); bt.type = 'button'; bt.setAttribute('aria-label', x[2]); bt.onclick = function(){ moveClaim(c, x[1]); }; mv.appendChild(bt); });
        hd.appendChild(mv); }
      hd.appendChild(del); body.appendChild(hd);
      var ty = el('div', 'ex-tally');
      st.forEach(function(s, i){ var md = mainsDone(c, i), o = md.length ? bres(md[0]) : null, sd = pickSide(o), cnt = md.length > 1 ? ' ' + md.length : '';
        var t = el('span', sd || (a && i === a.s ? 'cur' : ''), s.s.t + (sd === 'l' ? ' ✓' : sd === 'n' ? ' ✗' : o && o.k === 's' ? ' –' : o ? ' •' : '') + cnt);
        t.title = (sd === 'l' ? PRO : sd === 'n' ? CON : o && o.k === 's' ? 'Not at issue' : o ? 'Decided' : '') + (cnt ? ' · ' + md.length + ' considerations' : ''); ty.appendChild(t); });
      body.appendChild(ty);
      st.forEach(function(s, i){
        var done = stageDone(c, i), now = a && a.s === i;
        var sec = el('div', 'ex-stage' + (now ? ' now' : done ? ' done' : ' todo')), ch = s.k === 'e' ? reg('char')[s.s.e] : null;
        if(ch && ch.color) sec.style.setProperty('--ecol', ch.color);
        sec.appendChild(el('span', 'ex-dot'));
        var sh = el('div', 'ex-sh'); if(ch && ch.symbol) sh.innerHTML = ch.symbol; sh.appendChild(el('span', '', s.k === 'e' ? s.s.t : 'Defense: ' + s.s.t));
        if(s.k === 'e') sh.appendChild(el('span', 'ex-k', '· ' + (i === 0 ? 'element ' : '') + (i + 1) + ' of ' + d.st.length));
        var rr = R['r|' + c.u + '|' + i]; sec.setAttribute('data-pk', 's|' + c.u + '|' + i);
        if(rr && rr.rep){ var rs = el('button', 'ex-see ex-see-r', 'rule \u2191 see above'); rs.type = 'button'; rs.title = 'This element\u2019s rule is set out at ' + rr.rep.where; rs.onclick = function(){ jump(rr.rep); }; sh.appendChild(rs); }
        sec.appendChild(sh);
        var list = inStage(c, i), mains = list.filter(function(b){ return !b.of; }), k = 0;
        list.forEach(function(b){
          var lead = b.of ? 'On the other hand' : (k++ ? 'Alternatively' : (mains.length > 1 ? 'Consideration 1' : ''));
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
          b.picks.forEach(function(p, pi3){ box2.appendChild(nodeEl(c, p, i, b, pi3, R)); });
          if(a && a.b === b) inp = drawPicker(c, box2);
          if(bdone(b) && !b.of && pickSide(bres(b)) && !c.br.some(function(x){ return x.of === b.id; })){
            var ar = el('button', 'ex-act', '⇄ Argue the other side'); ar.type = 'button'; ar.title = 'Add the opposing path for this consideration (⌥O)';
            ar.onclick = function(){ argue(c, b); }; box2.appendChild(ar);
          }
          sec.appendChild(box2);
        });
        if(now && !a.b){ var nb = el('div', 'ex-cons' + (list.length ? '' : ' first')); if(list.length) nb.appendChild(el('div', 'ex-lead', 'Alternatively')); inp = drawPicker(c, nb); sec.appendChild(nb); }
        if(done && !(a && a.s === i)){ var add = el('button', 'ex-act ex-add', '+ Add consideration'); add.type = 'button'; add.title = 'Argue this element another way too (⌥A)';
          add.onclick = function(){ addCons(c, i); }; sec.appendChild(add); }
        body.appendChild(sec);
      });
      if(!a){ var dn = el('div', 'ex-done', 'Every stage is done. Copy outline puts all your trees in your answer’s order; Esc undoes the last step, ⌥A argues the last element another way.'); body.appendChild(dn);
        dn.tabIndex = -1; dn.onkeydown = function(e){ if(keys(e, c)){ e.preventDefault(); return; } if(e.key === 'Escape' || e.key === 'Backspace'){ e.preventDefault(); undo(c); } }; inp = dn; }
    }
    if(focus && inp){ try{ inp.focus({preventScroll:true}); }catch(e){ inp.focus(); }
      var nw = (inp.closest && inp.closest('.ex-cons')) || body.querySelector('.ex-stage.now') || inp;
      if(nw && c){ var r = nw.getBoundingClientRect(), br = body.getBoundingClientRect(); if(r.top < br.top || r.top > br.bottom - 160) body.scrollTop += r.top - br.top - 60; } }
  }
  // ── Copy outline / Print: every tree, issue by issue (IRAC); considerations in order, "Alternatively," / "On the other hand," ──
  function outline(){
    var L = [], H = [], n = 0, R = reuse();
    function esc(s){ return String(s).replace(/[&<>]/g, function(m){ return {'&':'&amp;','<':'&lt;','>':'&gt;'}[m]; }); }
    S.claims.forEach(function(c){
      var d = CL[c.c]; if(!d) return; n++; migrate(c);
      L.push(n + '. ' + label(c)); H.push('<h2>' + n + '. ' + esc(label(c)) + '</h2>');
      stages(c).forEach(function(s, i){
        var list = inStage(c, i).filter(function(b){ return b.picks.length; }), md = mainsDone(c, i), L0 = String.fromCharCode(65 + i);
        var first = md.length ? bres(md[0]) : (list[0] ? bres(list[0]) : null), concl = resTitle(first), sd = pickSide(first);
        var more = md.length > 1 ? ' (+' + (md.length - 1) + ' more)' : '';
        L.push('   ' + L0 + '. ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t + ' — ' + concl + more);
        H.push('<h3 class="' + sd + '">' + L0 + '. ' + esc((s.k === 'd' ? 'Defense: ' : '') + s.s.t) + ' — ' + esc(concl + more) + '</h3>');
        if(!list.length || (list.length === 1 && first && first.k === 's')) return;
        var rule = s.k === 'e' ? s.s.r : '', rr = R['r|' + c.u + '|' + i];
        if(rule && rr && rr.rep) rule = '(see above, ' + rr.rep.where + ')';
        if(rule){ L.push('      Rule: ' + rule); H.push('<p><b>Rule.</b> ' + esc(rule) + '</p>'); }
        var k = 0;
        list.forEach(function(b){
          var o = bres(b), lead = b.of ? 'On the other hand, ' : (k++ ? 'Alternatively, ' : ''), pad = lead ? '         ' : '      ', auth = [], app = [];
          if(o && o.k === 's' && !lead) return;
          if(lead){ L.push('      ' + lead + resTitle(o)); H.push('<p class="' + pickSide(o) + '"><i>' + esc(lead) + '</i>' + esc(resTitle(o)) + '</p>'); }
          function cite(q, pk, p){ var nm = chipName(q), ri = R['q|' + pk + '|' + q[0] + ':' + q[1]]; if(!nm || off(p, q)) return;
            var pg = PG[q[0] + ':' + q[1]], t = nm + (ri && ri.rep ? ' (see above)' : pg ? ' (p. ' + pg + ')' : ''); if(!auth.some(function(x){ return x === nm || x.indexOf(nm + ' (') === 0; })) auth.push(t); }
          b.picks.forEach(function(p, pi4){
            var pk = c.u + '|' + b.id + '|' + pi4, rp = R['p|' + pk], rep = rp && rp.rep;
            if(p.k === 'c'){ var kc = card(p.id); if(kc){ if(rep) app.push(kc.title + ' (see above)'); else if(kc.desc) app.push(kc.desc);
              cardChips(kc).forEach(function(q){ if(q[0] !== 'char') cite(q, pk, p); }); } }
            if(p.k === 'q' || p.k === 't'){ var tn = tnode(p.key, p.n), par = tn && tn.p ? tnode(p.key, tn.p) : null;
              if(par) app.push(par.t + ' → ' + (tn.e || tn.t) + (rep ? ' (see above)' : '')); if(p.k === 't' && tn && tn.x && !rep) app.push(tn.x);
              (tn && tn.q || []).forEach(function(q){ if(q[0] !== 'char') cite(q, pk, p); }); }
            if(p.f && p.f.trim()) app.push('Note: ' + p.f.trim().replace(/\s*\n\s*/g, '\n' + pad + '      '));
          });
          app.forEach(function(x){ L.push(pad + x); H.push('<p style="margin-left:' + (lead ? 28 : 14) + 'pt">' + esc(x) + '</p>'); });
          if(auth.length){ L.push(pad + 'Authorities: ' + auth.join('; ')); H.push('<p style="margin-left:' + (lead ? 28 : 14) + 'pt"><b>Authorities.</b> ' + esc(auth.join('; ')) + '</p>'); }
          L.push(pad + 'Conclusion: ' + resTitle(o)); H.push('<p class="' + pickSide(o) + '" style="margin-left:' + (lead ? 28 : 14) + 'pt"><b>Conclusion.</b> ' + esc(resTitle(o)) + '</p>');
        });
      });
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
  function print(){
    var p = document.getElementById('alto-exam-print'); if(!p){ p = el('div'); p.id = 'alto-exam-print'; document.body.appendChild(p); }
    p.innerHTML = '<h1 style="font-size:15pt;margin:0 0 6pt;">Exam outline</h1>' + outline().html;
    de.classList.add('ex-printing'); var done = function(){ de.classList.remove('ex-printing'); window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done); window.print(); setTimeout(done, 1500);
  }
  // ── the workspace ──
  function dock(open){
    var d = open && !mobile() && box ? box.offsetWidth : 0, was = de.classList.contains('ex-push');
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
    box = el('aside'); box.id = 'alto-exam'; box.setAttribute('aria-label', 'Exam');
    var hd = el('div', 'ex-head'); hd.appendChild(el('span', 'ex-h', 'Exam'));
    var cp = el('button', 'ex-btn', 'Copy outline'); cp.type = 'button'; cp.onclick = copy; cp.title = 'Every claim’s tree as an issue-by-issue outline, to paste into your answer';
    var pr = el('button', 'ex-btn', 'Print'); pr.type = 'button'; pr.onclick = print;
    var x = el('button', 'ex-x', '×'); x.type = 'button'; x.setAttribute('aria-label', 'Close Exam'); x.onclick = function(){ setOpen(false); };
    hd.appendChild(cp); hd.appendChild(pr); hd.appendChild(x);
    tabsEl = el('div', 'ex-tabs'); tabsEl.setAttribute('role', 'tablist');
    body = el('div', 'ex-body');
    box.appendChild(hd); box.appendChild(tabsEl); box.appendChild(body); box.appendChild(el('div', 'ex-toast'));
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
      if(c && mobile() && !(e.target.closest && e.target.closest('.ex-ck,.ex-up'))){ keepY = body.scrollTop; keepF = document.activeElement; de.classList.add('alto-exam-min'); de.classList.remove('alto-exam-open'); } });
    box.addEventListener('keydown', function(e){ if(!(e.target.closest && e.target.closest('.ex-search,.ex-done')) && keys(e, cur())){ e.preventDefault(); return; } });
    box.addEventListener('keydown', function(e){ if(e.key === 'Escape' && !(e.target.closest && e.target.closest('.ex-search,.ex-done'))){ e.stopPropagation(); if(e.target.blur) e.target.blur(); } });
    document.body.appendChild(box); setW(sw || W0, true);
    var pill = el('button', '', 'Exam'); pill.id = 'alto-exam-pill'; pill.type = 'button'; pill.onclick = function(){ setOpen(true); }; document.body.appendChild(pill);
  }
  // Reopening (the rail tab, the pill, coming back from a chip's page) shows the panel exactly as it was: same claim, scroll, focus,
  // notes, width; only the first opening of the page draws it.
  var drawn = false, keepY = 0, keepF = null;
  function setOpen(on){
    build(); if(!S) load();
    var wasMin = de.classList.contains('alto-exam-min');
    de.classList.toggle('alto-exam-open', !!on); de.classList.remove('alto-exam-min');
    var t = document.getElementById('exam-toggle'); if(t) t.setAttribute('aria-pressed', on ? 'true' : 'false');
    if(on){ var np = document.getElementById('notes-panel'); if(np && np.classList.contains('open') && window.toggleNotes) try{ window.toggleNotes(); }catch(e){}
      if(!drawn){ drawn = true; if(!S.cur && S.claims.length) S.cur = S.claims[S.claims.length - 1].u; draw(!mobile()); }
      else if(wasMin){ body.scrollTop = keepY; if(keepF && keepF.isConnected) try{ keepF.focus({preventScroll:true}); }catch(e){} } }
    dock(on); if(on) setTimeout(function(){ if(de.classList.contains('alto-exam-open')) dock(true); }, 450);
    try{ sessionStorage.setItem(KEY + ':open', on ? '1' : ''); }catch(e){}
  }
  function tipLines(c){ var k = c.getAttribute && c.getAttribute('data-k'), out = [];
    if(!k || !(c.closest && c.closest('#alto-exam'))) return out;
    if(PG[k]) out.push('p. ' + PG[k]);
    var u = c.getAttribute('data-used'); if(u) out.push('\u2713 used in ' + u);
    return out; }
  window._altoExamHas = function(c){ return tipLines(c).length > 0; };
  window._altoExamTip = function(c, b){ tipLines(c).forEach(function(t, i){ var d = document.createElement('div'); d.className = 'alto-sum-t ex-tipl'; d.textContent = t; b.appendChild(d); }); };   // right after the name and summary (chip_card's fill adds the key and the pointer after)
  window._altoExam = {open:function(){ setOpen(true); }, close:function(){ setOpen(false); }, outline:function(){ if(!S) load(); return outline().text; }};
  function tab(){
    if(document.getElementById('exam-toggle')) return;
    var b = el('button', '', 'Exam'); b.id = 'exam-toggle'; b.type = 'button'; b.title = 'Exam: build a decision tree for each claim in a hypo';
    b.setAttribute('aria-pressed', 'false'); b.onclick = function(){ setOpen(!de.classList.contains('alto-exam-open')); };
    var r = document.getElementById('tab-rail');
    if(r && !mobile()) r.appendChild(b);
    // a phone: one more row in the MENU drawer, nothing taken away
    var db = document.getElementById('nav-drawer-body');
    if(db && !document.getElementById('drawer-exam-btn')){
      var m = el('button', 'drawer-btn'); m.id = 'drawer-exam-btn'; m.type = 'button';
      m.innerHTML = '<span class="drawer-icon"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v5M12 8l-6 5M12 8l6 5"/><circle cx="12" cy="3" r="1.4"/><rect x="3" y="13" width="6" height="4" rx="1"/><rect x="15" y="13" width="6" height="4" rx="1"/><path d="M6 17v3M18 17v3"/></svg></span><span class="drawer-label">Exam</span>';
      m.addEventListener('click', function(e){ e.stopPropagation(); if(window.closeNavDrawer) window.closeNavDrawer(); setTimeout(function(){ setOpen(true); }, 0); });
      db.appendChild(m);
    }
  }
  function start(){
    tab(); setTimeout(tab, 900);
    window.addEventListener('resize', function(e){ if(de.classList.contains('alto-exam-open') && e.isTrusted){ if(!mobile() && box.offsetWidth > maxW()) setW(maxW(), true); requestAnimationFrame(function(){ dock(true); }); } });
    // the Notes panel and Exam share the right edge: opening one closes the other
    var dp = document.getElementById('detail-page');
    if(dp) new MutationObserver(function(){ if(de.classList.contains('alto-exam-min') && getComputedStyle(dp).display === 'none') setOpen(true); })
      .observe(dp, {attributes:true, attributeFilter:['class', 'style']});
    var np = document.getElementById('notes-panel');
    if(np) new MutationObserver(function(){ if(np.classList.contains('open') && de.classList.contains('alto-exam-open')) setOpen(false); }).observe(np, {attributes:true, attributeFilter:['class']});
    try{ if(sessionStorage.getItem(KEY + ':open')) setOpen(true); }catch(e){}
  }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function(){ setTimeout(start, 0); }); else setTimeout(start, 0);
  window.addEventListener('load', tab);
})();
</script>"""
