# AquaPulse API

All responses are JSON except `/metrics`, which uses the Prometheus text exposition format. No authentication is enabled: sample data is read-only and the service is intended for a local demo or a protected, private network.

| Method and path | Description |
|---|---|
| `GET /` | Responsive AquaPulse dashboard |
| `GET /healthz` | Liveness probe; returns `{"status":"ok"}` |
| `GET /readyz` | Readiness probe and configured sensor count |
| `GET /api/v1/summary` | Station, healthy, attention, and zone totals |
| `GET /api/v1/readings` | All demonstration sensor readings |
| `GET /api/v1/readings?site=East%20Reach` | Readings for an exact known zone; unknown zones return HTTP 400 and allowed zone names |
| `GET /api/v1/alerts` | One alert for each sensor outside the configured ranges |
| `GET /metrics` | HTTP request counters and sensor/attention gauges |

Water-quality demonstration limits: pH 6.5–8.5 inclusive, turbidity no more than 5 NTU, and temperature no more than 32 °C. These example thresholds are educational and must not be used as regulatory or public-health guidance.

Example:

```bash
curl -s http://localhost:8080/api/v1/summary
curl -s 'http://localhost:8080/api/v1/readings?site=East%20Reach'
curl -s http://localhost:8080/metrics
```

Logs are newline-delimited JSON on stdout and include request method, route template, and status (not query strings or user-supplied values).
