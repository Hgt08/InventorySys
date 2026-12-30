# Add stock item (fictional data only)

Files: `static/index.html` (form), `static/validate.js` (client rules), `server.py` (handler), `schema.sql` (table and parameterized insert), `tests/`.

## Run
Needs Python 3.8+, no packages. From this folder:

    python3 server.py        # open http://127.0.0.1:8000  (Windows: py server.py)

Data goes to `items.db`, created on first run. Delete it to reset.

## Rules (client and server)
- Name: trimmed, must not be empty.
- Quantity: whole number from 1 to 9007199254740991. The server requires a JSON integer, so `"3"`, `true` and `2.0` are rejected.
- The table also has CHECK constraints as a backstop.

## API: POST /api/items (Content-Type: application/json)
201 saved; 400 invalid input; 404 wrong path; 413 body over 10,000 bytes; 415 wrong content type; 500 database error.

Valid request (macOS/Linux shell):

    curl -i http://127.0.0.1:8000/api/items -H 'Content-Type: application/json' -d '{"name":"  Blue widget  ","quantity":3}'

    201 {"item": {"id": 1, "name": "Blue widget", "quantity": 3}}    (id 1 on a new database)

Invalid request:

    curl -i http://127.0.0.1:8000/api/items -H 'Content-Type: application/json' -d '{"name":"   ","quantity":3}'

    400 {"error": "Enter an item name."}

## Check that invalid input was not saved
Run this before and after the invalid request; the output must not change:

    python3 -c "import sqlite3; print(sqlite3.connect('items.db').execute('SELECT * FROM items').fetchall())"

Observed after the valid request, and again after the invalid one: `[(1, 'Blue widget', 3)]`

## Tests
    python3 -m unittest discover -s tests -v    # 4 server tests, temporary database
    node --test tests/validate.test.js          # 2 client rule tests (optional, Node 18+)

The server tests count the stored rows after every rejected request.

## Scope
A local demo bound to 127.0.0.1. It has no authentication, rate limiting or duplicate-submission protection on the server.
