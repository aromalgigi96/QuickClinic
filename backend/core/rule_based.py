from typing import Dict, List, Optional, Tuple, Any

def evaluate_crisp_rules(
    symptoms: Dict[str, Any],
    *,
    fever_c: Optional[float] = None,
    duration_days: Optional[int] = None,
) -> Tuple[int, Optional[str], List[str]]:
    """
    Crisp (binary) IF–THEN rules for clear red flags & well-known urgent patterns.
    Score mapping: Routine=1, Urgent=2, Emergency=3.
    """
    exp: List[str] = []
    dept: Optional[str] = None
    score = 1  # default Routine

    def g(key: str) -> bool:
        return bool(symptoms.get(key, False))

    temp = float(fever_c) if fever_c is not None else None
    dur = int(duration_days) if duration_days is not None else None

    def set_result(new_score: int, new_dept: Optional[str], reason: str):
        nonlocal score, dept
        if new_score > score:
            score = new_score
            if new_dept:
                dept = new_dept
        elif dept is None and new_dept:
            dept = new_dept
        exp.append(reason)

    # EMERGENCY (hard red flags) with specificity
    if g("chest_pain") and g("short_breath") and symptoms.get("spo2", 100) <= 92:
        set_result(3, "Cardiology", "Crisp: chest pain + shortness of breath + SpO₂ ≤ 92% → Emergency (possible ACS)")
    if g("slurred_speech") or g("face_droop") or g("one_sided_weakness"):
        set_result(3, "Neurology", "Crisp: focal neuro deficit → Emergency (stroke signs)")
    if g("uncontrolled_bleeding"):
        set_result(3, "ER", "Crisp: uncontrolled bleeding → Emergency")
    if g("loss_of_consciousness"):
        set_result(3, "Neurology", "Crisp: loss of consciousness → Emergency")
    if g("anaphylaxis") or (g("wheezing") and g("lip_tongue_swelling")):
        set_result(3, "ER", "Crisp: anaphylaxis → Emergency")

    if temp is not None and temp >= 40.0:
        set_result(3, "Internal Medicine", "Crisp: hyperpyrexia (fever ≥ 40.0°C) → Emergency")
    if temp is not None and temp >= 39.5 and g("short_breath"):
        set_result(3, "Pulmonology", "Crisp: very high fever + shortness of breath → Emergency")
    if g("abdominal_pain") and (g("rigidity") or g("rebound_tenderness")):
        set_result(3, "Gastroenterology", "Crisp: abdominal pain with peritonitis signs → Emergency")
    if g("blood_in_vomit") or g("black_stools"):
        set_result(3, "Gastroenterology", "Crisp: GI bleeding (hematemesis/melena) → Emergency")

    # URGENT (see in 24–48h)
    if temp is not None and temp >= 38.5 and (g("cough") or g("productive_cough")):
        set_result(2, "Pulmonology", "Crisp: fever ≥ 38.5°C + cough → Urgent (possible LRTI)")
    if dur is not None and dur >= 3 and (g("cough") or g("productive_cough")) and (temp is not None and temp >= 38.0):
        set_result(2, "Pulmonology", "Crisp: cough + fever for ≥3 days → Urgent")
    if g("chest_pain") and not g("short_breath"):
        set_result(2, "Cardiology", "Crisp: chest pain (no dyspnea) → Urgent")
    if g("abdominal_pain") and g("vomiting") and not (g("rigidity") or g("rebound_tenderness")):
        set_result(2, "Gastroenterology", "Crisp: abdominal pain + vomiting → Urgent")
    if g("severe_headache") and g("light_sensitivity"):
        set_result(2, "Neurology", "Crisp: severe headache + photophobia → Urgent")
    if g("eye_pain") and g("vision_blur"):
        set_result(2, "Ophthalmology", "Crisp: eye pain + blurred vision → Urgent")

    # ROUTINE
    if g("runny_nose") and g("sore_throat") and not g("fever"):
        set_result(1, "Family Medicine", "Crisp: URI-like symptoms without fever → Routine")
    if g("rash") and g("itching") and not g("fever"):
        set_result(1, "Dermatology", "Crisp: rash + itching, afebrile → Routine")
    if g("msk_pain") and not g("trauma"):
        set_result(1, "Orthopedics", "Crisp: musculoskeletal pain without trauma → Routine")

    if dept is None:
        dept = "Internal Medicine"

    return score, dept, exp