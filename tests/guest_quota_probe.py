"""Actual CLI boundary probes for maximum log count and JSONL byte quota."""
import argparse
import json
from pathlib import Path
import sqlite3
import tempfile

from guest_hosted_probe import command_for, expected_rows, record
from guest_probe import FIX, check


def probe(binary, timeout):
    event = json.loads((FIX / "events.jsonl").read_text().splitlines()[0])
    user = json.loads((FIX / "expected.jsonl").read_text().splitlines()[0])["user"]
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary).resolve()
        db, log = directory / "users.sqlite", directory / "application.log"
        with sqlite3.connect(db) as connection:
            connection.executescript((FIX / "schema.sql").read_text())
        big = [dict(uuid=event["uuid"], timestamp=str(index), message="x" * 60000)
               for index in range(18)]
        log.write_bytes(b"".join(record(line) for line in big[:16]))
        expected = expected_rows([dict(event=event, user=user, recent_logs=big[:16])])
        check(command_for(binary, db, log), record(event), expected, timeout=timeout)
        log.write_bytes(b"".join(record(line) for line in big))
        check(command_for(binary, db, log), record(event), [], fail=True, timeout=timeout)
        # Maximum retained count but only one matching row. This distinguishes
        # bounded startup scanning from artificially reducing the window.
        unrelated = dict(uuid="660e8400-e29b-41d4-a716-446655440000", timestamp="seed", message="not matched")
        match = dict(uuid=event["uuid"], timestamp="last", message="matched")
        log.write_bytes(record(unrelated) * 9999 + record(match))
        expected = expected_rows([dict(event=event, user=user, recent_logs=[match])])
        check(command_for(binary, db, log, 10000), record(event), expected, timeout=timeout)
    return 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command or not 0 < args.timeout <= 300:
        parser.error("a trusted native guest and bounded timeout are required")
    print(f"CLI_QUOTA_BEHAVIOR_MATCH_ONLY: {probe(command, args.timeout)} cases; compiler provenance NOT_VERIFIED")
