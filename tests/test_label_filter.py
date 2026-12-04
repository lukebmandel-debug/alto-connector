"""The label filter (Luke 2026-12-03, B-1203-LABELFILTER): the LABELS entries in the Filter panel are toggles. Picking labels dims every case chip inside a
card that carries none of them (several picks = OR); cards are never dimmed by it; "Clear labels" puts everything back; remembered per timeline in
localStorage only; a pass that changes nothing writes nothing. Torts-shaped local fixture only (tests/torts_fixture.py), headless WebKit, offline.
Set ALTO_LBLF_SHOTS=<dir> to also save screenshots there."""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "tools", ROOT / "tests"):
    sys.path.insert(0, str(p))

STAR = "★"
LEGEND = [{"label": STAR, "meaning": "critical case"}, {"label": "H", "meaning": "history"}, {"label": "R", "meaning": "states the modern rule"},
          {"label": "O", "meaning": "overruled"}, {"label": "P", "meaning": "plurality, no majority"}, {"label": "L", "meaning": "limited or narrowed"},
          {"label": "A", "meaning": "applies the rule"}, {"label": "S", "meaning": "split or open question"}]
# case i: [] / [★] / [R] / [★, A] / [H] / [O] ... (a quarter unlabelled, so "none of the picked" is always there)
TAGS = [[], [STAR], ["R"], [STAR, "A"], ["H"], ["O"], ["A"], [], ["R"], [STAR], ["S"], ["L"]]


def _label(d):
    b = d["brief"]
    b["chip_legend"] = copy.deepcopy(LEGEND)
    if not b.get("axes"):                       # a page with no case axis (lanes): its characters carry the labels
        for i, e in enumerate(b.get("entities", [])):
            t = TAGS[i % len(TAGS)]
            if t:
                e["labels"] = list(t)
        return d
    for i, v in enumerate(b["axes"][0]["values"]):
        t = TAGS[i % len(TAGS)]
        v.pop("label", None)
        if t:
            v["labels"] = list(t)
    vals = [v["id"] for v in b["axes"][0]["values"]]
    for j, n in enumerate(d["nodes"]):          # every card carries a few cases
        if not n.get("axis1_values"):
            n["axis1_values"] = [vals[j % len(vals)], vals[(j + 1) % len(vals)], vals[(j + 3) % len(vals)]]
    return d


def _pages():
    import torts_fixture as tf
    from alto.build.builder import build_timeline, load_brief
    out = {"torts": tf.page(data=_label(tf.brief()))}
    for n in ("lanes", "contracts"):
        d = json.loads((ROOT / "samples" / f"{n}_brief.json").read_text(encoding="utf-8"))
        out[n] = build_timeline(*load_brief(_label(d)))[0]
    return out


@pytest.fixture(scope="module")
def site():
    import phone_matrix as pm
    try:
        pw = pm._playwright()
    except ImportError:
        pytest.skip("Playwright is not installed")
    s = pm.serve(_pages(), {}, {})
    yield pw, f"http://127.0.0.1:{s.server_address[1]}", pm
    s.shutdown()


STATE = """() => { const ch = [...document.querySelectorAll('.node .tsym-btn,.node .esym-btn,.node .csym-btn,.node-card .tsym-btn,.node-card .esym-btn,.node-card .csym-btn')]
    .filter(e => !e.closest('#nav,#nav-drawer-body,#ef-panel'));
  const D = window._ALTO_CHIPLBL || {}, K = {'csym-btn': 'char', 'esym-btn': 'env', 'tsym-btn': 'theme'};
  const judged = e => { for (const c in K) if (e.classList.contains(c)) { const k = K[c]; return Object.keys((D.byId || {})[k] || {}).length + Object.keys((D.byName || {})[k] || {}).length > 0; } return false; };
  return {n: ch.length, dim: ch.filter(e => e.classList.contains('lblf-dim')).map(e => e.getAttribute('data-lbl') || ''),
          lit: ch.filter(e => !e.classList.contains('lblf-dim') && judged(e)).map(e => e.getAttribute('data-lbl') || ''),
          op: ch.filter(e => e.classList.contains('lblf-dim')).map(e => +getComputedStyle(e).opacity),
          elDim: document.querySelectorAll('.node .csym-btn.lblf-dim').length,
          cardsDim: document.querySelectorAll('.node.lblf-dim,.node-card.lblf-dim').length,
          entDim: document.querySelectorAll('.node-card.ent-dimmed').length,
          pressed: [...document.querySelectorAll('#ef-panel .alto-lbl-legend button.lg[aria-pressed="true"]')].map(b => b.getAttribute('data-l')),
          clr: (() => { const c = document.querySelector('#ef-panel .alto-lbl-legend .lblf-clr'); return c ? !c.hidden : null; })(),
          ls: Object.keys(localStorage).filter(k => k.startsWith('alto-lblf:')).map(k => localStorage.getItem(k)), cls: document.documentElement.className}; }"""


def _run(site, steps, page="torts", query="", phone=False, dark=False, shot=None):
    import asyncio
    pw, base, pm = site

    async def go():
        async with pw.async_playwright() as p:
            try:
                b = await p.webkit.launch()
            except Exception as e:
                pytest.skip(f"no WebKit: {e}")
            kw = dict(viewport={"width": 402, "height": 874}, is_mobile=True, has_touch=True, device_scale_factor=2, user_agent=pm.UA) if phone \
                else dict(viewport={"width": 1440, "height": 900})
            ctx = await b.new_context(color_scheme="dark" if dark else "light", **kw)
            pg = await ctx.new_page()
            await pg.goto(f"{base}/{page}.html{query}", wait_until="load", timeout=45000)
            await pg.wait_for_timeout(2500)
            out = []
            for s in steps:
                if s == "open":
                    await pg.evaluate("document.getElementById('filter-toggle').click()")
                    await pg.wait_for_timeout(700)
                elif s == "reload":
                    await pg.reload(wait_until="load")
                    await pg.wait_for_timeout(2500)
                elif s.startswith("tap:"):
                    sel = s[4:]
                    loc = pg.locator(sel).first
                    await loc.scroll_into_view_if_needed()
                    if phone:
                        await loc.tap()
                    else:
                        await loc.click()
                    await pg.wait_for_timeout(400)
                elif s.startswith("shot:"):
                    d = os.environ.get("ALTO_LBLF_SHOTS")
                    if d:
                        await pg.screenshot(path=str(Path(d) / s[5:]))
                elif s == "state":
                    out.append(await pg.evaluate(STATE))
                else:
                    out.append(await pg.evaluate(s))
            await b.close()
            return out
    return asyncio.run(go())


def _lbl(l):
    return f'#ef-panel .alto-lbl-legend button.lg[data-l="{l}"]'


def _has(tags, picked):
    return any(t in tags.split(" ") for t in picked)


def test_the_labels_are_toggles_and_one_pick_dims_the_cases_without_it(site):
    s0, s1 = _run(site, ["open", "state", f"tap:{_lbl(STAR)}", "shot:torts-star.png", "state"])
    assert s0["n"] > 0 and not s0["dim"] and s0["pressed"] == [] and s0["clr"] is False
    assert s1["pressed"] == [STAR] and s1["clr"] is True
    assert s1["dim"] and s1["lit"]
    assert all(not _has(t, [STAR]) for t in s1["dim"]) and all(_has(t, [STAR]) for t in s1["lit"])
    assert max(s1["op"]) < 0.5                      # clearly dimmed
    assert s1["cardsDim"] == 0 and s1["entDim"] == 0  # cards themselves untouched
    assert s1["elDim"] == 0                          # the (unlabelled) element chips are not cases: never judged
    assert s1["ls"] == [json.dumps([STAR], separators=(",", ":"))] or json.loads(s1["ls"][0]) == [STAR]


def test_several_picks_are_an_or_and_clear_labels_puts_everything_back(site):
    s1, s2, s3 = _run(site, ["open", f"tap:{_lbl(STAR)}", "state", f"tap:{_lbl('R')}", "shot:torts-star-r.png", "state",
                             "tap:#ef-panel .alto-lbl-legend .lblf-clr", "shot:torts-cleared.png", "state"])
    assert sorted(s2["pressed"]) == sorted([STAR, "R"])
    assert len(s2["lit"]) > len(s1["lit"])          # OR widens what stays lit
    assert all(_has(t, [STAR, "R"]) for t in s2["lit"]) and all(not _has(t, [STAR, "R"]) for t in s2["dim"])
    assert s3["dim"] == [] and s3["pressed"] == [] and s3["clr"] is False and s3["ls"] == [] and "lblf-on" not in s3["cls"]


def test_tapping_a_picked_label_again_unpicks_it_and_the_pick_is_remembered_per_timeline(site):
    s1, s2, s3 = _run(site, ["open", f"tap:{_lbl('R')}", f"tap:{_lbl(STAR)}", f"tap:{_lbl(STAR)}", "state", "reload", "open", "state",
                             "tap:#ef-panel .alto-lbl-legend .lblf-clr", "state"])
    assert s1["pressed"] == ["R"] and s2["pressed"] == ["R"] and s2["dim"] == s1["dim"]
    assert s3["pressed"] == []


def test_the_label_filter_stacks_with_the_element_filter_without_changing_it(site):
    r = _run(site, ["open", "tap:#ef-panel .ef-chip[data-fs]", "state", f"tap:{_lbl(STAR)}", "state", "tap:#ef-panel .alto-lbl-legend .lblf-clr", "state"])
    e0, both, e1 = r
    assert e0["entDim"] > 0 and both["entDim"] == e0["entDim"] and e1["entDim"] == e0["entDim"]  # the element filter's cards are its own
    assert both["dim"] and not e1["dim"]


def test_a_pass_that_changes_nothing_writes_nothing(site):
    WATCH = """async () => { const recs = []; const mo = new MutationObserver(m => recs.push(...m)); mo.observe(document.documentElement, {attributes: true, childList: true, subtree: true});
      window._altoLblFilter.set(window._altoLblFilter.get()); await new Promise(r => setTimeout(r, 400));
      document.body.appendChild(document.createComment('x')); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); await new Promise(r => setTimeout(r, 300));
      mo.disconnect(); return recs.filter(r => !(r.type === 'childList' && r.target === document.body)).map(r => r.type + ':' + (r.attributeName || '') + ':' + (r.target.className || r.target.nodeName)); }"""
    idle, picked = _run(site, ["open", WATCH, f"tap:{_lbl(STAR)}", WATCH])
    assert idle == [] and picked == [], (idle, picked)


def test_it_works_on_a_phone(site):
    s0, s1, s2 = _run(site, ["open", "state", f"tap:{_lbl(STAR)}", "shot:torts-phone-star.png", "state",
                             "tap:#ef-panel .alto-lbl-legend .lblf-clr", "state",
                             "document.querySelector('" + _lbl("R") + "').getBoundingClientRect().height"], phone=True)[:3]
    assert "mobile" in s0["cls"] and s0["n"] > 0
    assert s1["pressed"] == [STAR] and s1["dim"] and all(not _has(t, [STAR]) for t in s1["dim"]) and s1["cardsDim"] == 0
    assert s2["dim"] == [] and s2["pressed"] == []


def test_a_phone_label_row_is_a_full_size_target(site):
    (h,) = _run(site, ["open", "document.querySelector('" + _lbl("R") + "').getBoundingClientRect().height"], phone=True)
    assert h >= 44


@pytest.mark.parametrize("style,dark", [("classic", False), ("classic", True), ("retro", False), ("holo", True)])
def test_every_style_shows_the_pick_and_dims(site, style, dark):
    (s,) = _run(site, ["open", f"tap:{_lbl(STAR)}", "state"], query=f"?style={style}", dark=dark)
    assert s["pressed"] == [STAR] and s["dim"] and max(s["op"]) < 0.5 and s["cardsDim"] == 0


@pytest.mark.parametrize("page", ["lanes", "contracts"])
def test_other_formats_dim_their_case_chips_too(site, page):
    pw, base, pm = site
    (s,) = _run(site, ["open", f"tap:{_lbl(STAR)}", "state"], page=page)
    assert s["pressed"] == [STAR] and s["n"] > 0 and s["dim"] and all(not _has(t, [STAR]) for t in s["dim"])
