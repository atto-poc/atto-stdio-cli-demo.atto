"""Exercise physical pipeline cancellation while the process input stays open."""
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

from guest_hosted_probe import command_for, expected_rows, record
from guest_probe import FIX, json_lines


def exercise(binary, db, log, payload, timeout, *, first_row=None):
    proc = subprocess.Popen(command_for(binary, db, log), stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)
    stdout, stderr = bytearray(), bytearray()
    deadline = time.monotonic() + timeout
    try:
        with selectors.DefaultSelector() as ready:
            ready.register(proc.stdout, selectors.EVENT_READ, stdout)
            ready.register(proc.stderr, selectors.EVENT_READ, stderr)

            def read_ready():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("pipeline failure did not retire with stdin open")
                for key, _ in ready.select(remaining):
                    part = os.read(key.fd, 8192)
                    if not part:
                        ready.unregister(key.fileobj)
                    else:
                        key.data.extend(part)
                        if len(key.data) > 1048576:
                            raise ValueError("pipeline failure capture exceeded bound")

            proc.stdin.write(payload)
            proc.stdin.flush()
            if first_row is not None:
                while b"\n" not in stdout:
                    if not ready.get_map():
                        raise ValueError("pipeline closed before committing the first row")
                    read_ready()
                    if stderr:
                        raise ValueError(f"unexpected diagnostic before tail failure: {stderr!r}")
                end = stdout.index(10) + 1
                if json_lines(bytes(stdout[:end])) != first_row:
                    raise ValueError("pipeline's initial output differed from the expected row")
                del stdout[:end]
                with log.open("ab", buffering=0) as cursor:
                    cursor.write(b"{\n")
                    os.fsync(cursor.fileno())

            # Input is deliberately still open: the graph or follower must
            # cancel the idle source and physically retire its child work.
            while ready.get_map():
                read_ready()
            status = proc.wait(timeout=max(0.001, deadline - time.monotonic()))
            if status <= 0 or stdout or not stderr.strip():
                raise ValueError(f"expected diagnosed failure and no additional output: "
                                 f"exit={status}, stdout={bytes(stdout[:200])!r}, "
                                 f"stderr={bytes(stderr[:200])!r}")
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        proc.stdin.close()
        proc.stdout.close()
        proc.stderr.close()


def probe(binary, timeout):
    event = json.loads((FIX / "events.jsonl").read_text().splitlines()[0])
    user = json.loads((FIX / "expected.jsonl").read_text().splitlines()[0])["user"]
    with tempfile.TemporaryDirectory(prefix="atto-pipeline-failure-") as temporary:
        directory = Path(temporary).resolve()
        db, log = directory / "users.sqlite", directory / "application.log"
        with sqlite3.connect(db) as connection:
            connection.executescript((FIX / "schema.sql").read_text())
        original_db = db.read_bytes()

        log.write_bytes(b"")
        exercise(binary, db, log, b"{\n", timeout)
        print("PIPELINE_DECODER_FAILURE_OPEN_INPUT_PASS")

        logs = [dict(uuid=event["uuid"], timestamp=str(index), message="x" * 60000)
                for index in range(18)]
        log.write_bytes(b"".join(record(entry) for entry in logs))
        exercise(binary, db, log, record(event), timeout)
        print("PIPELINE_ENCODER_QUOTA_FAILURE_OPEN_INPUT_PASS")

        log.write_bytes(b"")
        expected = expected_rows([dict(event=event, user=user, recent_logs=[])])
        exercise(binary, db, log, record(event), timeout, first_row=expected)
        print("PIPELINE_TAIL_FAILURE_IDLE_GRAPH_PASS")

        if db.read_bytes() != original_db:
            raise ValueError("pipeline failure altered read-only SQLite fixture")
    return 3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("binary", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    binary = args.binary[1:] if args.binary and args.binary[0] == "--" else args.binary
    if not binary or args.timeout <= 0:
        parser.error("positive timeout and compiled guest command required")
    count = probe(binary, args.timeout)
    print(f"PIPELINE_FAILURE_BEHAVIOR_MATCH_ONLY: {count} cases; compiler provenance NOT_VERIFIED")


if __name__ == "__main__":
    main()
