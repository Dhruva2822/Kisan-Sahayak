"""Leaf Disease Detection API endpoints."""

import json
import sys
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import ROOT_DIR, get_settings
from app.core.rate_limit import limiter
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.disease import DiseasePrediction
from app.models.farm import Farm
from app.models.user import User
from app.schemas.modules import DiseasePredictionOut

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.disease_detection.inference import (  # noqa: E402
    InvalidLeafImageError,
    LeafDiseasePredictor,
    ModelUnavailableError,
)

router = APIRouter(prefix="/disease", tags=["Leaf Disease Detection"])

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
_PREDICTOR: Optional[LeafDiseasePredictor] = None


def get_disease_predictor() -> LeafDiseasePredictor:
    global _PREDICTOR
    if _PREDICTOR is None:
        settings = get_settings()
        _PREDICTOR = LeafDiseasePredictor(settings.model_path)
    return _PREDICTOR


def _to_out(record: DiseasePrediction, upload_root: Path) -> DiseasePredictionOut:
    img_rel = Path(record.image_path).relative_to(upload_root).as_posix()
    grad_rel = (
        Path(record.gradcam_path).relative_to(upload_root).as_posix()
        if record.gradcam_path and Path(record.gradcam_path).exists()
        else None
    )
    details = json.loads(record.details_json) if record.details_json else {}
    return DiseasePredictionOut(
        id=record.id,
        farm_id=record.farm_id,
        image_url=f"/uploads/{img_rel}",
        gradcam_url=f"/uploads/{grad_rel}" if grad_rel else None,
        image_quality_score=record.image_quality_score,
        is_inconclusive=record.is_inconclusive,
        inconclusive_reason=record.inconclusive_reason,
        identified_crop=record.identified_crop,
        predicted_disease=record.predicted_disease,
        health_status=record.health_status,
        confidence_score=record.confidence_score,
        model_version=record.model_version,
        details=details,
        created_at=record.created_at,
    )


@router.get("/status")
def disease_model_status():
    """Check whether the trained leaf disease detection model is available."""
    predictor = get_disease_predictor()
    return {"available": predictor.is_available()}


_SAMPLE_CLASSES = {
    "tomato_early_blight": ("Tomato___Early_blight", "Sample: Tomato Early Blight (PlantVillage)"),
    "corn_common_rust": ("Corn_(maize)___Common_rust_", "Sample: Corn Common Rust (PlantVillage)"),
    "potato_healthy": ("Potato___healthy", "Sample: Potato Healthy Leaf (PlantVillage)"),
}


@router.get("/samples")
def list_sample_leaf_images():
    """Return available PlantVillage sample images for interactive testing."""
    pv_dir = ROOT_DIR / "datasets" / "plant_village" / "raw" / "color"
    samples = []
    for key, (folder, label) in _SAMPLE_CLASSES.items():
        folder_path = pv_dir / folder
        if folder_path.exists():
            files = sorted([f for f in folder_path.iterdir() if f.suffix.lower() in {".jpg", ".jpeg", ".png"}])
            if files:
                samples.append({"id": key, "label": label, "url": f"/api/disease/samples/{key}"})
    return {"samples": samples}


@router.get("/samples/{sample_id}")
def get_sample_leaf_image(sample_id: str):
    """Serve a real PlantVillage sample leaf image for testing."""
    from fastapi.responses import FileResponse

    entry = _SAMPLE_CLASSES.get(sample_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Sample not found.")
    folder_path = ROOT_DIR / "datasets" / "plant_village" / "raw" / "color" / entry[0]
    if not folder_path.exists():
        raise HTTPException(status_code=404, detail="Sample dataset folder unavailable.")
    files = sorted([f for f in folder_path.iterdir() if f.suffix.lower() in {".jpg", ".jpeg", ".png"}])
    if not files:
        raise HTTPException(status_code=404, detail="No sample image available.")
    # Pick a held-out sample from the tail of the sorted list
    chosen = files[-1]
    return FileResponse(chosen, media_type="image/jpeg", filename=f"{sample_id}.jpg")


@router.post("/predict", response_model=DiseasePredictionOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def predict_leaf_disease(
    request: Request,
    file: UploadFile = File(...),
    farm_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Analyze a leaf image with CNN/MobileNetV2, quality checks, and Grad-CAM."""
    settings = get_settings()
    if farm_id is not None:
        farm = db.query(Farm).filter(Farm.id == farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm not found.")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload a JPG, PNG, or WEBP image.",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw_bytes) == 0 or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image file must be non-empty and under {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    user_dir = settings.upload_path / f"user_{current_user.id}" / "disease"
    user_dir.mkdir(parents=True, exist_ok=True)
    uid = uuid.uuid4().hex
    saved_img = user_dir / f"{uid}{ext}"
    gradcam_img = user_dir / f"{uid}_gradcam.png"
    saved_img.write_bytes(raw_bytes)

    predictor = get_disease_predictor()
    try:
        result = predictor.predict(saved_img, gradcam_img)
    except InvalidLeafImageError as exc:
        saved_img.unlink(missing_ok=True)
        gradcam_img.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ModelUnavailableError as exc:
        saved_img.unlink(missing_ok=True)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        import logging

        logging.getLogger("agrisense").exception("Leaf disease inference error: %s", exc)
        saved_img.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not process the uploaded image. Ensure it is a valid image file.",
        ) from exc

    record = DiseasePrediction(
        user_id=current_user.id,
        farm_id=farm_id,
        image_path=str(saved_img),
        gradcam_path=str(gradcam_img) if result.get("gradcam_saved") else None,
        image_quality_score=result["image_quality_score"],
        is_inconclusive=result["is_inconclusive"],
        inconclusive_reason=result.get("inconclusive_reason"),
        identified_crop=result.get("identified_crop"),
        predicted_disease=result.get("predicted_disease"),
        health_status=result["health_status"],
        confidence_score=result.get("confidence_score"),
        model_version=result["model_version"],
        details_json=json.dumps(result.get("details", {})),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_out(record, settings.upload_path)
