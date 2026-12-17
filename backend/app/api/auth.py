"""API endpoints for farmer registration, login, and profile management."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.core.security import create_access_token, get_current_user, hash_password, verify_password
from app.database.session import get_db
from app.models.user import User, UserPreference
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserOut,
    UserProfileUpdate,
    UserRegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def register_farmer(
    request: Request,
    payload: UserRegisterRequest,
    db: Session = Depends(get_db),
):
    """Register a new farmer account and return a JWT access token."""
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower(),
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        state=payload.state,
        district=payload.district,
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    db.flush()

    prefs = UserPreference(
        user_id=user.id,
        language=payload.preferred_language,
        location_name=", ".join([p for p in [payload.district, payload.state] if p]) or None,
    )
    db.add(prefs)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
@limiter.limit("30/minute")
def login_farmer(
    request: Request,
    payload: UserLoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate a farmer using email and password."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/demo", response_model=TokenResponse)
@limiter.limit("20/minute")
def login_demo_farmer(request: Request, db: Session = Depends(get_db)):
    """Sign into an isolated demonstration farmer account seeded with clearly labeled sample records."""
    import json
    from app.models.farm import Farm
    from app.models.soil import SoilParameter, SoilReport
    from app.models.yield_model import HistoricalYield, YieldPrediction

    demo_email = "demo.farmer@agrisense.ai"
    user = db.query(User).filter(User.email == demo_email).first()
    if not user:
        user = User(
            full_name="Srinivas Rao (Sample Demo)",
            email=demo_email,
            phone="+91-9000000000",
            password_hash=hash_password("DemoFarmer#2026"),
            state="Telangana",
            district="Warangal",
            preferred_language="en",
        )
        db.add(user)
        db.flush()
        db.add(
            UserPreference(
                user_id=user.id,
                language="en",
                location_name="Warangal, Telangana",
            )
        )
        db.flush()

    # Seed isolated sample records once for demo exploration
    if db.query(Farm).filter(Farm.user_id == user.id).count() == 0:
        f1 = Farm(
            user_id=user.id,
            name="Sample Rice Plot (Demo)",
            state="Telangana",
            district="Warangal",
            area_hectares=2.5,
            soil_type="Red Loamy",
            irrigation_type="Canal",
            primary_crop="Rice",
            season="Kharif",
        )
        f2 = Farm(
            user_id=user.id,
            name="Sample Cotton Field (Demo)",
            state="Telangana",
            district="Karimnagar",
            area_hectares=1.8,
            soil_type="Black Cotton",
            irrigation_type="Rainfed",
            primary_crop="Cotton(lint)",
            season="Kharif",
        )
        db.add_all([f1, f2])
        db.flush()

        for yr, prod in [(2023, 7.8), (2024, 8.2), (2025, 8.6)]:
            db.add(
                HistoricalYield(
                    user_id=user.id,
                    farm_id=f1.id,
                    crop_name="Rice",
                    season="Kharif",
                    crop_year=yr,
                    area_hectares=2.5,
                    actual_production_tonnes=prod,
                    actual_yield_t_ha=round(prod / 2.5, 2),
                    notes="Sample demonstration harvest record",
                )
            )

        db.add(
            YieldPrediction(
                user_id=user.id,
                farm_id=f1.id,
                crop_name="Rice",
                state="Andhra Pradesh",
                district="Warangal",
                season="Kharif",
                soil_type="Red Loamy",
                area_hectares=2.5,
                rainfall_mm=950.0,
                predicted_yield_t_ha=3.48,
                predicted_production_tonnes=8.7,
                uncertainty_low_t_ha=1.76,
                uncertainty_high_t_ha=5.2,
                model_name="GradientBoostingRegressor",
                model_version="1.0.0",
                feature_importance_json=json.dumps({"feature_importances": [], "insights": ["Sample prediction record"]}),
            )
        )

        sr = SoilReport(
            user_id=user.id,
            farm_id=f1.id,
            source_type="manual",
            soil_type="Red Loamy",
            overall_health_status="Moderate (Targeted Amendments Needed)",
            needs_manual_review=False,
            summary_json=json.dumps(
                {
                    "overall_health_status": "Moderate (Targeted Amendments Needed)",
                    "deficiencies": ["Nitrogen (N)", "Zinc (Zn)"],
                    "suitable_crops": ["Rice (Paddy)", "Maize", "Groundnut"],
                    "recommendations": ["Sample demo report: add organic manure and consult local KVK for Zn correction."],
                }
            ),
        )
        db.add(sr)
        db.flush()
        for pname, val, unit, st, rmin, rmax in [
            ("pH", 6.6, "pH", "optimal", 6.5, 7.5),
            ("Nitrogen", 215.0, "kg/ha", "low", 280.0, 560.0),
            ("Phosphorus", 18.0, "kg/ha", "optimal", 10.0, 25.0),
            ("Potassium", 195.0, "kg/ha", "optimal", 108.0, 280.0),
            ("Zinc", 0.45, "ppm", "low", 0.6, 2.0),
        ]:
            db.add(
                SoilParameter(
                    soil_report_id=sr.id,
                    parameter_name=pname,
                    raw_value=str(val),
                    normalized_value=val,
                    unit=unit,
                    status=st,
                    reference_min=rmin,
                    reference_max=rmax,
                    farmer_verified=True,
                )
            )

    db.commit()
    db.refresh(user)
    token = create_access_token(subject=str(user.id))
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_profile(current_user: User = Depends(get_current_user)):
    """Get the authenticated farmer's profile and preferences."""
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the authenticated farmer's profile and preferences."""
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone
    if payload.state is not None:
        current_user.state = payload.state
    if payload.district is not None:
        current_user.district = payload.district
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language

    prefs = current_user.preferences
    if prefs is None:
        prefs = UserPreference(user_id=current_user.id)
        db.add(prefs)

    if payload.preferred_language is not None:
        prefs.language = payload.preferred_language
    if payload.default_area_unit is not None:
        prefs.default_area_unit = payload.default_area_unit
    if payload.weather_lat is not None:
        prefs.weather_lat = payload.weather_lat
    if payload.weather_lon is not None:
        prefs.weather_lon = payload.weather_lon
    if payload.location_name is not None:
        prefs.location_name = payload.location_name
    if payload.offline_cache_enabled is not None:
        prefs.offline_cache_enabled = payload.offline_cache_enabled

    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)
