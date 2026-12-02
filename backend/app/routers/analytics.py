from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.security import get_current_user_id
from app.services.analytics import compute_analytics, resolve_date_range

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("")
def get_analytics(
    repo_id: Optional[str] = Query(default=None),
    date_preset: Optional[str] = Query(default="all"),
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    start_dt, end_dt = resolve_date_range(date_preset, start_date, end_date)
    return compute_analytics(db, user_id, repo_id=repo_id, start_dt=start_dt, end_dt=end_dt)
