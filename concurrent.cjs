// Exercise the single Lambda emulator with overlapping local browser requests.
const assert = require("node:assert/strict");

(async () => {
  const cases = [
    ["Send your OTP", "High risk"],
    ["Happy Christmas at home", "Few indicators"],
    ["Paise paane ke liye QR scan karo", "High risk"],
    ["Your package was delivered at noon.", "Few indicators"],
  ];
  await Promise.all(cases.map(async ([message, expected]) => {
    const res = await fetch("http://127.0.0.1:8080/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
      signal: AbortSignal.timeout(18000),
    });
    assert.equal(res.status, 200);
    assert.equal((await res.json()).level, expected);
  }));
  console.log("Four concurrent scans returned their own expected verdicts");
})();
