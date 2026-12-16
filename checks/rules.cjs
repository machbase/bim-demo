const assert = require("node:assert/strict");
const { evaluate, windowValues, exclude } = require("../jsh/rules.js");
const rules = require("../config/rules.json");
const eight = (v) => Array(8).fill(v);
const occ = eight(0);
const water = (values, o = occ) => evaluate(values, o, [], true, rules).status;
const power = (base, o = occ) =>
  evaluate(eight(2), o, Array(7).fill(eight(base)), false, rules).status;
for (const [ml, status] of [
  [19999, "NORMAL"],
  [20000, "ALERT"],
  [20001, "ALERT"],
])
  assert.equal(water(eight(ml / 1e6)), status);
assert.equal(water([0, 0, 0, 0, 0.036, 0.036, 0.036, 0.036]), "NORMAL");
assert.equal(water(eight(0.036)), "ALERT");
assert.equal(power(1), "ALERT");
assert.equal(power(0), "UNKNOWN");
assert.equal(power(1.01), "NORMAL");
const occupied = occ.slice();
occupied[5] = 1;
assert.equal(water(eight(0.036), occupied), "NORMAL");
assert.equal(power(1, occupied), "NORMAL");
const slots = occ.map((v, i) => [i * 3600000, v, 60]);
assert.deepEqual(windowValues(slots, 0), occ);
slots[2][2] = 59;
const missing = windowValues(slots, 0);
assert.equal(missing, null);
assert.equal(water(eight(0.036), missing), "UNKNOWN");
assert.equal(water(missing), "UNKNOWN");
assert.equal(power(1, missing), "UNKNOWN");
assert.equal(exclude("meter", 0, []), "noArea");
assert.equal(exclude(null, 0, []), "noMeter");
assert.equal(exclude("meter", 12, []), "incomplete");
console.log("night, occupancy, threshold, exclusion pass");
