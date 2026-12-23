import json
import re
import sqlite3
import uuid
from contextlib import closing
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
DATABASE_PATH = ROOT / "library.db"
BOOK_ROUTE = re.compile(r"^/api/books/([a-f0-9]{32})$")
MAX_REQUEST_BYTES = 16_384


def initialize_database():
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT '',
                issued INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        connection.commit()


def book_from_row(row):
    return {
        "id": row[0],
        "title": row[1],
        "author": row[2],
        "issued": bool(row[3]),
    }


class LibraryHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid Content-Length header."})
            return None

        if length <= 0:
            self.send_json(400, {"error": "A JSON request body is required."})
            return None
        if length > MAX_REQUEST_BYTES:
            self.send_json(413, {"error": "Request body is too large."})
            return None

        try:
            payload = json.loads(self.rfile.read(length))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Request body must be valid JSON."})
            return None
        if not isinstance(payload, dict):
            self.send_json(400, {"error": "Request body must be a JSON object."})
            return None
        return payload

    def do_GET(self):
        if urlsplit(self.path).path != "/api/books":
            if urlsplit(self.path).path.startswith("/api/"):
                self.send_json(404, {"error": "API route not found."})
                return
            super().do_GET()
            return

        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            rows = connection.execute(
                "SELECT id, title, author, issued FROM books ORDER BY rowid DESC"
            ).fetchall()
        self.send_json(200, [book_from_row(row) for row in rows])

    def do_POST(self):
        if urlsplit(self.path).path != "/api/books":
            self.send_json(404, {"error": "API route not found."})
            return

        payload = self.read_json()
        if payload is None:
            return
        title = payload.get("title")
        author = payload.get("author", "")
        if not isinstance(title, str) or not title.strip() or len(title.strip()) > 120:
            self.send_json(400, {"error": "Title must be between 1 and 120 characters."})
            return
        if not isinstance(author, str) or len(author.strip()) > 100:
            self.send_json(400, {"error": "Author must be at most 100 characters."})
            return

        book = {
            "id": uuid.uuid4().hex,
            "title": title.strip(),
            "author": author.strip(),
            "issued": False,
        }
        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            connection.execute(
                "INSERT INTO books (id, title, author, issued) VALUES (?, ?, ?, ?)",
                (book["id"], book["title"], book["author"], 0),
            )
            connection.commit()
        self.send_json(201, book)

    def do_PATCH(self):
        match = BOOK_ROUTE.fullmatch(urlsplit(self.path).path)
        if not match:
            self.send_json(404, {"error": "Book not found."})
            return

        payload = self.read_json()
        if payload is None:
            return
        issued = payload.get("issued")
        if not isinstance(issued, bool):
            self.send_json(400, {"error": "The issued field must be true or false."})
            return

        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            cursor = connection.execute(
                "UPDATE books SET issued = ? WHERE id = ?",
                (int(issued), match.group(1)),
            )
            if cursor.rowcount == 0:
                self.send_json(404, {"error": "Book not found."})
                return
            connection.commit()
            row = connection.execute(
                "SELECT id, title, author, issued FROM books WHERE id = ?",
                (match.group(1),),
            ).fetchone()
        self.send_json(200, book_from_row(row))


def main():
    initialize_database()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), LibraryHandler)
    print("Library Book Tracker is running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Library Book Tracker.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
