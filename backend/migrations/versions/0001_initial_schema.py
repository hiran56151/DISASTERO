"""Initial DISASTERO database schema.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-14
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "locations",
        sa.Column("location_id", sa.String(length=64), primary_key=True),
        sa.Column("location_name", sa.String(length=160), nullable=False),
        sa.Column("district", sa.String(length=120), nullable=False),
        sa.Column("state", sa.String(length=120), nullable=False),
        sa.Column("country", sa.String(length=80), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("elevation_m", sa.Float(), nullable=True),
        sa.Column("distance_to_river_km", sa.Float(), nullable=True),
        sa.Column("distance_to_coast_km", sa.Float(), nullable=True),
        sa.Column("population", sa.Integer(), nullable=True),
        sa.Column("population_density", sa.Float(), nullable=True),
        sa.Column("drainage_capacity", sa.Float(), nullable=True),
        sa.Column("infrastructure_vulnerability", sa.Float(), nullable=True),
        sa.Column("shelter_count", sa.Integer(), nullable=True),
        sa.Column("hospital_count", sa.Integer(), nullable=True),
        sa.Column("vulnerability_index", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "historical_events",
        sa.Column("event_id", sa.String(length=80), primary_key=True),
        sa.Column("location_id", sa.String(length=64), sa.ForeignKey("locations.location_id"), nullable=False),
        sa.Column("event_date", sa.String(length=20), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=30), nullable=False),
        sa.Column("severity_score", sa.Float(), nullable=False),
        sa.Column("affected_population", sa.Integer(), nullable=True),
        sa.Column("damage_estimate", sa.Float(), nullable=True),
        sa.Column("duration_days", sa.Integer(), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.Column("source_url", sa.String(length=512), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("data_quality", sa.Float(), nullable=False),
    )
    op.create_table(
        "weather_observations",
        sa.Column("observation_id", sa.String(length=80), primary_key=True),
        sa.Column("location_id", sa.String(length=64), sa.ForeignKey("locations.location_id"), nullable=False),
        sa.Column("observation_date", sa.String(length=20), nullable=False),
        sa.Column("rainfall_mm", sa.Float(), nullable=True),
        sa.Column("rainfall_3day_mm", sa.Float(), nullable=True),
        sa.Column("rainfall_7day_mm", sa.Float(), nullable=True),
        sa.Column("wind_speed_kmh", sa.Float(), nullable=True),
        sa.Column("wind_gust_kmh", sa.Float(), nullable=True),
        sa.Column("temperature_c", sa.Float(), nullable=True),
        sa.Column("humidity_percent", sa.Float(), nullable=True),
        sa.Column("atmospheric_pressure_hpa", sa.Float(), nullable=True),
        sa.Column("river_water_level_m", sa.Float(), nullable=True),
        sa.Column("soil_moisture", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False),
        sa.Column("data_quality", sa.Float(), nullable=False),
    )
    op.create_table(
        "user_accounts",
        sa.Column("user_id", sa.String(length=64), primary_key=True),
        sa.Column("email", sa.String(length=180), unique=True, nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("preferred_language", sa.String(length=10), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("actor_email", sa.String(length=180), nullable=False),
        sa.Column("actor_role", sa.String(length=30), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("target", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_table(
        "model_versions",
        sa.Column("version_id", sa.String(length=64), primary_key=True),
        sa.Column("hazard_type", sa.String(length=50), nullable=False),
        sa.Column("algorithm", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("f1_score", sa.Float(), nullable=True),
        sa.Column("pr_auc", sa.Float(), nullable=True),
        sa.Column("trained_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("model_versions")
    op.drop_table("audit_logs")
    op.drop_table("user_accounts")
    op.drop_table("weather_observations")
    op.drop_table("historical_events")
    op.drop_table("locations")
