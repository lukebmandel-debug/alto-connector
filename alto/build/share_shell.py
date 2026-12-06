"""The public shell for a shared timeline or project (served at /s/{key}/).

Sibling of private_shell.py, and the same shape: world-readable, byte-identical
for every share, carrying NO timeline content at all. It works out which share
it is showing from its own URL. Fetching it with curl tells an attacker nothing.

The difference is who may open it. A private page is fetched from
users/{uid}/pages/{key}, where the rules let exactly one account read it. A
share is fetched from shares/{key}, where the rules allow `get` to anyone and
`list` to no one — so the 22-character key IS the access control. That is a
bearer capability: whoever holds the URL can read it, until it is revoked.
Everything else here follows from saying that plainly rather than pretending
otherwise.

Two properties this shell must not lose:

* **It never touches the master.** The page it renders was re-identified before
  it was written (see reidentify.py), so a reader's highlights land in the
  share's own storage. The shell does not rely on that — it is already true of
  the document it fetches — but it must not undo it.
* **It is a snapshot.** The owner decides when a share moves, from their own
  homepage. Nothing here reads the master, so nothing here can leak an edit the
  owner has not published.
"""
from __future__ import annotations

from .fingerprint import meta_tag

# Same ceiling as a private page: Firestore rejects a document over 1 MiB.
MAX_PAGE_BYTES = 1_000_000   # see private_shell.MAX_PAGE_BYTES

_CSS = """
:root{--bg:#f0efea;--surface:#fff;--text:#1a1a24;--muted:#6b6b80;
  --border:#c8c8d8;--btn:rgba(255,255,255,.5);--hover:rgba(0,0,0,.06)}
@media (prefers-color-scheme:dark){:root{--bg:#0a0a0f;--surface:#12121a;
  --text:#ececf4;--muted:#9a9ab0;--border:#1e1e2e;--btn:rgba(34,36,52,.48);
  --hover:rgba(255,255,255,.08)}}
html,body{margin:0;height:100%;background:var(--bg);color:var(--text);
  font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
#stage{position:fixed;inset:0;width:100%;height:100%;border:0;display:none}
#stage.on{display:block}
#gate{position:fixed;inset:0;display:flex;align-items:center;
  justify-content:center;padding:24px;box-sizing:border-box;overflow:auto}
#gate.off{display:none}
.card{width:100%;max-width:440px;background:var(--surface);
  border:1px solid var(--border);border-radius:16px;padding:30px}
h1{font-size:15px;letter-spacing:.22em;text-transform:uppercase;margin:0 0 8px}
p{font-size:13px;color:var(--muted);line-height:1.65;margin:0 0 20px}
button{display:flex;align-items:center;justify-content:center;gap:10px;
  width:100%;height:44px;border-radius:12px;border:1px solid var(--border);
  background:var(--btn);color:var(--text);font-family:inherit;font-size:13.5px;
  cursor:pointer;box-sizing:border-box;margin:0 0 10px}
button:hover{background:var(--hover)}
button[disabled]{opacity:.55;cursor:default}
.item{text-align:left;padding:14px 16px;height:auto;display:block}
.item b{display:block;font-size:14px;font-weight:600;margin:0 0 2px}
.item span{font-size:11.5px;color:var(--muted)}
.muted{font-size:11px;color:var(--muted);margin:12px 0 0;line-height:1.6}
/* Offered over a rendered timeline, where the card is gone. Bottom-LEFT: the
   engine keeps its own controls bottom-right. */
#pill{position:fixed;left:16px;bottom:16px;z-index:5;width:auto;height:36px;
  padding:0 14px;margin:0;border-radius:18px;font-size:12.5px;
  background:var(--surface);border:1px solid var(--border);
  box-shadow:0 8px 24px rgba(0,0,0,.28);display:none}
#pill.on{display:flex}
@media (max-width:640px){#pill{left:10px;bottom:10px}}
/* The owner's newer copy loads UNDER the one on screen (earlier sibling) and
   takes its place only once it stands at the viewer's spot. */
iframe.next{position:fixed;inset:0;width:100%;height:100%;border:0;
  display:block;pointer-events:none}
/* Bottom centre, above the page's own bottom controls and clear of the
   phone dock; the engine's own toast look (#alto-edit-toast). */
#upd{position:fixed;left:50%;bottom:72px;z-index:6;
  transform:translateX(-50%) translateY(20px);padding:10px 16px;
  border-radius:12px;font-size:13px;background:var(--surface);
  color:var(--text);border:1px solid var(--border);
  box-shadow:0 10px 30px rgba(0,0,0,.18);opacity:0;pointer-events:none;
  transition:opacity .2s ease,transform .2s ease}
#upd.on{opacity:1;transform:translateX(-50%) translateY(0)}
@media (max-width:640px){#upd{bottom:calc(120px + env(safe-area-inset-bottom,0px))}}
"""

# Runs first inside the sandboxed frame, as a function source called with the
# shell's cfg. The frame's own origin is opaque, so the browser's storage would
# throw there; the page gets in-memory stand-ins instead, seeded from cfg, and
# its localStorage is handed back to the shell (debounced) to keep. Navigation
# goes to the shell as a message: the frame cannot reach window.parent.
_BRIDGE = """function(cfg){
  window.__altoQuery = cfg.hash ? { hash: cfg.hash } : undefined;
  function area(data, changed){
    var s = {
      getItem: function(k){ k = String(k); return Object.prototype.hasOwnProperty.call(data, k) ? data[k] : null; },
      setItem: function(k, v){ data[String(k)] = String(v); if(changed) changed(); },
      removeItem: function(k){ delete data[String(k)]; if(changed) changed(); },
      clear: function(){ for(var k in data) delete data[k]; if(changed) changed(); },
      key: function(i){ var ks = Object.keys(data); return i < ks.length ? ks[i] : null; }
    };
    Object.defineProperty(s, 'length', { get: function(){ return Object.keys(data).length; } });
    return s;
  }
  var data = {};
  try{ var d = JSON.parse(cfg.store || '{}'); if(d && typeof d === 'object') for(var k in d) if(typeof d[k] === 'string') data[k] = d[k]; }catch(e){}
  if(cfg.theme && !('alto-theme-v1' in data)) data['alto-theme-v1'] = String(cfg.theme);
  var t = null;
  function post(m){ try{ parent.postMessage(m, cfg.origin); }catch(e){} }
  function flush(){ if(t === null) return; clearTimeout(t); t = null; post({ t: 'store', v: JSON.stringify(data) }); }
  function keep(){
    clearTimeout(t);
    t = setTimeout(flush, 300);
  }
  try{ Object.defineProperty(window, 'localStorage', { value: area(data, keep), configurable: true }); }catch(e){}
  try{ Object.defineProperty(window, 'sessionStorage', { value: area({}, null), configurable: true }); }catch(e){}
  function go(u){ try{ parent.postMessage({ t: 'go', u: String(u) }, cfg.origin); }catch(e){} }
  // The page's own shim assigns __altoGo after this; that assignment is ignored.
  try{ Object.defineProperty(window, '__altoGo', { get: function(){ return go; }, set: function(){}, configurable: false }); }catch(e){}

  /* Live copy. The shell cannot see into this frame, so the frame tells it
     the two things it needs: "back on the main page" (html.detail-open went
     away), and, when asked, where the viewer stands, once they are not on a
     detail page, mid-gesture or typing. A newer copy then restores that. */
  var de = document.documentElement, was = false, asked = false, wait = null,
      pressed = false, lastAct = 0;
  try{ new MutationObserver(function(){
    var on = de.classList.contains('detail-open');
    if(was && !on) post({ t: 'back' });
    was = on;
  }).observe(de, { attributes: true, attributeFilter: ['class'] }); }catch(e){}
  function act(){ lastAct = Date.now(); }
  ['pointerdown', 'touchstart', 'mousedown'].forEach(function(n){
    window.addEventListener(n, function(){ pressed = true; act(); }, true); });
  ['pointerup', 'pointercancel', 'touchend', 'touchcancel', 'mouseup'].forEach(function(n){
    window.addEventListener(n, function(){ pressed = false; act(); }, true); });
  ['wheel', 'touchmove', 'keydown', 'scroll'].forEach(function(n){
    window.addEventListener(n, act, { capture: true, passive: true }); });
  function busy(){
    if(de.classList.contains('detail-open')) return true;
    var a = document.activeElement;
    if(a && (a.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))) return true;
    return pressed || Date.now() - lastAct < 900;
  }
  var ID = /^[\\w-]{1,80}$/;
  function view(){
    var s = [], els = document.querySelectorAll('[id]');
    for(var i = 0; i < els.length && s.length < 40; i++){
      var el = els[i];
      if((el.scrollTop || el.scrollLeft) && ID.test(el.id)) s.push([el.id, el.scrollLeft, el.scrollTop]);
    }
    var f = window._focusedNodeId;
    return { s: s, x: window.scrollX || 0, y: window.scrollY || 0,
             f: (typeof f === 'string' && ID.test(f)) ? f : '' };
  }
  function reply(){
    clearTimeout(wait); wait = null;
    if(!asked) return;
    if(busy()){ wait = setTimeout(reply, 400); return; }
    asked = false;
    flush();
    post({ t: 'view', v: view() });
  }
  window.addEventListener('message', function(e){
    if(e.source !== parent) return;
    var m = e.data;
    if(m && m.t === 'ask'){ asked = true; reply(); }
  });

  // A newer copy: put the viewer back where they stood, then say so.
  var v = cfg.view;
  if(!v || typeof v !== 'object') return;
  function num(n){ return typeof n === 'number' && isFinite(n) ? n : 0; }
  function place(){
    (Array.isArray(v.s) ? v.s : []).forEach(function(r){
      if(!Array.isArray(r) || !ID.test(r[0])) return;
      var el = document.getElementById(r[0]);
      if(el){ el.scrollLeft = num(r[1]); el.scrollTop = num(r[2]); }
    });
    try{ window.scrollTo(num(v.x), num(v.y)); }catch(e){}
  }
  var tries = 0;
  function settle(){
    // The timeline engine fills _unitBarYRanges at the end of its layout;
    // other formats are ready at load.
    var r = window._unitBarYRanges;
    if(Array.isArray(r) && !r.length && ++tries < 50){ setTimeout(settle, 100); return; }
    place();
    setTimeout(function(){
      place();
      var f = typeof v.f === 'string' && ID.test(v.f) ? v.f : '';
      if(f && typeof window.enterFocus === 'function' && document.getElementById('node-' + f)){
        try{ window.enterFocus(f); }catch(e){}
        setTimeout(function(){ post({ t: 'ready' }); }, 750);
      } else setTimeout(function(){ place(); post({ t: 'ready' }); }, 250);
    }, 350);
  }
  window.addEventListener('load', function(){ setTimeout(settle, 200); });
}"""

_JS = """
(function(){
  var BRIDGE = __BRIDGE__;
  // Which share is this? Only the URL knows, and the URL is the capability.
  var KEY = (location.pathname.replace(/\\/+$/, '').split('/').pop() || '');
  var gate = document.getElementById('gate'),
      body = document.getElementById('gate-body'),
      stage = document.getElementById('stage');
  var MANIFEST = null;

  function show(h){ body.innerHTML = h; }
  function waiting(msg, head){
    show('<h1>' + (head || 'Shared') + '</h1><p>' + msg + '</p>');
  }

  // The shared page is someone else's HTML, so it runs in a sandboxed frame
  // (sandbox="allow-scripts", no allow-same-origin): an opaque origin with
  // no access to this site's storage, cookies, IndexedDB or this window.
  // What it needs from here is handed over at render time, and the two
  // things it can ask for (navigate, keep its own storage) arrive as
  // messages checked below.
  //
  // #find=<node> from the owner's homepage search: a srcdoc frame has no hash
  // of its own, so hand it to the page's __altoHash() through __altoQuery.
  var HANDOFF = location.hash || '';
  var lastHtml = '';
  // A reader's highlights in a share live under ONE key per share, written
  // only by the message handler below; the frame can never name any other.
  var STORE_KEY = 'alto-share-v1:' + KEY, STORE_CAP = 400000;
  function stored(){
    try{ var v = localStorage.getItem(STORE_KEY) || '{}'; JSON.parse(v); return v; }
    catch(e){ return '{}'; }
  }
  function theme(){
    try{ return localStorage.getItem('alto-theme-v1') || ''; }catch(e){ return ''; }
  }
  function booted(pageHtml, cfg){
    var boot = '<script>(' + BRIDGE + ')(' +
      JSON.stringify(cfg).replace(/</g, '\\\\u003c') + ');<\\/script>';
    var i = pageHtml.indexOf('<head>');
    return i >= 0 ? pageHtml.slice(0, i + 6) + boot + pageHtml.slice(i + 6)
                  : boot + pageHtml;
  }
  function render(pageHtml, d, key){
    gate.classList.add('off');
    stage.classList.add('on');
    lastHtml = pageHtml;
    CUR = key || ''; STAMP = stamp(d); want = null; dropNext();
    var cfg = { hash: HANDOFF, store: stored(), theme: theme(), origin: location.origin };
    HANDOFF = '';
    try{ history.replaceState(null, '', location.pathname + location.search); }catch(e){}
    stage.srcdoc = booted(pageHtml, cfg);
    // Already kept by this account? Give the homepage its colours and search
    // terms. Does nothing for a share that was never saved.
    var c = window.AltoCloud;
    if(c && c.user && c.refreshShared) c.refreshShared(KEY, lastHtml).catch(function(){});
  }

  /* ── the owner's updates ─────────────────────────────────────────────────
     A share is a snapshot the OWNER moves (sharePush). A viewer who keeps it
     open picks the move up when they come back to the main page from a
     detail page, or back to the tab (at most once a minute). The check reads
     shares/{key}, the one document this shell already reads, and nothing
     else; it writes nothing. A copy no newer than the one on screen, a
     revoked share or a refused read all leave the page exactly as it is. */
  var CUR = '', STAMP = 0, checking = false, lastBack = 0, lastVis = 0,
      want = null, next = null, nextTimer = null, swaps = 0;
  function stamp(d){
    var u = d && d.updatedAt;
    if(!u) return 0;
    if(typeof u === 'number') return u;
    if(typeof u.toMillis === 'function') return u.toMillis();
    if(typeof u.seconds === 'number') return u.seconds * 1000 + Math.floor((u.nanoseconds || 0) / 1e6);
    var t = Date.parse(u); return isFinite(t) ? t : 0;
  }
  function check(why){
    var c = window.AltoCloud;
    if(!CUR || checking || want || !stage.classList.contains('on') || !c || !c.getShare) return;
    var now = Date.now();
    if(why === 'vis'){ if(now - lastVis < 60000) return; lastVis = now; }
    else { if(now - lastBack < 10000) return; lastBack = now; }
    checking = true;
    var key = CUR;
    c.getShare(key).then(function(d){
      checking = false;
      if(key !== CUR || !d || d.kind === 'project' || typeof d.html !== 'string' || !d.html) return;
      var s = stamp(d);
      if(!(s > STAMP)) return;
      want = { key: key, html: d.html, s: s };
      swaps = 0;
      ask();
    }).catch(function(){ checking = false; });
  }
  // The frame's origin is opaque, so '*' is the only address it has. The
  // message carries nothing but the question.
  function ask(){ try{ stage.contentWindow.postMessage({ t: 'ask' }, '*'); }catch(e){} }
  function dropNext(){
    clearTimeout(nextTimer); nextTimer = null;
    if(next && next.parentNode) next.parentNode.removeChild(next);
    next = null;
  }
  function loadNext(v){
    dropNext();
    if(!want || want.key !== CUR || ++swaps > 4){ want = null; return; }
    var f = document.createElement('iframe');
    f.title = 'Alto';
    f.setAttribute('sandbox', 'allow-scripts');
    f.setAttribute('allow', 'clipboard-write; web-share');
    f.className = 'next';
    f._v = JSON.stringify(v);
    f._ready = false;
    f._store = stored();
    var cfg = { hash: '', store: f._store, theme: theme(), origin: location.origin, view: v };
    f.srcdoc = booted(want.html, cfg);
    stage.parentNode.insertBefore(f, stage);
    next = f;
    // A page that never says it is ready never replaces the one on screen.
    nextTimer = setTimeout(function(){ dropNext(); want = null; }, 15000);
  }
  function swapIn(){
    var old = stage, f = next;
    clearTimeout(nextTimer); nextTimer = null; next = null;
    old.id = '';
    f.className = 'on';
    f.id = 'stage';
    stage = f;
    if(old.parentNode) old.parentNode.removeChild(old);
    lastHtml = want.html; STAMP = want.s; want = null;
    toast();
  }
  var upd = null, updT = null;
  function toast(){
    if(!upd){
      upd = document.createElement('div');
      upd.id = 'upd';
      upd.setAttribute('role', 'status');
      upd.textContent = 'Updated';
      document.body.appendChild(upd);
    }
    clearTimeout(updT);
    void upd.offsetWidth;
    upd.classList.add('on');
    updT = setTimeout(function(){ upd.classList.remove('on'); }, 2000);
  }
  document.addEventListener('visibilitychange', function(){
    if(document.visibilityState === 'visible') check('vis');
  });

  window.addEventListener('message', function(e){
    // The newer copy loading underneath may say one thing: it is ready.
    if(next && next.contentWindow && e.source === next.contentWindow){
      if(e.data && e.data.t === 'ready' && !next._ready){ next._ready = true; ask(); }
      return;
    }
    // Only the frame this shell rendered; its origin is opaque ("null").
    if(!stage.contentWindow || e.source !== stage.contentWindow) return;
    var m = e.data;
    if(!m || typeof m !== 'object') return;
    if(m.t === 'back') check('back');
    else if(m.t === 'view' && m.v && typeof m.v === 'object' && want){
      // Swap only if the viewer still stands where the new copy was set up,
      // with the same highlights; else set it up again from what is now.
      if(next && next._ready && JSON.stringify(m.v) === next._v && stored() === next._store) swapIn();
      else if(!next || next._ready) loadNext(m.v);
    }
    else if(m.t === 'go' && typeof m.u === 'string') window.__altoSwap(m.u);
    else if(m.t === 'store' && typeof m.v === 'string' && m.v.length <= STORE_CAP){
      try{ JSON.parse(m.v); localStorage.setItem(STORE_KEY, m.v); }catch(err){}
    }
  });

  function unrender(){
    CUR = ''; want = null; dropNext();
    stage.classList.remove('on');
    stage.srcdoc = '';
    gate.classList.remove('off');
  }

  // The framed page routes its brand links through __altoGo, which calls this.
  // A project share goes back to its own list; a single timeline has nowhere
  // else to be, so it stays exactly where it is rather than navigating to a
  // homepage that is not the recipient's and would tell them nothing.
  window.__altoSwap = function(url){
    if(!/^\\.?\\/?index\\.html/.test(String(url||''))) return;
    if(MANIFEST){ unrender(); chooser(MANIFEST); }
  };

  function chooser(man){
    MANIFEST = man;
    hidePill();
    var items = man.items || [];
    var h = '<h1>' + esc(man.title || 'Shared project') + '</h1>' +
            '<p>' + items.length +
            ' shared with you. No account needed.</p>';
    items.forEach(function(it, i){
      h += '<button class="item" data-i="' + i + '"><b>' + esc(it.title || 'Untitled') +
           '</b><span>Open</span></button>';
    });
    h += saveBlock();
    show(h);
    Array.prototype.forEach.call(body.querySelectorAll('.item'), function(b){
      b.onclick = function(){ openItem(items[+b.dataset.i]); };
    });
    wireSave(man.title || '');
  }

  function openItem(it){
    if(!it || !it.shareKey) return;
    waiting('Opening\\u2026');
    window.AltoCloud.getShare(it.shareKey).then(function(d){
      if(d && d.html){ render(d.html, d, it.shareKey); savePill((MANIFEST && MANIFEST.title) || ''); }
      else waiting('That is no longer shared.');
    }).catch(function(){ waiting('That is no longer shared.'); });
  }

  function esc(s){
    return String(s == null ? '' : s).replace(/[&<>"']/g, function(c){
      return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#x27;'})[c];
    });
  }

  /* ── keeping a share ───────────────────────────────────────────────────────
     Signing in is never required to READ a share. It is offered only so a
     recipient can keep it: we store a reference in their own account, never a
     copy, so that revoking the share actually revokes it. */
  function saveBlock(){
    var c = window.AltoCloud;
    if(!c || !c.enabled) return '';
    return '<button id="save">Save to my Alto</button>' +
           '<p class="muted" id="save-note"></p>';
  }

  // A single-timeline share replaces the card with the timeline, so the card's
  // save button is gone the moment there is anything to save. Without this the
  // whole "keep what someone sent you" path is unreachable for the only kind
  // of share that exists.
  var pill = null;
  function savePill(title){
    var c = window.AltoCloud;
    if(!c || !c.enabled) return;
    if(!pill){
      pill = document.createElement('button');
      pill.id = 'pill';
      document.body.appendChild(pill);
    }
    pill.className = 'on';
    pill.disabled = false;
    // renderAccount re-reads this to rewrite the label once sign-in resolves.
    pill.dataset.t = title || '';
    pill.textContent = c.user ? 'Save to my Alto' : 'Sign in to save this';
    pill.onclick = function(){
      pill.disabled = true;
      if(!c.user){
        c.signIn().catch(function(){ pill.disabled = false; });
        return;
      }
      pill.textContent = 'Saving\u2026';
      c.saveShare(KEY, title, lastHtml).then(function(){
        pill.textContent = 'Saved to your Alto \u2713';
        setTimeout(function(){ pill.classList.remove('on'); }, 2600);
      }).catch(function(){
        pill.disabled = false;
        pill.textContent = 'Could not save \u2014 try again';
      });
    };
  }
  function hidePill(){ if(pill) pill.classList.remove('on'); }

  function wireSave(title){
    var btn = document.getElementById('save');
    if(!btn) return;
    var c = window.AltoCloud, note = document.getElementById('save-note');
    if(!c.user){
      btn.textContent = 'Sign in to save this to your Alto';
      btn.onclick = function(){
        btn.disabled = true;
        c.signIn().catch(function(e){
          btn.disabled = false;
          if(e && e.code === 'auth/popup-closed-by-user') return;
          note.textContent = 'Sign-in did not complete' +
            ((e && e.code) ? ' (' + e.code + ')' : '') + '. Please try again.';
        });
      };
      return;
    }
    btn.onclick = function(){
      btn.disabled = true;
      note.textContent = 'Saving\\u2026';
      c.saveShare(KEY, title, lastHtml).then(function(){
        note.textContent = 'Saved. It is on your Alto homepage now.';
      }).catch(function(e){
        btn.disabled = false;
        note.textContent = 'Could not save: ' + ((e && e.message) || e);
      });
    };
  }

  function open(){
    if(!KEY){ waiting('Not found.'); return; }
    waiting('Opening\\u2026');
    window.AltoCloud.getShare(KEY).then(function(d){
      if(!d){ waiting('This link is not shared any more.'); return; }
      if(d.kind === 'project'){ chooser(d); return; }
      if(d.html){
        render(d.html, d, KEY);
        savePill(d.title || '');
        return;
      }
      waiting('This link is not shared any more.');
    }).catch(function(){
      // A rules refusal and a missing document look the same on purpose.
      waiting('This link is not shared any more.');
    });
  }

  // Unlike the private shell this does NOT wait to know who you are: a share
  // is readable signed out, and gating the first paint on an auth round-trip
  // would make every recipient stare at "checking your account" for no reason.
  window.renderAccount = function(){
    // Re-offer the save control once sign-in resolves, without disturbing a
    // timeline already on screen.
    if(stage.classList.contains('on')){
      if(pill && pill.classList.contains('on')) savePill(pill.dataset.t || '');
      var c = window.AltoCloud;
      if(lastHtml && c && c.user && c.refreshShared)
        c.refreshShared(KEY, lastHtml).catch(function(){});
      return;
    }
    if(MANIFEST) chooser(MANIFEST);
  };

  function start(){
    var c = window.AltoCloud;
    if(!c || !c.enabled){
      waiting('This link cannot be opened here: the site it came from has no ' +
              'sign-in configured, so there is nowhere to read it from.');
      return;
    }
    open();
  }

  waiting('Opening\\u2026');
  window.addEventListener('load', function(){ setTimeout(start, 250); });
})();
"""


def shell(cloud_version: str = "") -> str:
    """Return the public share shell. Identical for every share.

    `cloud_version` busts a stale browser cache entry for alto-cloud.js; see
    private_shell.shell(), which takes it for the same reason.
    """
    src = "/alto-cloud.js" + (f"?v={cloud_version}" if cloud_version else "")
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, '
        'viewport-fit=cover">\n'
        '<meta name="robots" content="noindex, nofollow">\n'
        f'{meta_tag()}\n'
        '<title>Alto</title>\n'
        f'<style>{_CSS}</style>\n'
        '</head><body>\n'
        '<iframe id="stage" title="Alto" sandbox="allow-scripts" '
        'allow="clipboard-write; web-share"></iframe>\n'
        '<div id="gate"><div class="card" id="gate-body"></div></div>\n'
        f'<script>{_JS.replace("__BRIDGE__", _BRIDGE)}</script>\n'
        f'<script type="module" src="{src}"></script>\n'
        '</body></html>\n'
    )
