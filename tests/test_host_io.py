"""HOST_ONLY: real-file cursor and read-only SQLite acceptance oracle."""
import os
import sqlite3
import tempfile
import unittest
from collections import deque
from pathlib import Path


class TailCursor:
    """Bounded, explicit polling reference; fail closed on detected replacement."""
    def __init__(self, path, capacity=100, limit=65536, chunk=4096):
        if not 1 <= capacity <= 10000 or not 1 <= chunk <= limit <= 65536:
            raise ValueError("invalid bounds")
        self.path = Path(path)
        self.capacity, self.limit, self.chunk = capacity, limit, chunk
        self.file = self.path.open("rb", buffering=0)
        self.identity = self._identity(os.fstat(self.file.fileno()))
        self.pending = bytearray()
        self.recent = deque(maxlen=capacity)
        try:
            self._read_to(os.fstat(self.file.fileno()).st_size)
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _identity(st):
        return (st.st_dev, st.st_ino)

    def _read_to(self, end):
        while self.file.tell() < end:
            data = self.file.read(min(self.chunk, end - self.file.tell()))
            if not data:
                raise OSError("file truncated during read")
            for byte in data:
                if byte == 10:
                    self.recent.append(bytes(self.pending).decode("utf-8", errors="strict"))
                    self.pending.clear()
                else:
                    if len(self.pending) == self.limit:
                        raise ValueError("line too long")
                    self.pending.append(byte)

    def poll(self):
        try:
            stat = self.path.stat()
            if self._identity(stat) != self.identity or stat.st_size < self.file.tell():
                raise OSError("log replaced or truncated")
            self._read_to(stat.st_size)
            after = self.path.stat()
            if self._identity(after) != self.identity or after.st_size < self.file.tell():
                raise OSError("log changed during poll")
            return tuple(self.recent)
        except BaseException:
            self.close()
            raise

    def close(self):
        self.file.close()


class HostIO(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "application.log"

    def tail(self, data, **kwargs):
        self.path.write_bytes(data)
        cursor = TailCursor(self.path, **kwargs)
        self.addCleanup(cursor.close)
        return cursor

    def append(self, data):
        with self.path.open("ab") as file:
            file.write(data)

    def test_seed_and_exact_cursor(self):
        c = self.tail(b"a\nb\nc\n", capacity=2, chunk=2)
        self.assertEqual(c.poll(), ("b", "c"))
        self.append(b"d\n")
        self.assertEqual(c.poll(), ("c", "d"))
        self.assertEqual(c.poll(), ("c", "d"))

    def test_partial_utf8_and_newline(self):
        c = self.tail(b"a\n\xc3", chunk=1)
        self.assertEqual(c.poll(), ("a",))
        self.append(b"\xa9")
        self.assertEqual(c.poll(), ("a",))
        self.append(b"\n")
        self.assertEqual(c.poll(), ("a", "é"))

    def test_oversize_closes(self):
        c = self.tail(b"abcd", limit=4, chunk=2)
        self.append(b"e")
        with self.assertRaises(ValueError):
            c.poll()
        self.assertTrue(c.file.closed)

    def test_invalid_utf8_closes(self):
        c = self.tail(b"a\n")
        self.append(b"\xff\n")
        with self.assertRaises(UnicodeDecodeError):
            c.poll()
        self.assertTrue(c.file.closed)

    def test_truncate_closes(self):
        c = self.tail(b"a\nb\n")
        self.path.write_bytes(b"a")
        with self.assertRaises(OSError):
            c.poll()
        self.assertTrue(c.file.closed)

    def test_rotation_closes(self):
        c = self.tail(b"a\n")
        self.path.rename(self.path.with_suffix(".old"))
        self.path.write_bytes(b"b\n")
        with self.assertRaises(OSError):
            c.poll()
        self.assertTrue(c.file.closed)

    def test_readonly_database(self):
        path = Path(self.tmp.name) / "users.sqlite"
        with sqlite3.connect(path) as writer:
            writer.execute("CREATE TABLE users(uuid TEXT PRIMARY KEY, name TEXT)")
            writer.execute("INSERT INTO users VALUES (?, ?)", ("a", "Alice"))
        writer.close()
        reader = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.1)
        self.addCleanup(reader.close)
        self.assertEqual(reader.execute("SELECT name FROM users WHERE uuid=?", ("a",)).fetchone(), ("Alice",))
        self.assertIsNone(reader.execute("SELECT name FROM users WHERE uuid=?", ("' OR 1=1 --",)).fetchone())
        with self.assertRaises(sqlite3.OperationalError):
            reader.execute("DELETE FROM users")


if __name__ == "__main__":
    unittest.main()
