"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {integer, cents, quote, purchase, compare, ranges} = require("../pack-compare/cost.js");

const a = quote({size:"12", price:"21", minimum:"1", freight:"18", threshold:""}, "A");
const b = quote({size:"20", price:"36.00", minimum:"4", freight:"12", threshold:"175"}, "B");

test("example matches published guide", () => {
  const r = compare(a,b,95);
  assert.equal(r.first.total,18600);
  assert.equal(r.second.total,18000);
  assert.equal(r.savings,600);
  assert.equal(r.winner,"B");
  assert.equal(r.first.extra,1);
  assert.equal(r.second.extra,5);
});
test("shipping can make buying an extra pack cheaper", () => {
  const result = purchase({...b,freight:4000},80);
  assert.equal(result.packs,5);
  assert.equal(result.freight,0);
  assert.equal(result.required,4);
});
test("equal cost favors fewer packs and equal quotes tie", () => {
  assert.equal(purchase({...b,freight:3600},80).packs,4);
  assert.equal(compare(a,a,10).winner,"Tie");
});
test("zero prices and inclusive thresholds", () => {
  assert.equal(purchase({...a, price:0,threshold:100},1).total,1800);
  assert.equal(purchase({...a,threshold:2100},12).total,2100);
  assert.equal(purchase({...a,threshold:0},1).freight,0);
  assert.equal(purchase(b,1).packs,4);
});
test("exact decimal parsing and guarded inputs", () => {
  assert.equal(cents("0.29"),29);
  assert.equal(cents("20.1"),2010);
  for (const invalid of ["","1e3","-1","12.345","$2","99999999","1,50","Infinity"]) {
    assert.throws(() => cents(invalid), RangeError);
  }
  for (const invalid of ["","0","1.1","-5","100001","10abc"]) {
    assert.throws(() => integer(invalid), RangeError);
  }
});
test("quantity bands cover every unit once", () => {
  const bands = ranges(a,b,75,115);
  assert.ok(bands.length>1);
  let n=75, previous;
  for(const run of bands) {
    assert.equal(run.start,n);
    assert.notEqual(run.winner,previous);
    for (;n<=run.end;n++) assert.equal(compare(a,b,n).winner,run.winner);
    previous=run.winner;
  }
  assert.equal(n,116);
});
test("upper limits preserve integer precision", () => {
  const result=purchase({size:1, price:999999999, minimum:1, freight:999999999, threshold:null},100000);
  assert.equal(BigInt(result.total),999999999n*100001n);
});
test("compare optimum to exhaustive pack enumeration", () => {
  // The largest qualifying threshold here is 37 cents, all demands <= 21.
  for(const price of [0,1,3,7,28])
    for(const freight of [0,1,5,20])
      for(const threshold of [null,0,6,13,37])
        for(const minimum of [1,4])
          for(const size of [1,3,10])
            for(let units=1;units<=21;units++) {
              let best=Infinity, count;
              for(let packs=minimum; packs<=40; packs++) {
                if (packs*size < units) continue;
                const cost=price*packs + ((threshold===null || price*packs<threshold) ? freight : 0);
                if (cost<best) {best=cost; count=packs;}
              }
              const got=purchase({size, price, freight, minimum, threshold},units);
              assert.equal(got.total,best);
              assert.equal(got.packs,count);
            }
});
