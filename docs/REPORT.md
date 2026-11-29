# Project Report – Clinic Appointment System
CSE 3206 · Roll 2203140 · Section C · Md. Maruf ur Rahman

## 1. Requirements
**Functional**
- FR1 Register a patient while booking (name, 10+ digit phone); the same phone number reuses the same patient.
- FR2 Doctors (specialty, fee) are pre-loaded; the receptionist only selects one.
- FR3 Book an appointment by choosing a date (calendar) and a free time (dropdown, 30-minute slots, 09:00-16:30). Past and already-booked times are not offered; SMS the patient.
- FR4 Cancel an appointment (slot becomes free again).
- FR5 Create an invoice from the doctor's fee, with an optional discount (none/senior/student).
- FR6 Pay an invoice by cash or mobile wallet. FR7 Summary report (booked, cancelled, revenue, per doctor).

**Non-functional**
- NFR1 Data persists in SQLite. NFR2 New discounts/payment methods need no change to existing code.
- NFR3 Every error returns a clear message (400/404). NFR4 Tests run automatically on every push (CI), coverage ≥ 90%.
- NFR5 API is documented automatically (OpenAPI).

**User stories**
- As a receptionist, I want to type only the patient details and pick the doctor, date and time from lists so that booking is fast and has no typing mistakes.
- As a receptionist, I want double-booking blocked so that two patients never get one slot.
- As a patient, I want an SMS confirmation so that I remember the time.
- As an accountant, I want discounts and payment by wallet so that billing matches clinic policy.
- As a manager, I want a summary report so that I can see revenue and workload.

**Prototype (mock-up of the single page)**
```
+------------------ Clinic Desk ---------------- Sunday, 29 November +
| Book a visit                         | Appointments                 |
|  1 Patient  [Full name] [Phone]      |  +------+-----------------+  |
|  2 Doctor   (K) Dr. Karim Uddin      |  |10:00 | Rahim with      |  |
|                 Cardiology, 500 Tk   |  |Tue 1 | Dr. Karim Uddin |  |
|             (N) Dr. Nasrin Akter ... |  |Dec   | [discount v]    |  |
|  3 Day      [calendar] Today Tomorrow|  |      | (Create invoice)|  |
|  4 Times    [09:00][09:30][10:00]... |  +------+ (Cancel)--------+  |
|  (Book appointment)                  |                              |
+--------------------------------------+------------------------------+
| Billing: Invoice #1 Unpaid  400 Tk   | Report: Booked 1 | Revenue   |
|          [cash v] (Pay)              | Patients: Rahim 0171...      |
+--------------------------------------+------------------------------+
```
Design notes: appointments look like paper token slips (time on a dashed stub), free times are a button grid,
doctors are selectable cards. Pine green and mist base colours with amber for the time stubs.

## 2. Process model: Incremental (with TDD)
I built the system in increments: (1) patients + doctors, (2) appointments, (3) billing + patterns,
(4) reports + web UI, (5) CI + OpenAPI. Each increment was working and tested before the next began.
**Why not Waterfall:** requirements were clear but I wanted to test early and add features one at a time;
Waterfall delays testing until the end. **Why not full Scrum:** I work alone, so sprints and roles add overhead.

## 3. Design patterns
| Pattern | Problem it solves | Rejected alternative |
|---|---|---|
| **Strategy** (Behavioral) – `DiscountStrategy` | Discount rules differ and change often; billing should not know them. | `if/elif` on discount type inside `BillingService` – every new discount would edit tested code. |
| **Adapter** (Structural) – `WalletAdapter` | The wallet SDK takes paisa and returns a dict; our code expects `pay(amount) -> bool`. | Calling the SDK directly in billing – ties billing to one vendor and makes mocking hard. |
| **Factory** (Creational) – `PaymentGatewayFactory` | Callers should ask for "cash" or "wallet" without knowing the classes. | Creating gateways with `if` chains in the API layer – duplicated and error-prone. |

**UML class diagram** (Mermaid – renders on GitHub)
```mermaid
classDiagram
    class Database { +execute() +query() +query_one() }
    class PatientService { +add() +get() +list() }
    class DoctorService { +add() +get() +list() }
    class AppointmentService { +book() +cancel() +get() +list() }
    class BillingService { +create_invoice() +pay() +get() }
    class ReportService { +summary() }
    class Notifier { <<interface>> +send() }
    class LogNotifier
    class DiscountStrategy { <<interface>> +apply(price) }
    class NoDiscount
    class SeniorDiscount
    class StudentDiscount
    class PaymentGateway { <<interface>> +pay(amount) }
    class CashGateway
    class WalletAdapter { -sdk }
    class ExternalWalletSDK { +make_payment() }
    class PaymentGatewayFactory { +create(kind)$ }
    PatientService --> Database
    DoctorService --> Database
    AppointmentService --> Database
    AppointmentService --> PatientService
    AppointmentService --> DoctorService
    AppointmentService --> Notifier
    BillingService --> AppointmentService
    BillingService --> DiscountStrategy
    BillingService --> PaymentGateway
    ReportService --> Database
    Notifier <|-- LogNotifier
    DiscountStrategy <|-- NoDiscount
    DiscountStrategy <|-- SeniorDiscount
    DiscountStrategy <|-- StudentDiscount
    PaymentGateway <|-- CashGateway
    PaymentGateway <|-- WalletAdapter
    WalletAdapter --> ExternalWalletSDK
    PaymentGatewayFactory ..> PaymentGateway : creates
```

## 4. Testing
- **TDD:** for each feature I wrote a failing test first (red), then the minimum code (green), then cleaned up. Commit history shows `test:` commits before `feat:` commits.
- **Mocks** (`unittest.mock.Mock`): the notifier (SMS), the payment gateway, and the wallet SDK are mocked so tests never send SMS or touch a payment network.
- **Selenium:** `tests/test_e2e_selenium.py` drives a real browser: fill patient details → pick doctor, date, time → book → create invoice → pay → check report; plus a validation-error case.
- **CI:** GitHub Actions runs all tests on each push/PR.

**Coverage summary (local run):** 51 passed, 2 skipped (Selenium – no Chrome on my test machine; runs in CI). Total coverage **99%** (342 statements, 1 missed: `LogNotifier.send` base-class stub line).
> Paste your own `pytest --cov` terminal screenshot and the green CI screenshot here.

## 5. Configuration management
Branches: `main`, `develop`, `feature/<name>`, `fix/<name>`. Commits follow `type: message` (`test:`, `feat:`, `fix:`, `docs:`, `ci:`).
See `docs/GIT_WORKFLOW.md`.
> Paste screenshots: branch list, one accepted PR, one PR with requested changes, the merge-conflict resolution, and the CI run.

## 6. New tool: Swagger / OpenAPI (self-directed)
- **Why:** my modules are used through an API; I wanted documentation that cannot go out of date and a way to try endpoints without writing a client.
- **How used:** FastAPI generates `openapi.json` and the Swagger UI at `/docs` from my route definitions. I added tags, summaries and typed request models so each endpoint is documented. A test (`test_home_page_and_openapi`) checks the spec exists.
- **Alternative compared:** Postman collections / hand-written README. Postman is good for manual testing but is a separate file that drifts from the code; OpenAPI is generated from the code itself.

## 7. AI-use statement
I used an AI assistant to help draft the starter code, tests and documents. I reviewed, ran, and understand every part and can explain it in the viva. My Git history shows my own commits.
