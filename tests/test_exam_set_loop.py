"""Luke 2026-12-13: Exam went blank once a Respondeat Superior claim was added. Two balances that each `sets` a gate (servant; a step
inside an element) waited on each other: a gate inside an element has no place of its own, so it counted as "before" every balance."""
import copy

import test_exam_gates as G
from test_exam_gates import _open, _lean, _step, _is  # noqa: F401
from test_exam_mode import webkit  # noqa: F401  (fixture)


def _claim():
    c = copy.deepcopy(G.BOSS)
    c["elements"] = ["beta"]
    sc = next(s for s in c["steps"] if s["id"] == "scope")
    del sc["at"]; sc["in"] = "beta"                         # like §228(b), inside Scope of Employment
    trip = next(b for b in c["balances"] if b["id"] == "trip")
    trip["at"] = "after:beta"
    return c


def test_two_setting_balances_do_not_loop(webkit, tmp_path):
    ctx, pg, errs = _open(webkit, tmp_path, [_claim()], "boss")
    _step(pg, "tort", "Met")
    _lean(pg, "kind", 0, "l"); _lean(pg, "kind", 1, "l"); _lean(pg, "kind", 2, "l")
    assert _is(pg, "servant") == "Met"
    _lean(pg, "trip", 0, "l"); _lean(pg, "trip", 1, "l")
    _lean(pg, "kind", 0, "r"); _lean(pg, "kind", 1, "r"); _lean(pg, "kind", 2, "r")
    assert _is(pg, "servant") == "Not met"
    assert pg.locator("#alto-exam .ex-body").inner_text().strip()
    assert not errs, errs
    ctx.close()
