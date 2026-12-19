const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const temp = fs.mkdtempSync(require("node:os").tmpdir() + "/festi-");
const capture = process.env.CAPTURE;
if (capture) fs.mkdirSync(capture, { recursive: true });
const { AxeBuilder } = require("@axe-core/playwright");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/usr/bin/chromium",
  });
  try {
    for (const width of [1440, 390, 768, 320]) {
      const ctx = await browser.newContext({
        viewport: { width, height: 1000 },
        permissions: ["clipboard-read", "clipboard-write"],
      });
      const page = await ctx.newPage();
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      page.on("request", (r) => {
        if (
          r.url().startsWith("http") &&
          !r.url().startsWith("http://127.0.0.1:8080/")
        )
          errors.push(r.url());
      });
      await page.goto("http://127.0.0.1:8080/");
      await page.evaluate(() => document.fonts.ready);
      async function snap(name) {
        assert(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
          name + " overflow " + width,
        );
        if (
          width === 1440 &&
          [
            "home",
            "parcel",
            "linked",
            "refundCard",
            "bengali",
            "replacement",
            "compare",
            "help",
            "repeat",
            "awsLocal",
          ].includes(name)
        ) {
          await page.evaluate(() =>
            Promise.allSettled(document.getAnimations().map((a) => a.finished)),
          );
          const checks = await new AxeBuilder({ page }).analyze();
          assert.deepEqual(
            checks.violations.map((v) => [v.id, v.nodes.map((n) => n.target)]),
            [],
          );
        }
        if (capture && width === 1440) {
          await page.waitForTimeout(300);
          await page.screenshot({ path: capture + "/" + name + ".png" });
        }
      }
      await snap("home");
      if (width <= 390) {
        const demo = await page.locator("#refundDemo").boundingBox();
        assert(demo.y + demo.height <= 568);
      }
      const badges = await page
        .locator("#examples button > i:first-child")
        .evaluateAll((items) =>
          items.map((item) => {
            const css = getComputedStyle(item);
            const glyph = getComputedStyle(item, "::before");
            return [
              css.width === css.height,
              css.borderRadius,
              css.backgroundColor,
              glyph.backgroundColor,
              glyph.maskImage,
            ];
          }),
        );
      assert.equal(badges.length, 6);
      assert.equal(new Set(badges.map((item) => item[2])).size, 6);
      for (const [square, radius, , ink, mask] of badges) {
        assert(square);
        assert.equal(radius, "50%");
        assert.equal(ink, "rgb(255, 255, 255)");
        assert.match(mask, /assets\/icons\//);
      }
      if (width === 390 && capture)
        await page.screenshot({
          path: capture + "/mobile.png",
          fullPage: true,
        });
      const click = (sel) => page.locator(sel).click();
      async function check(expected) {
        await click("#check");
        await page.locator("#report").waitFor({ timeout: 15000 });
        assert.equal(await page.locator("#level").innerText(), expected);
      }
      for (let i of width === 1440 ? [0, 1, 2, 3, 4, 5] : [0, 5]) {
        await page.locator("#examples button").nth(i).click();
        await check(i === 5 ? "Few indicators" : "High risk");
        await snap(
          ["parcel", "voucher", "cashback", "charity", "sale", "routine"][i],
        );
        if (!i) {
          await click("#copy");
          await page.waitForFunction(
            () => document.getElementById("feedback").textContent,
          );
          assert(
            !(
              await page.evaluate(() => navigator.clipboard.readText())
            ).includes("parcel.example"),
          );
          await click("#family");
          await page.locator("#postcard").waitFor();
          await snap("family");
          const [download] = await Promise.all([
            page.waitForEvent("download"),
            click("a[download]"),
          ]);
          assert(fs.statSync(await download.path()).size > 30000);
          await click("#close");
        }
        await click("#again");
        assert.equal(await page.locator("#msg").inputValue(), "");
      }
      if (width === 1440 || width === 320) {
        await page.fill("#msg", "আপনার ব্যাংক অ্যাকাউন্ট বন্ধ হবে, এখনই ক্লিক করুন https://bank.example");
        await check("High risk");
        assert.match(await page.innerText("#bangla"), /উচ্চ ঝুঁকি/);
        await snap("bengali");
        await click("#again");
        await page.fill("#msg", "আপনি কেমন আছেন");
        await check("Few indicators");
        assert.match(await page.innerText("#bangla"), /যাচাই/);
        await click("#again");
        assert.equal(await page.textContent("#bangla"), "");
      }
      for (const name of ["guide", "how", "help"]) {
        await click("nav [data-dialog=" + name + "]");
        await snap(name);
        await page.keyboard.press("Escape");
      }
      await click("#practice");
      await snap("practice");
      for (const i of [0, 1, 0, 1, 1, 0]) {
        await page.locator(".choices button").nth(i).click();
        await click("#content .primary");
      }
      assert.match(await page.locator("#content").innerText(), /6 of 6/);
      await page.keyboard.press("Escape");
      if (width === 1440) {
        await page.fill(
          "#msg",
          "Email person@example.org, OTP 345678, +91 9988776655",
        );
        await click("#mask");
        assert.equal(
          await page.inputValue("#msg"),
          "Email [email], OTP [code], [number]",
        );
        await page.fill(
          "#msg",
          "Urgent: pay a fee at https://shop.example@other.example/path?token=privatevalue",
        );
        await check("High risk");
        assert.match(await page.innerText("#links"), /other\[\.\]example/);
        assert(!(await page.innerText("#links")).includes("privatevalue"));
        assert((await page.locator("#evidence mark").count()) >= 2);
        await click("#again");
        assert.equal(await page.innerText("#evidence"), "");
        execFileSync("qrencode", [
          "-s",
          "10",
          "-o",
          temp + "/qr.png",
          "upi://pay?pa=demo@ybl&pn=Sample%20Shop&am=499&cu=INR",
        ]);
        execFileSync("python3", [
          "-c",
          `from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(980,260),'white')
ImageDraw.Draw(im).multiline_text((40,45),'Your Christmas parcel is held.\\nPay a fee immediately at\\nhttps://parcel.example',font=ImageFont.truetype('NotoSans-Regular.ttf',42),fill='black')
im.save('${temp}/image.png')`,
        ]);
        for (const mode of ["image", "qr"]) {
          await click("[data-mode=" + mode + "]");
          await page.setInputFiles("#file", temp + "/" + mode + ".png");
          await page.locator("#msg").waitFor();
          await snap(mode + "Input");
          await check(mode === "qr" ? "Review carefully" : "High risk");
          if (mode === "qr")
            assert.match(await page.locator("#details").innerText(), /499 INR/);
          await snap(mode + "Result");
          await click("#again");
        }
      }
      await click("#compare");
      await click("#addItem");
      assert.equal(await page.locator("#sources textarea").count(), 3);
      await page.locator(".remove").last().click();
      await page.locator("#caseExamples button").first().click();
      await snap("compare");
      if (width === 1440) {
        await page.fill("#sources .source:nth-child(2) textarea", "");
        await page
          .locator("#sources .source:nth-child(2) input")
          .last()
          .setInputFiles(temp + "/qr.png");
        await page.waitForFunction(() =>
          document
            .querySelectorAll("#sources textarea")[1]
            .value.startsWith("upi:"),
        );
      }
      await click("#runCase");
      await page.locator("#caseResults").waitFor({ timeout: 16000 });
      await snap("linked");
      assert(await page.locator(".route span").evaluateAll(
        labels => labels.every(el => el.scrollWidth <= el.clientWidth),
      ));
      assert.equal(await page.innerText("#caseVerdict h3"), "High risk");
      assert.equal(await page.locator(".route").count(), 2);
      assert.deepEqual(
        await page.locator("#singleItems summary span").allTextContents(),
        ["Few indicators", "Review carefully"],
      );
      const [summary] = await Promise.all([
        page.waitForEvent("download"),
        click("#saveSummary"),
      ]);
      const output = fs.readFileSync(await summary.path(), "utf8");
      assert.match(output, /High risk/);
      assert.doesNotMatch(output, /499|@ybl|Winter Desk|Sample Shop|upi:\/\//);
      await click("#caseHelp");
      await page.selectOption("#incident", "code");
      await page.locator("#recovery input").first().check();
      assert.match(await page.innerText("#progress"), /1 of/);
      await page.keyboard.press("Escape");
      await click("#caseHelp");
      assert.equal(await page.locator("#recovery input:checked").count(), 0);
      await click("#close");
      await click("#editCase");
      assert(await page.locator(".source:first-child textarea:focus").count());
      await click("#eraseCase");
      assert.deepEqual(
        await page
          .locator("#sources textarea")
          .evaluateAll((els) => els.map((e) => e.value)),
        ["", ""],
      );
      await click("#exitCase");
      await click("#refundDemo");
      await page.locator("#caseResults").waitFor();
      assert.equal(await page.locator(".route").count(), 2);
      await click("#caseFamily");
      const card = await page.locator("#postcard").getAttribute("aria-label");
      assert.match(card, /High risk.*UPI.*यूपीआई/);
      assert.doesNotMatch(card, /499|@|winter|upi:\/\//i);
      await snap("refundCard");
      await click("#close");
      await click("#editCase");
      await click("#eraseCase");
      await click("#exitCase");
      await click("#compare");
      if (width === 1440) {
        for (const [i, query] of ["pa=market@ybl&am=450", "pa=other@ybl&am=4500"].entries()) {
          const file = temp + "/payment" + i + ".png";
          const uri = "upi://pay?" + query + "&pn=Winter%20Market&cu=INR";
          execFileSync("qrencode", ["-s", "10", "-o", file, uri]);
          const source = page.locator("#sources .source").nth(i);
          await source.locator("input").last().setInputFiles(file);
          await page.waitForFunction(
            ({ i, uri }) => document.querySelectorAll("#sources textarea")[i].value === uri,
            { i, uri },
          );
        }
      } else {
        await page.getByText("A replacement QR", { exact: true }).click();
      }
      await click("#runCase");
      await page.locator(".payments").waitFor();
      await snap("replacement");
      assert.equal(await page.innerText("#caseVerdict h3"), "High risk");
      assert.deepEqual(await page.locator(".payments .differs").allTextContents(),
        ["market@ybl", "₹450", "other@ybl", "₹4500"]);
      assert.equal(await page.isVisible("#caseFamily"), false);
      const [privateFile] = await Promise.all([
        page.waitForEvent("download"), click("#saveSummary"),
      ]);
      const body = fs.readFileSync(await privateFile.path(), "utf8");
      assert.match(body, /Recipient and amount differ/);
      assert.doesNotMatch(body, /@|₹|Winter Market|upi:\/\//i);
      await click("#editCase");
      await click("#eraseCase");
      await click("#exitCase");
      if (width === 1440 || width === 320) {
        await click("#compare");
        const fields = page.locator("#sources textarea");
        await fields.first().fill("Your winter sale refund of ₹649 will be credited to your original payment method.");
        await fields.nth(1).fill("upi://pay?pa=cafe@ybl&am=99&cu=INR");
        await click("#runCase");
        await page.locator("#caseResults").waitFor();
        assert.equal(await page.locator(".route").count(), 0);
        assert.equal(await page.innerText("#caseVerdict h3"), "Review carefully");
        await click("#editCase");
        await click("#addItem");
        await fields.nth(2).fill("upi://pay?pa=winter@ybl&am=649&cu=INR");
        await click("#runCase");
        await page.locator(".route").first().waitFor();
        assert.equal(await page.innerText("#caseVerdict h3"), "High risk");
        assert.match(await page.innerText(".moneyFlow"), /Item 3/);
        assert.deepEqual(await page.locator(".route strong").allTextContents(), ["₹649", "₹649"]);
        await click("#editCase");
        await fields.nth(1).fill("upi://pay?pa=cafe@ybl&am=649&cu=INR");
        await click("#runCase");
        await page.locator("#caseResults").waitFor();
        assert.equal(await page.locator(".route").count(), 0);
        assert.equal(await page.isVisible("#caseFamily"), false);
        await click("#editCase");
        await click("#eraseCase");
        await click("#exitCase");
      }
      const local =
        (await page.locator("body").getAttribute("data-runtime")) ===
        "AWS LOCAL";
      if (process.env.REQUIRE_AWS_LOCAL) assert(local);
      if (local && [1440, 390].includes(width)) {
        await click("#systemView");
        await page.locator(".healthStep").first().waitFor();
        assert.match(await page.innerText("#content"), /ACTIVE/);
        await snap("awsLocal");
        await click("#close");
        assert.equal(
          await page.evaluate(() =>
            localStorage.getItem("festishield.watch.v1"),
          ),
          null,
        );
        const watchCalls = [];
        page.on("request", (req) => {
          if (req.url().endsWith("/watch")) watchCalls.push(req.postData());
        });
        await page.locator("#examples button").first().click();
        await check("High risk");
        await click("#watchSingle button");
        await page.getByText("Forget", { exact: true }).waitFor();
        await page.reload();
        await page.fill(
          "#msg",
          "Winter sale at https://parcel.example/other?token=privatevalue",
        );
        await click("#check");
        await page.locator("#watchSingle.matched button").waitFor();
        await snap("repeat");
        assert.equal(await page.innerText("#category"), "Shopping offer");
        assert(!/parcel|privatevalue|winter/i.test(watchCalls.join("")));
        await click("#watchSingle button");
        await page.getByText("Watch for 7 days", { exact: true }).waitFor();
        await click("#again");
        await page.fill("#msg", "upi://pay?pa=sample@ybl&am=5&cu=INR");
        await check("Review carefully");
        await click("#watchSingle button");
        await page.getByText("Forget", { exact: true }).waitFor();
        await click("#manageWatch");
        page.once("dialog", (d) => d.accept());
        await page.getByText("Clear private watch", { exact: true }).click();
        await page.getByText("All saved destinations cleared.").waitFor();
        assert(!/sample@ybl|parcel|privatevalue/i.test(watchCalls.join("")));
        assert.equal(
          await page.evaluate(() =>
            localStorage.getItem("festishield.watch.v1"),
          ),
          null,
        );
        await click("#close");
      }
      assert.deepEqual(errors, []);
      await ctx.close();
      console.log(width, "passed");
    }
  } finally {
    await browser.close();
    fs.rmSync(temp, { recursive: true, force: true });
  }
})();
