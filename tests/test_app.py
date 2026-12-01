from aquapulse.app import SENSORS, create_app


def client():
    return create_app({"TESTING": True}).test_client()


def test_health_and_readiness():
    response = client().get("/healthz")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}
    assert client().get("/readyz").json == {"sensors": len(SENSORS), "status": "ready"}


def test_dashboard_and_static_assets_are_served():
    test_client = client()
    page = test_client.get("/")
    assert page.status_code == 200
    assert b"AquaPulse" in page.data
    assert test_client.get("/static/styles.css").status_code == 200
    assert test_client.get("/static/app.js").status_code == 200


def test_summary_matches_sensor_statuses():
    response = client().get("/api/v1/summary")
    assert response.status_code == 200
    assert response.json["total"] == len(SENSORS)
    assert response.json["healthy"] + response.json["attention"] == len(SENSORS)
    assert response.json["attention"] == 1


def test_readings_can_be_filtered_and_invalid_sites_are_rejected():
    response = client().get("/api/v1/readings?site=East%20Reach")
    assert response.status_code == 200
    assert len(response.json["readings"]) == 2
    assert {row["site"] for row in response.json["readings"]} == {"East Reach"}

    invalid = client().get("/api/v1/readings?site=Nowhere")
    assert invalid.status_code == 400
    assert invalid.json["error"] == "Unknown site"


def test_alerts_identify_out_of_range_sensor():
    response = client().get("/api/v1/alerts")
    assert response.status_code == 200
    assert len(response.json["alerts"]) == 1
    assert response.json["alerts"][0]["sensor_id"] == "AQ-201"
    assert "pH" in response.json["alerts"][0]["message"]


def test_metrics_are_prometheus_compatible_and_headers_are_set():
    test_client = client()
    test_client.get("/healthz")
    response = test_client.get("/metrics")
    assert response.status_code == 200
    assert "aquapulse_http_requests_total" in response.text
    assert "aquapulse_sensors 5" in response.text
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "script-src 'self';" in response.headers["Content-Security-Policy"]


def test_unknown_routes_return_json():
    response = client().get("/missing")
    assert response.status_code == 404
    assert response.json == {"error": "Not found"}
