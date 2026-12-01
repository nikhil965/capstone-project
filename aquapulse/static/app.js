const $ = (id) => document.getElementById(id);
let allReadings = [];
let analyticsData = null;
let selectedMetric = "ph";
let refreshTimer;

const metricConfig = {
  ph: { label: "pH level", unit: "pH", min: 5.5, max: 9.5 },
  turbidity: { label: "Turbidity", unit: "NTU", min: 0 },
  temperature: { label: "Temperature", unit: "°C" },
};
const chartColors = ["#65dcc1", "#83a9ef", "#f3ba69", "#c89af1", "#ef8c8c"];
const indiaOutline = [
  [23.5, 68.1], [22.0, 69.5], [20.7, 70.0], [20.8, 72.6], [18.9, 73.5],
  [16.0, 73.9], [15.0, 75.0], [11.0, 74.4], [8.0, 76.0], [8.4, 77.5],
  [9.2, 78.9], [10.5, 79.9], [13.2, 80.4], [16.0, 82.4], [18.0, 83.3],
  [19.5, 84.9], [21.5, 86.8], [21.6, 88.0], [22.0, 89.0], [22.0, 91.0],
  [23.0, 92.1], [25.0, 94.2], [27.0, 95.1], [27.8, 93.0], [26.8, 91.8],
  [26.0, 89.7], [26.6, 88.0], [28.0, 87.5], [28.5, 86.0], [28.4, 85.0],
  [30.5, 83.5], [30.8, 81.5], [30.9, 80.4], [32.4, 79.0], [34.2, 78.2],
  [35.5, 76.0], [34.8, 75.5], [33.5, 74.0], [32.0, 73.0], [30.0, 70.0],
  [28.0, 70.5], [26.0, 70.1], [24.5, 68.5],
];

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

async function getJson(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}

function readingCell(value, isAlert) {
  return `<span class="reading${isAlert ? " alert" : ""}">${value}</span>`;
}

function renderReadings(readings) {
  $("station-pill").textContent = readings.length;
  $("table-count").textContent = `Showing ${readings.length} monitoring station${readings.length === 1 ? "" : "s"}`;
  $("station-rows").innerHTML = readings.length
    ? readings.map((sensor) => {
      const phAlert = sensor.ph < 6.5 || sensor.ph > 8.5;
      const turbidityAlert = sensor.turbidity > 5;
      const temperatureAlert = sensor.temperature > 32;
      return `<tr id="station-${escapeHtml(sensor.id)}">
        <td><div class="station"><span class="station-icon" aria-hidden="true">⌖</span><div><div class="station-name">${escapeHtml(sensor.name)}</div><div class="station-id">${escapeHtml(sensor.id)}</div></div></div></td>
        <td class="site-name">${escapeHtml(sensor.city)}, ${escapeHtml(sensor.state)}</td>
        <td class="site-name">${escapeHtml(sensor.site)}</td>
        <td>${readingCell(sensor.ph.toFixed(1), phAlert)}</td>
        <td>${readingCell(sensor.turbidity.toFixed(1), turbidityAlert)}</td>
        <td>${readingCell(sensor.temperature.toFixed(1), temperatureAlert)}</td>
        <td><span class="status-badge ${sensor.status}"><i class="badge-dot"></i>${sensor.status === "healthy" ? "Within range" : "Attention"}</span></td>
      </tr>`;
    }).join("")
    : '<tr><td class="loading" colspan="7">No stations in this zone.</td></tr>';
}

function mapPosition(sensor) {
  return {
    x: 20 + ((sensor.longitude - 68) / 30) * 420,
    y: 18 + ((36 - sensor.latitude) / 29) * 410,
  };
}

function renderMap(readings) {
  const project = ([latitude, longitude]) => {
    const position = mapPosition({ latitude, longitude });
    return `${position.x.toFixed(1)},${position.y.toFixed(1)}`;
  };
  const outline = indiaOutline.map(project).join(" ");
  const gridLines = [100, 180, 260, 340, 420].map(
    (y) => `<path class="map-grid" d="M12 ${y}H458"/>`,
  ).join("");
  const markers = readings.map((sensor) => {
    const { x, y } = mapPosition(sensor);
    const isAttention = sensor.status === "attention";
    const labelOffset = sensor.id === "AQ-102" ? -12 : 14;
    return `<g class="map-marker ${isAttention ? "attention" : ""}" data-station="${escapeHtml(sensor.id)}" tabindex="0" role="button" aria-label="${escapeHtml(sensor.name)}, ${escapeHtml(sensor.city)}, ${escapeHtml(sensor.state)}">
      <title>${escapeHtml(sensor.name)} · ${escapeHtml(sensor.city)}, ${escapeHtml(sensor.state)} · pH ${sensor.ph.toFixed(1)}</title>
      <circle class="marker-halo" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="13"></circle>
      <circle class="marker-core" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5"></circle>
      <text x="${(x + 9).toFixed(1)}" y="${(y + labelOffset).toFixed(1)}">${escapeHtml(sensor.city)}</text>
    </g>`;
  }).join("");
  $("india-map").innerHTML = `<svg viewBox="0 0 470 455">
    ${gridLines}
    <polygon class="india-outline" points="${outline}"></polygon>
    <path class="map-coast" d="M18 204 C43 216 55 232 76 243 M112 350 C126 379 133 410 151 438 M365 211 C382 195 398 174 415 153"></path>
    ${markers}
  </svg>`;
  $("map-station-list").innerHTML = readings.map((sensor) => `<button class="map-station" type="button" data-station="${escapeHtml(sensor.id)}">
    <i class="map-station-dot ${sensor.status === "attention" ? "attention" : ""}"></i>
    <span><strong>${escapeHtml(sensor.name)}</strong><small>${escapeHtml(sensor.city)}, ${escapeHtml(sensor.state)}</small></span>
    <span class="station-short">${escapeHtml(sensor.id)}</span>
  </button>`).join("");
}

function renderAnalytics() {
  if (!analyticsData) return;
  const config = metricConfig[selectedMetric];
  const values = analyticsData.series.flatMap((series) => series.points.map((point) => point[selectedMetric]));
  let min = config.min ?? Math.floor(Math.min(...values) - 1);
  let max = config.max ?? Math.ceil(Math.max(...values) + 1);
  if (selectedMetric === "turbidity") max = Math.max(10, Math.ceil(max));
  if (max <= min) max = min + 1;

  const width = 900;
  const height = 260;
  const left = 54;
  const right = 18;
  const top = 16;
  const bottom = 34;
  const chartWidth = width - left - right;
  const chartHeight = height - top - bottom;
  const yPosition = (value) => top + ((max - value) / (max - min)) * chartHeight;
  const grid = Array.from({ length: 5 }, (_, index) => {
    const value = max - ((max - min) * index) / 4;
    const y = yPosition(value);
    return `<g><path class="chart-gridline" d="M${left} ${y}H${width - right}"></path><text class="chart-axis" x="${left - 8}" y="${y + 3}" text-anchor="end">${value.toFixed(selectedMetric === "ph" ? 1 : 0)}</text></g>`;
  }).join("");
  const paths = analyticsData.series.map((series, seriesIndex) => {
    const color = chartColors[seriesIndex % chartColors.length];
    const coordinates = series.points.map((point, index) => {
      const x = left + (index / Math.max(series.points.length - 1, 1)) * chartWidth;
      return { x, y: yPosition(point[selectedMetric]), point };
    });
    const path = coordinates.map(({ x, y }, index) => `${index ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
    const dots = coordinates.filter((_, index) => index % 2 === 0 || index === coordinates.length - 1)
      .map(({ x, y, point }) => `<circle class="chart-point" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.3" fill="${color}"><title>${escapeHtml(series.name)}, ${escapeHtml(series.state)} · ${new Date(point.timestamp).toLocaleString()}: ${point[selectedMetric]} ${config.unit}</title></circle>`)
      .join("");
    return `<path class="chart-series" d="${path}" stroke="${color}"></path>${dots}`;
  }).join("");
  const firstTime = new Date(analyticsData.series[0].points[0].timestamp);
  const lastTime = new Date(analyticsData.series[0].points.at(-1).timestamp);
  const timeLabels = `<text class="chart-axis" x="${left}" y="${height - 8}">${firstTime.toLocaleDateString([], { month: "short", day: "numeric" })}</text>
    <text class="chart-axis" x="${width - right}" y="${height - 8}" text-anchor="end">${lastTime.toLocaleDateString([], { month: "short", day: "numeric" })}</text>`;
  $("analytics-chart").innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${config.label} sample trend across ${analyticsData.series.length} stations, last ${analyticsData.hours} hours">${grid}${paths}${timeLabels}</svg>`;
  $("analytics-legend").innerHTML = analyticsData.series.map((series, index) => `<span><i style="background:${chartColors[index % chartColors.length]}"></i>${escapeHtml(series.name)} · ${escapeHtml(series.state)}</span>`).join("");
}

function renderInsights(insights) {
  $("insight-list").innerHTML = insights.length
    ? insights.map((insight) => `<article class="insight-card ${escapeHtml(insight.severity)}">
        <span class="insight-symbol" aria-hidden="true">${insight.severity === "high" ? "!" : "i"}</span>
        <div class="insight-content"><span class="insight-meta">${escapeHtml(insight.severity)} PRIORITY · ${escapeHtml(insight.state)}</span>
          <strong>${escapeHtml(insight.title)}</strong><p>${escapeHtml(insight.observation)}</p>
          <small>Suggested check: ${escapeHtml(insight.recommendation)}</small></div>
      </article>`).join("")
    : '<div class="alert-empty">No explainable insights are currently available.</div>';
}

function renderAlerts(alerts) {
  $("alert-pill").textContent = alerts.length;
  $("nav-alert-count").textContent = alerts.length;
  $("alert-list").innerHTML = alerts.length
    ? alerts.map((alert) => `<article class="alert-card">
        <span class="alert-icon" aria-hidden="true">!</span>
        <div><strong>${escapeHtml(alert.sensor_name)} · ${escapeHtml(alert.sensor_id)}</strong><p>${escapeHtml(alert.message)}</p><span class="alert-meta">${escapeHtml(alert.site)} &nbsp;·&nbsp; CHECK RECOMMENDED</span></div>
      </article>`).join("")
    : '<div class="alert-empty">All monitored readings are within their configured ranges. Nice and clear.</div>';
}

async function refresh() {
  $("refresh").disabled = true;
  try {
    const hours = $("analytics-range").value;
    const [summary, readingData, alertData, insightData, trendData] = await Promise.all([
      getJson("/api/v1/summary"),
      getJson("/api/v1/readings"),
      getJson("/api/v1/alerts"),
      getJson("/api/v1/insights"),
      getJson(`/api/v1/analytics?hours=${hours}`),
    ]);
    allReadings = readingData.readings;
    analyticsData = trendData;
    $("total-count").textContent = summary.total;
    $("healthy-count").textContent = summary.healthy;
    $("attention-count").textContent = summary.attention;
    $("site-count").textContent = summary.sites;
    $("healthy-count-side").textContent = summary.healthy;
    $("site-count-side").textContent = summary.sites;
    $("healthy-percent").textContent = `${Math.round(summary.healthy / summary.total * 100)}% of stations`;
    $("attention-copy").textContent = summary.attention ? "Review flagged readings" : "All clear";
    $("network-bar").style.width = `${Math.round(summary.healthy / summary.total * 100)}%`;
    $("last-updated").textContent = `Updated ${new Date(summary.updated_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
    const select = $("site-filter");
    const selected = select.value;
    if (select.options.length === 1) {
      readingData.sites.forEach((site) => select.add(new Option(site, site)));
    }
    renderReadings(selected ? allReadings.filter((sensor) => sensor.site === selected) : allReadings);
    renderMap(allReadings);
    renderAnalytics();
    renderInsights(insightData.insights);
    renderAlerts(alertData.alerts);
  } catch (error) {
    $("last-updated").textContent = "Connection issue";
    $("station-rows").innerHTML = '<tr><td class="loading" colspan="7">Unable to load telemetry. Check the service and try again.</td></tr>';
    $("toast").textContent = error.message;
    $("toast").classList.add("show");
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(() => $("toast").classList.remove("show"), 3500);
  } finally {
    $("refresh").disabled = false;
  }
}

function focusStation(id) {
  const sensor = allReadings.find((reading) => reading.id === id);
  if (!sensor) return;
  const siteFilter = $("site-filter");
  if (siteFilter.value && siteFilter.value !== sensor.site) {
    siteFilter.value = "";
    renderReadings(allReadings);
  }
  const row = $(`station-${id}`);
  if (!row) return;
  document.querySelectorAll(".map-marker.selected").forEach((marker) => marker.classList.remove("selected"));
  document.querySelectorAll(".map-station.selected").forEach((station) => station.classList.remove("selected"));
  document.querySelectorAll(`[data-station="${id}"]`).forEach((element) => element.classList.add("selected"));
  row.scrollIntoView({ behavior: "smooth", block: "center" });
  row.classList.add("station-highlight");
  setTimeout(() => row.classList.remove("station-highlight"), 1800);
}

$("refresh").addEventListener("click", refresh);
$("site-filter").addEventListener("change", (event) => {
  const selected = event.target.value;
  renderReadings(selected ? allReadings.filter((sensor) => sensor.site === selected) : allReadings);
});
$("analytics-range").addEventListener("change", refresh);
document.querySelectorAll(".chart-tab").forEach((tab) => tab.addEventListener("click", () => {
  selectedMetric = tab.dataset.metric;
  document.querySelectorAll(".chart-tab").forEach((item) => {
    const active = item === tab;
    item.classList.toggle("active", active);
    item.setAttribute("aria-selected", String(active));
  });
  renderAnalytics();
}));
document.addEventListener("click", (event) => {
  const marker = event.target.closest("[data-station]");
  if (marker) focusStation(marker.dataset.station);
});
document.addEventListener("keydown", (event) => {
  const marker = event.target.closest(".map-marker[data-station]");
  if (marker && (event.key === "Enter" || event.key === " ")) {
    event.preventDefault();
    focusStation(marker.dataset.station);
  }
});
refresh();
setInterval(refresh, 30000);
