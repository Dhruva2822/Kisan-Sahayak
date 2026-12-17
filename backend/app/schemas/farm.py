"""Farm and CropRecord schemas."""

from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class FarmBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    state: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    village: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    area_hectares: float = Field(..., gt=0, le=100000)
    soil_type: Optional[str] = Field(default=None, max_length=80)
    irrigation_type: Optional[str] = Field(default=None, max_length=80)
    primary_crop: Optional[str] = Field(default=None, max_length=100)
    season: Optional[str] = Field(default=None, max_length=50)


class FarmCreate(FarmBase):
    pass


class FarmUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    district: Optional[str] = Field(default=None, min_length=2, max_length=100)
    village: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    area_hectares: Optional[float] = Field(default=None, gt=0, le=100000)
    soil_type: Optional[str] = Field(default=None, max_length=80)
    irrigation_type: Optional[str] = Field(default=None, max_length=80)
    primary_crop: Optional[str] = Field(default=None, max_length=100)
    season: Optional[str] = Field(default=None, max_length=50)


class FarmOut(FarmBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class CropRecordCreate(BaseModel):
    crop_name: str = Field(..., min_length=2, max_length=100)
    season: str = Field(..., min_length=2, max_length=50)
    crop_year: int = Field(..., ge=1990, le=2100)
    sowing_date: Optional[date] = None
    harvest_date: Optional[date] = None
    area_hectares: float = Field(..., gt=0, le=100000)
    status: str = Field(default="active", max_length=40)
    notes: Optional[str] = Field(default=None, max_length=1000)


class CropRecordOut(CropRecordCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    farm_id: int
    user_id: int
    created_at: datetime
