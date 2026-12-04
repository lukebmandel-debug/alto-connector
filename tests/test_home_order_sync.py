"""The owner's own homepage order on the account (Luke 2026-12-03, "My manual order"): 'alto-home-order-v1' {v, t} syncs to
users/{uid}.homeOrder / homeOrderAt, the newest arrangement winning in both directions; it is cleared on sign-out, a second account on
the same browser sees none of it, and a value over 100000 characters is never pushed. Runs the real alto-cloud.js against the Firestore
stand-in of test_backgrounds."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from test_backgrounds import _STUBS  # noqa: E402
from test_chips_sync_guard import base, browser, pw  # noqa: E402,F401  (the same site and browsers)

KEY, USER = "alto-home-order-v1", "users/u1"
MINE = json.dumps({"p": ["Torts", "Civ Pro"], "f": {"Torts": ["k2", "k1"]}})
THEIRS = json.dumps({"p": ["Civ Pro", "Torts"], "f": {}})


def _page(browser, base, docs=None, local=None, who="u1", owner=None):
    """who: the uid the account answers with; None = signed out."""
    ctx = browser.new_context()
    pg = ctx.new_page()
    stubs = dict(_STUBS)
    user = "null" if who is None else "{uid:'%s',displayName:'T',email:'t@example.com',photoURL:''}" % who
    a = stubs["firebase-auth.js"]
    old = "cb({uid:'u1',displayName:'T',email:'t@example.com',photoURL:''})"
    assert old in a
    stubs["firebase-auth.js"] = a.replace(old, "cb(%s)" % user)
    pg.route("https://www.gstatic.com/firebasejs/**", lambda r: r.fulfill(
        status=200, content_type="text/javascript", body=stubs[r.request.url.rsplit("/", 1)[1]]))
    seed = {}
    if local is not None:
        seed[KEY] = local
    if owner:
        seed["alto-local-owner-v1"] = owner
    pg.add_init_script("window.__fs={docs:%s,writes:[]};" % json.dumps(docs or {}))
    pg.add_init_script("try{ if(!sessionStorage.getItem('seeded')){ sessionStorage.setItem('seeded','1'); const s=%s; for(const k in s) localStorage.setItem(k,s[k]); } }catch(e){}" % json.dumps(seed))
    pg.goto(base + "/sync.html")
    pg.wait_for_timeout(2500)
    out = (pg.evaluate("window.__fs.docs"), pg.evaluate("localStorage.getItem(%r)" % KEY))
    ctx.close()
    return out


def test_the_newer_arrangement_wins_in_both_directions(browser, base):
    # newer here → up; older on the account is overwritten
    docs, _ = _page(browser, base, docs={USER: {"homeOrder": THEIRS, "homeOrderAt": 50}}, local=json.dumps({"v": MINE, "t": 100}), owner="u1")
    assert docs[USER]["homeOrder"] == MINE and docs[USER]["homeOrderAt"] == 100
    # newer on the account → down; the account keeps it
    docs, ls = _page(browser, base, docs={USER: {"homeOrder": THEIRS, "homeOrderAt": 500}}, local=json.dumps({"v": MINE, "t": 100}), owner="u1")
    assert json.loads(ls) == {"v": THEIRS, "t": 500} and docs[USER]["homeOrder"] == THEIRS


def test_signing_out_clears_it(browser, base):
    docs, ls = _page(browser, base, local=json.dumps({"v": MINE, "t": 100}), who=None, owner="u1")
    assert ls is None and not any("homeOrder" in d for d in docs.values())


def test_a_second_account_on_the_same_browser_sees_none_of_it(browser, base):
    docs, ls = _page(browser, base, local=json.dumps({"v": MINE, "t": 100}), who="u2", owner="u1")
    assert ls is None, ls
    assert not any("Torts" in json.dumps(d) for d in docs.values()), docs


@pytest.mark.parametrize("n,goes", [(100000, True), (100001, False)])
def test_the_hundred_thousand_character_cap(browser, base, n, goes):
    docs, _ = _page(browser, base, local=json.dumps({"v": "x" * n, "t": 100}), owner="u1")
    assert ("homeOrder" in docs.get(USER, {})) is goes
