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
