import pytest
from app.errors import NotFoundError


def test_add_and_get_patient(ctx):
    pid = ctx["patients"].add("  Rahim ", "01712345678")
    assert ctx["patients"].get(pid)["name"] == "Rahim"
    assert len(ctx["patients"].list()) == 1


@pytest.mark.parametrize("name,phone", [("", "01712345678"), ("Rahim", "123"), ("Rahim", "abcdefghijk")])
def test_patient_validation(ctx, name, phone):
    with pytest.raises(ValueError):
        ctx["patients"].add(name, phone)


def test_missing_patient(ctx):
    with pytest.raises(NotFoundError):
        ctx["patients"].get(99)


def test_add_and_get_doctor(ctx):
    did = ctx["doctors"].add("Dr. Karim", "Cardiology", 500)
    assert ctx["doctors"].get(did)["fee"] == 500
    assert len(ctx["doctors"].list()) == 1


@pytest.mark.parametrize("name,spec,fee", [("", "Cardio", 100), ("Dr. A", "", 100), ("Dr. A", "Cardio", 0)])
def test_doctor_validation(ctx, name, spec, fee):
    with pytest.raises(ValueError):
        ctx["doctors"].add(name, spec, fee)


def test_missing_doctor(ctx):
    with pytest.raises(NotFoundError):
        ctx["doctors"].get(99)


def test_find_or_create_reuses_same_phone(ctx):
    first = ctx["patients"].find_or_create("Rahim", "01712345678")
    again = ctx["patients"].find_or_create("Rahim R.", "01712345678")
    assert first == again and len(ctx["patients"].list()) == 1


def test_find_or_create_validates_new_patient(ctx):
    with pytest.raises(ValueError):
        ctx["patients"].find_or_create("Rahim", "123")


def test_seed_defaults_loads_doctors_once(ctx):
    ctx["doctors"].seed_defaults()
    ctx["doctors"].seed_defaults()  # second call must not duplicate
    assert len(ctx["doctors"].list()) == 4
