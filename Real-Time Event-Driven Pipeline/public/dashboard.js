const $ = x => document.querySelector(x);
function log(text) {
  const li = document.createElement("li");
  li.textContent = text;
  $("ol").append(li);
}
function toggle(disabled) {
  for(const b of document.querySelectorAll("button")) b.disabled = disabled;
}
function start(mode) {
  toggle(true);
  const rows = [], seen = {seats:new Set(),alerts:new Set()};
  $("ol").replaceChildren();
  $("#numbers").textContent = $("#report").textContent = "";
  $("#state").textContent = "Starting workers…";
  for(const role of Object.keys(seen)) {
    const panel = $("#" + role);
    panel.querySelector("progress").value = 0;
    panel.querySelector("strong").textContent="Waiting";
    panel.querySelector("output").textContent="0 received";
  }
  const ws = new WebSocket("ws://" + location.host + "/live?case=" + mode);
  let done = false;
  ws.onmessage = event => {
    const received = performance.timeOrigin + performance.now();
    const m = JSON.parse(event.data);
    if(m.kind === "start") {
      log("Redis " + m.redis + " · " + m.events + " readings");
      $("#state").textContent = "Receiving live results";
      for(const el of document.querySelectorAll("progress")) el.max = m.events;
    } else if (m.kind === "result") {
      const seq = +m.seq, panel = $("#" + m.role), set = seen[m.role];
      rows.push({role:m.role,seq,stream_id:m.stream_id,sent_ms:+m.sent,received_ms:received,
                 latency_ms:received-Number(m.sent),recovered:+m.recovery,used:+m.used,text:m.text});
      set.add(seq);
      panel.querySelector("strong").textContent=m.text;
      panel.querySelector("progress").value=set.size;
      panel.querySelector("output").textContent=set.size + " received · #" + seq;
      if(+m.recovery) log("Recovered pending reading #" + seq);
    } else if(m.kind === "done") {
      done = true;
      const elapsed = (received-rows[0].sent_ms)/1000;
      const count = [...seen.seats].filter(id=>seen.alerts.has(id)).length;
      $("#numbers").textContent=count+" complete pairs · "+rows.length+" messages · "+
        (count/elapsed).toFixed(1)+" pairs/s through the final status message";
      if(m.failure) log("Before restart — seats " + m.before_restart.seats +
        ", alerts " + m.before_restart.alerts + ", pending " + m.pending_before_restart);
      log("Pending now — seats " + m.pending_end.seats + ", alerts " + m.pending_end.alerts);
      $("#report").textContent=JSON.stringify({meta:m,rows});
      $("#state").textContent="Finished · " + count + "/" + m.events + " pairs";
      toggle(false);
    } else {
      log(m.text);
      $("#state").textContent=m.text;
    }
  };
  ws.onclose = () => {
    if (!done) { log("Connection closed before completion."); $("#state").textContent="Interrupted"; toggle(false); }
  };
}
$("#normal").onclick=()=>start("normal");
$("#failure").onclick=()=>start("failure");
