"""Black-box hosted Atto CLI checks with real files, pipes, and SQLite.

Run only against a trusted compiled native executable. No application logic
is provided by this test; the expected rows describe the controlled fixture.
"""
import argparse
import json
import os
import selectors
import signal
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path

from guest_probe import FIX, check, json_lines


def record(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def expected_rows(values):
    return json_lines(b"".join(record(value) for value in values))


def command_for(binary, db, log, window=100, *, grant_db=True, grant_log=True):
    flags = []
    if grant_db:
        flags += ["--allow-read", str(db)]
    if grant_log:
        flags += ["--allow-read", str(log)]
    return [*binary, *flags, "--", "--db", str(db), "--tail", str(log),
            "--window", str(window), "--level", "error"]


def live_tail(binary, db, log, timeout):
    event = json.loads((FIX / "events.jsonl").read_text().splitlines()[0])
    user = json.loads((FIX / "expected.jsonl").read_text().splitlines()[0])["user"]
    first = dict(uuid=event["uuid"], timestamp="seed", message="seed")
    added = dict(uuid=event["uuid"], timestamp="live", message="complete only after newline")
    log.write_bytes(record(first))
    command = command_for(binary, db, log, 2)
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, start_new_session=True)
    out, err = bytearray(), bytearray()
    deadline = time.monotonic() + timeout
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout, selectors.EVENT_READ, out)
        sel.register(proc.stderr, selectors.EVENT_READ, err)

        def read_row():
            while b"\n" not in out:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("live tail guest did not emit a row")
                for key, _ in sel.select(remaining):
                    chunk = os.read(key.fd, 8192)
                    if not chunk:
                        sel.unregister(key.fileobj)
                        if key.data is out:
                            raise ValueError(f"premature stdout EOF; stderr={bytes(err)!r}")
                    else:
                        key.data.extend(chunk)
                        if len(key.data) > 1048576:
                            raise ValueError("live guest capture exceeded bound")
                if err:
                    raise ValueError(f"unexpected diagnostics during live tail: {bytes(err)!r}")
            boundary = out.index(10) + 1
            row = json_lines(bytes(out[:boundary]))
            del out[:boundary]
            if len(row) != 1:
                raise ValueError("expected exactly one output record")
            return row

        before = expected_rows([dict(event=event, user=user, recent_logs=[first])])
        after = expected_rows([dict(event=event, user=user, recent_logs=[first, added])])
        try:
            proc.stdin.write(record(event)); proc.stdin.flush()
            if read_row() != before:
                raise ValueError("initial seed did not precede input admission")
            with log.open("ab", buffering=0) as cursor:
                cursor.write(record(added)[:-1]); os.fsync(cursor.fileno())
                proc.stdin.write(record(event)); proc.stdin.flush()
                if read_row() != before:
                    raise ValueError("unterminated log record affected the snapshot")
                cursor.write(b"\n"); os.fsync(cursor.fileno())
            # File readiness and input readiness race legitimately. Every row
            # must equal a complete permitted snapshot; fair progress must
            # eventually observe the appended complete record.
            while True:
                proc.stdin.write(record(event)); proc.stdin.flush()
                observed = read_row()
                if observed == after:
                    break
                if observed != before:
                    raise ValueError("log snapshot contains partial or reordered data")
                if time.monotonic() >= deadline:
                    raise TimeoutError("completed log record never became visible")
                time.sleep(0.01)
            proc.stdin.close()
            status = proc.wait(timeout=timeout)
            if status or proc.stdout.read() or proc.stderr.read() or out or err:
                raise ValueError("live tail guest did not drain cleanly at EOF")
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
    return 1


def idle_cancel(binary, db, log, timeout):
    event = (FIX / "events.jsonl").read_bytes().split(b"\n", 1)[0] + b"\n"
    proc = subprocess.Popen(command_for(binary, db, log), stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    try:
        proc.stdin.write(event); proc.stdin.flush()
        line = bytearray()
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout, selectors.EVENT_READ)
            while b"\n" not in line:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not sel.select(remaining):
                    raise TimeoutError("cancel probe guest failed to produce first output")
                chunk = os.read(proc.stdout.fileno(), 8192)
                if not chunk:
                    raise ValueError("cancel probe premature stdout EOF")
                line.extend(chunk)
                if len(line) > 1048576:
                    raise ValueError("cancel probe output exceeded bound")
        if len(json_lines(bytes(line))) != 1:
            raise ValueError("cancel probe expected one committed row")
        # Keep the input pipe open and idle until the process has handled
        # shutdown. EOF cannot satisfy the pending read in this test.
        proc.send_signal(signal.SIGTERM)
        status = proc.wait(timeout=timeout)
        if status != 128 + signal.SIGTERM:
            raise ValueError(f"expected authenticated SIGTERM shutdown status 143, got {status}")
        if proc.stdout.read() or proc.stderr.read():
            raise ValueError("unexpected output after cancellation")
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        proc.stdin.close()
    return 1


def probe(binary, timeout):
    events = (FIX / "events.jsonl").read_bytes()
    expected = json_lines((FIX / "expected.jsonl").read_bytes())
    first_event = events.split(b"\n", 1)[0] + b"\n"
    count = 0
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary).resolve()
        db, log = directory / "users.sqlite", directory / "application.log"
        with sqlite3.connect(db) as connection:
            connection.executescript((FIX / "schema.sql").read_text())
        log.write_bytes((FIX / "application.log").read_bytes())
        original_db = db.read_bytes()
        args = command_for(binary, db, log)
        for denied in (command_for(binary, db, log, grant_db=False),
                       command_for(binary, db, log, grant_log=False)):
            check(denied, events, [], fail=True, timeout=timeout)
            count += 1
        alias = directory / "log-alias"
        alias.symlink_to(log)
        check(command_for(binary, db, alias), events, [], fail=True, timeout=timeout)
        count += 1
        for malformed in (b"\xff\n", b"{\"uuid\":\"bad\"}\n",
                          b"{\"x\":\"a\",\"\\u0078\":\"b\"}\n",
                          b"{" + b"x" * 65536 + b"}\n"):
            check(args, malformed, [], fail=True, timeout=timeout)
            count += 1
        # Both stream directions experience real pipe pressure. Every input
        # and corresponding output is checked; no retry or skipped records.
        check(args, events * 128, expected * 128, timeout=timeout)
        count += 1
        if db.read_bytes() != original_db:
            raise ValueError("readonly application altered SQLite database bytes")
        count += 1
        # Invalid storage class is failure, rather than a missing row.
        with sqlite3.connect(db) as connection:
            connection.execute("UPDATE users SET name = ? WHERE uuid = ?",
                               (sqlite3.Binary(b"bad"), json.loads(first_event)["uuid"]))
        check(args, first_event, [], fail=True, timeout=timeout)
        count += 1
        with sqlite3.connect(db) as connection:
            connection.execute("UPDATE users SET name = ? WHERE uuid = ?",
                               ("Alice", json.loads(first_event)["uuid"]))
        count += live_tail(binary, db, log, timeout)
        log.write_bytes((FIX / "application.log").read_bytes())
        count += idle_cancel(binary, db, log, timeout)
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    binary = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not binary or not 0 < args.timeout <= 300:
        parser.error("a trusted compiled executable and bounded timeout are required")
    print(f"HOSTED_BEHAVIOR_MATCH_ONLY: {probe(binary, args.timeout)} cases; compiler provenance NOT_VERIFIED")
