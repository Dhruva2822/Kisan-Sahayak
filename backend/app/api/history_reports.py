"""Centralized Analysis History and CSV Report Export API endpoints."""

import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.disease import DiseasePrediction
from app.models.soil import SoilReport
from app.models.user import User
from app.models.yield_model import HistoricalYield, YieldPrediction

router = APIRouter(tags=["History & Reports"])


@router.get("/history")
def get_analysis_history(
    record_type: Optional[str] = Query(default=None, pattern="^(disease|soil|yield_prediction|actual_yield)$"),
    farm_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return unified analysis history across all modules for the authenticated farmer."""
    settings = get_settings()
    items: List[Dict[str, Any]] = []

    if record_type in (None, "disease"):
        dq = db.query(DiseasePrediction).filter(DiseasePrediction.user_id == current_user.id)
        if farm_id is not None:
            dq = dq.filter(DiseasePrediction.farm_id == farm_id)
        for d in dq.all():
            img_rel = Path(d.image_path).relative_to(settings.upload_path).as_posix() if Path(d.image_path).exists() else None
            grad_rel = (
                Path(d.gradcam_path).relative_to(settings.upload_path).as_posix()
                if d.gradcam_path and Path(d.gradcam_path).exists()
                else None
            )
            items.append(
                {
                    "id": d.id,
                    "record_type": "disease",
                    "farm_id": d.farm_id,
                    "title": (
                        f"{d.identified_crop} – {d.predicted_disease}"
                        if not d.is_inconclusive
                        else "Leaf Scan (Inconclusive)"
                    ),
                    "summary": (
                        f"Status: {d.health_status}, Confidence: {round((d.confidence_score or 0) * 100, 1)}%"
                        if d.confidence_score is not None
                        else (d.inconclusive_reason or "Low image quality")
                    ),
                    "image_url": f"/uploads/{img_rel}" if img_rel else None,
                    "gradcam_url": f"/uploads/{grad_rel}" if grad_rel else None,
                    "details": json.loads(d.details_json) if d.details_json else {},
                    "created_at": d.created_at.isoformat(),
                }
            )

    if record_type in (None, "soil"):
        sq = db.query(SoilReport).filter(SoilReport.user_id == current_user.id)
        if farm_id is not None:
            sq = sq.filter(SoilReport.farm_id == farm_id)
        for s in sq.all():
            available = sum(1 for p in s.parameters if p.normalized_value is not None)
            items.append(
                {
                    "id": s.id,
                    "record_type": "soil",
                    "farm_id": s.farm_id,
                    "title": f"Soil Report ({s.source_type.upper()}) – {s.overall_health_status}",
                    "summary": f"{available} parameters extracted; Soil type: {s.soil_type or 'Unspecified'}",
                    "details": json.loads(s.summary_json) if s.summary_json else {},
                    "created_at": s.created_at.isoformat(),
                }
            )

    if record_type in (None, "yield_prediction"):
        yq = db.query(YieldPrediction).filter(YieldPrediction.user_id == current_user.id)
        if farm_id is not None:
            yq = yq.filter(YieldPrediction.farm_id == farm_id)
        for y in yq.all():
            items.append(
                {
                    "id": y.id,
                    "record_type": "yield_prediction",
                    "farm_id": y.farm_id,
                    "title": f"Predicted Yield: {y.crop_name} ({y.season})",
                    "summary": f"{y.predicted_yield_t_ha:.2f} t/ha • Total {y.predicted_production_tonnes:.2f} t ({y.area_hectares} ha)",
                    "details": json.loads(y.feature_importance_json) if y.feature_importance_json else {},
                    "created_at": y.created_at.isoformat(),
                }
            )

    if record_type in (None, "actual_yield"):
        hq = db.query(HistoricalYield).filter(HistoricalYield.user_id == current_user.id)
        if farm_id is not None:
            hq = hq.filter(HistoricalYield.farm_id == farm_id)
        for h in hq.all():
            items.append(
                {
                    "id": h.id,
                    "record_type": "actual_yield",
                    "farm_id": h.farm_id,
                    "title": f"Actual Harvest: {h.crop_name} ({h.crop_year} {h.season})",
                    "summary": f"{h.actual_yield_t_ha:.2f} t/ha • Total {h.actual_production_tonnes:.2f} t ({h.area_hectares} ha)",
                    "details": {"notes": h.notes},
                    "created_at": h.created_at.isoformat(),
                }
            )

    items.sort(key=lambda x: x["created_at"], reverse=True)
    return {"total": len(items), "items": items}


@router.delete("/history/{record_type}/{record_id}", status_code=204)
def delete_history_record(
    record_type: str,
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an owned analysis record and any associated uploaded files."""
    if record_type == "disease":
        rec = (
            db.query(DiseasePrediction)
            .filter(DiseasePrediction.id == record_id, DiseasePrediction.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=404, detail="Record not found.")
        if rec.image_path:
            Path(rec.image_path).unlink(missing_ok=True)
        if rec.gradcam_path:
            Path(rec.gradcam_path).unlink(missing_ok=True)
        db.delete(rec)
    elif record_type == "soil":
        rec = (
            db.query(SoilReport)
            .filter(SoilReport.id == record_id, SoilReport.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=404, detail="Record not found.")
        if rec.file_path:
            Path(rec.file_path).unlink(missing_ok=True)
        db.delete(rec)
    elif record_type == "yield_prediction":
        rec = (
            db.query(YieldPrediction)
            .filter(YieldPrediction.id == record_id, YieldPrediction.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=404, detail="Record not found.")
        db.delete(rec)
    elif record_type == "actual_yield":
        rec = (
            db.query(HistoricalYield)
            .filter(HistoricalYield.id == record_id, HistoricalYield.user_id == current_user.id)
            .first()
        )
        if not rec:
            raise HTTPException(status_code=404, detail="Record not found.")
        db.delete(rec)
    else:
        raise HTTPException(status_code=400, detail="Unsupported record type.")

    db.commit()
    return None


@router.get("/reports/export")
def export_farmer_report_csv(
    farm_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export all farmer analysis history as a downloadable CSV report."""
    history = get_analysis_history(record_type=None, farm_id=farm_id, db=db, current_user=current_user)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Type", "Farm ID", "Title", "Summary", "Created At"])
    for item in history["items"]:
        writer.writerow(
            [
                item["id"],
                item["record_type"],
                item["farm_id"] or "",
                item["title"],
                item["summary"],
                item["created_at"],
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=agrisense_report.csv"},
    )
