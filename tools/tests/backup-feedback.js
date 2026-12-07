// A shared log with two people. Can one of them rate a show and say who went?
const { chromium } = require('playwright'); const fs = require('fs');
const APP=`export function initializeApp(){return{}}`;
const AUTH=`export function getAuth(){return{}}
export class GoogleAuthProvider{} export async function signInWithPopup(){} export async function signOut(){}
export function onAuthStateChanged(a,cb){cb({uid:"john",email:"john@example.com",displayName:"John"});return()=>{}}`;
const FS=`const S={
"users/john":{logId:"L1"},
"logs/L1":{id:"L1",name:"John and Kathleen",createdBy:"john"},
"logs/L1/members/john":{uid:"john",name:"John",email:"john@example.com"},
"logs/L1/members/kath":{uid:"kath",name:"Kathleen",email:"kath@example.com"},
"logs/L1/shows/old":{id:"old",title:"An Older Entry",kind:"Theatre",venue:"The Curran",city:"San Francisco",dateSeen:"2019-03-02",cast:[]}};
globalThis.__writes=[];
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
export async function getDoc(r){const v=S[r.__p];return{exists:()=>!!v,data:()=>v||{}}}
export async function getDocs(r){ if(r.__p==="shows") throw Object.assign(new Error("denied"),{code:"permission-denied"});
const k=Object.keys(S).filter(x=>x.startsWith(r.__p+"/")&&x.slice(r.__p.length+1).indexOf("/")===-1);
const d=k.map(x=>({id:x.split("/").pop(),data:()=>S[x]}));return{docs:d,forEach:f=>d.forEach(f),size:d.length,empty:!d.length}}
const watchers=[];
function fire(){watchers.slice().forEach(w=>w())}
export async function setDoc(r,o){S[r.__p]=o;globalThis.__writes.push({p:r.__p,d:o});fire()}
export async function deleteDoc(r){delete S[r.__p];fire()}
export function writeBatch(){const ops=[];return{set(r,o){ops.push([r,o]);return this},delete(r){ops.push([r,null]);return this},
async commit(){ops.forEach(([r,o])=>{if(o===null)delete S[r.__p];else{S[r.__p]=o;globalThis.__writes.push({p:r.__p,d:o})}});fire()}}}
export function onSnapshot(r,a,b){const n=typeof a==="function"?a:b;
const emit=()=>{if(r.__col){const k=Object.keys(S).filter(x=>x.startsWith(r.__p+"/")&&x.slice(r.__p.length+1).indexOf("/")===-1);
n({docs:k.map(x=>({id:x.split("/").pop(),data:()=>S[x]})),metadata:{hasPendingWrites:false}})}
else{const v=S[r.__p];n({exists:()=>!!v,data:()=>v||{},metadata:{hasPendingWrites:false}})}};
watchers.push(emit);setTimeout(emit,5);return()=>{const i=watchers.indexOf(emit);if(i>=0)watchers.splice(i,1)}}`;
(async()=>{
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:430,height:1000}});
  await p.route('**/firebasejs/**/firebase-app.js',r=>r.fulfill({contentType:'text/javascript',body:APP}));
  await p.route('**/firebasejs/**/firebase-auth.js',r=>r.fulfill({contentType:'text/javascript',body:AUTH}));
  await p.route('**/firebasejs/**/firebase-firestore.js',r=>r.fulfill({contentType:'text/javascript',body:FS}));
  await p.route('**/fonts.googleapis.com/**',r=>r.fulfill({contentType:'text/css',body:''}));
  await p.route('https://local.test/beta',r=>r.fulfill({contentType:'text/html',body:fs.readFileSync('/home/claude/i-saw-that/index.html','utf8')}));
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto('https://local.test/beta'); await p.waitForTimeout(900);
  let bad=0; const ok=(g,l,got)=>{if(!g)bad++;console.log(`  ${g?"PASS":"FAIL"}  ${l}`+(g?"":`  -> ${JSON.stringify(got)}`))};
  ok(errs.length===0,'boots clean',errs.join(' | '));


  // go straight to Stats and try both backups, catching the download
  const dls=[]; p.on('download', d=>dls.push(d.suggestedFilename()));
  await p.click('[data-act="tab:season"]'); await p.waitForTimeout(500);
  const btns = await p.evaluate(()=>[...document.querySelectorAll('[data-act^="backup"]')].map(x=>x.getAttribute('data-act')));
  ok(btns.length===2,'both backup buttons are on the page',btns);
  // how far is the confirmation from the button you just pressed?
  await p.setViewportSize({width:412,height:860});
  await p.click('[data-act="backup:log"]'); await p.waitForTimeout(1200);
  const geo = await p.evaluate(()=>{
    const n=[...document.querySelectorAll('p,.notice')].find(x=>/Saved \u2014|would not download/.test(x.innerText));
    const b=document.querySelector('[data-act="backup:log"]');
    return {notice: n? Math.round(n.getBoundingClientRect().top):null,
            button: b? Math.round(b.getBoundingClientRect().top):null,
            scrollY: Math.round(window.scrollY), vh: window.innerHeight,
            docH: Math.round(document.body.scrollHeight)};
  });
  console.log('      geometry:', JSON.stringify(geo));
  ok(geo.notice!==null,'confirmation exists somewhere on the page');
  ok(geo.notice!==null && geo.notice>=0 && geo.notice<geo.vh,'confirmation is actually on screen after pressing the button',geo);
  await p.click('[data-act="backup:full"]'); await p.waitForTimeout(1200);
  console.log('      downloads seen:', JSON.stringify(dls));
  ok(dls.length===2,'both produced a file',dls);
  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
