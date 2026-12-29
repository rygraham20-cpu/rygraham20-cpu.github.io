"use strict";
const get = id => document.getElementById(id);
const usd = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"});
const dollars = amount => usd.format(amount / 100);

function readQuote(side) {
  const values = {};
  for (const key of ["size", "price", "minimum", "freight", "threshold"]) {
    values[key] = get(key + side).value.trim();
  }
  return quote(values, side);
}

function row(title, ...values) {
  const tr = document.createElement("tr");
  const th = document.createElement("th");
  th.scope = "row";
  th.textContent = title;
  tr.append(th);
  for (const value of values) {
    const td = document.createElement("td");
    td.textContent = value;
    tr.append(td);
  }
  get("body").append(tr);
}

function refresh() {
  get("body").replaceChildren();
  get("ranges").replaceChildren();
  get("details").hidden = true;
  try {
    const n = integer(get("need").value.trim(), "Demand");
    const a = readQuote("A"), b = readQuote("B");
    const {first, second, winner, savings} = compare(a, b, n);
    get("message").textContent = winner === "Tie" ? "Equal delivered cost" :
      "Supplier " + winner + " saves " + dollars(savings);
    row("Packs", first.packs, second.packs);
    row("Extra units", first.extra, second.extra);
    row("Goods", dollars(first.goods), dollars(second.goods));
    row("Freight", dollars(first.freight), dollars(second.freight));
    row("Total", dollars(first.total), dollars(second.total));
    get("freight").textContent = [first, second].map((order,i) =>
      order.packs > order.required ? "Supplier " + ["A","B"][i] +
      " includes " + (order.packs - order.required) + " additional pack(s) to save on freight." : ""
    ).join(" ").trim();
    const low = Math.max(1, n - 20), high = Math.min(100000, n + 20);
    get("window").textContent = "Lowest cost for each quantity from " + low + " to " + high + " units.";
    for (const run of ranges(a, b, low, high)) {
      const item = document.createElement("li");
      const count = run.start === run.end ? run.start : run.start + "–" + run.end;
      item.textContent = count + (count === 1 ? " unit · " : " units · ") +
        (run.winner === "Tie" ? "Tie" : "Supplier " + run.winner);
      get("ranges").append(item);
    }
    get("details").hidden = false;
  } catch (error) {
    if (!(error instanceof RangeError)) throw error;
    get("message").textContent = error.message;
  }
}
get("inputs").addEventListener("input", refresh);
get("inputs").addEventListener("reset", () => setTimeout(refresh, 0));
get("inputs").addEventListener("submit", event => event.preventDefault());
refresh();
