"""Considerations written out in ink-saver print (Luke 2026-12-08: "i would want considerations written out in text instead of symbol, with the key
giving the summary of the consideration").

A page whose owner switched on brief.ink_considerations (set_chip_summaries(ink_considerations=true)) prints, in the ink-saver sheets only
(print_views.flowStage), each card's considerations (the brief's entities a card carries, its glyph chips) as their names in italics,
"Timely · Consent", run on after the card's title (a horizontal timeline's sheets; an outline's: a line under the card), in place of the
glyphs ink-saver drops. No key (Luke 2026-12-08: "i know what they mean, so just keep them in the nodes"). The screen is unchanged; a page
without the switch (or without entities) is byte-identical to what it was.
"""
from __future__ import annotations

import json

CSS = ("<style id=\"alto-ink-cons-css\">html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cons{margin:1px 0 0 !important;padding:0 !important;"
       "font-size:9.5px !important;line-height:1.25 !important;font-style:italic !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cn{font-style:italic !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cons.ink-tl{display:inline !important;margin:0 !important;font-weight:400 !important;font-size:10px !important;line-height:1.3 !important;letter-spacing:0 !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cons.ink-rn{display:inline !important;margin:0 !important;font-size:inherit !important;line-height:inherit !important;}</style>\n")

# in flowStage's card loop, after the ★ lines (chip_summaries.HOOK) and before glyph chips are dropped: the card's considerations, taken off the card
GRAB = ("var consOn = [];\n"
        "      cl.querySelectorAll('.csym-btn').forEach(function(b){ var nm = (b.getAttribute('title') || '').trim();\n"
        "        if(nm && CONS[nm] != null){ if(consOn.indexOf(nm) < 0) consOn.push(nm); consUsed[nm] = 1; b.remove(); } });")
# after the card is set (inkCompact): the names, in italics, with the card's other subchips (Luke 2026-12-08: "moving consideration tags to where
# other subchips are"): at the end of its running line of cases and rules; a card with none: run on at the end of its summary, else after its
# title. An outline's sheets: a line of their own under the card. Each name is the print's short one when the owner gave one (brief.ink_names).
LINE = ("if(consOn.length && inc.cons){\n"
        "        var ct = null, cr = document.createElement(COMP ? 'span' : 'div'), cls = 'ink-cons';\n"
        "        if(COMP){\n"
        "          ct = cl.querySelector('.ink-runin') || cl.querySelector('.ink-run');\n"
        "          if(!ct){ var dl = [].slice.call(cl.querySelectorAll('.node-desc')).filter(function(e){ return /\\S/.test(e.textContent); }).pop(), hh = dl;\n"
        "            while(hh && hh.lastElementChild && /^(P|DIV)$/.test(hh.lastElementChild.tagName)) hh = hh.lastElementChild;\n"
        "            ct = hh && !/^(UL|OL)$/.test(hh.tagName) ? hh : null; }\n"
        "          if(ct) cls += ' ink-rn'; else { ct = cl.querySelector('.node-title'); cls += ' ink-tl'; }\n"
        "        }\n"
        "        cr.className = cls;\n"
        "        if(ct){ if(/\\bink-run\\b/.test(ct.className) && ct.lastChild){ var d0 = document.createElement('span'); d0.className = 'ink-dot'; d0.textContent = '\\u00a0\\u00b7'; ct.lastChild.appendChild ? ct.lastChild.appendChild(d0) : ct.appendChild(d0); }\n"
        "          ct.appendChild(document.createTextNode(' ')); ct.appendChild(cr); } else cl.appendChild(cr);\n"
        "        consOn.forEach(function(nm, k){ var pc = document.createElement('span'); pc.className = 'ink-pc'; var ci = document.createElement('span'); ci.className = 'ink-cn'; ci.textContent = (inc.snames ? CONS[nm] : nm) || nm; pc.appendChild(ci);\n"
        "          if(k < consOn.length - 1){ var dd = document.createElement('span'); dd.className = 'ink-dot'; dd.textContent = '\\u00a0\\u00b7'; pc.appendChild(dd); }\n"
        "          if(k) cr.appendChild(document.createTextNode(' ')); cr.appendChild(pc); });\n"
        "      }")
INIT = "var CONS = window._ALTO_INKCONS || {}, consUsed = {};"

MARKS = {"      @@INKCONS0@@\n": INIT, "      @@INKCONS1@@\n": GRAB, "      @@INKCONS2@@\n": LINE}


def table(brief) -> dict:
    """{consideration name: what the print shows (its short name in brief.ink_names, else the name)}, when the owner switched the print on; else {}."""
    if brief is None or not getattr(brief, "ink_considerations", False):
        return {}
    short = getattr(brief, "ink_names", None) or {}
    return {e.name: (short.get(e.name) or e.name) for e in (getattr(brief, "entities", None) or []) if (e.name or "").strip()}


def splice(css: str, js: str, brief) -> tuple[str, str]:
    t = table(brief)
    for mark, code in MARKS.items():
        js = js.replace(mark, (mark[:len(mark) - len(mark.lstrip())] + code + "\n") if t else "", 1)
    if not t:
        return css, js
    data = "window._ALTO_INKCONS=" + json.dumps(t, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";"
    return CSS + css, js.replace('<script id="alto-print-views-js">', '<script id="alto-print-views-js">' + data, 1)
