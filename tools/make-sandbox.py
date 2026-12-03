#!/usr/bin/env python3
"""Build a sandbox copy for people who want to try it.

Reads the live app and writes demo/index.html: the same app with the Firebase
layer swapped for one backed by this browser's own storage. It cannot reach
Eric's database because it has no database to reach -- no project, no keys, no
network calls. Whoever opens it gets their own private copy that lives on their
device, with a few sample shows already in it so there is something to play with.

Run:  python3 tools/make-sandbox.py index.html demo/index.html
"""
import json, re, sys

SHIM = '''/* ============ the sandbox store ============ */
// This build has no Firebase. Every read and write below goes to this browser
// and nowhere else, which is the whole point: somebody trying the app out can
// file, merge and delete whatever they like without touching anyone's log,
// because there is no shared log here to touch.
const SANDBOX = "isawthat:sandbox";
let MEM = {};
try { MEM = JSON.parse(localStorage.getItem(SANDBOX) || "{}"); } catch { MEM = {}; }
const watchers = [];
function flush(){
  try { localStorage.setItem(SANDBOX, JSON.stringify(MEM)); } catch {}
  watchers.slice().forEach(w => w());
}
function kids(prefix){
  return Object.keys(MEM).filter(k =>
    k.startsWith(prefix + "/") && k.slice(prefix.length + 1).indexOf("/") === -1);
}
function snapOf(ref){
  if(ref.__col) return { docs: kids(ref.__p).map(k => ({ id: k.split("/").pop(), data: () => MEM[k] })),
                         metadata: { hasPendingWrites: false } };
  const v = MEM[ref.__p];
  return { exists: () => !!v, data: () => v || {}, metadata: { hasPendingWrites: false } };
}

function initializeApp(){ return {}; }
function getAuth(){ return {}; }
class GoogleAuthProvider {}
async function signInWithPopup(){ return {}; }
async function signOut(){ return {}; }
function onAuthStateChanged(_a, cb){
  cb({ uid: "sandbox", email: "you@example.com", displayName: "You" });
  return () => {};
}
function initializeFirestore(){ return {}; }
function getFirestore(){ return {}; }
function persistentLocalCache(){ return {}; }
function persistentMultipleTabManager(){ return {}; }
function collection(_db, ...p){ return { __p: p.join("/"), __col: true }; }
function doc(_db, ...p){ return { __p: p.join("/") }; }
async function getDocs(ref){
  const s = snapOf(ref);
  return { docs: s.docs, forEach: f => s.docs.forEach(f), size: s.docs.length, empty: !s.docs.length };
}
async function setDoc(ref, obj, opts){
  MEM[ref.__p] = (opts && opts.merge) ? Object.assign({}, MEM[ref.__p] || {}, obj) : obj;
  flush();
}
function writeBatch(){
  const ops = [];
  return {
    set(ref, obj, opts){ ops.push(["set", ref, obj, opts]); return this; },
    delete(ref){ ops.push(["del", ref]); return this; },
    async commit(){
      ops.forEach(o => {
        if(o[0] === "set") MEM[o[1].__p] = (o[3] && o[3].merge)
          ? Object.assign({}, MEM[o[1].__p] || {}, o[2]) : o[2];
        else delete MEM[o[1].__p];
      });
      flush();
    }
  };
}
function onSnapshot(ref, a, b){
  const next = typeof a === "function" ? a : b;
  const emit = () => next(snapOf(ref));
  watchers.push(emit);
  setTimeout(emit, 0);
  return () => { const i = watchers.indexOf(emit); if(i >= 0) watchers.splice(i, 1); };
}

// A few shows to open on, so the log, the statistics and the duplicate finder
// all have something to show. Seeded once; clearing the sandbox brings them back.
function seedSandbox(SEED){
  if(Object.keys(MEM).some(k => k.startsWith("shows/"))) return;
  SEED.forEach(r => { MEM["shows/" + r.id] = r; });
  flush();
}

'''

BANNER = '''  head += '<div class="notice" style="border-color:var(--brass)"><div class="row"><span>'
    + '<b>Sandbox.</b> Saved in this browser only \\u2014 nothing is shared or sent anywhere, so add, '
    + 'merge and delete freely. Photograph a programme and it will read it; a few a day are on the house.'
    + '</span><button class="btn sm ghost" data-act="resetsandbox">Start over</button></div></div>';
'''

SEED = [
    dict(id="demo1", title="Rhinoceros", kind="Theatre", venue="A.C.T. Geary/Rembe", city="San Francisco",
         company="American Conservatory Theater", director="Frank Galati",
         dateSeen="2019-06-11", datePrecision="day",
         cast=[{"actor": "David Breitbarth", "role": "Jean"}, {"actor": "Matt DeCaro", "role": "Berenger"},
               {"actor": "Rona Figueroa", "role": "Daisy"}],
         understudies=[], notes="Front mezzanine.",
         impressions="The slow turn of the crowd was the whole evening. Funnier than I expected, and worse.",
         addedByName="You"),
    dict(id="demo2", title="La Boheme", kind="Opera", venue="War Memorial Opera House", city="San Francisco",
         company="San Francisco Opera", director="John Caird", dateSeen="2025-06-21", datePrecision="day",
         cast=[{"actor": "Pene Pati", "role": "Rodolfo"}, {"actor": "Karen Chia-ling Ho", "role": "Mimi"}],
         understudies=[], notes="", impressions="", addedByName="You"),
    dict(id="demo3", title="La Boheme", kind="Opera", venue="War Memorial Opera House", city="San Francisco",
         company="San Francisco Opera", director="", dateSeen="2017-11-18", datePrecision="day",
         cast=[{"actor": "Erika Grimaldi", "role": "Mimi"}], understudies=[], notes="",
         impressions="", addedByName="You"),
    dict(id="demo4", title="Hamilton", kind="Musical", venue="Orpheum Theatre", city="San Francisco",
         company="", director="Thomas Kail", dateSeen="2017-03-25", datePrecision="day",
         cast=[{"actor": "Michael Luwoye", "role": "Hamilton"}, {"actor": "Joshua Henry", "role": "Burr"}],
         understudies=[{"actor": "Amber Iman", "role": "Angelica"}], notes="Understudy on for Angelica.",
         impressions="", addedByName="You"),
    dict(id="demo5", title="Twelfth Night", kind="Theatre", venue="A.C.T. Strand", city="San Francisco",
         company="", director="", dateSeen="2022-04", datePrecision="month",
         dateInfo="Programme gave April 2022 only",
         cast=[], understudies=[], notes="", impressions="", addedByName="You"),
    dict(id="demo6", title="Twelfth Night", kind="Theatre", venue="", city="San Francisco",
         company="", director="Carey Perloff", dateSeen="2022-05-07", datePrecision="day",
         cast=[{"actor": "Sarah Nina Hayon", "role": "Viola"}], understudies=[],
         notes="Imported from calendar", impressions="", addedByName="You"),
    dict(id="demo7", title="Blue Note Tribute", kind="Jazz", venue="SFJAZZ Center", city="San Francisco",
         company="SFJAZZ", director="", dateSeen="2024-02-09", datePrecision="day",
         cast=[{"actor": "Ambrose Akinmusire", "role": "trumpet"}], understudies=[], notes="",
         impressions="Second set was better than the first. Worth saying so.", addedByName="You"),
]


def build(src_path, out_path, proxy=None):
    s = open(src_path).read()

    # 1. the three Firebase imports become a store that lives in the browser
    imports = re.search(
        r'import \{ initializeApp \}.*?firebase-firestore\.js";\n', s, re.S)
    assert imports, "imports"
    s = s[:imports.start()] + SHIM + s[imports.end():]

    # 2. no project to point at
    cfg = re.search(r'^const CONFIG = \{.*?^\};', s, re.S | re.M)
    assert cfg, "config"
    s = s[:cfg.start()] + 'const CONFIG = { firebase: { projectId: "sandbox", apiKey: "none" } };  // nothing to reach: the store above is local' + s[cfg.end():]

    # 3. seed, once the helpers above exist
    old = "const BUILD = "
    assert old in s, "build const"
    s = s.replace(old, "seedSandbox(" + json.dumps(SEED, indent=0).replace("\n", "") + ");\n" + old, 1)

    # 4. say what this is, every screen
    old = "  if(S.dead){\n"
    assert old in s, "banner anchor"
    s = s.replace(old, BANNER + old, 1)

    # 5. the colophon should not claim to be shared
    old = """    + '<span>shared log</span>'"""
    assert old in s, "colophon"
    s = s.replace(old, """    + '<span>sandbox</span>'""");

    # 6. and nor should the rest of the copy
    s = s.replace("Remove this show from the shared log?", "Remove this show?")
    s = s.replace("\\nIt disappears for both of you.", "")
    s = s.replace("That change did not reach the shared log \\u2014 ", "That change did not save \\u2014 ")
    s = s.replace("A shared log of every show you have seen. Sign in to open it.",
                  "A log of every show you have seen.")
    s = s.replace("No key saved yet \u2014 scanning is off, but typing shows in works.",
                  "No key needed \u2014 a few programme reads a day are on the house. Add your own key to scan without limit.")

    # 7. scanning goes through the proxy, which holds the key
    old = '''async function readProgram(images){
  const key = apiKey();
  if(!key) throw new Error("Add a Claude API key in Season \u2192 Settings, or type the show in by hand.");'''
    assert old in s, "readProgram"
    s = s.replace(old, '''// The sandbox can read programmes without anybody setting up an account: the
// request goes to a small proxy that holds the key and rations it. Anyone who
// puts their own key in under Season talks to Anthropic directly instead, and
// is not rationed.
const SCAN_PROXY = "PASTE-YOUR-WORKER-URL-HERE";   // see tools/scan-proxy-setup.md

async function readProgram(images){
  const key = apiKey();''')

    old = '''  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method:"POST",
    headers:{ "Content-Type":"application/json", "x-api-key":key, "anthropic-version":"2023-06-01",
      "anthropic-dangerous-direct-browser-access":"true" },
    body: JSON.stringify({ model:apiModel(), max_tokens:8000, messages:[{ role:"user", content }] })
  });'''
    assert old in s, "scan fetch"
    s = s.replace(old, '''  const res = key
    ? await fetch("https://api.anthropic.com/v1/messages", {
        method:"POST",
        headers:{ "Content-Type":"application/json", "x-api-key":key, "anthropic-version":"2023-06-01",
          "anthropic-dangerous-direct-browser-access":"true" },
        body: JSON.stringify({ model:apiModel(), max_tokens:8000, messages:[{ role:"user", content }] })
      })
    : await fetch(SCAN_PROXY, {
        method:"POST",
        headers:{ "Content-Type":"application/json" },
        body: JSON.stringify({ max_tokens:8000, messages:[{ role:"user", content }] })
      });''')

    # the proxy speaks in sentences; show them rather than a status code
    old = '''    throw new Error(res.status===401 ? "That Claude API key was refused. Check it in Season \u2192 Settings."
      : res.status===402 ? "The Claude account needs credits \u2014 add them in the Claude Console."
      : "The reader could not reach Claude (" + res.status + "). " + t.slice(0,120));'''
    assert old in s, "scan errors"
    s = s.replace(old, '''    let said = "";
    try { said = (JSON.parse(t).error || {}).message || ""; } catch {}
    throw new Error(said ? said
      : res.status===401 ? "That Claude API key was refused. Check it in Season \u2192 Settings."
      : res.status===402 ? "The Claude account needs credits \u2014 add them in the Claude Console."
      : "The reader could not reach Claude (" + res.status + ").");''')

    # the classifier is a second, smaller call; leave it to people with their own key
    s = s.replace('Classifying uses the Claude API key \u2014 add one in Settings below.',
                  'Sorting by kind uses your own Claude API key \u2014 add one in Settings below.')

    # 8. starting over, and no sign-out to offer
    old = '  if(act==="signout"){ await signOut(auth); return; }'
    assert old in s, "signout"
    s = s.replace(old, '''  if(act==="resetsandbox"){
    return ask("Start over?", "Clears everything you have added here and puts the sample shows back. "
      + "It only affects this browser.", "Start over", () => {
        try { localStorage.removeItem(SANDBOX); } catch {}
        location.reload();
      });
  }''')
    s = s.replace("""    + '<button class="btn ghost" style="max-width:260px;margin:0 auto" data-act="signout">Sign out</button></div>';""",
                  "    + '</div>';")
    s = s.replace("""    + '<button class="btn ghost" data-act="signout">Sign out</button></div>';""",
                  "    + '</div>';")

    # 9. a way to get a real one
    old = """  h += '<div class="hr"></div><div class="eyebrow">Restore into the shared log</div>'"""
    assert old in s, "restore heading"
    s = s.replace(old, """  h += '<div class="hr"></div><div class="eyebrow">Want one of your own?</div>'
    + '<p class="small muted">This sandbox forgets nothing, but it also shares nothing \\u2014 it lives in '
    + 'this browser only. A real copy syncs between your phone and your laptop, and with anyone you invite. '
    + 'It takes about fifteen minutes to set up and costs nothing; ask Eric for the guide.</p>'
    + '<div class="hr"></div><div class="eyebrow">Restore from a backup</div>'""")

    s = re.sub(r'const BUILD = "v(\d+)";', lambda m: 'const BUILD = "v%s sandbox";' % m.group(1), s)

    if proxy:
        s = s.replace('"PASTE-YOUR-WORKER-URL-HERE"', '"' + proxy + '"')
    open(out_path, "w").write(s)
    assert "gstatic.com/firebasejs" not in s, "a Firebase import survived"
    assert "i-saw-that-69d03" not in s, "the project id survived"
    assert "AIzaSy" not in s, "an API key survived"
    print(f"  wrote {out_path}: no Firebase, no project, no keys, {len(SEED)} sample shows")
    print("  scan proxy: " + (proxy if proxy else "NOT SET \u2014 rerun with the Worker URL as the third argument"))


build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
