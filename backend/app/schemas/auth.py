"""Authentication, profile, and user preference schemas."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    phone: Optional[str] = Field(default=None, max_length=30)
    state: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    preferred_language: str = Field(default="en", pattern="^(en|te)$")


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    language: str
    default_area_unit: str
    weather_lat: Optional[float] = None
    weather_lon: Optional[float] = None
    location_name: Optional[str] = None
    offline_cache_enabled: bool


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None
    preferred_language: str
    created_at: datetime
    preferences: Optional[UserPreferenceOut] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, max_length=30)
    state: Optional[str] = Field(default=None, max_length=100)
    district: Optional[str] = Field(default=None, max_length=100)
    preferred_language: Optional[str] = Field(default=None, pattern="^(en|te)$")
    default_area_unit: Optional[str] = Field(default=None, pattern="^(hectares|acres)$")
    weather_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    weather_lon: Optional[float] = Field(default=None, ge=-180, le=180)
    location_name: Optional[str] = Field(default=None, max_length=150)
    offline_cache_enabled: Optional[bool] = None
