# Library Book Tracker

A small web app for cataloging books, searching by title, and tracking whether each book is available or on loan. The Python standard-library server exposes the API and stores the collection in `library.db` using SQLite.

## Run locally

```powershell
python server.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The database is created automatically next to `server.py`.

## Run tests

```powershell
python -m unittest
```
