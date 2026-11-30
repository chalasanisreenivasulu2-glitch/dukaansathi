
from uuid import uuid4

from .db import connect


def balance_paise(customer_id: int) -> int:
    with connect() as db:
        row = db.execute("""
            SELECT COALESCE(SUM(
                CASE
                    WHEN kind = 'credit_sale' THEN amount_paise
                    WHEN kind = 'repayment' THEN -amount_paise
                END
            ), 0) AS balance
            FROM transactions
            WHERE customer_id = ?
        """, (customer_id,)).fetchone()

        return int(row["balance"])


def prepare(
    customer_id,
    kind,
    amount_rupees,
    payment_method=None,
    note=None,
    paid_now_rupees=0,
):
    amount_paise = amount_rupees * 100
    paid_now_paise = paid_now_rupees * 100

    with connect() as db:
        customer = db.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,),
        ).fetchone()

    if not customer:
        raise LookupError("Customer not found.")

    if kind == "repayment":
        if paid_now_paise:
            raise ValueError(
                "Immediate payment is only supported for credit sales."
            )

        current = balance_paise(customer_id)

        if amount_paise > current:
            raise ValueError(
                "Repayment cannot exceed the outstanding balance."
            )

    elif kind == "credit_sale":
        if paid_now_paise > amount_paise:
            raise ValueError(
                "Immediate payment cannot exceed the sale amount."
            )

        current = balance_paise(customer_id)

    else:
        raise ValueError("Unsupported transaction type.")

    token = str(uuid4())

    with connect() as db:
        db.execute("""
            INSERT INTO pending_transactions (
                token, customer_id, kind, amount_paise,
                payment_method, note, paid_now_paise
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            token,
            customer_id,
            kind,
            amount_paise,
            payment_method,
            note,
            paid_now_paise,
        ))

    if kind == "credit_sale":
        projected = current + amount_paise - paid_now_paise
    else:
        projected = current - amount_paise

    return {
        "confirmation_token": token,
        "customer_id": customer_id,
        "kind": kind,
        "amount_rupees": amount_rupees,
        "paid_now_rupees": paid_now_rupees,
        "credit_added_rupees": (
            amount_rupees - paid_now_rupees
            if kind == "credit_sale"
            else 0
        ),
        "payment_method": payment_method,
        "current_balance_rupees": current // 100,
        "projected_balance_rupees": projected // 100,
    }


def confirm(token, idempotency_key):
    with connect() as db:
        existing = db.execute(
            "SELECT * FROM transactions WHERE idempotency_key = ?",
            (idempotency_key,),
        ).fetchone()

        if existing:
            return dict(existing)

        pending = db.execute(
            "SELECT * FROM pending_transactions WHERE token = ?",
            (token,),
        ).fetchone()

        if not pending:
            raise LookupError(
                "Confirmation token not found or already used."
            )

        customer_id = pending["customer_id"]
        kind = pending["kind"]
        amount_paise = pending["amount_paise"]
        paid_now_paise = pending["paid_now_paise"]

        current = db.execute("""
            SELECT COALESCE(SUM(
                CASE
                    WHEN kind = 'credit_sale' THEN amount_paise
                    ELSE -amount_paise
                END
            ), 0) AS balance
            FROM transactions
            WHERE customer_id = ?
        """, (customer_id,)).fetchone()["balance"]

        if kind == "repayment" and amount_paise > current:
            raise ValueError(
                "Outstanding balance changed; repayment needs review."
            )

        if kind == "credit_sale" and paid_now_paise > amount_paise:
            raise ValueError("Invalid immediate payment amount.")

        # The connection context commits both entries together.
        cur = db.execute("""
            INSERT INTO transactions (
                customer_id, kind, amount_paise,
                payment_method, idempotency_key, note
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            customer_id,
            kind,
            amount_paise,
            None if kind == "credit_sale" and paid_now_paise else pending["payment_method"],
            idempotency_key,
            pending["note"],
        ))

        transaction_id = cur.lastrowid

        # Record the immediate payment as a separate repayment.
        if kind == "credit_sale" and paid_now_paise:
            db.execute("""
                INSERT INTO transactions (
                    customer_id, kind, amount_paise,
                    payment_method, idempotency_key, note
                )
                VALUES (?, 'repayment', ?, ?, ?, ?)
            """, (
                customer_id,
                paid_now_paise,
                pending["payment_method"],
                f"{idempotency_key}:paid",
                "Immediate payment against credit sale",
            ))

        db.execute(
            "DELETE FROM pending_transactions WHERE token = ?",
            (token,),
        )

        row = db.execute(
            "SELECT * FROM transactions WHERE id = ?",
            (transaction_id,),
        ).fetchone()

        return dict(row)


def cancel(token):
    with connect() as db:
        cur = db.execute(
            "DELETE FROM pending_transactions WHERE token = ?",
            (token,),
        )
        return cur.rowcount > 0


def customer_balance_rupees(customer_id):
    return balance_paise(customer_id) // 100
