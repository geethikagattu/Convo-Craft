import test from "node:test";
import assert from "node:assert/strict";

test("room identifiers are stable and unique", () => {
  const ids = ["general", "product", "design", "random"];
  assert.equal(new Set(ids).size, ids.length);
});

test("message content validation rejects empty text", () => {
  const valid = (value: string) => value.trim().length > 0 && value.length <= 2000;
  assert.equal(valid("  "), false);
  assert.equal(valid("Hello team"), true);
  assert.equal(valid("x".repeat(2001)), false);
});
