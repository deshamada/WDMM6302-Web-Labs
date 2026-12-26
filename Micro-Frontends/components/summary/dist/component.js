(() => {
  class ShopSummary extends HTMLElement {
    constructor(){super();this.count=0;this.total=0;this.handleChange=e=>{this.count=e.detail.count;this.total=e.detail.total;this.render();};}
    connectedCallback(){if(!this.shadowRoot)this.attachShadow({mode:"open"});document.addEventListener("shop:cart-change",this.handleChange);this.render();}
    disconnectedCallback(){document.removeEventListener("shop:cart-change",this.handleChange);}
    render(){this.shadowRoot.innerHTML='<style>:host{display:block}h2{font-size:20px;margin:0 0 16px}p{color:#55717a}strong{font-size:28px;color:#086c65;display:block;margin:8px 0}</style><h2>Booking summary</h2><p>Selected items: <span id="count">'+this.count+'</span></p><p>Total due</p><strong id="total">'+this.total.toFixed(2)+' OMR</strong><p>Demo only · no payment</p>';}
  }
  customElements.define("shop-summary",ShopSummary);
})();
