"""Exam Mode's balancing test (Luke 2026-12-10: "elemental analysis taking place first …, then below it having the balancing test and
go through each factor, clicking which side it leans, with each claim being dimmed on either side, and the majority ends up lighting up
the winner").

A claim's `balance` is a stage for any spectrum between two outcomes, worked BELOW its elements:
    {title?, left: {label, card?, says?}, right: {label, card?, says?}, factors: [text | {text, left?, right?, mid?, chips?: [chip ids]}],
     override?: {label, side: "left"|"right"}, skip?: false (no "Not at issue": every factor must be weighed), guide?: {side: "left"|"right", min, below?, decide?}}
Each factor leans left, neutral or right and takes a note. A factor given as an object has its own short answers on its buttons (Luke
2026-12-10: the two claims' names as every factor's answers "don't make sense"), each leaning side's claim named small under it; its
middle answer is `mid`, "Mixed" if not given. The side more factors lean to is lit, as a guide; the reader can tap a side to
overrule it. Ticking the override gives its side the result whatever the factors say. Factors are never elements. The optional `guide` (Luke 2026-12-11, Restatement §520 cmt. f: "one factor alone is insufficient, but not all are
required") replaces the head count: fewer than `min` factors on `side` -> the guide leans to the other side and shows `below`; `min` or more ->
no automatic winner, `decide` is shown and the reader taps a side (a tapped side always wins; a gate a test sets is never marked from a count
alone). A live "n of N factors lean X" line is shown. Without `guide` nothing changes. While any element is Not met the balance has no winner (Luke 2026-12-10: "is it not possible that every
factor leans towards trespass to chattels, and still there is no liability?"): the page says No liability, and the leans, the call and
the override are kept for when the element is changed back. Every word shown comes
from the caller (the user's own cards); nothing here is legal content.

The claim's other cards (`also`, and the two sides' cards) join its title, its elements' options and its branch outline (the table's "al").

The script changes are patches on exam_mode's script, applied ONLY when some claim has a balance or a second card, so any other page
builds byte-identical. Each patch's text must occur exactly once, with or without exam_screens' patches (apply raises otherwise)."""

MAX_FACTORS = 20
SIDES = ("left", "right")


def check(claim: dict) -> None:
    """Shape of a claim's `title`, `also` and `balance`."""
    from .brief import BriefError
    where = f"exam.claims {claim.get('card')}"

    def text(v, what, limit, required=True):
        if v is None and not required:
            return
        if not isinstance(v, str) or (required and not v.strip()) or len(v) > limit:
            raise BriefError(f"{where}: {what} is text of at most {limit} characters")

    text(claim.get("title"), "title", 120, False)
    also = claim.get("also")
    if also is not None and not (isinstance(also, list) and all(isinstance(x, str) for x in also) and len(also) <= 5):
        raise BriefError(f"{where}: also is a list of at most 5 card ids")
    b = claim.get("balance")
    if b is None:
        return
    shape = "{title?, left: {label, card?, says?}, right: {label, card?, says?}, factors: [text | {text, left?, right?, mid?, chips?}], override?: {label, side: 'left'|'right'}}"
    if not isinstance(b, dict) or set(b) - {"title", "left", "right", "factors", "override", "guide", "skip", "rival", "jury"}:
        raise BriefError(f"{where}: balance is {shape}")
    text(b.get("title"), "balance.title", 120, False)
    for k in SIDES:
        s = b.get(k)
        if not isinstance(s, dict) or set(s) - {"label", "card", "says"}:
            raise BriefError(f"{where}: balance is {shape}")
        text(s.get("label"), f"balance.{k}.label", 80)
        text(s.get("card"), f"balance.{k}.card", 200, False)
        text(s.get("says"), f"balance.{k}.says", 400, False)
    f = b.get("factors")
    if not isinstance(f, list) or not 1 <= len(f) <= MAX_FACTORS:
        raise BriefError(f"{where}: balance.factors is a list of 1-{MAX_FACTORS} texts")
    for x in f:
        if isinstance(x, dict):
            if set(x) - {"text", "left", "right", "mid", "chips"} or (("left" in x) != ("right" in x)) or ("mid" in x and "left" not in x):
                raise BriefError(f"{where}: a balance factor is text or {{text, left?, right?, mid?, chips?}} (left and right come together)")
            text(x.get("text"), "each balance factor", 400)
            for k in SIDES:
                text(x.get(k), f"a factor's {k} answer", 80, "left" in x)
            text(x.get("mid"), "a factor's mid answer", 80, False)
            ch = x.get("chips")
            if ch is not None and not (isinstance(ch, list) and ch and len(ch) <= 30 and all(isinstance(i, str) and i for i in ch) and len(set(ch)) == len(ch)):
                raise BriefError(f"{where}: a factor's chips is a list of 1-30 different chip ids")
        else:
            text(x, "each balance factor", 400)
    if len({_factor(x) for x in f}) != len(f):
        raise BriefError(f"{where}: balance.factors repeats a factor")
    if "rival" in b and not isinstance(b["rival"], bool):
        raise BriefError(f"{where}: balance.rival is true or left out (the winning side asks \"Not <other side>, because\")")
    if "jury" in b and not isinstance(b["jury"], bool):
        raise BriefError(f"{where}: balance.jury is true or left out (adds a \"Jury question\" call that shows both sides)")
    if "skip" in b and not isinstance(b["skip"], bool):
        raise BriefError(f"{where}: balance.skip is true or false (false: every factor must be weighed, no 'Not at issue')")
    g = b.get("guide")
    if g is not None:
        gs = "balance.guide is {side: 'left'|'right', min: 1-number of factors, below?: text, decide?: text}"
        if not isinstance(g, dict) or set(g) - {"side", "min", "below", "decide"} or g.get("side") not in SIDES:
            raise BriefError(f"{where}: {gs}")
        if not isinstance(g.get("min"), int) or isinstance(g.get("min"), bool) or not 1 <= g["min"] <= len(f):
            raise BriefError(f"{where}: {gs}")
        text(g.get("below"), "balance.guide.below", 200, False)
        text(g.get("decide"), "balance.guide.decide", 200, False)
    o = b.get("override")
    if o is not None:
        if not isinstance(o, dict) or set(o) - {"label", "side"} or o.get("side") not in SIDES:
            raise BriefError(f"{where}: balance.override is {{label, side: 'left'|'right'}}")
        text(o.get("label"), "balance.override.label", 400)


def _factor(x) -> str:
    return (x["text"] if isinstance(x, dict) else x).strip()


def factor_chip_ids(claim: dict) -> list:
    """Every chip id a claim's balancing tests name under their factors (a claim's balance, balances, and a part's balance)."""
    from .exam_subs import balances as part_balances
    bs = [claim.get("balance")] + list(claim.get("balances") or []) + [b for _e, _c, b in part_balances(claim)]
    out = [i for b in bs if isinstance(b, dict) for x in b.get("factors") or [] if isinstance(x, dict) for i in x.get("chips") or []]
    return list(dict.fromkeys(i for i in out if isinstance(i, str)))


def check_factor_chips(exam, known) -> None:
    """Brief time: every factor chip is a chip of the page (an entity or a theme value), like a step's chips."""
    from .brief import BriefError
    for c in (exam or {}).get("claims") or []:
        bad = [i for i in factor_chip_ids(c) if i not in known]
        if bad:
            raise BriefError(f"exam.claims {c.get('card')}: unknown chip ids {bad[:10]} on balance factors")


def card_ids(claim: dict) -> list:
    """Every card a claim names besides its own: `also`, then each balance's two sides'."""
    from .exam_subs import balances as part_balances
    bs = [claim.get("balance") or {}] + list(claim.get("balances") or []) + [b for _e, _c, b in part_balances(claim)]
    ids = list(claim.get("also") or []) + [(b.get(k) or {}).get("card") for b in bs for k in SIDES]
    return [x for x in dict.fromkeys(ids) if x and x != claim.get("card")]


def data(b: dict, by: dict) -> dict:
    """The balance as the page's table carries it."""
    def side(s):
        return {"n": s["label"].strip(), **({"c": s["card"]} if s.get("card") in by else {}), **({"s": s["says"].strip()} if (s.get("says") or "").strip() else {})}
    o, g = b.get("override"), b.get("guide")
    # "a": the factors with their own answers, {factor: [left, right, middle]}; absent when every factor is plain text
    own = {_factor(x): [x["left"].strip(), x["right"].strip(), (x.get("mid") or "").strip() or "Mixed"] for x in b["factors"] if isinstance(x, dict) and x.get("left")}
    chips = {_factor(x): list(x["chips"]) for x in b["factors"] if isinstance(x, dict) and x.get("chips")}
    return {"t": (b.get("title") or "").strip() or "Balancing test", "l": side(b["left"]), "r": side(b["right"]),
            "f": [_factor(x) for x in b["factors"]], **({"a": own} if own else {}), **({"q": chips} if chips else {}), **({"ns": 1} if b.get("skip") is False else {}), **({"rv": 1} if b.get("rival") else {}), **({"j": 1} if b.get("jury") else {}), **({"o": {"t": o["label"].strip(), "s": o["side"][0]}} if o else {}),
            **({"gu": {"s": g["side"][0], "m": g["min"], **{k[0]: g[k].strip() for k in ("below", "decide") if (g.get(k) or "").strip()}}} if g else {})}


# Saved with the claim: bf {factor text: 'l'|'m'|'r'}, bn {factor text: note}, bo (override ticked), bc ('l'|'r', the reader's own call).
# Kept by the factor's text, so reordering or adding factors keeps the work.
_JS = r"""var balOpen = {};
  function bal(c){ return (CL[c.c] || {}).bl || null; }
  function balRes(c){
    var B = bal(c), l = 0, r = 0, m = 0, na = 0; if(!B) return {};
    B.f.forEach(function(f){ var v = (c.bf || {})[f]; if(v === 'l') l++; else if(v === 'r') r++; else if(v === 'm') m++; else if(v === 'x' && !B.ns) na++; });
    var lead = l > r ? 'l' : r > l ? 'r' : '', over = B.o && c.bo ? B.o.s : '', call = c.bc || '';
    var no = stages(c).filter(function(s, i){ return s.k === 'e' && outcome(c, i).k === 'n'; }).map(function(s){ return s.s.t; });
    if(no.length) return {l:l, r:r, m:m, na:na, left:B.f.length - l - r - m - na, lead:lead, over:'', call:'', win:'', overruled:false, no:'No liability: ' + no.join(', ') + ' not met \u2014 the balance only sorts a claim whose elements are met'};
    return {l:l, r:r, m:m, na:na, left:B.f.length - l - r - m - na, lead:lead, over:over, call:call, win:over || call || lead, overruled:!over && !!call && !!lead && call !== lead};
  }
  function balName(B, k){ return k === 'l' ? B.l.n : B.r.n; }
  // "Factors lean: Conversion 4–1–1": the leader's count, the other side's, then neutral
  function balLean(c){ var B = bal(c), x = balRes(c);
    if(!x.l && !x.r && !x.m) return 'Factors lean: none weighed yet' + (x.na ? ' (' + x.na + ' not at issue)' : '');
    var t = x.lead ? balName(B, x.lead) + ' ' + Math.max(x.l, x.r) + '–' + Math.min(x.l, x.r) + '–' + x.m : 'neither side (' + x.l + '–' + x.r + '–' + x.m + ')';
    return 'Factors lean: ' + t + (x.left ? ' (' + x.left + ' not weighed' + (x.na ? ', ' + x.na + ' not at issue' : '') + ')' : x.na ? ' (' + x.na + ' not at issue)' : ''); }
  function balLine(c){ var B = bal(c), x = balRes(c);
    if(x.no) return x.no;
    if(x.over) return 'Override applies: ' + balName(B, x.over) + ' (' + B.o.t + ')';
    return balLean(c) + (x.call ? '; your call: ' + balName(B, x.call) + (x.overruled ? ' (overrules the factors)' : '') : ''); }
  function balGo(){ var s = body.querySelector('.ex-bal'); if(s) body.scrollTop += s.getBoundingClientRect().top - body.getBoundingClientRect().top - 12; }
  // redraw in place, the keyboard staying on the control that was used
  function balSet(key){ save(); keepDraw(); var t = body.querySelector('.ex-bal [data-bk="' + key + '"]'); if(t) try{ t.focus({preventScroll:true}); }catch(e){} }
  function balEl(c){
    var B = bal(c); if(!B) return null; var x = balRes(c);
    var sec = el('section', 'ex-bal' + (x.win ? ' won' : '') + (x.over ? ' over' : '') + (x.no ? ' noliab' : '')); sec.setAttribute('aria-label', B.t);
    var hd = el('div', 'ex-balh'); hd.appendChild(el('b', '', B.t));
    var res = el('span', 'ex-balr', x.no ? '' : x.over ? 'Override applies' : x.overruled ? 'Your call overrules the factors' : x.call ? 'Your call' : x.lead ? 'The factors lead; tap a side to overrule' : x.l || x.r ? 'Tied: tap a side to call it' : 'Weigh each factor below');
    res.setAttribute('aria-live', 'polite'); hd.appendChild(res); sec.appendChild(hd);
    if(x.no){ var nl = el('div', 'ex-balno', x.no); nl.setAttribute('role', 'status'); sec.appendChild(nl); }
    var two = el('div', 'ex-sides');
    ['l', 'r'].forEach(function(k){
      var s = B[k], on = x.win === k, p = el('div', 'ex-side ex-side-' + k + (on ? ' win' : x.win || x.no ? ' lose' : '')), b = el('button', 'ex-sideb');
      b.type = 'button'; b.setAttribute('data-bk', 'side-' + k); b.setAttribute('aria-pressed', x.call === k && !x.over ? 'true' : 'false'); b.disabled = !!(x.over || x.no);
      b.appendChild(el('span', 'ex-siden', s.n)); if(s.s) b.appendChild(el('span', 'ex-sides-x', s.s));
      var ft = el('span', 'ex-sidef'); ft.appendChild(el('span', 'ex-sidec', String(k === 'l' ? x.l : x.r))); ft.appendChild(el('span', '', (k === 'l' ? x.l : x.r) === 1 ? 'factor' : 'factors'));
      if(on) ft.appendChild(el('span', 'ex-sidew', x.over ? 'Wins by override' : x.overruled ? 'Your call' : x.call ? 'Your call' : 'Leading'));
      else if(x.overruled && x.lead === k) ft.appendChild(el('span', 'ex-sideo', 'Overruled'));
      b.appendChild(ft);
      b.onclick = function(){ if(c.bc === k) delete c.bc; else c.bc = k; balSet('side-' + k); };
      p.appendChild(b);
      if(s.c && card(s.c)){ var go = el('button', 'ex-sidego', 'Open card'); go.type = 'button'; go.setAttribute('aria-label', 'Open the card ' + card(s.c).title);
        go.onclick = function(){ if(mobile() || full()){ keepY = body.scrollTop; keepF = null; de.classList.add('alto-exam-min'); de.classList.remove('alto-exam-open'); } try{ window.showDetail('node', s.c); }catch(e){} }; p.appendChild(go); }
      two.appendChild(p);
    });
    sec.appendChild(two);
    if(B.rv && x.win){ var rvk = x.win === 'l' ? 'r' : 'l'; sec.appendChild(nbEl(balName(B, rvk), ((c.bv || {})[x.win] || ''), function(t){ c.bv = c.bv || {}; if(t.trim()) c.bv[x.win] = t; else delete c.bv[x.win]; if(!Object.keys(c.bv).length) delete c.bv; save(); }, 'Not ' + balName(B, rvk) + ', because')); }
    // the beam: one block per factor, filling in from the side it leans to
    var beam = el('div', 'ex-beam'); beam.setAttribute('role', 'img'); beam.setAttribute('aria-label', B.l.n + ' ' + x.l + ', neutral ' + x.m + ', ' + B.r.n + ' ' + x.r);
    [['l', x.l], ['m', x.m], ['o', x.left], ['r', x.r]].forEach(function(q){ for(var j = 0; j < q[1]; j++) beam.appendChild(el('i', q[0])); });
    sec.appendChild(beam);
    if(B.o){ var ov = el('label', 'ex-balo' + (x.over ? ' on' : '')), ck = el('input'); ck.type = 'checkbox'; ck.checked = !!c.bo; ck.disabled = !!x.no; ck.setAttribute('data-bk', 'over');
      ck.onchange = function(){ if(ck.checked) c.bo = 1; else delete c.bo; balSet('over'); };
      ov.appendChild(ck); var ot = el('span', '', B.o.t); ot.appendChild(el('small', '', balName(B, B.o.s) + ', whatever the factors say')); ov.appendChild(ot); sec.appendChild(ov); }
    var list = el('ol', 'ex-facs');
    B.f.forEach(function(f, i){
      var v = (c.bf || {})[f] || ''; if(v === 'x' && B.ns) v = ''; var li = el('li', 'ex-fac' + (v ? ' v-' + v : '') + (v === 'x' ? ' na' : '')), name = el('div', 'ex-facn', f), seg = el('div', 'ex-seg');
      seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Which way it leans: ' + f);
      [['l', B.l.n], ['m', 'Neutral'], ['r', B.r.n]].forEach(function(q){
        var b = el('button', 'ex-segb s-' + q[0] + (v === q[0] ? ' on' : ''), q[1]); b.type = 'button'; b.disabled = !!x.over; b.setAttribute('data-bk', i + '-' + q[0]); b.setAttribute('aria-pressed', v === q[0] ? 'true' : 'false');
        b.onclick = function(){ c.bf = c.bf || {}; if(c.bf[f] === q[0]) delete c.bf[f]; else c.bf[f] = q[0]; balSet(i + '-' + q[0]); }; seg.appendChild(b); });
      // a quieter fourth choice: the factor is not in play (an intervening act cuts it off), so it counts for neither side and is never "not weighed"
      var nb = el('button', 'ex-segb ex-na' + (v === 'x' ? ' on' : ''), 'Not at issue'); nb.type = 'button'; nb.disabled = !!x.over; nb.setAttribute('data-bk', i + '-x'); nb.setAttribute('aria-pressed', v === 'x' ? 'true' : 'false');
      nb.onclick = function(){ c.bf = c.bf || {}; if(c.bf[f] === 'x') delete c.bf[f]; else c.bf[f] = 'x'; balSet(i + '-x'); };
      var sw = el('div', 'ex-segw'); if(v !== 'x') sw.appendChild(seg); if(!B.ns) sw.appendChild(nb);
      li.appendChild(name); li.appendChild(sw);
      if(v !== 'x') li.appendChild(txBox('ex-facx', '✎ why', (c.bn || {})[f], 'Note on ' + f, function(t){ c.bn = c.bn || {}; if(t) c.bn[f] = t; else delete c.bn[f]; }));
      list.appendChild(li);
      if(v === 'x') return;
      // each side's own argument on the factor (P argues / D argues); the lean above stays the reader's objective call
      var sk = (c.c || '') + '|' + B.t + '|' + f, hp = ((c.bp || {})[f] || '').trim(), hdd = ((c.bd || {})[f] || '').trim();
      var tg = el('button', 'ex-fst' + (hp || hdd ? ' has' : '') + (balOpen[sk] ? ' open' : '')), mp = el('b', 'ex-fsm p' + (hp ? ' on' : ''), 'P'), md = el('b', 'ex-fsm d' + (hdd ? ' on' : ''), 'D');
      tg.type = 'button'; tg.setAttribute('data-bk', i + '-s'); tg.setAttribute('aria-expanded', balOpen[sk] ? 'true' : 'false');
      tg.setAttribute('aria-label', 'What each side argues on ' + f + (hp || hdd ? ' (' + (hp ? 'P argues' : '') + (hp && hdd ? ', ' : '') + (hdd ? 'D argues' : '') + ')' : ''));
      tg.appendChild(el('span', 'ex-fsl', 'Sides')); tg.appendChild(mp); tg.appendChild(md);
      tg.onclick = function(){ if(balOpen[sk]) delete balOpen[sk]; else balOpen[sk] = 1; balSet(i + '-s'); };
      li.appendChild(tg);
      if(balOpen[sk]){
        var pn = el('div', 'ex-fsp');
        [['p', 'bp', 'P argues', mp], ['d', 'bd', 'D argues', md]].forEach(function(q){
          var col = el('div', 'ex-fsc ' + q[0]); col.appendChild(el('div', 'ex-fsw ' + q[0], q[2]));
          col.appendChild(txBox('ex-fsx', q[2] + '\u2026', (c[q[1]] || {})[f], q[2] + ' on ' + f, function(t){ c[q[1]] = c[q[1]] || {}; if(t.trim()) c[q[1]][f] = t; else delete c[q[1]][f];
            q[3].classList.toggle('on', !!t.trim()); tg.classList.toggle('has', !!((c.bp || {})[f] || '').trim() || !!((c.bd || {})[f] || '').trim()); }));
          pn.appendChild(col); });
        li.appendChild(pn); }
    });
    sec.appendChild(list);
    return sec;
  }
  // Copy outline / Print: after the elements
  function balOut(c, L, H, esc){
    var B = bal(c); if(!B) return; var x = balRes(c), rows = '';
    L.push('   ' + B.t + ': ' + B.l.n + ' vs. ' + B.r.n);
    if(x.over) L.push('      Override: ' + B.o.t);
    B.f.forEach(function(f){ var v = (c.bf || {})[f], n = ((c.bn || {})[f] || '').trim(), pa = ((c.bp || {})[f] || '').trim(), da = ((c.bd || {})[f] || '').trim(); if(v === 'x' && B.ns) v = ''; if(v === 'x') n = pa = da = ''; if(!v && !n && !pa && !da) return;
      var side = v === 'x' ? 'not at issue' : v === 'm' ? 'neutral' : v ? balName(B, v) : 'not weighed', fl = function(t){ return t.replace(/\s*\n\s*/g, ' '); };
      if(pa || da){
        L.push('      - ' + f); if(pa) L.push('        P argues: ' + fl(pa)); if(da) L.push('        D argues: ' + fl(da)); L.push('        ' + side + (n ? ' — ' + fl(n) : ''));
        rows += '<li><span class="xbf">' + esc(f) + '</span>' + (pa ? '<div class="xnote xsd"><b>P argues:</b> ' + esc(pa).replace(/\n/g, '<br>') + '</div>' : '') + (da ? '<div class="xnote xsd"><b>D argues:</b> ' + esc(da).replace(/\n/g, '<br>') + '</div>' : '')
          + '<div><span class="xbv">' + esc(side) + '</span></div>' + (n ? '<div class="xnote">' + esc(n).replace(/\n/g, '<br>') + '</div>' : '') + '</li>'; return; }
      L.push('      - ' + f + ': ' + side + (n ? ' — ' + fl(n) : ''));
      rows += '<li><span class="xbf">' + esc(f) + '</span><span class="xbv">' + esc(side) + '</span>' + (n ? '<div class="xnote">' + esc(n).replace(/\n/g, '<br>') + '</div>' : '') + '</li>'; });
    L.push('      ' + balLine(c));
    if(B.rv && x.win){ var rt = (((c.bv || {})[x.win]) || '').trim(), rn = balName(B, x.win === 'l' ? 'r' : 'l'); if(rt){ L.push('      Not ' + rn + ', because ' + rt.replace(/\s*\n\s*/g, ' ')); H.push('<div class="xnote"><b>Not ' + esc(rn) + ', because</b> ' + esc(rt) + '</div>'); } }
    L.push('      Result: ' + (x.no ? 'No liability' : x.win ? balName(B, x.win) + (B[x.win].s ? ' — ' + B[x.win].s : '') : 'open'));
    H.push('<section class="xel xbal"><h3>' + esc(B.t) + '<span class="xres">' + esc(x.no ? 'No liability' : x.win ? balName(B, x.win) : 'Open') + '</span></h3><div class="xbs">'
      + ['l', 'r'].map(function(k){ return '<div class="xbsd' + (x.win === k ? ' win' : x.win || x.no ? ' lose' : '') + '"><b>' + esc(B[k].n) + '</b>' + (B[k].s ? '<span>' + esc(B[k].s) + '</span>' : '') + '</div>'; }).join('')
      + '</div>' + (x.over ? '<div class="xnote">Override: ' + esc(B.o.t) + '</div>' : '') + (rows ? '<ul class="xbl">' + rows + '</ul>' : '') + '<div class="xec"><b>Balance</b> ' + esc(balLine(c)) + '</div></section>');
  }
  """

PATCHES = [
    ("function bubble(c){", _JS + "function bubble(c){"),
    # under the elements, above the claim's conclusion
    ("var cc = el('div', 'ex-concl'), cv = el('div', 'ex-cv');", "var bs = balEl(c); if(bs) body.appendChild(bs);\n      var cc = el('div', 'ex-concl'), cv = el('div', 'ex-cv');"),
    ("cv.appendChild(document.createTextNode(verdict(c)));",
     "cv.appendChild(document.createTextNode(verdict(c))); if(bal(c)) cv.appendChild(el('div', 'ex-balv', bal(c).t + ': ' + (balRes(c).no ? '' : (balRes(c).win ? balName(bal(c), balRes(c).win) : 'open') + '. ') + balLine(c)));"),
    # the conclusion's element list: the balance's result is its last row
    ("function topRows(c){ return stages(c)", "function topRows(c){ var r = topRows0(c); if(bal(c)){ var x = balRes(c); r.push({t:bal(c).t, k:x.win ? 'l' : x.no ? 'n' : 'open', x:x.no ? 'No liability' : x.win ? balName(bal(c), x.win) : 'Open', go:balGo}); } return r; }\n  function topRows0(c){ return stages(c)"),
    # the tally's last pill, and the claim's progress bubble (the result counts once; the factors never do)
    ("ty.appendChild(t); });\n      body.appendChild(ty);",
     "ty.appendChild(t); });\n      if(bal(c)){ var bx = balRes(c), bw = bx.win, tb = el('button', 'bal ' + (bw || bx.no ? 'dec' : 'todo'), bal(c).t + (bx.no ? ': No liability' : bw ? ': ' + balName(bal(c), bw) : '')); tb.type = 'button'; tb.onclick = balGo; ty.appendChild(tb); }\n      body.appendChild(ty);"),
    ("return {n:n, t:st.length, ok:st.length > 0 && n === st.length}; }",
     "var t = st.length; if(bal(c)){ t++; var bp = balRes(c); if(bp.win || bp.no) n++; } return {n:n, t:t, ok:t > 0 && n === t}; }"),
    ("b.title = t; b.setAttribute('role', 'img')", "if(bal(c) && balRes(c).no) t += '. ' + balRes(c).no;\n    b.title = t; b.setAttribute('role', 'img')"),
    # Copy outline / Print
    ("var v = verdict(c);", "balOut(c, L, H, esc); var v = verdict(c);"),
    # the claim's other cards: their cases under its elements (the branch outline reads them itself)
    ("})(st.k === 'd' ? s.g : c.c, 0);\n    return q;",
     "})(st.k === 'd' ? s.g : c.c, 0);\n    if(st.k !== 'd') ((CL[c.c] || {}).al || []).forEach(function(a){ (function dn(id, g){ (T.k[id] || []).forEach(function(j){ var k = card(j); if(k && (k.chars || []).indexOf(s.e) >= 0) cardChips(k).forEach(add); if(g < 40) dn(j, g + 1); }); })(a, 0); });\n    return q;"),
]

# The one lively thing is the result: two panels start quiet, the winner fills with the claim's own colour and the other fades back.
CSS = """
.ex-bal{--bc:var(--exc,var(--text));container-type:inline-size;margin:4px 0 12px 22px;padding:12px;border:1px solid var(--border);border-radius:14px;background:color-mix(in srgb,var(--surface,#fff) 85%,transparent);}
html.ex-full:not(.mobile) .ex-bal{margin-left:0;padding:16px 18px 18px;}
.ex-balh{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:2px 12px;margin:0 0 10px;}
.ex-balh b{font-size:15px;} .ex-balr{font-size:12px;color:var(--muted);}
.ex-sides{display:grid;grid-template-columns:1fr 1fr;gap:10px;}
.ex-side{position:relative;display:flex;flex-direction:column;border:1.5px solid var(--border);border-radius:12px;transition:opacity .2s,border-color .2s,background-color .2s,box-shadow .2s;}
.ex-side.win{border-color:var(--bc);background:color-mix(in srgb,var(--bc) 13%,transparent);box-shadow:0 0 0 1.5px var(--bc),0 6px 22px color-mix(in srgb,var(--bc) 28%,transparent);}
.ex-side.lose{opacity:.42;}
#alto-exam .ex-sideb{flex:1;display:flex;flex-direction:column;align-items:flex-start;gap:5px;width:100%;padding:11px 12px 10px;border:0;border-radius:11px;background:transparent;color:var(--text);font:inherit;text-align:left;cursor:pointer;}
#alto-exam .ex-sideb:disabled{cursor:default;}
#alto-exam .ex-side-r .ex-sideb{align-items:flex-end;text-align:right;}
.ex-siden{font-size:16px;font-weight:700;line-height:1.2;}
.ex-sides-x{font-size:12.5px;line-height:1.35;color:var(--muted);} .ex-side.win .ex-sides-x{color:var(--text);}
.ex-sidef{display:flex;flex-wrap:wrap;align-items:baseline;gap:5px;margin-top:auto;font-size:12px;color:var(--muted);}
#alto-exam .ex-side-r .ex-sidef{justify-content:flex-end;}
.ex-sidec{font-size:22px;font-weight:700;line-height:1;color:var(--text);font-variant-numeric:tabular-nums;}
.ex-sidew{margin:0 4px;padding:2px 8px;border-radius:999px;background:var(--text);color:var(--surface,#fff);font-weight:700;}
.ex-sideo{margin:0 4px;padding:1px 7px;border-radius:999px;border:1px dashed currentColor;font-weight:600;}
#alto-exam .ex-sidego{align-self:flex-start;margin:0 12px 8px;padding:0;border:0;background:transparent;color:var(--muted);font:inherit;font-size:12px;text-decoration:underline;text-underline-offset:2px;cursor:pointer;}
#alto-exam .ex-side-r .ex-sidego{align-self:flex-end;}
.ex-beam{display:flex;gap:3px;height:7px;margin:10px 0 2px;}
.ex-beam i{flex:1;border-radius:3px;background:color-mix(in srgb,var(--text) 9%,transparent);}
.ex-beam i.l,.ex-beam i.r{background:var(--bc);} .ex-beam i.m{background:color-mix(in srgb,var(--text) 32%,transparent);}
.ex-balo{display:flex;gap:9px;align-items:flex-start;margin:10px 0 0;padding:9px 11px;border:1px dashed color-mix(in srgb,var(--text) 35%,transparent);border-radius:10px;font-size:13px;cursor:pointer;}
.ex-balo input{margin:2px 0 0;width:15px;height:15px;flex:none;accent-color:var(--bc);}
.ex-balo small{display:block;margin-top:1px;font-size:11.5px;color:var(--muted);}
.ex-balo.on{border-style:solid;border-color:var(--bc);background:color-mix(in srgb,var(--bc) 9%,transparent);}
.ex-facs{list-style:none;margin:8px 0 0;padding:0;transition:opacity .2s;}
.ex-bal.over .ex-facs,.ex-bal.over .ex-beam{opacity:.35;filter:grayscale(1);}
.ex-fac{display:grid;grid-template-columns:1fr;gap:6px;padding:10px 0;border-top:1px solid var(--border);}
.ex-fac:last-child{padding-bottom:0;}
.ex-facn{font-size:13.5px;line-height:1.35;}
.ex-seg{display:grid;grid-template-columns:1fr .7fr 1fr;border:1px solid var(--border);border-radius:9px;overflow:hidden;align-self:start;}
#alto-exam .ex-segb{min-width:0;min-height:32px;padding:4px 7px;border:0;border-radius:0;background:transparent;color:var(--muted);font:inherit;font-size:12px;line-height:1.2;cursor:pointer;overflow-wrap:anywhere;}
#alto-exam .ex-segb+.ex-segb{border-left:1px solid var(--border);}
#alto-exam .ex-segb:hover:not(:disabled){color:var(--text);background:color-mix(in srgb,var(--text) 6%,transparent);}
#alto-exam .ex-segb.on{color:var(--text);font-weight:700;background:color-mix(in srgb,var(--bc) 24%,transparent);box-shadow:inset 0 -3px 0 var(--bc);}
#alto-exam .ex-segb.s-m.on{background:color-mix(in srgb,var(--text) 12%,transparent);box-shadow:inset 0 -3px 0 color-mix(in srgb,var(--text) 45%,transparent);}
#alto-exam .ex-segb:disabled{cursor:default;}
.ex-segw{display:flex;flex-direction:column;align-items:flex-start;gap:5px;min-width:0;align-self:start;} .ex-segw .ex-seg{align-self:stretch;width:100%;}
#alto-exam .ex-segb.ex-na{min-height:24px;padding:2px 9px;border:1px solid var(--border);border-radius:999px;font-size:11.5px;opacity:.8;overflow-wrap:normal;}
#alto-exam .ex-segb.ex-na.on{opacity:1;color:var(--text);font-weight:600;box-shadow:none;background:color-mix(in srgb,var(--text) 10%,transparent);}
.ex-fac.na .ex-facn{opacity:.5;} .ex-fac.na{padding-top:6px;padding-bottom:6px;}
html.mobile #alto-exam .ex-segb.ex-na{min-height:34px;}
#alto-exam .ex-facx{width:100%;min-height:34px;box-sizing:border-box;}
#alto-exam .ex-fst{justify-self:start;display:inline-flex;align-items:center;gap:4px;min-height:26px;padding:2px 9px;border:1px solid var(--border);border-radius:999px;background:transparent;color:var(--muted);font:inherit;font-size:11.5px;cursor:pointer;}
#alto-exam .ex-fst:hover,#alto-exam .ex-fst.open{color:var(--text);background:color-mix(in srgb,var(--text) 6%,transparent);}
.ex-fsm{font-size:10.5px;line-height:1;padding:2px 4px;border-radius:5px;border:1px solid currentColor;opacity:.45;}
.ex-fsm.p.on{background:#B84A33;border-color:#B84A33;color:#fff;opacity:1;} .ex-fsm.d.on{background:#2F5A8C;border-color:#2F5A8C;color:#fff;opacity:1;}
#alto-exam .ex-fst.has{color:var(--text);}
.ex-fsp{display:grid;grid-template-columns:1fr 1fr;gap:10px;}
.ex-fsc{min-width:0;display:flex;flex-direction:column;gap:3px;} .ex-fsc.p{border-top:3px solid #B84A33;padding-top:5px;} .ex-fsc.d{border-top:3px solid #2F5A8C;padding-top:5px;}
.ex-fsw{font-size:12px;font-weight:600;} .ex-fsw.p{color:#B84A33;} .ex-fsw.d{color:#2F5A8C;}
html.dark .ex-fsw.d{color:#8fb3de;}
#alto-exam .ex-fsx{width:100%;flex:none;min-height:34px;box-sizing:border-box;}
.ex-fst,.ex-fsp{grid-column:1/-1;}
html.mobile .ex-fsp{grid-template-columns:1fr;}
@container (max-width:520px){ .ex-fsp{grid-template-columns:1fr;} }
.ex-sides{grid-template-columns:minmax(0,1fr) minmax(0,1fr);} .ex-sideb,.ex-siden,.ex-sides-x{min-width:0;overflow-wrap:anywhere;}
@container (max-width:300px){ .ex-sides{grid-template-columns:minmax(0,1fr);} }
@container (min-width:760px){ .ex-fac{grid-template-columns:minmax(0,1.15fr) minmax(0,1.15fr) minmax(0,1fr);gap:14px;align-items:start;} .ex-facn{padding-top:6px;} }
html.mobile #alto-exam .ex-segb{min-height:42px;font-size:13px;}
html.mobile .ex-bal{margin-left:0;}
.ex-balv{margin-top:4px;}
.ex-balno{margin:0 0 10px;padding:9px 11px;border-radius:10px;border:1px solid color-mix(in srgb,#c0392b 55%,transparent);background:color-mix(in srgb,#c0392b 8%,transparent);color:#c0392b;font-size:13px;font-weight:600;line-height:1.35;}
html.dark .ex-balno{color:#ff8a7a;}
.ex-bal.noliab :is(.ex-sides,.ex-beam){filter:grayscale(1);} .ex-bal.noliab .ex-beam,.ex-bal.noliab .ex-balo{opacity:.45;} .ex-bal.noliab .ex-balo{cursor:default;}
#alto-exam .ex-tally .bal.dec{color:var(--text);border-color:var(--exc,var(--text));font-weight:600;}
@media (prefers-reduced-motion:reduce){ .ex-side,.ex-facs{transition:none;} }
html.alto-retro :is(.ex-bal,.ex-side,.ex-sideb,.ex-balo,.ex-seg,.ex-beam i,.ex-sidew,.ex-sideo){border-radius:0 !important;}
#alto-exam-print .xbs{display:flex;gap:8px;margin:4px 0;}
#alto-exam-print .xbsd{flex:1;border:1px solid #bbb;border-radius:6px;padding:4px 8px;} #alto-exam-print .xbsd span{display:block;font-size:.88em;}
#alto-exam-print .xbsd.win{border:2px solid #000;} #alto-exam-print .xbsd.lose{color:#777;}
#alto-exam-print .xsd b{font-weight:700;} #alto-exam-print .xbl{margin:4px 0;padding-left:16px;} #alto-exam-print .xbv{font-weight:700;margin-left:6px;}
"""


# factors with their own answers: applied on top, ONLY when some factor has them, so a page of plain-text factors builds as before
LABEL_PATCHES = [
    ("function balGo(){", "function balAns(B, f, v){ if(v === 'x') return ''; var a = (B.a || {})[f]; return a ? a[v === 'l' ? 0 : v === 'r' ? 1 : 2] : ''; }\n  function balGo(){"),
    ("var b = el('button', 'ex-segb s-' + q[0] + (v === q[0] ? ' on' : ''), q[1]); b.type = 'button';",
     "var an = balAns(B, f, q[0]), b = el('button', 'ex-segb s-' + q[0] + (v === q[0] ? ' on' : ''), an || q[1]); b.type = 'button'; if(an && q[0] !== 'm') b.appendChild(el('small', '', q[1]));"),
    ("li.appendChild(name); li.appendChild(sw);", "if((B.a || {})[f]) li.classList.add('ans'); li.appendChild(name); li.appendChild(sw);"),
    # Copy outline / Print: the answer he chose, and the claim it leans to
    ("var side = v === 'x' ? 'not at issue' : v === 'm' ? 'neutral' : v ? balName(B, v) : 'not weighed', fl =",
     "var an = v ? balAns(B, f, v) : '', side = an ? an + (v === 'm' ? '' : ' (leans ' + balName(B, v) + ')') : v === 'x' ? 'not at issue' : v === 'm' ? 'neutral' : v ? balName(B, v) : 'not weighed', fl ="),
]

LABEL_CSS = """
.ex-fac.ans .ex-seg{grid-template-columns:1fr .6fr 1fr;align-self:stretch;}
#alto-exam .ex-fac.ans .ex-seg .ex-segb{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;padding:6px 8px;color:var(--text);line-height:1.25;overflow-wrap:break-word;}
#alto-exam .ex-fac.ans .ex-seg .ex-segb.s-m{color:var(--muted);} #alto-exam .ex-fac.ans .ex-seg .ex-segb.s-m.on{color:var(--text);}
.ex-segb small{font-size:10.5px;font-weight:500;color:var(--muted);}
@container (min-width:760px){ .ex-fac.ans{grid-template-columns:minmax(0,.85fr) minmax(0,1.75fr) minmax(0,.9fr);} }
"""


# chips under a factor (Luke 2026-12-12): each factor may name cases / Restatements, shown under its row as the same split P / D chips
# a step has. Saved in the balance's own state: bk {factor: [P's chip keys]}, bq {factor: [D's]}. Applied ONLY when some factor has chips.
CHIP_PATCHES = [
    ("function balGo(){", "function balQ(ids){ var q = []; (ids || []).forEach(function(id){ var t = ['theme', 'env', 'char'].filter(function(t){ return reg(t)[id]; })[0]; if(t && t !== 'char') q.push([t, id]); }); return q; }\n"
     "  function balChips(c, f){ var B = bal(c), all = balQ((B.q || {})[f]); if(!all.length) return null;\n"
     "    var w = ccBlock({p: fld(function(){ return c; }, function(){ return c; }, null, 'bk', f), q: fld(function(){ return c; }, function(){ return c; }, null, 'bq', f)}, all, c.claim || c);\n"
     "    w.classList.add('ex-fcc'); return w; }\n"
     "  function balTicks(c, K, add){ function sv(s){ var m = (s || {})[K] || {}; Object.keys(m).forEach(function(f){ add(m[f]); }); }\n"
     "    sv(c); Object.keys(c.bx || {}).forEach(function(i){ sv(c.bx[i]); });\n"
     "    Object.keys(c.sb || {}).forEach(function(e){ var r = (c.sb[e] || {}).r || {}; Object.keys(r).forEach(function(id){ sv(r[id].bl); }); }); }\n"
     "  function balCases(c, K, f, sd){ var oc = c.claim || c; return argNames(oc, (c[K] || {})[f], sd); }\n  function balGo(){"),
    ("      list.appendChild(li);\n", "      list.appendChild(li); var fq = balChips(c, f); if(fq) li.appendChild(fq);\n"),
    # Copy outline / Print
    ("if(!v && !n && !pa && !da) return;", "var pq = v === 'x' ? [] : balCases(c, 'bk', f, 'p'), dq = v === 'x' ? [] : balCases(c, 'bq', f, 'd'); if(!v && !n && !pa && !da && !pq.length && !dq.length) return;"),
    ("if(pa || da){", "if(pa || da || pq.length || dq.length){"),
    ("if(da) L.push('        D argues: ' + fl(da));",
     "if(da) L.push('        D argues: ' + fl(da)); if(pq.length) L.push('        P\\u2019s cases and Restatements: ' + pq.join('; ')); if(dq.length) L.push('        D\\u2019s cases and Restatements: ' + dq.join('; '));"),
    ("+ (da ? '<div class=\"xnote xsd\"><b>D argues:</b> ' + esc(da).replace(/\\n/g, '<br>') + '</div>' : '')",
     "+ (da ? '<div class=\"xnote xsd\"><b>D argues:</b> ' + esc(da).replace(/\\n/g, '<br>') + '</div>' : '') + (pq.length ? '<div class=\"xnote\"><i>P\\u2019s cases and Restatements: ' + esc(pq.join('; ')) + '</i></div>' : '') + (dq.length ? '<div class=\"xnote\"><i>D\\u2019s cases and Restatements: ' + esc(dq.join('; ')) + '</i></div>' : '')"),
]
# the reuse counter: a case ticked here counts like one ticked on a step (the page's own tickSet, not the balance code)
CHIP_TICK = [
    ("Object.keys(r).forEach(function(id){ add(r[id][K]); }); }); return o; }",
     "Object.keys(r).forEach(function(id){ add(r[id][K]); }); }); balTicks(c, K === 'dk' ? 'bq' : 'bk', add); return o; }"),
]
CHIP_CSS = """
.ex-fac>.ex-fcc{grid-column:1/-1;min-width:0;margin:0;} .ex-fcc .ex-ccl{display:none;} .ex-fcc .ex-ccg{margin:0 0 5px;}
.ex-fcc .ex-ccr{min-width:0;} .ex-fcc .ex-sp{max-width:100%;min-width:0;}
"""


# a balance with a `guide` (the head count is replaced by "min factors on one side"): applied ONLY when some balance has one
GUIDE_PATCHES = [
    ("lead = l > r ? 'l' : r > l ? 'r' : '', over",
     "gd = B.gu ? {n:B.gu.s === 'l' ? l : r, m:B.gu.m, z:!(l + r + m)} : null, lead = gd ? (!gd.z && gd.n < gd.m ? (B.gu.s === 'l' ? 'r' : 'l') : '') : l > r ? 'l' : r > l ? 'r' : '', over"),
    ("win:over || call || lead, overruled", "win:over || call || lead, gd:gd, overruled"),
    ("function balGo(){", "function balGuide(B, x){ if(!x.gd || x.no || x.over) return null; var d = el('div', 'ex-balg ' + (x.lead ? 'below' : x.gd.z ? 'idle' : 'decide')), t = x.lead ? B.gu.b : x.gd.z ? '' : B.gu.d;\n"
     "    d.setAttribute('role', 'status'); d.appendChild(el('b', '', x.gd.n + ' of ' + (B.f.length - x.na) + ' factors lean ' + balName(B, B.gu.s))); if(t) d.appendChild(el('span', '', t)); return d; }\n  function balGo(){"),
    ("x.call ? 'Your call' : x.lead ?", "x.call ? 'Your call' : x.gd && !x.lead && !x.gd.z ? 'Tap a side to call it' : x.lead ?"),
    ("sec.appendChild(beam);", "sec.appendChild(beam); var gl = balGuide(B, x); if(gl) sec.appendChild(gl);"),
    ("L.push('      ' + balLine(c));", "L.push('      ' + balLine(c)); if(x.gd){ var gt = x.lead ? B.gu.b : x.gd.z ? '' : B.gu.d; L.push('      Guide: ' + x.gd.n + ' of ' + (B.f.length - x.na) + ' factors lean ' + balName(B, B.gu.s) + (gt ? ' \\u2014 ' + gt : '')); }"),
]
GUIDE_CSS = """
.ex-balg{display:flex;flex-direction:column;gap:2px;margin:8px 0 0;padding:7px 10px;border-left:3px solid color-mix(in srgb,var(--text) 30%,transparent);background:color-mix(in srgb,var(--text) 4%,transparent);font-size:12.5px;line-height:1.4;}
.ex-balg b{font-size:12.5px;font-variant-numeric:tabular-nums;} .ex-balg span{color:var(--muted);}
.ex-balg.decide{border-left-color:var(--bc);} .ex-balg.decide span{color:var(--text);}
html.alto-retro .ex-balg{border-radius:0 !important;}
"""


def apply(js: str, css: str, labels: bool = False, guide: bool = False, chips: bool = False) -> tuple[str, str]:
    for old, new in PATCHES + (LABEL_PATCHES if labels else []) + (GUIDE_PATCHES if guide else []) + (CHIP_PATCHES + CHIP_TICK if chips else []):
        if js.count(old) != 1:
            raise RuntimeError(f"exam balance: patch anchor found {js.count(old)} times: {old[:70]!r}")
        js = js.replace(old, new)
    return js, css + CSS + (LABEL_CSS if labels else "") + (GUIDE_CSS if guide else "") + (CHIP_CSS if chips else "")
