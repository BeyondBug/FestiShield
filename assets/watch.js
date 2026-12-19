/* Only the AWS Local runtime offers watch storage. No data sync or analytics. */
(() => {
  if (document.body.dataset.runtime !== "AWS LOCAL") return;
  $("awsStrip").hidden = false;
  $("runtime").textContent = "AWS local";
  const storage = "festishield.watch.v1";
  const hex = (buf) =>
    Array.from(new Uint8Array(buf), (v) =>
      v.toString(16).padStart(2, "0"),
    ).join("");
  async function getKey(create) {
    let id = localStorage.getItem(storage);
    if (!id && !create) return null;
    if (!id) {
      id = hex(crypto.getRandomValues(new Uint8Array(32)));
      localStorage.setItem(storage, id);
    }
    const bytes = new TextEncoder();
    const key = await crypto.subtle.importKey(
      "raw",
      bytes.encode(id),
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["sign"],
    );
    return async (str) =>
      hex(await crypto.subtle.sign("HMAC", key, bytes.encode(str)));
  }
  async function operation(watch, tag) {
    const sign = await getKey(watch === "save");
    if (!sign) return [];
    const scope = await sign("scope");
    const fingerprint = tag ? await sign(tag) : undefined;
    const result = await request(
      "/watch",
      "application/json",
      JSON.stringify({ scope, watch, fingerprint }),
    );
    return result.entries;
  }
  let revision = 0,
    current = null;
  function reset() {
    revision++;
    current = null;
    $("watchSingle").replaceChildren();
    $("watchCase").replaceChildren();
  }
  function monitor(items) {
    const unique = new Map();
    for (const item of items) {
      for (const h of item.hosts || []) {
        const host = h.toLowerCase().replace(/\.$/, "");
        unique.set("host:" + host, "Website · " + host.replaceAll(".", "[.]"));
      }
      if (item.payment?.pa)
        unique.set(
          "upi:" + item.payment.pa.toLowerCase(),
          "UPI · " + item.payment.pa,
        );
    }
    return [...unique.entries()];
  }
  async function review(items, container, justSaved = false) {
    const id = ++revision;
    current = { items, container };
    const labels = monitor(items);
    container.replaceChildren();
    if (!labels.length) return;
    const status = node("p", "Looking for saved destinations…");
    container.append(status);
    try {
      const rows = await operation("list");
      if (id !== revision) return;
      const sign = await getKey(false);
      const checks = await Promise.all(
        labels.map(async ([tag, label]) => {
          const fp = sign ? await sign(tag) : null;
          return { tag, label, match: rows.find((r) => r.fingerprint === fp) };
        }),
      );
      if (id !== revision) return;
      const seen = checks.some((x) => x.match);
      container.classList.toggle("matched", seen);
      const title = node(
        "h3",
        justSaved
          ? "Saved to private watch"
          : seen
            ? "You’ve seen this destination before"
            : "Remember this destination?",
      );
      status.textContent = seen
        ? "Saved in this browser. Check the sender independently. A match alone does not prove fraud."
        : "Only a keyed fingerprint is saved in DynamoDB Local. We’ll flag a repeat on this browser for seven days.";
      container.replaceChildren(title, status);
      for (const { tag, label, match } of checks) {
        const box = node("div", ""),
          name = node("span", label),
          button = node("button", match ? "Forget" : "Watch for 7 days");
        button.className = "outline";
        if (match)
          name.append(
            node(
              "small",
              "Saved until " +
                new Date(match.expires * 1000).toLocaleDateString("en-IN", {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                }),
            ),
          );
        box.append(name, button);
        container.append(box);
        button.onclick = async () => {
          button.disabled = true;
          try {
            await operation(match ? "forget" : "save", tag);
            if (id === revision) await review(items, container, !match);
          } catch (e) {
            status.textContent = e.message;
            button.disabled = false;
          }
        };
      }
    } catch {
      if (id === revision)
        status.textContent =
          "Private watch unavailable. The scan result above still applies.";
    }
  }
  window.privateWatch = { review, reset };
  function openPanel(title) {
    $("title").textContent = title;
    const panel = node("div", "");
    $("content").replaceChildren(panel);
    $("modal").showModal();
    return panel;
  }
  $("manageWatch").onclick = async () => {
    const panel = openPanel("Private watch");
    const info = node("p", "Checking this browser…");
    panel.append(info);
    try {
      const rows = await operation("list");
      info.textContent = rows.length
        ? rows.length +
          " of 40 destinations saved. To remove a single entry, check that destination again and choose Forget."
        : "Nothing saved yet. Check a message with an explicit web link or a UPI payment QR, then choose Watch for 7 days.";
      panel.append(
        node(
          "p",
          "DynamoDB Local stores fingerprints and expiry times. Your browser keeps the key on this origin. Changing browsers or clearing site data prevents matching. Expired entries stop matching immediately and are cleaned up within 15 minutes while the stack runs.",
        ),
      );
      if (rows.length) {
        const btn = node("button", "Clear private watch");
        btn.className = "outline";
        panel.append(btn);
        btn.onclick = async () => {
          if (!confirm("Delete all saved fingerprints for this browser?"))
            return;
          btn.disabled = true;
          try {
            await operation("clear");
            localStorage.removeItem(storage);
            info.textContent = "All saved destinations cleared.";
            btn.remove();
            if (current) await review(current.items, current.container);
          } catch {
            info.textContent = "Could not clear the watch. Try again.";
            btn.disabled = false;
          }
        };
      }
    } catch {
      info.textContent =
        "Could not load watch entries. Check that browser storage and DynamoDB Local are available.";
    }
  };
  $("systemView").onclick = async () => {
    const panel = openPanel("AWS local tools");
    const caption = node("p", "Checking the local services…");
    panel.append(caption);
    const start = performance.now();
    try {
      const { health } = await request(
        "/watch",
        "application/json",
        JSON.stringify({ watch: "health" }),
      );
      caption.textContent =
        "Local health check completed in " +
        Math.round(performance.now() - start) +
        " ms. No AWS account or cloud endpoint is used.";
      for (const [icon, name, desc] of [
        [
          "file-text",
          "CloudFormation package",
          "The AWS CLI packages the model and rules into the handler running here.",
        ],
        [
          "scan-line",
          "Lambda Runtime Interface Emulator",
          health.runtime + " · Responded to this check.",
        ],
        [
          "lock-keyhole",
          "DynamoDB Local · " + health.table,
          "Boto3 checked the local table. Only explicit watch entries are saved, for " +
            health.retention +
            " days.",
        ],
      ]) {
        const row = node("section", ""),
          h = node("h3", "");
        withIcon(h, icon, name);
        row.className = "healthStep";
        row.append(h, node("p", desc));
        panel.append(row);
      }
      iconize();
    } catch {
      caption.textContent =
        "Could not reach both local services. Check Docker Compose and retry.";
    }
  };
})();
