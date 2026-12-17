"""End-to-end API tests for Soil NLP, Yield Prediction, Dashboard, History, and Disease Safeguards."""

import io
import fitz  # PyMuPDF
from PIL import Image


def _auth_headers(client, email="tester@example.com"):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Farmer",
            "email": email,
            "password": "StrongPassword123",
            "state": "Telangana",
            "district": "Warangal",
            "preferred_language": "en",
        },
    )
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_soil_text_pdf_manual_and_verification(client):
    headers = _auth_headers(client, "soil@example.com")

    # 1. Text analysis (leaves unmentioned parameters as missing, never guessed)
    res_text = client.post(
        "/api/soil/analyze-json",
        headers=headers,
        json={
            "raw_text": (
                "Soil Health Card\n"
                "Soil Type: Red Loamy\n"
                "Soil pH: 6.3\n"
                "EC: 0.42 dS/m\n"
                "Organic Carbon: 0.41%\n"
                "Available Nitrogen: 215 kg/ha\n"
                "Available Phosphorus: 14 kg/ha\n"
                "Zinc: 0.45 ppm\n"
            )
        },
    )
    assert res_text.status_code == 201
    data = res_text.json()
    assert data["soil_type"] == "Red Loamy"
    params = {p["parameter_name"]: p for p in data["parameters"]}
    assert params["pH"]["normalized_value"] == 6.3
    assert params["pH"]["status"] == "low"
    assert params["Nitrogen"]["normalized_value"] == 215.0
    assert params["Nitrogen"]["status"] == "low"
    assert params["Potassium"]["normalized_value"] is None
    assert params["Potassium"]["status"] == "missing"

    # 2. Farmer verifies and adds Potassium
    verify = client.put(
        f"/api/soil/{data['id']}/verify",
        headers=headers,
        json={
            "soil_type": "Red Loamy",
            "parameters": [
                {"parameter_name": "Potassium", "normalized_value": 180.0, "farmer_verified": True}
            ],
        },
    )
    assert verify.status_code == 200
    v_params = {p["parameter_name"]: p for p in verify.json()["parameters"]}
    assert v_params["Potassium"]["normalized_value"] == 180.0
    assert v_params["Potassium"]["status"] == "optimal"

    # 3. Digital PDF upload using PyMuPDF
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 80), "Soil Type: Black Cotton\npH: 7.1\nNitrogen: 320 kg/ha\nPotassium: 210 kg/ha")
    pdf_bytes = doc.tobytes()
    doc.close()

    res_pdf = client.post(
        "/api/soil/analyze",
        headers=headers,
        files={"file": ("soil_report.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert res_pdf.status_code == 201
    pdf_params = {p["parameter_name"]: p for p in res_pdf.json()["parameters"]}
    assert pdf_params["pH"]["normalized_value"] == 7.1
    assert pdf_params["pH"]["status"] == "optimal"

    # 4. Unrelated PDF / text rejected with "Please upload valid soil report only"
    bad_doc = fitz.open()
    bad_page = bad_doc.new_page()
    bad_page.insert_text((50, 80), "Electricity Invoice #1024\nTotal Due: Rs 1,250\nThank you")
    bad_pdf_bytes = bad_doc.tobytes()
    bad_doc.close()

    res_bad_pdf = client.post(
        "/api/soil/analyze",
        headers=headers,
        files={"file": ("invoice.pdf", io.BytesIO(bad_pdf_bytes), "application/pdf")},
    )
    assert res_bad_pdf.status_code == 400
    assert res_bad_pdf.json()["detail"] == "Please upload valid soil report only"

    res_bad_text = client.post(
        "/api/soil/analyze-json",
        headers=headers,
        json={"raw_text": "Hello world this is a shopping receipt for apples and milk."},
    )
    assert res_bad_text.status_code == 400
    assert res_bad_text.json()["detail"] == "Please upload valid soil report only"


def test_yield_prediction_actual_dashboard_and_csv_export(client):
    headers = _auth_headers(client, "yield@example.com")

    farm_res = client.post(
        "/api/farms",
        headers=headers,
        json={
            "name": "North Paddy Field",
            "state": "Andhra Pradesh",
            "district": "Guntur",
            "area_hectares": 2.0,
            "soil_type": "Alluvial",
            "primary_crop": "Rice",
            "season": "Kharif",
        },
    )
    farm_id = farm_res.json()["id"]

    # Invalid negative area rejected
    bad = client.post(
        "/api/yield/predict",
        headers=headers,
        json={
            "farm_id": farm_id,
            "crop_name": "Rice",
            "state": "Andhra Pradesh",
            "season": "Kharif",
            "area_hectares": -1.0,
            "rainfall_mm": 900.0,
        },
    )
    assert bad.status_code == 422

    # Valid prediction
    pred = client.post(
        "/api/yield/predict",
        headers=headers,
        json={
            "farm_id": farm_id,
            "crop_name": "Rice",
            "state": "Andhra Pradesh",
            "season": "Kharif",
            "area_hectares": 2.0,
            "rainfall_mm": 950.0,
        },
    )
    assert pred.status_code == 201
    p_data = pred.json()
    assert p_data["predicted_yield_t_ha"] > 0
    assert abs(p_data["predicted_production_tonnes"] - p_data["predicted_yield_t_ha"] * 2.0) < 0.02

    # Actual harvest recording
    act = client.post(
        "/api/yield/actual",
        headers=headers,
        json={
            "farm_id": farm_id,
            "crop_name": "Rice",
            "season": "Kharif",
            "crop_year": 2025,
            "area_hectares": 2.0,
            "actual_production_tonnes": 6.4,
        },
    )
    assert act.status_code == 201
    assert act.json()["actual_yield_t_ha"] == 3.2

    # Dashboard aggregates match DB
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_farms"] == 1
    assert dash.json()["kpis"]["total_analyses"] == 1

    # History + CSV export
    hist = client.get("/api/history", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 2

    csv_resp = client.get("/api/reports/export", headers=headers)
    assert csv_resp.status_code == 200
    assert "Rice" in csv_resp.text


def test_disease_validation_and_missing_model_handling(client):
    headers = _auth_headers(client, "disease@example.com")

    # Invalid file extension rejected
    bad = client.post(
        "/api/disease/predict",
        headers=headers,
        files={"file": ("notes.txt", io.BytesIO(b"not an image"), "text/plain")},
    )
    assert bad.status_code == 400

    # Non-leaf / unrelated image -> rejected with HTTP 400 "Please upload a Valid image only"
    img = Image.new("RGB", (200, 200), (240, 240, 245))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    resp = client.post(
        "/api/disease/predict",
        headers=headers,
        files={"file": ("unrelated_doc.png", buf, "image/png")},
    )
    assert resp.status_code in (400, 503)
    if resp.status_code == 400:
        assert resp.json()["detail"] == "Please upload a Valid image only"

    # Real PlantVillage leaf image inference + Grad-CAM test (if dataset exists locally)
    from pathlib import Path

    sample_dir = Path(__file__).resolve().parents[2] / "datasets" / "plant_village" / "raw" / "color" / "Corn_(maize)___Common_rust_"
    if sample_dir.exists():
        sample_img = sorted(sample_dir.glob("*.JPG"))[0]
        with open(sample_img, "rb") as f:
            real_resp = client.post(
                "/api/disease/predict",
                headers=headers,
                files={"file": (sample_img.name, f, "image/jpeg")},
            )
        assert real_resp.status_code == 201
        r_data = real_resp.json()
        assert r_data["image_quality_score"] >= 0.5
        assert r_data["gradcam_url"] is not None
        assert "Corn" in (r_data["identified_crop"] or "")


def test_recommendations_rule_engine(client):
    headers = _auth_headers(client, "rec@example.com")

    # Add a soil report with low Nitrogen so rule engine generates a transparent alert
    soil_res = client.post(
        "/api/soil/analyze-json",
        headers=headers,
        json={"raw_text": "pH: 6.8\nNitrogen: 150 kg/ha\nPotassium: 200 kg/ha"},
    )
    assert soil_res.status_code == 201

    recs = client.get("/api/recommendations?refresh=true", headers=headers)
    assert recs.status_code == 200
    items = recs.json()
    assert any("Nitrogen" in r["title"] for r in items)
    assert all(r["trigger_explanation"] for r in items)

    rec_id = items[0]["id"]
    dis = client.post(f"/api/recommendations/{rec_id}/dismiss", headers=headers)
    assert dis.status_code == 200


def test_demo_auth_and_interactive_endpoints(client):
    demo = client.post("/api/auth/demo")
    assert demo.status_code == 200
    token = demo.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Demo dashboard has sample data
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["total_farms"] >= 2

    # Yield rainfall scenario simulation
    sim = client.post(
        "/api/yield/simulate",
        headers=headers,
        json={
            "crop_name": "Rice",
            "state": "Andhra Pradesh",
            "season": "Kharif",
            "area_hectares": 2.0,
            "rainfall_mm": 950.0,
        },
    )
    assert sim.status_code == 200
    assert len(sim.json()["scenarios"]) == 5

    # Disease sample listing
    samples = client.get("/api/disease/samples")
    assert samples.status_code == 200

