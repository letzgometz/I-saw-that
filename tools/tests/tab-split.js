// Stats had grown to ~2,700px, and three bugs this session were really one:
// a control buried so far down it may as well not exist. Splitting it in two
// only counts if the controls are actually reachable, so measure them.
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
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:390,height:844}});
  await p.addInitScript(()=>{ globalThis.__who={uid:"john",email:"john@example.com",displayName:"John"}; });
  await p.route('**/firebasejs/**/firebase-app.js',r=>r.fulfill({contentType:'text/javascript',body:APP}));
  await p.route('**/firebasejs/**/firebase-auth.js',r=>r.fulfill({contentType:'text/javascript',body:AUTH}));
  await p.route('**/firebasejs/**/firebase-firestore.js',r=>r.fulfill({contentType:'text/javascript',body:FS}));
  await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({contentType:'text/css',body:''}));
  await p.route('https://local.test/beta',r=>r.fulfill({contentType:'text/html',
    body:fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html','utf8')}));
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  let bad=0; const ok=(g,l,got)=>{if(!g)bad++;console.log(`  ${g?"PASS":"FAIL"}  ${l}`+(g?"":`  -> ${JSON.stringify(got)}`))};

  await p.goto('https://local.test/beta'); await p.waitForTimeout(800);
  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="John and Kathleen"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(800);
  // a realistic log, so Stats actually has something in it
  await p.evaluate(()=>{ const S=globalThis.__S; const lg=S["users/john"].logId;
    S["logs/"+lg+"/members/kath"]={uid:"kath",name:"Kathleen",email:"k@e.com"};
    // distinct titles, venues and dates -- 40 identical ones make every pair a
    // duplicate candidate and the page balloons, which is not what is under test
    const V=["The Curran","ACT","Berkeley Rep","SFJAZZ Center","War Memorial Opera House"];
    const K=["Theatre","Musical","Opera","Classical","Dance"];
    for(let i=0;i<40;i++) S["logs/"+lg+"/shows/s"+i]={id:"s"+i,
      title:"Production Number "+String.fromCharCode(65+i%26)+i, kind:K[i%5],
      venue:V[i%5], director:"Director "+(i%7), dateSeen:"20"+(10+i%15)+"-0"+(i%9+1)+"-1"+(i%9),
      addedByName:"John"};
    globalThis.__fire&&globalThis.__fire(); });
  await p.waitForTimeout(700);

  const tabs = await p.evaluate(()=>[...document.querySelectorAll('.tabs .tab')].map(x=>x.textContent.trim()));
  ok(tabs.length===4,'there are four tabs',tabs);
  ok(/Sharing/.test(tabs[3]||''),'the fourth is sharing and backup',tabs);

  // the tab row must not overflow a narrow phone
  const row = await p.evaluate(()=>{const r=document.querySelector('.tabs');
    return {w:Math.round(r.getBoundingClientRect().width), sw:Math.round(r.scrollWidth),
            vw:window.innerWidth, h:Math.round(r.getBoundingClientRect().height)};});
  ok(row.sw <= row.vw + 1,'and the row fits a 390px phone without sideways scroll',row);

  const pageH = async ()=>p.evaluate(()=>Math.round(document.body.scrollHeight));

  await p.click('[data-act="tab:season"]'); await p.waitForTimeout(500);
  const statsH = await pageH();
  const statsTxt = await p.evaluate(()=>document.body.innerText);
  ok(/By kind/.test(statsTxt),'Stats keeps the numbers');
  ok(!/Who shares this log|Backup|Join another log|Sign out/.test(statsTxt),
     'and carries none of the machinery',statsTxt.slice(0,200));

  await p.click('[data-act="tab:share"]'); await p.waitForTimeout(500);
  const shareH = await pageH();
  const shareTxt = await p.evaluate(()=>document.body.innerText);
  for(const want of ['Who shares this log','Join another log','The archive','Your account'])
    ok(shareTxt.includes(want), `Sharing & backup carries "${want}"`);
  ok(!/By kind/.test(shareTxt),'and none of the numbers');

  // the whole point: the buried controls are reachable now
  const reach = await p.evaluate(()=>{
    const out={};
    for(const [k,sel] of [['join','[data-field="joincode"]'],['invite','[data-act="startinvite"]'],
                          ['backup','[data-act="backup:log"]'],['signout','[data-act="signout"]']]){
      const el=document.querySelector(sel);
      out[k]= el? Math.round(el.getBoundingClientRect().top+scrollY) : null;
    }
    out.page=Math.round(document.body.scrollHeight); return out;});
  ok(reach.join!==null && reach.join < 1411,
     'the join box is nearer the top than the 1,411px that defeated him',reach);
  ok(reach.invite!==null && reach.invite < 900,'and inviting is near the top of its own tab',reach);
  ok(reach.signout!==null,'sign out is still there',reach);
  console.log(`      Stats ${statsH}px, Sharing & backup ${shareH}px (was one tab of ~2,700px)`);
  ok(statsH < 2000 && shareH < 2400,'neither tab is the monster the old one was',[statsH,shareH]);
  ok(errs.length===0,'no page errors throughout',errs.join(' | '));

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
