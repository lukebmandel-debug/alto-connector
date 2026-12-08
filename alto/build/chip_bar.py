"""The header's chip bar is one line, always (Luke 2026-12-02: "when the top chip bar gets too many lines and it starts interfering with other
stuff"). What does not fit scrolls sideways (wheel, trackpad, drag, the ‹ › arrows), fading at the edge there is more past. The group labels
stay as segments in the line. The engine places the board under the bar's real height (--nav-bottom), so one line gives the room back.
Computers only: a phone's chips are in its drawer. Retro's own rules (square arrows, and the bar kept within a framed ground's side rules) are in its hosted sheet (retro.py)."""
from __future__ import annotations

CSS = ("<style id=\"alto-chip-bar-css\">"
       "html.chipline:not(.mobile) #nav:not(#_):not(#__){flex-wrap:nowrap !important;overflow-x:auto !important;overflow-y:hidden !important;"
       "scrollbar-width:none;overscroll-behavior:contain;justify-content:center !important;}"
       "html.chipline #nav::-webkit-scrollbar{display:none;}"
       "html.chipline:not(.mobile) #nav>*{flex-shrink:0 !important;white-space:nowrap;}"
       # the strip keeps the bar's whole width: its own ground never ends short of the window, and only the chips fade (each its own mask, edges() below)
       "html.chipline.cb-over:not(.mobile) #nav:not(#_):not(#__){justify-content:flex-start !important;padding-left:64px !important;padding-right:36px !important;}"
       # the x, the arrows and the group names are glass on a scrolling line, never solid blocks
       "html.chipline.cb-over:not(.mobile):not(.alto-retro):not(.alto-holo) :is(#ct-chips,.cb-arrow,#nav .nav-group-label):not(#_):not(#__):not(#___){"
       "background:color-mix(in srgb,var(--surface,#fff) 55%,transparent) !important;-webkit-backdrop-filter:blur(10px) saturate(160%) !important;"
       "backdrop-filter:blur(10px) saturate(160%) !important;box-shadow:none !important;}"
       ".cb-arrow{position:fixed;z-index:121;width:22px;height:22px;margin-top:-11px;padding:0;border-radius:50%;display:none;opacity:0;visibility:hidden;pointer-events:none;transition:opacity .15s,visibility .15s;align-items:center;justify-content:center;"
       "line-height:0;cursor:pointer;color:var(--text);border:1px solid var(--card-glass-border,var(--border));"
       "background:var(--surface,#fff);}"   # (Holographic keeps it solid, for contrast; Classic makes it glass above, Retro in retro.py)
       "html.cb-over:not(.ct-chips-off) .cb-arrow{display:flex;}"   # both keep their place; at an end one only fades
       "html.cb-over.cb-l:not(.ct-chips-off) .cb-arrow.l,html.cb-over.cb-r:not(.ct-chips-off) .cb-arrow.r{opacity:1;visibility:visible;pointer-events:auto;}"
       "@media (prefers-reduced-motion:reduce){.cb-arrow{transition:none !important;}}"
       ".cb-arrow svg{display:block;flex:none;width:12px;height:12px;margin:0;pointer-events:none;}"   # drawn, not typed: a glyph sat low and left of centre in Safari
       "html.mobile .cb-arrow{display:none !important;}@media print{.cb-arrow{display:none !important;}}"
       "</style>")

JS = r"""(function(){
  var de=document.documentElement, nav=document.getElementById('nav');
  /* (a phone's Whole view is the desktop page without .mobile, but its #nav is the phone header: the clef, the title and the wordmark, never chips.
     Run there, the line faded those out as overflowing chips: the clef hidden, "Alto" cut to "Al", B-1204-PHONEDETAIL) */
  if(de.classList.contains('mobile') || de.classList.contains('phone-whole') || !nav || !nav.querySelector('button')) return;
  de.classList.add('chipline');
  function z(){ var w=nav.offsetWidth; return w ? (nav.getBoundingClientRect().width/w || 1) : 1; }
  function arrow(side, name){
    var b=document.createElement('button'); b.type='button'; b.className='cb-arrow '+side;
    b.innerHTML='<svg viewBox="0 0 16 16" aria-hidden="true"><path d="'+(side==='l'?'M10.25 3.5 5.75 8l4.5 4.5':'M5.75 3.5 10.25 8l-4.5 4.5')+'" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'; b.title=name; b.setAttribute('aria-label', name);
    b.addEventListener('click', function(e){ e.stopPropagation(); glide((side==='l'?-1:1)*nav.clientWidth*0.7); });
    document.body.appendChild(b); return b;
  }
  /* one glide for the arrows and a wheel's notches: a target that more input adds to, eased to a frame at a time */
  var to=null, at=0, gid=0;
  function stop(){ if(gid) cancelAnimationFrame(gid); gid=0; to=null; }
  function glide(d){
    var max=nav.scrollWidth-nav.clientWidth;
    if(to===null){ at=nav.scrollLeft; to=at; }
    to=Math.max(0, Math.min(max, to+d));
    if(!gid && Math.abs(to-at)<3){ to=null; return; }   /* already at that end: not a twitch (a zoomed page rounds the ends by a pixel or two) */
    var quiet=false; try{ quiet=matchMedia('(prefers-reduced-motion: reduce)').matches; }catch(e){}
    if(quiet){ nav.scrollLeft=to; to=null; return; }
    var last=0;
    function step(t){ var k=last ? 1-Math.exp(-(t-last)/70) : .2; last=t; at+=(to-at)*k;
      if(Math.abs(to-at)<.6){ nav.scrollLeft=to; gid=0; to=null; return; }
      nav.scrollLeft=at; gid=requestAnimationFrame(step); }
    if(!gid) gid=requestAnimationFrame(step);
  }
  var L=arrow('l','Earlier chips'), R=arrow('r','More chips'), q=0;
  function edges(){
    var max=nav.scrollWidth-nav.clientWidth, l=nav.scrollLeft>1, r=nav.scrollLeft<max-1;
    de.classList.toggle('cb-l', l); de.classList.toggle('cb-r', r);
    fade(de.classList.contains('cb-over'), l, r);
  }
  /* each chip fades itself out before the slot at either end (the x and the arrows), so no part of the bar is cut or covered */
  function fade(over, l, r){
    var n=nav.getBoundingClientRect(), k=z(), lo=n.left+62*k, hi=n.right-34*k, F=28*k, kids=[].slice.call(nav.children);
    var boxes=kids.map(function(c){ return over ? c.getBoundingClientRect() : null; });
    kids.forEach(function(c, i){
      var b=boxes[i], m='', gone=false;
      if(b && b.width){
        var cutL=b.left<lo+(l?F:0)-.5, cutR=b.right>hi-(r?F:0)+.5;
        if(cutL || cutR){
          var ck=b.width/(c.offsetWidth||b.width), px=function(x){ return ((x-b.left)/ck).toFixed(1)+'px'; };
          gone=b.right<=lo || b.left>=hi;
          m=gone ? 'linear-gradient(transparent,transparent)' : 'linear-gradient(90deg,transparent '+px(lo)+',#000 '+px(lo+(l?F:0))+',#000 '+px(hi-(r?F:0))+',transparent '+px(hi)+')';
        }
      }
      if((c._cbm||'')!==m){ c._cbm=m; c.style.webkitMaskImage=m; c.style.maskImage=m; }
      if(!!c._cbg!==gone){ c._cbg=gone; c.style.visibility=gone ? 'hidden' : ''; }
    });
  }
  function need(){   /* the line's own length against the room there is without the arrows' gutters */
    var w=0, n=0; [].forEach.call(nav.children, function(c){ if(c.offsetWidth){ var s=getComputedStyle(c); w+=c.offsetWidth+(parseFloat(s.marginLeft)||0)+(parseFloat(s.marginRight)||0); n++; } });
    var gap=parseFloat(getComputedStyle(nav).columnGap)||0;
    return w+gap*Math.max(0,n-1)+54 > (nav.parentElement.clientWidth||innerWidth);
  }
  /* WebKit draws a masked box only to its whole-pixel height: a chip 22.65px tall lost its bottom 0.65px, its bottom border, the moment it took a fade
     (Luke, 2026-12-08: the end chips' bottoms faded out). Each chip is held to a whole height, never under its own; a fade then never touches its top or bottom */
  function whole(){
    [].forEach.call(nav.children, function(c){
      if(c._cbh){ c.style.minHeight=''; c._cbh=0; }
      var h=parseFloat(getComputedStyle(c).height);
      if(h && h-Math.floor(h)>.01){ c._cbh=1; c.style.minHeight=Math.ceil(h)+'px'; }   /* (min-height reads in the same box as the computed height) */
    });
  }
  /* the arrows sit on the chips' own middle, not the bar's: the bar's padding is 6px over 8px under, so its middle sat a pixel low (Luke, 2026-12-08) */
  function mid(){
    var c=[].filter.call(nav.querySelectorAll(':scope>button.nav-btn,:scope>button'), function(e){ return e.offsetWidth; })[0], r=(c||nav).getBoundingClientRect();
    return r.top+r.height/2;
  }
  function fit(){
    q=0;
    var over=need(), was=de.classList.contains('cb-over');
    de.classList.toggle('cb-over', over);
    if(!over){ nav.scrollLeft=0; }
    whole();
    var r=nav.getBoundingClientRect(), k=z(), y=(mid()/k).toFixed(2)+'px';
    L.style.top=R.style.top=y; L.style.left=Math.round(r.left/k+38)+'px'; R.style.left=Math.round(r.right/k-28)+'px';
    edges();
    if(over!==was) window.dispatchEvent(new Event('resize'));   /* the bar's height changed: the board's inset follows */
  }
  function ask(){ if(!q) q=requestAnimationFrame(fit); }
  nav.addEventListener('scroll', edges, {passive:true});
  nav.addEventListener('wheel', function(e){
    if(!de.classList.contains('cb-over') || Math.abs(e.deltaY)<=Math.abs(e.deltaX)){ stop(); return; }
    e.preventDefault(); e.stopPropagation(); glide(e.deltaY*(e.deltaMode===1?16:1));
  }, {passive:false});
  var x0=null, s0=0, dragged=false;
  nav.addEventListener('pointerdown', function(e){ stop(); dragged=false; if(e.pointerType==='mouse' && e.button===0 && de.classList.contains('cb-over')){ x0=e.clientX; s0=nav.scrollLeft; } });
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
