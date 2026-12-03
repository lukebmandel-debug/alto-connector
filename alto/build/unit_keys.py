"""Keys 1-9 go to unit N (Luke 2026-12-02: "please add number key strokes 1-9 to work for automatic naviagation to that unit in any
format of alto"). The listener is last in line (window, bubble), so every format that already has a use for a digit keeps it: the
System with a body enlarged (what is beside it), the world map (the places beside you), the building (its floors). A city palace
flies to the district, a horizontal timeline slides to the unit's first event, a System goes to the unit's sun, and the board
scrolls the unit to where the first one rests. From a detail page: back, then the same key again. Never while typing."""
from __future__ import annotations

JS = r"""<script id="alto-unit-keys">
(function(){
var de=document.documentElement;
function go(i){
  var G=window._altoSolarGeo, A=window._altoSolarNavApi;
  if(window._altoPalaceUnit && window._altoPalaceUnit(i)) return true;
  if(window._altoLaneUnit && window._altoLaneUnit(i)) return true;
  if(document.querySelector('#world .node[data-solar]')){
    var u=G && A && (G().units||[]).filter(function(q){ return q.unit===i; })[0]; if(!u) return false;
    if(A.ov() && u.sun===A.home()) A.step('ov'); else A.go(u.sun); return true; }
  var c=document.getElementById('canvas');
  var b=[].slice.call(document.querySelectorAll('#world .phase-band')).sort(function(p,q){ return p.offsetTop-q.offsetTop; });
  if(!c || !b[i] || !c.getClientRects().length) return false;
  if(window._focusedNodeId && window.exitFocus) window.exitFocus();
  /* the first unit rests at the top of the board; unit N goes to that same place */
  var y=b[i].getBoundingClientRect().top - b[0].getBoundingClientRect().top;
  c.scrollTo({top:y, behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});
  return true;
}
window.addEventListener('keydown', function(e){
  if(e.defaultPrevented || e.repeat || e.metaKey || e.ctrlKey || e.altKey || !/^[1-9]$/.test(e.key)) return;
  var t=e.target, a=document.activeElement;
  if([t,a].some(function(x){ return x && (x.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(x.tagName) || (x.closest && x.closest('[role=dialog]'))); })) return;
  if(document.querySelector('#summary-wrap.open,#sol-craft-pop,#account-scrim.open')) return;
  var d=document.getElementById('detail-page');
  if(d && d.classList.contains('visible')){
    if(!window.showTimeline) return; e.preventDefault(); var k=e.key; window.showTimeline();
    setTimeout(function(){ if(!d.classList.contains('visible')) document.body.dispatchEvent(new KeyboardEvent('keydown',{key:k, bubbles:true, cancelable:true})); }, 450);
    return; }
  if(document.querySelector('#wpal-root:not([hidden]),#bldg-root:not([hidden])')) return;
  if(go(+e.key-1)) e.preventDefault();
});
})();
</script>"""


def block() -> str:
    return JS
