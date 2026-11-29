from app.errors import NotFoundError


class PatientService:
    def __init__(self, db):
        self.db = db

    def add(self, name, phone):
        name, phone = name.strip(), phone.strip()
        if not name:
            raise ValueError("Name is required")
        if not phone.isdigit() or len(phone) < 10:
            raise ValueError("Phone must be at least 10 digits")
        return self.db.execute(
            "INSERT INTO patients(name, phone) VALUES (?, ?)", (name, phone)).lastrowid

    def find_or_create(self, name, phone):
        """Same phone number = same patient (so repeat visits do not create duplicates)."""
        existing = self.db.query_one("SELECT id FROM patients WHERE phone=?", (phone.strip(),))
        return existing["id"] if existing else self.add(name, phone)

    def get(self, patient_id):
        row = self.db.query_one("SELECT * FROM patients WHERE id=?", (patient_id,))
        if row is None:
            raise NotFoundError(f"Patient {patient_id} not found")
        return row

    def list(self):
        return self.db.query("SELECT * FROM patients ORDER BY id")
