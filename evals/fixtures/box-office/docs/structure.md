# Structure

```
boxoffice/
  app.py          the App: a store and a call() entry point
  router.py       the route table and the dispatcher
  routes/         handler functions: customers, events, orders, tickets
  customers.py    customer records
  events.py       events and seat counts
  tickets.py      ticket records: issue, find, check in, refund
  orders.py       sales and refunds across tickets and payments
  payments.py     the payment ledger
  codes.py        ticket code formats
  money.py        amount checks and the service fee
  authz.py        sign-in and access rules
  idempotency.py  stored responses for repeated requests
  cache.py        read cache for ticket holders
  store.py        in-memory record store with JSON dump and load
  clock.py        the one place that reads the time (tests freeze it)
  errors.py       errors with a status code
  seed.py         demo data and old-format imports
tests/            unittest, one file per module; helpers.AppCase gives an
                  app with a frozen clock and a few records
docs/
  10_features/    feature specs (archived/ once shipped)
```

## Conventions

- A route handler is `handler(ctx, params) -> (status, body)`.
- Core functions take the store first.
- Errors are raised as `AppError` subclasses. The dispatcher turns them
  into a status and a body.
