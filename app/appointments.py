from datetime import datetime

from app.errors import NotFoundError

# Clinic works 09:00 - 17:00, one slot every 30 minutes (last slot 16:30)
CLINIC_TIMES = [f"{h:02d}:{m:02d}" for h in range(9, 17) for m in (0, 30)]
FORMAT = "%Y-%m-%d %H:%M"


def _clean_date(date):
    try:
        return datetime.strptime(date, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError("Please choose a valid date")


class AppointmentService:
    def __init__(self, db, patients, doctors, notifier):
        self.db = db
        self.patients = patients
        self.doctors = doctors
        self.notifier = notifier

    def book(self, patient_id, doctor_id, slot):
        patient = self.patients.get(patient_id)
        doctor = self.doctors.get(doctor_id)
        slot = slot.strip()
        if not slot:
            raise ValueError("Slot is required")
        try:
            parsed_slot = datetime.strptime(slot, FORMAT)
        except ValueError:
            raise ValueError("Please choose a valid slot")

        if (parsed_slot.strftime(FORMAT) != slot or
                parsed_slot.strftime("%H:%M") not in CLINIC_TIMES):
            raise ValueError("Please choose a valid slot")
        clash = self.db.query_one(
            "SELECT id FROM appointments WHERE doctor_id=? AND slot=? AND status='booked'",
            (doctor_id, slot))
        if clash:
            raise ValueError("This slot is already booked")
        appt_id = self.db.execute(
            "INSERT INTO appointments(patient_id, doctor_id, slot) VALUES (?, ?, ?)",
            (patient_id, doctor_id, slot)).lastrowid
        self.notifier.send(patient["phone"],
                           f"Appointment booked with {doctor['name']} at {slot}")
        return appt_id

    def available_slots(self, doctor_id, date, now=None):
        """Free times for one doctor on one date (past times and booked times are removed)."""
        self.doctors.get(doctor_id)
        date = _clean_date(date)
        now = now or datetime.now()
        taken = {r["slot"] for r in self.db.query(
            "SELECT slot FROM appointments WHERE doctor_id=? AND status='booked' AND slot LIKE ?",
            (doctor_id, date + " %"))}
        return [t for t in CLINIC_TIMES
                if datetime.strptime(f"{date} {t}", FORMAT) > now and f"{date} {t}" not in taken]

    def book_visit(self, name, phone, doctor_id, date, time, now=None):
        """Reception flow: patient details + chosen doctor/date/time in one step."""
        self.doctors.get(doctor_id)
        date = _clean_date(date)
        if time not in CLINIC_TIMES:
            raise ValueError("Please choose a valid time")
        if datetime.strptime(f"{date} {time}", FORMAT) <= (now or datetime.now()):
            raise ValueError("Cannot book a time in the past")
        patient_id = self.patients.find_or_create(name, phone)
        return self.book(patient_id, doctor_id, f"{date} {time}")

    def cancel(self, appointment_id):
        self.get(appointment_id)
        self.db.execute("UPDATE appointments SET status='cancelled' WHERE id=?",
                        (appointment_id,))

    def get(self, appointment_id):
        row = self.db.query_one("SELECT * FROM appointments WHERE id=?", (appointment_id,))
        if row is None:
            raise NotFoundError(f"Appointment {appointment_id} not found")
        return row

    def list(self):
        return self.db.query("""
            SELECT a.id, a.slot, a.status, p.name AS patient, d.name AS doctor
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id ORDER BY a.id""")
