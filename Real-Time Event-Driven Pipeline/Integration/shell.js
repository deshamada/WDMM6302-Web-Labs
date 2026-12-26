import {loadFilter,prepare} from "./filter.js";
const $ = s=>document.querySelector(s);
const now = ()=>performance.timeOrigin+performance.now();
const say = text=>{
  const line=document.createElement("li");
  line.textContent=text;
  $("ul").append(line);
};
const buttons=disabled=>document.querySelectorAll("button").forEach(b=>b.disabled=disabled);
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function getPlan(room,id,saved) {
  const history=[];
  for(let attempt=0; attempt<4; attempt++) {
    if(attempt) await pause(25*2**(attempt-1));
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),180);
    try {
      const args = new URLSearchParams({room,id,attempt});
      const response=await fetch("/floor?"+args,{signal:controller.signal,cache:"no-store"});
      if(response.ok) {
        const plan=await response.json();
        history.push("200");
        return {plan,history,stale:false};
      }
      history.push(String(response.status));
    } catch(e) {
      history.push(e.name==="AbortError"?"timeout":"network");
    } finally {clearTimeout(timer);}
  }
  if(!saved) throw Error("No floor plan available");
  return {plan:saved,history,stale:true};
}

function run(test,wasm) {
  buttons(true);
  $("ul").replaceChildren();
  $("#stale").textContent=$("#stats").textContent=$("#evidence").textContent="";
  $("#sample").style.display="none";
  for (const tag of ["desk-seats","desk-alerts","desk-floor"])
    $(tag).replaceWith(document.createElement(tag));
  $("#status").textContent="Connecting to Redis…";
  const ws=new WebSocket("ws://"+location.host+"/live?case="+test);
  let room, last, queue=Promise.resolve(), complete=false;
  const pairs=[], plans=[], seen=new Map();
  const updatePlan=async (id,sent)=>{
    const {plan,history,stale}=await getPlan(room,id,last);
    if(!stale) last=plan;
    const canvas=$("desk-floor").show(plan,stale,input=>prepare(wasm,input));
    const shown=now();
    plans.push({id,shown:plan.id,stale,attempts:history.length,codes:history.join(" / "),
                sent,rendered:shown,latency_ms:shown-sent});
    if (history.length>1) say("Map #"+id+" · "+history.join(" / "));
    if(stale) {
      $("#stale").textContent="Saved plan #"+plan.id+" during the outage at #"+id;
      const sample=$("#sample");
      sample.style.display="block";
      sample.getContext("2d").drawImage(canvas,0,0);
    }
  };
  ws.onmessage=async event=>{
    const m=JSON.parse(event.data);
    if (m.kind==="room") room=m.key;
    if (m.kind==="start") $("#status").textContent="Processing "+m.events+" readings";
    if (m.kind==="status") say(m.text);
    if (m.kind==="result") {
      $("desk-"+m.role).show(m);
      const id=Number(m.seq);
      if(!seen.has(id)) seen.set(id,new Set());
      seen.get(id).add(m.role);
      if(seen.get(id).size===2) {
        const shown=now();
        pairs.push({id,sent:+m.sent,rendered:shown,latency_ms:shown-Number(m.sent)});
        if(id%10===0) queue=queue.then(()=>updatePlan(id,Number(m.sent)));
      }
    }
    if (m.kind==="done") {
      complete=true;
      try {
        await queue;
        const first=Math.min(...pairs.map(p=>p.sent));
        const duration=(Math.max(...pairs.concat(plans).map(p=>p.rendered))-first)/1000;
        $("#stats").textContent=pairs.length+" reading pairs · "+plans.length+
          " maps · "+(pairs.length/duration).toFixed(1)+" pairs/s";
        $("#evidence").textContent=JSON.stringify({test,pairs,plans,duration,info:m});
        $("#status").textContent="Finished";
      } catch(e) {$("#status").textContent=e.message;}
      buttons(false);
    }
  };
  ws.onclose=()=>{if(!complete){$("#status").textContent="Connection closed";buttons(false);}};
}
try {
  await Promise.all([8901,8902,8903].map(p=>import("http://127.0.0.1:"+p+"/component.js")));
  const wasm=await loadFilter();
  $("#status").textContent="Ready";
  for(const button of document.querySelectorAll("button")) button.onclick=()=>run(button.id,wasm);
  buttons(false);
} catch(e) {$("#status").textContent=e.message;}
