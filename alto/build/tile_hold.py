"""Hold a homepage tile to read its whole title (Luke 2026-11-29, B-1129-TILE-HOLD: "On 7, do a tap and hold to show the full title in a pop up").

A phone's tiles keep their three-line clamp (home_look.py). On a touch screen, pressing a tile for about 450 ms shows its full title in a small
popup over the tile. Lifting the finger closes it, and that lift does not open the tile; a plain tap still opens it. A finger that moves (a
scroll) never starts it, and a scroll closes it. The tile gets no iOS callout and no text selection. Touch screens only ((hover:none) and
(pointer:coarse)), so a computer's page is unchanged."""

MQ = "(hover:none) and (pointer:coarse)"
HOLD_MS = 450
SLOP = 10          # px a finger may drift before the press counts as a scroll

CSS = r"""
@media __MQ__{
  .course-tile:not(#_){-webkit-touch-callout:none;-webkit-user-select:none;user-select:none;}
}
#th-pop{position:fixed;z-index:430;box-sizing:border-box;max-width:min(340px,calc(100vw - 40px));padding:12px 16px;border-radius:14px;pointer-events:none;
  font:600 17px/1.3 Georgia,'Times New Roman',serif;color:var(--text);overflow-wrap:anywhere;text-wrap:balance;
  background:var(--panel-glass-bg,rgba(250,251,255,.94));border:1px solid var(--card-glass-border,rgba(0,0,0,.12));
  -webkit-backdrop-filter:blur(30px) saturate(185%);backdrop-filter:blur(30px) saturate(185%);box-shadow:0 14px 40px rgba(20,20,40,.24);
  opacity:0;transform:scale(.97);transition:opacity .14s,transform .14s;}
#th-pop.on{opacity:1;transform:none;}
@media (prefers-reduced-motion:reduce){#th-pop{transition:none;}}
html:not(.alto-retro):not(.alto-holo) #th-pop{background:rgba(250,251,255,.97);}
html.dark:not(.alto-retro):not(.alto-holo) #th-pop{background:rgba(22,24,36,.97);}
html.alto-retro #th-pop{background:#000;border:1.5px solid #d9ae55;border-radius:0;color:#d9ae55;box-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none;
  font-family:inherit;text-transform:uppercase;letter-spacing:.08em;font-size:15px;}
html.alto-holo #th-pop{background:var(--ho-bg);border:0;border-radius:0;color:var(--ho-tx);box-shadow:0 0 0 1px var(--ho-ac),var(--ho-glow);}
""".replace("__MQ__", MQ)

JS = r"""(function(){
var MQ=matchMedia(__MQ__), T=null, X=0, Y=0, tile=null, pop=null, held=false, skip=0;
function title(t){ var e=t.querySelector('.tile-title'); return ((e&&e.textContent)||t.dataset.tile||'').trim(); }
function show(){ T=null; var s=title(tile); if(!s) return; held=true;
  if(!pop){ pop=document.createElement('div'); pop.id='th-pop'; pop.setAttribute('role','tooltip'); document.body.appendChild(pop); }
  pop.textContent=s; pop.classList.remove('on'); pop.style.left='0px'; pop.style.top='0px';
  var r=tile.getBoundingClientRect(), p={width:pop.offsetWidth,height:pop.offsetHeight}, W=innerWidth, H=innerHeight, m=20;   // (offset sizes: the box before its opening scale)
  // the top it may use: under the title bar, and under the phone's Search / Menu row when that is at the top (home_bar.py)
  var tb=document.getElementById('title-bar'), hm=document.getElementById('hb-menu'), mt=Math.max(m,(tb?tb.getBoundingClientRect().bottom:0)+8);
  if(hm&&hm.offsetWidth){ var hr=hm.getBoundingClientRect(); if(hr.top<H/2) mt=Math.max(mt,hr.bottom+8); }
  var x=Math.max(m,Math.min(W-m-p.width,r.left+r.width/2-p.width/2)), y=r.top-p.height-10;
  if(y<mt) y=Math.min(H-m-p.height,r.bottom+10);            // (no room above: below the tile)
  pop.style.left=x+'px'; pop.style.top=Math.max(mt,y)+'px';
  requestAnimationFrame(function(){ if(pop) pop.classList.add('on'); });
  tile.setAttribute('aria-describedby','th-pop'); }
function hide(){ if(T){ clearTimeout(T); T=null; } if(pop) pop.classList.remove('on'); if(tile) tile.removeAttribute('aria-describedby'); }
document.addEventListener('touchstart',function(e){
  hide(); held=false; tile=null;
  if(!MQ.matches || e.touches.length!==1) return;
  var t=e.target.closest&&e.target.closest('.course-tile'); if(!t || e.target.closest('button,input,select,textarea,.tile-more,[role=button]')) return;
  tile=t; X=e.touches[0].clientX; Y=e.touches[0].clientY; T=setTimeout(show,__MS__); },{passive:true,capture:true});
document.addEventListener('touchmove',function(e){ if(!T) return; var q=e.touches[0];
  if(Math.abs(q.clientX-X)>__SLOP__||Math.abs(q.clientY-Y)>__SLOP__) hide(); },{passive:true,capture:true});
document.addEventListener('touchend',function(e){ var was=held; hide(); held=false;
  if(was){ e.preventDefault(); skip=Date.now(); } },{passive:false,capture:true});
document.addEventListener('touchcancel',function(){ hide(); held=false; },{passive:true,capture:true});
// a held tile's lift opens nothing: the click WebKit may still send after it is eaten
document.addEventListener('click',function(e){ if(skip && Date.now()-skip<700 && e.target.closest&&e.target.closest('.course-tile')){ e.preventDefault(); e.stopPropagation(); } skip=0; },true);
document.addEventListener('contextmenu',function(e){ if(MQ.matches && e.target.closest&&e.target.closest('.course-tile')) e.preventDefault(); },true);
addEventListener('scroll',function(){ hide(); },true);
window._thHold={show:function(t){ tile=t; show(); }, hide:hide, ms:__MS__};
})();""".replace("__MQ__", repr(MQ)).replace("__MS__", str(HOLD_MS)).replace("__SLOP__", str(SLOP))


def block() -> str:
    return '<style id="th-css">' + CSS + '</style><script>' + JS + '</script>'
