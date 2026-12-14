"""Role-protected administrative API routes."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import require_admin
from app.ml.predictor import model_registry
from app.models.db_models import AuditLogEntry, LocationRecord, UserAccount
from app.repositories.data_repository import record_audit_log, seed_database_from_csv, sync_model_versions
from app.services.data_validator import validate_dataframe

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 50,
    admin: dict[str, Any] = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = db.scalars(select(AuditLogEntry).order_by(AuditLogEntry.created_at.desc()).limit(min(limit, 200))).all()
    return [
        {
            "id": r.id,
            "actor_email": r.actor_email,
            "actor_role": r.actor_role,
            "action": r.action,
            "target": r.target,
            "status": r.status,
            "detail": r.detail,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/users")
def list_users(
    admin: dict[str, Any] = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    users = db.scalars(select(UserAccount).order_by(UserAccount.created_at)).all()
    return [
        {
            "user_id": u.user_id,
            "email": u.email,
            "display_name": u.display_name,
            "role": u.role,
            "preferred_language": u.preferred_language,
        }
        for u in users
    ]


@router.post("/datasets/upload")
async def upload_and_validate_csv(
    dataset_type: str = Form(...),
    apply_to_db: bool = Form(default=False),
    file: UploadFile = File(...),
    admin: dict[str, Any] = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only .csv files are accepted.")

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="CSV exceeds 5 MB upload limit.")

    try:
        df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to parse CSV: {exc}") from exc

    known_ids = set(db.scalars(select(LocationRecord.location_id)).all())
    report = validate_dataframe(df, dataset_type=dataset_type, known_location_ids=known_ids)

    if apply_to_db and report.valid:
        target_path = settings.DATA_DIR / f"{dataset_type}.csv"
        existing = pd.read_csv(target_path) if target_path.exists() else pd.DataFrame()
        pk = {
            "locations": "location_id",
            "historical_events": "event_id",
            "weather_observations": "observation_id",
        }[dataset_type]
        merged = pd.concat([existing, df], ignore_index=True).drop_duplicates(subset=[pk], keep="last")
        merged.to_csv(target_path, index=False)
        seed_database_from_csv(db, force_reload=True)

    record_audit_log(
        db,
        action="dataset_upload_validate",
        target=f"{dataset_type}:{file.filename}",
        actor_email=admin.get("email", "admin"),
        actor_role=admin.get("role", "admin"),
        status="success" if report.valid else "rejected",
        detail=f"rows={report.row_count}, valid={report.valid}, applied={apply_to_db and report.valid}",
    )
    return {"validation": report.to_dict(), "applied": bool(apply_to_db and report.valid)}


@router.post("/models/retrain")
def retrain_models(
    admin: dict[str, Any] = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    script_path = settings.ML_DIR / "training" / "train_and_backtest.py"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Training pipeline script not found.")

    proc = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(settings.DATA_DIR.parent),
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        record_audit_log(
            db,
            action="model_retrain",
            target="all_hazards",
            actor_email=admin.get("email", "admin"),
            actor_role="admin",
            status="failed",
            detail=proc.stderr[:500],
        )
        raise HTTPException(status_code=500, detail="Model retraining failed. Inspect server logs.")

    model_registry.reload()
    metrics_path = settings.ML_DIR / "evaluation" / "model_metrics.json"
    if metrics_path.exists():
        sync_model_versions(db, json.loads(metrics_path.read_text(encoding="utf-8")))

    record_audit_log(
        db,
        action="model_retrain",
        target="all_hazards",
        actor_email=admin.get("email", "admin"),
        actor_role="admin",
        status="success",
        detail="Retrained hazard pipelines and reloaded artifacts.",
    )
    return {"status": "retrained", "message": "Models retrained and evaluation artifacts updated."}
