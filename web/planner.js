// Browser-local decisions never mutate model output or trigger purchase orders.
let afterOrders = false;
let queue = "All",
  fromDay = 0,
  planPage = 0,
  planSearch = "";
const reasons = [
  "Accept proposal",
  "Shelf capacity",
  "Case pack rounding",
  "Known local event",
  "Hold for supplier",
  "Manager adjustment",
];
function reviewKey(r) {
  return [
    "tallyline-v1",
    d.release,
    d.version,
    d.origin,
    r.key[0],
    r.key[1],
    d.lead,
    q.cover ?? 5,
    q.buffer ?? 0.5,
    q.holding ?? 0.05,
    q.shortage ?? 3,
  ].join("/");
}
function review(r) {
  try {
    const obj = JSON.parse(localStorage.getItem(reviewKey(r)));
    if (
      obj &&
      Number.isInteger(obj.qty) &&
      obj.qty >= 0 &&
      obj.qty <= 999999 &&
      reasons.includes(obj.reason)
    )
      return obj;
  } catch {}
  return null;
}
function projected(r, qty) {
  let supply = r.opening + qty;
  return r.cycle.map((sold) => (supply -= sold));
}
function records() {
  return d.rows
    .map((r, i) => {
      const saved = review(r),
        qty = saved?.qty ?? r.order;
      return {
        ...r,
        i,
        saved,
        qty,
        balance: projected(r, qty),
        before: projected(r, 0),
      };
    })
    .sort((a, b) => b.projected_gap - a.projected_gap);
}
function orderCSV() {
  const keys = [
    "issued",
    "version",
    "item",
    "store",
    "category",
    "state",
    "days",
    "opening",
    "buffer",
    "expected",
    "proposal",
    "draft_units",
    "status",
    "reason",
  ];
  const data = records().map((r) =>
    [
      d.origin,
      d.version,
      ...r.key,
      d.lead,
      r.opening,
      q.buffer ?? 0.5,
      r.expected.toFixed(2),
      r.order,
      r.qty,
      r.saved ? "Reviewed" : "Pending",
      r.saved?.reason ?? "",
    ].join(","),
  );
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([[keys.join(","), ...data].join("\n")], { type: "text/csv" }),
  );
  a.download = "simulation-orders-" + d.origin + ".csv";
  a.click();
  URL.revokeObjectURL(a.href);
}
function worksheet() {
  return `<section class="worksheet"><div class="row"><div><h2>Replenishment desk</h2><p>Projected end-of-day balance · Simulated units</p></div><div class="flex"><div class="tabs"><button class="${afterOrders ? "" : "active"}" onclick="afterOrders=false;paint()">Before orders</button><button class="${afterOrders ? "active" : ""}" onclick="afterOrders=true;paint()">With draft</button></div><button onclick="orderCSV()">${icon(7)}Export draft</button></div></div><div id="planTotals"></div>
 <div class="row queueControls"><div class="tabs">${["All", "Shortfall", "Pending", "Reviewed"].map((k) => `<button class="${queue === k ? "active" : ""}" onclick="queue='${k}';planPage=0;paint()">${k}</button>`).join("")}</div><input id="planSearch" placeholder="Find product or store" aria-label="Find product or store" oninput="planSearch=this.value;planPage=0;plannerRows()"></div><div id="planRows"></div></section>`;
}
function plannerRows() {
  const all = records();
  $("#planSearch").value = planSearch;
  const checked = all.filter((r) => r.saved).length;
  const lines = all.filter(
    (r) =>
      r.key.join(" ").toLowerCase().includes(planSearch.toLowerCase()) &&
      (queue === "All" ||
        (queue === "Shortfall" && r.projected_gap > 0) ||
        (queue === "Pending" && !r.saved) ||
        (queue === "Reviewed" && r.saved)),
  );
  $("#planTotals").innerHTML =
    `<div class="progressLine"><div><b>${checked} / ${all.length}</b> reviewed</div><i><span style="width:${pct(checked / all.length)}"></span></i><span>Proposed <b>${num(sum(all.map((r) => r.order)))}</b></span><span>Draft <b>${num(sum(all.map((r) => r.qty)))} units</b></span></div>`;
  if (afterOrders) {
    const risk = all.filter((r) => r.balance.at(-1) < -0.00001).length;
    let detail = `<b>${risk}</b> projected gaps after draft receipts`;
    if (d.scenario) {
      let cost = 0,
        lost = 0;
      for (const r of all) {
        let balance = r.opening + r.qty;
        cost += r.qty > 0 ? 2 : 0;
        for (const units of r.realized) {
          const miss = Math.max(0, units - balance);
          lost += miss;
          balance = Math.max(0, balance - units);
          cost += balance * (q.holding ?? 0.05) + miss * (q.shortage ?? 3);
        }
      }
      const delta = cost - d.scenario.cost;
      detail += ` · ${num(lost)} unfilled against actuals · <b>$${num(cost, 2)}</b> simulated cost (${delta >= 0.005 ? "+" : ""}${num(Math.abs(delta) < 0.005 ? 0 : delta, 2)} USD vs proposal)`;
    }
    $("#planTotals").insertAdjacentHTML(
      "beforeend",
      `<p id="draftImpact">${detail}</p>`,
    );
  }
  if (planPage >= lines.length) planPage = 0;
  if (fromDay >= d.lead) fromDay = 0;
  let last = Math.min(d.lead, fromDay + 7),
    dates = d.dates.slice(56 + fromDay, 56 + last);
  const days = dates
    .map(
      (day) =>
        `<th>${new Date(day + "T00:00:00").toLocaleDateString("en-US", { weekday: "short" })}<small>${date(day)}</small></th>`,
    )
    .join("");
  const body = lines
    .slice(planPage, planPage + 7)
    .map(
      (r) =>
        `<tr><td><button class="link" onclick="inspect(${r.i})">${r.key[0]} ↗</button><small>${r.key[1]} · ${title(r.key[2])}</small></td><td>${num(r.opening)}</td>${(afterOrders
          ? r.balance
          : r.before
        )
          .slice(fromDay, last)
          .map(
            (v, k) =>
              `<td><button class="stock ${v < -0.00001 ? "low" : v <= 0.00001 ? "zero" : ""}" title="${dates[k]} · Forecast ${num(r.cycle[k + fromDay], 2)} units" onclick="inspect(${r.i})">${Math.abs(v) < 0.00001 ? "0" : num(v, 1)}</button></td>`,
          )
          .join(
            "",
          )}<td>${num(r.order)}</td><td><b>${num(r.qty)}</b></td><td><button onclick="inspect(${r.i})" class="smallBtn ${r.saved ? "approved" : ""}">${r.saved ? "✓ Reviewed" : "Review →"}</button></td></tr>`,
    )
    .join("");
  $("#planRows").innerHTML =
    `<div class="scroll"><table class="ledger"><thead><tr><th>Product / store</th><th>Opening</th>${days}<th>Proposal</th><th>Draft</th><th>Decision</th></tr></thead><tbody>${body}</tbody></table></div>${body ? "" : "<p>No matching proposals in this queue.</p>"}<div class="row detail"><small>Negative balances indicate potential lost sales ${afterOrders ? "after draft receipts" : "before replenishment"}.</small>${d.lead > 7 ? `<div class="flex"><button ${!fromDay ? "disabled" : ""} onclick="fromDay-=7;plannerRows()">Earlier</button><button ${last === d.lead ? "disabled" : ""} onclick="fromDay+=7;plannerRows()">Later</button></div>` : ""}<div class="flex"><small>${lines.length ? planPage + 1 : 0}–${Math.min(planPage + 7, lines.length)} of ${lines.length}</small><button ${!planPage ? "disabled" : ""} onclick="planPage-=7;plannerRows()">Previous</button><button ${planPage + 7 >= lines.length ? "disabled" : ""} onclick="planPage+=7;plannerRows()">Next</button></div></div>`;
}
function inspect(i) {
  stop();
  const r = d.rows[i],
    el = $("#sheet"),
    draft = review(r);
  el.innerHTML = `<div class="row"><span class="pill">${title(r.key[2])} · ${r.key[1]}</span><button aria-label="Close product" onclick="this.closest('dialog').close()">✕</button></div>
 <h1>${r.key[0]}</h1><p>Issued ${d.origin} · ${d.name}</p><hr>
 <div class="row"><h3>Last 14 days of sales</h3><b>${num(sum(r.history))} units</b></div>
 ${spark(r.history)}<div class="row"><small>${date(d.dates[42])}</small><small>${date(d.origin)}</small></div><hr>
 <h2>${d.lead}-day supply plan</h2>${[
   ["Forecast", r.expected],
   ["Safety allowance", r.safety],
   ["Opening stock", r.opening],
   ["Proposed order", r.order],
 ]
   .map(([l, v]) => `<div class="row detail">${l}<b>${num(v, 2)}</b></div>`)
   .join("")}
 <form id="orderForm"><div class="draft"><label>Draft units<input type="number" min="0" max="999999" required step="1" id="quantity" value="${draft?.qty ?? r.order}"></label><label>Decision reason${pick(
   "reason",
   "Decision reason",
   reasons.map((s) => [s, s]),
   draft?.reason ?? reasons[0],
   "",
 )}</label></div>
 <div id="impact"></div><p>Simulation only. Drafts stay in this browser for this issue, model and policy. No orders are sent.</p>
 <div class="row"><button class="primary">Save review</button>${draft ? '<button type="button" id="undo">Undo review</button>' : ""}<button class="link" type="button" onclick="this.closest('dialog').close();drill('${r.key[0]}','${r.key[1]}')">Explore series ${arr}</button></div></form>`;
  const input = $("#quantity"),
    reason = $("#reason");
  function impact() {
    const qty = Number(input.value);
    input.setCustomValidity("");
    if (!input.checkValidity()) {
      $("#impact").textContent = "Enter a whole number of units.";
      return;
    }
    const close = projected(r, qty).at(-1);
    const realized =
      r.realized.length === d.lead
        ? Math.max(0, sum(r.realized) - r.opening - qty)
        : null;
    $("#impact").innerHTML =
      `<div class="row"><span>Projected ${close < -0.00001 ? "shortfall" : "closing"}</span><b>${num(Math.abs(close), 1)} units</b></div><div class="row"><span>Unfilled against actuals</span><b>${num(realized)}</b></div>`;
  }
  input.oninput = () => {
    reason.setCustomValidity("");
    if (+input.value !== r.order && reason.selectedIndex === 0)
      reason.selectedIndex = 5;
    impact();
  };
  function finish() {
    el.close();
    if (page === 2) plannerRows();
    notice("Local draft updated");
  }
  $("#orderForm").onsubmit = (e) => {
    e.preventDefault();
    if (+input.value !== r.order && reason.selectedIndex === 0) {
      reason.setCustomValidity("Choose a reason for the adjustment.");
      reason.reportValidity();
      return;
    }
    try {
      localStorage.setItem(
        reviewKey(r),
        JSON.stringify({ qty: +input.value, reason: reason.value }),
      );
      finish();
    } catch {
      notice("Browser storage is unavailable");
    }
  };
  reason.onchange = () => reason.setCustomValidity("");
  if (draft)
    $("#undo").onclick = () => {
      localStorage.removeItem(reviewKey(r));
      finish();
    };
  impact();
  el.showModal();
}
