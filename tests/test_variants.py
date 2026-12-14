"""HOST_ONLY: executable reference checks, not Atto implementations."""
import itertools
import sqlite3
import unittest
from collections import deque


def pull(items, accept, enrich):
    for item in items:
        if accept(item):
            yield enrich(item)


def ready_batches(items, cap):
    if not 1 <= cap <= 32:
        raise ValueError("batch capacity")
    it = iter(items)
    while batch := list(itertools.islice(it, cap)):
        yield batch


def batch_lookup(db, batch):
    if not 1 <= len(batch) <= 32:
        raise ValueError("batch capacity")
    ids = tuple(dict.fromkeys(batch))
    placeholders = ",".join("?" for _ in ids)
    rows = dict(db.execute("SELECT uuid,name FROM users WHERE uuid IN (" + placeholders + ")", ids))
    return [(key, rows.get(key)) for key in batch]


def pipe_reference(items, cap=1):
    """Finite serial FIFO stage oracle; deliberately not a scheduler."""
    if cap < 1:
        raise ValueError("capacity")
    source = iter(items)
    queues = [deque(), deque(), deque()]
    done = False
    while not done or any(queues):
        if queues[2]:
            yield queues[2].popleft()
        if queues[1] and len(queues[2]) < cap:
            queues[2].append(queues[1].popleft())
        if queues[0] and len(queues[1]) < cap:
            value = queues[0].popleft()
            if value % 2 == 0:
                queues[1].append(value)
        if not done and len(queues[0]) < cap:
            try:
                queues[0].append(next(source))
            except StopIteration:
                done = True
        assert all(len(q) <= cap for q in queues)


class Variants(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE users(uuid TEXT PRIMARY KEY, name TEXT NOT NULL)")
        self.db.executemany("INSERT INTO users VALUES (?,?)", [("a", "Alice"), ("b", "Bob")])

    def test_lazy_no_pull_before_demand(self):
        read = []
        def source():
            for n in range(5):
                read.append(n)
                yield n
        result = pull(source(), lambda n: n % 2 == 0, lambda n: n * 10)
        self.assertEqual(read, [])
        self.assertEqual(next(result), 0)
        self.assertEqual(read, [0])
        self.assertEqual(next(result), 20)
        self.assertEqual(read, [0, 1, 2])
        result.close()
        self.assertEqual(read, [0, 1, 2])

    def test_pipe_fifo_and_filter(self):
        for capacity in (1, 2, 4):
            self.assertEqual(list(pipe_reference(range(101), capacity)), list(range(0, 101, 2)))
        self.assertEqual(list(pipe_reference([])), [])

    def test_batch_duplicates_missing_and_order(self):
        self.assertEqual(batch_lookup(self.db, ["b", "x", "a", "b"]),
                         [("b", "Bob"), ("x", None), ("a", "Alice"), ("b", "Bob")])

    def test_batch_parameter_binding(self):
        bad = "a') OR 1=1 --"
        self.assertEqual(batch_lookup(self.db, [bad, "a"]), [(bad, None), ("a", "Alice")])

    def test_batch_single_query_and_unique_bindings(self):
        queries = []
        self.db.set_trace_callback(queries.append)
        batch_lookup(self.db, ["a", "a", "b"])
        reads = [q for q in queries if q.startswith("SELECT")]
        self.assertEqual(len(reads), 1)
        self.assertIn("IN ('a','b')", reads[0])

    def test_batch_bound_and_final_partial(self):
        self.assertEqual([len(b) for b in ready_batches(range(65), 32)], [32, 32, 1])
        self.assertEqual(list(ready_batches([], 32)), [])
        for n in (0, 33):
            with self.assertRaises(ValueError):
                list(ready_batches(range(65), n))
            with self.assertRaises(ValueError):
                batch_lookup(self.db, ["a"] * n)

    def test_batch_differential_fixed_snapshot(self):
        for length in range(6):
            for ids in itertools.product(("a", "b", "x"), repeat=length):
                expected = [(key, next(iter(self.db.execute("SELECT name FROM users WHERE uuid=?", (key,))), (None,))[0]) for key in ids]
                for cap in (1, 2, 4, 32):
                    actual = [row for batch in ready_batches(ids, cap) for row in batch_lookup(self.db, batch)]
                    self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
