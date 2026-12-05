"""Copy and paste work on Alto pages (Luke, 2026-12-05: "copy paste doesn't seem to work, it only allows highlighting of text").

Cause: on a computer, selecting text on a card, the detail page or the Overview turns it into a highlight on mouseup (notes_v2
applyHighlight) and then CLEARED the selection, so Cmd+C, Edit > Copy and the right-click Copy had nothing to copy. The highlight
now keeps its text selected (keepSelected). These tests build the timeline, outline and lanes samples, select text by dragging on
an enlarged card and on a detail page in WebKit (Chromium too where installed), press Meta+C and read the copied text from a copy
event, then paste it into the search field with Meta+V. Skipped without Playwright."""
import functools
import http.server
import json
import sys
import tempfile
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from alto.build.builder import build_timeline, load_brief  # noqa: E402

try:
    import playwright.sync_api as pw
except ImportError:
    pw = None

SAMPLES = {"timeline": "contracts_brief.json", "outline": "outline_brief.json", "lanes": "lanes_brief.json"}


def test_highlight_keeps_the_selection():
    from alto.build import notes_v2
    src = Path(notes_v2.__file__).read_text(encoding="utf-8")
    assert "function keepSelected(" in src and "if(!pend) keepSelected(h.id);" in src


def test_exam_panel_text_selects():
    from alto.build import exam_mode, select_guard
    assert "[data-alto-select]" in select_guard.OK
    assert "box.setAttribute('data-alto-select', '')" in Path(exam_mode.__file__).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def origin():
    d = Path(tempfile.mkdtemp(prefix="alto-copy-"))
    for name, sample in SAMPLES.items():
        brief = json.loads((ROOT / "samples" / sample).read_text(encoding="utf-8"))
        (d / f"{name}.html").write_text(build_timeline(*load_brief(brief))[0], encoding="utf-8")
    (d / "alto-cloud.js").write_text("", encoding="utf-8")

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(d)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module", params=["webkit", "chromium"])
def browser(request):
    if pw is None:
        pytest.skip("Playwright is not installed")
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch() if request.param == "webkit" else p.chromium.launch()
        except Exception as e:
            pytest.skip(f"no {request.param}: {str(e)[:80]}")
        yield b
        try:
            b.close()
        except Exception:
            pass


CAPTURE = "window.__copied=null;document.addEventListener('copy',function(){window.__copied=String(getSelection())},true);"

# first visible text node of at least 9 characters inside the element: where to start the drag
FIND = """(s)=>{var el=document.querySelector(s); if(!el) return null;
  var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT,{acceptNode:function(n){return n.textContent.trim().length>8?1:3}}), t;
  while((t=w.nextNode())){ var r=document.createRange(); r.selectNodeContents(t); var b=r.getBoundingClientRect();
    if(b.width>40 && b.height>4 && b.top>0 && b.bottom<innerHeight && b.left>0){ var e=document.elementFromPoint(b.left+3,b.top+b.height/2);
      if(e && t.parentElement.contains(e)) return {x:b.left+2, y:b.top+Math.min(b.height,18)/2, w:Math.min(b.width-6,110)}; } }
  return null}"""


def _copy(page, sel):
    at = page.evaluate(FIND, sel)
    assert at, f"no visible text in {sel}"
    page.mouse.move(at["x"], at["y"])
    page.mouse.down()
    page.mouse.move(at["x"] + at["w"], at["y"], steps=8)
    page.mouse.up()
    page.wait_for_timeout(400)
    page.evaluate("window.__copied=null")
    page.keyboard.press("Meta+c")
    page.wait_for_timeout(150)
    return page.evaluate("window.__copied")


@pytest.mark.parametrize("fmt", list(SAMPLES))
def test_select_copy_paste(browser, origin, fmt):
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    try:
        page.add_init_script(CAPTURE)
        page.goto(f"{origin}/{fmt}.html")
        page.wait_for_timeout(1500)
        nid = page.evaluate("""()=>{var n=[].find.call(document.querySelectorAll('.node[id]'),function(n){return n.querySelector('.node-card')});
          var id=n.id.replace(/^node-/,''); enterFocus(id); return id}""")
        page.wait_for_timeout(2000)
        if fmt == "timeline":
            got = _copy(page, ".node.focused .node-card")
            assert got and len(got.strip()) > 3, f"enlarged card copied {got!r}"
        page.evaluate("(i)=>showDetail('node',i)", nid)
        page.wait_for_timeout(1500)
        got = _copy(page, "#detail-page")
        assert got and len(got.strip()) > 3, f"detail page copied {got!r}"
        assert page.evaluate("String(getSelection())").strip() == got.strip(), "the highlight dropped the selection"
        # paste what was copied into the search field
        page.evaluate("()=>{ if(typeof closeDetail==='function') closeDetail(); }")
        page.wait_for_timeout(300)
        page.evaluate("()=>{ var q=document.getElementById('search-input'); if(typeof openSearch==='function') openSearch(); q.focus(); }")
        page.keyboard.press("Meta+v")
        page.wait_for_timeout(150)
        assert page.input_value("#search-input").strip() == got.strip()
    finally:
        page.close()
