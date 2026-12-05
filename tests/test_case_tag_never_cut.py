"""A case chip's tags are never cut (Luke 2026-12-05: "even if a case name is too long and part of it has to be cut off in subchip, always make
the case tag show up (critical case, overruled...)"). chip_labels.nameBox puts the chip's own words in .alto-lbl-nm, which takes the ellipsis;
the badges are flex:none beside it. Checked in WebKit, on a computer and a phone, in every style, on cards, an enlarged card and the lanes page,
with case names far too long for any chip. The hover name (_altoChipNoTip) still sees the cut."""
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LONG = " and the Extraordinarily Long Consolidated Appellate Proceedings of the Northern District"
STYLES = ["classic", "retro", "amber", "holo"]

MEASURE = r"""(()=>{const bad=[];let n=0,cut=0,tip=0;
 [...document.querySelectorAll('[data-lbl]')].forEach(c=>{const cr=c.getBoundingClientRect(),s=getComputedStyle(c);
  if(!cr.width||!cr.height||s.visibility==='hidden'||cr.bottom<0||cr.top>innerHeight||cr.right<0||cr.left>innerWidth) return;
  const bs=[...c.querySelectorAll(':scope>.alto-lbl')]; if(!bs.length) return; n++;
  const nm=c.querySelector(':scope>.alto-lbl-nm'); if(nm&&nm.scrollWidth>nm.clientWidth+1){ cut++; if(window._altoChipNoTip&&!window._altoChipNoTip(c,c.getAttribute('data-tn')||nm.textContent)) tip++; }
  bs.forEach(b=>{const r=b.getBoundingClientRect(); let why='';
   if(r.width<4) why='zero';
   else if(r.left<cr.left-.5||r.right>cr.right+.5||r.top<cr.top-.5||r.bottom>cr.bottom+.5) why='outside its chip';
   else for(let a=c.parentElement;a&&a!==document.body;a=a.parentElement){const t=getComputedStyle(a);
     if(t.overflowX!=='visible'||t.overflowY!=='visible'){const ar=a.getBoundingClientRect(); if(r.left<ar.left-.5||r.right>ar.right+.5||r.top<ar.top-.5||r.bottom>ar.bottom+.5){why='clipped by '+a.tagName+'.'+String(a.className).slice(0,30);break;}}
     if(a.classList.contains('node-card')) break;}
   if(why) bad.push([why,c.className.slice(0,30),c.textContent.slice(0,24)]);});});
 return {n,cut,tip,bad};})()"""


FNC_DESC = ("A court that has jurisdiction and venue may still decline it when another forum is far more convenient and adequate: "
            "the defendant shows an available, adequate alternative forum, and the private interests (access to proof, witnesses, "
            "enforceability) and public interests (court congestion, local interest, familiarity with the governing law) weigh heavily "
            "toward it. Less favourable law abroad is not enough to defeat dismissal, and when it dismisses without reaching jurisdiction "
            "the court may impose conditions such as waiving limitations defences.")
FNC_CASES = [("Piper Aircraft Co. v. Reyno (1981)", ["\u2605"]), ("Gulf Oil Corp. v. Gilbert (1947)", ["\u2605", "O"]),
             ("Islamic Republic of Iran v. Pahlavi (N.Y. 1984)", ["H"]), ("Sinochem Int'l Co. v. Malaysia Int'l Shipping Corp. (2007)", ["\u2605", "O"])]


def _brief(lanes=False, fnc=False):
    d = json.loads((ROOT / "samples" / "outline_brief.json").read_text(encoding="utf-8"))
    b = d["brief"]
    if lanes:
        b["mode"] = "lanes"          # the horizontal timeline, the same cases
    b["chip_legend"] = [{"label": "O", "meaning": "overruled"}, {"label": "H", "meaning": "history"}]
    vals = b["axes"][0]["values"]
    if fnc:                          # Civ Pro's 1.40 Forum Non Conveniens card: a long summary and four long, tagged case names
        for i, (name, tags) in enumerate(FNC_CASES):
            vals[i]["name"], vals[i]["labels"] = name, tags
        n = next(n for n in d["nodes"] if n["id"] == "unilateral-offers")
        n.update(title="Forum Non Conveniens", desc=FNC_DESC, axis1_values=[v["id"] for v in vals[:4]])
        if not lanes:
            b["layout"] = "flow"     # Civ Pro's timeline: full-width cards, not the outline tree's narrow flank cards
        return d
    for i, v in enumerate(vals):
        v["name"] += LONG
        v["labels"] = ["\u2605", "O"] if i % 2 == 0 else ["O"]
    return d


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    pw = pytest.importorskip("playwright.sync_api")
    from alto.build import amber, backgrounds_import as bi, holo, phone as _phone, phone_minimal as _pm, retro
    from alto.build.builder import build_timeline, load_brief
    d = tmp_path_factory.mktemp("casetag")
    for n in ("outline", "lanes", "fnc", "fnc_lanes"):
        (d / f"{n}.html").write_text(build_timeline(*load_brief(_brief("lanes" in n, "fnc" in n)))[0], encoding="utf-8")
    for folder, name, text in (("retro",) + retro.retro_asset(), ("retro",) + amber.amber_asset(), ("holo",) + holo.holo_asset(),
                               ("phone",) + _phone.phone_asset(), ("phone",) + _pm.phone_min_asset()):
        (d / folder).mkdir(exist_ok=True)
        (d / folder / name).write_text(text, encoding="utf-8")
    lib, js = bi.site_file()
    (d / lib).write_text(js, encoding="utf-8")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(d))
    h.log_message = lambda *a: None
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), h)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no WebKit: {e}")
        yield b, f"http://127.0.0.1:{srv.server_address[1]}"
        b.close()
    srv.shutdown()
    srv.server_close()


@pytest.mark.parametrize("page", ["outline", "lanes"])
@pytest.mark.parametrize("phone", [False, True])
def test_a_long_case_name_is_cut_and_its_tags_never_are(site, page, phone):
    b, base = site
    kw = (dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2) if phone
          else dict(viewport={"width": 1440, "height": 900}))
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{base}/{page}.html", wait_until="load")
    pg.wait_for_timeout(1200)
    pg.evaluate("localStorage.clear()")
    seen = 0
    for st in STYLES:
        pg.evaluate(f"window._altoStyle&&window._altoStyle.set('{st}')")
        pg.wait_for_timeout(600)
        for enlarged in (False, True):
            if enlarged:    # an enlarged card: the first labelled card on screen
                pg.evaluate("(()=>{const c=[...document.querySelectorAll('#world .node [data-lbl]')].find(e=>{const r=e.getBoundingClientRect();return r.width&&r.top>60&&r.bottom<innerHeight-40}); const n=c&&c.closest('.node'); if(n) n.classList.add('focused');})()")
                pg.wait_for_timeout(300)
            r = pg.evaluate(MEASURE)
            assert not r["bad"], (page, phone, st, enlarged, r["bad"][:4])
            assert r["tip"] == 0, (page, phone, st, "a cut name lost its hover name")
            seen += r["n"]
            if not enlarged:
                assert r["cut"] > 0, (page, phone, st, "no long name was cut: the fixture no longer exercises the cut")
        pg.evaluate("document.querySelectorAll('#world .node.focused').forEach(n=>n.classList.remove('focused'))")
    assert seen > 0
    assert not errors, errors
    ctx.close()


def test_unlabelling_a_chip_gives_its_words_back(site):
    b, base = site
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.goto(f"{base}/outline.html", wait_until="load")
    pg.wait_for_timeout(1000)
    name = pg.evaluate("document.querySelector('.node-footer .esym-btn[data-lbl]').getAttribute('data-tn')")
    q = "n=>[...document.querySelectorAll('.node-footer .esym-btn')].filter(e=>(e.getAttribute('data-tn')||e.getAttribute('title'))===n)"
    before = pg.evaluate(q + ".map(e=>[e.textContent,e.querySelectorAll(':scope>.alto-lbl-nm').length])", name)
    assert before and all(k == 1 for _t, k in before)       # labelled: the words sit in their own box
    pg.evaluate("n=>window._altoChipLbl.set('env',Object.keys(window._ALTO_CHIPLBL.byId.env)[0],[],n)", name)
    pg.wait_for_timeout(200)
    after = pg.evaluate(q + ".map(e=>[e.textContent,e.querySelectorAll('.alto-lbl-nm,.alto-lbl').length])", name)
    assert after and all(k == 0 for _t, k in after)
    assert [t for t, _k in after] == [t.rstrip("\u2605O") for t, _k in before]
    ctx.close()


ENLARGED = r"""(()=>{const n=document.querySelector('#world .node.focused'); if(!n) return {err:'nothing enlarged'};
 const card=n.querySelector('.node-card'), out={cut:[],clamp:[],chips:[]};
 const hush=document.createElement('style'); hush.textContent='[data-lbl]::after,[data-lbl]::before{display:none !important}'; document.head.appendChild(hush);  /* (a chip's 44pt hit area is a pseudo box, not its text) */
 [...card.querySelectorAll('*')].forEach(e=>{const s=getComputedStyle(e); if(s.display==='none'||!e.getClientRects().length) return;
  if(!lanes&&e.classList.contains('node-desc')&&s.webkitLineClamp&&s.webkitLineClamp!=='none') out.clamp.push(s.webkitLineClamp);
  if(s.textOverflow==='ellipsis'&&s.overflowX!=='visible'&&e.scrollWidth>e.clientWidth+1) out.cut.push(e.className+'|'+e.textContent.slice(0,30));});
 card.querySelectorAll('[data-lbl]').forEach(c=>{const cr=c.getBoundingClientRect(), bs=[...c.querySelectorAll(':scope>.alto-lbl')];
  const inside=bs.length>0&&bs.every(b=>{const r=b.getBoundingClientRect(); return r.width>3&&r.left>=cr.left-.5&&r.right<=cr.right+.5&&r.top>=cr.top-.5&&r.bottom<=cr.bottom+.5;});
  out.chips.push({t:c.textContent.slice(0,30),sw:c.scrollWidth,cw:c.clientWidth,inside});});
 hush.remove(); return out;})()"""


@pytest.mark.parametrize("page", ["fnc", "fnc_lanes"])
@pytest.mark.parametrize("phone", [False, True])
def test_an_enlarged_card_cuts_no_words(site, page, phone):
    """Luke 2026-12-05, Civ Pro's 1.40 Forum Non Conveniens enlarged: "why are you cutting off text in a node?" An enlarged card shows its
    whole summary (outside the horizontal timeline, whose enlarged box is lanes.py's) and every case name in full, wrapped inside its chip,
    every tag inside the chip; the card scrolls inside when it is taller than the window."""
    b, base = site
    kw = (dict(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2) if phone
          else dict(viewport={"width": 1440, "height": 900}))
    ctx = b.new_context(**kw)
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{base}/{page}.html", wait_until="load")
    pg.wait_for_timeout(1200)
    pg.evaluate("localStorage.clear()")
    js = ENLARGED.replace("!lanes&&", "false&&" if "lanes" in page else "true&&")
    for st in STYLES:
        pg.evaluate(f"window._altoStyle&&window._altoStyle.set('{st}')")
        pg.wait_for_timeout(500)
        pg.evaluate("enterFocus('unilateral-offers')")
        pg.wait_for_timeout(1800)
        r = pg.evaluate(js)
        assert "err" not in r, (page, phone, st, r)
        assert len(r["chips"]) == 4, (page, phone, st, r["chips"])
        assert not r["cut"] and not r["clamp"], (page, phone, st, r)
        bad = [c for c in r["chips"] if c["sw"] > c["cw"] + 1 or not c["inside"]]
        assert not bad, (page, phone, st, bad)
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)
    assert not errors, errors
    ctx.close()
