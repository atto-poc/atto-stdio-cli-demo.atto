"""HOST_ONLY: bounded partition refinement with actual SQLite and full records."""
import itertools
import json
import sqlite3
import unittest
from collections import deque
from test_contract import A, B, FIX, canonical, parse, run, snapshot


def partitions(items, cap):
    if not items:
        yield ()
    for n in range(1, min(cap, len(items)) + 1):
        for rest in partitions(items[n:], cap):
            yield (items[:n], *rest)


def batch(db, logs, chunks, window, matched_only):
    cache = deque((parse(line, ("uuid", "timestamp", "message")) for line in logs), maxlen=window)
    for lines in chunks:
        if not 1 <= len(lines) <= 32:
            raise ValueError("batch limit")
        events = [parse(line, ("uuid", "level", "message")) for line in lines]
        events = [event for event in events if event["level"] == "error"]
        ids = tuple(dict.fromkeys(event["uuid"] for event in events))
        if not ids:
            continue
        placeholders = ",".join("?" for _ in ids)
        rows = db.execute("""SELECT uuid,
            CASE WHEN typeof(name) = 'text' AND length(CAST(name AS BLOB)) <= 65536 THEN name END,
            CASE WHEN typeof(email) = 'text' AND length(CAST(email AS BLOB)) <= 65536 THEN email END
            FROM users WHERE uuid IN (""" + placeholders + ")", ids)
        users = {}
        for row in rows:
            if any(not isinstance(value, str) for value in row) or canonical(row[0]) != row[0] or row[0] not in ids:
                raise ValueError("invalid database field")
            users[row[0]] = dict(zip(("uuid", "name", "email"), row))
        grouped = {key: snapshot(cache, key) for key in ids}
        for event in events:
            key = event["uuid"]
            user, recent = users.get(key), grouped[key]
            if not matched_only or user is not None or recent:
                yield dict(event=event, user=user, recent_logs=recent)


def outcome(iterator):
    rows = []
    try:
        rows.extend(iterator)
    except ValueError:
        return rows, False
    return rows, True


class BatchRefinement(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript((FIX / "schema.sql").read_text())
        self.logs = (FIX / "application.log").read_text().splitlines()

    def test_every_bounded_partition(self):
        missing = "770e8400-e29b-41d4-a716-446655440000"
        symbols = [(A, "error"), (B, "error"), (missing, "error"), (A, "info"), None]
        count = 0
        for length in range(5):
            for seq in itertools.product(symbols, repeat=length):
                lines = tuple("{" if item is None else json.dumps(dict(uuid=item[0], level=item[1], message=str(i))) for i, item in enumerate(seq))
                for window, matched_only in itertools.product((1, 100), (False, True)):
                    expected, success = outcome(run(self.db, self.logs, lines, window, matched_only))
                    for chunks in partitions(lines, 3):
                        actual, ok = outcome(batch(self.db, self.logs, chunks, window, matched_only))
                        self.assertEqual(ok, success)
                        if ok:
                            self.assertEqual(actual, expected)
                        else:
                            self.assertEqual(actual, expected[:len(actual)])
                        count += 1
        self.assertEqual(count, 19724)

    def test_database_bounds_fail_whole_batch(self):
        self.db.execute("UPDATE users SET name = ? WHERE uuid = ?", (b"not text", A))
        lines = tuple(json.dumps(dict(uuid=key, level="error", message="x")) for key in (B, A))
        self.assertEqual(outcome(batch(self.db, self.logs, (lines,), 100, False)), ([], False))
        rows, ok = outcome(batch(self.db, self.logs, ((lines[0],), (lines[1],)), 100, False))
        self.assertFalse(ok)
        self.assertEqual(len(rows), 1)
