"""Considerations written out in ink-saver print (Luke 2026-12-08: "i would want considerations written out in text instead of symbol, with the key
giving the summary of the consideration").

A page whose owner switched on brief.ink_considerations (set_chip_summaries(ink_considerations=true)) prints, in the ink-saver sheets only
(print_views.flowStage), each card's considerations (the brief's entities a card carries, its glyph chips) as their names in italics,
"Timely · Consent", run on after the card's title (a horizontal timeline's sheets; an outline's: a line under the card), in place of the
glyphs ink-saver drops; and after the last card, in the same
columns, a key headed "Considerations" with one line per consideration used, "Name — role", alphabetical. The screen is unchanged; a page
without the switch (or without entities) is byte-identical to what it was.
"""
from __future__ import annotations

import json

CSS = ("<style id=\"alto-ink-cons-css\">html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cons{margin:1px 0 0 !important;padding:0 !important;"
       "font-size:9.5px !important;line-height:1.25 !important;font-style:italic !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cn{font-style:italic !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-cons.ink-tl{display:inline !important;margin:0 !important;font-weight:400 !important;font-size:10px !important;line-height:1.3 !important;letter-spacing:0 !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-key{border:none !important;padding:0 2px !important;font-size:9.5px !important;line-height:1.2 !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-flowdoc .ink-card.ink-key{margin:0 !important;}\n"
       "html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-key b{font-weight:700 !important;font-style:italic !important;}</style>\n")

# in flowStage's card loop, after the ★ lines (chip_summaries.HOOK) and before glyph chips are dropped: the card's considerations, taken off the card
GRAB = ("var consOn = [];\n"
        "      cl.querySelectorAll('.csym-btn').forEach(function(b){ var nm = (b.getAttribute('title') || '').trim();\n"
        "        if(nm && CONS[nm] != null){ if(consOn.indexOf(nm) < 0) consOn.push(nm); consUsed[nm] = 1; b.remove(); } });")
# after the card is set (inkCompact): the names, in italics, run on after the card's title (a horizontal timeline's sheets: a title's last line
# mostly has room, where the running line of cases is mostly full: 3.7% of Civ Pro's four sheets left free against 2.8% there, and the 3% the
# paper needs); an outline's sheets, or a card with no title: a line of their own under the card
LINE = ("if(consOn.length){\n"
        "        var ct = COMP && cl.querySelector('.node-title'), cr = document.createElement(ct ? 'span' : 'div');\n"
        "        cr.className = ct ? 'ink-cons ink-tl' : 'ink-cons';\n"
        "        if(ct){ ct.appendChild(document.createTextNode(' ')); ct.appendChild(cr); } else cl.appendChild(cr);\n"
        "        consOn.forEach(function(nm, k){ var pc = document.createElement('span'); pc.className = 'ink-pc'; var ci = document.createElement('span'); ci.className = 'ink-cn'; ci.textContent = nm; pc.appendChild(ci);\n"
        "          if(k < consOn.length - 1){ var dd = document.createElement('span'); dd.className = 'ink-dot'; dd.textContent = '\\u00a0\\u00b7'; pc.appendChild(dd); }\n"
        "          if(k) cr.appendChild(document.createTextNode(' ')); cr.appendChild(pc); });\n"
        "      }")
# after every card: the key, a heading and one line per consideration used, flowing on in the same columns
KEY = ("var kn = Object.keys(consUsed).sort(function(a, b){ return a.localeCompare(b); });\n"
       "    if(kn.length){\n"
       "      var kh = document.createElement('div'); kh.className = 'node-card ink-card hub ink-unit'; kh.innerHTML = '<span class=\"node-title\"></span>';\n"
       "      kh.querySelector('.node-title').textContent = 'Considerations';\n"
       "      items.push({id:'\\u0001k', d:0, p:'', unit:{a:-1, n:'', t:'Considerations'}, u:'', el:kh, title:'Considerations'});\n"
       "      kn.forEach(function(nm, j){ var kc = document.createElement('div'); kc.className = 'node-card ink-card ink-key'; var kb = document.createElement('b');\n"
       "        kb.textContent = nm; kc.appendChild(kb); if(CONS[nm]) kc.appendChild(document.createTextNode(' \\u2014 ' + CONS[nm]));\n"
       "        items.push({id:'\\u0001k' + j, d:1, p:'\\u0001k', u:'', el:kc, title:nm}); });\n"
       "      for(var ki = items.length - kn.length - 1; ki < items.length; ki++) idx[items[ki].id] = ki;   /* (an outline's sheets draw its lines and crumbs by idx) */\n"
       "    }")
INIT = "var CONS = window._ALTO_INKCONS || {}, consUsed = {};"

MARKS = {"      @@INKCONS0@@\n": INIT, "      @@INKCONS1@@\n": GRAB, "      @@INKCONS2@@\n": LINE, "    @@INKCONS3@@\n": KEY}


def table(brief) -> dict:
    """{consideration name: its one-line role} for every entity, when the owner switched the print on; else {}."""
    if brief is None or not getattr(brief, "ink_considerations", False):
        return {}
    return {e.name: " ".join((e.role or "").split()) for e in (getattr(brief, "entities", None) or []) if (e.name or "").strip()}


def splice(css: str, js: str, brief) -> tuple[str, str]:
    t = table(brief)
    for mark, code in MARKS.items():
        js = js.replace(mark, (mark[:len(mark) - len(mark.lstrip())] + code + "\n") if t else "", 1)
    if not t:
        return css, js
    data = "window._ALTO_INKCONS=" + json.dumps(t, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";"
    return CSS + css, js.replace('<script id="alto-print-views-js">', '<script id="alto-print-views-js">' + data, 1)
