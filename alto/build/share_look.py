"""The owner's look for a page, carried into a share's copy (Luke, 2026-12-05).

A page's style (Classic, Retro, Holographic, Amber: backgrounds.py SK, `alto-hl-{tid}-style`) and its background
(`alto-hl-{tid}-bg`, {v, t}) are kept under the timeline's own id. A share is re-identified (reidentify.py) to
`s-{key}`, so without this it opened in Classic on the default background. `_sharePush` in alto-cloud.js stamps a
`<script id="alto-look-owner">` right after `<head>`; inside the share's sandboxed frame it runs after the shell's
bridge and before the page's own alto-bg-head, and seeds the share's OWN keys as the starting look. A viewer's own
pick wins: the stamp steps aside once the viewer's value no longer equals the last stamp (`-look0`).

Only two values leave: a style from a closed list and a background id of a closed shape. The owner's imported
pictures ('u:...') never do. This is the Python twin of alto-cloud.js _lookOf/_lookStamp; tests/test_share_look.py
asserts the two agree.
"""
from __future__ import annotations

import json
import re

STYLES = ("classic", "retro", "holo", "amber")
BG = re.compile(r"^(?:|[a-z0-9-]{1,40}|c:[0-9a-f]{6})$")
BLOCK = re.compile(r'<script id="alto-look-owner">[\s\S]*?</script>')
_KEY = re.compile(r"^[a-km-np-z2-9]{22}$")

_JS = ('(function(o,k){try{var L=localStorage,p={};try{p=JSON.parse(L.getItem(k+"-look0")||"{}")||{};}catch(e){}'
       'var s=L.getItem(k+"-style");if(o.s&&(s===null||s===p.s))L.setItem(k+"-style",o.s);'
       'var b=null;try{b=JSON.parse(L.getItem(k+"-bg")||"null");}catch(e){}'
       'if(o.b!==null&&(!b||b.v===p.b))L.setItem(k+"-bg",JSON.stringify({v:o.b,t:0}));'
       'L.setItem(k+"-look0",JSON.stringify(o));}catch(e){}})(')


def look_of(style, bg) -> dict:
    """{s, b} and nothing else: s a known style or '', b a safe background id or None."""
    s = style if style in STYLES else ""
    b = bg.get("v") if isinstance(bg, dict) and isinstance(bg.get("v"), str) and BG.match(bg["v"]) else None
    return {"s": s, "b": b}


def _js_json(v) -> str:
    return json.dumps(v, separators=(",", ":"), ensure_ascii=False)


def stamp(page_html: str, share_key: str, style, bg) -> str:
    if not _KEY.match(share_key or ""):
        raise ValueError("bad share key")
    o = look_of(style, bg)
    js = _JS + _js_json(o) + "," + _js_json("alto-hl-s-" + share_key) + ");"
    page_html = BLOCK.sub("", page_html)
    tag = '<script id="alto-look-owner">' + js + "</script>"
    i = page_html.find("<head>")
    return page_html[: i + 6] + tag + page_html[i + 6:] if i >= 0 else tag + page_html
