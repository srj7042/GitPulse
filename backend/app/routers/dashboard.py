from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.schemas import OverviewMetrics
from app.security import get_current_user_id
from app.services.analytics import compute_overview_metrics, resolve_date_range

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=OverviewMetrics)
def get_overview(
    repo_id: Optional[str] = Query(default=None),
    date_preset: Optional[str] = Query(default="all"),
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    start_dt, end_dt = resolve_date_range(date_preset, start_date, end_date)
    data = compute_overview_metrics(db, user_id, repo_id=repo_id, start_dt=start_dt, end_dt=end_dt)
    return OverviewMetrics(**data)
