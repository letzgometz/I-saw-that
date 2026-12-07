// A brand-new tester: signed in, no log. Does the Welcome screen appear,
// and can they actually create a log and file a show?
const { chromium } = require('playwright');
const fs = require('fs');

const STUB_APP = `export function initializeApp(){ return {name:"stub"}; }`;
const STUB_AUTH = `
export function getAuth(){ return {}; }
export class GoogleAuthProvider {}
export async function signInWithPopup(){}
export async function signOut(){}
export function onAuthStateChanged(a, cb){
  cb({ uid:"newbie", email:"stranger@example.com", displayName:"Pat" });
  return () => {};
}`;
const STUB_FS = `
globalThis.__store = globalThis.__store || {};
globalThis.__writes = [];
const S = globalThis.__store;
export function initializeFirestore(){ return {}; }
export function getFirestore(){ return {}; }
export function persistentLocalCache(){ return {}; }
export function persistentMultipleTabManager(){ return {}; }
export function collection(db, ...p){ return { __p:p.join("/"), __col:true }; }
export function doc(db, ...p){ return { __p:p.join("/") }; }
export function query(r){ return r; }
export function where(){ return {}; }
export function limit(){ return {}; }
export function arrayUnion(...v){ return v; }
export function arrayRemove(...v){ return v; }
// v49 confirms the copy reached the server rather than trusting the local cache
export async function waitForPendingWrites(){ }
export async function getCountFromServer(c){
  const n = (await getDocs(c)).docs.length;
  return { data: () => ({ count: n }) };
}
export function updateDoc(){ return Promise.resolve(); }
export function serverTimestamp(){ return Date.now(); }
export function orderBy(){ return {}; }
export async function getDoc(ref){ const v = S[ref.__p];
  return { exists:()=>!!v, data:()=>v||{} }; }
export async function getDocs(ref){
  // the legacy /shows read must be denied for an outsider, as the real rules do
  if (ref.__p === "shows") throw Object.assign(new Error("Missing or insufficient permissions."), {code:"permission-denied"});
  const keys = Object.keys(S).filter(k => k.startsWith(ref.__p+"/") && k.slice(ref.__p.length+1).indexOf("/")===-1);
  const docs = keys.map(k => ({ id:k.split("/").pop(), data:()=>S[k] }));
  return { docs, forEach:f=>docs.forEach(f), size:docs.length, empty:!docs.length };
}
function rules(path, data){
  // mirrors firestore.rules: enrolling yourself needs the log to exist already
  const m = /^logs\\/([^/]+)\\/members\\/(.+)$/.exec(path);
  if (m) {
    const log = S["logs/" + m[1]];
    const founded = log && log.createdBy === "newbie";
    const joined = data && typeof data.viaCode === "string";
    if (!founded && !joined)
      throw Object.assign(new Error("Missing or insufficient permissions."), {code:"permission-denied"});
  }
}
export async function setDoc(ref, o, opt){ rules(ref.__p, o);
  S[ref.__p] = (opt&&opt.merge)?Object.assign({},S[ref.__p]||{},o):o;
  globalThis.__writes.push(ref.__p); }
export async function deleteDoc(ref){ delete S[ref.__p]; }
export function writeBatch(){ const ops=[]; return {
  set(r,o,p){ ops.push(["s",r,o,p]); return this; }, delete(r){ ops.push(["d",r]); return this; },
  async commit(){
    // a batch is judged against the state BEFORE it, so rules cannot see its own writes
    ops.forEach(o=>{ if(o[0]==="s") rules(o[1].__p, o[2]); });
    ops.forEach(o=>{ if(o[0]==="s"){ S[o[1].__p]=(o[3]&&o[3].merge)?Object.assign({},S[o[1].__p]||{},o[2]):o[2]; globalThis.__writes.push(o[1].__p);} else delete S[o[1].__p]; }); } }; }
export function onSnapshot(ref, a, b){
  const next = typeof a==="function"?a:b;
  const emit = () => { if(ref.__col){ const keys=Object.keys(S).filter(k=>k.startsWith(ref.__p+"/")&&k.slice(ref.__p.length+1).indexOf("/")===-1);
      next({ docs:keys.map(k=>({id:k.split("/").pop(),data:()=>S[k]})), metadata:{hasPendingWrites:false} }); }
    else { const v=S[ref.__p]; next({ exists:()=>!!v, data:()=>v||{}, metadata:{hasPendingWrites:false} }); } };
  setTimeout(emit, 5); globalThis.__emit = (globalThis.__emit||[]).concat(emit); return ()=>{};
}`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.route('**/firebasejs/**/firebase-app.js', r => r.fulfill({contentType:'text/javascript', body:STUB_APP}));
  await page.route('**/firebasejs/**/firebase-auth.js', r => r.fulfill({contentType:'text/javascript', body:STUB_AUTH}));
  await page.route('**/firebasejs/**/firebase-firestore.js', r => r.fulfill({contentType:'text/javascript', body:STUB_FS}));
  await page.route('**/fonts.googleapis.com/**', r => r.fulfill({contentType:'text/css', body:''}));
  const html = fs.readFileSync('/home/claude/i-saw-that/index.html','utf8');
  await page.route('https://local.test/beta', r => r.fulfill({contentType:'text/html', body:html}));

  const errors = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('https://local.test/beta');
  await page.waitForTimeout(900);

  let bad = 0;
  const ok = (g,l,got) => { if(!g) bad++; console.log(`  ${g?"PASS":"FAIL"}  ${l}` + (g?"":`  -> ${JSON.stringify(got)}`)); };

  ok(errors.length === 0, 'boots with no JS error', errors.join(' | '));
  let txt = await page.evaluate(()=>document.body.innerText);
  ok(/I SAW THAT/i.test(txt), 'the wordmark is on the first screen', txt.slice(0,120));
  ok(/searchable record of every performance/.test(txt), 'and it says what the app is', txt.slice(0,200));
  ok(!/One-time setup|console\.firebase/.test(txt), 'NOT the connect-a-database instructions', txt.slice(0,200));
  ok(/Start your log/.test(txt), 'offered to start a log');
  ok(/invitation code/i.test(txt), 'joining with a code is still reachable');
  ok(!/existing archive/.test(txt), "not offered Eric's archive, which isn't theirs");

  await page.evaluate(()=>{ const i=document.querySelector('[data-field="logname"]');
    i.value="Pat's log"; i.dispatchEvent(new Event('input',{bubbles:true})); });
  await page.click('[data-act="setupcreate"]');
  await page.waitForTimeout(900);
  txt = await page.evaluate(()=>document.body.innerText);
  ok(/Add a show/.test(txt) && /Stats/.test(txt), 'creating a log lands them in the app', txt.slice(0,220));
  ok(!/Start your log/.test(txt), 'and does not sit silently on the first screen', txt.slice(0,220));
  const wrote = await page.evaluate(()=>globalThis.__writes);
  ok(wrote.some(p=>/^logs\/[^/]+$/.test(p)), 'the log document was written', wrote);
  ok(wrote.some(p=>/^logs\/[^/]+\/members\/newbie$/.test(p)), 'with them as a member', wrote);
  ok(wrote.some(p=>p==='users/newbie'), 'and remembered for next time', wrote);

  await page.click('[data-act="tab:add"]'); await page.waitForTimeout(200);
  await page.click('[data-act="manual"]'); await page.waitForTimeout(200);
  await page.evaluate(()=>{ const t=document.querySelector('[data-field="title"]');
    t.value="Waiting for Godot"; t.dispatchEvent(new Event('input',{bubbles:true})); });
  const save = await page.evaluate(()=>[...document.querySelectorAll('[data-act]')]
    .map(x=>x.getAttribute('data-act')).find(a=>/^save/.test(a)));
  await page.click('[data-act="'+save+'"]'); await page.waitForTimeout(700);
  const w2 = await page.evaluate(()=>globalThis.__writes);
  ok(w2.some(p=>/^logs\/[^/]+\/shows\//.test(p)), 'and they can file a show into their own log', w2.slice(-4));

  console.log(bad ? `\n${bad} FAILURES` : "\nall clear");
  await browser.close(); process.exit(bad?1:0);
})();
