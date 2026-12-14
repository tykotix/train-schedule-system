import test from "node:test";
import assert from "node:assert/strict";

process.env.ENCRYPTION_SECRET ||= "test-only-secret";
const { encryptPassengerRecord: enc, decryptPassengerRecord: dec } =
  await import("../src/lib/src/lib/security.ts");

test("WB-01: encrypt valid passenger data", () => {
  assert.match(enc("ID-12345"), /^[0-9a-f]{24}:[0-9a-f]{32}:[0-9a-f]{16}$/);
});
test("WB-02: decrypt valid encrypted data", () => {
  assert.equal(dec(enc("ID-12345")), "ID-12345");
});
test("WB-03: empty string round trip", () => {
  assert.equal(dec(enc("")), "");
});
test("WB-04: modified authentication tag is rejected", () => {
  const [iv, tag, data] = enc("ID-12345").split(":");
  const bad = (tag[0] === "0" ? "1" : "0") + tag.slice(1);
  assert.throws(() => dec(`${iv}:${bad}:${data}`));
});
test("WB-05: invalid format is rejected", () => {
  assert.throws(() => dec("invalid"));
});
test("WB-06: same input gives different output", () => {
  assert.notEqual(enc("ID-12345"), enc("ID-12345"));
});
