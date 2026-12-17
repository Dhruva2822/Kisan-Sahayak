"""NLP Soil Report Analyzer API endpoints."""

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
from app.models.farm import Farm
from app.models.soil import SoilParameter, SoilReport
from app.models.user import User
from app.schemas.modules import (
    SoilManualRequest,
    SoilParameterOut,
    SoilReportOut,
    SoilVerifyRequest,
)

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.soil_analysis.reference_ranges import assess_soil_health, classify_parameter  # noqa: E402
from ml.soil_analysis.soil_nlp import (  # noqa: E402
    INVALID_SOIL_REPORT_MESSAGE,
    InvalidSoilReportError,
    analyze_manual_parameters,
    extract_soil_parameters_from_text,
    extract_text_from_file,
)

router = APIRouter(prefix="/soil", tags=["Soil Report Analyzer"])

ALLOWED_SOIL_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


def _to_report_out(report: SoilReport) -> SoilReportOut:
    summary = json.loads(report.summary_json) if report.summary_json else {}
    return SoilReportOut(
        id=report.id,
        farm_id=report.farm_id,
        source_type=report.source_type,
        soil_type=report.soil_type,
        overall_health_status=report.overall_health_status,
        ocr_confidence=report.ocr_confidence,
        needs_manual_review=report.needs_manual_review,
        raw_text=report.raw_text,
        parameters=[SoilParameterOut.model_validate(p) for p in report.parameters],
        summary=summary,
        created_at=report.created_at,
    )


def _persist_soil_analysis(
    db: Session,
    user_id: int,
    farm_id: Optional[int],
    source_type: str,
    file_path: Optional[str],
    analysis: dict,
) -> SoilReport:
    assessment = analysis["assessment"]
    report = SoilReport(
        user_id=user_id,
        farm_id=farm_id,
        source_type=source_type,
        file_path=file_path,
        raw_text=analysis.get("cleaned_text"),
        soil_type=analysis.get("soil_type"),
        overall_health_status=assessment["overall_health_status"],
        ocr_confidence=analysis.get("ocr_confidence"),
        needs_manual_review=analysis.get("needs_manual_review", False),
        summary_json=json.dumps(assessment),
    )
    db.add(report)
    db.flush()

    for p in analysis["parameters"]:
        param_row = SoilParameter(
            soil_report_id=report.id,
            parameter_name=p["parameter_name"],
            raw_value=p.get("raw_value"),
            normalized_value=p.get("normalized_value"),
            unit=p.get("unit"),
            status=p["status"],
            reference_min=p.get("reference_min"),
            reference_max=p.get("reference_max"),
            uncertain_ocr_flag=p.get("uncertain_ocr_flag", False),
            farmer_verified=p.get("farmer_verified", False),
        )
        db.add(param_row)

    db.commit()
    db.refresh(report)
    return report


@router.post("/analyze", response_model=SoilReportOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def analyze_soil_report(
    request: Request,
    file: Optional[UploadFile] = File(default=None),
    raw_text: Optional[str] = Form(default=None),
    manual_parameters_json: Optional[str] = Form(default=None),
    soil_type: Optional[str] = Form(default=None),
    farm_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Analyze soil report from PDF/Image (PyMuPDF + Tesseract OCR), pasted text, or manual entry."""
    settings = get_settings()
    if farm_id is not None:
        farm = db.query(Farm).filter(Farm.id == farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm not found.")

    if file is not None:
        ext = Path(file.filename or "").suffix.lower()
        if ext not in ALLOWED_SOIL_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported soil report format. Upload a PDF, JPG, or PNG file.",
            )
        raw_bytes = await file.read()
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(raw_bytes) == 0 or len(raw_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File must be non-empty and under {settings.MAX_UPLOAD_SIZE_MB} MB.",
            )
        user_dir = settings.upload_path / f"user_{current_user.id}" / "soil"
        user_dir.mkdir(parents=True, exist_ok=True)
        saved_file = user_dir / f"{uuid.uuid4().hex}{ext}"
        saved_file.write_bytes(raw_bytes)

        try:
            extracted_txt, ocr_conf, source_type = extract_text_from_file(
                saved_file, tesseract_cmd=settings.TESSERACT_CMD
            )
        except RuntimeError as exc:
            saved_file.unlink(missing_ok=True)
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            saved_file.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=f"Failed to read uploaded report: {exc}") from exc

        if not extracted_txt:
            saved_file.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=INVALID_SOIL_REPORT_MESSAGE,
            )

        try:
            analysis = extract_soil_parameters_from_text(extracted_txt, ocr_confidence=ocr_conf)
        except InvalidSoilReportError as exc:
            saved_file.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if soil_type and not analysis.get("soil_type"):
            analysis["soil_type"] = soil_type
            analysis["assessment"] = assess_soil_health(analysis["parameters"], soil_type=soil_type)
        report = _persist_soil_analysis(
            db, current_user.id, farm_id, source_type, str(saved_file), analysis
        )
        return _to_report_out(report)

    if manual_parameters_json:
        try:
            parsed = json.loads(manual_parameters_json)
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail="Invalid manual_parameters_json format.") from exc
        clean_values = {}
        for k, v in parsed.items():
            clean_values[k] = float(v) if v is not None and str(v).strip() != "" else None
        try:
            analysis = analyze_manual_parameters(clean_values, soil_type=soil_type)
        except InvalidSoilReportError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        report = _persist_soil_analysis(db, current_user.id, farm_id, "manual", None, analysis)
        return _to_report_out(report)

    if raw_text and raw_text.strip():
        try:
            analysis = extract_soil_parameters_from_text(raw_text.strip())
        except InvalidSoilReportError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if soil_type and not analysis.get("soil_type"):
            analysis["soil_type"] = soil_type
            analysis["assessment"] = assess_soil_health(analysis["parameters"], soil_type=soil_type)
        report = _persist_soil_analysis(db, current_user.id, farm_id, "text", None, analysis)
        return _to_report_out(report)

    raise HTTPException(
        status_code=400,
        detail=INVALID_SOIL_REPORT_MESSAGE,
    )


@router.post("/analyze-json", response_model=SoilReportOut, status_code=status.HTTP_201_CREATED)
def analyze_soil_json(
    payload: SoilManualRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """JSON endpoint for text or manual soil parameter analysis."""
    if payload.farm_id is not None:
        farm = db.query(Farm).filter(Farm.id == payload.farm_id, Farm.user_id == current_user.id).first()
        if not farm:
            raise HTTPException(status_code=404, detail="Selected farm not found.")

    if payload.parameters:
        try:
            analysis = analyze_manual_parameters(payload.parameters, soil_type=payload.soil_type)
        except InvalidSoilReportError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        report = _persist_soil_analysis(db, current_user.id, payload.farm_id, "manual", None, analysis)
        return _to_report_out(report)
    if payload.raw_text and payload.raw_text.strip():
        try:
            analysis = extract_soil_parameters_from_text(payload.raw_text.strip())
        except InvalidSoilReportError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if payload.soil_type and not analysis.get("soil_type"):
            analysis["soil_type"] = payload.soil_type
            analysis["assessment"] = assess_soil_health(analysis["parameters"], soil_type=payload.soil_type)
        report = _persist_soil_analysis(db, current_user.id, payload.farm_id, "text", None, analysis)
        return _to_report_out(report)
    raise HTTPException(status_code=400, detail=INVALID_SOIL_REPORT_MESSAGE)


@router.put("/{report_id}/verify", response_model=SoilReportOut)
def verify_and_update_soil_report(
    report_id: int,
    payload: SoilVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Allow the farmer to review, correct, and verify extracted soil parameters."""
    report = (
        db.query(SoilReport)
        .filter(SoilReport.id == report_id, SoilReport.user_id == current_user.id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=404, detail="Soil report not found.")

    if payload.soil_type is not None:
        report.soil_type = payload.soil_type.strip() or None

    updates = {item.parameter_name: item for item in payload.parameters}
    updated_dicts = []
    for param in report.parameters:
        if param.parameter_name in updates:
            upd = updates[param.parameter_name]
            param.normalized_value = upd.normalized_value
            if upd.normalized_value is not None:
                param.raw_value = str(upd.normalized_value)
            param.farmer_verified = upd.farmer_verified
            param.uncertain_ocr_flag = False
            status_str, ref_min, ref_max = classify_parameter(
                param.parameter_name, param.normalized_value
            )
            param.status = status_str
            param.reference_min = ref_min
            param.reference_max = ref_max
        updated_dicts.append(
            {
                "parameter_name": param.parameter_name,
                "normalized_value": param.normalized_value,
                "status": param.status,
            }
        )

    assessment = assess_soil_health(updated_dicts, soil_type=report.soil_type)
    report.overall_health_status = assessment["overall_health_status"]
    report.needs_manual_review = False
    report.summary_json = json.dumps(assessment)

    db.commit()
    db.refresh(report)
    return _to_report_out(report)
