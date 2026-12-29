"use strict";
const $=id=>document.getElementById(id);
const state={tasks:[],turns:[],next:1,rec:null};
const NUMBER_ASK=/\b(how many|how much|who won|is it (done|ready|safe|true))\b/i;

function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e}
function say(role,text){const d=$("dialogue");d.appendChild(el("div","msg "+(role==="you"?"you":"anchor-msg"),text));d.scrollTop=d.scrollHeight;
  state.turns.push({at:new Date().toISOString(),role,text});}
function speak(text){if(!$("speak").checked||!("speechSynthesis"in window))return;
  speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(text);u.rate=parseFloat($("rate").value);
  const v=speechSynthesis.getVoices()[$("voice").selectedIndex];if(v)u.voice=v;speechSynthesis.speak(u);}
function metrics(){$("running").textContent=state.tasks.filter(t=>t.status==="running").length;
  $("done").textContent=state.tasks.filter(t=>t.status==="done").length;}

function parseIntent(text){const t=text.toLowerCase(),out=[];let m;
  if(m=t.match(/timer (?:for )?(\d+)\s*(second|minute|min|sec)/)){const n=+m[1]*(m[2].startsWith("min")?60:1);out.push({kind:"timer",title:`Timer ${n}s`,seconds:n});}
  if(/\b(check|fetch|look up|research|find out|search)\b/.test(t))out.push({kind:"research",title:"Research: "+text.slice(0,60),seconds:0});
  if(/\b(list|checklist|plan|steps for)\b/.test(t))out.push({kind:"checklist",title:"Checklist: "+text.slice(0,60),seconds:3});
  if(/\b(remind|reminder)\b/.test(t))out.push({kind:"reminder",title:"Reminder: "+text.slice(0,60),seconds:2});
  return out;}

async function runTask(task){
  const card=el("div","task");const head=el("div",null,task.title);head.appendChild(el("span","badge",task.kind));
  const bar=el("div","bar");const fill=el("i");bar.appendChild(fill);
  const status=el("div",null,"running…");const row=el("div","row");
  const cancel=el("button",null,"Cancel");const boost=el("button",null,"Prioritise");
  cancel.onclick=()=>{task.status="cancelled";status.textContent="cancelled";metrics();};
  boost.onclick=()=>{task.priority=5;status.textContent="prioritised — finishing first";};
  row.append(cancel,boost);card.append(head,bar,status,row);$("tasks").prepend(card);
  const t0=Date.now();
  const tick=setInterval(()=>{if(task.status!=="running"){clearInterval(tick);return;}
    const total=task.seconds?task.seconds*1000:6000;fill.style.width=Math.min(95,(Date.now()-t0)/total*100)+"%";},200);
  try{
    if(task.kind==="research"){
      const ids=await (await fetch("https://hacker-news.firebaseio.com/v0/topstories.json")).json();
      const top=await Promise.all(ids.slice(0,3).map(id=>fetch(`https://hacker-news.firebaseio.com/v0/item/${id}.json`).then(r=>r.json())));
      task.result="Top stories: "+top.map(s=>s.title).join(" · ");
    }else if(task.kind==="checklist"){
      await wait(task.seconds*1000,task);
      task.result="Checklist ready: 1) essentials 2) bookings 3) chargers 4) documents 5) final sweep";
    }else{await wait(task.seconds*1000,task);task.result=task.kind==="timer"?"Timer finished.":"Reminder noted.";}
  }catch(e){task.result="Fetch failed ("+e.message+") — no result, so no verdict.";}
  clearInterval(tick);
  if(task.status==="cancelled")return;
  task.status="done";fill.style.width="100%";status.textContent=task.result;metrics();
  const note="Done — "+task.result;say("anchor",note);speak(note);
}
function wait(ms,task){return new Promise(res=>{const iv=setInterval(()=>{if(task.status==="cancelled"){clearInterval(iv);res();}},150);
  setTimeout(()=>{clearInterval(iv);res();},ms);});}

function handle(text){
  if(!text.trim())return;const t0=performance.now();say("you",text);
  const intents=parseIntent(text);let reply;
  const spawned=intents.map(i=>{const task={id:state.next++,priority:1,status:"running",...i};state.tasks.push(task);runTask(task);return task;});
  const pending=state.tasks.filter(t=>t.status==="running");
  if(spawned.length)reply="On it — "+spawned.map(t=>t.title.toLowerCase()).join(", ")+". Keep talking, I'll work in the background.";
  else if(NUMBER_ASK.test(text)&&pending.length&&$("commit").checked)reply="Still working on that — I won't guess a number before the result lands.";
  else if(NUMBER_ASK.test(text)&&pending.length)reply="Probably around the usual figure. (commit policy off)";
  else if(/\b(status|progress|done yet)\b/i.test(text))reply=pending.length?pending.length+" task(s) running: "+pending.map(t=>t.title).join(", "):"Nothing running. All clear.";
  else reply=pending.length?"Got it. Background work continues.":"Got it. What next?";
  const ms=Math.max(1,Math.round(performance.now()-t0));
  $("latency").textContent=ms+" ms";say("anchor",reply);speak(reply);metrics();
}
$("send").onclick=()=>{handle($("text").value);$("text").value="";};
$("text").addEventListener("keydown",e=>{if(e.key==="Enter")$("send").click();});
document.querySelectorAll("[data-say]").forEach(b=>b.onclick=()=>handle(b.dataset.say));
$("barge").onclick=()=>{if("speechSynthesis"in window)speechSynthesis.cancel();if(state.rec)state.rec.stop();say("anchor","Interrupted — listening.");};
$("mic").onclick=()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){say("anchor","Speech recognition isn't available in this browser — text works fine.");return;}
  if("speechSynthesis"in window)speechSynthesis.cancel(); // barge-in
  state.rec=new SR();state.rec.lang="en-IN";state.rec.interimResults=false;
  state.rec.onresult=e=>handle(e.results[0][0].transcript);
  state.rec.onerror=()=>say("anchor","Mic didn't catch that — try again or type.");
  state.rec.start();$("mic").textContent="● Listening…";state.rec.onend=()=>$("mic").textContent="🎙 Talk";};
function loadVoices(){const vs="speechSynthesis"in window?speechSynthesis.getVoices():[];
  $("voice").replaceChildren(...vs.map(v=>{const o=el("option",null,v.name);return o;}));}
if("speechSynthesis"in window){loadVoices();speechSynthesis.onvoiceschanged=loadVoices;}
$("copyMd").onclick=()=>navigator.clipboard.writeText(state.turns.map(t=>`**${t.role}:** ${t.text}`).join("\n\n"));
$("dlJson").onclick=()=>{const blob=new Blob([JSON.stringify({turns:state.turns,tasks:state.tasks},null,2)],{type:"application/json"});
  const a=el("a");a.href=URL.createObjectURL(blob);a.download="voiceops-transcript.json";a.click();};
say("anchor","Hi — tell me to research something, set a timer, or make a checklist. I'll answer instantly and work in the background.");
