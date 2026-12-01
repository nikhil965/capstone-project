# AquaPulse API

JSON endpoints return JSON; `/metrics` uses Prometheus text exposition, PDF export returns `application/pdf`, and Excel export returns the Office Open XML workbook MIME type. No authentication is enabled. The public demo data is fictional and read-only.

| Method and path | Description |
|---|---|
| `GET /` | Responsive AquaPulse dashboard |
| `GET /healthz` | Liveness probe; returns `{"status":"ok"}` |
| `GET /readyz` | Readiness probe and configured sensor count |
| `GET /api/v1/summary` | Station, healthy, attention, and zone totals |
| `GET /api/v1/readings` | All demonstration sensor readings |
| `GET /api/v1/readings?site=East%20Reach` | Readings for an exact known zone; unknown zones return HTTP 400 and allowed zone names |
| `GET /api/v1/alerts` | One alert for each sensor outside the configured ranges |
| `GET /api/v1/analytics?hours=24` | Synthetic time-series curves for pH, turbidity, and temperature across stations |
| `GET /api/v1/analytics?hours=72` | Three-day sample trend |
| `GET /api/v1/analytics?hours=168` | Seven-day sample trend |
| `GET /api/v1/insights` | Explainable threshold-based observations with suggested checks |
| `GET /api/v1/reports/water-quality.pdf` | Download a PDF station summary and insight report |
| `GET /api/v1/reports/water-quality.xlsx` | Download an Excel workbook with station and insight sheets |
| `GET /metrics` | HTTP request counters and sensor/attention gauges |

Water-quality demonstration limits: pH 6.5–8.5 inclusive, turbidity no more than 5 NTU, and temperature no more than 32 °C. These example thresholds are educational and must not be used as regulatory or public-health guidance.

## Location and analytics data

The five sample map markers are fictional points in Dehradun (Uttarakhand), Shimla (Himachal Pradesh), Guwahati (Assam), Bhubaneswar (Odisha), and Bengaluru (Karnataka). Coordinates are illustrative and do not identify actual sensor installations. The dashboard map is a schematic, not an official boundary or navigation map.

The analytics API accepts `hours=24`, `hours=72`, or `hours=168`. Other values return HTTP 400. Each series includes a station ID/name/state and timestamped pH, turbidity, and temperature values. Those chart values are generated from the current demo readings for visualization; they are not historical measurements. Refreshing or requesting another period regenerates the sample curve.

The insights endpoint runs explicit threshold rules and returns the observed value, configured demo threshold, and a suggested verification step. It does not call an LLM or external AI service, and the suggestions are not diagnoses or official guidance.

Example:

```bash
curl -s http://localhost:8080/api/v1/summary
curl -s 'http://localhost:8080/api/v1/readings?site=East%20Reach'
curl -s 'http://localhost:8080/api/v1/analytics?hours=24'
curl -OJ http://localhost:8080/api/v1/reports/water-quality.pdf
curl -OJ http://localhost:8080/api/v1/reports/water-quality.xlsx
curl -s http://localhost:8080/metrics
```

Logs are newline-delimited JSON on stdout and include request method, route template, and status (not query strings or user-supplied values).
