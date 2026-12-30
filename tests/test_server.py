import json, sqlite3, sys, tempfile, threading, unittest
from contextlib import closing
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import make_server


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        self.server = make_server(self.db, port=0)
        self.server.RequestHandlerClass.func.log_message = lambda *a: None
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def post(self, body, content_type="application/json"):
        url = f"http://127.0.0.1:{self.server.server_port}/api/items"
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        try:
            with urlopen(Request(url, raw, {"Content-Type": content_type})) as r:
                return r.status, json.load(r)
        except HTTPError as e:
            with e:
                return e.code, json.load(e)

    def rows(self):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute("SELECT name, quantity FROM items ORDER BY id").fetchall()

    def test_valid_item_is_trimmed_and_saved(self):
        status, data = self.post({"name": "  Blue widget  ", "quantity": 3})
        self.assertEqual((status, data["item"]["name"]), (201, "Blue widget"))
        self.assertEqual(self.rows(), [("Blue widget", 3)])

    def test_invalid_input_is_not_saved(self):
        good = {"name": "Widget", "quantity": 1}
        bad = [{**good, "name": n} for n in ["", "   ", "\ufeff", "\ud800", None, 5]]
        bad += [{**good, "quantity": q} for q in [0, -1, 1.5, 2.0, "3", True, None, 2**53]]
        bad += [{}, [], {"name": "Widget"}]
        bad += [b"{broken", b"\xff"]
        for body in bad:
            with self.subTest(body=body):
                self.assertEqual(self.post(body)[0], 400)
                self.assertEqual(self.rows(), [])

    def test_wrong_type_and_oversize_are_not_saved(self):
        self.assertEqual(self.post({"name": "A", "quantity": 1}, "text/plain")[0], 415)
        self.assertEqual(self.post({"name": "A" * 20000, "quantity": 1})[0], 413)
        self.assertEqual(self.rows(), [])

    def test_sql_text_is_stored_as_plain_data(self):
        name = "x'); DROP TABLE items; --"
        self.assertEqual(self.post({"name": name, "quantity": 1})[0], 201)
        self.assertEqual(self.rows(), [(name, 1)])


if __name__ == "__main__":
    unittest.main()
