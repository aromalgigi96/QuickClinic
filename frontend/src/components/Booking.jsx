import React, { useEffect, useMemo, useState } from "react";

const Booking = ({ prefill }) => {
  const [appointments, setAppointments] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [patientName, setPatientName] = useState("");
  const [patientAge, setPatientAge] = useState("");
  const [expectedDept, setExpectedDept] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(false);

  // Apply prefill from triage
  useEffect(() => {
    if (prefill) {
      setPatientName(prefill.patient_name || "");
      setPatientAge(prefill.patient_age || "");
      setExpectedDept(prefill.expectedDept || "");
    }
  }, [prefill]);

  // Fetch appointments (prefer next-in-department)
  const fetchAppointments = async (dept) => {
    setFetching(true);
    try {
      let url;
      let usingNext = false;

      if (dept) {
        // Only the triage department → next 3–5 slots
        url = `http://localhost:8000/appointments/next?department=${encodeURIComponent(
          dept
        )}&horizon_hours=72`;
        usingNext = true;
      } else {
        // No triage department → show all upcoming unbooked (capped)
        url = "http://localhost:8000/appointments/all";
      }

      const res = await fetch(url);
      const data = await res.json();

      // Normalize to a consistent shape
      const rows = (data || []).map((r) =>
        usingNext
          ? { id: r.appointment_id, department: r.department, slot_time: r.slot_time }
          : { id: r.id, department: r.department, slot_time: r.slot_time }
      );

      setAppointments(rows);
      setSelectedId(rows.length ? String(rows[0].id) : "");
    } catch (e) {
      console.error("Failed to fetch appointments:", e);
      setAppointments([]);
      setSelectedId("");
    } finally {
      setFetching(false);
    }
  };

  // Fetch on mount and whenever expectedDept changes
  useEffect(() => {
    fetchAppointments(expectedDept);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expectedDept]);

  const selectedAppt = useMemo(
    () => appointments.find((a) => String(a.id) === String(selectedId)),
    [appointments, selectedId]
  );

  const deptMismatch =
    expectedDept &&
    selectedAppt &&
    selectedAppt.department &&
    selectedAppt.department !== expectedDept;

  const handleBooking = async () => {
    setMessage("");

    if (!selectedId) return setMessage("Please select an appointment slot.");
    if (!patientName || !patientAge) return setMessage("Please enter patient name and age.");
    if (deptMismatch)
      return setMessage(
        `Selected slot is in ${selectedAppt.department}, but your triage recommended ${expectedDept}. Choose a ${expectedDept} slot.`
      );

    setLoading(true);
    try {
      const params = new URLSearchParams({
        appointment_id: selectedId,
        patient_name: patientName,
        patient_age: patientAge,
        expected_department: expectedDept || "",
      });

      const response = await fetch(
        `http://localhost:8000/appointments/book?${params.toString()}`,
        { method: "POST" }
      );

      if (response.status === 409) {
        await fetchAppointments(expectedDept); // refresh
        setMessage("⚠️ That slot was just taken. Showing the next earliest options.");
        return;
      }

      if (!response.ok) {
        const text = await response.text();
        throw new Error(text || "Booking failed");
      }

      const data = await response.json();
      // Remove booked slot locally
      setAppointments((prev) => prev.filter((x) => String(x.id) !== String(selectedId)));
      setSelectedId("");
      setMessage(`✅ ${data.message} (Dept: ${data.department} | Slot: ${data.slot_time})`);
    } catch (err) {
      console.error("Booking failed", err);
      setMessage("❌ Booking failed. Please try another slot.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="booking-container">
      <h2>🩺 Book an Appointment</h2>

      <div>
        <label>Appointment ID:</label>
        <select
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          disabled={fetching || appointments.length === 0}
        >
          <option value="">{fetching ? "Loading..." : "Select"}</option>
          {appointments.map((appt) => (
            <option key={appt.id} value={appt.id}>
              {`ID: ${appt.id} | Dept: ${appt.department} | Slot: ${appt.slot_time}`}
            </option>
          ))}
        </select>
        {expectedDept && (
          <small className="muted">
            Showing next available <b>{expectedDept}</b> slots (up to 5).
          </small>
        )}
      </div>

      <div>
        <label>Patient Name:</label>
        <input
          type="text"
          value={patientName}
          onChange={(e) => setPatientName(e.target.value)}
        />
      </div>

      <div>
        <label>Patient Age:</label>
        <input
          type="number"
          value={patientAge}
          onChange={(e) => setPatientAge(e.target.value)}
        />
      </div>

      <div>
        <label>Expected Department (optional):</label>
        <input
          type="text"
          value={expectedDept}
          onChange={(e) => setExpectedDept(e.target.value)}
          placeholder="e.g., Cardiology"
        />
      </div>

      {deptMismatch && (
        <p className="error" style={{ marginTop: 8 }}>
          Selected slot is in <b>{selectedAppt.department}</b>, but triage recommended{" "}
          <b>{expectedDept}</b>. Please choose a {expectedDept} slot.
        </p>
      )}

      <button onClick={handleBooking} disabled={loading || fetching || !selectedId || deptMismatch}>
        {loading ? "Please wait..." : "Book Now"}
      </button>

      {message && <p style={{ marginTop: 10 }}>{message}</p>}
    </div>
  );
};

export default Booking;
