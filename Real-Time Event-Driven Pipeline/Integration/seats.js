class Seats extends HTMLElement {
  connectedCallback() {
    this.attachShadow({mode:"open"}).innerHTML =
      '<strong style="font-size:32px">Ready</strong><div></div>';
  }
  show(row) {
    this.shadowRoot.querySelector("strong").textContent = row.text;
    this.shadowRoot.querySelector("div").textContent = row.used + " of 30 in use · reading #" + row.seq;
  }
}
customElements.define("desk-seats",Seats);
