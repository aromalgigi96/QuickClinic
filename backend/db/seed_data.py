from sqlalchemy.orm import Session
from .session import engine
from .models import Department, Appointment
from datetime import datetime, timedelta

now = datetime.utcnow()

departments = [
    {"name": "Cardiology", "priority": 1},
    {"name": "Neurology", "priority": 2},
    {"name": "Pulmonology", "priority": 3},
    {"name": "Gastroenterology", "priority": 4},
    {"name": "Dermatology", "priority": 5},
    {"name": "Internal Medicine", "priority": 6},
    {"name": "Family Medicine", "priority": 7},
    {"name": "Orthopedics", "priority": 8},
    {"name": "Ophthalmology", "priority": 9},
    {"name": "OB/GYN", "priority": 10},
]

with Session(bind=engine) as db:
    # 1. Wipe old appointments
    deleted = db.query(Appointment).delete()
    db.commit()
    print(f"🗑️ Deleted {deleted} old appointments.")

    # 2. Insert departments if missing
    for dep in departments:
        existing = db.query(Department).filter_by(name=dep["name"]).first()
        if not existing:
            db.add(Department(**dep))
    db.commit()

    # 3. Insert 5 days of fresh slots (9, 11, 13, 15, 17)
    for dep in departments:
        for day in range(1, 6):
            date_base = now.date() + timedelta(days=day)
            for hour in [9, 11, 13, 15, 17]:
                slot_time = datetime.combine(date_base, datetime.min.time()) + timedelta(hours=hour)
                db.add(Appointment(department=dep["name"], slot_time=slot_time, is_booked=False))

    db.commit()

print("✅ Departments and fresh appointments seeded successfully.")
