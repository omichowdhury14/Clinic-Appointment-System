import pytest
from datetime import datetime
from app.errors import NotFoundError


def test_booking_sends_notification(ctx, booked):
    ctx["notifier"].send.assert_called_once()
    to, message = ctx["notifier"].send.call_args[0]
    assert to == "01712345678" and "Dr. Karim" in message


def test_double_booking_rejected(ctx, booked):
    with pytest.raises(ValueError, match="already booked"):
        ctx["appts"].book(booked["pid"], booked["did"], "2026-12-01 10:00")


def test_cancelled_slot_can_be_rebooked(ctx, booked):
    ctx["appts"].cancel(booked["aid"])
    ctx["appts"].book(booked["pid"], booked["did"], "2026-12-01 10:00")
    assert len(ctx["appts"].list()) == 2


def test_book_unknown_patient_or_doctor(ctx, booked):
    with pytest.raises(NotFoundError):
        ctx["appts"].book(99, booked["did"], "x")
    with pytest.raises(NotFoundError):
        ctx["appts"].book(booked["pid"], 99, "x")


def test_empty_slot_rejected(ctx, booked):
    with pytest.raises(ValueError):
        ctx["appts"].book(booked["pid"], booked["did"], "  ")


def test_cancel_unknown(ctx):
    with pytest.raises(NotFoundError):
        ctx["appts"].cancel(99)


NOW = datetime(2026, 12, 1, 9, 45)  # fixed "current time" so tests never depend on the clock


def test_available_slots_hide_past_and_booked_times(ctx, booked):
    # booked fixture already holds 2026-12-01 10:00 with this doctor
    slots = ctx["appts"].available_slots(booked["did"], "2026-12-01", now=NOW)
    assert "09:00" not in slots and "09:30" not in slots   # already past
    assert "10:00" not in slots                           # already booked
    assert slots[0] == "10:30" and slots[-1] == "16:30"


def test_available_slots_future_day_is_full(ctx, booked):
    assert len(ctx["appts"].available_slots(booked["did"], "2026-12-02", now=NOW)) == 16


def test_available_slots_bad_date_or_doctor(ctx, booked):
    with pytest.raises(ValueError):
        ctx["appts"].available_slots(booked["did"], "01-12-2026")
    with pytest.raises(NotFoundError):
        ctx["appts"].available_slots(99, "2026-12-02")


def test_book_visit_creates_patient_and_booking(ctx, booked):
    aid = ctx["appts"].book_visit("Sumon", "01811111111", booked["did"],
                                  "2026-12-02", "11:00", now=NOW)
    assert ctx["appts"].get(aid)["slot"] == "2026-12-02 11:00"
    assert len(ctx["patients"].list()) == 2


def test_book_visit_rejects_bad_input(ctx, booked):
    book = lambda **kw: ctx["appts"].book_visit(
        **{"name": "Sumon", "phone": "01811111111", "doctor_id": booked["did"],
           "date": "2026-12-02", "time": "11:00", "now": NOW, **kw})
    with pytest.raises(ValueError, match="valid time"):
        book(time="11:15")
    with pytest.raises(ValueError, match="past"):
        book(date="2026-12-01", time="09:00")
    with pytest.raises(ValueError, match="valid date"):
        book(date="tomorrow")
    with pytest.raises(ValueError, match="Phone"):
        book(phone="123")
    with pytest.raises(NotFoundError):
        book(doctor_id=99)
    with pytest.raises(ValueError, match="already booked"):
        book(date="2026-12-01", time="10:00")
@pytest.mark.parametrize("slot", [
    "not-a-date",
    "2026-12-01 11:15",
    "2026-12-01 18:00",
])
def test_book_rejects_invalid_slot(ctx, booked, slot):
    with pytest.raises(ValueError, match="valid slot"):
        ctx["appts"].book(booked["pid"], booked["did"], slot)