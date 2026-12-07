// 'Yours, mine and ours' in ONE shared log: every show records who went and the
// log can be asked for one person's. The filter is seenby: -- note that who: is
// the attendance tick on the Add form, a collision worth a test of its own.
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
globalThis.__fire=fire;   // the test seeds the store directly and must nudge the listeners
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

  await p.goto('https://local.test/beta'); await p.waitForTimeout(800);
  ok(errs.length===0,'boots clean',errs.join(' | '));

  if(!await p.$('[data-field="logname"]')){
    console.log('      screen: ' + JSON.stringify((await p.evaluate(()=>document.body.innerText)).slice(0,400)));
    console.log('      fields: ' + JSON.stringify(await p.evaluate(()=>[...document.querySelectorAll('[data-field],[data-act]')].map(x=>x.getAttribute('data-field')||x.getAttribute('data-act')).slice(0,20))));
  }
  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="John and Kathleen"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(700);
  const logId = await p.evaluate(()=>globalThis.__S["users/john"].logId);

  // a solo log must NOT show the row -- this is why Eric saw nothing testing alone
  await p.evaluate((lg)=>{ const S=globalThis.__S;
    ["a","b","c"].forEach((id,i)=>{ S["logs/"+lg+"/shows/"+id]={id,title:"Show "+id,kind:"Theatre",dateSeen:"2026-0"+(i+1)+"-01"}; });
    globalThis.__fire();
  }, logId);
  await p.waitForTimeout(600);
  ok((await p.$$('[data-act^="seenby:"]')).length===0,'a log with one person shows no who-filter');

  // Kathleen joins, and the shows record who went
  await p.evaluate((lg)=>{ const S=globalThis.__S;
    S["logs/"+lg+"/members/kath"]={uid:"kath",name:"Kathleen",email:"kath@example.com"};
    S["logs/"+lg+"/shows/a"].attendedBy=["john"];
    S["logs/"+lg+"/shows/b"].attendedBy=["kath"];
    S["logs/"+lg+"/shows/c"].attendedBy=["john","kath"];
    S["logs/"+lg+"/shows/d"]={id:"d",title:"Show d",kind:"Opera",dateSeen:"2026-05-01"};  // nothing known at all
    // migrated archive entries: no attendedBy, but addedBy says who filed them,
    // and the original app stamped an EMAIL there rather than a uid
    S["logs/"+lg+"/shows/e"]={id:"e",title:"Show e",kind:"Theatre",dateSeen:"2026-06-01",
      addedBy:"john@example.com",addedByName:"John"};
    S["logs/"+lg+"/shows/f"]={id:"f",title:"Show f",kind:"Theatre",dateSeen:"2026-06-02",addedBy:"kath"};
    globalThis.__fire();
  }, logId);
  await p.waitForTimeout(700);

  const chips = await p.evaluate(()=>[...document.querySelectorAll('[data-act^="seenby:"]')]
    .map(x=>({act:x.getAttribute('data-act'),text:x.textContent.trim()})));
  ok(chips.length===3,'three categories: both, and each person alone',chips);
  ok(/^Both/.test(chips[0].text),'"Both" comes first -- the "ours" of yours, mine and ours',chips[0]);
  ok(/^John/.test(chips[1].text)&&/^Kathleen/.test(chips[2].text),'then each of them',chips);

  // the three must PARTITION the log: every show in exactly one category
  const counts = chips.map(c=>parseInt(c.text.match(/(\d+)$/)[1],10));
  ok(counts[0]+counts[1]+counts[2]===6,'the three counts add up to the whole log',{counts,total:6});
  ok(counts[0]===2,'both: the joint show and the one nothing is known about',counts[0]);
  ok(counts[1]===2&&counts[2]===2,'each person gets their solo night plus what they filed',counts);

  const count = ()=>p.evaluate(()=>[...document.querySelectorAll('.stub,[data-act^="open:"]')].length
    || (document.body.innerText.match(/Show [a-f]/g)||[]).length);
  const titles = ()=>p.evaluate(()=>(document.body.innerText.match(/Show [a-f]/g)||[]).sort().join(","));

  ok(await titles()==="Show a,Show b,Show c,Show d,Show e,Show f",'unfiltered shows them all',await titles());

  await p.click('[data-act="seenby:both"]'); await p.waitForTimeout(400);
  ok(await titles()==="Show c,Show d",'"Both" is the nights they went together',await titles());
  ok(!/Show e|Show f/.test(await titles()),'a migrated entry is NOT everyone\'s just because it lacks attendedBy');
  ok(/Show d/.test(await titles()),'including one filed before attendance was recorded');

  await p.click('[data-act="seenby:john"]'); await p.waitForTimeout(400);
  ok(await titles()==="Show a,Show e","John gets his solo night and the one he filed",await titles());
  ok(/Show e/.test(await titles()),'addedBy matched on EMAIL, which is what the archive stamps');

  await p.click('[data-act="seenby:kath"]'); await p.waitForTimeout(400);
  ok(await titles()==="Show b,Show f",'and Kathleen likewise, matched on uid',await titles());

  // tapping the chip that is on clears it -- no fourth chip needed
  const onChip = await p.evaluate(()=>{const b=document.querySelector('[data-act^="seenby:"].on');
    return b?b.getAttribute('data-act'):null;});
  ok(onChip==='seenby:all','the active chip toggles back to everything',onChip);
  await p.click('[data-act="seenby:all"]'); await p.waitForTimeout(400);
  ok(await titles()==="Show a,Show b,Show c,Show d,Show e,Show f",'and that restores the whole log',await titles());
  await p.click('[data-act="seenby:kath"]'); await p.waitForTimeout(300);

  // the two filters compose
  await p.click('[data-act="kind:Theatre"]'); await p.waitForTimeout(400);
  ok(await titles()==="Show b,Show f",'seen-by composes with kind',await titles());

  await p.click('[data-act="seenby:all"]'); await p.click('[data-act="kind:All"]'); await p.waitForTimeout(400);
  ok(await titles()==="Show a,Show b,Show c,Show d,Show e,Show f",'clearing brings everything back',await titles());
  // who: belongs to the attendance tick on the Add form. Nothing in the log
  // filter may claim it -- that collision silently breaks ticking a name off.
  const clash = await p.evaluate(()=>[...document.querySelectorAll('[data-act^="who:"]')].length);
  ok(clash===0,'the log filter does not squat on the attendance tick\'s action name',clash);
  ok(errs.length===0,'no page errors throughout',errs.join(' | '));

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
