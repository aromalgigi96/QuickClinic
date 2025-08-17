#backend/api/health.py

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db.session import get_db
from ..db.models import Appointment

router = APIRouter()

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    # Just fetch one department to prove DB is connected
    dep = db.query(Department).first()
    return {
        "status": "ok",
        "sample_department": dep.name if dep else "none"
    }
