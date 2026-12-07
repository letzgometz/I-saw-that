// Lois redeemed Eric's code, went back to her own log, and tried the same code
// again -- 'Missing or insufficient permissions'. The claim write demands
// usedBy == null, so re-claiming a code already yours was denied. Coming back
// to a log you left must work.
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
  await p.addInitScript(()=>{ globalThis.__who={uid:"eric",email:"ericpeterbrown@gmail.com",displayName:"Eric"}; });
  await p.route('**/firebasejs/**/firebase-app.js',r=>r.fulfill({contentType:'text/javascript',body:APP}));
  await p.route('**/firebasejs/**/firebase-auth.js',r=>r.fulfill({contentType:'text/javascript',body:AUTH}));
  await p.route('**/firebasejs/**/firebase-firestore.js',r=>r.fulfill({contentType:'text/javascript',body:FS}));
  await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({contentType:'text/css',body:''}));
  await p.route('https://local.test/beta',r=>r.fulfill({contentType:'text/html',
    body:fs.readFileSync(process.env.BUILD || '/home/claude/i-saw-that/index.html','utf8')}));
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  let bad=0; const ok=(g,l,got)=>{if(!g)bad++;console.log(`  ${g?"PASS":"FAIL"}  ${l}`+(g?"":`  -> ${JSON.stringify(got)}`))};
  // v60: an invitation names its recipient, so the old single tap is now
  // startinvite -> type a name -> makeinvite.
  const invite = async (name) => {
    if (await p.$('[data-act="startinvite"]')) {
      await p.click('[data-act="startinvite"]'); await p.waitForTimeout(300);
      await p.evaluate((n)=>{const i=document.querySelector('[data-field="inviteename"]');
        if(i){ i.value=n; i.dispatchEvent(new Event('input',{bubbles:true})); }}, name || 'Someone');
    }
    await p.click('[data-act="makeinvite"]'); await p.waitForTimeout(800);
  };
  // v61: sharing, backups, joining and the account live on their own tab now
  const stats=async()=>{ await p.click('[data-act="tab:share"]'); await p.waitForTimeout(450); };
  const enter=async(c)=>{ await p.evaluate((x)=>{const i=document.querySelector('[data-field="joincode"]');
    i.value=x; i.dispatchEvent(new Event('input',{bubbles:true}));}, c);
    await p.click('[data-act="joinhere"]'); await p.waitForTimeout(1000); };

  await p.goto('https://local.test/beta'); await p.waitForTimeout(800);
  ok(errs.length===0,'boots clean',errs.join(' | '));

  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="Eric and Janine"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(700);
  const ericLog = await p.evaluate(()=>globalThis.__S["users/eric"].logId);
  await stats();
  await invite('Lois');
  const code = await p.evaluate(()=>{const m=document.body.innerText.match(/\b[A-Z0-9]{5,8}\b/g)||[];
    return m.filter(x=>!/^(TEST|VERSION|STATS|BOTH)$/.test(x)).pop()||null;});
  ok(!!code,'Eric has a code',code);

  // Lois signs in, makes her own log, and redeems the code once
  await p.evaluate(()=>{ globalThis.__who={uid:"lois",email:"lois.lb91@gmail.com",displayName:"Lois"};
    globalThis.__becomes(globalThis.__who); });
  await p.waitForTimeout(700);
  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="Lois's log"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(700);
  const loisLog = await p.evaluate(()=>globalThis.__S["users/lois"].logId);

  await stats(); await enter(code);
  ok(await p.evaluate(()=>globalThis.__S["users/lois"].logId)===ericLog,"she joins Eric's log the first time");
  ok(await p.evaluate(()=>globalThis.__S["invites/"+Object.keys(globalThis.__S)
      .filter(k=>k.startsWith("invites/"))[0].split("/")[1]].usedBy)==="lois",'and the code records her as the claimant');

  // back to her own log, exactly as she did
  await stats();
  await p.click('[data-act="switchlog:'+loisLog+'"]'); await p.waitForTimeout(900);
  ok(await p.evaluate(()=>globalThis.__S["users/lois"].logId)===loisLog,'she goes back to her own log');

  // THE BUG: the same code again
  await stats(); await enter(code);
  const after = await p.evaluate(()=>({
    logId: globalThis.__S["users/lois"].logId,
    err: (document.body.innerText.match(/Missing or insufficient permissions[^\n]*/)||[])[0] || null,
    anyErr: (document.body.innerText.match(/(Could not|did not let|could not be claimed)[^\n]*/)||[])[0] || null }));
  ok(after.logId===ericLog,"re-using a code she already claimed takes her back in",after);
  ok(!after.err,'and no raw Firestore permissions string is shown',after);
  ok(!after.anyErr,'and no error at all',after);

  // a code claimed by SOMEBODY ELSE must still be refused
  await p.evaluate(()=>{ globalThis.__who={uid:"stranger",email:"nope@example.com",displayName:"Nope"};
    globalThis.__becomes(globalThis.__who); });
  await p.waitForTimeout(700);
  await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
    i.value="Someone else"; i.dispatchEvent(new Event('input',{bubbles:true}));});
  await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(700);
  const strangerLog = await p.evaluate(()=>globalThis.__S["users/stranger"].logId);
  await stats(); await enter(code);
  const blocked = await p.evaluate(()=>({ logId: globalThis.__S["users/stranger"].logId,
    msg:(document.body.innerText.match(/already been used[^\n]*/)||[])[0]||null }));
  ok(blocked.logId===strangerLog,"a stranger cannot ride in on somebody else's claimed code",blocked);
  ok(!!blocked.msg,'and is told why',blocked);
  ok(errs.length===0,'no page errors throughout',errs.join(' | '));

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
