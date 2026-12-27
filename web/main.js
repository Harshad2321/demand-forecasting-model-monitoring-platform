const $ = (s) => document.querySelector(s),
  main = $("article");
const pages = [
  "Demand overview",
  "Forecast explorer",
  "Inventory planning",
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
  stop();
  page = i;
  if (i === 2) {
    planSearch = "";
    queue = "All";
    planPage = 0;
    fromDay = 0;
  }
  offset = 0;
  search = "";
  window.scrollTo(0, 0);
  refresh();
}
function change(k, v) {
  stop();
  if (k === "origin") delete q.asof;
  if (page === 2) {
    planSearch = "";
    planPage = fromDay = 0;
    queue = "All";
  }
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
const strip = (items) =>
  `<div class="strip">${items.map(([l, n, s]) => `<div><span>${l}</span><strong>${n}</strong><small>${s}</small></div>`).join("")}</div>`;
const table = (head, rows) =>
  `<div class="scroll"><table><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((x) => `<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
let study,
  playing,
  showBand = true,
  showBase = false,
  activeMetric = "wape",
  scope = "All",
  clock,
  inspectKey;
const navLabels = [
  "Overview",
  "Forecasts",
  "Inventory",
  "Models",
  "Monitoring",
  "System",
];
const color = ["#514ee5", "#04a78c", "#f09b45"];
const glyph = (path, size = 17) =>
  `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8"><path d="${path}"/></svg>`;
const arr = glyph("M5 12h14m-6-6 6 6-6 6");
const pick = (
  id,
  label,
  opts,
  selected,
  handler = `change('${id}',this.value)`,
) =>
  `<select aria-label="${label}" id="${id}" onchange="${handler}">${opts.map(([v, l]) => `<option value="${v}" ${String(selected) == String(v) ? "selected" : ""}>${l}</option>`).join("")}</select>`;
function filters() {
  const icons = [
    "M3 4h7v7H3z M14 4h7v7h-7z M3 15h7v6H3z M14 15h7v6h-7z",
    "M4 10v11h16V10M3 5h18l1 5c-2 3-4 3-5 0-1 3-4 3-5 0-1 3-4 3-5 0-1 3-4 3-5 0z M9 21v-6h6v6",
    paths[2],
    "M20 10q0 5-8 12Q4 15 4 10a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
  ];
  let f = ["item", "store", "category", "state"].map((key, i) => {
    let keys = c.keys.filter(
      (k) =>
        (i !== 0 || !q.category || k[2] === q.category) &&
        (i !== 1 || !q.state || k[3] === q.state),
    );
    return `<div class="opt ${q[key] ? "chosen" : ""}">${glyph(icons[i])}${pick(key, key, [["", ["All products", "All stores", "All categories", "All states"][i]], ...Array.from(new Set(keys.map((k) => k[i])), (v) => [v, i === 2 ? title(v) : v])], q[key] || "")}</div>`;
  });
  return `<div class="filters scope">${f[3]}${f[1]}${f[2]}${f[0]}${page ? pick("version", "Model version", [["", "Champion"], ...c.versions.map((v) => [v.id, v.name + " · " + v.id.slice(0, 6)])], q.version || "") : ""}<button class="reset" onclick="q={};go(page)">${glyph("M3 5v6h6M3 11a9 9 0 1 1 2 7")} Reset</button><small>${d.rows.length} store-product series</small></div>`;
}
function toolbar() {
  return `<div class="flex controls"><div class="opt">${glyph("M3 5h18v16H3zM3 10h18M7 3v4M17 3v4")}${pick(
    "origin",
    "Issue date",
    c.origins.map((o) => [o.id, date(o.date) + ", 2016 · " + o.phase]),
    q.origin || 1913,
  )}</div>${pick(
    "horizon",
    "Forecast horizon",
    [7, 14, 21, 28].map((v) => [v, v + " days"]),
    q.horizon || 28,
  )}<button class="primary" onclick="download()">${icon(7)}Export CSV</button></div>`;
}
function stop() {
  clearTimeout(clock);
  playing = false;
}
function seek(t) {
  stop();
  q.asof = t;
  refresh();
}
async function step() {
  const h = +q.horizon || 28;
  q.asof = (q.asof ?? h) >= h ? 0 : +q.asof + 1;
  playing = q.asof < h;
  await refresh();
  if (playing) clock = setTimeout(step, 480);
}
function toggleRun() {
  if (playing) {
    stop();
    refresh();
  } else step();
}
function spark(values, col = "#5759df") {
  const peak = Math.max(1, ...values);
  return `<svg class="spark" width="74" height="29" viewBox="0 0 74 29" aria-hidden="true">${values.map((v, i) => `<rect x="${i * 5.3}" y="${28 - (26 * v) / peak}" width="3.6" height="${Math.max(1, (26 * v) / peak)}" rx="1.6" fill="${col}" opacity="${0.45 + (v / peak) * 0.55}"/>`).join("")}</svg>`;
}
function plot() {
  let el = $(".plot");
  if (!el) return;
  let w = el.clientWidth,
    h = el.clientHeight - 29,
    n = span,
    all = d.history.slice(-n).concat(d.actual),
    pred = [all[n - 1], ...d.forecast],
    labels = d.dates.slice(56 - n);
  let peak = Math.max(
    ...all,
    ...d.forecast,
    ...(showBand ? d.upper : []),
    ...(showBase ? d.baseline_forecast : []),
    1,
  );
  let scale = 10 ** Math.floor(Math.log10(peak / 4)),
    step = (Math.ceil((peak / 4 / scale) * 2) * scale) / 2;
  const pad = w < 500 ? 36 : 45,
    r = w - 13;
  let x = (i) => pad + ((r - pad) * i) / (labels.length - 1),
    y = (v) => 28 + (h - 30) * (1 - v / (4 * step));
  let pts = (arr, i) => arr.map((v, j) => [x(i + j), y(v)]).join(" "),
    line = (arr, i, col, dash = "") =>
      `<polyline points="${pts(arr, i)}" fill="none" stroke="${col}" stroke-width="2.6" stroke-dasharray="${dash}" stroke-linejoin="round" stroke-linecap="round"/>`;
  let cut = x(n - 1),
    svg = `<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#5553ed" stop-opacity=".19"/><stop offset="1" stop-color="#5553ed" stop-opacity="0"/></linearGradient></defs><rect x="${cut}" y="28" width="${r - cut}" height="${h - 28}" fill="#f3fbf9"/>`;
  for (let j = 0; j <= 4; j++) {
    let v = j * step;
    svg += `<path stroke="#e1e5ee" stroke-dasharray="${j ? "3 4" : ""}" d="M${pad} ${y(v)}H${r}"/><text x="${pad - 9}" y="${y(v) + 4}" text-anchor="end">${v >= 1000 ? num(v / 1000, 2) + "k" : num(v, 2)}</text>`;
  }
  let ticks = Math.max(2, Math.floor((w - 70) / 84));
  for (let j = 0; j <= ticks; j++) {
    let i = Math.round(((labels.length - 1) * j) / ticks);
    svg += `<text x="${x(i)}" y="${h + 20}" text-anchor="${j === 0 ? "start" : j === ticks ? "end" : "middle"}">${date(labels[i])}</text>`;
  }
  svg += `<polygon points="${x(0)},${h} ${pts(all, 0)} ${x(all.length - 1)},${h}" fill="url(#fade)"/>`;
  if (showBand)
    svg += `<polygon points="${pts(d.upper, n)} ${d.lower
      .map((v, j) => [x(n + j), y(v)])
      .reverse()
      .join(" ")}" fill="#7edcc5" fill-opacity=".45"/>`;
  let cx = Math.min(r - 51, Math.max(53, cut));
  svg += `<path stroke="#8692a6" stroke-dasharray="4 4" d="M${cut} 21V${h}"/><rect x="${cx - 50}" y="1" width="100" height="21" rx="6" fill="#edf0f6"/><text fill="#344260" font-weight="600" x="${cx}" y="15" text-anchor="middle">Issued ${date(d.origin)}</text>${showBase ? line(d.baseline_forecast, n, "#eb9041", "3 4") : ""}${line(all, 0, "#514ee5")}${line(pred, n - 1, "#008a75", "6 4")}<circle cx="${x(all.length - 1)}" cy="${y(all.at(-1))}" r="4" fill="#514ee5" stroke="white" stroke-width="1.5"/><path id="cross" stroke="#435375" stroke-dasharray="3 3"/>`;
  el.innerHTML = `<svg role="img" aria-label="Actual units and issued forecast" tabindex="0" fill="#617087" font-size="11">${svg}</svg><div class="tip" hidden></div>`;
  let pos = n;
  function focusPoint(i) {
    pos = Math.max(0, Math.min(labels.length - 1, i));
    let j = pos - n;
    $("#cross").setAttribute("d", `M${x(pos)} 22V${h}`);
    let tip = $(".tip");
    tip.hidden = false;
    tip.style.left = Math.min(w - 176, Math.max(0, x(pos) - 82)) + "px";
    tip.style.top = "0";
    tip.innerHTML = `<b>${labels[pos]}</b><br>Actual · ${num(all[pos])}${j >= 0 ? `<br>Forecast · ${num(d.forecast[j], 1)}<br>90% · ${num(d.lower[j])} – ${num(d.upper[j])}${showBase ? "<br>Naïve · " + num(d.baseline_forecast[j]) : ""}` : ""}`;
  }
  el.onpointermove = (e) =>
    focusPoint(
      Math.round(
        ((e.clientX - el.getBoundingClientRect().left - pad) *
          (labels.length - 1)) /
          (r - pad),
      ),
    );
  el.onkeydown = (e) => {
    if (e.key.startsWith("Arrow")) {
      e.preventDefault();
      focusPoint(pos + (e.key === "ArrowLeft" ? -1 : 1));
    }
  };
  el.onpointerleave = () => {
    $(".tip").hidden = true;
    $("#cross").removeAttribute("d");
  };
  el.onfocusout = el.onpointerleave;
}
window.onresize = plot;
function trajectory() {
  let m = d.metrics,
    h = d.forecast.length,
    t = d.actual.length;
  return `<section class="trajectory"><div class="row"><h2>Demand trajectory</h2><div class="flex compact"><button class="smallBtn ${showBase ? "chosen" : ""}" aria-pressed="${showBase}" onclick="showBase=!showBase;paint()">+ Weekly naïve</button>${pick(
    "history",
    "History range",
    [14, 28, 42, 56].map((v) => [v, v + "d history"]),
    span,
    "span=+this.value;plot()",
  )}</div></div>
 <div class="figures">${[
   ["Forecast units", num(sum(d.forecast))],
   ["Actual units", t ? num(sum(d.actual)) : "—"],
   ["WAPE", pct(m?.wape)],
   ["90% coverage", pct(m?.coverage)],
 ]
   .map(
     ([label, v]) => `<div><small>${label}</small><strong>${v}</strong></div>`,
   )
   .join("")}</div>
 <div class="legend"><span><i></i>Actual</span><span><i class="dashed"></i>Forecast</span><button class="bare" aria-pressed="${showBand}" onclick="showBand=!showBand;paint()"><i class="band">${showBand ? "✓" : ""}</i>90% interval</button>${showBase ? "<span>🟠 Weekly naïve</span>" : ""}<small>${d.name} · ${d.version === c.live ? "Champion" : "Comparison"}</small></div>
 <div class="plot"></div>
 <div class="replay"><button aria-label="${playing ? "Pause" : "Play"} replay" onclick="toggleRun()">${glyph(playing ? "M8 5v14M16 5v14" : "M7 4l12 8-12 8z", 15)}</button><span>Replay</span><input aria-label="Days of actual sales revealed" type="range" min="0" max="${h}" value="${t}" onchange="seek(+this.value)" style="--progress:${(t / h) * 100}%"><small>Day ${t} / ${h} · ${date(d.through)}</small></div></section>`;
}
function cubes() {
  const blocks = [
    [46, 74],
    [78, 90],
    [110, 74],
    [78, 58],
    [46, 42],
    [110, 42],
    [78, 26],
  ];
  return `<svg class="crates" viewBox="0 0 154 134" aria-hidden="true">${blocks.map(([x, y], j) => `<g transform="translate(${x} ${y})" stroke="#b4b8ff" stroke-width=".9"><path d="M0 0l27-14L0 -28l-27 14z" fill="${j === 6 ? "#8dffe7" : "#9898ff"}"/><path d="M0 0l-27-14v31L0 31z" fill="${j === 6 ? "#40d6bb" : "#6861ea"}"/><path d="M0 0l27-14v31L0 31z" fill="${j === 6 ? "#119b9c" : "#4039a7"}"/><path d="M-17 -19l27 14v10l6-3v-10l-27-14" fill="#ffffff55" stroke="none"/></g>`).join("")}</svg>`;
}
function watch() {
  const ranked = d.rows
    .map((r, i) => ({ ...r, i }))
    .sort((a, b) => b.projected_gap - a.projected_gap)
    .filter((r) => r.projected_gap > 0);
  return `<section class="watch"><div class="night">${cubes()}<div class="kicker">Inventory watch</div><div class="big">${ranked.length}<span> / ${d.rows.length}</span></div><strong>Below expected demand</strong><small>${d.lead}-day cycle · Simulated stock</small></div>
 <div class="watchlist"><div class="row"><h3>Largest supply gaps</h3><small>Units</small></div>${
   ranked
     .slice(0, 4)
     .map(
       (r) =>
         `<button onclick="inspect(${r.i})"><span><b>${r.key[0]}</b><small>${r.key[1]} · ${title(r.key[2])}</small></span>${spark(r.history)}<b class="negative">−${num(r.projected_gap, 1)}</b>›</button>`,
     )
     .join("") ||
   "<p>Opening stock covers the point forecast for the selected cycle.</p>"
 }</div><button class="next" onclick="go(2)">Review replenishment ${arr}</button></section>`;
}
function mix() {
  let groups = {};
  for (let r of d.rows) groups[r.key[2]] = (groups[r.key[2]] || 0) + r.units;
  let a = Object.entries(groups).sort((x, y) => y[1] - x[1]),
    total = sum(d.forecast),
    share = (v) => v / (total || 1),
    start = 0;
  return `<section class="mix"><h2>Forecast mix</h2><p>Units by category</p><div class="distribution"><svg viewBox="0 0 128 128" width="142" height="142"><circle cx="64" cy="64" r="50" fill="none" stroke="#eff2f6" stroke-width="18"/>${a
    .map(([k, v], i) => {
      const arc = `<circle transform="rotate(-90 64 64)" cx="64" cy="64" r="50" pathLength="100" stroke-width="18" fill="none" stroke="${color[i]}" stroke-dasharray="${Math.max(0, 100 * share(v) - 0.8)} 100" stroke-dashoffset="-${start}" onclick="change('category','${k}')"><title>${title(k)} · ${num(v)}</title></circle>`;
      start += 100 * share(v);
      return arc;
    })
    .join(
      "",
    )}<text text-anchor="middle" x="64" y="64" fill="#1d2744" font-size="16" font-weight="650">${num(total)}</text><text text-anchor="middle" x="64" y="79" fill="#626e82" font-size="10">units</text></svg><div>${a.map(([k, v], i) => `<button class="bare" onclick="change('category','${k}')"><i style="background:${color[i]}"></i>${title(k)}<b>${pct(share(v))}</b></button>`).join("")}</div></div></section>`;
}
function heat() {
  const names = [...new Set(d.rows.map((r) => r.key[1]))],
    cats = [...new Set(d.rows.map((r) => r.key[2]))];
  const cell = (s, k) => {
    const rows = d.rows.filter((r) => r.key[1] === s && r.key[2] === k),
      actual = sum(rows.map((r) => r.actual));
    let v = actual
      ? sum(
          rows.map((r) =>
            activeMetric === "wape" ? r.absolute_error : r.signed_error,
          ),
        ) / actual
      : null;
    const col = v < 0 ? "227,119,48" : "77,73,219",
      alpha = Math.min(0.95, 0.05 + Math.abs(v) * 0.81);
    return `<button class="cell" title="${s} · ${k} · ${pct(v)}" style="background:${v === null ? "#eef0f5" : `rgba(${col},${alpha})`};color:${alpha > 0.58 ? "white" : "#222b51"}" onclick="q.store='${s}';q.category='${k}';go(1)">${pct(v)}</button>`;
  };
  return `<section class="heat"><div class="row"><h2>Store performance</h2><div class="tabs">${["wape", "bias"].map((key) => `<button class="${activeMetric === key ? "active" : ""}" onclick="activeMetric='${key}';paint()">${key === "wape" ? "WAPE" : "Bias"}</button>`).join("")}</div></div><p>${activeMetric === "wape" ? "Darker cells indicate larger errors." : "Orange indicates underforecasting. Purple indicates overforecasting."} Select a cell to explore.</p>${!d.actual.length ? "<p>Waiting for actual sales.</p>" : `<div class="matrix"><div style="grid-template-columns:100px repeat(${names.length},minmax(54px,1fr))"><span></span>${names.map((s) => `<span>${s}</span>`).join("")}${cats.map((k) => `<strong>${title(k)}</strong>${names.map((s) => cell(s, k)).join("")}`).join("")}</div></div>`}</section>`;
}
function demand() {
  const m = d.metrics;
  let weekly = `<section><h2>Forecast error by week</h2><p>Actuals through ${d.through}</p>${d.weeks.map((w, i) => `<div class="row detail">Week ${i + 1}<b>${pct(w.wape)}</b></div><div class="bar"><div style="width:${Math.min(100, 100 * (w.wape || 0))}%"></div></div><small>Bias ${pct(w.bias)} · Coverage ${pct(w.coverage)}</small>`).join("") || "<p>Play the replay to reveal outcomes.</p>"}</section>`;
  return (
    `<div class="grid">${trajectory()}${page === 0 ? watch() : weekly}</div>` +
    (page === 0
      ? `<div class="grid">${heat()}${mix()}</div>`
      : strip([
          ["Daily MAE", num(m?.mae, 2), "Units per series"],
          ["Bias", pct(m?.bias), "Positive = overforecast"],
          [
            "Weekly naïve WAPE",
            pct(d.baseline_metrics?.wape),
            "Same scope and period",
          ],
          ["Interval score", num(m?.interval_score, 2), "Lower is better"],
        ]) +
        `<section><h2>Backtest history</h2><p>Same products, model and horizon. Each earlier origin uses its own history.</p>${table(
          ["Issued", "Window", "WAPE", "Bias", "Coverage", "Interval score"],
          [...d.comparison, { ...m, date: d.origin, phase: d.phase }].map(
            (v) => [
              `<button class="link" onclick="change('origin',${c.origins.find((o) => o.date === v.date).id})">${v.date}</button>`,
              v.date === d.origin
                ? "Selected · " + d.actual.length + " days"
                : v.phase,
              pct(v.wape),
              pct(v.bias),
              pct(v.coverage),
              num(v.interval_score, 2),
            ],
          ),
        )}</section>` +
        (m ? storesPanel() : "")) +
    details()
  );
}
function diagnostic() {
  const m = c.monitor;
  const groups = Object.keys(m.windows[0].groups);
  const read = (w) => (scope === "All" ? w.metrics : w.groups[scope]);
  const start = read(m.windows[0]),
    last = read(m.windows.at(-1));
  return `<section class="diagnostic"><div class="row"><div><h2>Error investigation</h2><p>${scope} · ${pct(start.wape)} to ${pct(last.wape)} WAPE across six windows</p></div>${pick(
    "group",
    "Monitoring segment",
    ["All", ...groups].map((v) => [v, v === "All" ? "All series" : v]),
    scope,
    "scope=this.value;paint()",
  )}</div>
 <div class="columns">${m.windows.map((w, i) => `<button onclick="showWindow(${i})" style="--level:${Math.min(100, (100 * read(w).wape) / Math.max(...m.windows.map((v) => read(v).wape)))}%"><b>${pct(read(w).wape)}</b><i></i><small>${date(w.through)}</small></button>`).join("")}</div><p>Select a window to inspect signed bias, coverage and distribution changes.</p><div id="evidence"></div></section>`;
}
function showWindow(i) {
  const w = c.monitor.windows[i],
    m = scope === "All" ? w.metrics : w.groups[scope];
  $("#evidence").innerHTML =
    `<hr><div class="row"><h3>${scope} · ${w.through}</h3><small>${w.version} · age ${w.age_days}d</small></div>${strip(
      [
        ["WAPE", pct(m.wape), "Daily sales"],
        ["Bias", pct(m.bias), "Signed"],
        ["Coverage", pct(m.coverage), "90% nominal"],
        ["Interval score", num(m.interval_score, 2), "Units"],
      ],
    )}<p>Network-wide recorded zeros ${pct(w.zero_share)} · Missing ${pct(w.missing_share)} · Sales distance ${num(w.stats.Sales, 3)} units</p>`;
}
function leaderboard() {
  const best = [...c.versions].sort(
    (a, b) => a.validation.wape - b.validation.wape,
  );
  return `<section><div class="row"><h2>Validation ranking</h2><small>Select a model to inspect its forecasts</small></div>${best.map((v) => `<button class="rank" onclick="q={version:'${v.id}'};go(1)"><strong>${v.name}</strong><i><span style="width:${pct(v.validation.wape)}"></span></i><b>${pct(v.validation.wape)}</b><small>${v.retired ? "Retired" : v.id === c.live ? "Champion" : v.reasons[0] || "Baseline passed"}</small></button>`).join("")}</section>`;
}
function paint() {
  const subtitle =
    page < 3
      ? `${date(d.dates[56])} – ${date(d.dates.at(-1))}, 2016 <span>·</span> M5 retail sales`
      : [
          "Compare evaluation results and approve model releases.",
          "Review historical alerts and investigate the weekly baseline.",
          "Inspect source integrity, service health and batch performance.",
        ][page - 3];
  const head = `<div class="row title"><div><h1>${pages[page]}</h1><p>${subtitle}</p></div>${page < 3 ? toolbar() : `<button onclick="refresh()">Refresh</button>`}</div>`;
  main.innerHTML =
    head +
    (page < 3 ? filters() : "") +
    [demand, demand, inventory, registry, monitoring, system][page]();
  rows();
  plot();
  if ($("#evidence")) showWindow(5);
  if ($("#planRows")) plannerRows();
  if ($("#search")) $("#search").value = search;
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
  if (!fields.includes(sort)) {
    sort = page === 2 ? "short" : "units";
    sortDirection = -1;
  }
  let val = (r) => r[sort] ?? r.metrics?.[sort] ?? -Infinity;
  a.sort((x, y) => sortDirection * (val(x) - val(y)));
  $("#rows").innerHTML =
    table(
      [
        "Product",
        "Store",
        "Category",
        ...fields.map(
          (k) =>
            `<button onclick="sortDirection=sort==='${k}'?-sortDirection:-1;sort='${k}';rows()">${{ units: "Forecast", wape: "WAPE", expected: "Cycle demand", short: "Unfilled", surplus: "Closing" }[k] || title(k)} ${sort === k ? (sortDirection > 0 ? "↑" : "↓") : "↕"}</button>`,
        ),
      ],
      a
        .slice(offset, offset + 8)
        .map((r) => [
          `<button class="link" onclick="drill('${r.key[0]}','${r.key[1]}')">${r.key[0]} ↗</button>`,
          r.key[1],
          title(r.key[2]),
          ...fields.map((k) =>
            k === "short" && r.short > 0
              ? `<span class="pill amber">${num(r.short)}</span>`
              : k in r
                ? num(r[k])
                : pct(r.metrics?.[k]),
          ),
        ]),
    ) +
    `<div class="row detail"><span>${a.length ? offset + 1 : 0}–${Math.min(offset + 8, a.length)} of ${a.length} series</span><div class="flex"><button ${!offset ? "disabled" : ""} onclick="offset-=8;rows()">Previous</button><button ${offset + 8 >= a.length ? "disabled" : ""} onclick="offset+=8;rows()">Next</button></div></div>`;
}
function inventory() {
  const a = d.scenario,
    b = d.baseline;
  return (
    `<section class="policy"><div class="row"><h2>Simulation policy</h2><div class="tabs"><button class="${!d.actual.length ? "active" : ""}" onclick="seek(0)">At issue</button><button class="${d.actual.length ? "active" : ""}" onclick="seek(d.forecast.length)">With actuals</button></div></div><div class="filters">${[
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
      )}</div><small>Effective cycle is ${d.lead} days, capped by forecast horizon. Opening stock uses trailing sales. Orders arrive before day one with a $2 fee per positive order.</small></section>` +
    worksheet() +
    (a
      ? `<h2 class="outcomes">Original policy outcomes</h2><p>Historical sales against system proposals, excluding local edits. All costs are simulated.</p>` +
        strip([
          ["Fill rate", pct(a.fill), "Share of units supplied"],
          [
            "Series with stockouts",
            num(a.stockouts),
            "Out of " + d.rows.length,
          ],
          ["Closing units", num(a.ending), "Remaining after cycle"],
          [
            "Scenario cost",
            "$" + num(a.cost, 2),
            "Holding, lost sales and fees",
          ],
        ]) +
        `<section><h2>Scenario cost</h2>${[a, b].map((r, i) => `<div class="row detail"><strong>${i ? "Weekly naïve" : d.name}</strong><b>$${num(r.cost, 2)}</b></div><div class="stack">${["holding", "penalty", "ordering"].map((k, j) => `<div title="${k} · $${num(r[k], 2)}" style="background:${color[j]};width:${pct(r[k] / Math.max(1, a.cost, b.cost))}"></div>`).join("")}</div>`).join("")}<div class="legend">${["Holding", "Shortage", "Order fees"].map((k, i) => `<span><i style="border-color:${color[i]}"></i>${k}</span>`).join("")}</div>${table(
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
            ...[
              "lost",
              "average",
              "holding",
              "penalty",
              "ordering",
              "cost",
            ].map((k) => num(r[k], 2)),
          ]),
        )}<p>Results depend on assumed costs and availability. Historical sales may understate unmet demand. Unfilled and closing units use realized sales.</p></section>` +
        details()
      : '<p class="detail">Cycle outcomes are hidden until the chosen cycle has elapsed. Select With actuals to reveal them.</p>')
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
     v.id.length > 12 ? v.id.slice(0, 8) + "…" + v.id.slice(-1) : v.id,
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
 ${leaderboard()}${studyPanel()}<section><h2>Validation by origin</h2>${table(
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
let monitorQuery = {};
function selectMonitor(key, value) {
  if (value) monitorQuery[key] = value;
  else delete monitorQuery[key];
  refresh();
}
function diagnosticsPanel() {
  let m = d.metrics,
    max = Math.max(1, ...d.histogram.flatMap((r) => [r.reference, r.current]));
  return `<section><div class="row"><div><h2>Release diagnostics</h2><p>${d.model} · Issued ${d.origin} · ${d.age} days since calibration</p></div><div class="flex">
 ${pick("release", "Monitored model", [["", "Champion"], ...c.versions.map((v) => [v.id, v.name + " · " + v.id.slice(0, 6)])], monitorQuery.version || "", "selectMonitor('version',this.value)")}
 ${pick(
   "issue",
   "Monitored origin",
   c.origins.map((o) => [o.id, o.date]),
   monitorQuery.origin || 1913,
   "selectMonitor('origin',this.value)",
 )}
 ${pick(
   "maturity",
   "Available actuals",
   [0, 7, 14, 21, 28].map((v) => [v, v ? v + " days" : "At issue"]),
   monitorQuery.asof ?? 28,
   "selectMonitor('asof',this.value)",
 )}</div></div>
 ${
   !m
     ? '<p class="detail">Waiting for actual sales. Residual diagnostics are unavailable at issuance.</p>'
     : `<div class="compare"><div><div class="legend"><span><i></i>Observed residuals</span><span><i style="border-color:#9ddacc"></i>Calibration average</span></div>
 <div class="histogram">${d.histogram.map((r) => `<div title="${r.bucket} · ${r.current} observed vs ${num(r.reference, 1)} calibration"><div><i style="height:${(100 * r.current) / max}%"></i><i style="height:${(100 * r.reference) / max}%"></i></div><small>${r.bucket}</small></div>`).join("")}</div><small>Actual minus forecast, units · Upper bounds excluded · ${num(m.count)} observations</small></div>
 <div>${table(
   ["State", "WAPE", "Bias", "Coverage"],
   Object.entries(d.regions).map(([s, r]) => [
     s,
     pct(r.wape),
     pct(r.bias),
     pct(r.coverage),
   ]),
 )}<p>Mean residual distance <b>${num(sum(d.distances) / d.blocks, 2)} units</b> across six matched calibration windows. Positive residuals mean demand exceeded the forecast.</p></div></div>`
 }</section>`;
}

function monitoring() {
  let m = c.monitor;
  return `<section><div class="row"><h2>Baseline incident history</h2><span class="pill blue">Weekly naive · historical replay</span></div>${m.alerts.map((a) => `<hr><div class="row"><div><span class="pill amber">${a.severity}</span> &nbsp; <b>${a.signal}</b> · ${a.date}<p>${pct(a.limit)} → ${pct(a.value)} &nbsp; ${a.guide}</p></div>${c.ack.includes(String(a.id)) ? "Acknowledged" : op("ack", a.id, "Acknowledge")}</div>`).join("") || "<p>No active alerts</p>"}</section>
 ${diagnosticsPanel()}${diagnostic()}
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
    `<section><div class="row"><h2>Release lineage</h2><span class="pill">${c.live}</span></div><div class="pipeline">${[
      ["Archive", c.quality.rows.toLocaleString() + " daily records"],
      ["Validation", c.config.origins.length - 1 + " origins"],
      ["Selection", c.versions.find((v) => v.id === c.live).name],
      ["Serving", "Batch retrieval"],
    ]
      .map(
        ([name, value], i) =>
          `<div><b>0${i + 1}</b><strong>${name}</strong><small>${value}</small></div>`,
      )
      .join(
        "",
      )}</div><details><summary>Source fingerprints</summary>${Object.entries(
      c.code,
    )
      .map(([file, sha]) => `<p>${file} <code>${sha}</code></p>`)
      .join("")}</details></section>` +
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
     : "<p>No operator runs recorded. The historical replay is available in Model registry.</p>"
 }</section>`
  );
}
function download() {
  const csv = [
    "version,issued,phase,product,store,category,state,date,forecast_units,actual_units,lower_90,upper_90",
    ...d.forecast.map((v, i) =>
      [
        d.version,
        d.origin,
        d.phase,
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
      "operations/" +
        action +
        "?version=" +
        encodeURIComponent(version) +
        "&expected=" +
        encodeURIComponent(c.live),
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
  main.setAttribute("aria-busy", "true");
  try {
    if (page === 0) delete q.version;
    if (page === 3 && !study) study = await api("study");
    let [cat, data, stats] = await Promise.all([
      api("catalog"),
      page < 3
        ? api("forecast?" + new URLSearchParams(q))
        : page === 4
          ? api("monitor?" + new URLSearchParams(monitorQuery))
          : null,
      page === 5 ? api("health") : null,
    ]);
    if (id !== seq) return;
    c = cat;
    d = data;
    health = stats;
    $("nav").innerHTML = navLabels
      .map(
        (s, i) =>
          `<button class="${page === i ? "on" : ""}" aria-current="${i === page ? "page" : "false"}" onclick="go(${i})">${icon(i)}${s}</button>`,
      )
      .join("");
    const active = $("nav .on");
    $("nav").scrollLeft =
      active.offsetLeft -
      $("nav").offsetLeft -
      $("nav").clientWidth / 2 +
      active.clientWidth / 2;
    $("#bell").innerHTML = icon(6);
    $("#bell").onclick = () => go(4);
    $("#bell").className = c.monitor.alerts.some(
      (a) => !c.ack.includes(String(a.id)),
    )
      ? "warn"
      : "";
    paint();
    main.removeAttribute("aria-busy");
  } catch (e) {
    if (id === seq) {
      stop();
      main.removeAttribute("aria-busy");
      main.innerHTML =
        '<h2>Unable to load this view</h2><p></p><button onclick="q={};go(0)">Return to overview</button>';
      main.querySelector("p").textContent = e.message;
      console.error(e);
    }
  }
}
refresh();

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

function studyPanel() {
  const later = study.confirmation.models,
    early = study.sensitivity.models;
  return `<section><div class="row"><h2>Independent forward check</h2><span class="pill blue">Research only · May 23 – Jun 19</span></div>
 <p>Top-down allocation and SBA were evaluated separately from the registered releases. Compare the additional 28 days with the original holdout.</p>
 ${table(
   [
     "Method",
     "April–May WAPE",
     "May–June WAPE",
     "June bias",
     "June coverage",
     "June intermittent WAPE",
   ],
   Object.entries(later).map(([name, m]) => [
     name,
     pct(early[name].test.wape),
     pct(m.overall.wape),
     pct(m.overall.bias),
     pct(m.overall.coverage),
     pct(m.sparse.wape),
   ]),
 )}
 <p>Top-down allocation improved point error but reduced interval coverage. No routing change was made.</p></section>`;
}
