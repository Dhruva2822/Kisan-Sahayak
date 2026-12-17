"""SoilReport and SoilParameter ORM models."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SoilReport(Base):
    __tablename__ = "soil_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    farm_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("farms.id", ondelete="SET NULL"), index=True, nullable=True
    )
    source_type: Mapped[str] = mapped_column(String(30), nullable=False)  # pdf | image | text | manual
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    soil_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    overall_health_status: Mapped[str] = mapped_column(String(50), nullable=False)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    needs_manual_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    parameters: Mapped[list["SoilParameter"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class SoilParameter(Base):
    __tablename__ = "soil_parameters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    soil_report_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("soil_reports.id", ondelete="CASCADE"), index=True, nullable=False
    )
    parameter_name: Mapped[str] = mapped_column(String(80), nullable=False)
    raw_value: Mapped[str | None] = mapped_column(String(80), nullable=True)
    normalized_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # low | optimal | high | missing
    reference_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    reference_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    uncertain_ocr_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    farmer_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    report: Mapped["SoilReport"] = relationship(back_populates="parameters")
