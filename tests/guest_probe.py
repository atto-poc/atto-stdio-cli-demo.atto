"""Test-only POSIX behavioral probe. Does not attest compiler provenance."""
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

FIX = Path(__file__).resolve().parents[1] / "fixtures"


def json_lines(data):
    def unique(pairs):
        row = {}
        for key, value in pairs:
            if key in row:
                raise ValueError("duplicate JSON key")
            row[key] = value
        return row

    def invalid(value):
        raise ValueError("non-finite JSON: " + value)

    if data and not data.endswith(b"\n"):
        raise ValueError("unterminated stdout record")
    rows = [json.loads(line, object_pairs_hook=unique, parse_constant=invalid)
            for line in data.decode("utf-8", errors="strict").split("\n")[:-1]]
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("expected JSON objects")
    # Canonical text comparison avoids Python's bool == int coercion.
    return [json.dumps(row, sort_keys=True, ensure_ascii=True, allow_nan=False)
            for row in rows]


def invoke(command, data, timeout=5, limit=1048576):
    if not command or not 0 < timeout <= 300 or not 0 < limit <= 16777216:
        raise ValueError("invalid execution bounds")
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True) as child:
        deadline = time.monotonic() + timeout
        buffers = [bytearray(), bytearray()]
        offset = 0
        try:
            with selectors.DefaultSelector() as sel:
                sel.register(child.stdout, selectors.EVENT_READ, 0)
                sel.register(child.stderr, selectors.EVENT_READ, 1)
                os.set_blocking(child.stdin.fileno(), False)
                if data:
                    sel.register(child.stdin, selectors.EVENT_WRITE, 2)
                else:
                    child.stdin.close()
                while sel.get_map():
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError("guest deadline exceeded")
                    for key, _ in sel.select(remaining):
                        if key.data == 2:
                            try:
                                offset += os.write(key.fd, data[offset:offset + 8192])
                            except BlockingIOError:
                                continue
                            except BrokenPipeError:
                                sel.unregister(key.fileobj)
                                child.stdin.close()
                                continue
                            if offset == len(data):
                                sel.unregister(key.fileobj)
                                child.stdin.close()
                            continue
                        chunk = os.read(key.fd, 8192)
                        if not chunk:
                            sel.unregister(key.fileobj)
                            continue
                        target = buffers[key.data]
                        if len(target) + len(chunk) > limit:
                            raise ValueError("guest output limit exceeded")
                        target.extend(chunk)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("guest deadline exceeded")
            status = child.wait(timeout=remaining)
            if status == 0 and offset != len(data):
                raise ValueError("guest exited before input delivery")
            return status, *map(bytes, buffers)
        except BaseException:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
            raise


def check(command, data, expected, *, fail=False, timeout=5, allow_failure_prefix=False):
    if allow_failure_prefix and not fail:
        raise ValueError("prefix policy requires a failing invocation")
    status, out, err = invoke(command, data, timeout=timeout)
    if fail:
        if status <= 0 or not err.strip():
            raise ValueError("expected positive failure exit and stderr diagnostic")
        err.decode("utf-8", errors="strict")
    elif status != 0 or err:
        raise ValueError("expected zero exit and empty stderr")
    actual = json_lines(out)
    if actual != (expected[:len(actual)] if allow_failure_prefix else expected):
        raise ValueError("stdout differs from expected JSONL")


VARIANTS = ("select", "select-plan", "actors", "tasks", "rx", "functional", "flow", "actor_pipeline", "batched")


def probe(command, timeout=5, variant="select", grant_fixtures=False):
    if variant not in VARIANTS:
        raise ValueError("unknown variant")
    events = (FIX / "events.jsonl").read_bytes()
    expected = json_lines((FIX / "expected.jsonl").read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        db, log = Path(tmp).resolve() / "users.sqlite", Path(tmp).resolve() / "application.log"
        with sqlite3.connect(db) as writer:
            writer.executescript((FIX / "schema.sql").read_text(encoding="utf-8"))
        writer.close()
        log.write_bytes((FIX / "application.log").read_bytes())
        grants = ["--allow-read", str(db), "--allow-read", str(log), "--"] if grant_fixtures else []
        args = [*command, *grants, "--db", str(db), "--tail", str(log), "--window", "100", "--level", "error"]
        check(args, events, expected, timeout=timeout)
        check([*args, "--matched-only"], events, expected[:2], timeout=timeout)
        check(args, b"", [], timeout=timeout)
        check(args, b"{\n", [], fail=True, timeout=timeout)
        check(args, events.split(b"\n", 1)[0] + b"\n{\n", expected[:1], fail=True, timeout=timeout,
              allow_failure_prefix=variant in ("actor_pipeline", "batched"))
    return 5


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--variant", choices=VARIANTS, default="select")
    parser.add_argument("--grant-fixtures", action="store_true",
                        help="authorize only the generated fixture DB and log on a hosted Atto launcher")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("supply a trusted executable after --")
    count = probe(command, args.timeout, args.variant, args.grant_fixtures)
    print(f"BEHAVIOR_MATCH_ONLY: {count} cases; compiler provenance NOT_VERIFIED")
