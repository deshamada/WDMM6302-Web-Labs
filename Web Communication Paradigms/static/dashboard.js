"use strict";
const encoder = new TextEncoder();
function panel(id) {
  const el = document.getElementById(id), seen = new Set();
  let total = 0, requests = 0, bytes = 0;
  const show = (selector, value) => el.querySelector(selector).textContent = value;
  return {
    status: message => show(".status", message),
    request: () => show(".requests", ++requests),
    update: (raw) => {
      bytes += encoder.encode(raw).length;
      show(".bytes", bytes);
      let event = JSON.parse(raw);
      show(".temp", event.temperature.toFixed(2) + " °C");
      if (seen.has(event.id)) return;
      seen.add(event.id);
      total += Math.max(0, Date.now() - event.generated_ms);
      show(".updates", seen.size);
      show(".latency", (total / seen.size).toFixed(1) + " ms");
    }
  };
}
const polling = panel("polling"), sse = panel("sse"), ws = panel("websocket");
async function poll() {
  polling.request();
  try {
    let response = await fetch("/api/latest", {cache:"no-store"});
    if (!response.ok) throw new Error("HTTP " + response.status);
    if (response.status !== 204) polling.update(await response.text());
    polling.status("Online");
  } catch (error) { polling.status("Error: " + error.message); }
}
poll(); setInterval(poll, 2000);
const stream = new EventSource("/events");
stream.onopen = () => {sse.request(); sse.status("Streaming");};
stream.onmessage = e => sse.update(e.data);
stream.onerror = () => sse.status("Reconnecting");
const socket = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");
const ping = document.getElementById("ping");
socket.onopen = () => { ws.request(); ws.status("Connected"); ping.disabled = false; };
socket.onmessage = e => { if (e.data === "pong") { ws.status("Pong received"); return; } ws.update(e.data); };
socket.onclose = () => { ws.status("Disconnected"); ping.disabled = true;};
socket.onerror = () => ws.status("Error");
ping.onclick = () => socket.send("ping");
