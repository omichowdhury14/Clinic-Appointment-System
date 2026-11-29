import html
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from app.appointments import AppointmentService
from app.billing import BillingService
from app.db import Database
from app.doctors import DoctorService
from app.errors import NotFoundError
from app.notifier import LogNotifier
from app.patients import PatientService
from app.patterns.discount import get_discount
from app.patterns.payment import PaymentGatewayFactory
from app.reports import ReportService


class PatientIn(BaseModel):
    name: str
    phone: str


class DoctorIn(BaseModel):
    name: str
    specialty: str
    fee: float


class AppointmentIn(BaseModel):
    patient_id: int
    doctor_id: int
    slot: str


class BookingIn(BaseModel):
    name: str
    phone: str
    doctor_id: int
    date: str   # YYYY-MM-DD
    time: str   # HH:MM


class InvoiceIn(BaseModel):
    discount: str = "none"


class PayIn(BaseModel):
    method: str = "cash"


TEMPLATE = (Path(__file__).parent / "templates" / "index.html").read_text(encoding="utf-8")


def money(amount):
    """500.0 -> '500', 99.5 -> '99.50', 1200 -> '1,200'."""
    return f"{amount:,.0f}" if float(amount).is_integer() else f"{amount:,.2f}"


def pretty_slot(slot):
    """'2026-12-01 10:00' -> ('10:00', 'Tue 1 Dec'). Unknown formats are shown as they are."""
    try:
        when = datetime.strptime(slot, "%Y-%m-%d %H:%M")
    except ValueError:
        return slot, ""
    return when.strftime("%H:%M"), f"{when:%a} {when.day} {when:%b}"


def create_app(db_path=":memory:", notifier=None, seed=False):
    db = Database(db_path)
    patients, doctors = PatientService(db), DoctorService(db)
    if seed:
        doctors.seed_defaults()
    appts = AppointmentService(db, patients, doctors, notifier or LogNotifier())
    billing = BillingService(db, appts, doctors)
    reports = ReportService(db)

    app = FastAPI(title="Clinic Appointment System", version="1.0.0",
                  description="Manage patients, doctors, appointments and billing.")

    @app.exception_handler(NotFoundError)
    async def not_found(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=404)

    @app.exception_handler(ValueError)
    async def bad_request(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    @app.post("/api/patients", tags=["Patients"], summary="Register a patient",
              status_code=201)
    def add_patient(body: PatientIn):
        return {"id": patients.add(body.name, body.phone)}

    @app.get("/api/patients", tags=["Patients"], summary="List patients")
    def list_patients():
        return patients.list()

    @app.post("/api/doctors", tags=["Doctors"], summary="Add a doctor", status_code=201)
    def add_doctor(body: DoctorIn):
        return {"id": doctors.add(body.name, body.specialty, body.fee)}

    @app.get("/api/doctors", tags=["Doctors"], summary="List doctors")
    def list_doctors():
        return doctors.list()

    @app.get("/api/doctors/{doctor_id}/slots", tags=["Doctors"],
             summary="Free time slots of a doctor on a date (YYYY-MM-DD)")
    def free_slots(doctor_id: int, date: str):
        return appts.available_slots(doctor_id, date)

    @app.post("/api/bookings", tags=["Appointments"],
              summary="Book a visit: patient details + doctor + date + time", status_code=201)
    def book_visit(body: BookingIn):
        return {"id": appts.book_visit(body.name, body.phone, body.doctor_id,
                                       body.date, body.time)}

    @app.post("/api/appointments", tags=["Appointments"],
              summary="Book an appointment for an existing patient", status_code=201)
    def book(body: AppointmentIn):
        return {"id": appts.book(body.patient_id, body.doctor_id, body.slot)}

    @app.get("/api/appointments", tags=["Appointments"], summary="List appointments")
    def list_appointments():
        return appts.list()

    @app.post("/api/appointments/{appointment_id}/cancel", tags=["Appointments"],
              summary="Cancel an appointment")
    def cancel(appointment_id: int):
        appts.cancel(appointment_id)
        return {"status": "cancelled"}

    @app.post("/api/appointments/{appointment_id}/invoice", tags=["Billing"],
              summary="Create an invoice (discount: none/senior/student)", status_code=201)
    def invoice(appointment_id: int, body: InvoiceIn = InvoiceIn()):
        new_id = billing.create_invoice(appointment_id, get_discount(body.discount))
        return {"id": new_id, "amount": billing.get(new_id)["amount"]}

    @app.get("/api/invoices", tags=["Billing"], summary="List invoices")
    def list_invoices():
        return billing.list()

    @app.post("/api/invoices/{invoice_id}/pay", tags=["Billing"],
              summary="Pay an invoice (method: cash/wallet)")
    def pay(invoice_id: int, body: PayIn = PayIn()):
        ok = billing.pay(invoice_id, PaymentGatewayFactory.create(body.method))
        return {"paid": ok}

    @app.get("/api/reports/summary", tags=["Reports"], summary="Clinic summary report")
    def summary():
        return reports.summary()

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def home():
        e = html.escape

        def doctor_card(index, d):
            first = index == 0
            return (f"<label class='doctor{' on' if first else ''}'>"
                    f"<input type='radio' name='doctor' value='{d['id']}'{' checked' if first else ''}>"
                    f"<span class='avatar' aria-hidden='true'>{e(d['name'].replace('Dr. ', '')[:1])}</span>"
                    f"<span><strong>{e(d['name'])}</strong><small>{e(d['specialty'])}</small>"
                    f"<small>Fee {money(d['fee'])} Tk</small></span></label>")

        def appt_li(a):
            time_text, day_text = pretty_slot(a["slot"])
            cancelled = a["status"] != "booked"
            li = (f"<li class='slip{' is-cancelled' if cancelled else ''}'>"
                  f"<div class='stub'><b>{e(time_text)}</b><span>{e(day_text)}</span></div>"
                  f"<div class='slip-body'><div class='who'><strong>{e(a['patient'])}</strong> "
                  f"with <span>{e(a['doctor'])}</span></div>"
                  f"<div class='meta'>Appointment #{a['id']}</div>")
            if cancelled:
                li += "<div><span class='badge cancelled'>Cancelled</span></div>"
            else:
                li += (f"<div class='actions'><label class='sr' for='disc-{a['id']}'>Discount</label>"
                       f"<select id='disc-{a['id']}'><option value='none'>No discount</option>"
                       f"<option value='senior'>Senior, 20% off</option>"
                       f"<option value='student'>Student, 10% off</option></select>"
                       f"<button type='button' class='btn btn-sm btn-line js-invoice' "
                       f"data-id='{a['id']}'>Create invoice</button>"
                       f"<button type='button' class='btn btn-sm btn-danger js-cancel' "
                       f"data-id='{a['id']}'>Cancel</button></div>")
            return li + "</div></li>"

        def invoice_li(i):
            paid = bool(i["paid"])
            li = (f"<li class='bill'><div><strong>Invoice #{i['id']}</strong> "
                  f"<span class='badge {'paid' if paid else 'unpaid'}'>{'Paid' if paid else 'Unpaid'}</span>"
                  f"<div class='meta'>{e(i['patient'])} with {e(i['doctor'])}</div></div>"
                  f"<div class='amount'>{money(i['amount'])} Tk</div>")
            if not paid:
                li += (f"<div class='actions'><label class='sr' for='method-{i['id']}'>Payment method</label>"
                       f"<select id='method-{i['id']}'><option value='cash'>Cash</option>"
                       f"<option value='wallet'>Mobile wallet</option></select>"
                       f"<button type='button' class='btn btn-sm js-pay' data-id='{i['id']}'>Pay</button></div>")
            return li + "</li>"

        def empty(text):
            return f"<p class='empty'>{text}</p>"

        report = reports.summary()
        most = max([x["appointments"] for x in report["per_doctor"]] + [1])
        bars = "".join(
            f"<div class='bar-row'><span>{e(x['doctor'])}</span><b>{x['appointments']}</b>"
            f"<div class='bar'><i style='width:{x['appointments'] / most * 100:.0f}%'></i></div></div>"
            for x in report["per_doctor"])
        stats = (f"<p class='stats'><span>Booked: {report['booked']}</span>"
                 f"<span>Cancelled: {report['cancelled']}</span>"
                 f"<span>Revenue: {money(report['revenue'])} Tk</span></p>")

        doctor_rows, appt_rows = doctors.list(), appts.list()
        invoice_rows, patient_rows = billing.list(), patients.list()
        parts = {
            "DOCTORS": "".join(doctor_card(n, d) for n, d in enumerate(doctor_rows))
                       or empty("No doctors yet. Add doctors from the API documentation."),
            "APPOINTMENTS": "".join(appt_li(a) for a in appt_rows)
                            or "<li>" + empty("No appointments yet. Book the first visit from the form.") + "</li>",
            "INVOICES": "".join(invoice_li(i) for i in invoice_rows)
                        or "<li>" + empty("Invoices appear here after you create one from an appointment.") + "</li>",
            "REPORT": stats + bars,
            "PATIENTS": "".join(f"<li>{e(p['name'])}<span>{e(p['phone'])}</span></li>" for p in patient_rows)
                        or "<li>" + empty("Patients are saved automatically when you book.") + "</li>",
        }
        page = TEMPLATE
        for key, value in parts.items():
            page = page.replace(f"%%{key}%%", value)
        return page

    return app
