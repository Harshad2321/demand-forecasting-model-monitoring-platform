const $ = (s) => document.querySelector(s),
  main = $("article");
const pages = [
  "Demand overview",
  "Forecast explorer",
  "Inventory lab",
  "Model registry",
  "Monitoring",
  "Data & system",
];
const paths = [
  "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  "M3 17l6-7 4 4 8-10 M3 21h18",
  "M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5 M12 12v10 M8 5l9 5",
  "M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5",
  "M2 12h5l3-9 4 18 3-9h5",
  "M3 6c0-5 18-5 18 0s-18 5-18 0v12c0 5 18 5 18 0V6 M3 12c0 5 18 5 18 0",
  "M4 17h16l-2-4V9a6 6 0 0 0-12 0v4z M10 21h4",
  "M12 3v12m-5-5 5 5 5-5 M4 16v5h16v-5",
];
const icon = (i) =>
  `<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[i]}"/></svg>`;
const num = (v, d = 0) =>
    v == null ? "—" : v.toLocaleString("en-US", { maximumFractionDigits: d }),
  pct = (v) => (v == null ? "—" : (100 * v).toFixed(1) + "%"),
  sum = (a) => a.reduce((s, x) => s + x, 0),
  date = (s) =>
    new Date(s + "T00:00:00").toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    });
let c,
  d,
  health,
  page = 0,
  q = {},
  offset = 0,
  sort = "units",
  sortDirection = -1,
  search = "",
  span = 42,
  seq = 0,
  timer,
  action,
  version;
const palette = ["#09897d", "#5979ca", "#e5a552"];
async function api(url, opts) {
  const r = await fetch("/api/" + url, opts),
    j = await r.json();
  if (!r.ok)
    throw Error(
      typeof j.detail == "string" ? j.detail : "Check the selected parameters.",
    );
  return j;
}
function notice(s) {
  clearTimeout(timer);
  $("#toast").textContent = s;
  $("#toast").hidden = false;
  timer = setTimeout(() => ($("#toast").hidden = true), 6000);
}
function go(i) {
  page = i;
  offset = 0;
  search = "";
  window.scrollTo(0, 0);
  refresh();
}
function change(k, v) {
  if (k === "category") delete q.item;
  if (k === "state") delete q.store;
  if (v === "") delete q[k];
  else q[k] = v;
  offset = 0;
  search = "";
  refresh();
}
function drill(item, store) {
  q.item = item;
  q.store = store;
  go(1);
}
function choose(key, label, values, selected) {
  return `<label>${label}<select id="${key}" onchange="change('${key}',this.value)">${values.map(([v, l]) => `<option value="${v}" ${String(v) === String(selected) ? "selected" : ""}>${l}</option>`).join("")}</select></label>`;
}
const title = (s) => s[0].toUpperCase() + s.slice(1).toLowerCase();
function filters() {
  let opts = ["item", "store", "category", "state"].map((key, i) => {
    const list = c.keys.filter(
      (k) =>
        (i !== 0 || !q.category || k[2] === q.category) &&
        (i !== 1 || !q.state || k[3] === q.state),
    );
    return choose(
      key,
      ["Product", "Store", "Category", "Region"][i],
      [
        ["", ["All products", "All stores", "All categories", "All states"][i]],
        ...Array.from(new Set(list.map((k) => k[i])), (v) => [
          v,
          i === 2 ? title(v) : v,
        ]),
      ],
      q[key],
    );
  });
  return `<div class="filters">${opts[3]}${opts[1]}${opts[2]}${opts[0]}${choose(
    "horizon",
    "Forecast horizon",
    [7, 14, 21, 28].map((v) => [v, v + " days"]),
    q.horizon || 28,
  )}
 ${page ? choose("version", "Model version", [["", "Champion"], ...c.versions.map((v) => [v.id, v.id.slice(0, 6) + " · " + v.name])], q.version) : ""}
 <button style="align-self:end" onclick="q={};go(page)">Reset</button></div>`;
}
const strip = (items) =>
  `<div class="strip">${items.map(([l, n, s]) => `<div><span>${l}</span><strong>${n}</strong><small>${s}</small></div>`).join("")}</div>`;
const table = (head, rows) =>
  `<div class="scroll"><table><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((x) => `<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
function plot() {
  let el = $(".plot");
  if (!el) return;
  let w = el.clientWidth,
    h = el.clientHeight - 27,
    n = span,
    all = d.history.slice(-n).concat(d.actual),
    pred = [all[n - 1], ...d.forecast],
    labels = d.dates.slice(56 - n),
    step = Math.max(
      0.25,
      Math.ceil(
        Math.max(...all, ...d.upper) /
          4 /
          (Math.max(...all, ...d.upper) > 1000 ? 100 : 1),
      ) * (Math.max(...all, ...d.upper) > 1000 ? 100 : 1),
    );
  let x = (i) => 40 + ((w - 55) * i) / (labels.length - 1),
    y = (v) => 10 + (h - 12) * (1 - v / (4 * step));
  let pts = (arr, i) => arr.map((v, j) => [x(i + j), y(v)]),
    line = (arr, i, color, dash = "") =>
      `<polyline points="${pts(arr, i).join(" ")}" fill="none" stroke="${color}" stroke-width="2.4" stroke-dasharray="${dash}" stroke-linejoin="round"/>`;
  let cut = x(n - 0.5),
    svg = `<rect x="${cut}" y="8" width="${w - cut - 9}" height="${h - 10}" fill="#effaf7"/>`;
  for (let j = 0; j <= 4; j++)
    svg += `<path stroke="#e0e7ee" d="M40 ${y(j * step)}H${w - 8}"/><text x="32" y="${y(j * step) + 4}" text-anchor="end">${num(j * step, 2)}</text>`;
  for (
    let j = 0;
    j < labels.length;
    j += Math.ceil(labels.length / Math.max(3, Math.floor(w / 78)))
  )
    svg += `<text x="${x(j)}" y="${h + 19}" text-anchor="middle">${date(labels[j])}</text>`;
  svg += `<polygon points="${[...pts(d.upper, n), ...pts(d.lower, n).reverse()].join(" ")}" fill="#92dfce" opacity=".6"/><path stroke="#69ac9e" stroke-dasharray="4 4" d="M${cut} 8V${h}"/>${line(all, 0, "#18385a")}${line(pred, n - 1, "#008575", "6 3")}<path id="cross" stroke="#697d91" stroke-dasharray="3 3"/>`;
  el.innerHTML = `<svg role="img" aria-label="Daily sales and forecast in units" fill="#60748a" font-size="11">${svg}</svg><div class="tip" hidden></div>`;
  el.onpointermove = (e) => {
    let i = Math.max(
        0,
        Math.min(
          labels.length - 1,
          Math.round(
            ((e.clientX - el.getBoundingClientRect().left - 40) *
              (labels.length - 1)) /
              (w - 55),
          ),
        ),
      ),
      j = i - n;
    $("#cross").setAttribute("d", `M${x(i)} 8V${h}`);
    let tip = $(".tip");
    tip.hidden = false;
    tip.style.left = Math.min(w - 165, Math.max(0, x(i) - 70)) + "px";
    tip.style.top = "0";
    tip.innerHTML = `<b>${labels[i]}</b><br>Sales · ${num(all[i])}${j >= 0 ? `<br>Forecast · ${num(d.forecast[j], 1)}<br>90% · ${num(d.lower[j])} – ${num(d.upper[j])}` : ""}`;
  };
  el.onpointerleave = () => {
    $(".tip").hidden = true;
    $("#cross").removeAttribute("d");
  };
}
window.onresize = plot;
function mix() {
  return [2, 3]
    .map((i, j) => {
      let groups = {};
      for (let r of d.rows)
        groups[r.key[i]] = (groups[r.key[i]] || 0) + r.units;
      let a = Object.entries(groups).sort((x, y) => y[1] - x[1]),
        share = (v) => v / (sum(d.forecast) || 1);
      return `${j ? "<hr>" : ""}<h2>Demand by ${j ? "region" : "category"}</h2><div class="stack">${a.map(([k, v], z) => `<div style="width:${share(v) * 100}%;background:${palette[z]}"></div>`).join("")}</div>${a.map(([k, v], z) => `<div class="row mix"><button class="link" onclick="change('${j ? "state" : "category"}','${k}')"><span><i class="dot" style="background:${palette[z]}"></i>${j ? { CA: "California", TX: "Texas", WI: "Wisconsin" }[k] : title(k)}</span></button><span>${num(v)} &nbsp; <b>${pct(share(v))}</b></span></div>`).join("")}`;
    })
    .join("");
}
function demand() {
  const m = d.metrics;
  return (
    strip([
      [
        "Forecast units",
        num(sum(d.forecast)),
        d.rows.length + " store-product series",
      ],
      ["Observed sales", num(sum(d.actual)), "Through " + date(d.through)],
      ["Forecast error", pct(m.wape), "WAPE · daily series"],
      ["Interval coverage", pct(m.coverage), "90% nominal · daily series"],
    ]) +
    `<div class="grid"><section><div class="row"><div><h2>Demand trajectory</h2><small>Daily units · ${d.name} · ${d.version === c.live ? "Champion" : "Comparison"}</small></div>
 <select aria-label="History range" onchange="span=+this.value;plot()">${[14, 28, 42, 56].map((v) => `<option value="${v}" ${span === v ? "selected" : ""}>${v}d history</option>`).join("")}</select></div><div class="legend"><span><i></i>Actual sales</span><span><i style="border-top:3px dashed #008575"></i>Forecast</span><span><i style="border-top:10px solid #afe7da"></i>90% interval</span></div><div class="plot"></div></section><section>${page === 1 ? horizonPanel() : mix()}</section></div>` +
    (page === 1
      ? strip([
          ["Daily MAE", num(m.mae, 2), "Units per series"],
          ["Signed bias", pct(m.bias), "Positive = overforecast"],
          ["Rollup WAPE", pct(d.aggregate.wape), "Summed demand by day"],
          [
            "Rollup coverage",
            pct(d.aggregate.coverage),
            "Daily totals in band",
          ],
        ]) + storesPanel()
      : "") +
    details()
  );
}
function details() {
  return `<section><div class="row"><h2>${page === 2 ? "Replenishment review" : "Store & product detail"}</h2><input id="search" placeholder="Search product or store" aria-label="Search" oninput="search=this.value;offset=0;rows()"></div><div id="rows"></div></section>`;
}
function rows() {
  if (!$("#rows")) return;
  let a = d.rows.filter((r) =>
    r.key.join(" ").toLowerCase().includes(search.toLowerCase()),
  );
  const fields =
    page === 2
      ? ["opening", "expected", "safety", "order", "short", "surplus"]
      : ["units", "actual", "wape", "bias"];
  if(!fields.includes(sort)) {sort=page===2?"short":"units";sortDirection=-1}
  let val = (r) => r[sort] ?? r.metrics[sort] ?? -Infinity;
  a.sort((x, y) => sortDirection * (val(x) - val(y)));
  $("#rows").innerHTML =
    table(
      [
        "Product",
        "Store",
        "Category",
        ...fields.map(
          (k) =>
            `<button onclick="sortDirection=sort==='${k}'?-sortDirection:-1;sort='${k}';rows()">${{ units: "Forecast", wape: "WAPE", expected:"Cycle demand", short:"Unfilled",surplus:"Closing" }[k] || title(k)} ${sort === k ? (sortDirection > 0 ? "↑" : "↓") : "↕"}</button>`,
        ),
      ],
      a
        .slice(offset, offset + 8)
        .map((r) => [
          `<button class="link" onclick="drill('${r.key[0]}','${r.key[1]}')">${r.key[0]} ↗</button>`,
          r.key[1],
          title(r.key[2]),
          ...fields.map((k) => (k==="short"&&r.short>0 ? `<span class="pill amber">${num(r.short)}</span>` : k in r ? num(r[k]) : pct(r.metrics[k]))),
        ]),
    ) +
    `<div class="row detail"><span>${a.length ? offset + 1 : 0}–${Math.min(offset + 8, a.length)} of ${a.length} series</span><div class="flex"><button ${!offset ? "disabled" : ""} onclick="offset-=8;rows()">Previous</button><button ${offset + 8 >= a.length ? "disabled" : ""} onclick="offset+=8;rows()">Next</button></div></div>`;
}
function inventory() {
  const a = d.scenario,
    b = d.baseline;
  return (
    `<section><h2>Simulated inventory policy</h2><p>One order arrives before day one. Opening stock uses trailing sales. Costs are hypothetical dollars.</p><div class="filters">${[
      ["lead", "Cycle days", [1, 3, 7, 14, 21, 28], 7],
      ["buffer", "Safety multiplier", [0, 0.25, 0.5, 1, 2], 0.5],
      ["cover", "Opening days", [0, 3, 5, 7, 14], 5],
      ["holding", "Holding / unit-day", [0.01, 0.05, 0.1, 0.2], 0.05],
      ["shortage", "Lost unit cost", [1, 3, 5, 10], 3],
    ]
      .map(([k, l, o, v]) =>
        choose(
          k,
          l,
          o.map((x) => [x, x]),
          q[k] ?? v,
        ),
      )
      .join(
        "",
      )}</div><small>Effective cycle is ${d.lead} days, capped by forecast horizon. Fixed fee of $2 per positive order.</small></section>` +
    strip([
      ["Fill rate", pct(a.fill), "Share of units supplied"],
      ["Series with stockouts", num(a.stockouts), "Out of " + d.rows.length],
      ["Closing units", num(a.ending), "Remaining after cycle"],
      ["Scenario cost", "$" + num(a.cost, 2), "Holding, lost sales and fees"],
    ]) +
    `<section><h2>Policy comparison</h2>${table(
      [
        "Forecast",
        "Lost units",
        "Avg. stock",
        "Holding",
        "Shortage",
        "Order fees",
        "Total",
      ],
      [a, b].map((r, i) => [
        i ? "Weekly naive" : d.name,
        ...["lost", "average", "holding", "penalty", "ordering", "cost"].map(
          (k) => num(r[k], 2),
        ),
      ]),
    )}<p>Results depend on assumed costs and availability. Historical sales may understate unmet demand. Unfilled and closing units use realized sales.</p></section>` +
    details()
  );
}
const op = (a, v = "", label = title(a)) =>
  `<button onclick="ask('${a}','${v}')">${label}</button>`;
function registry() {
  const m = c.versions.find((v) => v.id === c.live);
  return `<section><div class="row"><div><span class="tag">Champion</span><h2 class="detail">${m.name} · ${m.id}</h2><p>Four validation origins · 33,600 assessments per recipe</p></div><div class="flex">${c.prior ? op("rollback", "", "Roll back") : ""}${op("retrain", "", "Retrain challengers")}</div></div>
 ${table(
   [
     "Version",
     "Recipe",
     "Validation WAPE",
     "Bias",
     "Coverage",
     "Test WAPE",
     "Fit + eval",
     "Controls",
   ],
   c.versions.map((v) => [
     v.id.slice(0, 8) + "…" + v.id.slice(-1),
     v.name,
     pct(v.validation.wape),
     pct(v.validation.bias),
     pct(v.validation.coverage),
     pct(v.test.wape),
     num(v.seconds * 1000, 2) + " ms",
     v.retired
       ? "Retired"
       : v.id === c.live
         ? '<span class="tag">Live</span>'
         : `<div class="flex">${op("promote", v.id)}${v.id === c.prior ? "Fallback" : op("retire", v.id)}</div>`,
   ]),
 )}
 <p>Promotion requires lower validation WAPE than both champion and weekly naive, ≤10% absolute bias, ≥85% coverage and no state regression above 2 points. Test results are for reporting only.</p></section>
 <section><h2>Validation by origin</h2>${table(
   ["Model", "Fold 1", "Fold 2", "Fold 3", "Fold 4", "Baseline checks"],
   c.versions.map((v) => [
     v.name,
     ...v.folds.map((f) => pct(f.wape)),
     v.reasons.join(" · ") || "Passed",
   ]),
 )}</section>
 <section><h2>Deployment history</h2>${table(
   ["Time", "Decision", "Version", "Actor", "Detail"],
   c.audit.map(([t, e, v, a, r]) => [
     new Date(t * 1000).toLocaleString(),
     e,
     v,
     a,
     r,
   ]),
 )}</section>`;
}
function monitoring() {
  let m = c.monitor;
  return `<section><div class="row"><h2>Incident history</h2><span class="pill blue">Weekly naive · historical replay</span></div>${m.alerts.map((a) => `<hr><div class="row"><div><span class="pill amber">${a.severity}</span> &nbsp; <b>${a.signal}</b> · ${a.date}<p>${pct(a.limit)} → ${pct(a.value)} &nbsp; ${a.guide}</p></div>${c.ack.includes(String(a.id)) ? "Acknowledged" : op("ack", a.id, "Acknowledge")}</div>`).join("") || "<p>No active alerts</p>"}</section>
 <div class="grid"><section><h2>Forecast error over time</h2><p>WAPE per matured 28-day batch · baseline calibrated July 19, 2015</p>${m.windows.map((w) => `<div class="row detail">${w.through} · age ${w.age_days}d<b>${pct(w.metrics.wape)}</b></div><div class="bar"><div style="width:${pct(w.metrics.wape)}"></div></div>`).join("")}</section><section><h2>Residual diagnostics</h2>${table(
   ["Through", "Bias", "Coverage"],
   m.windows.map((w) => [
     date(w.through),
     pct(w.metrics.bias),
     pct(w.metrics.coverage),
   ]),
 )}<p>Check holiday exposure before attributing a trend to changes in buyer behavior.</p></section></div>
 <section><h2>Distribution shifts</h2><p>Distances against the prior 364 days’ aligned window. Reference limits use the empirical 95th percentile of ${m.reference} windows.</p>${table(
   ["Signal", ...m.windows.map((w) => date(w.through)), "Limit"],
   Object.entries(m.limits).map(([key, l]) => [
     key,
     ...m.windows.map((w) => num(w.stats[key], 3)),
     num(l, 3),
   ]),
 )}</section>`;
}
function system() {
  let a = c.quality;
  return (
    strip([
      ["Panel cells", num(a.rows), a.start + " to " + a.end],
      ["Missing", a.missing, a.duplicates + " duplicate keys"],
      ["Recorded zeros", pct(a.zero), a.inactive + " inactive series · 56d"],
      [
        "API mean",
        num(health.mean_ms, 1) + " ms",
        health.requests + " prior API calls",
      ],
    ]) +
    `<section><h2>Source integrity</h2><p>M5 evaluation · 30 products across 10 stores · daily unit sales</p><div class="detail">Archive SHA-256 &nbsp; <code>${a.source}</code></div><p>99.9th percentile ${a.p999} units · maximum ${a.maximum}. Large sales retained for investigation.</p></section>
 <section><h2>Release measurements</h2>${table(["Full run", "Ingestion", "Monitoring", "Python", "NumPy", "API errors", "Forecast errors"], [[num(c.seconds, 3) + " s", num(c.load_seconds, 3) + " s", num(c.monitor_seconds, 3) + " s", c.python, c.numpy, health.errors, health.forecast_failures]])}<p>Build timings belong to the active release. API counters reset when the process restarts.</p></section>
 <section><h2>Retraining runs</h2>${
   c.jobs.length
     ? table(
         ["Start", "State", "Detail"],
         c.jobs.map(([t, s, r]) => [new Date(t * 1000).toLocaleString(), s, r]),
       )
     : "<p>No operator runs recorded. The bundled replay is available in Model registry.</p>"
 }</section>`
  );
}
function download() {
  const csv = [
    "version,product,store,category,state,date,forecast_units,actual_units,lower_90,upper_90",
    ...d.forecast.map((v, i) =>
      [
        d.version,
        q.item || "All",
        q.store || "All",
        q.category || "All",
        q.state || "All",
        d.dates[56 + i],
        v,
        d.actual[i],
        d.lower[i],
        d.upper[i],
      ].join(","),
    ),
  ].join("\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
  a.download = "tallyline-" + d.version + ".csv";
  a.click();
  URL.revokeObjectURL(a.href);
}
function ask(a, v) {
  action = a;
  version = v;
  $("#op").textContent = title(a) + " " + v;
  $("#context").textContent =
    a === "retrain"
      ? "Rebuild from the pinned archive. This may download M5. The current champion stays live."
      : "This operation is recorded in the audit history.";
  $("dialog").showModal();
}
$("form").onsubmit = async (e) => {
  e.preventDefault();
  let key = $("dialog input").value;
  $("form").reset();
  $("dialog").close();
  notice("Processing " + action + "…");
  try {
    await api(
      "operations/" + action + "?version=" + encodeURIComponent(version),
      { method: "POST", headers: { Authorization: "Bearer " + key } },
    );
    notice("Completed · " + action);
  } catch (err) {
    notice(err.message);
  }
  await refresh();
};
async function refresh() {
  const id = ++seq;
  try {
    if (page === 0) delete q.version;
    let [cat, data, stats] = await Promise.all([
      api("catalog"),
      page < 3 ? api("forecast?" + new URLSearchParams(q)) : null,
      page === 5 ? api("health") : null,
    ]);
    if (id !== seq) return;
    c = cat;
    d = data;
    health = stats;
    $("nav").innerHTML = pages
      .map(
        (s, i) =>
          `${i === 0 ? "<h3>Planning</h3>" : i === 3 ? "<h3>Model operations</h3>" : ""}<button class="${page === i ? "on" : ""}" onclick="go(${i})">${icon(i)}${s}</button>`,
      )
      .join("");
    $("nav .on").scrollIntoView({ block: "nearest", inline: "nearest" });
    $("#crumb").innerHTML =
      `${page < 3 ? "Planning" : "Model operations"} <span>/</span> <b>${pages[page]}</b>`;
    $("#bell").innerHTML = icon(6);
    $("#bell").onclick = () => go(4);
    $("#bell").className = c.monitor.alerts.some(
      (a) => !c.ack.includes(String(a.id)),
    )
      ? "warn"
      : "";
    let subtitle =
      page < 3
        ? `${date(d.dates[56])} – ${date(d.dates.at(-1))}, 2016 &nbsp; · &nbsp; Issued ${date(d.origin)} &nbsp; · &nbsp; M5 retail sales`
        : [
            "Compare experiments and manage forecast releases.",
            "Inspect delayed outcomes and investigate distribution changes.",
            "Review dataset quality, batch processing and service health.",
          ][page - 3];
    main.innerHTML =
      `<div class="row"><div><h1>${pages[page]}</h1><p>${subtitle}</p></div>${page < 3 ? `<button class="primary" onclick="download()">${icon(7)}Export CSV</button>` : ""}</div>` +
      (page < 3 ? filters() : "") +
      [demand, demand, inventory, registry, monitoring, system][page]();
    rows();
    plot();
  } catch (e) {
    if (id === seq) {
      main.innerHTML =
        '<h2>Unable to load this view</h2><p></p><button onclick="q={};go(0)">Return to overview</button>';
      main.querySelector("p").textContent = e.message;
      console.error(e);
    }
  }
}
refresh();

function horizonPanel() {
  return (
    "<h2>Error by forecast week</h2><p>Daily series · selected scope</p>" +
    d.weeks
      .map(
        (m, i) =>
          `<div class="row detail"><b>Week ${i + 1}</b><span>${pct(m.wape)} WAPE</span></div><div class="bar"><div style="width:${Math.min(100, 100 * (m.wape || 0))}%"></div></div><small>Bias ${pct(m.bias)} · Coverage ${pct(m.coverage)}</small>`,
      )
      .join("")
  );
}
function storesPanel() {
  return `<section><h2>Store comparisons</h2><p>Ranked by daily WAPE, highest first. Select a store to investigate its products.</p>${table(
    ["Store", "WAPE", "Bias", "MAE", "Coverage"],
    Object.entries(d.stores)
      .sort((a, b) => b[1].wape - a[1].wape)
      .map(([k, v]) => [
        `<button class="link" onclick="change('store','${k}')">${k} ↗</button>`,
        pct(v.wape),
        pct(v.bias),
        num(v.mae, 2),
        pct(v.coverage),
      ]),
  )}</section>`;
}
