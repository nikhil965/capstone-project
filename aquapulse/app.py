from __future__ import annotations

import json
import logging
import math
import threading
from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Any

from flask import Flask, Response, jsonify, request, send_file, send_from_directory
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


SENSORS: list[dict[str, Any]] = [
    {"id": "AQ-101", "name": "North Intake", "site": "North Basin", "city": "Dehradun", "state": "Uttarakhand", "latitude": 30.3165, "longitude": 78.0322, "ph": 7.2, "turbidity": 1.8, "temperature": 18.4},
    {"id": "AQ-102", "name": "Reedbed Outlet", "site": "North Basin", "city": "Shimla", "state": "Himachal Pradesh", "latitude": 31.1048, "longitude": 77.1734, "ph": 7.8, "turbidity": 3.1, "temperature": 19.1},
    {"id": "AQ-201", "name": "East Weir", "site": "East Reach", "city": "Guwahati", "state": "Assam", "latitude": 26.1445, "longitude": 91.7362, "ph": 6.2, "turbidity": 8.7, "temperature": 23.8},
    {"id": "AQ-202", "name": "Marsh Gate", "site": "East Reach", "city": "Bhubaneswar", "state": "Odisha", "latitude": 20.2961, "longitude": 85.8245, "ph": 7.4, "turbidity": 2.4, "temperature": 24.2},
    {"id": "AQ-301", "name": "South Reservoir", "site": "South Reservoir", "city": "Bengaluru", "state": "Karnataka", "latitude": 12.9716, "longitude": 77.5946, "ph": 7.1, "turbidity": 1.2, "temperature": 21.6},
]
SITES = sorted({sensor["site"] for sensor in SENSORS})
ANALYTICS_RANGES = {24, 72, 168}


def _build_analytics(hours: int) -> dict[str, Any]:
    points_count = hours // 6 + 1
    interval_hours = hours / (points_count - 1)
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    series = []
    for sensor_index, sensor in enumerate(SENSORS):
        points = []
        for point_index in range(points_count):
            phase = point_index * 0.72 + sensor_index * 1.13
            timestamp = end - timedelta(hours=hours - point_index * interval_hours)
            points.append(
                {
                    "timestamp": timestamp.isoformat(),
                    "ph": round(sensor["ph"] + math.sin(phase) * 0.28, 2),
                    "turbidity": round(max(0, sensor["turbidity"] + math.sin(phase * 0.8) * 0.7), 2),
                    "temperature": round(sensor["temperature"] + math.sin(phase * 0.55) * 1.4, 2),
                }
            )
        series.append(
            {
                "id": sensor["id"],
                "name": sensor["name"],
                "state": sensor["state"],
                "points": points,
            }
        )
    return {
        "hours": hours,
        "generated_at": end.isoformat(),
        "data_note": "Illustrative history derived from sample readings; not measured sensor history.",
        "series": series,
    }


def _build_insights() -> list[dict[str, str]]:
    insights = []
    for sensor in SENSORS:
        if sensor["ph"] < 6.5 or sensor["ph"] > 8.5:
            insights.append(
                {
                    "sensor_id": sensor["id"],
                    "sensor_name": sensor["name"],
                    "state": sensor["state"],
                    "severity": "high",
                    "title": f"pH outside the demo range at {sensor['name']}",
                    "observation": f"Observed pH is {sensor['ph']:.1f}; the configured demo range is 6.5-8.5.",
                    "recommendation": "Recheck the probe calibration and collect a confirmatory sample.",
                }
            )
        if sensor["turbidity"] > 5:
            insights.append(
                {
                    "sensor_id": sensor["id"],
                    "sensor_name": sensor["name"],
                    "state": sensor["state"],
                    "severity": "high",
                    "title": f"Turbidity above the demo threshold at {sensor['name']}",
                    "observation": f"Observed turbidity is {sensor['turbidity']:.1f} NTU; the demo threshold is 5.0 NTU.",
                    "recommendation": "Verify the reading and inspect the intake for sediment or recent disturbance.",
                }
            )
        if sensor["temperature"] > 32:
            insights.append(
                {
                    "sensor_id": sensor["id"],
                    "sensor_name": sensor["name"],
                    "state": sensor["state"],
                    "severity": "medium",
                    "title": f"Temperature above the demo threshold at {sensor['name']}",
                    "observation": f"Observed temperature is {sensor['temperature']:.1f} C; the demo threshold is 32.0 C.",
                    "recommendation": "Confirm the instrument reading and compare with a time-matched sample.",
                }
            )
    if not insights:
        insights.append(
            {
                "sensor_id": "network",
                "sensor_name": "Monitoring network",
                "state": "India",
                "severity": "low",
                "title": "All sample readings are within configured ranges",
                "observation": "The deterministic demo dataset contains no readings outside its configured limits.",
                "recommendation": "Continue routine monitoring and verify instrument calibration.",
            }
        )
    return insights


def _excel_report() -> BytesIO:
    workbook = Workbook()
    stations = workbook.active
    stations.title = "Station Readings"
    stations.append(["AquaPulse | Sample Station Readings"])
    stations.append(["Generated (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")])
    stations.append(["Demo locations in India; values are fictional and not field measurements."])
    headers = ["Station ID", "Station", "Zone", "City", "State", "Latitude", "Longitude", "pH", "Turbidity (NTU)", "Temperature (C)", "Status"]
    stations.append(headers)
    for sensor in SENSORS:
        stations.append(
            [
                sensor["id"], sensor["name"], sensor["site"], sensor["city"], sensor["state"],
                sensor["latitude"], sensor["longitude"], sensor["ph"], sensor["turbidity"],
                sensor["temperature"], _status(sensor),
            ]
        )

    insights_sheet = workbook.create_sheet("Explainable Insights")
    insights_sheet.append(["AquaPulse | Rule-based Water Insights"])
    insights_sheet.append(["These transparent demo rules are not AI diagnosis or official water-quality guidance."])
    insights_sheet.append(["Station ID", "Station", "State", "Severity", "Finding", "Observation", "Suggested check"])
    for insight in _build_insights():
        insights_sheet.append(
            [
                insight["sensor_id"], insight["sensor_name"], insight["state"],
                insight["severity"], insight["title"], insight["observation"],
                insight["recommendation"],
            ]
        )

    header_fill = PatternFill("solid", fgColor="153B39")
    for sheet, header_row in ((stations, 4), (insights_sheet, 3)):
        sheet.freeze_panes = f"A{header_row + 1}"
        sheet.auto_filter.ref = f"A{header_row}:{sheet.cell(sheet.max_row, sheet.max_column).coordinate}"
        for cell in sheet[header_row]:
            cell.fill = header_fill
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True)
        for column in sheet.columns:
            letter = column[0].column_letter
            sheet.column_dimensions[letter].width = min(
                max(max(len(str(cell.value or "")) for cell in column) + 2, 14), 44
            )
        sheet.sheet_view.showGridLines = False

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def _pdf_report() -> BytesIO:
    output = BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="AquaPulseSubtitle",
            parent=styles["BodyText"],
            textColor=colors.HexColor("#55716e"),
            alignment=TA_LEFT,
            spaceAfter=12,
        )
    )
    story = [
        Paragraph("AquaPulse Water Quality Report", styles["Title"]),
        Paragraph(
            "Illustrative sample telemetry | India monitoring network | "
            f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            styles["AquaPulseSubtitle"],
        ),
    ]
    attention = sum(_status(sensor) == "attention" for sensor in SENSORS)
    summary = Table(
        [
            ["Stations", "Within demo range", "Needs attention", "States represented"],
            [str(len(SENSORS)), str(len(SENSORS) - attention), str(attention), str(len({s["state"] for s in SENSORS}))],
        ],
        colWidths=[170, 170, 170, 170],
    )
    summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#153b39")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#edf6f3")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c6d9d4")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.extend([summary, Spacer(1, 16), Paragraph("Station readings", styles["Heading2"])])
    table_data = [
        ["ID", "Station", "City", "State", "pH", "Turbidity (NTU)", "Temp (C)", "Status"]
    ]
    for sensor in SENSORS:
        table_data.append(
            [
                sensor["id"], sensor["name"], sensor["city"], sensor["state"],
                f"{sensor['ph']:.1f}", f"{sensor['turbidity']:.1f}",
                f"{sensor['temperature']:.1f}", _status(sensor),
            ]
        )
    readings_table = Table(table_data, repeatRows=1, colWidths=[50, 105, 75, 100, 45, 85, 60, 75])
    readings_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#153b39")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f8f6")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#c6d9d4")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.extend([readings_table, Spacer(1, 15), Paragraph("Explainable sample insights", styles["Heading2"])])
    for insight in _build_insights():
        story.append(Paragraph(f"<b>{insight['title']}</b> - {insight['observation']}", styles["BodyText"]))
        story.append(Paragraph(f"Suggested check: {insight['recommendation']}", styles["BodyText"]))
        story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "Important: All locations and readings are illustrative demonstration data. "
            "Thresholds are application examples, not regulatory or public-health advice. "
            "Insights are deterministic rules, not an AI diagnosis.",
            styles["Italic"],
        )
    )
    document.build(story)
    output.seek(0)
    return output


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

    @app.get("/api/v1/analytics")
    def analytics() -> Response:
        try:
            hours = int(request.args.get("hours", "24"))
        except ValueError:
            return jsonify(error="hours must be one of 24, 72, or 168"), 400
        if hours not in ANALYTICS_RANGES:
            return jsonify(error="hours must be one of 24, 72, or 168"), 400
        return jsonify(_build_analytics(hours))

    @app.get("/api/v1/insights")
    def insights() -> Response:
        return jsonify(
            mode="explainable_rules",
            disclaimer="Rule-based demo insights, not AI diagnosis or official guidance.",
            insights=_build_insights(),
        )

    @app.get("/api/v1/reports/water-quality.pdf")
    def pdf_report() -> Response:
        return send_file(
            _pdf_report(),
            mimetype="application/pdf",
            as_attachment=True,
            download_name="aquapulse-water-quality-report.pdf",
        )

    @app.get("/api/v1/reports/water-quality.xlsx")
    def excel_report() -> Response:
        return send_file(
            _excel_report(),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="aquapulse-water-quality-report.xlsx",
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
