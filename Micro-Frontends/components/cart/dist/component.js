(() => {
  class ShopCart extends HTMLElement {
    constructor(){super();this.items=new Map();this.handleAdd=e=>{const p=e.detail; if(!p || !Number.isFinite(p.price)) return;const row=this.items.get(p.id)||{...p,count:0};row.count++;this.items.set(p.id,row);this.render();};}
    connectedCallback(){
      if(!this.shadowRoot) this.attachShadow({mode:"open"});
      document.addEventListener("shop:add",this.handleAdd);
      this.render();
    }
    disconnectedCallback(){document.removeEventListener("shop:add",this.handleAdd);}
    render(){
      const rows=[...this.items.values()];
      const count=rows.reduce((sum,p)=>sum+p.count,0);
      const total=rows.reduce((sum,p)=>sum+p.price*p.count,0);
      const root=this.shadowRoot;
      root.innerHTML='<style>:host{display:block}h2{margin:0 0 16px;font-size:20px}p{color:#55717a}article{display:flex;justify-content:space-between;border-bottom:1px solid #dce7e8;padding:12px 0}button{background:#fff;color:#086c65;border:1px solid #afc8c6;border-radius:8px;padding:8px 12px;cursor:pointer;margin-top:14px}</style><h2>Cart</h2>';
      if(!rows.length){const p=document.createElement("p");p.textContent="No bookings selected.";root.append(p);}
      for(const row of rows){const el=document.createElement("article");const name=document.createElement("span");name.textContent=row.name+" × "+row.count;const price=document.createElement("strong");price.textContent=(row.price*row.count).toFixed(2)+" OMR";el.append(name,price);root.append(el);}
      const clear=document.createElement("button");clear.textContent="Clear cart";clear.onclick=()=>{this.items.clear();this.render();};root.append(clear);
      this.dispatchEvent(new CustomEvent("shop:cart-change",{detail:{count,total},bubbles:true,composed:true}));
    }
  }
  customElements.define("shop-cart",ShopCart);
})();
