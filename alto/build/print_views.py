"""Printing a timeline: the page's three print views, and the link that asks for one.

The engine already prints the outline (its "Main timeline"), one detail page and
every detail page. This module adds what it lacks, in the page itself so that the
two ways in share one piece of code:

  * the notes panel's share dialog (its PRINT list), and
  * the homepage's Print... dialog, which opens the timeline with
    `#altoprint=outline|full|ink|pic` and lets the page print itself.

`ink` is the timeline PICTURE (cards and lines) on white paper with no colour,
no glass, no shadows, always on LANDSCAPE sheets with narrow margins. Two ways
of drawing it:

  * an OUTLINE (a tree of units, sections, concepts and outcomes) is not cut
    out of its wide, mostly empty picture at all: it is re-flowed. Every card
    is made compact (small padding, tight lines, the cases as running chips),
    the cards are set down in outline order in a few columns per sheet, each
    child indented under its parent on a thin trunk line, and the columns are
    broken between sibling branches wherever they can be (a column that has to
    start inside a branch begins with a "continued" line naming it). The scale
    is the largest at which everything fits the number of sheets asked for
    (`sheets`, from the Print dialog or `&sheets=2` in the link; 0 = as few as
    read comfortably), so a two-sheet crib sheet is two sheets, whole, with no
    line running off one into the next. Links between branches that are not
    part of the tree are kept as "See also 4.b.3" on both cards;
  * any other timeline is a copy of the canvas placed in the document (so every
    card rule still applies) and stripped to black and grey, at the largest scale
    that reads: a picture that fits one sheet is one sheet, anything else is one
    continuous strip (tall pictures run down it, wide ones across it) cut in as
    few, as even pieces as it can, only where no card is, at the gap the fewest
    connector lines cross. Every piece keeps the same scale and the same offset,
    so a line that crosses a cut leaves one sheet and arrives on the next at the
    same place.

`full` (the outline, then every detail page in order) is staged by the engine
patch `print-views-engine` in engine_patches.py, which can see the engine's own
print builders; this file holds the picture and the link.

The hash is read without writing the word "location.hash" (single_file.py
rewrites every one of those to the shell's hand-over, and counts them): the
private shell hands the hash over in window.__altoQuery.hash and strips it from
the URL.
"""

PRINT_CSS = r"""<style id="alto-print-views">
  #alto-ink-host,#alto-print-msg{display:none;}
  .print-sheets{display:flex;align-items:center;gap:8px;margin-top:2px;font-size:12px;color:var(--muted,#888);}
  .print-sheets select{flex:1;min-width:0;padding:5px 7px;border-radius:8px;border:1px solid var(--border,#ccc);background:var(--surface,#fff);
    color:var(--text,#222);font:inherit;font-size:12px;}
  .print-density{display:flex;flex-direction:column;align-items:stretch;gap:3px;margin-top:4px;font-size:12px;color:var(--muted,#888);text-align:center;}
  #share-dialog{max-height:calc(100vh - 216px);overflow-y:auto;overscroll-behavior:contain;}   /* (the box is taller with the spacing slider and the include list: it scrolls, never runs off the screen) */
  .print-density[hidden],.print-include[hidden],.print-include label[hidden]{display:none;}
  .print-include{display:flex;flex-direction:column;gap:3px;margin-top:4px;font-size:12px;color:var(--muted,#888);}
  .print-include .pi-h{text-align:center;}
  .print-include label{display:flex;align-items:center;gap:7px;line-height:1.3;color:var(--text,#222);}
  .print-include input{margin:0;flex:none;}
  .print-density b{color:var(--text,#222);font-weight:600;}
  .print-density input[type=range]{width:100%;margin:2px 0;padding:0;accent-color:var(--text,#222);}
  .print-density .pd-ends{display:flex;justify-content:space-between;font-size:11px;}
  .print-density .pd-hint{font-size:11px;line-height:1.35;min-height:2.7em;}
  #alto-print-msg.on{display:block;position:fixed;left:50%;top:38%;transform:translate(-50%,-50%);z-index:2147483000;
    width:min(380px,88vw);box-sizing:border-box;padding:18px 22px 16px;border-radius:16px;background:var(--surface,#fff);color:var(--text,#222);
    border:1px solid var(--border,#ccc);box-shadow:0 14px 40px rgba(0,0,0,.3);font:14px/1.4 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;}
  #alto-print-msg b{display:block;font-size:15px;font-weight:600;margin:0 0 3px;}
  #alto-print-msg .apm-s{display:block;min-height:1.4em;margin:0 0 12px;font-size:12.5px;color:var(--muted,#666);}
  #alto-print-msg .apm-bar{height:6px;border-radius:3px;background:var(--border,#d4d4de);overflow:hidden;}
  #alto-print-msg .apm-bar i{display:block;width:100%;height:100%;border-radius:3px;background:var(--text,#222);transform-origin:0 50%;
    transform:scaleX(.03);transition:transform .45s cubic-bezier(.2,.7,.3,1);}
  /* the browser's own work (building the preview) can stop the page for seconds: this keeps moving on the compositor */
  #alto-print-msg.creep .apm-bar i{transition:none;animation:apmCreep 45s cubic-bezier(.08,.5,.2,1) forwards;}
  @keyframes apmCreep{from{transform:scaleX(.88);}to{transform:scaleX(.985);}}
  /* the countdown: a strip of lines ("About 25 seconds left", ...) moved one line a second by a transform animation, so it keeps counting on the
     compositor while the browser has the page stopped (staging, building the preview), where a script's timer cannot run */
  #alto-print-msg .apm-eta{display:block;height:1.5em;line-height:1.5em;overflow:hidden;margin:-8px 0 8px;font-size:12px;font-weight:600;
    color:var(--text,#222);font-variant-numeric:tabular-nums;}
  #alto-print-msg .apm-eta:empty,#alto-print-msg.err .apm-eta{display:none;}
  #alto-print-msg .apm-strip{display:block;will-change:transform;}
  #alto-print-msg .apm-strip>span{display:block;height:1.5em;white-space:nowrap;}
  #alto-print-msg.eta .apm-bar i{transition:none;}
  #alto-print-msg .apm-h{display:block;margin:12px 0 0;font-size:11.5px;line-height:1.5;color:var(--muted,#666);}
  #alto-print-msg .apm-h:empty{display:none;}
  #alto-print-msg.err .apm-bar{display:none;}
  #alto-print-msg .apm-x{display:inline-block;margin-top:10px;font-size:11.5px;color:var(--muted,#666);text-decoration:underline;cursor:pointer;}
  /* The outline sheets. The same rules on screen (where every card is measured, off to the side) and on paper. */
  #alto-ink-measure{position:absolute;left:-30000px;top:0;visibility:hidden;pointer-events:none;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card{position:absolute !important;box-sizing:border-box !important;margin:0 !important;padding:5px 8px 6px !important;
    border:1px solid #555 !important;border-radius:6px !important;background:#fff !important;opacity:1 !important;
    transform:none !important;zoom:1 !important;height:auto !important;min-height:0 !important;max-height:none !important;
    max-width:none !important;overflow:visible !important;cursor:auto !important;transition:none !important;animation:none !important;
    box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
  /* a compact (horizontal timeline) sheet is ONE wrapping flex column of the sheet's height: the engine puts each card where the one before it ends, by its REAL
     height, and starts a new column when the sheet is full (cards are not placed at measured heights; the sheets' contents are chosen by laying every card out
     in such a box first). A unit heading rides in a group with the card after it. (CSS multi-column was tried: WebKit's print ignores its column-count.) */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-flowdoc{position:relative;display:flex;flex-flow:column wrap;align-content:flex-start;align-items:flex-start;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-flowdoc > *{flex:none;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-flowdoc .ink-card.ink-card{position:relative !important;left:auto !important;top:auto !important;width:auto !important;margin:0 0 3.5px !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-grp{display:block;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card::before,html :is(#alto-ink-host,#alto-ink-measure) .ink-card::after{content:none !important;display:none !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.hub{border-width:2px !important;padding:6px 9px 7px !important;}
  /* a horizontal timeline's unit heading: its numeral and name on one line, as the line's own label reads */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-unit .node-title{display:inline !important;margin:0 !important;font-size:15px !important;letter-spacing:.06em !important;text-transform:uppercase !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-unit .node-order{font-size:13px !important;font-weight:700 !important;font-style:normal !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .node-order{position:static !important;display:inline !important;margin:0 6px 0 0 !important;padding:0 !important;
    font:italic 10px/1.2 Georgia,serif !important;letter-spacing:.04em !important;opacity:1 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .node-tag{display:inline !important;margin:0 !important;padding:0 !important;font-size:9px !important;
    line-height:1.2 !important;letter-spacing:.11em !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .node-title{display:block !important;margin:1px 0 2px !important;padding:0 !important;font-size:14px !important;
    line-height:1.2 !important;font-weight:700 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.hub .node-title{font-size:15.5px !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .node-desc{display:block !important;margin:0 !important;padding:0 !important;font-size:11.5px !important;line-height:1.27 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .node-footer{display:flex !important;flex-wrap:wrap !important;gap:3px !important;margin:4px 0 0 !important;padding:0 !important;
    align-items:flex-start !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .esym-btn,html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-ent{display:inline-block !important;height:auto !important;width:auto !important;margin:0 !important;
    padding:0 4px !important;font-size:10px !important;line-height:1.35 !important;font-family:inherit !important;border:1px dashed #777 !important;
    border-radius:3px !important;white-space:normal !important;text-align:left !important;transform:none !important;opacity:1 !important;
    box-shadow:none !important;max-width:100% !important;overflow:visible !important;background:none !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .node-footer > button{position:static !important;left:auto !important;top:auto !important;
    min-width:0 !important;max-width:100% !important;}                                    /* a System disc's chips are placed on its rim: here they sit in the bar */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .ink-ent{border-style:solid !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card .footer-sep,html :is(#alto-ink-host,#alto-ink-measure) .ink-card svg{display:none !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-see{margin:3px 0 0 !important;font-size:9.5px !important;line-height:1.25 !important;font-style:italic !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-crumb{position:absolute !important;margin:0 !important;padding:0 !important;font-size:10px !important;line-height:16px !important;font-style:italic !important;font-family:inherit !important;
    white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;}
  /* a horizontal timeline's compact sheets (flowStage COMP): half the padding, the number and kind on the title line, the chips one running line,
     nesting by the left edge's weight. The type sizes above are not touched. */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp{padding:2.5px 4px 3px !important;border-radius:4px !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .node-title{margin:0 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .node-title .node-order{font-weight:400 !important;margin:0 4px 0 0 !important;color:#555 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-run{margin:1px 0 0 !important;padding:0 !important;font-size:10px !important;line-height:1.3 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-nm{border-bottom:1px dotted #555 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-pc{display:inline-block !important;max-width:100% !important;text-indent:0 !important;}   /* a name (and its dot) is one piece: never split over two lines */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-run.ink-runin{display:inline !important;margin:0 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-nm.ink-rule{border-bottom-style:solid !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-dot{color:#777 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .ink-sum{margin:1px 0 0 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp:is(.ink-d1,.ink-d2){border-left-width:3px !important;}   /* the left edge is the unit's colour stripe (below) */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp.ink-d3{border-left:3px dotted #555 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp.ink-unit{padding:2px 5px !important;}
  /* a unit heading ("16 TRIAL") is a hub card: its box is snug on paper (Luke 2026-12-08), normal cards keep their padding */
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.hub.ink-unit.ink-snug{padding:2px 9px 2px !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-unit.ink-snug :is(.node-title,.node-order){line-height:1.1 !important;}
  html :is(#alto-ink-host,#alto-ink-measure) .ink-card.ink-comp .node-title .ink-kind{font-weight:400 !important;color:#666 !important;text-transform:uppercase !important;white-space:nowrap !important;}   /* (the kind word: on at the roomy density levels only) */
  .ink-world,.ink-world *{animation:none !important;transition:none !important;}   /* the picture is a still */
  html.print-pic .ink-tile{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
  #alto-ink-host.pic-light .ink-world :is(*,*::before,*::after){-webkit-filter:none;filter:none;}
  #alto-ink-host.pic-light .ink-world :is(*::before,*::after){box-shadow:none !important;text-shadow:none !important;}   /* no glow or drop shadow on paper */
  #alto-ink-host.pic-light #glass-slab{display:none !important;}   /* the page's coloured glass behind the units (repainted by its own script): white paper instead */
  .ink-tile .ink-head{position:absolute;left:0;right:0;top:0;height:11px;font:italic 7.5px/11px Georgia,serif;color:#555;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
  @media print{
    #alto-print-msg{display:none !important;}
    /* the outline, then every detail page: one sheet break between the two */
    html.printing.print-full .print-ol-doc,html.printing.print-full .print-tl-doc{break-after:page;page-break-after:always;}
    html.printing.print-timeline.print-all #print-all{display:block !important;}
    /* the picture */
    html:is(.printing.print-ink,.print-pic) #canvas,html:is(.printing.print-ink,.print-pic) #detail-page,
    html:is(.printing.print-ink,.print-pic) #print-all,html:is(.printing.print-ink,.print-pic) #print-timeline-host{display:none !important;}
    html:is(.printing.print-ink,.print-pic) #alto-ink-host{display:block !important;}
    html.print-pic #alto-ink-host :is(#bldg-root,#wpal-root){display:block !important;}
    html.print-pic #alto-ink-host :is(#bldg-root .bl-ui,#wpal-root .wp-bar){display:none !important;}   /* its controls are not the picture */   /* a blueprint or an atlas is hidden on paper; its picture is the page */
    html:is(.printing.print-ink,.print-pic),html:is(.printing.print-ink,.print-pic) body{min-height:0 !important;height:auto !important;}   /* 100vh body = a blank last sheet */
    html:is(.printing.print-ink,.print-pic) .ink-tile{position:relative;overflow:hidden;contain:size layout paint;break-after:page;page-break-after:always;margin:24px 0 0 24px;}
    html:is(.printing.print-ink,.print-pic) .ink-tile:last-child{break-after:auto;page-break-after:auto;}
    html:is(.printing.print-ink,.print-pic) .ink-tile .ink-in{position:absolute;transform-origin:0 0;}
    html.printing.print-ink #alto-ink-host *{color:#000 !important;background:none !important;background-image:none !important;
      box-shadow:none !important;text-shadow:none !important;filter:none !important;
      -webkit-backdrop-filter:none !important;backdrop-filter:none !important;mix-blend-mode:normal !important;
      border-color:#555 !important;outline-color:#555 !important;animation:none !important;transition:none !important;
      -webkit-text-fill-color:#000 !important;}
    html.printing.print-ink #alto-ink-host *::before,html.printing.print-ink #alto-ink-host *::after{background:none !important;
      background-image:none !important;box-shadow:none !important;filter:none !important;-webkit-backdrop-filter:none !important;
      backdrop-filter:none !important;border-color:#555 !important;color:#000 !important;animation:none !important;}
    html.printing.print-ink #alto-ink-host img,html.printing.print-ink #alto-ink-host canvas{filter:grayscale(1) contrast(1.1) !important;}
    html.printing.print-ink #alto-ink-host .ink-world .node{opacity:1 !important;}
    html.printing.print-ink #alto-ink-host .ink-world .node-card{background:#fff !important;border:1px solid #333 !important;
      border-radius:10px !important;}
    html.printing.print-ink #alto-ink-host .ink-world .node-tag,html.printing.print-ink #alto-ink-host .ink-world .node-order,
    html.printing.print-ink #alto-ink-host .ink-world .node-desc{color:#333 !important;-webkit-text-fill-color:#333 !important;}
    html.printing.print-ink #alto-ink-host .ink-world .node-title{font-weight:700 !important;}
    html.printing.print-ink #alto-ink-host .ink-world button{background:#fff !important;border:1px solid #777 !important;}
    html.printing.print-ink #alto-ink-host .ink-world .phase-label{background:#fff !important;border:1px solid #333 !important;border-radius:8px;}
    /* the page's fit-to-window zoom is for the screen: on paper a CSS px is a CSS px. The page also sizes <body> as 100vw / zoom,
       which on a sheet is wider than the sheet, and the browser then shrinks the whole print to fit that width */
    html:is(.printing.print-ink,.print-pic){zoom:1 !important;--alto-zoom:1 !important;}
    html:is(.printing.print-ink,.print-pic):not(.mobile) body{width:auto !important;height:auto !important;min-height:0 !important;}
    html.printing.print-ink #alto-ink-host .ink-card .node-desc,html.printing.print-ink #alto-ink-host .ink-card .node-tag,
    html.printing.print-ink #alto-ink-host .ink-card .node-order,html.printing.print-ink #alto-ink-host .ink-see,
    html.printing.print-ink #alto-ink-host .ink-crumb{color:#333 !important;-webkit-text-fill-color:#333 !important;}
    html.printing.print-ink #alto-ink-host .ink-card .node-title{color:#000 !important;-webkit-text-fill-color:#000 !important;}
    /* a unit's colour as BORDER colour (a background is dropped when the browser's "print backgrounds" is off): a card's left edge, a unit heading's whole edge */
    html.printing.print-ink #alto-ink-host .ink-card.ink-comp[style*="--ink-u"]{border-left-color:var(--ink-u) !important;}
    html.printing.print-ink #alto-ink-host .ink-card.ink-unit[style*="--ink-u"]{border-color:var(--ink-u) !important;}
    html.printing.print-ink #alto-ink-host .ink-card.ink-comp[style*="--ink-u"]{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
    /* nothing but the sheets is laid out: a lighter preview for the browser to build, and nothing wider than the sheets to be scaled to */
    html:is(.printing.print-ink,.print-pic) body > *:not(#alto-ink-host){display:none !important;}
    html.printing.print-ink #alto-ink-host svg.ink-lines{display:block !important;}
    html.printing.print-ink #alto-ink-host svg.ink-lines line{stroke:#555 !important;fill:none !important;}
  }
</style>
<div id="alto-print-msg" role="status" aria-live="polite"><b>Preparing your print…</b><span class="apm-s"></span><span class="apm-eta" aria-hidden="true"><span class="apm-strip"></span></span><div class="apm-bar"><i></i></div><span class="apm-h"></span><a class="apm-x" role="button">Hide this</a></div>
"""

PRINT_JS = r"""<script id="alto-print-views-js">
(function(){
  if(window._altoInkStage) return;
  // Landscape sheets only. What a sheet holds in CSS px: A4 landscape, less a quarter inch all round. Safari scales a print so that
  // the document's width is the paper's, so a sheet that runs to the edge of the document runs to the edge of the paper: the
  // document is the sheet plus a quarter inch on each side (the host's width, below). On Letter, which is narrower and taller,
  // the browser scales the same sheets down by 5% to fit the width, and they then stand clear of its height too.
  var LAND = {w:1066, h:745, name:'landscape'}, PORT = {w:745, h:1066, name:'portrait'};
  var MIN_ONE = 0.5, MIN_READ = 0.42;                                                      // below these a sheet is too small to read

  function pageStyle(orient){
    var s = document.getElementById('alto-ink-page');
    if(s) s.remove();
    // the engine's own print style (@page margin 11mm) sits in the body: this one goes after it, so that it is the one that counts
    s = document.createElement('style'); s.id = 'alto-ink-page'; document.body.appendChild(s);
    s.textContent = '@media print{@page{size:' + orient + ';margin:0;}}';      // margin 0: the browser prints no header or footer; the tile's own margin is the quarter inch
  }

  // Where to cut a run of length `total` into pieces of at most `cap`, as few and as even as it can, never
  // through a box (`spans`: [start, end] of every card along this axis) and at the gap the fewest lines
  // cross (`segs`: [a, b] of every line segment along this axis; one that straddles a cut crosses it).
  // Pure, so it can be tested. Returns [[0, c1], [c1, c2], ... [cn, total]].
  function cuts(total, cap, spans, segs){
    if(total <= cap + 1) return [[0, total]];
    var out = [], y = 0;
    var cand = [];
    spans.forEach(function(b){ cand.push(b[0] - 8, b[1] + 8); });
    function crossings(c){
      var k = 0;
      for(var i = 0; i < segs.length; i++){ var a = segs[i][0], b = segs[i][1]; if((a < c && b >= c) || (b < c && a >= c)) k++; }
      return k;
    }
    function clear(c){
      for(var i = 0; i < spans.length; i++) if(spans[i][0] < c && c < spans[i][1]) return false;
      return true;
    }
    while(y < total - 1){
      var left = Math.ceil((total - y) / cap - 1e-6), ideal = y + (total - y) / left;     // an even share of what is left
      var limit = Math.min(y + cap, total);
      if(limit >= total - 1){ out.push([y, total]); y = total; break; }
      var best = -1, bestCost = 1e18;
      cand.forEach(function(c){
        if(c <= y + cap * 0.55 || c > limit || !clear(c)) return;
        // a line crossed costs one; a third of a sheet left unused costs three; running past the even share costs a little
        var cost = crossings(c) + 9 * (limit - c) / cap + 2 * Math.abs(c - ideal) / cap;
        if(cost < bestCost){ bestCost = cost; best = c; }
      });
      var end = best > 0 ? best : limit;                              // no clean gap: the cut falls at the sheet's edge
      out.push([y, end]); y = end;
    }
    if(y < total - 1) out.push([y, total]);
    return out;
  }
  window._altoInkCuts = cuts;

  // Which sheet, what scale, and where the cuts fall. Pure, so it can be tested.
  // boxes: [{x,y,w,h}] of every card; segs: optional [[x0,y0,x1,y1]] pieces of the connector lines.
  window._altoInkPlan = function(w, h, boxes, segs, maxSheets){
    var o = LAND, s, cols, rows, colCuts;
    segs = segs || [];
    var s1 = Math.min(1, o.w / w, o.h / h);
    if(s1 >= MIN_ONE){ s = s1; rows = [[0, h]]; colCuts = [[0, w]]; }
    else if(maxSheets > 0){
      // a limit was asked for: the largest scale at which the cut picture fits in that many sheets, however small
      var hi2 = Math.min(1, Math.max(o.w / w, o.h / h));
      for(s = hi2; ; s *= 0.98){
        var pw2 = o.w / s, ph2 = o.h / s;
        colCuts = cuts(w, pw2, boxes.map(function(b){ return [b.x, b.x + b.w]; }), segs.map(function(g){ return [g[0], g[2]]; }));
        rows = cuts(h, ph2, boxes.map(function(b){ return [b.y, b.y + b.h]; }), segs.map(function(g){ return [g[1], g[3]]; }));
        if(colCuts.length * rows.length <= maxSheets || s <= 0.05) break;
      }
    }
    else {
      // one continuous strip. The largest useful scale is the one that makes the picture as wide, or as tall, as a sheet
      // (never past life size); within a legible range (down to 60% of that, never below MIN_READ) take the largest scale
      // that needs the fewest sheets, so a long thin picture is not spread over more sheets than it has to be.
      var hi = Math.min(1, Math.max(o.w / w, o.h / h)), lo = Math.max(MIN_READ, Math.min(hi, 0.6)), least = 1e9;
      hi = Math.max(hi, MIN_READ); s = hi;
      for(var t = hi; t >= lo - 1e-9; t -= 0.005){
        var np = Math.ceil(w * t / o.w - 1e-6) * Math.ceil(h * t / o.h - 1e-6);
        if(np < least){ least = np; s = t; }
      }
      var cap = 40;                                                   // never an unbounded stack of sheets
      for(var guard = 0; guard < 40; guard++){
        var pw = o.w / s, ph = o.h / s;
        colCuts = cuts(w, pw, boxes.map(function(b){ return [b.x, b.x + b.w]; }), segs.map(function(g){ return [g[0], g[2]]; }));
        rows = cuts(h, ph, boxes.map(function(b){ return [b.y, b.y + b.h]; }), segs.map(function(g){ return [g[1], g[3]]; }));
        if(colCuts.length * rows.length <= cap || s <= 0.1) break;
        s *= 0.9;
      }
    }
    cols = colCuts.length;
    return {orient:o.name, w:o.w, h:o.h, s:s, cols:cols, colCuts:colCuts, rows:rows};
  };


  // ── Outline sheets ─────────────────────────────────────────────────────────
  // IND: how far a child sits in under its parent; GAP: between cards; TRUNK: where a parent's line runs (from its left edge);
  // STUB: how far down a child its line meets it; COLGAP: between columns on a sheet (print px); HDR: the "continued" line.
  var FL = {IND:16, GAP:7, TRUNK:6, STUB:11, COLGAP:20, HDR:16};
  var SHEET_W = LAND.w, SHEET_H = LAND.h;
  /* The ink sheet's height follows the paper the reader's browser defaults to. Safari and Chrome scale a print so the document's width (the sheet
     plus a quarter inch each side, 1114 px) is the paper's: on US Letter (792 x 612 pt) that is 0.711 pt a px, and the A4 sheet's 745 px left ~65 pt
     blank at the foot of every page (Luke's Civ Pro ran to a 5th page, 2026-12-08, 1.9.532). Where Letter is the paper (US, Canada, Mexico...) the
     sheet is 790 px high: still on one page at a full 0.75 pt a px (24 + 790 = 814 of Letter's 816 px), so a browser that does not scale cannot spill
     it either. Elsewhere, and when the locale names no country, the A4 sheet as before, which fits both papers. (_altoInkPaper 'a4'/'letter': tests.) */
  var LETTER_H = 790, LETTER_LANDS = /-(US|CA|MX|PH|CL|CO|VE|CR|PA|DO|PR|GT|SV|NI)$/i;
  function inkPaper(){
    var o = window._altoInkPaper, l = '';
    if(o !== 'a4' && o !== 'letter'){ try { l = (navigator.languages && navigator.languages[0]) || navigator.language || ''; } catch(e){}
      o = LETTER_LANDS.test(l) ? 'letter' : 'a4'; }
    SHEET_H = o === 'letter' ? LETTER_H : LAND.h;
    return o;
  }

  // Break cards, in order, into exactly K columns of at most H (layout px), never through a card, preferring breaks between
  // whole branches (a unit, then a section...) and never right after a parent so that it is left alone at the foot of a
  // column, and an even fill. h: heights; d: outline depths; first[i]: card i is the first child of the card before it;
  // F: {GAP, HDR}. A column that starts inside a branch (d > 0) also holds the "continued" line. Pure, so it can be
  // tested. Returns [[a, b), ...] (b exclusive) or null when it cannot be done.
  function packColumns(h, d, first, K, H, F){
    var n = h.length; if(!n || K < 1 || K > n) return null;
    var pre = [0], i, j, a, b;
    for(i = 0; i < n; i++) pre.push(pre[i] + h[i]);
    function used(a, b){ return pre[b] - pre[a] + F.GAP * (b - a - 1) + (d[a] > 0 ? F.HDR + F.GAP : 0); }
    function brk(a){ if(!a) return 0; var c = d[a] <= 0 ? -0.05 : d[a] === 1 ? 0.01 : d[a] === 2 ? 0.07 : 0.14; return first[a] ? c + 0.6 : c; }
    var INF = 1e18, f = [], from = [];
    for(j = 0; j <= K; j++){ f.push([]); from.push([]); for(i = 0; i <= n; i++){ f[j].push(INF); from[j].push(-1); } }
    f[0][0] = 0;
    for(j = 1; j <= K; j++) for(b = j; b <= n; b++) for(a = b - 1; a >= j - 1; a--){
      if(f[j-1][a] >= INF) continue;
      var u = used(a, b); if(u > H) continue;
      var lo = (H - u) / H, c = f[j-1][a] + lo * lo + brk(a);
      if(c < f[j][b]){ f[j][b] = c; from[j][b] = a; }
    }
    if(f[K][n] >= INF) return null;
    var out = [], e = n;
    for(j = K; j >= 1; j--){ var st = from[j][e]; out.unshift([st, e]); e = st; }
    return out;
  }
  window._altoInkPack = packColumns;

  /* The ink-saver DENSITY and INCLUDE list (Luke 2026-12-09, "a density slider on ink saver printing, with the least dense being how it was before we
     started seriously shrinking it", then "not just a sliding scale, but a checklist of what a user wants to include in ink saver").
     The slider is spacing and size only. Level 4 (the default) is the print as 1.9.538 sets it; level 0 is the print as 1.9.502 set it. Per level: gap = the
     column gap in print px (gm: that many times the gap between boxes instead), cap = how far above the type floor a set number of sheets may grow the type
     (1 = never: the 1.9.530 rule; 1e9 = as 1.9.502), snug = the unit headings' small box, runin = the cases and rules run on after the summary (a layout of the
     dense end). Never touched at any level: the type floor, the card clipping / overlap fixes, the Letter sheet, the paper reserve. The checklist (INK_INC)
     is what is printed; its default is the print as 1.9.538 sets it (all on, but the kind word). An outline's sheets are as ever. */
  var INK_LEVELS = [
    {n:'Roomy',    gap:20,  gm:0,   cap:1e9,  runin:0, snug:0},
    {n:'Relaxed',  gap:12,  gm:0,   cap:1.12, runin:0, snug:0},
    {n:'Balanced', gap:7.5, gm:0,   cap:1.04, runin:1, snug:1},
    {n:'Compact',  gap:0,   gm:2.5, cap:1,    runin:1, snug:1},
    {n:'Densest',  gap:0,   gm:1,   cap:1,    runin:1, snug:1}
  ];
  var DENSITY_HINT = ['Widest gaps between columns and roomy headings; bigger type when the sheets allow.', 'Wide gaps; bigger type when the sheets allow.',
    'Narrower gaps and snug headings; a little bigger type when the sheets allow.', 'Tight gaps; the smallest type allowed.', 'Tightest gaps; the smallest type allowed.'];
  // what the sheets may print: [id, words, on by default, needs]. needs: a page's own data the box only means something with (the box is hidden without it)
  var INK_INC = [
    ['units',   'Unit headings', 1, ''], ['nums', 'Card numbers', 1, ''], ['kinds', 'Kind of each card (EVENT, RULE ...)', 0, ''],
    ['sums',    'Card summaries', 1, ''], ['chips', 'Case and rule names under a card', 1, ''], ['stars', '★ case summaries', 1, 'stars'],
    ['cons',    'Considerations', 1, 'cons'], ['ck', 'Run-down checklists', 1, 'ck'],
    ['srule',   'Short forms: R. and §', 1, ''], ['swords', 'Short words in summaries (ct., w/, &)', 1, ''], ['stitles', 'Short titles and headings', 1, ''],
    ['snames',  'Short names for considerations', 1, 'names']
  ];
  function incHas(need){                                          // (the names are built, so a page without them carries no trace of them: its print block is byte-identical)
    if(!need) return true;
    var D = function(k){ return window['_ALTO_' + k] || null; };
    if(need === 'stars'){ var t = D('CHIP' + 'SUM'); return !!t && Object.keys(t).length > 0; }
    if(need === 'cons'){ var c = D('INK' + 'CONS'); return !!c && Object.keys(c).length > 0; }
    if(need === 'ck'){ var k = D('INK' + 'CK'); return !!k && k.length > 0; }
    if(need === 'names'){ var n = D('INK' + 'CONS') || {}; return Object.keys(n).some(function(x){ return n[x] !== x; }); }
    return true;
  }
  function wantInc(){
    var o = {}, st = {}, v = window._altoInkInclude;
    if(v == null){ try{ v = JSON.parse(localStorage.getItem('alto-ink-include') || 'null'); }catch(e){ v = null; } }
    if(v && typeof v === 'object') st = v;
    INK_INC.forEach(function(x){ o[x[0]] = st[x[0]] == null ? x[2] : (+st[x[0]] ? 1 : 0); });
    return o;
  }
  function wantDensity(){
    var v = window._altoInkDensity;
    if(v == null){ try{ v = localStorage.getItem('alto-ink-density'); }catch(e){ v = null; } }
    if(v == null || v === '') return 4;
    v = Math.round(+v);
    return v >= 0 && v <= 4 ? v : 4;
  }
  window._altoInkLevels = INK_LEVELS;
  var dens = INK_LEVELS[4], inc = wantInc();                      // the level and the include list the print being staged uses (flowStage sets them)

  function wantSheets(){
    var v = window._altoInkSheets;
    if(v == null){ try{ v = +localStorage.getItem('alto-ink-sheets'); }catch(e){ v = 0; } }
    v = Math.round(+v || 0);
    return v > 0 ? Math.min(v, 8) : 0;
  }

  // the select in the notes panel's PRINT list, put under the ink-saver button whenever the dialog is opened (the homepage's
  // own dialog has its own copy of this)
  // the page's own format, named as its tile names it (the dialog says "Ink-saver columns", "Ink-saver chart", ... by the view)
  function fmtName(){
    var de = document.documentElement, c = de.classList;
    if(document.getElementById('bldg-root')) return 'blueprint';
    if(c.contains('alto-palace')) return 'map';
    if(c.contains('alto-solar')) return 'system';
    if(c.contains('alto-lanes')) return 'Horizontal';
    if(window._ALTO_OUTLINE && window._ALTO_OUTLINE.kids) return 'Outline';
    return 'Timeline';
  }
  // what each option puts on the paper (the homepage's dialog has its own copy of these words: home_template.html printChoices)
  // Every format has the same two: Ink-saver (compact columns) and Picture (the page's own view, enlarged).
  function listLabel(){
    var k = window._altoStudySheetKind || '';                       // study_sheet.py: what page 1 is, when the format has one
    return k === 'system' ? 'Unit map + card list' : k ? 'Route + card list' : 'Card list';
  }
  function sheetsSelect(){
    var ink = document.querySelector('#share-dialog .print-opt[data-print="ink"]'); if(!ink) return;
    if(ink.textContent !== 'Ink-saver') ink.textContent = 'Ink-saver';
    var ll = listLabel(), wl = {timeline: ll, full: ll + ' + detail pages'};
    Object.keys(wl).forEach(function(m){
      var bt = document.querySelector('#share-dialog .print-opt[data-print="' + m + '"]');
      if(bt && bt.textContent !== wl[m]) bt.textContent = wl[m];
      if(bt) bt.setAttribute('data-pk', window._altoStudySheetKind ? 'study' : '');
    });
    var sel = document.getElementById('ink-sheets'), v = wantSheets();
    if(!sel){
      var o = [[0, 'as few sheets as still read'], [1, '1 sheet'], [2, '2 sheets'], [3, '3 sheets'], [4, '4 sheets'], [6, '6 sheets']];
      var lab = document.createElement('label'); lab.className = 'print-sheets';
      lab.innerHTML = 'Ink-saver: fit to <select id="ink-sheets">' + o.map(function(x){ return '<option value="' + x[0] + '">' + x[1] + '</option>'; }).join('') + '</select>';
      ink.parentNode.insertBefore(lab, ink.nextSibling);
      sel = lab.querySelector('select');
    }
    sel.value = String(v);
    if(sel.value !== String(v)) sel.value = '0';
    var dl = document.getElementById('ink-density-box');                 // the density slider, with the Ink-saver choice only; an outline's sheets are as ever
    if(!dl){
      dl = document.createElement('div'); dl.id = 'ink-density-box'; dl.className = 'print-density';
      dl.innerHTML = '<span>Ink-saver spacing: <b class="pd-name"></b></span><input type="range" id="ink-density" min="0" max="4" step="1" aria-label="Ink-saver spacing">' +
        '<span class="pd-ends"><span>Roomy</span><span>Densest</span></span><span class="pd-hint"></span>';
      var ll2 = sel.parentNode; ll2.parentNode.insertBefore(dl, ll2.nextSibling);
    }
    dl.hidden = fmtName() === 'Outline';
    var il = document.getElementById('ink-include-box');
    if(!il){
      il = document.createElement('div'); il.id = 'ink-include-box'; il.className = 'print-include';
      il.innerHTML = '<span class="pi-h">Ink-saver includes:</span>' + INK_INC.map(function(x){
        return '<label data-need="' + x[3] + '"><input type="checkbox" data-inc="' + x[0] + '"> <span></span></label>'; }).join('');
      il.querySelectorAll('label').forEach(function(lb, i){ lb.querySelector('span').textContent = INK_INC[i][1]; });
      dl.parentNode.insertBefore(il, dl.nextSibling);
    }
    il.hidden = dl.hidden;
    var iv = wantInc();
    il.querySelectorAll('label').forEach(function(lb){ var cb = lb.querySelector('input'); cb.checked = !!iv[cb.getAttribute('data-inc')]; lb.hidden = !incHas(lb.getAttribute('data-need')); });
    var dv = wantDensity(); dl.querySelector('input').value = String(dv);
    dl.querySelector('.pd-name').textContent = INK_LEVELS[dv].n; dl.querySelector('.pd-hint').textContent = DENSITY_HINT[dv];
    var pic = document.querySelector('#share-dialog .print-opt[data-print="pic"]');
    if(pic && !document.getElementById('pic-sheets')){
      var pl = document.createElement('label'); pl.className = 'print-sheets';
      pl.innerHTML = 'Picture: sheets <select id="pic-sheets"><option value="0">as few as still read</option><option value="1">1 (the whole picture)</option><option value="2">2</option><option value="4">4</option></select>';
      pic.parentNode.insertBefore(pl, pic.nextSibling);
      pl.querySelector('select').value = String(picSheets());
    }
  }
  function density(t){
    var v = Math.max(0, Math.min(4, Math.round(+t.value) || 0));
    window._altoInkDensity = v;
    try{ localStorage.setItem('alto-ink-density', String(v)); }catch(err){}
    var b = t.closest('.print-density');
    if(b){ b.querySelector('.pd-name').textContent = INK_LEVELS[v].n; b.querySelector('.pd-hint').textContent = DENSITY_HINT[v]; }
  }
  document.addEventListener('input', function(e){ if(e.target && e.target.id === 'ink-density') density(e.target); }, true);
  document.addEventListener('change', function(e){
    var t = e.target, id = t && t.getAttribute && t.getAttribute('data-inc');
    if(!id) return;
    var iv = wantInc(); iv[id] = t.checked ? 1 : 0; window._altoInkInclude = iv;
    try{ localStorage.setItem('alto-ink-include', JSON.stringify(iv)); }catch(err){}
  }, true);
  document.addEventListener('change', function(e){
    var t = e.target;
    if(t && t.id === 'pic-sheets'){ window._altoPicSheets = +t.value || 0; try{ localStorage.setItem('alto-pic-fit', String(window._altoPicSheets)); }catch(err){} return; }
    if(t && t.id === 'ink-density'){ density(t); return; }
    if(!t || t.id !== 'ink-sheets') return;
    window._altoInkSheets = +t.value || 0;
    try{ localStorage.setItem('alto-ink-sheets', String(window._altoInkSheets)); }catch(err){}
  }, true);
  (function hook(){
    var sh = window.AltoShare;
    if(sh && typeof sh.open === 'function' && !sh._inkSheets){
      var open0 = sh.open; sh._inkSheets = 1;
      sh.open = function(){ var r = open0.apply(this, arguments); try{ sheetsSelect(); }catch(e){} return r; };
    }
    sheetsSelect();
    // the dialog is also opened by the share button itself, which does not come through AltoShare.open
    try{
      new MutationObserver(function(){ if(!document.getElementById('ink-sheets')) try{ sheetsSelect(); }catch(e){} })
        .observe(document.body, {childList:true});
    }catch(e){}
  })();
  // The dialog's own Print buttons call the engine's function directly (not window.altoPrint), so they went without the message:
  // take their clicks first and send them through it.
  document.addEventListener('click', function(e){
    var b = e.target && e.target.closest && e.target.closest('#share-dialog .print-opt[data-print]');
    if(!b || typeof window.altoPrint !== 'function' || !window.altoPrint._altoPrep) return;
    e.preventDefault(); e.stopImmediatePropagation();
    window.altoPrint(b.getAttribute('data-print'));
  }, true);

  // Auto: as few sheets as still read (the scale at which the description text is about 4.3pt on paper; a crib sheet's own limit).
  // SLACK: the scale the sheets are drawn at, of the largest that fits.
  var AUTO_SCALE = 0.5, SLACK = 0.975;
  /* A compact (horizontal timeline) print at a set number of sheets never sets its type smaller than INK_FLOOR (Luke 2026-12-07, "we cannot make text any
     smaller, but you may shrink the margin between columns a bit more to compensate, but capped at 75% of current margin"): the scale of his 4-sheet Civ Pro
     print in Safari on 1.9.523, where a card's description is 4.16pt on Letter. The only extra room is the gap between columns, down to COLGAP_MIN (75% of the
     1.9.523 gap of 10 print px). Cards that still do not fit go on an extra sheet and are reported (_altoInkLast.short), never clipped. */
  var INK_FLOOR = 0.509, COLGAP_MIN = 7.5, PAPER_SPARE = 0.005;

  // The outline as compact sheets. Returns false when this page is not an outline tree (the picture is drawn instead).
  /* a horizontal timeline as a tree for the sheets (Luke 2026-11-26, "please fix horizontal timeline print ink saver to be like it is for
     outline"): each unit a heading card, its events under it in page order, every card nested in an event under that event (lanes.py nestOf) */
  function lanesTree(){
    var L = window._ALTO_LANES;
    if(typeof NODES === 'undefined' || !NODES.length) return null;
    var ev = (L && L.ev) || null, has = {}, par = {}, kids = {}, act = {}, units = [], order = NODES.slice();
    NODES.forEach(function(n){ has[n.id] = 1; });
    if(ev) NODES.forEach(function(n){ var e = ev[n.id] || {}, pp = e.p, q = pp && ev[pp];
      if(pp && pp !== n.id && has[pp] && q && (q.l || 'main') === (e.l || 'main')){ par[n.id] = pp; (kids[pp] = kids[pp] || []).push(n.id); } });
    else {
      // every other format (a timeline, a system, a palace, a world or a building): the cards in the order the page numbers them, each under
      // the card it is nested in when the page says so, under its unit
      var key = function(n){ var o = (typeof NODE_ORDER_MAP !== 'undefined' && NODE_ORDER_MAP[n.id]) || ''; return String(o).split(/[^0-9]+/).filter(Boolean).map(Number); };
      var idx0 = {}; NODES.forEach(function(n, i){ idx0[n.id] = i; });
      order.sort(function(a, b){ var x = key(a), y = key(b);
        for(var i = 0; i < Math.max(x.length, y.length); i++){ if((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0); }
        return idx0[a.id] - idx0[b.id]; });
      NODES.forEach(function(n){ var pp = n.parent || n.nest; if(pp && pp !== n.id && has[pp] && typeof pp === 'string'){ par[n.id] = pp; (kids[pp] = kids[pp] || []).push(n.id); } });
      var pos = {}; order.forEach(function(n, i){ pos[n.id] = i; });
      Object.keys(kids).forEach(function(k){ kids[k].sort(function(a, b){ return pos[a] - pos[b]; }); });
    }
    var seqs = typeof ACT_SEQS !== 'undefined' ? ACT_SEQS : [], meta = typeof PHASE_META !== 'undefined' ? PHASE_META : [];
    seqs.forEach(function(ids, a){ (ids || []).forEach(function(i){ if(act[i] == null) act[i] = a; }); });
    var named = seqs.length > 1 || (meta[0] && meta[0].label);
    if(named) seqs.forEach(function(ids, a){ var pm = meta[a]; if(!pm) return;
      units.push({a:a, n:String(pm.no != null ? pm.no : a + 1), t:(pm.label.split(' \u2014 ')[1] || pm.label)}); });
    return {par:par, kids:kids, act:act, units:units, order:order};
  }
  // A card's number with its unit prefix in plain numbers, whatever the screen's numerals are (the ink print is numbered, not roman): III.7 -> 3.7, IV.2.a -> 4.2.a
  function arabicUnit(t){
    return String(t).replace(/^(\s*)([IVXLCDM]+)(?=$|[.\-\s])/, function(m, sp, r){
      var v = {I:1, V:5, X:10, L:50, C:100, D:500, M:1000}, n = 0, i;
      for(i = 0; i < r.length; i++){ var a = v[r[i]], b = v[r[i + 1]] || 0; n += a < b ? -a : a; }
      return sp + n; });
  }
  // A horizontal timeline's compact card (see flowStage): "1.4 Title  COURT" on one line, the chips as one running line of names
  // (dotted underline; a rule's solid), a depth class for the left edge's weight.
  /* The ink-saver print's short forms (Luke 2026-12-07, "we only need R. and then the number + subsections if listed. Likewise, for 28USC, we only need the
     § designation"): Fed. R. Civ. P. 15(a)(2) -> R. 15(a)(2), 28 U.S.C. § 1332 -> § 1332 (any spelling of either, only before a number). Paper only: the
     card on screen and the stored text are as they were. */
  var INK_FRCP = /\b(?:Fed(?:eral|\.)?\s*R(?:ules?|\.)?\s*(?:of\s+)?Civ(?:il|\.)?\s*P(?:ro(?:c(?:edure|\.)?)?|\.)?|F\.?\s?R\.?\s?C\.?\s?P\.?)\s*(?=\d)/g;
  var INK_USC28 = /\b28\s*U\.?\s?S\.?\s?C\.?(?:\s*A\.?)?\s*(?:(§§?)\s*)?(?=\d)/g;
  function inkShort(t){ return t.replace(INK_FRCP, 'R. ').replace(INK_USC28, function(m, ss){ return (ss || '§') + ' '; }); }
  window._altoInkShort = inkShort;
  function inkShortAll(root){
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null), tn, todo = [];
    while((tn = w.nextNode())) todo.push(tn);
    todo.forEach(function(x){ var v = x.nodeValue, v2 = inkShort(v); if(v2 !== v) x.nodeValue = v2; });
  }
  /* Word short forms in a compact card's summary on paper (Luke 2026-12-07, "ya, ink saver only"): whole words, in this order (longer phrases first),
     the first letter's case kept (Federal -> Fed.; SJ, JMOL, PJ, SMJ are always capitals). Never inside quotes or a case name ("X v. Y"), never in
     titles, chips, the screen or the stored text. Edit INK_WORDS to change the list: [pattern source, short form, keep case?]. */
  var INK_WORDS = [
    ['judg(?:e)?ment as a matter of law', 'JMOL', 0],
    ['summary judg(?:e)?ment', 'SJ', 0],
    ['personal jurisdiction', 'PJ', 0],
    ['subject[- ]matter jurisdiction', 'SMJ', 0],
    ['judg(?:e)?ments', 'Js.', 0],
    ['judg(?:e)?ment', 'J.', 0],
    ['jurisdictions?', 'juris.', 1],
    ['rule(?= \\d)', 'r.', 1],
    ['federal', 'fed.', 1],
    ['courts', 'cts.', 1],
    ['court', 'ct.', 1],
    ['without', 'w/o', 1],
    ['with', 'w/', 1],
    ['evidence', 'evid.', 1],
    ['diversity', 'div.', 1],
    ['complaints', 'compls.', 1],
    ['complaint', 'compl.', 1],
    ['and', '&', 0],                                        // Luke 2026-12-08: and, information, because
    ['information', 'info', 1],
    ['because', 'b/c', 1],
    ['questions', 'Qs', 0],                                 // Luke 2026-12-08 (R10)
    ['question', 'Q', 0],
    ['discovery', 'disc.', 1],
    ['general', 'gen.', 1],
    ['interest', 'int.', 1],
    ['specific', 'spec.', 1],
    ['procedur(?:e|al)', 'proc.', 1],
    ['preclusion', 'precl.', 1],
    ['transaction', 'trans.', 1],
    ['representation', 'rep.', 1],
    ['supplemental', 'supp.', 1],
    ['statutory', 'stat.', 1],
    ['substantive', 'subst.', 1],
    ['arbitration', 'arb.', 1],
    ['certification', 'cert.', 1]
  ];
  var INK_WORDS_RE = new RegExp('\\b(?:' + INK_WORDS.map(function(w){ return '(' + w[0] + ')'; }).join('|') + ')(?![\\w-])', 'gi');
  // the spans left alone: quoted text, and a case name (capitalised words, or "of", "the", "&"..., on both sides of " v. ")
  var INK_KEEP_RE = /"[^"]*"|“[^”]*”|(?:[A-Z][\w.'&’-]*,?\s+(?:(?:of|the|and|for|de|ex rel\.|&)\s+)*)+v\.\s+(?:(?:of|the|and|for|&)\s+)*[A-Z][\w.'&’-]*(?:,?\s+(?:(?:of|&)\s+)?[A-Z][\w.'&’-]*)*/g;
  var INK_LEAD = /^(?:The|A|An|In|Under|See|Cf|By|For|From|On|At|To|Of|With|Without|If|When|Where|While|After|Before|But|And|Or|So|No|Not|Only|Its|This|That|These|Those|Each|Every|Any|Some|All|Both|Neither|Either|Once|Since|Because|Unless|Until|As|Also|Then|Thus|Here|There|Even|Just|Is|Was|Are|Were|Does|Did|Do|Can|May|Must|Should|Would|Could|Will|Why|How|What|Who|Which|Absent|Per|Upon|Into|Over|Between|Against|Without|Within)$/;
  function inkWords(t){
    var out = '', last = 0, m;
    var swap = function(x){ return x.replace(INK_WORDS_RE, function(m0){
      var at = arguments[arguments.length - 2], src = arguments[arguments.length - 1];
      // a capitalised word inside a title-cased name stays ("Attorney General", "General Motors"): a capitalised word right before it (not one
      // that just opens a sentence: "The Court held", "Under Rule 12") or right after it (Luke 2026-12-08)
      if(/^[A-Z]/.test(m0)){
        var lw = /(?:^|[^\w'\u2019])([A-Z][\w'\u2019&-]*)\s+$/.exec(src.slice(0, at));
        if((lw && !INK_LEAD.test(lw[1])) || /^\s+[A-Z]/.test(src.slice(at + m0.length))) return m0;
      }
      for(var k = 1; k < arguments.length - 2; k++) if(arguments[k] !== undefined){
        var w = INK_WORDS[k - 1], r = w[1];
        if(w[2] && /^[A-Z]/.test(m0)) r = r.charAt(0).toUpperCase() + r.slice(1);
        return r;
      }
      return m0; }).replace(/\.\./g, '.'); };
    INK_KEEP_RE.lastIndex = 0;
    while((m = INK_KEEP_RE.exec(t))){ out += swap(t.slice(last, m.index)) + m[0]; last = m.index + m[0].length; }
    return out + swap(t.slice(last));
  }
  window._altoInkWords = inkWords;
  /* A title's and a unit heading's words, short on paper (Luke 2026-12-08: "abbreviating unit headers/node titles ... to fit on one line"):
     Rule(s) -> R. (not in "Rules Enabling Act"), Government -> Gov., Statement -> Stmt., Federal -> Fed., Alternative -> Alt., Without -> w/o;
     a unit heading also drops "the" ("Before Suit: Arbitration Clause", "Choosing Court & Filing Complaint"). Case names ("X v. Y") are kept. */
  var INK_TITLE = [
    ['judgment as a matter of law', 'JMOL'],                  // Luke 2026-12-08: "you may shorten this to JMOL (R. 50(A))"
    ['rules? enabling act', null],
    ['rules?', 'R.'],
    ['government', 'Gov.'],
    ['statement', 'Stmt.'],
    ['federal', 'Fed.'],
    ['alternative', 'Alt.'],
    ['without', 'w/o']
  ];
  var INK_TITLE_RE = new RegExp('\\b(?:' + INK_TITLE.map(function(w){ return '(' + w[0] + ')'; }).join('|') + ')(?!\\w)', 'gi');   // ("Federal-to-State" too)
  function inkTitle(t, unit){
    var out = '', last = 0, m;
    var swap = function(x){
      x = x.replace(INK_TITLE_RE, function(m0){
        for(var k = 1; k < arguments.length - 2; k++) if(arguments[k] !== undefined) return INK_TITLE[k - 1][1] || m0;
        return m0; });
      if(unit) x = x.replace(/(^|[\s:(])the\s+/gi, '$1');
      return x.replace(/\.\./g, '.');
    };
    INK_KEEP_RE.lastIndex = 0;
    while((m = INK_KEEP_RE.exec(t))){ out += swap(t.slice(last, m.index)) + m[0]; last = m.index + m[0].length; }
    return out + swap(t.slice(last));
  }
  window._altoInkTitle = inkTitle;
  function inkTitleIn(te, unit){                              // the title's own text, not its number
    if(!te) return;
    var w = document.createTreeWalker(te, NodeFilter.SHOW_TEXT, null), tn, todo = [];
    while((tn = w.nextNode())) if(!(tn.parentNode.closest && tn.parentNode.closest('.node-order'))) todo.push(tn);
    todo.forEach(function(x){ var v = x.nodeValue, v2 = inkTitle(v, unit); if(v2 !== v) x.nodeValue = v2; });
  }
  function inkWordsIn(root){                                  // every text in it but the chips' (a summary's run-in rule/case line)
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null), tn, todo = [];
    while((tn = w.nextNode())) if(!(tn.parentNode.closest && tn.parentNode.closest('.ink-run, .ink-nm'))) todo.push(tn);
    todo.forEach(function(x){ var v = x.nodeValue, v2 = inkWords(v); if(v2 !== v) x.nodeValue = v2; });
  }
  // a horizontal timeline's card, compact: the number on the title line; the cases and rules as one running line, each name in one piece
  function inkCompact(cl, it, nm){
    cl.classList.add('ink-comp', 'ink-d' + Math.min(it.d, 3));
    var te = cl.querySelector('.node-title'), no = cl.querySelector('.node-order'), tg = cl.querySelector('.node-tag');
    if(te){
      if(!no && nm){ no = document.createElement('span'); no.className = 'node-order'; no.textContent = nm; }
      if(no && inc.nums){ no.textContent = arabicUnit(no.textContent.trim()); te.insertBefore(no, te.firstChild); }
    }
    if(!inc.sums) cl.querySelectorAll('.node-desc').forEach(function(e){ e.remove(); });
    if(!inc.nums && no){ no.remove(); no = null; }
    if(inc.swords) cl.querySelectorAll('.node-desc').forEach(inkWordsIn);   // the summary's words, short (INK_WORDS)
    if(inc.stitles) inkTitleIn(te, false);                                  // and the title's (INK_TITLE)
    // no kind word (EVENT, DOCTRINE, RULE, ...) on paper: it cost a line on many cards (Luke 2026-12-07, "Lets cut those labels out entirely for ink saver print");
    // the roomiest density level has it back, as 1.9.502 printed it
    if(tg){ if(inc.kinds && te){ tg.classList.add('ink-kind'); te.appendChild(document.createTextNode(' ')); te.appendChild(tg); } else tg.remove(); }
    var foot = cl.querySelector('.node-footer'), names = [];
    cl.querySelectorAll('.node-footer .ink-ent, .node-footer .esym-btn').forEach(function(b){
      var t = (b.getAttribute('title') || '').trim(); if(!t){ var c = b.cloneNode(true); c.querySelectorAll('.alto-lbl').forEach(function(e){ e.remove(); }); t = c.textContent.replace(/\s+/g, ' ').trim(); }
      if(!t) return;
      var lb = b.querySelector('.alto-lbl'), sp = document.createElement('span');
      sp.className = 'ink-nm' + (/\bRule\b|U\.S\.C\.|§|\bFed\. R\./.test(t) ? ' ink-rule' : '');
      sp.textContent = t; if(lb) sp.appendChild(lb.cloneNode(true));
      names.push(sp);
    });
    if(!inc.chips) names.length = 0;                          // (the case and rule names under a card: off)
    if(foot){
      /* the running line may start on the description's last line when the whole first name fits in the room left there (Luke 2026-12-07: his
         "Fed. R. Civ. P. 16" sat alone under "...pretrial order."). Each name is one unbreakable piece (inline-block: it goes on a line whole or starts the
         next), its dot rides with the name before it, and it never joins the title line: with no description just above, the line stands alone as ever. */
      var run = document.createElement('div'); run.className = 'ink-run';
      names.forEach(function(sp, k){
        var pc = document.createElement('span'); pc.className = 'ink-pc'; pc.appendChild(sp);
        if(k < names.length - 1){ var d = document.createElement('span'); d.className = 'ink-dot'; d.textContent = '\u00a0\u00b7'; pc.appendChild(d); }
        if(k) run.appendChild(document.createTextNode(' ')); run.appendChild(pc);
      });
      if(!names.length) foot.remove();
      else {
        var ds = foot.previousElementSibling, host = ds && ds.classList.contains('node-desc') && /\S/.test(ds.textContent) ? ds : null;
        while(host && host.lastElementChild && /^(P|DIV|UL|OL|LI|BLOCKQUOTE)$/.test(host.lastElementChild.tagName) &&
              !/\S/.test(host.lastElementChild.nextSibling ? host.lastElementChild.nextSibling.textContent || '' : '')) host = host.lastElementChild;
        if(host && /^(UL|OL)$/.test(host.tagName)) host = null;
        if(host && dens.runin){
          var ri = document.createElement('span'); ri.className = 'ink-run ink-runin';
          while(run.firstChild) ri.appendChild(run.firstChild);
          host.appendChild(document.createTextNode(' ')); host.appendChild(ri); foot.remove();
        }
        else foot.replaceWith(run);
      }
    }
    if(inc.srule) inkShortAll(cl);
  }
  // Deal cards (item indices) into a flex-column box, a unit heading and the card after it in one group; w: the column's width (layout px).
  function dealCards(box, items, list, w){
    for(var q = 0; q < list.length; q++){
      var it = items[list[q]], nx = items[list[q + 1]];
      if(it.unit && nx){ var g = document.createElement('div'); g.className = 'ink-grp'; g.style.width = w + 'px';
        g.appendChild(it.el); g.appendChild(nx.el); box.appendChild(g); q++; }
      else { it.el.style.setProperty('width', w + 'px', 'important'); box.appendChild(it.el); }
    }
  }
  // The browser's own column filling (column-fill:auto), counted: cards in order down a column of H, a unit heading never last in its column.
  // Returns [[a, b), ...] of exactly the K columns it takes, or null when more than K are needed (a count only: the printer does the real flow).
  function nextFit(h, d, first, K, H, F){
    var n = h.length, out = [], a = 0;
    while(a < n){
      if(out.length >= K) return null;
      var y = 0, b = a;
      while(b < n && (b === a || y + F.GAP + h[b] <= H)){ y += (b > a ? F.GAP : 0) + h[b]; b++; }
      while(b - a > 1 && d[b - 1] === 0 && b < n) b--;               // (a heading at the foot goes over with its card)
      out.push([a, b]); a = b;
    }
    while(out.length < K) out.push([n, n]);
    return out;
  }
  function flowStage(){
    var O = window._ALTO_OUTLINE, LT = (!O || !O.kids) ? lanesTree() : null;   // every format but an outline is set the compact way
    if((!O || !O.kids) && !LT) return false;
    if(typeof NODES === 'undefined' || !NODES.length) return false;
    var par = LT ? LT.par : (O.parent || {}), kids = LT ? LT.kids : (O.kids || {}), num = LT ? {} : (O.num || {}), byId = {}, items = [], seen = {};
    /* a horizontal timeline's sheets are set compact (Luke 2026-11-29, four sheets for his exam): one running head per sheet, the number and kind on the title
       line, the cases and rules as one running line, nesting by the weight of the left edge, half the padding and gaps. Type sizes are as they were. */
    var COMP = !!LT, HEADPX = COMP ? 11 : 0;
    dens = INK_LEVELS[COMP ? wantDensity() : 4];                   // (the density slider and the include list: horizontal timelines and the like; an outline's sheets are as ever)
    inc = {}; INK_INC.forEach(function(x){ inc[x[0]] = x[2]; }); if(COMP) inc = wantInc();
    /* A compact print is NOT packed into columns by us: the engine flows the cards down a CSS multi-column box, each column as full as the sheet
       really allows (no slack: Luke 2026-12-05). We pick the text scale by a next-fit count, then deal the engine's own columns out to the sheets. */
    var PW = SHEET_W, PH = SHEET_H;
    FL.IND = COMP ? 0 : 16; FL.GAP = COMP ? 3.5 : 7; FL.HDR = COMP ? 0 : 16;
    FL.COLGAP = COMP ? 10 : 20;   // compact (lanes) sheets: half the old gap between columns; the freed width goes to the cards (Luke 2026-12-05)
    /* a compact sheet's gap between columns is the gap between its boxes (Luke 2026-12-07, "shrink the margins between columns to be the same as margins
       between boxes"; this replaces the 75% cap): FL.GAP layout px, so FL.GAP * s print px at text scale s. Other sheets: FL.COLGAP print px, as ever. */
    var colGap = function(s){ return COMP ? (dens.gm ? FL.GAP * s * dens.gm : dens.gap) : FL.COLGAP; };
    var NUMOF = function(id){ return COMP ? (((typeof NODE_ORDER_MAP !== 'undefined' && NODE_ORDER_MAP[id]) || '') + '') : (num[id] || ''); };
    var sumSeen = {};
      @@INKCONS0@@
    NODES.forEach(function(n){ byId[n.id] = n; });
    var curUA = null;                                                 // the unit (its index) the cards being walked are under: a heading may be left off, the unit stays
    function walk(id, dep, up){
      if(!byId[id] || seen[id]) return;
      seen[id] = 1; items.push({id:id, d:dep, p:par[id] || up || '', ua:curUA});
      (kids[id] || []).forEach(function(k){ walk(k, dep + 1); });
    }
    if(LT && LT.units.length){
      LT.units.forEach(function(u){
        curUA = u.a;
        var hid = '\u0001u' + u.a; items.push({id:hid, d:0, p:'', unit:u, title:u.n + '  ' + u.t}); seen[hid] = 1;
        LT.order.forEach(function(n){ if(!par[n.id] && LT.act[n.id] === u.a) walk(n.id, 1, hid); });
      });
      curUA = null;
      LT.order.forEach(function(n){ if(!par[n.id]) walk(n.id, 1); });
    }
    else (LT ? LT.order : NODES).forEach(function(n){ if(!par[n.id]) walk(n.id, 0); });
    if(!inc.units) items = items.filter(function(it){ return !it.unit; });         // (the headings off: each card still knows its unit, for the colour and the sheet's running head)
    if(items.filter(function(it){ return !it.unit; }).length !== NODES.length) return false;
    var idx = {}; items.forEach(function(it, i){ idx[it.id] = i; });

    // links that are not parent -> child, kept as "See also"
    var see = {};
    var tree = {}; items.forEach(function(it){ if(it.p) tree[it.p + '|' + it.id] = 1; });
    document.querySelectorAll('#world svg [data-edge]').forEach(function(e){
      var v = (e.getAttribute('data-edge') || '').split('|');
      if(v.length !== 2 || tree[v[0] + '|' + v[1]] || tree[v[1] + '|' + v[0]] || idx[v[0]] == null || idx[v[1]] == null) return;
      (see[v[0]] = see[v[0]] || {})[v[1]] = 1; (see[v[1]] = see[v[1]] || {})[v[0]] = 1;
    });

    // each unit's own colour (the one its band and chips have on screen), kept as a border colour so it prints with "print backgrounds" off
    var unitCol = function(a){          // (colorRaw is the unit's solid hue; --phaseN is its 9% band tint)
      var m = (typeof PHASE_META !== 'undefined' && PHASE_META[a]) || null; return m ? (m.colorRaw || '') : '';
    }, curU = '';
    // one compact copy of every card
    for(var i = 0; i < items.length; i++){
      if(items[i].unit) curU = unitCol(items[i].unit.a); else if(items[i].ua != null) curU = unitCol(items[i].ua);
      items[i].u = COMP ? curU : '';
      if(items[i].unit){                                               // a unit's heading (a horizontal timeline): its numeral and name, as the line's label has them
        var uh = document.createElement('div'); uh.className = 'node-card ink-card hub ink-unit';
        uh.innerHTML = '<span class="node-order"></span><span class="node-title"></span>';
        uh.querySelector('.node-order').textContent = items[i].unit.n; uh.querySelector('.node-title').textContent = COMP && inc.stitles ? inkTitle(items[i].unit.t, true) : items[i].unit.t;
        if(COMP && dens.snug) uh.classList.add('ink-snug');
        items[i].el = uh; continue;
      }
      var el = document.getElementById('node-' + items[i].id), card = el && el.querySelector('.node-card');
      if(!card) return false;
      var cl = card.cloneNode(true);
      cl.removeAttribute('id'); cl.removeAttribute('style');
      cl.className = 'node-card ink-card' + (items[i].d === 0 ? ' hub' : '');
      cl.querySelectorAll('[id]').forEach(function(e){ e.removeAttribute('id'); });
      cl.querySelectorAll('[class*="aed-"], [class*="alto-edit"], .alto-fshadow, .node-unit, .era-badge, .weight-badge').forEach(function(e){ e.remove(); });
      @@INKSUM@@
      @@INKCONS1@@
      // Ink-saver leaves out every chip that shows only a glyph, icon or colour (Luke 2026-11-28): a chip stays when it carries a text label
      // (a case's name, a Rule, a U.S.C. section: an axis that names its values), judged by what it shows, not by its kind. A letter/★ badge
      // (.alto-lbl) rides with a chip that stays and does not by itself make an icon-only chip stay.
      cl.querySelectorAll('.csym-btn, .esym-btn, .tsym-btn').forEach(function(b){
        var c = b.cloneNode(true); c.querySelectorAll('svg, img, canvas, .alto-lbl').forEach(function(e){ e.remove(); });
        if(!/[\p{L}\p{N}]/u.test(c.textContent || '')) b.remove();
      });
      cl.querySelectorAll('.node-footer').forEach(function(f){ if(!f.querySelector('button')) f.remove(); });
      cl.querySelectorAll('.csym-btn, .tsym-btn').forEach(function(b){
        var t = b.getAttribute('title') || '';
        if(!t){ b.remove(); return; }
        var sp = document.createElement('span'); sp.className = 'ink-ent'; sp.textContent = t;
        var lb = b.querySelector('.alto-lbl'); if(lb) sp.appendChild(lb.cloneNode(true));          // a case's letter/★ stays with its chip
        b.parentNode.replaceChild(sp, b);
      });
      cl.querySelectorAll('button').forEach(function(b){ b.removeAttribute('title'); b.removeAttribute('onclick'); });
      // A System page keeps the number, tag, title and description inside a .sol-body that only shows when the
      // disc is enlarged, and draws the resting disc with a .sol-face, skin canvases and a scrim. A sheet shows the card, so the
      // text comes back out to the card (in its own order), the disc's dressing goes, and the chips lose the places pool() gave them.
      var sb = cl.querySelector(':scope > .sol-body');
      if(sb) sb.replaceWith.apply(sb, [].slice.call(sb.childNodes));
      cl.querySelectorAll('.sol-scrim, .sol-face, .sol-more, .sol-lbl, .sol-dot, canvas').forEach(function(e){ e.remove(); });
      cl.querySelectorAll('.node-footer, .node-footer *').forEach(function(e){ e.removeAttribute('style'); });
      var te = cl.querySelector('.node-title');
      items[i].title = te ? te.textContent.replace(/\s+/g, ' ').trim() : '';
      if(COMP) inkCompact(cl, items[i], NUMOF(items[i].id));
      @@INKCONS2@@
      var refs = Object.keys(see[items[i].id] || {}).sort(function(a, b){ return idx[a] - idx[b]; })
        .map(function(k){ return num[k] ? window._altoP(num[k]) : ''; }).filter(Boolean);
      if(refs.length){
        var sd = document.createElement('div'); sd.className = 'ink-see'; sd.textContent = 'See also ' + refs.join(', ');
        cl.appendChild(sd);
      }
      items[i].el = cl;
    }
    @@INKCK@@
    var n = items.length, d = items.map(function(it){ return it.d; });
    var first = items.map(function(it, i){ return i > 0 && it.p && items[i-1].id === it.p ? 1 : 0; });

    // measure them off to the side, at the sheet's own pixel size (the page's fit-to-window zoom is for the screen)
    var meas = document.createElement('div'); meas.id = 'alto-ink-measure'; meas.className = 'ink-flow';
    items.forEach(function(it){ meas.appendChild(it.el); });
    document.body.appendChild(meas);
    var root = document.documentElement, z0 = root.style.getPropertyValue('zoom'), zp = root.style.getPropertyPriority('zoom');
    root.style.setProperty('zoom', '1', 'important');
    var result = null;
    try{
      var heightsAt = function(Wl){
        items.forEach(function(it){ it.el.style.width = (Wl - FL.IND * it.d) + 'px'; });
        return items.map(function(it){ return it.el.getBoundingClientRect().height; });
      };
      // floor: when the caller only needs to know whether this many sheets reach that scale (the auto search goes up sheet by sheet), a column
      // count is tried at the floor first: one layout says "no" where the search below spends a dozen. A count that reaches it is searched as ever.
      var bestFor = function(sheets, floor){
        var best = null;
        for(var C = 1; C <= 5; C++){
          var K = C * sheets; if(K > n) continue;
          var tryS = function(s){
            var Wp = (PW - (C - 1) * colGap(s)) / C, Wl = Wp / s, h = heightsAt(Wl), cols = (COMP ? nextFit : packColumns)(h, d, first, K, (PH - HEADPX) / s, FL);
            return cols ? {s:s, C:C, Wl:Wl, h:h, cols:cols, sheets:sheets} : null;
          };
          if(floor && !tryS(floor)) continue;
          var r = tryS(1);
          if(!r){
            var lo = 0.2, hi = 1, got = tryS(lo);
            if(!got) continue;
            for(var it2 = 0; it2 < 11; it2++){
              var mid = (lo + hi) / 2, g = tryS(mid);
              if(g){ lo = mid; got = g; } else hi = mid;
            }
            r = got;
          }
          if(!best || r.s > best.s + 1e-9) best = r;
        }
        return best;
      };
      var want = wantSheets(), FLOOR = COMP && want ? INK_FLOOR : 0;
      if(want){
        result = bestFor(want);
        // under the floor: the floor, with the columns the fit chose (the cards then need more than the sheets asked for: the loop below)
        // over the floor: the floor too (Luke 2026-12-08: freed room went into bigger type, 4.27pt not 4.16pt, and Safari spilled 2 cards onto a 5th sheet;
        // the room the short forms and snug headings free is the paper's reserve, never bigger text)
        // (the density level's cap: the roomier levels let the type grow above the floor, up to FLOOR * cap, as 1.9.502 did without a limit)
        var sT = result && FLOOR ? Math.max(FLOOR, Math.min(result.s, FLOOR * dens.cap)) : 0;
        if(result && FLOOR && result.s !== sT){ var up = result.s > FLOOR, Wf = (PW - (result.C - 1) * colGap(sT)) / result.C / sT; result = {s:sT, C:result.C, Wl:Wf, h:heightsAt(Wf), cols:null, sheets:want, over:!up}; }
      }
      else for(var sh = 1; sh <= 8; sh++){
        var rr = bestFor(sh, sh < Math.min(8, n) ? AUTO_SCALE / (COMP ? SLACK : 1) : 0);
        if(rr){ result = rr; if(rr.s * (COMP ? SLACK : 1) >= AUTO_SCALE) break; }      /* (a compact print's text is never below the floor once the slack is taken: 4.3pt, not smaller than the print it replaces) */
      }
      if(result){                                                      // a little under the limit, so the breaks can fall where they should
        var fin = null, sl = SLACK;
        for(var tries = 0; tries < 6 && !fin; tries++, sl = 1 - (1 - sl) / 2){
          var s2 = Math.max(result.s * sl, FLOOR), Wp2 = (PW - (result.C - 1) * colGap(s2)) / result.C, Wl2 = Wp2 / s2, h2 = heightsAt(Wl2);
          var cols2 = (COMP ? nextFit : packColumns)(h2, d, first, result.C * result.sheets, (PH - HEADPX) / s2, FL);
          if(cols2 || result.over) fin = {s:s2, C:result.C, Wl:Wl2, h:h2, cols:cols2, sheets:result.sheets};
        }
        if(fin) result = fin; else result.h = heightsAt(result.Wl);
      }
      if(result && COMP){
        // the real thing: every card laid down a multi-column box of the sheet's height, columns running off to the right; the columns
        // (the engine's own breaks, at the cards' real heights) are dealt out C to a sheet. Too many for the sheets: first the gap between
        // columns is already the gap between boxes (colGap), so the type a hair smaller, never under the floor; still too many: an extra sheet, reported.
        var sc = Math.max(result.s, FLOOR), gp = colGap(sc), tries2 = 0, want0 = wantSheets();
        for(;;){
          var C0 = result.C, Wl0 = (PW - (C0 - 1) * gp) / C0 / sc, gap0 = gp / sc, Hl0 = (PH - HEADPX) / sc;
          var mc = document.createElement('div'); mc.className = 'ink-flowdoc';
          mc.style.cssText = 'width:' + (C0 * Wl0 + (C0 - 1) * gap0) + 'px;height:' + Hl0 + 'px;column-gap:' + gap0 + 'px;';
          meas.appendChild(mc);
          items.forEach(function(it){ it.el.style.cssText = '--ink-u:' + (it.u || '') + ';'; });
          dealCards(mc, items, items.map(function(it, ii){ return ii; }), Wl0);
          var mr = mc.getBoundingClientRect().left;
          var colOf = items.map(function(it){ return Math.round((it.el.getBoundingClientRect().left - mr) / (Wl0 + gap0)); });
          var ncol = Math.max.apply(null, colOf) + 1, cap0 = C0 * result.sheets, done = ncol <= cap0, free = 0;
          // a set number of sheets keeps PAPER_SPARE of its columns' height free: Luke's Safari laid his cards out ~3% taller on paper than its
          // own screen measure (1.9.523: fit at 0.509, Playwright's WebKit and Chrome at 0.494), and what runs past the last sheet has nowhere to go.
          // 0.5% since 1.9.538: that 3% was the A4 sheet on Letter paper (fixed 1.9.532); Luke's Letter PDFs since then leave what WebKit's free
          // says to 0.1% (3.35% of the last column vs 3.37%), and the 3% kept a blank fifth sheet where his checklists fit (Board, 2026-12-08)
          if(done && want0){
            var mt = mc.getBoundingClientRect().top, lastB = 0;
            items.forEach(function(it, ii){ if(colOf[ii] === ncol - 1) lastB = Math.max(lastB, it.el.getBoundingClientRect().bottom - mt); });
            free = ((cap0 - ncol) * Hl0 + (Hl0 - lastB)) / (cap0 * Hl0);
            if(free < (window._altoInkPaperSpare != null ? +window._altoInkPaperSpare : PAPER_SPARE)) done = false;   // (_altoInkPaperSpare: tests only)
          }
          if(!done && !COMP && want0 && gp > COLGAP_MIN + 1e-6) gp = Math.max(COLGAP_MIN, gp - 0.625);
          else if(!done && (want0 ? tries2 < 12 && sc * 0.97 >= FLOOR - 1e-9 : tries2 < 3)){ sc *= 0.97; tries2++; if(COMP) gp = colGap(sc); }
          else {
            result = {s:sc, C:C0, Wl:Wl0, gapPx:gp, h:result.h, cols:colOf, ncol:ncol, sheets:Math.max(Math.ceil(ncol / C0), want0 && !done && !CHROMIUM ? result.sheets + 1 : 0), real:true,
                      asked:want0, short:want0 && ncol > cap0 ? ncol - cap0 : 0, spare:!done, free:free};
            /* (2026-12-07, the Board: Chrome prints no blank sheet: the cards that fit the sheets asked for print on them, and a sheet the paper needs
               is added at beforeprint (_altoInkMore). WebKit/Safari keeps the reserve sheet as 1.9.525 did: Luke prints in Safari, its paper runs ~3%
               taller, and a card cut off is worse than an extra page; beforeprint can still fill it.) */
            break;
          }
          items.forEach(function(it){ meas.appendChild(it.el); it.el.style.width = ''; }); mc.remove();
        }
      }
    } finally {
      if(z0) root.style.setProperty('zoom', z0, zp); else root.style.removeProperty('zoom');
    }
    if(!result){ meas.remove(); return false; }

    // the running head of a sheet: the units on it (and, when its first column starts inside an event, which one)
    var unitOf = function(i){ for(var j = i; j >= 0; j--){ if(items[j].unit) return items[j].unit;
        if(items[j].ua != null) for(var q = 0; q < LT.units.length; q++) if(LT.units[q].a === items[j].ua) return LT.units[q]; }
      return null; };
    var headFor = function(cs){
      if(!cs.length) return '';
      var a = cs[0][0], b = cs[cs.length - 1][1] - 1, u0 = unitOf(a), u1 = unitOf(b), t = [];
      if(u0) t.push(u0.n + ' ' + u0.t); if(u1 && u1 !== u0) t.push(u1.n + ' ' + u1.t);
      var out = t.join('  \u2013  ');
      if(d[a] > 0 && items[a].p && idx[items[a].p] != null && !items[idx[items[a].p]].unit) out += '  \u203a  ' + items[idx[items[a].p]].title + ' (continued)';
      return out;
    };
    if(COMP){
      /* the sheets: EVERY sheet holds the whole run of cards, one wrapping flex box of the sheet's height (its columns running on to the right), and shows
         only its own C columns through a window the width of the sheet. The paper's own text sets every break, so a card that wraps longer on paper than on
         screen (Safari's PDF) pushes the cards after it on into the next column, the next sheet, and is never cut at a sheet's edge (Luke's 4-sheet Civ Pro
         print lost 12 cards on 1.9.523: each sheet was its own box, and what ran over made a column past the edge). Cards past the last sheet: inkTail. */
      var hostC = document.createElement('div'); hostC.id = 'alto-ink-host'; hostC.className = 'ink-flow';
      var sc2 = result.s, C2 = result.C, gp2 = result.gapPx || FL.COLGAP, gap2 = gp2 / sc2, Hl2 = (PH - HEADPX) / sc2, innerW2 = C2 * result.Wl + (C2 - 1) * gap2;
      var pitch2 = result.Wl + gap2, nSh = Math.max(1, result.sheets), runW = (nSh * C2 + 4) * pitch2;
      items.forEach(function(it){ it.el.style.cssText = it.u ? '--ink-u:' + it.u + ';' : ''; });
      // sheet k's box: every card up to the end of sheet k+1 (paper only pushes cards on; one sheet's worth either way is room enough). The cards two
      // sheets back and more only hold their place (hidden: not painted, so a card's text is on the paper once).
      var sheetOf = function(ii){ return Math.floor(result.cols[ii] / C2); };
      var mkTile = function(sh2){
        var tile2 = document.createElement('div'); tile2.className = 'ink-tile';
        tile2.style.cssText = 'width:' + SHEET_W + 'px;height:' + SHEET_H + 'px;';
        var in2 = document.createElement('div'); in2.className = 'ink-in ink-win';
        in2.style.cssText = 'left:0;top:' + HEADPX + 'px;width:' + innerW2 + 'px;height:' + Hl2 + 'px;transform:scale(' + sc2 + ');overflow:hidden;';
        var fd = document.createElement('div'); fd.className = 'ink-flowdoc';
        fd.style.cssText = 'width:' + runW + 'px;height:' + Hl2 + 'px;column-gap:' + gap2 + 'px;';
        var upto = [];
        items.forEach(function(it, ii){ if(sheetOf(ii) <= sh2 + 1) upto.push(ii); });
        var own = {}, keep = [], saved = items.map(function(it){ return it.el; });
        items.forEach(function(it, ii){ if(sheetOf(ii) === sh2) own[ii] = 1; });
        upto.forEach(function(ii){
          if(!own[ii]){ var c = items[ii].el.cloneNode(true); c.classList.add('ink-dup'); c.setAttribute('aria-hidden', 'true');
            if(sheetOf(ii) < sh2 - 1) c.style.visibility = 'hidden';
            items[ii].el = c; }
        });
        dealCards(fd, items, upto, result.Wl);                          // (a card's own sheet has the card itself; the others a copy)
        items.forEach(function(it, ii){ it.el = saved[ii]; });
        fd.style.marginLeft = (-sh2 * C2 * pitch2) + 'px';
        var mine = [];
        items.forEach(function(it, ii){ if(Math.floor(result.cols[ii] / C2) === sh2) mine.push(ii); });
        var hd2 = document.createElement('div'); hd2.className = 'ink-head'; hd2.textContent = mine.length ? headFor([[mine[0], mine[mine.length - 1] + 1]]) : headFor([[items.length - 1, items.length]]);   // (a sheet the paper needed: the last unit's)
        tile2.appendChild(hd2); in2.appendChild(fd); tile2.appendChild(in2);
        return tile2;
      };
      var tiles2 = [];
      for(var sh2 = 0; sh2 < nSh; sh2++) tiles2.push(mkTile(sh2));
      tiles2.forEach(function(t){ hostC.appendChild(t); });
      meas.remove(); hostC.style.width = (SHEET_W + 48) + 'px'; document.body.appendChild(hostC);
      pageStyle('landscape');
      window._altoInkLast = {orient:'landscape', flow:true, flowed:true, w:SHEET_W, h:SHEET_H, s:sc2, cols:C2, gap:gap2, gapPx:gp2, sheets:nSh,
                             asked:result.asked || 0, short:result.short || 0, spare:!!result.spare, free:result.free || 0, floor:result.asked ? INK_FLOOR : 0, pitch:pitch2};
      // the paper's own layout, once the browser lays the sheets out for print: cards that run past the last sheet get one more (never cut off)
      window._altoInkMore = function(){
        var h = document.getElementById('alto-ink-host'), L = window._altoInkLast;
        if(h !== hostC || !L || !L.flowed) return 0;
        var ts = h.querySelectorAll(':scope > .ink-tile'), fd = ts.length && ts[ts.length - 1].querySelector('.ink-flowdoc');
        if(!fd || !fd.offsetWidth) return 0;                                                   // (not laid out: the screen, before printing)
        var r0 = fd.getBoundingClientRect().left, k = fd.getBoundingClientRect().width / fd.offsetWidth || sc2, used = 0;
        fd.querySelectorAll('.ink-card').forEach(function(c){ var x = (c.getBoundingClientRect().left - r0) / k; used = Math.max(used, Math.floor(x / pitch2 + 0.5) + 1); });
        var need = Math.ceil(used / C2), add = 0;
        while(ts.length + add < Math.min(need, nSh + 8)){ h.appendChild(mkTile(ts.length + add)); add++; }
        if(add){ L.sheets += add; L.short = Math.max(L.short || 0, used - C2 * (L.asked || nSh)); }
        return add;
      };
      if(result.short || result.spare) try{ console.warn('Alto ink-saver: ' + result.short + ' column(s) of cards do not fit ' + result.asked + ' sheets at the smallest type allowed; they print on an extra sheet'); }catch(e){}
      return true;
    }
    // lay the columns down
    var s = result.s, C = result.C, Wl = result.Wl, Hl = (SHEET_H - HEADPX) / s, gapL = FL.COLGAP / s, h = result.h;
    var host = document.createElement('div'); host.id = 'alto-ink-host'; host.className = 'ink-flow';
    var NS = 'http://www.w3.org/2000/svg', placed = {}, k = 0;
    for(var sheet = 0; sheet < result.sheets; sheet++){
      var tile = document.createElement('div'); tile.className = 'ink-tile';
      tile.style.cssText = 'width:' + SHEET_W + 'px;height:' + SHEET_H + 'px;';
      var inner = document.createElement('div'); inner.className = 'ink-in';
      var innerW = C * Wl + (C - 1) * gapL;
      inner.style.cssText = 'left:0;top:' + HEADPX + 'px;width:' + innerW + 'px;height:' + Hl + 'px;transform:scale(' + s + ');';
      if(COMP){ var hd = document.createElement('div'); hd.className = 'ink-head'; hd.textContent = headFor(result.cols.slice(sheet * C, sheet * C + C)); tile.appendChild(hd); }
      var svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'ink-lines');
      svg.setAttribute('width', innerW); svg.setAttribute('height', Hl);
      svg.setAttribute('style', 'position:absolute;left:0;top:0;overflow:visible;');
      inner.appendChild(svg);
      var line = function(x1, y1, x2, y2){
        var l = document.createElementNS(NS, 'line');
        l.setAttribute('x1', x1); l.setAttribute('y1', y1); l.setAttribute('x2', x2); l.setAttribute('y2', y2);
        l.setAttribute('stroke', '#555'); l.setAttribute('stroke-width', 1.25); svg.appendChild(l);
      };
      for(var c = 0; c < C && k < result.cols.length; c++, k++){
        var a = result.cols[k][0], b = result.cols[k][1], x0 = c * (Wl + gapL), y = 0;
        if(d[a] > 0 && !COMP){                                          // this column starts inside a branch: say which
          var chain = [], q = items[a].p;
          while(q){ chain.unshift((num[q] ? window._altoP(num[q]) + ' ' : '') + items[idx[q]].title); q = items[idx[q]].p; }
          var cr = document.createElement('div'); cr.className = 'ink-crumb';
          cr.textContent = chain.join('  ›  ') + '  (continued)';
          cr.style.cssText = 'left:' + x0 + 'px;top:0;width:' + Wl + 'px;height:' + FL.HDR + 'px;';
          inner.appendChild(cr); y = FL.HDR + FL.GAP;
        }
        var top0 = y, here = {}, stubs = {}, colEl = null;
        if(COMP){ colEl = document.createElement('div'); colEl.className = 'ink-col';
          colEl.style.cssText = 'left:' + x0 + 'px;width:' + Wl + 'px;gap:' + FL.GAP + 'px;'; inner.appendChild(colEl); }
        for(var i2 = a; i2 < b; i2++){
          var it = items[i2], left = x0 + FL.IND * it.d, w = Wl - FL.IND * it.d;
          if(colEl){ it.el.style.cssText = 'width:' + w + 'px;' + (it.u ? '--ink-u:' + it.u + ';' : ''); colEl.appendChild(it.el); }
          else { it.el.style.cssText = 'left:' + left + 'px;top:' + y + 'px;width:' + w + 'px;'; inner.appendChild(it.el); }
          here[it.id] = {l:left, t:y, h:h[i2]};
          if(it.p){ var sy = y + Math.min(FL.STUB, h[i2] / 2); (stubs[it.p] = stubs[it.p] || []).push([left, sy]); }
          y += h[i2] + FL.GAP;
        }
        if(!COMP) Object.keys(stubs).forEach(function(pid){
          var pl = x0 + FL.IND * items[idx[pid]].d, tx = pl + FL.TRUNK, pos = here[pid];
          var ty = pos ? pos.t + pos.h : top0, by = Math.max.apply(null, stubs[pid].map(function(v){ return v[1]; }));
          line(tx, ty, tx, by);
          stubs[pid].forEach(function(v){ line(tx, v[1], v[0], v[1]); });
        });
      }
      tile.appendChild(inner); host.appendChild(tile);
    }
    meas.remove();
    host.style.width = (SHEET_W + 48) + 'px';
    document.body.appendChild(host);
    pageStyle('landscape');
    window._altoInkLast = {orient:'landscape', flow:true, w:SHEET_W, h:SHEET_H, s:s, cols:C, sheets:result.sheets, breaks:result.cols};
    return true;
  }

  // stepping the page away and back is not the person moving through the timeline: the browser's history is left alone (history_nav.py)
  function nav(fn){ if(window._altoNav && window._altoNav.quiet) window._altoNav.quiet(fn); else fn(); }
  var inkPrev = null;
  window._altoInkUnstage = function(){
    var h = document.getElementById('alto-ink-host'); if(h) h.remove();
    var ms = document.getElementById('alto-ink-measure'); if(ms) ms.remove();
    window._altoInkMore = null;
    var pm = document.getElementById('alto-pic-measure'); if(pm) pm.remove();
    var p = document.getElementById('alto-ink-page'); if(p) p.remove();
    if(inkPrev){
      var pv = inkPrev; inkPrev = null;
      try{ if(typeof window.showDetail === 'function') nav(function(){ window.showDetail(pv[0], pv[1]); }); }catch(e){}
    }
  };

  // Stage the picture. Returns false when this page has no canvas to draw.
  window._altoInkStage = function(){
    window._altoInkUnstage();
    inkPaper();
    var world = document.getElementById('world');
    if(!world) return false;
    if(window._currentDetailId && typeof window.showTimeline === 'function'){
      inkPrev = [window._currentDetailType, window._currentDetailId];
      try{ nav(function(){ window.showTimeline(); }); }catch(e){}
    }
    try{ if(flowStage()) return true; }catch(e){ var ms2 = document.getElementById('alto-ink-measure'); if(ms2) ms2.remove(); }
    var wr = world.getBoundingClientRect();
    var k = (world.offsetWidth ? wr.width / world.offsetWidth : 1) || 1;   // desktop zoom: layout px = rect px / k
    function box(el){
      var r = el.getBoundingClientRect();
      return (r.width > 0 && r.height > 0) ? {x:(r.left - wr.left) / k, y:(r.top - wr.top) / k, w:r.width / k, h:r.height / k} : null;
    }
    var boxes = [], X0 = 1e9, Y0 = 1e9, X1 = -1e9, Y1 = -1e9;
    world.querySelectorAll('.node, .phase-label').forEach(function(el){
      var b = box(el); if(!b) return;
      boxes.push(b);
      X0 = Math.min(X0, b.x); Y0 = Math.min(Y0, b.y); X1 = Math.max(X1, b.x + b.w); Y1 = Math.max(Y1, b.y + b.h);
    });
    if(!boxes.length) return false;
    X0 = Math.max(0, Math.floor(X0 - 16)); Y0 = Math.max(0, Math.floor(Y0 - 16));
    X1 = Math.ceil(X1 + 16); Y1 = Math.ceil(Y1 + 16);
    var W = X1 - X0, H = Y1 - Y0;
    boxes.forEach(function(b){ b.x -= X0; b.y -= Y0; });

    // The connector lines, as short straight pieces in the picture's own coordinates, so the cuts can keep clear of them.
    var segs = [];
    try{
      var paths = [], budget = 0;
      world.querySelectorAll('svg path, svg line, svg polyline').forEach(function(el){
        if(el.closest('defs, mask, clipPath, marker')) return;
        var cs = getComputedStyle(el);
        if(cs.stroke === 'none' || cs.fill !== 'none' && cs.fill !== 'rgba(0, 0, 0, 0)') return;
        var sm = /rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(cs.stroke);
        if(sm && (+sm[1] + +sm[2] + +sm[3]) / 3 > 190) return;                // the thin highlight laid over each line
        if(typeof el.getTotalLength !== 'function') return;
        var len = 0; try{ len = el.getTotalLength(); }catch(e){}
        if(len > 0){ paths.push([el, len]); budget += len; }
      });
      var step = Math.max(12, budget / 12000);                                 // at most about twelve thousand pieces
      paths.forEach(function(pl){
        var el = pl[0], len = pl[1], m = el.getScreenCTM(), svg = el.ownerSVGElement; if(!m || !svg) return;
        var prev = null;
        for(var d = 0; d <= len + 0.01; d += step){
          var pt = svg.createSVGPoint(); var q = el.getPointAtLength(Math.min(d, len)); pt.x = q.x; pt.y = q.y;
          var sp = pt.matrixTransform(m), cur = [(sp.x - wr.left) / k - X0, (sp.y - wr.top) / k - Y0];
          if(prev) segs.push([prev[0], prev[1], cur[0], cur[1]]);
          prev = cur;
        }
      });
    }catch(e){ segs = []; }
    var plan = window._altoInkPlan(W, H, boxes, segs, wantSheets());

    // One grey copy of the canvas. SVG paint comes from the LIVE computed style
    // (theme and state decide it, not an attribute) and is turned to grey; the
    // card mask in <defs> is left alone, it is what keeps lines out of cards.
    var proto = world.cloneNode(true);
    var live = world.querySelectorAll('svg, svg *'), copy = proto.querySelectorAll('svg, svg *');
    for(var i = 0; i < live.length && i < copy.length; i++){
      var tag = live[i].tagName.toLowerCase();
      if(!/^(path|line|rect|circle|ellipse|polyline|polygon|text|tspan|use)$/.test(tag)) continue;
      if(live[i].closest('defs, mask, clipPath, marker')) continue;
      var cs = getComputedStyle(live[i]);
      // a line is drawn as a dark stroke with a thin white highlight over it: keep the dark one, thin
      var sm = /rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(cs.stroke);
      if(sm && (+sm[1] + +sm[2] + +sm[3]) / 3 > 190 && cs.fill === 'none'){ copy[i].style.setProperty('display', 'none', 'important'); continue; }
      copy[i].style.setProperty('fill', cs.fill === 'none' ? 'none' : '#000', 'important');
      copy[i].style.setProperty('stroke', cs.stroke === 'none' ? 'none' : '#555', 'important');
      if(cs.stroke !== 'none'){ copy[i].style.setProperty('stroke-width', Math.min(parseFloat(cs.strokeWidth) || 1.5, 1.6) + 'px', 'important'); copy[i].style.setProperty('stroke-opacity', '1', 'important'); }
      copy[i].style.setProperty('filter', 'none', 'important');
      copy[i].style.setProperty('opacity', '1', 'important');
    }
    proto.querySelectorAll('#glass-slab, .phase-band, .unit-bar, .alto-fshadow, [class*="aed-"], [class*="alto-edit"]').forEach(function(e){ e.remove(); });
    proto.classList.add('ink-world');
    proto.style.cssText += ';position:relative;width:' + world.offsetWidth + 'px;height:' + world.offsetHeight + 'px;transform:none;margin:0;';

    // Every piece: the same scale, the same top-left origin on the sheet (a lone column is centred), the piece's own window
    // onto the picture. Pieces of one picture therefore line up edge to edge.
    var host = document.createElement('div'); host.id = 'alto-ink-host';
    var offX = plan.cols === 1 ? Math.max(0, (plan.w - W * plan.s) / 2) : 0;
    var n = 0;
    plan.rows.forEach(function(row){
      plan.colCuts.forEach(function(col){
        var tile = document.createElement('div'); tile.className = 'ink-tile';
        tile.style.cssText = 'width:' + Math.min(plan.w, Math.ceil((col[1] - col[0]) * plan.s) + 1) + 'px;height:' +
          Math.min(plan.h, Math.ceil((row[1] - row[0]) * plan.s) + 1) + 'px;';
        var inner = document.createElement('div'); inner.className = 'ink-in';
        inner.style.cssText = 'left:' + offX + 'px;top:0;width:' + world.offsetWidth + 'px;height:' + world.offsetHeight + 'px;' +
          'transform:scale(' + plan.s + ') translate(' + (-(X0 + col[0])) + 'px,' + (-(Y0 + row[0])) + 'px);';
        var cl = proto.cloneNode(true);
        // ids inside the svg (the card mask) must be unique per copy, with their references
        var map = {};
        cl.querySelectorAll('svg [id]').forEach(function(e){ map[e.id] = e.id + '-ink' + n; e.id = map[e.id]; });
        if(Object.keys(map).length) cl.querySelectorAll('svg, svg *').forEach(function(e){
          Array.prototype.slice.call(e.attributes).forEach(function(a){
            if(a.value.indexOf('url(#') < 0) return;
            e.setAttribute(a.name, a.value.replace(/url\(#([^)]+)\)/g, function(m, id){ return map[id] ? 'url(#' + map[id] + ')' : m; }));
          });
        });
        n++;
        inner.appendChild(cl); tile.appendChild(inner); host.appendChild(tile);
      });
    });
    host.style.width = (plan.w + 48) + 'px';
    document.body.appendChild(host);
    pageStyle(plan.orient);
    window._altoInkLast = plan;
    return true;
  };
  // ── The Picture (Luke 2026-11-30: "the actual main page picture blown up"; the Board: the WHOLE main view, the background and colours, on ONE sheet
  // in the orientation that suits it, trimmed to its content; more sheets only when the text would fall under 6pt; cut only in a gap, never through a
  // card, label or building, with the seam repeated and "Sheet n of N" on each). A copy of the live view, not a redraw.
  var PIC_MARK = 14, PIC_PAD = 28;
  // Pure: the fit. W, H: the content; bx, by: [start, end] of every solid item along each axis; N: how many sheets it may use (1 = the whole
  // picture on one sheet, however small the writing comes out; 2 or 4 = blown up larger and cut at gaps between cards, a card on one sheet only).
  // N = 0 (Auto, the default; Luke 2026-12-01, "Picture printing should very closely resemble what appears on screen"): the page at a scale that
  // still reads (PIC_READ, its card text about 5pt), across as few sheets as that needs, in the orientation that needs fewest; a picture that
  // reads on one sheet is one sheet. (A whole tall outline on one sheet came out at 7%: a sliver, nothing like the screen.)
  var PIC_READ = 0.5, PIC_FILL = 0.62, PIC_CAP = 40;
  window._altoPicPlan = function(W, H, bx, by, N){
    N = Math.max(0, N | 0); var best = null;
    if(N === 0){
      [LAND, PORT].forEach(function(o){
        var s1 = Math.min(o.w / W, o.h / H);
        // as wide as the sheet when that still reads (up to PIC_FILL), or just readable: whichever needs fewer sheets
        (s1 >= PIC_READ ? [s1] : [Math.max(PIC_READ, Math.min(o.w / W, PIC_FILL)), PIC_READ]).forEach(function(s){
          var c = [[0, W]], rw = [[0, H]];
          if(s1 < PIC_READ) for(var g = 0; g < 30; g++){
            c = cuts(W, o.w / s, bx, []); rw = cuts(H, (o.h - PIC_MARK) / s, by, []);
            if(c.length * rw.length <= PIC_CAP) break;
            s *= 0.9;
          }
          var r = {o:o, s:s, colCuts:c, rows:rw, n:c.length * rw.length};
          if(!best || r.n < best.n || (r.n === best.n && r.s > best.s + 1e-9)) best = r;
        });
      });
      return {orient:best.o.name, w:best.o.w, h:best.o.h, s:best.s, cols:best.colCuts.length, colCuts:best.colCuts, rows:best.rows, sheets:best.n,
              fill:Math.max(W * best.s / best.o.w, H * best.s / best.o.h)};
    }
    var sliced = function(cs, sp){ return cs.slice(1).some(function(q){ return sp.some(function(b){ return b[0] < q[0] - 0.5 && q[0] + 0.5 < b[1]; }); }); };
    [LAND, PORT].forEach(function(o){
      var s1 = Math.min(o.w / W, o.h / H), r = {o:o, s:s1, colCuts:[[0, W]], rows:[[0, H]]};
      if(N > 1){
        var ok = null;
        for(var s = s1; s <= s1 * (N + 1); s *= 1.02){
          var c = cuts(W, o.w / s, bx, []), rw = cuts(H, (o.h - PIC_MARK) / s, by, []);
          if(c.length * rw.length > N) break;
          if(!sliced(c, bx) && !sliced(rw, by)) ok = {o:o, s:s, colCuts:c, rows:rw};
        }
        if(ok) r = ok;
        else { r.colCuts = cuts(W, o.w / s1, bx, []); r.rows = cuts(H, (o.h - PIC_MARK) / s1, by, []); }
      }
      r.n = r.colCuts.length * r.rows.length;
      if(!best || r.s > best.s + 1e-9) best = r;
    });
    var o = best.o;
    return {orient:o.name, w:o.w, h:o.h, s:best.s, cols:best.colCuts.length, colCuts:best.colCuts, rows:best.rows, sheets:best.n,
            fill:Math.max(W * best.s / o.w, H * best.s / o.h)};
  };
  function picSheets(){
    var v = window._altoPicSheets;                                 // 0 = Auto (as few sheets as still read); 1 = the whole picture on one
    if(v == null){ try{ v = +(localStorage.getItem('alto-pic-fit') || 0); }catch(e){ v = 0; } }   // (a new key: the old one held 1 for everyone)
    v = Math.round(+v || 0); return v >= 4 ? 4 : v >= 2 ? 2 : v === 1 ? 1 : 0;
  }
  // The Picture on paper (Luke 2026-12-01: "very closely resemble what appears on screen, just being mindful of ink"): the page's own cards,
  // lines, unit colours, chips and glyphs where the page has them, on white. Every big fill (a card, a unit band, a glass panel) becomes a
  // near-white tint of its colour with a thin outline in that colour; small fills (chips, glyph tiles, dots) keep their colour; no shadows,
  // blur or glow; text too light for white paper (a dark or Retro page) is darkened, keeping its hue. Read from `src` (a copy in the document),
  // written onto the same element of `dst` (the copy that goes on the sheets) and onto `src` (so the measuring sees it too).
  function picLight(src, dst, WW, WH){
    var se = [src].concat(Array.prototype.slice.call(src.querySelectorAll('*'))), de = [dst].concat(Array.prototype.slice.call(dst.querySelectorAll('*')));
    var rgb = function(c){ var m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/.exec(c || ''); return m ? [+m[1], +m[2], +m[3], m[4] == null ? 1 : +m[4]] : null; };
    var onWhite = function(c){ return [0, 1, 2].map(function(i){ return c[i] * c[3] + 255 * (1 - c[3]); }); };       // as it shows over white paper
    var lum = function(c){ return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255; };
    var sat = function(c){ return Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2]); };
    var css = function(c){ return 'rgb(' + c.map(function(v){ return Math.round(Math.max(0, Math.min(255, v))); }).join(',') + ')'; };
    var dark = function(c){ var l = lum(c); if(l <= 0.5) return c; if(sat(c) < 40) return [40, 40, 40];   // grey/white text on a dark page: near black
      var k = 0.42 / l; return c.map(function(v){ return v * k; }); };                                         // a light colour: the same hue, darker
    var tint = function(c){ return sat(c) < 24 ? [255, 255, 255] : c.map(function(v){ return 255 - (255 - v) * 0.1; }); };   // 10% of the colour
    var set = function(i, k, v){ se[i].style.setProperty(k, v, 'important'); if(de[i]) de[i].style.setProperty(k, v, 'important'); };
    for(var i = 0; i < se.length; i++){
      var el = se[i]; if(el instanceof SVGElement){
        if(el.tagName.toLowerCase() === 'svg') continue;
        var sc = getComputedStyle(el), st = rgb(sc.stroke);
        if(st && st[3] > 0 && lum(onWhite(st)) > 0.72) set(i, 'stroke', css(dark(st[3] < 1 ? st.slice(0, 3) : st.slice(0, 3))));   // a white line on a dark page
        if(sc.filter && sc.filter !== 'none') set(i, 'filter', 'none');
        continue;
      }
      var cs = getComputedStyle(el);
      if(cs.display === 'none'){ set(i, 'background', 'none'); continue; }                      // hidden here, maybe shown by a print rule (Retro's glass slab): no fill
      var fc = rgb(cs.color), ff = rgb(cs.webkitTextFillColor);
      var own = false; for(var tn = el.firstChild; tn; tn = tn.nextSibling) if(tn.nodeType === 3 && /\S/.test(tn.nodeValue)){ own = true; break; }
      if(fc && (lum(fc) > 0.5 || own && (fc[3] < 0.3 || ff && ff[3] < 0.3))){                       // too light, or see-through (Holographic's lit titles)
        var dc = css(dark(fc.slice(0, 3))); set(i, 'color', dc); set(i, '-webkit-text-fill-color', dc);
      }
      if(cs.boxShadow !== 'none') set(i, 'box-shadow', 'none');
      if(cs.textShadow !== 'none') set(i, 'text-shadow', 'none');
      if(cs.filter !== 'none' && !/^(img|canvas|video)$/i.test(el.tagName)) set(i, 'filter', 'none');
      if((cs.backdropFilter || cs.webkitBackdropFilter || 'none') !== 'none'){ set(i, 'backdrop-filter', 'none'); set(i, '-webkit-backdrop-filter', 'none'); }
      var w = el.offsetWidth, h = el.offsetHeight;
      if(!w || !h || cs.visibility === 'hidden' || +cs.opacity === 0){ set(i, 'background', 'none'); continue; }   // not drawn here (the glass slab): no fill on paper either
      var big = w * h >= 6000 && w >= 60 && h >= 40, full = w >= 0.9 * WW && h >= 0.5 * WH;
      var bg = rgb(cs.backgroundColor), img = cs.backgroundImage !== 'none';
      if(!(bg && bg[3] > 0.02) && !img) continue;
      if(full){ set(i, 'background', 'transparent'); continue; }                                       // the page's own ground: the paper
      if(!big){                                                                                       // a chip, a glyph tile, a dot: its colour stays,
        if(img && /url\(/.test(cs.backgroundImage) === false && bg && bg[3] > 0.02) set(i, 'background-image', 'none');   // as a flat fill
        if(bg && bg[3] > 0.02 && lum(onWhite(bg)) < 0.6 && w >= 12 && h >= 12){                      // unless it is dark (a dark page's chip or glyph tile): then
          var cb = onWhite(bg); set(i, 'background', css(sat(cb) >= 40 ? tint(cb) : [246, 246, 246]));  // a light one, so its words read
          if(!(parseFloat(cs.borderTopWidth) > 0)) set(i, 'box-shadow', 'inset 0 0 0 1px ' + css(sat(cb) >= 40 ? dark(cb) : [150, 150, 150]));
        }
        continue;
      }
      var base = bg && bg[3] > 0.02 ? onWhite(bg) : [255, 255, 255];
      var bc = rgb(cs.borderTopColor), bw = parseFloat(cs.borderTopWidth) || 0;
      var acc = bc && bw > 0 && bc[3] > 0.2 && sat(bc) >= 40 ? bc.slice(0, 3) : sat(base) >= 40 ? base : bc && bw > 0 && bc[3] > 0.2 && lum(onWhite(bc)) < 0.85 ? onWhite(bc) : [170, 170, 170];
      set(i, 'background', css(tint(base)));
      if(bw > 0) set(i, 'border-color', css(dark(acc)));
      else set(i, 'box-shadow', 'inset 0 0 0 1px ' + css(dark(acc)));                                  // an outline that moves nothing
    }
  }
  window._altoPicStage = function(){
    window._altoInkUnstage();
    var world = document.getElementById('world');
    if(!world) return false;
    if(window._currentDetailId && typeof window.showTimeline === 'function'){
      inkPrev = [window._currentDetailType, window._currentDetailId];
      try{ nav(function(){ window.showTimeline(); }); }catch(e){}
    }
    ['bldg-root', 'wpal-root'].some(function(id){ var e = document.getElementById(id); if(e && e.offsetWidth > 0 && e.offsetHeight > 0){ world = e; return true; } });   // a blueprint or an atlas is the view when it is up
    var mapView = document.documentElement.classList.contains('alto-palace') || world.id === 'bldg-root' || world.id === 'wpal-root', solidPad = PIC_PAD;
    var WW = world.offsetWidth, WH = world.offsetHeight;
    var proto = world.cloneNode(true);
    proto.querySelectorAll('[class*="aed-"], [class*="alto-edit"]').forEach(function(e){ e.remove(); });
    proto.classList.add('ink-world');
    proto.style.cssText += ';position:relative;overflow:visible;width:' + WW + 'px;height:' + WH + 'px;transform:none;margin:0;';
    // a label that sticks to the edge of the screen sits where it belongs on the whole picture, not where this screen has it stuck
    (function(){ var lv = world.querySelectorAll('*'), pv = proto.querySelectorAll('*');
      for(var i = 0; i < lv.length && i < pv.length; i++){ if(getComputedStyle(lv[i]).position === 'sticky'){ var st = pv[i].style; st.setProperty('position', 'relative', 'important'); st.setProperty('left', 'auto', 'important'); st.setProperty('top', 'auto', 'important'); st.setProperty('right', 'auto', 'important'); st.setProperty('bottom', 'auto', 'important'); } } })();
    // Where everything lies is measured on a copy of the picture itself, held still off to the side (what is on the sheet is what is measured:
    // a live scene that is moving, or laid out another way on paper, would put the cuts through cards)
    var mbox = document.createElement('div'); mbox.id = 'alto-pic-measure'; mbox.style.cssText = 'position:absolute;left:-30000px;top:0;pointer-events:none;';
    var hz = parseFloat(getComputedStyle(document.documentElement).zoom) || 1;           // the page's fit-to-window zoom is for the screen; on paper it is 1
    if(hz !== 1) mbox.style.zoom = String(1 / hz);
    var mroot = proto.cloneNode(true); mbox.appendChild(mroot); document.body.appendChild(mbox);
    var light = !mapView && !document.documentElement.classList.contains('alto-solar');
    if(light) picLight(mroot, proto, WW, WH);
    var wr = mroot.getBoundingClientRect(), k = (WW ? wr.width / WW : 1) || 1;
    var X0 = 1e9, Y0 = 1e9, X1 = -1e9, Y1 = -1e9, solid = [], minFont = 1e9;
    mroot.querySelectorAll('*').forEach(function(el){
      if(el.closest('defs, mask, clipPath, marker, [class*="aed-"], [class*="alto-edit"]')) return;
      var tag = el.tagName.toLowerCase(); if(tag === 'svg' || tag === 'style' || tag === 'script') return;
      var cs = getComputedStyle(el);
      if(cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) return;
      var r = el.getBoundingClientRect(); if(!(r.width > 0 && r.height > 0)) return;
      var b = {x:(r.left - wr.left) / k, y:(r.top - wr.top) / k, w:r.width / k, h:r.height / k};
      if(b.w >= 0.9 * WW && b.h >= 0.9 * WH) return;                                   // a full-bleed backdrop is not content
      var own = false; for(var c = el.firstChild; c; c = c.nextSibling) if(c.nodeType === 3 && /\S{2}/.test(c.nodeValue)){ own = true; break; }
      if(own && !el.classList.contains('node')){                                       // words: their own extent, not that of the strip or card under them
        var tr = null; for(var c2 = el.firstChild; c2; c2 = c2.nextSibling) if(c2.nodeType === 3 && /\S/.test(c2.nodeValue)){
          var rg = document.createRange(); rg.selectNodeContents(c2); var q = rg.getBoundingClientRect();
          if(q.width > 0){ tr = tr ? {l:Math.min(tr.l, q.left), t:Math.min(tr.t, q.top), r:Math.max(tr.r, q.right), b:Math.max(tr.b, q.bottom)} : {l:q.left, t:q.top, r:q.right, b:q.bottom}; } }
        var pd = el instanceof SVGElement ? 24 : 6;                                    // a map's labels are placed by the map's own script: more room round them
        if(tr) b = {x:(tr.l - wr.left) / k - pd, y:(tr.t - wr.top) / k - pd, w:(tr.r - tr.l) / k + 2 * pd, h:(tr.b - tr.t) / k + 2 * pd};
      }
      if(own){ var fs = parseFloat(cs.fontSize); if(fs >= 6) minFont = Math.min(minFont, fs); }
      var svgEl = el instanceof SVGElement, inCard = !!el.closest('.node');
      var isSolid = el.classList.contains('node') || own ||           // (a phase label's strip is not an item: its words are)
                    (svgEl && /^(path|rect|circle|ellipse|polygon|polyline|use|text|image)$/.test(tag) && cs.fill !== 'none' && b.w >= 10 && b.h >= 10 && b.w < 0.4 * WW && b.h < 0.4 * WH);   // a building, a marker, a label: not a group
      if(!isSolid) return;                                                               // the box is the content's: cards, words, buildings (a map's empty grid is not)
      X0 = Math.min(X0, b.x); Y0 = Math.min(Y0, b.y); X1 = Math.max(X1, b.x + b.w); Y1 = Math.max(Y1, b.y + b.h);
      if(isSolid){ b.c = tag + '.' + String(el.getAttribute('class') || '').slice(0, 30); solid.push(b); }
    });
    mbox.remove();
    if(X1 <= X0 || Y1 <= Y0) return false;
    if(mapView){ X0 = 0; Y0 = 0; X1 = WW; Y1 = WH; solidPad = 0; }                      // a map is the whole map as the page shows it, streets and districts and all
    X0 = Math.floor(X0 - solidPad); Y0 = Math.floor(Y0 - solidPad); X1 = Math.ceil(X1 + solidPad); Y1 = Math.ceil(Y1 + solidPad);
    var W = X1 - X0, H = Y1 - Y0;
    var bx = solid.map(function(b){ return [b.x - X0, b.x - X0 + b.w]; }), by = solid.map(function(b){ return [b.y - Y0, b.y - Y0 + b.h]; });
    var plan = window._altoPicPlan(W, H, bx, by, picSheets());
    // the page's own background behind it (the wallpaper, or the paper colour)
    var bgEl = document.getElementById('page-bg'), bgc = bgEl && getComputedStyle(bgEl), bgCss = '';
    if(light) bgCss = 'background:#fff;';                                                    // white paper, not the wallpaper (picLight)
    else if(bgc && bgc.display !== 'none' && (bgc.backgroundImage !== 'none' || !/rgba\(.*,\s*0\)$/.test(bgc.backgroundColor)))
      bgCss = 'background-color:' + bgc.backgroundColor + ';background-image:' + bgc.backgroundImage + ';background-size:cover;background-position:center;';
    else { var pc = '#fff'; [document.getElementById('canvas'), document.body, document.documentElement].some(function(e){ var c = e && getComputedStyle(e).backgroundColor; if(c && !/rgba\(.*,\s*0\)$|transparent/.test(c)){ pc = c; return true; } }); bgCss = 'background:' + pc + ';'; }
    var host = document.createElement('div'); host.id = 'alto-ink-host'; host.className = 'pic-flow' + (light ? ' pic-light' : '');
    var single = plan.sheets === 1, N = plan.sheets, n = 0, capW = plan.w / plan.s, capH = (plan.h - (single ? 0 : PIC_MARK)) / plan.s;
    var rowSpans = by, colSpans = bx;
    plan.rows.forEach(function(row, ri){
      var r0 = row[0];
      plan.colCuts.forEach(function(col, ci){
        var c0 = col[0];
        var tw = single ? plan.w : Math.min(plan.w, Math.ceil((col[1] - c0) * plan.s) + 1), th = single ? plan.h : Math.min(plan.h, Math.ceil((row[1] - r0) * plan.s) + 1 + PIC_MARK);
        var tile = document.createElement('div'); tile.className = 'ink-tile';
        tile.style.cssText = 'width:' + tw + 'px;height:' + th + 'px;' + bgCss;
        var inner = document.createElement('div'); inner.className = 'ink-in';
        var offX = single ? (plan.w - W * plan.s) / 2 : 0, offY = single ? (plan.h - H * plan.s) / 2 : 0;
        inner.style.cssText = 'left:' + offX + 'px;top:' + offY + 'px;width:' + WW + 'px;height:' + WH + 'px;' +
          'transform:scale(' + plan.s + ') translate(' + (-(X0 + c0)) + 'px,' + (-(Y0 + r0)) + 'px);';
        var cl = proto.cloneNode(true), map = {};
        cl.querySelectorAll('svg [id]').forEach(function(e){ map[e.id] = e.id + '-pic' + n; e.id = map[e.id]; });
        if(Object.keys(map).length) cl.querySelectorAll('svg, svg *').forEach(function(e){
          Array.prototype.slice.call(e.attributes).forEach(function(a){
            if(a.value.indexOf('url(#') < 0) return;
            e.setAttribute(a.name, a.value.replace(/url\(#([^)]+)\)/g, function(m, id){ return map[id] ? 'url(#' + map[id] + ')' : m; }));
          });
        });
        var clip = document.createElement('div'); clip.className = 'ink-clip';                // the picture stops above the sheet mark
        clip.style.cssText = 'position:absolute;left:0;top:0;width:' + tw + 'px;height:' + (single ? th : th - PIC_MARK) + 'px;overflow:hidden;';
        inner.appendChild(cl); clip.appendChild(inner); tile.appendChild(clip);
        if(!single){ var mk = document.createElement('div'); mk.className = 'ink-mark'; mk.textContent = 'Sheet ' + (n + 1) + ' of ' + N;
          mk.style.cssText = 'position:absolute;right:6px;bottom:1px;font:9px/' + PIC_MARK + 'px -apple-system,sans-serif;color:#555;'; tile.appendChild(mk); }
        n++; host.appendChild(tile);
      });
    });
    host.style.width = (plan.w + 48) + 'px';
    document.body.appendChild(host);
    pageStyle(plan.orient);
    window._altoInkLast = {pic:true, light:light, orient:plan.orient, w:plan.w, h:plan.h, s:plan.s, cols:plan.cols, rows:plan.rows, sheets:plan.sheets, fill:plan.fill, minFont:minFont, solid:solid,
                           bbox:{x:X0, y:Y0, w:W, h:H}};
    return true;
  };

  // The message that says the print is being prepared, and how far along it is. Opening a page, laying out the cards and the browser
  // building its preview can take seconds each, and the page can be stopped for most of the last: nothing on screen looks like a
  // hang. The bar fills as the steps are done, then keeps creeping on the compositor (it moves while the page is stopped).
  var msg = document.getElementById('alto-print-msg');
  var CHROMIUM = /Chrome\/|Chromium\/|Edg\//.test(navigator.userAgent || '');
  /* How long each step takes on this device, learned from its own prints (localStorage, per browser engine): opening the page (from the
     tab's start to the fonts being in), laying out (ms a card) and the browser's preview (ms a node on the page, from beforeprint to afterprint).
     The preview's time is only known with the time the print window then stayed open, so its estimate is the least of the last five
     (an upper bound, tightest when the print was sent at once), skipping a run cut short (under 40% of the estimate: cancelled). The first
     print on a device uses the seeds. (Luke, 2026-12-08: a countdown and a bar that tracks the real work, so a long print never looks broken.) */
  var ETA_KEY = 'alto-print-eta-v1', ENG = CHROMIUM ? 'c' : 'w';
  var SEED = {open:CHROMIUM ? 2500 : 4000, card:CHROMIUM ? 4 : 6, node:CHROMIUM ? 0.8 : 2.5};
  function etaAll(){ try{ return JSON.parse(localStorage.getItem(ETA_KEY) || '{}') || {}; }catch(e){ return {}; } }
  function etaGet(k){
    var a = (etaAll()[ENG] || {})[k];
    if(!a || !a.length) return SEED[k];
    if(k === 'node') return Math.min.apply(null, a);
    var b = a.slice().sort(function(x, y){ return x - y; }); return b[b.length >> 1];
  }
  function etaPut(k, v){
    if(!(v > 0) || !isFinite(v)) return;
    try{ var all = etaAll(), e = all[ENG] || (all[ENG] = {}), a = e[k] || (e[k] = []);
      if(k === 'node' && a.length && v < 0.4 * etaGet('node')) return;
      a.push(+v.toPrecision(4)); while(a.length > 5) a.shift(); localStorage.setItem(ETA_KEY, JSON.stringify(all)); }catch(e){}
  }
  function nodesOnPage(){ var h = document.getElementById('alto-ink-host'); return (h || document).getElementsByTagName('*').length; }
  function cardsOnPage(){ var w = document.getElementById('world'); return w ? w.querySelectorAll('.node').length : 0; }
  function etaText(sec){
    if(sec <= 0) return 'Almost done\u2026 taking a little longer than usual';
    if(sec < 60) return 'About ' + sec + ' second' + (sec === 1 ? '' : 's') + ' left';
    var m = Math.floor(sec / 60), r = sec % 60; return 'About ' + m + ':' + (r < 10 ? '0' : '') + r + ' left';
  }
  var etaT0 = null, etaN = 0;
  var prep = {
    // the countdown and the bar from now to the end of the estimate (ms from now): both are CSS animations, so they move while the page is stopped
    eta: function(ms, text){
      if(!msg) return;
      var now = (window.performance && performance.now) ? performance.now() : Date.now();
      if(etaT0 == null) etaT0 = now;
      ms = Math.max(400, ms || 0);
      var done = now - etaT0, from = Math.max(0.03, Math.min(0.9, done / (done + ms)));
      var i = msg.querySelector('.apm-bar i'), st = msg.querySelector('.apm-strip'), t = msg.querySelector('.apm-s');
      msg.classList.remove('creep', 'err'); msg.classList.add('on', 'eta');
      if(t && text != null) t.textContent = text;
      var sec = Math.max(1, Math.ceil(ms / 1000)), step = sec > 180 ? 5 : 1, lines = [], kf = [], n = 0, id = 'apmEta' + (++etaN);
      for(var v = sec; v > 0; v -= step){ lines.push(v); }
      lines.push(0);
      // line k shows from (k*step) s to ((k+1)*step) s: a hold, then a jump of one line
      lines.forEach(function(v, k){
        var a = Math.min(100, k * step * 1000 / ms * 100), b = Math.min(100, (k + 1) * step * 1000 / ms * 100);
        if(k > 0) kf.push(Math.max(0, a - 0.001).toFixed(3) + '%{transform:translateY(' + (-(k - 1) * 1.5) + 'em);}');
        kf.push(a.toFixed(3) + '%{transform:translateY(' + (-k * 1.5) + 'em);}');
      });
      kf.push('100%{transform:translateY(' + (-(lines.length - 1) * 1.5) + 'em);}');
      var css = document.getElementById('alto-print-eta-css');
      if(!css){ css = document.createElement('style'); css.id = 'alto-print-eta-css'; document.head.appendChild(css); }
      css.textContent = '@keyframes ' + id + '{' + kf.join('') + '}@keyframes ' + id + 'b{from{transform:scaleX(' + from.toFixed(3) + ');}to{transform:scaleX(.96);}}' +
        '@keyframes ' + id + 'o{from{transform:scaleX(.96);}to{transform:scaleX(.995);}}';
      if(st){
        st.innerHTML = lines.map(function(v){ return '<span>' + etaText(v) + '</span>'; }).join('');
        st.style.animation = 'none'; void st.offsetWidth;
        st.style.animation = id + ' ' + ms + 'ms linear forwards';
      }
      if(i){ i.style.animation = 'none'; i.style.transform = 'scaleX(' + from.toFixed(3) + ')'; void i.offsetWidth;
        i.style.animation = id + 'b ' + ms + 'ms linear forwards, ' + id + 'o 60s ease-out ' + ms + 'ms forwards'; }
    },
    show: function(p, text, hint){
      if(!msg) return;
      var i = msg.querySelector('.apm-bar i'), t = msg.querySelector('.apm-s'), h = msg.querySelector('.apm-h');
      msg.classList.remove('creep', 'err'); msg.classList.add('on');
      if(i && !msg.classList.contains('eta')) i.style.transform = 'scaleX(' + Math.max(0.03, Math.min(p, 0.88)) + ')';
      if(t && text != null) t.textContent = text;
      if(h && hint != null) h.textContent = hint;
    },
    creep: function(text){
      if(!msg) return;
      this.show(0.88, text);
      void msg.offsetWidth;
      msg.classList.add('creep');
    },
    hide: function(){
      if(!msg) return;
      msg.classList.remove('on', 'creep', 'err', 'eta'); etaT0 = null;
      var i = msg.querySelector('.apm-bar i'), st = msg.querySelector('.apm-strip');
      if(i) i.style.animation = ''; if(st){ st.style.animation = ''; st.innerHTML = ''; }
    },
    _eta: {get:etaGet, put:etaPut, key:ETA_KEY},
    // something went wrong: say so, and what (a print that does nothing and says nothing cannot be reported or fixed)
    fail: function(e){
      if(!msg) return;
      this.show(0.03, 'The print could not be prepared.', String((e && (e.message || e)) || 'unknown error').slice(0, 200));
      msg.classList.add('err');
      try{ if(window.console) console.error('[alto print]', e); }catch(x){}
    }
  };
  window._altoPrep = prep;
  if(msg){
    var hideBtn = msg.querySelector('.apm-x');
    if(hideBtn) hideBtn.addEventListener('click', function(){ prep.hide(); });
  }
  // Safari cannot be told which way to print (it ignores the page's @page size and shows its dialog in portrait), and a page cannot
  // tell which way the person chose: so, for the picture, say it while they wait.
  var INK_HINT = CHROMIUM ? '' : 'Safari cannot choose the orientation for you: pick Landscape (the Picture may ask for Portrait) in the print window. ' +
    'Presets ▸ Save Current Settings as Preset… there makes it one click next time.';

  // Everything that prints goes through altoPrint: show the message first, give the browser a frame to paint it, then stage and print.
  (function(){
    var orig = window.altoPrint;
    if(typeof orig !== 'function' || orig._altoPrep) return;
    var wrapped = function(mode){
      var self = this, args = arguments, ink = mode === 'ink', pic = mode === 'pic';
      var nCards = cardsOnPage(), stEst = etaGet('card') * nCards, pvEst = etaGet('node') * nCards * 40;   // (a card is ~40 nodes on paper: the guess until staged)
      prep.show(0.7, null, ink || pic ? INK_HINT : '');
      prep.eta(stEst + pvEst, ink ? 'Fitting the cards to the sheets…' : pic ? 'Fitting the picture to the sheet…' : 'Laying out the pages…');
      var run = function(){
        var t0 = performance.now();
        try{ orig.apply(self, args); }
        catch(e){ prep.fail(e); return; }
        if(nCards) etaPut('card', (performance.now() - t0) / nCards);
        etaNodes = nodesOnPage();
        prep.eta(etaGet('node') * etaNodes + 80, 'Your browser is building the print preview\u2026');
      };
      // the card must be painted before the (blocking) staging starts: two frames say so, where a fixed 60 ms only guessed
      var go = function(){ if(window.requestAnimationFrame) window.requestAnimationFrame(run); else setTimeout(run, 60); };
      if(window.requestAnimationFrame) window.requestAnimationFrame(go); else go();
    };
    wrapped._altoPrep = 1;
    window.altoPrint = wrapped;
  })();
  // the preview's time: beforeprint to afterprint (with the time the print window stayed open: see etaGet)
  var etaNodes = 0, etaPv = 0;
  window.addEventListener('beforeprint', function(){ etaPv = performance.now(); });
  window.addEventListener('afterprint', function(){ if(etaPv && etaNodes) etaPut('node', (performance.now() - etaPv) / etaNodes); etaPv = 0; etaNodes = 0; prep.hide(); });
  // the sheets as the paper lays them out: a card the paper pushed past the last sheet gets a sheet of its own (flowStage, _altoInkMore)
  var inkTail = function(){ try{ if(window._altoInkMore) window._altoInkMore(); }catch(e){} };
  window.addEventListener('beforeprint', inkTail);
  try{ var mqP = window.matchMedia('print'); if(mqP.addEventListener) mqP.addEventListener('change', function(e){ if(e.matches) inkTail(); }); }catch(e){}

  // #altoprint=outline|full|ink: the homepage asks the page to print itself.
  function hashNow(){
    try{ return (window.__altoQuery && window.__altoQuery.hash) || location['hash'] || ''; }catch(e){ return ''; }
  }
  var m = /[#&]altoprint=(outline|full|all|ink|pic)\b/.exec(hashNow());
  if(!m) return;
  var mp = /[#&]picsheets=(\d+)/.exec(hashNow());
  if(mp) window._altoPicSheets = +mp[1];                           // how many sheets the Picture may be blown up over (0 = as few as read, 1 = one sheet)
  var ms = /[#&]sheets=(\d+)/.exec(hashNow());
  if(ms) window._altoInkSheets = +ms[1];                          // how many sheets the ink-saver print may use (0 = as few as read)
  var md = /[#&]density=(\d)/.exec(hashNow());
  if(md) window._altoInkDensity = +md[1];                         // the ink-saver density the homepage's box was set to (0 roomy ... 4 densest)
  var mi = /[#&]inc=([\w:,]+)/.exec(hashNow());
  if(mi){ var io = {}; mi[1].split(',').forEach(function(kv){ var q = kv.split(':'); if(q[0]) io[q[0]] = +q[1] ? 1 : 0; }); window._altoInkInclude = io; }   // the include list the homepage's box was set to
  var MODE = {outline:'timeline', full:'full', all:'all', ink:'ink', pic:'pic'}[m[1]];
  try{ history.replaceState(null, '', location.pathname + location.search); }catch(e){}   // a reload must not print again
  window.addEventListener('afterprint', function(){
    if(window.opener){ setTimeout(function(){ try{ window.close(); }catch(e){} }, 250); }     // the tab the homepage opened for this
  });
  var tries = 0, lastSig = '';
  prep.show(0.35, null, MODE === 'ink' || MODE === 'pic' ? INK_HINT : '');
  etaT0 = 0;                                                       // the tab's own start: opening the page is part of the wait
  var nC0 = Math.max(cardsOnPage(), 100);
  prep.eta(Math.max(0, etaGet('open') - performance.now()) + etaGet('card') * nC0 + etaGet('node') * nC0 * 40, 'Opening…');
  (function wait(){
    var w = document.getElementById('world');
    var ready = document.readyState === 'complete' && typeof window.altoPrint === 'function' && w &&
                w.querySelectorAll('.node').length > 0;
    var sig = ready ? (w.offsetHeight + ':' + w.querySelectorAll('.node').length) : '';
    if((ready && sig === lastSig) || ++tries > 300){
      prep.show(0.55, 'Loading fonts…');
      var go = function(){ etaPut('open', performance.now()); prep.show(0.65, 'Almost ready…'); try{ window.altoPrint(MODE); }catch(e){ prep.hide(); } };
      (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(function(){ if(window.requestAnimationFrame) window.requestAnimationFrame(function(){ window.requestAnimationFrame(go); }); else setTimeout(go, 50); });   // fonts are in; two frames, not a fixed 300 ms
      return;
    }
    lastSig = sig; prep.show(Math.min(0.5, 0.35 + tries * 0.01), null);
    setTimeout(wait, 40);                                         // the page is ready when two looks 40 ms apart agree (was 150)
  })();
})();
</script>"""


from .print_sketches import PAGE_CSS as _SKETCH_CSS
PRINT_CSS = PRINT_CSS.replace("  #alto-ink-host,#alto-print-msg{display:none;}\n", "  #alto-ink-host,#alto-print-msg{display:none;}\n  " + _SKETCH_CSS + "\n", 1)   # a sketch of each print option (print_sketches.py)


def print_views(brief=None) -> str:
    """The print block. A page with chip summaries (chip_summaries.py) also carries their table, the hook that lists them and its rule;
    any other page is exactly what it was without them."""
    from . import chip_summaries, ink_considerations, ink_checklists
    css, js = ink_considerations.splice(PRINT_CSS, PRINT_JS, brief)
    css, js = ink_checklists.splice(css, js, brief)
    return chip_summaries.splice(css, js, brief) + "\n"
