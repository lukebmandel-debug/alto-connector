"""The header's chip bar is one line, always (Luke 2026-12-02: "when the top chip bar gets too many lines and it starts interfering with other
stuff"). What does not fit scrolls sideways (wheel, trackpad, drag, the ‹ › arrows), fading at the edge there is more past. The group labels
stay as segments in the line. The engine places the board under the bar's real height (--nav-bottom), so one line gives the room back.
Computers only: a phone's chips are in its drawer. Inside the two framed Retro grounds the bar keeps within the side rules (retro.py --rt-kx)."""
from __future__ import annotations

CSS = ("<style id=\"alto-chip-bar-css\">"
       "html.chipline:not(.mobile) #nav:not(#_):not(#__){flex-wrap:nowrap !important;overflow-x:auto !important;overflow-y:hidden !important;"
       "scrollbar-width:none;overscroll-behavior:contain;justify-content:center !important;}"
       "html.chipline #nav::-webkit-scrollbar{display:none;}"
       "html.chipline:not(.mobile) #nav>*{flex-shrink:0 !important;white-space:nowrap;}"
       "html.chipline.cb-over:not(.mobile) #nav:not(#_):not(#__){justify-content:flex-start !important;left:64px !important;right:30px !important;"
       "padding-left:4px !important;padding-right:4px !important;}"
       "html.chipline.cb-over.cb-l:not(.cb-r) #nav{-webkit-mask-image:linear-gradient(90deg,transparent,#000 32px);mask-image:linear-gradient(90deg,transparent,#000 32px);}"
       "html.chipline.cb-over.cb-r:not(.cb-l) #nav{-webkit-mask-image:linear-gradient(270deg,transparent,#000 32px);mask-image:linear-gradient(270deg,transparent,#000 32px);}"
       "html.chipline.cb-over.cb-l.cb-r #nav{-webkit-mask-image:linear-gradient(90deg,transparent,#000 32px,#000 calc(100% - 32px),transparent);"
       "mask-image:linear-gradient(90deg,transparent,#000 32px,#000 calc(100% - 32px),transparent);}"
       "html.chipline.alto-retro.alto-bg-h:not(.detail-open):not(.mobile) #nav:not(#_):not(#__):not(#___){left:calc(var(--rt-kx,2.2%) + 6px) !important;right:calc(var(--rt-kx,2.2%) + 6px) !important;}"
       "html.chipline.cb-over.alto-retro.alto-bg-h:not(.detail-open):not(.mobile) #nav:not(#_):not(#__):not(#___){left:calc(var(--rt-kx,2.2%) + 64px) !important;right:calc(var(--rt-kx,2.2%) + 30px) !important;}"
       ".cb-arrow{position:fixed;z-index:121;width:22px;height:22px;margin-top:-11px;padding:0;border-radius:50%;display:none;align-items:center;justify-content:center;"
       "font:600 15px/1 system-ui,sans-serif;cursor:pointer;color:var(--text);border:1px solid var(--border);background:var(--surface,#fff);}"
       "html.alto-retro .cb-arrow{border-radius:0;background:#000;color:#d9ae55;border-color:#d9ae55;}"
       "html.cb-over.cb-l:not(.ct-chips-off) .cb-arrow.l,html.cb-over.cb-r:not(.ct-chips-off) .cb-arrow.r{display:flex;}"
       "html.mobile .cb-arrow{display:none !important;}@media print{.cb-arrow{display:none !important;}}"
       "</style>")

JS = r"""(function(){
  var de=document.documentElement, nav=document.getElementById('nav');
  if(de.classList.contains('mobile') || !nav || !nav.querySelector('button')) return;
  de.classList.add('chipline');
  function z(){ var w=nav.offsetWidth; return w ? (nav.getBoundingClientRect().width/w || 1) : 1; }
  function arrow(side, ch, name){
    var b=document.createElement('button'); b.type='button'; b.className='cb-arrow '+side; b.textContent=ch; b.title=name; b.setAttribute('aria-label', name);
    b.addEventListener('click', function(e){ e.stopPropagation(); nav.scrollBy({left:(side==='l'?-1:1)*nav.clientWidth*0.7, behavior:'smooth'}); });
    document.body.appendChild(b); return b;
  }
  var L=arrow('l','‹','Earlier chips'), R=arrow('r','›','More chips'), q=0;
  function edges(){
    var max=nav.scrollWidth-nav.clientWidth;
    de.classList.toggle('cb-l', nav.scrollLeft>1); de.classList.toggle('cb-r', nav.scrollLeft<max-1);
  }
  function need(){   /* the line's own length against the room there is without the arrows' gutters */
    var w=0, n=0; [].forEach.call(nav.children, function(c){ if(c.offsetWidth){ var s=getComputedStyle(c); w+=c.offsetWidth+(parseFloat(s.marginLeft)||0)+(parseFloat(s.marginRight)||0); n++; } });
    var gap=parseFloat(getComputedStyle(nav).columnGap)||0;
    return w+gap*Math.max(0,n-1)+54 > (nav.parentElement.clientWidth||innerWidth);
  }
  function fit(){
    q=0;
    var over=need(), was=de.classList.contains('cb-over');
    de.classList.toggle('cb-over', over);
    if(!over){ nav.scrollLeft=0; }
    var r=nav.getBoundingClientRect(), k=z(), y=Math.round((r.top+r.height/2)/k)+'px';
    L.style.top=R.style.top=y; L.style.left=Math.round(r.left/k-26)+'px'; R.style.left=Math.round(r.right/k+2)+'px';
    edges();
    if(over!==was) window.dispatchEvent(new Event('resize'));   /* the bar's height changed: the board's inset follows */
  }
  function ask(){ if(!q) q=requestAnimationFrame(fit); }
  nav.addEventListener('scroll', edges, {passive:true});
  nav.addEventListener('wheel', function(e){
    if(!de.classList.contains('cb-over') || Math.abs(e.deltaY)<=Math.abs(e.deltaX)) return;
    e.preventDefault(); e.stopPropagation(); nav.scrollLeft+=e.deltaY*(e.deltaMode===1?16:1);
  }, {passive:false});
  var x0=null, s0=0, dragged=false;
  nav.addEventListener('pointerdown', function(e){ dragged=false; if(e.pointerType==='mouse' && e.button===0 && de.classList.contains('cb-over')){ x0=e.clientX; s0=nav.scrollLeft; } });
  addEventListener('pointermove', function(e){ if(x0===null) return; if(!e.buttons){ x0=null; return; } var d=e.clientX-x0; if(Math.abs(d)>5) dragged=true; if(dragged) nav.scrollLeft=s0-d/z(); });
  addEventListener('pointerup', function(){ x0=null; });
  nav.addEventListener('click', function(e){ if(dragged){ dragged=false; e.preventDefault(); e.stopImmediatePropagation(); } }, true);
  nav.addEventListener('dragstart', function(e){ e.preventDefault(); });
  addEventListener('resize', ask);
  if(window.ResizeObserver) new ResizeObserver(ask).observe(nav);
  new MutationObserver(ask).observe(nav, {childList:true, subtree:true});
  new MutationObserver(function(){ ask(); setTimeout(ask, 200); }).observe(de, {attributes:true, attributeFilter:['class']});
  if(document.fonts && document.fonts.ready) document.fonts.ready.then(ask);
  fit(); setTimeout(ask, 400); setTimeout(ask, 1300);
})();"""


def block() -> str:
    return CSS + '<script id="alto-chip-bar-js">' + "\n".join(x.strip() for x in JS.splitlines() if x.strip()) + "</script>\n"
