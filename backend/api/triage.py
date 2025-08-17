# backend/api/triage.py
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, List, Optional
from backend.core.fuzzy_rules import evaluate_triage

router = APIRouter()

class TriageRequest(BaseModel):
    age: int
    symptoms: Dict[str, bool]
    severity: Dict[str, int]
    fever_c: Optional[float] = None
    duration_days: Optional[int] = 0

class TriageResponse(BaseModel):
    triage: str
    department: str
    explanations: List[str]
    next_steps: str

@router.post("/triage/evaluate", response_model=TriageResponse)
def evaluate_triage_endpoint(payload: TriageRequest):
    return evaluate_triage(payload)
