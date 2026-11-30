
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .db import init_db, connect
from .schemas import (
    CustomerCreate,
    PrepareTransaction,
    ConfirmTransaction,
)
from . import ledger


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="DukaanSaathi API",
    version="0.2.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "dukaansaathi-api",
    }


@app.post("/customers")
def create_customer(payload: CustomerCreate):
    with connect() as db:
        cur = db.execute(
            "INSERT INTO customers(name, phone) VALUES (?, ?)",
            (payload.name.strip(), payload.phone),
        )

        return {
            "id": cur.lastrowid,
            "name": payload.name.strip(),
            "phone": payload.phone,
        }


@app.get("/customers")
def list_customers():
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM customers ORDER BY name"
        ).fetchall()

        return [dict(row) for row in rows]


@app.get("/customers/{customer_id}/balance")
def get_balance(customer_id: int):
    with connect() as db:
        customer = db.execute(
            "SELECT id, name FROM customers WHERE id=?",
            (customer_id,),
        ).fetchone()

    if not customer:
        raise HTTPException(404, "Customer not found")

    return {
        "customer_id": customer_id,
        "customer_name": customer["name"],
        "outstanding_balance_rupees":
            ledger.customer_balance_rupees(customer_id),
    }


@app.get("/customers/{customer_id}/transactions")
def get_transactions(customer_id: int):
    with connect() as db:
        rows = db.execute(
            """SELECT * FROM transactions
               WHERE customer_id=?
               ORDER BY id DESC""",
            (customer_id,),
        ).fetchall()

        return [dict(row) for row in rows]


@app.post("/transactions/prepare")
def prepare_transaction(payload: PrepareTransaction):
    try:
        return ledger.prepare(
            payload.customer_id,
            payload.kind,
            payload.amount_rupees,
            payload.payment_method,
            payload.note,
            payload.paid_now_rupees,
        )
    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.post("/transactions/confirm")
def confirm_transaction(payload: ConfirmTransaction):
    try:
        row = ledger.confirm(
            payload.confirmation_token,
            payload.idempotency_key,
        )

        balance = ledger.customer_balance_rupees(
            row["customer_id"]
        )

        return {
            "transaction": row,
            "outstanding_balance_rupees": balance,
            "message": "Transaction saved successfully",
        }

    except LookupError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(409, str(e))


@app.delete("/transactions/pending/{token}")
def cancel_transaction(token: str):
    if not ledger.cancel(token):
        raise HTTPException(
            404,
            "Pending transaction not found.",
        )

    return {
        "message": "Pending transaction cancelled successfully."
    }
