"""Detail pages: block text as a study sheet (Luke 2026-12-03, design D: "study sheet is best").

Each block-text section of a detail page (a card, an element page's paragraphs,
a case page) is drawn as a soft card: a sans heading in sentence case, its
"From your notes" tag at the right, the note lines split by a dashed rule. A line
that starts "Term:" shows that lead in bold on its own line (italic for a case),
the CLASS / READING source tag sits as a small badge at its right, and §, Rule
and FRE cites are set small. A section whose own heading is Rule, Elements,
Holding, Test, Standard or Definition is an accent card; Summary loses its card
and heading and reads larger.

Display only: the pass wraps existing nodes in spans and never adds, removes or
reorders a word (tests/test_detail_study.py checks text before == after). Edit
mode reads section text from the page data, not the screen, so the wrappers are
never saved. Chips, trees, outline rows, the "Sits under" trail and case rows
are not block text and keep their look. Every write is guarded: a processed
node carries data-ds, and a class is only added when missing.
"""

CSS = r"""
#detail-content .ds-card:not(#_){background:color-mix(in srgb,var(--surface) 72%,transparent);border:1px solid color-mix(in srgb,var(--text) 14%,transparent);border-radius:12px;padding:14px 18px;margin:0 0 12px;max-width:860px;box-sizing:border-box;font:15.5px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
#detail-content .ds-card:not(#_) p,#detail-content .ds-card:not(#_) > :is(ul,ol){font:inherit;line-height:1.5;margin:0}
#detail-content .ds-card:not(#_) p + p{margin-top:.7em}
#detail-content .ds-card:not(#_) > h3{margin:0 0 10px;font:700 14px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;letter-spacing:0;text-transform:none;display:flex;align-items:center;justify-content:space-between;gap:8px}
#detail-content .ds-card > h3 .sec-prov{opacity:.6;flex:none;margin-left:auto;font-size:11px;font-weight:500}
#detail-content .ds-card .ns-item:not(#_),#detail-content .ds-card > :is(ul,ol) > li.ds-line{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;align-items:start;padding-left:0;margin:0;line-height:1.5}
#detail-content .ds-card .ns-item::before{content:none}
#detail-content .ds-card > :is(ul,ol):has(> li.ds-line){list-style:none;padding:0}
#detail-content .ds-card .ns-item + .ns-item,#detail-content .ds-card > :is(ul,ol) > li.ds-line + li{border-top:1px dashed color-mix(in srgb,var(--text) 16%,transparent);padding-top:10px;margin-top:10px}
#detail-content .ds-card .ds-body{display:block;min-width:0}
#detail-content .ds-card .ds-term{display:block;font-weight:700}
#detail-content .ds-card li.ds-line :is(ul,ol){padding-left:1.25em;margin:.35em 0 0}
#detail-content .ds-card li.ds-line li{margin:0 0 .3em}
#detail-content .ds-card .ds-term.ds-case{font-style:italic}
#detail-content .ds-card .ns-src:not(#_){grid-column:2;grid-row:1;margin:2px 0 0;font-size:.62em;border:1px solid color-mix(in srgb,var(--text) 18%,transparent);border-radius:99px;padding:1px 7px;line-height:1.5}
#detail-content .ds-card .ds-cite{font-size:.85em;color:var(--muted)}
#detail-content .ds-sum:not(#_){background:transparent;border:0;padding:0 2px}
#detail-content .ds-sum:not(#_) > h3{display:none}
#detail-content .ds-sum:not(#_) p{font:600 18px/1.45 Georgia,"Times New Roman",serif}
#detail-content .ds-call:not(#_){border-color:color-mix(in srgb,var(--theme-color) 45%,transparent);background:color-mix(in srgb,var(--theme-color) 9%,color-mix(in srgb,var(--surface) 72%,transparent))}
#detail-content .ds-call:not(#_) > h3{color:var(--theme-color)}
html.mobile #detail-content .ds-card:not(#_){padding:12px 14px;font-size:15px}
html.mobile #detail-content .ds-sum:not(#_) p{font-size:16.5px}
#detail-content .ds-box:not(#_){background:color-mix(in srgb,var(--surface) 72%,transparent);border:1px solid color-mix(in srgb,var(--text) 14%,transparent);border-radius:12px;padding:14px 18px;margin:0 0 12px;max-width:860px;box-sizing:border-box}
#detail-content .ds-box:not(#_) > h3{margin:0 0 10px;font:700 14px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;letter-spacing:0;text-transform:none}
#detail-content .ds-contains .ol-row:not(#_){grid-template-columns:auto minmax(0,1fr);column-gap:10px;margin:0;align-items:start;font:15.5px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
#detail-content .ds-contains .ol-row + .ol-row{border-top:1px dashed color-mix(in srgb,var(--text) 16%,transparent);padding-top:10px;margin-top:10px}
#detail-content .ds-contains .ol-num:not(#_){grid-row:1 / span 2;font-size:11px;line-height:1.4;border:1px solid color-mix(in srgb,var(--text) 18%,transparent);border-radius:99px;padding:1px 7px;margin-top:2px;color:var(--muted)}
#detail-content .ds-contains .ol-name:not(#_){display:block;font-weight:700;grid-column:2}
#detail-content .ds-contains .ol-d:not(#_){grid-column:2;font-size:1em;color:var(--text);margin-top:2px}
#detail-content .ds-contains .ol-d [data-sd-type="env"]{font-style:italic;font-weight:600}
html.mobile #detail-content .ds-box:not(#_){padding:12px 14px}
#detail-content .ds-rows .doc-meta:not(#_){opacity:1;color:var(--muted);font:13px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;margin:-4px 0 12px}
#detail-content .ds-rows :is(.el-row,.doc-row,.doc-rel,.hc-row):not(#_){font:15.5px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;border:0;padding:0;margin:0;overflow-wrap:anywhere}
#detail-content .ds-rows :is(.el-row,.doc-row,.doc-rel,.hc-row) ~ :is(.el-row,.doc-row,.doc-rel,.hc-row):not(#_){border-top:1px dashed color-mix(in srgb,var(--text) 16%,transparent);padding-top:10px;margin-top:10px}
#detail-content .ds-rows :is(.doc-row-t,.hc-link):not(#_){font-weight:700}
#detail-content .ds-rows :is(.doc-row-d,.hc-how):not(#_){opacity:1;font-size:1em;color:var(--text);margin-top:2px}
#detail-content .ds-rows .doc-row-tag:not(#_){font-size:11px;color:var(--muted)}
#detail-content .ds-rows [data-sd-type="env"]:not(#_){font-style:italic;font-weight:600}
#detail-content .ds-concepts .el-row:not(#_){display:grid;grid-template-columns:auto minmax(0,1fr);column-gap:10px;align-items:start;margin-left:0 !important}
#detail-content .ds-concepts .el-row > div:first-child{display:contents}
#detail-content .ds-concepts .el-row[data-d]:not([data-d="0"]):not(#_){padding-left:12px;border-left:2px solid color-mix(in srgb,var(--text) 14%,transparent)}
#detail-content .ds-concepts .el-row[data-d="1"]:not(#_){margin-left:16px !important}
#detail-content .ds-concepts .el-row[data-d="2"]:not(#_){margin-left:32px !important}
#detail-content .ds-concepts .el-row[data-d="3"]:not(#_){margin-left:48px !important}
#detail-content .ds-concepts .el-num:not(#_){grid-column:1;grid-row:1;min-width:0;margin:2px 0 0;font-size:11px;line-height:1.4;border:1px solid color-mix(in srgb,var(--text) 18%,transparent);border-radius:99px;padding:1px 7px;color:var(--muted)}
#detail-content .ds-concepts .el-title:not(#_){grid-column:2;display:block;width:fit-content;max-width:100%;font-weight:700}
#detail-content .ds-concepts .el-row > :not(div:first-child):not(#_){grid-column:2}
#detail-content .ds-concepts .el-out:not(#_){margin:8px 0 0;padding:8px 12px;border-radius:8px;background:color-mix(in srgb,var(--text) 5%,transparent);border:1px solid color-mix(in srgb,var(--text) 9%,transparent);font-size:1em}
#detail-content .ds-concepts .el-verdict:not(#_){display:block;width:fit-content;max-width:100%}
#detail-content .ds-concepts .el-verdict:not(.el-liable):not(.el-not):not(#_){font-size:1em;font-weight:700;letter-spacing:0;text-transform:none}
#detail-content .ds-concepts .el-out-d:not(#_){opacity:1}
#detail-content .ds-concepts .el-cases:not(#_){margin-top:4px;font-size:.94em;opacity:1}
html:is(.mobile,.phone-whole) #detail-content .ds-rows :is(.el-row,.doc-row,.doc-rel,.hc-row):not(#_){font-size:15px}
html:is(.mobile,.phone-whole) #detail-content .ds-concepts .el-row[data-d="2"]:not(#_){margin-left:20px !important}
html:is(.mobile,.phone-whole) #detail-content .ds-concepts .el-row[data-d="3"]:not(#_){margin-left:30px !important}
html:is(.mobile,.phone-whole) #detail-content .ds-concepts .el-row[data-d="1"]:not(#_){margin-left:10px !important}
html:is(.mobile,.phone-whole) #detail-content .ds-concepts .el-out:not(#_){padding:8px 10px}
html:is(.mobile,.phone-whole) #detail-content .ds-concepts .el-row > :not(div:first-child):not(#_){grid-column:1 / -1}
@media print{#detail-content :is(.ds-card,.ds-box):not(#_),#detail-content .ds-concepts .el-out:not(#_){background:none}}
"""

JS = r"""
(function(){
  var CALL=/^(rule|rules|elements?|holding|test|standard|definition)\b/i, SUM=/^summary\b/i;
  var CITE=/(\((?:Rules?|FRE|Fed\. ?R\.)[^()]{0,30}\)|§§? ?\d+[A-Za-z]?(?:\(\w+\))*|\b(?:FRCP|FRE|Rule) \d+(?:\([a-z0-9]+\))*)/g;
  var NOTXT='a,button,.alto-link,.char-chip,.ns-src,.ds-cite,h3,.sec-prov,script,style';
  function add(el,c){ if(!el.classList.contains(c)) el.classList.add(c); }
  function head(s){ var h=s.querySelector(':scope > h3'); if(!h) return ''; var t=''; h.childNodes.forEach(function(n){ if(!(n.nodeType===1&&n.classList.contains('sec-prov'))) t+=n.textContent; }); return t.trim(); }
  function blocky(s){ // a section of words only: its heading, then paragraphs or lists; never chips, trees, trails or rows
    var k=s.children, n=0;
    for(var i=0;i<k.length;i++){ var t=k[i].tagName; if(t==='H3') continue; if(t!=='P'&&t!=='UL'&&t!=='OL') return false; if(k[i].querySelector('.char-chips,.ol-row,svg,canvas,img,button')) return false; n++; }
    return n>0;
  }
  function cites(root){
    var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:function(n){ return n.parentElement.closest(NOTXT)?2:1; }}), ns=[];
    while(w.nextNode()) ns.push(w.currentNode);
    ns.forEach(function(n){ var t=n.nodeValue; CITE.lastIndex=0; if(!CITE.test(t)) return; CITE.lastIndex=0;
      var f=document.createDocumentFragment(), i=0, m;
      while((m=CITE.exec(t))){ f.append(t.slice(i,m.index)); var s=document.createElement('span'); s.className='ds-cite'; s.textContent=m[0]; f.append(s); i=m.index+m[0].length; }
      f.append(t.slice(i)); n.parentNode.replaceChild(f,n); });
  }
  // "Term: rest": the lead up to the first colon (3-70 characters), when that colon
  // sits in a text node of the line itself, so no link or tag is ever split.
  function term(line){
    var acc=0, kids=Array.prototype.slice.call(line.childNodes);
    for(var i=0;i<kids.length;i++){ var n=kids[i];
      if(n.nodeType===1&&n.classList.contains('ns-src')) return;
      if(n.nodeType===3){ var k=n.nodeValue.indexOf(':');
        if(k>=0){ var len=acc+k; if(len<3||len>70||!/\s/.test(n.nodeValue.charAt(k+1)||' ')) return;
          var r=document.createRange(); r.setStartBefore(line.firstChild); r.setEnd(n,k+1);
          var s=document.createElement('span'); s.className='ds-term';
          var lead=r.cloneContents(); if(lead.querySelector&&lead.querySelector('[data-sd-type="env"],i,em')||/ v\. /.test(r.toString())) s.className+=' ds-case';
          s.appendChild(r.extractContents()); line.insertBefore(s,line.firstChild);
          if(n.nodeValue.charAt(0)===' ') n.nodeValue=n.nodeValue.slice(1), s.after(document.createTextNode(' '));
          return; }
        acc+=n.nodeValue.length; }
      else acc+=n.textContent.length;
      if(acc>70) return; }
  }
  // A note line as a grid: words left, its CLASS / READING tag right.
  function line(el){
    if(el.hasAttribute('data-ds')) return; el.setAttribute('data-ds','1');
    term(el);
    var src=el.querySelector(':scope > .ns-src');
    var b=document.createElement('span'); b.className='ds-body';
    Array.prototype.slice.call(el.childNodes).forEach(function(n){ if(n!==src) b.appendChild(n); });
    el.insertBefore(b,src||null);
  }
  function only(s,sel){ var k=s.children, n=0; for(var i=0;i<k.length;i++){ if(k[i].tagName==='H3'||(k[i].tagName==='P'&&!k[i].firstChild)) continue; if(!k[i].matches(sel)) return false; n++; } return n>0; }
  function box(s){ // Contains rows, the Sits under trail, chip rows (Elements present, Cases) and list rows (Concepts with their debates, members, How they connect): cards around them, contents untouched
    var c=only(s,'.ol-row'), x=only(s,'.ol-trail')||only(s,'.char-chips');
    var r=only(s,'.doc-meta,.el-row,.doc-row,.doc-rel,.hc-row')&&!!s.querySelector(':scope > :is(.el-row,.doc-row,.doc-rel,.hc-row)'), e=r&&!!s.querySelector(':scope > .el-row');
    [['ds-box',c||x||r],['ds-contains',c],['ds-rows',r],['ds-concepts',e]].forEach(function(p){ var has=s.classList.contains(p[0]); if(p[1]&&!has) s.classList.add(p[0]); else if(!p[1]&&has) s.classList.remove(p[0]); });
  }
  function apply(){
    if(window._altoNoDetailStudy) return;
    var root=document.getElementById('detail-content'); if(!root) return;
    root.querySelectorAll('.detail-section').forEach(box);
    root.querySelectorAll('.detail-section').forEach(function(s){
      if(!blocky(s)){ ['ds-card','ds-sum','ds-call'].forEach(function(c){ if(s.classList.contains(c)) s.classList.remove(c); }); return; }
      var h=head(s); add(s,'ds-card'); if(SUM.test(h)) add(s,'ds-sum'); if(CALL.test(h)) add(s,'ds-call');
      if(!s.classList.contains('ds-card')) return;
      s.querySelectorAll(':scope > p:not([data-ds]), :scope > :is(ul,ol) > li:not([data-ds])').forEach(function(p){
        if(p.tagName==='LI'){ add(p,'ds-line'); line(p); }
        else { var its=p.querySelectorAll(':scope > .ns-item'); if(its.length) its.forEach(line); else if(!s.classList.contains('ds-sum')) term(p); p.setAttribute('data-ds','1'); }
        cites(p);
      });
    });
  }
  window._altoDetailStudy=apply;
  var prev=window.showDetail;
  if(typeof prev==='function') window.showDetail=function(){ var r=prev.apply(this,arguments); try{ apply(); }catch(e){} requestAnimationFrame(function(){ try{ apply(); }catch(e){} }); return r; };
  var c=document.getElementById('detail-content'), q=0;
  if(c&&window.MutationObserver) new MutationObserver(function(){ if(q) return; q=requestAnimationFrame(function(){ q=0; try{ apply(); }catch(e){} }); }).observe(c,{childList:true,subtree:true});
})();
"""


def block() -> str:
    # Sits under, Elements present and Cases are cards too (Luke picked "All in cards", B-1203-CONTAINS-PICK)
    return '<style id="alto-detail-study-css">' + CSS + '</style><script id="alto-detail-study">' + JS + '</script>'
