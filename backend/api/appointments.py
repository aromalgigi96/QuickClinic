# backend/api/appointments.py
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from datetime import datetime, timedelta, timezone
from typing import Optional, List
import json

from backend.db.session import get_db
from backend.db.models import Appointment, AuditLog, Department

router = APIRouter()

# --- helpers ---
def utcnow():
    # store & compare in UTC only (avoids "past" vs "future" confusion)
    return datetime.now(timezone.utc).replace(tzinfo=None)

# -------------------------------
# Departments list (for dropdowns)
# -------------------------------
@router.get("/appointments/departments", response_model=List[str])
def list_departments(db: Session = Depends(get_db)):
    names = db.query(Department.name).order_by(Department.priority.asc(), Department.name.asc()).all()
    return [n[0] for n in names]

# -------------------------------
# All upcoming (optionally filter by department)
# -------------------------------
@router.get("/appointments/all")
def get_all_appointments(
    department: Optional[str] = Query(None, description="Filter by department"),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    now = utcnow()
    q = db.query(Appointment).filter(
        Appointment.is_booked == False,
        Appointment.slot_time >= now,
    )
    if department:
        q = q.filter(Appointment.department == department)

    appts = q.order_by(Appointment.slot_time.asc()).limit(limit).all()
    return [{"id": a.id, "department": a.department, "slot_time": a.slot_time} for a in appts]

# -------------------------------
# Next N available for a department (default 5)
# -------------------------------
@router.get("/appointments/next")
def get_next_appointments(
    department: str = Query(..., description="Department name, e.g., Cardiology"),
    limit: int = Query(5, ge=1, le=50),
    horizon_hours: int = Query(72, ge=1, le=24 * 14),
    db: Session = Depends(get_db),
):
    now = utcnow()
    horizon = now + timedelta(hours=horizon_hours)

    stmt = (
        select(Appointment)
        .where(
            Appointment.department == department,
            Appointment.is_booked == False,
            Appointment.slot_time >= now,
            Appointment.slot_time <= horizon,
        )
        .order_by(Appointment.slot_time.asc())
        .limit(limit)
    )
    results = db.scalars(stmt).all()
    return [
        {"appointment_id": a.id, "department": a.department, "slot_time": a.slot_time}
        for a in results
    ]

# -------------------------------
# Book a slot: delete row after booking (your request)
# -------------------------------
@router.post("/appointments/book")
def book_appointment(
    appointment_id: int = Query(..., description="ID from /appointments/all or appointment_id from /appointments/next"),
    patient_name: str = Query(...),
    patient_age: int = Query(..., ge=0),
    expected_department: Optional[str] = Query(
        None, description="Reject if it doesn't match the slot's department."
    ),
    db: Session = Depends(get_db),
):
    # NOTE: with_for_update() is a no-op on SQLite; fine elsewhere
    appt = db.query(Appointment).filter_by(id=appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.is_booked:
        raise HTTPException(status_code=409, detail="Slot already booked")
    if expected_department and expected_department != appt.department:
        raise HTTPException(
            status_code=400,
            detail=f"Selected slot is in '{appt.department}', expected '{expected_department}'.",
        )

    # log before deletion so we still have the details
    log = AuditLog(
        event="BOOKED",
        meta_json=json.dumps(
            {
                "appointment_id": appt.id,
                "booked_by": patient_name,
                "patient_age": patient_age,
                "department": appt.department,
                "slot_time": appt.slot_time.isoformat(),
            }
        ),
    )
    db.add(log)

    # DELETE the slot from availability (simple model you asked for)
    db.delete(appt)
    db.commit()

    return {
        "confirmation_id": appointment_id,
        "message": "Booking confirmed! Slot removed from availability.",
        "department": log.meta_json and json.loads(log.meta_json)["department"],
        "slot_time": log.meta_json and json.loads(log.meta_json)["slot_time"],
    }

# -------------------------------
# Housekeeping: purge helpers
# -------------------------------
@router.delete("/appointments/purge/past")
def purge_past_slots(db: Session = Depends(get_db)):
    """Remove any past slots so dropdown stays fresh."""
    now = utcnow()
    deleted = db.query(Appointment).filter(Appointment.slot_time < now).delete()
    db.commit()
    return {"deleted": deleted}

@router.delete("/appointments/purge/booked")
def purge_booked_slots(db: Session = Depends(get_db)):
    """If you ever mark is_booked=1 again, this removes those rows."""
    deleted = db.query(Appointment).filter(Appointment.is_booked == True).delete()
    db.commit()
    return {"deleted": deleted}
