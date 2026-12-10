"""The phone homepage's controls, gathered behind one menu (Luke 2026-11-29, B-1129-HOMEBAR: "i'll take your rec on 1" = option C upright + D on its side).

  Upright (the max-width:640px phone layout): the row under the title bar keeps a wide Search and one Menu tile at the right. Account, Scene,
  Info and Light / Dark (Classic only: Retro and Holo are dark only) and Recently deleted (only when there is any) become labelled rows in a sheet that drops from the Menu tile.
  On its side (the 844 x 390 coarse-pointer layout): the six round corner buttons give way to one round button at the bottom right; it opens the
  same sheet, which also carries Search and Download all.

Nothing is removed: each control stays in the page and is only hidden while it is closed (:not(.expanded)), so a row in the sheet simply clicks
it; Search, Info and Recently deleted open where they always did. Every rule sits inside the two phone media queries the homepage already uses, so the desktop
page (d1440) and a timeline page never see any of it."""

P_MQ = "(max-width:640px)"
L_MQ = "(min-width:641px) and (max-height:500px) and (pointer:coarse)"
_X = ":not(#_):not(#__):not(#___):not(#____):not(#_____)"     # out-ranks the homepage's own id + !important chrome rules

_SHARED = r"""
#hb-menu,#hb-sheet,#hb-scrim{display:none;}
#hb-menu{all:unset;box-sizing:border-box;position:fixed;z-index:302;display:none;align-items:center;justify-content:center;cursor:pointer;
  background:var(--card-glass-bg);border:1px solid var(--card-glass-border);color:var(--muted);
  -webkit-backdrop-filter:blur(14px) saturate(160%);backdrop-filter:blur(14px) saturate(160%);-webkit-tap-highlight-color:transparent;touch-action:manipulation;}
#hb-menu svg{width:20px;height:20px;display:block;}
#hb-menu[aria-expanded=true]{color:var(--text);border-color:var(--muted);}
html:has(#info-btn.expanded,#bin-btn.open) #hb-menu{visibility:hidden;}   /* (Info and Recently deleted open from the menu's own spot and carry their own close control) */
#hb-menu:focus-visible,#hb-sheet button:focus-visible{outline:2px solid var(--text);outline-offset:2px;}
#hb-scrim{position:fixed;inset:0;z-index:410;background:rgba(14,16,28,.16);opacity:0;transition:opacity .16s;}
html.dark #hb-scrim{background:rgba(0,0,0,.34);}
html.hb-open #hb-scrim{display:block;opacity:1;}
#hb-sheet{position:fixed;z-index:420;flex-direction:column;gap:2px;padding:8px;border-radius:18px;min-width:228px;box-sizing:border-box;
  max-width:calc(100vw - 40px - env(safe-area-inset-left,0px) - env(safe-area-inset-right,0px));
  background:var(--panel-glass-bg,rgba(250,251,255,.92));border:1px solid var(--card-glass-border,rgba(0,0,0,.12));color:var(--text);
  -webkit-backdrop-filter:blur(30px) saturate(185%);backdrop-filter:blur(30px) saturate(185%);box-shadow:0 18px 48px rgba(20,20,40,.22);}
html.hb-open #hb-sheet{display:flex;animation:hb-in .16s ease-out;}
@keyframes hb-in{from{opacity:0;transform:translateY(-4px) scale(.98);}to{opacity:1;transform:none;}}
@media (prefers-reduced-motion:reduce){html.hb-open #hb-sheet{animation:none;}}
#hb-sheet button{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:14px;min-height:48px;padding:0 14px;border-radius:12px;white-space:nowrap;
  font:15px/1.2 Georgia,'Times New Roman',serif;letter-spacing:.02em;color:var(--text);cursor:pointer;-webkit-tap-highlight-color:transparent;}
#hb-sheet button:active,#hb-sheet button:hover{background:rgba(127,127,127,.14);}
#hb-sheet .hb-ic{flex:0 0 22px;display:flex;align-items:center;justify-content:center;color:var(--muted);}
#hb-sheet .hb-ic svg{width:19px;height:19px;position:static !important;inset:auto !important;margin:0 !important;transform:none !important;display:block;}
#hb-sheet small{margin-left:auto;padding-left:16px;font-size:12px;color:var(--muted);letter-spacing:.06em;}
/* Retro: black, gold, square */
html.alto-retro #hb-menu,html.alto-retro #hb-sheet{background:#000 !important;border:1.5px solid #d9ae55 !important;border-radius:0 !important;color:#d9ae55 !important;
  box-shadow:none !important;-webkit-backdrop-filter:none !important;backdrop-filter:none !important;}
html.alto-retro #hb-sheet button{color:#d9ae55;border-radius:0;font-family:inherit;text-transform:uppercase;letter-spacing:.12em;font-size:13px;}
html.alto-retro #hb-sheet .hb-ic,html.alto-retro #hb-sheet small{color:#d9ae55;}
html.alto-retro :is(#hb-menu,#hb-sheet button):focus-visible{outline-color:#d9ae55;}
/* Holo: square, in the light, rimmed like its neighbours */
html.alto-holo #hb-menu,html.alto-holo #hb-sheet{border-radius:0 !important;border:0 !important;background:rgba(var(--ho-bgrgb),var(--ho-frost,.6)) !important;
  box-shadow:0 0 0 1px var(--ho-ac),var(--ho-glow) !important;color:var(--ho-tx) !important;}
html.alto-holo #hb-sheet{background:var(--ho-bg) !important;}
html.alto-holo #hb-menu{color:var(--ho-ac2,var(--ho-ac)) !important;}
html.alto-holo #hb-sheet button{color:var(--ho-tx);border-radius:0;}
html.alto-holo #hb-sheet .hb-ic,html.alto-holo #hb-sheet small{color:var(--ho-mu);}
html.alto-holo #hb-sheet button:is(:hover,:active){background:rgba(var(--ho-rgb),.14);}
html.alto-holo :is(#hb-menu,#hb-sheet button):focus-visible{outline:2px solid var(--ho-ac) !important;}
"""

_PORTRAIT = r"""
@media __P__{
  :is(#account-btn,#bg-toggle,#info-btn,#mode-toggle):not(.expanded)X,#bin-btn:not(.open)X{display:none !important;}
  #search-btnX{left:20px !important;right:72px !important;width:auto !important;}
  #search-btn:not(.expanded)X{justify-content:flex-start !important;}
  #hb-menu{display:flex;top:calc(52px + env(safe-area-inset-top,0px));right:20px;width:44px;height:44px;border-radius:12px;}
  #hb-sheet{top:calc(104px + env(safe-area-inset-top,0px));right:20px;transform-origin:top right;}
  /* Info opens where it always did, from the menu tile's own spot */
  #bin-btn.openX{right:20px !important;z-index:303;}   /* (Recently deleted, home_look.py: shown only while its list is open, as the list's close control) */
}
"""

_LANDSCAPE = r"""
@media __L__{
  :is(#account-btn,#download-all,#bg-toggle,#search-btn,#info-btn,#mode-toggle):not(.expanded)X,#bin-btn:not(.open)X{display:none !important;}
  #hb-menu{display:flex;right:calc(20px + env(safe-area-inset-right,0px));bottom:calc(20px + env(safe-area-inset-bottom,0px));width:52px;height:52px;border-radius:26px;
    box-shadow:0 10px 26px rgba(20,20,40,.2);color:var(--text);}
  #hb-sheet{display:none;right:calc(20px + env(safe-area-inset-right,0px));bottom:calc(84px + env(safe-area-inset-bottom,0px));min-width:440px;transform-origin:bottom right;
    max-height:calc(100vh - 104px - env(safe-area-inset-bottom,0px));overflow:auto;}
  html.hb-open #hb-sheet{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));}
  html.alto-retro #hb-menu{border-radius:0 !important;}
  html:not(.alto-retro):not(.alto-holo) #hb-menu{background:rgb(248,249,253);}   /* (opaque over the tiles, like the corner buttons it replaces) */
  html.dark:not(.alto-retro):not(.alto-holo) #hb-menu{background:rgb(28,31,46);}
  #bin-btn.openX{left:auto !important;right:calc((20px + env(safe-area-inset-right,0px)) / var(--alto-zoom, 0.8)) !important;bottom:calc((20px + env(safe-area-inset-bottom,0px)) / var(--alto-zoom, 0.8)) !important;top:auto !important;z-index:303;}
}
"""

DOTS = '<svg viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><circle cx="4.5" cy="10" r="1.7"/><circle cx="10" cy="10" r="1.7"/><circle cx="15.5" cy="10" r="1.7"/></svg>'
SLIDERS = ('<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><line x1="3" y1="6" x2="17" y2="6"/>'
           '<line x1="3" y1="14" x2="17" y2="14"/><circle cx="8" cy="6" r="2.2" fill="currentColor"/><circle cx="12.5" cy="14" r="2.2" fill="currentColor"/></svg>')

CSS = (_SHARED + _PORTRAIT.replace("__P__", P_MQ) + _LANDSCAPE.replace("__L__", L_MQ)).replace("X{", _X + "{").replace("X,", _X + ",")

JS = r"""(function(){
var de=document.documentElement, P=matchMedia(__PMQ__), L=matchMedia(__LMQ__), menu, sheet, scrim;
var ITEMS={p:['account','scene','info','mode','bin'], l:['search','account','download','scene','info','mode','bin']};
var ID={search:'search-btn',account:'account-btn',download:'download-all',scene:'bg-toggle',info:'info-btn',mode:'mode-toggle',bin:'bin-btn'};
var LABEL={search:'Search',account:'Account',download:'Download all',scene:'Scene',info:'Info',mode:'Light / Dark',bin:'Recently deleted'};
function form(){ return P.matches?'p':L.matches?'l':''; }
function el(k){ return document.getElementById(ID[k]); }
function has(k){ var e=el(k); if(!e) return false; if(k=='mode') return !/\balto-(retro|holo)\b/.test(de.className); return true; }
function icon(k){ var e=el(k), s=e&&(k=='search'?e.querySelector('#search-glyph svg'):k=='info'?e.querySelector('#info-icon svg'):e.querySelector('svg'));
  return s?s.outerHTML.replace(/\sid="[^"]*"/g,''):''; }
function fill(){
  var f=form(); sheet.innerHTML='';
  (ITEMS[f]||[]).forEach(function(k){ if(!has(k)) return;
    var b=document.createElement('button'); b.type='button'; b.setAttribute('role','menuitem'); b.setAttribute('data-hb',k);
    b.innerHTML='<span class="hb-ic">'+icon(k)+'</span><span>'+(k=='bin'&&el(k).getAttribute('aria-label')||LABEL[k])+'</span>'+(k=='mode'?'<small>'+(de.classList.contains('dark')?'Dark':'Light')+'</small>':'');
    b.addEventListener('click',function(ev){ ev.stopPropagation(); act(k); }); sheet.appendChild(b); });
}
function items(){ return [].slice.call(sheet.querySelectorAll('button')); }
function open(){ if(de.classList.contains('hb-open')) return; fill(); de.classList.add('hb-open'); menu.setAttribute('aria-expanded','true');
  var b=items()[0]; if(b) b.focus({preventScroll:true}); }
function close(back){ if(!de.classList.contains('hb-open')) return; de.classList.remove('hb-open'); menu.setAttribute('aria-expanded','false');
  if(back) menu.focus({preventScroll:true}); }
function act(k){ close(false); var e=el(k); if(!e) return;
  if(k=='search'){ var g=document.getElementById('search-glyph')||e; g.click(); setTimeout(function(){ var i=document.getElementById('search-input'); if(i) i.focus(); },30); return; }
  if(k=='info'){ (document.getElementById('info-icon')||e).click(); return; }
  e.click(); }
function build(){
  if(document.getElementById('hb-menu')) return;
  scrim=document.createElement('div'); scrim.id='hb-scrim'; scrim.setAttribute('aria-hidden','true');
  scrim.addEventListener('click',function(ev){ ev.stopPropagation(); close(true); });
  sheet=document.createElement('div'); sheet.id='hb-sheet'; sheet.setAttribute('role','menu'); sheet.setAttribute('aria-label','Menu');
  sheet.addEventListener('keydown',function(ev){ var bs=items(), i=bs.indexOf(document.activeElement);
    if(ev.key=='Escape'){ ev.preventDefault(); close(true); }
    else if(ev.key=='ArrowDown'||ev.key=='ArrowRight'){ ev.preventDefault(); bs[(i+1)%bs.length].focus(); }
    else if(ev.key=='ArrowUp'||ev.key=='ArrowLeft'){ ev.preventDefault(); bs[(i-1+bs.length)%bs.length].focus(); }
    else if(ev.key=='Home'){ ev.preventDefault(); bs[0].focus(); } else if(ev.key=='End'){ ev.preventDefault(); bs[bs.length-1].focus(); }
    else if(ev.key=='Tab'){ close(false); } });
  menu=document.createElement('button'); menu.type='button'; menu.id='hb-menu'; menu.title='Menu'; menu.setAttribute('aria-label','Menu');
  menu.setAttribute('aria-haspopup','menu'); menu.setAttribute('aria-expanded','false'); menu.setAttribute('aria-controls','hb-sheet');
  menu.addEventListener('click',function(ev){ ev.stopPropagation(); if(de.classList.contains('hb-open')) close(true); else open(); });
  menu.addEventListener('keydown',function(ev){ if(ev.key=='ArrowDown'){ ev.preventDefault(); open(); } });
  glyph(); document.body.appendChild(scrim); document.body.appendChild(sheet); document.body.appendChild(menu);
}
function glyph(){ if(menu) menu.innerHTML=L.matches?__SLIDERS__:__DOTS__; }
function change(){ close(false); glyph(); }
build(); [P,L].forEach(function(q){ if(q.addEventListener) q.addEventListener('change',change); else q.addListener(change); });
window._hbOpen=open; window._hbClose=close;
// the Info guide names where things are: with the menu, Account and Light / Dark are rows in it (it is re-said each time the guide opens)
var ML=window.infoModeLine;
window.infoModeLine=function(){ if(ML) ML(); if(!form()) return;
  var p=document.getElementById('info-mode'), dk=/\balto-(retro|holo)\b/.test(de.className), w=L.matches?'the round menu button':'the menu';
  if(p) p.innerHTML='<strong>Light / Dark</strong> &#8212; '+(dk?'this look is always dark; each page has its own toggle.':'the Light / Dark row in '+w+' switches the whole surface; each page has its own toggle too.');
  var a=[].filter.call(document.querySelectorAll('#info-content p'),function(q){ return /^Account/.test(q.textContent); })[0];
  if(a) a.innerHTML='<strong>Account</strong> &#8212; the Account row in '+w+' signs you in with Google so your work can follow you.'; };
})();""".replace("__PMQ__", repr(P_MQ)).replace("__LMQ__", repr(L_MQ)).replace("__DOTS__", repr(DOTS)).replace("__SLIDERS__", repr(SLIDERS))


def block() -> str:
    return '<style id="hb-css">' + CSS + '</style><script>' + JS + '</script>'
