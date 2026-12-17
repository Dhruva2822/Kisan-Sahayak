"""Pydantic schemas for Disease, Soil, Yield, Weather, Recommendations, Dashboard, and History."""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DiseasePredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    farm_id: Optional[int] = None
    image_url: str
    gradcam_url: Optional[str] = None
    image_quality_score: float
    is_inconclusive: bool
    inconclusive_reason: Optional[str] = None
    identified_crop: Optional[str] = None
    predicted_disease: Optional[str] = None
    health_status: str
    confidence_score: Optional[float] = None
    model_version: str
    details: Dict[str, Any]
    created_at: datetime


class SoilParameterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    parameter_name: str
    raw_value: Optional[str] = None
    normalized_value: Optional[float] = None
    unit: Optional[str] = None
    status: str
    reference_min: Optional[float] = None
    reference_max: Optional[float] = None
    uncertain_ocr_flag: bool = False
    farmer_verified: bool = False


class SoilReportOut(BaseModel):
    id: int
    farm_id: Optional[int] = None
    source_type: str
    soil_type: Optional[str] = None
    overall_health_status: str
    ocr_confidence: Optional[float] = None
    needs_manual_review: bool
    raw_text: Optional[str] = None
    parameters: List[SoilParameterOut]
    summary: Dict[str, Any]
    created_at: datetime


class SoilManualRequest(BaseModel):
    farm_id: Optional[int] = None
    soil_type: Optional[str] = Field(default=None, max_length=80)
    raw_text: Optional[str] = Field(default=None, max_length=20000)
    parameters: Optional[Dict[str, Optional[float]]] = None


class SoilVerifyParameterItem(BaseModel):
    parameter_name: str
    normalized_value: Optional[float] = None
    farmer_verified: bool = True


class SoilVerifyRequest(BaseModel):
    soil_type: Optional[str] = Field(default=None, max_length=80)
    parameters: List[SoilVerifyParameterItem]


class YieldPredictRequest(BaseModel):
    farm_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    season: str = Field(..., min_length=2, max_length=50)
    soil_type: Optional[str] = Field(default=None, max_length=80)
    area_hectares: float = Field(..., gt=0, le=100000)
    rainfall_mm: float = Field(..., ge=0, le=10000)
    temperature_c: Optional[float] = Field(default=None, ge=-10, le=60)
    humidity_pct: Optional[float] = Field(default=None, ge=0, le=100)


class YieldPredictOut(BaseModel):
    id: int
    farm_id: Optional[int] = None
    crop_name: str
    state: str
    district: Optional[str] = None
    season: str
    area_hectares: float
    rainfall_mm: float
    predicted_yield_t_ha: float
    predicted_production_tonnes: float
    uncertainty_low_t_ha: Optional[float] = None
    uncertainty_high_t_ha: Optional[float] = None
    historical_dataset_avg_t_ha: Optional[float] = None
    model_name: str
    model_version: str
    feature_importances: List[Dict[str, Any]]
    insights: List[str]
    created_at: datetime


class ActualYieldRequest(BaseModel):
    farm_id: Optional[int] = None
    crop_name: str = Field(..., min_length=2, max_length=100)
    season: str = Field(..., min_length=2, max_length=50)
    crop_year: int = Field(..., ge=1990, le=2100)
    area_hectares: float = Field(..., gt=0, le=100000)
    actual_production_tonnes: float = Field(..., ge=0, le=10000000)
    notes: Optional[str] = Field(default=None, max_length=1000)


class ActualYieldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    farm_id: Optional[int] = None
    crop_name: str
    season: str
    crop_year: int
    area_hectares: float
    actual_production_tonnes: float
    actual_yield_t_ha: float
    notes: Optional[str] = None
    created_at: datetime


class RecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    farm_id: Optional[int] = None
    category: str
    severity: str
    title: str
    message: str
    trigger_explanation: str
    is_dismissed: bool
    created_at: datetime
