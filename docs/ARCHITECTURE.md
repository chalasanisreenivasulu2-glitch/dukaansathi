# DukaanSaathi Architecture

## Trust boundaries
- Browser captures speech and displays transcript.
- Speech recognition is not considered authoritative.
- User reviews extracted details and explicitly confirms.
- API validates all values and owns financial calculations.
- SQLite is the local quick-start database; PostgreSQL is the recommended deployment database.

## Transaction lifecycle
`captured -> parsed/reviewed -> prepared -> confirmed -> persisted`

A prepared transaction does not affect the ledger. Only confirmation creates a ledger row.
A unique idempotency key prevents duplicate confirmation requests from creating duplicate transactions.

## Balance
Outstanding balance = sum(credit sales) - sum(repayments), calculated from persisted ledger entries.

## Production hardening before real shops
Authentication and store-level authorization; PostgreSQL migrations; database backups;
encryption in transit and at rest; rate limiting; audit retention; concurrency tests;
idempotency policy; observability; privacy notices; ASR provider evaluation across target languages.
