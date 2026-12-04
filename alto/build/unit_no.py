"""A unit's own number (Act.number), when it is not its place (Luke, 2026-12-04: "have the number/numeral label follow
the book section we are in, even if not concurrent").

Units stay in the order they are placed; only the number shown changes. Unit 15 numbered 21 shows XXI on its band,
and its cards read 21, 21.b, 21.b.1.1 everywhere: the page's data carries those numbers (PHASE_META[a].no and
.numeral, _ALTO_OUTLINE.num, NODE_ORDER_MAP, _ALTO_PALACE.num), so search, chips, print, the Exam panel and the
tools all read them as they are, and a typed number (renumber, so|/sx| swaps, re-link, nav chips) parses back to
the card that shows it.

A page where no unit has a number of its own is built exactly as before: nothing here is emitted, nothing is
rewritten. When one does:
  * HEAD_JS (after unit_numbers' head script) adds window._altoUnitNo(a) — unit a's number, from PHASE_META[a].no, or
    for a unit without one (one added in edit mode) its place + 1, or the next free number when that is taken — and
    wraps window._altoU so every "unit a+1" a format writes (band chips, minimap, unit jump, phone index, palace,
    System, print) is written as the unit's number;
  * PATCHES rewrite the few places in the page that number a unit by its place in JS (the engine's card numbers,
    edit mode's re-derived numbers, the city palace's numbers, print's sort), each only in that page.
"""
from __future__ import annotations

from .brief import unit_nos

HEAD_JS = r"""(function(){
  function nos(){ var M=(typeof PHASE_META!=='undefined') ? PHASE_META : [], used={}, out=[];
    M.forEach(function(q){ if(q && q.no!=null) used[q.no]=1; });
    M.forEach(function(q, a){ if(q && q.no!=null) out[a]=q.no; else { var n=a+1; while(used[n]) n++; used[n]=1; out[a]=n; } });
    return out; }
  window._altoUnitNo=function(a){ a=+a; var n=nos()[a]; return n!=null ? n : a+1; };
  var U0=window._altoU; if(!U0) return;
  var w=function(n, d){ var k=+n; if(k>=1 && k===Math.floor(k)) k=window._altoUnitNo(k-1); return k===0 ? '0' : U0(k, d); };
  window._altoU=w; if(window._altoUN) window._altoUN.u=w;
})();"""

# (what the page says, what it says instead) — each must be in the page that has it; tests/test_unit_no.py checks
PATCHES = (
    # the engine numbers a timeline's cards unit.place (engine_patches _ORDER_MAP_NEW)
    ("|| `${actIdx+1}.${seqIdx+1}`;", "|| `${window._altoUnitNo(actIdx)}.${seqIdx+1}`;"),
    # edit mode: a timeline's numbers after a change, and the units' numerals after one is added or taken out
    ("om[id] = (a + 1) + '.' + (j + 1);", "om[id] = window._altoUnitNo(a) + '.' + (j + 1);"),
    ("    UNITS_OUT = gone;\n",
     "    if(typeof PHASE_META !== 'undefined') PHASE_META.forEach(function(pm, i){ var n = window._altoUnitNo(i); "
     "pm.numeral = n ? romanOf(n) : '0'; });\n    UNITS_OUT = gone;\n"),
    # a typed number's unit is already the unit's own number
    ("window._altoU(pn.unit, 'numbers')", "window._altoUN.p(String(pn.unit), 'numbers')"),
    # the city palace numbers its buildings and floors live
    ("nm[b]=(a+1)+'.'+(k+1);", "nm[b]=window._altoUnitNo(a)+'.'+(k+1);"),
    ("nm[f]=(a+1)+'.'+(k+1)+'-'", "nm[f]=window._altoUnitNo(a)+'.'+(k+1)+'-'"),
    ("[String(u.i), (u.i+1)+'. '+u.name+' ('", "[String(u.i), window._altoUnitNo(u.i)+'. '+u.name+' ('"),
    # print sorts a format's cards by their numbers: units stay in their placed order
    ("return String(o).split(/[^0-9]+/).filter(Boolean).map(Number); };",
     "return [(typeof NODE_ACT !== 'undefined' && NODE_ACT[n.id]) || 0].concat(String(o).split(/[^0-9]+/)"
     ".filter(Boolean).map(Number).slice(1)); };"),
)


def head_script(brief) -> str:
    """The script for <head>, right after unit_numbers' — empty when no unit has its own number."""
    return '<script id="alto-uno">' + HEAD_JS + "</script>" if unit_nos(brief) else ""


def patch_page(html: str, brief) -> str:
    """The page with every place that numbers a unit by its place numbering it by its number; as it is when no unit
    has its own number."""
    if not unit_nos(brief):
        return html
    for old, new in PATCHES:
        html = html.replace(old, new)
    return html
