# Clinic Appointment System

A small clinic app built for CSE 3206 (Software Engineering Sessional, CO4).
Python 3.12 · FastAPI · SQLite · pytest · Selenium · GitHub Actions.

## Modules
1. Patients  2. Doctors (pre-loaded, selected from a list)  3. Appointments (date picker + free-slot dropdown, SMS notification)  4. Billing & payment  5. Reports

## Run
```bash
pip install -r requirements.txt
python main.py            # http://127.0.0.1:8000  (data saved in clinic.db)
```
Swagger / OpenAPI docs (new tool I learned): http://127.0.0.1:8000/docs

## Test
```bash
pytest --cov=app --cov-report=term-missing
```

## Design patterns
| Pattern | Category | Where |
|---|---|---|
| Strategy | Behavioral | `app/patterns/discount.py` |
| Adapter | Structural | `app/patterns/payment.py` (`WalletAdapter`) |
| Factory | Creational | `PaymentGatewayFactory`, `get_discount` |

## Extending
- New discount: add a `DiscountStrategy` subclass and register it in `_STRATEGIES`.
- New payment method: add a gateway/adapter and one line in `PaymentGatewayFactory`.
- New module: add a service class, tests, and routes in `app/web.py`.

See `docs/` for the report, learning log, reflection essay, and Git workflow.
