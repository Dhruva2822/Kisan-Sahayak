"""Crop Yield Prediction & Actual Harvest Recording API endpoints."""

import json
import sys
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import ROOT_DIR, get_settings
from app.core.rate_limit import limiter
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.farm import Farm
from app.models.user import User
from app.models.yield_model import HistoricalYield, YieldPrediction
from app.schemas.modules import (
    ActualYieldOut,
    ActualYieldRequest,
    YieldPredictOut,
    YieldPredictRequest,
)

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.yield_prediction.inference import CropYieldPredictor, YieldModelUnavailableError  # noqa: E402

router = APIRouter(prefix="/yield", tags=["Yield Prediction"])

_YIELD_PREDICTOR: Optional[CropYieldPredictor] = None


def get_yield_predictor() -> CropYieldPredictor:
    global _YIELD_PREDICTOR
    if _YIELD_PREDICTOR is None:
        settings = get_settings()
        _YIELD_PREDICTOR = CropYieldPredictor(settings.model_path)
    return _YIELD_PREDICTOR


@router.get("/metadata")
def get_yield_metadata():
    """Return supported crops, states, seasons, and model status from the trained Joblib artifact."""
    predictor = get_yield_predictor()
    if not predictor.is_available():
        return {"available": False, "supported_crops": [], "supported_states": [], "supported_seasons": []}
    return {
        "available": True,
        **predictor.get_metadata(),
    }


@router.post("/simulate")
@limiter.limit("60/minute")
def simulate_rainfall_scenarios(
    request: Request,
    payload: YieldPredictRequest,
    _current_user: User = Depends(get_current_user),
):
    """Evaluate how rainfall changes (-30% to +30%) affect predicted yield using the trained ML model."""
    predictor = get_yield_predictor()
    try:
        factors = [0.7, 0.85, 1.0, 1.15, 1.3]
        scenarios = []
        for factor in factors:
            rf = round(payload.rainfall_mm * factor, 1)
            res = predictor.predict(
                crop_name=payload.crop_name,
                state=payload.state,
                season=payload.season,
                area_hectares=payload.area_hectares,
                rainfall_mm=rf,
            )
            scenarios.append(
                {
                    "label": f"{int(round((factor - 1) * 100)):+d}% Rain" if factor != 1.0 else "Selected",
                    "rainfall_mm": rf,
                    "predicted_yield_t_ha": res["predicted_yield_t_ha"],
                    "predicted_production_tonnes": res["predicted_production_tonnes"],
                }
            )
        return {"scenarios": scenarios}
    except YieldModelUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.post("/predict", response_model=YieldPredictOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("60/minute")
def predict_crop_yield(
    request: Request,
    payload: YieldPredictRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Estimate crop yield per hectare and total harvest using the trained ML pipeline."""
    if payload.farm_id is not None:
        farm = db.query(Farm).filter(Farm.id == payload.farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm not found.")

    predictor = get_yield_predictor()
    try:
        result = predictor.predict(
            crop_name=payload.crop_name,
            state=payload.state,
            season=payload.season,
            area_hectares=payload.area_hectares,
            rainfall_mm=payload.rainfall_mm,
        )
    except YieldModelUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    record = YieldPrediction(
        user_id=current_user.id,
        farm_id=payload.farm_id,
        crop_name=payload.crop_name.strip(),
        state=payload.state.strip(),
        district=payload.district.strip() if payload.district else None,
        season=payload.season.strip(),
        soil_type=payload.soil_type.strip() if payload.soil_type else None,
        area_hectares=payload.area_hectares,
        rainfall_mm=payload.rainfall_mm,
        temperature_c=payload.temperature_c,
        humidity_pct=payload.humidity_pct,
        predicted_yield_t_ha=result["predicted_yield_t_ha"],
        predicted_production_tonnes=result["predicted_production_tonnes"],
        uncertainty_low_t_ha=result["uncertainty_low_t_ha"],
        uncertainty_high_t_ha=result["uncertainty_high_t_ha"],
        model_name=result["model_name"],
        model_version=result["model_version"],
        feature_importance_json=json.dumps(
            {
                "feature_importances": result["feature_importances"],
                "insights": result["insights"],
                "historical_dataset_avg_t_ha": result["historical_dataset_avg_t_ha"],
            }
        ),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return YieldPredictOut(
        id=record.id,
        farm_id=record.farm_id,
        crop_name=record.crop_name,
        state=record.state,
        district=record.district,
        season=record.season,
        area_hectares=record.area_hectares,
        rainfall_mm=record.rainfall_mm,
        predicted_yield_t_ha=record.predicted_yield_t_ha,
        predicted_production_tonnes=record.predicted_production_tonnes,
        uncertainty_low_t_ha=record.uncertainty_low_t_ha,
        uncertainty_high_t_ha=record.uncertainty_high_t_ha,
        historical_dataset_avg_t_ha=result["historical_dataset_avg_t_ha"],
        model_name=record.model_name,
        model_version=record.model_version,
        feature_importances=result["feature_importances"],
        insights=result["insights"],
        created_at=record.created_at,
    )


@router.post("/actual", response_model=ActualYieldOut, status_code=status.HTTP_201_CREATED)
def record_actual_yield(
    payload: ActualYieldRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Record actual harvest yield for a farm to track historical productivity vs predictions."""
    if payload.farm_id is not None:
        farm = db.query(Farm).filter(Farm.id == payload.farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm not found.")

    actual_yield_t_ha = round(payload.actual_production_tonnes / payload.area_hectares, 3)
    record = HistoricalYield(
        user_id=current_user.id,
        farm_id=payload.farm_id,
        crop_name=payload.crop_name.strip(),
        season=payload.season.strip(),
        crop_year=payload.crop_year,
        area_hectares=payload.area_hectares,
        actual_production_tonnes=payload.actual_production_tonnes,
        actual_yield_t_ha=actual_yield_t_ha,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ActualYieldOut.model_validate(record)
