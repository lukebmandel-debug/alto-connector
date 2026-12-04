"""The quiz blur (B-1204-QUIZBLUR, study.py): while a quiz or a deck of flash cards is taken on a detail page, the rest of the
page is blurred, inert and aria-hidden; the quiz stays sharp and usable; "Show page" unblurs and "Blur page" blurs again;
every start is blurred again (never remembered); submitting, "Done" or leaving the page ends it. WebKit, desktop and phone."""
import functools
import http.server
import socketserver
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")

from alto.build.builder import build_timeline, load_brief  # noqa: E402
from test_study_browser import _brief  # noqa: E402

SIZES = {"desk": ({"width": 1400, "height": 900}, False), "phone": ({"width": 390, "height": 844}, True)}


@pytest.fixture(scope="module")
def url(tmp_path_factory):
    root = tmp_path_factory.mktemp("qblur")
    (root / "page.html").write_text(build_timeline(*load_brief(_brief()))[0], encoding="utf-8")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    h.log_message = lambda *a: None
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/page.html"
    srv.shutdown()


@pytest.fixture(scope="module")
def webkit():
    with pw.sync_playwright() as p:
        try:
            b = p.webkit.launch()
        except Exception as e:
            pytest.skip(f"no webkit: {e}")
        yield b
        b.close()


@pytest.fixture(params=list(SIZES))
def pg(request, webkit, url):
    vp, mobile = SIZES[request.param]
    ctx = webkit.new_context(viewport=vp, has_touch=mobile, is_mobile=mobile)
    page = ctx.new_page()
    page.errs = []
    page.on("pageerror", lambda e: page.errs.append(str(e)))
    page.goto(url)
    page.wait_for_timeout(1400)
    page.evaluate("showDetail('node','formation')")
    page.wait_for_timeout(800)
    yield page
    assert not page.errs, page.errs
    ctx.close()


STATE = """() => { const dc = document.getElementById('detail-content');
  return {blur: document.documentElement.classList.contains('ast-qb'), filter: getComputedStyle(dc).filter,
          inert: !!dc.inert, aria: dc.getAttribute('aria-hidden'), up: [...document.querySelectorAll('.ast.ast-up')].length,
          ph: document.querySelectorAll('.ast-qb-ph').length}; }"""


def _st(pg):
    return pg.evaluate(STATE)


def _blurred(s):
    return s["blur"] and "blur" in s["filter"] and s["inert"] and s["aria"] == "true" and s["up"] == 1


def _clear(s):
    return not s["blur"] and s["filter"] == "none" and not s["inert"] and s["aria"] is None and s["up"] == 0 and s["ph"] == 0


def _sharp_and_on_top(pg, sel):
    """The quiz is outside the blurred element, unfiltered, and what a click at its middle hits."""
    return pg.evaluate("""(sel) => { const b = document.querySelector(sel), dc = document.getElementById('detail-content');
      if(dc.contains(b)) return false; for(let e = b; e; e = e.parentElement){ if(getComputedStyle(e).filter !== 'none') return false; }
      const r = b.getBoundingClientRect(), y = Math.min(Math.max(r.top + 60, 10), innerHeight - 10);
      const hit = document.elementFromPoint(r.left + r.width / 2, y); return !!hit && b.contains(hit); }""", sel)


def test_a_quiz_blurs_the_page_until_shown_and_ends_on_submit(pg):
    q = pg.locator(".ast-quiz")
    q.scroll_into_view_if_needed()
    assert _clear(_st(pg))                                            # nothing blurred before the quiz starts
    assert not q.locator(".ast-qb-eye").is_visible()
    q.locator('input[data-q=q1][data-c="0"]').check(); pg.wait_for_timeout(300)
    assert _blurred(_st(pg))                                          # blurred by default on the first answer
    q.locator(".ast-qb-eye").scroll_into_view_if_needed()
    assert _sharp_and_on_top(pg, ".ast-quiz")
    assert pg.evaluate("document.activeElement === null || !document.getElementById('detail-content').contains(document.activeElement)")
    q.locator('input[data-q=q3][data-c="1"]').check()                # the quiz still takes answers
    assert q.locator("input:checked").count() == 2
    eye = q.locator(".ast-qb-eye")
    assert "Show page" in eye.inner_text() and eye.get_attribute("aria-pressed") == "false"
    eye.click(); pg.wait_for_timeout(200)
    s = _st(pg)
    assert not s["blur"] and s["filter"] == "none" and not s["inert"] and s["aria"] is None and s["up"] == 1
    assert "Blur page" in eye.inner_text() and eye.get_attribute("aria-pressed") == "true"
    eye.click(); pg.wait_for_timeout(200)
    assert _blurred(_st(pg))                                          # and back on
    q.get_by_role("button", name="Submit answers").click(); pg.wait_for_timeout(300)
    assert _clear(_st(pg))                                            # finishing ends it at once
    assert pg.evaluate("document.getElementById('detail-content').contains(document.querySelector('.ast-quiz'))")
    assert "2 / 3" in q.locator(".asq-score").inner_text().replace("\n", " ")
    # a new quiz (a retake) starts blurred again, even after "Show page" last time
    q.get_by_role("button", name="Retake").first.click(); pg.wait_for_timeout(300)
    assert _blurred(_st(pg))
    q.get_by_role("button", name="Done").click(); pg.wait_for_timeout(200)
    assert _clear(_st(pg))


def test_the_unblur_choice_is_not_remembered(pg):
    q = pg.locator(".ast-quiz")
    q.scroll_into_view_if_needed()
    q.locator('input[data-q=q1][data-c="0"]').check(); pg.wait_for_timeout(200)
    q.locator(".ast-qb-eye").click(); pg.wait_for_timeout(200)
    assert not _st(pg)["blur"]
    q.get_by_role("button", name="Done").click(); pg.wait_for_timeout(200)
    q.locator('input[data-q=q2][data-c="0"]').check(); pg.wait_for_timeout(200)
    assert _blurred(_st(pg))
    assert "Show page" in q.locator(".ast-qb-eye").inner_text()


def test_flash_cards_blur_and_leaving_the_page_ends_it(pg):
    c = pg.locator(".ast-cards")
    c.scroll_into_view_if_needed()
    c.locator(".asc-card").click(); pg.wait_for_timeout(650)
    assert _blurred(_st(pg))
    assert "flip" in c.locator(".asc-card").get_attribute("class")
    assert _sharp_and_on_top(pg, ".ast-cards")
    c.get_by_role("button", name="✓ Know it").click(); pg.wait_for_timeout(300)
    assert c.locator(".asc-count").inner_text() == "2 / 3"
    # starting the quiz ends the deck's blur session and starts its own
    pg.locator(".ast-up .ast-qb-eye").click(); pg.wait_for_timeout(200)
    pg.locator('.ast-quiz input[data-q=q1][data-c="0"]').check(); pg.wait_for_timeout(300)
    s = _st(pg)
    assert _blurred(s) and pg.evaluate("document.querySelector('.ast-quiz').classList.contains('ast-up')")
    # another page: the quiz is over, nothing left floating
    pg.evaluate("showDetail('node', NODES_SRC.find(n => n.id !== 'formation').id)"); pg.wait_for_timeout(800)
    assert _clear(_st(pg))
    assert pg.evaluate("[...document.querySelectorAll('#detail-page > .ast')].length") == 0


def test_printing_during_a_quiz_prints_the_page_unblurred(pg):
    q = pg.locator(".ast-quiz")
    q.scroll_into_view_if_needed()
    q.locator('input[data-q=q1][data-c="0"]').check(); pg.wait_for_timeout(200)
    pg.evaluate("dispatchEvent(new Event('beforeprint'))")
    s = _st(pg)
    assert not s["blur"] and not s["inert"] and s["up"] == 0
    pg.evaluate("dispatchEvent(new Event('afterprint'))"); pg.wait_for_timeout(100)
    assert _blurred(_st(pg))
