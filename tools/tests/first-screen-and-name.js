// Two things a first-time tester needs: directions on the first screen, and a
// name of their own rather than whatever Google holds.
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
globalThis.__fire=fire;   // this test seeds the store directly and must nudge the listeners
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
  await p.addInitScript(()=>{ globalThis.__who={uid:"john",email:"jbxq1977@gmail.com",displayName:"jbxq1977"}; });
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

  // --- directions on the first screen a new tester sees ---
  const t = await p.evaluate(()=>document.body.innerText);
  ok(/How this works/.test(t),'the first screen explains itself');
  ok(/The log/.test(t)&&/Add a show/.test(t)&&/Stats/.test(t),'and names all three sections');
  ok(/To add a show/.test(t),'and says how to get one show in');
  ok(/guide\.html/.test(await p.content()),'with the longer guide still linked');

  await p.click('[data-act="guideread"]'); await p.waitForTimeout(400);
  ok(!/How this works/.test(await p.evaluate(()=>document.body.innerText)),'Hide puts it away');
  await stats();
  ok(await p.$('[data-act="showhow"]')!==null,'and Stats can bring it back');
  await p.click('[data-act="showhow"]'); await p.waitForTimeout(500);
  ok(/How this works/.test(await p.evaluate(()=>document.body.innerText)),'which it does');

  // --- naming yourself ---
  await stats();
  const before = await p.evaluate(()=>globalThis.__S[Object.keys(globalThis.__S)
    .find(k=>/members\/john$/.test(k))].name);
  ok(before==='jbxq1977','you start as whatever Google holds, which may be nobody\'s name',before);
  ok(await p.$('[data-act="rename"]')!==null,'your own row offers Rename');
  ok(await p.evaluate(()=>[...document.querySelectorAll('[data-act="rename"]')].length===1),
     'and only your own row -- you cannot rename anyone else');

  await p.click('[data-act="rename"]'); await p.waitForTimeout(350);
  const box = await p.evaluate(()=>{const i=document.querySelector('[data-field="membername"]');
    const bt=document.querySelector('[data-act="savename"]');
    return i&&bt?{w:Math.round(i.getBoundingClientRect().width),
                  bw:Math.round(bt.getBoundingClientRect().width),v:i.value}:null;});
  ok(!!box,'a box appears',box);
  ok(box.w>=120&&box.w>box.bw,'and it is a real box, not squashed by the Save button',box);

  await p.evaluate(()=>{const i=document.querySelector('[data-field="membername"]');
    i.value="John"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="savename"]'); await p.waitForTimeout(800);
  const after = await p.evaluate(()=>globalThis.__S[Object.keys(globalThis.__S)
    .find(k=>/members\/john$/.test(k))].name);
  ok(after==='John','the name is saved',after);
  ok(/John/.test(await p.evaluate(()=>document.body.innerText)),'and shown in the log');

  // it must reach the places a name actually appears
  await p.evaluate(()=>{ const S=globalThis.__S; const lg=S["users/john"].logId;
    S["logs/"+lg+"/members/kath"]={uid:"kath",name:"Kathleen",email:"k@e.com"};
    S["logs/"+lg+"/shows/a"]={id:"a",title:"A Show",kind:"Theatre",attendedBy:["john"]};
    S["logs/"+lg+"/shows/b"]={id:"b",title:"Another",kind:"Opera",attendedBy:["john","kath"]};
    globalThis.__fire&&globalThis.__fire(); });
  await p.waitForTimeout(600);
  await p.click('[data-act="tab:log"]'); await p.waitForTimeout(700);
  const chips = await p.evaluate(()=>[...document.querySelectorAll('[data-act^="seenby:"]')]
    .map(x=>x.textContent.trim()));
  ok(chips.some(c=>/^John/.test(c)),'the chosen name is what the seen-by row shows',chips);
  ok(!chips.some(c=>/jbxq/.test(c)),'and the Google handle is gone',chips);
  ok(errs.length===0,'no page errors throughout',errs.join(' | '));

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
