# boxoffice

Ticket sales for live events. Customers buy tickets for an event, look
them up by code and ask for refunds. Staff create events and check
tickets in at the door.

Stdlib only (Python 3.11+). There is no web server. `boxoffice/routes`
holds handler functions that take a context dict and a params dict and
return `(status, body)`. A thin adapter (not in this repo) serves them.

## Run the tests

    python3 -m unittest discover -s tests

## Layout

See `docs/structure.md`.
