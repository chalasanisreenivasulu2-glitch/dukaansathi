# Test Report

Tests are supplied in `backend/tests/test_ledger.py`.

Run them locally with:
`cd backend`
`pip install -r requirements-dev.txt`
`pytest -q`

The test suite covers confirmed credit sales, repayment balance reduction, overpayment rejection,
unconfirmed/pending transaction isolation, and read-only balance enquiry.

This archive has not been executed on your computer. Run the tests in your environment and use
the actual pytest output as the authoritative result.
