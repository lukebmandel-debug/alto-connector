"""A stopped link stays stopped (security review 2026-12-08, section 2F).

"Update every shared copy" and the single "Update shared copy" button send only a link that is still live and this
account's own; they never re-create a stopped key and never mint a new one. "Stop sharing" clears the page's records and
deletes the public copy in one batch, so a cut-short stop never leaves a record that brings the link back.
The real alto-cloud.js functions run under node against a dict-backed Firestore stub that keeps batches atomic and
applies the share rules' owner check. Plain venv + node, no network, no emulator."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CLOUD_JS = (ROOT / "alto" / "cloud" / "alto-cloud.js").read_text(encoding="utf-8")
NODE = shutil.which("node") or str(Path.home() / ".local/node/bin/node")
pytestmark = pytest.mark.skipif(not Path(NODE).is_file(), reason="needs node")

PAGE = "<!DOCTYPE html><html><head><title>Bio</title></head><body><script>var COURSE_ID = 'biology';</script></body></html>"

_HARNESS = r"""
const store = {};
let uid = 'U1', denyUserWrites = false, failCommit = false, beforeCommit = null, commits = [];
class Bytes { constructor(u8){ this.u8 = u8; } static fromUint8Array(u8){ return new Bytes(u8); } toUint8Array(){ return this.u8; } }
const auth = { get currentUser(){ return { uid }; } }, db = {};
const doc = (_db, ...p) => p.join('/');
const collection = (_db, ...p) => p.join('/');
const serverTimestamp = () => ({ seconds: 1 });
const DEL = { __deleteField: true };
const deleteField = () => DEL;
const origGet = () => null;
const _picRefsOf = () => [];
async function _sharePics(){ return 0; }
async function _unsharePics(){}
const clone = (v) => v === undefined ? undefined : JSON.parse(JSON.stringify(v, (k, x) => x instanceof Bytes ? { __b: Array.from(x.u8) } : x),
                                                             (k, x) => x && x.__b ? new Bytes(Uint8Array.from(x.__b)) : x);
function apply(st, op) {
  if (op.k === 'delete') { delete st[op.r]; return; }
  if (op.k === 'update' && !st[op.r]) throw Object.assign(new Error('no document to update'), { code: 'not-found' });
  const base = (op.k === 'update' || (op.o && op.o.merge)) ? Object.assign({}, st[op.r]) : {};
  for (const [f, x] of Object.entries(op.v)) { if (x === DEL) delete base[f]; else base[f] = x; }
  st[op.r] = base;
}
// The rules, as far as these flows need them: users/{uid}/... is the owner's (and, like the allowlist, can be refused);
// shares/{key} is written or deleted only by the uid its owner record names AFTER the batch; an owner record is claimed once.
function check(before, after, op) {
  const m = /^users\/([^/]+)\//.exec(op.r);
  if (m) { if (m[1] !== uid || denyUserWrites) throw Object.assign(new Error('denied'), { code: 'permission-denied' }); return; }
  const o = /^shares\/([^/]+)\/private\/owner$/.exec(op.r);
  if (o) { if (before[op.r] || op.v.owner !== uid) throw Object.assign(new Error('denied'), { code: 'permission-denied' }); return; }
  const s = /^shares\/([^/]+)$/.exec(op.r);
  if (s) { const rec = after['shares/' + s[1] + '/private/owner']; if (!rec || rec.owner !== uid) throw Object.assign(new Error('denied'), { code: 'permission-denied' }); }
}
async function commitOps(ops) {
  if (beforeCommit) { const f = beforeCommit; beforeCommit = null; await f(); }
  if (failCommit) throw Object.assign(new Error('network'), { code: 'unavailable' });
  const after = clone(store);
  for (const op of ops) apply(after, op);
  for (const op of ops) check(store, after, op);
  for (const k of Object.keys(store)) delete store[k];
  Object.assign(store, after);
  commits.push(ops.map(o => o.k + ' ' + o.r));
}
async function setDoc(r, v, o){ await commitOps([{ k: 'set', r, v, o }]); }
async function getDoc(r){ const v = store[r]; return { exists: () => !!v, data: () => clone(v) }; }
async function getDocs(c){
  const rows = Object.keys(store).filter(k => k.startsWith(c + '/') && !k.slice(c.length + 1).includes('/'))
    .map(k => ({ id: k.slice(c.length + 1), ref: k, data: () => clone(store[k]) }));
  return { docs: rows, forEach: (cb) => rows.forEach(cb) };
}
function writeBatch(){
  const ops = [];
  return { set: (r, v, o) => ops.push({ k: 'set', r, v, o }), update: (r, v) => ops.push({ k: 'update', r, v }),
           delete: (r) => ops.push({ k: 'delete', r }), commit: () => commitOps(ops) };
}
const f = new Function('auth','db','doc','collection','serverTimestamp','setDoc','getDoc','getDocs','Bytes','writeBatch','deleteField',
                       'origGet','_picRefsOf','_sharePics','_unsharePics',
  SRC + '; return { META_V, _putPage, _sharePush, _shareUpdateAll, _shareRevoke };');
const api = f(auth, db, doc, collection, serverTimestamp, setDoc, getDoc, getDocs, Bytes, writeBatch, deleteField,
              origGet, _picRefsOf, _sharePics, _unsharePics);
const shares = () => Object.keys(store).filter(k => /^shares\/[^/]+$/.test(k)).sort();
const H = { store, api, shares, commits, set: (o) => { if ('uid' in o) uid = o.uid; if ('deny' in o) denyUserWrites = o.deny;
            if ('fail' in o) failCommit = o.fail; if ('before' in o) beforeCommit = o.before; } };
(async () => {
  const out = {};
  try {
    store['users/U1'] = { pagemetaV: api.META_V };
    store['users/U2'] = { pagemetaV: api.META_V };
    await (new Function('H', 'PAGE', 'return (async () => {' + SCENARIO + '})();'))(H, PAGE).then(v => Object.assign(out, v));
  } catch (e) { out.error = String(e && e.stack || e); }
  process.stdout.write(JSON.stringify(out));
})();
"""


def _src() -> str:
    a, b = CLOUD_JS.index("  const MAX_PAGE_BYTES"), CLOUD_JS.index("  // Shares made before owner records")
    c, d = CLOUD_JS.index("  const KEY_ALPHABET"), CLOUD_JS.index("  // The homepage's share menu")
    e = CLOUD_JS.index("  async function _shareRevoke(")
    g = CLOUD_JS.index("\n  }\n", e) + 5
    return CLOUD_JS[a:b] + CLOUD_JS[c:d] + CLOUD_JS[e:g]


def run(tmp_path, scenario: str) -> dict:
    runner = tmp_path / "h.js"
    runner.write_text("const SRC = %s;\nconst SCENARIO = %s;\nconst PAGE = %s;\n%s" % (
        json.dumps(_src()), json.dumps(scenario), json.dumps(PAGE), _HARNESS), encoding="utf-8")
    out = json.loads(subprocess.check_output([NODE, str(runner)], timeout=60))
    assert "error" not in out, out["error"]
    return out


# Four of Alice's pages: A live, B's public copy gone but its page record kept (state a), C's page record cleared but its
# listing record kept (state b), D naming a key whose owner record is Bob's.
SETUP = r"""
  const { store, api, shares } = H;
  for (const k of ['A', 'B', 'C', 'D']) await api._putPage(k, PAGE, 'T' + k);
  const a = (await api._sharePush('A', 'TA', 'new')).shareKey;
  const b = (await api._sharePush('B', 'TB', 'new')).shareKey;
  const c = (await api._sharePush('C', 'TC', 'new')).shareKey;
  delete store['shares/' + b];
  delete store['shares/' + c]; store['users/U1/pages/C'].shareKey = '';
  const d = 'bobskeyabcdefghijk2345';
  store['shares/' + d + '/private/owner'] = { owner: 'U2' };
  store['shares/' + d] = { html: '<p>bob</p>', title: 'Bob', updatedAt: 1 };
  store['users/U1/pages/D'].shareKey = d; store['users/U1/pagemeta/D'].shareKey = d;
  const before = shares();
"""


def test_update_every_shared_copy_sends_only_live_links_this_account_owns(tmp_path):
    out = run(tmp_path, SETUP + r"""
  const r = await api._shareUpdateAll(null);
  return { r, before, after: shares(), a, b, c, d, aTitle: store['shares/' + a].title, bob: store['shares/' + d].html,
           cMeta: store['users/U1/pagemeta/C'].shareKey, cPage: store['users/U1/pages/C'].shareKey };
""")
    assert out["r"] == {"total": 4, "done": 1, "failed": 0, "skipped": 3}
    assert out["after"] == out["before"] == sorted(["shares/" + out["a"], "shares/" + out["d"]])  # nothing re-created, nothing new
    assert out["aTitle"] == "TA"
    assert out["bob"] == "<p>bob</p>"                       # another account's share is never written
    assert out["cPage"] == "" and out["cMeta"] == out["c"]  # no new key recorded for C


def test_update_every_shared_copy_reports_not_shared_in_the_dialog():
    body = CLOUD_JS[CLOUD_JS.index("function _wireUpdateAll("):CLOUD_JS.index("async function _shareRevoke(")]
    assert "(r.skipped ? ', ' + r.skipped + ' not shared' : '')" in body
    fn = CLOUD_JS[CLOUD_JS.index("async function _shareUpdateAll("):CLOUD_JS.index("function _wireUpdateAll(")]
    assert "_sharePush(p.key, p.title, 'update')" in fn and "_mintKey" not in fn


def test_the_update_button_never_brings_back_a_stopped_link(tmp_path):
    out = run(tmp_path, SETUP + r"""
  const res = {};
  for (const k of ['B', 'C', 'D']) {
    try { await api._sharePush(k, 'x', 'push'); res[k] = 'sent'; } catch (e) { res[k] = e.notShared ? 'not shared' : String(e); }
  }
  const pa = await api._sharePush('A', 'TA2', 'push');
  await api._putPage('E', PAGE, 'TE');                          // a page never shared: the same button still creates
  const pe = await api._sharePush('E', 'TE', 'push');
  return { res, before, after: shares(), a, pa, pe, eRec: store['users/U1/pages/E'].shareKey,
           eMeta: store['users/U1/pagemeta/E'].shareKey, aTitle: store['shares/' + a].title };
""")
    assert out["res"] == {"B": "not shared", "C": "not shared", "D": "not shared"}
    assert out["pa"]["shareKey"] == out["a"] and out["aTitle"] == "TA2"
    assert out["eRec"] == out["eMeta"] == out["pe"]["shareKey"] != out["a"]
    assert out["after"] == sorted(out["before"] + ["shares/" + out["pe"]["shareKey"]])


def test_a_stop_that_lands_during_an_update_wins(tmp_path):
    # the link is live when Update checks, and stopped before its write lands: the write fails, nothing is re-created
    out = run(tmp_path, r"""
  const { store, api, shares } = H;
  await api._putPage('A', PAGE, 'TA');
  const a = (await api._sharePush('A', 'TA', 'new')).shareKey;
  H.set({ before: async () => { delete store['shares/' + a]; } });
  let err = '';
  try { await api._sharePush('A', 'TA2', 'push'); } catch (e) { err = e.code || String(e); }
  return { err, after: shares() };
""")
    assert out["err"] == "not-found" and out["after"] == []


def test_stop_sharing_clears_the_records_and_the_public_copy_in_one_batch(tmp_path):
    out = run(tmp_path, r"""
  const { store, api, shares, commits } = H;
  await api._putPage('A', PAGE, 'TA');
  const a = (await api._sharePush('A', 'TA', 'new')).shareKey;
  commits.length = 0;
  const ok = await api._shareRevoke('A');
  return { ok, commits, a, after: shares(), page: store['users/U1/pages/A'].shareKey, meta: store['users/U1/pagemeta/A'].shareKey,
           owner: store['shares/' + a + '/private/owner'] };
""")
    assert out["ok"] is True and out["after"] == [] and out["page"] == "" and out["meta"] == ""
    assert len(out["commits"]) == 1
    assert sorted(out["commits"][0]) == sorted(["set users/U1/pages/A", "set users/U1/pagemeta/A", "delete shares/" + out["a"]])
    assert out["owner"] == {"owner": "U1"}


def test_a_cut_short_stop_leaves_everything_as_it_was(tmp_path):
    out = run(tmp_path, r"""
  const { store, api, shares } = H;
  await api._putPage('A', PAGE, 'TA');
  const a = (await api._sharePush('A', 'TA', 'new')).shareKey;
  H.set({ fail: true });
  let err = ''; try { await api._shareRevoke('A'); } catch (e) { err = e.code; }
  H.set({ fail: false });
  const mid = { live: shares().length, page: store['users/U1/pages/A'].shareKey, meta: store['users/U1/pagemeta/A'].shareKey };
  await api._shareRevoke('A');                                   // the owner tries again
  return { err, a, mid, after: shares(), page: store['users/U1/pages/A'].shareKey, meta: store['users/U1/pagemeta/A'].shareKey };
""")
    assert out["err"] == "unavailable"
    assert out["mid"] == {"live": 1, "page": out["a"], "meta": out["a"]}   # still listed as shared, so it can be stopped
    assert out["after"] == [] and out["page"] == "" and out["meta"] == ""


def test_an_owner_off_the_beta_list_can_still_stop_and_the_link_stays_stopped(tmp_path):
    out = run(tmp_path, r"""
  const { store, api, shares } = H;
  await api._putPage('A', PAGE, 'TA');
  const a = (await api._sharePush('A', 'TA', 'new')).shareKey;
  H.set({ deny: true });
  const ok = await api._shareRevoke('A');
  const mid = shares();
  H.set({ deny: false });                                        // back on the list later: Update must not re-open it
  let push = ''; try { await api._sharePush('A', 'TA', 'push'); push = 'sent'; } catch (e) { push = e.notShared ? 'not shared' : String(e); }
  const all = await api._shareUpdateAll(null);
  return { ok, mid, push, all, after: shares(), page: store['users/U1/pages/A'].shareKey };
""")
    assert out["ok"] is True and out["mid"] == [] and out["after"] == []
    assert out["push"] == "not shared"
    assert out["all"] == {"total": 1, "done": 0, "failed": 0, "skipped": 1}


def test_stop_sharing_clears_a_record_left_by_an_older_cut_short_stop(tmp_path):
    out = run(tmp_path, SETUP + r"""
  const okB = await api._shareRevoke('B'), okC = await api._shareRevoke('C');
  return { okB, okC, after: shares(), b: [store['users/U1/pages/B'].shareKey, store['users/U1/pagemeta/B'].shareKey],
           c: [store['users/U1/pages/C'].shareKey, store['users/U1/pagemeta/C'].shareKey] };
""")
    assert out["okB"] is True and out["okC"] is True
    assert out["b"] == ["", ""] and out["c"] == ["", ""]


def test_stop_sharing_cannot_delete_another_accounts_share(tmp_path):
    out = run(tmp_path, SETUP + r"""
  let err = ''; try { await api._shareRevoke('D'); } catch (e) { err = e.code; }
  return { err, bob: !!store['shares/' + d], rec: store['users/U1/pages/D'].shareKey === d };
""")
    assert out["err"] == "permission-denied" and out["bob"] is True and out["rec"] is True
