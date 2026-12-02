"""The top bars without their glass (Luke, 2026-10-21, after the sample on his Torts System).

On a desktop timeline of any format the title bar and the unit / chip bar keep everything on them
(the clef, the name, the wordmark, the chips) but lose their tinted glass: the wallpaper (or picture)
runs up to the top of the window, and so does the board, with nothing ending where the bars were. Detail pages keep
the bars as they were (html.detail-open).

The engine pins #canvas under the nav (alignInfo: an inline !important top). Here #canvas starts at
the top instead, padded down by the bars' height so it still opens below them, with a detail page open the engine's own place stands, and phones keep their own layout.
"""

CSS = r"""
/* html.ct-on = html.alto-clear-top:not(.mobile):not(.detail-open), kept by the script below.
   main timeline / project pages only (Luke, 2026-10-21: "we can revert the top bars to how they were before for [detail pages], we
   just don't want top bars on main timeline/project pages"): every rule below is off while a detail page is open */
html.ct-on :is(#title-bar,#nav,#node-nav-bar):not(#_){background:transparent !important;-webkit-backdrop-filter:none !important;
  backdrop-filter:none !important;box-shadow:none !important;border-color:transparent !important;}
html.ct-on :is(#title-bar,#nav,#node-nav-bar):not(#_)::before,html.ct-on :is(#title-bar,#nav,#node-nav-bar):not(#_)::after{
  background:transparent !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;box-shadow:none !important;}
/* the board still opens below the bars and anything scrolled into view lands below them: it slides beneath only as it scrolls */
html.ct-on #canvas{padding-top:var(--nav-bottom,0px);scroll-padding-top:var(--nav-bottom,0px);}
html.ct-on.alto-lanes:not(.mobile):not(.phone-whole) #canvas:not(#_){scroll-padding-top:calc(var(--nav-bottom,0px) + 20px);scroll-padding-bottom:72px;}   /* (a lanes branch's card brought into view by the keys: 20 px clear of the chip rows and of the step bar, as lanes_nav.py lockBand keeps a pan; Luke 2026-12-02) */
/* a panel over the board runs the window's full height (Luke, 2026-10-30, his Torts Overview: "You see the problem at the top?
   Fix it across everything that is affected"): with no glass on the bars any more, a panel that began under them left the board
   showing above it as a cut strip, and the Overview's fixed height stopped short of the foot. Each starts at the top instead,
   its content padded down by the bars' height, and the chips float on its glass (the Notes rail's own z-index is higher than
   the bars', so while it is open they rise over it) */
/* (open only, and not on a phone held sideways, html.phone-whole: there the closed Overview is a shut accordion, not a panel
   parked off to the right, and sized to the window it would sit invisible over the board and take its touches) */
html.ct-on:not(.phone-whole) #summary-wrap.open:not(#_){top:0 !important;bottom:0 !important;height:auto !important;max-height:none !important;
  box-sizing:border-box;padding-top:var(--ov-top,var(--nav-bottom,0px));}
/* (Luke, 2026-11-05, covering the Overview: "move it up higher so it looks normal"; the Overview is the same: its text column starts only below
   whatever of the bars really stands over that column, --ov-top, measured by the script below; with no measure the full clearance stands) */
/* the Notes panel is the exception (Luke, 2026-11-05: "I don't like how far down the content of the notes/freewrite panel starts"): its
   header starts only below whatever of the bars really stands over it (the wordmark, a chip that runs in under it), not below the whole
   bar area; --np-top is measured by the script below, and with no measure the old full-bar clearance stands */
html.ct-on:not(.phone-whole) #notes-panel:not(#_){top:0 !important;bottom:0 !important;box-sizing:border-box;padding-top:var(--np-top,var(--nav-bottom,0px));}
html.ct-on.np-open:not(.phone-whole) :is(#title-bar,#nav):not(#_){z-index:401;}
html.ct-on.np-open:not(.phone-whole) #ct-chips{z-index:402;}
/* each thing on the bars keeps itself legible over whatever scrolls under it: the chips have their own glass already;
   the name and the group labels get a light pad of the same frosted glass, nothing more (the clef and the wordmark
   stand as on the homepage: Luke, "like other toggles … but use it sparingly"). Retro's Star chart restyles its own. */
html.ct-on :is(#title-text,.nav-group-label){--ct-g:color-mix(in srgb,var(--surface,#fff) var(--ct-a,42%),transparent);
  background:var(--ct-g);-webkit-backdrop-filter:blur(10px) saturate(160%);backdrop-filter:blur(10px) saturate(160%);
  box-shadow:0 0 0 var(--ct-pad,6px) var(--ct-g);border-radius:999px;}   /* the pad is a spread, not padding: no box moves */
/* the chip groups' names (ELEMENT, AUTHORITIES …) stay readable over anything (Luke: "kind of impossible to read"): full strength
   in the theme's own ink, a size up, on a denser pad of the theme's surface, so ink and pad contrast whatever the background,
   picture or pattern is under them (Retro sets its own, retro.py) */
#nav .nav-group-label:not(#_){opacity:1;font-size:10px;font-weight:600;color:var(--text);
  --ct-a:94%;--ct-pad:3px;border-radius:4px;}
/* cards scroll under the clear bars: each chip carries its own near-opaque frosted plate (no band across the bar; Board L-1123 chip backdrop) */
html.ct-on:not(.mobile) #nav .nav-btn{background:color-mix(in srgb,var(--surface,#fff) 92%,transparent);-webkit-backdrop-filter:blur(12px) saturate(160%);backdrop-filter:blur(12px) saturate(160%);}
/* the bars are see-through now, the board under them: a click there reaches the board unless it is on a control */
html.ct-on :is(#title-bar,#nav,#node-nav-bar),html.ct-on :is(#title-bar,#nav,#node-nav-bar) *{pointer-events:none;}
html.ct-on :is(#title-bar,#nav,#node-nav-bar) :is(button,a,input,select,textarea,label,svg,[role=button],[onclick],[tabindex],#title-text),
html.ct-on :is(#title-bar,#nav,#node-nav-bar) :is(button,a,svg,[role=button],[onclick]) *{pointer-events:auto;}
/* the chips' own collapse (Luke): a little x in line with the chips, just before the first. Clicked, it spins like a wheel and winds
   the chips into itself like a tape measure, coming to rest as a + (the nearest first, the far ones travelling longest), and turned back it runs them
   out again; on the timeline and its detail pages alike, kept per timeline (open until a viewer shuts it; Luke, 2026-11-05); the row keeps its height */
html.ct-on.ct-chips-off #nav>*{visibility:hidden !important;}
#ct-chips{position:fixed;z-index:120;left:-100px;width:22px;height:22px;margin-top:-11px;border-radius:50%;padding:0;display:flex;align-items:center;justify-content:center;
  cursor:pointer;color:var(--muted);border:1px solid var(--card-glass-border,var(--border));background:color-mix(in srgb,var(--surface,#fff) 55%,transparent);
  -webkit-backdrop-filter:blur(10px) saturate(160%);backdrop-filter:blur(10px) saturate(160%);transition:color .12s;}
/* the row starts clear of the x: a full row ran to the window's edge and the x (kept 6px in from it) stood on its first label, TYPE or ELEMENT (the bar's test, tests/test_nav_chips_overlap.py) */
html.ct-on:not(.mobile) #nav:not(#_){padding-left:42px !important;}
#ct-chips:hover{color:var(--text);}
#ct-chips .rl{transform-origin:12px 12px;transform-box:view-box;}
html.ct-chips-off #ct-chips .rl{transform:rotate(45deg);}
/* the dormant bar's + waits out of sight (Luke, 2026-11-01: "when top nav bar is not activated and lying dormant, the plus button can disappear
   and only appear on hovering"; Art's spec): with the chips wound in, the + is invisible until the pointer is within 64 x 96 px of it or of the clef,
   or it takes keyboard focus. It keeps its space (opacity only, so nothing moves) and fades in 120 ms (none under reduced motion). Only where there is
   a hover (a mouse or trackpad): a touch screen has no way to point near it, so it keeps the +. Phones never run this file's chips (html.mobile). */
@media (hover:hover) and (pointer:fine){
html.ct-on.ct-chips-off #ct-chips:not(#_){opacity:0;transition:opacity .12s,color .12s;}
html.ct-on.ct-chips-off.ct-hint #ct-chips:not(#_){opacity:.55;}   /* (Luke, 2026-11-05: over a card's sub-chip with the bar shut, the + lights faintly: it reopens the bar; before the next rule, which wins) */
html.ct-on.ct-chips-off.ct-near #ct-chips:not(#_),html.ct-on.ct-chips-off #ct-chips:focus-visible:not(#_){opacity:1;}
}
@media (hover:hover) and (pointer:fine) and (prefers-reduced-motion:reduce){ html.ct-on.ct-chips-off #ct-chips:not(#_){transition:none;} }
/* its focus ring (Art, 1101-3903-a): 2 px outline, 2 px out (screen pixels: the page runs at zoom .8), never white, on keyboard focus only (a Retro ring is square, as its button is); the + stays shown while it has focus (above) */
html.ct-on #ct-chips:focus-visible:not(#_){outline:calc(2px / var(--alto-zoom,.8)) solid #5b3fc4 !important;outline-offset:calc(2px / var(--alto-zoom,.8)) !important;}
html.ct-on.dark #ct-chips:focus-visible:not(#_){outline-color:#b7a6ff !important;}   /* (Art 1101-4101-a, measured on the real surfaces: the light ink on a dark bar) */
html.ct-on.alto-retro #ct-chips:focus-visible:not(#_){outline-color:#d9ae55 !important;border-radius:0 !important;}
html.ct-on.alto-holo #ct-chips:focus-visible:not(#_){outline-color:#0a6f8c !important;}   /* (on the pale bar; cyan on the dark one) */
html.ct-on.alto-holo.dark #ct-chips:focus-visible:not(#_){outline-color:#4de8d8 !important;}
html.mobile #ct-chips,html.detail-open #ct-chips{display:none;}   /* (Luke: detail pages keep their bars, and their chips) */
@media print{ #ct-chips{display:none !important;} }
"""

# the timeline's own unit-colour sheet, and the horizontal timeline's zoomed-out sky: a palace or a Star chart has neither
# (it hides #glass-slab), so they carry none of this
SHEET_CSS = r"""
html.ct-on #lanes-ov-sky{top:0 !important;}   /* (lanes_nav.py: the zoomed-out backdrop, under the bars too) */
/* the background runs to the top of the window (Luke, 2026-10-22: "having the background color cut off right there makes it look
   like there is a top bar again"): a picture is drawn from the top (backgrounds.py inset()), and the board's unit-colour sheet
   (#glass-slab, which starts just above the first unit) reaches up past the top of the window in the first unit's colour, as a
   border above its own box, so its gradient keeps its stops. A horizontal timeline's sheet is coloured left to right: its colours
   simply run up. Retro has no sheet. */
html.alto-clear-top:not(.mobile):not(.alto-retro) #glass-slab:not(#_){box-sizing:content-box !important;margin-top:-1200px;
  border-top:1200px solid var(--ct-c0,transparent) !important;background-clip:padding-box !important;}
html.alto-clear-top.alto-lanes:not(.mobile):not(.alto-retro) #glass-slab:not(#_){border-top-color:transparent !important;background-clip:border-box !important;background-origin:border-box !important;}
"""

JS = r"""(function(){
  var de=document.documentElement; if(de.classList.contains('mobile')) return;
  de.classList.add('alto-clear-top');
  function sync(){ var c=document.getElementById('canvas'); if(!c) return;
    var on=!de.classList.contains('mobile') && !de.classList.contains('detail-open'), t=c.style.getPropertyValue('top');
    de.classList.toggle('ct-on', on);   /* (html.ct-on: the bars are clear right now, a main page on a computer; the CSS above keys on it) */
    if(on){ if(t!=='0px'){ c._ctT=t; c.style.setProperty('top', '0px', 'important'); } }   /* (the board still opens under the bars: it slides beneath them only as it scrolls) */
    else if(t==='0px' && c._ctT){ c.style.setProperty('top', c._ctT, 'important'); } }
  if(typeof MutationObserver==='function'){ var c=document.getElementById('canvas');
    if(c) new MutationObserver(sync).observe(c, {attributes:true, attributeFilter:['style']});
    new MutationObserver(function(){ sync(); npTop(); setTimeout(function(){ try{ place(); }catch(e){} npTop(); }, 160); }).observe(de, {attributes:true, attributeFilter:['class']}); }   /* (edit mode adds a chip and re-centres the row: put the x clear of the first label again) */
  /* where the Notes panel's header and the Overview's text may start: just under the last control of the bars that stands over that
     column (css px). The Notes panel is a column at the right edge; the Overview is the full window with its text in a centred column. */
  function low(left, right, z){ var lw=0;
    [].forEach.call(document.querySelectorAll('#title-bar svg,#title-bar button,#title-bar #title-text,#nav button,#nav .nav-group-label'), function(e){
      var r=e.getBoundingClientRect(); if(!r.width || r.right<=left+1 || r.left>=right-1 || getComputedStyle(e).visibility==='hidden' || (e.parentElement && e.parentElement.closest('#nav button, #title-bar button'))) return;
      if(r.bottom>lw) lw=r.bottom; });
    return Math.round(lw/z+10)+'px'; }
  function npTop(){ var p=document.getElementById('notes-panel'), w=document.getElementById('summary-wrap'), i=document.getElementById('summary-inner');
    if(!de.classList.contains('ct-on')){ de.style.removeProperty('--np-top'); de.style.removeProperty('--ov-top'); return; }
    if(p && p.offsetWidth){ var z=p.getBoundingClientRect().width/p.offsetWidth || 1;
      de.style.setProperty('--np-top', low(window.innerWidth-p.offsetWidth*z, 1e5, z)); } else de.style.removeProperty('--np-top');
    if(w && i && i.offsetWidth){ var wr=w.getBoundingClientRect(), ir=i.getBoundingClientRect(), cs=getComputedStyle(i), z2=ir.width/i.offsetWidth || 1,
        l=ir.left-wr.left+(parseFloat(cs.paddingLeft)||0)*z2, rt=ir.right-wr.left-(parseFloat(cs.paddingRight)||0)*z2;   /* (relative to the panel: it is parked off to the right while shut) */
      de.style.setProperty('--ov-top', low(l, rt, z2)); } else de.style.removeProperty('--ov-top'); }
  window._altoNpTop=npTop;
  if(typeof ResizeObserver==='function'){ var rp=document.getElementById('notes-panel'); if(rp) new ResizeObserver(function(){ requestAnimationFrame(npTop); }).observe(rp); }
  window.addEventListener('resize', npTop); setTimeout(npTop, 300); setTimeout(npTop, 1200);
  sync();
  __SHEET__
  /* the chips' reel, centred on the chip row (its place follows the row) */
  var nav=document.getElementById('nav'); if(!nav || !nav.querySelector('button')) return;
  var K='__HLK__-chips', off=false, busy=false; function rd(){ try{ return JSON.parse(localStorage.getItem(K)).v==='off'; }catch(e){ return false; } } off=rd();   /* (per timeline, {v:'on'|'off', t}, synced with the account like the background; none = open, the default) */
  var bt=document.createElement('button'); bt.type='button'; bt.id='ct-chips';
  bt.innerHTML='<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><g class="rl"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></g></svg>';   /* an x; spun shut it rests as a + */
  var reel=bt.querySelector('.rl');
  function label(){ bt.setAttribute('aria-pressed', off ? 'true' : 'false'); bt.title=off ? 'Show the chips' : 'Hide the chips'; bt.setAttribute('aria-label', bt.title); }
  function place(){ var f=nav.querySelector('button.nav-btn') || items()[0], g=items()[0]; if(!f) return; var gl=g ? g.getBoundingClientRect().left : 0; var r=f.getBoundingClientRect();     /* in line with the chips: just before the first (hidden ones keep their place) */
    if(!r.width) return; var cw=parseFloat(getComputedStyle(bt).width) || bt.offsetWidth, z=cw ? (bt.getBoundingClientRect().width/cw || 1) : 1;      /* (the page's own zoom, .8: screen px -> css px; the css width, not offsetWidth, which WebKit rounds up) */
    var x=Math.min(r.left, gl || r.left)/z-22-8/z;
    if(de.classList.contains('cb-over')){ var n=nav.getBoundingClientRect(), k=n.width/(nav.offsetWidth||n.width) || 1; x=n.left/k-52; }   /* (a line that scrolls: the x has its own slot, left of the ‹ arrow, and never follows the chips: Luke, 2026-12-02) */
    bt.style.top=Math.round((r.top+r.height/2)/z)+'px'; bt.style.left=Math.max(6, Math.round(x))+'px'; }   /* (centred on a chip, 8 screen px before the row's first item) */
  function items(){ return [].filter.call(nav.querySelectorAll('button,.nav-group-label'), function(e){ return e.offsetWidth && !(e.parentElement && e.parentElement.closest('#nav button')); }); }
  function quiet(){ try{ return matchMedia('(prefers-reduced-motion: reduce)').matches; }catch(e){ return false; } }
  function turn(){
    if(busy) return; off=!off; try{ localStorage.setItem(K, JSON.stringify({v:off ? 'off' : 'on', t:Date.now()})); }catch(x){} label();
    if(quiet() || typeof Element.prototype.animate!=='function'){ de.classList.toggle('ct-chips-off', off); return; }
    if(!off) de.classList.remove('ct-chips-off');
    var b=bt.getBoundingClientRect(), hx=b.left+b.width/2, its=items(), T=0, anims=[];
    its.forEach(function(e){ var r=e.getBoundingClientRect(), dx=hx-(r.left+r.width/2), d=Math.abs(dx), ms=Math.min(720, 160+d*.45); T=Math.max(T, ms);
      var away={transform:'translateX('+dx.toFixed(1)+'px) scaleX(.06)', opacity:0}, home={transform:'none', opacity:1};
      anims.push(e.animate(off ? [home, away] : [away, home], {duration:ms, easing:off ? 'cubic-bezier(.55,0,.85,.4)' : 'cubic-bezier(.15,.6,.3,1)', fill:'both'})); });
    var turns=45+360*Math.max(1, Math.round(T/360));      /* the x turns like a wheel as they wind in, and lands a + (and back) */
    reel.animate(off ? [{transform:'rotate(0deg)'}, {transform:'rotate('+turns+'deg)'}] : [{transform:'rotate('+turns+'deg)'}, {transform:'rotate(0deg)'}], {duration:T, easing:'cubic-bezier(.3,0,.3,1)'});
    busy=true;
    setTimeout(function(){ busy=false; if(off) de.classList.add('ct-chips-off'); anims.forEach(function(a){ a.cancel(); }); }, T+20);
  }
  bt.addEventListener('click', function(e){ e.stopPropagation(); turn(); });
  document.body.appendChild(bt); de.classList.toggle('ct-chips-off', off); label(); place();
  window.addEventListener('alto-chips', function(){ var n=rd(); if(busy || n===off) return; off=n; de.classList.toggle('ct-chips-off', off); label(); place(); });   /* (a change from another device) */
  /* the hint: over a card's sub-chip with the bar shut, html.ct-hint lights the + faintly (mouse only: a tap on a touch screen opens the chip's page, and the + is always in sight there) */
  function setHint(v){ de.classList.toggle('ct-hint', v); }
  document.addEventListener('pointerover', function(e){ var t=e.target;
    setHint(e.pointerType!=='touch' && de.classList.contains('ct-chips-off') && !!(t.closest && t.closest('.csym-btn,.esym-btn,.tsym-btn'))); }, {passive:true});
  /* the dormant +: html.ct-near while the pointer is within 64 x 96 px of it, or over the clef (the CSS above shows it then) */
  var near=false, mark=document.querySelector('#title-bar .brand-mark');
  function inR(e, l, t, r, b){ return e.clientX>=l && e.clientX<=r && e.clientY>=t && e.clientY<=b; }
  function setNear(v){ if(v!==near){ near=v; de.classList.toggle('ct-near', v); } }
  document.addEventListener('pointermove', function(e){
    if(!de.classList.contains('ct-chips-off')){ setNear(false); return; }
    var b=bt.getBoundingClientRect(), cx=(b.left+b.right)/2, cy=(b.top+b.bottom)/2, m=mark && mark.getBoundingClientRect();
    setNear(inR(e, cx-32, cy-48, cx+32, cy+48) || !!(m && m.width && inR(e, m.left-8, m.top-8, m.right+8, m.bottom+8))); }, {passive:true});
  document.documentElement.addEventListener('pointerleave', function(){ setNear(false); setHint(false); });
  window.addEventListener('resize', place); setTimeout(place, 300); setTimeout(place, 1200); if(document.fonts && document.fonts.ready) document.fonts.ready.then(place);   /* (after the row's own layout settles) */
  if(typeof ResizeObserver==='function') new ResizeObserver(function(){ requestAnimationFrame(place); }).observe(nav);
  var pt=0; if(typeof MutationObserver==='function') new MutationObserver(function(){ requestAnimationFrame(place); clearTimeout(pt); pt=setTimeout(place, 400); }).observe(de, {attributes:true, attributeFilter:['class']});   /* (a style switch — Retro's wider labels — moves the row without resizing the bar: the x follows it, so it never sits on the first label) */   /* (a frame later: never a change inside the observer's own pass) */
})();"""


# the first unit's colour, for the sheet's reach above the window (SHEET_CSS); kept as the layout redraws it
SHEET_JS = r"""function c0(){ var t=window._headerTint, c=t && t.stops && t.stops[0] && t.stops[0].c;
    if(c && /^#[0-9a-f]{6}$/i.test(c)) de.style.setProperty('--ct-c0', c+'b3'); }
  var uh=window.updateHeaderTint; if(typeof uh==='function') window.updateHeaderTint=function(){ c0(); return uh.apply(this, arguments); };
  c0(); window.addEventListener('load', c0);
  /* a long timeline lays itself out after the page has loaded (and again on a resize or an edit): the engine writes the sheet's gradient and its colours then, so the reach is
     re-read whenever the sheet's style is written (Luke, 2026-11-26: the top ~110 px of his Torts stayed the plain background while the board below carried the unit tint) */
  var sl=document.getElementById('glass-slab'); if(sl && typeof MutationObserver==='function') new MutationObserver(c0).observe(sl, {attributes:true, attributeFilter:['style']});"""


def block(sheet: bool = True, hl_key: str = "alto-hl-local") -> str:
    """The page copy: comments and indentation left out (the source keeps them; every byte counts on a palace page).
    `sheet`: the page has the timeline's unit-colour sheet (not a palace or a Star chart). `hl_key`: the timeline's own
    `alto-hl-{tid}` storage key (a share re-stamps it), under which the bar's open / shut choice is kept as `-chips`."""
    import re
    from .backgrounds import _lean
    return ('<style id="alto-clear-top-css">' + _lean(CSS + (SHEET_CSS if sheet else ""), css=True)
            + '</style><script id="alto-clear-top-js">'
            + _lean(re.sub(r"/\*.*?\*/", "", JS.replace("__SHEET__", SHEET_JS if sheet else "").replace("__HLK__", hl_key), flags=re.S)) + "</script>")
