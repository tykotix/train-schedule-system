import test from "node:test";
import assert from "node:assert/strict";

delete process.env.ENCRYPTION_SECRET;
const { encryptPassengerRecord: enc, decryptPassengerRecord: dec } =
  await import("../src/lib/src/lib/security.ts");

test("WB-07: round trip with the default-secret fallback", () => {
  assert.equal(dec(enc("ID-12345")), "ID-12345");
});
