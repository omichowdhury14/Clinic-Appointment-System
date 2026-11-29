from app.errors import NotFoundError


class DoctorService:
    def __init__(self, db):
        self.db = db

    def add(self, name, specialty, fee):
        name, specialty = name.strip(), specialty.strip()
        if not name or not specialty:
            raise ValueError("Name and specialty are required")
        if fee <= 0:
            raise ValueError("Fee must be greater than zero")
        return self.db.execute(
            "INSERT INTO doctors(name, specialty, fee) VALUES (?, ?, ?)",
            (name, specialty, fee)).lastrowid

    def get(self, doctor_id):
        row = self.db.query_one("SELECT * FROM doctors WHERE id=?", (doctor_id,))
        if row is None:
            raise NotFoundError(f"Doctor {doctor_id} not found")
        return row

    def list(self):
        return self.db.query("SELECT * FROM doctors ORDER BY id")

    DEFAULT_DOCTORS = [
        ("Dr. Karim Uddin", "Cardiology", 500),
        ("Dr. Nasrin Akter", "General Medicine", 400),
        ("Dr. Hasan Mahmud", "Orthopedics", 600),
        ("Dr. Farhana Islam", "Gynecology", 700),
    ]

    def seed_defaults(self):
        """Pre-load doctors the first time the app starts (does nothing if doctors exist)."""
        if not self.list():
            for name, specialty, fee in self.DEFAULT_DOCTORS:
                self.add(name, specialty, fee)
