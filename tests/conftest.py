import pytest
from unittest.mock import Mock

from app.appointments import AppointmentService
from app.billing import BillingService
from app.db import Database
from app.doctors import DoctorService
from app.patients import PatientService
from app.reports import ReportService


@pytest.fixture
def ctx():
    db = Database(":memory:")
    notifier = Mock()  # MOCK: replaces the real SMS/email service
    patients, doctors = PatientService(db), DoctorService(db)
    appts = AppointmentService(db, patients, doctors, notifier)
    return {
        "db": db, "notifier": notifier, "patients": patients, "doctors": doctors,
        "appts": appts, "billing": BillingService(db, appts, doctors), "reports": ReportService(db),
    }


@pytest.fixture
def booked(ctx):
    """One patient, one doctor (fee 500), one booked appointment."""
    pid = ctx["patients"].add("Rahim", "01712345678")
    did = ctx["doctors"].add("Dr. Karim", "Cardiology", 500)
    aid = ctx["appts"].book(pid, did, "2026-12-01 10:00")
    return {"pid": pid, "did": did, "aid": aid}
