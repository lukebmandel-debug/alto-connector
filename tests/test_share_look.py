"""A share opens in the owner's look (style + background) and carries nothing else (B-1205-SHARESTYLE).
alto-cloud.js _lookOf/_lookStamp and alto/build/share_look.py must agree; the stamp writes only {s, b} into the
share's own keys, never an imported ('u:') picture, and a viewer's own pick wins. Plain venv + node, no network."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build import share_look as SL  # noqa: E402

NODE = shutil.which("node") or str(Path.home() / ".local/node/bin/node")
CLOUD_JS = (ROOT / "alto" / "cloud" / "alto-cloud.js").read_text(encoding="utf-8")
KEY = "czckq4utebcx5rvgdptrgt"
PAGE = "<!DOCTYPE html><html><head><title>t</title></head><body>x</body></html>"


def _js_src():
    parts = [re.search(r"  const LOOK_STYLES = .*?;\n", CLOUD_JS).group(0),
             re.search(r"  const LOOK_BG = .*?;\n", CLOUD_JS).group(0),
             re.search(r"  const LOOK_BLOCK = .*?;\n", CLOUD_JS).group(0),
             re.search(r"  function _lookOf\(.*?\n  }\n", CLOUD_JS, re.S).group(0),
             re.search(r"  function _lookStamp\(.*?\n  }\n", CLOUD_JS, re.S).group(0)]
    return "".join(parts)


def _node(body):
    if not Path(NODE).exists():
        pytest.skip("node not installed")
    out = subprocess.run([NODE, "-e", _js_src() + body], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


CASES = [("amber", {"v": "c:1a2b3c", "t": 5}), ("retro", {"v": "", "t": 1}), ("holo", {"v": "u:abc123", "t": 9}),
         ("evil", {"v": "x\"</script><script>alert(1)", "t": 1}), ("classic", None), ("", {"v": "dusk-lake", "t": 2}),
         ("amber", {"v": "r-grid", "t": 3, "uid": "SECRET", "m": "still"})]


@pytest.mark.parametrize("style,bg", CASES)
def test_python_and_browser_stamp_agree(style, bg):
    js = _node("process.stdout.write(JSON.stringify(_lookStamp(%s,%s,%s,%s)));" % (
        json.dumps(PAGE), json.dumps(KEY), json.dumps(style), json.dumps(bg)))
    assert js == SL.stamp(PAGE, KEY, style, bg)


def test_only_style_and_background_leave():
    for style, bg in CASES:
        o = SL.look_of(style, bg)
        assert set(o) == {"s", "b"}
        assert o["s"] in SL.STYLES + ("",)
        assert o["b"] is None or (SL.BG.match(o["b"]) and not o["b"].startswith("u:"))
    out = SL.stamp(PAGE, KEY, "amber", {"v": "r-grid", "t": 3, "uid": "SECRET"})
    assert "SECRET" not in out and "uid" not in out and out.count("alto-look-owner") == 1
    assert SL.look_of("holo", {"v": "u:abc123"}) == {"s": "holo", "b": None}
    assert "</script><script>alert" not in SL.stamp(PAGE, KEY, "x", {"v": "x\"</script><script>alert(1)"})
    with pytest.raises(ValueError):
        SL.stamp(PAGE, "../users/x", "amber", None)


def test_restamp_replaces_and_sits_first_in_head():
    once = SL.stamp(PAGE, KEY, "amber", None)
    twice = SL.stamp(once, KEY, "retro", None)
    assert twice.count('id="alto-look-owner"') == 1 and '"s":"retro"' in twice
    assert twice.index("alto-look-owner") < twice.index("<title>")


def _run_stamp(store, style, bg):
    """Run the stamped script against an in-memory localStorage (as the share frame has); return what it holds."""
    html = SL.stamp(PAGE, KEY, style, bg)
    js = re.search(r'<script id="alto-look-owner">(.*?)</script>', html).group(1)
    body = ("var D=%s;var localStorage={getItem:function(k){return k in D?D[k]:null;},setItem:function(k,v){D[k]=String(v);}};"
            "%s process.stdout.write(JSON.stringify(D));") % (json.dumps(store), js)
    if not Path(NODE).exists():
        pytest.skip("node not installed")
    out = subprocess.run([NODE, "-e", body], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_frame_gets_owner_look_then_viewer_pick_wins():
    k = "alto-hl-s-" + KEY
    d = _run_stamp({}, "amber", {"v": "dusk-lake", "t": 4})
    assert set(d) == {k + "-style", k + "-bg", k + "-look0"}                    # the share's own keys, nothing else
    assert d[k + "-style"] == "amber" and json.loads(d[k + "-bg"])["v"] == "dusk-lake"
    d[k + "-style"] = "classic"                                                  # the viewer switches
    d2 = _run_stamp(d, "retro", {"v": "dusk-lake", "t": 4})                      # the owner pushes again
    assert d2[k + "-style"] == "classic"                                         # the viewer's pick stays
    d3 = _run_stamp(_run_stamp({}, "amber", None), "retro", None)                # a viewer who never picked follows the owner
    assert d3[k + "-style"] == "retro"


def test_style_sync_and_bulk_update_are_owner_only():
    # style syncs to the owner's own users/{uid}/tl/{tid}, never for a share id; the bulk update reuses each page's own key
    assert "const _syKey = (tid) => (tid && !SHARE_TID.test(tid))" in CLOUD_JS
    assert "setDoc(mainRef, { style: ls.v, styleAt: ls.t" in CLOUD_JS
    body = re.search(r"async function _shareUpdateAll\(step\) \{.*?\n  \}\n", CLOUD_JS, re.S).group(0)
    assert "_listPages()" in body and "_sharePush(p.key, p.title, 'update')" in body and "_mintKey" not in body
    rules = (ROOT / "alto" / "firestore.rules").read_text(encoding="utf-8")
    assert "'tl'" in re.search(r"function ownCollection\(coll\) \{.*?\}", rules, re.S).group(0)
