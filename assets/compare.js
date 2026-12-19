(() => {
  const cases = [
    [
      "A winter refund",
      "A refund text followed by a UPI request",
      "Your winter refund of ₹499 is ready.",
      "upi://pay?pa=winter@ybl&pn=Winter%20Desk&am=499&cu=INR",
    ],
    [
      "A replacement QR",
      "Same winter market stall, different payment details",
      "upi://pay?pa=market@ybl&pn=Winter%20Market&am=450&cu=INR",
      "upi://pay?pa=other@ybl&pn=Winter%20Market&am=4500&cu=INR",
    ],
    [
      "A changed price",
      "The seller quotes one amount and requests another",
      "Your scarf costs ₹250. Our address is shop@ybl.",
      "upi://pay?pa=other@ybl&am=2500&cu=INR",
    ],
    [
      "Two festive offers",
      "Different offers lead to the same website",
      "Winter sale at https://winter.example/sale",
      "Collect your Christmas voucher at https://winter.example/gifts",
    ],
    [
      "An ordinary order",
      "Two updates about an expected delivery",
      "Your order will arrive tomorrow.",
      "Your package was delivered at noon.",
    ],
  ];
  const list = $("sources");
  const fields = () => [...list.querySelectorAll("textarea")];
  let serial = 0,
    generation = 0,
    summary = "";
  function show(el) {
    el.hidden = false;
    el.scrollIntoView({ block: "start" });
  }
  function status(s) {
    $("caseNotice").textContent = s;
  }
  function sync() {
    generation++;
    status("");
    const boxes = fields(),
      total = boxes.reduce((n, el) => n + el.value.length, 0);
    $("caseCount").textContent = total.toLocaleString("en-US") + " / 4,000";
    $("addItem").hidden = boxes.length >= 5;
    for (const [i, box] of boxes.entries()) {
      const row = box.parentElement;
      row.querySelector("label").textContent = "Item " + (i + 1);
      row.querySelector(".remove").hidden = boxes.length <= 2;
      row
        .querySelector(".remove")
        .setAttribute("aria-label", "Remove item " + (i + 1));
    }
  }
  function add(text = "") {
    if (fields().length >= 5) return;
    const row = node("div", ""),
      bar = node("div", ""),
      label = node("label", ""),
      box = node("textarea", ""),
      remove = node("button", "Remove");
    box.id = "source" + ++serial;
    label.htmlFor = box.id;
    box.value = text;
    box.maxLength = 4000;
    box.placeholder = textOnly ? "Paste a message or UPI request" : "Paste a message or read an image below";
    box.spellcheck = false;
    let readVersion = 0;
    box.oninput = () => {
      readVersion++;
      sync();
    };
    row.className = "source";
    bar.className = "caseBar";
    remove.className = "remove";
    remove.onclick = () => {
      const index = fields().indexOf(box);
      row.remove();
      sync();
      (fields()[index] || fields().at(-1)).focus();
    };
    bar.append(label, remove);
    row.append(bar, box);
    const tools = node("div", "");
    tools.className = "row";
    for (const kind of textOnly ? [] : ["image", "qr"]) {
      const upload = node("button", ""),
        file = node("input", "");
      withIcon(
        upload,
        kind === "qr" ? "qr-code" : "image",
        kind === "qr" ? "Read QR" : "Read screenshot",
      );
      file.type = "file";
      file.hidden = true;
      file.accept = "image/png,image/jpeg,image/webp";
      upload.onclick = () => file.click();
      file.onchange = async () => {
        const f = file.files[0];
        file.value = "";
        if (!f) return;
        if (
          box.value &&
          !confirm("Replace this item with text from the image?")
        )
          return;
        const token = ++readVersion;
        generation++;
        upload.disabled = true;
        status("Reading locally…");
        try {
          const r = await request("/extract/" + kind, f.type, f);
          if (token !== readVersion || !box.isConnected) return;
          box.value = r.text;
          sync();
          status("Check the extracted text before comparing.");
        } catch (e) {
          if (token === readVersion && box.isConnected) status(e.message);
        } finally {
          upload.disabled = false;
        }
      };
      tools.append(upload, file);
    }
    row.append(tools);
    list.append(row);
    sync();
    iconize();
  }
  function load(values) {
    list.replaceChildren();
    for (const v of values) add(v);
    $("caseEditor").hidden = false;
    $("caseResults").hidden = true;
    fields()[0].focus({ preventScroll: true });
  }
  function resetResults() {
    window.privateWatch?.reset();
    summary = "";
    generation++;
    for (const name of ["caseVerdict", "findings", "shared", "singleItems"])
      $(name).replaceChildren();
  }
  function enter() {
    if (busy) return;
    const initial = msg.value;
    back(true);
    $("composer").hidden = $("samples").hidden = true;
    $("case").hidden = false;
    $("casePrivacy").textContent = cloud
      ? "Both text and decoded values go to AWS Mumbai. Remove private details."
      : "On this device · Remove personal details first.";
    load([initial, ""]);
    show($("case"));
  }
  function exit() {
    list.replaceChildren();
    resetResults();
    $("case").hidden = true;
    status("");
  }
  $("compare").onclick = $("fromReport").onclick = enter;
  const narrow = matchMedia("(max-width: 820px)");
  function placeDemo() {
    if (narrow.matches) $("composer").prepend($("refundDemo"));
    else $("examples").before($("refundDemo"));
  }
  narrow.addEventListener("change", placeDemo);
  placeDemo();
  $("refundDemo").onclick = () => {
    if (busy || msg.value) return;
    enter();
    load(cases[0].slice(2));
    $("runCase").click();
  };
  $("exitCase").onclick = () => {
    const v = fields()[0]?.value || "";
    exit();
    back(true);
    msg.value = v;
    change();
  };
  $("eraseCase").onclick = () => {
    resetResults();
    load(["", ""]);
    show($("case"));
  };
  $("addItem").onclick = () => {
    add();
    fields().at(-1).focus();
  };
  $("editCase").onclick = () => {
    resetResults();
    $("caseResults").hidden = true;
    show($("caseEditor"));
    fields()[0].focus();
  };
  $("caseHelp").onclick = () =>
    document.querySelector('nav [data-dialog="help"]').click();
  for (const [title, desc, ...values] of cases) {
    const btn = node("button", "");
    btn.append(node("b", title), node("span", desc));
    btn.onclick = () => {
      if (
        fields().some((f) => f.value.trim()) &&
        !confirm("Replace the items with this example?")
      )
        return;
      load(values);
      show($("case"));
    };
    $("caseExamples").append(btn);
  }
  function display(r, values) {
    resetResults();
    $("caseEditor").hidden = true;
    const heading = node("h3", r.level);
    heading.dataset.level = r.level;
    const text =
      r.findings[0]?.title ||
      (r.level === "High risk"
        ? "An individual item has strong warning signs."
        : "No direct conflict detected. Confirm independently.");
    $("caseVerdict").append(heading, node("b", text));
    $("caseFamily").hidden = !r.flow;
    $("caseFamily").onclick = () =>
      makeFamilyCard(
        "Digital payment",
        r.level,
        "This code asks you to send money. Do not approve a UPI payment to receive a refund.",
      );
    if (r.flow) {
      const flow = node("div", "");
      flow.className = "moneyFlow";
      for (const [caption, from, to, amount, ref] of [
        [
          "What the message suggests",
          "Sender",
          "You",
          r.flow.promised,
          r.flow.incoming,
        ],
        [
          "If you approve the payment",
          "You",
          "Payee",
          r.flow.requested,
          r.flow.outgoing,
        ],
      ]) {
        const panel = node("div", "");
        panel.append(node("b", caption + " · Item " + ref));
        const path = node("div", "");
        path.className = "route";
        for (const label of [from, to]) {
          const point = node("span", "");
          withIcon(
            point,
            label === "You"
              ? "smartphone"
              : label === "Sender"
                ? "message-square-text"
                : "badge-indian-rupee",
            label,
          );
          path.append(point);
          if (label === from)
            path.append(
              node("strong", amount ? "₹" + amount : "Amount unknown"),
            );
        }
        panel.append(path);
        flow.append(panel);
      }
      $("caseVerdict").append(flow);
      iconize();
    }
    if (r.changes?.pa || r.changes?.am) {
      const table = node("table", "");
      table.className = "payments";
      table.createCaption().textContent = "Payment requests";
      const header = table.createTHead().insertRow();
      for (const label of ["Item", "UPI address", "Amount"]) {
        const th = node("th", label);
        th.scope = "col";
        header.append(th);
      }
      const rows = table.createTBody();
      r.items.forEach(({ payment }, index) => {
        if (!payment?.pa) return;
        const row = rows.insertRow();
        const th = node("th", String(index + 1));
        th.scope = "row";
        row.append(th);
        for (const key of ["pa", "am"]) {
          const cell = row.insertCell();
          cell.textContent = key === "pa" ? payment.pa :
            payment.am ? "₹" + payment.am : "Unspecified";
          if (r.changes[key]) cell.className = "differs";
        }
      });
      $("caseVerdict").append(table);
    }
    const out = [
      "FestiShield · Combined check",
      new Date().toISOString(),
      r.level,
      text,
    ];
    for (const [idx, f] of r.findings.entries()) {
      const box = node("div", "");
      box.className = "finding";
      const refs = f.refs.map((i) => "Item " + i).join(" + ");
      box.append(
        node("small", refs),
        node(
          "h3",
          idx === 0 && r.flow
            ? "Money would go out of your account"
            : f.title,
        ),
        node("p", f.why),
      );
      $("findings").append(box);
      out.push(refs + " — " + f.title);
    }
    for (const g of r.groups) {
      const box = node("p", g.kind + " · Items " + g.refs.join(", ") + " · ");
      box.append(node("b", g.value.replaceAll(".", "[.]")));
      $("shared").append(box);
    }
    for (const [idx, item] of r.items.entries()) {
      const d = node("details", ""),
        s = node("summary", ""),
        badge = node("span", item.level);
      badge.dataset.level = item.level;
      const label =
        "Item " +
        (idx + 1) +
        " · " +
        (item.payment ? "UPI payment" : item.context);
      s.append(node("b", label), badge);
      d.append(s);
      if (item.payment?.pa)
        d.append(
          node(
            "strong",
            "To " +
              item.payment.pa +
              " · " +
              (item.payment.am ? "₹" + item.payment.am : "amount unspecified"),
          ),
        );
      d.append(node("blockquote", values[idx]), node("p", item.step));
      for (const h of item.hits) d.append(node("p", h.title + " — " + h.why));
      $("singleItems").append(d);
      out.push(label + " · " + item.level, item.step);
    }
    summary = out.join("\n");
    window.privateWatch?.review(r.items, $("watchCase"));
    show($("caseResults"));
    $("caseResults").focus({ preventScroll: true });
  }
  $("saveSummary").onclick = () => {
    const a = node("a", "");
    a.download = "FestiShield-summary.txt";
    a.href = URL.createObjectURL(new Blob([summary], { type: "text/plain" }));
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  };
  $("runCase").onclick = async () => {
    if (list.querySelector("button:disabled"))
      return status("Wait for the images to finish reading before comparing.");
    const values = fields().map((b) => b.value.trim());
    if (values.some((v) => !v) || values.join("").length > 4000)
      return status(
        "Fill in each item and keep the total within 4,000 characters.",
      );
    const token = ++generation;
    $("runCase").disabled = true;
    status("Checking items together…");
    try {
      const result = await request(
        "/scan",
        "application/json",
        JSON.stringify({ messages: values }),
      );
      if (token === generation) {
        status("");
        display(result, values);
      }
    } catch (e) {
      if (token === generation) status(e.message);
    } finally {
      $("runCase").disabled = false;
    }
  };
  window.exitComparison = exit;
})();
