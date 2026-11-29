from app.errors import NotFoundError
from app.patterns.discount import NoDiscount


class BillingService:
    def __init__(self, db, appointments, doctors):
        self.db = db
        self.appointments = appointments
        self.doctors = doctors

    def create_invoice(self, appointment_id, strategy=None):
        strategy = strategy or NoDiscount()
        appt = self.appointments.get(appointment_id)
        if appt["status"] != "booked":
            raise ValueError("Cannot invoice a cancelled appointment")
        if self.db.query_one("SELECT id FROM invoices WHERE appointment_id=?", (appointment_id,)):
            raise ValueError("Invoice already exists for this appointment")
        fee = self.doctors.get(appt["doctor_id"])["fee"]
        return self.db.execute(
            "INSERT INTO invoices(appointment_id, amount) VALUES (?, ?)",
            (appointment_id, strategy.apply(fee))).lastrowid

    def get(self, invoice_id):
        row = self.db.query_one("SELECT * FROM invoices WHERE id=?", (invoice_id,))
        if row is None:
            raise NotFoundError(f"Invoice {invoice_id} not found")
        return row

    def list(self):
        return self.db.query("""
            SELECT i.id, i.amount, i.paid, p.name AS patient, d.name AS doctor
            FROM invoices i
            JOIN appointments a ON a.id = i.appointment_id
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id ORDER BY i.id""")

    def pay(self, invoice_id, gateway):
        invoice = self.get(invoice_id)
        if invoice["paid"]:
            raise ValueError("Invoice already paid")
        if gateway.pay(invoice["amount"]):
            self.db.execute("UPDATE invoices SET paid=1 WHERE id=?", (invoice_id,))
            return True
        return False
