import { useState } from "react";
import "./App.css";
import Booking from "./components/Booking";

function ValueBadge({ children }) {
  return <span className="value-badge">{children}</span>;
}

function SliderRow({
  label,
  name,
  value,
  onChange,
  min = 0,
  max = 10,
  step = 1,
  className = "",
}) {
  const v = Number(value);
  const pctRaw = ((v - min) / (max - min)) * 100;
  const pct = Number.isFinite(pctRaw) ? Math.min(100, Math.max(0, pctRaw)) : 0;

  return (
    <div className={`field ${className}`}>
      <label htmlFor={name}>
        {label} <ValueBadge>{value}</ValueBadge>
      </label>
      <input
        id={name}
        name={name}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={onChange}
        style={{ "--sx": `${pct}%` }}
        aria-valuemin={min}
        aria-valuemax={max}
        aria-valuenow={v}
      />
    </div>
  );
}

function CheckboxRow({ label, name, checked, onChange, className = "" }) {
  return (
    <div className={`field checkbox-row ${className}`}>
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        name={name}
        type="checkbox"
        checked={checked}
        onChange={onChange}
      />
    </div>
  );
}

function NumberRow({
  label,
  name,
  value,
  onChange,
  min,
  max,
  step,
  placeholder,
  className = "",
}) {
  return (
    <div className={`field ${className}`}>
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        name={name}
        type="number"
        value={value}
        onChange={onChange}
        min={min}
        max={max}
        step={step}
        placeholder={placeholder}
      />
    </div>
  );
}

function TextRow({ label, name, value, onChange, placeholder, className = "" }) {
  return (
    <div className={`field ${className}`}>
      <label htmlFor={name}>{label}</label>
      <input
        id={name}
        name={name}
        type="text"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
      />
    </div>
  );
}

export default function App() {
  const [activeTab, setActiveTab] = useState("triage");
  const [prefillBooking, setPrefillBooking] = useState(null);

  // Intake form state
  const [form, setForm] = useState({
    patient_name: "",
    patient_age: "",

    // cardio-resp
    chest_pain: 0,
    cough: 0,

    // neuro
    headache: 0,
    light_sensitivity: false,
    dizziness: 0,

    // fever / duration
    fever_c: 36.5,
    duration_days: 0,

    // GI
    abdominal_pain: 0,
    vomiting: 0,

    // skin
    rash: false,

    // eye
    eye_pain: false,
    vision_blur: false,

    // ortho
    joint_pain: 0,

    // context
    pregnant: false,
  });

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    const { name, type, value, checked } = e.target;
    setForm((prev) => ({ ...prev, [name]: type === "checkbox" ? checked : value }));
  };

  const triageBadgeClass = (t) =>
    t === "Emergency" ? "badge emergency" : t === "Urgent" ? "badge urgent" : "badge routine";

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const symptoms = {
        chest_pain: Number(form.chest_pain) > 0,
        cough: Number(form.cough) > 0,

        dizziness: Number(form.dizziness) > 0,
        light_sensitivity: !!form.light_sensitivity,

        abdominal_pain: Number(form.abdominal_pain) > 0,
        vomiting: Number(form.vomiting) > 0,

        rash: !!form.rash,

        eye_pain: !!form.eye_pain,
        vision_blur: !!form.vision_blur,

        joint_pain: Number(form.joint_pain) > 0,

        pregnant: !!form.pregnant,

        severe_headache: Number(form.headache) >= 7,
      };

      const severity = {
        chest_pain: Number(form.chest_pain),
        cough: Number(form.cough),
        dizziness: Number(form.dizziness),
        headache: Number(form.headache),
        abdominal_pain: Number(form.abdominal_pain),
        vomiting: Number(form.vomiting),
        joint_pain: Number(form.joint_pain),
      };

      const payload = {
        age: Number(form.patient_age || 0),
        symptoms,
        severity,
        fever_c: Number(form.fever_c || 0),
        duration_days: Number(form.duration_days || 0),
      };

      const response = await fetch("http://127.0.0.1:8000/triage/evaluate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json();
      setResult(data);
    } catch (err) {
      console.error("Error:", err);
      setResult({ error: "API request failed" });
    }
    setLoading(false);
  };

  return (
    <div className="container">
      <header className="header">
        <div className="logo">🏥</div>
        <div>
          <h1>QuickClinic</h1>
          <p className="subtitle">Triage & Appointment Assistant</p>
        </div>
      </header>

      <nav className="tabs">
        <button className={activeTab === "triage" ? "tab active" : "tab"} onClick={() => setActiveTab("triage")}>
          Triage
        </button>
        <button className={activeTab === "booking" ? "tab active" : "tab"} onClick={() => setActiveTab("booking")}>
          Booking
        </button>
      </nav>

      {/* --- TRIAGE PAGE --- */}
      {activeTab === "triage" && (
        <section className="card">
          <div className="card-header">
            <h2>Patient Intake</h2>
            <p className="disclaimer">This tool provides navigation/triage guidance only — not a diagnosis.</p>
          </div>

          {/* FORM */}
          <form onSubmit={handleSubmit} className="stack">
            {/* Row: Name + Age */}
            <div className="row">
              <TextRow
                label="Patient Name"
                name="patient_name"
                value={form.patient_name}
                onChange={handleChange}
                placeholder="e.g., John Doe"
              />
              <NumberRow
                label="Patient Age"
                name="patient_age"
                value={form.patient_age}
                onChange={handleChange}
                min={0}
                max={120}
                placeholder="e.g., 34"
              />
            </div>

            {/* Chest Pain + Cough */}
            <div className="row">
              <SliderRow
                label="Chest Pain (0–10)"
                name="chest_pain"
                value={form.chest_pain}
                onChange={handleChange}
              />
              <SliderRow
                label="Cough (0–10)"
                name="cough"
                value={form.cough}
                onChange={handleChange}
              />
            </div>

            {/* Fever + Duration */}
            <div className="row">
              <SliderRow
                label="Fever (°C)"
                name="fever_c"
                value={form.fever_c}
                onChange={handleChange}
                min={35}
                max={42}
                step={0.1}
              />
              <SliderRow
                label="Duration (days)"
                name="duration_days"
                value={form.duration_days}
                onChange={handleChange}
                min={0}
                max={60}
                step={1}
              />
            </div>

            {/* Headache + Dizziness */}
            <div className="row">
              <SliderRow
                label="Headache (0–10)"
                name="headache"
                value={form.headache}
                onChange={handleChange}
              />
              <SliderRow
                label="Dizziness (0–10)"
                name="dizziness"
                value={form.dizziness}
                onChange={handleChange}
              />
            </div>

            {/* Abdominal Pain + Vomiting */}
            <div className="row">
              <SliderRow
                label="Abdominal Pain (0–10)"
                name="abdominal_pain"
                value={form.abdominal_pain}
                onChange={handleChange}
              />
              <SliderRow
                label="Vomiting (0–10)"
                name="vomiting"
                value={form.vomiting}
                onChange={handleChange}
              />
            </div>

            {/* Rash + Eye Pain */}
            <div className="row">
              <CheckboxRow label="Rash" name="rash" checked={form.rash} onChange={handleChange} />
              <CheckboxRow label="Eye Pain" name="eye_pain" checked={form.eye_pain} onChange={handleChange} />
            </div>

            {/* Blurred Vision + Joint Pain */}
            <div className="row">
              <CheckboxRow label="Blurred Vision" name="vision_blur" checked={form.vision_blur} onChange={handleChange} />
              <SliderRow
                label="Joint Pain (0–10)"
                name="joint_pain"
                value={form.joint_pain}
                onChange={handleChange}
              />
            </div>

            {/* Pregnant */}
            <div className="row">
              <CheckboxRow className="span-2" label="Pregnant" name="pregnant" checked={form.pregnant} onChange={handleChange} />
            </div>

            <div className="actions">
              <button type="submit" className="btn" disabled={loading}>
                {loading ? "Evaluating..." : "Get Triage"}
              </button>
            </div>
          </form>

          {/* RESULT */}
          <div className="result-card">
            <h3>Result</h3>
            {!result && <p className="muted">Fill the form and submit to see triage.</p>}
            {result && (
              <>
                {result.error ? (
                  <p className="error">{result.error}</p>
                ) : (
                  <div className="result">
                    <div className="r-row">
                      <span className="label">Urgency</span>
                      <span className={triageBadgeClass(result.triage)}>{result.triage}</span>
                    </div>
                    <div className="r-row">
                      <span className="label">Department</span>
                      <span className="value">{result.department}</span>
                    </div>
                    <div className="r-row">
                      <span className="label">Next Steps</span>
                      <span className="value">{result.next_steps}</span>
                    </div>

                    <div className="explanations">
                      <h4>Why</h4>
                      <ul>
                        {(result.explanations || []).map((e, i) => (
                          <li key={i}>{e}</li>
                        ))}
                      </ul>
                    </div>

                    {result.triage !== "Emergency" ? (
                      <div className="actions" style={{ marginTop: 12 }}>
                        <button
                          className="btn"
                          onClick={() => {
                            setPrefillBooking({
                              patient_name: form.patient_name,
                              patient_age: form.patient_age,
                              expectedDept: result.department,
                            });
                            setActiveTab("booking");
                          }}
                        >
                          Book Appointment
                        </button>
                      </div>
                    ) : (
                      <p className="muted" style={{ marginTop: 12 }}>
                        Booking is disabled for Emergency cases. Please go to the ER now.
                      </p>
                    )}
                  </div>
                )}
              </>
            )}
          </div>
        </section>
      )}

      {/* --- BOOKING PAGE --- */}
      {activeTab === "booking" && <Booking prefill={prefillBooking} />}
    </div>
  );
}
