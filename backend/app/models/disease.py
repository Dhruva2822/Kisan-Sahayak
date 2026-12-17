"""DiseasePrediction ORM model."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DiseasePrediction(Base):
    __tablename__ = "disease_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    farm_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("farms.id", ondelete="SET NULL"), index=True, nullable=True
    )
    crop_record_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("crop_records.id", ondelete="SET NULL"), nullable=True
    )
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    gradcam_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    image_quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_inconclusive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    inconclusive_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    identified_crop: Mapped[str | None] = mapped_column(String(120), nullable=True)
    predicted_disease: Mapped[str | None] = mapped_column(String(160), nullable=True)
    health_status: Mapped[str] = mapped_column(String(40), nullable=False)  # healthy | potentially_diseased | inconclusive
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    model_version: Mapped[str] = mapped_column(String(60), nullable=False)
    details_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
