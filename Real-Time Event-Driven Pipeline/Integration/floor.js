class Floor extends HTMLElement {
  connectedCallback() {
    const root=this.attachShadow({mode:"open"});
    root.innerHTML='<canvas width="360" height="244" style="width:100%"></canvas><div>Waiting for the floor plan</div>';
    this.canvas=root.querySelector("canvas");
    this.ctx=this.canvas.getContext("2d",{willReadFrequently:true});
  }
  show(plan, stale, gray) {
    const ctx=this.ctx;
    ctx.fillStyle="#f4f8f7";
    ctx.fillRect(0,0,360,244);
    ctx.font="bold 14px system-ui";
    ctx.textAlign="center";
    for(let i=0;i<30;i++) {
      const x=8+i%6*58, y=6+Math.floor(i/6)*47;
      ctx.fillStyle=plan.occupied.includes(i)?"#993d14":"#037b70";
      ctx.fillRect(x,y,52,40);
      ctx.fillStyle="white";
      ctx.fillText(String(i+1),x+26,y+25);
    }
    if(stale) {
      const image=ctx.getImageData(0,0,360,244);
      const b=gray(new Uint32Array(image.data.buffer));
      b.methods.roundtrip();
      image.data.set(new Uint8Array(b.copy.buffer));
      ctx.putImageData(image,0,0);
      if (!b.copy.every(p=>(p&255)===((p>>>8)&255) && (p&255)===((p>>>16)&255)))
        throw Error("A cached frame retained color");
    }
    this.shadowRoot.querySelector("div").textContent =
      (stale?"Saved plan · unavailable now":"Teal is free · brown is occupied")+" · #"+plan.id;
    return this.canvas;
  }
}
customElements.define("desk-floor",Floor);
