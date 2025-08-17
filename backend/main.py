# backend/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import health, appointments, triage

app = FastAPI(title="QuickClinic API")



app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # ← for dev, allow all
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Routers
app.include_router(triage.router)
app.include_router(appointments.router)
app.include_router(health.router)

