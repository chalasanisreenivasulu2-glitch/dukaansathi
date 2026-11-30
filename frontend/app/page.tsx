
"use client";

import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Customer = {
  id: number;
  name: string;
  phone?: string | null;
};

type PendingTransaction = {
  confirmation_token: string;
  kind: "credit_sale" | "repayment";
  amount_rupees: number;
  paid_now_rupees?: number;
  projected_balance_rupees: number;
};

type Transaction = {
  id: number;
  kind: string;
  amount_paise: number;
  payment_method?: string;
  note?: string;
  created_at?: string;
};

async function request(path: string, options?: RequestInit) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {}),
    },
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }

  return data;
}

export default function Home() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [customerId, setCustomerId] = useState("");
  const [newCustomer, setNewCustomer] = useState("");
  const [kind, setKind] = useState<"credit_sale" | "repayment">("credit_sale");
  const [amount, setAmount] = useState("500");
  const [paidNow, setPaidNow] = useState("0");
  const [paymentMethod, setPaymentMethod] = useState("cash");

  const [balance, setBalance] = useState<number | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [pending, setPending] = useState<PendingTransaction | null>(null);

  const [transcript, setTranscript] = useState("");
  const [status, setStatus] = useState("Ready");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadCustomers() {
    const data = await request("/customers");
    setCustomers(Array.isArray(data) ? data : data.customers || []);
  }

  async function loadCustomerDetails(id: string) {
    if (!id) {
      setBalance(null);
      setTransactions([]);
      return;
    }

    const [balanceData, historyData] = await Promise.all([
      request(`/customers/${id}/balance`),
      request(`/customers/${id}/transactions`),
    ]);

    setBalance(balanceData.outstanding_balance_rupees);

    const rows = Array.isArray(historyData)
      ? historyData
      : historyData.transactions || [];

    setTransactions(rows);
  }

  useEffect(() => {
    loadCustomers().catch((error) => setMessage(error.message));
  }, []);

  useEffect(() => {
    if (customerId) {
      loadCustomerDetails(customerId).catch((error) =>
        setMessage(error.message)
      );
    } else {
      setBalance(null);
      setTransactions([]);
    }
  }, [customerId]);

  async function createCustomer() {
    if (!newCustomer.trim()) {
      setMessage("Enter a customer name.");
      return;
    }

    setBusy(true);
    try {
      const customer = await request("/customers", {
        method: "POST",
        body: JSON.stringify({ name: newCustomer.trim() }),
      });

      await loadCustomers();
      setCustomerId(String(customer.id));
      setNewCustomer("");
      setMessage(`Customer created: ${customer.name}`);
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function prepareTransaction() {
    if (!customerId) {
      setMessage("Please select a customer first.");
      return;
    }

    const amountValue = Number(amount);
    const paidValue = Number(paidNow);

    if (!Number.isInteger(amountValue) || amountValue <= 0) {
      setMessage("Enter a valid transaction amount in whole rupees.");
      return;
    }

    if (!Number.isInteger(paidValue) || paidValue < 0) {
      setMessage("Enter a valid immediate payment.");
      return;
    }

    if (kind === "credit_sale" && paidValue > amountValue) {
      setMessage("Immediate payment cannot exceed the sale amount.");
      return;
    }

    if (kind === "repayment" && paidValue !== 0) {
      setMessage("Immediate payment is only used for credit sales.");
      return;
    }

    setBusy(true);
    try {
      const data = await request("/transactions/prepare", {
        method: "POST",
        body: JSON.stringify({
          customer_id: Number(customerId),
          kind,
          amount_rupees: amountValue,
          paid_now_rupees: kind === "credit_sale" ? paidValue : 0,
          payment_method: paymentMethod,
        }),
      });

      setPending({ ...data, kind });
      setMessage("Please review the transaction before confirming.");
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmTransaction() {
    if (!pending) return;

    setBusy(true);
    try {
      await request("/transactions/confirm", {
        method: "POST",
        body: JSON.stringify({
          confirmation_token: pending.confirmation_token,
          idempotency_key: `web-${crypto.randomUUID()}`,
        }),
      });

      setPending(null);
      await loadCustomerDetails(customerId);
      setMessage("Transaction saved successfully.");

      if ("speechSynthesis" in window && balance !== null) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(
          new SpeechSynthesisUtterance("Transaction saved successfully.")
        );
      }
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function cancelTransaction() {
    if (!pending) return;

    setBusy(true);
    try {
      await request(
        `/transactions/pending/${pending.confirmation_token}`,
        { method: "DELETE" }
      );

      setPending(null);
      setMessage("Pending transaction cancelled. No ledger entry was saved.");
      await loadCustomerDetails(customerId);
    } catch (error: any) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  function listen() {
    const SpeechRecognition =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setStatus("Speech recognition unavailable. Please use the form.");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "hi-IN";
    recognition.interimResults = false;

    recognition.onstart = () => setStatus("Listening...");
    recognition.onerror = () => setStatus("Speech recognition failed.");
    recognition.onresult = (event: any) => {
      setTranscript(event.results[0][0].transcript);
      setStatus("Speech captured. Verify the details manually.");
    };
    recognition.onend = () =>
      setStatus((current: string) =>
        current === "Listening..." ? "Ready" : current
      );

    recognition.start();
  }

  return (
    <main>
      <p className="muted">VOICE-FIRST CUSTOMER CREDIT LEDGER</p>
      <h1>DukaanSaathi</h1>
      <p className="muted">
        A simple digital udhaar assistant for kirana stores.
      </p>

      <section className="card">
        <h2>1. Voice assistant</h2>
        <div className="row">
          <button className="mic" onClick={listen}>
            🎙 Speak
          </button>
          <strong>{status}</strong>
        </div>
        <p className="muted">
          Try: "Ramesh ne 500 rupaye ka samaan liya."
        </p>
        <div className="transcript">
          {transcript || "Your speech transcript will appear here."}
        </div>
        <p className="muted">
          Speech is transcribed only. Always verify transaction details
          in the form before saving.
        </p>
      </section>

      <section className="card">
        <h2>2. Customer management</h2>

        <label>Select customer</label>
        <p>
          <select
            value={customerId}
            onChange={(e) => {
              setCustomerId(e.target.value);
              setPending(null);
              setMessage("");
            }}
          >
            <option value="">Choose a customer</option>
            {customers.map((customer) => (
              <option key={customer.id} value={customer.id}>
                {customer.name} (#{customer.id})
              </option>
            ))}
          </select>
        </p>

        <label>New customer name</label>
        <p>
          <input
            value={newCustomer}
            onChange={(e) => setNewCustomer(e.target.value)}
            placeholder="Enter customer name"
          />
        </p>

        <button onClick={createCustomer} disabled={busy}>
          Create customer
        </button>

        {customerId && (
          <p className="big">
            Outstanding balance: ₹{balance ?? "..."}
          </p>
        )}
      </section>

      <section className="card">
        <h2>3. Record a transaction</h2>

        <label>Transaction type</label>
        <p>
          <select
            value={kind}
            onChange={(e) => {
              setKind(e.target.value as "credit_sale" | "repayment");
              setPending(null);
              setPaidNow("0");
            }}
          >
            <option value="credit_sale">Credit sale (Udhaar)</option>
            <option value="repayment">Customer repayment</option>
          </select>
        </p>

        <label>
          {kind === "credit_sale" ? "Sale amount (₹)" : "Repayment amount (₹)"}
        </label>
        <p>
          <input
            type="number"
            min="1"
            step="1"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </p>

        {kind === "credit_sale" && (
          <>
            <label>Amount paid now (₹)</label>
            <p>
              <input
                type="number"
                min="0"
                step="1"
                value={paidNow}
                onChange={(e) => setPaidNow(e.target.value)}
              />
            </p>
            <p className="muted">
              Remaining credit = sale amount minus amount paid now.
            </p>
          </>
        )}

        <label>Payment method</label>
        <p>
          <select
            value={paymentMethod}
            onChange={(e) => setPaymentMethod(e.target.value)}
          >
            <option value="cash">Cash</option>
            <option value="upi">UPI (record only)</option>
            <option value="other">Other</option>
          </select>
        </p>

        <button onClick={prepareTransaction} disabled={busy || !!pending}>
          Prepare transaction
        </button>

        {pending && (
          <div className="card">
            <h3>Confirmation required</h3>
            <p>
              Type: {pending.kind === "credit_sale" ? "Credit sale" : "Repayment"}
            </p>
            <p>Amount: ₹{pending.amount_rupees}</p>
            {pending.kind === "credit_sale" && (
              <p>Paid now: ₹{pending.paid_now_rupees ?? 0}</p>
            )}
            <p>
              Projected outstanding balance: ₹
              {pending.projected_balance_rupees}
            </p>
            <div className="row">
              <button onClick={confirmTransaction} disabled={busy}>
                Confirm and save
              </button>
              <button onClick={cancelTransaction} disabled={busy}>
                Cancel
              </button>
            </div>
          </div>
        )}
      </section>

      <section className="card">
        <h2>4. Transaction history</h2>

        {!customerId ? (
          <p className="muted">Select a customer to view transaction history.</p>
        ) : transactions.length === 0 ? (
          <p className="muted">No transactions recorded yet.</p>
        ) : (
          <div>
            {transactions.map((transaction, index) => (
              <div key={transaction.id ?? index}>
                <p>
                  <strong>
                    {transaction.kind === "credit_sale"
                      ? "Credit sale"
                      : "Repayment"}
                  </strong>
                  {" — "}
                  ₹{(transaction.amount_paise / 100).toFixed(2)}
                </p>
                <p className="muted">
                  {transaction.payment_method || "Payment method not specified"}
                  {transaction.created_at
                    ? ` • ${transaction.created_at}`
                    : ""}
                </p>
                <hr />
              </div>
            ))}
          </div>
        )}
      </section>

      {message && (
        <section className="card" role="status">
          {message}
        </section>
      )}
    </main>
  );
}
