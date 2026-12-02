"""A decision tree step's chips in the browser: the card's own chip look, and
each opens its page (WebKit first: Luke reads in Safari)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from test_subtree import _build, _both_kinds  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.mark.parametrize("engine,w,h,phone", [("webkit", 1440, 900, False), ("webkit", 390, 844, True),
                                             ("webkit", 844, 390, True), ("chromium", 1440, 900, False)])
def test_chips_show_on_the_step_and_open_their_page(tmp_path, engine, w, h, phone):
    html, _ = _build(_both_kinds())
    f = tmp_path / "t.html"
    f.write_text(html, encoding="utf-8")
    with sync_api.sync_playwright() as p:
        try:
            b = getattr(p, engine).launch()
        except sync_api.Error as e:
            if "Executable doesn't exist" in str(e):
                pytest.skip(engine + " is not installed here")
            raise
        kw = {"viewport": {"width": w, "height": h}}
        if phone:
            kw.update(has_touch=True, is_mobile=True)
        pg = b.new_page(**kw)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f.as_uri())
        pg.wait_for_timeout(1000)
        pg.evaluate("showDetail('node', 'formation')")
        chips = pg.locator("#detail-content .adt-card .adt-case")
        chips.first.wait_for()
        assert chips.count() == 2
        case, prov = chips.nth(0), chips.nth(1)
        assert "Carbolic" in case.inner_text() and "24 Offer defined" in prov.inner_text()
        assert "char-chip" in case.get_attribute("class") and "char-chip" in prov.get_attribute("class")
        look = "c => [c.style.color, c.firstChild.textContent.trim().charAt(0)]"
        assert case.evaluate(look) != prov.evaluate(look)               # each in its own axis's look
        for c in (case, prov):
            assert c.evaluate("c => { var a=c.getBoundingClientRect(), b=c.closest('.adt-card').getBoundingClientRect();"
                              " return a.left >= b.left - 1 && a.right <= b.right + 1; }")
        for typ, cid, words in (("env", "carbolic", "Carbolic"), ("theme", "rst-24", "willingness to bargain")):
            pg.evaluate("showDetail('node', 'formation')")
            pg.wait_for_timeout(600)
            pg.locator(f"#detail-content .adt-case[data-chip-id='{cid}']").click()
            pg.wait_for_timeout(600)
            assert words in pg.evaluate("document.getElementById('detail-page').innerText"), typ
        assert not errs
        b.close()
