class ReportService:
    def __init__(self, db):
        self.db = db

    def summary(self):
        def count(status):
            return self.db.query_one(
                "SELECT COUNT(*) AS n FROM appointments WHERE status=?", (status,))["n"]

        revenue = self.db.query_one(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM invoices WHERE paid=1")["total"]
        per_doctor = self.db.query("""
            SELECT d.name AS doctor, COUNT(a.id) AS appointments
            FROM doctors d LEFT JOIN appointments a
              ON a.doctor_id = d.id AND a.status='booked'
            GROUP BY d.id ORDER BY d.id""")
        return {"booked": count("booked"), "cancelled": count("cancelled"),
                "revenue": revenue, "per_doctor": per_doctor}
