import json
import re
import os
import sqlite3
from contextlib import closing
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
MAX_BODY = 10_000
MAX_QUANTITY = 2**53 - 1
EDGE_SPACE = re.compile(r"^[\s\ufeff]+|[\s\ufeff]+$")


def init_db(db_path):
    with closing(sqlite3.connect(db_path)) as db:
        db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))


def validate(data):
    """Return (name, quantity) or raise ValueError with a user-facing message."""
    if not isinstance(data, dict):
        raise ValueError("Send a JSON object.")
    name = data.get("name")
    name = EDGE_SPACE.sub("", name) if isinstance(name, str) else ""
    if not name:
        raise ValueError("Enter an item name.")
    if any("\ud800" <= c <= "\udfff" for c in name):
        raise ValueError("Item name contains invalid characters.")
    quantity = data.get("quantity")
    # type() rather than isinstance(): True is an int subclass and must fail.
    if type(quantity) is not int or not 0 < quantity <= MAX_QUANTITY:
        raise ValueError("Quantity must be a positive whole number.")
    return name, quantity


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, db_path, **kwargs):
        self.db_path = db_path
        super().__init__(*args, directory=str(ROOT / "static"), **kwargs)

    def reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/api/items":
            return self.reply(404, {"error": "Not found."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Use Content-Type: application/json."})
        try:
            length = int(self.headers.get("Content-Length", ""))
            if length < 0:
                raise ValueError
        except ValueError:
            return self.reply(400, {"error": "Invalid Content-Length."})
        if length > MAX_BODY:
            return self.reply(413, {"error": "Request is too large."})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, RecursionError):
            return self.reply(400, {"error": "Send valid JSON."})
        try:
            name, quantity = validate(data)
        except ValueError as error:
            return self.reply(400, {"error": str(error)})
        try:
            with closing(sqlite3.connect(self.db_path)) as db, db:
                cursor = db.execute(
                    "INSERT INTO items (name, quantity) VALUES (?, ?)", (name, quantity)
                )
        except sqlite3.Error:
            self.log_error("database insert failed")
            return self.reply(500, {"error": "The item could not be saved."})
        self.reply(201, {"item": {"id": cursor.lastrowid, "name": name, "quantity": quantity}})


def make_server(db_path, port=8000, host="127.0.0.1"):
    init_db(db_path)
    return ThreadingHTTPServer((host, port), partial(Handler, db_path=db_path))


if __name__ == "__main__":
    port = os.environ.get("PORT")
    server = make_server(
        os.environ.get("DB_PATH", ROOT / "items.db"),
        port=int(port or 8000),
        host="0.0.0.0" if port else "127.0.0.1",
    )
    print("Listening on port", port if port else "8000: open http://127.0.0.1:8000", flush=True)
    server.serve_forever()
