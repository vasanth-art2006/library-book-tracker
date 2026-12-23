import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

import server


class LibraryApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.previous_database_path = server.DATABASE_PATH
        server.DATABASE_PATH = Path(self.temp_dir.name) / "test-library.db"
        server.initialize_database()
        self.httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.LibraryHandler)
        self.thread = threading.Thread(target=self.httpd.serve_forever)
        self.thread.start()
        self.connection = HTTPConnection("127.0.0.1", self.httpd.server_port)

    def tearDown(self):
        self.connection.close()
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join()
        server.DATABASE_PATH = self.previous_database_path
        self.temp_dir.cleanup()

    def request_json(self, method, path, payload=None):
        body = json.dumps(payload) if payload is not None else None
        headers = {"Content-Type": "application/json"} if body else {}
        self.connection.request(method, path, body=body, headers=headers)
        response = self.connection.getresponse()
        result = json.loads(response.read())
        return response.status, result

    def test_create_list_and_update_book(self):
        status, created = self.request_json(
            "POST", "/api/books", {"title": "The Left Hand of Darkness", "author": "Ursula K. Le Guin"}
        )
        self.assertEqual(status, 201)
        self.assertFalse(created["issued"])

        status, books = self.request_json("GET", "/api/books")
        self.assertEqual(status, 200)
        self.assertEqual(books, [created])

        status, updated = self.request_json(
            "PATCH", f"/api/books/{created['id']}", {"issued": True}
        )
        self.assertEqual(status, 200)
        self.assertTrue(updated["issued"])

    def test_rejects_blank_title_and_unknown_book(self):
        status, error = self.request_json("POST", "/api/books", {"title": "   "})
        self.assertEqual(status, 400)
        self.assertIn("Title", error["error"])

        status, error = self.request_json(
            "PATCH", f"/api/books/{'0' * 32}", {"issued": True}
        )
        self.assertEqual(status, 404)
        self.assertEqual(error["error"], "Book not found.")


if __name__ == "__main__":
    unittest.main()
