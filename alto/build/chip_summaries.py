"""Chip summaries: one line on a chip (a case) that jogs the memory, printed in ink-saver under the card that carries the chip.

Luke, 2026-11-28: "in ink saver, I want one line summaries of the starred cases included in the node with enough to jog my memory of the
case facts, holding, and reasoning". A summary belongs to the chip (Entity.summary / AxisValue.summary, set by set_chip_summaries); the
outline's and the horizontal timeline's ink-saver print (print_views.flowStage) lists, under each card's chips, one line "★ Name — summary" for
every ★ chip on that card that has one. On screen, a page whose owner switched on brief.chip_tip_summaries also shows a chip's summary under
its name in the hover label (computers only). A page with no summary gets none of this (byte-identical).
"""
from __future__ import annotations

import json

CSS = "<style id=\"alto-ink-sum-css\">html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-sum{margin:2px 0 0 !important;padding:0 !important;font-size:9.5px !important;line-height:1.25 !important;}</style>\n"

# runs in flowStage with `cl` (the card's compact copy) before icon-only chips are dropped
HOOK = ("var SUMS = window._ALTO_CHIPSUM || {}, sl = {};\n"
        "      cl.querySelectorAll('.csym-btn, .esym-btn, .tsym-btn').forEach(function(b){\n"
        "        var nm = b.getAttribute('data-tn') || b.getAttribute('title') || '';\n"
        "        if(SUMS[nm] && !sl[nm] && b.querySelector('.alto-lbl.star')){ sl[nm] = 1; var sx = document.createElement('div'); sx.className = 'ink-sum';\n"
        "          /* a horizontal timeline's sheets: the note opens with the short name (what the chip shows), and a case starred on several cards prints its note once; later cards say where */\n"
        "          var sh = COMP ? (function(){ var c = b.cloneNode(true); c.querySelectorAll('.alto-lbl, svg').forEach(function(e){ e.remove(); }); return c.textContent.replace(/\\s+/g, ' ').trim(); })() : '';\n"
        "          sh = sh && sh.length < nm.length ? sh : nm;\n"
        "          if(COMP && sumSeen[nm]) sx.textContent = '\\u2605 ' + sh + ' \\u2014 see ' + sumSeen[nm];\n"
        "          else { if(COMP) sumSeen[nm] = NUMOF(items[i].id) || '1'; sx.textContent = '\\u2605 ' + (COMP ? sh : nm) + ' \\u2014 ' + SUMS[nm]; }\n"
        "          cl.appendChild(sx); } });")


def table(brief) -> dict:
    """{chip name: summary} for every chip that has one."""
    out = {}
    for e in getattr(brief, "entities", None) or []:
        if (e.summary or "").strip():
            out[e.name] = e.summary.strip()
    for ax in (getattr(brief, "axes", None) or [])[:2]:
        for v in ax.values:
            if (v.summary or "").strip():
                out[v.name] = v.summary.strip()
    return out


TIP_CSS = ("<style id=\"alto-chiptip-css\">html:not(.mobile) #world .node-card .node-footer .chip-tip.alto-sum{white-space:normal;width:max-content;"
           "max-width:260px;text-align:left;}\n"
           "html:not(.mobile) .chip-tip.alto-sum .alto-sum-t{display:block;margin-top:2px;letter-spacing:normal;text-transform:none;font-weight:400;"
           "font-style:normal;line-height:1.35;color:var(--text);}</style>")

# after the engine's chip-tip script: a chip with a summary keeps its label even when its name already shows, and the label gains the line
TIP_JS = r"""(function(){
  var show=window._altoTipShow, noTip=window._altoChipNoTip;
  if(!show || !noTip) return;
  function sum(chip){
    var S=window._ALTO_CHIPSUM||{}, n=chip.getAttribute('data-tn')||chip.getAttribute('data-tip')||chip.getAttribute('title')||'';
    return window._ALTO_CHIPTIP && Object.prototype.hasOwnProperty.call(S,n) ? S[n] : '';
  }
  window._altoChipNoTip=function(chip,label){ return sum(chip) ? false : noTip.apply(this,arguments); };
  window._altoTipShow=function(chip,tip){
    var t=sum(chip);
    var old=tip.querySelector('.alto-sum-t'); if(old) old.remove();
    tip.classList.toggle('alto-sum',!!t);
    if(t){ var d=document.createElement('span'); d.className='alto-sum-t'; d.textContent=t; tip.appendChild(d); }
    return show.apply(this,arguments);
  };
})();"""


def tip_block(brief) -> str:
    """The hover label's summary line, and the page's switch for it. Only a page with summaries carries it (the table is print_views')."""
    if brief is None or not table(brief):
        return ""
    on = 1 if getattr(brief, "chip_tip_summaries", False) else 0
    return (TIP_CSS + '<script id="alto-chiptip-js">window._ALTO_CHIPTIP=' + str(on) + ";"
            + "".join(x.strip() + "\n" for x in TIP_JS.splitlines()) + "</script>\n")


# the editing bar's switch, put in manual_edit's script only on a page with summaries: (where, what goes before it)
_EDIT = [
    ("    if(kind === 'pg' && id === 'extend' && p.length === 2){",
     "    if(kind === 'pg' && id === 'chiptip' && p.length === 2){\n"
     "      return {kind:'card', get:function(){ return window._ALTO_CHIPTIP ? 1 : 0; }, set:function(v){ window._ALTO_CHIPTIP = v ? 1 : 0; tipSync(); }};\n"
     "    }\n"),
    ("      + (window._ALTO_LANES ? '<button type=\"button\" class=\"ee-h ee-box\"",
     "      + '<button type=\"button\" class=\"ee-h ee-tip\" title=\"Hovering a chip also shows its one-line summary (on a computer).\">Chip summaries</button>'\n"),
    ("else if(t.classList.contains('ee-ext')) setExtend(!EXT); ",
     "else if(t.classList.contains('ee-tip')){ change('pg|chiptip', window._ALTO_CHIPTIP ? 0 : 1); } "),
    ("  function extSync(){",
     "  function tipSync(){ document.querySelectorAll('#alto-edit-exit .ee-tip').forEach(function(b){ var on = !!window._ALTO_CHIPTIP;\n"
     "    b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); }); }\n"),
    ("document.body.appendChild(b); placePill(); setMove(MOVE); extSync(); ", None),
]
_EDIT_CSS = ("  #alto-edit-exit .ee-tip{padding:0 12px;font-size:12.5px;white-space:nowrap;}\n"
             "  html.mobile #alto-edit-exit .ee-tip{display:none;}\n"
             "  #alto-edit-exit .ee-tip.on{background:#f4f6fc;color:#12151f;font-weight:600;}\n")


def patch_manual(js: str, css: str, brief) -> tuple[str, str]:
    """manual_edit's script and style with the switch in them (only on a page with summaries)."""
    if not table(brief) or any(at not in js for at, _ in _EDIT) or "</style>" not in css:
        return js, css
    for at, new in _EDIT:
        js = js.replace(at, at + "tipSync(); " if new is None else new + at, 1)
    i = css.rindex("</style>")
    return js, css[:i] + _EDIT_CSS + css[i:]


def splice(css: str, js: str, brief) -> str:
    t = table(brief) if brief is not None else {}
    if not t:
        return css + js.replace("      @@INKSUM@@\n", "")
    data = "window._ALTO_CHIPSUM=" + json.dumps(t, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";"
    js = js.replace("@@INKSUM@@", HOOK)
    return CSS + css + js.replace('<script id="alto-print-views-js">', '<script id="alto-print-views-js">' + data, 1)
