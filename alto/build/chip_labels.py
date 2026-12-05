"""Chip labels: a one- or two-letter badge on a chip (a case, a doctrine, a character), with a legend of what each letter means.

Luke, 2026-11-28: "a way to add labels in subchips for cases (although the user could add them to any subchip type)... one (or two letters at
most)... history cases labeled with an H... R... O". A label belongs to the chip (Entity.label / AxisValue.label), the legend to the page
(Brief.chip_legend [{label, meaning}]), so a chip wears its badge everywhere it shows: the card's footer glyphs, the nav and drawer buttons,
the chip rows of a detail page, a chip's own detail page.

One DOM layer does it for every format (Classic, Retro, Holographic, the horizontal timeline, the outline, a phone) because every format draws
the same chips: a chip either carries onclick="showDetail('kind','id')" or is a card glyph (.csym-btn characters, .esym-btn / .tsym-btn axis
values) named by its title. The badge is a real child at the end of the chip, in the chip's own colour, never laid over its text, and the
chip's own hit area (44pt on a phone) is the target. The meaning shows on hover (a bubble that lists the whole legend, the hovered letter
marked) and on a long press on a touch screen (the press that shows it does not also open the chip). The legend also heads the Filter panel.
"""
from __future__ import annotations

import json

CSS = r"""
.alto-lbl:not(#_){display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-width:1.45em;height:1.45em;padding:0 .3em;margin-left:.4em;
  border-radius:.8em;border:1px solid currentColor;font:700 .68em/1 system-ui,-apple-system,sans-serif;letter-spacing:.02em;text-transform:uppercase;
  vertical-align:middle;pointer-events:none;background:color-mix(in srgb,currentColor 14%,transparent);color:inherit;white-space:nowrap;flex:none;}
.csym-btn[data-lbl]:not(#_){width:auto !important;min-width:30px;padding:0 6px !important;display:inline-flex;align-items:center;justify-content:center;}
.csym-btn:not(#_) .alto-lbl,.esym-btn:not(#_) .alto-lbl,.tsym-btn:not(#_) .alto-lbl{margin-left:.3em;font-size:.6em;}
.alto-lbl.star:not(#_){color:var(--star,#c58a00);background:color-mix(in srgb,var(--star,#c58a00) 18%,transparent);text-transform:none;}
html.dark .alto-lbl.star:not(#_){--star:#f0c040;}
[data-lbl]{-webkit-touch-callout:none;}
[data-lbl]:has(>.alto-lbl-nm):not([hidden]):not(#_){display:inline-flex !important;align-items:center;min-width:0;text-overflow:clip !important;}
[data-lbl]>.alto-lbl-nm:not(#_){flex:0 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
[data-lbl]>.alto-lbl:not(#_){flex:none;}
.alto-lbl-key:not(#_){display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;box-sizing:border-box;margin:12px 0 26px;padding:0;font-size:13px;line-height:1.3;color:var(--muted,inherit);max-width:100%;}
.alto-lbl-key .lk{display:inline-flex;align-items:center;gap:0;}
.alto-lbl-key .alto-lbl{margin:0 .5em 0 0;font-size:.8em;color:var(--text,inherit);}
.alto-lbl-key .alto-lbl.star{color:var(--star,#c58a00);}
.alto-lbl-legend:not(#_){padding:2px 0 10px;font-size:12px;line-height:1.4;color:var(--text);}
.alto-lbl-legend .ef-h:not(#_){margin-bottom:5px;}
.alto-lbl-legend .lg{display:flex;gap:8px;align-items:baseline;margin-top:3px;}
.alto-lbl-legend .lg b{display:inline-block;min-width:1.8em;text-align:center;font-weight:700;border:1px solid currentColor;border-radius:.8em;padding:0 .3em;font-size:11px;}
.alto-lbl-legend .ef-h:not(#_){display:flex;justify-content:space-between;align-items:center;}
.alto-lbl-legend .lblf-clr:not(#_){font:inherit;letter-spacing:.08em;text-transform:uppercase;color:var(--accent,currentColor);background:none;border:0;cursor:pointer;padding:2px 4px;}
.alto-lbl-legend .lblf-clr[hidden]{display:none !important;}
.alto-lbl-legend button.lg:not(#_){width:100%;box-sizing:border-box;margin:2px 0 0;padding:4px 8px;min-height:30px;border-radius:999px;border:1.4px solid transparent;background:none;
  color:inherit;font:inherit;text-align:left;cursor:pointer;align-items:center;}
.alto-lbl-legend button.lg:not(#_):hover{background:color-mix(in srgb,var(--accent,currentColor) 10%,transparent);}
.alto-lbl-legend button.lg[aria-pressed="true"]:not(#_){background:color-mix(in srgb,var(--accent,currentColor) 24%,transparent);border-color:var(--accent,currentColor);font-weight:600;}
.alto-lbl-legend button.lg[aria-pressed="true"]:not(#_) b{background:currentColor;}
.alto-lbl-legend button.lg[aria-pressed="true"]:not(#_) b>i{color:var(--surface,#fff);font-style:normal;}
html.mobile .alto-lbl-legend button.lg:not(#_){min-height:44px;font-size:14px;}
html.mobile .alto-lbl-legend .lblf-clr:not(#_){min-height:44px;}
.lblf-dim:not(#_){opacity:.22 !important;filter:saturate(.3);transition:opacity .18s;}
@media print{.lblf-dim:not(#_){opacity:.35 !important;}}
"""

JS = r"""
(function(){
  var D=window._ALTO_CHIPLBL; if(!D) return;
  var STAR='★', BYID=D.byId||{}, BYNAME=D.byName||{}, LEG=D.legend||[], means={};
  function starFirst(a){ return a.slice().sort(function(x,y){ return (x===STAR?0:1)-(y===STAR?0:1); }); }
  function ordered(list){ var order=LEG.map(function(r){ return r.label; }); var seen=[]; list.forEach(function(l){ if(seen.indexOf(l)<0) seen.push(l); });
    return seen.sort(function(a,b){ if(a===STAR||b===STAR) return (a===STAR?0:1)-(b===STAR?0:1); var x=order.indexOf(a), y=order.indexOf(b); return (x<0?99:x)-(y<0?99:y); }); }
  function setMeans(){ means={}; LEG.forEach(function(r){ means[r.label]=r.meaning||''; }); if(!means[STAR]) means[STAR]='critical case'; }
  setMeans();
  var KIND={'csym-btn':'char','esym-btn':'env','tsym-btn':'theme'};
  function tagsOf(el){
    var st=el.classList&&el.classList.contains('doc-row-t')&&el.getAttribute('data-sd-type');          /* a row of the page that lists a chip type's values */
    if(st) return (BYID[st]||{})[el.getAttribute('data-sd-id')]||[];
    var o=el.getAttribute&&el.getAttribute('onclick'), m=o&&o.match(/showDetail\('(\w+)','([^']+)'/);
    if(m){ return m[1]==='node'?[]:((BYID[m[1]]||{})[m[2]]||[]); }
    for(var c in KIND){ if(el.classList&&el.classList.contains(c)){ return (BYNAME[KIND[c]]||{})[el.getAttribute('data-tn')||el.getAttribute('title')||'']||[]; } }
    return [];
  }
  function badge(el,tags){
    var key=tags.join(' '), have=el.getAttribute('data-lbl');
    if(have===key&&el.querySelector(':scope>.alto-lbl')) return;
    el.querySelectorAll(':scope>.alto-lbl').forEach(function(x){ x.remove(); });
    nameBox(el);
    tags.forEach(function(l){ var b=document.createElement('i'); b.className='alto-lbl'+(l===STAR?' star':''); b.textContent=l; b.setAttribute('aria-hidden','true'); el.appendChild(b); });
    el.setAttribute('data-lbl',key);
    var t=el.getAttribute('title'); if(t!=null&&!el.hasAttribute('data-tn')){ el.setAttribute('data-tn',t); el.removeAttribute('title'); }
    el.setAttribute('aria-label',(el.getAttribute('data-tn')||el.textContent.replace(/[^\w\s.’'&-]/g,'').trim())+', '+tags.map(function(l){ return l+(means[l]?' = '+means[l]:''); }).join(', '));
  }
  /* the chip's own words go in one box that takes the ellipsis, so a long name is cut and its tags never are (Luke 2026-12-05: "always make
     the case tag show up"). A System disc's words already sit in .sol-nm; a detail page's heading wraps rather than cuts. */
  function nameBox(el){
    if(el.classList.contains('detail-name')||el.querySelector(':scope>.sol-nm')) return;
    var tx=[].filter.call(el.childNodes,function(n){ return n.nodeType===3&&n.nodeValue.trim(); }); if(!tx.length) return;
    var nm=el.querySelector(':scope>.alto-lbl-nm'); if(!nm){ nm=document.createElement('span'); nm.className='alto-lbl-nm'; el.insertBefore(nm,tx[0]); }
    tx.forEach(function(n){ nm.appendChild(n); });
  }
  function scan(){
    document.querySelectorAll('[onclick*="showDetail(\'"],.csym-btn,.esym-btn,.tsym-btn,.doc-row-t[data-sd-type]').forEach(function(el){ var t=tagsOf(el); if(t.length) badge(el,t); });
    detailName(); legendInPanel(); pageKey(); applyF();
  }
  /* a chip's own detail page: its name wears the badges too */
  function detailName(){
    var cur=D.current; if(!cur) return; var t=((BYID[cur[0]]||{})[cur[1]]||[]); var dp=document.getElementById('detail-page');
    if(!t.length||!dp||!dp.classList.contains('visible')) return; var n=dp.querySelector('.detail-name'); if(n&&!n.querySelector('.alto-lbl')) badge(n,t);
  }
  /* the page that lists a chip type's values: a compact key of the tags used on it */
  function pageKey(){
    var cur=D.current, dp=document.getElementById('detail-page'), dc=document.getElementById('detail-content'); if(!cur||cur[0]!=='index'||!dp||!dc||!dp.classList.contains('visible')) return;
    var used=[]; dc.querySelectorAll('[data-lbl]').forEach(function(e){ e.getAttribute('data-lbl').split(' ').forEach(function(l){ if(l&&used.indexOf(l)<0) used.push(l); }); });
    var old=dc.querySelector('.alto-lbl-key'), sig=used.join(' ');
    if(old&&old.getAttribute('data-sig')===sig) return; if(old) old.remove(); if(!used.length) return;
    used=ordered(used);
    var k=document.createElement('div'); k.className='alto-lbl-key'; k.setAttribute('data-sig',sig);
    used.forEach(function(l){ var d=document.createElement('span'); d.className='lk'; var b=document.createElement('i'); b.className='alto-lbl'+(l===STAR?' star':''); b.textContent=l; d.appendChild(b); d.appendChild(document.createTextNode(means[l]||'')); k.appendChild(d); });
    var h=dc.querySelector('.detail-header'); if(h&&h.parentNode===dc) dc.insertBefore(k,h.nextSibling); else dc.insertBefore(k,dc.firstChild);
  }
  function clear(){ document.querySelectorAll('.alto-lbl-key').forEach(function(k){ k.remove(); });
    document.querySelectorAll('[data-lbl]').forEach(function(el){ el.querySelectorAll(':scope>.alto-lbl').forEach(function(b){ b.remove(); }); el.removeAttribute('data-lbl'); el.removeAttribute('aria-label');
      el.querySelectorAll(':scope>.alto-lbl-nm').forEach(function(nm){ while(nm.firstChild) el.insertBefore(nm.firstChild,nm); nm.remove(); });
      var t=el.getAttribute('data-tn'); if(t!=null){ el.setAttribute('title',t); el.removeAttribute('data-tn'); } }); }
  function refresh(){ if(window._altoTipHide) window._altoTipHide(); clear(); scan(); }
  function clean(l){ l=String(l||'').trim(); if(l===STAR) return STAR; return l.replace(/[^0-9A-Za-z]/g,'').slice(0,2).toUpperCase(); }
  window._altoChipLbl={
    get:function(k,id){ return ((BYID[k]||{})[id]||[]).slice(); },
    set:function(k,id,tags,name){ BYID[k]=BYID[k]||{}; BYNAME[k]=BYNAME[k]||{}; var t=[]; (tags||[]).forEach(function(x){ x=clean(x); if(x&&t.indexOf(x)<0) t.push(x); }); t=starFirst(t.slice(0,2));
      if(t.length){ BYID[k][id]=t; if(name) BYNAME[k][name]=t; } else { delete BYID[k][id]; if(name) delete BYNAME[k][name]; } refresh(); },
    legend:function(){ return LEG.map(function(r){ return {label:r.label,meaning:r.meaning}; }); },
    setLegend:function(v){ LEG=(v||[]).map(function(r){ return {label:r.label,meaning:r.meaning||''}; }); setMeans(); D.legend=LEG;
      document.querySelectorAll('.alto-lbl-legend').forEach(function(e){ e.remove(); }); refresh(); }
  };
  var _sd=window.showDetail;
  if(typeof _sd==='function'){ window.showDetail=function(k,id){ D.current=[k,id]; var r=_sd.apply(this,arguments); try{ scan(); }catch(e){} return r; }; }
  /* the legend heads the Filter panel */
  function legendInPanel(){
    var body=document.querySelector('#ef-panel .ef-body'); if(!body||!LEG.length||body.querySelector('.alto-lbl-legend')) return;
    var s=document.createElement('div'); s.className='alto-lbl-legend ef-sec'; var h=document.createElement('div'); h.className='ef-h'; h.textContent='Labels'; s.appendChild(h);
    var c=document.createElement('button'); c.type='button'; c.className='lblf-clr'; c.textContent='Clear labels'; c.hidden=true; c.setAttribute('aria-label','Clear the label filter');
    c.addEventListener('click',function(e){ e.stopPropagation(); setF([]); }); h.appendChild(c); s.setAttribute('role','group'); s.setAttribute('aria-label','Labels: dim the case chips without them');
    ordered(LEG.map(function(r){ return r.label; })).forEach(function(l){ var r={label:l,meaning:means[l]}; var d=document.createElement('button'); d.type='button'; d.className='lg'; d.setAttribute('data-l',l); d.setAttribute('aria-pressed','false');
      var b=document.createElement('b'); var bi=document.createElement('i'); bi.textContent=r.label; b.appendChild(bi); var t=document.createElement('span'); t.textContent=r.meaning; d.appendChild(b); d.appendChild(t);
      d.addEventListener('click',function(e){ e.stopPropagation(); var i=SEL.indexOf(l); var n=SEL.slice(); if(i<0) n.push(l); else n.splice(i,1); setF(n); });
      s.appendChild(d); });
    body.insertBefore(s,body.firstChild); syncF();
  }
  /* the label filter (Luke 2026-12-03): picking labels in the Filter panel dims every chip inside a card that carries none of them (any of the
     picked = kept, so several picks are an OR). Cards are never dimmed or hidden by it: the ELEMENT / outcome filters still pick the cards, this
     only dims chips inside them, so the two stack. Only chips of a kind that has labels at all are judged (an unlabelled kind's chips stay put).
     Remembered per timeline in localStorage only. Every write is guarded: a pass that changes nothing writes nothing. */
  var LSK='alto-lblf:'+location.pathname, SEL=[];
  try{ SEL=JSON.parse(localStorage.getItem(LSK)||'[]'); if(!Array.isArray(SEL)) SEL=[]; }catch(e){ SEL=[]; }
  function liveSel(){ var have=LEG.map(function(r){ return r.label; }); if(have.indexOf(STAR)<0) have.push(STAR); return SEL.filter(function(l){ return have.indexOf(l)>=0; }); }
  function kindOf(el){ var o=el.getAttribute('onclick'), m=o&&o.match(/showDetail\('(\w+)'/); if(m) return m[1]==='node'?'':m[1]; for(var c in KIND){ if(el.classList.contains(c)) return KIND[c]; } return ''; }
  function judged(k){ return !!k&&(Object.keys(BYID[k]||{}).length>0||Object.keys(BYNAME[k]||{}).length>0); }
  function setF(n){ SEL=n; try{ if(n.length) localStorage.setItem(LSK,JSON.stringify(n)); else localStorage.removeItem(LSK); }catch(e){} applyF(); }
  function syncF(){ var on=liveSel();
    document.querySelectorAll('.alto-lbl-legend button.lg').forEach(function(b){ var v=on.indexOf(b.getAttribute('data-l'))>=0?'true':'false'; if(b.getAttribute('aria-pressed')!==v) b.setAttribute('aria-pressed',v); });
    document.querySelectorAll('.alto-lbl-legend .lblf-clr').forEach(function(c){ var hid=!on.length; if(c.hidden!==hid) c.hidden=hid; }); }
  function applyF(){ var on=liveSel(); syncF();
    document.querySelectorAll('.node .csym-btn,.node .esym-btn,.node .tsym-btn,.node [onclick*="showDetail(\'"],.node-card .csym-btn,.node-card .esym-btn,.node-card .tsym-btn,.node-card [onclick*="showDetail(\'"]').forEach(function(el){
      var dim=false; if(on.length&&!el.closest('#nav,#nav-drawer-body,#ef-panel')&&judged(kindOf(el))){ var t=(el.getAttribute('data-lbl')||'').split(' '); dim=!on.some(function(l){ return t.indexOf(l)>=0; }); }
      if(el.classList.contains('lblf-dim')!==dim) el.classList.toggle('lblf-dim',dim); });
    var root=document.documentElement, has=on.length>0; if(root.classList.contains('lblf-on')!==has) root.classList.toggle('lblf-on',has); }
  window._altoLblFilter={get:function(){ return liveSel(); }, set:function(n){ setF((n||[]).slice()); }};
  function rowsInto(el,box){
    var tags=(el.getAttribute('data-lbl')||'').split(' ').filter(Boolean); if(!tags.length) return;
    ordered(LEG.map(function(r){ return r.label; }).concat(tags)).forEach(function(l){ var d=document.createElement('div'); if(tags.indexOf(l)>=0) d.className='on'; var b=document.createElement('b'); b.textContent=l; d.appendChild(b);
      if(means[l]){ var t=document.createElement('span'); t.textContent=means[l]; d.appendChild(t); } box.appendChild(d); });
  }
  window._altoLblRows=rowsInto;
  var q=0; new MutationObserver(function(){ if(q) return; q=requestAnimationFrame(function(){ q=0; scan(); }); }).observe(document.documentElement,{childList:true,subtree:true});
  scan();
})();
"""


def table(brief) -> dict:
    """{byId: {kind: {id: [tags]}}, byName: {kind: {name: [tags]}}, legend: [...]}; empty when no chip has a tag."""
    from .brief import tags_of
    by_id: dict = {"char": {}, "env": {}, "theme": {}}
    by_name: dict = {"char": {}, "env": {}, "theme": {}}
    for e in brief.entities:
        t = tags_of(e.label, e.labels)
        if t:
            by_id["char"][e.id] = t
            by_name["char"][e.name] = t
    for kind, ax in zip(("env", "theme"), brief.axes[:2]):
        for v in ax.values:
            t = tags_of(v.label, v.labels)
            if t:
                by_id[kind][v.id] = t
                by_name[kind][v.name] = t
    if not any(by_id.values()):
        return {}
    return {"byId": by_id, "byName": by_name, "legend": list(brief.chip_legend)}


def _lean(js: str) -> str:
    """The script with its comments and indentation taken out (the page is size-limited)."""
    import re
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return "\n".join(x.strip() for x in js.splitlines() if x.strip())


def block(brief) -> str:
    if not active(brief):
        return ""
    t = table(brief) or {"byId": {"char": {}, "env": {}, "theme": {}}, "byName": {"char": {}, "env": {}, "theme": {}}, "legend": []}
    return ("<style>" + _lean(CSS) + "</style><script>window._ALTO_CHIPLBL=" + json.dumps(t, separators=(",", ":")).replace("</", "<\\/") + ";"
            + _lean(JS) + "</script>\n")


# ── manual edit mode ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────
# The edit code rides in manual_edit's script only on a page that has labels or a legend, so every other page stays byte-identical to what it
# was before chip labels (the page budget is tight). A page gets its first label through the MCP tools (or a legend); from then on edit mode
# can add, change and clear labels and edit the legend.
FIELD_JS = "    // a chip's label (1-2 letters, chip_labels.py) and the page's legend of what each letter means\n    if((kind === 'c' || kind === 'env' || kind === 'theme') && p.length === 3 && p[2] === 'label'){\n      var RL = reg(kind), CL = window._altoChipLbl; if(!RL || !RL[id] || !CL) return null;\n      return {kind:'plain', get:function(){ return CL.get(kind, id).join(' '); },\n        set:function(v){ CL.set(kind, id, String(v || '').split(/\\s+/), txt(RL[id].name || '')); }};\n    }\n    if(kind === 'cl' && id === 'legend' && p.length === 2){\n      var CL2 = window._altoChipLbl; if(!CL2) return null;\n      return {kind:'list', get:function(){ return CL2.legend(); }, set:function(v){ CL2.setLegend(v || []); }};\n    }\n"
CALL_JS = "        if(kind !== 'n') decorateLabel(dc, kind, P.id);\n"
FN_JS = "  /* a chip's page: a button for its label and the page's legend (chip_labels.py) */\n  function legendText(L){ return (L || []).map(function(r){ return r.label + ' = ' + (r.meaning || ''); }).join('\\n'); }\n  function legendParse(t){ var out = [], seen = {};\n    String(t || '').split(/\\n|;/).forEach(function(ln){ var m = ln.match(/^\\s*([0-9A-Za-z]{1,2}|★)\\s*[=:\\-–]\\s*(.*)$/); if(!m) return; var l = m[1].toUpperCase(); if(seen[l]) return; seen[l] = 1; out.push({label: l, meaning: m[2].trim().slice(0, 60)}); });\n    return out.slice(0, 12); }\n  function decorateLabel(dc, kind, id){\n    var CL = window._altoChipLbl, hd = dc.querySelector('.detail-header'); if(!CL || !hd || dc.querySelector('.aed-lblbtn') || !field(kind + '|' + id + '|label')) return;\n    var b = document.createElement('button'); b.type = 'button'; b.className = 'aed-lblbtn'; var cur = CL.get(kind, id).join(' ');\n    b.textContent = cur ? 'Labels: ' + cur + ' — change' : '+ Add a label'; b.setAttribute('aria-label', 'Label and legend of this chip');\n    b.style.cssText = 'margin:8px 0 0;min-height:44px !important;height:44px !important;box-sizing:border-box;padding:0 14px;border-radius:12px;border:1px dashed currentColor;background:none;color:inherit;font:inherit;font-size:13px;cursor:pointer;display:block;';\n    b.addEventListener('click', function(e){ e.stopPropagation(); e.preventDefault();\n      askForm(b, 'Label this chip', [{k: 'label', l: 'Labels (up to two, apart by a space: O ★ — blank for none)', val: CL.get(kind, id).join(' ')},\n        {k: 'legend', l: 'What each letter means (one per line: H = history)', type: 'area', val: legendText(CL.legend())}], 'Save', function(v){\n        var l = String(v.label || '').split(/\\s+/).map(function(x){ return x === '\\u2605' ? x : x.replace(/[^0-9A-Za-z]/g, '').slice(0, 2).toUpperCase(); }).filter(function(x, i, a){ return x && a.indexOf(x) === i; }).slice(0, 2).sort(function(x, y){ return (x.charCodeAt(0) === 9733 ? 0 : 1) - (y.charCodeAt(0) === 9733 ? 0 : 1); }).join(' '), L = legendParse(v.legend), ch = [];\n        if(l !== CL.get(kind, id).join(' ')) ch.push([kind + '|' + id + '|label', l]);\n        if(JSON.stringify(L) !== JSON.stringify(CL.legend())) ch.push(['cl|legend', L]);\n        if(ch.length){ changes(ch); b.textContent = l ? 'Labels: ' + l + ' — change' : '+ Add a label'; toast(l ? 'Labelled ' + l + '. ⌘Z puts it back.' : 'Label changed. ⌘Z puts it back.'); } });\n    });\n    hd.parentNode.insertBefore(b, hd.nextSibling);\n  }\n"
_A_FIELD = "    if((kind === 'c' || kind === 'env' || kind === 'theme') && p.length === 3 && /^(name|role)$/.test(p[2])){"
_A_CALL = "        setF(dc.querySelector('.detail-role'), kind + '|' + P.id + '|' + (kind === 'n' ? 'tag' : 'role'));\n      }"
_A_FN = "  var decT = null;\n"


def active(brief) -> bool:
    return bool(table(brief)) or bool(brief.chip_legend)


def patch_manual(js: str, brief) -> str:
    """manual_edit's script with the label field, button and legend editor in it (only when the page has labels or a legend)."""
    if not active(brief) or _A_FIELD not in js or _A_CALL not in js or _A_FN not in js:
        return js
    js = js.replace(_A_FIELD, FIELD_JS + _A_FIELD, 1)
    js = js.replace(_A_CALL, _A_CALL[:-len("      }")] + CALL_JS + "      }", 1)
    return js.replace(_A_FN, FN_JS + _A_FN, 1)
