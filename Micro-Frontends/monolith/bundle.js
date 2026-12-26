(() => {
  const catalog = [{id:1,name:"Studio desk",price:12},{id:2,name:"Meeting room",price:20},{id:3,name:"Private office",price:30}];
  class ShopCatalog extends HTMLElement {
    connectedCallback() {
      if (this.shadowRoot) return;
      const root = this.attachShadow({mode:"open"});
      root.innerHTML = '<style>:host{display:block} h2{margin:0 0 16px;font-size:20px} article{display:flex;justify-content:space-between;align-items:center;padding:12px 0;border-bottom:1px solid #dce7e8} button{border:0;background:#086c65;color:white;border-radius:8px;padding:8px 12px;cursor:pointer} small{display:block;color:#55717a;margin-top:4px}</style><h2>Catalog</h2>'+catalog.map(p=>'<article><div>'+p.name+'<small>'+p.price+' OMR</small></div><button data-id="'+p.id+'">Add</button></article>').join('');
      root.addEventListener("click", e => {
        const button = e.target.closest("button");
        if (!button) return;
        const product=catalog.find(p=>p.id===Number(button.dataset.id));
        if(product) this.dispatchEvent(new CustomEvent("shop:add",{detail:product,bubbles:true,composed:true}));
      });
    }
  }
  customElements.define("shop-catalog",ShopCatalog);
})();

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

(() => {
  class ShopSummary extends HTMLElement {
    constructor(){super();this.count=0;this.total=0;this.handleChange=e=>{this.count=e.detail.count;this.total=e.detail.total;this.render();};}
    connectedCallback(){if(!this.shadowRoot)this.attachShadow({mode:"open"});document.addEventListener("shop:cart-change",this.handleChange);this.render();}
    disconnectedCallback(){document.removeEventListener("shop:cart-change",this.handleChange);}
    render(){this.shadowRoot.innerHTML='<style>:host{display:block}h2{font-size:20px;margin:0 0 16px}p{color:#55717a}strong{font-size:28px;color:#086c65;display:block;margin:8px 0}</style><h2>Booking summary</h2><p>Selected items: <span id="count">'+this.count+'</span></p><p>Total due</p><strong id="total">'+this.total.toFixed(2)+' OMR</strong><p>Demo only · no payment</p>';}
  }
  customElements.define("shop-summary",ShopSummary);
})();
