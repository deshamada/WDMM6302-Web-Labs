const $ = s=>document.querySelector(s);
const delay = ms => new Promise(resolve=>setTimeout(resolve,ms));
let lastGood, manualId = 100;
const deadline = 300;

// A separate controller and a fresh timeout belong to each attempt.
async function fetchOnce(id, attempt, protect, replay) {
  const controller = new AbortController();
  const timer = protect ? setTimeout(()=>controller.abort(),deadline) : null;
  try {
    const params = new URLSearchParams({id,attempt,replay:replay?1:0});
    const response = await fetch("/api/desks?"+params, {cache:"no-store",signal:controller.signal});
    if (!response.ok) return {code:"HTTP "+response.status};
    const data = await response.json();
    return {code:"200",data};
  } catch(e) {
    return {code:e.name==="AbortError" ? "timeout" : "network"};
  } finally {
    clearTimeout(timer);
  }
}

async function requestReading(id, protect, replay) {
  const start=performance.now(), history=[];
  const finish=(kind,data)=>({id,kind,attempts:history.length,history:history.join(" → "),
    shown:data?.reading ?? null,free:data?.free ?? null,
    ms:Math.round((performance.now()-start)*10)/10});
  for (let i=0; i<=(protect?3:0); i++) {
    if(i) await delay(40*2**(i-1));
    const answer=await fetchOnce(id,i,protect,replay);
    history.push(answer.code);
    if(answer.data) {
      lastGood = answer.data;
      return finish("fresh",answer.data);
    }
  }
  return protect && lastGood ? finish("cached",lastGood) : finish("failed",null);
}

function show(r) {
  $("section").dataset.mode=r.kind;
  $("#value").textContent = r.shown===null ? "Unavailable" : r.free+" desks free";
  $("#note").textContent = r.kind==="cached" ? "Last known value from #"+r.shown+" · may be stale" :
    r.kind==="fresh" ? "Fresh reading #"+r.shown : "No value to show";
  const tr=$("tbody").insertRow();
  tr.dataset.mode=r.kind;
  for (const value of [r.id,r.history,r.kind,r.shown===null?"—":"#"+r.shown,r.ms.toFixed(1)])
    tr.insertCell().textContent=value;
}

async function test(mode) {
  const protect=mode!=="plain", replay=mode!=="manual";
  const buttons=document.querySelectorAll("button");
  buttons.forEach(b=>b.disabled=true);
  const rows=[];
  $("tbody").replaceChildren();
  $("#report").textContent="";
  const count=replay?20:1;
  for(let i=1;i<=count;i++) {
    $("#summary").textContent="Running "+i+" of "+count;
    const row=await requestReading(replay?i:++manualId,protect,replay);
    rows.push(row);
    show(row);
  }
  const stats={mode,online:navigator.onLine,logical:count,
    fresh:rows.filter(r=>r.kind==="fresh").length,
    cached:rows.filter(r=>r.kind==="cached").length,
    failed:rows.filter(r=>r.kind==="failed").length,
    attempts:rows.reduce((n,r)=>n+r.attempts,0)};
  $("#report").textContent=JSON.stringify({stats,rows});
  $("#summary").textContent="Finished · "+stats.fresh+" fresh · "+stats.cached+
    " cached · "+stats.failed+" unavailable · "+stats.attempts+" attempts";
  buttons.forEach(b=>b.disabled=false);
}
for (const b of document.querySelectorAll("button")) b.onclick=()=>test(b.id);
