"""Chip and label ink on detail pages (B-1208-CONTRAST-1, Luke 2026-12-08: in Safari, Civ Pro's "14th Amendment Due Process" chip under
"Considerations Present" was pale green on a pale green fill, and the prev/next labels in the bar under the chip row ("Fed. R. Civ. P. 14")
were almost invisible).

A chip's text and the prev/next labels wear their consideration's (or node's) own colour, which may be pale or deep. This layer measures each
one as drawn: its colour (with any fading opacity, and the chip's hover fade) over its own fill composited on what lies under it, and over the
bare page. Where either is under WCAG AA (4.5:1) the text keeps its hue and saturation and only its lightness moves (deepened on a light
ground, lifted on a dark one) until both read; the fill and the border keep the chosen colour. Text that already reads is never touched,
so a dark page that passes stays exactly as it was. It works for every style (Classic, Retro, Holographic, Amber) and background because
it measures the page itself, and runs again when the theme, style or background changes. Colour only: no layout, phone or desktop.
"""
from __future__ import annotations

# what is inked: the chips on a node's page (Considerations, Cases, any axis; a decision tree's case chips) and the prev/next labels
# (desktop bar and the phone's top bar).
TARGETS = ("#detail-page .char-chip, #detail-page .adt-case, #nav-prev-label, #nav-next-label, #tlb-prev, #tlb-next")

JS = r"""(function(){
var r=document.documentElement, SEL=__SEL__, AA=4.5, mo=null, q=0;
function rgba(s){ var m=/^rgba?\(([^)]+)\)/.exec(s||''), k=1;
  if(!m){ m=/^color\(srgb ([^)]+)\)/.exec(s||''); k=255; } if(!m) return null;
  var v=m[1].split(/[ ,\/]+/).filter(Boolean).map(parseFloat); return [v[0]*k,v[1]*k,v[2]*k,v.length>3?v[3]:1]; }
function over(a,b){ var t=a[3]; return [a[0]*t+b[0]*(1-t),a[1]*t+b[1]*(1-t),a[2]*t+b[2]*(1-t),1]; }
function lum(c){ var s=0; for(var i=0;i<3;i++){ var x=c[i]/255; x=x<=0.03928?x/12.92:Math.pow((x+0.055)/1.055,2.4); s+=x*[0.2126,0.7152,0.0722][i]; } return s; }
function ratio(a,b){ var x=lum(a), y=lum(b); return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05); }
function hsl(c){ var R=c[0]/255,G=c[1]/255,B=c[2]/255,M=Math.max(R,G,B),m=Math.min(R,G,B),l=(M+m)/2,d=M-m,h=0,s=0;
  if(d){ s=d/(1-Math.abs(2*l-1)); h=M===R?((G-B)/d)%6:M===G?(B-R)/d+2:(R-G)/d+4; h*=60; if(h<0) h+=360; } return [h,s,l]; }
function rgbOf(h,s,l){ var C=(1-Math.abs(2*l-1))*s, X=C*(1-Math.abs((h/60)%2-1)), m=l-C/2, t=[[C,X,0],[X,C,0],[0,C,X],[0,X,C],[X,0,C],[C,0,X]][Math.floor(h/60)%6];
  return [Math.round((t[0]+m)*255),Math.round((t[1]+m)*255),Math.round((t[2]+m)*255)]; }
// the page itself: the root's ground (a chosen background paints it with its own mean colour), else the theme's
function page(){ var c=rgba(getComputedStyle(r).backgroundColor), d=r.classList.contains('dark')?[28,28,30,1]:[255,255,255,1];
  return c&&c[3]>0 ? over(c,d) : d; }
// what lies under an element's text: every fill from it up to the first solid one, laid over the page
function under(e,base){ var st=[]; for(var x=e;x&&x!==r;x=x.parentElement){ var c=rgba(getComputedStyle(x).backgroundColor); if(c&&c[3]>0){ st.push(c); if(c[3]>0.99) break; } }
  var b=base; for(var i=st.length-1;i>=0;i--) b=over(st[i],b); return b; }
function fade(e){ var o=1; for(var x=e;x&&x!==r;x=x.parentElement) o*=parseFloat(getComputedStyle(x).opacity)||1;
  return e.classList.contains('char-chip') ? o*0.75 : o; }       // .char-chip:hover fades to .75: it must read hovered too
// the worst of: on its own fill, and on the bare page (a tint so faint it is the page)
function worst(c,a,fill,base){ var t=[c[0],c[1],c[2],a]; return Math.min(ratio(over(t,fill),fill), ratio(over(t,base),base)); }
function reach(c,a,fill,base){
  if(worst(c,a,fill,base)>=AA) return null;
  var q=hsl(c), dir=lum(fill)>0.18?-1:1, best=null;
  for(var pass=0;pass<2&&!best;pass++,dir=-dir){
    for(var l=q[2];l>=0&&l<=1;l+=dir*0.01){ var o=rgbOf(q[0],q[1],Math.max(0,Math.min(1,l))); if(worst(o,a,fill,base)>=AA+0.05){ best=o; break; } } }
  if(!best) best=lum(fill)>0.18?[0,0,0]:[255,255,255];
  return 'rgb('+best.join(', ')+')'; }
function one(e,base,key){
  if(e.querySelector('.wrap-pill')) return;                         // the wrap pill carries its own plate and ink
  var s=e.style, ours=e._inkOut && s.getPropertyValue('color')===e._inkOut && s.getPropertyPriority('color')==='important';
  var k=key+'|'+(ours?e._inkSrc:s.getPropertyValue('color'))+'|'+(e.textContent?1:0)+'|'+under(e,base).join(',')+'|'+fade(e);
  if(e._inkKey===k && (ours || !e._inkOut)) return;                 // unchanged, and our ink (if any) still on it
  if(ours){ e._inkKey=''; if(e._inkSrc) s.setProperty('color',e._inkSrc); else s.removeProperty('color'); }
  var src=s.getPropertyValue('color'), c=rgba(getComputedStyle(e).color); e._inkSrc=src; e._inkKey=k;
  if(!c||!e.textContent) { e._inkOut=''; return; }
  var v=reach(c,c[3]*fade(e),under(e,base),base);
  if(v){ e._inkOut=v; s.setProperty('color',v,'important'); }
  else e._inkOut='';
}
function run(){ q=0;
  var base=page(), key=r.className.split(/\s+/).filter(function(c){ return /^(dark|mobile|alto-|am-|sk-|brand-|phone)/.test(c); }).sort().join(' ')+'|'+base.join(',');
  var els=document.querySelectorAll(SEL); for(var i=0;i<els.length;i++) one(els[i],base,key);
  if(mo) mo.takeRecords(); }
function soon(){ if(!q){ q=1; (window.requestAnimationFrame||setTimeout)(run); } }
function watch(){
  if(!window.MutationObserver) return;
  mo=new MutationObserver(soon);
  mo.observe(r,{attributes:true,attributeFilter:['class','style']});
  ['detail-page','node-nav-bar','timeline-label-bar'].forEach(function(id){ var e=document.getElementById(id); if(e) mo.observe(e,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['style','class']}); });
  if(document.body) mo.observe(document.body,{childList:true});
}
window._altoInk=run;
window.addEventListener('alto-bg-painted',soon); window.addEventListener('alto-bg',soon);
if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',function(){ watch(); soon(); }); else { watch(); soon(); }
})();"""


def block() -> str:
    import json
    js = JS.replace("__SEL__", json.dumps(TARGETS))
    return '<script id="alto-chip-ink">' + "\n".join(x.strip() for x in js.splitlines() if x.strip()) + "</script>\n"
