"""The homepage's look (item 15, Luke's answers 1C 2B 3B 4C 5C 6A 7A 8A; Art's spec ORG/notes-art-homepage-spec.md).

What this builds, on top of home_template.html (which is frozen, so everything is spliced in by pages.build_home):
  Q2B  the big faded format symbol stays, and the title is kept clear of it (a reserved zone beside it, never under it);
  Q3B  the strip across a card is the timeline's own unit colours: one equal segment per unit, at most seven, a single
       unit solid, none known = one segment in the format's accent; in the dark theme the same hues a tenth dimmer;
  Q7A  a phone shows the cards two to a row (three on a tablet), smaller: the title, the symbol and the same buttons;
  Q8A  the Classic | Retro switch: the page keeps the choice (backgrounds.head_block(..., retro=True)) and the Retro look
       for this page is retro.HOME_CSS, carried by the hosted Retro script like every other format's.
Left as they were: the card buttons and the ⋯ (Q1C), the corner controls on a computer (Q4C), the New / project
flow (Q5C). Q6A (a bin icon) is held and not built.
"""
from __future__ import annotations

# the accent a card's strip wears when its units are not known (a timeline whose colours never reached the account yet)
FMT_ACCENT = {"timeline": "#4a9eff", "lanes": "#e8a87c", "outline": "#a78bfa", "system": "#fbbf24",
              "palace": "#10b981", "building": "#f472b6", "world": "#7dd3fc"}

# ── the strip (Q3B): replaces the template's unitStrip and the static tiles' inline strip ──
UNIT_STRIP_OLD = """function unitStrip(units){
  const u = (units && units.length) ? units : [null,null,null,null,null,null,null];
  return u.map(c => '<span' + (c && /^#[0-9a-fA-F]{3,8}$/.test(c)
    ? ' style="background:' + c + '"' : '') + '></span>').join('');
}"""
UNIT_STRIP_NEW = """function unitStrip(units, fmt){
  // one equal segment per unit, in unit order, at most seven; none known = one segment in the format's accent
  // (the map lives inside the function: unitStrip runs before a top-level const further down the script would be set)
  const HOME_FMT_ACCENT = %s;
  const ok = (units || []).filter(c => c && /^#[0-9a-fA-F]{3,8}$/.test(c)).slice(0, 7);
  if(!ok.length) return '<span data-acc="1" style="background:' + (HOME_FMT_ACCENT[fmt] || HOME_FMT_ACCENT.timeline) + '"></span>';   // (not a unit: the Retro plate does not count it)
  return ok.map(c => '<span style="background:' + c + '"></span>').join('');
}""" % __import__("json").dumps(FMT_ACCENT)
STATIC_STRIP_OLD = """    const strip = (c.units || [null,null,null,null,null,null,null])
      .map(u => '<span' + (u ? ' style="background:'+u+'"' : '') + '></span>').join('');"""
STATIC_STRIP_NEW = "    const strip = unitStrip(c.units, c.fmt);"

# ── Classic CSS: appended after the template's own rules ──
_CLASSIC = """
/* Q2B: the title keeps clear of the big faded symbol: the symbol's box (132px, turned 6 degrees, 12px past the right edge) and a 12px gap are reserved */
@media (min-width:901px){
  .course-tile:not(.new-tile) .tile-title{ margin-right:115px; overflow-wrap:break-word; -webkit-hyphens:manual; hyphens:manual; }
  .course-tile.has-more .tile-title{ padding-right:0; }
}
/* inverted format glyphs: a solid plate with the mark cut out, so the watermark needs more strength to keep mark-to-plate contrast at 3:1 or better */
.tile-emblem{ opacity:.65; }
html.dark .tile-emblem{ opacity:.55; }
/* Q3B: the strip is the timeline's own colours; in the dark theme the same hues a tenth dimmer */
html.dark .course-tile .unit-strip{ filter:brightness(.9); }
/* Q7A: two cards to a row on a phone, three on a tablet; a card is smaller: title top left, the symbol bottom right, the buttons along the bottom */
@media (max-width:900px){
  .course-tile{ --em:88px; min-height:132px; display:flex; flex-direction:column; }
  .course-grid{ grid-template-columns:repeat(3, minmax(0, 1fr)); gap:12px; }
  .project-slab{ padding:30px 22px 32px; }
  #projects-wrap{ padding-left:max(20px, env(safe-area-inset-left,0px)); padding-right:max(20px, env(safe-area-inset-right,0px)); }   /* 20 px: the Private and sort chips sit on the panel's edges, never nearer the screen edge */
  .course-tile .tile-body{ flex:1; padding:12px 14px 0; }
  .course-tile .tile-title{ font-size:16px; line-height:1.2; margin-bottom:6px; overflow-wrap:normal; -webkit-hyphens:manual; hyphens:manual; }
  /* the card's ⋯ sits beside the title: every line keeps the same short width, so the line spacing stays even */
  .course-tile.has-more .tile-title{ padding-right:28px; }
  .course-tile .tile-sub{ min-height:calc(var(--em) + 20px); font-size:12px; }
  .course-tile .tile-emblem{ width:var(--em); height:var(--em); right:6px; bottom:4px; }
  .course-tile.new-tile{ min-height:132px; }
  .course-tile :is(.tile-reports, .tile-share, .tile-download){ width:28px; height:28px; bottom:12px; right:auto !important; }
  .course-tile .tile-share{ left:12px; } .course-tile .tile-reports{ left:46px; }
  .course-tile:has(.tile-download) .tile-download{ left:12px; }
  .course-tile:has(.tile-download) .tile-share{ left:46px; } .course-tile:has(.tile-download) .tile-reports{ left:80px; }
  .course-tile:not(:has(.tile-share)) .tile-reports{ left:12px; }
  .course-tile .tile-more{ top:10px; right:8px; }
  /* 28px chips with a 44px hit area (the padding is the pseudo-element) */
  .course-tile :is(.tile-reports, .tile-share, .tile-download)::after{ content:''; position:absolute; inset:-8px -3px; }
  /* (Retro and Holo move these into the card's .t-actions bar as static, full-width cells, retro.py: there the pad had no box of its own and covered the
     whole card, so a tap or a hold on the title landed on Reports. B-1129-TILE-HOLD) */
  .course-tile .t-actions :is(.tile-reports, .tile-share, .tile-download)::after{ content:none; }
  .course-tile .tile-more::after{ content:''; position:absolute; inset:-11px -8px; }
}
/* a phone held sideways: the account and download buttons (bottom left) and the Scene button (right edge) stand in side gutters, not over the first tile, the panel's border or the last tile */
@media (min-width:641px) and (max-height:500px){ #projects-wrap:not(#_){ padding-left:100px; padding-right:112px; } }
@media (min-width:641px) and (max-width:932px) and (max-height:500px){ .course-grid:not(#_){ grid-template-columns:repeat(2, minmax(0, 1fr)); } }   /* (three columns would squeeze into the narrowed panel; a short desktop window wider than a phone keeps its own grid) */
@media (max-width:600px){
  .course-tile{ --em:72px; }
  .course-grid{ grid-template-columns:repeat(2, minmax(0, 1fr)); }
  .project-slab{ padding:26px 12px 28px; }
}
/* Classic only (Retro and Holo keep their own plates): the format plate sits wholly inside the card, with the card's own inner padding, and the three action buttons
   stand in their own row at the bottom left under the lock line, so no button ever touches the plate (Luke: nothing overlaps, nothing runs off an edge) */
@media (min-width:901px){
  /* 1.9.248 (Luke: "file cards in classic are too tall now"): the plate is 60px in the card's top-right corner, under the card's own ⋯, and the title keeps its line beside it; the card is
     as tall as its words and its button row need (about its 1.9.243 height), not a fixed 190px */
  html:not(.alto-retro):not(.alto-holo) .course-tile:not(.new-tile) .tile-body{ padding-bottom:50px; }
  html:not(.alto-retro):not(.alto-holo) .course-tile:not(.new-tile) .tile-title{ margin-right:84px; }
  html:not(.alto-retro):not(.alto-holo) .course-tile .tile-emblem{ width:60px; height:60px; right:20px; top:42px; bottom:auto; }
  html:not(.alto-retro):not(.alto-holo) .course-tile :is(.tile-reports, .tile-share, .tile-download){ bottom:12px; right:auto !important; }
  html:not(.alto-retro):not(.alto-holo) .course-tile .tile-share{ left:24px !important; } html:not(.alto-retro):not(.alto-holo) .course-tile .tile-reports{ left:58px !important; }
  html:not(.alto-retro):not(.alto-holo) .course-tile:has(.tile-download) .tile-download{ left:24px !important; }
  html:not(.alto-retro):not(.alto-holo) .course-tile:has(.tile-download) .tile-share{ left:58px !important; } html:not(.alto-retro):not(.alto-holo) .course-tile:has(.tile-download) .tile-reports{ left:92px !important; }
  html:not(.alto-retro):not(.alto-holo) .course-tile:not(:has(.tile-share)) .tile-reports{ left:24px !important; }
}
@media (max-width:900px){
  /* 1.9.248, a phone too: the card is as tall as its words and its button row (about its 1.9.243 156px); the plate is 56px at the bottom right, clear of the two buttons at the left */
  html:not(.alto-retro):not(.alto-holo) .course-tile:not(.new-tile) .tile-body{ padding-bottom:50px; }
  html:not(.alto-retro):not(.alto-holo) .course-tile .tile-sub{ min-height:0; }
  html:not(.alto-retro):not(.alto-holo) .course-tile .tile-emblem{ width:56px; height:56px; right:10px; bottom:10px; top:auto; }
}
@media (min-width:641px) and (max-width:743px){ html:not(.alto-retro,.alto-holo) .course-tile:has(.sp-card) .priv-sym{ margin-top:12px; } html:not(.alto-retro,.alto-holo) .course-tile .sp-make{ white-space:nowrap; font-size:12px; padding:0 8px; } }   /* a narrow tablet: the glyph stays under the pill, 12px clear (the card is 12px taller); the label stays on one line */
@media (min-width:744px){   /* 1.9.278: the glyph leaves the line under the study-plan pill (tablet: beside it; computer: in the button row) */
  html:not(.alto-retro,.alto-holo) .course-tile:has(.sp-card) .tile-sub{ min-height:17px; }
  html:not(.alto-retro,.alto-holo) .course-tile:has(.sp-card) .priv-sym{ position:absolute; right:6px; bottom:68px; height:26px; align-items:center; }
}
@media (min-width:901px){ html:not(.alto-retro,.alto-holo) .course-tile:has(.sp-card) .priv-sym{ right:24px; bottom:12px; } }
@media (max-width:640px){   /* (a phone draws no download button, so the row starts at the card's left padding) */
  html:not(.alto-retro):not(.alto-holo) .course-tile:has(.tile-download) .tile-share{ left:12px; }
  html:not(.alto-retro):not(.alto-holo) .course-tile:has(.tile-download) .tile-reports{ left:46px; }
  html:not(.alto-retro):not(.alto-holo) .course-tile:not(:has(.tile-share)) .tile-reports{ left:12px; }
}
/* one card size on a phone or a small window (Luke 2026-11-29: "Try to standardize file boxes in mobile homepage, different ones are different sizes
   currently"): each grid's rows were as tall as its tallest card, so a project with one long title had taller cards than the next project. Now every
   card, the New card too, is one height for the look and the window (the tallest a card gets with its title held to three lines), a title runs to at
   most three lines and ends in an ellipsis, and the card's buttons stay at its foot. */
@media (max-width:900px){
  html{ --home-tile-h:180px; }
  html.alto-retro{ --home-tile-h:216px; }
  html.alto-holo{ --home-tile-h:210px; }
  .course-grid:not(#_){ grid-auto-rows:var(--home-tile-h) !important; }
  .course-grid > .course-tile:not(#_):not(#__){ height:var(--home-tile-h) !important; min-height:0 !important; box-sizing:border-box; }
  .course-grid > .course-tile .tile-title:not(#_):not(#__){ display:-webkit-box !important; -webkit-box-orient:vertical; -webkit-line-clamp:3; line-clamp:3; overflow:hidden !important; }
}
@media (max-width:600px){
  html{ --home-tile-h:156px; }
  html.alto-retro{ --home-tile-h:260px; }
  html.alto-holo{ --home-tile-h:254px; }
}
@media (max-width:360px){   /* a narrow phone (a card ~122-142px wide): the ⋯ keeps only the title's first line short (a float, not padding), so a word too long for
     that line starts under the ⋯ instead of running under it; the plate is 34px, still bottom right but clear of the second button */
  html:not(.alto-retro):not(.alto-holo) .course-tile.has-more .tile-title{ padding-right:0; }
  html:not(.alto-retro):not(.alto-holo) .course-tile.has-more .tile-title::before{ content:''; float:right; width:26px; height:16px; }
  html:not(.alto-retro):not(.alto-holo) .course-tile .tile-emblem{ width:34px; height:34px; right:6px; bottom:9px; }
}
"""


# ── Recently deleted as a corner bin icon (Q6A, Luke 2026-10-28: "(a) Corner icon"): the same size as the other corner controls,
#    opens the list in a panel above it (no jump to the bottom of the page) ──
BIN_START = "function drawBin(pages){"
BIN_END = "  binSlab = g;\n}\n"
BIN_JS = r"""function drawBin(pages){
  if(binSlab){ binSlab.remove(); binSlab = null; }
  const c = window.AltoCloud;
  const items = (pages || []).filter(p => p.binned).sort((a, b) => b.binned - a.binned);
  if(!items.length || !c || !c.user) return;
  const days = c.binDays || 30;
  const g = document.createElement('div'); g.id = 'bin-corner';
  const btn = document.createElement('button'); btn.type = 'button'; btn.id = 'bin-btn';
  const nm = 'Recently deleted (' + items.length + ')';
  btn.title = nm; btn.setAttribute('aria-label', nm); btn.setAttribute('aria-expanded', binOpen ? 'true' : 'false');
  btn.innerHTML = '<svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 6h13M8 6V4.2h4V6M5.2 6l.7 9.6a1.3 1.3 0 0 0 1.3 1.2h5.6a1.3 1.3 0 0 0 1.3-1.2L14.8 6M8.4 9v5M11.6 9v5"/></svg>';
  btn.classList.toggle('open', !!binOpen);
  btn.addEventListener('click', e => { e.stopPropagation(); binOpen = !binOpen; drawBin(lastPrivatePages); });
  const panel = document.createElement('div'); panel.id = 'bin-panel'; panel.hidden = !binOpen;
  const hd = document.createElement('div'); hd.className = 'bin-head'; hd.textContent = nm;
  panel.appendChild(hd);
  const list = document.createElement('div'); list.className = 'bin-list';
  items.forEach(pg => {
    const r = document.createElement('div'); r.className = 'bin-row';
    const tx = document.createElement('div'); tx.className = 'br-t';
    const b = document.createElement('b'); b.textContent = pg.heading || pg.title || 'Untitled';
    b.insertAdjacentHTML('afterbegin', fmtBadge(pg.fmt));
    const left = Math.max(0, Math.ceil(days - (Date.now() / 1000 - pg.binned) / 86400));
    const sm = document.createElement('small');
    sm.textContent = (pg.project ? pg.project + ' · ' : '') + (left <= 1 ? 'removed for good within a day' : 'removed for good in ' + left + ' days');
    tx.appendChild(b); tx.appendChild(sm); r.appendChild(tx);
    const rb = document.createElement('button'); rb.type = 'button'; rb.textContent = 'Restore';
    rb.addEventListener('click', () => {
      rb.disabled = true;
      c.restoreTimeline(pg.key).then(() => { pg.binned = 0; showToast('Restored'); renderPrivate(); })
        .catch(() => { rb.disabled = false; showToast('Could not restore'); });
    });
    r.appendChild(rb); list.appendChild(r);
  });
  panel.appendChild(list);
  g.appendChild(btn); g.appendChild(panel);
  document.body.appendChild(g);
  binSlab = g;
  alignSearch();
}
if(!window._altoBinClose){
  window._altoBinClose = 1;
  const shut = () => { if(binOpen){ binOpen = false; drawBin(lastPrivatePages); } };
  document.addEventListener('click', e => { if(binOpen && binSlab && e.target.isConnected && !binSlab.contains(e.target)) shut(); });
  document.addEventListener('keydown', e => { if(e.key === 'Escape') shut(); });
}
"""


_DASH = r".replace(/ ([\u2014\u2013-]) /g, '\u00a0$1 ')"
# soft hyphens only inside words of 11+ letters (Constitutional, Philadelphia): a word that fits its line never splits
_SHY = (r".replace(/[A-Za-z\u00c0-\u024f]{11,}/g, w => w.slice(0,3) + w.slice(3,-3).replace(/([aeiouy])(?=[^aeiouy][aeiouy])/gi, '$1\u00ad') + w.slice(-3))")
TITLE_OLD = (
    ".tile-title').textContent = c.title;",
    ".tile-title').textContent = it.heading || it.title || 'Shared';",
    ".tile-title').textContent = heading;",
)


def swap_titles(template: str) -> str:
    """Bind a dash to the word before it so a title never wraps onto a lone dash; soft hyphens only in very long words."""
    for old in TITLE_OLD:
        assert template.count(old) == 1, old
        body = old.split("textContent = ")[1].rstrip(";")
        template = template.replace(old, old.split("textContent = ")[0] + "textContent = String(" + body + ")" + _DASH + _SHY + ";")
    return template


def swap_fmt(template: str) -> str:
    """Each live card carries its format as an invisible data-fmt (the Retro plate names it: retro.HOME_B_JS)."""
    for who in ("it", "pg"):
        old = "{ const em = tileEmblem(%s.fmt, %s.units);" % (who, who)
        assert template.count(old) == 1, old
        template = template.replace(old, "{ el.setAttribute('data-fmt', %s.fmt || ''); const em = tileEmblem(%s.fmt, %s.units);" % (who, who, who))
    return template


ALIGN_PHONE_OLD = "  if(window.innerWidth <= 640) return;   // mobile: the media-query layout owns positions\n"
ALIGN_PHONE_NEW = (
    "  const bn = document.getElementById('bin-btn'), bp = document.getElementById('bin-panel');\n"
    "  if(window.innerWidth <= 640){   // mobile: the media-query layout owns positions (the bin's computer-only placement is cleared)\n"
    "    if(bn){ bn.style.right = ''; bn.style.bottom = ''; bn.style.left = ''; }\n"
    "    if(bp){ bp.style.right = ''; bp.style.left = ''; }\n"
    "    return;\n  }\n")
ALIGN_LOOP_OLD = "  ['info-btn', 'search-btn'].forEach(id => {\n    const el = document.getElementById(id);\n    if(!el) return;\n"
ALIGN_LOOP_NEW = (
    "  // Luke 2026-10-31: on a computer the bin sits just right of the search toggle, search one place further left:\n"
    "  // left to right [search] [bin] [info] [mode toggle]. No bin (nothing deleted): no gap.\n"
    "  ['info-btn', 'bin-btn', 'search-btn'].forEach(id => {\n    const el = document.getElementById(id);\n    if(!el) return;\n"
    "    if(id === 'bin-btn'){ el.style.left = 'auto'; if(bp){ bp.style.left = 'auto'; bp.style.right = right + 'px'; } }\n")


ALIGN_GUARD_OLD = "  if(!mt || !mt.offsetWidth) return;\n"
ALIGN_GUARD_NEW = "  if(!mt) return;   // (Retro hides the moon: the cluster is laid out all the same, the moon's slot stays empty as before)\n"
# a phone on its side in a dark-only style (Holographic, Retro: no light/dark button): info and search close up into its place, no hole in
# the row (Luke 2026-11-13, "light mode is still available incorrectly on mobile holo"); a computer keeps the empty slot as before
ALIGN_SLOT_OLD = "  mt.style.right = right + 'px'; mt.style.bottom = INSET + 'px';\n  right += W + GAP;\n"
ALIGN_SLOT_NEW = ("  const desk = window.innerWidth > 640 && !matchMedia('(max-height:500px) and (pointer:coarse)').matches;   // a computer (Luke 2026-11-29): Scene is back on the right edge (backgrounds.py HOME_JS), so the row closes up flush to the right: Classic's moon at the edge, Retro and Holo (no moon) with no empty slot\n"
                  "  if(mt.offsetWidth || (!desk && !document.documentElement.classList.contains('sh-ph'))){\n"
                  "    mt.style.right = right + 'px'; mt.style.bottom = INSET + 'px';\n    right += W + GAP;\n  }\n")


def swap_align(template: str) -> str:
    """On a computer the corner bin joins the bottom-right cluster, just right of the search toggle (search moves one place left)."""
    for old, new in ((ALIGN_GUARD_OLD, ALIGN_GUARD_NEW), (ALIGN_PHONE_OLD, ALIGN_PHONE_NEW), (ALIGN_LOOP_OLD, ALIGN_LOOP_NEW), (ALIGN_SLOT_OLD, ALIGN_SLOT_NEW)):
        assert template.count(old) == 1, old
        template = template.replace(old, new)
    return template


def swap_bin(template: str) -> str:
    """The template's drawBin (a folded 'Recently deleted' group under the projects) becomes the corner bin's."""
    a = template.index(BIN_START)
    z = template.index(BIN_END, a) + len(BIN_END)
    return template[:a] + BIN_JS + template[z:]


BIN_CSS = """
/* Q6A: the bin: a corner control like the others (35px, bottom-left beside the account on a computer; in the top row, left of the
   background button, on a phone); the list opens in a panel above it, in place */
#bin-btn{ position:fixed; bottom:24px; left:71.5px; z-index:200; width:35px; height:35px; border-radius:50%; padding:0;
  display:flex; align-items:center; justify-content:center; color:var(--muted); cursor:pointer;
  background:var(--card-glass-bg); border:1px solid var(--card-glass-border);
  -webkit-backdrop-filter:blur(18px) brightness(var(--card-glass-bright)); backdrop-filter:blur(18px) brightness(var(--card-glass-bright));
  box-shadow:0 10px 26px var(--node-rest-shadow), inset 0 0 0 0.5px var(--card-glass-rim); }
#bin-btn:hover, #bin-btn.open{ border-color:var(--muted); color:var(--text); }
#bin-btn svg{ display:block; }
@media (min-width:641px){ #bin-btn{ zoom:var(--alto-zoom, 0.8); } #bin-panel{ zoom:var(--alto-zoom, 0.8); }
  /* flat beside the account photo, which has none (Luke: "trash icon is not in line with other toggles"; the drop shadow under it
     read as the bin sitting lower; Art, 2026-10-30): the right-hand row keeps its shadows */
  #bin-btn{ box-shadow:inset 0 0 0 0.5px var(--card-glass-rim); } }
#bin-panel{ position:fixed; left:24px; bottom:calc(24px + 35px + 12px); z-index:320; width:360px; max-width:calc(100vw - 32px); max-height:min(520px, 62vh);
  overflow-y:auto; padding:14px 14px 10px; border-radius:12px; color:var(--text);
  background:rgba(252,252,255,.95); border:1px solid var(--glass-slab-border);
  -webkit-backdrop-filter:blur(30px) saturate(185%); backdrop-filter:blur(30px) saturate(185%);
  box-shadow:0 18px 48px var(--node-hover-shadow), inset 0 1px 0 var(--card-glass-hi); }
html.dark #bin-panel{ background:rgba(18,20,30,.95); }
#bin-panel[hidden]{ display:none; }
#bin-panel .bin-head{ font-size:10.5px; letter-spacing:.14em; text-transform:uppercase; color:var(--muted); margin:0 2px 2px; }
#bin-panel .bin-list{ margin-top:8px; }
@media (max-width:640px){
  #bin-btn::after{ content:''; position:absolute; inset:-5px; }
  #bin-btn{ position:fixed !important; top:calc(52px + env(safe-area-inset-top,0px)); bottom:auto; left:auto; right:140px; width:44px; height:44px; border-radius:12px; }
  html:not(.alto-holo):not(.alto-retro) #bin-btn{ right:170px; }   /* (past the Scene tile, which grew to 44 and sits at right 118) */
  #bin-panel{ left:14px; right:14px; width:auto; max-width:none; top:calc(106px + env(safe-area-inset-top,0px)); bottom:auto; }
}
/* a phone on its side: the bin grows to 44 pt like the other corner tiles (home_template.html) and slides clear of the account tile */
@media (min-width:641px) and (max-height:500px) and (pointer:coarse){ #bin-btn{ width:calc(44px / var(--alto-zoom, 0.8)); height:calc(44px / var(--alto-zoom, 0.8)); left:calc(24px + (44px + 8px) / var(--alto-zoom, 0.8)); } }
@media print{ #bin-corner{ display:none !important; } }
"""

CSS = '<style id="alto-home-look">' + _CLASSIC + BIN_CSS + "</style>"


# ── the homepage file card's study-plan line (Luke 2026-11-01: "make it easy for a user to realize this is a feature"): a small line under the title,
# "+ Make a study plan" when the file has none, "Study plan [Today 3] [2 late]" (words in small tags, Art's page 2 (c)) when it has one. A computer's page only (hidden at 640 and under). The state
# comes from the card's own record (pg.plan = {days: [YYYY-MM-DD, ...], nodes: [node id per day], exam}, written into the page's record when it is published: cloud/meta.py plan_of); with none it is the invitation. ──
SP_CARD_JS = r"""
window._spCard = function(el, rec){
  if(!el || el.querySelector('.sp-card')) return;
  if(!document.getElementById('sp-card-css')){ var st = document.createElement('style'); st.id = 'sp-card-css';
    st.textContent = '.sp-card{--spa:#5b3fc4;--spl:#b42318;--spi:#fff;display:none;align-items:center;flex-wrap:wrap;gap:6px;margin-top:8px;min-height:24px;font:600 13px/1.2 system-ui,-apple-system,sans-serif;color:var(--spa);}'
      + 'html.dark .sp-card{--spa:#b7a6ff;--spl:#ff8a7a;--spi:#13111f;}html.alto-retro .sp-card{--spa:#d9ae55;--spl:#ff8a7a;--spi:#000;border-radius:0;}html.alto-retro .sp-card b{border-radius:0;}'
      + '.sp-card.sp-make{cursor:pointer;}'
      + '.sp-card.sp-make,.sp-card.has{box-sizing:border-box;width:fit-content;max-width:100%;height:24px;padding:0 12px;border-radius:999px;border:1px solid color-mix(in srgb,var(--spa) 32%,transparent);background:color-mix(in srgb,var(--spa) 14%,transparent);transition:background .15s,border-color .15s,transform .08s;}'
      + '.sp-card.sp-make:hover{background:color-mix(in srgb,var(--spa) 26%,transparent);border-color:color-mix(in srgb,var(--spa) 55%,transparent);}.sp-card.sp-make:active{background:color-mix(in srgb,var(--spa) 38%,transparent);transform:translateY(1px);}'
      + 'html.alto-holo .sp-card.sp-make,html.alto-holo .sp-card.has{--spa:var(--ho-ac,#4ff0e0);border-radius:6px;background:rgba(255,255,255,.04);border:1px solid var(--spa);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);}html.alto-holo .sp-card.sp-make:hover{background:color-mix(in srgb,var(--spa) 20%,transparent);}html.alto-holo .sp-card.sp-make:active{background:color-mix(in srgb,var(--spa) 34%,transparent);}'
      + 'html.alto-retro .sp-card.sp-make,html.alto-retro .sp-card.has{border-radius:0;background:transparent;border:1px solid #d9ae55;}html.alto-retro .sp-card.sp-make:hover{background:rgba(217,174,85,.16);}html.alto-retro .sp-card.sp-make:active{background:rgba(217,174,85,.3);}'
      + '.sp-card.has{height:auto;min-height:24px;padding-top:1px;padding-bottom:1px;border-radius:14px;row-gap:2px;}'   // a pill with a plan may wrap its late tag to a second line instead of spilling out of its box
      + '.sp-card .sp-b{display:contents;}html:not(.alto-holo):not(.alto-retro) .sp-card.has{max-width:140px;flex-wrap:nowrap;align-items:center;gap:6px;padding-left:10px;padding-right:10px;white-space:nowrap;}html:not(.alto-holo):not(.alto-retro) .sp-card.has i{font-size:12px;}html:not(.alto-holo):not(.alto-retro) .sp-card.has .sp-s{display:none;}html:not(.alto-holo):not(.alto-retro) .sp-card.has .sp-w{text-transform:capitalize;}html:not(.alto-holo):not(.alto-retro) .sp-card.has .sp-b:not(:empty){margin:3px 0;display:flex;flex-direction:column;align-items:flex-start;gap:2px;}'   // Classic: the format plate (the big glyph) fills the right of the card, so the pill ends 12 px clear of it: the word "Plan" on the left, the badges stacked to its right
      + '.sp-card.sp-make:focus-visible{outline:2px solid var(--spa);outline-offset:2px;}.sp-card.has{color:inherit;}.sp-card b{background:var(--spa);color:var(--spi);border-radius:6px;padding:4px 7px;font-size:11px;letter-spacing:.05em;text-transform:uppercase;}.sp-card b.l{background:var(--spl);}'
      + '.sp-card i{font-style:normal;font-weight:400;opacity:.75;}@media (min-width:641px){.sp-card{display:flex;}}@media print{.sp-card{display:none !important;}}';
    document.head.appendChild(st); }
  var days = rec && rec.plan && rec.plan.days, line = document.createElement('div'); line.className = 'sp-card';
  if(days && days.length){
    var d = window._altoSpNow ? new Date(window._altoSpNow) : new Date(), z = function(n){ return n < 10 ? '0' + n : '' + n; }, t = d.getFullYear() + '-' + z(d.getMonth() + 1) + '-' + z(d.getDate());
    // The page's own rule (study_plan.py states()): a ticked item is neither today nor late. The record carries each item's node beside its day; the ticks are the
    // reader's own, kept by the page in this browser ('alto-hl-<tid>-st'), so a tick made on a device that has opened the page is seen here, and with none this counts every item.
    var nodes = (rec.plan.nodes || []), tk = {};
    try{ var st = JSON.parse(localStorage.getItem('alto-hl-' + rec.tid + '-st') || 'null'); tk = ((st && st.s && st.s.__plan__) || {}).k || {}; }catch(e){}
    var live = days.filter(function(x, i){ var v = nodes[i] != null ? tk[nodes[i] + '|' + x] : null; return !(v && v[0] === 1); });
    var today = live.filter(function(x){ return x === t; }).length, late = live.filter(function(x){ return x < t; }).length;
    line.className += ' has'; line.setAttribute('aria-label', 'Study plan'); line.title = 'Study plan'; var sw = document.createElement('span'), ss = document.createElement('span'), bx = document.createElement('span'); sw.className = 'sp-w'; ss.className = 'sp-s'; ss.textContent = 'Study '; sw.appendChild(ss); sw.appendChild(document.createTextNode('plan ')); bx.className = 'sp-b'; line.appendChild(sw); line.appendChild(bx);
    var add = function(cls, w){ var b = document.createElement('b'); if(cls) b.className = cls; b.textContent = w; bx.appendChild(b); bx.appendChild(document.createTextNode(' ')); };
    if(today) add('', 'Today ' + today);
    if(late) add('l', late + ' late');
    if(!today && !late){ var n = document.createElement('i'); n.textContent = 'nothing today'; line.appendChild(n); }
  } else {
    // The invitation does something every time (Luke 2026-11-15, "the study plan button still doesn't do anything": the line had no handler, so a click fell through to the card and just opened the timeline, which has no plan sheet until a plan exists).
    // When a hook sets window._altoStudyPlanMake it handles this file; otherwise it hands the plan to Claude the way the New window's "Build it with Claude" does (a visible toast either way).
    line.textContent = '+ Make a study plan'; line.className += ' sp-make'; line.setAttribute('role', 'button'); line.tabIndex = 0;
    var ttl = (rec && (rec.heading || rec.title)) || 'this timeline';
    var go = function(ev){
      ev.stopPropagation(); ev.preventDefault();
      var h = window._altoStudyPlanMake;
      if(typeof h === 'function'){ try{ if(h(rec)) return; }catch(e){} }
      openClaude('Make a study plan for my timeline "' + ttl + '". Ask me one question at a time: when my exam is, how much time I have each day, and what I find hard. Then propose the nodes to study each day, each with the reason in my own words, and save it with set_study_plan.');
    };
    line.addEventListener('click', go);
    line.addEventListener('keydown', function(ev){ if(ev.key === 'Enter' || ev.key === ' ') go(ev); });
  }
  var ti = el.querySelector('.tile-title'), host = el.querySelector('.tile-body') || el;   // (under the title, so a plate's undo that puts the lock glyph back last leaves the order as it was)
  if(ti && ti.parentNode) ti.parentNode.insertBefore(line, ti.nextSibling); else host.appendChild(line);
};
"""


def swap_plan(template: str) -> str:
    """Own cards (pg) get the study-plan line; shared-with-me cards (it) do not. Run after swap_fmt."""
    old = "function fmtBadge(k){"
    assert template.count(old) == 1, old
    template = template.replace(old, SP_CARD_JS + old)
    old = "el.setAttribute('data-fmt', pg.fmt || ''); const em = tileEmblem(pg.fmt, pg.units);"
    assert template.count(old) == 1, old
    return template.replace(old, "el.setAttribute('data-fmt', pg.fmt || ''); queueMicrotask(() => window._spCard(el, pg)); const em = tileEmblem(pg.fmt, pg.units);")
