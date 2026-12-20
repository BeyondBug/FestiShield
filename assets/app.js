const $ = (id) => document.getElementById(id);
const examples = {
  Parcel:
    "Your Christmas parcel is held. Pay ₹9 within 10 minutes at https://parcel.example/release",
  Voucher: "You won a New Year gift voucher! Send OTP to claim immediately.",
  Cashback: "Scan QR and enter UPI PIN to receive ₹500 cashback.",
  Charity:
    "Urgent winter relief donation! Transfer money to help@ybl immediately.",
  Sale: "Winter sale! 90% off, pay advance now at deals.example",
  Routine: "Your order will arrive tomorrow. Track it in the app.",
};
const labels = [
  "Parcel delivery",
  "Gift voucher",
  "UPI cashback",
  "Charity appeal",
  "Winter sale",
  "Routine text",
];
const icons = [
  "package",
  "gift",
  "badge-indian-rupee",
  "heart-handshake",
  "shopping-bag",
  "mail-check",
];
const advice = [
  "An unexpected redelivery fee can be a way to collect card details. Look up tracking in the shopping app you already use.",
  "An unsolicited prize should not require a login code. Check your rewards directly in the issuer’s app.",
  "Entering a PIN to approve a UPI payment sends money. A reward does not require your PIN.",
  "Find the charity’s official site separately. Compare the donation address and resist pressure to transfer immediately.",
  "Look up the seller outside the offer. Extreme discounts paired with advance payments merit a second look.",
  "An order update without links or demands can be routine. Verify it directly if you were not expecting an order.",
];
const cloud = document.body.dataset.runtime === "AWS LAMBDA";
const textOnly = ["TEXT ONLY", "HOSTED TEXT"].includes(document.body.dataset.runtime);
const msg = $("msg"),
  check = $("check");
let mode = "text",
  revision = 0,
  warning = "",
  reading = "",
  busy = false;
function iconize() {
  document.querySelectorAll("[data-i]").forEach((i) => {
    i.style.setProperty("--icon", "url(/assets/icons/" + i.dataset.i + ".svg)");
    i.setAttribute("aria-hidden", "true");
  });
}
function node(tag, text) {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
}
function withIcon(b, name, txt) {
  const i = document.createElement("i");
  i.dataset.i = name;
  b.replaceChildren(i, txt);
}
function notice(text = "") {
  $("notice").textContent = text;
}
function change() {
  revision++;
  $("refundDemo").hidden = !!msg.value;
  notice();
  $("count").textContent =
    msg.value.length.toLocaleString("en-US") + " / 4,000";
  $("clear").hidden = !msg.value;
  $("paste").hidden = !!msg.value;
  $("mask").hidden = !msg.value || /^upi:\/\//i.test(msg.value.trim());
}
function tab(next) {
  mode = next;
  revision++;
  notice();
  document
    .querySelectorAll("[data-mode]")
    .forEach((b) => b.setAttribute("aria-pressed", b.dataset.mode === mode));
  $("input").hidden = next !== "text";
  $("upload").hidden = next === "text";
  $("pick").textContent =
    next === "qr" ? "Choose a QR code" : "Choose a screenshot";
  check.querySelector("span").textContent =
    next === "text" ? "Check for scams" : "Choose image";
  $("hint").textContent =
    mode === "text"
      ? cloud
        ? "Text goes to AWS Mumbai. Remove personal details and codes."
        : document.body.dataset.runtime === "HOSTED TEXT" ? "Text is sent to Vercel for scanning. Remove personal details and codes." : "Remove personal details and codes before checking."
      : "Images stay on this device. Review extracted text before checking.";
}
document
  .querySelectorAll("[data-mode]")
  .forEach((b) => (b.onclick = () => tab(b.dataset.mode)));
$("runtime").textContent = cloud ? "AWS Mumbai" : "On this device";
if (textOnly) {
  $("runtime").textContent = document.body.dataset.runtime === "HOSTED TEXT" ? "Hosted text scan" : "Local text only";
  document.querySelectorAll('[data-mode]:not(#text)').forEach(b => b.hidden = true);
  $("compare").querySelector("small").textContent = "Compare texts or pasted UPI requests";
  document.querySelector("#caseEditor .casePanel > p").textContent =
    "Compare messages and pasted UPI requests. Image reading is off in text-only mode.";
}
msg.oninput = change;
$("mask").onclick = () => {
  const original = msg.value;
  const redacted = original
    .replace(/[\w.+-]+@[\w.-]+\.[a-z]{2,}/gi, "[email]")
    .replace(
      /\b(otp|pin|cvv|code|passcode)(\s*(?:is|:|-)?\s*)\d{3,8}\b/gi,
      "$1$2[code]",
    )
    .replace(
      /\b\d{4,8}(?=\s+(?:is )?(?:your )?(?:otp|pin|passcode|code)\b)/gi,
      "[code]",
    )
    .replace(/(?:\+?\d[ -]?){9,18}\d\b/g, "[number]");
  if (redacted === original)
    return notice(
      "No obvious emails, long numbers or labelled codes found. Check manually for other private information.",
    );
  msg.value = redacted;
  change();
  notice(
    "Masked likely private details on this device. Review the remaining text before checking.",
  );
};
$("clear").onclick = () => {
  msg.value = "";
  $("bangla").hidden = true;
  $("bangla").textContent = "";
  window.privateWatch?.reset();
  window.speechSynthesis?.cancel();
  for (const name of ["details", "links", "hits", "evidence", "feedback", "content"])
    $(name).replaceChildren();
  warning = reading = "";
  change();
  msg.focus();
};
$("paste").onclick = async () => {
  const id = revision;
  try {
    const text = await navigator.clipboard.readText();
    if (id !== revision) return;
    if (!text || text.length > 4000) throw Error();
    msg.value = text;
    change();
    msg.focus();
  } catch {
    notice("Paste up to 4,000 characters directly into the message field.");
    msg.focus();
  }
};
function back(clear = false) {
  window.privateWatch?.reset();
  window.speechSynthesis?.cancel();
  $("report").hidden = true;
  $("composer").hidden = false;
  $("samples").hidden = false;
  if (clear) $("clear").click();
  tab("text");
  msg.focus();
  $("composer").scrollIntoView({ block: "nearest" });
}
$("back").onclick = () => back();
$("again").onclick = () => back(true);
function loadExample(key) {
  if (!$("case").hidden) window.exitComparison();
  if ($("modal").open) $("modal").close();
  back();
  msg.value = examples[key];
  change();
}
Object.keys(examples).forEach((key, i) => {
  const b = node("button", "");
  const detail = node("span", labels[i]);
  detail.append(node("small", examples[key]));
  withIcon(b, icons[i], detail);
  const next = node("i", "");
  next.dataset.i = "chevron-down";
  b.append(next);
  b.onclick = () => loadExample(key);
  $("examples").append(b);
});
const names = { guide: "Scam guide", how: "How it works", help: "Get help" };
document.querySelectorAll("[data-dialog]").forEach((b) => {
  const key = b.dataset.dialog;
  if (b.closest("nav")) b.setAttribute("aria-label", names[key]);
  b.onclick = () => {
    $("title").textContent = names[key];
    $("content").replaceChildren();
    if (key === "guide") {
      Object.keys(examples).forEach((key, i) => {
        const d = node("details", ""),
          tryIt = node("button", "Try this example →");
        tryIt.onclick = () => loadExample(key);
        d.append(node("summary", labels[i]), node("p", advice[i]), tryIt);
        $("content").append(d);
      });
    } else $("content").append($(key).content.cloneNode(true));
    if (key === "help") startRecovery();
    if (key === "how")
      $("privacyText").textContent =
        (document.body.dataset.runtime === "HOSTED TEXT" ? "Text is sent to Vercel for scanning. Remove personal details and codes." : "Images are read locally. ") +
        (cloud
          ? "Checked text is sent to AWS Lambda in Mumbai."
          : document.body.dataset.runtime === "AWS LOCAL"
            ? "The AWS CLI invokes a local Lambda emulator. Only destinations you choose to remember are stored as keyed fingerprints in DynamoDB Local for seven days."
            : document.body.dataset.runtime === "HOSTED TEXT" ? "" : "Text is processed on this device through the AWS CLI and a local Lambda adapter.") +
        " The app keeps no scan history.";
    iconize();
    $("modal").showModal();
  };
});
$("close").onclick = () => $("modal").close();
function loading(active) {
  busy = active;
  check.disabled = active;
  check.querySelector("span").textContent = active
    ? mode === "text"
      ? "Checking…"
      : "Reading image…"
    : mode === "text"
      ? "Check for scams"
      : "Choose image";
}
async function request(url, type, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": type },
    body,
    signal: AbortSignal.timeout(18000),
  });
  const r = await res.json();
  if (r.error) throw Error(r.error);
  return r;
}
async function image(file) {
  if (!file || busy) return;
  const id = revision;
  loading(true);
  notice();
  try {
    const r = await request("/extract/" + mode, file.type, file);
    if (id !== revision) return;
    tab("text");
    msg.value = r.text;
    change();
    notice("Review the extracted text for errors before checking.");
    msg.focus();
  } catch (e) {
    if (id === revision) notice(e.message);
  } finally {
    loading(false);
  }
}
$("drop").onclick = () => $("file").click();
$("file").onchange = (e) => {
  image(e.target.files[0]);
  e.target.value = "";
};
$("drop").ondragover = (e) => e.preventDefault();
$("drop").ondrop = (e) => {
  e.preventDefault();
  image(e.dataTransfer.files[0]);
};
document.addEventListener("paste", (e) => {
  if (
    !$("upload").hidden &&
    !$("composer").hidden &&
    e.clipboardData.files.length
  ) {
    e.preventDefault();
    image(e.clipboardData.files[0]);
  }
});
function render(r) {
  const high = r.level === "High risk",
    low = r.level === "Few indicators";
  $("composer").hidden = true;
  $("samples").hidden = true;
  $("report").hidden = false;
  $("level").textContent = r.level;
  $("level").style.color = high ? "#b03c21" : low ? "#105849" : "#955308";
  $("category").textContent = r.context;
  $("step").textContent =
    (high
      ? "Pause. Don’t follow the request. "
      : low
        ? "We found no strong warning signs. "
        : "Verify this before acting. ") + r.step;
  const bangla = $("bangla");
  bangla.hidden = !/[অ-হ]/u.test(msg.value);
  bangla.textContent = bangla.hidden ? "" : high
    ? "উচ্চ ঝুঁকি। লিংকে চাপ দেবেন না। ওটিপি বা পিন কাউকে দেবেন না। পরিচিত নম্বরে যোগাযোগ করুন।"
    : low
      ? "ঝুঁকির স্পষ্ট লক্ষণ মেলেনি। তবুও টাকা পাঠানোর আগে পরিচয় যাচাই করুন।"
      : "সতর্ক থাকুন। মেসেজের লিংক না খুলে সরাসরি অফিসিয়াল অ্যাপে যাচাই করুন।";
  const info = [];
  if (r.payment) {
    const { pa, pn, am, cu } = r.payment;
    info.push(
      "UPI payment request",
      "Payee: " + (pa || "Unknown"),
      "Name (unverified): " + (pn || "Missing"),
      "Amount: " +
        (am ? am + " " + (cu || "currency unspecified") : "Not specified"),
    );
  }
  $("links").replaceChildren();
  for (const link of r.destinations || []) {
    const box = node("section", "");
    box.append(
      node("b", link.host.replaceAll(".", "[.]")),
      node(
        "p",
        "Unverified host · " + link.scheme.toUpperCase() + " · Not opened",
      ),
    );
    for (const note of link.notes) box.append(node("p", note));
    $("links").append(box);
  }
  const evidence = $("evidence");
  evidence.replaceChildren();
  const text = msg.value;
  const ranges = [];
  for (const hit of r.hits) {
    const i = text.toLowerCase().indexOf(hit.quote.toLowerCase());
    if (i >= 0 && hit.points > 0) ranges.push([i, i + hit.quote.length]);
  }
  let cursor = 0;
  for (const [i, end] of ranges.sort((a, b) => a[0] - b[0] || b[1] - a[1])) {
    if (i < cursor) continue;
    evidence.append(text.slice(cursor, i), node("mark", text.slice(i, end)));
    cursor = end;
  }
  evidence.append(text.slice(cursor));
  $("details").textContent = info.join("\n");
  $("hits").replaceChildren();
  $("reason").textContent = r.hits.length
    ? "What we spotted"
    : "Before you act";
  for (const h of r.hits) {
    const a = node("article", "");
    a.append(node("b", h.title), node("p", h.why));
    $("hits").append(a);
  }
  if (!r.hits.length)
    $("hits").append(
      node(
        "p",
        "Short or unfamiliar messages may contain too little information. We cannot verify who sent this.",
      ),
    );
  $("model").textContent =
    "SMS model · " +
    (r.model === "Scam-like" ? "Spam-like" : r.model) +
    ". This scan cannot confirm safety.";
  warning =
    "FestiShield · " +
    r.level +
    ". " +
    r.context +
    ". " +
    $("step").textContent +
    " " +
    r.hits
      .slice(0, 2)
      .map((h) => h.why)
      .join(" ");
  reading = warning;
  $("feedback").textContent = "";
  $("listen").hidden = !window.speechSynthesis;
  window.privateWatch?.review([r], $("watchSingle"));
  $("report").focus({ preventScroll: true });
  $("report").scrollIntoView({ block: "start" });
}
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(warning);
    $("feedback").textContent = "Copied without the original message or links.";
  } catch {
    $("feedback").textContent = warning;
  }
};
$("listen").onclick = () => {
  if (speechSynthesis.speaking) {
    speechSynthesis.cancel();
    return;
  }
  const u = new SpeechSynthesisUtterance(reading);
  u.lang = "en-IN";
  u.onerror = () => {
    $("feedback").textContent = "Voice unavailable on this device.";
  };
  speechSynthesis.speak(u);
};
check.onclick = async () => {
  if (mode !== "text") return $("file").click();
  if (!msg.value.trim()) {
    notice("Enter a message or choose an example below.");
    msg.focus();
    return;
  }
  const id = revision;
  loading(true);
  notice();
  try {
    const r = await request(
      "/scan",
      "application/json",
      JSON.stringify({ message: msg.value }),
    );
    if (id === revision) render(r);
  } catch (e) {
    if (id === revision) notice(e.message);
  } finally {
    loading(false);
  }
};
iconize();
change();
tab("text");
const hindi = {
  "Parcel delivery":
    "डिलीवरी शुल्क देने से पहले अपने शॉपिंग ऐप में ऑर्डर जाँचें। मैसेज में आए लिंक पर भुगतान न करें।",
  "Gift or prize":
    "इनाम पाने के लिए किसी को भी ओटीपी या गिफ्ट कार्ड का कोड न दें। आधिकारिक ऐप में जाँचें।",
  "Digital payment":
    "पैसे पाने के लिए यूपीआई पिन की ज़रूरत नहीं होती। भुगतान करने से पहले नाम और रकम जाँचें।",
  "Shopping offer":
    "जल्दबाज़ी में पैसे न भेजें। दुकान की आधिकारिक वेबसाइट पर जाकर ऑफर की जाँच करें।",
  "Charity appeal":
    "दान देने से पहले संस्था की आधिकारिक वेबसाइट पर भुगतान की जानकारी जाँचें।",
  "General message":
    "भरोसेमंद नंबर पर खुद संपर्क करके पुष्टि करें। अनजान लिंक न खोलें और ओटीपी साझा न करें।",
};
$("family").onclick = () =>
  makeFamilyCard($("category").textContent, $("level").textContent, $("step").textContent);
async function makeFamilyCard(ctx, level, advice) {
  const canvas = node("canvas", "");
  canvas.width = 1080;
  canvas.height = 1080;
  canvas.id = "postcard";
  $("title").textContent = "Family card";
  const a = node("a", "Save PNG");
  a.className = "primary";
  a.download = "FestiShield-advice.png";
  const c = canvas.getContext("2d");
  await Promise.all([
    document.fonts.load("500 46px Hindi"),
    document.fonts.load("550 70px Fraunces"),
    document.querySelector(".intro img").decode(),
  ]);
  c.fillStyle = "#f5f8ff";
  c.fillRect(0, 0, 1080, 1080);
  c.drawImage(document.querySelector(".intro img"), 0, 0, 1080, 220);
  c.fillStyle = "#10284b";
  c.font = "650 55px Fraunces";
  c.fillText("FestiShield", 64, 125);
  c.fillStyle = level === "High risk" ? "#a33a20" : "#105849";
  c.font = "550 70px Fraunces";
  c.fillText(level, 64, 316);
  c.fillStyle = "#10284b";
  function paragraph(text, font, y) {
    c.font = font;
    let line = "";
    for (const word of text.split(" ")) {
      if (c.measureText(line + word).width > 948) {
        c.fillText(line, 64, y);
        line = "";
        y += 62;
      }
      line += word + " ";
    }
    c.fillText(line, 64, y);
  }
  paragraph(advice, "500 42px DM", 403);
  paragraph(hindi[ctx], "500 46px Hindi", 711);
  c.fillStyle = "#10284b";
  c.fillRect(0, 954, 1080, 126);
  c.fillStyle = "#fff";
  c.font = "600 35px DM";
  c.fillText("Financial fraud in India? Call 1930 immediately.", 64, 1030);
  a.href = canvas.toDataURL();
  canvas.setAttribute(
    "aria-label",
    level + ". " + advice + " " + hindi[ctx],
  );
  $("content").replaceChildren(
    canvas,
    node(
      "p",
      "Only the advice and risk level are included. Your message and payment details stay out of the card.",
    ),
    a,
  );
  $("modal").showModal();
};

const drills = [
  {
    text: "Your holiday package needs a ₹12 customs fee. Pay here in the next 15 minutes.",
    options: ["Open the courier app myself", "Pay the small fee"],
    correct: 0,
    why: "A low fee can be bait for card details. Find your tracking number in the original order.",
  },
  {
    text: "Congratulations! Receive ₹800 cashback. Scan the QR and approve the payment in your UPI app.",
    options: ["Approve to collect cashback", "Check my balance independently"],
    correct: 1,
    why: "Approving a payment with a UPI PIN sends money. A credit does not require your PIN.",
  },
  {
    text: "Our winter shelter needs blankets. Donate now to this personal payment address.",
    options: ["Look up the shelter and call it", "Send money to the address"],
    correct: 0,
    why: "The cause can be real even when a payment address is wrong. Confirm where the money goes.",
  },
  {
    text: "This is your manager. I’m in a meeting. Buy five gift cards for the New Year party and text me the codes.",
    options: [
      "Send photos instead of text",
      "Call my manager on a known number",
    ],
    correct: 1,
    why: "A photo gives away the redemption code too. Confirm unusual requests through a known channel.",
  },
  {
    text: "Winter clearance! Install our special shopping app from this attached file for a secret deal.",
    options: [
      "Install it and check reviews later",
      "Find the retailer independently",
    ],
    correct: 1,
    why: "Unexpected app files can put your device at risk. Check the offer through a trusted channel first.",
  },
  {
    text: "Your package is out for delivery. No payment required.",
    options: [
      "Check my own order history if unsure",
      "Reply with my address to confirm",
    ],
    correct: 0,
    why: "Even a routine-looking notification does not prove who sent it. Avoid volunteering personal details.",
  },
];
$("practice").onclick = () => {
  const content = $("content");
  let index = 0,
    score = 0;
  function next() {
    content.replaceChildren();
    if (index === drills.length) {
      $("title").textContent = "Practice complete";
      const retry = node("button", "Try again");
      retry.className = "primary";
      retry.onclick = () => {
        index = score = 0;
        next();
      };
      content.append(
        node("h3", score + " of " + drills.length + " safer choices"),
        node(
          "p",
          "Use a known contact or official app to check unexpected requests. Never forward the suspicious message to warn someone.",
        ),
        retry,
      );
      retry.focus();
      return;
    }
    const question = drills[index];
    $("title").textContent = "What would you do?";
    const choices = node("div", "");
    choices.className = "choices";
    const feedback = node("div", "");
    feedback.setAttribute("role", "status");
    content.append(
      node("p", "Practice · " + (index + 1) + " of " + drills.length),
      node("blockquote", question.text),
      choices,
      feedback,
    );
    question.options.forEach((label, i) => {
      const option = node("button", label);
      option.className = "outline";
      option.onclick = () => {
        for (const b of choices.children) b.disabled = true;
        choices.children[question.correct].classList.add("correct");
        const good = i === question.correct;
        if (good) score++;
        index++;
        const forward = node(
          "button",
          index === drills.length ? "See result" : "Next message →",
        );
        forward.className = "primary";
        forward.onclick = next;
        feedback.append(
          node("h3", good ? "Safer choice" : "Take another look"),
          node("p", question.why),
          forward,
        );
        forward.focus();
      };
      choices.append(option);
    });
    choices.firstChild.focus();
  }
  next();
  $("modal").showModal();
};

function startRecovery() {
  const bank =
    "Contact your bank using the official app or the number on your card. Ask it to protect the affected account.";
  const evidence =
    "Keep the messages, sender details, transaction IDs and screenshots for your report.";
  const update =
    "From a trusted device, change affected passwords and any reused passwords. Sign out unfamiliar sessions.";
  const steps = {
    paid: [
      bank,
      "Report the transaction to your bank or payment provider immediately. Ask if it can be stopped or reversed.",
      "Call 1930 and report the fraud on the national cybercrime portal.",
      evidence,
    ],
    code: [
      "Contact the affected service through its official support channel. For banking details, call your bank immediately.",
      update,
      "Check recent transactions and account activity. If money moved, follow the payment checklist.",
      evidence,
    ],
    link: [
      "Close the page without providing information or opening downloads.",
      "If you entered credentials, switch to the password checklist. If you installed software, switch to the app checklist.",
      "Update your device security software and run a scan.",
    ],
    app: [
      "End any remote session. Stop using the affected device for banking until it has been checked.",
      "From another trusted device, contact your bank and check recent account activity.",
      update,
      "Update security software and run a scan. Contact trusted technical support for help removing suspicious software.",
    ],
    nothing: [
      "Avoid the link and do not reply with personal information.",
      "Verify the claim through a contact or app you already trust.",
      "Report the message as spam and block the sender if appropriate.",
    ],
  };
  const completed = new Set();
  function draw() {
    const choice = $("incident").value;
    const panel = $("recovery");
    panel.replaceChildren();
    function progress() {
      const count = panel.querySelectorAll("input:checked").length;
      $("progress").textContent =
        count +
        " of " +
        steps[choice].length +
        " steps checked · Closes without saving";
    }
    for (const [n, text] of steps[choice].entries()) {
      const id = choice + n,
        label = node("label", ""),
        input = node("input", "");
      input.type = "checkbox";
      input.checked = completed.has(id);
      input.onchange = () => {
        if (input.checked) completed.add(id);
        else completed.delete(id);
        progress();
      };
      label.append(input, node("span", text));
      panel.append(label);
    }
    progress();
  }
  $("incident").onchange = draw;
  draw();
}
$("modal").addEventListener("close", () => {
  $("content").replaceChildren();
});
