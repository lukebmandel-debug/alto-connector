"""Met / Not met: a section drawn as two columns of circumstances, each followed
by the chips of the cases (or any axis) that show it.

  Section.columns = {"met": [{text, chips?: [axis-value or entity ids]}, ...],
                     "not_met": [{text, chips?}, ...],
                     "met_label"?, "not_met_label"?}      # default "Met" / "Not met"
  one of tree / cards / quiz / photos / figures / columns per section

The columns stand side by side where there is room, stack on a narrow page, and
print side by side. Chips are the tree steps' chips (subtree.py): each in its
own axis's look, each opening its page; an id that is not a chip of the page is
left off with a warning.

Build path: brief._check_sections → check_columns; sanitize → sanitize_columns;
builder → prepare (a hidden .amc-slot at the end of the section's text holding
the words, so search finds them; the data) → block (data + drawing script).
Manual edit mode leaves the block as it is (the section's heading and text stay
editable).
"""
from __future__ import annotations

from .sanitize import js_json

SIDES = (("met", "met_label", "Met"), ("not_met", "not_met_label", "Not met"))
KEYS = {"met", "not_met", "met_label", "not_met_label"}
MAX_ITEMS = 30
MAX_TEXT = 1000
MAX_LABEL = 60


def _err(msg):
    from .brief import BriefError
    return BriefError(msg)


def check_columns(cl, what: str) -> None:
    from .subtree import check_chips
    shape = "{met: [{text, chips?}], not_met: [{text, chips?}], met_label?, not_met_label?}"
    if not isinstance(cl, dict) or set(cl) - KEYS:
        raise _err(f"{what}: `columns` is {shape}")
    total = 0
    for side, label, _ in SIDES:
        if not isinstance(cl.get(label, ""), str) or len(cl.get(label, "")) > MAX_LABEL:
            raise _err(f"{what}: {label} must be text of at most {MAX_LABEL} characters")
        items = cl.get(side, [])
        if not isinstance(items, list) or len(items) > MAX_ITEMS:
            raise _err(f"{what}: columns.{side} must be a list of at most {MAX_ITEMS} items")
        for j, x in enumerate(items):
            w = f"{what} {side} item {j + 1}"
            if not isinstance(x, dict) or set(x) - {"text", "chips"}:
                raise _err(f"{w}: an item is {{text, chips?}}")
            t = x.get("text")
            if not isinstance(t, str) or not t.strip():
                raise _err(f"{w}: needs text")
            if len(t) > MAX_TEXT:
                raise _err(f"{w}: text is longer than {MAX_TEXT} characters")
            check_chips(x.get("chips"), w)
        total += len(items)
    if not total:
        raise _err(f"{what}: columns needs at least one item")


def sanitize_columns(cl, chip_types: dict, what: str) -> list:
    """Plain text everywhere, chips resolved to [type, id]. In place; returns warnings."""
    from .sanitize import plain_text
    from .subtree import resolve_chips
    warnings = []
    for side, label, _ in SIDES:
        if label in cl:
            cl[label] = plain_text(cl[label] or "").strip()
        for j, x in enumerate(cl.get(side) or []):
            x["text"] = plain_text(x.get("text") or "").strip()
            if "chips" in x:
                x["chips"], w = resolve_chips(x["chips"], chip_types, f"{what} {side} item {j + 1}")
                warnings.extend(w)
    return warnings


def _compact(cl) -> list:
    out = []
    for side, label, default in SIDES:
        items = [{"t": x["text"], **({"q": x["chips"]} if x.get("chips") else {})}
                 for x in cl.get(side) or [] if x.get("text")]
        out.append({"s": side, "h": cl.get(label) or default, "n": items})
    return out


def prepare(b, nodes) -> dict:
    from .sanitize import esc
    from .study import _all_sections
    reg = {}
    for owner, secs in _all_sections(b, nodes):
        for i, s in enumerate(secs or []):
            cl = getattr(s, "columns", None)
            if not cl:
                continue
            key = f"{owner}-{i}"
            cols = _compact(cl)
            words = " · ".join(x["t"] for c in cols for x in c["n"])
            s.t = (s.t or "") + f'<span class="amc-slot" data-amc="{key}" hidden>{esc(words)}</span>'
            reg[key] = cols
    return reg


CSS = r"""<style id="alto-mc-css">
  .amc{display:flex;flex-wrap:wrap;gap:12px;align-items:stretch;margin:16px 0 6px;color:var(--text);-webkit-user-select:text;user-select:text;}
  .amc-col{flex:1 1 270px;min-width:0;box-sizing:border-box;border:1px solid var(--border);border-radius:14px;padding:0 16px 8px;
    background:color-mix(in srgb,var(--surface) 55%,transparent);--amc-tone:#16a34a;}
  .amc-col.not_met{--amc-tone:#dc2626;}
  html.dark .amc-col{--amc-tone:#4ade80;} html.dark .amc-col.not_met{--amc-tone:#f87171;}
  .amc-h{display:flex;align-items:center;gap:7px;padding:11px 0 9px;font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;
    color:var(--amc-tone);border-bottom:2px solid var(--amc-tone);}
  .amc ul{list-style:none;margin:0;padding:0;}
  .amc li{margin:0;padding:10px 0;font-size:14.5px;line-height:1.55;overflow-wrap:anywhere;}
  .amc li+li{border-top:1px solid var(--border);}
  .amc .adt-cases{margin-top:6px;}
  @media print{ .amc{flex-wrap:nowrap;gap:10px;} .amc-col{flex:1 1 0;background:none;} .amc li{break-inside:avoid;page-break-inside:avoid;} .amc-h{break-after:avoid;} }
</style>"""

JS = r"""<script id="alto-mc">
(function(){
  var D = window._ALTO_MC || {};
  function el(t, c, x){ var e = document.createElement(t); if(c) e.className = c; if(x != null) e.textContent = x; return e; }
  function box(key){
    var d = D[key]; if(!d) return null;
    var b = el('div', 'amc'); b.setAttribute('data-amc-key', key);
    d.forEach(function(c){
      if(!c.n.length) return;
      var col = el('div', 'amc-col ' + c.s); col.appendChild(el('div', 'amc-h', (c.s === 'met' ? '✓ ' : '✕ ') + c.h));
      var ul = el('ul');
      c.n.forEach(function(x){ var li = el('li'); li.appendChild(el('div', 'amc-t', x.t));
        var r = x.q && window._altoChips && window._altoChips.el(x.q); if(r) li.appendChild(r); ul.appendChild(li); });
      col.appendChild(ul); b.appendChild(col);
    });
    b.addEventListener('click', function(e){ if(window._altoChips) window._altoChips.click(e); });
    b.addEventListener('keydown', function(e){ if((e.key === 'Enter' || e.key === ' ') && window._altoChips) window._altoChips.click(e); });
    return b;
  }
  function render(slot){
    var b = box(slot.getAttribute('data-amc')), p = slot.parentNode; if(!p || !b) return;
    var host = p.tagName === 'P' ? p : null;
    if(host && host.parentNode){ host.parentNode.insertBefore(b, host.nextSibling); p.removeChild(slot);
      if(!host.textContent.trim() && !host.querySelector('img,svg,.aed-k')) host.parentNode.removeChild(host); }
    else p.replaceChild(b, slot);
  }
  function scan(){ var s = document.querySelectorAll('.amc-slot[data-amc]'); for(var i = 0; i < s.length; i++){ try{ render(s[i]); }catch(e){ if(window.console) console.warn('alto columns', e); } } }
  var q = false;
  function soon(){ if(q) return; q = true; Promise.resolve().then(function(){ q = false; scan(); }); }
  function watch(){
    var mo = new MutationObserver(function(ms){ for(var i = 0; i < ms.length; i++){ var a = ms[i].addedNodes;
      for(var j = 0; j < a.length; j++){ var x = a[j]; if(x.nodeType === 1 && (x.classList.contains('amc-slot') || x.querySelector('.amc-slot'))){ soon(); return; } } } });
    var dp = document.getElementById('detail-page') || document.getElementById('detail-content');
    if(dp) mo.observe(dp, {childList: true, subtree: true});
    mo.observe(document.body, {childList: true}); scan();
  }
  if(document.body) watch(); else document.addEventListener('DOMContentLoaded', watch);
})();
</script>"""


def block(reg: dict) -> str:
    """Nothing on a page without columns (edit mode cannot add one)."""
    if not reg:
        return ""
    data = js_json(reg, separators=(",", ":"))
    return f'<script id="alto-mc-data">window._ALTO_MC={data};</script>\n' + CSS + "\n" + JS + "\n"
