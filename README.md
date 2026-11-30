# DukaanSaathi

**A voice-first digital credit ledger for neighbourhood kirana stores.**

DukaanSaathi helps small shopkeepers maintain customer credit records (udhaar), record repayments, check outstanding balances and review transaction history through a simple web interface.

Built as a hackathon MVP using Next.js, FastAPI and SQLite.

## Features

### Customer management
- Create and select customers.
- Maintain individual customer transaction histories.
- View outstanding customer balances.

### Credit and repayment management
- Record credit sales (udhaar).
- Record partial payments at the time of a credit sale.
- Record subsequent customer repayments.
- Calculate outstanding balances from ledger transactions.
- Record payment methods: cash, UPI or other.

### Transaction safety
- Explicit confirmation before financial transactions are saved.
- Prepare-and-confirm transaction workflow.
- Cancel pending transactions without affecting existing ledger entries.
- Idempotency protection against duplicate confirmations.
- Backend validation of transaction amounts and balances.

### Voice assistant
- Browser-based speech transcription where supported.
- Speech transcripts are displayed for manual verification.
- Users verify transaction details before preparing and confirming a transaction.

**Important:** Speech transcription is not the same as automatic transaction understanding. Full multilingual AI speech recognition and automatic transaction extraction are not integrated into this MVP.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, React 18, TypeScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| API communication | HTTP / REST |
| Testing | pytest |
| Runtime | Node.js, npm |

## Project structure

```text
dukaansathi/
├── backend/
│   ├── app/
│   ├── tests/
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── app/
│   ├── package.json
│   └── ...
├── docs/
│   ├── ARCHITECTURE.md
│   └── DEMO_SCRIPT.md
├── scripts/
├── README.md
└── .gitignore
```

## Requirements

- Python 3.10 or newer
- Node.js 20 or newer
- npm
- Windows PowerShell (commands below use Windows syntax)

## Installation and setup

### 1. Clone the repository

```powershell
git clone <YOUR_REPOSITORY_URL>
cd dukaansathi
```

### 2. Start the backend

Open PowerShell:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

uvicorn app.main:app --reload --host 127.0.0.1 --port 8012
```

Backend health check:

```text
http://127.0.0.1:8012/health
```

Interactive API documentation:

```text
http://127.0.0.1:8012/docs
```

### 3. Configure and start the frontend

Open a second PowerShell terminal:

```powershell
cd frontend

npm install
```

Create `frontend/.env.local` with:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8012
```

Start the frontend:

```powershell
npm run dev
```

Open:

```text
http://localhost:3000
```

Keep both development servers running while using the application.

## Running automated tests

Activate the backend virtual environment:

```powershell
cd backend

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements-dev.txt

python -m pytest -v
```

Latest verified backend test result:

```text
9 passed
```

## Production build

From the frontend directory:

```powershell
npm run build
```

On memory-constrained Windows systems, the following alternative was successfully verified:

```powershell
npx next build --no-lint
```

The latter skips the Next.js lint stage. Type checking and production page generation still run.

## Demo workflow

1. Open DukaanSaathi in the browser.
2. Create a customer or select an existing customer.
3. Choose **Credit sale**.
4. Enter the sale amount and any amount paid immediately.
5. Prepare the transaction.
6. Review the confirmation details.
7. Confirm and save.
8. Check the updated outstanding balance and transaction history.
9. Record a subsequent repayment.
10. Prepare another transaction and cancel it to demonstrate cancellation safety.

### Example transaction

| Operation | Amount |
|---|---:|
| Credit sale | ₹500 |
| Immediate cash repayment | ₹200 |
| Subsequent cash repayment | ₹100 |
| **Outstanding balance** | **₹200** |

A cancelled pending transaction does not change the existing ledger balance.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health |
| POST | `/customers` | Create a customer |
| GET | `/customers` | List customers |
| GET | `/customers/{customer_id}/balance` | View balance |
| GET | `/customers/{customer_id}/transactions` | View transaction history |
| POST | `/transactions/prepare` | Prepare a transaction |
| POST | `/transactions/confirm` | Confirm and save a transaction |
| DELETE | `/transactions/pending/{token}` | Cancel a pending transaction |

## Current limitations

DukaanSaathi is a hackathon MVP and not production-ready accounting software.

- Browser speech recognition depends on browser, operating system, permissions and network availability.
- Speech is transcribed for manual verification; full multilingual AI transaction understanding is not integrated.
- UPI is recorded as a payment method only. No actual UPI payment is initiated.
- The application does not currently provide bank integration or payment settlement.
- Authentication, role-based authorization and multi-shop access controls require further implementation.
- Production deployment requires stronger security, encrypted backups, monitoring, audit controls and operational testing.
- SQLite is used for the prototype; a production deployment may require a managed database.

## Future enhancements

- More robust multilingual voice interaction.
- Automatic extraction of customer names and transaction amounts from speech.
- Customer-facing payment reminders.
- Secure shopkeeper authentication.
- Cloud synchronization and backup.
- Advanced reports and business analytics.

## Documentation

- `docs/ARCHITECTURE.md` — System architecture.
- `docs/DEMO_SCRIPT.md` — Demonstration workflow.

## Project status

**Working hackathon MVP**

- Backend automated tests: 9 passed.
- Frontend production build: successfully verified using `npx next build --no-lint`.
- Credit sale, partial payment and repayment: manually verified.
- Pending transaction cancellation: manually verified.

---

**DukaanSaathi — Making everyday udhaar management simpler for neighbourhood businesses.**