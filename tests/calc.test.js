const test = require("node:test");
const assert = require("node:assert");
const C = require("../site/calc.js");

test("marks", () => assert.deepStrictEqual(C.marksNeeded(18, 40, 100), { need: 22, possible: true }));
test("attendance", () => {
  assert.strictEqual(C.attendance(30, 40, 75).canMiss, 0);
  assert.strictEqual(C.attendance(36, 40, 75).canMiss, 8);
  assert.strictEqual(C.attendance(20, 40, 75).mustAttend, 40);
});
test("cgpa", () => assert.strictEqual(C.cgpa([[8, 20], [9, 20]]), 8.5));
test("plan", () => assert.strictEqual(C.plan(["a", "b", "c"], 2).flat().length, 3));
