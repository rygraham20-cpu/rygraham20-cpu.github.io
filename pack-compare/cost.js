/* Whole packs, integer US cents. Keep this engine independent of the DOM. */
"use strict";

function integer(raw, label, limit = 100000) {
  if (!/^\d{1,6}$/.test(raw) || Number(raw) < 1 || Number(raw) > limit) {
    throw new RangeError(label + " must be a whole number from 1 to " + limit + ".");
  }
  return Number(raw);
}

function cents(raw, label) {
  if (!/^\d{1,7}(\.\d{1,2})?$/.test(raw)) {
    throw new RangeError(label + " needs a nonnegative dollar value up to 9999999.99, with at most two decimals.");
  }
  const [whole, fraction = ""] = raw.split(".");
  return 100 * Number(whole) + Number(fraction.padEnd(2, "0"));
}

function quote(values, name) {
  return {
    size: integer(values.size, name + " units per pack"),
    minimum: integer(values.minimum, name + " minimum packs"),
    price: cents(values.price, name + " price"),
    freight: cents(values.freight, name + " freight"),
    threshold: values.threshold === "" ? null : cents(values.threshold, name + " freight threshold")
  };
}

function purchase(q, units) {
  const required = Math.max(q.minimum, Math.ceil(units / q.size));
  const subtotal = required * q.price;
  const shipping = q.threshold !== null && subtotal >= q.threshold ? 0 : q.freight;
  // With nonnegative prices the only potentially cheaper larger order is
  // the first one qualifying for free freight. Ties use fewer packs.
  const next = shipping && q.threshold !== null && q.price > 0
    ? Math.ceil(q.threshold / q.price) : required;
  const upgrade = next > required && next * q.price < subtotal + shipping;
  const packs = upgrade ? next : required;
  const freight = upgrade ? 0 : shipping;
  return {packs, required, freight, goods: packs * q.price,
    total: packs * q.price + freight, extra: packs * q.size - units};
}

function compare(a, b, units) {
  const first = purchase(a, units);
  const second = purchase(b, units);
  const difference = first.total - second.total;
  return {first, second, winner: difference === 0 ? "Tie" : difference < 0 ? "A" : "B",
    savings: Math.abs(difference)};
}

function ranges(a, b, low, high) {
  const runs = [];
  for (let n = low; n <= high; n++) {
    const {winner} = compare(a, b, n);
    const last = runs[runs.length - 1];
    if (last && last.winner === winner) last.end = n;
    else runs.push({start: n, end: n, winner});
  }
  return runs;
}

if (typeof module !== "undefined") module.exports = {integer, cents, quote, purchase, compare, ranges};
