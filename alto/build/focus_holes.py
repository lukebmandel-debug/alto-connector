"""Focus mode never shows a line through a faded card.

Luke, 2026-12-03 (real Safari, torts in Focus, Classic gradient): "small issue in focus mode where faded lines are visible behind faded
nodes". A faded card is see-through (its opacity is what fades it, and WebKit's glass blur does not reach the line layer), so a dimmed
connector running under it showed through its body.

While `#canvas.focus-mode` is on (an enlarged card, or a held branch), each line layer — the outline's #river-svg, the horizontal
timeline's #lanes-svg, the System's #solar-svg — gets an SVG mask with a hole where every other card stands: the lines stay dimmed and
stop at the card's edge, and the card keeps its faded glass look (an opaque base would turn every faded card into a bright tile).
The holes follow the cards: the mask is redrawn on the next frame after focus starts or moves, a line layer is redrawn, or the
window resizes. While the view glides (an enlarge, a step from one enlarged card to the next) the mask is LIFTED and put back when
the glide has landed (B-1205-LANESSWIPE, Luke 2026-12-05: "moving between enlarged nodes on torts outline ... started feeling
glitchy"): WebKit re-renders a masked path every frame the board moves, and with a mask on every line (Torts: 339 paths) each glide
frame took 410-500 ms in WebKit. The engine's own cuts (blocks.py syncCuts) keep the lines off the faded cards meanwhile; off focus (and on a phone's card layout) the layers are as before, and left untouched: a class write on a line
layer with nothing to undo is still a mutation, and in WebKit it cost the System its way back from a detail page opened mid-flight.
"""

CSS = (".af-holed>:not(defs):not(.af-holes){mask:var(--af-holes);}")

JS = r"""(function(){
  var cv = document.getElementById('canvas'), root = document.documentElement; if(!cv || window._altoFocusHoles) return;
  var IDS = ['river-svg', 'lanes-svg', 'solar-svg'], NS = 'http://www.w3.org/2000/svg', raf = 0, mine = false;
  function clear(s){ if(!s.classList.contains('af-holed')) return; var d = s.querySelector(':scope > defs.af-holes'); if(d) d.remove(); s.classList.remove('af-holed'); s.style.removeProperty('--af-holes'); }   /* (nothing to undo: no write) */
  function punch(){
    raf = 0; mine = true;
    var on = cv.classList.contains('focus-mode') && !root.classList.contains('mobile');
    var cards = on ? [].slice.call(document.querySelectorAll('#world .node:not(.focused) .node-card')) : [];
    IDS.forEach(function(id){
      var s = document.getElementById(id); if(!s) return;
      if(!on){ clear(s); return; }
      var M = s.getScreenCTM && s.getScreenCTM(); if(!M) return; M = M.inverse();
      var d = s.querySelector(':scope > defs.af-holes');
      if(!d){ d = document.createElementNS(NS, 'defs'); d.setAttribute('class', 'af-holes');
        var m = document.createElementNS(NS, 'mask'); m.id = id + '-afh'; m.setAttribute('maskUnits', 'userSpaceOnUse');
        ['x', 'y'].forEach(function(k){ m.setAttribute(k, '-100000'); }); ['width', 'height'].forEach(function(k){ m.setAttribute(k, '200000'); });
        d.appendChild(m); s.insertBefore(d, s.firstChild); }
      var mk = d.firstChild, h = ['<rect x="-100000" y="-100000" width="200000" height="200000" fill="#fff"/>'];
      cards.forEach(function(c){
        if(c.closest('.hidden')) return;
        var r = c.getBoundingClientRect(); if(r.width < 2 || r.height < 2) return;
        var p = s.createSVGPoint(); p.x = r.left; p.y = r.top; var a = p.matrixTransform(M); p.x = r.right; p.y = r.bottom; var b = p.matrixTransform(M);
        var x = Math.min(a.x, b.x), y = Math.min(a.y, b.y), w = Math.abs(b.x - a.x), hh = Math.abs(b.y - a.y);
        var rad = parseFloat(getComputedStyle(c).borderTopLeftRadius) || 0;
        h.push('<rect x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + w.toFixed(1) + '" height="' + hh.toFixed(1) + '" rx="' + rad + '" fill="#000"/>');
      });
      mk.innerHTML = h.join('');
      if(performance.now() < still) return;      /* gliding: back on when it lands (lift) */
      if(!s.style.getPropertyValue('--af-holes')) s.style.setProperty('--af-holes', 'url(#' + id + '-afh)');
      if(!s.classList.contains('af-holed')) s.classList.add('af-holed');   /* (once a glide: a write the board would hear) */
    });
    setTimeout(function(){ mine = false; }, 0);
  }
  function soon(){ if(!raf) raf = requestAnimationFrame(punch); }
  /* a glide starts: lift the mask now (an MO callback, before the frame paints), put it back once it has landed */
  var still = 0, landT = 0;
  function lift(){
    still = performance.now() + (window._altoFlyMs || 420) + 60;
    IDS.forEach(function(id){ var s = document.getElementById(id); if(s && s.classList.contains('af-holed') && s.style.getPropertyValue('--af-holes')){ mine = true; s.style.removeProperty('--af-holes'); } });
    setTimeout(function(){ mine = false; }, 0);
    clearTimeout(landT); landT = setTimeout(soon, still - performance.now() + 10);
  }
  window._altoFocusHoles = {redraw: punch};
  var wasFocus = cv.classList.contains('focus-mode');
  new MutationObserver(function(){ var f = cv.classList.contains('focus-mode'); if(f && !wasFocus) lift(); wasFocus = f; soon(); setTimeout(soon, 420); }).observe(cv, {attributes: true, attributeFilter: ['class']});
  var w = document.getElementById('world');
  if(w) new MutationObserver(function(list){
    if(mine || !cv.classList.contains('focus-mode')) return;
    for(var i = 0; i < list.length; i++){
      var t = list[i].target;
      if(t.closest && t.closest('defs.af-holes')) continue;
      if(list[i].type === 'attributes' && t.classList && t.classList.contains('node') && t.classList.contains('focused') !== (list[i].oldValue || '').split(' ').indexOf('focused') >= 0){ lift(); soon(); return; }   /* a step: the view glides */
      if(list[i].type === 'attributes' ? (t.classList && t.classList.contains('node')) : !!(t.closest && t.closest('#river-svg,#lanes-svg,#solar-svg'))){ soon(); setTimeout(soon, 420); return; }
    }
  }).observe(w, {attributes: true, attributeFilter: ['class'], attributeOldValue: true, subtree: true, childList: true});
  window.addEventListener('resize', soon);
})();"""


def block() -> str:
    return f'<style id="alto-focus-holes">{CSS}</style><script id="alto-focus-holes-js">{JS}</script>'
