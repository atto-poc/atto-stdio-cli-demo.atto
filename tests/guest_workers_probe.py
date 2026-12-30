"""Distinguish an untrapped service denial from a trapped stage denial."""
import argparse
import os
from pathlib import Path
import sqlite3
import tempfile

from guest_hosted_probe import command_for
from guest_probe import FIX, invoke


def probe(command):
    limit = os.getenv("ATTO_WORKERS_MAX_CHILDREN")
    if os.getenv("ATTO_REQUIRE_EXPLICIT_SUPERVISOR") != "1" or limit not in ("1", "5"):
        raise ValueError("requires strict worker selection and a one- or five-child limit")
    with tempfile.TemporaryDirectory() as directory:
        db = Path(directory).resolve() / "users.sqlite"
        log = db.with_name("application.log")
        with sqlite3.connect(db) as writer:
            writer.executescript((FIX / "schema.sql").read_text(encoding="utf-8"))
        writer.close()
        log.write_bytes((FIX / "application.log").read_bytes())
        before = db.read_bytes()
        status, out, err = invoke(command_for(command, db, log),
                                  (FIX / "events.jsonl").read_bytes(), timeout=10)
        # The second service starts before run_scoped. Stage four
        # starts inside trap! await run(), which deliberately returns 2
        # and writes the application's diagnostic after cleanup.
        if limit == "1":
            valid = 0 < status < 128 and b"E_SPAWN_QUOTA" in err
        else:
            valid = (status, err) == (2, b"enrichment pipeline failed\n")
        if not valid or out or before != db.read_bytes():
            raise AssertionError(f"quota={limit} status={status}, output bytes={len(out)}, stderr={err[:512]!r}")
        print(f"WORKERS_QUOTA_DENIAL_PASS limit={limit} stdout_bytes=0 unchanged_db=true")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    probe(command)
