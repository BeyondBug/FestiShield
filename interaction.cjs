// Control response ordering to reproduce a user selecting two images quickly.
const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  });
  try {
    const page = await browser.newPage();
    await page.goto("http://127.0.0.1:8080/");
    await page.fill("#msg", "upi://pay?pa=private@ybl&am=818");
    await page.click("#check");
    await page.click("#back");
    await page.click("#clear");
    for (const id of ["details", "evidence"])
      assert.equal(await page.textContent("#" + id), "");
    await page.click("#compare");
    await page.click("#addItem");
    await page.locator(".remove").last().click();
    assert.ok(await page.locator(".source:last-child textarea:focus").count());
    const fields = page.locator("#sources textarea");
    const reads = [];
    let notify;
    await page.route("**/extract/qr", (route) => {
      reads.push(route); notify();
    });
    async function start(index) {
      const sent = new Promise(resolve => { notify = resolve; });
      await page.locator(".source").nth(index).locator("input").last()
        .setInputFiles({name: "test.png", mimeType: "image/png", buffer: Buffer.from("fixture")});
      await sent;
    }
    async function finish(index, text) {
      await reads[index].fulfill({ json: { text } });
      await page.waitForFunction(() => !document.querySelector(".source button:disabled"));
    }
    await start(0);
    await start(1);
    await reads[1].fulfill({json: {text: "second"}});
    await page.waitForFunction(() => document.querySelectorAll(".source textarea")[1].value === "second");
    await finish(0, "first");
    assert.equal(await fields.first().inputValue(), "first");
    assert.equal(await fields.last().inputValue(), "second");
    await page.click("#eraseCase");
    await start(0);
    await fields.first().fill("manual correction");
    await finish(2, "late result");
    assert.equal(await fields.first().inputValue(), "manual correction");
    await start(1);
    await page.click("#eraseCase");
    await finish(3, "stale result");
    assert.equal(await fields.last().inputValue(), "");
    console.log("Independent uploads, manual correction and clear passed");
  } finally {
    await browser.close();
  }
})();
