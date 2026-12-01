const $ = (id) => document.getElementById(id);
let allReadings = [];
let refreshTimer;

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
      return `<tr>
        <td><div class="station"><span class="station-icon" aria-hidden="true">⌖</span><div><div class="station-name">${sensor.name}</div><div class="station-id">${sensor.id}</div></div></div></td>
        <td class="site-name">${sensor.site}</td>
        <td>${readingCell(sensor.ph.toFixed(1), phAlert)}</td>
        <td>${readingCell(sensor.turbidity.toFixed(1), turbidityAlert)}</td>
        <td>${readingCell(sensor.temperature.toFixed(1), temperatureAlert)}</td>
        <td><span class="status-badge ${sensor.status}"><i class="badge-dot"></i>${sensor.status === "healthy" ? "Within range" : "Attention"}</span></td>
      </tr>`;
    }).join("")
    : '<tr><td class="loading" colspan="6">No stations in this zone.</td></tr>';
}

function renderAlerts(alerts) {
  $("alert-pill").textContent = alerts.length;
  $("nav-alert-count").textContent = alerts.length;
  $("alert-list").innerHTML = alerts.length
    ? alerts.map((alert) => `<article class="alert-card">
        <span class="alert-icon" aria-hidden="true">!</span>
        <div><strong>${alert.sensor_name} · ${alert.sensor_id}</strong><p>${alert.message}</p><span class="alert-meta">${alert.site} &nbsp;·&nbsp; CHECK RECOMMENDED</span></div>
      </article>`).join("")
    : '<div class="alert-empty">All monitored readings are within their configured ranges. Nice and clear.</div>';
}

async function refresh() {
  $("refresh").disabled = true;
  try {
    const [summary, readingData, alertData] = await Promise.all([
      getJson("/api/v1/summary"),
      getJson("/api/v1/readings"),
      getJson("/api/v1/alerts"),
    ]);
    allReadings = readingData.readings;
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
    renderAlerts(alertData.alerts);
  } catch (error) {
    $("last-updated").textContent = "Connection issue";
    $("station-rows").innerHTML = '<tr><td class="loading" colspan="6">Unable to load telemetry. Check the service and try again.</td></tr>';
    $("toast").textContent = error.message;
    $("toast").classList.add("show");
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(() => $("toast").classList.remove("show"), 3500);
  } finally {
    $("refresh").disabled = false;
  }
}

$("refresh").addEventListener("click", refresh);
$("site-filter").addEventListener("change", (event) => {
  const selected = event.target.value;
  renderReadings(selected ? allReadings.filter((sensor) => sensor.site === selected) : allReadings);
});
refresh();
setInterval(refresh, 30000);
