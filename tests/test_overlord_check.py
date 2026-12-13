"""Comprehensive stdlib unittest suite for scripts/overlord_check.py."""

from __future__ import annotations

import ast
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import time
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "overlord_check.py"

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import overlord_check  # noqa: E402


def run_cli(*args: str) -> tuple[int, str, str]:
    """Invoke overlord_check.main(args) in-process capturing stdout and stderr."""
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
        rc = overlord_check.main(list(args))
    return rc, out_buf.getvalue(), err_buf.getvalue()


class TestAstAndShellSafety(unittest.TestCase):
    def test_ast_zero_shell_true_or_unsafe_calls(self) -> None:
        source = SCRIPT_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(SCRIPT_PATH))

        banned_names = {"eval", "exec"}
        banned_os_attrs = {"system", "popen"}
        popen_calls = 0

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue

            if isinstance(node.func, ast.Name):
                self.assertNotIn(node.func.id, banned_names)

            if isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                    self.assertNotIn(node.func.attr, banned_os_attrs)

            for kw in node.keywords:
                if kw.arg == "shell":
                    self.assertIsInstance(kw.value, ast.Constant)
                    self.assertIs(kw.value.value, False, "Every shell= keyword must be False")

            is_popen = (
                isinstance(node.func, ast.Attribute) and node.func.attr == "Popen"
            ) or (isinstance(node.func, ast.Name) and node.func.id == "Popen")
            if is_popen:
                popen_calls += 1
                shell_kws = [kw for kw in node.keywords if kw.arg == "shell"]
                self.assertEqual(len(shell_kws), 1, "Popen must explicitly specify shell=False")
                self.assertIsInstance(shell_kws[0].value, ast.Constant)
                self.assertIs(shell_kws[0].value.value, False)

        self.assertGreaterEqual(popen_calls, 1)

    def test_live_metacharacter_and_space_injection_resistance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            sentinel = tdir / "pwned_sentinel"
            echo_log = tdir / "received_args.jsonl"
            target_script = tdir / "target.py"
            target_script.write_text(
                "import json, pathlib, sys\n"
                f"log = pathlib.Path({str(echo_log)!r})\n"
                "with log.open('a', encoding='utf-8') as f:\n"
                "    f.write(json.dumps(sys.argv[1:]) + '\\n')\n",
                encoding="utf-8",
            )

            payload = f"hello world; touch {sentinel} && $(touch {sentinel}) | `touch {sentinel}`"

            # 1. fuzz
            manifest_path = tdir / "fuzz.json"
            rc, _, err = run_cli(
                "fuzz",
                "--seeds",
                "1",
                "--manifest",
                str(manifest_path),
                "--",
                sys.executable,
                str(target_script),
                payload,
            )
            self.assertEqual(rc, 0, err)
            self.assertFalse(sentinel.exists())

            # 2. snapshot --bench-cmd
            src_dir = tdir / "src"
            src_dir.mkdir()
            (src_dir / "mod.py").write_text("x = 1\n", encoding="utf-8")
            snap_path = tdir / "snap.json"
            rc, _, err = run_cli(
                "snapshot",
                "--root",
                str(src_dir),
                "--out",
                str(snap_path),
                "--no-tokei",
                "--runs",
                "1",
                "--bench-cmd",
                sys.executable,
                str(target_script),
                payload,
            )
            self.assertEqual(rc, 0, err)
            self.assertFalse(sentinel.exists())

            # 3. subtract --test-cmd
            rc, _, err = run_cli(
                "subtract",
                "--before",
                str(snap_path),
                "--after",
                str(snap_path),
                "--test-cmd",
                sys.executable,
                str(target_script),
                payload,
            )
            self.assertEqual(rc, 0, err)
            self.assertFalse(sentinel.exists())

            # 4. ratchet --verify-cmd
            prop_file = src_dir / "test_prop.py"
            prop_file.write_text("@given(x=1)\ndef test_p(x): pass\n", encoding="utf-8")
            rc, _, err = run_cli(
                "ratchet",
                "--manifest",
                str(manifest_path),
                "--root",
                str(src_dir),
                "--tests-glob",
                "test_*.py",
                "--verify-cmd",
                sys.executable,
                str(target_script),
                payload,
            )
            self.assertEqual(rc, 0, err)
            self.assertFalse(sentinel.exists())

            logged_runs = [
                json.loads(line)
                for line in echo_log.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(len(logged_runs), 4)
            for argv_received in logged_runs:
                self.assertEqual(argv_received, [payload])

    def test_executable_path_with_spaces_single_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spaced_dir = Path(tmp) / "folder with spaces"
            spaced_dir.mkdir()
            exec_file = spaced_dir / "run check.py"
            exec_file.write_text(
                f"#!{sys.executable}\nimport sys\nsys.exit(0)\n",
                encoding="utf-8",
            )
            exec_file.chmod(exec_file.stat().st_mode | stat.S_IXUSR)

            rc, _, err = run_cli("fuzz", "--seeds", "1", "--", str(exec_file))
            self.assertEqual(rc, 0, err)


class TestFuzzSubcommand(unittest.TestCase):
    def test_fuzz_all_green_and_json_arg_interpolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            harness = tdir / "sim.py"
            harness.write_text(
                "import json, os, sys\n"
                "seed_arg = int(sys.argv[1])\n"
                "meta = json.loads(sys.argv[2])\n"
                "assert seed_arg == int(os.environ['OVERLORD_SEED'])\n"
                "assert meta == {'k': 1}\n",
                encoding="utf-8",
            )
            manifest = tdir / "manifest.json"
            rc, out, err = run_cli(
                "fuzz",
                "--seeds",
                "5",
                "--jobs",
                "4",
                "--manifest",
                str(manifest),
                "--json",
                "--",
                sys.executable,
                str(harness),
                "{seed}",
                '{"k": 1}',
            )
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertEqual(data["total_seeds"], 5)
            self.assertEqual(data["passed_seeds"], 5)
            self.assertEqual(data["failed_seeds"], 0)
            self.assertEqual(data["failures"], [])
            self.assertTrue(manifest.exists())

    def test_fuzz_captures_failures_and_bounded_grandchild_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            harness = tdir / "flaky.py"
            harness.write_text(
                "import os, signal, subprocess, sys, time\n"
                "seed = int(os.environ['OVERLORD_SEED'])\n"
                "if seed == 1:\n"
                "    sys.stderr.write('boom-seed-1\\n')\n"
                "    sys.exit(7)\n"
                "if seed == 2:\n"
                "    sys.stdout.write('spawning stubborn grandchild\\n')\n"
                "    sys.stdout.flush()\n"
                "    subprocess.Popen([\n"
                "        sys.executable, '-c',\n"
                "        'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)'\n"
                "    ])\n"
                "    time.sleep(30)\n"
                "sys.exit(0)\n",
                encoding="utf-8",
            )
            manifest = tdir / "failures.json"
            t0 = time.monotonic()
            rc, _, _ = run_cli(
                "fuzz",
                "--seeds",
                "4",
                "--timeout",
                "0.25",
                "--jobs",
                "2",
                "--manifest",
                str(manifest),
                "--",
                sys.executable,
                str(harness),
            )
            elapsed = time.monotonic() - t0
            self.assertEqual(rc, 1)
            self.assertLess(elapsed, 3.0, "Grandchild holding stdout open must not hang timeout cleanup")

            saved = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(saved["total_seeds"], 4)
            self.assertEqual(saved["passed_seeds"], 2)
            self.assertEqual(saved["failed_seeds"], 2)
            self.assertEqual([f["seed"] for f in saved["failures"]], [1, 2])
            self.assertEqual(saved["failures"][0]["exit_code"], 7)
            self.assertFalse(saved["failures"][0]["timed_out"])
            self.assertIn("boom-seed-1", saved["failures"][0]["stderr"])
            self.assertIsNone(saved["failures"][1]["exit_code"])
            self.assertTrue(saved["failures"][1]["timed_out"])
            self.assertIn("spawning stubborn grandchild", saved["failures"][1]["stdout"])

    def test_fuzz_replay_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            flag_file = tdir / "bug_enabled"
            flag_file.write_text("1", encoding="utf-8")
            harness = tdir / "app.py"
            harness.write_text(
                "import os, pathlib, sys\n"
                f"bug_on = pathlib.Path({str(flag_file)!r}).exists()\n"
                "seed = int(os.environ['OVERLORD_SEED'])\n"
                "if bug_on and seed in (2, 4):\n"
                "    sys.exit(3)\n"
                "sys.exit(0)\n",
                encoding="utf-8",
            )
            manifest = tdir / "fuzz.json"
            rc, _, _ = run_cli(
                "fuzz",
                "--seeds",
                "6",
                "--manifest",
                str(manifest),
                "--",
                sys.executable,
                str(harness),
            )
            self.assertEqual(rc, 1)

            # Replay while bug still exists -> exit 1
            rc, _, _ = run_cli("fuzz", "--replay", str(manifest))
            self.assertEqual(rc, 1)

            # Fix bug -> replay without --manifest passes (exit 0) and leaves disk manifest untouched
            flag_file.unlink()
            rc, _, err = run_cli("fuzz", "--replay", str(manifest))
            self.assertEqual(rc, 0, err)
            still_old = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(len(still_old["failures"]), 2)

            # Replay WITH --manifest moves seeds into resolved_seeds and clears failures
            rc, _, err = run_cli(
                "fuzz",
                "--replay",
                str(manifest),
                "--manifest",
                str(manifest),
            )
            self.assertEqual(rc, 0, err)
            updated = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(updated["total_seeds"], 2)
            self.assertEqual(updated["passed_seeds"], 2)
            self.assertEqual(updated["failed_seeds"], 0)
            self.assertEqual(updated["failures"], [])
            self.assertEqual(updated["resolved_seeds"], [2, 4])

            # Replaying an already-clean manifest runs 0 seeds and exits 0
            rc, _, err = run_cli("fuzz", "--replay", str(manifest))
            self.assertEqual(rc, 0, err)

    def test_fuzz_boundaries_count_zero_one_start_seed_and_truncation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            m0 = tdir / "zero.json"
            rc, _, err = run_cli(
                "fuzz",
                "--start-seed",
                "10",
                "--count",
                "0",
                "--manifest",
                str(m0),
                "--",
                sys.executable,
                "-c",
                "import sys; sys.exit(99)",
            )
            self.assertEqual(rc, 0, err)
            d0 = json.loads(m0.read_text(encoding="utf-8"))
            self.assertEqual(d0["total_seeds"], 0)
            self.assertEqual(d0["passed_seeds"], 0)
            self.assertEqual(d0["failed_seeds"], 0)

            # count == 1 with start-seed 42 and UTF-8 byte truncation
            m1 = tdir / "one.json"
            rc, _, _ = run_cli(
                "fuzz",
                "--start-seed",
                "42",
                "--count",
                "1",
                "--max-output-bytes",
                "7",
                "--manifest",
                str(m1),
                "--",
                sys.executable,
                "-c",
                "import os, sys; assert os.environ['OVERLORD_SEED']=='42'; sys.stdout.write('αβγδε'); sys.exit(1)",
            )
            self.assertEqual(rc, 1)
            d1 = json.loads(m1.read_text(encoding="utf-8"))
            self.assertEqual(d1["failures"][0]["seed"], 42)
            self.assertLessEqual(len(d1["failures"][0]["stdout"].encode("utf-8")), 10)

    def test_fuzz_fail_closed_exit_2_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)

            # Missing replay file
            rc, _, _ = run_cli("fuzz", "--replay", str(tdir / "missing.json"))
            self.assertEqual(rc, 2)

            bad_cases = [
                ("corrupt.json", "{not valid json"),
                ("array.json", "[]"),
                ("wrong_ver.json", json.dumps({"schema_version": 2, "failures": []})),
                ("bool_ver.json", json.dumps({"schema_version": True, "failures": []})),
                ("bad_failures.json", json.dumps({"schema_version": 1, "failures": "nope"})),
                (
                    "bool_seed.json",
                    json.dumps(
                        {
                            "schema_version": 1,
                            "command": [sys.executable, "-c", "pass"],
                            "failures": [{"seed": True, "exit_code": 1, "timed_out": False}],
                        }
                    ),
                ),
                (
                    "bool_exit.json",
                    json.dumps(
                        {
                            "schema_version": 1,
                            "command": [sys.executable, "-c", "pass"],
                            "failures": [{"seed": 1, "exit_code": False, "timed_out": False}],
                        }
                    ),
                ),
                (
                    "bad_timeout.json",
                    json.dumps(
                        {
                            "schema_version": 1,
                            "command": [sys.executable, "-c", "pass"],
                            "failures": [{"seed": 1, "exit_code": 1, "timed_out": 0}],
                        }
                    ),
                ),
            ]
            for name, content in bad_cases:
                p = tdir / name
                p.write_text(content, encoding="utf-8")
                rc, _, _ = run_cli("fuzz", "--replay", str(p))
                self.assertEqual(rc, 2, f"Expected exit 2 for {name}")

            # Invalid CLI flag combinations & negative limits
            for invalid_argv in (
                ("fuzz", "--seeds", "-1", "--", sys.executable, "-c", "pass"),
                ("fuzz", "--seeds", "1", "--jobs", "0", "--", sys.executable, "-c", "pass"),
                ("fuzz", "--seeds", "1", "--timeout", "0", "--", sys.executable, "-c", "pass"),
                ("fuzz", "--seeds", "1", "--timeout", "nan", "--", sys.executable, "-c", "pass"),
                ("fuzz", "--seeds", "1", "--count", "1", "--", sys.executable, "-c", "pass"),
                ("fuzz", "--seeds", "1"),
                ("fuzz", "--seeds", "1", "--"),
            ):
                rc, _, _ = run_cli(*invalid_argv)
                self.assertEqual(rc, 2, f"Expected exit 2 for {invalid_argv}")


class TestSnapshotAndSubtract(unittest.TestCase):
    def test_snapshot_python_and_tokei_counters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            proj = tdir / "proj"
            (proj / "src").mkdir(parents=True)
            (proj / "node_modules").mkdir()
            (proj / ".agents").mkdir()

            (proj / "src" / "app.py").write_text(
                "# comment line\n\ndef add(a, b):\n    return a + b\n",
                encoding="utf-8",
            )
            (proj / "src" / "core.js").write_text(
                "/* multi-line\n   comment */\n// single comment\nconst k = 1;\n",
                encoding="utf-8",
            )
            (proj / "node_modules" / "ignored.js").write_text("const bad = 99;\n", encoding="utf-8")
            (proj / ".agents" / "ignored.py").write_text("y = 2\n", encoding="utf-8")

            py_snap = tdir / "py_snap.json"
            rc, _, err = run_cli(
                "snapshot",
                "--root",
                str(proj),
                "--out",
                str(py_snap),
                "--no-tokei",
                "--runs",
                "2",
                "--",
                sys.executable,
                "-c",
                "pass",
            )
            self.assertEqual(rc, 0, err)
            py_data = json.loads(py_snap.read_text(encoding="utf-8"))
            self.assertEqual(py_data["counter"], "python")
            self.assertEqual(py_data["files"], 2)
            self.assertEqual(py_data["code_lines"], 3)
            self.assertIsNotNone(py_data["benchmark"])
            self.assertEqual(py_data["benchmark"]["runs"], 2)

            if shutil.which("tokei") is not None:
                tk_snap = tdir / "tk_snap.json"
                rc, _, err = run_cli(
                    "snapshot",
                    "--root",
                    str(proj),
                    "--out",
                    str(tk_snap),
                )
                self.assertEqual(rc, 0, err)
                tk_data = json.loads(tk_snap.read_text(encoding="utf-8"))
                self.assertEqual(tk_data["counter"], "tokei")
                self.assertEqual(tk_data["files"], 2)
                self.assertEqual(tk_data["code_lines"], 3)

            # Failing benchmark must fail snapshot with exit 1
            fail_snap = tdir / "fail_snap.json"
            rc, _, _ = run_cli(
                "snapshot",
                "--root",
                str(proj),
                "--out",
                str(fail_snap),
                "--no-tokei",
                "--runs",
                "1",
                "--",
                sys.executable,
                "-c",
                "import sys; sys.exit(2)",
            )
            self.assertEqual(rc, 1)

    def _write_snap(
        self,
        path: Path,
        loc: int,
        median_ms: float | None = 100.0,
    ) -> Path:
        bench = None if median_ms is None else {"command": ["true"], "runs": 3, "median_ms": median_ms}
        payload = {
            "schema_version": 1,
            "root": ".",
            "counter": "python",
            "files": 5,
            "code_lines": loc,
            "benchmark": bench,
        }
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_subtract_exact_decimal_boundaries_and_regressions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            b1000 = self._write_snap(tdir / "b1000.json", 1000, 100.0)
            a900 = self._write_snap(tdir / "a900.json", 900, 105.0)
            a901 = self._write_snap(tdir / "a901.json", 901, 100.0)
            a1000_same = self._write_snap(tdir / "a1000_same.json", 1000, 100.0)
            a1001_bloat = self._write_snap(tdir / "a1001.json", 1001, 90.0)
            a900_slow = self._write_snap(tdir / "a900_slow.json", 900, 105.01)
            a900_no_bench = self._write_snap(tdir / "a900_nobench.json", 900, None)

            # Exact limit PASS: 1000 -> 900 (10.0% reduction) & 100.0 -> 105.0 (+5.0% latency)
            out_receipt = tdir / "receipt.json"
            rc, _, err = run_cli(
                "subtract",
                "--before",
                str(b1000),
                "--after",
                str(a900),
                "--min-reduction-pct",
                "10.0",
                "--max-regression-pct",
                "5.0",
                "--out",
                str(out_receipt),
                "--",
                sys.executable,
                "-c",
                "pass",
            )
            self.assertEqual(rc, 0, err)
            self.assertTrue(json.loads(out_receipt.read_text(encoding="utf-8"))["passed"])

            # limit - 1 LOC reduction FAIL: 1000 -> 901 (9.9% < 10.0%)
            rc, _, _ = run_cli(
                "subtract",
                "--before",
                str(b1000),
                "--after",
                str(a901),
                "--min-reduction-pct",
                "10.0",
            )
            self.assertEqual(rc, 1)

            # after == before: min_reduction_pct=0.0 PASS vs 0.1 FAIL
            rc, _, err = run_cli(
                "subtract",
                "--before",
                str(b1000),
                "--after",
                str(a1000_same),
                "--min-reduction-pct",
                "0.0",
            )
            self.assertEqual(rc, 0, err)

            rc, _, _ = run_cli(
                "subtract",
                "--before",
                str(b1000),
                "--after",
                str(a1000_same),
                "--min-reduction-pct",
                "0.1",
            )
            self.assertEqual(rc, 1)

            # Code bloat FAIL (1000 -> 1001)
            rc, _, _ = run_cli("subtract", "--before", str(b1000), "--after", str(a1001_bloat))
            self.assertEqual(rc, 1)

            # Benchmark limit + epsilon FAIL (100.0 -> 105.01 at max 5.0%)
            rc, _, _ = run_cli(
                "subtract",
                "--before",
                str(b1000),
                "--after",
                str(a900_slow),
                "--max-regression-pct",
                "5.0",
            )
            self.assertEqual(rc, 1)

            # Dropped benchmark in --after FAIL
            rc, _, _ = run_cli("subtract", "--before", str(b1000), "--after", str(a900_no_bench))
            self.assertEqual(rc, 1)

            # Failing --test-cmd FAIL
            rc, _, _ = run_cli(
                "subtract",
                "--before",
                str(b1000),
                "--after",
                str(a900),
                "--test-cmd",
                sys.executable,
                "-c",
                "import sys; sys.exit(1)",
            )
            self.assertEqual(rc, 1)

            # Zero baseline LOC edge case
            b0 = self._write_snap(tdir / "b0.json", 0, None)
            a0 = self._write_snap(tdir / "a0.json", 0, None)
            rc, _, err = run_cli("subtract", "--before", str(b0), "--after", str(a0), "--min-reduction-pct", "0")
            self.assertEqual(rc, 0, err)
            rc, _, _ = run_cli("subtract", "--before", str(b0), "--after", str(a0), "--min-reduction-pct", "1")
            self.assertEqual(rc, 1)

    def test_subtract_corrupt_snapshot_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            good = self._write_snap(tdir / "good.json", 50, None)
            corrupt = tdir / "corrupt.json"
            corrupt.write_text('{"schema_version": 1, "files": true, "code_lines": 10, "benchmark": null}', encoding="utf-8")
            rc, _, _ = run_cli("subtract", "--before", str(corrupt), "--after", str(good))
            self.assertEqual(rc, 2)


class TestRatchetSubcommand(unittest.TestCase):
    def test_ratchet_markers_comments_limits_and_verify_cmd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            tests_dir = tdir / "tests" / "nested"
            tests_dir.mkdir(parents=True)

            # 3 authentic markers + commented-out decoys
            (tests_dir / "test_props.py").write_text(
                "# @given(st.integers())\n"
                "@given(st.integers())\n"
                "def test_py_prop(x): pass\n",
                encoding="utf-8",
            )
            (tests_dir / "prop.test.ts").write_text(
                "// fc.assert(fc.property(fc.integer(), x => true))\n"
                "/* proptest! */\n"
                "fc.assert(fc.property(fc.integer(), x => x === x));\n",
                encoding="utf-8",
            )
            (tests_dir / "prop.rs").write_text(
                "proptest! {\n    #[test]\n    fn checks(x in 0..10) {}\n}\n",
                encoding="utf-8",
            )

            clean_manifest = tdir / "clean.json"
            clean_manifest.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "failures": [],
                        "resolved_seeds": [7, 11],
                    }
                ),
                encoding="utf-8",
            )

            # Exact limit (3 markers vs --min-property-tests 3) -> PASS
            rc, out, err = run_cli(
                "ratchet",
                "--manifest",
                str(clean_manifest),
                "--root",
                str(tdir),
                "--tests-glob",
                "tests/**/*.*",
                "--min-property-tests",
                "3",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["property_markers_found"], 3)

            # limit + 1 required (3 markers vs --min-property-tests 4) -> FAIL
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(clean_manifest),
                "--root",
                str(tdir),
                "--tests-glob",
                "tests/**/*.*",
                "--min-property-tests",
                "4",
            )
            self.assertEqual(rc, 1)

            # Comment-only file -> 0 authentic markers -> FAIL
            only_comments = tdir / "comment_only"
            only_comments.mkdir()
            (only_comments / "test_fake.py").write_text(
                "# @given(x)\n// fc.assert(y)\n",
                encoding="utf-8",
            )
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(clean_manifest),
                "--root",
                str(only_comments),
                "--tests-glob",
                "*.py",
            )
            self.assertEqual(rc, 1)

            # Unresolved failures in manifest without --verify-cmd -> FAIL
            dirty_manifest = tdir / "dirty.json"
            dirty_manifest.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "failures": [{"seed": 9, "exit_code": 1, "timed_out": False}],
                        "resolved_seeds": [3],
                    }
                ),
                encoding="utf-8",
            )
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(dirty_manifest),
                "--root",
                str(tdir),
                "--tests-glob",
                "tests/**/*.*",
            )
            self.assertEqual(rc, 1)

            # With --verify-cmd: PASS when target passes seeds [9, 3], FAIL when seed 9 still fails
            rc, out, err = run_cli(
                "ratchet",
                "--manifest",
                str(dirty_manifest),
                "--root",
                str(tdir),
                "--tests-glob",
                "tests/**/*.*",
                "--json",
                "--verify-cmd",
                sys.executable,
                "-c",
                "import os; assert int(os.environ['OVERLORD_SEED']) in (3, 9)",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["verified_seeds"], [9, 3])

            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(dirty_manifest),
                "--root",
                str(tdir),
                "--tests-glob",
                "tests/**/*.*",
                "--verify-cmd",
                sys.executable,
                "-c",
                "import os, sys; sys.exit(1 if os.environ['OVERLORD_SEED'] == '9' else 0)",
            )
            self.assertEqual(rc, 1)

            # Corrupt / missing manifest or invalid --min-property-tests -> exit 2
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(tdir / "missing.json"),
                "--root",
                str(tdir),
                "--tests-glob",
                "*.py",
            )
            self.assertEqual(rc, 2)
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(clean_manifest),
                "--root",
                str(tdir),
                "--tests-glob",
                "*.py",
                "--min-property-tests",
                "0",
            )
            self.assertEqual(rc, 2)


class TestLiveCliAndAdditionalBoundaries(unittest.TestCase):
    def test_help_dispatch_and_single_string_shlex(self) -> None:
        rc_help, out_help, _ = run_cli("--help")
        self.assertEqual(rc_help, 0)
        self.assertIn("fuzz", out_help)
        rc_empty, _, _ = run_cli()
        self.assertEqual(rc_empty, 2)

        # Single-token command string split cleanly via shlex with shell=False
        with tempfile.TemporaryDirectory() as tmp:
            m = Path(tmp) / "m.json"
            rc, _, err = run_cli(
                "fuzz",
                "--seeds",
                "2",
                "--jobs",
                "1",
                "--manifest",
                str(m),
                "--",
                f"{sys.executable} -c 'import os; assert int(os.environ[\"OVERLORD_SEED\"]) in (0, 1)'",
            )
            self.assertEqual(rc, 0, err)

    def test_ratchet_empty_seed_history_defaults_to_seed_zero_and_nan_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            (tdir / "test_p.py").write_text("@hypothesis.given(x=1)\ndef t(x): pass\n", encoding="utf-8")
            empty_m = tdir / "empty.json"
            empty_m.write_text(json.dumps({"schema_version": 1, "failures": []}), encoding="utf-8")

            rc, out, err = run_cli(
                "ratchet",
                "--manifest",
                str(empty_m),
                "--root",
                str(tdir),
                "--tests-glob",
                "test_*.py",
                "--json",
                "--",
                sys.executable,
                "-c",
                "import os; assert os.environ['OVERLORD_SEED'] == '0'",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["verified_seeds"], [0])

            # Non-standard JSON NaN constant must fail closed with exit 2
            nan_snap = tdir / "nan.json"
            nan_snap.write_text(
                '{"schema_version": 1, "files": 1, "code_lines": 1, "benchmark": {"median_ms": NaN}}',
                encoding="utf-8",
            )
            rc, _, _ = run_cli("subtract", "--before", str(nan_snap), "--after", str(nan_snap))
            self.assertEqual(rc, 2)


class TestRedTeamFixRegressions(unittest.TestCase):
    def test_rust_attribute_markers_lifetimes_and_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            manifest = tdir / "clean.json"
            manifest.write_text(json.dumps({"schema_version": 1, "failures": []}), encoding="utf-8")

            # 1. Real #[proptest] and #[quickcheck] detected while // and /* */ comments ignored
            rs_dir = tdir / "rs_attrs"
            rs_dir.mkdir()
            (rs_dir / "props.rs").write_text(
                "// #[proptest]\n"
                "/* #[quickcheck] */\n"
                "#[proptest]\n"
                "fn prop_one(x: u32) {}\n"
                "#[quickcheck]\n"
                "fn prop_two(y: i32) -> bool { true }\n",
                encoding="utf-8",
            )
            rc, out, err = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(rs_dir),
                "--tests-glob",
                "*.rs",
                "--min-property-tests",
                "2",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["property_markers_found"], 2)

            # 2. Commented-out Rust attributes only -> 0 markers -> exit 1
            rs_comment_only = tdir / "rs_comments"
            rs_comment_only.mkdir()
            (rs_comment_only / "only_comments.rs").write_text(
                "// #[proptest]\n/*\n * #[quickcheck]\n */\nfn plain() {}\n",
                encoding="utf-8",
            )
            rc, out, _ = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(rs_comment_only),
                "--tests-glob",
                "*.rs",
                "--json",
            )
            self.assertEqual(rc, 1)
            self.assertEqual(json.loads(out)["property_markers_found"], 0)

            # 3. Rust lifetimes ('a, &'static str) must NOT swallow comments or markers
            rs_lifetime = tdir / "rs_lifetime"
            rs_lifetime.mkdir()
            (rs_lifetime / "lifetimes.rs").write_text(
                "fn helper<'a>(x: &'a str, y: &'static str) -> &'a str {\n"
                "    let quote_char = '\\'';\n"
                "    let slash_char = '/';\n"
                "    let _ = (y, quote_char, slash_char);\n"
                "    x\n"
                "}\n"
                "/*\n"
                "#[quickcheck]\n"
                "fn commented_out(x: u8) -> bool { true }\n"
                "*/\n"
                "#[proptest]\n"
                "fn active_prop(s: String) {}\n",
                encoding="utf-8",
            )
            rc, out, err = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(rs_lifetime),
                "--tests-glob",
                "*.rs",
                "--min-property-tests",
                "1",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["property_markers_found"], 1)

    def test_multiline_block_comment_stripping_in_js_ts_ratchet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            manifest = tdir / "clean.json"
            manifest.write_text(json.dumps({"schema_version": 1, "failures": []}), encoding="utf-8")

            # Multi-line /* ... fc.assert(...) ... */ must yield 0 markers -> exit 1
            commented_dir = tdir / "commented_ts"
            commented_dir.mkdir()
            (commented_dir / "fake.test.ts").write_text(
                "/*\n * Temporarily disabled:\n * fc.assert(fc.property(fc.integer(), x => x === x));\n */\n"
                "const ok = true;\n",
                encoding="utf-8",
            )
            rc, out, _ = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(commented_dir),
                "--tests-glob",
                "*.ts",
                "--json",
            )
            self.assertEqual(rc, 1)
            self.assertEqual(json.loads(out)["property_markers_found"], 0)

            # Real fc.assert(...) after a multi-line block comment must match -> exit 0
            real_dir = tdir / "real_ts"
            real_dir.mkdir()
            (real_dir / "real.test.ts").write_text(
                "/*\n * Header comment with \"quotes\" and 'apostrophes'\n */\n"
                "const banner = \"/* not a comment */\";\n"
                "fc.assert(fc.property(fc.integer(), n => n + 0 === n));\n",
                encoding="utf-8",
            )
            rc, out, err = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(real_dir),
                "--tests-glob",
                "*.ts",
                "--json",
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["property_markers_found"], 1)

    def test_ratchet_glob_traversal_and_escaping_symlink_fail_closed_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            outside = base / "outside"
            outside.mkdir()
            outside_prop = outside / "test_outside.py"
            outside_prop.write_text("@given(x=1)\ndef test_ext(x): pass\n", encoding="utf-8")

            root = base / "repo"
            (root / "tests").mkdir(parents=True)
            manifest = base / "clean.json"
            manifest.write_text(json.dumps({"schema_version": 1, "failures": []}), encoding="utf-8")

            # 1. Parent traversal '../*.py' -> exit 2
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(root),
                "--tests-glob",
                "../outside/*.py",
            )
            self.assertEqual(rc, 2)

            # 2. Direct file symlink inside --root pointing outside --root -> exit 2
            link_file = root / "tests" / "test_escape.py"
            link_file.symlink_to(outside_prop)
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(root),
                "--tests-glob",
                "tests/*.py",
            )
            self.assertEqual(rc, 2)
            link_file.unlink()

            # 3. Directory symlink inside --root pointing outside --root -> exit 2
            link_dir = root / "tests" / "escaped_dir"
            link_dir.symlink_to(outside)
            rc, _, _ = run_cli(
                "ratchet",
                "--manifest",
                str(manifest),
                "--root",
                str(root),
                "--tests-glob",
                "tests/**/*.py",
            )
            self.assertEqual(rc, 2)

    def test_subtract_counter_mismatch_and_string_literal_comment_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)

            # 1. Cross-counter mismatch (tokei vs python) must fail closed with exit 2
            snap_tokei = tdir / "before_tokei.json"
            snap_python = tdir / "after_python.json"
            snap_tokei.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "root": ".",
                        "counter": "tokei",
                        "files": 3,
                        "code_lines": 100,
                        "benchmark": None,
                    }
                ),
                encoding="utf-8",
            )
            snap_python.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "root": ".",
                        "counter": "python",
                        "files": 3,
                        "code_lines": 95,
                        "benchmark": None,
                    }
                ),
                encoding="utf-8",
            )
            rc, _, err = run_cli(
                "subtract",
                "--before",
                str(snap_tokei),
                "--after",
                str(snap_python),
            )
            self.assertEqual(rc, 2)
            self.assertIn("counter mismatch", err.lower())

            # Blank counter string must also fail closed with exit 2
            bad_counter = tdir / "bad_counter.json"
            bad_counter.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "counter": "   ",
                        "files": 1,
                        "code_lines": 10,
                        "benchmark": None,
                    }
                ),
                encoding="utf-8",
            )
            rc, _, _ = run_cli("subtract", "--before", str(bad_counter), "--after", str(snap_python))
            self.assertEqual(rc, 2)

            # 2. snapshot --no-tokei must not let "https://..." or "/*" inside strings swallow lines
            js_proj = tdir / "js_proj"
            js_proj.mkdir()
            (js_proj / "strings.js").write_text(
                'const url = "https://example.com";\n'
                'const glob = "/*";\n'
                "const next = 1;\n",
                encoding="utf-8",
            )
            out_snap = tdir / "js_snap.json"
            rc, _, err = run_cli(
                "snapshot",
                "--root",
                str(js_proj),
                "--out",
                str(out_snap),
                "--no-tokei",
            )
            self.assertEqual(rc, 0, err)
            snap_data = json.loads(out_snap.read_text(encoding="utf-8"))
            self.assertEqual(snap_data["files"], 1)
            self.assertEqual(snap_data["code_lines"], 3)

            # 3. Nit 1: reduction_pct rounded to 4 decimals when after_loc > before_loc (3 -> 4 = -33.3333)
            b3 = tdir / "b3.json"
            a4 = tdir / "a4.json"
            b3.write_text(
                json.dumps({"schema_version": 1, "counter": "python", "files": 1, "code_lines": 3, "benchmark": None}),
                encoding="utf-8",
            )
            a4.write_text(
                json.dumps({"schema_version": 1, "counter": "python", "files": 1, "code_lines": 4, "benchmark": None}),
                encoding="utf-8",
            )
            rc, out, _ = run_cli("subtract", "--before", str(b3), "--after", str(a4), "--json")
            self.assertEqual(rc, 1)
            self.assertEqual(json.loads(out)["reduction_pct"], -33.3333)


if __name__ == "__main__":
    unittest.main()
