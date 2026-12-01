from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Any

from flask import Flask, Response, jsonify, request, send_from_directory


SENSORS: list[dict[str, Any]] = [
    {"id": "AQ-101", "name": "North Intake", "site": "North Basin", "ph": 7.2, "turbidity": 1.8, "temperature": 18.4},
    {"id": "AQ-102", "name": "Reedbed Outlet", "site": "North Basin", "ph": 7.8, "turbidity": 3.1, "temperature": 19.1},
    {"id": "AQ-201", "name": "East Weir", "site": "East Reach", "ph": 6.2, "turbidity": 8.7, "temperature": 23.8},
    {"id": "AQ-202", "name": "Marsh Gate", "site": "East Reach", "ph": 7.4, "turbidity": 2.4, "temperature": 24.2},
    {"id": "AQ-301", "name": "South Reservoir", "site": "South Reservoir", "ph": 7.1, "turbidity": 1.2, "temperature": 21.6},
]
SITES = sorted({sensor["site"] for sensor in SENSORS})


class JsonLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": record.levelname.lower(),
                "message": record.getMessage(),
                **getattr(record, "fields", {}),
            },
            separators=(",", ":"),
        )


def _logger() -> logging.Logger:
    logger = logging.getLogger("aquapulse")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


def _status(sensor: dict[str, Any]) -> str:
    if not 6.5 <= sensor["ph"] <= 8.5 or sensor["turbidity"] > 5 or sensor["temperature"] > 32:
        return "attention"
    return "healthy"


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, static_folder="static")
    app.config.update(test_config or {})
    logger = _logger()
    metric_lock = threading.Lock()
    counters: dict[tuple[str, str], int] = {}

    @app.after_request
    def record_request(response: Response) -> Response:
        path = request.url_rule.rule if request.url_rule else "unmatched"
        with metric_lock:
            counters[(request.method, path, str(response.status_code))] = (
                counters.get((request.method, path, str(response.status_code)), 0) + 1
            )
        if path != "/metrics":
            logger.info(
                "http_request",
                extra={
                    "fields": {
                        "method": request.method,
                        "path": path,
                        "status": response.status_code,
                    }
                },
            )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; img-src 'self' data:; connect-src 'self'; "
            "base-uri 'self'; frame-ancestors 'none'"
        )
        return response

    @app.get("/")
    def index() -> Response:
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/healthz")
    def health() -> Response:
        return jsonify(status="ok")

    @app.get("/readyz")
    def ready() -> Response:
        if not SENSORS:
            return jsonify(status="not_ready"), 503
        return jsonify(status="ready", sensors=len(SENSORS))

    @app.get("/api/v1/summary")
    def summary() -> Response:
        attention = sum(_status(sensor) == "attention" for sensor in SENSORS)
        return jsonify(
            total=len(SENSORS),
            healthy=len(SENSORS) - attention,
            attention=attention,
            sites=len(SITES),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )

    @app.get("/api/v1/readings")
    def readings() -> Response:
        site = request.args.get("site")
        if site and site not in SITES:
            return jsonify(error="Unknown site", allowed_sites=SITES), 400
        records = [sensor for sensor in SENSORS if not site or sensor["site"] == site]
        return jsonify(
            readings=[{**sensor, "status": _status(sensor)} for sensor in records],
            sites=SITES,
        )

    @app.get("/api/v1/alerts")
    def alerts() -> Response:
        return jsonify(
            alerts=[
                {
                    "sensor_id": sensor["id"],
                    "sensor_name": sensor["name"],
                    "site": sensor["site"],
                    "status": "attention",
                    "message": (
                        f"pH {sensor['ph']:.1f} is outside 6.5–8.5"
                        if not 6.5 <= sensor["ph"] <= 8.5
                        else f"Turbidity {sensor['turbidity']:.1f} NTU exceeds 5.0"
                        if sensor["turbidity"] > 5
                        else f"Temperature {sensor['temperature']:.1f}°C exceeds 32.0"
                    ),
                }
                for sensor in SENSORS
                if _status(sensor) == "attention"
            ]
        )

    @app.get("/metrics")
    def metrics() -> Response:
        with metric_lock:
            snapshot = dict(counters)
        lines = [
            "# HELP aquapulse_http_requests_total Total HTTP requests served.",
            "# TYPE aquapulse_http_requests_total counter",
        ]
        for (method, path, status), count in sorted(snapshot.items()):
            labels = f'method="{method}",path="{path}",status="{status}"'
            lines.append(f"aquapulse_http_requests_total{{{labels}}} {count}")
        lines.extend(
            [
                "# HELP aquapulse_sensors Number of configured sample sensors.",
                "# TYPE aquapulse_sensors gauge",
                f"aquapulse_sensors {len(SENSORS)}",
                "# HELP aquapulse_sensors_attention Sensors outside configured water-quality limits.",
                "# TYPE aquapulse_sensors_attention gauge",
                f'aquapulse_sensors_attention {sum(_status(sensor) == "attention" for sensor in SENSORS)}',
            ]
        )
        return Response("\n".join(lines) + "\n", mimetype="text/plain; version=0.0.4")

    @app.errorhandler(404)
    def not_found(_: Exception) -> tuple[Response, int]:
        return jsonify(error="Not found"), 404

    @app.errorhandler(500)
    def internal_error(error: Exception) -> tuple[Response, int]:
        logger.error("unhandled_error", extra={"fields": {"error": str(error)}})
        return jsonify(error="Internal server error"), 500

    return app


app = create_app()
