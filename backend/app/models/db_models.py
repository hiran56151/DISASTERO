"""SQLAlchemy ORM models for DISASTERO."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LocationRecord(Base):
    __tablename__ = "locations"

    location_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    location_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="India")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    elevation_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    distance_to_river_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    distance_to_coast_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    population_density: Mapped[float | None] = mapped_column(Float, nullable=True)
    drainage_capacity: Mapped[float | None] = mapped_column(Float, nullable=True)
    infrastructure_vulnerability: Mapped[float | None] = mapped_column(Float, nullable=True)
    shelter_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hospital_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    vulnerability_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    events: Mapped[list["HistoricalEventRecord"]] = relationship(back_populates="location")
    observations: Mapped[list["WeatherObservationRecord"]] = relationship(back_populates="location")


class HistoricalEventRecord(Base):
    __tablename__ = "historical_events"
    __table_args__ = (Index("ix_events_loc_date_type", "location_id", "event_date", "event_type"),)

    event_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    location_id: Mapped[str] = mapped_column(ForeignKey("locations.location_id"), nullable=False, index=True)
    event_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(30), nullable=False)
    severity_score: Mapped[float] = mapped_column(Float, nullable=False)
    affected_population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    damage_estimate: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_quality: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    location: Mapped["LocationRecord"] = relationship(back_populates="events")


class WeatherObservationRecord(Base):
    __tablename__ = "weather_observations"
    __table_args__ = (Index("ix_obs_loc_date", "location_id", "observation_date"),)

    observation_id: Mapped[str] = mapped_column(String(80), primary_key=True)
    location_id: Mapped[str] = mapped_column(ForeignKey("locations.location_id"), nullable=False, index=True)
    observation_date: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    rainfall_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall_3day_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    rainfall_7day_mm: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_speed_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    wind_gust_kmh: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    atmospheric_pressure_hpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    river_water_level_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_moisture: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_quality: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    location: Mapped["LocationRecord"] = relationship(back_populates="observations")


class UserAccount(Base):
    __tablename__ = "user_accounts"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="public")  # public | analyst | admin
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class AuditLogEntry(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_email: Mapped[str] = mapped_column(String(180), nullable=False, default="anonymous")
    actor_role: Mapped[str] = mapped_column(String(30), nullable=False, default="public")
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    target: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="success")
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True)


class ModelVersionRecord(Base):
    __tablename__ = "model_versions"

    version_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hazard_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    f1_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    pr_auc: Mapped[float | None] = mapped_column(Float, nullable=True)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
