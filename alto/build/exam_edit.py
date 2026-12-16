"""Exam Mode in the page's edit modes (Luke 2026-12-16: "make exam mode an option in manual edit and claude edit mode that shows a
hint for where it is when notes panel is open. When used in manual edit mode, everything we built should be able to be created
manually").

- Manual edit: the editing bar's "Exam" button opens an editor over the page that can author every part of brief.exam that
  set_exam_mode accepts (claims, elements, screens, defenses, steps, balances, subsections, consider lines, underlying, undisputed,
  negates, defense checks and scales, labels, short names, the input mode). It edits the config's own JSON shape, so what it saves
  is exactly what set_exam_mode would store.
- Edit with Claude: the star offers "Exam Mode with Claude", which opens Claude with a prompt naming this page and set_exam_mode.
- A hint inside the Notes panel says where both live.

A save is ONE manual-edit op, `ex|exam` = {claims, input?} or null (Exam Mode off), made against the signature of the config the
page was built from (`sig`). It folds into the brief like every other page edit (alto/edits.py), and only if the result passes the
same checks as set_exam_mode (`checked`). The Exam panel itself is compiled by the build, so it shows the change after the next build.

The config and the picker lists ride in an owner-only script (detail_extras.LOCAL_BLOCK_ID): a share snapshot carries none of it.
"""
from __future__ import annotations

import copy
import json

from .sanitize import js_json

# The claim keys set_exam_mode stores (in this order); anything else is dropped there and here.
CLAIM_KEYS = ("card", "title", "also", "elements", "screens", "defenses", "balance", "balances", "steps", "subsections", "underlying",
              "undisputed", "negates", "defense_checks", "defense_scales", "labels", "consider", "short")
MODES = ("", "outline", "timeline")       # the formats Exam Mode runs on (exam_mode.table)


def canon(exam) -> str:
    return json.dumps(exam if exam else None, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sig(exam) -> str:
    """What an `ex|exam` op was made against: the signature of the config the page was built from."""
    from .manual_edit import jhash
    return jhash(canon(exam))


def normalize(v) -> dict | None:
    """The page's value as set_exam_mode would store it: {claims: [only the known keys], input?}; None = Exam Mode off."""
    if v is None:
        return None
    if not isinstance(v, dict) or not isinstance(v.get("claims"), list):
        from .brief import BriefError
        raise BriefError("exam: {claims: [...], input?}")
    out = {"claims": [{k: c[k] for k in CLAIM_KEYS if k in c} if isinstance(c, dict) else c for c in v["claims"]]}
    if v.get("input"):
        out["input"] = v["input"]
    return out


def unknown_ids(claims: list, known: set, chips: set, values: set) -> list:
    """Card and chip ids a claim list names that the timeline does not have (set_exam_mode's id check, shared with the fold)."""
    from .exam_balance import factor_chip_ids
    from .exam_subs import card_ids
    bad = [c.get("card") for c in claims if not isinstance(c, dict) or c.get("card") not in known]
    bad += [x for c in claims if isinstance(c, dict) for x in (c.get("defenses") or []) if x not in known]
    bad += [x for c in claims if isinstance(c, dict) for x in (c.get("elements") or []) if x not in chips]
    bad += [x for c in claims if isinstance(c, dict) for x in (c.get("screens") or []) if x not in chips]
    for c in claims:
        if not isinstance(c, dict):
            continue
        dicts = lambda v: [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
        named = [x for x in (c.get("also") if isinstance(c.get("also"), list) else [])]
        for sides in dicts([c.get("balance")]) + dicts(c.get("balances")):
            named += [sides[k]["card"] for k in ("left", "right") if isinstance(sides.get(k), dict) and sides[k].get("card")]
        bad += [x for x in named if not isinstance(x, str) or x not in known]
        bad += [x for x in card_ids(c) if x not in known]
        bad += [s.get("element") for s in dicts(c.get("subsections")) if s.get("element") not in chips]
        # a step's chips, a gate a test sets and an `after:` place name chips or the claim's own steps and balances
        steps, bals = dicts(c.get("steps")), dicts(c.get("balances"))
        own = {x.get("id") or f"b{n}" for n, x in enumerate(bals, 1)} | {x.get("id") for x in steps}
        own |= {"bal"} if c.get("balance") else set()
        bad += [x for x in factor_chip_ids(c) if x not in chips and x not in values]
        for s in steps:
            for holder in [s] + dicts(s.get("items")):
                bad += [x for x in (holder.get("chips") or []) if x not in chips and x not in values]
        for x in steps + bals:
            at, sets = x.get("at"), x.get("sets")
            if isinstance(at, str) and at.startswith("after:") and at[6:] not in own | chips:
                bad.append(at[6:])
            if isinstance(sets, dict) and isinstance(sets.get("step"), str) and sets["step"] not in own | chips:
                bad.append(sets["step"])
    return bad


def checked(v, doc: dict, nodes: list) -> dict | None:
    """The page's Exam Mode value, normalized, after every check set_exam_mode makes (ids, shape, the build's own table).
    Raises BriefError with set_exam_mode's words when it would be refused; never changes `doc`."""
    from .brief import BriefError, validate_brief
    from .builder import load_brief, stored_brief
    from .exam_mode import table
    new = normalize(v)
    if new is None:
        return None
    brief = doc.get("brief") or {}
    if not new["claims"]:
        raise BriefError("claims: at least one claim")
    if new.get("input", "text") not in ("text", "search"):
        raise BriefError("input_mode: 'text' (a text box per element, the default) or 'search' (the older search and preloaded questions)")
    known = {n["id"] for n in nodes}
    chips = {e.get("id") for e in brief.get("entities") or [] if isinstance(e, dict)}
    values = {x.get("id") for a in brief.get("axes") or [] if isinstance(a, dict) for x in a.get("values") or [] if isinstance(x, dict)}
    bad = unknown_ids(new["claims"], known, chips, values)
    if bad:
        raise BriefError(f"unknown card or chip ids {bad[:10]}")
    tmp = copy.deepcopy(doc)
    tmp["brief"]["exam"] = new
    b, ns, _ = load_brief({"brief": stored_brief(tmp), "nodes": copy.deepcopy(nodes)})
    validate_brief(b)
    table(b, ns)
    return new


def block(b, nodes=()) -> str:
    """The editor, the Claude option and the Notes hint, on a page of a format Exam Mode runs on; nothing elsewhere."""
    if b is None or getattr(b, "mode", "") not in MODES or not getattr(b, "timeline_id", ""):
        return ""
    from .exam_mode import owner_open
    exam = getattr(b, "exam", None)
    chips = [[e.id, e.name] for e in b.entities or []]
    vals = [[v.id, v.name] for ax in (b.axes or [])[:2] for v in ax.values]
    data = {"x": copy.deepcopy(exam) if exam else None, "s": sig(exam), "c": chips, "v": vals}
    # ONE owner-only script (exam_mode.block's way): data, style and code, so a share snapshot carries none of it
    css = CSS[CSS.index(">") + 1:CSS.rindex("</style>")]
    js = JS[JS.index(">") + 1:JS.rindex("</script>")]
    return (owner_open() + "window._ALTO_EXED=" + js_json(data, separators=(",", ":")) + ";\n"
            + "(function(){var s=document.createElement('style');s.id='alto-exed-css';s.textContent=" + js_json(css)
            + ";(document.head||document.documentElement).appendChild(s);})();" + js + "</script>\n")


CSS = r"""<style id="alto-exed-css">
#exd{position:fixed;inset:0;z-index:9600;display:none;background:color-mix(in srgb,var(--bg,#f4f1ea) 55%,transparent);
  -webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);font:14px/1.4 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;color:var(--text,#222);}
#exd.show{display:flex;align-items:stretch;justify-content:center;}
#exd .exd-box{position:relative;display:flex;flex-direction:column;width:min(1040px,calc(100vw - 48px));margin:24px 0;background:var(--surface,#fff);
  border:1px solid var(--border,#ddd);border-radius:16px;box-shadow:0 24px 60px rgba(0,0,0,.22);overflow:hidden;}
#exd .exd-top{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid var(--border,#ddd);flex-wrap:wrap;}
#exd .exd-top h2{margin:0;font-size:17px;font-weight:650;flex:1 1 auto;}
#exd button{font:inherit;color:inherit;cursor:pointer;border:1px solid var(--border,#ccc);background:transparent;border-radius:9px;padding:5px 11px;min-height:30px;}
#exd button:hover{background:color-mix(in srgb,var(--text,#222) 7%,transparent);}
#exd button.exd-pri{background:var(--accent,#2b6cb0);border-color:var(--accent,#2b6cb0);color:#fff;}
#exd button:disabled{opacity:.45;cursor:default;}
#exd .exd-main{display:flex;flex:1 1 auto;min-height:0;}
#exd .exd-side{flex:0 0 220px;border-right:1px solid var(--border,#ddd);overflow:auto;padding:10px 8px;display:flex;flex-direction:column;gap:4px;}
#exd .exd-side .exd-ct{text-align:left;border:0;border-radius:8px;padding:7px 9px;display:flex;gap:6px;align-items:baseline;}
#exd .exd-side .exd-ct.on{background:color-mix(in srgb,var(--accent,#2b6cb0) 16%,transparent);font-weight:600;}
#exd .exd-side .exd-ct i{font-style:normal;opacity:.55;font-size:12px;min-width:16px;}
#exd .exd-body{flex:1 1 auto;overflow:auto;padding:14px 18px 60px;}
#exd .exd-sel{display:none;}
#exd .exd-msg{padding:8px 16px;font-size:13px;border-bottom:1px solid var(--border,#ddd);background:color-mix(in srgb,#e0a400 14%,transparent);}
#exd .exd-msg.ok{background:color-mix(in srgb,#2f9e44 14%,transparent);}
#exd .exd-msg:empty{display:none;}
#exd .exd-msg ul{margin:4px 0 0 18px;padding:0;}
#exd .exd-o{border:1px solid color-mix(in srgb,var(--border,#ddd) 80%,transparent);border-radius:10px;padding:8px 10px;margin:6px 0;}
#exd .exd-r{display:flex;gap:8px;align-items:flex-start;margin:6px 0;}
#exd .exd-r>label{flex:0 0 150px;padding-top:6px;font-size:12.5px;color:var(--muted,#666);}
#exd .exd-r>.exd-v{flex:1 1 auto;min-width:0;}
#exd .exd-r>.exd-x{flex:0 0 auto;border:0;opacity:.5;padding:4px 7px;}
#exd input[type=text],#exd input[type=number],#exd textarea,#exd select{box-sizing:border-box;width:100%;font:inherit;color:inherit;background:var(--bg,#fff);
  border:1px solid var(--border,#ccc);border-radius:8px;padding:5px 8px;}
#exd textarea{min-height:54px;resize:vertical;}
#exd .exd-bad{border-color:#d9480f !important;box-shadow:0 0 0 2px color-mix(in srgb,#d9480f 25%,transparent);}
#exd .exd-nm{font-size:12px;color:var(--muted,#666);margin-top:2px;}
#exd .exd-nm.miss{color:#d9480f;}
#exd .exd-l{border-left:2px solid color-mix(in srgb,var(--accent,#2b6cb0) 30%,transparent);padding-left:8px;}
#exd .exd-it{border:1px solid color-mix(in srgb,var(--border,#ddd) 80%,transparent);border-radius:10px;margin:6px 0;background:color-mix(in srgb,var(--text,#222) 2%,transparent);}
#exd .exd-ih{display:flex;align-items:center;gap:6px;padding:6px 8px;cursor:pointer;}
#exd .exd-ih .exd-it-t{flex:1 1 auto;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
#exd .exd-ih .exd-it-t::before{content:'\25B8';display:inline-block;width:14px;opacity:.6;transition:transform .15s;}
#exd .exd-it.open>.exd-ih .exd-it-t::before{transform:rotate(90deg);}
#exd .exd-ih button{border:0;padding:3px 7px;min-height:26px;opacity:.65;}
#exd .exd-ib{display:none;padding:0 10px 8px;}
#exd .exd-it.open>.exd-ib{display:block;}
#exd .exd-toks{display:flex;flex-wrap:wrap;gap:5px;align-items:center;}
#exd .exd-tok{display:inline-flex;align-items:center;gap:3px;border:1px solid var(--border,#ccc);border-radius:999px;padding:1px 4px 1px 9px;font-size:13px;}
#exd .exd-tok.miss{border-color:#d9480f;color:#d9480f;}
#exd .exd-tok button{border:0;padding:0 4px;min-height:22px;opacity:.6;}
#exd .exd-toks input{flex:1 1 140px;width:auto;min-width:120px;}
#exd .exd-add{display:flex;gap:6px;align-items:center;margin-top:6px;flex-wrap:wrap;}
#exd .exd-add select{width:auto;}
#exd .exd-h3{font-size:13px;font-weight:650;margin:14px 0 4px;text-transform:none;}
#exd .exd-json{width:100%;min-height:60vh;font:12px/1.4 ui-monospace,Menlo,monospace;}
#exd .exd-off{padding:30px 10px;text-align:center;}
#exd .exd-hint{font-size:12px;color:var(--muted,#666);margin:2px 0 6px;}
#alto-edit-exit .ee-exam{padding:0 11px;line-height:1;font-size:12.5px;}
#aed-exmenu{position:fixed;z-index:9700;display:none;flex-direction:column;min-width:230px;padding:6px;border-radius:12px;background:var(--surface,#fff);color:var(--text,#222);
  border:1px solid var(--border,#ddd);box-shadow:0 14px 36px rgba(0,0,0,.2);font:14px/1.3 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;}
#aed-exmenu.show{display:flex;}
#aed-exmenu button{font:inherit;color:inherit;background:transparent;border:0;border-radius:8px;text-align:left;padding:9px 11px;cursor:pointer;}
#aed-exmenu button:hover,#aed-exmenu button:focus-visible{background:color-mix(in srgb,var(--text,#222) 8%,transparent);outline:none;}
#aed-exmenu small{display:block;opacity:.6;font-size:12px;margin-top:1px;}
#aed-exhint{display:none;margin:8px 12px;padding:9px 30px 9px 11px;border-radius:10px;font-size:12.5px;line-height:1.4;position:relative;
  background:color-mix(in srgb,var(--accent,#2b6cb0) 10%,transparent);border:1px dashed color-mix(in srgb,var(--accent,#2b6cb0) 45%,transparent);color:var(--text,#222);}
#aed-exhint.show{display:block;}
#aed-exhint b{font-weight:650;}
#aed-exhint .exh-x{position:absolute;top:4px;right:4px;border:0;background:transparent;color:inherit;opacity:.55;cursor:pointer;font-size:14px;padding:4px 7px;}
#aed-exhint .exh-go{border:0;background:transparent;color:var(--accent,#2b6cb0);cursor:pointer;padding:0;font:inherit;text-decoration:underline;}
.alto-edit-pill.exh-pulse,#alto-edit-exit .ee-exam.exh-pulse{animation:exhPulse 1.1s ease-in-out 3;}
@keyframes exhPulse{0%,100%{box-shadow:0 0 0 0 rgba(43,108,176,0);}50%{box-shadow:0 0 0 6px rgba(43,108,176,.45);}}
@media (max-width:760px){
  #exd .exd-box{width:100vw;margin:0;border-radius:0;border:0;}
  #exd .exd-side{display:none;}
  #exd .exd-sel{display:block;padding:8px 12px;border-bottom:1px solid var(--border,#ddd);}
  #exd .exd-r{flex-direction:column;gap:2px;}
  #exd .exd-r>label{flex:none;padding-top:0;}
  #exd .exd-r>.exd-v{width:100%;}
  #exd .exd-r>.exd-x{align-self:flex-end;margin-top:-30px;}
  #exd input[type=text],#exd input[type=number],#exd textarea,#exd select{font-size:16px;}
  #exd button{min-height:40px;}
  #exd .exd-ih button{min-height:36px;min-width:36px;}
  #exd .exd-body{padding:10px 12px 90px;}
}
</style>"""


JS = r"""<script id="alto-exed-js">
(function(){
  var D = window._ALTO_EXED; if(!D) return;
  var STAR = '<svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor" aria-hidden="true" style="vertical-align:-2px"><path d="M12 1.5L13.4 7.6L18.2 3.5L15.7 9.3L22 8.8L16.6 12L22 15.2L15.7 14.7L18.2 20.5L13.4 16.4L12 22.5L10.6 16.4L5.8 20.5L8.3 14.7L2 15.2L7.4 12L2 8.8L8.3 9.3L5.8 3.5L10.6 7.6Z"/></svg>';
  var PHONE = /iPhone|iPod|Android.*Mobile|Windows Phone/i.test(navigator.userAgent) || document.documentElement.classList.contains('mobile');
  var CUR = D.x ? JSON.parse(JSON.stringify(D.x)) : null;       // what the page holds now (built, or as a saved edit left it)
  function clone(v){ return v == null ? null : JSON.parse(JSON.stringify(v)); }
  function same(a, b){ return JSON.stringify(a == null ? null : a) === JSON.stringify(b == null ? null : b); }
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }

  // The field the manual edit module saves, undoes and folds (MANUAL_JS field()).
  window._altoExedField = function(k){
    if(k !== 'ex|exam') return null;
    return {kind:'exam', get:function(){ return clone(CUR); }, set:function(v){ CUR = clone(v); if(ED.open && !ED.dirty) load(); }, sig:function(){ return D.s; }};
  };

  /* ── what each part of the config is: the same shapes exam_mode.check and its modules accept ── */
  var SIDE = {e:['left', 'right']};
  var BAL = [['title','str',{m:120}],['left','side',{r:1}],['right','side',{r:1}],['factors',{l:'factorU',min:1,max:20},{r:1,n:'Factors'}],['override','override'],['guide','guide'],
             ['skip','bool3',{n:'Allow "not at issue"'}],['rival','bool',{n:'Rival ("Not <other side>, because")'}],['jury','bool',{n:'Jury question'}]];
  var T = {
    claim: [['card','node',{r:1,n:'Claim card'}],['title','str',{m:120}],['short','str',{m:14,n:'Short name (its tab)'}],['also',{l:'node',max:5},{n:'Also these cards'}],
            ['elements',{l:'chip',max:30}],['labels',{map:1,m:80},{n:'Element labels'}],['screens',{l:'chip',max:30}],['undisputed',{l:'chip',max:30},{n:'Not in dispute'}],
            ['defenses',{l:'node',max:30}],['steps',{l:'step',max:20}],['balance','bal',{n:'Balance (one)'}],['balances',{l:'gbal',max:6}],
            ['subsections',{l:'sub',min:1,max:12}],['consider',{l:'cons',min:1,max:12},{n:'Also consider'}],['underlying','under',{n:'Underlying claim'}],
            ['negates',{l:'neg',min:1,max:20},{n:'Defenses that negate'}],['defense_checks',{l:'dchk',min:1,max:12},{n:'Defense checklists'}],
            ['defense_scales',{l:'dscale',min:1,max:6},{n:'Defense scales'}]],
    side: [['label','str',{r:1,m:80}],['card','node'],['says','txt',{m:400}]],
    factor: [['text','txt',{r:1,m:400}],['left','str',{m:80,n:'Left answer'}],['right','str',{m:80,n:'Right answer'}],['mid','str',{m:80,n:'Middle answer'}],['chips',{l:'chip',min:1,max:30}]],
    override: [['label','txt',{r:1,m:400}],['side',SIDE,{r:1}]],
    guide: [['side',SIDE,{r:1}],['min','int',{r:1,n:'At least (factors)'}],['below','txt',{m:200}],['decide','txt',{m:200}]],
    bal: BAL,
    gbal: [['id','id'],['at','place'],['sets','sets'],['with','ref']].concat(BAL),
    pbal: BAL.concat([['sets',{e:['part']},{n:'Sets the part'}]]),
    sets: [['step','ref',{r:1}],['met',SIDE,{r:1,n:'Met when'}],['unless','ref']],
    step: [['id','id',{r:1}],['title','str',{r:1,m:160}],['hint','txt',{m:600}],['kind',{e:['text','checklist']}],['items',{l:'item',min:1,max:20}],['chips',{l:'chip',max:30}],
           ['at','place'],['in','chip',{n:'Inside element'}],['with','ref'],['gate','bool3',{n:'Gate (Met / Not met)'}],['results','results'],['undoes','ref'],['alt','alt',{n:'Third result'}]],
    item: [['label','txt',{r:1,m:400}],['chips',{l:'chip',max:30}],['when','when']],
    when: [['element','chip',{r:1}],['option','sl',{r:1}]],
    results: [['met','str',{r:1,m:60}],['not','str',{r:1,m:60}],['split','str',{m:60}]],
    alt: [['label','str',{r:1,m:60}],['met',{k:true},{r:1}]],
    sub: [['element','chip',{r:1}],['card','node'],['cards',{l:'cardU',max:30},{n:'Parts'}],['gate','sgate'],['balance','balU',{n:'Lead balance'}],['note','note']],
    note: [['text','str',{r:1,m:160}],['chips',{l:'chip',max:30}]],
    sgate: [['title','str',{m:160}],['options',{l:'opt',min:2,max:6},{r:1}]],
    opt: [['id','id',{r:1}],['label','str',{r:1,m:120}],['met','bool3'],['cards',{l:'cardU',max:30},{n:'Parts'}],['chips',{l:'chip',max:30}],['rival','str',{m:80}]],
    card: [['card','node',{r:1}],['group','str'],['title','str',{m:160}],['balance','pbalU'],['checks','checks'],['hand','hand',{n:'Hand formula'}],['routes','routes']],
    checks: [['title','str',{r:1,m:160}],['hint','txt',{m:600}],['chips',{l:'chip',max:30}],['items',{l:'citem',min:1,max:12},{r:1}]],
    citem: [['label','txt',{r:1,m:400}],['chips',{l:'chip',max:30}],['side',SIDE]],
    hand: [['title','str',{m:160}],['hint','txt',{m:600}],['marginal','marginal']],
    marginal: [['title','str',{r:1,m:160}],['hint','txt',{m:600}]],
    routes: [['title','str',{r:1,m:160}],['hint','txt',{m:600}],['options',{l:'ropt',min:2,max:4},{r:1}]],
    ropt: [['id','str',{r:1,m:40}],['label','str',{r:1,m:160}],['hint','txt',{m:600}],['chips',{l:'chip',max:30}]],
    cons: [['id','id',{r:1}],['if','str',{r:1,m:120}],['name','str',{r:1,m:60}],['why','txt',{r:1,m:240}],['open','claimref',{n:'Opens claim'}],['blank_d','bool',{n:'Blank defendant'}],['copy','bool',{n:'Copy the claim'}]],
    under: [['step','ref',{r:1}],['claims','allC']],
    neg: [['defense','node',{r:1}],['option','str',{m:200}],['elements','allE'],['label','str',{m:200}],['limits','limits']],
    limits: [['label','str',{r:1,m:80}],['note','txt',{m:400}]],
    dchk: [['defense','node',{r:1}],['option','str',{m:200}],['title','str',{r:1,m:160}],['hint','txt',{m:600}],['chips',{l:'chip',max:30}],['sets','dsets'],['items',{l:'ditem',min:1,max:12},{r:1}]],
    dsets: [['when',{e:['all','any']},{r:1}],['result',{e:['bars','open']},{r:1}]],
    ditem: [['label','txt',{r:1,m:400}],['hint','txt',{m:1500}],['chips',{l:'chip',max:30}]],
    dscale: [['defense','node',{r:1}],['title','str',{r:1,m:160}],['hint','txt',{m:600}],['chips',{l:'chip',max:30}],['pct','bool3',{n:'Percent'}],['stops',{l:'stop',min:2,max:6},{r:1}]],
    stop: [['id','str',{r:1,m:60}],['label','str',{r:1,m:60}],['says','str',{r:1,m:200}],['bar',{e:['any','ge50','gt50','never']},{r:1}],['chips',{l:'chip',max:30}]]
  };
  // either / or shapes: [the simple form, the full form]
  var U = {factorU: ['txt', 'factor'], cardU: ['node', 'card'], balU: ['bal', {l:'bal', min:1, max:3}], pbalU: ['pbal', {l:'pbal', min:1, max:3}],
           allC: [{k:'all'}, {l:'claimref', min:1, max:40}], allE: [{k:'all'}, {l:'chip', min:1, max:30}], sl: ['id', {l:'id', min:1, max:6}]};
  var NAMES = {claim:'Claim', step:'Step', item:'Item', gbal:'Balancing test', bal:'Balancing test', pbal:'Balancing test', sub:'Subsection', opt:'Option', card:'Part',
               factor:'Factor', factorU:'Factor', cardU:'Part', citem:'Item', ropt:'Route', cons:'Line', neg:'Defense', dchk:'Checklist', ditem:'Item', dscale:'Scale',
               stop:'Stop', node:'Card', chip:'Chip', id:'Id', any:'Id'};
  function spec(t, k){ return (T[t] || []).filter(function(f){ return f[0] === k; })[0]; }
  function emptyOf(t){
    if(typeof t === 'object'){ if(t.l) return []; if(t.e) return t.e[0]; if('k' in t) return t.k; if(t.map) return {}; }
    if(U[t]) return emptyOf(U[t][0]);
    if(T[t]){ var o = {}; T[t].forEach(function(f){ if((f[2] || {}).r) o[f[0]] = emptyOf(f[1]); }); return o; }
    if(t === 'int') return 1;
    if(t === 'bool') return true;
    if(t === 'bool3') return false;
    return '';
  }

  /* ── what the pickers offer ── */
  function nodes(){ var o = []; try{ (typeof NODES_SRC !== 'undefined' ? NODES_SRC : []).forEach(function(n){ o.push([n.id, String(n.title || '').replace(/<[^>]*>/g, '')]); }); }catch(e){} return o; }
  var NODEN = {}, CHIPN = {};
  function names(){ NODEN = {}; nodes().forEach(function(n){ NODEN[n[0]] = n[1]; }); CHIPN = {}; (D.c || []).concat(D.v || []).forEach(function(c){ CHIPN[c[0]] = String(c[1] || '').replace(/<[^>]*>/g, ''); }); }
  function lists(){
    var dl = document.getElementById('exd-dl'); if(dl) dl.remove();
    dl = document.createElement('div'); dl.id = 'exd-dl'; dl.hidden = true;
    var h = '<datalist id="exd-nodes">' + nodes().map(function(n){ return '<option value="' + esc(n[0]) + '">' + esc(n[1]) + '</option>'; }).join('') + '</datalist>'
      + '<datalist id="exd-chips">' + (D.c || []).concat(D.v || []).map(function(c){ return '<option value="' + esc(c[0]) + '">' + esc(String(c[1]).replace(/<[^>]*>/g, '')) + '</option>'; }).join('') + '</datalist>'
      + '<datalist id="exd-refs"></datalist><datalist id="exd-places"></datalist><datalist id="exd-claims"></datalist>';
    dl.innerHTML = h; ED.el.appendChild(dl);
  }
  // the ids a claim's places and references may name: its elements, screens, steps and balances
  function claimRefs(c){
    var r = [];
    (c.elements || []).concat(c.screens || []).forEach(function(x){ r.push(x); });
    (c.steps || []).forEach(function(s){ if(s && s.id) r.push(s.id); });
    (c.balances || []).forEach(function(b, i){ if(b) r.push(b.id || ('b' + (i + 1))); });
    return r;
  }
  function fillRefs(){
    var c = ED.m && ED.m.claims[ED.ci]; if(!c) return;
    var refs = claimRefs(c), el = document.getElementById('exd-refs'), pl = document.getElementById('exd-places'), cl = document.getElementById('exd-claims');
    if(el) el.innerHTML = refs.map(function(x){ return '<option value="' + esc(x) + '"></option>'; }).join('');
    if(pl) pl.innerHTML = ['start', 'end'].concat(refs.map(function(x){ return 'after:' + x; })).map(function(x){ return '<option value="' + esc(x) + '"></option>'; }).join('');
    if(cl) cl.innerHTML = ED.m.claims.map(function(x){ return '<option value="' + esc(x.card) + '">' + esc(NODEN[x.card] || '') + '</option>'; }).join('');
  }

  /* ── the editor ── */
  var ED = {el: null, open: false, dirty: false, m: null, ci: 0, json: false};
  function box(){
    if(ED.el) return ED.el;
    var d = document.createElement('div'); d.id = 'exd'; d.setAttribute('role', 'dialog'); d.setAttribute('aria-label', 'Exam Mode');
    d.innerHTML = '<div class="exd-box"><div class="exd-top"><h2>Exam Mode</h2>'
      + '<label class="exd-in">Input <select class="exd-input" data-p="input"><option value="">Text box (default)</option><option value="text">Text box</option><option value="search">Search</option></select></label>'
      + '<button type="button" class="exd-claude" title="Ask Claude to set up or change Exam Mode">' + STAR + ' Ask Claude</button>'
      + '<button type="button" class="exd-jsonb" title="The whole setup as text">JSON</button>'
      + '<button type="button" class="exd-offb">Turn off</button>'
      + '<button type="button" class="exd-cancel">Cancel</button><button type="button" class="exd-pri exd-save">Save</button></div>'
      + '<div class="exd-msg" role="status"></div><div class="exd-sel"></div><div class="exd-main"><div class="exd-side"></div><div class="exd-body"></div></div></div>';
    document.body.appendChild(d); ED.el = d;
    d.addEventListener('click', onClick); d.addEventListener('input', onInput); d.addEventListener('change', onChange); d.addEventListener('keydown', onKey);
    return d;
  }
  function msg(h, ok){ var m = ED.el.querySelector('.exd-msg'); m.innerHTML = h || ''; m.classList.toggle('ok', !!ok); }
  function load(){
    ED.m = clone(CUR); ED.dirty = false; ED.ci = Math.min(ED.ci, ED.m ? ED.m.claims.length - 1 : 0); if(ED.ci < 0) ED.ci = 0;
    draw();
  }
  function open(){
    box(); names(); lists(); ED.open = true; ED.json = false; load(); msg('');
    ED.el.classList.add('show'); document.documentElement.classList.add('exd-open');
    if(window._unifiedEscape && !ED.esc){ window.removeEventListener('keydown', window._unifiedEscape, true); ED.esc = 1; }      // Escape is the editor's own while it is open
    setTimeout(function(){ var f = ED.el.querySelector('.exd-body input,.exd-body button'); if(f && !PHONE) try{ f.focus(); }catch(e){} }, 30);
  }
  function close(){ if(!ED.el) return; ED.open = false; ED.el.classList.remove('show'); document.documentElement.classList.remove('exd-open');
    if(ED.esc){ ED.esc = 0; if(window._unifiedEscape) window.addEventListener('keydown', window._unifiedEscape, true); } }
  function cancel(){ if(ED.dirty && !window.confirm('Leave without saving your Exam Mode changes?')) return; close(); }
  function touched(){ ED.dirty = true; }

  function claimName(c, i){ return (c && (c.title || NODEN[c.card] || c.card)) || ('Claim ' + (i + 1)); }
  function draw(){
    var top = ED.el.querySelector('.exd-top'), side = ED.el.querySelector('.exd-side'), body = ED.el.querySelector('.exd-body'), sel = ED.el.querySelector('.exd-sel');
    top.querySelector('.exd-input').value = (ED.m && ED.m.input) || '';
    top.querySelector('.exd-input').disabled = !ED.m;
    top.querySelector('.exd-offb').hidden = !ED.m;
    top.querySelector('.exd-jsonb').textContent = ED.json ? 'Form' : 'JSON';
    if(ED.json){
      side.innerHTML = ''; sel.innerHTML = '';
      body.innerHTML = '<p class="exd-hint">The whole Exam Mode setup, in the shape set_exam_mode takes. Edit it here or paste one in; Form checks it.</p><textarea class="exd-json" spellcheck="false" data-p="#json"></textarea>';
      body.querySelector('textarea').value = ED.m ? JSON.stringify(ED.m, null, 2) : '';
      return;
    }
    if(!ED.m){
      side.innerHTML = ''; sel.innerHTML = '';
      body.innerHTML = '<div class="exd-off"><p>Exam Mode is off on this page.</p><p><button type="button" class="exd-pri exd-onb">Set up Exam Mode</button></p>'
        + '<p class="exd-hint">Each claim is one of your cards (a tort\u2019s top card, say). Its elements, defenses and every other part come from your own outline.</p></div>';
      return;
    }
    var cl = ED.m.claims;
    side.innerHTML = cl.map(function(c, i){ return '<button type="button" class="exd-ct' + (i === ED.ci ? ' on' : '') + '" data-ci="' + i + '"><i>' + (i + 1) + '</i><span>' + esc(claimName(c, i)) + '</span></button>'; }).join('')
      + '<button type="button" class="exd-cadd">+ Claim</button>';
    sel.innerHTML = '<select class="exd-csel" aria-label="Claim">' + cl.map(function(c, i){ return '<option value="' + i + '"' + (i === ED.ci ? ' selected' : '') + '>' + (i + 1) + '. ' + esc(claimName(c, i)) + '</option>'; }).join('')
      + '</select><div class="exd-add"><button type="button" class="exd-cadd">+ Claim</button></div>';
    var c = cl[ED.ci];
    body.innerHTML = '<div class="exd-add" style="justify-content:flex-end;margin:0 0 6px">'
      + '<button type="button" class="exd-cmv" data-d="-1" aria-label="Move this claim up"' + (ED.ci ? '' : ' disabled') + '>\u2191</button>'
      + '<button type="button" class="exd-cmv" data-d="1" aria-label="Move this claim down"' + (ED.ci < cl.length - 1 ? '' : ' disabled') + '>\u2193</button>'
      + '<button type="button" class="exd-cdel">Remove this claim</button></div>'
      + objHTML(c, 'claim', 'claims.' + ED.ci, true);
    fillRefs();
  }

  // a path "claims.0.steps.2.title" ↔ the value it names
  function at(p){ var o = ED.m; if(p === '') return o; var ks = p.split('.'); for(var i = 0; i < ks.length && o != null; i++) o = o[ks[i]]; return o; }
  function parent(p){ var i = p.lastIndexOf('.'); return i < 0 ? {o: ED.m, k: p} : {o: at(p.slice(0, i)), k: p.slice(i + 1)}; }
  function setAt(p, v){ var q = parent(p); if(q.o == null) return; if(Array.isArray(q.o)) q.o[+q.k] = v; else if(v === undefined) delete q.o[q.k]; else q.o[q.k] = v; }
  function typeAt(p){
    // walk the path from the claim's type, so a re-drawn part knows what it is
    var ks = p.split('.'), t = {l:'claim'};
    for(var i = 1; i < ks.length; i++){
      var k = ks[i], v = at(ks.slice(0, i).join('.'));
      t = resolve(t, v);
      if(typeof t === 'object' && t.l) t = t.l;
      else if(typeof t === 'object' && t.map) t = 'str';
      else { var f = spec(t, k); t = f ? f[1] : null; }
      if(t == null) return null;
    }
    return resolve(t, at(p));
  }
  function resolve(t, v){ return (typeof t === 'string' && U[t]) ? U[t][utype(t, v) === 'b' ? 1 : 0] : t; }
  function utype(t, v){
    // which form of an either / or value this is: 'a' the simple one, 'b' the full one
    var u = U[t]; if(!u) return null;
    var a = u[0], b = u[1];
    if(typeof b === 'object' && b.l) return Array.isArray(v) ? 'b' : 'a';
    return (v && typeof v === 'object') ? 'b' : 'a';
  }

  function label(f){ var o = f[2] || {}; if(o.n) return o.n; var s = f[0].replace(/_/g, ' '); return s.charAt(0).toUpperCase() + s.slice(1); }
  function objHTML(o, t, p, flat){
    var fs = T[t] || [], h = '', missing = [];
    fs.forEach(function(f){
      var k = f[0], opt = f[2] || {};
      if(!(k in o)){ missing.push(f); return; }
      h += '<div class="exd-r" data-p="' + esc(p + '.' + k) + '"><label>' + esc(label(f)) + (opt.r ? '' : '') + '</label><div class="exd-v">' + valHTML(o[k], f[1], p + '.' + k, f) + '</div>'
        + (opt.r ? '' : '<button type="button" class="exd-x" data-x="' + esc(p + '.' + k) + '" aria-label="Remove ' + esc(label(f)) + '">\u2715</button>') + '</div>';
    });
    if(missing.length) h += '<div class="exd-add"><select class="exd-addf" data-p="' + esc(p) + '" aria-label="Add a part"><option value="">+ Add\u2026</option>'
      + missing.map(function(f){ return '<option value="' + esc(f[0]) + '">' + esc(label(f)) + '</option>'; }).join('') + '</select></div>';
    return flat ? h : '<div class="exd-o" data-t="' + esc(typeof t === 'string' ? t : '') + '">' + h + '</div>';
  }
  function valHTML(v, t, p, f){
    var opt = (f && f[2]) || {};
    if(typeof t === 'string' && U[t]){
      var form = utype(t, v), ut = U[t][form === 'b' ? 1 : 0], other = form === 'b' ? 'a' : 'b';
      var conv = (t === 'allC' || t === 'allE' ? (form === 'a' ? 'Pick some instead' : 'All of them') : t === 'sl' ? (form === 'a' ? 'More than one' : '') : (typeof U[t][1] === 'object' && U[t][1].l) ? (form === 'a' ? '+ Another (a list)' : '') : (form === 'a' ? 'More\u2026' : ''));
      return valHTML(v, ut, p, f) + (conv ? '<div class="exd-add"><button type="button" class="exd-conv" data-p="' + esc(p) + '" data-u="' + esc(t) + '" data-to="' + other + '">' + esc(conv) + '</button></div>' : '');
    }
    if(typeof t === 'object' && t.l) return listHTML(v || [], t, p);
    if(typeof t === 'object' && t.e) return '<select data-p="' + esc(p) + '" data-k="enum">' + t.e.map(function(x){ return '<option' + (x === v ? ' selected' : '') + '>' + esc(x) + '</option>'; }).join('') + '</select>';
    if(typeof t === 'object' && 'k' in t) return '<span class="exd-hint">' + esc(String(t.k)) + '</span>';
    if(typeof t === 'object' && t.map) return mapHTML(v || {}, p, opt);
    if(T[t]) return objHTML(v || {}, t, p);
    var m = opt.m ? ' maxlength="' + opt.m + '"' : '';
    if(t === 'txt') return '<textarea data-p="' + esc(p) + '" data-k="str"' + m + ' rows="2">' + esc(v) + '</textarea>';
    if(t === 'int') return '<input type="number" min="1" step="1" data-p="' + esc(p) + '" data-k="int" value="' + esc(v) + '">';
    if(t === 'bool') return '<select data-p="' + esc(p) + '" data-k="bool"><option value="1" selected>Yes</option></select>';
    if(t === 'bool3') return '<select data-p="' + esc(p) + '" data-k="bool3"><option value="1"' + (v === true ? ' selected' : '') + '>Yes</option><option value="0"' + (v === false ? ' selected' : '') + '>No</option></select>';
    var dl = {node:'exd-nodes', chip:'exd-chips', ref:'exd-refs', place:'exd-places', claimref:'exd-claims', any:'exd-claims'}[t];
    var nm = (t === 'node' || t === 'claimref') ? nameLine(v, NODEN) : t === 'chip' ? nameLine(v, CHIPN) : '';
    return '<input type="text" data-p="' + esc(p) + '" data-k="str" data-t="' + esc(t) + '"' + m + (dl ? ' list="' + dl + '"' : '') + ' value="' + esc(v) + '" autocomplete="off" spellcheck="' + (t === 'str' || t === 'txt' ? 'true' : 'false') + '">' + nm;
  }
  function nameLine(v, N){ if(!v) return '<div class="exd-nm"></div>'; return '<div class="exd-nm' + (N[v] == null ? ' miss' : '') + '">' + (N[v] == null ? 'Not on this page' : esc(N[v])) + '</div>'; }
  function scalarList(t){ return typeof t === 'string' && !T[t] && !U[t]; }
  function listHTML(v, t, p){
    var it = t.l;
    if(scalarList(it)){
      var N = it === 'chip' ? CHIPN : (it === 'node' || it === 'claimref') ? NODEN : null;
      var dl = {node:'exd-nodes', chip:'exd-chips', claimref:'exd-claims', id:'exd-refs'}[it] || '';
      return '<div class="exd-toks" data-p="' + esc(p) + '">' + v.map(function(x, i){
          return '<span class="exd-tok' + (N && N[x] == null ? ' miss' : '') + '" title="' + esc(N && N[x] != null ? N[x] : x) + '">' + esc(N && N[x] != null ? N[x] : x)
            + (i ? '<button type="button" class="exd-tl" data-p="' + esc(p + '.' + i) + '" aria-label="Move left">\u2039</button>' : '')
            + '<button type="button" class="exd-td" data-p="' + esc(p + '.' + i) + '" aria-label="Remove">\u2715</button></span>'; }).join('')
        + '<input type="text" class="exd-tokin" data-p="' + esc(p) + '"' + (dl ? ' list="' + dl + '"' : '') + ' placeholder="+ add (Enter)" autocomplete="off" spellcheck="false"></div>';
    }
    var h = '<div class="exd-l" data-p="' + esc(p) + '">';
    v.forEach(function(x, i){
      var ip = p + '.' + i, ot = resolve(it, x), isOpen = ED.opened && ED.opened[ip];
      h += '<div class="exd-it' + (isOpen ? ' open' : '') + '" data-p="' + esc(ip) + '"><div class="exd-ih" data-p="' + esc(ip) + '"><span class="exd-it-t">' + esc(summary(x, it, i)) + '</span>'
        + (i ? '<button type="button" class="exd-mv" data-p="' + esc(ip) + '" data-d="-1" aria-label="Move up">\u2191</button>' : '')
        + (i < v.length - 1 ? '<button type="button" class="exd-mv" data-p="' + esc(ip) + '" data-d="1" aria-label="Move down">\u2193</button>' : '')
        + '<button type="button" class="exd-del" data-p="' + esc(ip) + '" aria-label="Remove">\u2715</button></div><div class="exd-ib">'
        + (isOpen ? valHTML(x, it, ip, null) : '') + '</div></div>';
    });
    return h + '<div class="exd-add"><button type="button" class="exd-ladd" data-p="' + esc(p) + '" data-t="' + esc(typeof it === 'string' ? it : '') + '">+ ' + esc(NAMES[it] || 'Add') + '</button></div></div>';
  }
  function summary(x, t, i){
    if(typeof x === 'string') return (i + 1) + '. ' + (NODEN[x] != null && (t === 'cardU' || t === 'node') ? NODEN[x] : x || '(empty)');
    if(Array.isArray(x)) return (i + 1) + '. ' + x.length + ' items';
    var s = x && (x.title || x.label || x.text || x.name || x.if || (x.card && (NODEN[x.card] || x.card)) || (x.element && (CHIPN[x.element] || x.element)) || (x.defense && (NODEN[x.defense] || x.defense)) || x.id
      || (x.left && x.right && x.left.label + ' / ' + x.right.label));
    return (i + 1) + '. ' + (s ? String(s).replace(/<[^>]*>/g, '') : (NAMES[t] || 'Item'));
  }
  function mapHTML(v, p, opt){
    var ks = Object.keys(v);
    return '<div class="exd-l" data-p="' + esc(p) + '">' + ks.map(function(k){
        return '<div class="exd-r"><label>' + esc(CHIPN[k] != null ? CHIPN[k] : k) + '</label><div class="exd-v"><input type="text" data-p="' + esc(p + '.' + k) + '" data-k="str" maxlength="' + (opt.m || 80) + '" value="' + esc(v[k]) + '"></div>'
          + '<button type="button" class="exd-x" data-x="' + esc(p + '.' + k) + '" aria-label="Remove">\u2715</button></div>'; }).join('')
      + '<div class="exd-add"><input type="text" class="exd-mapk" data-p="' + esc(p) + '" list="exd-chips" placeholder="+ element chip (Enter)" autocomplete="off" spellcheck="false"></div></div>';
  }

  // re-draw just the part at path p (its row), keeping what else is open
  function redraw(p){
    if(p === '' || p.split('.').length <= 2){ draw(); return; }
    var row = ED.el.querySelector('.exd-r[data-p="' + cssq(p) + '"]');
    if(row){
      var q = parent(p), pt = typeAt(q.o === ED.m ? '' : p.slice(0, p.lastIndexOf('.')));
      var f = pt && T[pt] ? spec(pt, q.k) : null;
      if(f){ row.querySelector('.exd-v').innerHTML = valHTML(at(p), f[1], p, f); fillRefs(); return; }
    }
    var it = ED.el.querySelector('.exd-it[data-p="' + cssq(p) + '"]');
    if(it){ var lt = typeAt(p); it.querySelector('.exd-ib').innerHTML = valHTML(at(p), lt, p, null); fillRefs(); return; }
    redraw(p.slice(0, p.lastIndexOf('.')));
  }
  function redrawObj(p){
    // an object's own rows (a part added or taken away): its row in its parent, or its list item
    var it = ED.el.querySelector('.exd-it[data-p="' + cssq(p) + '"]');
    if(it){ it.querySelector('.exd-ib').innerHTML = valHTML(at(p), typeAt(p), p, null); fillRefs(); return; }
    if(p.split('.').length <= 2){ draw(); return; }
    redraw(p);
  }
  function cssq(s){ return String(s).replace(/["\\]/g, '\\$&'); }

  function onClick(e){
    var b = e.target.closest('button'); if(!b){ var ih = e.target.closest('.exd-ih'); if(ih) toggleItem(ih.getAttribute('data-p')); return; }
    var p = b.getAttribute('data-p');
    if(b.classList.contains('exd-save')) return save();
    if(b.classList.contains('exd-cancel')) return cancel();
    if(b.classList.contains('exd-claude')) return askClaude();
    if(b.classList.contains('exd-jsonb')) return toggleJson();
    if(b.classList.contains('exd-offb')){ if(!window.confirm('Turn Exam Mode off on this page? Save to keep it off.')) return; ED.m = null; touched(); draw(); return; }
    if(b.classList.contains('exd-onb')){ ED.m = {claims: [emptyOf('claim')]}; ED.ci = 0; touched(); draw(); return; }
    if(b.classList.contains('exd-ct')){ ED.ci = +b.getAttribute('data-ci'); draw(); return; }
    if(b.classList.contains('exd-cadd')){ ED.m.claims.push(emptyOf('claim')); ED.ci = ED.m.claims.length - 1; touched(); draw(); return; }
    if(b.classList.contains('exd-cdel')){ if(ED.m.claims.length > 1 ? !window.confirm('Remove this claim from Exam Mode?') : !window.confirm('Remove the only claim? Exam Mode needs at least one; Turn off removes it.')) return;
      if(ED.m.claims.length === 1) return; ED.m.claims.splice(ED.ci, 1); ED.ci = Math.max(0, ED.ci - 1); touched(); draw(); return; }
    if(b.classList.contains('exd-cmv')){ var d = +b.getAttribute('data-d'), j = ED.ci + d, cl = ED.m.claims; if(j < 0 || j >= cl.length) return;
      var t0 = cl[ED.ci]; cl[ED.ci] = cl[j]; cl[j] = t0; ED.ci = j; touched(); draw(); return; }
    if(b.classList.contains('exd-x')){ var px = b.getAttribute('data-x'), q = parent(px); delete q.o[q.k]; touched(); redrawObj(px.slice(0, px.lastIndexOf('.'))); return; }
    if(b.classList.contains('exd-ladd')){ var L = at(p), lt = typeAt(p); var it = lt && lt.l; if(!L){ setAt(p, []); L = at(p); }
      if(lt && lt.max && L.length >= lt.max){ msg('At most ' + lt.max + ' here.'); return; }
      L.push(emptyOf(it)); ED.opened = ED.opened || {}; ED.opened[p + '.' + (L.length - 1)] = 1; touched(); redraw(p); return; }
    if(b.classList.contains('exd-del')){ var q2 = parent(p); q2.o.splice(+q2.k, 1); shiftOpen(p, -1); touched(); redraw(p.slice(0, p.lastIndexOf('.'))); return; }
    if(b.classList.contains('exd-mv')){ var q3 = parent(p), i = +q3.k, j2 = i + (+b.getAttribute('data-d')); if(j2 < 0 || j2 >= q3.o.length) return;
      var t1 = q3.o[i]; q3.o[i] = q3.o[j2]; q3.o[j2] = t1; swapOpen(p, j2); touched(); redraw(p.slice(0, p.lastIndexOf('.'))); return; }
    if(b.classList.contains('exd-td')){ var q4 = parent(p); q4.o.splice(+q4.k, 1); touched(); redraw(p.slice(0, p.lastIndexOf('.'))); return; }
    if(b.classList.contains('exd-tl')){ var q5 = parent(p), k5 = +q5.k, t5 = q5.o[k5]; q5.o[k5] = q5.o[k5 - 1]; q5.o[k5 - 1] = t5; touched(); redraw(p.slice(0, p.lastIndexOf('.'))); return; }
    if(b.classList.contains('exd-conv')){ conv(p, b.getAttribute('data-u'), b.getAttribute('data-to')); return; }
  }
  function toggleItem(p){
    ED.opened = ED.opened || {};
    var it = ED.el.querySelector('.exd-it[data-p="' + cssq(p) + '"]'); if(!it) return;
    var on = !it.classList.contains('open'); it.classList.toggle('open', on);
    if(on){ ED.opened[p] = 1; it.querySelector('.exd-ib').innerHTML = valHTML(at(p), typeAt(p), p, null); fillRefs(); }
    else delete ED.opened[p];
  }
  function shiftOpen(p){ var pre = p.slice(0, p.lastIndexOf('.') + 1), n = +p.slice(p.lastIndexOf('.') + 1), o = ED.opened || {}, nx = {};
    Object.keys(o).forEach(function(k){ if(k.indexOf(pre) !== 0){ nx[k] = 1; return; } var rest = k.slice(pre.length), dot = rest.indexOf('.'), j = +(dot < 0 ? rest : rest.slice(0, dot));
      if(j === n) return; nx[pre + (j > n ? j - 1 : j) + (dot < 0 ? '' : rest.slice(dot))] = 1; }); ED.opened = nx; }
  function swapOpen(p, j){ var pre = p.slice(0, p.lastIndexOf('.') + 1), i = +p.slice(p.lastIndexOf('.') + 1), o = ED.opened || {}, nx = {};
    Object.keys(o).forEach(function(k){ if(k.indexOf(pre) !== 0){ nx[k] = 1; return; } var rest = k.slice(pre.length), dot = rest.indexOf('.'), x = +(dot < 0 ? rest : rest.slice(0, dot));
      nx[pre + (x === i ? j : x === j ? i : x) + (dot < 0 ? '' : rest.slice(dot))] = 1; }); ED.opened = nx; }
  function conv(p, u, to){
    var v = at(p), d = U[u], nv;
    if('k' in Object(d[0])) nv = to === 'b' ? [] : d[0].k;
    else if(typeof d[1] === 'object' && d[1].l) nv = to === 'b' ? (v == null || v === '' ? [] : [v]) : (Array.isArray(v) && v.length ? v[0] : emptyOf(d[0]));
    else if(to === 'b'){ var key = T[d[1]][0][0]; nv = {}; nv[key] = v; }
    else nv = v && typeof v === 'object' ? v[T[d[1]][0][0]] : v;
    setAt(p, nv); touched(); redraw(p);
  }
  function onInput(e){
    var el = e.target, p = el.getAttribute('data-p'); if(!p || el.classList.contains('exd-tokin') || el.classList.contains('exd-mapk')) return;
    if(p === '#json'){ touched(); return; }
    if(el.getAttribute('data-k') === 'str'){ setAt(p, el.value); touched(); var nm = el.parentNode.querySelector(':scope > .exd-nm'), t = el.getAttribute('data-t');
      if(nm && (t === 'node' || t === 'chip' || t === 'claimref')){ var N = t === 'chip' ? CHIPN : NODEN; nm.className = 'exd-nm' + (el.value && N[el.value] == null ? ' miss' : ''); nm.textContent = !el.value ? '' : N[el.value] == null ? 'Not on this page' : N[el.value]; } }
    if(el.getAttribute('data-k') === 'int'){ setAt(p, el.value === '' ? 0 : Math.round(+el.value)); touched(); }
  }
  function onChange(e){
    var el = e.target, p = el.getAttribute('data-p');
    if(el.classList.contains('exd-csel')){ ED.ci = +el.value; draw(); return; }
    if(el.classList.contains('exd-input')){ if(!ED.m) return; if(el.value) ED.m.input = el.value; else delete ED.m.input; touched(); return; }
    if(el.classList.contains('exd-addf')){ var k = el.value; if(!k) return; var o = at(p), t = typeAt(p), f = spec(t, k); if(!f) return;
      o[k] = emptyOf(f[1]); touched(); redrawObj(p); return; }
    var kd = el.getAttribute('data-k');
    if(kd === 'enum'){ setAt(p, el.value); touched(); if(/\.kind$/.test(p)) redrawObj(p.slice(0, p.lastIndexOf('.'))); return; }
    if(kd === 'bool'){ setAt(p, true); touched(); return; }
    if(kd === 'bool3'){ setAt(p, el.value === '1'); touched(); return; }
    if(kd === 'str' && /^claims\.\d+\.(card|title)$/.test(p || '')){ var s = ED.el.querySelector('.exd-ct.on span'); if(s) s.textContent = claimName(at(p.replace(/\.(card|title)$/, '')), ED.ci); }
  }
  function onKey(e){
    var el = e.target;
    if(e.key !== 'Enter') return;
    if(el.classList.contains('exd-tokin')){ e.preventDefault(); var v = el.value.trim(); if(!v) return; var p = el.getAttribute('data-p'), L = at(p); if(!L){ setAt(p, []); L = at(p); }
      L.push(v); touched(); redraw(p); var ni = ED.el.querySelector('.exd-tokin[data-p="' + cssq(p) + '"]'); if(ni) ni.focus(); return; }
    if(el.classList.contains('exd-mapk')){ e.preventDefault(); var k = el.value.trim(); if(!k) return; var pm = el.getAttribute('data-p'), M = at(pm); if(!(k in M)) M[k] = ''; touched(); redraw(pm); return; }
    if((e.metaKey || e.ctrlKey)) { e.preventDefault(); save(); }
  }
  // Escape closes it wherever focus is (WebKit leaves a clicked button unfocused, so the key may come from the page itself)
  document.addEventListener('keydown', function(e){
    if(!ED.open || e.key !== 'Escape') return;
    if(MENU && MENU.classList.contains('show')) return;
    e.stopPropagation(); e.preventDefault(); cancel();
  }, true);
  function toggleJson(){
    if(ED.json){
      var ta = ED.el.querySelector('.exd-json'), txt = ta.value.trim(), v;
      try{ v = txt ? JSON.parse(txt) : null; }catch(err){ msg('That is not valid JSON: ' + esc(err.message)); return; }
      if(v && Array.isArray(v)) v = {claims: v};
      if(v && (typeof v !== 'object' || !Array.isArray(v.claims))){ msg('The setup is {claims: [\u2026], input?}.'); return; }
      ED.m = v; ED.ci = 0; msg('');
    }
    ED.json = !ED.json; draw();
  }

  /* ── checking: the same shapes exam_mode.check accepts (ids, lengths, required parts); the fold checks the rest again ── */
  function check(){
    var errs = [];
    if(!ED.m) return errs;
    if(!ED.m.claims.length) errs.push(['', 'Add at least one claim, or Turn off.']);
    var seen = {};
    ED.m.claims.forEach(function(c, i){
      if(c.card && seen[c.card]) errs.push(['claims.' + i + '.card', 'Two claims use the same card.']); seen[c.card] = 1;
      walk(c, 'claim', 'claims.' + i, errs);
    });
    return errs;
  }
  function walk(v, t, p, errs){
    if(typeof t === 'string' && U[t]){ var form = utype(t, v); return walk(v, U[t][form === 'b' ? 1 : 0], p, errs); }
    if(typeof t === 'object' && t.l){
      if(!Array.isArray(v)) return errs.push([p, 'Should be a list.']);
      if(t.min && v.length < t.min) errs.push([p, 'Needs at least ' + t.min + '.']);
      if(t.max && v.length > t.max) errs.push([p, 'At most ' + t.max + '.']);
      if(scalarList(t.l) && new Set(v).size !== v.length && t.l === 'chip') errs.push([p, 'Lists a chip twice.']);
      v.forEach(function(x, i){ walk(x, t.l, p + '.' + i, errs); });
      return;
    }
    if(typeof t === 'object' && t.e){ if(t.e.indexOf(v) < 0) errs.push([p, 'Pick one of ' + t.e.join(', ') + '.']); return; }
    if(typeof t === 'object' && 'k' in t) return;
    if(typeof t === 'object' && t.map){ Object.keys(v || {}).forEach(function(k){ if(!String(v[k] || '').trim()) errs.push([p + '.' + k, 'Give a label.']); }); return; }
    if(T[t]){
      if(!v || typeof v !== 'object' || Array.isArray(v)) return errs.push([p, 'Missing.']);
      T[t].forEach(function(f){
        var k = f[0], o = f[2] || {};
        if(!(k in v)){ if(o.r) errs.push([p + '.' + k, 'Needed.']); return; }
        walk(v[k], f[1], p + '.' + k, errs);
        if(o.m && typeof v[k] === 'string' && v[k].length > o.m) errs.push([p + '.' + k, 'At most ' + o.m + ' characters.']);
      });
      Object.keys(v).forEach(function(k){ if(!spec(t, k)) errs.push([p + '.' + k, 'Not a part of a ' + (NAMES[t] || t).toLowerCase() + '.']); });
      return;
    }
    if(t === 'int'){ if(!(v >= 1 && Math.round(v) === v)) errs.push([p, 'A whole number, 1 or more.']); return; }
    if(t === 'bool'){ if(v !== true) errs.push([p, 'Yes or left out.']); return; }
    if(t === 'bool3'){ if(typeof v !== 'boolean') errs.push([p, 'Yes or No.']); return; }
    if(typeof v !== 'string' || (!v.trim() && !/\.group$/.test(p))){ errs.push([p, 'Fill this in.']); return; }
    if(t === 'node' && NODEN[v] == null) errs.push([p, 'No card ' + v + ' on this page.']);
    if(t === 'chip' && CHIPN[v] == null) errs.push([p, 'No chip ' + v + ' on this page.']);
    if(t === 'id' && !/^[A-Za-z0-9_.-]{1,60}$/.test(v)) errs.push([p, 'Ids are 1\u201360 letters, digits, . _ or -.']);
  }
  function pathName(p){
    var ks = p.split('.'), out = [], o = ED.m;
    ks.forEach(function(k, i){ o = o == null ? null : o[k];
      if(i === 0) return;
      if(i === 1){ out.push('Claim ' + (+k + 1) + ' (' + claimName(ED.m.claims[+k], +k) + ')'); return; }
      out.push(/^\d+$/.test(k) ? '#' + (+k + 1) : k.replace(/_/g, ' ')); });
    return out.join(' \u203a ');
  }
  function showErrs(errs){
    var h = '<b>Not saved \u2014 ' + errs.length + ' thing' + (errs.length === 1 ? '' : 's') + ' to fix:</b><ul>' + errs.slice(0, 12).map(function(e){
      return '<li>' + esc(pathName(e[0])) + ': ' + esc(e[1]) + '</li>'; }).join('') + '</ul>';
    msg(h);
    ED.el.querySelectorAll('.exd-bad').forEach(function(x){ x.classList.remove('exd-bad'); });
    errs.forEach(function(e){ var a = '[data-p="' + cssq(e[0]) + '"]', x = ED.el.querySelector('input' + a + ',textarea' + a + ',select' + a + ',.exd-toks' + a) || ED.el.querySelector(a);
      if(x) x.classList.add('exd-bad'); });
    var c0 = /^claims\.(\d+)/.exec(errs[0][0]); if(c0 && +c0[1] !== ED.ci){ ED.ci = +c0[1]; draw(); showErrs(errs); }
  }
  function save(){
    if(ED.json){ toggleJson(); if(ED.json) return; }
    var errs = check(); if(errs.length){ showErrs(errs); return; }
    var E = window._altoEdit;
    if(!E || !E.change){ msg('Turn on editing first (\u270e).'); return; }
    var v = ED.m ? clone(ED.m) : null;
    if(v && !v.input) delete v.input;
    var ok = E.change('ex|exam', v);
    if(ok === false && !same(v, CUR)){ msg('Could not save here: is this your own page, signed in?'); return; }
    CUR = clone(v); ED.dirty = false;
    msg('Saved. The Exam panel shows these changes once the page is rebuilt. <button type="button" class="exd-claude">' + STAR + ' Rebuild with Claude</button>', true);
  }

  /* ── Exam Mode with Claude ── */
  function claudeText(){
    return 'Set up or change Exam Mode on it with Alto\u2019s set_exam_mode tool. Fold in any Exam Mode changes I made on the page first (get_timeline does), '
      + 'then ask me which claims, elements, defenses or other parts I want, from my own notes.';
  }
  function askClaude(){
    var go = function(){ if(window._altoAskClaude) window._altoAskClaude(claudeText()); else if(window._altoEditTimeline) window._altoEditTimeline(); };
    if(ED.dirty && !window.confirm('Your unsaved Exam Mode changes stay here unsaved. Open Claude anyway?')) return;
    go();
  }
  // The star's choices (the edit pill, and the editing bar's star): everything else, or Exam Mode. go(text) opens Claude; null = the usual prompt.
  var MENU = null;
  window._altoClaudeMenu = function(anchor, go){
    if(!MENU){ MENU = document.createElement('div'); MENU.id = 'aed-exmenu'; MENU.setAttribute('role', 'menu'); document.body.appendChild(MENU);
      document.addEventListener('click', function(e){ if(MENU.classList.contains('show') && !MENU.contains(e.target) && !(MENU._a && MENU._a.contains(e.target))) MENU.classList.remove('show'); }, true);
      MENU.addEventListener('keydown', function(e){ if(e.key === 'Escape'){ e.stopPropagation(); MENU.classList.remove('show'); try{ MENU._a.focus(); }catch(_){} } }); }
    if(MENU.classList.contains('show') && MENU._a === anchor){ MENU.classList.remove('show'); return true; }
    MENU.innerHTML = '<button type="button" role="menuitem" data-m="all">Edit with Claude<small>Notes, cards, anything bigger</small></button>'
      + '<button type="button" role="menuitem" data-m="exam">Exam Mode with Claude<small>Set up or change claims and their trees</small></button>';
    MENU._a = anchor;
    MENU.onclick = function(e){ var b = e.target.closest('button'); if(!b) return; MENU.classList.remove('show'); go(b.getAttribute('data-m') === 'exam' ? claudeText() : null); };
    MENU.classList.add('show');
    var r = anchor.getBoundingClientRect(), w = MENU.offsetWidth, h = MENU.offsetHeight;
    var left = Math.max(8, Math.min(innerWidth - w - 8, r.right - w)), top = r.top - h - 44 < 8 ? r.bottom + 8 : r.top - h - 44;      // clear of the button's own tooltip
    MENU.style.left = left + 'px'; MENU.style.top = top + 'px';
    try{ MENU.querySelector('button').focus(); }catch(_){}
    return true;
  };

  /* ── the hint in the Notes panel: where Exam Mode is set up ── */
  var HK = 'alto-exhint-x';
  function hint(){
    var np = document.getElementById('notes-panel'); if(!np) return;
    var ok = window._altoManual && window._altoManual.canEdit && window._altoManual.canEdit(), gone = false;
    try{ gone = localStorage.getItem(HK) === '1'; }catch(e){}
    var h = document.getElementById('aed-exhint');
    var want = !!ok && !gone && np.classList.contains('open');
    if(!want){ if(h && h.classList.contains('show')) h.classList.remove('show'); return; }
    if(!h){
      h = document.createElement('div'); h.id = 'aed-exhint'; h.setAttribute('role', 'note');
      h.innerHTML = PHONE
        ? '<b>Exam Mode</b> is set up from <b>\u270e Edit this page</b> at the foot of a page: tap it, then <b>Exam</b>. <button type="button" class="exh-x" aria-label="Hide this hint">\u2715</button>'
        : '<b>Exam Mode</b> is set up from the Edit toggle at the bottom right: <b>\u270e</b> then <b>Exam</b> to set it up yourself, or <b>' + STAR + '</b> then <b>Exam Mode with Claude</b>. '
          + '<button type="button" class="exh-go">Show me</button><button type="button" class="exh-x" aria-label="Hide this hint">\u2715</button>';
      h.addEventListener('click', function(e){
        if(e.target.closest('.exh-x')){ try{ localStorage.setItem(HK, '1'); }catch(_){} h.classList.remove('show'); return; }
        if(e.target.closest('.exh-go')){ var t = document.querySelector('#alto-edit-exit .ee-exam') || document.getElementById('alto-edit-pill');
          if(t){ t.classList.remove('exh-pulse'); void t.offsetWidth; t.classList.add('exh-pulse'); setTimeout(function(){ t.classList.remove('exh-pulse'); }, 3400); } }
      });
      // under the Notes | Freewrite | Exam switch (freewrite.py's #fw-seg), else under the panel's header
      var after = np.querySelector('#fw-seg') || np.querySelector('#notes-header');
      if(after) after.insertAdjacentElement('afterend', h); else np.appendChild(h);
    }
    if(!h.classList.contains('show')) h.classList.add('show');
  }
  function watchNotes(){
    var np = document.getElementById('notes-panel'); if(!np){ setTimeout(watchNotes, 800); return; }
    new MutationObserver(function(){ hint(); }).observe(np, {attributes: true, attributeFilter: ['class']});
    hint();
  }
  window.addEventListener('alto-auth', function(){ setTimeout(hint, 0); });
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watchNotes); else watchNotes();
  setTimeout(hint, 1700);

  window._altoExed = {btn: '<button type="button" class="ee-h ee-exam" title="Exam Mode: set up claims and their trees" aria-label="Exam Mode">Exam</button>', open: open, close: close, sync: function(){ if(ED.open && !ED.dirty) load(); }, isOpen: function(){ return ED.open; },
                          model: function(){ return clone(ED.m); }, check: function(){ return check(); }, claudeText: claudeText};
})();
</script>"""
