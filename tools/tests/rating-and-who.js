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

  await p.click('[data-act="tab:add"]'); await p.waitForTimeout(200);
  await p.click('[data-act="manual"]'); await p.waitForTimeout(250);
  const stars = await p.$$('[data-act^="rate:"]');
  ok(stars.length >= 5,'five stars in the form',stars.length);
  const whos = await p.$$('[data-act^="who:"]');
  ok(whos.length === 2,'both members offered',whos.length);
  const onAtStart = await p.evaluate(()=>[...document.querySelectorAll('.who.on')].map(x=>x.textContent));
  ok(onAtStart.length === 2,'and both are on to begin with',onAtStart);
  // Eric read this row as a choice between two people. Say otherwise.
  ok(onAtStart.every(t=>/\u2713/.test(t)),'a selected name is ticked, not just differently outlined',onAtStart);
  ok(await p.evaluate(()=>/Both can be on/.test(document.body.innerText)),
     'and the form says both can be on at once');
  ok(await p.evaluate(()=>[...document.querySelectorAll('.who')]
       .every(x=>x.hasAttribute('aria-pressed'))),'the buttons report their pressed state');

  // John saw this one alone, and liked it
  await p.click('[data-act="who:kath"]'); await p.waitForTimeout(150);
  await p.click('[data-act="rate:4"]'); await p.waitForTimeout(150);
  const after = await p.evaluate(()=>({
    on:[...document.querySelectorAll('.who.on')].map(x=>x.textContent),
    lit:document.querySelectorAll('.star.on').length }));
  ok(after.on.length===1 && /John/.test(after.on[0]),'unticking Kathleen leaves John',after.on);
  ok(after.lit===4,'four stars lit',after.lit);

  // and the last one cannot be turned off
  await p.click('[data-act="who:john"]'); await p.waitForTimeout(250);
  const still = await p.evaluate(()=>({
    on:[...document.querySelectorAll('.who.on')].map(x=>x.textContent),
    said:/Someone has to have gone/.test(document.body.innerText) }));
  ok(still.on.length===1,'the last person cannot be unticked',still);
  ok(still.said,'and the tap is answered rather than silently ignored',still);

  // and you can get back to both, which is what he thought was impossible
  await p.click('[data-act="who:kath"]'); await p.waitForTimeout(250);
  const bothAgain = await p.evaluate(()=>[...document.querySelectorAll('.who.on')].map(x=>x.textContent.replace(/\s+/g,' ').trim()));
  ok(bothAgain.length===2,'tapping the other name puts both back on',bothAgain);
  await p.click('[data-act="who:kath"]'); await p.waitForTimeout(200);

  await p.evaluate(()=>{const t=document.querySelector('[data-field="title"]');
    t.value="A Solo Night"; t.dispatchEvent(new Event('input',{bubbles:true}));});
  const save = await p.evaluate(()=>[...document.querySelectorAll('[data-act]')].map(x=>x.getAttribute('data-act')).find(a=>/^save/.test(a)));
  await p.click('[data-act="'+save+'"]'); await p.waitForTimeout(600);
  const rec = await p.evaluate(()=>(globalThis.__writes||[]).map(w=>w.d).find(d=>d&&d.title==='A Solo Night'));
  ok(!!rec && rec.rating===4,'the rating is saved',rec&&rec.rating);
  ok(!!rec && JSON.stringify(rec.attendedBy)==='["john"]','and who went',rec&&rec.attendedBy);

  // the log shows it, and filters on it
  const log = await p.evaluate(()=>document.body.innerText);
  ok(/A Solo Night/.test(log),'it appears in the log');
  ok(/Both/.test(log),'a seen-by filter is offered');
  await p.click('[data-act="seenby:kath"]'); await p.waitForTimeout(300);
  const kathList = await p.evaluate(()=>[...document.querySelectorAll('.stub')].map(x=>x.innerText));
  ok(!kathList.some(t=>/A Solo Night/.test(t)),"Kathleen's view hides the night she missed",kathList);
  // since v55 the three categories partition the log, so an untagged entry --
  // which belongs to everyone -- is 'both', not one person's
  ok(!kathList.some(t=>/An Older Entry/.test(t)),'and an untagged entry is not hers alone',kathList);
  await p.click('[data-act="seenby:both"]'); await p.waitForTimeout(300);
  const bothList = await p.evaluate(()=>[...document.querySelectorAll('.stub')].map(x=>x.innerText));
  ok(bothList.some(t=>/An Older Entry/.test(t)),'entries filed before the question are kept under Both',bothList);
  await p.click('[data-act="seenby:john"]'); await p.waitForTimeout(250);
  const johnList = await p.evaluate(()=>[...document.querySelectorAll('.stub')].map(x=>x.innerText));
  ok(johnList.some(t=>/A Solo Night/.test(t)),"John's view keeps it",johnList);

  // stats counts per person
  await p.click('[data-act="seenby:all"]'); await p.waitForTimeout(150);
  await p.click('[data-act="tab:season"]'); await p.waitForTimeout(400);
  const stats = await p.evaluate(()=>document.body.innerText);
  ok(/Who saw what/.test(stats),'Stats breaks it down by person',stats.slice(0,300));
  ok(/John/.test(stats)&&/Kathleen/.test(stats)&&/Together/.test(stats),'naming both and together');

  console.log(bad?`\n${bad} FAILURES`:"\nall clear");
  await b.close(); process.exit(bad?1:0);
})();
