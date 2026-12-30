"""Require a clean denial before any output when the sixth child cannot start."""
import argparse
import os
from pathlib import Path
import sqlite3
import tempfile

from guest_hosted_probe import command_for
from guest_probe import FIX, invoke


def probe(command):
    if (os.getenv("ATTO_REQUIRE_EXPLICIT_SUPERVISOR"), os.getenv("ATTO_WORKERS_MAX_CHILDREN")) != ("1", "5"):
        raise ValueError("requires strict worker selection and a five-child limit")
    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory).resolve() / "users.sqlite"
        log = db.with_name("application.log")
        with sqlite3.connect(db) as writer:
            writer.executescript((FIX / "schema.sql").read_text(encoding="utf-8"))
        writer.close()
        log.write_bytes((FIX / "application.log").read_bytes())
        status, out, err = invoke(command_for(command, db, log),
                                  (FIX / "events.jsonl").read_bytes(), timeout=10)
        if not 0 < status < 128 or out or b"E_SPAWN_QUOTA" not in err:
            raise AssertionError(f"expected quota denial, status={status}, output bytes={len(out)}, stderr={err[:512]!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    probe(command)
    print("WORKERS_QUOTA_DENIAL_PASS limit=5 stdout_bytes=0")
