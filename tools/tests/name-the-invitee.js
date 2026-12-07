// The inviter names the person they are inviting, so nobody ever appears under
// a Google handle -- not even for the minute between joining and renaming
// themselves. The name rides on the invitation and lands on the member doc.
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
export function arrayUnion(...v){return {__union:v}} export function arrayRemove(...v){return v}
function resolveUnions(prev, o){ const out={}; for(const k in o){ const v=o[k];
  if(v&&v.__union){ const had=(prev&&prev[k])||[]; out[k]=had.concat(v.__union.filter(x=>had.indexOf(x)<0)); }
  else out[k]=v; } return out; }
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
globalThis.__fire=fire;
export async function getDoc(r){const v=S[r.__p];return{exists:()=>!!v,data:()=>v||{}}}
export async function getDocs(r){ if(r.__p==="shows") deny("legacy");
const k=Object.keys(S).filter(x=>x.startsWith(r.__p+"/")&&x.slice(r.__p.length+1).indexOf("/")===-1);
const d=k.map(x=>({id:x.split("/").pop(),data:()=>S[x]}));return{docs:d,forEach:f=>d.forEach(f),size:d.length,empty:!d.length}}
export async function setDoc(r,o,opt){ const ro=resolveUnions(S[r.__p],o);
  const merged=(opt&&opt.merge)?Object.assign({},S[r.__p]||{},ro):ro;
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
  await p.addInitScript(()=>{ globalThis.__who={uid:"john",email:"john@example.com",displayName:"John"}; });
  await p.route('**/firebasejs/**/firebase-app.js',r=>r.fulfill({contentType:'text/javascript',body:APP}));
  await p.route('**/firebasejs/**/firebase-auth.js',r=>r.fulfill({contentType:'text/javascript',body:AUTH}));
  await p.route('**/firebasejs/**/firebase-firestore.js',r=>r.fulfill({contentType:'text/javascript',body:FS}));
  await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({contentType:'text/css',body:''}));
  await p.route('https://local.test/beta',r=>r.fulfill({contentType:'text/html',
    body:fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html','utf8')}));
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  let bad=0; const ok=(g,l,got)=>{if(!g)bad++;console.log(`  ${g?"PASS":"FAIL"}  ${l}`+(g?"":`  -> ${JSON.stringify(got)}`))};
  // v61: sharing, backups, joining and the account live on their own tab now
  const stats=async()=>{ await p.click('[data-act="tab:share"]'); await p.waitForTimeout(450); };

  await p.goto('https://local.test/beta'); await p.waitForTimeout(800);
  ok(errs.length===0,'boots clean',errs.join(' | '));
  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="John and Kathleen"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(800);
  await stats();

  // --- inviting now asks who it is for ---
  await p.click('[data-act="startinvite"]'); await p.waitForTimeout(400);
  const box = await p.evaluate(()=>{const i=document.querySelector('[data-field="inviteename"]');
    const bt=document.querySelector('[data-act="makeinvite"]');
    return i&&bt?{w:Math.round(i.getBoundingClientRect().width),bw:Math.round(bt.getBoundingClientRect().width)}:null;});
  ok(!!box,'it asks who the invitation is for',box);
  ok(box.w>=120&&box.w>box.bw,'and the box is not squashed by the button beside it',box);

  // a nameless invitation is refused at the field, not in a banner
  await p.click('[data-act="makeinvite"]'); await p.waitForTimeout(600);
  const nag = await p.evaluate(()=>{const i=document.querySelector('[data-field="inviteename"]');
    return {focused:document.activeElement===i, msg:/Type the name they should appear under/.test(document.body.innerText)};});
  ok(nag.msg&&nag.focused,'an empty name is refused at the box, with the cursor in it',nag);

  await p.evaluate(()=>{const i=document.querySelector('[data-field="inviteename"]');
    i.value="Kathleen"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="makeinvite"]'); await p.waitForTimeout(800);
  const code = await p.evaluate(()=>{const m=document.body.innerText.match(/\b[A-Z0-9]{5,8}\b/g)||[];
    return m.filter(x=>!/^(TEST|VERSION|STATS|BOTH)$/.test(x)).pop()||null;});
  ok(!!code,'a code is made',code);
  ok(await p.evaluate(()=>/Give Kathleen this code/.test(document.body.innerText)),
     'and the card says who it is for');
  const stored = await p.evaluate((c)=>globalThis.__S["invites/"+c].inviteeName, code);
  ok(stored==='Kathleen','the name rides on the invitation',stored);

  // --- she redeems it and is already called Kathleen ---
  await p.evaluate(()=>{ globalThis.__who={uid:"kath",email:"kmcq1962@gmail.com",displayName:"kmcq1962"};
    globalThis.__becomes(globalThis.__who); });
  await p.waitForTimeout(800);
  const det = await p.$('details.adv'); if(det) await p.evaluate(()=>{const d=document.querySelector('details.adv'); if(d) d.open=true;});
  await p.evaluate((c)=>{const i=document.querySelector('[data-field="joincode"]');
    i.value=c; i.dispatchEvent(new Event('input',{bubbles:true}));}, code);
  await p.click('[data-act="setupjoin"]'); await p.waitForTimeout(1000);

  const mem = await p.evaluate(()=>globalThis.__S[Object.keys(globalThis.__S)
    .find(k=>/members\/kath$/.test(k))]);
  ok(mem.name==='Kathleen','she lands already named by the inviter, not by Google',mem.name);
  ok(mem.email==='kmcq1962@gmail.com','her real address is still recorded',mem.email);
  ok(!/kmcq1962/.test(await p.evaluate(()=>document.body.innerText.replace(/kmcq1962@gmail\.com/g,''))),
     'the Google handle appears nowhere as a name');

  // --- and she can still override it ---
  await stats();
  await p.click('[data-act="rename"]'); await p.waitForTimeout(350);
  await p.evaluate(()=>{const i=document.querySelector('[data-field="membername"]');
    i.value="Kath"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="savename"]'); await p.waitForTimeout(800);
  const renamed = await p.evaluate(()=>globalThis.__S[Object.keys(globalThis.__S)
    .find(k=>/members\/kath$/.test(k))].name);
  ok(renamed==='Kath','the invitation suggests a name, it does not impose one',renamed);
  ok(errs.length===0,'no page errors throughout',errs.join(' | '));

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
