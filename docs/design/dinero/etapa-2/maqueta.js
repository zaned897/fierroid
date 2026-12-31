/* Maqueta #177. Estado efimero de ejemplo, sin fetch, sesiones ni almacenamiento. */
const $ = (selector) => document.querySelector(selector);
const money = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN", maximumFractionDigits: 2 });
const labels = { alimento: "Alimento", sanidad: "Sanidad", mano_obra: "Mano de obra", instalaciones: "Instalaciones", transporte: "Transporte", otros: "Otros" };
const types = { gasto: "Gasto", compra: "Compra", venta: "Venta" };
const examples = [
  { id: "01-palabras", amount: "3000", note: "Gasté tres mil pesos en alimento para todo el hato.", question: "", missing: "" },
  { id: "04-sin-monto", amount: "", note: "Compré alimento para el rancho, no anoté cuánto pagué.", question: "¿Cuál fue el monto en pesos?", missing: "amount" },
  { id: "22-periodo-ambiguo", amount: "3000", note: "Compré alimento por $3000 para el hato, me dura un mes.", question: "¿Qué fechas abarca el gasto?", missing: "period" },
];
let proposals;
let confirmed;
let selected;
let view = "money";
let moneyView = "pending";
let available = true;
const form = $("#edit-form");
const edit = $("#edit-dialog");
const discard = $("#discard-dialog");
const voidDialog = $("#void-dialog");
let selectedMovement = null;

function destination(item) {
  return item.scope === "hato" ? "Todo el hato" : item.scope === "corral" ? `Corral ${item.corral}` : item.animal;
}

function feedback(text) {
  $("#feedback").textContent = text;
  $("#feedback").hidden = false;
}

function render() {
  const hasPending = available && proposals.length > 0;
  $("#nav-count").hidden = !hasPending;
  $("#nav-count").textContent = proposals.length;
  $("#nav-count").setAttribute("aria-label", `${proposals.length} propuestas pendientes`);
  $("#pending-tab").hidden = !hasPending;
  $("#tab-count").textContent = proposals.length;
  $("#pending-label").textContent = `${proposals.length} por revisar`;
  if (!hasPending) moneyView = "summary";
  $("#inbox").hidden = view !== "money" || moneyView !== "pending";
  $("#summary").hidden = view !== "money" || moneyView !== "summary";
  $("#diary").hidden = view !== "diary";
  $("#money-tabs").hidden = view !== "money";
  $("#page-title").textContent = view === "money" ? "Inversión" : "Diario";
  for (const button of document.querySelectorAll("[data-view]")) {
    if (button.dataset.view === view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  }
  for (const button of document.querySelectorAll(".tabs button")) button.removeAttribute("aria-current");
  $(`#${moneyView === "pending" ? "pending" : "summary"}-tab`).setAttribute("aria-current", "page");
  $("#diary-notice").hidden = !hasPending || !proposals.some((item) => item.id === "01-palabras");
  $("#proposal-list").replaceChildren();
  for (const item of proposals) {
    const card = $("#proposal-template").content.firstElementChild.cloneNode(true);
    card.dataset.id = item.id;
    card.querySelector("h3").textContent = labels[item.category];
    card.querySelector(".amount").textContent = item.amount ? money.format(item.amount) : "Monto por aclarar";
    card.querySelector(".amount").classList.toggle("unknown", !item.amount);
    card.querySelector(".amount-unit").hidden = !item.amount;
    card.querySelector("blockquote").textContent = item.note;
    card.querySelector(".destination").textContent = destination(item);
    card.querySelector(".period").textContent = item.missing === "period" ? "Por aclarar" : "Sin periodo";
    const state = card.querySelector(".proposal-state");
    state.textContent = item.missing === "amount" ? "Falta el monto" : item.missing === "period" ? "Falta el periodo" : "Listo para revisar";
    state.classList.toggle("needs-info", Boolean(item.missing));
    card.querySelector(".question").hidden = !item.question;
    card.querySelector(".question").textContent = item.question;
    card.querySelector(".incomplete-hint").hidden = !item.missing;
    card.querySelector('[data-action="confirm"]').disabled = Boolean(item.missing);
    for (const button of card.querySelectorAll("[data-action]")) {
      button.setAttribute("aria-label", `${button.textContent} propuesta de ${labels[item.category].toLowerCase()}${item.amount ? ` por ${money.format(item.amount)}` : " sin monto"}`);
      button.addEventListener("click", () => act(item, button.dataset.action));
    }
    $("#proposal-list").append(card);
  }
  const active = confirmed.filter((item) => !item.voided);
  for (const [kind, target] of [["gasto", "#total"], ["compra", "#purchases"], ["venta", "#sales"]]) {
    const cents = active.filter((item) => item.kind === kind).reduce((sum, item) => sum + Math.round(Number(item.amount) * 100), 0);
    $(target).textContent = money.format(cents / 100);
  }
  $("#ledger-body").replaceChildren();
  for (const item of active) {
    const row = document.createElement("tr");
    for (const text of [`${types[item.kind]}${item.kind === "gasto" ? ` · ${labels[item.category]}` : ""}`, destination(item), item.date, money.format(item.amount)]) {
      const cell = document.createElement("td"); cell.textContent = text; row.append(cell);
    }
    row.lastElementChild.className = "numeric";
    const actions = document.createElement("td");
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "remove-concept";
    remove.textContent = "Eliminar";
    remove.setAttribute("aria-label", `Eliminar concepto de ${item.kind === "gasto" ? labels[item.category].toLowerCase() : types[item.kind].toLowerCase()} por ${money.format(item.amount)}`);
    remove.addEventListener("click", () => {
      selectedMovement = item;
      $("#void-concept").textContent = `${types[item.kind]}${item.kind === "gasto" ? ` · ${labels[item.category]}` : ""} · ${money.format(item.amount)} · ${destination(item)}`;
      voidDialog.showModal();
    });
    actions.append(remove); row.append(actions);
    $("#ledger-body").append(row);
  }
  if (!active.length) {
    const row = document.createElement("tr"); const cell = document.createElement("td");
    cell.colSpan = 5; cell.textContent = confirmed.length ? "No tienes conceptos vigentes en este ejemplo." : "Todavía no has confirmado movimientos en este ejemplo.";
    row.append(cell); $("#ledger-body").append(row);
  }
  const voided = confirmed.filter((item) => item.voided);
  $("#voided-history").hidden = !voided.length;
  $("#voided-title").textContent = `Ver conceptos anulados (${voided.length})`;
  $("#voided-list").replaceChildren();
  for (const item of voided) {
    const entry = document.createElement("li");
    entry.textContent = `${types[item.kind]}${item.kind === "gasto" ? ` · ${labels[item.category]}` : ""} · ${money.format(item.amount)} · ${item.date} · Anulado`;
    $("#voided-list").append(entry);
  }
}

function resolve(item, action) {
  if (action === "confirm") confirmed.push({ ...item });
  proposals = proposals.filter((p) => p.id !== item.id);
  render();
  feedback(action === "confirm" ? `${types[item.kind]} de ${money.format(item.amount)} confirmado en el ejemplo.` : "Propuesta descartada en el ejemplo. La nota del Diario se conserva.");
  $("#contenido").focus({ preventScroll: true });
}

function act(item, action) {
  selected = item;
  if (action === "confirm") return resolve(item, "confirm");
  if (action === "discard") { discard.showModal(); return; }
  form.reset();
  form.elements.kind.value = item.kind;
  form.elements.category.value = item.category;
  form.elements.amount.value = item.amount;
  form.elements.date.value = item.date;
  form.elements.scope.value = item.scope;
  $("#edit-source").textContent = item.note;
  $("#edit-question").hidden = !item.question;
  $("#edit-question").textContent = item.question;
  $("#form-error").hidden = true;
  updateFields();
  edit.showModal();
}

function updateFields() {
  const expense = form.elements.kind.value === "gasto";
  const scope = expense ? form.elements.scope.value : "animales";
  $("#category-field").hidden = !expense;
  $("#scope-field").hidden = !expense;
  $("#corral-field").hidden = scope !== "corral";
  form.elements.corral.required = scope === "corral";
  $("#animals-field").hidden = scope !== "animales";
  form.elements.animal.required = scope === "animales";
  $("#period-fields").hidden = !expense;
  const needsPeriod = expense && (selected.missing === "period" || form.elements.start.value || form.elements.end.value);
  form.elements.start.required = Boolean(needsPeriod);
  form.elements.end.required = Boolean(needsPeriod);
  form.elements.start.disabled = !expense;
  form.elements.end.disabled = !expense;
  form.elements.end.min = form.elements.start.value;
  $("#period-required").textContent = needsPeriod ? "(por aclarar)" : "(opcional)";
}

form.addEventListener("change", updateFields);
form.addEventListener("input", () => {
  form.elements.amount.setCustomValidity("");
  $("#form-error").hidden = true;
});
form.addEventListener("submit", (event) => {
  if (event.submitter.value === "cancel") return;
  event.preventDefault();
  const literal = form.elements.amount.value.trim();
  const amount = literal.replaceAll(",", "");
  if (!/^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?$/.test(literal)
      || Number(amount) <= 0 || Number(amount) > 9999999999.99) {
    $("#form-error").hidden = false;
    $("#form-error").textContent = "Escribe un monto mayor que cero, con hasta dos decimales.";
    form.elements.amount.focus(); return;
  }
  const kind = form.elements.kind.value;
  if (kind === "gasto" && form.elements.scope.value === "corral" && !form.elements.corral.value.trim()) {
    $("#form-error").hidden = false;
    $("#form-error").textContent = "Indica a qué corral corresponde el gasto.";
    form.elements.corral.focus(); return;
  }
  const item = { ...selected, kind, amount, date: form.elements.date.value,
    category: kind === "gasto" ? form.elements.category.value : null,
    scope: kind === "gasto" ? form.elements.scope.value : "animales",
    corral: form.elements.corral.value.trim(), animal: form.elements.animal.value,
    start: form.elements.start.value, end: form.elements.end.value };
  edit.close(); resolve(item, "confirm");
});
discard.addEventListener("close", () => {
  if (discard.returnValue === "discard") resolve(selected, "discard");
  discard.returnValue = "";
});
voidDialog.addEventListener("close", () => {
  if (voidDialog.returnValue === "void" && selectedMovement && !selectedMovement.voided) {
    selectedMovement.voided = true;
    render();
    feedback("Concepto anulado en el ejemplo. Ya no cuenta en el total; la nota y el registro original se conservan.");
    $("#contenido").focus({ preventScroll: true });
  }
  voidDialog.returnValue = "";
  selectedMovement = null;
});
for (const button of document.querySelectorAll("[data-view]")) button.addEventListener("click", () => {
  view = button.dataset.view; $("#feedback").hidden = true; render();
});
$("#summary-tab").addEventListener("click", () => { moneyView = "summary"; render(); });
$("#pending-tab").addEventListener("click", () => { moneyView = "pending"; render(); });
$("#review-notice").addEventListener("click", () => { view = "money"; moneyView = "pending"; render(); $("#inbox-title").scrollIntoView({ block: "start" }); });
$("#detection").addEventListener("change", () => { available = $("#detection").value === "on"; moneyView = "pending"; $("#feedback").hidden = true; render(); });
function reset() {
  proposals = examples.map((item) => ({ kind: "gasto", category: "alimento", scope: "hato", date: "2026-11-15", ...item }));
  confirmed = []; selected = null; selectedMovement = null; view = "money"; moneyView = "pending"; available = true;
  $("#voided-history").open = false;
  $("#detection").value = "on"; $("#feedback").hidden = true; render();
}
$("#reset").addEventListener("click", reset);
reset();
