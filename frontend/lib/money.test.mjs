import assert from "node:assert/strict";
import { test } from "node:test";
import { formatHundredths, splitHint, toHundredths } from "./money.mjs";

test("parses amounts without float errors", () => {
  assert.equal(toHundredths("0.29"), 29);
  assert.equal(toHundredths("12.5"), 1250);
  assert.equal(toHundredths("1.005"), null);
  assert.equal(toHundredths("-3"), null);
  assert.equal(toHundredths(""), null);
});

test("formats positive and negative values", () => {
  assert.equal(formatHundredths(5), "0.05");
  assert.equal(formatHundredths(-1250), "-12.50");
});

test("reports what is left to assign", () => {
  assert.equal(splitHint("exact", "10", ["4", "5"]), "1.00 left to assign.");
  assert.equal(splitHint("percentage", "10", ["60", "50"]), "10.00% too much.");
  assert.equal(splitHint("exact", "10", ["5", "5"]), "Adds up correctly.");
});
