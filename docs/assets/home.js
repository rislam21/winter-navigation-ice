// Home page: live hero map, live numbers and three interactive charts (plain SVG, no chart library).
(function () {
  const RAW = "https://raw.githubusercontent.com/rislam21/winter-navigation-ice/live/";
  const q = new URLSearchParams(location.search);
  const LIVE_URL = q.get("live") || RAW + "latest.json";
  const STATS_URL = q.get("stats") || RAW + "stats.json";
  const HISTORY_URL = "data/history.json";
  const C = { ink: "#0e2a3b", sea: "#2f6e8e", sea2: "#8fb8cc", ice: "#d9e3ea", signal: "#c8102e", muted: "#557080" };
  const NS = "http://www.w3.org/2000/svg";
  const minuteStamp = () => Math.floor(Date.now() / 60000);
  const getJSON = url => fetch(url + (url.includes("?") ? "&" : "?") + "t=" + minuteStamp(), { cache: "no-store" })
    .then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  const $ = id => document.getElementById(id);
  const fmt = (v, d = 0) => v == null || Number.isNaN(v) ? "–" : Number(v).toLocaleString("en-GB", { maximumFractionDigits: d, minimumFractionDigits: d });
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;

  function el(tag, attrs = {}, parent) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }
  function countTo(node, target, decimals = 0) {
    if (!node) return;
    if (reduceMotion || target == null || Number.isNaN(target)) { node.textContent = fmt(target, decimals); return; }
    const start = performance.now(), dur = 700;
    const step = t => {
      const k = Math.min(1, (t - start) / dur), e = 1 - Math.pow(1 - k, 3);
      node.textContent = fmt(target * e, decimals);
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  // draw at the real on-screen width so text stays readable on phones
  const chartWidth = (box, max) => Math.round(Math.max(320, Math.min(max, (box.clientWidth || max) - 20)));
  function niceMax(v) {
    const p = Math.pow(10, Math.floor(Math.log10(v || 1))), m = v / p;
    const steps = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
    return steps.find(x => m <= x) * p;
  }
  // pick a tick count that gives round steps (5, 10, 15 rather than 3.8, 7.5, 11.3)
  function ticks(min, max) {
    const span = max - min;
    const round = st => { const p = Math.pow(10, Math.floor(Math.log10(st))), r = st / p;
      return [1, 2, 2.5, 5, 10].some(x => Math.abs(r - x) < 1e-9); };
    const n = [4, 5, 3, 6, 2].find(k => round(span / k)) || 4;
    const out = []; for (let i = 0; i <= n; i++) out.push(min + span * i / n); return out;
  }
  function tipAt(box, x, y, html) {
    const tip = box.querySelector(".tip");
    tip.innerHTML = html;
    tip.style.left = x + "px"; tip.style.top = y + "px";
    tip.classList.add("on");
  }
  function tipOff(box) { box.querySelector(".tip").classList.remove("on"); }
  // map SVG coords to the chart box (the SVG scales with the page)
  function toBox(svg, box, x, y) {
    const r = svg.getBoundingClientRect(), b = box.getBoundingClientRect(), vb = svg.viewBox.baseVal;
    return [r.left - b.left + x * r.width / vb.width, r.top - b.top + y * r.height / vb.height];
  }
  function setupToggle(groupEl, onChange) {
    groupEl.addEventListener("click", e => {
      const b = e.target.closest("button"); if (!b) return;
      groupEl.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b ? "true" : "false"));
      onChange(b.dataset.m);
    });
  }

  /* ---------- 1. live hero map + numbers ---------- */
  let map = null, shipLayer = null;
  function initMap() {
    if (!window.L || !$("hero-map")) return;
    map = L.map("hero-map", { zoomControl: false, attributionControl: true, scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 12, attribution: "© OpenStreetMap contributors" }).addTo(map);
    L.control.zoom({ position: "bottomright" }).addTo(map);
    const wide = window.innerWidth > 760;
    map.fitBounds([[60.3, 17.0], [66.0, 25.8]], { paddingTopLeft: wide ? [480, 20] : [10, 10], paddingBottomRight: [20, wide ? 80 : 10] });
    shipLayer = L.layerGroup().addTo(map);
  }
  function drawShips(ships) {
    if (!shipLayer) return;
    shipLayer.clearLayers();
    const order = { other: 0, passenger: 0, tug: 0, cargo: 1, tanker: 1, icebreaker: 2 };
    ships.slice().sort((a, b) => (order[a.category] ?? 0) - (order[b.category] ?? 0)).forEach(s => {
      const ib = s.category === "icebreaker", big = s.category === "cargo" || s.category === "tanker";
      const color = ib ? C.signal : big ? C.sea : C.sea2;
      if (s.trail && s.trail.length > 1 && (s.sog ?? 0) >= 1) {
        L.polyline(s.trail.map(p => [p[0], p[1]]), { color, weight: ib ? 2.5 : 1.5, opacity: .6, interactive: false }).addTo(shipLayer);
      }
      L.circleMarker([s.lat, s.lon], { radius: ib ? 6.5 : big ? 4.5 : 3.5, color: "#fff", weight: ib ? 2 : 1, fillColor: color, fillOpacity: 1 })
        .bindTooltip(`${(s.name || "MMSI " + s.mmsi).replace(/[<>&]/g, "")} · ${s.sog ?? "–"} kn`, { direction: "top" })
        .addTo(shipLayer);
    });
  }
  function loadLive() {
    getJSON(LIVE_URL).then(d => {
      const ships = d.ships || [];
      drawShips(ships);
      const moving = ships.filter(s => (s.sog ?? 0) >= 1);
      const big = moving.filter(s => s.category === "cargo" || s.category === "tanker");
      const avg = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
      countTo($("ls-ships"), ships.length);
      countTo($("ls-moving"), moving.length);
      countTo($("ls-ib"), ships.filter(s => s.category === "icebreaker").length);
      countTo($("ls-bay"), avg(big.filter(s => s.lat >= 63.5).map(s => s.sog)), 1);
      countTo($("ls-sea"), avg(big.filter(s => s.lat < 63.5).map(s => s.sog)), 1);
      const mins = Math.max(0, Math.round((Date.now() - new Date(d.updated)) / 60000));
      $("ls-updated").innerHTML = `<i aria-hidden="true"></i>Live, updated ${mins < 1 ? "just now" : mins + " min ago"}`;
    }).catch(() => { $("ls-updated").innerHTML = "<i aria-hidden=\"true\" style=\"background:#f59e0b\"></i>Live data unavailable right now"; });
  }

  /* ---------- 2. this winter, day by day (line chart) ---------- */
  let statDays = [], winterMetric = "speed";
  const W_SERIES = {
    speed: { unit: "kn", d: 1, series: [["bay_speed", "Bothnian Bay", C.signal], ["sea_speed", "Bothnian Sea", C.sea]], min0: true },
    stopped: { unit: "%", d: 0, series: [["bay_stopped_pct", "Cargo ships stopped, Bothnian Bay (incl. in port)", C.signal]], min0: true },
    ships: { unit: "", d: 0, series: [["ships", "Ships in the area", C.sea], ["moving", "Of which moving", C.sea2]], min0: true },
  };
  function drawWinter() {
    const box = $("chart-winter"); box.querySelectorAll("svg, .empty").forEach(n => n.remove());
    const cfg = W_SERIES[winterMetric];
    const days = statDays;
    if (days.length < 2) {
      const p = document.createElement("p"); p.className = "empty"; p.style.padding = "40px 16px"; p.style.margin = "0";
      p.textContent = "Daily statistics appear here after the first full days of collection."; box.appendChild(p); return;
    }
    const Wd = chartWidth(box, 720), Hd = 300, m = { l: 44, r: 16, t: 14, b: 30 };
    const svg = el("svg", { viewBox: `0 0 ${Wd} ${Hd}`, role: "img", "aria-label": "Line chart of daily values this winter" });
    box.insertBefore(svg, box.firstChild);
    const vals = days.flatMap(d => cfg.series.map(s => d[s[0]])).filter(v => v != null);
    const yMax = niceMax(Math.max(...vals) * 1.1), yMin = 0;
    const x = i => m.l + (Wd - m.l - m.r) * (days.length === 1 ? 0.5 : i / (days.length - 1));
    const y = v => Hd - m.b - (Hd - m.t - m.b) * (v - yMin) / (yMax - yMin);
    const g = el("g", { class: "grid" }, svg), ax = el("g", { class: "axis" }, svg);
    ticks(yMin, yMax).forEach(t => {
      el("line", { x1: m.l, x2: Wd - m.r, y1: y(t), y2: y(t) }, g);
      el("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end" }, ax).textContent = fmt(t, t % 1 ? 1 : 0);
    });
    const every = Math.max(1, Math.ceil(days.length / (Wd < 500 ? 4 : 7)));
    days.forEach((d, i) => {
      if (i % every === 0 || i === days.length - 1) {
        const dt = new Date(d.day + "T00:00:00Z");
        el("text", { x: x(i), y: Hd - 8, "text-anchor": "middle" }, ax).textContent =
          dt.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
      }
    });
    cfg.series.forEach(([key, , color]) => {
      let path = "", pen = false;
      days.forEach((d, i) => { const v = d[key]; if (v == null) { pen = false; return; } path += (pen ? "L" : "M") + x(i) + " " + y(v); pen = true; });
      el("path", { d: path, fill: "none", stroke: color, "stroke-width": 2.5, "stroke-linejoin": "round" }, svg);
      days.forEach((d, i) => { if (d[key] != null) el("circle", { cx: x(i), cy: y(d[key]), r: 3, fill: color }, svg); });
    });
    // hover / keyboard crosshair
    const cross = el("line", { y1: m.t, y2: Hd - m.b, stroke: C.ink, "stroke-dasharray": "3 3", opacity: 0 }, svg);
    const hit = el("rect", { x: m.l, y: m.t, width: Wd - m.l - m.r, height: Hd - m.t - m.b, fill: "transparent", tabindex: 0,
      "aria-label": "Use the left and right arrow keys to read each day" }, svg);
    let idx = days.length - 1;
    const show = i => {
      idx = Math.max(0, Math.min(days.length - 1, i));
      const d = days[idx], X = x(idx);
      cross.setAttribute("x1", X); cross.setAttribute("x2", X); cross.setAttribute("opacity", 1);
      const dt = new Date(d.day + "T00:00:00Z").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
      const lines = cfg.series.map(([k, label]) => `${label}: <b>${fmt(d[k], cfg.d)}${cfg.unit ? " " + cfg.unit : ""}</b>`).join("<br>");
      const top = Math.min(...cfg.series.map(([k]) => d[k] == null ? Hd : y(d[k])));
      const [bx, by] = toBox(svg, box, X, top);
      tipAt(box, bx, by, `<b>${dt}</b><br>${lines}<br><span style="opacity:.7">${d.snapshots} snapshots</span>`);
    };
    const pick = evt => {
      const r = svg.getBoundingClientRect(), vx = (evt.clientX - r.left) * Wd / r.width;
      show(Math.round((vx - m.l) / ((Wd - m.l - m.r) / Math.max(1, days.length - 1))));
    };
    hit.addEventListener("pointermove", pick);
    hit.addEventListener("pointerdown", pick);
    hit.addEventListener("pointerleave", () => { cross.setAttribute("opacity", 0); tipOff(box); });
    hit.addEventListener("focus", () => show(idx));
    hit.addEventListener("blur", () => { cross.setAttribute("opacity", 0); tipOff(box); });
    hit.addEventListener("keydown", e => {
      if (e.key === "ArrowLeft") { show(idx - 1); e.preventDefault(); }
      if (e.key === "ArrowRight") { show(idx + 1); e.preventDefault(); }
    });
    $("key-winter").innerHTML = cfg.series.map(([, label, color]) => `<span><i style="background:${color}"></i>${label}</span>`).join("");
  }
  function loadStats() {
    getJSON(STATS_URL).then(d => {
      statDays = (d.days || []).filter(x => x.snapshots >= 100)
        .map(x => ({ ...x, bay_stopped_pct: x.bay_stopped_share == null ? null : x.bay_stopped_share * 100 }));
      drawWinter();
    }).catch(() => { statDays = []; drawWinter(); });
  }
  setupToggle(document.querySelector("#this-winter .toggle"), mtr => { winterMetric = mtr; drawWinter(); });

  /* ---------- 3. twenty winters (bar chart + detail) ---------- */
  let hist = [], barMetric = "ice_volume", selected = null, histMsg = "Loading the winter history…";
  const BAR = {
    ice_volume: { label: "Ice volume over the winter", unit: "km³·days", d: 0 },
    max_extent_km2: { label: "Largest ice area", unit: "km²", d: 0, note: "The largest area hits a ceiling of about 97,800 km² when the whole gulf freezes, so ice volume ranks the harshest winters better." },
    ice_days: { label: "Days with ice", unit: "days", d: 0 },
  };
  const iceColor = t => { // pale ice to deep sea, by severity rank 0..1
    const a = [217, 227, 234], b = [14, 42, 59];
    return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * (0.15 + 0.85 * t))).join(",")})`;
  };
  function rankOf(w, key) {
    const vals = hist.filter(h => h[key] != null).map(h => h[key]).sort((p, q2) => q2 - p);
    return { rank: vals.indexOf(w[key]) + 1, of: vals.length };
  }
  const ordinal = n => n + (["th", "st", "nd", "rd"][(n % 100 - 20) % 10] || ["th", "st", "nd", "rd"][n % 100] || "th");
  function showDetail(w) {
    selected = w.winter;
    document.querySelectorAll("#chart-winters .bar").forEach(b => b.classList.toggle("sel", b.dataset.w === selected));
    const r = rankOf(w, "ice_volume");
    const mild = r.of - r.rank + 1;
    const word = r.rank === 1 ? "The harshest" : mild === 1 ? "The mildest"
      : r.rank <= r.of / 2 ? `${ordinal(r.rank)} harshest` : `${ordinal(mild)} mildest`;
    const row = (k, v) => v == null ? "" : `<dt>${k}</dt><dd>${v}</dd>`;
    $("winter-detail").innerHTML = `
      <p class="w">${w.winter}</p>
      <p class="rank">${word} of ${r.of} winters</p>
      <dl>
        ${row("Ice volume", fmt(w.ice_volume) + " km³·days")}
        ${row("Largest ice area", fmt(w.max_extent_km2) + " km²")}
        ${row("Peak date", w.date_of_max ? new Date(w.date_of_max).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : null)}
        ${row("Days with ice", fmt(w.ice_days))}
        ${row("Mean ice thickness at peak", w.peak_thickness_cm == null ? null : fmt(w.peak_thickness_cm) + " cm")}
        ${row("Icebreaker wait (average)", w.wait_hours == null ? null : fmt(w.wait_hours, 1) + " h")}
        ${row("Ships with no wait", w.pct_without_waiting == null ? null : fmt(w.pct_without_waiting, 1) + " %")}
        ${row("Cargo and tanker crossings", w.cargo_tanker_crossings == null ? null : fmt(w.cargo_tanker_crossings / 1e6, 2) + " million")}
      </dl>`;
  }
  function emptyChart(box, text) {
    box.querySelectorAll("svg, .empty").forEach(n => n.remove());
    const p = document.createElement("p"); p.className = "empty"; p.style.cssText = "padding:40px 16px;margin:0";
    p.textContent = text; box.appendChild(p);
  }
  function drawBars() {
    const box = $("chart-winters"); box.querySelectorAll("svg, .empty").forEach(n => n.remove());
    if (!hist.length) { emptyChart(box, histMsg); return; }
    const cfg = BAR[barMetric];
    const data = hist.filter(h => h[barMetric] != null);
    const Wd = chartWidth(box, 760), Hd = 300, m = { l: 56, r: 8, t: 12, b: 46 };
    const svg = el("svg", { viewBox: `0 0 ${Wd} ${Hd}`, role: "img", "aria-label": cfg.label + " for each winter" });
    box.insertBefore(svg, box.firstChild);
    const yMax = niceMax(Math.max(...data.map(d => d[barMetric])));
    const bw = (Wd - m.l - m.r) / data.length;
    const y = v => Hd - m.b - (Hd - m.t - m.b) * v / yMax;
    const g = el("g", { class: "grid" }, svg), ax = el("g", { class: "axis" }, svg);
    ticks(0, yMax).forEach(t => {
      el("line", { x1: m.l, x2: Wd - m.r, y1: y(t), y2: y(t) }, g);
      el("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end" }, ax).textContent = t >= 10000 ? fmt(t / 1000) + "k" : fmt(t, t % 1 ? 1 : 0);
    });
    const sorted = data.map(d => d[barMetric]).sort((a, b) => a - b);
    data.forEach((d, i) => {
      const v = d[barMetric], X = m.l + i * bw + bw * 0.14, Wb = bw * 0.72;
      const grp = el("g", { class: "bar", tabindex: 0, role: "button", "data-w": d.winter,
        "aria-label": `${d.winter}: ${fmt(v, cfg.d)} ${cfg.unit}` }, svg);
      const t = sorted.indexOf(v) / Math.max(1, sorted.length - 1);
      el("rect", { x: X, y: y(v), width: Wb, height: Hd - m.b - y(v), fill: iceColor(t) }, grp);
      const lab = el("text", { x: X + Wb / 2, y: Hd - m.b + 14, "text-anchor": "end",
        transform: `rotate(-50 ${X + Wb / 2} ${Hd - m.b + 14})` }, ax);
      lab.textContent = bw < 26 && i % 2 ? "" : d.winter;   // every other label on narrow screens
      const showTip = () => {
        const [bx, by] = toBox(svg, box, X + Wb / 2, y(v));
        tipAt(box, bx, by, `<b>${d.winter}</b><br>${fmt(v, cfg.d)} ${cfg.unit}`);
      };
      grp.addEventListener("pointerenter", showTip);
      grp.addEventListener("pointerleave", () => tipOff(box));
      grp.addEventListener("focus", () => { showTip(); showDetail(d); });
      grp.addEventListener("blur", () => tipOff(box));
      grp.addEventListener("click", () => showDetail(d));
      grp.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { showDetail(d); e.preventDefault(); } });
    });
    $("winters-note").textContent = (cfg.note ? cfg.note + " " : "") + "2015–16 is left out: its file in the Copernicus archive is incomplete.";
    if (selected) document.querySelectorAll("#chart-winters .bar").forEach(b => b.classList.toggle("sel", b.dataset.w === selected));
  }
  setupToggle(document.querySelector("#winters .toggle"), mtr => { barMetric = mtr; drawBars(); });

  /* ---------- 4. ice vs shipping (scatter) ---------- */
  let scatterMetric = "wait_hours";
  const SC = {
    wait_hours: { label: "Average icebreaker waiting time", unit: "h", d: 1, scale: 1 },
    cargo_tanker_crossings: { label: "Cargo and tanker crossings per year", unit: "million", d: 2, scale: 1e6 },
    hours_ratio: { label: "Winter vs summer hours at sea (cargo and tanker)", unit: "×", d: 2, scale: 1, free: true },
  };
  function pearson(xs, ys) {
    const n = xs.length, mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n;
    let sxy = 0, sxx = 0, syy = 0;
    for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; }
    return { r: sxy / Math.sqrt(sxx * syy), k: sxy / sxx, b: my - (sxy / sxx) * mx };
  }
  function drawScatter() {
    const box = $("chart-scatter"); box.querySelectorAll("svg, .empty").forEach(n => n.remove());
    if (!hist.length) { emptyChart(box, histMsg); $("scatter-note").textContent = ""; return; }
    const cfg = SC[scatterMetric];
    const data = hist.filter(h => h.ice_volume != null && h[scatterMetric] != null)
      .map(h => ({ w: h.winter, x: h.ice_volume, y: h[scatterMetric] / cfg.scale }));
    const Wd = chartWidth(box, 720), Hd = 320, m = { l: 52, r: 18, t: 14, b: 42 };
    const svg = el("svg", { viewBox: `0 0 ${Wd} ${Hd}`, role: "img", "aria-label": `${cfg.label} against ice volume` });
    box.insertBefore(svg, box.firstChild);
    const xMax = niceMax(Math.max(...data.map(d => d.x)) * 1.05);
    const ys = data.map(d => d.y), yLo = Math.min(...ys), yHi = Math.max(...ys), pad = (yHi - yLo) * 0.25 || 1;
    const yMin = cfg.scale === 1 && !cfg.free ? 0 : Math.floor((yLo - pad) * 10) / 10, yMax = cfg.scale === 1 && !cfg.free ? niceMax(yHi * 1.15) : Math.ceil((yHi + pad) * 10) / 10;
    const x = v => m.l + (Wd - m.l - m.r) * v / xMax;
    const y = v => Hd - m.b - (Hd - m.t - m.b) * (v - yMin) / (yMax - yMin);
    const g = el("g", { class: "grid" }, svg), ax = el("g", { class: "axis" }, svg);
    ticks(yMin, yMax).forEach(t => {
      el("line", { x1: m.l, x2: Wd - m.r, y1: y(t), y2: y(t) }, g);
      el("text", { x: m.l - 8, y: y(t) + 4, "text-anchor": "end" }, ax).textContent = fmt(t, Math.abs(t % 1) > 1e-9 ? 1 : 0);
    });
    ticks(0, xMax).forEach(t => el("text", { x: x(t), y: Hd - 20, "text-anchor": "middle" }, ax).textContent = fmt(t));
    el("text", { x: (m.l + Wd - m.r) / 2, y: Hd - 2, "text-anchor": "middle" }, ax).textContent = "Ice volume over the winter (km³·days)";
    let stat = null;
    if (data.length >= 3) {
      stat = pearson(data.map(d => d.x), data.map(d => d.y));
      const x0 = Math.min(...data.map(d => d.x)), x1 = Math.max(...data.map(d => d.x));
      el("line", { x1: x(x0), x2: x(x1), y1: y(stat.k * x0 + stat.b), y2: y(stat.k * x1 + stat.b), stroke: C.muted, "stroke-dasharray": "5 4", "stroke-width": 1.5 }, svg);
    }
    data.forEach(d => {
      const grp = el("g", { class: "dot", tabindex: 0, "aria-label": `${d.w}: ice ${fmt(d.x)} km³·days, ${fmt(d.y, cfg.d)} ${cfg.unit}` }, svg);
      el("circle", { cx: x(d.x), cy: y(d.y), r: 7, fill: C.sea, stroke: "#fff", "stroke-width": 2 }, grp);
      el("text", { x: x(d.x) + 10, y: y(d.y) - 8, class: "axis", style: "font:12px var(--body);fill:#2c4656" }, grp).textContent = d.w;
      const show = () => { const [bx, by] = toBox(svg, box, x(d.x), y(d.y)); tipAt(box, bx, by, `<b>${d.w}</b><br>Ice volume: ${fmt(d.x)} km³·days<br>${cfg.label}: <b>${fmt(d.y, cfg.d)} ${cfg.unit}</b>`); };
      grp.addEventListener("pointerenter", show); grp.addEventListener("focus", show);
      grp.addEventListener("pointerleave", () => tipOff(box)); grp.addEventListener("blur", () => tipOff(box));
    });
    $("scatter-note").textContent = stat
      ? `${data.length} winters. Correlation with ice volume: r = ${fmt(stat.r, 2)}` + (data.length < 6 ? ". Too few winters to be sure." : Math.abs(stat.r) < 0.3 ? ", which is a weak link." : ".")
      : "Not enough winters yet.";
  }
  setupToggle(document.querySelector("#shipping .toggle"), mtr => { scatterMetric = mtr; drawScatter(); });

  function loadHistory() {
    getJSON(HISTORY_URL).then(d => {
      hist = d.winters || [];
      if (hist.some(h => h.hours_ratio != null)) {      // EMODnet data present: offer it in the shipping chart
        const b = document.createElement("button");
        b.type = "button"; b.dataset.m = "hours_ratio"; b.setAttribute("aria-pressed", "false"); b.textContent = "Hours at sea";
        document.querySelector("#shipping .toggle").appendChild(b);
      }
      drawBars(); drawScatter();
      const harsh = hist.filter(h => h.ice_volume != null).sort((a, b) => b.ice_volume - a.ice_volume)[0];
      if (harsh) showDetail(harsh);
    }).catch(() => {
      histMsg = "The winter history could not be loaded. Refresh the page to try again.";
      hist = []; drawBars(); drawScatter(); $("winters-note").textContent = "";
    });
  }

  initMap(); loadLive(); loadStats(); drawBars(); drawScatter(); loadHistory();
  setInterval(loadLive, 5 * 60 * 1000);
  let rt; addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { drawWinter(); drawBars(); drawScatter(); }, 200); });
})();
