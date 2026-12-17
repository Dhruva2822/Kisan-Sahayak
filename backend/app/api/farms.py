"""API endpoints for Farm CRUD and Crop Records with strict user isolation."""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.farm import CropRecord, Farm
from app.models.user import User
from app.schemas.farm import CropRecordCreate, CropRecordOut, FarmCreate, FarmOut, FarmUpdate

router = APIRouter(prefix="/farms", tags=["Farms"])


def _get_owned_farm(db: Session, farm_id: int, user_id: int) -> Farm:
    farm = db.query(Farm).filter(Farm.id == farm_id, Farm.user_id == user_id).first()
    if not farm:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Farm not found.",
        )
    return farm


@router.get("", response_model=List[FarmOut])
def list_farms(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all farms belonging to the authenticated farmer."""
    farms = (
        db.query(Farm)
        .filter(Farm.user_id == current_user.id)
        .order_by(Farm.created_at.desc())
        .all()
    )
    return [FarmOut.model_validate(f) for f in farms]


@router.post("", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Register a new farm for the authenticated farmer."""
    farm = Farm(user_id=current_user.id, **payload.model_dump())
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return FarmOut.model_validate(farm)


@router.put("/{farm_id}", response_model=FarmOut)
def update_farm(
    farm_id: int,
    payload: FarmUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an existing farm owned by the authenticated farmer."""
    farm = _get_owned_farm(db, farm_id, current_user.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(farm, field, value)
    db.commit()
    db.refresh(farm)
    return FarmOut.model_validate(farm)


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_farm(
    farm_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a farm owned by the authenticated farmer."""
    farm = _get_owned_farm(db, farm_id, current_user.id)
    db.delete(farm)
    db.commit()
    return None


@router.get("/{farm_id}/crops", response_model=List[CropRecordOut])
def list_crop_records(
    farm_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List crop history records for a specific owned farm."""
    _get_owned_farm(db, farm_id, current_user.id)
    records = (
        db.query(CropRecord)
        .filter(CropRecord.farm_id == farm_id, CropRecord.user_id == current_user.id)
        .order_by(CropRecord.crop_year.desc(), CropRecord.created_at.desc())
        .all()
    )
    return [CropRecordOut.model_validate(r) for r in records]


@router.post("/{farm_id}/crops", response_model=CropRecordOut, status_code=status.HTTP_201_CREATED)
def add_crop_record(
    farm_id: int,
    payload: CropRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a crop history record to an owned farm."""
    _get_owned_farm(db, farm_id, current_user.id)
    record = CropRecord(
        farm_id=farm_id,
        user_id=current_user.id,
        **payload.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return CropRecordOut.model_validate(record)
