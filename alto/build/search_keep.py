"""Search boxes keep the last query (Luke, 2026-12-05).

Every Alto search box (the timeline's desktop box and phone pill, the detail
page's Find panel, the city palace's search, the building palace's
Find a card, the homepage and reports search)
remembers what was last typed in it. Closing the search still empties the box
the way it always did; the next time the box takes focus (the glyph, a tap,
"/" or any shortcut that opens it) the last query comes back, its results with
it, and the whole text is selected, so the first key typed replaces it. A
click or tap inside text that is already showing puts the caret there instead,
so typing adds to it.

One capture-phase layer on the document, keyed by the box, held for the page
in memory and in sessionStorage (per path) so a reload keeps it too. It adds
no keydown handling beyond noting Escape (never prevented), so copy and paste
are untouched.
"""

SELECTOR = "#search-input,#m-search-input,#msp-input,.pm-q,.bf-cards>input"

JS = r"""
(function(){
  if(window._altoSearchKeep) return; window._altoSearchKeep=1;
  var SEL='__SEL__', mem={}, SK='alto-sq:'+location.pathname+':';
  var down=null, armed=null, esc=null;
  function is(t){ return !!(t && t.matches && t.matches(SEL)); }
  function key(el){ return el.id || (el.classList.contains('pm-q') ? 'pm-q' : 'bf-q'); }
  function get(k){
    if(Object.prototype.hasOwnProperty.call(mem,k)) return mem[k];
    var v=''; try{ v=sessionStorage.getItem(SK+k)||''; }catch(e){}
    return (mem[k]=v);
  }
  function put(k,v){
    mem[k]=v;
    try{ if(v) sessionStorage.setItem(SK+k,v); else sessionStorage.removeItem(SK+k); }catch(e){}
  }
  function selAll(el){ try{ el.setSelectionRange(0, el.value.length); }catch(e){ try{ el.select(); }catch(_){} } }
  // what the pointer pressed: a press inside text already showing places a caret
  document.addEventListener('pointerdown', function(e){
    down=is(e.target) ? {el:e.target, had:e.target.value!=='', t:Date.now()} : null;
  }, true);
  document.addEventListener('focusin', function(e){
    var el=e.target; if(!is(el)) return;
    var press=down && down.el===el && Date.now()-down.t<1500;
    if(press && down.had) return;
    if(el.value===''){
      var v=get(key(el));
      if(v){ el.value=v; try{ el.dispatchEvent(new Event('input',{bubbles:true})); }catch(_){} }
    }
    if(el.value){ selAll(el); armed=press ? {el:el, t:Date.now()} : null; }
  }, true);
  // the press that opened the box must not collapse the selection to a caret
  function hold(e){ return armed && armed.el===e.target && Date.now()-armed.t<800; }
  document.addEventListener('mouseup', function(e){ if(hold(e)) e.preventDefault(); }, true);
  document.addEventListener('click', function(e){ if(hold(e)){ selAll(e.target); armed=null; } }, true);
  // Escape clears a type=search field in some browsers; that is closing, not erasing
  document.addEventListener('keydown', function(e){
    if(e.key==='Escape' && is(e.target)){ esc={el:e.target}; setTimeout(function(){ esc=null; },0); }
  }, true);
  document.addEventListener('input', function(e){
    var el=e.target; if(!is(el)) return;
    if(esc && esc.el===el && el.value==='') return;
    armed=null; put(key(el), el.value);
  }, true);
})();
""".replace("__SEL__", SELECTOR)


def block() -> str:
    """The layer as a <script> for the homepage and reports page."""
    return "<script>" + JS + "</script>"
