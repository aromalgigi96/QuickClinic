from typing import Dict, List, Any
import numpy as np
import skfuzzy as fuzz
from .rule_based import evaluate_crisp_rules

TRI_SCORE_TO_LABEL = {1: "Routine", 2: "Urgent", 3: "Emergency"}

DEPT_PRIORITY = {
    "ER": 0,
    "Cardiology": 1,
    "Neurology": 2,
    "Pulmonology": 3,
    "Gastroenterology": 4,
    "Dermatology": 5,
    "Internal Medicine": 6,
    "Family Medicine": 7,
    "Orthopedics": 8,
    "Ophthalmology": 9,
    "OB/GYN": 10,
}

def _as_dict_payload(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return {
        "age": getattr(payload, "age", None),
        "symptoms": getattr(payload, "symptoms", {}) or {},
        "severity": getattr(payload, "severity", {}) or {},
        "fever_c": getattr(payload, "fever_c", None),
        "duration_days": getattr(payload, "duration_days", None),
    }

def _pick_department(candidates: List[str]) -> str:
    if not candidates:
        return "Internal Medicine"
    return sorted(candidates, key=lambda d: DEPT_PRIORITY.get(d, 999))[0]

def _label_from_defuzz(v: float) -> str:
    if v >= 7.5:
        return "Emergency"
    if v >= 3.5:
        return "Urgent"
    return "Routine"

def _score_from_label(label: str) -> int:
    for s, l in TRI_SCORE_TO_LABEL.items():
        if l == label:
            return s
    return 1

def evaluate_triage(payload: Any) -> Dict[str, Any]:
    data = _as_dict_payload(payload)
    age: int = int(data.get("age") or 0) if data.get("age") is not None else 0
    symptoms: Dict[str, Any] = data.get("symptoms", {}) or {}
    severity: Dict[str, Any] = data.get("severity", {}) or {}
    fever_c: float = float(data.get("fever_c") or 0.0) if data.get("fever_c") is not None else 0.0
    duration_days: int = int(data.get("duration_days") or 0) if data.get("duration_days") is not None else 0

    # Fuzzy universes & memberships with refined ranges
    x_pain = np.arange(0, 11, 1)
    x_headache = np.arange(0, 11, 1)
    x_fever = np.arange(36, 42.5, 0.5)
    x_fatigue = np.arange(0, 11, 1)
    x_vomit = np.arange(0, 11, 1)
    x_abdpain = np.arange(0, 11, 1)
    x_duration = np.arange(0, 61, 1)
    x_triage = np.arange(0, 11, 1)

    # Refined membership functions
    pain_mild = fuzz.trapmf(x_pain, [0, 0, 2, 4])
    pain_mod = fuzz.trapmf(x_pain, [2, 4, 6, 8])
    pain_sev = fuzz.trapmf(x_pain, [6, 8, 10, 10])

    h_mild = fuzz.trapmf(x_headache, [0, 0, 2, 4])
    h_mod = fuzz.trapmf(x_headache, [2, 4, 6, 8])
    h_sev = fuzz.trapmf(x_headache, [6, 8, 10, 10])

    fever_low = fuzz.trapmf(x_fever, [36, 36.8, 37.5, 38.0])
    fever_mod = fuzz.trapmf(x_fever, [37.5, 38.0, 39.0, 39.5])
    fever_high = fuzz.trapmf(x_fever, [39.0, 40.0, 42.0, 42.0])

    fatigue_mild = fuzz.trapmf(x_fatigue, [0, 0, 2, 4])
    fatigue_mod = fuzz.trapmf(x_fatigue, [2, 4, 6, 8])
    fatigue_high = fuzz.trapmf(x_fatigue, [6, 8, 10, 10])

    vomit_low = fuzz.trapmf(x_vomit, [0, 0, 2, 4])
    vomit_mod = fuzz.trapmf(x_vomit, [2, 4, 6, 8])
    vomit_high = fuzz.trapmf(x_vomit, [6, 8, 10, 10])

    abd_mild = fuzz.trapmf(x_abdpain, [0, 0, 2, 4])
    abd_mod = fuzz.trapmf(x_abdpain, [2, 4, 6, 8])
    abd_sev = fuzz.trapmf(x_abdpain, [6, 8, 10, 10])

    dur_acute = fuzz.trapmf(x_duration, [0, 0, 1, 3])
    dur_subacute = fuzz.trapmf(x_duration, [2, 7, 14, 21])
    dur_prolonged = fuzz.trapmf(x_duration, [14, 30, 60, 60])

    tri_routine = fuzz.trapmf(x_triage, [0, 0, 3, 5])
    tri_urgent = fuzz.trapmf(x_triage, [3, 5, 7, 9])
    tri_emerg = fuzz.trapmf(x_triage, [7, 9, 10, 10])

    # Age-specific fuzzy sets
    x_age = np.arange(0, 100, 1)
    age_pediatric = fuzz.trapmf(x_age, [0, 0, 5, 12])
    age_adult = fuzz.trapmf(x_age, [12, 18, 65, 75])
    age_geriatric = fuzz.trapmf(x_age, [65, 75, 100, 100])

    # Fuzzify inputs
    pain_val = float(severity.get("pain", severity.get("chest_pain", 0)) or 0)
    headache_val = float(severity.get("headache", severity.get("severe_headache", 0)) or 0)
    fatigue_val = float(severity.get("fatigue", 0) or 0)
    abd_val = float(severity.get("abdominal_pain", 0) or (10 if symptoms.get("abdominal_pain") else 0))
    vomit_val = float(severity.get("vomiting", 0) or (10 if symptoms.get("vomiting") else 0))

    pain_is_mild = fuzz.interp_membership(x_pain, pain_mild, pain_val)
    pain_is_mod = fuzz.interp_membership(x_pain, pain_mod, pain_val)
    pain_is_sev = fuzz.interp_membership(x_pain, pain_sev, pain_val)

    h_is_mild = fuzz.interp_membership(x_headache, h_mild, headache_val)
    h_is_mod = fuzz.interp_membership(x_headache, h_mod, headache_val)
    h_is_sev = fuzz.interp_membership(x_headache, h_sev, headache_val)

    fever_is_low = fuzz.interp_membership(x_fever, fever_low, fever_c)
    fever_is_mod = fuzz.interp_membership(x_fever, fever_mod, fever_c)
    fever_is_high = fuzz.interp_membership(x_fever, fever_high, fever_c)

    fatigue_is_mild = fuzz.interp_membership(x_fatigue, fatigue_mild, fatigue_val)
    fatigue_is_mod = fuzz.interp_membership(x_fatigue, fatigue_mod, fatigue_val)
    fatigue_is_high = fuzz.interp_membership(x_fatigue, fatigue_high, fatigue_val)

    vomit_is_low = fuzz.interp_membership(x_vomit, vomit_low, vomit_val)
    vomit_is_mod = fuzz.interp_membership(x_vomit, vomit_mod, vomit_val)
    vomit_is_high = fuzz.interp_membership(x_vomit, vomit_high, vomit_val)

    abd_is_mild = fuzz.interp_membership(x_abdpain, abd_mild, abd_val)
    abd_is_mod = fuzz.interp_membership(x_abdpain, abd_mod, abd_val)
    abd_is_sev = fuzz.interp_membership(x_abdpain, abd_sev, abd_val)

    dur_is_acute = fuzz.interp_membership(x_duration, dur_acute, duration_days)
    dur_is_subacute = fuzz.interp_membership(x_duration, dur_subacute, duration_days)
    dur_is_prolonged = fuzz.interp_membership(x_duration, dur_prolonged, duration_days)

    age_is_pediatric = fuzz.interp_membership(x_age, age_pediatric, age)
    age_is_adult = fuzz.interp_membership(x_age, age_adult, age)
    age_is_geriatric = fuzz.interp_membership(x_age, age_geriatric, age)

    chest_pain_present = bool(symptoms.get("chest_pain", False))
    short_breath_present = bool(symptoms.get("short_breath", False))
    cough_present = bool(symptoms.get("cough", False) or symptoms.get("productive_cough", False))
    rash_present = bool(symptoms.get("rash", False))

    # FUZZY RULES with weights
    fired_explanations: List[str] = []
    rule_weights = {"Emergency": 1.0, "Urgent": 0.7, "Routine": 0.3}

    # Weighted rules
    r1 = np.fmin(min(pain_is_sev, fever_is_high), tri_emerg) * rule_weights["Emergency"]
    if np.max(r1) > 0: fired_explanations.append("Fuzzy: pain=severe AND fever=high → Emergency (weight=1.0)")

    r2_strength = max(min(pain_is_mod, fever_is_low), min(pain_is_mod, fever_is_mod))
    r2 = np.fmin(r2_strength, tri_urgent) * rule_weights["Urgent"]
    if r2_strength > 0: fired_explanations.append("Fuzzy: pain=moderate AND (fever=low|moderate) → Urgent (weight=0.7)")

    r3_strength = min(fever_is_low, dur_is_acute, fatigue_is_mild)
    r3 = np.fmin(r3_strength, tri_routine) * rule_weights["Routine"]
    if r3_strength > 0: fired_explanations.append("Fuzzy: fever=low AND duration=acute AND fatigue=mild → Routine (weight=0.3)")

    r4_strength = min(fatigue_is_high, vomit_is_high)
    r4 = np.fmin(r4_strength, tri_emerg) * rule_weights["Emergency"]
    if r4_strength > 0: fired_explanations.append("Fuzzy: fatigue=high AND vomiting=high → Emergency (weight=1.0)")

    r5_strength = min(fatigue_is_mod, vomit_is_mod)
    r5 = np.fmin(r5_strength, tri_urgent) * rule_weights["Urgent"]
    if r5_strength > 0: fired_explanations.append("Fuzzy: fatigue=moderate AND vomiting=moderate → Urgent (weight=0.7)")

    r6_strength = min(pain_is_mod, dur_is_subacute) if chest_pain_present else 0.0
    r6 = np.fmin(r6_strength, tri_urgent) * rule_weights["Urgent"]
    if r6_strength > 0: fired_explanations.append("Fuzzy: chest_pain & pain=moderate & duration=subacute → Urgent (Cardiology) (weight=0.7)")

    r6a_strength = pain_is_sev if (chest_pain_present and not short_breath_present) else 0.0
    r6a = np.fmin(r6a_strength, tri_urgent) * rule_weights["Urgent"]
    if r6a_strength > 0: fired_explanations.append("Fuzzy: chest_pain present & pain=severe (no dyspnea) → Urgent (weight=0.7)")

    rH_strength = min(h_is_sev, dur_is_subacute)
    rH = np.fmin(rH_strength, tri_urgent) * rule_weights["Urgent"]
    if rH_strength > 0: fired_explanations.append("Fuzzy: headache=severe & duration=subacute → Urgent (Neurology) (weight=0.7)")

    rA1_strength = min(abd_is_sev, vomit_is_high)
    rA1 = np.fmin(rA1_strength, tri_emerg) * rule_weights["Emergency"]
    if rA1_strength > 0: fired_explanations.append("Fuzzy: abdominal_pain=severe & vomiting=high → Emergency (weight=1.0)")

    rA2_strength = min(abd_is_mod, dur_is_subacute)
    rA2 = np.fmin(rA2_strength, tri_urgent) * rule_weights["Urgent"]
    if rA2_strength > 0: fired_explanations.append("Fuzzy: abdominal_pain=moderate & duration=subacute → Urgent (weight=0.7)")

    rF_strength = min(fever_is_high, dur_is_subacute)
    rF = np.fmin(rF_strength, tri_urgent) * rule_weights["Urgent"]
    if rF_strength > 0: fired_explanations.append("Fuzzy: fever=high & duration=subacute → Urgent (weight=0.7)")

    r7_strength = min(fever_is_high, 1.0) if rash_present else 0.0
    r7 = np.fmin(r7_strength, tri_urgent) * rule_weights["Urgent"]
    if r7_strength > 0: fired_explanations.append("Fuzzy: rash present AND fever=high → Urgent (weight=0.7)")

    # Dynamic duration impact
    dur_factor = 1.0 + (dur_is_prolonged * 0.5 if (pain_is_mod > 0.5 or fatigue_is_mod > 0.5 or fever_is_mod > 0.5) else 0.0)
    aggregated = np.fmax.reduce([r1, r2, r3, r4, r5, r6, r6a, rH, rA1, rA2, rF, r7]) * dur_factor

    # Defuzzify
    try:
        tri_value = fuzz.defuzz(x_triage, aggregated, "centroid")
    except Exception:
        tri_value = 0.0

    fuzzy_label = _label_from_defuzz(tri_value)
    fuzzy_score = _score_from_label(fuzzy_label)

    # CRISP engine with conflict resolution
    crisp_score, crisp_dept, crisp_exps = evaluate_crisp_rules(
        symptoms, fever_c=fever_c, duration_days=duration_days
    )

    # Escalations with age-specific logic
    escalation_notes: List[str] = []

    def bump(score: int) -> int:
        return min(3, score + 1)

    if age_is_pediatric > 0.5 and fever_is_high > 0.5:
        fuzzy_score = bump(fuzzy_score)
        escalation_notes.append("Escalation: pediatric age with high fever → +1 triage")

    if age_is_geriatric > 0.5 and (symptoms.get("chest_pain", False) or symptoms.get("short_breath", False)):
        crisp_score = 3
        escalation_notes.append("Escalation: geriatric age with chest pain/short breath → Emergency")

    if symptoms.get("pregnant", False) and (symptoms.get("abdominal_pain", False) or symptoms.get("vaginal_bleeding", False)):
        crisp_score = 3
        crisp_exps.append("Escalation: pregnancy + abdominal pain/bleeding → Emergency (OB/GYN)")

    if symptoms.get("immunocompromised", False) and (fever_is_mod > 0.5 or fever_is_high > 0.3):
        fuzzy_score = bump(fuzzy_score)
        escalation_notes.append("Escalation: immunocompromised with fever → +1 triage")

    if dur_is_prolonged > 0.5 and (pain_is_mod > 0.5 or fatigue_is_mod > 0.5 or fever_is_mod > 0.5):
        fuzzy_score = bump(fuzzy_score)
        escalation_notes.append("Escalation: symptoms prolonged → +1 triage")

    try:
        hr = float(symptoms.get("heart_rate", 0) or 0)
        if hr > 100 and fever_is_high > 0.5:
            fuzzy_score = bump(fuzzy_score)
            escalation_notes.append("Escalation: tachycardia + high fever → +1 triage")
    except Exception:
        pass

    # Conflict resolution: prioritize crisp over fuzzy for emergencies
    final_score = crisp_score if crisp_score > fuzzy_score else max(fuzzy_score, crisp_score)
    final_label = TRI_SCORE_TO_LABEL[final_score]

    dept_candidates: List[str] = []
    if crisp_dept:
        dept_candidates.append(crisp_dept)

    if chest_pain_present:
        dept_candidates.append("Cardiology")
    if short_breath_present or cough_present:
        dept_candidates.append("Pulmonology")
    if bool(symptoms.get("severe_headache", False)) or bool(symptoms.get("slurred_speech", False)) or bool(symptoms.get("face_droop", False)):
        dept_candidates.append("Neurology")
    if rash_present:
        dept_candidates.append("Dermatology")
    if bool(symptoms.get("abdominal_pain", False)) or bool(symptoms.get("vomiting", False)):
        dept_candidates.append("Gastroenterology")
    if bool(symptoms.get("eye_pain", False)) or bool(symptoms.get("vision_blur", False)):
        dept_candidates.append("Ophthalmology")

    if not dept_candidates:
        dept_candidates.append("Internal Medicine")

    department = _pick_department(dept_candidates)

    next_steps_map = {
        "Routine": "You can book a regular appointment.",
        "Urgent": "Please book an appointment within 24–48 hours.",
        "Emergency": "Please proceed to the nearest Emergency Room immediately.",
    }

    explanations: List[str] = []
    explanations += fired_explanations
    explanations += crisp_exps
    explanations += escalation_notes

    seen = set()
    explanations = [e for e in explanations if not (e in seen or seen.add(e))]

    return {
        "triage": final_label,
        "department": department,
        "explanations": explanations or ["No specific rules fired; defaulted to Internal Medicine."],
        "next_steps": next_steps_map[final_label],
    }