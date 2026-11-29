import pytest
from unittest.mock import Mock

from app.errors import NotFoundError
from app.patterns.discount import SeniorDiscount


def test_invoice_uses_doctor_fee(ctx, booked):
    inv = ctx["billing"].create_invoice(booked["aid"])
    assert ctx["billing"].get(inv)["amount"] == 500


def test_invoice_with_discount_strategy(ctx, booked):
    inv = ctx["billing"].create_invoice(booked["aid"], SeniorDiscount())
    assert ctx["billing"].get(inv)["amount"] == 400


def test_duplicate_invoice_rejected(ctx, booked):
    ctx["billing"].create_invoice(booked["aid"])
    with pytest.raises(ValueError):
        ctx["billing"].create_invoice(booked["aid"])


def test_cancelled_appointment_cannot_be_invoiced(ctx, booked):
    ctx["appts"].cancel(booked["aid"])
    with pytest.raises(ValueError):
        ctx["billing"].create_invoice(booked["aid"])


def test_payment_success_marks_paid(ctx, booked):
    inv = ctx["billing"].create_invoice(booked["aid"])
    gateway = Mock()  # MOCK payment gateway
    gateway.pay.return_value = True
    assert ctx["billing"].pay(inv, gateway) is True
    gateway.pay.assert_called_once_with(500)
    assert ctx["billing"].get(inv)["paid"] == 1


def test_payment_failure_leaves_unpaid(ctx, booked):
    inv = ctx["billing"].create_invoice(booked["aid"])
    gateway = Mock()
    gateway.pay.return_value = False
    assert ctx["billing"].pay(inv, gateway) is False
    assert ctx["billing"].get(inv)["paid"] == 0


def test_cannot_pay_twice(ctx, booked):
    inv = ctx["billing"].create_invoice(booked["aid"])
    gateway = Mock()
    gateway.pay.return_value = True
    ctx["billing"].pay(inv, gateway)
    with pytest.raises(ValueError):
        ctx["billing"].pay(inv, gateway)


def test_unknown_invoice(ctx):
    with pytest.raises(NotFoundError):
        ctx["billing"].get(99)


def test_report_summary(ctx, booked):
    inv = ctx["billing"].create_invoice(booked["aid"])
    gateway = Mock()
    gateway.pay.return_value = True
    ctx["billing"].pay(inv, gateway)
    second = ctx["appts"].book(booked["pid"], booked["did"], "2026-12-01 11:00")
    ctx["appts"].cancel(second)
    report = ctx["reports"].summary()
    assert report["booked"] == 1 and report["cancelled"] == 1
    assert report["revenue"] == 500
    assert report["per_doctor"] == [{"doctor": "Dr. Karim", "appointments": 1}]


def test_invoice_list(ctx, booked):
    ctx["billing"].create_invoice(booked["aid"])
    rows = ctx["billing"].list()
    assert rows == [{"id": 1, "amount": 500, "paid": 0, "patient": "Rahim", "doctor": "Dr. Karim"}]
