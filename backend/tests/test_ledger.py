import os
import tempfile
import pytest
from fastapi.testclient import TestClient

# Use a temporary database before importing the app.
from app import db
from app.main import app

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    with TestClient(app) as c:
        yield c

def test_credit_sale_requires_confirmation_and_updates_balance(client):
    customer = client.post("/customers", json={"name": "Ramesh Kumar"}).json()
    prepared = client.post("/transactions/prepare", json={
        "customer_id": customer["id"], "kind": "credit_sale",
        "amount_rupees": 500, "payment_method": "cash"
    }).json()
    assert client.get(f'/customers/{customer["id"]}/balance').json()["outstanding_balance_rupees"] == 0
    result = client.post("/transactions/confirm", json={
        "confirmation_token": prepared["confirmation_token"],
        "idempotency_key": "sale-test-0001"
    })
    assert result.status_code == 200
    assert result.json()["outstanding_balance_rupees"] == 500

def test_repayment_reduces_balance(client):
    customer = client.post("/customers", json={"name": "Ramesh"}).json()
    sale = client.post("/transactions/prepare", json={
        "customer_id": customer["id"], "kind": "credit_sale", "amount_rupees": 500
    }).json()
    client.post("/transactions/confirm", json={
        "confirmation_token": sale["confirmation_token"], "idempotency_key": "sale-test-0002"
    })
    repayment = client.post("/transactions/prepare", json={
        "customer_id": customer["id"], "kind": "repayment",
        "amount_rupees": 200, "payment_method": "upi"
    }).json()
    result = client.post("/transactions/confirm", json={
        "confirmation_token": repayment["confirmation_token"], "idempotency_key": "repay-test-01"
    })
    assert result.json()["outstanding_balance_rupees"] == 300

def test_repayment_cannot_exceed_balance(client):
    customer = client.post("/customers", json={"name": "Meena"}).json()
    result = client.post("/transactions/prepare", json={
        "customer_id": customer["id"], "kind": "repayment", "amount_rupees": 100
    })
    assert result.status_code == 409

def test_cancelled_pending_transaction_does_not_change_balance(client):
    customer = client.post("/customers", json={"name": "Arun"}).json()
    client.post("/transactions/prepare", json={
        "customer_id": customer["id"], "kind": "credit_sale", "amount_rupees": 250
    })
    assert client.get(f'/customers/{customer["id"]}/balance').json()["outstanding_balance_rupees"] == 0

def test_balance_enquiry_is_read_only(client):
    customer = client.post("/customers", json={"name": "Latha"}).json()
    before = client.get(f'/customers/{customer["id"]}/transactions').json()
    client.get(f'/customers/{customer["id"]}/balance')
    after = client.get(f'/customers/{customer["id"]}/transactions').json()
    assert before == after


def test_partial_payment_updates_balance_and_records_both_entries(client):
    customer = client.post("/customers", json={"name": "Kiran"}).json()

    prepared_response = client.post("/transactions/prepare", json={
        "customer_id": customer["id"],
        "kind": "credit_sale",
        "amount_rupees": 500,
        "paid_now_rupees": 200,
        "payment_method": "cash"
    })
    assert prepared_response.status_code == 200
    prepared = prepared_response.json()

    # No ledger change before explicit confirmation.
    balance_before = client.get(
        f'/customers/{customer["id"]}/balance'
    ).json()["outstanding_balance_rupees"]
    assert balance_before == 0

    result = client.post("/transactions/confirm", json={
        "confirmation_token": prepared["confirmation_token"],
        "idempotency_key": "partial-sale-test-01"
    })

    assert result.status_code == 200
    assert result.json()["outstanding_balance_rupees"] == 300

    transactions = client.get(
        f'/customers/{customer["id"]}/transactions'
    ).json()
    assert len(transactions) == 2


def test_cancel_pending_transaction_prevents_confirmation(client):
    customer = client.post("/customers", json={"name": "Arun"}).json()

    prepared = client.post("/transactions/prepare", json={
        "customer_id": customer["id"],
        "kind": "credit_sale",
        "amount_rupees": 250
    }).json()

    token = prepared["confirmation_token"]

    cancelled = client.delete(f"/transactions/pending/{token}")
    assert cancelled.status_code == 200

    confirmation = client.post("/transactions/confirm", json={
        "confirmation_token": token,
        "idempotency_key": "cancel-test-0001"
    })
    assert confirmation.status_code == 404

    balance = client.get(
        f'/customers/{customer["id"]}/balance'
    ).json()["outstanding_balance_rupees"]
    assert balance == 0


def test_immediate_payment_cannot_exceed_sale_amount(client):
    customer = client.post("/customers", json={"name": "Meena"}).json()

    response = client.post("/transactions/prepare", json={
        "customer_id": customer["id"],
        "kind": "credit_sale",
        "amount_rupees": 500,
        "paid_now_rupees": 600,
        "payment_method": "cash"
    })

    assert response.status_code == 409


def test_duplicate_confirmation_does_not_duplicate_entries(client):
    customer = client.post("/customers", json={"name": "Ravi"}).json()

    prepared = client.post("/transactions/prepare", json={
        "customer_id": customer["id"],
        "kind": "credit_sale",
        "amount_rupees": 400
    }).json()

    payload = {
        "confirmation_token": prepared["confirmation_token"],
        "idempotency_key": "duplicate-test-01"
    }

    first = client.post("/transactions/confirm", json=payload)
    second = client.post("/transactions/confirm", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200

    transactions = client.get(
        f'/customers/{customer["id"]}/transactions'
    ).json()
    assert len(transactions) == 1

    balance = client.get(
        f'/customers/{customer["id"]}/balance'
    ).json()["outstanding_balance_rupees"]
    assert balance == 400
