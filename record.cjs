// Record only the built-in fictional refund example in a fresh browser.
const { chromium } = require("playwright-core");
const fs = require("node:fs");
const path = require("node:path");

(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    await page.goto("http://127.0.0.1:8080/");
    await page.evaluate(() => document.fonts.ready);
    const mouse = await page.context().newCDPSession(page);
    // Use a visible pointer in the recording without changing the app.
    await mouse.send("Runtime.evaluate", {
      expression: `{
        const dot = document.body.appendChild(document.createElement("div"));
        Object.assign(dot.style, {position:"fixed",width:"22px",height:"22px",
          background:"#1655ed",border:"4px solid white",borderRadius:"50%",
          boxShadow:"0 0 0 8px #1655ed44",pointerEvents:"none",zIndex:9999});
        addEventListener("mousemove",e=>{
          dot.style.left=e.clientX-11+"px";
          dot.style.top=e.clientY-11+"px";
        });
      }`,
    });
    let x = 510, y = 520;
    for (const [scene, selectors] of [
      ["compare", ["#compare", "#caseExamples button:first-child"]],
      ["linked", ["#runCase"]],
    ]) {
      const dir = path.join(process.argv[2], scene);
      fs.mkdirSync(dir, { recursive: true });
      let index = 0;
      const frame = () => page.screenshot({
        path: path.join(dir, String(index++).padStart(3, "0") + ".jpg"),
        quality: 93,
      });
      for (const selector of selectors) {
        const target = page.locator(selector);
        await target.scrollIntoViewIfNeeded();
        const box = await target.boundingBox();
        for (let i = 1; i <= 12; i++) {
          x += (box.x + box.width / 2 - x) / (13 - i);
          y += (box.y + box.height / 2 - y) / (13 - i);
          await page.mouse.move(x, y);
          await frame();
        }
        await target.click();
        for (let i = 0; i < 5; i++) await frame();
      }
      if (scene === "linked") await page.locator(".route").first().waitFor();
      await page.waitForTimeout(650);
      await frame();
      fs.writeFileSync(path.join(dir, "count"), String(index));
    }
  } finally {
    await browser.close();
  }
})();
