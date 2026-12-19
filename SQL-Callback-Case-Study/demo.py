"""Run with Python 3. No external packages needed."""
import csv
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUERY = (HERE / "callback_queue.sql").read_text(encoding="utf-8")
CUTOFF = "2026-01-15T10:00:00Z"
ROWS = [
    ("Billing", "SAMPLE-C", "2026-01-15T09:31:00Z"),
    ("Billing", "SAMPLE-D", "2026-01-15T09:38:00Z"),
    ("Booking", "SAMPLE-A", "2026-01-15T09:08:00Z"),
    ("General", "SAMPLE-F", "2026-01-15T09:50:00Z"),
]


def load(db, records):
    db.execute("""CREATE TABLE call_events (
        event_seq INTEGER PRIMARY KEY, caller_id TEXT NOT NULL,
        queue_name TEXT NOT NULL, occurred_at TEXT NOT NULL,
        direction TEXT NOT NULL, outcome TEXT NOT NULL
    )""")
    distinct = {}
    for row in records:
        record = (int(row[0]), *row[1:])
        key = record[0]
        if key in distinct and distinct[key] != record:
            raise ValueError(f"Conflicting payload for event {key}")
        distinct[key] = record
    db.executemany("INSERT INTO call_events VALUES (?,?,?,?,?,?)", distinct.values())


def report(db, as_of):
    return db.execute(QUERY, {"as_of": as_of}).fetchall()


def main():
    with (HERE / "sample_calls.csv").open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)
        records = list(reader)

    with sqlite3.connect(":memory:") as db:
        load(db, records)
        actual = report(db, CUTOFF)
        assert actual == ROWS, actual
        assert report(db, "2026-01-15T10:06:00Z") == ROWS[:-1]
        assert db.execute("SELECT COUNT(*) FROM call_events").fetchone() == (14,)
    with sqlite3.connect(":memory:") as db:
        load(db, reversed(records))
        assert report(db, CUTOFF) == ROWS
    with sqlite3.connect(":memory:") as db:
        try:
            load(db, [*records, ["2", "CONFLICT", *records[1][2:]]])
        except ValueError:
            pass
        else:
            raise AssertionError("Conflicting replay should fail")

    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("queue_name", "caller_id", "latest_miss_utc"))
    out.writerows(actual)


if __name__ == "__main__":
    main()
