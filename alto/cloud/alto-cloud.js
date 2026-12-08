/* ────────────────────────────────────────────────────────────────────────────
   alto-cloud.js — v3 (per-timeline merge sync) for the Alto connector site.

   Derived from Terrarium-Alto's v2 with the SAME merge semantics (highlight
   union by id+quote-hash, tombstone ledger, longer-note wins; reports one doc
   per id with {deleted} tombstones, 25-newest cap; theme last-change-wins),
   generalized to many timelines per user:

     users/{uid}                      — { theme, homeSort, homeSortAt, homeBg, homeBgAt }   (account-wide)
     users/{uid}/tl/{tid}             — { highlights, hl_removed, hl_trash, hl_trash_purged, fw, study, bg, bgAt, chips, chipsAt, un, unAt, updatedAt }
     users/{uid}/tl/{tid}/reports/{id}— { data, deleted, ts }
     users/{uid}/pages/{key}          — { html, updatedAt }
     users/{uid}/pagemeta/{key}       — { title, heading, project, units,
                                          search, shareKey, updatedAt,
                                          added, viewedAt, plan }
                                          (plan: the study plan's day + node of each item and the exam date, no text)
     users/{uid}/bglib/{id}           — { e, t, del }   an imported background: its
                                          library entry (JSON text), when it last
                                          changed, and whether it was removed
     users/{uid}/bgimg/{id}           — { d, type, t }  its picture (Bytes, <= 950 KB)
     users/{uid}/pics/{ref}           — { d, type, t, w, h }  a picture of the owner's own on a page or
                                          card, its small size (Bytes, <= 200 KB; alto/build/photos.py)
     users/{uid}/picbig/{ref}         — { d, type, t }  the same, large (Bytes, <= 950 KB)
     shares/{key}/pics/{ref}, picbig  — copies of the pictures a share's page names, made when the
                                          share is made or updated (world-readable by `get`, like the share)

   That last one is a whole private timeline page, filed under the opaque key
   in its /pv/{key}/ URL rather than under a timeline id, so nothing about it
   is legible from outside. It is covered by the same users/{uid} rule as
   everything else here — which is what actually keeps it private.

   Which timeline this page belongs to:
     timeline pages:  <script src="/alto-cloud.js" data-tid="{tid}">
     reports page:    ?course={tid}
     homepage:        none (theme + account only)

   OFFLINE-SAFE: no-op unless served over http(s).
   ──────────────────────────────────────────────────────────────────────────── */
(async () => {
  if (location.protocol !== 'http:' && location.protocol !== 'https:') return;

  // Filled in at publish time from the PUBLISHER's own Firebase project — see
  // alto/cloud/__init__.py. Empty here on purpose: a project baked into this
  // file would collect every reader of every published timeline into one
  // Auth tenant, Firestore and free-tier quota. Empty = sync off, highlights
  // stay in localStorage.
  const firebaseConfig = {
    apiKey:            "",
    authDomain:        "",
    projectId:         "",
    storageBucket:     "",
    messagingSenderId: "",
    appId:             "",
  };
  const configured = !!firebaseConfig.apiKey && !firebaseConfig.apiKey.startsWith('PASTE_');

  // Which timeline is this page about?
  const scriptEl = document.querySelector('script[src*="alto-cloud.js"]');
  // `let`: the private shell loads this file before it knows which timeline it
  // is about to show (one shell serves them all), then names it with setTid().
  let TID = (scriptEl && scriptEl.dataset && scriptEl.dataset.tid)
    || new URLSearchParams(location.search).get('course') || null;

  let _resolveReady, _isReady = false;
  const ready = new Promise(r => { _resolveReady = () => { _isReady = true; r(); }; });
  let termsTicked = false;   // the sign-in box was ticked for the sign-in now under way (see the terms block near the end)
  const cloud = {
    enabled: configured,
    user: null,
    known: false,
    tid: TID,
    // Synchronous once Firebase is up: the popup must open inside the tap that
    // asked for it, and even an already-resolved await gives Safari on iOS a
    // reason to call it unprompted and block it.
    signIn:  () => !termsGate() ? Promise.resolve(null) : _isReady ? _signIn() : ready.then(() => _signIn()),
    signOut: async () => { await ready; return _signOut(); },
    sync:    async () => { await ready; return requestSync('manual'); },
    // Tell the sync layer which timeline the page now on screen is. Without it a
    // page shown by the private shell has no id and syncs nothing: highlights and
    // notes stayed on the device that made them.
    setTid:  (tid) => {
      if (!configured) return false;
      return ready.then(() => _setTid(tid));
    },
    /* Manual edit mode (alto/build/manual_edit.py): the owner's edits to one
       timeline, one document beside the notes — users/{uid}/edits/{tid},
       {data: JSON text, updatedAt}. The connector folds them into the draft
       (alto/edits.py) and marks them done. Nothing else reads or writes it. */
    getEdits: async (tid) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _getEdits(tid);
    },
    putEdits: async (tid, obj) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _putEdits(tid, obj);
    },
    watchEdits: (tid, cb) => {
      if (!configured) return () => {};
      let stop = null, off = false;
      ready.then(() => { if (!off) stop = _watchEdits(tid, cb); });
      return () => { off = true; try { stop && stop(); } catch (e) {} };
    },
    // Private timelines: the page itself lives in Firestore under the owner's
    // uid, so the rules decide who may read it. `ready` never resolves when the
    // publisher has no Firebase project, hence the check before the await.
    /* A timeline started on the homepage, without Claude (alto/build/starter.py):
       its draft where the connector keeps drafts (users/{uid}/alto_projects,
       alto_timelines — the same {data: JSON text} documents store/cloud.py
       writes), and its private page, made from the site's starter. */
    createTimeline: async (o) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _createTimeline(o || {});
    },
    cleanTitle: (s) => _cleanTitle(s),
    moveTimeline: async (key, tid, project) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _moveTimeline(key, tid, project);
    },
    renameTimeline: async (key, tid, title) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _renameTimeline(key, tid, title);
    },
    // the listing record's name for a timeline, told by the page when its owner renames it there
    setHeading: async (key, heading) => {
      if (!configured) return false;
      await ready;
      const u = auth.currentUser;
      if (!u || !key || !/^[A-Za-z0-9_-]{8,64}$/.test(key)) return false;
      const h = _cleanTitle(heading);
      if (!h) return false;
      await setDoc(doc(db, 'users', u.uid, 'pagemeta', key), { heading: h }, { merge: true });
      return true;
    },
    renameProject: async (from, to) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _renameProject(from, to);
    },
    binTimeline: async (key) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _binTimeline(key);
    },
    restoreTimeline: async (key) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _restoreTimeline(key);
    },
    purgeExpired: async () => {
      if (!configured) return 0;
      await ready; return _purgeExpired();
    },
    binDays: 30,
    getPage: async (key) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _getPage(key);
    },
    putPage: async (key, html, title) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _putPage(key, html, title);
    },
    // Everything this account has published privately. This is what lets the
    // homepage show you your own private timelines — without it they are
    // reachable only by a 22-character URL you have to have kept.
    listPages: async () => {
      if (!configured) return [];
      await ready; return _listPages();
    },
    // Backfill for pages uploaded before titles were stored. Without it every
    // timeline published up to now lists as "Untitled" forever, because the
    // list deliberately never fetches the 600 KB the title could be read from.
    ensureTitle: async (key, title, tid) => {
      if (!configured) return false;
      await ready; return _ensureTitle(key, title, tid);
    },
    // The listing record for a page, (re)written from the html in hand when it
    // is missing or older than this code — the private shell calls it each
    // time it opens a page, which is what heals pages uploaded before it.
    ensureMeta: async (key, html) => {
      if (!configured) return false;
      await ready; return _ensureMeta(key, html);
    },
    // Just the listing record — a few KB, where getPage is the whole page.
    // The private shell uses its updatedAt to decide whether a cached copy
    // is still current without downloading the page to find out.
    // The owner opened this private timeline: stamp its listing record, which
    // is what the homepage's "recently viewed" order sorts by.
    markViewed: async (key) => {
      if (!configured) return false;
      await ready; return _markViewed(key);
    },
    getPageMeta: async (key) => {
      if (!configured) return null;
      await ready; return _getPageMeta(key);
    },
    metaOf: (html) => _metaOf(html),
    /* ── shares ──────────────────────────────────────────────────────────
       A share is opened by someone signed in to nothing, so getShare must
       work with no user at all — the rules allow `get` on shares/{key} and
       nothing else. Everything that WRITES one needs the owner. */
    getShare: async (key) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _getShare(key);
    },
    /* The three things an owner does with a share. A share is a SNAPSHOT: it
       is written by shareCreate and does not move again until sharePush is
       called, so republishing a timeline never changes what a recipient sees.
       That is the point — the owner decides when their work goes out. */
    shareCreate: async (pageKey, title) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _sharePush(pageKey, title, 'new');
    },
    sharePush: async (pageKey, title) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _sharePush(pageKey, title, 'push');
    },
    shareUpdateAll: async (step) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _shareUpdateAll(step);
    },
    shareRevoke: async (pageKey) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _shareRevoke(pageKey);
    },
    shareUrl: (shareKey) => location.origin + '/s/' + shareKey + '/',
    reidentify: (html, shareKey) => _reidentify(html, shareKey),
    /* Shares someone has kept. A REFERENCE, never a copy: if this stored the
       html, revoking a share would leave every recipient still reading it. */
    saveShare: async (key, title, html) => {
      if (!configured) throw new Error('sync not configured');
      await ready; return _saveShare(key, title, html);
    },
    // Adds colours + search terms to a share this account already kept.
    // Never creates one: keeping a share is the reader's decision.
    refreshShared: async (key, html) => {
      if (!configured) return false;
      await ready; return _refreshShared(key, html);
    },
    listShared: async () => {
      if (!configured) return [];
      await ready; return _listShared();
    },
    forgetShare: async (key) => {
      if (!configured) return false;
      await ready; return _forgetShare(key);
    },
    /* Backgrounds the account imported (alto/build/backgrounds_import.py, which
       does everything else: the picker, resizing, the browser's own copy). Kept
       under users/{uid} like everything above, so only their owner can read them;
       pages name one by id and never carry its picture. */
    bgLib: {
      list:   async () => { await _bgReady(); return _bgList(); },
      put:    async (id, entry, bytes, type) => { await _bgReady(); return _bgPut(id, entry, bytes, type); },
      bytes:  async (id) => { await _bgReady(); return _bgBytes(id); },
      rename: async (id, entry) => { await _bgReady(); return _bgRename(id, entry); },
      remove: async (id) => { await _bgReady(); return _bgRemove(id); },
    },
    /* Pictures of the owner's own (alto/build/photos.py, which does everything else: the
       resizing, the strip, the viewer). Kept under users/{uid} like the rest; a page names one
       by ref and never carries it. `shared` reads a copy that a share made for its readers, who
       need no account. */
    pics: {
      put:    async (ref, th, big, meta) => { await _bgReady(); return _picPut(ref, th, big, meta); },
      get:    async (ref, kind) => { await _bgReady(); return _picGet(ref, kind); },
      remove: async (ref) => { await _bgReady(); return _picRemove(ref); },
      // remove what timeline `tid` named and no longer names, unless something else still names it (done a while after each edit)
      sweep:  async (tid) => { await _bgReady(); return _picSweep(String(tid || '')); },
      shared: async (key, ref, kind) => { if (!configured) throw new Error('not-configured'); await ready; return _picShared(key, ref, kind); },
      count:  (html) => _picRefsOf(html).length,
      // how many pictures this account's page would send with a share link (the share dialog says so before it is made)
      countOf: async (pageKey) => {
        await _bgReady();
        const snap = await getDoc(doc(db, 'users', auth.currentUser.uid, 'pages', pageKey));
        const page = snap.exists() ? await _unpackPage(snap.data() || {}) : '';
        return _picRefsOf(page).length;
      },
    },
  };
  window.AltoCloud = cloud;

  if (!configured) { console.warn('[AltoCloud] not configured — local-only.'); return; }

  const _note = document.querySelector('.acct-note');
  if (_note) _note.textContent = 'Your highlights, notes, and reports sync securely across your devices.';

  const V = '10.12.5';
  const [{ initializeApp },
         { getAuth, GoogleAuthProvider, signInWithPopup, signInWithRedirect,
           getRedirectResult, signOut, onAuthStateChanged, browserLocalPersistence,
           setPersistence },
         { getFirestore, doc, collection, setDoc, getDoc, getDocs, deleteDoc,
           onSnapshot, serverTimestamp, Bytes, writeBatch, deleteField }] =
    await Promise.all([
      import(`https://www.gstatic.com/firebasejs/${V}/firebase-app.js`),
      import(`https://www.gstatic.com/firebasejs/${V}/firebase-auth.js`),
      import(`https://www.gstatic.com/firebasejs/${V}/firebase-firestore.js`),
    ]);

  const app  = initializeApp(firebaseConfig);
  const auth = getAuth(app);
  const db   = getFirestore(app);
  try { await setPersistence(auth, browserLocalPersistence); } catch (e) {}

  let HL_KEY = TID ? `alto-hl-${TID}` : null;
  let RP_KEY = TID ? `alto-rp-${TID}` : null;
  let TR_KEY = TID ? `alto-hl-${TID}-trash` : null;   // deleted notes/highlights (the trash)
  let FW_KEY = TID ? `alto-hl-${TID}-fw` : null;      // the Freewrite document: {html, mod}
  let ST_KEY = TID ? `alto-hl-${TID}-st` : null;      // flash-card marks and quiz scores (study.py)
  const TH_KEY = 'alto-theme-v1';
  const SORT_KEY = 'alto-home-sort-v1';       // the homepage's project order
  const ORDER_KEY = 'alto-home-order-v1';     // the owner's own order of projects and files: {v: JSON text, t}
  const HBG_KEY = 'alto-bg-home-v1';          // the homepage's (and reports') background: {v, t}
  let BG_KEY = TID ? `alto-hl-${TID}-bg` : null;   // this timeline's background: {v, t}
  let CH_KEY = TID ? `alto-hl-${TID}-chips` : null; // this timeline's top chip bar, 'on' (open, the default) or 'off': {v, t}
  // This timeline's unit numbers, 'roman' | 'numbers' (unit_numbers.py): {v, t}. A share link (s-<key>) has none of its
  // own: it shows the owner's choice, stamped into the copy by _sharePush, so it is never read or synced here.
  const SHARE_TID = /^s-[a-km-np-z2-9]{22}$/;
  const _unKey = (tid) => (tid && !SHARE_TID.test(tid)) ? `alto-hl-${tid}-un` : null;
  let UN_KEY = _unKey(TID);
  // This timeline's style, 'classic' | 'retro' | 'holo' | 'amber' (backgrounds.py SK), a bare string, with the time it was
  // picked kept beside it (-style-t) so the newest pick wins across devices. A share has none of its own to sync: _lookStamp.
  const _syKey = (tid) => (tid && !SHARE_TID.test(tid)) ? `alto-hl-${tid}-style` : null;
  let SY_KEY = _syKey(TID);
  let META_KEY = TID ? `alto-cloud-meta-v3-${TID}` : 'alto-cloud-meta-v3';
  const RP_CAP = 25, TOMB_CAP = 800, TRASH_CAP = 200;

  // The browser's own setter, kept before the prototype is patched below. origSet
  // writes localStorage (this layer's own keys); the patch itself must write
  // whichever Storage it was called on — sessionStorage included.
  const nativeSet = Storage.prototype.setItem;
  const origSet = (k, v) => nativeSet.call(localStorage, k, v);
  const origGet = localStorage.getItem.bind(localStorage);

  const loadMeta = () => { try { return JSON.parse(origGet(META_KEY) || '{}'); } catch (e) { return {}; } };
  let meta = loadMeta();
  const saveMeta = () => { try { origSet(META_KEY, JSON.stringify(meta)); } catch (e) {} };

  const hash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); };
  const parseArr = s => { try { const a = JSON.parse(s || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } };
  const hlKey = h => ((h && h.id) || 'x') + '§' + hash(String((h && h.quote) || ''));
  const rpTs = id => { const n = parseInt(String(id || '').replace(/^r/, ''), 10); return isNaN(n) ? 0 : n; };

  // Which copy of one highlight to keep. A highlight carries `mod`, when its note
  // was last edited: the later edit wins, so shortening or clearing a note sticks
  // (the old rule — the longer note wins — put a deleted sentence straight back).
  // Copies with no `mod` (made before it existed) fall back to the longer note.
  function newerNote(local, remote) {
    const lm = Number(local.mod) || 0, rm = Number(remote.mod) || 0;
    if (lm || rm) return rm > lm;
    return String(remote.note || '').length > String(local.note || '').length;
  }

  function mergeHl(localArr, remoteArr, removed) {
    const out = [], seen = new Set();
    const rmap = new Map(remoteArr.map(h => [hlKey(h), h]));
    for (const h of localArr) {
      const k = hlKey(h);
      if (removed.has(k) || seen.has(k)) continue;
      seen.add(k);
      const r = rmap.get(k);
      out.push(r && newerNote(h, r) ? r : h);
    }
    for (const h of remoteArr) {
      const k = hlKey(h);
      if (removed.has(k) || seen.has(k)) continue;
      seen.add(k); out.push(h);
    }
    return out;
  }

  // The trash: union of both sides by id+quote, minus anything permanently deleted
  // (purged ledger), oldest first, newest TRASH_CAP kept.
  function mergeTrash(localArr, remoteArr, purged) {
    const byKey = new Map();
    for (const h of [...remoteArr, ...localArr]) {
      const k = hlKey(h);
      if (!purged.has(k) && !byKey.has(k)) byKey.set(k, h);
    }
    return [...byKey.values()].sort((a, b) => (a.del || 0) - (b.del || 0)).slice(-TRASH_CAP);
  }

  // Freewrite: one document per timeline, {html, mod}. The later edit wins whole.
  const parseFw = s => {
    try { const o = JSON.parse(s || 'null');
      return o && typeof o === 'object' ? { html: String(o.html || ''), mod: Number(o.mod) || 0 } : null;
    } catch (e) { return null; }
  };

  // Study progress (study.py): {v:1, s:{<section key>:{m, k:{<card id>:[state,t]},
  // b:{s,n,t} best, l:{s,n,t,bl} last, a:attempts}}}. Merged field by field: a card's
  // mark by its own time (newest wins; a cleared mark is state 0, so it stays cleared),
  // the best score by its share right (a tie keeps the earlier), the last attempt by
  // time, the attempt count by size. Keys are written sorted so equal data is equal text.
  const parseSt = s => {
    try { const o = JSON.parse(s || 'null'); return o && o.s && typeof o.s === 'object' ? o : { v: 1, s: {} }; }
    catch (e) { return { v: 1, s: {} }; }
  };
  const sortedObj = o => { const r = {}; Object.keys(o).sort().forEach(k => { r[k] = o[k]; }); return r; };
  function mergeStudy(a, b) {
    const out = { v: 1, s: {} };
    const keys = new Set([...Object.keys(a.s || {}), ...Object.keys(b.s || {})]);
    const share = r => (r && r.n ? r.s / r.n : -1);
    for (const key of [...keys].sort()) {
      const x = (a.s || {})[key] || {}, y = (b.s || {})[key] || {}, r = {};
      const k = {};
      for (const src of [x.k || {}, y.k || {}])
        for (const id of Object.keys(src)) {
          const m = src[id];
          if (Array.isArray(m) && (!k[id] || (Number(m[1]) || 0) > (Number(k[id][1]) || 0))) k[id] = m;
        }
      if (Object.keys(k).length) r.k = sortedObj(k);
      if (x.b || y.b) r.b = share(y.b) > share(x.b) ? y.b : x.b;
      if (x.l || y.l) r.l = (Number(y.l && y.l.t) || 0) > (Number(x.l && x.l.t) || 0) ? y.l : (x.l || y.l);
      const at = Math.max(Number(x.a) || 0, Number(y.a) || 0);
      if (at) r.a = at;
      r.m = Math.max(Number(x.m) || 0, Number(y.m) || 0);
      out.s[key] = r;
    }
    return out;
  }

  function mergeReports(localArr, remoteMap, tombs) {
    const byId = new Map();
    for (const e of localArr) if (e && e.id && !tombs.has(e.id)) byId.set(e.id, e);
    for (const [id, e] of remoteMap) if (!tombs.has(id) && !byId.has(id)) byId.set(id, e);
    return [...byId.values()].sort((a, b) => rpTs(b.id) - rpTs(a.id)).slice(0, RP_CAP);
  }

  function applyHighlightsLocally(mergedArr, mergedStr) {
    origSet(HL_KEY, mergedStr);
    try { window.highlights = mergedArr; } catch (e) {}
    if (typeof window.loadHighlights === 'function') {
      const keep = new Set(mergedArr.map(h => h.id));
      document.querySelectorAll('mark[data-hl-id]').forEach(m => {
        if (!keep.has(m.getAttribute('data-hl-id'))) {
          const p = m.parentNode;
          while (m.firstChild) p.insertBefore(m.firstChild, m);
          p.removeChild(m);
        }
      });
      try { window.loadHighlights(); } catch (e) {}
      if (typeof window.updateNotesToggle === 'function') { try { window.updateNotesToggle(); } catch (e) {} }
    }
  }

  let lastReload = 0;
  function scheduleReload() {
    if (!/\/reports/i.test(location.pathname)) return;
    if (document.querySelector('input:focus, textarea:focus')) { setTimeout(scheduleReload, 5000); return; }
    const now = Date.now();
    if (now - lastReload < 4000) return;
    lastReload = now;
    location.reload();
  }

  function applyTheme(theme) {
    origSet(TH_KEY, theme);
    try { document.documentElement.classList.toggle('dark', theme === 'dark'); } catch (e) {}
  }

  let remoteUser = undefined;      // users/{uid} (theme)
  let remoteMain = undefined;      // users/{uid}/tl/{tid}
  let remoteReports = undefined;   // Map id -> entry
  let remoteTombs = new Set();
  let syncing = false, rerun = false, pushTimer = null;

  /* Cloud saving is off for this account (not on the beta list, or its access ended): the rules refuse its writes (permission-denied), and only that. Say so once, plainly,
     and stop pushing. Offline, timeouts and every other error keep the old behaviour. */
  const BETA_ENDED_TEXT = 'Saving to the Alto cloud is off for this account (it is not on the beta list, or its beta access has ended). Your changes are not being saved there. Your work stays here to read, and Save on the Home page keeps a copy.';
  let ended = false;
  function writeRefused(e) {
    if (!e || e.code !== 'permission-denied') return false;
    if (ended) return true;
    ended = true; clearTimeout(pushTimer);
    try {
      const st = document.createElement('style');
      st.textContent = '#alto-beta-ended{position:fixed;top:0;left:0;right:0;z-index:2147483000;padding:8px 14px;padding-top:calc(8px + env(safe-area-inset-top,0px));font:13px/1.4 system-ui,sans-serif;text-align:center;background:var(--surface,#fff);color:var(--text,#1a1a2e);border-bottom:1px solid var(--border,#c8c8d8);pointer-events:none}'
        + '@media (max-width:640px){#alto-beta-ended{font-size:13px;line-height:1.35;padding:calc(8px + env(safe-area-inset-top,0px)) 16px 8px}}'
        + 'html.alto-retro #alto-beta-ended{border-bottom-color:rgba(217,174,85,.32);border-radius:0;box-shadow:none}';
      document.head.appendChild(st);
      const b = document.createElement('div');
      b.id = 'alto-beta-ended'; b.setAttribute('role', 'status'); b.textContent = BETA_ENDED_TEXT;
      document.body.appendChild(b);
    } catch (_) {}
    return true;
  }

  function requestSync(trigger) {
    if (ended) return;
    clearTimeout(pushTimer);
    pushTimer = setTimeout(() => { syncNow(trigger).catch(e => { if (!writeRefused(e)) console.warn('[AltoCloud] sync failed', e); }); }, 250);
  }

  async function syncNow(trigger) {
    if (ended || _stale || !cloud.user || remoteUser === undefined) return;
    if (TID && (remoteMain === undefined || remoteReports === undefined)) return;
    if (syncing) { rerun = true; return; }
    syncing = true;
    try {
      const uid = cloud.user.uid;
      const userRef = doc(db, 'users', uid);

      /* ---- theme (account-wide) ---- */
      const localTheme = origGet(TH_KEY);
      const remoteTheme = remoteUser ? (remoteUser.theme || null) : null;
      let pushTheme = null;
      if (localTheme !== meta.lastTheme && localTheme != null) pushTheme = localTheme;
      else if (remoteTheme != null && remoteTheme !== localTheme) applyTheme(remoteTheme);
      const themeAfter = pushTheme || origGet(TH_KEY);
      if (pushTheme && pushTheme !== remoteTheme) {
        await setDoc(userRef, { theme: themeAfter, updatedAt: serverTimestamp() }, { merge: true });
      }
      meta.lastTheme = themeAfter;

      /* ---- homepage project order (account-wide; the newest choice wins) ----
         Kept locally as {v, t} (t = when it was chosen); the account document
         carries the same pair, so a choice made on one device reaches the
         rest, and an old choice never overwrites a newer one. */
      {
        let ls = null;
        try { ls = JSON.parse(origGet(SORT_KEY) || 'null'); } catch (e) {}
        const rs = remoteUser && remoteUser.homeSort
          ? { v: String(remoteUser.homeSort), t: Number(remoteUser.homeSortAt) || 0 } : null;
        if (ls && ls.v && (!rs || (Number(ls.t) || 0) > rs.t)) {
          await setDoc(userRef, { homeSort: ls.v, homeSortAt: Number(ls.t) || Date.now(),
                                  updatedAt: serverTimestamp() }, { merge: true });
        } else if (rs && (!ls || rs.t > (Number(ls.t) || 0))) {
          origSet(SORT_KEY, JSON.stringify(rs));
          try { window.dispatchEvent(new Event('alto-home-sort')); } catch (e) {}
        }
      }

      /* ---- the owner's own homepage order (account-wide; the newest arrangement wins) ----
         The same {v, t} pair, on the account document as homeOrder / homeOrderAt. */
      {
        let lo = null;
        try { lo = JSON.parse(origGet(ORDER_KEY) || 'null'); } catch (e) {}
        const ro = remoteUser && typeof remoteUser.homeOrder === 'string' && remoteUser.homeOrder
          ? { v: remoteUser.homeOrder, t: Number(remoteUser.homeOrderAt) || 0 } : null;
        if (lo && typeof lo.v === 'string' && lo.v.length <= 100000 && (!ro || (Number(lo.t) || 0) > ro.t)) {
          await setDoc(userRef, { homeOrder: lo.v, homeOrderAt: Number(lo.t) || Date.now(),
                                  updatedAt: serverTimestamp() }, { merge: true });
        } else if (ro && (!lo || ro.t > (Number(lo.t) || 0))) {
          origSet(ORDER_KEY, JSON.stringify(ro));
          try { window.dispatchEvent(new Event('alto-home-sort')); } catch (e) {}
        }
      }

      /* ---- homepage background (account-wide; the newest choice wins) ----
         The same {v, t} pair as the homepage sort: kept locally, carried by the
         account document, and the later t wins in both directions. v is a
         backgrounds.py id, or '' for the Alto wallpaper (a choice too). */
      {
        let ls = null;
        try { ls = JSON.parse(origGet(HBG_KEY) || 'null'); } catch (e) {}
        const rs = remoteUser && remoteUser.homeBgAt
          ? { v: String(remoteUser.homeBg || ''), t: Number(remoteUser.homeBgAt) || 0, ...(remoteUser.homeBgM === 'still' ? { m: 'still' } : {}) } : null;
        if (ls && typeof ls.v === 'string' && (!rs || (Number(ls.t) || 0) > rs.t)) {
          await setDoc(userRef, { homeBg: ls.v, homeBgAt: Number(ls.t) || Date.now(), homeBgM: ls.m === 'still' ? 'still' : '',
                                  updatedAt: serverTimestamp() }, { merge: true });
        } else if (rs && (!ls || rs.t > (Number(ls.t) || 0))) {
          origSet(HBG_KEY, JSON.stringify(rs));
          try { window.dispatchEvent(new Event('alto-bg')); } catch (e) {}
        }
      }

      if (TID) {
        const mainRef = doc(db, 'users', uid, 'tl', TID);

        /* ---- this timeline's background (the newest choice wins) ---- */
        if (BG_KEY) {
          let ls = null;
          try { ls = JSON.parse(origGet(BG_KEY) || 'null'); } catch (e) {}
          const rs = remoteMain && remoteMain.bgAt
            ? { v: String(remoteMain.bg || ''), t: Number(remoteMain.bgAt) || 0, ...(remoteMain.bgM === 'still' ? { m: 'still' } : {}) } : null;
          if (ls && typeof ls.v === 'string' && (!rs || (Number(ls.t) || 0) > rs.t)) {
            await setDoc(mainRef, { bg: ls.v, bgAt: Number(ls.t) || Date.now(), bgM: ls.m === 'still' ? 'still' : '',
                                    updatedAt: serverTimestamp() }, { merge: true });
          } else if (rs && (!ls || rs.t > (Number(ls.t) || 0))) {
            origSet(BG_KEY, JSON.stringify(rs));
            try { window.dispatchEvent(new Event('alto-bg')); } catch (e) {}
          }
        }

        /* ---- this timeline's top chip bar, open or shut (the newest choice wins; none = open) ---- */
        if (CH_KEY) {
          let ls = null;
          try { ls = JSON.parse(origGet(CH_KEY) || 'null'); } catch (e) {}
          let rs = remoteMain && remoteMain.chipsAt
            ? { v: String(remoteMain.chips || 'on'), t: Number(remoteMain.chipsAt) || 0 } : null;
          // Only the expected shape is stored or pushed: 'on' | 'off' and a time no later than a day ahead; anything else is dropped.
          const chOk = (o) => !!o && (o.v === 'on' || o.v === 'off') && isFinite(o.t) && o.t >= 0 && o.t < Date.now() + 864e5;
          if (ls && !chOk({ v: ls.v, t: Number(ls.t) || Date.now() })) ls = null;
          if (rs && !chOk(rs)) rs = null;
          if (ls && (!rs || (Number(ls.t) || 0) > rs.t)) {
            await setDoc(mainRef, { chips: ls.v, chipsAt: Number(ls.t) || Date.now(),
                                    updatedAt: serverTimestamp() }, { merge: true });
          } else if (rs && (!ls || rs.t > (Number(ls.t) || 0))) {
            origSet(CH_KEY, JSON.stringify(rs));
            try { window.dispatchEvent(new Event('alto-chips')); } catch (e) {}
          }
        }

        /* ---- this timeline's unit numbers (the newest choice wins; none = each format's own look) ---- */
        if (UN_KEY) {
          let ls = null;
          try { ls = JSON.parse(origGet(UN_KEY) || 'null'); } catch (e) {}
          let rs = remoteMain && remoteMain.unAt
            ? { v: remoteMain.un, t: Number(remoteMain.unAt) || 0 } : null;
          // Only the expected shape is stored or pushed: 'roman' | 'numbers' and a time no later than a day ahead.
          if (ls && !_unOk({ v: ls.v, t: Number(ls.t) })) ls = null;
          if (rs && !_unOk(rs)) rs = null;
          if (ls && (!rs || ls.t > rs.t)) {
            await setDoc(mainRef, { un: ls.v, unAt: Number(ls.t),
                                    updatedAt: serverTimestamp() }, { merge: true });
          } else if (rs && (!ls || rs.t > ls.t)) {
            origSet(UN_KEY, JSON.stringify(rs));
            try { window.dispatchEvent(new Event('alto-un')); } catch (e) {}
          }
        }

        /* ---- this timeline's style (the newest pick wins; none = Classic) ---- */
        if (SY_KEY) {
          let ls = null;
          { const v = origGet(SY_KEY); if (LOOK_STYLES.includes(v)) ls = { v, t: Number(origGet(SY_KEY + '-t')) || 1 }; }
          let rs = remoteMain && remoteMain.styleAt ? { v: String(remoteMain.style || ''), t: Number(remoteMain.styleAt) || 0 } : null;
          const syOk = (o) => !!o && LOOK_STYLES.includes(o.v) && isFinite(o.t) && o.t > 0 && o.t < Date.now() + 864e5;
          if (ls && !syOk(ls)) ls = null;
          if (rs && !syOk(rs)) rs = null;
          if (ls && (!rs || ls.t > rs.t)) {
            await setDoc(mainRef, { style: ls.v, styleAt: ls.t, updatedAt: serverTimestamp() }, { merge: true });
          } else if (rs && (!ls || rs.t > ls.t)) {
            const S = window._altoStyle || window._altoStyleC;
            if (S && S.set) { try { S.set(rs.v); } catch (e) {} }
            origSet(SY_KEY, rs.v); origSet(SY_KEY + '-t', String(rs.t));
          }
        }

        /* ---- highlights ---- */
        // A note still being typed (the "+" placeholder, flagged `pending`) stays
        // on this device until it is saved: other devices never see an empty note
        // appear and vanish.
        const localAll = parseArr(origGet(HL_KEY));
        const pendingLocal = localAll.filter(h => h && h.pending);
        const localArr = localAll.filter(h => !(h && h.pending));
        const localStr = JSON.stringify(localArr);
        const remoteArr = parseArr(remoteMain ? remoteMain.highlights : '[]');
        const removed = new Set(Array.isArray(remoteMain && remoteMain.hl_removed) ? remoteMain.hl_removed : []);
        const prevArr = parseArr(meta.lastHl);
        const nowKeys = new Set(localArr.map(hlKey));
        for (const h of prevArr) { const k = hlKey(h); if (!nowKeys.has(k)) removed.add(k); }
        const merged = mergeHl(localArr, remoteArr, removed);
        const mergedStr = JSON.stringify(merged);
        const tombs = [...removed].slice(-TOMB_CAP);

        if (mergedStr !== localStr) {
          const keep = merged.concat(pendingLocal);
          applyHighlightsLocally(keep, JSON.stringify(keep));
        } else if (!pendingLocal.length) origSet(HL_KEY, mergedStr);

        const remoteTombsStr = JSON.stringify(Array.isArray(remoteMain && remoteMain.hl_removed) ? remoteMain.hl_removed : []);
        const needMainPush = !remoteMain
          || mergedStr !== (remoteMain.highlights || '[]')
          || JSON.stringify(tombs) !== remoteTombsStr;
        if (needMainPush) {
          await setDoc(mainRef, { highlights: mergedStr, hl_removed: tombs,
                                  updatedAt: serverTimestamp() }, { merge: true });
        }
        meta.lastHl = mergedStr;

        /* ---- trash (deleted highlights/notes; Undo + the Deleted list) ---- */
        const localTr = parseArr(origGet(TR_KEY));
        const remoteTr = parseArr(remoteMain ? remoteMain.hl_trash : '[]');
        const remotePurged = Array.isArray(remoteMain && remoteMain.hl_trash_purged) ? remoteMain.hl_trash_purged : [];
        const purged = new Set(remotePurged);
        const nowTrKeys = new Set(localTr.map(hlKey));
        for (const h of parseArr(meta.lastTr)) { const k = hlKey(h); if (!nowTrKeys.has(k)) purged.add(k); }
        const mergedTr = mergeTrash(localTr, remoteTr, purged);
        const mergedTrStr = JSON.stringify(mergedTr);
        const purgedArr = [...purged].slice(-TOMB_CAP);
        if (mergedTrStr !== JSON.stringify(localTr)) {
          origSet(TR_KEY, mergedTrStr);
          try { window.dispatchEvent(new Event('alto-trash-sync')); } catch (e) {}
        }
        if (mergedTrStr !== (remoteMain && remoteMain.hl_trash || '[]')
            || JSON.stringify(purgedArr) !== JSON.stringify(remotePurged)) {
          await setDoc(mainRef, { hl_trash: mergedTrStr, hl_trash_purged: purgedArr,
                                  updatedAt: serverTimestamp() }, { merge: true });
        }
        meta.lastTr = mergedTrStr;

        /* ---- freewrite (one rich-text document; the later edit wins) ---- */
        {
          const lf = parseFw(origGet(FW_KEY));
          const rf = remoteMain && remoteMain.fw ? parseFw(JSON.stringify(remoteMain.fw)) : null;
          if (rf && rf.mod && (!lf || rf.mod > lf.mod)) {
            origSet(FW_KEY, JSON.stringify(rf));
            try { window.dispatchEvent(new Event('alto-fw-sync')); } catch (e) {}
          } else if (lf && lf.mod && (!rf || lf.mod > rf.mod)) {
            await setDoc(mainRef, { fw: { html: lf.html, mod: lf.mod }, updatedAt: serverTimestamp() },
                         { merge: true });
          }
        }

        /* ---- study progress (flash-card marks, quiz scores) ---- */
        {
          const ls = parseSt(origGet(ST_KEY));
          const rs = parseSt(remoteMain && typeof remoteMain.study === 'string' ? remoteMain.study : '');
          const ms = JSON.stringify(mergeStudy(ls, rs));
          const empty = !Object.keys(JSON.parse(ms).s).length;
          if (!empty && ms !== JSON.stringify(ls)) {
            origSet(ST_KEY, ms);
            try { window.dispatchEvent(new Event('alto-study-sync')); } catch (e) {}
          }
          if (!empty && ms !== (remoteMain && remoteMain.study || '')) {
            await setDoc(mainRef, { study: ms, updatedAt: serverTimestamp() }, { merge: true });
          }
        }

        /* ---- reports ---- */
        const localRp = parseArr(origGet(RP_KEY)).filter(e => e && e.id);
        const remoteRp = new Map(remoteReports);
        const tombsRp = new Set(remoteTombs);
        const prevIds = new Set(Array.isArray(meta.lastRpIds) ? meta.lastRpIds : []);
        const localIds = new Set(localRp.map(e => e.id));
        const newlyDeleted = [...prevIds].filter(id => !localIds.has(id) && !tombsRp.has(id));
        const mergedRp = mergeReports(localRp, remoteRp, new Set([...tombsRp, ...newlyDeleted]));
        const mergedRpStr = JSON.stringify(mergedRp);
        const localRpStr = JSON.stringify(localRp);
        if (mergedRpStr !== localRpStr) { origSet(RP_KEY, mergedRpStr); scheduleReload(); }

        const writes = [];
        for (const id of newlyDeleted)
          writes.push(setDoc(doc(db, 'users', uid, 'tl', TID, 'reports', id),
                             { deleted: true, ts: rpTs(id) }, { merge: true }));
        for (const e of mergedRp) {
          const have = remoteRp.get(e.id);
          if (!have || JSON.stringify(have) !== JSON.stringify(e))
            writes.push(setDoc(doc(db, 'users', uid, 'tl', TID, 'reports', e.id),
              { data: JSON.stringify(e), deleted: false, ts: rpTs(e.id) }));
        }
        if (writes.length) await Promise.all(writes);
        meta.lastRpIds = mergedRp.map(e => e.id);
      }
      saveMeta();
    } finally {
      syncing = false;
      if (rerun) { rerun = false; requestSync('rerun'); }
    }
  }

  // On the prototype, not the localStorage object: Safari ignores an override of
  // the method on the object itself, so local changes never triggered a sync there.
  Storage.prototype.setItem = function (k, v) {
    // A page whose account is not the one this browser's data now belongs to
    // (another tab signed someone in or out) must not write that data.
    if (this === localStorage && _blocked(k)) return;
    nativeSet.call(this, k, v);
    if (this === localStorage && SY_KEY && k === SY_KEY) { try { nativeSet.call(localStorage, SY_KEY + '-t', String(Date.now())); } catch (e) {} }
    if (this === localStorage && cloud.user && SY_KEY && k === SY_KEY) requestSync('local-change');
    if (this === localStorage && cloud.user && (k === HL_KEY || k === TR_KEY || k === FW_KEY || k === ST_KEY || k === RP_KEY || k === TH_KEY || k === SORT_KEY || k === ORDER_KEY || k === HBG_KEY || (BG_KEY && k === BG_KEY) || (CH_KEY && k === CH_KEY) || (UN_KEY && k === UN_KEY))) requestSync('local-change');
  };

  window.addEventListener('storage', ev => {
    if (!ev || ev.storageArea !== localStorage) return;
    if (HL_KEY && ev.key === HL_KEY && ev.newValue != null) {
      applyHighlightsLocally(parseArr(ev.newValue), ev.newValue);
    } else if (RP_KEY && ev.key === RP_KEY) {
      scheduleReload();
    } else if (ev.key === TH_KEY && ev.newValue != null) {
      try { document.documentElement.classList.toggle('dark', ev.newValue === 'dark'); } catch (e) {}
    }
  });

  /* ── private pages ─────────────────────────────────────────────────────────
     users/{uid}/pages/{tid} = { html, tid, title, updatedAt }. Covered by the
     SAME rule as everything else under users/{uid}, so no rules change was
     needed: a reader who is not the owner is refused by Firestore itself.
     Firestore caps a document at 1 MiB; stop short of it with a message the
     author can act on. ─────────────────────────────────────────────────────── */
  const MAX_PAGE_BYTES = 1000000;   // Firestore's document limit is 1 MiB; see private_shell.py

  /* A page is stored gzipped, as Bytes in `z` with `enc: 'gzip'` — about a
     quarter of its html — and the cap applies to those stored bytes. Everything
     outside this file still sees html: _packPage/_unpackPage are the only two
     places the stored form exists. A document written before this (a plain
     `html` string) still reads, and the next upload replaces it. A browser
     with no CompressionStream (Safari before 16.4) still uploads plain html,
     up to the same cap. See private_shell.py. */
  const PAGE_ENC = 'gzip';

  async function _pipe(bytes, Stream) {
    const out = new Blob([bytes]).stream().pipeThrough(new Stream(PAGE_ENC));
    return new Uint8Array(await new Response(out).arrayBuffer());
  }

  // → { fields, bytes }: the fields to write in place of `html`, and what they
  // cost against MAX_PAGE_BYTES.
  async function _packPage(html) {
    const raw = new TextEncoder().encode(html || '');
    if (typeof CompressionStream !== 'function')
      return { fields: { html: html || '' }, bytes: raw.length, raw: raw.length };
    const z = await _pipe(raw, CompressionStream);
    return { fields: { z: Bytes.fromUint8Array(z), enc: PAGE_ENC },
             bytes: z.length, raw: raw.length };
  }

  async function _unpackPage(data) {
    const v = data || {};
    if (!v.z) return v.html || null;
    if (v.enc !== PAGE_ENC) throw new Error('page stored as unknown encoding ' + v.enc);
    if (typeof DecompressionStream !== 'function')
      throw new Error('this browser is too old to open this page; please update it');
    const z = typeof v.z.toUint8Array === 'function' ? v.z.toUint8Array() : v.z;
    return new TextDecoder().decode(await _pipe(z, DecompressionStream));
  }

  function _tooLarge(p) {
    return new Error(Math.round(p.bytes / 1024) + ' KB' +
                     (p.fields.z ? ' compressed (' + Math.round(p.raw / 1024) + ' KB of html)' : '') +
                     ' exceeds the ' + Math.round(MAX_PAGE_BYTES / 1024) + ' KB limit');
  }

  /* ── listing records ──────────────────────────────────────────────────────
     Firestore always returns whole documents, so listing users/{uid}/pages
     downloaded every private timeline in full (600 KB apiece) just to print
     their titles — the homepage cost more than opening a timeline. The list
     reads users/{uid}/pagemeta instead: one small document per page, holding
     what a chip and the homepage search need and nothing else. ─────────── */
  const META_V = 1;
  const SEARCH_CAP = 600, DESC_CAP = 280;

  const _unq = s => String(s || '').replace(/\\'/g, "'").replace(/\\\\/g, '\\');
  const _unent = s => String(s || '').replace(/&quot;/g, '"').replace(/&#x27;/g, "'")
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');

  // The format a built page is, from the line each format's own script starts
  // with (fmt_of in meta.py). A System is checked first: an outline with more.
  function _fmtOf(h) {
    return /^window\._ALTO_SOLAR=/m.test(h) ? 'system' : /^window\._ALTO_BUILDING=/m.test(h) ? 'building'
      : /^window\._ALTO_WORLD=/m.test(h) ? 'world'
      : /^window\._altoPalace=function/m.test(h) ? 'palace' : /^window\._ALTO_OUTLINE=/m.test(h) ? 'outline'
      : /^window\._ALTO_LANES=/m.test(h) ? 'lanes' : 'timeline';
  }

  // The study plan's summary for the homepage card (plan_of in meta.py): the day and the node of each item, in order, and the exam date.
  // Nothing else: no reason text, no minutes, no signals. null when the page has no plan.
  function _planOf(h) {
    const m = /<script id="alto-sp-data">window\._ALTO_SP=(\{[\s\S]*?\});<\/script>/.exec(h);
    if (!m) return null;
    let p;
    try { p = JSON.parse(m[1].replace(/<\\!--/g, '<!--')); } catch (e) { return null; }
    const days = [], nodes = [], isDay = d => typeof d === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(d);
    for (const it of ((p && Array.isArray(p.items)) ? p.items : [])) {
      if (days.length >= 120) break;
      if (it && isDay(it.day) && typeof it.node === 'string' && it.node.length > 0 && it.node.length <= 80) {
        days.push(it.day); nodes.push(it.node);
      }
    }
    return days.length ? { days, nodes, exam: isDay(p.exam) ? p.exam : '' } : null;
  }

  // Added to a merge-write of _metaOf: a page with no plan (or a cleared one) removes the field the last publish left.
  const _planGone = html => (_planOf(String(html || '')) ? {} : { plan: deleteField() });

  function _metaOf(html) {
    const h = String(html || '');
    const lm = /<meta name="alto-label" content="([^"]*)"/i.exec(h);
    const project = lm ? _unent(lm[1]).trim() : '';
    const tm = /<title>([^<]*)<\/title>/i.exec(h);
    const heading = tm ? _unent(tm[1]).replace(/\s*\u2014\s*Alto(\s+Timeline)?\s*$/, '').trim() : '';
    const units = [];
    const ps = h.indexOf('const PHASE_META = [');
    if (ps >= 0) {
      const pe = h.indexOf('\n];', ps);
      const block = h.slice(ps, pe < 0 ? ps + 20000 : pe);
      const re = /colorRaw:'(#[0-9a-fA-F]{3,8})'/g;
      let m;
      while ((m = re.exec(block))) units.push(m[1]);
    }
    const search = [];
    const ns = h.indexOf('const NODES_SRC=[');
    if (ns >= 0) {
      const ne = h.indexOf('\n];', ns);
      const block = h.slice(ns, ne < 0 ? ns + 400000 : ne);
      const re = /\{id:'((?:[^'\\]|\\.)*)'[\s\S]*?title:'((?:[^'\\]|\\.)*)'\s*,\s*desc:'((?:[^'\\]|\\.)*)'/g;
      let m;
      while ((m = re.exec(block)) && search.length < SEARCH_CAP)
        search.push({ id: _unq(m[1]), t: _unq(m[2]), d: _unq(m[3]).slice(0, DESC_CAP) });
    }
    const plan = _planOf(h);
    return Object.assign({ title: project || heading, heading, project, tid: _identityOf(h),
                           units, search, fmt: _fmtOf(h), v: META_V }, plan ? { plan } : {});
  }

  async function _getPageMeta(key) {
    const u = auth.currentUser;
    if (!u || !key) return null;
    const snap = await getDoc(doc(db, 'users', u.uid, 'pagemeta', key));
    if (!snap.exists()) return null;
    const v = snap.data() || {};
    return Object.assign({}, v, { updatedAt: (v.updatedAt && v.updatedAt.seconds) || 0 });
  }

  async function _markViewed(key) {
    const u = auth.currentUser;
    if (!u || !key) return false;
    try {
      await setDoc(doc(db, 'users', u.uid, 'pagemeta', key),
                   { viewedAt: serverTimestamp() }, { merge: true });
      return true;
    } catch (e) { return false; }
  }

  async function _ensureMeta(key, html) {
    const u = auth.currentUser;
    if (!u || !key || !html) return false;
    const ref = doc(db, 'users', u.uid, 'pagemeta', key);
    const snap = await getDoc(ref);
    if (snap.exists() && ((snap.data() || {}).v || 0) >= META_V) return false;
    const page = await getDoc(doc(db, 'users', u.uid, 'pages', key));
    const pv = page.exists() ? (page.data() || {}) : {};
    await setDoc(ref, Object.assign(_metaOf(html), _planGone(html),
                 { shareKey: pv.shareKey || '', updatedAt: pv.updatedAt || serverTimestamp() }),
                 { merge: true });
    return true;
  }

  // One pass per account, recorded on users/{uid}: build the listing record
  // for every page uploaded before records existed. This is the one time the
  // whole pages collection is read.
  async function _migrateMeta(uid) {
    const snap = await getDocs(collection(db, 'users', uid, 'pages'));
    const writes = [];
    for (const d of snap.docs) {
      const v = d.data() || {};
      const m = _metaOf(await _unpackPage(v).catch(() => '') || '');
      if (!m.title) m.title = v.title || '';
      if (!m.tid) m.tid = v.tid || '';
      writes.push(setDoc(doc(db, 'users', uid, 'pagemeta', d.id),
        Object.assign(m, { shareKey: v.shareKey || '', updatedAt: v.updatedAt || serverTimestamp() })));
    }
    await Promise.all(writes);
    await setDoc(doc(db, 'users', uid), { pagemetaV: META_V }, { merge: true });
  }

  async function _getPage(key) {
    const u = auth.currentUser;
    if (!u || !key) return null;
    const snap = await getDoc(doc(db, 'users', u.uid, 'pages', key));
    return snap.exists() ? _unpackPage(snap.data()) : null;
  }

  async function _putPage(key, html, title) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    if (!key) throw new Error('no page key');
    const packed = await _packPage(html);
    if (packed.bytes > MAX_PAGE_BYTES) throw _tooLarge(packed);
    // The title IS stored, deliberately, and only here. The opaque key keeps
    // the public URL from announcing its subject; this document is inside
    // users/{uid}, which the rules make readable to nobody but the owner. A
    // list you cannot read the names in is not a list you can use.
    await setDoc(doc(db, 'users', u.uid, 'pages', key),
                 Object.assign({ title: title || '', tid: _identityOf(html),
                                 updatedAt: serverTimestamp() }, packed.fields));
    // merge: shareKey belongs to the share flow, not to an upload.
    await setDoc(doc(db, 'users', u.uid, 'pagemeta', key),
                 Object.assign(_metaOf(html), _planGone(html), { updatedAt: serverTimestamp() },
                               title ? { title } : {}),
                 { merge: true });
    return true;
  }

  /* ── starting a timeline here ─────────────────────────────────────────── */
  // The starter page names its title in page text, JS strings and JSON; with
  // these few characters swapped for look-alikes one replacement is right in
  // all of them (alto/build/starter.py).
  function _cleanTitle(s) {
    return String(s || '').replace(/[\u0000-\u001f\u2028\u2029]/g, ' ')
      .replace(/(^|[\s(\[{\u2014\u2013-])"/g, '$1\u201c').replace(/"/g, '\u201d')
      .replace(/(^|[\s(\[{\u2014\u2013-])'/g, '$1\u2018').replace(/['`]/g, '\u2019').replace(/&/g, ' and ')
      .replace(/[<>\\]/g, '').replace(/\$\{/g, '$ {').replace(/\s+/g, ' ').trim().slice(0, 120);
  }
  function _slug(s, pre) {
    let x = String(s || '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
      .replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
    if (x && !/^[a-z]/.test(x)) x = pre + x;
    return x.slice(0, 40).replace(/-+$/, '') || pre + 'new';
  }
  const _ALPHA = 'abcdefghijkmnpqrstuvwxyz23456789';
  function _pageKey() {
    const r = new Uint8Array(22); crypto.getRandomValues(r);
    return Array.from(r, b => _ALPHA[b % 32]).join('');
  }
  function _attr(s) { return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  async function _freeId(uid, coll, base) {
    for (let i = 1; i < 200; i++) {
      const id = i === 1 ? base : (base.slice(0, 44) + '-' + i);
      if (!(await getDoc(doc(db, 'users', uid, coll, id))).exists()) return id;
    }
    throw new Error('no free id');
  }
  async function _createTimeline(o) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    const kind = (o.kind === 'timeline' || o.kind === 'lanes' || o.kind === 'solar') ? o.kind : 'outline';
    const title = _cleanTitle(o.title) || 'Untitled';
    const pname = String(o.project || '').replace(/\s+/g, ' ').trim().slice(0, 120) || title;
    const [hr, jr] = await Promise.all([fetch('/new/' + kind + '.html', { cache: 'no-cache' }),
                                        fetch('/new/' + kind + '.json', { cache: 'no-cache' })]);
    if (!hr.ok || !jr.ok) throw new Error('This site has no starter yet — it comes with the next update.');
    const starter = await hr.text(), dr = await jr.json();
    const now = new Date().toISOString();
    // the project: one of the account's by name, else a new one
    let pid = null;
    (await getDocs(collection(db, 'users', u.uid, 'alto_projects'))).forEach(d => {
      let v = null; try { v = JSON.parse((d.data() || {}).data || 'null'); } catch (e) {}
      if (!pid && v && String(v.name || '').trim().toLowerCase() === pname.toLowerCase()) pid = d.id;
    });
    if (!pid) {
      pid = await _freeId(u.uid, 'alto_projects', _slug(pname, 'p-'));
      await setDoc(doc(db, 'users', u.uid, 'alto_projects', pid), {
        data: JSON.stringify({ project_id: pid, name: pname, purpose: '', kind: 'studying', created: now }),
        created: now });
    }
    const tid = await _freeId(u.uid, 'alto_timelines', _slug(title, 't-'));
    const key = _pageKey();
    const html = starter.split('subject=Zqtitleqz').join('subject=' + encodeURIComponent(title))
      .split('Zqtitleqz').join(title).split('zqtidqz').join(tid).split('Zqlabelqz').join(_attr(pname));
    const brief = Object.assign({}, dr.brief, { title: title, timeline_id: tid });
    // The owner writes it all in the page: their own words are the material.
    const tdoc = { timeline_id: tid, project_id: pid, brief: brief,
                   consent: { granted: true, at: now, manual: true,
                              sources: [{ name: 'Written by the owner in the page', kind: 'own-writing' }] },
                   status: 'published', visibility: 'private-web', private_key: key,
                   created: now, started: 'homepage' };
    await Promise.all((dr.nodes || []).map((n, i) => setDoc(
      doc(db, 'users', u.uid, 'alto_timelines', tid, 'nodes', n.id),
      { data: JSON.stringify(Object.assign({}, n, { _seq: i + 1 })), _seq: i + 1 })));
    await setDoc(doc(db, 'users', u.uid, 'alto_timelines', tid, 'meta', 'connections'), { data: '[]' });
    await setDoc(doc(db, 'users', u.uid, 'alto_timelines', tid), { data: JSON.stringify(tdoc), created: now });
    await _putPage(key, html, pname);
    await setDoc(doc(db, 'users', u.uid, 'pagemeta', key), { added: Math.floor(Date.now() / 1000) }, { merge: true });
    return { key: key, tid: tid, pid: pid, url: '/pv/' + key + '/' };
  }

  /* ── moving a timeline to another project, and Recently deleted ─────────
     A project is a name the homepage groups by: the page's alto-label, its
     listing record's `project`, and — where the connector keeps drafts in the
     account — the draft's project_id. A move rewrites all three, so the next
     build from the draft keeps it where it was put.

     Deleting puts a timeline in Recently deleted (pagemeta.binned, epoch
     seconds) and stops its share link. For BIN_DAYS it can be restored; after
     that the homepage removes it for good (_purgeExpired) — page, listing
     record, draft, notes and edits. Nothing is ever removed at once. */
  const BIN_DAYS = 30;
  function _uidOrThrow() { const u = auth.currentUser; if (!u) throw new Error('not signed in'); return u.uid; }
  async function _projectId(uid, pname) {
    let pid = null;
    (await getDocs(collection(db, 'users', uid, 'alto_projects'))).forEach(d => {
      let v = null; try { v = JSON.parse((d.data() || {}).data || 'null'); } catch (e) {}
      if (!pid && v && String(v.name || '').trim().toLowerCase() === pname.toLowerCase()) pid = d.id;
    });
    if (pid) return pid;
    const now = new Date().toISOString();
    pid = await _freeId(uid, 'alto_projects', _slug(pname, 'p-'));
    await setDoc(doc(db, 'users', uid, 'alto_projects', pid), {
      data: JSON.stringify({ project_id: pid, name: pname, purpose: '', kind: 'studying', created: now }),
      created: now });
    return pid;
  }
  function _cleanProject(s) { return String(s || '').replace(/[\u0000-\u001f\u2028\u2029]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 120); }
  async function _moveTimeline(key, tid, project) {
    const uid = _uidOrThrow();
    const pname = _cleanProject(project);
    if (!pname) throw new Error('no project name');
    // the draft, when the connector keeps it in the account
    if (tid && /^[a-z0-9][a-z0-9-]{0,63}$/.test(tid)) {
      const tref = doc(db, 'users', uid, 'alto_timelines', tid);
      const ts = await getDoc(tref);
      if (ts.exists()) {
        let t = null; try { t = JSON.parse((ts.data() || {}).data || 'null'); } catch (e) {}
        if (t) {
          t.project_id = await _projectId(uid, pname);
          await setDoc(tref, { data: JSON.stringify(t) }, { merge: true });
        }
      }
    }
    // the page names its project in one meta tag; rewriting it keeps the
    // listing record (read back from the page) in step
    const pref = doc(db, 'users', uid, 'pages', key);
    const ps = await getDoc(pref);
    if (ps.exists()) {
      const html = await _unpackPage(ps.data());
      const share = (ps.data() || {}).shareKey || '';
      if (html) {
        const out = html.replace(/(<meta name="alto-label" content=")[^"]*(")/i, '$1' + _attr(pname) + '$2');
        await _putPage(key, out, pname);
        // _putPage writes the page afresh; its share link is the share flow's
        if (share) await setDoc(pref, { shareKey: share }, { merge: true });
      }
    }
    await setDoc(doc(db, 'users', uid, 'pagemeta', key), { project: pname, title: pname }, { merge: true });
    return { project: pname };
  }
  /* ── renaming ─────────────────────────────────────────────────────────────
     A timeline's name is the page's <title>, its title bar and drawer, and —
     where the connector keeps drafts in the account — the draft's brief title,
     so the next build from the draft keeps the new name. A project's name is
     the project record's name and, on each of its timelines, the page's
     alto-label (the same rewrite a move makes). Nothing else is touched, and a
     share link's copy keeps the name it was shared under until it is updated. */
  function _retitle(html, name) {
    const esc = _attr(name);
    let out = String(html);
    out = out.replace(/(<title>)([^<]*?)(\s*—\s*Alto(?:\s+Timeline)?\s*)(<\/title>)/i,
                      (m, a, b, c, d) => a + esc + c + d);
    out = out.replace(/(<span id="title-text">)([^<]*)(<\/span>)/, (m, a, b, c) => a + esc + c);
    out = out.replace(/(<span id="nav-drawer-title">)([^<]*)(<\/span>)/, (m, a, b, c) => a + esc + c);
    return out;
  }
  async function _renameTimeline(key, tid, title) {
    const uid = _uidOrThrow();
    const name = _cleanTitle(title);
    if (!name) throw new Error('no name');
    if (tid && /^[a-z0-9][a-z0-9-]{0,63}$/.test(tid)) {
      const tref = doc(db, 'users', uid, 'alto_timelines', tid);
      const ts = await getDoc(tref);
      if (ts.exists()) {
        let t = null; try { t = JSON.parse((ts.data() || {}).data || 'null'); } catch (e) {}
        if (t && t.brief) {
          t.brief.title = name;
          await setDoc(tref, { data: JSON.stringify(t) }, { merge: true });
        }
      }
    }
    const pref = doc(db, 'users', uid, 'pages', key);
    const ps = await getDoc(pref);
    let wrote = false;
    if (ps.exists()) {
      const html = await _unpackPage(ps.data());
      const share = (ps.data() || {}).shareKey || '';
      if (html) {
        const out = _retitle(html, name);
        await _putPage(key, out, _metaOf(out).project || '');
        if (share) await setDoc(pref, { shareKey: share }, { merge: true });
        wrote = true;
      }
    }
    if (!wrote) await setDoc(doc(db, 'users', uid, 'pagemeta', key), { heading: name }, { merge: true });
    return { title: name };
  }
  async function _renameProject(from, to) {
    const uid = _uidOrThrow();
    const oldName = _cleanProject(from), pname = _cleanProject(to);
    if (!pname) throw new Error('no name');
    const lc = (x) => String(x).toLowerCase();
    const mine = [];
    let clash = false;
    (await getDocs(collection(db, 'users', uid, 'pagemeta'))).forEach((d) => {
      const v = d.data() || {};
      const p = _cleanProject(v.project || v.title || v.heading || '');
      if (lc(p) === lc(oldName)) mine.push({ key: d.id, tid: v.tid || '' });
      else if (lc(p) === lc(pname)) clash = true;
    });
    if (clash) throw new Error('There is already a project called “' + pname + '”.');
    if (!mine.length) throw new Error('That project has nothing to rename.');
    // the project records first, so each move below finds the renamed one
    const recs = [];
    (await getDocs(collection(db, 'users', uid, 'alto_projects'))).forEach((d) => {
      let v = null; try { v = JSON.parse((d.data() || {}).data || 'null'); } catch (e) {}
      if (v && lc(_cleanProject(v.name)) === lc(oldName)) {
        v.name = pname;
        recs.push(setDoc(d.ref, { data: JSON.stringify(v) }, { merge: true }));
      }
    });
    await Promise.all(recs);
    for (const t of mine) await _moveTimeline(t.key, t.tid, pname);
    return { project: pname, moved: mine.length };
  }
  async function _binTimeline(key) {
    const uid = _uidOrThrow();
    // the share link stops first: a deleted timeline is read by nobody else
    try { await _shareRevoke(key); } catch (e) {}
    await setDoc(doc(db, 'users', uid, 'pagemeta', key), { binned: Math.floor(Date.now() / 1000) }, { merge: true });
    return { binned: true, days: BIN_DAYS };
  }
  async function _restoreTimeline(key) {
    const uid = _uidOrThrow();
    await setDoc(doc(db, 'users', uid, 'pagemeta', key), { binned: 0 }, { merge: true });
    return { restored: true };
  }
  async function _deleteAll(ref) {
    await Promise.all((await getDocs(ref)).docs.map(d => deleteDoc(d.ref)));
  }
  async function _purgeOne(uid, key, tid) {
    if (tid && /^[a-z0-9][a-z0-9-]{0,63}$/.test(tid)) {
      await _deleteAll(collection(db, 'users', uid, 'alto_timelines', tid, 'nodes'));
      await deleteDoc(doc(db, 'users', uid, 'alto_timelines', tid, 'meta', 'connections'));
      await deleteDoc(doc(db, 'users', uid, 'alto_timelines', tid));
      await _deleteAll(collection(db, 'users', uid, 'tl', tid, 'reports'));
      await deleteDoc(doc(db, 'users', uid, 'tl', tid));
      await deleteDoc(doc(db, 'users', uid, 'edits', tid));
    }
    await deleteDoc(doc(db, 'users', uid, 'alto_snapshots', key));
    await deleteDoc(doc(db, 'users', uid, 'pages', key));
    // the listing record goes last: while it is there the homepage still
    // knows to finish the job
    await deleteDoc(doc(db, 'users', uid, 'pagemeta', key));
  }
  // Only what has been in Recently deleted longer than BIN_DAYS, each checked
  // again against the account just before it goes.
  async function _purgeExpired() {
    const uid = _uidOrThrow();
    const cut = Math.floor(Date.now() / 1000) - BIN_DAYS * 86400;
    const snap = await getDocs(collection(db, 'users', uid, 'pagemeta'));
    let n = 0;
    for (const d of snap.docs) {
      const v = d.data() || {};
      const b = Number(v.binned) || 0;
      if (!b || b > cut) continue;
      const again = await getDoc(d.ref);
      const bb = again.exists() ? Number((again.data() || {}).binned) || 0 : 0;
      if (!bb || bb > cut) continue;
      await _purgeOne(uid, d.id, v.tid || '');
      n++;
    }
    return n;
  }

  async function _ensureTitle(key, title, tid) {
    const u = auth.currentUser;
    if (!u || !key) return false;
    const ref = doc(db, 'users', u.uid, 'pages', key);
    const snap = await getDoc(ref);
    if (!snap.exists()) return false;
    const have = snap.data() || {};
    const add = {};
    // Never overwrite what is already there — this heals old documents, it
    // does not get an opinion about current ones.
    if (title && !have.title) add.title = title;
    // The timeline id, which the homepage needs to point the chip's reports
    // button and notes lookup at the right course. Recovered from the page
    // because the listing never downloads it.
    if (tid && !have.tid) add.tid = tid;
    if (!Object.keys(add).length) return false;
    await setDoc(ref, add, { merge: true });
    return true;
  }

  async function _listPages() {
    const u = auth.currentUser;
    if (!u) return [];
    const acct = await getDoc(doc(db, 'users', u.uid));
    if (((acct.exists() && acct.data()) || {}).pagemetaV !== META_V) await _migrateMeta(u.uid);
    const snap = await getDocs(collection(db, 'users', u.uid, 'pagemeta'));
    const out = [];
    snap.forEach(d => {
      const v = d.data() || {};
      out.push({ key: d.id, title: v.title || '', heading: v.heading || '',
                 project: v.project || '', tid: v.tid || '',
                 units: Array.isArray(v.units) ? v.units : [],
                 fmt: v.fmt || '',
                 plan: (v.plan && Array.isArray(v.plan.days) && v.plan.days.length)
                   ? { days: v.plan.days, nodes: Array.isArray(v.plan.nodes) ? v.plan.nodes : [], exam: v.plan.exam || '' } : null,
                 search: Array.isArray(v.search) ? v.search : [],
                 shareKey: v.shareKey || '',
                 added: Number(v.added) || 0,
                 binned: Number(v.binned) || 0,
                 viewedAt: (v.viewedAt && v.viewedAt.seconds) || 0,
                 updatedAt: (v.updatedAt && v.updatedAt.seconds) || 0 });
    });
    out.sort((a, b) => (b.updatedAt - a.updatedAt) ||
                       String(a.title).localeCompare(String(b.title)));
    return out;
  }

  /* ── shares: a copy anyone with the link can read ────────────────────────
     shares/{key} is the one world-readable collection in Alto. `get` is
     allowed and `list` is not, so the 22-character key is the whole of the
     access control — see firestore.rules. ─────────────────────────────────── */

  // Every place a page records WHICH timeline it is. MUST stay identical to
  // ID_PATTERNS in alto/build/blocks.py — tests/test_share_links.py asserts it,
  // because two copies of this list quietly disagreeing would hand a share
  // some of the master's storage and look completely normal while doing it.
  const ID_PATTERNS = [
    ["course_id_lit", "courseId:'{tid}'"],
    ["course_id_var", "var COURSE_ID = '{tid}';"],
    ["doc_save_key", "alto-doc-{tid}"],
    ["hl_key", "alto-hl-{tid}"],
    ["rp_key", "alto-rp-{tid}"]
  ];

  // A srcdoc iframe inherits this origin, so a share that kept the master's id
  // would write to the master's localStorage keys and, for a signed-in reader,
  // the master's users/{uid}/tl/{tid} document. Re-stamp it first, always.
  // unit numbers (unit_numbers.py): the one shape kept or sent, and the owner's choice written into a share's copy
  function _unOk(o) { return !!o && (o.v === 'roman' || o.v === 'numbers') && typeof o.t === 'number' && isFinite(o.t) && o.t >= 0 && o.t < Date.now() + 864e5; }
  const UN_OWNER = /<script id="alto-un-owner">[\s\S]*?<\/script>/;
  function _unStamp(html, pick) {
    const js = 'window._ALTO_UN_OWNER=' + (pick && _unOk(pick) ? JSON.stringify({ v: pick.v, t: Math.floor(pick.t) }) : 'null') + ';';
    return html.replace(UN_OWNER, () => '<script id="alto-un-owner">' + js + '</script>');
  }
  // The owner's look for a page (Luke 2026-12-05): its style and its background are a share's STARTING look. Only these
  // two values leave, each checked against a closed shape; a background from the owner's own imported pictures ('u:...')
  // never does. The stamp writes only the share's own keys, in the frame's own storage, and steps aside once the viewer
  // picks for themselves (their pick no longer equals the last stamp, -look0). Mirrors alto/build/share_look.py.
  const LOOK_STYLES = ['classic', 'retro', 'holo', 'amber'];
  const LOOK_BG = /^(?:|[a-z0-9-]{1,40}|c:[0-9a-f]{6})$/;
  const LOOK_BLOCK = /<script id="alto-look-owner">[\s\S]*?<\/script>/g;
  function _lookOf(style, bg) {
    return { s: LOOK_STYLES.includes(style) ? style : '',
             b: (bg && typeof bg.v === 'string' && LOOK_BG.test(bg.v)) ? bg.v : null };
  }
  function _lookStamp(html, shareKey, style, bg) {
    if (!/^[a-km-np-z2-9]{22}$/.test(String(shareKey || ''))) throw new Error('bad share key');
    const o = _lookOf(style, bg), k = 'alto-hl-s-' + shareKey;
    const js = '(function(o,k){try{var L=localStorage,p={};try{p=JSON.parse(L.getItem(k+"-look0")||"{}")||{};}catch(e){}' +
      'var s=L.getItem(k+"-style");if(o.s&&(s===null||s===p.s))L.setItem(k+"-style",o.s);' +
      'var b=null;try{b=JSON.parse(L.getItem(k+"-bg")||"null");}catch(e){}' +
      'if(o.b!==null&&(!b||b.v===p.b))L.setItem(k+"-bg",JSON.stringify({v:o.b,t:0}));' +
      'L.setItem(k+"-look0",JSON.stringify(o));}catch(e){}})(' + JSON.stringify(o) + ',' + JSON.stringify(k) + ');';
    html = html.replace(LOOK_BLOCK, '');
    const tag = '<script id="alto-look-owner">' + js + '</script>';
    const i = html.indexOf('<head>');
    return i >= 0 ? html.slice(0, i + 6) + tag + html.slice(i + 6) : tag + html;
  }
  function _identityOf(html) {
    const m = /var COURSE_ID = '([^']*)';/.exec(html || '');
    return m ? m[1] : '';
  }

  const LOCAL_BLOCK = /<script id="alto-local-src">[\s\S]*?<\/script>/g;
  const LOCAL_EMPTY = '<script id="alto-local-src">window._ALTO_LOCAL={};</script>';
  function _reidentify(html, shareKey) {
    const m = /var COURSE_ID = '([^']*)';/.exec(html || '');
    if (!m) throw new Error('not an Alto page');
    const oldId = m[1], newId = 's-' + shareKey;
    // The owner's own file paths (reidentify.LOCAL_BLOCK) never leave with a
    // share: other people's computers do not have those files.
    html = html.replace(LOCAL_BLOCK, LOCAL_EMPTY);
    if (oldId === newId) return html;
    let out = html;
    for (const [, tmpl] of ID_PATTERNS)
      out = out.split(tmpl.replace('{tid}', oldId))
               .join(tmpl.replace('{tid}', newId));
    // A partial rewrite is worse than none: it shares SOME storage with the
    // master and gives no sign of it.
    for (const [name, tmpl] of ID_PATTERNS)
      if (out.includes(tmpl.replace('{tid}', oldId)))
        throw new Error('share still carries the original identity: ' + name);
    return out;
  }

  async function _getShare(key) {
    if (!key) return null;
    const snap = await getDoc(doc(db, 'shares', key));
    if (!snap.exists()) return null;
    // The share shell reads d.html; hand it html whichever way it is stored.
    const d = Object.assign({}, snap.data());
    if (d.z) { d.html = await _unpackPage(d); delete d.z; delete d.enc; }
    return d;
  }

  // mustExist: an UPDATE of a live link, never a (re)creation. batch.update fails on the server when shares/{key} is gone,
  // so a "Stop sharing" that lands between our check and this write still wins, and no stale record can bring a link back.
  async function _putShare(key, data, mustExist) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    if (!key) throw new Error('no share key');
    // A timeline share carries a page, packed like a private page; a project
    // share carries only its items.
    let body = Object.assign({}, data);
    if (body.html) {
      const packed = await _packPage(body.html);
      if (packed.bytes > MAX_PAGE_BYTES) throw _tooLarge(packed);
      delete body.html;
      body = Object.assign(body, packed.fields);
    }
    // The public document carries content only. Who may change or revoke it
    // is shares/{key}/private/owner, written once, in the same batch as the
    // first write that needs it, and always as this account.
    body.title = String(body.title || '').slice(0, 300);
    const batch = writeBatch(db);
    if (!(await _ownsShare(key, u.uid))) batch.set(_ownerRef(key), { owner: u.uid });
    if (mustExist) {
      // update merges, so every content field this write does not carry is removed (a plain copy becoming packed, or
      // a legacy owner field): the result is exactly what set() would leave.
      for (const f of ['html', 'z', 'enc', 'owner']) if (!(f in body)) body[f] = deleteField();
      batch.update(doc(db, 'shares', key), Object.assign(body, { updatedAt: serverTimestamp() }));
    } else {
      batch.set(doc(db, 'shares', key), Object.assign(body, { updatedAt: serverTimestamp() }));
    }
    await batch.commit();
    return true;
  }

  async function _revokeShare(key) {
    const u = auth.currentUser;
    if (!u || !key) return false;
    const batch = writeBatch(db);
    if (!(await _ownsShare(key, u.uid))) batch.set(_ownerRef(key), { owner: u.uid });
    batch.delete(doc(db, 'shares', key));
    await batch.commit();
    return true;
  }

  const _ownerRef = (key) => doc(db, 'shares', key, 'private', 'owner');

  // Only its owner may read an owner record, so a refusal and a missing
  // record both read as "not ours yet".
  async function _ownsShare(key, uid) {
    try {
      const s = await getDoc(_ownerRef(key));
      return s.exists() && (s.data() || {}).owner === uid;
    } catch (e) { return false; }
  }

  // Shares made before owner records named their owner in the public
  // document. Move that into the owner record (same key, same content, so
  // every link already handed out keeps working), once per account here.
  async function _migrateShares(uid) {
    const flag = 'alto-shares-owner-v1-' + uid;
    try { if (origGet(flag)) return; } catch (e) {}
    const keys = new Set();
    (await getDocs(collection(db, 'users', uid, 'pagemeta'))).forEach(d => {
      const k = (d.data() || {}).shareKey;
      if (k) keys.add(k);
    });
    let left = 0;
    for (const key of keys) {
      try {
        const s = await getDoc(doc(db, 'shares', key));
        if (!s.exists() || (s.data() || {}).owner !== uid) continue;
        const batch = writeBatch(db);
        if (!(await _ownsShare(key, uid))) batch.set(_ownerRef(key), { owner: uid });
        batch.update(doc(db, 'shares', key), { owner: deleteField(), updatedAt: serverTimestamp() });
        await batch.commit();
      } catch (e) { left++; }
    }
    if (!left) { try { origSet(flag, '1'); } catch (e) {} }
  }

  // Same alphabet as the connector's _share_slug: 32 symbols with no look-alike
  // glyphs, 22 of them, so a key is unguessable and also dictatable over the
  // phone without an O/0 or l/1 argument.
  const KEY_ALPHABET = 'abcdefghijkmnpqrstuvwxyz23456789';
  function _mintKey() {
    const a = new Uint8Array(22);
    crypto.getRandomValues(a);
    let out = '';
    // 256 % 32 === 0, so the modulo is uniform — no rejection sampling needed.
    for (const b of a) out += KEY_ALPHABET[b % KEY_ALPHABET.length];
    return out;
  }

  // Create, or push the current master out to an existing link. One shared
  // link per timeline: the same URL goes to everyone, so "update the shared
  // copies" is one write and every recipient moves together.
  // mode: 'new' (shareCreate: a fresh key when the page has none), 'update' (Update every shared copy: only a link
  // that is still live and this account's own, never a new key), 'push' (the homepage's Share / Update shared copy
  // button: a new key ONLY when neither the page nor its record names a link; otherwise exactly as 'update').
  // A link that was stopped is never sent again: its key is never re-created and no new key quietly replaces it.
  const _notShared = () => Object.assign(new Error('This timeline is not shared any more.'), { notShared: true });
  async function _sharePush(pageKey, title, mode) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    const ref = doc(db, 'users', u.uid, 'pages', pageKey);
    const snap = await getDoc(ref);
    if (!snap.exists()) throw new Error('nothing published here yet');
    const page = snap.data() || {};
    const master = await _unpackPage(page);
    if (!master) throw new Error('nothing published here yet');
    const existing = page.shareKey || '';
    if (mode === 'new' && existing) return { shareKey: existing, reused: true };
    let update = !!existing || mode === 'update';
    if (!update && mode !== 'new') {
      // the record still naming a link (a Stop sharing cut short) means the owner pressed Update: no new key here
      try { const m = await getDoc(doc(db, 'users', u.uid, 'pagemeta', pageKey)); update = !!(m.exists() && (m.data() || {}).shareKey); }
      catch (e) { update = true; }
    }
    let was = null;
    if (update) {
      // live AND this account's: shares/{key} exists and its owner record (or a pre-record share's own owner field) is us
      if (!existing) throw _notShared();
      const s = await getDoc(doc(db, 'shares', existing));
      if (!s.exists()) throw _notShared();
      if (!(await _ownsShare(existing, u.uid)) && (s.data() || {}).owner !== u.uid) throw _notShared();
      was = s;
    }
    const shareKey = existing || _mintKey();
    // Re-identify BEFORE writing. A share that kept the master's identity
    // would write a recipient's highlights into the owner's own records.
    let html = _reidentify(master, shareKey);
    // The owner's unit-number choice goes with the copy (a share has no choice of its own): the newest of this
    // device's and the account's, read from the owner's own users/{uid}/tl/{tid}.
    try {
      const tid = _identityOf(master); let pick = null;
      if (tid) {
        try { const l = JSON.parse(origGet(`alto-hl-${tid}-un`) || 'null'); if (l && _unOk({ v: l.v, t: Number(l.t) })) pick = { v: l.v, t: Number(l.t) }; } catch (e) {}
        try { const r = await getDoc(doc(db, 'users', u.uid, 'tl', tid)); const d = r.exists() ? r.data() : null;
              const rs = d && d.unAt ? { v: d.un, t: Number(d.unAt) } : null; if (rs && _unOk(rs) && (!pick || rs.t > pick.t)) pick = rs; } catch (e) {}
      }
      html = _unStamp(html, pick);
    } catch (e) { console.warn('[AltoCloud] unit numbers', e); }
    // The owner's look (style + background): the newest of this device's and the account's.
    {
      const tid = _identityOf(master); let style = '', bg = null;
      if (tid) {
        let st = 0, d = null;
        try { const v = origGet(`alto-hl-${tid}-style`); if (LOOK_STYLES.includes(v)) { style = v; st = Number(origGet(`alto-hl-${tid}-style-t`)) || 1; } } catch (e) {}
        try { const l = JSON.parse(origGet(`alto-hl-${tid}-bg`) || 'null'); if (l && typeof l.v === 'string') bg = { v: l.v, t: Number(l.t) || 0 }; } catch (e) {}
        try { const r = await getDoc(doc(db, 'users', u.uid, 'tl', tid)); d = r.exists() ? r.data() : null; } catch (e) {}
        if (d && d.styleAt && LOOK_STYLES.includes(d.style) && Number(d.styleAt) > st) style = d.style;
        if (d && d.bgAt && (!bg || Number(d.bgAt) > bg.t)) bg = { v: String(d.bg || ''), t: Number(d.bgAt) };
      }
      html = _lookStamp(html, shareKey, style, bg);
    }
    let wasRefs = [];
    if (was) { try { const d = Object.assign({}, was.data()); if (d.z) d.html = await _unpackPage(d); wasRefs = _picRefsOf(d.html); } catch (e) {} }
    // the owner's claim to the link comes first (the pictures' rules check it)
    await _putShare(shareKey, { html, title: title || page.title || '' }, update);
    let pictures = 0;
    try {
      pictures = await _sharePics(shareKey, html);
      const keep = new Set(_picRefsOf(html));       // what the link no longer names stops being readable
      await _unsharePics(shareKey, wasRefs.filter(r => !keep.has(r)));
    } catch (e) { console.warn('[AltoCloud] share pictures', e); }
    if (!update) {
      await setDoc(ref, { shareKey }, { merge: true });
      await setDoc(doc(db, 'users', u.uid, 'pagemeta', pageKey), { shareKey }, { merge: true });
    }
    return { shareKey, reused: false, pictures };
  }

  // "Update every shared copy": each of this account's OWN pages whose link is still live and still this account's is
  // pushed again, the same key and the same access. 'update' never makes a key: a page whose link was stopped (or is
  // not this account's) is skipped and counted as not shared. One at a time.
  async function _shareUpdateAll(step) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    const mine = (await _listPages()).filter(p => p.shareKey && !p.binned);
    let done = 0, failed = 0, skipped = 0;
    for (const p of mine) {
      try { await _sharePush(p.key, p.title, 'update'); done++; }
      catch (e) { if (e && e.notShared) skipped++; else { failed++; console.warn('[AltoCloud] update shared copy', p.key, e); } }
      try { if (step) step(done + failed + skipped, mine.length, done, failed); } catch (e) {}
    }
    return { total: mine.length, done, failed, skipped };
  }

  // The homepage's share menu (home_template.html altoShareMenu) gains "Update every shared copy…" wherever it offers
  // "Update shared copy". One confirm, then progress and a done count, all inside that dialog.
  function _wireUpdateAll(box) {
    if (!box || box.querySelector('.sm-all') || !box.querySelector('button[data-a="push"]')) return;
    const btn = document.createElement('button');
    btn.className = 'sm-all'; btn.textContent = 'Update every shared copy\u2026';
    const anchor = box.querySelector('button[data-a="revoke"]');
    box.insertBefore(btn, anchor || box.querySelector('.sm-status'));
    btn.addEventListener('click', async (e) => {
      e.stopPropagation();
      const status = box.querySelector('.sm-status');
      const note = box.querySelector('.sm-note');
      const kids = Array.prototype.slice.call(box.querySelectorAll('button'));
      kids.forEach(k => { k.disabled = true; });
      status.textContent = 'Counting your shared copies\u2026';
      let n = 0;
      try { n = (await cloud.listPages()).filter(p => p.shareKey && !p.binned).length; }
      catch (err) { status.textContent = 'Did not work: ' + ((err && err.message) || err); kids.forEach(k => { k.disabled = false; }); return; }
      kids.forEach(k => { k.style.display = 'none'; });
      if (note) note.textContent = 'This sends each of your ' + n + (n === 1 ? ' shared copy' : ' shared copies') +
        ' again as it is now, in the style and background you gave it. The links and who can open them stay the same.';
      status.textContent = '';
      const row = document.createElement('div'); row.className = 'sm-row sm-all-row';
      const go = document.createElement('button'); go.className = 'sm-confirm'; go.textContent = 'Update all ' + n;
      const no = document.createElement('button'); no.className = 'sm-quiet'; no.textContent = 'Cancel';
      row.appendChild(go); row.appendChild(no);
      box.insertBefore(row, status);
      if (!n) go.disabled = true;
      no.addEventListener('click', (ev) => { ev.stopPropagation(); const sc = box.parentNode; if (sc && sc.remove) sc.remove(); });
      go.addEventListener('click', async (ev) => {
        ev.stopPropagation();
        go.disabled = true; no.disabled = true;
        status.textContent = 'Updating 0 of ' + n + '\u2026';
        try {
          const r = await cloud.shareUpdateAll((i, t) => { status.textContent = 'Updating ' + i + ' of ' + t + '\u2026'; });
          status.textContent = 'Done: ' + r.done + ' of ' + r.total + ' updated' + (r.skipped ? ', ' + r.skipped + ' not shared' : '') + (r.failed ? ', ' + r.failed + ' did not work' : '') + '.';
          if (!r.failed && r.done === r.total) setTimeout(() => { const sc = box.parentNode; if (sc && sc.remove) sc.remove(); }, 1500);   // all went: the window closes itself (Luke 2026-12-06)
        } catch (err) { status.textContent = 'Did not work: ' + ((err && err.message) || err); }
        no.textContent = 'Close'; no.disabled = false; no.className = '';
      });
    });
  }
  if (typeof window.altoShareMenu === 'function' || document.documentElement.classList.contains('alto-home')) {
    try {
      new MutationObserver((ms) => {
        for (const m of ms) for (const nd of m.addedNodes)
          if (nd && nd.nodeType === 1 && nd.classList && nd.classList.contains('share-scrim') && cloud.user) _wireUpdateAll(nd.querySelector('.share-menu'));
      }).observe(document.body || document.documentElement, { childList: true });
    } catch (e) {}
  }

  async function _shareRevoke(pageKey) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    const ref = doc(db, 'users', u.uid, 'pages', pageKey);
    const metaRef = doc(db, 'users', u.uid, 'pagemeta', pageKey);
    const [snap, meta] = await Promise.all([getDoc(ref), getDoc(metaRef)]);
    // the page's own record first; the listing record alone still names a link a Stop sharing cut short
    const shareKey = (snap.exists() && (snap.data() || {}).shareKey) || (meta.exists() && (meta.data() || {}).shareKey) || '';
    if (!shareKey) return false;
    // The picture copies first: a failed delete (or a failed read of the share, so we cannot say which copies
    // exist) throws HERE, before anything else changes, so the link stays listed and the owner can try again.
    const was = await _getShare(shareKey);
    await _unsharePics(shareKey, _picRefsOf(was && was.html));
    // Then the records AND the public copy in ONE batch: all of it or none of it. Never a record left naming a stopped
    // link (Update would send it again), never a live public copy the owner no longer sees.
    const batch = writeBatch(db);
    if (snap.exists()) batch.set(ref, { shareKey: '' }, { merge: true });
    if (meta.exists()) batch.set(doc(db, 'users', u.uid, 'pagemeta', pageKey), { shareKey: '' }, { merge: true });
    if (was) {
      if (!(await _ownsShare(shareKey, u.uid))) batch.set(_ownerRef(shareKey), { owner: u.uid });
      batch.delete(doc(db, 'shares', shareKey));
    }
    try { await batch.commit(); }
    catch (e) {
      // An account off the beta list may not write its own records, but may always stop its links (the rules): the
      // public copy goes alone. The record left names a link that no longer exists; Update and Update every shared
      // copy check the link is live before sending, so it reads as not shared and is never re-opened.
      if (!was || !e || e.code !== 'permission-denied') throw e;
      await _revokeShare(shareKey);
    }
    return true;
  }

  // Colours and the timeline's own title only — never the html, and never its
  // text. A kept share is a
  // reference, and card titles copied here as search terms would outlive the
  // owner revoking it, in the one place they cannot see: someone else's
  // homepage search. So a kept share is found by its title, not its contents.
  function _sharedMetaOf(html) {
    const m = _metaOf(html);
    return { units: m.units, heading: m.heading, fmt: m.fmt, v: META_V };
  }

  async function _saveShare(key, title, html) {
    const u = auth.currentUser;
    if (!u) throw new Error('not signed in');
    if (!key) throw new Error('no share key');
    await setDoc(doc(db, 'users', u.uid, 'shared', key),
                 Object.assign({ key, title: title || '', savedAt: serverTimestamp() },
                               html ? _sharedMetaOf(html) : {}));
    return true;
  }

  async function _refreshShared(key, html) {
    const u = auth.currentUser;
    if (!u || !key || !html) return false;
    const ref = doc(db, 'users', u.uid, 'shared', key);
    const snap = await getDoc(ref);
    if (!snap.exists()) return false;
    await setDoc(ref, _sharedMetaOf(html), { merge: true });
    return true;
  }

  async function _listShared() {
    const u = auth.currentUser;
    if (!u) return [];
    const snap = await getDocs(collection(db, 'users', u.uid, 'shared'));
    const out = [];
    snap.forEach(d => {
      const v = d.data() || {};
      out.push({ key: d.id, title: v.title || '', heading: v.heading || '',
                 units: Array.isArray(v.units) ? v.units : [], fmt: v.fmt || '',
                 savedAt: (v.savedAt && v.savedAt.seconds) || 0 });
    });
    out.sort((a, b) => (b.savedAt - a.savedAt) ||
                       String(a.title).localeCompare(String(b.title)));
    return out;
  }

  async function _forgetShare(key) {
    const u = auth.currentUser;
    if (!u || !key) return false;
    await deleteDoc(doc(db, 'users', u.uid, 'shared', key));
    return true;
  }

  const provider = new GoogleAuthProvider();
  async function _signIn() {
    try { return await signInWithPopup(auth, provider); }
    catch (e) {
      if (e && (e.code === 'auth/popup-blocked' || e.code === 'auth/operation-not-supported-in-this-environment'))
        return signInWithRedirect(auth, provider);
      throw e;
    }
  }
  const _signOut = () => signOut(auth);
  // Not awaited. It used to gate the auth listener on every page load — a
  // network round-trip before anything could learn who you are, on every
  // navigation, to finish a redirect sign-in that almost never happened.
  // onAuthStateChanged reports a completed redirect on its own.
  getRedirectResult(auth).catch(() => {});

  /* ── whose local data this is ───────────────────────────────────────────
     Highlights, notes, reports and the rest are kept in this browser first
     and merged into the signed-in account. On a computer more than one
     person uses, that merge must only ever take an account's own data: the
     uid the data belongs to is recorded beside it, data recorded for another
     account is removed rather than merged, and data with no recorded owner
     (made signed out, or before this record existed) is never added to any
     account: it is held on this device while someone is signed in and put
     back when they sign out, so it stays readable (and exportable) signed
     out. ──────────────────────────────────────────────────────────────── */
  const OWNER_KEY = 'alto-local-owner-v1';
  const UNCLAIMED_KEY = 'alto-local-unclaimed-v1';
  const _perAccount = k => /^alto-(hl|rp|doc)-|^alto-cloud-meta-v3|^alto-share-v1:/.test(k)
    || k === SORT_KEY || k === ORDER_KEY || k === HBG_KEY;
  function _localKeys() {
    const out = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && _perAccount(k)) out.push(k);
      }
    } catch (e) {}
    return out;
  }
  function _clearLocal() {
    for (const k of _localKeys()) { try { localStorage.removeItem(k); } catch (e) {} }
  }
  // Held (see above): { data: { key: value } }, never synced.
  function _hold(keys) {
    const data = {};
    for (const k of keys) { try { data[k] = localStorage.getItem(k); } catch (e) {} }
    try { origSet(UNCLAIMED_KEY, JSON.stringify({ data })); } catch (e) {}
    _clearLocal();
  }
  function _held() {
    try {
      const v = JSON.parse(origGet(UNCLAIMED_KEY) || 'null');
      return v && v.data && typeof v.data === 'object' ? v.data : null;
    } catch (e) { return null; }
  }
  // Returns whether anything was moved out of the open page's reach.
  function _adoptLocal(user) {
    let owner = null;
    try { owner = origGet(OWNER_KEY); } catch (e) {}
    if (owner === user.uid) return false;
    const data = _localKeys().filter(k => !/^alto-cloud-meta-v3/.test(k));
    let moved = false;
    if (owner) {
      _clearLocal();                                  // another account's
      moved = data.length > 0;
    } else if (data.length) {
      _hold(data);                                    // nobody's: kept, never added
      moved = true;
    } else {
      _clearLocal();                                  // stray sync bookkeeping
    }
    try { origSet(OWNER_KEY, user.uid); } catch (e) {}
    meta = loadMeta();
    return moved;
  }
  // Signed out: the account's data goes, what was held comes back.
  function _releaseLocal() {
    let changed = false;
    let owner = null;
    try { owner = origGet(OWNER_KEY); } catch (e) {}
    if (owner) {
      changed = _localKeys().length > 0;
      _clearLocal();
      try { localStorage.removeItem(OWNER_KEY); } catch (e) {}
    }
    const held = _held();
    if (held) {
      for (const k of Object.keys(held))
        if (_perAccount(k) && typeof held[k] === 'string') { try { origSet(k, held[k]); } catch (e) {} }
      try { localStorage.removeItem(UNCLAIMED_KEY); } catch (e) {}
      changed = true;
    }
    meta = loadMeta();
    return changed;
  }
  // Set when this page must reload before anything syncs: it may still hold,
  // in memory, data that is not the signed-in account's.
  let _stale = false;
  function _blocked(k) {
    try {
      if (!_perAccount(String(k))) return false;
      if (_stale) return true;
      return cloud.known && (origGet(OWNER_KEY) || null) !== (cloud.user ? cloud.user.uid : null);
    } catch (e) { return false; }
  }
  // Another tab changed whose data this browser holds: start again.
  window.addEventListener('storage', ev => {
    if (!ev || ev.storageArea !== localStorage || ev.key !== OWNER_KEY || !cloud.known) return;
    if ((ev.newValue || null) !== (cloud.user ? cloud.user.uid : null)) {
      _stale = true;
      try { location.reload(); } catch (e) {}
    }
  });
  let _lastUid = null, _sawSignedOut = false;

  let unsubUser = null, unsubMain = null, unsubRp = null;

  // Listeners on this timeline's cloud record; called at sign-in, and again by
  // setTid() when the shell learns the timeline after sign-in.
  function subscribeTl(user) {
    for (const u of [unsubMain, unsubRp]) { try { u && u(); } catch (e) {} }
    unsubMain = unsubRp = null;
    remoteMain = undefined; remoteReports = undefined; remoteTombs = new Set();
    if (!user || !TID) return;
    unsubMain = onSnapshot(doc(db, 'users', user.uid, 'tl', TID), snap => {
      if (snap.metadata.hasPendingWrites) return;
      remoteMain = snap.exists() ? snap.data() : null;
      requestSync('main-snapshot');
    }, e => console.warn('[AltoCloud] main listener', e));

    unsubRp = onSnapshot(collection(db, 'users', user.uid, 'tl', TID, 'reports'), snap => {
      if (snap.metadata.hasPendingWrites) return;
      const live = new Map(); const tombs = new Set();
      snap.forEach(dnap => {
        const d = dnap.data() || {};
        if (d.deleted) { tombs.add(dnap.id); return; }
        try { const e = JSON.parse(d.data); if (e && e.id) live.set(dnap.id, e); } catch (e2) {}
      });
      remoteReports = live; remoteTombs = tombs;
      requestSync('reports-snapshot');
    }, e => console.warn('[AltoCloud] reports listener', e));
  }

  /* ── imported backgrounds ─────────────────────────────────────────────── */
  const BG_MAX = 950000;                 // a picture's bytes, under Firestore's 1 MiB per document
  async function _bgReady() {
    if (!configured) throw new Error('not-configured');
    await ready;
    if (!auth.currentUser) throw new Error('signed-out');
  }
  const _bgDoc = (coll, id) => {
    const k = String(id || '').replace(/^u:/, '');
    if (!/^[a-z0-9]{6,24}$/.test(k)) throw new Error('bad background id');
    return doc(db, 'users', auth.currentUser.uid, coll, k);
  };
  async function _bgList() {
    const snap = await getDocs(collection(db, 'users', auth.currentUser.uid, 'bglib'));
    const out = [];
    snap.docs.forEach(d => { const v = d.data() || {}; out.push({ id: 'u:' + d.id, e: v.e || '', t: Number(v.t) || 0, del: !!v.del }); });
    return out;
  }
  async function _bgPut(id, entry, bytes, type) {
    const u8 = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
    if (u8.length > BG_MAX) throw new Error('too-large');
    const t = Number(entry && entry.t) || Date.now();
    // the picture first: a library entry never names bytes that are not there
    await setDoc(_bgDoc('bgimg', id), { d: Bytes.fromUint8Array(u8), type: String(type || ''), t });
    await setDoc(_bgDoc('bglib', id), { e: JSON.stringify(entry), t, del: false });
    return true;
  }
  async function _bgBytes(id) {
    const snap = await getDoc(_bgDoc('bgimg', id));
    if (!snap.exists()) return null;
    const v = snap.data() || {};
    const u8 = v.d && typeof v.d.toUint8Array === 'function' ? v.d.toUint8Array() : v.d;
    return u8 ? { bytes: u8, type: v.type || 'image/jpeg' } : null;
  }
  async function _bgRename(id, entry) {
    await setDoc(_bgDoc('bglib', id), { e: JSON.stringify(entry), t: Number(entry && entry.t) || Date.now(), del: false }, { merge: true });
    return true;
  }
  // Removed at its owner's request: the picture goes, the entry stays as a marker
  // (del) so a device that still lists it drops it instead of putting it back.
  async function _bgRemove(id) {
    await setDoc(_bgDoc('bglib', id), { e: '', del: true, t: Date.now() });
    await deleteDoc(_bgDoc('bgimg', id));
    return true;
  }

  /* ── pictures of the owner's own ──────────────────────────────────────── */
  const PIC_REF = /^pic-[a-z0-9]{8,16}$/;
  const PIC_TH_MAX = 200000, PIC_BIG_MAX = 950000;
  const _picDoc = (coll, ref) => {
    if (!PIC_REF.test(String(ref || ''))) throw new Error('bad picture id');
    return doc(db, 'users', auth.currentUser.uid, coll, ref);
  };
  const _u8 = (b) => b instanceof Uint8Array ? b : new Uint8Array(b);
  async function _picPut(ref, th, big, meta) {
    const t8 = _u8(th), b8 = _u8(big), m = meta || {};
    if (t8.length > PIC_TH_MAX || b8.length > PIC_BIG_MAX) throw new Error('too-large');
    const t = Date.now();
    // the large one first: a page never names a small one whose large one is missing
    await setDoc(_picDoc('picbig', ref), { d: Bytes.fromUint8Array(b8), type: String(m.type || ''), t });
    await setDoc(_picDoc('pics', ref), { d: Bytes.fromUint8Array(t8), type: String(m.thType || m.type || ''), t, w: Number(m.w) || 0, h: Number(m.h) || 0 });
    return true;
  }
  function _picRead(snap) {
    if (!snap.exists()) return null;
    const v = snap.data() || {};
    const u8 = v.d && typeof v.d.toUint8Array === 'function' ? v.d.toUint8Array() : v.d;
    return u8 ? { bytes: u8, type: v.type || 'image/jpeg' } : null;
  }
  async function _picGet(ref, kind) {
    return _picRead(await getDoc(_picDoc(kind === 'big' ? 'picbig' : 'pics', ref)));
  }
  async function _picRemove(ref) {
    await deleteDoc(_picDoc('pics', ref)); await deleteDoc(_picDoc('picbig', ref));
    await _picIdbDrop(ref);
    return true;
  }
  // this browser's copy (IndexedDB 'alto-pics', store 'p', keys ref and ref#b: photos.py); a browser without it has nothing to drop
  function _picIdbDrop(ref) {
    return new Promise((res) => {
      try {
        const q = indexedDB.open('alto-pics', 1);
        q.onupgradeneeded = () => { q.result.createObjectStore('p'); };
        q.onerror = () => res(false);
        q.onsuccess = () => {
          const db0 = q.result, tx = db0.transaction('p', 'readwrite'), st = tx.objectStore('p');
          st.delete(ref); st.delete(ref + '#b');
          tx.oncomplete = () => { db0.close(); res(true); };
          tx.onerror = tx.onabort = () => { db0.close(); res(false); };
        };
      } catch (e) { res(false); }
    });
  }
  async function _picShared(key, ref, kind) {
    if (!PIC_REF.test(String(ref || '')) || !/^[a-km-np-z2-9]{22}$/.test(String(key || ''))) throw new Error('bad picture id');
    return _picRead(await getDoc(doc(db, 'shares', key, kind === 'big' ? 'picbig' : 'pics', ref)));
  }
  // every picture a page names (its data blocks carry them as "r":"pic-…"), once each
  function _picRefsOf(html) {
    const out = new Set();
    String(html || '').replace(/"(pic-[a-z0-9]{8,16})"/g, (m, r) => { out.add(r); return m; });
    return Array.from(out);
  }
  // A share's readers need no account, so the pictures its page names are copied beside it (and go with it
  // when it is stopped). A picture the owner no longer holds is left out; the page shows it as not found.
  async function _sharePics(key, html) {
    const u = auth.currentUser, refs = _picRefsOf(html);
    for (const ref of refs) {
      for (const coll of ['pics', 'picbig']) {
        const s = await getDoc(doc(db, 'users', u.uid, coll, ref));
        if (!s.exists()) continue;
        await setDoc(doc(db, 'shares', key, coll, ref), Object.assign({}, s.data()));
      }
    }
    return refs.length;
  }
  /* ── a picture no page names any more ──────────────────────────────────────────────────────────────────
     Taking a picture off a page (or deleting the card or section that holds it) is an edit in users/{uid}/edits/{tid}.
     A while after the last edit (so ⌘Z still brings it back) the pictures that timeline named and no longer names are
     removed here (pics + picbig, and this browser's copy), unless another page of the account, the edits laid over it,
     or another timeline's draft still names them. If anything cannot be read or understood, nothing is removed. */
  const PIC_QUIET_MS = 120000;
  const _picLast = new Map();        // tid -> the refs its page named after its last edit
  const _picTimer = new Map();       // tid -> pending sweep
  function _picJson(html, name) {
    const at = html.indexOf('window.' + name + '=');
    if (at < 0) return {};
    let i = at + name.length + 8;
    if (html[i] !== '{') throw new Error('unreadable ' + name);
    const start = i; let depth = 0, str = false;
    for (; i < html.length; i++) {
      const c = html[i];
      if (str) { if (c === '\\') i++; else if (c === '"') str = false; continue; }
      if (c === '"') str = true; else if (c === '{') depth++; else if (c === '}' && --depth === 0) break;
    }
    if (depth !== 0) throw new Error('unreadable ' + name);
    return JSON.parse(html.slice(start, i + 1));
  }
  function _picRegs(html) {
    html = String(html || '');
    return { ph: _picJson(html, '_ALTO_PH'), pc: _picJson(html, '_ALTO_PC'), st: _picJson(html, '_ALTO_ST') };
  }
  // (looser than _picRefsOf: a draft keeps its nodes as JSON text inside JSON, so the quotes around a ref are escaped there)
  function _picsIn(x) { return new Set(JSON.stringify(x).match(/pic-[a-z0-9]{8,16}/g) || []); }
  // the pictures a page names once the owner's edits (not yet built into it) are laid over it
  function _picsEffective(regs, ops) {
    const ph = Object.assign({}, regs.ph), pc = Object.assign({}, regs.pc), st = Object.assign({}, regs.st);
    const gone = new Set(), order = {};
    const PRE = { n: 'n', c: 'c', env: 'a0', theme: 'a1' };
    for (const k of Object.keys(ops || {})) {
      const o = ops[k]; if (!o || o.done) continue;
      const p = k.split('|');
      if (p[0] === 'ph' && p[2] === 'pics') { if (o.v == null) delete ph[p[1]]; else ph[p[1]] = o.v; }
      else if (p[0] === 'pc' && p[2] === 'pics') { if (o.v == null || !o.v.length) delete pc[p[1]]; else pc[p[1]] = o.v; }
      else if (p[0] === 'sd' && p[2] === 'study') { if (o.v == null) delete st[p[1]]; else st[p[1]] = o.v; }
      else if (p[0] === 'nd' && p.length === 2 && o.v) gone.add(p[1]);
      else if (p[0] === 'nn' && p.length === 2 && o.v == null) gone.add(p[1]);
      else if (p.length === 3 && p[2] === 'order' && PRE[p[0]] && Array.isArray(o.v)) order[PRE[p[0]] + '-' + p[1]] = o.v.map(String);
    }
    gone.forEach((id) => { delete pc[id]; });
    const KEY = /^(n|c|a0|a1)-(.+)-(\d+|new-[a-z0-9]+)$/;
    for (const reg of [ph, st]) {
      for (const k of Object.keys(reg)) {
        const m = KEY.exec(k); if (!m) continue;
        if (m[1] === 'n' && gone.has(m[2])) { delete reg[k]; continue; }                       // the card went, so did its sections
        const L = order[m[1] + '-' + m[2]];
        if (L && L.indexOf(m[3]) < 0) delete reg[k];                                            // the section was removed
      }
    }
    return _picsIn([ph, pc, st]);
  }
  async function _picSweep(tid) {
    const u = auth.currentUser;
    if (!u || !tid) return [];
    const pg = await getDoc(doc(db, 'users', u.uid, 'pages', tid));
    if (!pg.exists()) return [];                                         // no page to compare with: do nothing
    const regs = _picRegs(await _unpackPage(pg.data() || {}));
    const ops = ((await _getEdits(tid)) || {}).ops || {};
    const base = _picsIn([regs.ph, regs.pc, regs.st]), eff = _picsEffective(regs, ops);
    const cand = new Set();
    for (const r of (_picLast.get(tid) || base)) if (!eff.has(r)) cand.add(r);
    for (const r of base) if (!eff.has(r)) cand.add(r);
    _picLast.set(tid, eff);
    if (!cand.size) return [];
    const used = new Set();
    const pages = await getDocs(collection(db, 'users', u.uid, 'pages'));
    for (const d of pages.docs) {
      if (d.id === tid) continue;
      const rg = _picRegs(await _unpackPage(d.data() || {}));
      const e2 = ((await _getEdits(d.id)) || {}).ops || {};
      _picsIn([rg.ph, rg.pc, rg.st]).forEach((r) => used.add(r));               // (both: another page's own sweep decides its removals)
      _picsEffective(rg, e2).forEach((r) => used.add(r));
    }
    const drafts = await getDocs(collection(db, 'users', u.uid, 'alto_timelines'));
    for (const d of drafts.docs) {
      if (d.id === tid) continue;                                            // this timeline's own draft takes the removal at the next fold
      const nodes = await getDocs(collection(db, 'users', u.uid, 'alto_timelines', d.id, 'nodes'));
      nodes.docs.forEach((n) => _picsIn(n.data()).forEach((r) => used.add(r)));
    }
    const out = [];
    for (const r of cand) { if (used.has(r)) continue; await _picRemove(r); out.push(r); }
    if (out.length) { try { window.dispatchEvent(new CustomEvent('alto-pics-removed', { detail: { refs: out } })); } catch (e) {} }
    return out;
  }
  function _picSweepSoon(tid) {
    clearTimeout(_picTimer.get(tid));
    const q = window.__altoPicQuiet, ms = typeof q === 'number' ? q : PIC_QUIET_MS;      // (a test shortens the wait)
    _picTimer.set(tid, setTimeout(() => { _picTimer.delete(tid); _picSweep(tid).catch((e) => console.warn('[AltoCloud] picture sweep', e)); }, ms));
  }
  window.addEventListener('pagehide', () => {            // leaving: the undo history goes with the page
    for (const [tid, t] of Array.from(_picTimer.entries())) { clearTimeout(t); _picTimer.delete(tid); _picSweep(tid).catch(() => {}); }
  });
  async function _unsharePics(key, refs) {
    // a delete that fails throws (the caller decides: stopping a link must not go on; an update only warns)
    for (const ref of refs) for (const coll of ['pics', 'picbig']) await deleteDoc(doc(db, 'shares', key, coll, ref));
  }

  function _editsRef(tid) {
    if (!cloud.user) throw new Error('not signed in');
    tid = String(tid || '');
    if (!/^[a-z0-9][a-z0-9-]{0,63}$/.test(tid)) throw new Error('bad id');
    return doc(db, 'users', cloud.user.uid, 'edits', tid);
  }
  const _decodeEdits = (snap) => {
    if (!snap || !snap.exists()) return null;
    try { const d = snap.data() || {}; return d.data ? JSON.parse(d.data) : null; } catch (e) { return null; }
  };
  async function _getEdits(tid) { return _decodeEdits(await getDoc(_editsRef(tid))); }
  async function _putEdits(tid, obj) {
    await setDoc(_editsRef(tid), { data: JSON.stringify(obj || {}), updatedAt: serverTimestamp() });
    try { _picSweepSoon(String(tid)); } catch (e) {}
    return true;
  }
  function _watchEdits(tid, cb) {
    if (!cloud.user) return () => {};
    return onSnapshot(_editsRef(tid), (snap) => { try { cb(_decodeEdits(snap)); } catch (e) {} },
                      () => {});
  }

  function _setTid(tid) {
    tid = String(tid || '');
    if (!tid || tid === TID) return false;
    TID = tid; cloud.tid = tid;
    HL_KEY = `alto-hl-${tid}`; RP_KEY = `alto-rp-${tid}`; TR_KEY = `alto-hl-${tid}-trash`; FW_KEY = `alto-hl-${tid}-fw`; ST_KEY = `alto-hl-${tid}-st`; BG_KEY = `alto-hl-${tid}-bg`; CH_KEY = `alto-hl-${tid}-chips`; UN_KEY = _unKey(tid);
    SY_KEY = _syKey(tid);
    META_KEY = `alto-cloud-meta-v3-${tid}`;
    meta = loadMeta();
    if (cloud.user) subscribeTl(cloud.user);
    return true;
  }


  // ── the beta's terms (REQUIRED-for-beta R2): an unticked box at every sign-in, one create-once record per person and version, asked again when the version changes ──
  // The words live on /terms/ and /privacy/ (alto/legal/*.md); TERMS_V is alto/legal/VERSION, spliced in by emit_cloud_js. The record is terms_acceptance/<uid>_<version>,
  // {uid, version, ageConfirmed, acceptedAt}, written once (the rules allow create, never update). Nothing is kept in this browser as proof: the record decides.
  const TERMS_V = '__ALTO_TERMS_V__';
  const termsDocId = (uid) => uid + '_' + TERMS_V;
  const LEGAL_HTML = 'I am 18 or over and agree to the <a href="/terms/" target="_blank" rel="noopener">Beta Terms</a> and <a href="/privacy/" target="_blank" rel="noopener">Privacy Policy</a>.';
  const LEGAL_CSS =
    '.acct-terms{display:flex;gap:10px;align-items:flex-start;text-align:left;font-size:12.5px;line-height:1.5;color:var(--text);margin:0 0 12px;cursor:pointer}' +
    '.acct-terms input{flex:none;width:18px;height:18px;margin:1px 0 0;accent-color:var(--text)}' +
    '.acct-terms a,.acct-legal a{color:inherit;text-decoration:underline;text-underline-offset:2px}' +
    '.acct-legal{font-size:11px;letter-spacing:.04em;color:var(--muted);margin-top:12px;display:flex;gap:6px;justify-content:center;flex-wrap:wrap}' +
    // Art 30 Oct: the plate the text sits on is near-opaque (the muted lines clear 4.5:1 on it, both themes); the waiting button stays the main button, text >= 3:1
    'html:not(.alto-retro) #account-modal{background:var(--surface,#fff) !important;background:color-mix(in srgb,var(--surface,#fff) 90%,transparent) !important}' +
    // Retro: a square gold box, as the rest of Retro's controls
    'html.alto-retro .acct-terms input{-webkit-appearance:none;appearance:none;display:grid;place-content:center;border:1px solid #d9ae55;border-radius:0;background:transparent}' +
    'html.alto-retro .acct-terms input:checked::before{content:"";width:10px;height:10px;background:#d9ae55}' +
    '#account-modal .acct-provider:disabled{opacity:1;color:var(--muted);background:transparent;cursor:not-allowed}' +
    '#alto-terms-scrim{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(10,12,20,.62)}' +
    '#alto-terms-card{max-width:380px;width:100%;box-sizing:border-box;padding:22px;border-radius:14px;background:var(--surface,#fff);color:var(--text,#1a1a2e);border:1px solid var(--btn-border,rgba(0,0,0,.2));font-family:inherit}' +
    '#alto-terms-card h2{margin:0 0 8px;font-size:15px;letter-spacing:.16em;text-transform:uppercase;font-weight:500}' +
    '#alto-terms-card p{margin:0 0 14px;font-size:13px;line-height:1.55;color:var(--muted)}' +
    '#alto-terms-card button{width:100%;height:42px;margin-top:8px;border-radius:12px;border:1px solid var(--btn-border,rgba(0,0,0,.2));background:var(--card-glass-bg,transparent);color:var(--text);font:inherit;font-size:13.5px;cursor:pointer}' +
    '#alto-terms-card button:disabled{opacity:.45;cursor:not-allowed}';
  const termsStyle = () => {
    if (document.getElementById('alto-legal-css')) return;
    const st = document.createElement('style'); st.id = 'alto-legal-css'; st.textContent = LEGAL_CSS; document.head.appendChild(st);
  };
  cloud.terms = { version: TERMS_V, docId: termsDocId };
  // the sign-in box (the same markup on the homepage and every timeline): the unticked row above the button, the links under it
  function legalUI() {
    const so = document.getElementById('acct-signed-out');
    if (!so) return false;
    if (so.querySelector('.acct-terms')) return true;
    termsStyle();
    const btn = so.querySelector('.acct-provider');
    const row = document.createElement('label');
    row.className = 'acct-terms';
    row.innerHTML = '<input type="checkbox" id="acct-terms-box"><span>' + LEGAL_HTML + '</span>';
    so.insertBefore(row, btn || so.firstChild);
    const lk = document.createElement('div'); lk.className = 'acct-legal';
    lk.innerHTML = '<a href="/privacy/" target="_blank" rel="noopener">Privacy</a> &middot; <a href="/terms/" target="_blank" rel="noopener">Beta Terms</a>';
    so.appendChild(lk);
    const box = row.querySelector('input');
    const sync = () => { if (btn) { btn.disabled = !box.checked; btn.setAttribute('aria-disabled', String(!box.checked)); } };
    box.addEventListener('change', sync);
    sync();
    return true;
  }
  if (!legalUI()) {
    const mo = new MutationObserver(() => { if (legalUI()) mo.disconnect(); });
    mo.observe(document.documentElement, { childList: true, subtree: true });
  }
  // every sign-in button on every page goes through cloud.signIn: where the unticked box is on screen it stops the call (a script, the keyboard, a page that never
  // disabled its button); a page without the box (a shared link) signs in and meets the blocking dialog below
  function termsGate() {
    const b = document.getElementById('acct-terms-box');
    if (b && !b.checked) { try { b.focus(); } catch (e) {} return false; }
    termsTicked = !!(b && b.checked);
    return true;
  }
  // true when the record exists afterwards. A refused create is read once more: a record that is there already (another tab, a second click) counts as accepted;
  // anything else (the rules not deployed yet, a person who is not on the beta list) is reported, never thrown
  let termsDenied = false;   // the last refusal was permission-denied: this account is not on the beta list (the rules are unchanged)
  async function termsWrite(user) {
    termsDenied = false;
    const ref = doc(db, 'terms_acceptance', termsDocId(user.uid));
    try {
      await setDoc(ref, { uid: user.uid, version: TERMS_V, ageConfirmed: true, acceptedAt: serverTimestamp() });
      return true;
    } catch (e) {
      console.warn('[AltoCloud] terms record', e);
      termsDenied = !!(e && e.code === 'permission-denied');
      try { return (await getDoc(ref)).exists(); } catch (e2) { return false; }
    }
  }
  const TERMS_FAIL = "We couldn't save your agreement. Please try again.";
  const TERMS_DENIED = "This feature is invite-only during the beta, and this account isn't on the list.";
  // after sign-in: this person's own record for this version decides. Missing -> write it if the box was ticked just now, else a blocking dialog (declining signs out).
  // A record that cannot be read does not lock anyone out (the proxy checks the same record and does), and is never written over.
  async function termsCheck(user) {
    let exists = false;
    try { exists = (await getDoc(doc(db, 'terms_acceptance', termsDocId(user.uid)))).exists(); }
    catch (e) { console.warn('[AltoCloud] terms read', e); return; }
    if (exists) return;
    if (termsTicked) { termsTicked = false; if (!(await termsWrite(user))) termsDialog(user, termsDenied ? TERMS_DENIED : TERMS_FAIL, termsDenied); return; }
    termsDialog(user);
  }
  function termsDialog(user, problem, denied) {
    if (document.getElementById('alto-terms-scrim')) return;
    termsStyle();
    const sc = document.createElement('div'); sc.id = 'alto-terms-scrim'; sc.setAttribute('role', 'dialog'); sc.setAttribute('aria-modal', 'true'); sc.setAttribute('aria-label', 'Beta Terms');
    sc.innerHTML = '<div id="alto-terms-card"><h2>Before you continue</h2>' +
      '<p id="alto-terms-msg" role="status">' + (problem || 'The Beta Terms and Privacy Policy are new or have changed. Please read them and agree to keep using Alto.') + '</p>' +
      '<label class="acct-terms"><input type="checkbox" id="alto-terms-ok"><span>' + LEGAL_HTML + '</span></label>' +
      '<button type="button" id="alto-terms-go" disabled>Continue</button><button type="button" id="alto-terms-no">Sign out</button></div>';
    document.body.appendChild(sc);
    const ok = sc.querySelector('#alto-terms-ok'), go = sc.querySelector('#alto-terms-go');
    const deny = () => { sc.querySelector('.acct-terms').style.display = 'none'; go.style.display = 'none'; sc.querySelector('#alto-terms-msg').textContent = TERMS_DENIED; };
    if (denied) deny();
    ok.addEventListener('change', () => { go.disabled = !ok.checked; });
    go.addEventListener('click', async () => {
      go.disabled = true;
      if (await termsWrite(user)) { sc.remove(); return; }
      if (termsDenied) { deny(); return; }
      sc.querySelector('#alto-terms-msg').textContent = TERMS_FAIL; go.disabled = !ok.checked;
    });
    sc.querySelector('#alto-terms-no').addEventListener('click', () => { sc.remove(); _signOut().catch(() => {}); });
    ok.focus();
  }

  onAuthStateChanged(auth, (user) => {
    // Before anything can sync: this browser's data must be this account's.
    // A page that was open signed out may hold other data in memory (here, or
    // moved aside by another tab's sign-in), so it starts again.
    if (user && ((_adoptLocal(user) && _lastUid !== user.uid) || _sawSignedOut && _held())) {
      _stale = true;
      try { location.reload(); } catch (e) {}
      return;
    }
    cloud.user = user || null;
    // Pages draw from what this browser remembers until this is set; after it,
    // cloud.user is the truth, including a null that means signed out.
    cloud.known = true;
    try { window.dispatchEvent(new CustomEvent('alto-auth')); } catch (e) {}
    for (const u of [unsubUser, unsubMain, unsubRp]) { try { u && u(); } catch (e) {} }
    unsubUser = unsubMain = unsubRp = null;
    remoteUser = undefined; remoteMain = undefined; remoteReports = undefined; remoteTombs = new Set();

    if (user) {
      const session = {
        provider: 'google', name: user.displayName || '', email: user.email || '',
        uid: user.uid, photo: user.photoURL || '', ts: new Date().toISOString(), v: 1,
      };
      try { origSet('alto-account-v1', JSON.stringify(session)); } catch (e) {}
      if (typeof window.renderAccount === 'function') { try { window.renderAccount(); } catch (e) {} }

      unsubUser = onSnapshot(doc(db, 'users', user.uid), snap => {
        if (snap.metadata.hasPendingWrites) return;
        remoteUser = snap.exists() ? snap.data() : null;
        requestSync('user-snapshot');
      }, e => console.warn('[AltoCloud] user listener', e));

      subscribeTl(user);
      _migrateShares(user.uid).catch(e => console.warn('[AltoCloud] shares', e));
      termsCheck(user);
    } else {
      // Signing out leaves nothing of the account behind for whoever signs
      // in next, and reloads so no open page still holds it in memory.
      const was = _releaseLocal() || _lastUid;
      _sawSignedOut = true;
      try { localStorage.removeItem('alto-account-v1'); } catch (e) {}
      // Cached listings and pages belong to the account that just left.
      try { localStorage.removeItem('alto-pages-cache-v1'); } catch (e) {}
      try { indexedDB.deleteDatabase('alto-pv-cache'); } catch (e) {}
      // and so do the backgrounds it imported (their copies in this browser)
      try { localStorage.removeItem('alto-bg-lib-v1'); indexedDB.deleteDatabase('alto-bg-lib'); indexedDB.deleteDatabase('alto-pics'); } catch (e) {}
      if (typeof window.renderAccount === 'function') { try { window.renderAccount(); } catch (e) {} }
      if (was) { try { location.reload(); } catch (e) {} }
    }
    _lastUid = user ? user.uid : null;
  });

  _resolveReady();
})();
