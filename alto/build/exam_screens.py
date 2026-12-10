"""Exam Mode's prerequisite screen (Luke 2026-12-10: "that would be a prerequisite screening thing, not an element. we can have a
prerequisite screen for overlapping concepts before getting into elemental analysis").

A claim's `screens: [chip ids]` are stages that come BEFORE its elements: the same text box and tick-chips (or, with input="search",
the same options), headed "Screen · before the elements", with no element number, no Met / Not met and no part in the claim's
conclusion or progress bubble.

The changes are patches on exam_mode's script, applied ONLY when some claim has a screen, so a page without one builds byte-identical.
Each patch's text must occur exactly once (apply raises otherwise, and the tests run it)."""

# saved work is kept by stage number, and a screen goes in front of the elements: each claim remembers which stage each number was
# (c.sk) and is renumbered when that changes. Work saved before there were screens is read as elements, then the screen chips (a
# former last element turned into a screen), then the defenses.
_REKEY = r"""function skeys(d, old){ var a = d.sc || [], b = d.st; return (old ? b.concat(a) : a.concat(b)).map(function(s){ return s.e; }).concat(d.df.map(function(s){ return 'd:' + s.g; })); }
  function rekey(c){ var d = CL[c.c], now = skeys(d), was = c.sk || skeys(d, 1); c.sk = now; if(was.join('|') === now.join('|')) return;
    function to(i){ var j = now.indexOf(was[i]); return j < 0 ? null : j; }
    ['et', 'ck', 'mo', 'ml', 'en', 'nd'].forEach(function(f){ if(!c[f]) return; var o = {}; Object.keys(c[f]).forEach(function(i){ var j = to(+i); if(j != null) o[j] = c[f][i]; }); c[f] = o; });
    c.br = (c.br || []).filter(function(b){ return to(b.s) != null; }); c.br.forEach(function(b){ b.s = to(b.s); if(b.lk) b.lk = b.s + b.lk.slice(b.lk.indexOf('|')); });
    c.th = (c.th || []).filter(function(t){ return to(t.s) != null; }); c.th.forEach(function(t){ t.s = to(t.s); });
    if(c.at != null) c.at = to(c.at); }
  function nsc(c){ return ((CL[c.c] || {}).sc || []).length; }
  function pre(s){ return s.k === 'd' ? 'Defense: ' : s.k === 'p' ? 'Screen: ' : ''; }
  """

PATCHES = [
    # saved work
    ("function save(){ S.claims.forEach(links);", _REKEY + "function save(){ S.claims.forEach(function(c){ if(!c.sk && CL[c.c]) c.sk = skeys(CL[c.c]); }); S.claims.forEach(links);"),
    ("S.claims.forEach(migrate); S.claims.forEach(links);", "S.claims.forEach(migrate); S.claims.forEach(rekey); S.claims.forEach(links);"),
    # the stages, screens first
    ("return d.st.map(function(s){ return {k:'e', s:s}; })", "return (d.sc || []).map(function(s){ return {k:'p', s:s}; }).concat(d.st.map(function(s){ return {k:'e', s:s}; }))"),
    # its chips, rule line and search options read as an element's
    ("if(withEl){ if(st && st.k === 'e') add(", "if(withEl){ if(st && st.k !== 'd') add("),
    ("if(ws.length && S0.k === 'e'){", "if(ws.length && S0.k !== 'd'){"),
    ("if(s.k === 'e' && s.s.r) hit(", "if(s.k !== 'd' && s.s.r) hit("),
    ("var rule = s.k === 'e' ? s.s.r : ''", "var rule = s.k !== 'd' ? s.s.r : ''"),
    # never an element: no part in the conclusion or the progress bubble
    ("st.forEach(function(s, i){ var oc = outcome(c, i), o = oc.o, t = s.s.t;\n", "st.forEach(function(s, i){ if(s.k === 'p') return; var oc = outcome(c, i), o = oc.o, t = s.s.t;\n"),
    ("function prog(c){ var st = stages(c), n = 0; st.forEach(function(s, i){ if(decided(outcome(c, i))) n++; });",
     "function prog(c){ var n = 0, st = stages(c).filter(function(s, i){ if(s.k === 'p') return false; if(decided(outcome(c, i))) n++; return true; });"),
    ("function ocTxt(s, oc){ var d = s.k === 'd';\n", "function ocTxt(s, oc){ var d = s.k === 'd';\n    if(s.k === 'p') return oc.k === 'open' ? 'Open' : oc.o ? resTitle(oc.o) : 'Open';\n"),
    # names
    ("var where = label(c) + ', ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t;", "var where = label(c) + ', ' + pre(s) + s.s.t;"),
    ("var stg = (S0.k === 'd' ? 'Defense: ' : '') + S0.s.t;", "var stg = pre(S0) + S0.s.t;"),
    ("sub:d.st.map(function(s){ return s.t; }).join(' · ')", "sub:(d.sc || []).map(function(s){ return 'Screen: ' + s.t; }).concat(d.st.map(function(s){ return s.t; })).join(' · ')"),
    # the tally
    ("s.s.t + (ndOf(c, i) ? ' ✓'", "(s.k === 'p' ? 'Screen: ' : '') + s.s.t + (ndOf(c, i) ? ' ✓'"),
    ("t.type = 'button'; t.onclick = function(){ goStage(c, i); };\n", "t.type = 'button'; t.onclick = function(){ goStage(c, i); }; if(s.k === 'p') t.classList.add('scr');\n"),
    # text mode
    ("isD = s.k === 'd', ch = !isD ? reg('char')[s.s.e] : null;", "isD = s.k === 'd', isP = s.k === 'p', ch = !isD ? reg('char')[s.s.e] : null;"),
    ("if(!isD) sh.appendChild(el('span', 'ex-k', '· ' + (i === 0 ? 'element ' : '') + (i + 1) + ' of ' + d.st.length)); sec.appendChild(sh);",
     "if(isP){ sec.classList.add('ex-scr'); sh.appendChild(el('span', 'ex-k', '· before the elements')); sh.insertBefore(el('span', 'ex-sct', 'Screen'), sh.firstChild); }\n"
     "      else if(!isD) sh.appendChild(el('span', 'ex-k', '· ' + (i === nsc(c) ? 'element ' : '') + (i - nsc(c) + 1) + ' of ' + d.st.length)); sec.appendChild(sh);"),
    ("ec.appendChild(ecv); ec.appendChild(ef); sec.appendChild(ec); cols.appendChild(sec);", "ec.appendChild(ecv); ec.appendChild(ef); if(!isP) sec.appendChild(ec); cols.appendChild(sec);"),
    # search mode
    ("ch = s.k === 'e' ? reg('char')[s.s.e] : null;\n        if(ch && ch.color) sec.style", "ch = s.k !== 'd' ? reg('char')[s.s.e] : null;\n        if(s.k === 'p') sec.classList.add('ex-scr');\n        if(ch && ch.color) sec.style"),
    ("sh.appendChild(el('span', '', s.k === 'e' ? s.s.t : 'Defense: ' + s.s.t));",
     "sh.appendChild(el('span', '', s.k === 'd' ? 'Defense: ' + s.s.t : s.s.t)); if(s.k === 'p'){ sh.appendChild(el('span', 'ex-k', '· before the elements')); sh.insertBefore(el('span', 'ex-sct', 'Screen'), sh.firstChild); }"),
    ("if(s.k === 'e') sh.appendChild(el('span', 'ex-k', '· ' + (i === 0 ? 'element ' : '') + (i + 1) + ' of ' + d.st.length));",
     "if(s.k === 'e') sh.appendChild(el('span', 'ex-k', '· ' + (i === nsc(c) ? 'element ' : '') + (i - nsc(c) + 1) + ' of ' + d.st.length));"),
    # Copy outline / Print, text mode: "Screen: …" with no letter and no conclusion; the elements are lettered from A
    ("var L0 = String.fromCharCode(65 + i), ch = s.k === 'e' ? reg('char')[s.s.e] : null, oc = outcome(c, i), concl = ocTxt(s, oc),",
     "var isP = s.k === 'p', L0 = isP ? '' : String.fromCharCode(65 + i - nsc(c)), ch = s.k !== 'd' ? reg('char')[s.s.e] : null, oc = outcome(c, i), concl = isP ? '' : ocTxt(s, oc),"),
    ("L.push('   ' + L0 + '. ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t + ' \\u2014 ' + concl);",
     "L.push(isP ? '   Screen (before the elements): ' + s.s.t : '   ' + L0 + '. ' + pre(s) + s.s.t + ' \\u2014 ' + concl);"),
    ("""H.push('<section class="xel' + sideCls(sd) + (tx || qs.length || ndi ? '' : ' xna') + '" style="--ec:' + esc((ch && ch.color) || '#5a6478') + '"><h3><span class="xl0">' + L0 + '</span>' + (ch && ch.symbol ? ch.symbol : '')
        + esc((s.k === 'd' ? 'Defense: ' : '') + s.s.t) + '<span class="xres">' + esc(concl) + '</span></h3>');""",
     """H.push('<section class="xel' + sideCls(sd) + (isP ? ' xscr' : '') + (tx || qs.length || ndi ? '' : ' xna') + '" style="--ec:' + esc((ch && ch.color) || '#5a6478') + '"><h3><span class="xl0">' + (isP ? 'Screen' : L0) + '</span>' + (ch && ch.symbol ? ch.symbol : '')
        + esc(pre(s).replace('Screen: ', '') + s.s.t) + (isP ? '' : '<span class="xres">' + esc(concl) + '</span>') + '</h3>');"""),
    # Copy outline / Print, search mode
    ("var list = inStage(c, i).filter(function(b){ return b.picks.length; }), md = mainsDone(c, i), L0 = String.fromCharCode(65 + i);",
     "var list = inStage(c, i).filter(function(b){ return b.picks.length; }), md = mainsDone(c, i), isP = s.k === 'p', L0 = isP ? '' : String.fromCharCode(65 + i - nsc(c));"),
    ("ch = s.k === 'e' ? reg('char')[s.s.e] : null;\n        L.push('   ' + L0 + '. ' + (s.k === 'd' ? 'Defense: ' : '') + s.s.t + ' — ' + concl + more);",
     "ch = s.k !== 'd' ? reg('char')[s.s.e] : null;\n        L.push((isP ? '   Screen (before the elements): ' : '   ' + L0 + '. ' + pre(s)) + s.s.t + ' — ' + concl + more);"),
    ("""H.push('<section class="xel' + sideCls(sd) + (list.length || oc.k === 'nd' ? '' : ' xna') + '" style="--ec:' + esc((ch && ch.color) || '#5a6478') + '"><h3><span class="xl0">' + L0 + '</span>' + (ch && ch.symbol ? ch.symbol : '')
          + esc((s.k === 'd' ? 'Defense: ' : '') + s.s.t)""",
     """H.push('<section class="xel' + sideCls(sd) + (isP ? ' xscr' : '') + (list.length || oc.k === 'nd' ? '' : ' xna') + '" style="--ec:' + esc((ch && ch.color) || '#5a6478') + '"><h3><span class="xl0">' + (isP ? 'Screen' : L0) + '</span>' + (ch && ch.symbol ? ch.symbol : '')
          + esc((s.k === 'd' ? 'Defense: ' : '') + s.s.t)"""),
    ("""L.push('      Element conclusion: ' + ocTxt(s, oc)""", """L.push((s.k === 'p' ? '      Screen result: ' : '      Element conclusion: ') + ocTxt(s, oc)"""),
]

# quiet: a dashed edge and a small "Screen" tag, in the page's own colours
CSS = """
.ex-sct{font-size:10px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);border:1px dashed color-mix(in srgb,var(--text) 40%,transparent);border-radius:5px;padding:1px 5px;}
#alto-exam .ex-stage.ex-scr{border-left-style:dashed;}
#alto-exam .ex-stage.ex-scr>.ex-dot{border-radius:2px;transform:rotate(45deg);}
html.ex-full:not(.mobile) #alto-exam .ex-cols>.ex-stage.ex-scr{border-style:dashed;background:transparent;}
#alto-exam .ex-tally .scr{border-radius:5px;}
html.alto-retro .ex-sct{border-radius:0;}
#alto-exam-print .xel.xscr{border-left-style:dashed;}
#alto-exam-print .xel.xscr .xl0{font-size:.75em;text-transform:uppercase;letter-spacing:.08em;width:auto;padding:0 6px;}
"""


def apply(js: str, css: str) -> tuple[str, str]:
    for old, new in PATCHES:
        if js.count(old) != 1:
            raise RuntimeError(f"exam screens: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS
