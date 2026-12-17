"""Transparent, evidence-based rule engine for Smart Farming Recommendations."""

import json
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.models.disease import DiseasePrediction
from app.models.farm import Farm
from app.models.recommendation import Recommendation
from app.models.soil import SoilReport
from app.models.yield_model import HistoricalYield, YieldPrediction


def generate_farmer_recommendations(
    db: Session,
    user_id: int,
    weather_data: Optional[Dict[str, Any]] = None,
    farm_id: Optional[int] = None,
) -> List[Recommendation]:
    """Evaluate recent farmer records + weather and persist transparent recommendations."""
    candidates: List[Dict[str, Any]] = []

    # 1. Disease prediction alerts
    disease_q = db.query(DiseasePrediction).filter(DiseasePrediction.user_id == user_id)
    if farm_id is not None:
        disease_q = disease_q.filter(DiseasePrediction.farm_id == farm_id)
    latest_disease = disease_q.order_by(DiseasePrediction.created_at.desc()).first()

    if latest_disease:
        if latest_disease.health_status == "potentially_diseased":
            conf_pct = round((latest_disease.confidence_score or 0.0) * 100, 1)
            candidates.append(
                {
                    "farm_id": latest_disease.farm_id,
                    "category": "disease",
                    "severity": "warning",
                    "title": f"Potential {latest_disease.predicted_disease} detected on {latest_disease.identified_crop}",
                    "message": (
                        "Inspect nearby plants in the affected plot and avoid overhead watering while foliage is damp. "
                        "Consult your local agricultural extension officer or Krishi Vigyan Kendra (KVK) before applying treatments."
                    ),
                    "trigger_explanation": (
                        f"Triggered by leaf scan #{latest_disease.id} ({latest_disease.identified_crop} – "
                        f"{latest_disease.predicted_disease}, confidence {conf_pct}%)."
                    ),
                    "source_refs": {"disease_prediction_id": latest_disease.id},
                }
            )
        elif latest_disease.is_inconclusive:
            candidates.append(
                {
                    "farm_id": latest_disease.farm_id,
                    "category": "disease",
                    "severity": "info",
                    "title": "Follow-up leaf scan recommended",
                    "message": (
                        "Your latest leaf scan was inconclusive. Capture a sharp close-up photo in bright natural daylight "
                        "or have a local agronomist inspect the plant."
                    ),
                    "trigger_explanation": (
                        f"Triggered by inconclusive leaf scan #{latest_disease.id}: "
                        f"{latest_disease.inconclusive_reason or 'Insufficient confidence'}."
                    ),
                    "source_refs": {"disease_prediction_id": latest_disease.id},
                }
            )

    # 2. Soil report nutrient deficiency alerts
    soil_q = db.query(SoilReport).filter(SoilReport.user_id == user_id)
    if farm_id is not None:
        soil_q = soil_q.filter(SoilReport.farm_id == farm_id)
    latest_soil = soil_q.order_by(SoilReport.created_at.desc()).first()

    if latest_soil:
        low_params = [p for p in latest_soil.parameters if p.status == "low"]
        high_params = [p for p in latest_soil.parameters if p.status == "high"]

        if low_params:
            names = ", ".join(p.parameter_name for p in low_params)
            candidates.append(
                {
                    "farm_id": latest_soil.farm_id,
                    "category": "soil",
                    "severity": "action",
                    "title": f"Soil nutrient deficiency alert: {names}",
                    "message": (
                        f"Low levels were observed for {names}. Incorporate organic compost/manure and plan targeted "
                        "nutrient amendments with your district soil testing lab or KVK."
                    ),
                    "trigger_explanation": (
                        f"Triggered by soil report #{latest_soil.id} where {names} fell below ICAR reference minimums."
                    ),
                    "source_refs": {"soil_report_id": latest_soil.id},
                }
            )

        if any(p.parameter_name == "Electrical Conductivity" and p.status == "high" for p in latest_soil.parameters):
            candidates.append(
                {
                    "farm_id": latest_soil.farm_id,
                    "category": "soil",
                    "severity": "warning",
                    "title": "Elevated soil salinity (EC) detected",
                    "message": (
                        "Ensure proper field drainage, flush salts with clean irrigation water if feasible, and select salt-tolerant varieties."
                    ),
                    "trigger_explanation": (
                        f"Triggered by Electrical Conductivity exceeding 1.0 dS/m in soil report #{latest_soil.id}."
                    ),
                    "source_refs": {"soil_report_id": latest_soil.id},
                }
            )

        if latest_soil.needs_manual_review:
            candidates.append(
                {
                    "farm_id": latest_soil.farm_id,
                    "category": "soil",
                    "severity": "info",
                    "title": "Verify OCR-extracted soil values",
                    "message": (
                        "Some scanned soil report values were flagged as uncertain during OCR. Please confirm them against your printed Soil Health Card."
                    ),
                    "trigger_explanation": f"Triggered by OCR confidence check on soil report #{latest_soil.id}.",
                    "source_refs": {"soil_report_id": latest_soil.id},
                }
            )

    # 3. Yield comparison against actual historical yields
    yield_q = db.query(YieldPrediction).filter(YieldPrediction.user_id == user_id)
    hist_q = db.query(HistoricalYield).filter(HistoricalYield.user_id == user_id)
    if farm_id is not None:
        yield_q = yield_q.filter(YieldPrediction.farm_id == farm_id)
        hist_q = hist_q.filter(HistoricalYield.farm_id == farm_id)
    latest_pred = yield_q.order_by(YieldPrediction.created_at.desc()).first()
    hist_records = hist_q.all()

    if latest_pred and hist_records:
        same_crop_hist = [h.actual_yield_t_ha for h in hist_records if h.crop_name.lower() == latest_pred.crop_name.lower()]
        if same_crop_hist:
            avg_actual = sum(same_crop_hist) / len(same_crop_hist)
            if latest_pred.predicted_yield_t_ha < avg_actual * 0.88:
                candidates.append(
                    {
                        "farm_id": latest_pred.farm_id,
                        "category": "yield",
                        "severity": "warning",
                        "title": f"Projected {latest_pred.crop_name} yield below your past average",
                        "message": (
                            f"Your latest estimate ({latest_pred.predicted_yield_t_ha:.2f} t/ha) is lower than your recorded "
                            f"historical average ({avg_actual:.2f} t/ha). Review rainfall deficit, sowing window, and soil fertility."
                        ),
                        "trigger_explanation": (
                            f"Triggered by comparing yield prediction #{latest_pred.id} ({latest_pred.predicted_yield_t_ha:.2f} t/ha) "
                            f"with {len(same_crop_hist)} recorded {latest_pred.crop_name} harvest(s)."
                        ),
                        "source_refs": {"yield_prediction_id": latest_pred.id},
                    }
                )

    # 4. Live Weather advisories (only when live data was fetched)
    if weather_data and weather_data.get("available"):
        current = weather_data.get("current", {})
        humidity = current.get("humidity_pct")
        temp = current.get("temperature_c")
        rain_24h = current.get("rain_forecast_24h_mm")

        if rain_24h is not None and rain_24h >= 15.0:
            candidates.append(
                {
                    "farm_id": farm_id,
                    "category": "weather",
                    "severity": "warning",
                    "title": f"Significant rainfall forecast ({rain_24h:.1f} mm in 24h)",
                    "message": (
                        "Delay fertilizer top-dressing or foliar spraying until after heavy rain, clear field drainage channels, "
                        "and protect harvested produce from moisture."
                    ),
                    "trigger_explanation": (
                        f"Triggered by Open-Meteo 24h precipitation forecast of {rain_24h:.1f} mm for "
                        f"{weather_data.get('location_name', 'your location')}."
                    ),
                    "source_refs": {"weather_location": weather_data.get("location_name")},
                }
            )

        if humidity is not None and humidity >= 80.0 and temp is not None and 18.0 <= temp <= 32.0:
            candidates.append(
                {
                    "farm_id": farm_id,
                    "category": "weather",
                    "severity": "info",
                    "title": "Humid conditions favorable for fungal leaf diseases",
                    "message": (
                        f"High humidity ({humidity}%) and mild temperatures ({temp}°C) favor blight and mildew development. "
                        "Scout crop canopies early and ensure good drainage."
                    ),
                    "trigger_explanation": (
                        f"Triggered by live Open-Meteo readings: humidity {humidity}% and temperature {temp}°C."
                    ),
                    "source_refs": {"weather_location": weather_data.get("location_name")},
                }
            )

    # 5. Onboarding nudge if farmer has no farms yet
    farms_count = db.query(Farm).filter(Farm.user_id == user_id).count()
    if farms_count == 0 and not candidates:
        candidates.append(
            {
                "farm_id": None,
                "category": "advisory",
                "severity": "info",
                "title": "Register your first farm plot",
                "message": (
                    "Add your farm location, area, soil type, and primary crop in 'My Farms' to unlock personalized "
                    "weather forecasts and farm-level analytics."
                ),
                "trigger_explanation": "Triggered because no registered farms exist in your account yet.",
                "source_refs": {},
            }
        )

    # Replace active non-dismissed auto recommendations with fresh evaluation
    db.query(Recommendation).filter(
        Recommendation.user_id == user_id,
        Recommendation.is_dismissed == False,  # noqa: E712
    ).delete(synchronize_session=False)

    created: List[Recommendation] = []
    for item in candidates:
        rec = Recommendation(
            user_id=user_id,
            farm_id=item.get("farm_id"),
            category=item["category"],
            severity=item["severity"],
            title=item["title"],
            message=item["message"],
            trigger_explanation=item["trigger_explanation"],
            source_refs_json=json.dumps(item.get("source_refs", {})),
        )
        db.add(rec)
        created.append(rec)

    db.commit()
    for rec in created:
        db.refresh(rec)
    return created
