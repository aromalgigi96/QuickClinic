from backend.db.session import SessionLocal
from .db import models

db = SessionLocal()
rows = db.query(models.Appointment).filter(
    models.Appointment.department == "Cardiology"
).limit(10).all()

for r in rows:
    print(r.id, r.department, r.slot_time, r.is_booked)

db.close()
