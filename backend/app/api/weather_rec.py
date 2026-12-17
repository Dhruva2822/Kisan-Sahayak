"""Weather (Open-Meteo) and Smart Recommendations API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.farm import Farm
from app.models.recommendation import Recommendation
from app.models.user import User
from app.schemas.modules import RecommendationOut
from app.services.recommendation_service import generate_farmer_recommendations
from app.services.weather_service import WeatherUnavailableError, fetch_weather

router = APIRouter(tags=["Weather & Smart Recommendations"])


@router.get("/weather")
async def get_weather(
    lat: Optional[float] = Query(default=None, ge=-90, le=90),
    lon: Optional[float] = Query(default=None, ge=-180, le=180),
    location: Optional[str] = Query(default=None),
    farm_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch live weather conditions and forecast from Open-Meteo."""
    target_lat = lat
    target_lon = lon
    target_loc = location

    if farm_id is not None:
        farm = db.query(Farm).filter(Farm.id == farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm not found.")
        target_lat = target_lat or farm.latitude
        target_lon = target_lon or farm.longitude
        target_loc = target_loc or f"{farm.district}, {farm.state}"

    if target_lat is None and target_lon is None and not target_loc:
        if current_user.preferences and current_user.preferences.weather_lat is not None:
            target_lat = current_user.preferences.weather_lat
            target_lon = current_user.preferences.weather_lon
            target_loc = current_user.preferences.location_name
        else:
            parts = [p for p in [current_user.district, current_user.state] if p]
            target_loc = ", ".join(parts) if parts else "Hyderabad, Telangana"

    try:
        return await fetch_weather(latitude=target_lat, longitude=target_lon, location=target_loc)
    except WeatherUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/recommendations", response_model=List[RecommendationOut])
async def get_recommendations(
    farm_id: Optional[int] = Query(default=None),
    refresh: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return transparent, evidence-based farming recommendations."""
    if refresh:
        weather_data = None
        try:
            parts = [p for p in [current_user.district, current_user.state] if p]
            loc = ", ".join(parts) if parts else None
            if loc:
                weather_data = await fetch_weather(location=loc)
        except WeatherUnavailableError:
            weather_data = None

        generate_farmer_recommendations(
            db, user_id=current_user.id, weather_data=weather_data, farm_id=farm_id
        )

    q = db.query(Recommendation).filter(
        Recommendation.user_id == current_user.id,
        Recommendation.is_dismissed == False,  # noqa: E712
    )
    if farm_id is not None:
        q = q.filter(Recommendation.farm_id == farm_id)
    items = q.order_by(Recommendation.created_at.desc()).all()
    return [RecommendationOut.model_validate(item) for item in items]


@router.post("/recommendations/{rec_id}/dismiss")
def dismiss_recommendation(
    rec_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Dismiss a recommendation for the authenticated farmer."""
    rec = (
        db.query(Recommendation)
        .filter(Recommendation.id == rec_id, Recommendation.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    rec.is_dismissed = True
    db.commit()
    return {"status": "dismissed", "id": rec_id}
