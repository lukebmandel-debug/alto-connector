"""Exam Mode's JURY QUESTION on a balance (recs P2, Luke 2026-12-14: "where a threshold is a toss-up, analyze what follows under each answer").

A balance (a claim's, a step's or a part's) may carry `jury: true`. It then has a "Jury question" button under its two sides: the reader calls the category a toss-up
(saved on the balance's own state as `bj`), nothing wins, both sides' follow-on checks show under "If <left label>" / "If <right label>" headings (a part's checklist items with a
`side`), and the part's conclusion line reads "Depends on <the balance>". Tapping a side leaves the call. Copy outline / PDF print "Jury question: depends on <balance>".

The code wraps functions after every other patch has run (so no patch anchor moves) and is added ONLY on a page where some balance carries `jury`; any other page builds
byte-identical. Nothing here is legal content: every word comes from the caller."""

JS = r"""  if(typeof balRes === 'function' && typeof balEl === 'function'){
    balRes = (function(r0){ return function(c){ var x = r0(c), B = bal(c); if(!x || !B || !B.j || !c.bj || x.no) return x; var y = {}; for(var k in x) y[k] = x[k];
      y.win = ''; y.over = ''; y.call = ''; y.overruled = false; y.jury = 1; return y; }; })(balRes);
    balEl = (function(e0){ return function(c){ var sec = e0(c), B = bal(c); if(!sec || !B || !B.j) return sec; var x = balRes(c);
      var sd = sec.querySelector('.ex-sides'); if(!sd || x.no) return sec;
      var jb = el('button', 'ex-jury' + (c.bj ? ' on' : ''), 'Jury question'); jb.type = 'button'; jb.setAttribute('data-bk', 'jury'); jb.setAttribute('aria-pressed', c.bj ? 'true' : 'false');
      jb.title = 'A toss-up: analyze it both ways and conclude each way';
      jb.onclick = function(){ if(c.bj) delete c.bj; else c.bj = 1; balSet('jury'); };
      [].forEach.call(sd.querySelectorAll('.ex-sideb'), function(b){ b.addEventListener('click', function(){ if(c.bj) delete c.bj; }, true); });
      var jw = el('div', 'ex-juryw'); jw.appendChild(jb); if(c.bj) jw.appendChild(el('span', 'ex-juryx', 'Jury question: depends on ' + B.t + '. Analyze it both ways (' + B.l.n + ' / ' + B.r.n + ').'));
      sd.parentNode.insertBefore(jw, sd.nextSibling); return sec; }; })(balEl);
    if(typeof balOut === 'function') balOut = (function(o0){ return function(c, L, H, esc){ o0(c, L, H, esc); var B = bal(c); if(B && B.j && c.bj && !balRes(c).no){
      L.push('      Jury question: depends on ' + B.t + ' (' + B.l.n + ' / ' + B.r.n + ')'); H.push('<div class="xnote"><b>Jury question</b> depends on ' + esc(B.t) + ' (' + esc(B.l.n) + ' / ' + esc(B.r.n) + ')</div>'); } }; })(balOut);
    if(typeof sbCk === 'function' && typeof sbView === 'function') sbCk = (function(k0){ return function(c, e, sb){ var w = k0(c, e, sb); if(!sb.bl || !sb.bl.j || !balRes(sbView(c, e, sb)).jury) return w;
      var ul = w.querySelector('.ex-pcl'); if(!ul) return w; var lis = [].slice.call(ul.children), grp = {l:[], r:[], n:[]};
      lis.forEach(function(li){ var t = li.querySelector('.ex-pcs'), sd = t ? t.getAttribute('data-side') : ''; if(t) t.remove(); (grp[sd] || grp.n).push(li); });
      ul.textContent = ''; grp.n.forEach(function(li){ ul.appendChild(li); });
      [['l', sb.bl.l.n], ['r', sb.bl.r.n]].forEach(function(q){ if(!grp[q[0]].length) return; var h = el('li', 'ex-ifh', 'If ' + q[1]); ul.appendChild(h); grp[q[0]].forEach(function(li){ ul.appendChild(li); }); }); return w; }; })(sbCk);
    if(typeof sbEl === 'function' && typeof sbView === 'function') sbEl = (function(s0){ return function(c, i, s, sec){ var r = s0.apply(null, arguments);
      (s.sub || []).forEach(function(sb){ if(!sb.bl || !sb.bl.j || !balRes(sbView(c, s.e, sb)).jury) return; var row = sec.querySelector('[data-sub="' + sb.i + '"]'), ev = row && row.querySelector('.ex-ecv');
        if(ev && !ev.querySelector('.ex-dep')) ev.appendChild(el('div', 'ex-setby ex-dep', 'Depends on ' + sb.bl.t)); }); return r; }; })(sbEl);
  }
  """

CSS = """
.ex-juryw{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:6px 0;} .ex-jury{font-size:12px !important;font-weight:600;line-height:1;padding:6px 12px;border-radius:999px;border:1px solid var(--border);background:transparent;color:var(--text);cursor:pointer;} .ex-jury.on{background:#d97706;border-color:#d97706;color:#fff;}
.ex-juryx{font-size:12.5px;color:var(--muted);} .ex-ifh{list-style:none;margin:8px 0 2px -18px;font-size:11px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);}
"""

MARK = "  window._altoExam = {enter:"


def _has(o) -> bool:
    if isinstance(o, dict):
        return (o.get("j") == 1 and "f" in o) or any(_has(v) for v in o.values())
    if isinstance(o, list):
        return any(_has(v) for v in o)
    return False


def used(t: dict) -> bool:
    return _has(t)


def apply(js: str, css: str) -> tuple[str, str]:
    if js.count(MARK) != 1:
        raise RuntimeError("exam jury: anchor found %d times" % js.count(MARK))
    return js.replace(MARK, JS + MARK), css + CSS
