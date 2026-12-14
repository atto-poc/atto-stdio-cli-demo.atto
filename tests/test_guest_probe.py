"""Host-only negative controls using actual child processes, not Atto guests."""
import sys
import unittest
from guest_probe import check, invoke, json_lines


def child(code):
    return [sys.executable, "-c", code]


class GuestProbeTests(unittest.TestCase):
    def test_success(self):
        check(child('print("{\\"x\\":1}")'), b"", ['{"x": 1}'])

    def test_failure_after_commit(self):
        check(child('import sys; print("{\\"x\\":1}"); print("bad", file=sys.stderr); sys.exit(1)'),
              b"", ['{"x": 1}'], fail=True)

    def test_pipeline_and_batch_failure_prefix(self):
        expected = ['{"x": 1}']
        for code in ('import sys; print("bad", file=sys.stderr); sys.exit(1)',
                     'import sys; print(\'{"x":1}\'); print("bad", file=sys.stderr); sys.exit(1)'):
            check(child(code), b"", expected, fail=True, allow_failure_prefix=True)

    def test_prefix_rejects_wrong_extra_or_success(self):
        for code in ('import sys; print(\'{"x":2}\'); print("bad", file=sys.stderr); sys.exit(1)',
                     'import sys; print(\'{"x":1}\\n{"x":1}\'); print("bad", file=sys.stderr); sys.exit(1)',
                     'pass'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                check(child(code), b"", ['{"x": 1}'], fail=True, allow_failure_prefix=True)
        with self.assertRaises(ValueError):
            check(child('pass'), b"", [], allow_failure_prefix=True)

    def test_reject_wrong_order_or_type(self):
        for code in ['print("{\\"x\\":true}")', 'print("{\\"x\\":2}")']:
            with self.subTest(code=code), self.assertRaises(ValueError):
                check(child(code), b"", ['{"x": 1}'])

    def test_reject_stdout_contamination(self):
        for data in (b'{}\nnoise\n', b'{"x":1,"x":2}\n', b'{"x":NaN}\n', b'{}', b'\xff\n', b'\n'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                json_lines(data)

    def test_reject_missing_diagnostic_and_crash(self):
        for code in ('raise SystemExit(1)', 'import os, signal; os.kill(os.getpid(), signal.SIGKILL)'):
            with self.subTest(code=code), self.assertRaises(ValueError):
                check(child(code), b"", [], fail=True)

    def test_reject_success_with_stderr(self):
        with self.assertRaises(ValueError):
            check(child('import sys; print("debug", file=sys.stderr)'), b"", [])

    def test_real_pipe_and_eof(self):
        data = b"x" * 131072
        status, out, err = invoke(child('import os, stat, sys; assert stat.S_ISFIFO(os.fstat(0).st_mode); sys.stdout.buffer.write(sys.stdin.buffer.read())'), data)
        self.assertEqual((status, out, err), (0, data, b""))

    def test_early_success_without_input_delivery(self):
        with self.assertRaisesRegex(ValueError, "input delivery"):
            invoke(child('pass'), b"x" * 1048576)

    def test_full_duplex_no_pipe_deadlock(self):
        data = b"x" * 131072
        status, out, err = invoke(child('import sys; sys.stdout.buffer.write(b"y" * 131072); sys.stdout.flush(); sys.stderr.buffer.write(sys.stdin.buffer.read())'), data)
        self.assertEqual((status, out, err), (0, b"y" * 131072, data))

    def test_timeout(self):
        with self.assertRaises((TimeoutError, __import__('subprocess').TimeoutExpired)):
            invoke(child('import time; time.sleep(60)'), b"", timeout=0.1)

    def test_bounded_both_output_streams(self):
        for fd in (1, 2):
            with self.subTest(fd=fd), self.assertRaisesRegex(ValueError, "output limit"):
                invoke(child(f'import os; os.write({fd}, b"x" * 8192)'), b"", limit=32)


if __name__ == "__main__":
    unittest.main()
