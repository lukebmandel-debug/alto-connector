"""Amber (alto/build/amber.py, amber_backgrounds.py): the fourth style, after Classic, Retro and Holographic (Luke, 2026-12-04, on the pairs
sheets: "That's all good ... then push it out"; ORG/briefs/BRIEF-style-4-1203.md).

Held here: (1) every token and card-colour pair meets WCAG AA by arithmetic, light and dark; (2) the look is a hosted script in the Retro
folder (no new hosted path) and a page carries only its hook; (3) the eight backgrounds and their card shapes are Luke's approved pairs;
(4) in WebKit, on real pages, light and dark, a computer and a phone: every piece of text is measured against what is under it, no text is
cut or pushed past a card's rounded edge that Classic shows whole (the clip count), the card shape follows the background, a saved
choice is never overwritten, and Classic comes back clean."""
import http.server
import json
import re
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from alto.build import amber, amber_backgrounds as ab, backgrounds_import as bi, holo, pages, palace_assets, retro   # noqa: E402
from alto.build.builder import build_timeline, load_brief       # noqa: E402
from test_holo import AUDIT_JS                                   # noqa: E402  (the same text-on-what-is-under-it audit)

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None


def _build(name, **over):
    d = json.loads((ROOT / "samples" / f"{name}_brief.json").read_text(encoding="utf-8"))
    d["brief"].update(over)
    brief, nodes, conns = load_brief(d)
    return build_timeline(brief, nodes, conns)[0]


@pytest.fixture(scope="module")
def outline():
    return _build("outline")


# ── the floor, by arithmetic ────────────────────────────────────────────────

@pytest.mark.parametrize("theme", ["dark", "light"])
def test_every_token_pair_meets_wcag_aa(theme):
    t = amber.TOKENS[theme]
    bad = [(f, b, round(amber.contrast(t[f], t[b]), 2), need) for f, b, need in amber.PAIRS if amber.contrast(t[f], t[b]) < need]
    assert not bad, bad


def test_every_card_colour_pair_meets_wcag_aa():
    bad = [(f, b, round(amber.contrast(f, b), 2)) for f, b, need in amber.CARD_PAIRS if amber.contrast(f, b) < need]
    assert not bad, bad


def test_the_alto_marks_inks_meet_a_graphics_floor_and_stay_warm():
    bad = [(f, b, round(amber.contrast(f, b), 2)) for f, b, need in amber.BRAND_PAIRS if amber.contrast(f, b) < need]
    assert not bad, bad
    for t in amber.BRAND.values():
        for v in t["clef"] + t["word"] + (t["head"], t["sheen"]):
            r, g, b = (int(v[i:i + 2], 16) for i in (1, 3, 5))
            assert b <= max(r, g), v
    c = amber.css()
    for gid in ("altoG", "altoG2", "altoWordG", "altoWordG2"):
        assert f"html.alto-amber #{gid} stop:nth-child(1)" in c and f"html.alto-amber.dark #{gid} stop:nth-child(1)" in c


def test_no_blue_and_no_leftover_tokens():
    c = amber.css()
    assert "html.alto-amber" in c and "html.alto-amber.dark" in c
    assert not re.search(r"(?<![\w-])X[ .:{]", c)                         # every X was scoped
    for t in amber.TOKENS.values():
        for v in t.values():
            if v.startswith("#"):
                r, g, b = (int(v[i:i + 2], 16) for i in (1, 3, 5))
                assert b <= max(r, g), v                                    # warm only: the brief's "no blues"


# ── what a page carries ─────────────────────────────────────────────────────

def test_the_look_is_a_hosted_script_in_the_retro_folder_and_the_page_holds_only_its_hook(outline):
    name, text = amber.amber_asset()
    assert amber.PATH == "/retro/" + name and ("retro", name, text) in palace_assets.assets()
    assert palace_assets.find(amber.PATH)[1] == text
    assert set(palace_assets.folders()) == {"fleet", "bldg", "retro", "holo", "pics", "phone", "world", "cmap"}   # no new hosted folder
    assert palace_assets.folders().count("retro") == 1 and ("retro", "amber", "amber_asset") in palace_assets.SHARED   # (folders(), and the hosting headers made from it, unchanged)
    head = re.search(r'<script id="alto-bg-head">(.*?)</script>', outline, re.S).group(1)
    assert json.dumps(amber.PATH) in head and '"amber"' in head
    assert "alto-amber-css" not in outline and "html.alto-amber" not in outline
    assert "am-panels" not in outline                                       # the backgrounds ride in the hosted script


def test_every_page_with_a_style_switch_offers_amber():
    sysp = _build("outline", layout="solar")
    assert '"amber"' in re.search(r'<script id="alto-bg-head">(.*?)</script>', sysp, re.S).group(1)
    assert '"amber"' in pages.build_home([])
    assert "['amber', 'Amber']" in bi.lib_js()


def test_the_pairs_are_lukes():
    pairs = [(n, c) for _i, n, c, _s, _p in ab.AMBER_BGS]
    assert pairs == [("Lit panels", "a"), ("Sun and rays", "b"), ("Wire sphere", "c"), ("Vault", "b"), ("Dusk window", "a"),
                     ("Floating lens", "a"), ("Ring lamp", "c"), ("Disc city", "a")]
    e = ab.client_entries()
    assert all(v["g"] == "Amber" and v["k"] == "h" and v["l"]["b"] != v["d"]["b"] for v in e.values())
    assert set(ab.phone_scenes()) == {"am-panels", "am-discs"}
    assert "<path" in ab.pit(True, 1440, 900, False) and ab.pit(True, 390, 780, True) != ab.pit(True, 1440, 900, False)   # the sunken pit, its own phone cut


# ── in a browser ───────────────────────────────────────────────────────────

# every element with text of its own inside a card, a chip, the name or a lane tag: cut (its text overflows its box) or under (a corner of a
# text line falls outside its card's rounded border box). Ported from the design seat's harness (ORG/notes-art/style-4/harness/clip.py).
CLIP_JS = r"""(()=>{const out={};const roots=[...document.querySelectorAll('#world .node-card, #nav .nav-btn, #title-bar, .lanes-tag')];const seen=new Set();
 roots.forEach(root=>{[root,...root.querySelectorAll('*')].forEach(e=>{if(seen.has(e))return;seen.add(e);
  const r=e.getBoundingClientRect(); if(!r.width||!r.height)return; if(![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;
  const s=getComputedStyle(e); if(s.visibility==='hidden'||s.display==='none')return;
  const cut=(e.clientWidth&&e.scrollWidth>e.clientWidth+1)||(e.clientHeight&&e.scrollHeight>e.clientHeight+2);
  let under=0; const card=e.closest('.node-card,.nav-btn');
  if(card){const c=card.getBoundingClientRect(),cs=getComputedStyle(card),k=c.width/(card.offsetWidth||c.width);
   const R=['TopLeft','TopRight','BottomRight','BottomLeft'].map(n=>Math.min(parseFloat(cs['border'+n+'Radius'])*k||0,c.height/2,c.width/2));
   const bw=['Top','Right','Bottom','Left'].map(n=>parseFloat(cs['border'+n+'Width'])*k);
   const rg=document.createRange(); e.childNodes.forEach(n=>{if(n.nodeType!==3||!n.textContent.trim())return; rg.selectNodeContents(n);
    [...rg.getClientRects()].forEach(t=>{const er=e.getBoundingClientRect(); const L=Math.max(t.left,er.left),Rt=Math.min(t.right,er.right),T=t.top+t.height*.18,B=t.bottom-t.height*.18; if(Rt<=L||T>=er.bottom)return;
     [[L,T,0],[Rt,T,1],[Rt,B,2],[L,B,3]].forEach(([x,y,q])=>{if(x<c.left+bw[3]-1||x>c.right-bw[1]+1||y<c.top+bw[0]-1||y>c.bottom-bw[2]+1){under=1;return}
       const rad=R[q],cx=(q===0||q===3)?c.left+rad:c.right-rad,cy=(q<2)?c.top+rad:c.bottom-rad;
       if(((q===0||q===3)?x<cx:x>cx)&&((q<2)?y<cy:y>cy)&&Math.hypot(x-cx,y-cy)>rad+1)under=1;});});});}
  const nd=e.closest('.node'); const key=(nd&&(nd.id||nd.getAttribute('data-id'))||'')+'|'+e.tagName+'.'+String(e.className)+'|'+e.textContent.trim().slice(0,40);
  let k2=key,i=0; while(k2 in out) k2=key+'#'+(++i); out[k2]={cut:!!cut,under:!!under};});});
 return out;})()"""


@pytest.fixture(scope="module")
def site(outline, tmp_path_factory):
    if pw is None:
        pytest.skip("Playwright is not installed")
    d = tmp_path_factory.mktemp("ambersite")
    (d / "t.html").write_text(outline, encoding="utf-8")
    (d / "l.html").write_text(_build("lanes_v2"), encoding="utf-8")
    (d / "h.html").write_text(pages.build_home([{"name": "Law", "pid": "p", "courses": [
        {"title": "Torts", "href": "t.html", "sub": "3 units", "courseId": "a", "units": ["#4a9eff", "#f43f5e", "#10b981"]}]}]), encoding="utf-8")
    for folder, mod in (("retro", retro), ("retro", amber), ("holo", holo)):
        (d / folder).mkdir(exist_ok=True)
        name, text = (mod.amber_asset() if mod is amber else mod.holo_asset() if mod is holo else mod.retro_asset())
        (d / folder / name).write_text(text, encoding="utf-8")
    from alto.build import phone as _phone, phone_minimal as _pm
    (d / "phone").mkdir(exist_ok=True)
    for name, text in (_phone.phone_asset(), _pm.phone_min_asset()):
        (d / "phone" / name).write_text(text, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(d), **k)

        def log_message(self, *a):
            pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture(scope="module")
def webkit():
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


def _open(b, url, dark, phone=False):
    ctx = b.new_context(viewport={"width": 390, "height": 844} if phone else {"width": 1400, "height": 900}, has_touch=phone, is_mobile=phone)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url)
    pg.wait_for_timeout(600)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    return ctx, pg, errors


def _focus(pg):
    pg.evaluate("(()=>{const n=[...document.querySelectorAll('#world .node')].filter(e=>{const r=e.getBoundingClientRect();return r.top>90&&r.bottom<innerHeight-40&&r.left>=0&&r.right<=innerWidth}); if(n[1]) n[1].classList.add('focused');})()")


def _newly(base, now):
    return [k for k, v in now.items() if (v["cut"] and not base.get(k, {}).get("cut", True)) or (v["under"] and not base.get(k, {}).get("under", True))]


@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("page", ["t", "l"])
def test_every_background_its_card_shape_reads_and_cuts_no_text(webkit, site, page, dark):
    ctx, pg, errors = _open(webkit, f"{site}/{page}.html", dark)
    _focus(pg)
    pg.wait_for_timeout(300)
    base = pg.evaluate(CLIP_JS)                                            # Classic's own count: what it shows whole stays whole
    assert len(base) > 8, base
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("document.documentElement.classList.contains('alto-amber') && !!document.getElementById('alto-amber-css')")
    for bid, name, card, _sc, _ph in ab.AMBER_BGS:
        pg.evaluate("window._altoBg.choose(%s)" % json.dumps(bid))
        pg.wait_for_timeout(350)
        cls = pg.evaluate("document.documentElement.className")
        assert f"am-c-{card}" in cls and "alto-bg-h" in cls, (name, cls)
        assert pg.evaluate("document.documentElement.getAttribute('data-ambg')") == bid
        res = pg.evaluate(AUDIT_JS)
        assert res["seen"] > 8, res
        assert not res["bad"], json.dumps([name, dark, res["bad"][:6]])
        assert not _newly(base, pg.evaluate(CLIP_JS)), (name, _newly(base, pg.evaluate(CLIP_JS))[:5])
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("dark", [True, False])
def test_a_phone_keeps_everything_and_draws_the_phone_scene(webkit, site, dark):
    ctx, pg, errors = _open(webkit, f"{site}/t.html", dark, phone=True)
    base = pg.evaluate(CLIP_JS)
    shown = pg.evaluate("[...document.querySelectorAll('button,[role=button],a')].filter(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'}).length")
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(600)
    assert pg.evaluate("window._altoBgId") == "am-panels"                 # Amber's own scene, not saved
    phone_bg = pg.evaluate("getComputedStyle(document.getElementById('page-bg'),'::before').backgroundImage")
    assert "svg" in phone_bg
    pg.set_viewport_size({"width": 1400, "height": 900})
    pg.wait_for_timeout(300)
    assert pg.evaluate("getComputedStyle(document.getElementById('page-bg'),'::before').backgroundImage") != phone_bg   # the phone's own cut of the pit
    pg.set_viewport_size({"width": 390, "height": 844})
    pg.wait_for_timeout(300)
    res = pg.evaluate(AUDIT_JS)
    assert not res["bad"], res["bad"][:8]
    assert not _newly(base, pg.evaluate(CLIP_JS))
    after = pg.evaluate("[...document.querySelectorAll('button,[role=button],a')].filter(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'}).length")
    assert after >= shown, (shown, after)                                  # nothing removed from a phone
    assert not errors, errors
    ctx.close()


def test_a_saved_choice_is_kept_and_classic_comes_back_clean(webkit, site):
    ctx, pg, errors = _open(webkit, f"{site}/t.html", True)
    pg.evaluate("window._altoBg.choose('c:336699')")                      # a colour chosen in Classic
    pg.wait_for_timeout(200)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(500)
    assert pg.evaluate("window._altoBgId") == "am-panels" and pg.evaluate("window._altoBg.read()") == "c:336699"
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(400)
    c = pg.evaluate("document.documentElement.className")
    assert "alto-amber" not in c and "am-c-" not in c, c
    assert pg.evaluate("document.documentElement.getAttribute('data-ambg')") is None
    assert not pg.evaluate("!!document.getElementById('alto-amber-css')")
    assert pg.evaluate("window._altoBgId") == "c:336699"
    pg.evaluate("window._altoStyle.set('holo')")
    pg.wait_for_timeout(400)
    assert "alto-amber" not in pg.evaluate("document.documentElement.className")
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("dark", [True, False])
def test_the_homepage_in_amber_reads(webkit, site, dark):
    ctx, pg, errors = _open(webkit, f"{site}/h.html", dark)
    assert "amber" in pg.evaluate("window._altoStyle.list")
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(1200)
    assert pg.evaluate("document.documentElement.classList.contains('alto-amber')")
    res = pg.evaluate(AUDIT_JS)
    assert res["seen"] > 4, res
    assert not res["bad"], res["bad"][:8]
    assert not errors, errors
    ctx.close()


# the clef and the wordmark take Amber's inks (B-1204-AMBERLOGO), on a computer and a phone, on the timeline and the homepage, and give
# Classic's gradient back when the style goes
MARKS_JS = r"""(()=>{const st=id=>{const s=document.querySelector('#'+id+' stop');return s?getComputedStyle(s).stopColor:null};
 const h=document.querySelector('svg.brand-mark :not(.alto-ring)>path.alto-head');
 return {g:st('altoG'),g2:st('altoG2'),w:st('altoWordG'),w2:st('altoWordG2'),head:h?getComputedStyle(h).fill:null}})()"""


@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("where", ["t", "h", "phone"])
def test_the_alto_marks_wear_amber_and_give_classic_back(webkit, site, dark, where):
    ctx, pg, errors = _open(webkit, f"{site}/{'h' if where == 'h' else 't'}.html", dark, phone=where == "phone")
    before = pg.evaluate(MARKS_JS)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(900)
    now = pg.evaluate(MARKS_JS)
    b = amber.BRAND["dark" if dark else "light"]
    rgb = lambda h: "rgb(%d, %d, %d)" % tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    assert now["g"] == now["g2"] == rgb(b["clef"][0]), now
    assert now["w"] == now["w2"] == rgb(b["word"][0]), now
    assert now["head"] == rgb(b["head"]), now
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(600)
    back = pg.evaluate(MARKS_JS)
    assert (back["g"], back["w"]) == (before["g"], before["w"]), (before, back)
    assert not errors, errors
    ctx.close()


def test_the_picker_lists_amber_and_its_eight(webkit, site):
    ctx, pg, errors = _open(webkit, f"{site}/t.html", False)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(400)
    pg.evaluate("(()=>{const t=document.getElementById('bg-toggle'); if(t) t.click();})()")
    pg.wait_for_timeout(1200)
    seg = pg.evaluate("[...document.querySelectorAll('#bg-style .bg-segb')].map(b=>[b.textContent,b.classList.contains('on')])")
    assert ["Amber", True] in seg, seg
    tiles = pg.evaluate("[...document.querySelectorAll('#bg-panel .bg-tile[data-bg^=\"am-\"]')].filter(t=>t.offsetParent).map(t=>t.getAttribute('data-bg'))")
    assert tiles == [b[0] for b in ab.AMBER_BGS], tiles
    assert not errors, errors
    ctx.close()


@pytest.mark.parametrize("dark", [True, False])
def test_the_shut_info_button_shows_none_of_its_guide_in_any_background(webkit, site, dark):
    """Luke, 2026-12-04 12:41 (Safari, Sun and rays): a stray "M" at the foot of the (i). The guide's opacity:0 hides it while the button
    is a shut circle; a colour rule that also forced opacity:1 on #info-btn's children (am-c-b: Sun and rays, Vault) showed the "M" of "Making it"."""
    ctx, pg, errors = _open(webkit, f"{site}/t.html", dark)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(400)
    for bid, name, _card, _sc, _ph in ab.AMBER_BGS:
        pg.evaluate("window._altoBg.choose(%s)" % json.dumps(bid))
        pg.wait_for_timeout(250)
        assert pg.evaluate("getComputedStyle(document.getElementById('info-content')).opacity") == "0", name
        pg.evaluate("document.getElementById('info-icon').click()")
        pg.wait_for_timeout(700)
        assert pg.evaluate("getComputedStyle(document.getElementById('info-content')).opacity") == "1", name
        assert pg.evaluate("getComputedStyle(document.querySelector('#info-content p')).color") == "rgb(42, 27, 18)" or "am-c-b" not in pg.evaluate("document.documentElement.className"), name
        pg.evaluate("document.getElementById('info-icon').click()")
        pg.wait_for_timeout(700)
    assert not errors, errors
    ctx.close()


_TIP_JS = r"""(foc)=>{const cv=document.createElement('canvas').getContext('2d');
  const rgb=c=>{cv.clearRect(0,0,1,1);cv.fillStyle='#000';cv.fillStyle=c;cv.fillRect(0,0,1,1);const a=cv.getImageData(0,0,1,1).data;return a};
  const L=a=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(a[0])+.7152*f(a[1])+.0722*f(a[2])};
  document.querySelectorAll('.node.focused').forEach(n=>n.classList.remove('focused'));
  const node=document.querySelector('#world .node .node-card .node-footer').closest('.node'); if(foc) node.classList.add('focused');
  const foot=node.querySelector('.node-footer'); let t=foot.querySelector('.chip-tip'); if(!t){ t=document.createElement('span'); t.className='chip-tip'; foot.appendChild(t); }
  t.textContent='People v. Nunez (1984)'; t.classList.add('on'); t.style.opacity='1';
  const c=getComputedStyle(t), bg=rgb(c.backgroundColor), fg=rgb(c.color); const a=L(bg), b=L(fg);
  return {ratio:(Math.max(a,b)+.05)/(Math.min(a,b)+.05), alpha:bg[3]/255, fg:c.color, bg:c.backgroundColor};}"""


@pytest.mark.parametrize("dark", [True, False])
@pytest.mark.parametrize("focused", [True, False])
def test_a_case_chips_hover_name_reads_in_every_card_shape(webkit, site, dark, focused):
    """The name a chip shows on hover lives inside its card, so the card shapes' own text rules reached it (dark on espresso on the chosen
    card, Poster's ink on every card, cream on kraft): B-1204-CASEPOP. Every shape, both themes, the chosen card and the rest: >= 4.5:1 on a solid plate."""
    ctx, pg, errors = _open(webkit, f"{site}/t.html", dark)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(500)
    for bid, name, card, _sc, _ph in ab.AMBER_BGS:
        pg.evaluate("window._altoBg.choose(%s)" % json.dumps(bid))
        pg.wait_for_timeout(250)
        r = pg.evaluate(_TIP_JS, focused)
        assert r["alpha"] >= .95 and r["ratio"] >= 4.5, (name, card, dark, focused, r)
    assert not errors, errors
    ctx.close()


UNITBAR_JS = r"""(()=>{const px=v=>parseFloat(v)||0, out=[];
 const bars=[...document.querySelectorAll('#world .unit-bar')], L=[...document.querySelectorAll('#world .phase-label-float')], N=[...document.querySelectorAll('#world .phase-numeral')];
 bars.forEach((b,i)=>{const br=b.getBoundingClientRect(); if(!br.width||!br.height) return;
  const R=px(getComputedStyle(b).borderTopLeftRadius);
  const inside=e=>{const r=e.getBoundingClientRect(),y=(r.top+r.bottom)/2; return r.width>0&&y>br.top&&y<br.bottom;};   // (the numeral lives in its band, the bands come first in #world: pair by place, not order)
  [['label',L.find(inside)],['numeral',N.find(inside)]].forEach(([k,e])=>{ if(!e) return; const r=e.getBoundingClientRect(), c=getComputedStyle(e);
   if(!r.width) return;
   const rad=['borderTopLeftRadius','borderTopRightRadius','borderBottomRightRadius','borderBottomLeftRadius'].map(p=>px(c[p]));
   const z=br.height/(b.offsetHeight||br.height);
   out.push({k, i, R, rad, z, inL:r.left-br.left, inR:br.right-r.right, inT:r.top-br.top, inB:br.bottom-r.bottom,
     cut:e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1});});});
 return out;})()"""


@pytest.mark.parametrize("phone", [False, True])
@pytest.mark.parametrize("dark", [True, False])
def test_the_unit_plates_nest_in_the_unit_bar_s_rounded_ends(webkit, site, dark, phone):
    """Luke 2026-12-04 (B-1204-AMBERBAR): "slight problem with not having rounded corners on unit label here with the unit divider having
    them". In every Amber shape the name and numeral plates are rounded on every corner, no rounder than the bar, and inset from its edge."""
    ctx, pg, errors = _open(webkit, f"{site}/t.html", dark, phone)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(500)
    for bid, name, card, _sc, _ph in ab.AMBER_BGS:
        pg.evaluate("window._altoBg.choose(%s)" % json.dumps(bid))
        pg.wait_for_timeout(300)
        res = pg.evaluate(UNITBAR_JS)
        assert len(res) >= 4, (name, res)
        for m in res:
            assert m["R"] > 0, (name, m)
            assert all(0 < r <= m["R"] for r in m["rad"]), (name, m)                 # every corner rounded, never rounder than the bar
            assert min(m["inL"], m["inR"], m["inT"], m["inB"]) > 2, (name, m)        # inset from the bar's edge, not flush
            assert not m["cut"], (name, m)                                            # the label's text whole
        tab = next(m for m in res if m["k"] == "label")
        assert abs(tab["rad"][0] - (tab["R"] - tab["inL"] / tab["z"])) <= 2, (name, tab)        # the curves run parallel: inner = bar radius less the inset
    assert not errors, errors
    ctx.close()


GAP_JS = """(()=>{const nb=document.getElementById('node-nav-bar'),dp=document.getElementById('detail-page');
 const a=nb.getBoundingClientRect(),b=dp.getBoundingClientRect();
 return {shown:nb.classList.contains('visible'),barBottom:a.bottom,dpTop:b.top,shadow:getComputedStyle(nb).boxShadow,seam:getComputedStyle(document.documentElement).getPropertyValue('--nav-seam').trim()};})()"""


@pytest.mark.parametrize("width", [1960, 1440])
@pytest.mark.parametrize("style", ["amber", "classic", "retro"])
@pytest.mark.parametrize("dark", [True, False])
def test_the_detail_page_meets_the_prev_next_bar_with_no_gap(webkit, site, dark, style, width):
    """Luke 2026-12-05, Amber dark: "what is up with the bright line in between part of forward/back navigation bar and detail page label?"
    then "there shouldn't be a gap there to begin with, if you want a gap, put a line, not empty space". The page started 3px under the
    bar and the background art showed through that strip. The page now starts at the bar's foot, at any scroll, and the line is drawn."""
    ctx = webkit.new_context(viewport={"width": width, "height": 1000})
    pg = ctx.new_page()
    pg.goto(f"{site}/t.html")
    pg.wait_for_timeout(600)
    pg.evaluate("localStorage.clear()")
    pg.evaluate("document.documentElement.classList.toggle('dark', %s)" % ("true" if dark else "false"))
    if style != "classic":
        pg.evaluate("window._altoStyle.set(%s)" % json.dumps(style))
        pg.wait_for_timeout(400)
    pg.evaluate("(()=>{const n=[...document.querySelectorAll('#world .node')];showDetail('node',n[3].id.replace(/^node-/,''))})()")
    pg.wait_for_timeout(700)
    for scroll in (0, 400):
        pg.evaluate("document.getElementById('detail-page').scrollTop=%d" % scroll)
        pg.wait_for_timeout(150)
        m = pg.evaluate(GAP_JS)
        assert m["shown"], m
        assert -1.5 <= m["dpTop"] - m["barBottom"] <= 0.5, (style, dark, width, scroll, m)       # no see-through strip between them
    if style == "amber":
        assert "inset" in m["shadow"], m                                                          # the separation is a drawn hairline
        assert m["seam"].replace(" ", "") == "rgba(%s,.3)" % amber.TOKENS["dark" if dark else "light"]["wire"].replace(" ", ""), m
    ctx.close()


KIND_COLOURS = ["#4a9eff", "#e8a87c", "#a78bfa", "#f43f5e", "#10b981", "#fb923c", "#94a3b8", "#7dd3fc", "#8888aa", "#2dd4bf", "#d4a017", "#ffffff", "#1a1a2e"]


@pytest.mark.parametrize("dark", [False, True])
def test_the_detail_title_and_glyph_read_on_amber_s_plate_in_every_kind_colour(webkit, site, dark):
    """Luke 2026-12-05, Civ Pro "Federal Arbitration Act" (RULE) in Amber light: "page label is too washed out in light mode, please fix".
    The title and its glyph keep their kind's hue and reach 4.5:1 on the detail page's plate, light and dark; Classic keeps the colour."""
    ctx, pg, errors = _open(webkit, f"{site}/t.html", dark)
    pg.evaluate("window._altoStyle.set('amber')")
    pg.wait_for_timeout(400)
    plate = "#%02x%02x%02x" % tuple(int(x) for x in amber.TOKENS["dark" if dark else "light"]["bgrgb"].split(","))
    get = ("(()=>{const f=e=>'#'+getComputedStyle(e).color.match(/[\\d.]+/g).slice(0,3).map(v=>(+v).toString(16).padStart(2,'0')).join('');"
           "return [f(document.querySelector('#detail-content .detail-name')),f(document.querySelector('#detail-content .detail-symbol'))];})()")
    for c in KIND_COLOURS:
        pg.evaluate("(c)=>{NODES[3].color=c;showDetail('node',NODES[3].id)}", c)
        pg.wait_for_timeout(120)
        for got in pg.evaluate(get):
            assert amber.contrast(got, plate) >= 4.5, (c, got, round(amber.contrast(got, plate), 2))
    pg.evaluate("window._altoStyle.set('classic')")
    pg.wait_for_timeout(300)
    pg.evaluate("(c)=>{NODES[3].color=c;showDetail('node',NODES[3].id)}", "#e8a87c")
    pg.wait_for_timeout(120)
    assert pg.evaluate(get)[0] == "#e8a87c"                                                   # Classic's own colour, the hue kept
    if not dark:                                                                             # Classic light deepens only the ink drawn
        fill = pg.evaluate("(()=>{const c=getComputedStyle(document.querySelector('#detail-content .detail-name')).webkitTextFillColor;"
                           "const c2=document.createElement('canvas').getContext('2d');c2.fillStyle=c;c2.fillRect(0,0,1,1);"
                           "return '#'+[...c2.getImageData(0,0,1,1).data].slice(0,3).map(v=>v.toString(16).padStart(2,'0')).join('');})()")
        assert amber.contrast(fill, "#ffffff") >= 4.5 and amber.contrast(fill, "#e3e3ea") >= 3.5, fill
    assert not errors, errors
    ctx.close()
