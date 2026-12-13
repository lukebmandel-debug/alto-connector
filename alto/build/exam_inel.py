"""Exam Mode's checks inside an element (Luke 2026-12-12: "why did you not put them in the elemental analysis boxes?"): a claim's step may carry
`in: "<element chip id>"` instead of `at`. It then renders INSIDE that element's analysis box, below the element's gate / its parts and above its
Conclusion, as a sub-check: its title, its own split P / D chips (the step's `chips`), its own P will argue / D will respond boxes (with "No counter")
and its own Open / Met / Not met. Several steps may share an element, in list order.

A sub-check marked Not met makes its element read Not met until the reader answers the element's Conclusion themself (the same "automatic until
you answer" as a gate option or a balancing test); Met on a sub-check never marks the element Met. A step with `in` is not a gate of the claim:
it is left out of the page order, the tally and the conclusion bubble (it rolls up into its element). Saved per step as any step is (fs).
Copy outline / PDF print each sub-check under its element.

The page changes are patches on the gates' script, applied ONLY on a page where some step has `in`; any other page builds byte-identical.
Nothing here is legal content: every word comes from the caller."""

JS = r"""function inDefs(c, e){ return gFS(c).filter(function(f){ return f['in'] === e; }); }
  function inNot(c, e){ return inDefs(c, e).some(function(f){ return f.g && fsOc(c, f.i).k === 'n'; }) ? {k:'n', set:'a check inside it is not met'} : null; }
  // a Met the element's own gate answer put there (not the reader) gives way to a Not met check inside it
  function inAuto(c, i){ var s = stages(c)[i], x = s && s.k === 'e' && (c.sb || {})[s.s.e]; return x && x.au ? inNot(c, s.s.e) : null; }
  function inEl(c, s, sec){
    var defs = inDefs(c, s.s.e); if(!defs.length) return;
    var wrap = el('div', 'ex-ins'); wrap.setAttribute('data-ins', s.s.e);
    defs = defs.filter(function(f){ return !(f.it && typeof wOk === 'function' && f.it.some(function(y){ return y.w;}) && !f.it.some(function(y){ return wOk(c, y); })); });   // a checklist whose items all wait on an answer stays hidden
    if(!defs.length) return;
    wrap.appendChild(el('div', 'ex-lead', 'Checks inside ' + s.s.t));
    defs.forEach(function(f){
      if(f.it){ var ck = fsEl(c, f); ck.className = 'ex-in ex-inl'; wrap.appendChild(ck); return; }
      var oc = fsOc(c, f.i), row = el('div', 'ex-in ' + (decided(oc) ? 'done' : 'todo')), hd = el('div', 'ex-inh'), key = 'f:' + c.c + '/' + f.i;
      row.setAttribute('data-fs', f.i); hd.appendChild(el('span', 'ex-int', f.t)); row.appendChild(hd);
      if(f.h) row.appendChild(el('div', 'ex-hint', f.h));
      FSQ[key] = gQ(f.ch);
      row.appendChild(argBox({F: argFlds(function(){ return fsGet(c, f.i); }, function(){ return fsPut(c, f.i); }, {t:['t'], d:['dt'], f:['df'], p:[null, 'ck', key], q:[null, 'dk', key]}),
        ph: 'Your analysis of ' + f.t + '…', lab: 'Your analysis of ' + f.t, t: f.t, all: gQ(f.ch), own: c, hdr: hd}));
      var ec = el('div', 'ex-ec slim k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));
      var cw = el('span', 'ex-cw'); cw.setAttribute('role', 'group'); cw.setAttribute('aria-label', 'Conclusion on ' + f.t);
      [['', 'Open'], ['l', 'Met'], ['n', 'Not met']].forEach(function(q){ var on = (oc.k === 'open' ? '' : oc.k) === q[0];
        var b = el('button', 'ex-ln' + (on ? ' on' : ''), q[1]); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.setAttribute('data-fk', 'm' + q[0]);
        b.onclick = function(){ var o = fsPut(c, f.i); if(q[0]) o.mo = q[0]; else delete o.mo; fsRedraw(f.i, 'm' + q[0]); }; cw.appendChild(b); });
      ecv.appendChild(cw);
      var sn = setNote(c, f.i, oc); if(sn) ecv.appendChild(el('div', 'ex-setby', sn));
      ec.appendChild(ecv); row.appendChild(ec); wrap.appendChild(row); });
    sec.appendChild(wrap); }
  function inOut(c, s, L, H, esc){
    if(s.k !== 'e') return;
    inDefs(c, s.s.e).forEach(function(f){
      var x = fsGet(c, f.i);
      if(f.it){ var on = (x.on || []).filter(function(t){ return typeof wOkT !== 'function' || wOkT(c, f, t); }), oc2 = f.g ? fsOc(c, f.i) : null;
        if(!on.length && !(f.g && x.mo)) return;
        var c2 = !oc2 ? '' : oc2.k === 'l' ? ' \u2014 Met' : oc2.k === 'n' ? ' \u2014 Not met' : ' \u2014 Open';
        L.push('      - ' + f.t + c2); H.push('<div class="xnote"><b>' + esc(f.t) + '</b>' + esc(c2) + '</div>');
        on.forEach(function(t){ L.push('          [x] ' + t); H.push('<div class="xnote">\u2611 ' + esc(t) + '</div>'); var p2 = fsPlan(c, f, t, esc); if(p2){ p2.L.forEach(function(l){ L.push(l); }); H.push(p2.H); } });
        return; }
      var key = 'f:' + c.c + '/' + f.i, ck = (x.ck || {})[key] || [], dk = (x.dk || {})[key], tx = (x.t || '').trim();
      if(!x.mo && !tx && !ck.length && !(dk || []).length && !(x.dt || '').trim() && !x.df) return;
      var oc = fsOc(c, f.i), cl = oc.k === 'l' ? 'Met' : oc.k === 'n' ? 'Not met' : 'Open', ap = argPlan(c, tx, ck, x.dt, x.df, dk, '          ', esc);
      L.push('      - ' + f.t + ' — ' + cl); H.push('<div class="xnote"><b>' + esc(f.t) + '</b> — ' + esc(cl) + '</div>');
      if(ap){ ap.L.forEach(function(l){ L.push(l); }); H.push(ap.H); return; }
      if(tx){ L.push('          ' + tx.replace(/\s*\n\s*/g, '\n          ')); H.push('<div class="xnote">' + esc(tx).replace(/\n/g, '<br>') + '</div>'); }
      var cs = argNames(c, ck, 'p'); if(cs.length){ L.push('          Cases and Restatements: ' + cs.join('; ')); H.push('<div class="xnote"><i>Cases and Restatements: ' + esc(cs.join('; ')) + '</i></div>'); } });
  }
  function bubble(c){"""

PATCHES = [
    ("function bubble(c){", JS),
    ("if(TXT){ var m = (c.mo || {})[i]; if(!m){", "if(TXT){ var m = (c.mo || {})[i]; if(m){ var ia = inAuto(c, i); if(ia) return ia; } if(!m){"),
    ("b.onclick = function(){ c.mo = c.mo || {}; if(x[0]) c.mo[i] = x[0]; else delete c.mo[i]; save(); keepDraw(); }; cw.appendChild(b); });",
     "b.onclick = function(){ c.mo = c.mo || {}; if(x[0]) c.mo[i] = x[0]; else delete c.mo[i]; var gx = !isD && (c.sb || {})[s.s.e]; if(gx) delete gx.au; save(); keepDraw(); }; cw.appendChild(b); });"),
    ("var s = stages(c)[i]; return s && s.k === 'e' ? setOc(c, s.s.e) : null; }", "var s = stages(c)[i]; return s && s.k === 'e' ? setOc(c, s.s.e) || inNot(c, s.s.e) : null; }"),
    ("gFS(c).forEach(function(f){ if(!f.g) return; t++;", "gFS(c).forEach(function(f){ if(!f.g || f['in']) return; t++;"),
    ("return gFS(c).some(function(f){ return f.g; }) ? 'step'", "return gFS(c).some(function(f){ return f.g && !f['in']; }) ? 'step'"),
    ("var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));\n      if(!isD){",
     "if(!ndi && !isD) inEl(c, s, sec);\n      var ec = el('div', 'ex-ec k-' + oc.k), ecv = el('div', 'ex-ecv'); ecv.appendChild(el('span', 'ex-ecl', 'Conclusion'));\n      if(!isD){"),
    ("      H.push('</section>');\n    }\n    S.claims.forEach(function(c){", "      inOut(c, s, L, H, esc);\n      H.push('</section>');\n    }\n    S.claims.forEach(function(c){"),
]

CSS = """
.ex-ins{margin:12px 0 4px;}
.ex-in{border:1px solid var(--border);border-radius:10px;padding:8px 10px;margin:6px 0;}
.ex-in.done{border-color:color-mix(in srgb,var(--ecol,var(--text)) 45%,transparent);}
.ex-inh{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 8px;}
.ex-int{font-size:13.5px;font-weight:600;min-width:0;}
.ex-in .ex-ec{margin:6px 0 0;padding:0;border:0;}
.ex-in.ex-inl>.ex-dot{display:none;} .ex-in.ex-inl .ex-sh{font-size:13.5px;font-weight:600;display:flex;gap:8px;}
.ex-in.ex-inl .ex-ec{margin:6px 0 0;padding:0;border:0;}
html.alto-retro .ex-in{border-radius:0 !important;}
"""


def used(claim: dict) -> bool:
    return any(isinstance(s, dict) and s.get("in") for s in claim.get("steps") or [])


# exam_under.py (an underlying tort, applied first) turns the report's claim loop into unFlat()
_UNDER = ("S.claims.forEach(function(c){", "unFlat().forEach(function(c){")


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) == 0 and old.endswith(_UNDER[0]) and js.count(old.replace(*_UNDER)) == 1:
            old, new = old.replace(*_UNDER), new.replace(*_UNDER)
        if js.count(old) != 1:
            raise RuntimeError(f"exam in-element: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
