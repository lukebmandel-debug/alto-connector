"""Run-down checklists in ink-saver print (Luke 2026-12-08: "a little checklist for each major section in the timeline ink saver print out (not each
unit, but the level above units)... the checklist should point at the number label for nodes to answer it").

brief.ink_checklists: [{title, steps: [{q, nodes: [node id, ...]}]}], one per major section, in order. The ink-saver sheets only (print_views.flowStage)
set each as a box after the last card, so they take the room the last sheet has left and never move a card: the title, then the steps run
on after it as numbered sentences (one line a step wasted half a line each in the narrow columns), "1. q -> 2.d.1, 2.d.4; 2. ..." (the semicolon keeps a card number off the next step's), each number the card's own number on that print (NODE_ORDER_MAP), so a renumbered card still points right. The screen is
unchanged; a page without checklists is byte-identical to what it was.
"""
from __future__ import annotations

import json

CSS = ("<style id=\"alto-ink-ck-css\">html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-ck .ink-ck-s{margin:0 !important;padding:0 !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-ck .ink-ck-n{font-weight:700 !important;}</style>\n")

# before the cards are measured: one box a checklist, after the last card
ADD = ("if(inc.ck) (window._ALTO_INKCK || []).forEach(function(ck, ci){\n"
       "      var bx = document.createElement('div'); bx.className = 'node-card ink-card ink-ck';\n"
       "      var ds = document.createElement('div'); ds.className = 'node-desc'; bx.appendChild(ds);\n"
       "      var tt = document.createElement('b'); tt.className = 'ink-ck-t'; tt.textContent = '\\u2713 ' + ck.t + ':'; ds.appendChild(tt);\n"
       "      ck.s.forEach(function(st, si){ var nums = st[1].map(function(id){ return NUMOF(id) || num[id] || ''; }).filter(Boolean);\n"
       "        var ln = document.createElement('span'); ln.className = 'ink-ck-s'; ln.appendChild(document.createTextNode((si ? '; ' : ' ') + (si + 1) + '. ' + st[0] + (nums.length ? ' \\u2192 ' : '')));\n"
       "        if(nums.length){ var nb = document.createElement('span'); nb.className = 'ink-ck-n'; nb.textContent = nums.join(', '); ln.appendChild(nb); }\n"
       "        ds.appendChild(ln); });\n"
       "      items.push({id:'\\u0001ck' + ci, d:COMP ? 1 : 0, p:'', u:'', title:ck.t, el:bx});\n"
       "    });")
MARK = "    @@INKCK@@\n"


def table(brief) -> list:
    """[{t: title, s: [[q, [node ids]]]}] from brief.ink_checklists; [] when there are none."""
    out = []
    for ck in (getattr(brief, "ink_checklists", None) or []) if brief is not None else []:
        steps = [[s["q"], list(s.get("nodes") or [])] for s in ck.get("steps") or [] if (s.get("q") or "").strip()]
        if (ck.get("title") or "").strip() and steps:
            out.append({"t": ck["title"], "s": steps})
    return out


def check(v) -> None:
    from .brief import BriefError
    if v is None:
        return
    ok = isinstance(v, list) and all(
        isinstance(c, dict) and isinstance(c.get("title"), str) and isinstance(c.get("steps"), list)
        and all(isinstance(s, dict) and isinstance(s.get("q"), str) and isinstance(s.get("nodes", []), list)
                and all(isinstance(n, str) for n in s.get("nodes", [])) for s in c["steps"]) for c in v)
    if not ok:
        raise BriefError("ink_checklists: must be [{title, steps: [{q, nodes: [node id, ...]}]}]")


def splice(css: str, js: str, brief) -> tuple[str, str]:
    t = table(brief)
    js = js.replace(MARK, ("    " + ADD + "\n") if t else "", 1)
    if not t:
        return css, js
    data = "window._ALTO_INKCK=" + json.dumps(t, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";"
    return CSS + css, js.replace('<script id="alto-print-views-js">', '<script id="alto-print-views-js">' + data, 1)
