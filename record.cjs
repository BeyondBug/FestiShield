// Capture a complete refund check in a fresh Chromium profile on loopback.
const { chromium } = require("playwright-core");
const { execFileSync } = require("node:child_process");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

(async () => {
  const dir = process.argv[2];
  fs.mkdirSync(dir, { recursive: true });
  const qr = path.join(dir, "sample.png");
  const uri = "upi://pay?pa=winter@demo.invalid&pn=Winter%20Desk&am=499&cu=INR";
  execFileSync("qrencode", ["-s", "14", "-o", qr, uri]);
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1260, height: 1040 }, deviceScaleFactor: 2,
    });
    const shots = {};
    async function capture(name, ...selectors) {
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(350);
      shots[name] = await page.evaluate((selectors) => {
        const result = {};
        for (const s of selectors) {
          const { x, y, width, height } = document.querySelector(s).getBoundingClientRect();
          result[s] = [x + scrollX, y + scrollY, width, height];
        }
        return result;
      }, selectors);
      await page.screenshot({ path: path.join(dir, name + ".png"), fullPage: true });
    }
    const click = (s) => page.locator(s).click();
    // Keep real pointer movements, presses and loading states in the cut.
    const cdp = await page.context().newCDPSession(page);
    async function press(name, selector) {
      const target = page.locator(selector);
      await target.scrollIntoViewIfNeeded();
      const box = await target.boundingBox();
      const x = box.x + box.width * 0.8, y = box.y + box.height * 0.7;
      await cdp.send("Runtime.evaluate", { expression: `{
        const dot = document.body.appendChild(document.createElement("div"));
        dot.id="demoCursor";
        Object.assign(dot.style, {position:"fixed",width:"20px",height:"20px",pointerEvents:"none",
          borderRadius:"100%",zIndex:1000,background:"#155cea",border:"3px solid white",
          boxShadow:"0 0 0 7px #155cea55"});
        dot.onmove=e=>{dot.style.left=e.clientX-10+"px";dot.style.top=e.clientY-10+"px"};
        addEventListener("mousemove",dot.onmove);
      }` });
      for (let i = 0; i <= 8; i++) {
        await page.mouse.move(x - (8-i) * 10, y + (8-i) * (y > 900 ? -5 : 5));
        if (i === 8) {
          await page.mouse.down();
          await page.evaluate(() => document.querySelector("#demoCursor").style.background = "#f16c35");
        }
        await page.screenshot({path:path.join(dir, name+i+".jpg"),fullPage:true,quality:94});
      }
      await page.mouse.up();
      await page.evaluate(() => {
        const dot = document.querySelector("#demoCursor");
        removeEventListener("mousemove",dot.onmove);
        dot.remove();
      });
    }
    const fields = page.locator("#sources textarea");
    async function read(text) {
      await click("#compare");
      await fields.first().fill(text);
      const second = page.locator(".source").nth(1);
      await second.locator("input").last().setInputFiles(qr);
      await page.waitForFunction(uri => document.querySelectorAll("#sources textarea")[1].value === uri, uri);
    }
    await page.goto("http://127.0.0.1:8080/");
    assert.equal(await page.getAttribute("body", "data-runtime"), "AWS LOCAL");
    await capture("home", "#compare", "#composer", ".intro");
    await read("Your winter refund of ₹499 is ready.");
    await capture("editor", "#sources", "#runCase", ".source:nth-child(2)", "#caseEditor .casePanel");
    await press("submit", "#runCase");
    await page.waitForSelector("#watchCase button");
    assert.equal(await page.innerText("#caseVerdict h3"), "High risk");
    assert.deepEqual(await page.locator("#singleItems summary span").allTextContents(),
      ["Few indicators", "Review carefully"]);
    const boxes = ["#caseResults", "#caseVerdict", ".moneyFlow", "#findings",
      "#watchCase", "#watchCase button", "#singleItems", "#systemView"];
    await capture("decision", ...boxes);
    await click("#singleItems details:first-child summary");
    await capture("message", "#singleItems", "#singleItems details:first-child");
    await click("#singleItems details:first-child summary");
    await click("#singleItems details:last-child summary");
    await capture("request", "#singleItems", "#singleItems details:last-child");
    await click("#singleItems details:last-child summary");
    await click("#systemView");
    await page.waitForSelector(".healthStep");
    assert.match(await page.innerText("#modal"), /DynamoDB Local · ACTIVE/);
    await capture("health", "#modal", ".healthStep:nth-child(3)", ".healthStep:last-child");
    await click("#close");
    await press("save", "#watchCase button");
    await page.getByText("Saved to private watch", {exact:true}).waitFor();
    await capture("saved", ...boxes);
    await page.reload();
    await read("Your ₹499 winter sale refund will be credited to your original payment method.");
    await capture("second", "#sources", "#runCase");
    await click("#runCase");
    await page.waitForSelector("#watchCase.matched button");
    assert.equal(await page.innerText("#caseVerdict h3"), "High risk");
    await capture("repeat", ...boxes);
    await press("forget", "#watchCase button");
    await page.getByText("Watch for 7 days", {exact:true}).waitFor();
    await capture("forgot", "#watchCase", "#caseFamily", "#singleItems");
    await click("#manageWatch");
    await page.getByText(/Nothing saved yet/).waitFor();
    await capture("empty", "#modal");
    await click("#close");
    await press("share", "#caseFamily");
    await page.waitForSelector("#postcard");
    await capture("family", "#modal", "#postcard");
    const [file] = await Promise.all([page.waitForEvent("download"), click("a[download]")]);
    await file.saveAs(path.join(dir, "card.png"));
    fs.writeFileSync(path.join(dir,"boxes.json"), JSON.stringify(shots, null, 2));
    console.log("Verified the ₹499 decision, actual QR decode, AWS health, save, repeat, forget and card.");
  } finally {
    await browser.close();
  }
})().catch(e => {console.error(e);process.exitCode = 1;});
