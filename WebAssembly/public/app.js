import { loadFilter, prepare } from "./filter.js";
const $ = s => document.querySelector(s);
const status = $("#status"), run = $("#run"), file = $("#file");
const before = $("#before"), after = $("#after");
const ctx = before.getContext("2d", {willReadFrequently: true});
const sizes = [[128,72], [320,180], [640,360], [1280,720], [1920,1080]];
let wasm;

function draw() {
  const frame = ctx.getImageData(0,0,before.width,before.height);
  const buffers = prepare(wasm, new Uint32Array(frame.data.buffer));
  buffers.methods.roundtrip();
  frame.data.set(new Uint8ClampedArray(buffers.copy.buffer));
  after.getContext("2d").putImageData(frame,0,0);
}

function sampleFrame() {
  const gradient = ctx.createLinearGradient(15,0,510,350);
  gradient.addColorStop(0,"#17335c");
  gradient.addColorStop(.52,"#df7676");
  gradient.addColorStop(1,"#f7ce78");
  ctx.fillStyle = gradient;
  ctx.fillRect(0,0,640,360);
  ctx.fillStyle="#ffe5a3";
  ctx.beginPath();
  ctx.arc(444,152,68,0,Math.PI*2);
  ctx.fill();
  for (let i=0; i<4; i++) {
    ctx.beginPath();
    ctx.moveTo(0,360);
    for(let x=0;x<=640;x+=4)
      ctx.lineTo(x,188+37*i+33*Math.sin(x/90+i*1.57)+18*Math.cos(x/43+i));
    ctx.lineTo(640,360);
    ctx.fillStyle=["#9a4564","#713259","#472d51","#142c45"][i];
    ctx.fill();
  }
  draw();
}

function check(b) {
  b.methods.js();
  for (const name of ["scalar","simd","roundtrip"]) {
    b.outside.fill(0);
    b.methods[name]();
    const pixels = name === "roundtrip" ? b.copy : b.outside;
    for (let i=0; i<pixels.length; i++)
      if (pixels[i] !== b.js[i]) throw Error(name + " mismatch at pixel " + i);
  }
}

function synthetic(n) {
  const input = new Uint32Array(n);
  let x = 42;
  for (let i=0; i<n; i++) {
    x = (Math.imul(x,1664525) + 1013904223) >>> 0;
    input[i]=x;
  }
  return input;
}

function timing(fn, loops) {
  const start = performance.now();
  for(let i=0;i<loops;i++) fn();
  return (performance.now()-start)/loops;
}

async function measure() {
  run.disabled = file.disabled = true;
  $("#report").textContent = "";
  $("tbody").replaceChildren();
  const rows = [];
  check(prepare(wasm,synthetic(101)));
  for (const [w,h] of sizes) {
    status.textContent = "Testing " + w + " × " + h + "…";
    await new Promise(resolve=>setTimeout(resolve,20));
    const b = prepare(wasm, synthetic(w*h));
    check(b);
    const keys = Object.keys(b.methods);
    const loops = Math.max(3, Math.ceil(4000000/(w*h)));
    for (const key of keys) timing(b.methods[key],loops*2);
    const samples = [];
    for (let i=0; i<21; i++) {
      const row = {width:w, height:h, batch:i+1, frames:loops};
      for (let j=0; j<keys.length; j++) {
        const key = keys[(j+i)%keys.length];
        row[key] = timing(b.methods[key],loops);
      }
      samples.push(row);
      rows.push(row);
    }
    const tr = $("tbody").insertRow();
    tr.insertCell().textContent = w + " × " + h;
    for(const k of keys) tr.insertCell().textContent =
      samples.map(r=>r[k]).sort((a,b)=>a-b)[10].toFixed(4);
  }
  $("#report").textContent = JSON.stringify(rows);
  status.textContent = "Complete. All three Wasm paths matched JavaScript pixel for pixel.";
  run.disabled = file.disabled = false;
}

function error(e) {
  status.textContent = "Error — " + e.message;
  $("#report").textContent = JSON.stringify({error:e.message});
}
run.onclick = () => measure().catch(error);
file.onchange = async () => {
  if (!file.files.length) return;
  try {
    const bitmap = await createImageBitmap(file.files[0]);
    const scale = Math.min(640/bitmap.width,360/bitmap.height);
    ctx.clearRect(0,0,640,360);
    ctx.drawImage(bitmap,(640-bitmap.width*scale)/2,(360-bitmap.height*scale)/2,
                  bitmap.width*scale,bitmap.height*scale);
    bitmap.close();
    draw();
    status.textContent="Preview updated. The timing test uses repeatable synthetic images.";
  } catch(e) { error(e); }
};
$("label").onkeydown = e=>{if(e.key==="Enter") file.click();};
try {
  wasm = await loadFilter();
  sampleFrame();
  status.textContent = "Ready. The two previews use the same source pixels.";
  run.disabled = false;
} catch(e) { error(e); }
