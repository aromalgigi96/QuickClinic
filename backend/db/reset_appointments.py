from sqlalchemy.orm import Session
from .session import engine
from .models import Appointment, Department
from datetime import datetime, timedelta

now = datetime.utcnow()

with Session(bind=engine) as db:
    # 1. Clear all appointments
    deleted = db.query(Appointment).delete()
    db.commit()
    print(f"🗑️ Deleted {deleted} old appointments.")

    # 2. Re-seed fresh slots for each department
    departments = db.query(Department).all()
    for dep in departments:
        for day in range(1, 6):  # next 5 days
            date_base = now.date() + timedelta(days=day)
            hours = [9, 11, 13, 15, 17]  # clinic hours
            for h in hours:
                slot_time = datetime.combine(date_base, datetime.min.time()) + timedelta(hours=h)
                db.add(
                    Appointment(
                        department=dep.name,
                        slot_time=slot_time,
                        is_booked=False,
                    )
                )

    db.commit()
    print("✅ Fresh appointments seeded successfully.")
