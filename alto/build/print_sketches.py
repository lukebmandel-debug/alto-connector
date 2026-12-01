"""Little sketches of the sheet each print option makes (Luke 2026-11-30: "graphics that show you roughly what you are getting in each print
out option for each file type in the printing box").

Two boxes list print options: the homepage's Print... dialog (home_template.html, `.sm-pick`, data-print = outline | full | ink) and the
timeline page's share dialog (engine template, `.print-opt`, data-print = timeline | current | all | ink). Each option gets a 48x36 drawing as
its `::before`: a data-URI svg, so no markup is added to either box and no text is touched. The paper is always white (it is paper) with a thin
grey edge, so it reads on Classic, Retro, light and dark alike; the colour options carry a little blue and green, the ink-saver ones are
grey line only. Every format has the same two (Luke 2026-11-30, standard print): the Ink-saver, always compact columns (`cols`), and the
Picture (`view`), the page's own view in colour, enlarged to the sheet. A format whose print opens with a study sheet
(system, palace, world, building) shows that sheet in front of the outline (`data-pk=study`).
"""

_P = "#9aa3ad"      # paper edge
_G = "#5b6470"      # ink-saver lines
_B = "#4a7bd0"      # colour
_C = "#e0a24a"


def _svg(body: str) -> str:
    s = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 36' fill='none' stroke='%23566'>" + body + "</svg>"
    return 'url("data:image/svg+xml,' + s + '")'


def _page(x, y, w, h, extra=""):
    return f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='1.5' fill='%23fff' stroke='%2399a'/>" + extra


def _lines(x, y, n, w, gap=3.2):
    return "<path d='" + "".join(f"M{x} {round(y + i * gap, 1)}h{w - (i % 3) * 3}" for i in range(n)) + "'/>"


def _rows():
    sq = "".join(f"M{16 + a} {6 + i * 4}h2" for i, a in enumerate((0, 0, 3, 3, 6, 0)))
    ln = "".join(f"M{20 + a} {7 + i * 4}h{12 - a}" for i, a in enumerate((0, 0, 3, 3, 6, 0)))
    return f"<path d='{sq}' stroke='%2347c' stroke-width='2'/><path d='{ln}'/>"


def _detail(x=14, y=2):
    return (f"<path d='M{x + 3} {y + 4}h14' stroke='%2347c' stroke-width='3'/><rect x='{x + 3}' y='{y + 8}' width='14' height='9' fill='%23ea4' stroke='none' opacity='.6'/>"
            + _lines(x + 3, y + 20, 4, 14, 3))


def _cols():
    t = "".join(f"M{x} 8v21" for x in (8, 19, 30))
    c = "".join(f"M{x + 2} {y}h8v4h-8z" for ci, x in enumerate((8, 19, 30)) for ri, y in enumerate((8, 14, 21)) if (ci + ri) % 4 != 3)
    return f"<path d='{t}' stroke-width='.8'/><path d='{c}'/>"


def _pic():
    c = "".join(f"M{x} {9 if i % 2 == 0 else 21}h7v4h-7z" for i, x in enumerate((8, 17, 26, 35)))
    st = "".join(f"M{x + 3} {13 if i % 2 == 0 else 21}v5" for i, x in enumerate((8, 17, 26, 35)))
    return f"<path d='M6 18h36{st}'/><path d='{c}'/>"


def _view():
    """the page's own view, in colour, filling the sheet: a few coloured cards on their lines"""
    c = "".join(f"<rect x='{x}' y='{y}' width='9' height='5' fill='%23{f}' stroke='%2347c'/>" for x, y, f in
                ((10, 7, "cde"), (27, 10, "fe9"), (13, 17, "cec"), (28, 23, "cde"), (14, 26, "fe9")))
    return "<path d='M19 9.5h8M32 15v8M18 19.5h10M23 26v-3'/>" + c


def _study():
    return (_page(10, 4, 20, 28) + _page(18, 2, 20, 28) +
            "<rect x='21' y='5' width='14' height='10' fill='%23cdc' stroke-width='.7'/><path d='M25 10h.1M31 8h.1' stroke='%2347c' stroke-width='3'/>" + _lines(21, 19, 3, 14))


SK = {
    "outline": _page(12, 2, 24, 32, _rows()),
    "full": _page(10, 4, 24, 30) + _page(18, 2, 24, 30, _detail(20, 2)),
    "current": _page(12, 2, 24, 32, _detail(12, 2)),
    "details": _page(10, 4, 24, 30, _lines(14, 9, 3, 14)) + _page(18, 2, 24, 30, _detail(20, 2)),
    "cols": _page(11, 3, 35, 25) + _page(4, 9, 38, 25, _cols()),
    "pic": _page(4, 6, 40, 26, _pic()),
    "view": _page(7, 3, 34, 30, _view()),
    "study": _study(),
}


def _css(sel_opt: str, keys: dict) -> str:
    """keys: data-print value -> sketch name"""
    rules = []
    for dp, name in keys.items():
        rules.append(f"{sel_opt}[data-print=\"{dp}\"]::before{{--ps:{_svg(SK[name])};}}")
    return "".join(rules)


_BOX = ("{content:'';flex:none;width:48px;height:36px;margin:0 2px 0 0;background:var(--ps) center/contain no-repeat;}")

# the timeline page's share dialog
PAGE_CSS = (
    "#share-dialog .print-opt{display:flex;align-items:center;gap:12px;min-height:48px;}"
    "#share-dialog .print-opt::before" + _BOX +
    _css("#share-dialog .print-opt", {"timeline": "outline", "current": "current", "full": "full", "all": "details", "ink": "cols", "pic": "view"}) +
    "#share-dialog .print-opt[data-pk=\"study\"]::before{--ps:" + _svg(SK["study"]) + ";}"
)

# the homepage's Print... dialog
HOME_CSS = (
    "<style id=\"alto-print-sketches\">"
    ".share-menu .sm-pick[data-print]{display:grid;grid-template-columns:48px 1fr;column-gap:12px;align-items:center;}"
    ".share-menu .sm-pick[data-print]::before" + _BOX.replace("margin:0 2px 0 0;", "grid-row:1/3;") +
    ".share-menu .sm-pick[data-print]>small{grid-column:2;}"
    + _css(".share-menu .sm-pick", {"outline": "outline", "full": "full", "all": "details", "ink": "cols", "pic": "view"}) +
    "".join(f".share-menu .sm-pick[data-print=\"{m}\"][data-pk=\"study\"]::before{{--ps:{_svg(SK['study'])};}}" for m in ("outline", "full")) +
    "@media (max-width:640px){.share-menu .sm-pick[data-print]{min-height:56px;}}"
    "</style>"
)

# the homepage: which formats open with a study sheet (their first two options show it)
HOME_TAG = "b.dataset.pk = (/^(outline|full)$/.test(ch[0]) && /^(system|palace|world|building)$/.test(pg.fmt) ? 'study' : '');"
