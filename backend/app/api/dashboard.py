"""Farm Dashboard and Interactive Analytics API endpoints."""

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.disease import DiseasePrediction
from app.models.farm import Farm
from app.models.soil import SoilReport
from app.models.user import User
from app.models.yield_model import HistoricalYield, YieldPrediction

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])


def _parse_date(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        return datetime.fromisoformat(val)
    except ValueError:
        return None


@router.get("")
def get_dashboard_analytics(
    farm_id: Optional[int] = Query(default=None),
    crop: Optional[str] = Query(default=None),
    season: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    location: Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Compute genuine dashboard metrics and chart series from the farmer's database records."""
    farms_q = db.query(Farm).filter(Farm.user_id == current_user.id)
    if farm_id is not None:
        farms_q = farms_q.filter(Farm.id == farm_id)
    if location:
        loc_like = f"%{location.strip()}%"
        farms_q = farms_q.filter((Farm.district.ilike(loc_like)) | (Farm.state.ilike(loc_like)))
    farms = farms_q.all()
    farm_map = {f.id: f for f in farms}
    allowed_farm_ids = set(farm_map.keys())

    dt_from = _parse_date(date_from)
    dt_to = _parse_date(date_to)

    # Disease predictions
    disease_q = db.query(DiseasePrediction).filter(DiseasePrediction.user_id == current_user.id)
    if farm_id is not None:
        disease_q = disease_q.filter(DiseasePrediction.farm_id == farm_id)
    if crop:
        disease_q = disease_q.filter(DiseasePrediction.identified_crop.ilike(f"%{crop.strip()}%"))
    if dt_from:
        disease_q = disease_q.filter(DiseasePrediction.created_at >= dt_from)
    if dt_to:
        disease_q = disease_q.filter(DiseasePrediction.created_at <= dt_to)
    diseases = disease_q.order_by(DiseasePrediction.created_at.desc()).all()
    if location and allowed_farm_ids:
        diseases = [d for d in diseases if d.farm_id in allowed_farm_ids]

    # Soil reports
    soil_q = db.query(SoilReport).filter(SoilReport.user_id == current_user.id)
    if farm_id is not None:
        soil_q = soil_q.filter(SoilReport.farm_id == farm_id)
    if dt_from:
        soil_q = soil_q.filter(SoilReport.created_at >= dt_from)
    if dt_to:
        soil_q = soil_q.filter(SoilReport.created_at <= dt_to)
    soil_reports = soil_q.order_by(SoilReport.created_at.desc()).all()
    if location and allowed_farm_ids:
        soil_reports = [s for s in soil_reports if s.farm_id in allowed_farm_ids]

    # Yield predictions & historical actual yields
    yp_q = db.query(YieldPrediction).filter(YieldPrediction.user_id == current_user.id)
    hy_q = db.query(HistoricalYield).filter(HistoricalYield.user_id == current_user.id)
    if farm_id is not None:
        yp_q = yp_q.filter(YieldPrediction.farm_id == farm_id)
        hy_q = hy_q.filter(HistoricalYield.farm_id == farm_id)
    if crop:
        yp_q = yp_q.filter(YieldPrediction.crop_name.ilike(f"%{crop.strip()}%"))
        hy_q = hy_q.filter(HistoricalYield.crop_name.ilike(f"%{crop.strip()}%"))
    if season:
        yp_q = yp_q.filter(YieldPrediction.season.ilike(f"%{season.strip()}%"))
        hy_q = hy_q.filter(HistoricalYield.season.ilike(f"%{season.strip()}%"))
    if year is not None:
        hy_q = hy_q.filter(HistoricalYield.crop_year == year)
    if location:
        yp_q = yp_q.filter(
            (YieldPrediction.state.ilike(f"%{location.strip()}%"))
            | (YieldPrediction.district.ilike(f"%{location.strip()}%"))
        )

    yield_preds = yp_q.order_by(YieldPrediction.created_at.desc()).all()
    hist_yields = hy_q.order_by(HistoricalYield.crop_year.asc()).all()

    healthy_count = sum(1 for d in diseases if d.health_status == "healthy")
    diseased_count = sum(1 for d in diseases if d.health_status == "potentially_diseased")
    inconclusive_count = sum(1 for d in diseases if d.health_status == "inconclusive")

    latest_soil = soil_reports[0] if soil_reports else None
    avg_estimated_yield = (
        round(sum(y.predicted_yield_t_ha for y in yield_preds) / len(yield_preds), 2)
        if yield_preds
        else None
    )

    # Chart 1: Historical crop yield trends (Line chart)
    year_groups = defaultdict(list)
    for hy in hist_yields:
        year_groups[hy.crop_year].append(hy.actual_yield_t_ha)
    historical_yield_trend = [
        {"year": yr, "actual_yield_t_ha": round(sum(vals) / len(vals), 2)}
        for yr, vals in sorted(year_groups.items())
    ]

    # Chart 2: Crop production comparison (Bar chart)
    prod_by_crop: Dict[str, Dict[str, float]] = defaultdict(lambda: {"actual": 0.0, "predicted": 0.0})
    for hy in hist_yields:
        prod_by_crop[hy.crop_name]["actual"] += hy.actual_production_tonnes
    for yp in yield_preds:
        prod_by_crop[yp.crop_name]["predicted"] += yp.predicted_production_tonnes
    crop_production_comparison = [
        {
            "crop": c_name,
            "actual_tonnes": round(vals["actual"], 2),
            "predicted_tonnes": round(vals["predicted"], 2),
        }
        for c_name, vals in sorted(prod_by_crop.items())
    ]

    # Chart 3: Disease distribution (Donut chart)
    disease_distribution = [
        {"name": "Healthy", "value": healthy_count},
        {"name": "Potentially Diseased", "value": diseased_count},
        {"name": "Inconclusive", "value": inconclusive_count},
    ]
    disease_distribution = [item for item in disease_distribution if item["value"] > 0]

    # Chart 4: Latest soil nutrient levels (Bar chart)
    soil_nutrient_chart: List[Dict[str, Any]] = []
    if latest_soil:
        for p in latest_soil.parameters:
            if p.normalized_value is not None:
                soil_nutrient_chart.append(
                    {
                        "parameter": p.parameter_name,
                        "value": p.normalized_value,
                        "unit": p.unit,
                        "status": p.status,
                        "reference_min": p.reference_min,
                        "reference_max": p.reference_max,
                    }
                )

    # Chart 5: Seasonal productivity comparison
    season_groups: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: {"actual": [], "predicted": []})
    for hy in hist_yields:
        season_groups[hy.season]["actual"].append(hy.actual_yield_t_ha)
    for yp in yield_preds:
        season_groups[yp.season]["predicted"].append(yp.predicted_yield_t_ha)
    seasonal_comparison = [
        {
            "season": s_name,
            "actual_yield_t_ha": round(sum(v["actual"]) / len(v["actual"]), 2) if v["actual"] else None,
            "predicted_yield_t_ha": round(sum(v["predicted"]) / len(v["predicted"]), 2) if v["predicted"] else None,
        }
        for s_name, v in sorted(season_groups.items())
    ]

    # Chart 6: Farm-wise productivity analysis
    farm_perf: Dict[int, Dict[str, Any]] = {}
    for f in farms:
        farm_perf[f.id] = {"farm_name": f.name, "actual_vals": [], "predicted_vals": []}
    for hy in hist_yields:
        if hy.farm_id and hy.farm_id in farm_perf:
            farm_perf[hy.farm_id]["actual_vals"].append(hy.actual_yield_t_ha)
    for yp in yield_preds:
        if yp.farm_id and yp.farm_id in farm_perf:
            farm_perf[yp.farm_id]["predicted_vals"].append(yp.predicted_yield_t_ha)
    farm_wise_analysis = [
        {
            "farm_name": info["farm_name"],
            "actual_avg_t_ha": round(sum(info["actual_vals"]) / len(info["actual_vals"]), 2)
            if info["actual_vals"]
            else 0.0,
            "predicted_avg_t_ha": round(sum(info["predicted_vals"]) / len(info["predicted_vals"]), 2)
            if info["predicted_vals"]
            else 0.0,
        }
        for info in farm_perf.values()
        if info["actual_vals"] or info["predicted_vals"]
    ]

    # Recent activities feed
    activities: List[Dict[str, Any]] = []
    for d in diseases[:5]:
        activities.append(
            {
                "type": "disease",
                "title": (
                    f"Leaf scan: {d.identified_crop} – {d.predicted_disease}"
                    if not d.is_inconclusive
                    else "Leaf scan: Inconclusive"
                ),
                "status": d.health_status,
                "created_at": d.created_at.isoformat(),
            }
        )
    for s in soil_reports[:5]:
        activities.append(
            {
                "type": "soil",
                "title": f"Soil report ({s.source_type}): {s.overall_health_status}",
                "status": "needs_review" if s.needs_manual_review else "analyzed",
                "created_at": s.created_at.isoformat(),
            }
        )
    for yp in yield_preds[:5]:
        activities.append(
            {
                "type": "yield",
                "title": f"Yield estimate: {yp.crop_name} ({yp.predicted_yield_t_ha:.2f} t/ha)",
                "status": yp.season,
                "created_at": yp.created_at.isoformat(),
            }
        )
    activities.sort(key=lambda x: x["created_at"], reverse=True)

    return {
        "kpis": {
            "total_farms": len(farms),
            "total_analyses": len(diseases) + len(soil_reports) + len(yield_preds),
            "healthy_crop_records": healthy_count,
            "diseased_crop_records": diseased_count,
            "inconclusive_records": inconclusive_count,
            "latest_soil_health": latest_soil.overall_health_status if latest_soil else None,
            "avg_estimated_yield_t_ha": avg_estimated_yield,
        },
        "charts": {
            "historical_yield_trend": historical_yield_trend,
            "crop_production_comparison": crop_production_comparison,
            "disease_distribution": disease_distribution,
            "soil_nutrients": soil_nutrient_chart,
            "seasonal_comparison": seasonal_comparison,
            "farm_wise_analysis": farm_wise_analysis,
        },
        "recent_activities": activities[:8],
    }
