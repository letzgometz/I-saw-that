// On Android there was no way to take a photo at all. accept="image/*" goes to
// the system photo picker, which has no camera; iOS offers Take Photo in its
// own sheet, which is why this was never noticed. The camera needs its own
// input with capture. Run on an emulated phone, because the controls only
// appear on a touch device.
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
  const b=await chromium.launch();
  let bad=0; const ok=(g,l,got)=>{if(!g)bad++;console.log(`  ${g?"PASS":"FAIL"}  ${l}`+(g?"":`  -> ${JSON.stringify(got)}`))};
  const BUILD = process.env.BUILD || '/home/claude/i-saw-that/index.html';

  async function openAdd(ctxOpts, label){
    const ctx = await b.newContext(ctxOpts);
    const p = await ctx.newPage();
    await p.addInitScript(()=>{ globalThis.__who={uid:"john",email:"john@example.com",displayName:"John"}; });
    await p.route('**/firebasejs/**/firebase-app.js',r=>r.fulfill({contentType:'text/javascript',body:APP}));
    await p.route('**/firebasejs/**/firebase-auth.js',r=>r.fulfill({contentType:'text/javascript',body:AUTH}));
    await p.route('**/firebasejs/**/firebase-firestore.js',r=>r.fulfill({contentType:'text/javascript',body:FS}));
    await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({contentType:'text/css',body:''}));
    await p.route('https://local.test/beta',r=>r.fulfill({contentType:'text/html',body:fs.readFileSync(BUILD,'utf8')}));
    await p.goto('https://local.test/beta'); await p.waitForTimeout(800);
    const nameField = await p.$('[data-field="logname"]');
    if(nameField){
      await p.evaluate(()=>{const i=document.querySelector('[data-field="logname"]');
        i.value="L"; i.dispatchEvent(new Event('input',{bubbles:true}));});
      await p.click('[data-act="setupcreate"]'); await p.waitForTimeout(800);
    }
    await p.click('[data-act="tab:add"]'); await p.waitForTimeout(500);
    return p;
  }

  // --- the inputs themselves ---
  const src = fs.readFileSync(BUILD,'utf8');
  ok(/id="cameraInput"[^>]*capture="environment"/.test(src),
     'there is an input that opens the camera itself');
  const cam = /<input[^>]*id="cameraInput"[^>]*>/.exec(src)[0];
  ok(!/multiple/.test(cam),'and it is not multiple -- capture takes one shot',cam);
  ok(/id="pageInput"[^>]*multiple/.test(src),'while the library input still takes several');

  // --- an Android phone: the case that was broken ---
  const android = await openAdd({ viewport:{width:412,height:915}, isMobile:true, hasTouch:true,
    userAgent:'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Mobile Safari/537.36' },
    'android');
  const aBtns = await android.evaluate(()=>[...document.querySelectorAll('[data-act]')]
    .filter(x=>/shoot|addpages/.test(x.getAttribute('data-act')))
    .map(x=>({act:x.getAttribute('data-act'),text:x.textContent.trim()})));
  ok(aBtns.some(x=>x.act==='shootpages'),'an Android phone is offered a camera button',aBtns);
  ok(aBtns.some(x=>x.act==='addpages'),'and still a choose-from-photos button',aBtns);
  ok(/Take a photo/.test((aBtns.find(x=>x.act==='shootpages')||{}).text||''),
     'and the camera one says so plainly',aBtns);

  // it must actually reach the camera input, not the picker
  const wired = await android.evaluate(async ()=>{
    const cam=document.getElementById('cameraInput'), lib=document.getElementById('pageInput');
    let hit=null; cam.click=()=>hit='camera'; lib.click=()=>hit='library';
    document.querySelector('[data-act="shootpages"]').click();
    await new Promise(r=>setTimeout(r,120)); return hit;});
  ok(wired==='camera','and tapping it opens the camera, not the photo picker',wired);

  const wired2 = await android.evaluate(async ()=>{
    const cam=document.getElementById('cameraInput'), lib=document.getElementById('pageInput');
    let hit=null; cam.click=()=>hit='camera'; lib.click=()=>hit='library';
    document.querySelector('[data-act="addpages"]').click();
    await new Promise(r=>setTimeout(r,120)); return hit;});
  ok(wired2==='library','while Choose still opens the photo picker',wired2);

  // both buttons must fit a narrow phone
  const fit = await android.evaluate(()=>[...document.querySelectorAll('[data-act="shootpages"],[data-act="addpages"]')]
    .map(x=>{const r=x.getBoundingClientRect(); return {w:Math.round(r.width),right:Math.round(r.right)};}));
  ok(fit.every(f=>f.right<=413),'and both fit a 412px screen',fit);

  // --- a laptop: no camera button, since capture would just open a dialog ---
  const desk = await openAdd({ viewport:{width:1200,height:900} }, 'desktop');
  const dBtns = await desk.evaluate(()=>[...document.querySelectorAll('[data-act]')]
    .map(x=>x.getAttribute('data-act')).filter(a=>/shoot|addpages/.test(a)));
  ok(!dBtns.includes('shootpages'),'a laptop is not offered a camera button',dBtns);
  ok(dBtns.includes('addpages'),'but can still choose photos',dBtns);

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
