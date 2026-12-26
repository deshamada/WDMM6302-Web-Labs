class Alerts extends HTMLElement {
  connectedCallback() {
    this.attachShadow({mode:"open"}).innerHTML='<p style="font-weight:650">Waiting for an alert</p>';
  }
  show(row) {
    const p=this.shadowRoot.querySelector("p");
    p.textContent = row.text + " · alert #" + row.seq;
    p.style.color = row.text === "Busy" ? "#a84616" : "#00675a";
  }
}
customElements.define("desk-alerts",Alerts);
