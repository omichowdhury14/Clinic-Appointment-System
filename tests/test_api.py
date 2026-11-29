import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient

from app.web import create_app


@pytest.fixture
def client():
    return TestClient(create_app(":memory:"))


def seed(client):
    client.post("/api/patients", json={"name": "Rahim", "phone": "01712345678"})
    client.post("/api/doctors", json={"name": "Dr. Karim", "specialty": "Cardiology", "fee": 500})

    day = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
    slot = f"{day} 10:00"

    return client.post("/api/appointments",
                      json={"patient_id": 1, "doctor_id": 1, "slot": slot}).json()["id"]


def test_full_flow(client):
    aid = seed(client)
    inv = client.post(f"/api/appointments/{aid}/invoice", json={"discount": "student"}).json()
    assert inv["amount"] == 450
    assert client.post(f"/api/invoices/{inv['id']}/pay", json={"method": "wallet"}).json() == {"paid": True}
    assert client.get("/api/reports/summary").json()["revenue"] == 450
    assert len(client.get("/api/patients").json()) == 1
    assert len(client.get("/api/doctors").json()) == 1
    assert len(client.get("/api/appointments").json()) == 1


def test_cancel(client):
    aid = seed(client)
    assert client.post(f"/api/appointments/{aid}/cancel").status_code == 200


def test_errors_map_to_http_codes(client):
    assert client.post("/api/patients", json={"name": "", "phone": "1"}).status_code == 400
    assert client.post("/api/appointments/99/cancel").status_code == 404
    aid = seed(client)
    assert client.post(f"/api/appointments/{aid}/invoice", json={"discount": "vip"}).status_code == 400


def test_home_page_and_openapi(client):
    seed(client)
    page = client.get("/")
    assert page.status_code == 200 and "Rahim" in page.text and "Dr. Karim" in page.text
    spec = client.get("/openapi.json").json()
    assert "/api/appointments" in spec["paths"]


def test_home_page_shows_billing_and_report_controls(client):
    aid = seed(client)
    page = client.get("/").text
    assert "Create invoice" in page and "Cancel" in page
    inv = client.post(f"/api/appointments/{aid}/invoice", json={"discount": "none"}).json()
    assert client.get("/api/invoices").json()[0]["amount"] == 500
    page = client.get("/").text
    assert "Invoice #1" in page and "badge unpaid" in page and "js-pay" in page
    client.post(f"/api/invoices/{inv['id']}/pay", json={"method": "cash"})
    page = client.get("/").text
    assert "badge paid" in page and "Revenue: 500 Tk" in page


def test_slots_and_booking_flow_with_seeded_doctors():
    client = TestClient(create_app(":memory:", seed=True))
    assert len(client.get("/api/doctors").json()) == 4
    day = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
    assert len(client.get(f"/api/doctors/1/slots?date={day}").json()) == 16
    body = {"name": "Sumon", "phone": "01811111111", "doctor_id": 1, "date": day, "time": "10:00"}
    assert client.post("/api/bookings", json=body).status_code == 201
    assert "10:00" not in client.get(f"/api/doctors/1/slots?date={day}").json()
    assert client.post("/api/bookings", json=body).status_code == 400   # same slot again
    page = client.get("/").text
    assert "Book appointment" in page and "Dr. Karim Uddin" in page and "Sumon" in page


def test_slots_unknown_doctor_is_404(client):
    assert client.get("/api/doctors/99/slots?date=2026-12-02").status_code == 404


def test_empty_home_page_guides_the_user(client):
    page = client.get("/").text
    for text in ("No doctors yet", "No appointments yet", "Invoices appear here",
                 "Patients are saved automatically"):
        assert text in page


def test_cancelled_slip_and_money_format(client):
    client.post("/api/doctors", json={"name": "Dr. Half", "specialty": "ENT", "fee": 99.5})
    client.post("/api/patients", json={"name": "Rahim", "phone": "01712345678"})
    aid = client.post("/api/appointments",
                      json={"patient_id": 1, "doctor_id": 1, "slot": "2026-12-01 10:00"}).json()["id"]
    page = client.get("/").text
    assert "Fee 99.50 Tk" in page and "<b>10:00</b>" in page and "Tue 1 Dec" in page
    client.post(f"/api/appointments/{aid}/cancel")
    assert "badge cancelled" in client.get("/").text
