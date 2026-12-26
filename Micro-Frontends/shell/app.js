const mode=new URLSearchParams(location.search).get("mode")==="monolith"?"monolith":"mfe";
const names=["catalog","cart","summary"];
const ports={catalog:8101,cart:8102,summary:8103};
const origin=location.hostname.includes(":")?"["+location.hostname.replace(/[\[\]]/g,"")+"]":location.hostname;
const urls=Object.fromEntries(names.map(n=>[n,location.protocol+"//"+origin+":"+ports[n]+"/component.js"]));
const started=performance.now();
const outcomes=mode==="mfe"
  ? await Promise.allSettled(names.map(n=>import(urls[n])))
  : await import("/bundle.js").then(()=>names.map(()=>({status:"fulfilled"})),reason=>names.map(()=>({status:"rejected",reason})));
const failed=[];
for(const n of ["summary","cart","catalog"]){
  const panel=document.getElementById(n);
  if(outcomes[names.indexOf(n)].status==="fulfilled" && customElements.get("shop-"+n)){
    panel.replaceChildren(document.createElement("shop-"+n));
  }else{
    failed.push(n);panel.textContent=n+" unavailable";panel.classList.add("error");
  }
}
const ready=performance.now();
document.getElementById("status").textContent=(mode==="mfe"?"Independent micro-frontends":"Single frontend bundle")+" · "+(failed.length?"Partial availability": "All components ready");
document.documentElement.dataset.ready="true";
function report(){
  const nav=performance.getEntriesByType("navigation")[0];
  const resources=performance.getEntriesByType("resource").filter(r=>r.name.endsWith("/component.js")||r.name.endsWith("/bundle.js"));
  const visible=resources.reduce((a,r)=>a+r.decodedBodySize,0);
  const m={mode,ready_ms:ready,component_loading_ms:ready-started,resource_count:resources.length,component_decoded_bytes:visible,page_load_ms:nav?.loadEventEnd||null,failed};
  window.labMetrics=m;
  document.getElementById("metrics").textContent=JSON.stringify(m,null,2);
}
report();
if (document.readyState === "complete") setTimeout(report, 0);
else addEventListener("load", () => setTimeout(report, 0));
