// Eric makes a log and an invitation; Janine signs in and redeems it.
// The stubbed Firestore enforces the real rules for invites and memberships,
// including that a batch/get cannot see writes that have not happened yet.
const { chromium } = require('playwright'); const fs = require('fs');
const APP=`export function initializeApp(){return{}}`;
const AUTH=`
let CB=null;
globalThis.__becomes=(u)=>{ if(CB) CB(u); };
export function getAuth(){return{}}
export class GoogleAuthProvider{} export async function signInWithPopup(){}
export async function signOut(){ if(CB) CB(null); }
export function onAuthStateChanged(a,cb){ CB=cb; cb(globalThis.__who||null); return()=>{} }`;
const FS=`
const S=globalThis.__S=globalThis.__S||{};
globalThis.__writes=[];
const me=()=>(globalThis.__who||{}).uid;
export function initializeFirestore(){return{}} export function getFirestore(){return{}}
export function persistentLocalCache(){return{}} export function persistentMultipleTabManager(){return{}}
export function collection(d,...p){return{__p:p.join("/"),__col:true}}
export function doc(d,...p){return{__p:p.join("/")}}
export function query(r){return r} export function where(){return{}} export function limit(){return{}}
export function arrayUnion(...v){return v} export function arrayRemove(...v){return v}
// v49 confirms the copy reached the server rather than trusting the local cache
export async function waitForPendingWrites(){}
export async function getCountFromServer(c){ const n=(await getDocs(c)).docs.length; return { data:()=>({count:n}) } }
export function updateDoc(){return Promise.resolve()} export function serverTimestamp(){return 0}
export function orderBy(){return{}}
function deny(why){ throw Object.assign(new Error("Missing or insufficient permissions. ["+why+"]"),{code:"permission-denied"}); }
function rules(path, data, merged){
  const uid=(globalThis.__who||{}).uid;
  let m=/^invites\\/(.+)$/.exec(path);
  if(m){ const cur=S[path];
    if(cur){ // update: only an unclaimed, unexpired code, in your own name, same log
      if(cur.usedBy!=null) deny("invite already claimed");
      if(merged.usedBy!==uid) deny("claiming in someone else's name");
      if(merged.logId!==cur.logId) deny("invite re-pointed at another log");
      if(!(cur.expiresAt>Date.now())) deny("invite expired");
    }
    return; }
  m=/^logs\\/([^/]+)\\/members\\/(.+)$/.exec(path);
  if(m){ const logId=m[1], who=m[2];
    if(who!==uid) deny("enrolling somebody else");
    if(merged.uid!==uid) deny("uid mismatch");
    const log=S["logs/"+logId];
    const founder = log && log.createdBy===uid;
    const code = merged.viaCode;
    const inv = code ? S["invites/"+code] : null;
    const redeemed = !!(inv && inv.logId===logId && inv.usedBy===uid);
    if(!founder && !redeemed) deny("neither founder nor a claimed invite");
  }
}
const watchers=[]; const fire=()=>watchers.slice().forEach(w=>w());
export async function getDoc(r){const v=S[r.__p];return{exists:()=>!!v,data:()=>v||{}}}
export async function getDocs(r){ if(r.__p==="shows") deny("legacy");
const k=Object.keys(S).filter(x=>x.startsWith(r.__p+"/")&&x.slice(r.__p.length+1).indexOf("/")===-1);
const d=k.map(x=>({id:x.split("/").pop(),data:()=>S[x]}));return{docs:d,forEach:f=>d.forEach(f),size:d.length,empty:!d.length}}
export async function setDoc(r,o,opt){ const merged=(opt&&opt.merge)?Object.assign({},S[r.__p]||{},o):o;
  rules(r.__p,o,merged); S[r.__p]=merged; globalThis.__writes.push(r.__p); fire(); }
export async function deleteDoc(r){delete S[r.__p];fire()}
export function writeBatch(){const ops=[];return{set(r,o,opt){ops.push([r,o,opt]);return this},delete(r){ops.push([r,null]);return this},
async commit(){ ops.forEach(([r,o,opt])=>{ if(o!==null){const mg=(opt&&opt.merge)?Object.assign({},S[r.__p]||{},o):o; rules(r.__p,o,mg);} });
  ops.forEach(([r,o,opt])=>{ if(o===null) delete S[r.__p]; else { S[r.__p]=(opt&&opt.merge)?Object.assign({},S[r.__p]||{},o):o; globalThis.__writes.push(r.__p);} }); fire(); }}}
export function onSnapshot(r,a,b){const n=typeof a==="function"?a:b;
const emit=()=>{ if(r.__col){const k=Object.keys(S).filter(x=>x.startsWith(r.__p+"/")&&x.slice(r.__p.length+1).indexOf("/")===-1);
n({docs:k.map(x=>({id:x.split("/").pop(),data:()=>S[x]})),metadata:{hasPendingWrites:false}})}
else{const v=S[r.__p];n({exists:()=>!!v,data:()=>v||{},metadata:{hasPendingWrites:false}})}};
watchers.push(emit); setTimeout(emit,5); return()=>{const i=watchers.indexOf(emit);if(i>=0)watchers.splice(i,1)}}`;

(async()=>{
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:430,height:1000}});
  await p.addInitScript(()=>{ globalThis.__who={uid:"eric",email:"ericpeterbrown@gmail.com",displayName:"Eric"}; });
  await p.route('**/firebasejs/**/firebase-app.js',r=>r.fulfill({contentType:'text/javascript',body:APP}));
  await p.route('**/firebasejs/**/firebase-auth.js',r=>r.fulfill({contentType:'text/javascript',body:AUTH}));
  await p.route('**/firebasejs/**/firebase-firestore.js',r=>r.fulfill({contentType:'text/javascript',body:FS}));
  await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({contentType:'text/css',body:''}));
  await p.route('https://local.test/beta',r=>r.fulfill({contentType:'text/html',body:fs.readFileSync('/home/claude/i-saw-that/index.html','utf8')}));
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  let bad=0; const ok=(g,l,got)=>{if(!g)bad++;console.log(`  ${g?"PASS":"FAIL"}  ${l}`+(g?"":`  -> ${JSON.stringify(got)}`))};

  await p.goto('https://local.test/beta'); await p.waitForTimeout(800);
  ok(errs.length===0,'boots clean',errs.join(' | '));

  // Eric starts a log
  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="Eric and Janine"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(700);
  ok(await p.$('[data-act="tab:season"]') !== null,'Eric is in his log');

  // and makes an invitation
  await p.click('[data-act="tab:share"]'); await p.waitForTimeout(400);
  ok(await p.$('[data-act="startinvite"]')!==null,'there is a way to make an invitation');
  // v60: an invitation names its recipient before the code exists
  await p.click('[data-act="startinvite"]'); await p.waitForTimeout(350);
  await p.evaluate(()=>{const i=document.querySelector('[data-field="inviteename"]');
    i.value="Janine"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="makeinvite"]'); await p.waitForTimeout(800);
  const code = await p.evaluate(()=>{const m=document.body.innerText.match(/\b[A-Z0-9]{5,8}\b/g)||[];
    return m.filter(x=>!/^(TEST|VERSION|STATS|BOTH)$/.test(x)).pop()||null;});
  ok(!!code,'and it shows a code',code);
  ok(await p.evaluate(()=>/Give Janine this code/.test(document.body.innerText)),
     'and says who it is for');

  // Janine signs in on her own phone
  await p.evaluate(()=>{ globalThis.__who={uid:"janine",email:"janinepaver@gmail.com",displayName:"Janine"};
    globalThis.__becomes(globalThis.__who); });
  await p.waitForTimeout(700);
  const sawWelcome = await p.evaluate(()=>!!document.querySelector('[data-field="joincode"]')
    || /invitation code/i.test(document.body.innerText));
  ok(sawWelcome,'Janine lands on the Welcome screen');

  // she opens the invitation line and enters the code
  const det = await p.$('details.adv'); if(det) await p.evaluate(()=>{const d=document.querySelector('details.adv'); if(d) d.open=true;});
  await p.waitForTimeout(200);
  await p.evaluate((c)=>{const i=document.querySelector('[data-field="joincode"]');
    i.value=c; i.dispatchEvent(new Event('input',{bubbles:true}));}, code);
  await p.click('[data-act="setupjoin"]'); await p.waitForTimeout(900);

  const joined = await p.evaluate(()=>({
    inApp: !!document.querySelector('[data-act="tab:season"]'),
    text: document.body.innerText.slice(0,300) }));
  ok(joined.inApp,'and she is in the log',joined.text);

  const state = await p.evaluate(()=>({
    members: Object.keys(globalThis.__S).filter(k=>/\/members\//.test(k)),
    janineLog: (globalThis.__S['users/janine']||{}).logId,
    ericLog: (globalThis.__S['users/eric']||{}).logId }));
  ok(state.members.length===2,'the log now has two members',state.members);
  ok(state.janineLog===state.ericLog,'both point at the same log',state);

  // the shared-log features should now be visible
  await p.click('[data-act="tab:add"]'); await p.waitForTimeout(250);
  await p.click('[data-act="manual"]'); await p.waitForTimeout(250);
  const whoRow = await p.$$('[data-act^="who:"]');
  ok(whoRow.length===2,'the Who saw it? row now offers both of them',whoRow.length);
  await p.evaluate(()=>{const t=document.querySelector('[data-field="title"]');
    t.value="A Night Out"; t.dispatchEvent(new Event('input',{bubbles:true}));});
  const sv = await p.evaluate(()=>[...document.querySelectorAll('[data-act]')].map(x=>x.getAttribute('data-act')).find(a=>/^save/.test(a)));
  await p.click('[data-act="'+sv+'"]'); await p.waitForTimeout(700);
  const chips = await p.evaluate(()=>document.body.innerText);
  ok(/Both\s*\d/.test(chips),'and the seen-by filter appears in the log',chips.slice(0,400));

  // and the code cannot be redeemed twice
  await p.evaluate(()=>{ globalThis.__who={uid:"stranger",email:"nope@example.com",displayName:"Nope"};
    globalThis.__becomes(globalThis.__who); });
  await p.waitForTimeout(600);
  await p.evaluate(()=>{const d=document.querySelector('details.adv'); if(d) d.open=true;});
  await p.evaluate((c)=>{const i=document.querySelector('[data-field="joincode"]');
    if(i){i.value=c; i.dispatchEvent(new Event('input',{bubbles:true}));}}, code);
  await p.click('[data-act="setupjoin"]'); await p.waitForTimeout(700);
  const blocked = await p.evaluate(()=>({ inApp: !!document.querySelector('[data-act="tab:season"]'),
    text: document.body.innerText }));
  ok(!blocked.inApp,'a used code does not let a third person in');
  ok(/already been used/i.test(blocked.text),'and says why',blocked.text.slice(0,250));

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
