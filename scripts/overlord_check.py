#!/usr/bin/env python3
"""Deterministic verification gates for overlord-mode (Python 3.10+ stdlib only).

Subcommands:
  fuzz      Run 0-Token deterministic seed sweeps or replay failure manifests.
  snapshot  Capture repository code line counts and optional median benchmark latency.
  subtract  Gate post-green code subtraction against LOC bloat, test failure, or speed regression.
  ratchet   Verify zero unresolved fuzz seeds and enforce permanent property-test markers.
  doctor    Read-only environment readiness check across L1/L2/L3 tools and 19 standalone CLIs.
  init      Initialize project .overlord.json, .gitignore, optional CI workflow, and agent doc block.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import importlib.metadata
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import pkgutil
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any, Sequence

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import cli_registry  # noqa: E402

SCHEMA_VERSION = 1

EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".agents",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "node_modules",
        "target",
        "dist",
        "build",
        ".venv",
        "venv",
        "overlord-artifacts",
        ".tox",
        ".nox",
    }
)

NON_CODE_TOKEI_LANGS: frozenset[str] = frozenset(
    {
        "Total",
        "Markdown",
        "Text",
        "Plain Text",
        "JSON",
        "YAML",
        "TOML",
        "CSV",
        "TSV",
        "SVG",
    }
)

SOURCE_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py",
        ".rs",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".go",
        ".c",
        ".h",
        ".cpp",
        ".hpp",
        ".java",
        ".kt",
        ".swift",
        ".rb",
        ".sh",
        ".zsh",
        ".lua",
        ".zig",
        ".sql",
        ".css",
        ".html",
    }
)

HASH_COMMENT_EXTS: frozenset[str] = frozenset({".py", ".rb", ".sh", ".zsh", ".pl", ".r"})
SQL_LUA_EXTS: frozenset[str] = frozenset({".sql", ".lua"})
C_LIKE_COMMENT_EXTS: frozenset[str] = frozenset(
    {
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".rs",
        ".go",
        ".c",
        ".h",
        ".cpp",
        ".hpp",
        ".java",
        ".kt",
        ".swift",
        ".scala",
        ".cs",
        ".zig",
        ".css",
    }
)
BACKTICK_STRING_EXTS: frozenset[str] = frozenset({".js", ".jsx", ".ts", ".tsx", ".go"})

PROPERTY_MARKERS: tuple[str, ...] = (
    "@given",
    "@hypothesis.given",
    "fc.assert(",
    "proptest!",
    "#[proptest]",
    "quickcheck!",
    "#[quickcheck]",
    "quick.Check(",
    "rapid.Check(",
    "Prop.forAll(",
)


class ValidationError(Exception):
    """Raised when CLI arguments, input files, or schemas violate fail-closed invariants."""


@dataclass(frozen=True)
class CommandResult:
    exit_code: int | None
    timed_out: bool
    duration_ms: float
    stdout_bytes: bytes
    stderr_bytes: bytes


def is_strict_int(val: Any) -> bool:
    """Return True iff val is an int and NOT a bool (isinstance(True, int) is True)."""
    return isinstance(val, int) and not isinstance(val, bool)


def is_finite_number(val: Any) -> bool:
    """Return True iff val is an int or float (not bool) and finite."""
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(float(val))
    )


def _reject_json_constant(const: str) -> Any:
    raise ValidationError(f"Non-standard JSON constant rejected: {const}")


def load_json_object(path: Path, label: str) -> dict[str, Any]:
    """Read and parse a strict JSON object from disk, failing closed on any anomaly."""
    if not path.exists():
        raise ValidationError(f"{label} file not found: {path}")
    if not path.is_file():
        raise ValidationError(f"{label} path is not a regular file: {path}")
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValidationError(f"Unable to read {label} '{path}': {exc}") from exc
    try:
        data = json.loads(raw, parse_constant=_reject_json_constant)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValidationError(f"Malformed JSON in {label} '{path}': {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"{label} '{path}' root must be a JSON object")
    return data


def atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text atomically via a sibling temporary file and os.replace."""
    if path.exists() and path.is_dir() and not path.is_symlink():
        raise ValidationError(f"Output path is an existing directory: {path}")
    parent = path.parent if str(path.parent) != "" else Path(".")
    try:
        parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ValidationError(f"Cannot create parent directory '{parent}': {exc}") from exc

    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
            newline="\n",
        ) as tmp_file:
            tmp_path = tmp_file.name
            tmp_file.write(text)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, path)
        tmp_path = None
    except OSError as exc:
        raise ValidationError(f"Failed atomic write to '{path}': {exc}") from exc
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write JSON atomically via a sibling temporary file and os.replace."""
    atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def normalize_command(tokens: Sequence[str] | None) -> list[str]:
    """Normalize command tokens into an argv list suitable for Popen(shell=False)."""
    if not tokens:
        raise ValidationError("Target command is missing or empty")
    if len(tokens) >= 2:
        if not tokens[0] or not tokens[0].strip():
            raise ValidationError("Command executable token cannot be empty")
        return list(tokens)

    single = tokens[0]
    if not single or not single.strip():
        raise ValidationError("Target command cannot be blank")
    if Path(single).exists() or shutil.which(single) is not None:
        return [single]
    try:
        parsed = shlex.split(single)
    except ValueError as exc:
        raise ValidationError(f"Cannot parse command string '{single}': {exc}") from exc
    if not parsed or not parsed[0].strip():
        raise ValidationError("Target command resolved to zero tokens")
    return parsed


def truncate_utf8(raw: bytes, max_bytes: int) -> str:
    """Truncate raw bytes up to max_bytes and decode safely as UTF-8."""
    if max_bytes <= 0:
        return ""
    return raw[:max_bytes].decode("utf-8", errors="replace")


_WIN_NEW_PROCESS_GROUP = 0x00000200


def _terminate_process_group_before_reap(proc: subprocess.Popen[bytes]) -> None:
    """Terminate an owned child process tree/group before proc.wait() reaps the leader PID."""
    if proc.returncode is not None:
        return
    if os.name == "nt":
        run_command_bounded(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            timeout_sec=5.0,
            new_process_group=False,
        )
        if proc.returncode is None:
            try:
                proc.kill()
            except OSError:
                pass
        return

    pgid = proc.pid
    try:
        os.killpg(pgid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        return

    deadline = time.monotonic() + 0.2
    group_alive = True
    while time.monotonic() < deadline:
        try:
            os.killpg(pgid, 0)
        except (ProcessLookupError, PermissionError, OSError):
            group_alive = False
            break
        time.sleep(0.01)

    if group_alive and proc.returncode is None:
        try:
            os.killpg(pgid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            pass


def _drain_after_timeout(
    proc: subprocess.Popen[bytes],
    partial_out: bytes | None,
    partial_err: bytes | None,
) -> tuple[bytes, bytes]:
    """Safely drain or close child pipes and reap the leader without hanging."""
    try:
        out_bytes, err_bytes = proc.communicate(timeout=1.0)
        return out_bytes or b"", err_bytes or b""
    except subprocess.TimeoutExpired as exc2:
        out_bytes = exc2.stdout if isinstance(exc2.stdout, bytes) else (partial_out or b"")
        err_bytes = exc2.stderr if isinstance(exc2.stderr, bytes) else (partial_err or b"")
        for stream in (proc.stdout, proc.stderr):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            pass
        return out_bytes, err_bytes


def run_command_bounded(
    argv: Sequence[str],
    *,
    timeout_sec: float,
    env: dict[str, str] | None = None,
    cwd: Path | None = None,
    new_process_group: bool = True,
) -> CommandResult:
    """Execute argv with shell=False in its own process group and bounded timeout."""
    start_ns = time.monotonic_ns()
    cwd_str = str(cwd) if cwd is not None else None
    try:
        proc = subprocess.Popen(
            list(argv),
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            cwd=cwd_str,
            start_new_session=(new_process_group and os.name != "nt"),
            creationflags=(_WIN_NEW_PROCESS_GROUP if (new_process_group and os.name == "nt") else 0),
        )
    except FileNotFoundError as exc:
        elapsed_ms = (time.monotonic_ns() - start_ns) / 1_000_000.0
        return CommandResult(127, False, elapsed_ms, b"", str(exc).encode("utf-8", "replace"))
    except PermissionError as exc:
        elapsed_ms = (time.monotonic_ns() - start_ns) / 1_000_000.0
        return CommandResult(126, False, elapsed_ms, b"", str(exc).encode("utf-8", "replace"))
    except OSError as exc:
        elapsed_ms = (time.monotonic_ns() - start_ns) / 1_000_000.0
        return CommandResult(127, False, elapsed_ms, b"", str(exc).encode("utf-8", "replace"))

    try:
        out_bytes, err_bytes = proc.communicate(timeout=timeout_sec)
        elapsed_ms = (time.monotonic_ns() - start_ns) / 1_000_000.0
        return CommandResult(
            exit_code=proc.returncode,
            timed_out=False,
            duration_ms=elapsed_ms,
            stdout_bytes=out_bytes or b"",
            stderr_bytes=err_bytes or b"",
        )
    except subprocess.TimeoutExpired as exc:
        partial_out = exc.stdout if isinstance(exc.stdout, bytes) else None
        partial_err = exc.stderr if isinstance(exc.stderr, bytes) else None
        if new_process_group:
            _terminate_process_group_before_reap(proc)
        else:
            try:
                proc.kill()
            except OSError:
                pass
        out_bytes, err_bytes = _drain_after_timeout(proc, partial_out, partial_err)
        elapsed_ms = (time.monotonic_ns() - start_ns) / 1_000_000.0
        return CommandResult(
            exit_code=None,
            timed_out=True,
            duration_ms=elapsed_ms,
            stdout_bytes=out_bytes,
            stderr_bytes=err_bytes,
        )
    except KeyboardInterrupt:
        if new_process_group:
            _terminate_process_group_before_reap(proc)
        else:
            try:
                proc.kill()
            except OSError:
                pass
        _drain_after_timeout(proc, None, None)
        raise


def validate_fuzz_manifest(data: dict[str, Any], path: Path) -> dict[str, Any]:
    """Strictly validate a fuzz manifest v1 structure, failing closed on schema violations."""
    version = data.get("schema_version")
    if not is_strict_int(version) or version != SCHEMA_VERSION:
        raise ValidationError(
            f"Manifest '{path}' has unsupported or invalid schema_version: {version!r}"
        )

    failures = data.get("failures")
    if not isinstance(failures, list):
        raise ValidationError(f"Manifest '{path}' field 'failures' must be a list")

    for idx, entry in enumerate(failures):
        if not isinstance(entry, dict):
            raise ValidationError(f"Manifest '{path}' failures[{idx}] must be an object")
        if "seed" not in entry or not is_strict_int(entry["seed"]):
            raise ValidationError(
                f"Manifest '{path}' failures[{idx}].seed must be a non-boolean integer"
            )
        if "exit_code" not in entry or not (
            entry["exit_code"] is None or is_strict_int(entry["exit_code"])
        ):
            raise ValidationError(
                f"Manifest '{path}' failures[{idx}].exit_code must be null or integer"
            )
        if "timed_out" not in entry or not isinstance(entry["timed_out"], bool):
            raise ValidationError(
                f"Manifest '{path}' failures[{idx}].timed_out must be a boolean"
            )

    if "resolved_seeds" in data:
        resolved = data["resolved_seeds"]
        if not isinstance(resolved, list) or not all(is_strict_int(s) for s in resolved):
            raise ValidationError(
                f"Manifest '{path}' field 'resolved_seeds' must be a list of integers"
            )

    if "command" in data:
        cmd = data["command"]
        if (
            not isinstance(cmd, list)
            or len(cmd) == 0
            or not all(isinstance(t, str) for t in cmd)
            or not cmd[0].strip()
        ):
            raise ValidationError(
                f"Manifest '{path}' field 'command' must be a non-empty list of strings"
            )

    return data


def validate_snapshot(data: dict[str, Any], path: Path) -> dict[str, Any]:
    """Strictly validate a snapshot JSON file."""
    version = data.get("schema_version")
    if not is_strict_int(version) or version != SCHEMA_VERSION:
        raise ValidationError(
            f"Snapshot '{path}' has unsupported or invalid schema_version: {version!r}"
        )
    for field in ("files", "code_lines"):
        val = data.get(field)
        if not is_strict_int(val) or val < 0:
            raise ValidationError(
                f"Snapshot '{path}' field '{field}' must be a non-negative integer"
            )
    if "counter" in data:
        counter_val = data["counter"]
        if not isinstance(counter_val, str) or not counter_val.strip():
            raise ValidationError(
                f"Snapshot '{path}' field 'counter' must be a non-empty string"
            )
    if "benchmark" not in data:
        raise ValidationError(f"Snapshot '{path}' missing required 'benchmark' field")
    bench = data["benchmark"]
    if bench is not None:
        if not isinstance(bench, dict):
            raise ValidationError(f"Snapshot '{path}' field 'benchmark' must be object or null")
        median_ms = bench.get("median_ms")
        if not is_finite_number(median_ms) or float(median_ms) < 0:
            raise ValidationError(
                f"Snapshot '{path}' benchmark.median_ms must be a finite number >= 0"
            )
        if "runs" in bench and (not is_strict_int(bench["runs"]) or bench["runs"] < 1):
            raise ValidationError(f"Snapshot '{path}' benchmark.runs must be an integer >= 1")
    return data


def emit_output(payload: dict[str, Any], summary_lines: Sequence[str], json_only: bool) -> None:
    """Print either raw JSON (--json) or human-readable lines plus a RECEIPT_JSON trailer."""
    if json_only:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    for line in summary_lines:
        print(line)
    print(f"RECEIPT_JSON: {json.dumps(payload, ensure_ascii=False)}")


def _split_double_dash(raw_args: Sequence[str]) -> tuple[list[str], list[str] | None]:
    """Split raw subcommand arguments at the first standalone '--' separator."""
    if "--" not in raw_args:
        return list(raw_args), None
    idx = list(raw_args).index("--")
    head = list(raw_args[:idx])
    tail = list(raw_args[idx + 1 :])
    if len(tail) == 0:
        raise ValidationError("Empty command after '--' separator")
    return head, tail


def _extract_multi_token_flag(
    args: Sequence[str],
    flag: str,
    known_options: frozenset[str],
) -> tuple[list[str], list[str] | None]:
    """Extract a multi-token command flag (e.g. --bench-cmd python3 -c '...') without losing child flags."""
    remaining: list[str] = []
    captured: list[str] | None = None
    i = 0
    n = len(args)
    eq_prefix = f"{flag}="
    while i < n:
        tok = args[i]
        if tok == flag:
            if captured is not None:
                raise ValidationError(f"Duplicate '{flag}' option is not allowed")
            i += 1
            bucket: list[str] = []
            while i < n:
                nxt = args[i]
                nxt_name = nxt.split("=", 1)[0]
                if nxt in known_options or nxt_name in known_options:
                    break
                bucket.append(nxt)
                i += 1
            if not bucket:
                raise ValidationError(f"Option '{flag}' requires at least one command token")
            captured = bucket
        elif tok.startswith(eq_prefix):
            if captured is not None:
                raise ValidationError(f"Duplicate '{flag}' option is not allowed")
            captured = [tok[len(eq_prefix) :]]
            i += 1
        else:
            remaining.append(tok)
            i += 1
    return remaining, captured


class _FailClosedParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValidationError(message)


def _parse_positive_float(raw: str, flag_name: str) -> float:
    try:
        val = float(raw)
    except ValueError as exc:
        raise ValidationError(f"{flag_name} must be a finite number > 0, got {raw!r}") from exc
    if not math.isfinite(val) or val <= 0.0:
        raise ValidationError(f"{flag_name} must be a finite number > 0, got {raw!r}")
    return val


def _parse_decimal(raw: str, flag_name: str) -> Decimal:
    try:
        dec = Decimal(raw)
    except InvalidOperation as exc:
        raise ValidationError(f"{flag_name} must be a valid decimal number, got {raw!r}") from exc
    if not dec.is_finite():
        raise ValidationError(f"{flag_name} must be finite, got {raw!r}")
    return dec


def _parse_int(raw: str, flag_name: str) -> int:
    try:
        return int(raw, 10)
    except ValueError as exc:
        raise ValidationError(f"{flag_name} must be an integer, got {raw!r}") from exc


# ---------------------------------------------------------------------------
# Subcommand 1: fuzz
# ---------------------------------------------------------------------------


_PASSTHROUGH_ENV_KEYS: tuple[str, ...] = (
    "PATH",
    "HOME",
    "USERPROFILE",
    "HOMEDRIVE",
    "HOMEPATH",
    "TMPDIR",
    "TEMP",
    "TMP",
    "LANG",
    "LC_ALL",
    "PYTHONPATH",
    "PYTHONHOME",
    "PYTHONDONTWRITEBYTECODE",
    "VIRTUAL_ENV",
    "SYSTEMROOT",
    "WINDIR",
    "PATHEXT",
    "COMSPEC",
)


def _build_seed_env(seed: int) -> dict[str, str]:
    """Construct a minimal child environment with OVERLORD_SEED and explicit runtime variables."""
    child_env: dict[str, str] = {"OVERLORD_SEED": str(seed)}
    for key in _PASSTHROUGH_ENV_KEYS:
        val = os.getenv(key)
        if val is not None:
            child_env[key] = val
    return child_env


def _run_single_seed(
    seed: int,
    base_argv: Sequence[str],
    timeout_sec: float,
    max_output_bytes: int,
) -> tuple[int, bool, dict[str, Any] | None]:
    argv = [token.replace("{seed}", str(seed)) for token in base_argv]
    child_env = _build_seed_env(seed)

    res = run_command_bounded(argv, timeout_sec=timeout_sec, env=child_env)
    passed = (not res.timed_out) and (res.exit_code == 0)
    if passed:
        return seed, True, None

    failure_record: dict[str, Any] = {
        "seed": seed,
        "exit_code": None if res.timed_out else res.exit_code,
        "timed_out": res.timed_out,
        "duration_ms": round(res.duration_ms, 2),
        "stdout": truncate_utf8(res.stdout_bytes, max_output_bytes),
        "stderr": truncate_utf8(res.stderr_bytes, max_output_bytes),
    }
    return seed, False, failure_record


def handle_fuzz(raw_args: Sequence[str]) -> int:
    head_args, dash_cmd = _split_double_dash(raw_args)

    parser = _FailClosedParser(
        prog="overlord_check.py fuzz",
        description="Run deterministic 0-Token seed fuzzing or replay failed seeds from a manifest.",
    )
    parser.add_argument("--seeds", type=str, default=None, help="Run N seeds starting at seed 0.")
    parser.add_argument("--start-seed", type=str, default=None, help="Starting integer seed (use with --count).")
    parser.add_argument("--count", type=str, default=None, help="Number of seeds to execute.")
    parser.add_argument("--replay", type=str, default=None, help="Path to existing fuzz manifest JSON to replay.")
    parser.add_argument("--timeout", type=str, default="10.0", help="Per-seed timeout in seconds (> 0).")
    parser.add_argument("--jobs", type=str, default="1", help="Parallel worker threads (>= 1).")
    parser.add_argument("--manifest", type=str, default=None, help="Output path for fuzz manifest JSON.")
    parser.add_argument("--max-output-bytes", type=str, default="4096", help="Max captured stdout/stderr bytes per failure.")
    parser.add_argument("--json", action="store_true", help="Emit pure JSON output only.")
    parser.add_argument("cmd", nargs="*", help="Target command tokens (prefer passing after '--').")

    ns = parser.parse_args(head_args)

    timeout_sec = _parse_positive_float(ns.timeout, "--timeout")
    jobs = _parse_int(ns.jobs, "--jobs")
    if jobs < 1:
        raise ValidationError(f"--jobs must be >= 1, got {jobs}")
    max_output_bytes = _parse_int(ns.max_output_bytes, "--max-output-bytes")
    if max_output_bytes < 0:
        raise ValidationError(f"--max-output-bytes must be >= 0, got {max_output_bytes}")

    if ns.cmd and dash_cmd is not None:
        raise ValidationError("Specify target command either positionally or after '--', not both")
    raw_cmd_tokens = dash_cmd if dash_cmd is not None else (ns.cmd if ns.cmd else None)

    has_seeds = ns.seeds is not None
    has_count = ns.count is not None
    has_start = ns.start_seed is not None
    has_replay = ns.replay is not None

    prior_resolved: list[int] = []
    is_replay = False

    if has_replay:
        if has_seeds or has_count or has_start:
            raise ValidationError("--replay cannot be combined with --seeds, --start-seed, or --count")
        is_replay = True
        replay_path = Path(ns.replay)
        loaded_manifest = validate_fuzz_manifest(
            load_json_object(replay_path, "Replay manifest"), replay_path
        )
        seen_seeds: set[int] = set()
        seed_list: list[int] = []
        for entry in loaded_manifest["failures"]:
            s = entry["seed"]
            if s not in seen_seeds:
                seen_seeds.add(s)
                seed_list.append(s)
        for s in loaded_manifest.get("resolved_seeds", []):
            if s not in prior_resolved:
                prior_resolved.append(s)

        if raw_cmd_tokens is not None:
            base_argv = normalize_command(raw_cmd_tokens)
        elif "command" in loaded_manifest:
            base_argv = list(loaded_manifest["command"])
        else:
            raise ValidationError("Missing target command for --replay (none on CLI or in manifest)")
    elif has_seeds:
        if has_count or has_start:
            raise ValidationError("--seeds is mutually exclusive with --start-seed and --count")
        count = _parse_int(ns.seeds, "--seeds")
        if count < 0:
            raise ValidationError(f"--seeds must be >= 0, got {count}")
        base_argv = normalize_command(raw_cmd_tokens)
        seed_list = list(range(0, count))
    elif has_count:
        count = _parse_int(ns.count, "--count")
        if count < 0:
            raise ValidationError(f"--count must be >= 0, got {count}")
        start_seed = _parse_int(ns.start_seed, "--start-seed") if has_start else 0
        base_argv = normalize_command(raw_cmd_tokens)
        seed_list = list(range(start_seed, start_seed + count))
    else:
        raise ValidationError("Must specify one of: --seeds N, [--start-seed S] --count N, or --replay MANIFEST")

    results: list[tuple[int, bool, dict[str, Any] | None]] = []
    if len(seed_list) > 0:
        if jobs == 1 or len(seed_list) == 1:
            results = [
                _run_single_seed(s, base_argv, timeout_sec, max_output_bytes)
                for s in seed_list
            ]
        else:
            max_workers = min(jobs, len(seed_list))
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                indexed_futures = [
                    (idx, pool.submit(_run_single_seed, s, base_argv, timeout_sec, max_output_bytes))
                    for idx, s in enumerate(seed_list)
                ]
                ordered = sorted(indexed_futures, key=lambda pair: pair[0])
                results = [fut.result() for _, fut in ordered]

    failures: list[dict[str, Any]] = []
    newly_passed: list[int] = []
    for seed_val, ok, failure_rec in results:
        if ok:
            newly_passed.append(seed_val)
        elif failure_rec is not None:
            failures.append(failure_rec)

    failed_seed_set = {f["seed"] for f in failures}
    if is_replay:
        merged_resolved: list[int] = []
        for s in prior_resolved + newly_passed:
            if s not in failed_seed_set and s not in merged_resolved:
                merged_resolved.append(s)
        resolved_seeds = merged_resolved
    else:
        resolved_seeds = []

    total_seeds = len(seed_list)
    passed_seeds = len(newly_passed)
    failed_seeds = len(failures)

    manifest_payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "command": base_argv,
        "total_seeds": total_seeds,
        "passed_seeds": passed_seeds,
        "failed_seeds": failed_seeds,
        "resolved_seeds": resolved_seeds,
        "failures": failures,
    }

    if ns.manifest is not None:
        atomic_write_json(Path(ns.manifest), manifest_payload)

    verdict = "PASS" if failed_seeds == 0 else "FAIL"
    mode_desc = "replay" if is_replay else "fuzz"
    summary = [
        f"[{verdict}] overlord fuzz ({mode_desc}): total={total_seeds} passed={passed_seeds} failed={failed_seeds}"
    ]
    if failed_seeds > 0:
        sample = ", ".join(str(f["seed"]) for f in failures[:10])
        summary.append(f"  failing seeds: {sample}")
    emit_output(manifest_payload, summary, ns.json)
    return 0 if failed_seeds == 0 else 1


# ---------------------------------------------------------------------------
# Subcommand 2a: snapshot
# ---------------------------------------------------------------------------


def _consume_rust_char_literal(text: str, start: int) -> int | None:
    """If text[start:] begins a valid Rust char literal, return index past closing quote; else None."""
    n = len(text)
    if start + 2 >= n or text[start] != "'":
        return None
    nxt = text[start + 1]
    if nxt in ("'", "\n", "\r"):
        return None
    if nxt != "\\":
        return start + 3 if text[start + 2] == "'" else None
    # Escaped char literal such as '\'', '\\', '\n', '\x7f', '\u{10ffff}'
    limit = min(n, start + 14)
    j = start + 2
    if j < limit and text[j] in ("'", "\\"):
        return j + 2 if (j + 1 < limit and text[j + 1] == "'") else None
    while j < limit and text[j] not in ("\n", "\r"):
        if text[j] == "'":
            return j + 1
        j += 1
    return None


def _strip_c_like_comments(
    text: str,
    ext: str,
    *,
    single_prefix: str = "//",
    support_block: bool = True,
) -> list[str]:
    """Strip line and multi-line block comments while preserving string literals and line count."""
    if not text:
        return []

    is_rust = ext == ".rs"
    allow_backtick = ext in BACKTICK_STRING_EXTS
    raw_backtick = ext == ".go"

    out_lines: list[str] = []
    buf: list[str] = []
    in_block = False
    quote_char: str | None = None

    i = 0
    n = len(text)
    while i < n:
        ch = text[i]

        if ch == "\r":
            i += 1
            continue

        if in_block:
            if ch == "\n":
                out_lines.append("".join(buf))
                buf = []
                i += 1
            elif text.startswith("*/", i):
                in_block = False
                buf.append(" ")
                i += 2
            else:
                i += 1
            continue

        if quote_char is not None:
            if ch == "\n":
                out_lines.append("".join(buf))
                buf = []
                if quote_char != "`" and not is_rust:
                    quote_char = None
                i += 1
                continue
            if ch == "\\" and not (quote_char == "`" and raw_backtick):
                buf.append(ch)
                if i + 1 < n and text[i + 1] not in ("\n", "\r"):
                    buf.append(text[i + 1])
                    i += 2
                else:
                    i += 1
                continue
            buf.append(ch)
            if ch == quote_char:
                quote_char = None
            i += 1
            continue

        # Normal code state
        if ch == "\n":
            out_lines.append("".join(buf))
            buf = []
            i += 1
            continue

        if single_prefix and text.startswith(single_prefix, i):
            nl = text.find("\n", i + len(single_prefix))
            if nl == -1:
                i = n
            else:
                i = nl
            continue

        if support_block and text.startswith("/*", i):
            in_block = True
            i += 2
            continue

        if ch == '"':
            quote_char = '"'
            buf.append(ch)
            i += 1
            continue

        if ch == "'":
            if is_rust:
                end_char_lit = _consume_rust_char_literal(text, i)
                if end_char_lit is not None:
                    buf.append(text[i:end_char_lit])
                    i = end_char_lit
                else:
                    buf.append(ch)
                    i += 1
            else:
                quote_char = "'"
                buf.append(ch)
                i += 1
            continue

        if ch == "`" and allow_backtick:
            quote_char = "`"
            buf.append(ch)
            i += 1
            continue

        buf.append(ch)
        i += 1

    if buf or text.endswith("\n") is False:
        out_lines.append("".join(buf))
    return out_lines


def _count_c_like_lines(text: str, ext: str, single_prefix: str = "//") -> int:
    support_block = ext != ".lua"
    stripped_lines = _strip_c_like_comments(
        text,
        ext,
        single_prefix=single_prefix,
        support_block=support_block,
    )
    return sum(1 for ln in stripped_lines if ln.strip())


def _count_html_lines(lines: Sequence[str]) -> int:
    count = 0
    in_comment = False
    for raw_line in lines:
        i = 0
        n = len(raw_line)
        has_code = False
        while i < n:
            if in_comment:
                end_idx = raw_line.find("-->", i)
                if end_idx == -1:
                    i = n
                else:
                    in_comment = False
                    i = end_idx + 3
            else:
                if raw_line.startswith("<!--", i):
                    in_comment = True
                    i += 4
                    continue
                if not raw_line[i].isspace():
                    has_code = True
                i += 1
        if has_code:
            count += 1
    return count


def count_file_code_lines(file_path: Path) -> int:
    """Count non-blank, non-pure-comment source lines for a single file."""
    ext = file_path.suffix.lower()
    try:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    if ext in HASH_COMMENT_EXTS:
        return sum(1 for ln in text.splitlines() if (s := ln.strip()) and not s.startswith("#"))
    if ext == ".html":
        return _count_html_lines(text.splitlines())
    if ext in SQL_LUA_EXTS:
        return _count_c_like_lines(text, ext, single_prefix="--")
    return _count_c_like_lines(text, ext, single_prefix="//")


def count_code_python(root_path: Path) -> tuple[int, int]:
    """Pure-Python deterministic fallback line counter skipping excluded and symlinked dirs."""
    total_files = 0
    total_lines = 0
    for dirpath, dirnames, filenames in os.walk(root_path, topdown=True, followlinks=False):
        base = Path(dirpath)
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in EXCLUDED_DIRS and not (base / d).is_symlink()
        )
        for fname in sorted(filenames):
            fpath = base / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            if fpath.suffix.lower() not in SOURCE_EXTENSIONS:
                continue
            total_files += 1
            total_lines += count_file_code_lines(fpath)
    return total_files, total_lines


def count_code_tokei(root_path: Path, timeout_sec: float) -> tuple[int, int] | None:
    """Count code files and lines using tokei JSON output if available."""
    tokei_bin = shutil.which("tokei")
    if tokei_bin is None:
        return None
    argv: list[str] = [tokei_bin, "--output", "json", "--no-ignore-vcs"]
    for excluded in sorted(EXCLUDED_DIRS):
        argv.extend(["--exclude", excluded])
    argv.extend(["--", str(root_path)])

    res = run_command_bounded(argv, timeout_sec=timeout_sec)
    if res.timed_out or res.exit_code != 0:
        return None
    try:
        parsed = json.loads(res.stdout_bytes.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None

    files = 0
    code_lines = 0
    for lang, stats in parsed.items():
        if lang in NON_CODE_TOKEI_LANGS or not isinstance(stats, dict):
            continue
        reports = stats.get("reports")
        code_val = stats.get("code")
        if isinstance(reports, list):
            files += len(reports)
        if is_strict_int(code_val) and code_val >= 0:
            code_lines += code_val
    return files, code_lines


def handle_snapshot(raw_args: Sequence[str]) -> int:
    head_args, dash_cmd = _split_double_dash(raw_args)
    known_opts = frozenset(
        {"--root", "--out", "--bench-cmd", "--runs", "--timeout", "--no-tokei", "--json", "-h", "--help"}
    )
    cleaned_args, flag_bench_cmd = _extract_multi_token_flag(head_args, "--bench-cmd", known_opts)

    parser = _FailClosedParser(
        prog="overlord_check.py snapshot",
        usage=(
            "overlord_check.py snapshot --root DIR --out JSON "
            "[--bench-cmd CMD ...] [--runs N] [--timeout SEC] [--no-tokei] [--json] [-- CMD ...]"
        ),
        description="Capture repository code volume and optional median benchmark latency.",
    )
    parser.add_argument("--root", required=True, type=str, help="Root directory to measure.")
    parser.add_argument("--out", required=True, type=str, help="Output snapshot JSON path.")
    parser.add_argument("--bench-cmd", nargs="+", default=None, help="Optional benchmark command tokens.")
    parser.add_argument("--runs", type=str, default="5", help="Number of benchmark runs (>= 1).")
    parser.add_argument("--timeout", type=str, default="30.0", help="Per-run timeout in seconds (> 0).")
    parser.add_argument("--no-tokei", action="store_true", help="Force pure-Python line counter.")
    parser.add_argument("--json", action="store_true", help="Emit pure JSON output only.")

    ns = parser.parse_args(cleaned_args)

    root_path = Path(ns.root)
    if not root_path.exists() or not root_path.is_dir():
        raise ValidationError(f"--root must be an existing directory: {root_path}")

    runs = _parse_int(ns.runs, "--runs")
    if runs < 1:
        raise ValidationError(f"--runs must be >= 1, got {runs}")
    timeout_sec = _parse_positive_float(ns.timeout, "--timeout")

    if flag_bench_cmd is not None and dash_cmd is not None:
        raise ValidationError("Cannot specify both --bench-cmd and positional '--' command")
    raw_bench = flag_bench_cmd if flag_bench_cmd is not None else dash_cmd
    bench_argv = normalize_command(raw_bench) if raw_bench is not None else None

    counter_used = "python"
    counted: tuple[int, int] | None = None
    if not ns.no_tokei:
        counted = count_code_tokei(root_path, timeout_sec=timeout_sec)
        if counted is not None:
            counter_used = "tokei"
    if counted is None:
        counted = count_code_python(root_path)
        counter_used = "python"

    files_count, code_lines = counted

    benchmark_obj: dict[str, Any] | None = None
    if bench_argv is not None:
        durations_ms: list[float] = []
        for run_idx in range(1, runs + 1):
            res = run_command_bounded(bench_argv, timeout_sec=timeout_sec)
            if res.timed_out or res.exit_code != 0:
                reason = "timed out" if res.timed_out else f"exited with code {res.exit_code}"
                err_preview = truncate_utf8(res.stderr_bytes, 1024).strip()
                failure_payload = {
                    "schema_version": SCHEMA_VERSION,
                    "passed": False,
                    "error": f"Benchmark run {run_idx}/{runs} {reason}",
                    "stderr": err_preview,
                }
                emit_output(
                    failure_payload,
                    [f"[FAIL] overlord snapshot: benchmark run {run_idx}/{runs} {reason}"],
                    ns.json,
                )
                return 1
            durations_ms.append(round(res.duration_ms, 3))
        median_ms = round(float(statistics.median(durations_ms)), 3)
        benchmark_obj = {
            "command": bench_argv,
            "runs": runs,
            "durations_ms": durations_ms,
            "median_ms": median_ms,
        }

    snapshot_payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "root": str(root_path),
        "counter": counter_used,
        "files": files_count,
        "code_lines": code_lines,
        "benchmark": benchmark_obj,
    }
    atomic_write_json(Path(ns.out), snapshot_payload)

    bench_note = (
        f" median_ms={benchmark_obj['median_ms']}" if benchmark_obj is not None else ""
    )
    emit_output(
        snapshot_payload,
        [
            f"[PASS] overlord snapshot ({counter_used}): files={files_count} code_lines={code_lines}{bench_note}"
        ],
        ns.json,
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand 2b: subtract
# ---------------------------------------------------------------------------


def handle_subtract(raw_args: Sequence[str]) -> int:
    head_args, dash_cmd = _split_double_dash(raw_args)
    known_opts = frozenset(
        {
            "--before",
            "--after",
            "--test-cmd",
            "--max-regression-pct",
            "--min-reduction-pct",
            "--timeout",
            "--out",
            "--json",
            "-h",
            "--help",
        }
    )
    cleaned_args, flag_test_cmd = _extract_multi_token_flag(head_args, "--test-cmd", known_opts)

    parser = _FailClosedParser(
        prog="overlord_check.py subtract",
        usage=(
            "overlord_check.py subtract --before JSON --after JSON "
            "[--test-cmd CMD ...] [--max-regression-pct PCT] [--min-reduction-pct PCT] "
            "[--timeout SEC] [--out JSON] [--json] [-- CMD ...]"
        ),
        description="Gate post-green code subtraction against LOC bloat, test failure, and benchmark regression.",
    )
    parser.add_argument("--before", required=True, type=str, help="Baseline snapshot JSON path.")
    parser.add_argument("--after", required=True, type=str, help="Post-subtraction snapshot JSON path.")
    parser.add_argument("--test-cmd", nargs="+", default=None, help="Optional test verification command tokens.")
    parser.add_argument(
        "--max-regression-pct",
        type=str,
        default="5.0",
        help="Maximum allowed median benchmark latency regression percentage (>= 0).",
    )
    parser.add_argument(
        "--min-reduction-pct",
        type=str,
        default="0.0",
        help="Minimum required LOC reduction percentage (0 <= pct <= 100).",
    )
    parser.add_argument("--timeout", type=str, default="60.0", help="Test command timeout in seconds (> 0).")
    parser.add_argument("--out", type=str, default=None, help="Optional output receipt JSON path.")
    parser.add_argument("--json", action="store_true", help="Emit pure JSON output only.")

    ns = parser.parse_args(cleaned_args)

    max_reg_dec = _parse_decimal(ns.max_regression_pct, "--max-regression-pct")
    if max_reg_dec < Decimal(0):
        raise ValidationError(f"--max-regression-pct must be >= 0, got {ns.max_regression_pct}")

    min_red_dec = _parse_decimal(ns.min_reduction_pct, "--min-reduction-pct")
    if min_red_dec < Decimal(0) or min_red_dec > Decimal(100):
        raise ValidationError(
            f"--min-reduction-pct must be between 0 and 100, got {ns.min_reduction_pct}"
        )

    timeout_sec = _parse_positive_float(ns.timeout, "--timeout")

    if flag_test_cmd is not None and dash_cmd is not None:
        raise ValidationError("Cannot specify both --test-cmd and positional '--' command")
    raw_test = flag_test_cmd if flag_test_cmd is not None else dash_cmd
    test_argv = normalize_command(raw_test) if raw_test is not None else None

    before_path = Path(ns.before)
    after_path = Path(ns.after)
    before_snap = validate_snapshot(load_json_object(before_path, "Before snapshot"), before_path)
    after_snap = validate_snapshot(load_json_object(after_path, "After snapshot"), after_path)

    before_counter = before_snap.get("counter")
    after_counter = after_snap.get("counter")
    if (
        before_counter is not None
        and after_counter is not None
        and before_counter != after_counter
    ):
        raise ValidationError(
            f"Snapshot counter mismatch: --before used '{before_counter}' "
            f"but --after used '{after_counter}'"
        )

    reasons: list[str] = []

    # 1. Optional empirical test gate
    test_info: dict[str, Any] | None = None
    test_passed = True
    if test_argv is not None:
        res = run_command_bounded(test_argv, timeout_sec=timeout_sec)
        test_passed = (not res.timed_out) and (res.exit_code == 0)
        test_info = {
            "command": test_argv,
            "passed": test_passed,
            "exit_code": None if res.timed_out else res.exit_code,
            "timed_out": res.timed_out,
            "duration_ms": round(res.duration_ms, 2),
        }
        if not test_passed:
            why = "timed out" if res.timed_out else f"exited with code {res.exit_code}"
            reasons.append(f"Test command failed ({why})")

    # 2. Exact Decimal LOC gate
    before_loc: int = before_snap["code_lines"]
    after_loc: int = after_snap["code_lines"]
    delta_loc = after_loc - before_loc

    if after_loc > before_loc:
        loc_passed = False
        reasons.append(f"Code lines increased from {before_loc} to {after_loc} (+{delta_loc})")
        reduction_pct_float = (
            round(
                float((Decimal(before_loc - after_loc) * Decimal(100)) / Decimal(before_loc)),
                4,
            )
            if before_loc > 0
            else 0.0
        )
    elif before_loc == 0:
        reduction_pct_float = 0.0
        loc_passed = (after_loc == 0) and (min_red_dec == Decimal(0))
        if not loc_passed:
            reasons.append(
                f"Cannot achieve {min_red_dec}% reduction from 0 baseline code lines"
            )
    else:
        removed = Decimal(before_loc - after_loc)
        lhs = removed * Decimal(100)
        rhs = min_red_dec * Decimal(before_loc)
        reduction_pct_float = round(float(lhs / Decimal(before_loc)), 4)
        loc_passed = lhs >= rhs
        if not loc_passed:
            reasons.append(
                f"LOC reduction {reduction_pct_float}% ({before_loc} -> {after_loc}) is below required {min_red_dec}%"
            )

    # 3. Exact Decimal benchmark regression gate
    before_bench = before_snap["benchmark"]
    after_bench = after_snap["benchmark"]
    bench_passed = True
    bench_info: dict[str, Any] | None = None

    if before_bench is not None and after_bench is None:
        bench_passed = False
        reasons.append("Benchmark present in --before snapshot was dropped in --after snapshot")
        bench_info = {"before_median_ms": before_bench["median_ms"], "after_median_ms": None, "passed": False}
    elif before_bench is not None and after_bench is not None:
        before_ms = Decimal(str(before_bench["median_ms"]))
        after_ms = Decimal(str(after_bench["median_ms"]))
        if before_ms == Decimal(0):
            bench_passed = after_ms == Decimal(0)
            reg_pct_float = 0.0 if bench_passed else float("inf")
        else:
            diff_lhs = (after_ms - before_ms) * Decimal(100)
            limit_rhs = max_reg_dec * before_ms
            bench_passed = diff_lhs <= limit_rhs
            reg_pct_float = round(float(diff_lhs / before_ms), 4)
        if not bench_passed:
            reasons.append(
                f"Benchmark median regressed from {before_ms}ms to {after_ms}ms (exceeds +{max_reg_dec}%)"
            )
        bench_info = {
            "before_median_ms": float(before_ms),
            "after_median_ms": float(after_ms),
            "regression_pct": reg_pct_float if math.isfinite(reg_pct_float) else None,
            "max_regression_pct": float(max_reg_dec),
            "passed": bench_passed,
        }

    overall_passed = test_passed and loc_passed and bench_passed
    receipt: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "passed": overall_passed,
        "before_code_lines": before_loc,
        "after_code_lines": after_loc,
        "delta_code_lines": delta_loc,
        "reduction_pct": reduction_pct_float,
        "min_reduction_pct": float(min_red_dec),
        "loc_passed": loc_passed,
        "test": test_info,
        "benchmark": bench_info,
        "reasons": reasons,
    }

    if ns.out is not None:
        atomic_write_json(Path(ns.out), receipt)

    verdict = "PASS" if overall_passed else "FAIL"
    lines = [
        f"[{verdict}] overlord subtract: code_lines {before_loc} -> {after_loc} (delta={delta_loc}, reduction={reduction_pct_float}%)"
    ]
    for r in reasons:
        lines.append(f"  reason: {r}")
    emit_output(receipt, lines, ns.json)
    return 0 if overall_passed else 1


# ---------------------------------------------------------------------------
# Subcommand 3: ratchet
# ---------------------------------------------------------------------------


def _glob_static_prefix(root_path: Path, normalized_glob: str) -> Path:
    """Return the deepest non-wildcard directory prefix under root_path for a relative glob."""
    prefix = root_path
    for part in Path(normalized_glob).parts:
        if any(ch in part for ch in ("*", "?", "[")):
            break
        candidate = prefix / part
        if candidate.exists() and candidate.is_dir():
            if part in EXCLUDED_DIRS:
                return prefix
            prefix = candidate
        else:
            break
    return prefix


def _verify_no_escaping_symlinks_in_recursive_prefix(
    root_path: Path,
    root_resolved: Path,
    normalized_glob: str,
) -> None:
    """When '**' is used, ensure symlinked directories under the glob prefix stay within --root."""
    if "**" not in Path(normalized_glob).parts:
        return
    start_dir = _glob_static_prefix(root_path, normalized_glob)
    if start_dir.is_symlink():
        resolved_start = start_dir.resolve()
        if not resolved_start.is_relative_to(root_resolved):
            raise ValidationError(
                f"Symlink directory '{start_dir}' resolves outside --root '{root_path}'"
            )
    for dirpath, dirnames, _ in os.walk(start_dir, topdown=True, followlinks=False):
        base = Path(dirpath)
        kept: list[str] = []
        for d in sorted(dirnames):
            if d in EXCLUDED_DIRS:
                continue
            sub = base / d
            if sub.is_symlink():
                try:
                    sub_resolved = sub.resolve()
                except OSError as exc:
                    raise ValidationError(f"Cannot resolve symlink directory '{sub}': {exc}") from exc
                if not sub_resolved.is_relative_to(root_resolved):
                    raise ValidationError(
                        f"Symlink directory '{sub}' resolves outside --root '{root_path}' ('{sub_resolved}')"
                    )
            else:
                kept.append(d)
        dirnames[:] = kept


def _scan_property_markers(root_path: Path, tests_glob: str) -> tuple[int, list[str]]:
    if not tests_glob or not tests_glob.strip():
        raise ValidationError("--tests-glob cannot be empty")
    normalized_glob = tests_glob.replace("\\", "/")
    if Path(tests_glob).is_absolute() or normalized_glob.startswith("/"):
        raise ValidationError(f"--tests-glob must be a relative pattern under --root: '{tests_glob}'")
    if ".." in Path(normalized_glob).parts:
        raise ValidationError(
            f"--tests-glob must not contain parent traversal ('..'): '{tests_glob}'"
        )

    try:
        root_resolved = root_path.resolve()
    except OSError as exc:
        raise ValidationError(f"Cannot resolve --root '{root_path}': {exc}") from exc

    _verify_no_escaping_symlinks_in_recursive_prefix(root_path, root_resolved, normalized_glob)

    try:
        candidates = list(root_path.glob(tests_glob))
    except (ValueError, NotImplementedError, OSError) as exc:
        raise ValidationError(f"Invalid --tests-glob pattern '{tests_glob}': {exc}") from exc

    seen_paths: set[Path] = set()
    matched_files: list[Path] = []
    for cand in sorted(candidates):
        rel_lexical = cand.relative_to(root_path)
        if any(part in EXCLUDED_DIRS for part in rel_lexical.parts):
            continue
        try:
            cand_resolved = cand.resolve()
        except OSError as exc:
            raise ValidationError(f"Cannot resolve matched test path '{cand}': {exc}") from exc
        if not cand_resolved.is_relative_to(root_resolved):
            raise ValidationError(
                f"Matched path '{cand}' resolves outside --root '{root_path}' ('{cand_resolved}')"
            )
        rel_resolved = cand_resolved.relative_to(root_resolved)
        if any(part in EXCLUDED_DIRS for part in rel_resolved.parts):
            continue
        if not cand_resolved.is_file():
            continue
        if cand_resolved not in seen_paths:
            seen_paths.add(cand_resolved)
            matched_files.append(cand)

    marker_count = 0
    files_with_markers: list[str] = []
    for fpath in matched_files:
        ext = fpath.suffix.lower()
        text = fpath.read_text(encoding="utf-8", errors="replace")

        if ext in HASH_COMMENT_EXTS:
            scannable_lines = [
                s
                for ln in text.splitlines()
                if (s := ln.strip()) and not s.startswith("#") and not s.startswith("//")
            ]
        elif ext in C_LIKE_COMMENT_EXTS:
            scannable_lines = [
                s
                for ln in _strip_c_like_comments(text, ext, single_prefix="//", support_block=True)
                if (s := ln.strip())
            ]
        elif ext in SQL_LUA_EXTS:
            scannable_lines = [
                s
                for ln in _strip_c_like_comments(
                    text, ext, single_prefix="--", support_block=(ext == ".sql")
                )
                if (s := ln.strip())
            ]
        else:
            scannable_lines = [
                s
                for ln in _strip_c_like_comments(text, ext, single_prefix="//", support_block=True)
                if (s := ln.strip()) and (s.startswith("#[") or not s.startswith("#"))
            ]

        file_hits = 0
        for stripped in scannable_lines:
            for marker in PROPERTY_MARKERS:
                if marker in stripped:
                    file_hits += stripped.count(marker)
        if file_hits > 0:
            marker_count += file_hits
            files_with_markers.append(str(fpath))
    return marker_count, files_with_markers


def handle_ratchet(raw_args: Sequence[str]) -> int:
    head_args, dash_cmd = _split_double_dash(raw_args)
    known_opts = frozenset(
        {
            "--manifest",
            "--tests-glob",
            "--root",
            "--min-property-tests",
            "--verify-cmd",
            "--timeout",
            "--json",
            "-h",
            "--help",
        }
    )
    cleaned_args, flag_verify_cmd = _extract_multi_token_flag(head_args, "--verify-cmd", known_opts)

    parser = _FailClosedParser(
        prog="overlord_check.py ratchet",
        usage=(
            "overlord_check.py ratchet --manifest REPLAY_JSON --tests-glob GLOB "
            "[--root DIR] [--min-property-tests N] [--verify-cmd CMD ...] "
            "[--timeout SEC] [--json] [-- CMD ...]"
        ),
        description="Verify zero unresolved fuzz seeds and enforce authentic property-test markers.",
    )
    parser.add_argument("--manifest", required=True, type=str, help="Fuzz replay manifest JSON path.")
    parser.add_argument("--tests-glob", required=True, type=str, help="Relative glob for test files under --root.")
    parser.add_argument("--root", type=str, default=".", help="Repository root directory (default '.').")
    parser.add_argument("--min-property-tests", type=str, default="1", help="Minimum property-test markers (>= 1).")
    parser.add_argument("--verify-cmd", nargs="+", default=None, help="Optional seed replay command tokens.")
    parser.add_argument("--timeout", type=str, default="30.0", help="Per-seed verification timeout in seconds (> 0).")
    parser.add_argument("--json", action="store_true", help="Emit pure JSON output only.")

    ns = parser.parse_args(cleaned_args)

    root_path = Path(ns.root)
    if not root_path.exists() or not root_path.is_dir():
        raise ValidationError(f"--root must be an existing directory: {root_path}")

    min_prop = _parse_int(ns.min_property_tests, "--min-property-tests")
    if min_prop < 1:
        raise ValidationError(f"--min-property-tests must be >= 1, got {min_prop}")

    timeout_sec = _parse_positive_float(ns.timeout, "--timeout")

    if flag_verify_cmd is not None and dash_cmd is not None:
        raise ValidationError("Cannot specify both --verify-cmd and positional '--' command")
    raw_verify = flag_verify_cmd if flag_verify_cmd is not None else dash_cmd
    verify_argv = normalize_command(raw_verify) if raw_verify is not None else None

    manifest_path = Path(ns.manifest)
    manifest = validate_fuzz_manifest(
        load_json_object(manifest_path, "Ratchet manifest"), manifest_path
    )

    reasons: list[str] = []
    verified_seeds: list[int] = []
    failing_verify_seeds: list[int] = []

    if verify_argv is None:
        unresolved_count = len(manifest["failures"])
        seeds_passed = unresolved_count == 0
        if not seeds_passed:
            reasons.append(f"Manifest still contains {unresolved_count} unresolved failure seed(s)")
    else:
        combined: list[int] = [entry["seed"] for entry in manifest["failures"]] + list(
            manifest.get("resolved_seeds", [])
        )
        dedup_seeds: list[int] = []
        seen: set[int] = set()
        for s in combined:
            if s not in seen:
                seen.add(s)
                dedup_seeds.append(s)
        if not dedup_seeds:
            dedup_seeds = [0]

        for s in dedup_seeds:
            verified_seeds.append(s)
            argv = [tok.replace("{seed}", str(s)) for tok in verify_argv]
            child_env = _build_seed_env(s)
            res = run_command_bounded(argv, timeout_sec=timeout_sec, env=child_env)
            if res.timed_out or res.exit_code != 0:
                failing_verify_seeds.append(s)

        seeds_passed = len(failing_verify_seeds) == 0
        if not seeds_passed:
            reasons.append(f"Verification command failed on seed(s): {failing_verify_seeds}")

    marker_count, matched_marker_files = _scan_property_markers(root_path, ns.tests_glob)
    markers_passed = marker_count >= min_prop
    if not markers_passed:
        reasons.append(
            f"Found {marker_count} property-test marker(s) across '{ns.tests_glob}', below required {min_prop}"
        )

    overall_passed = seeds_passed and markers_passed
    receipt: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "passed": overall_passed,
        "seeds_passed": seeds_passed,
        "verified_seeds": verified_seeds,
        "failing_verify_seeds": failing_verify_seeds,
        "property_markers_found": marker_count,
        "min_property_tests": min_prop,
        "markers_passed": markers_passed,
        "files_with_markers": matched_marker_files,
        "reasons": reasons,
    }

    verdict = "PASS" if overall_passed else "FAIL"
    lines = [
        f"[{verdict}] overlord ratchet: seeds_passed={seeds_passed} property_markers={marker_count}/{min_prop}"
    ]
    for r in reasons:
        lines.append(f"  reason: {r}")
    emit_output(receipt, lines, ns.json)
    return 0 if overall_passed else 1


# ---------------------------------------------------------------------------
# Subcommand 4: doctor (strictly read-only readiness probe)
# ---------------------------------------------------------------------------


_INSTALL_HINTS: dict[str, dict[str, str]] = {
    "python3": {
        "darwin": "brew install python@3.12",
        "linux": "Install Python 3.10+ via your distro package manager (e.g. apt install python3)",
        "windows": "winget install Python.Python.3.12",
    },
    "git": {
        "darwin": "brew install git",
        "linux": "Install git via your distro package manager (e.g. apt install git)",
        "windows": "winget install Git.Git",
    },
    "uv": {
        "darwin": "brew install uv",
        "linux": "pip install --user uv",
        "windows": "winget install astral-sh.uv",
    },
    "pytest": {
        "darwin": "python3 -m pip install --user pytest",
        "linux": "python3 -m pip install --user pytest",
        "windows": "python -m pip install --user pytest",
    },
    "hypothesis": {
        "darwin": "uv run --with hypothesis python3 -m unittest (or pip install --user hypothesis)",
        "linux": "uv run --with hypothesis python3 -m unittest (or pip install --user hypothesis)",
        "windows": "uv run --with hypothesis python -m unittest (or pip install --user hypothesis)",
    },
    "node": {
        "darwin": "brew install node",
        "linux": "Install Node.js LTS via your distro package manager or fnm/nvm",
        "windows": "winget install OpenJS.NodeJS.LTS",
    },
    "npm": {
        "darwin": "brew install node",
        "linux": "Install npm alongside Node.js via your distro package manager",
        "windows": "winget install OpenJS.NodeJS.LTS",
    },
    "cargo": {
        "darwin": "brew install rust",
        "linux": "Install rustup/cargo via your distro package manager or https://rustup.rs",
        "windows": "winget install Rustlang.Rustup",
    },
    "tokei": {
        "darwin": "brew install tokei",
        "linux": "cargo install tokei",
        "windows": "cargo install tokei",
    },
    "hyperfine": {
        "darwin": "brew install hyperfine",
        "linux": "cargo install hyperfine",
        "windows": "winget install sharkdp.hyperfine",
    },
    "tlc_or_java": {
        "darwin": "brew install openjdk (and download tla2tools.jar for TLC)",
        "linux": "Install OpenJDK via your distro package manager (and tla2tools.jar for TLC)",
        "windows": "winget install EclipseAdoptium.Temurin.21.JDK",
    },
    "lean": {
        "darwin": "brew install elan-init",
        "linux": "Install elan from https://github.com/leanprover/elan/releases",
        "windows": "winget install LeanProver.elan",
    },
    "call-cli": {
        "darwin": "Install @botiverse/oar / call-cli v2 for heterogeneous cross-CLI orchestration",
        "linux": "Install @botiverse/oar / call-cli v2 for heterogeneous cross-CLI orchestration",
        "windows": "Install @botiverse/oar / call-cli v2 for heterogeneous cross-CLI orchestration",
    },
    "orca": {
        "darwin": "Install Orca multi-agent IDE CLI for multi-role worker orchestration",
        "linux": "Install Orca multi-agent IDE CLI for multi-role worker orchestration",
        "windows": "Install Orca multi-agent IDE CLI for multi-role worker orchestration",
    },
}


def _platform_bucket() -> str:
    if sys.platform == "darwin":
        return "darwin"
    if os.name == "nt" or sys.platform.startswith("win"):
        return "windows"
    return "linux"


def _tool_hint(tool_name: str, platform_key: str) -> str:
    table = _INSTALL_HINTS.get(tool_name, {})
    return table.get(platform_key) or table.get("linux") or f"Install {tool_name}"


def _has_python_module(module_name: str) -> bool:
    """Check whether a Python package/module is installed without importing it."""
    try:
        importlib.metadata.distribution(module_name)
        return True
    except importlib.metadata.PackageNotFoundError:
        pass
    return any(mod.name == module_name for mod in pkgutil.iter_modules())


def handle_doctor(raw_args: Sequence[str]) -> int:
    parser = _FailClosedParser(
        prog="overlord_check.py doctor",
        description="Read-only environment readiness check across L1/L2/L3 tools and 19 standalone CLIs.",
    )
    parser.add_argument(
        "--project",
        type=str,
        default=None,
        help="Optional project directory to probe for project-scoped skill installs.",
    )
    parser.add_argument("--json", action="store_true", help="Emit pure JSON output only.")
    ns = parser.parse_args(list(raw_args))

    project_path: Path | None = None
    if ns.project is not None:
        project_path = Path(ns.project)
        if not project_path.exists() or not project_path.is_dir():
            raise ValidationError(f"--project must be an existing directory: {project_path}")

    plat = _platform_bucket()

    def check_bin(name: str) -> dict[str, Any]:
        found = shutil.which(name)
        return {
            "name": name,
            "available": found is not None,
            "path": found,
            "install_hint": None if found is not None else _tool_hint(name, plat),
        }

    py_ok = sys.version_info >= (3, 10)
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    l1_tools = [
        {
            "name": "python3",
            "available": py_ok,
            "version": py_ver,
            "path": sys.executable,
            "install_hint": None if py_ok else _tool_hint("python3", plat),
        },
        check_bin("git"),
    ]

    pytest_bin = shutil.which("pytest")
    pytest_ok = (pytest_bin is not None) or _has_python_module("pytest")

    hyp_ok = _has_python_module("hypothesis")

    l2_tools = [
        check_bin("uv"),
        {
            "name": "pytest",
            "available": pytest_ok,
            "path": pytest_bin,
            "install_hint": None if pytest_ok else _tool_hint("pytest", plat),
        },
        {
            "name": "hypothesis",
            "available": hyp_ok,
            "path": None,
            "install_hint": None if hyp_ok else _tool_hint("hypothesis", plat),
        },
        check_bin("node"),
        check_bin("npm"),
        check_bin("cargo"),
        check_bin("tokei"),
        check_bin("hyperfine"),
    ]

    tlc_bin = shutil.which("tlc")
    java_bin = shutil.which("java")
    tlc_or_java_path = tlc_bin or java_bin
    tlc_or_java_ok = tlc_or_java_path is not None

    l3_tools = [
        {
            "name": "tlc_or_java",
            "available": tlc_or_java_ok,
            "path": tlc_or_java_path,
            "detected_binary": "tlc" if tlc_bin else ("java" if java_bin else None),
            "install_hint": None if tlc_or_java_ok else _tool_hint("tlc_or_java", plat),
        },
        check_bin("lean"),
        check_bin("call-cli"),
        check_bin("orca"),
    ]

    clis = cli_registry.probe_all_agents(project_dir=project_path)
    l1_ready = all(t["available"] for t in l1_tools)
    l2_ready = l1_ready and any(t["available"] for t in l2_tools)
    l3_ready = l1_ready and any(t["available"] for t in l3_tools)

    install_hints: dict[str, str] = {}
    for tier_list in (l1_tools, l2_tools, l3_tools):
        for t in tier_list:
            if not t["available"] and t.get("install_hint"):
                install_hints[t["name"]] = t["install_hint"]

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "version": cli_registry.VERSION,
        "platform": plat,
        "project": str(project_path) if project_path is not None else None,
        "l1_ready": l1_ready,
        "l2_ready": l2_ready,
        "l3_ready": l3_ready,
        "tools": {
            "L1": l1_tools,
            "L2": l2_tools,
            "L3": l3_tools,
        },
        "install_hints": install_hints,
        "clis": clis,
        "detected_cli_count": sum(1 for c in clis if c["detected"]),
    }

    verdict = "PASS" if l1_ready else "FAIL"
    lines = [
        f"[{verdict}] overlord doctor ({plat}): L1={'ok' if l1_ready else 'missing'} "
        f"detected_clis={payload['detected_cli_count']}/{len(clis)}"
    ]
    for tier_name, tier_list in (("L1", l1_tools), ("L2", l2_tools), ("L3", l3_tools)):
        statuses = ", ".join(f"{t['name']}={'ok' if t['available'] else 'missing'}" for t in tier_list)
        lines.append(f"  {tier_name}: {statuses}")
    detected_names = [c["id"] for c in clis if c["detected"]]
    lines.append(f"  CLIs detected: {', '.join(detected_names) if detected_names else 'none'}")
    if install_hints:
        lines.append("  Install hints (optional unless L1):")
        for k, hint in install_hints.items():
            lines.append(f"    {k}: {hint}")

    emit_output(payload, lines, ns.json)
    return 0 if l1_ready else 1


# ---------------------------------------------------------------------------
# Subcommand 5: init
# ---------------------------------------------------------------------------


VALID_TIERS: tuple[str, ...] = ("L1", "L2", "L3")
VALID_DOMAINS: tuple[str, ...] = (
    "software-and-ui",
    "game-and-simulation",
    "visual-and-infographics",
    "writing-and-social",
    "cad-and-3d-printing",
)

AGENT_DOC_START = "<!-- overlord-mode:start -->"
AGENT_DOC_END = "<!-- overlord-mode:end -->"


def _resolve_safe_relpath(root_path: Path, rel_str: str, flag_name: str) -> Path:
    """Resolve rel_str strictly inside root_path, failing closed on traversal or escaping symlinks."""
    if not rel_str or not rel_str.strip():
        raise ValidationError(f"{flag_name} cannot be empty")
    if "\x00" in rel_str:
        raise ValidationError(f"{flag_name} contains invalid NUL byte")

    win_p = PureWindowsPath(rel_str)
    posix_p = PurePosixPath(rel_str)
    if (
        win_p.drive
        or win_p.is_absolute()
        or posix_p.is_absolute()
        or rel_str.startswith(("/", "\\"))
    ):
        raise ValidationError(f"{flag_name} must be a relative path under --root: {rel_str!r}")

    normalized = rel_str.replace("\\", "/")
    raw_parts = [p for p in normalized.split("/") if p not in ("", ".")]
    if not raw_parts:
        raise ValidationError(f"{flag_name} must reference a file path inside --root: {rel_str!r}")
    if any(p == ".." for p in raw_parts):
        raise ValidationError(f"{flag_name} must not contain parent traversal ('..'): {rel_str!r}")

    try:
        root_resolved = root_path.resolve()
    except OSError as exc:
        raise ValidationError(f"Cannot resolve --root '{root_path}': {exc}") from exc

    cur = root_path
    for part in raw_parts:
        cur = cur / part
        if cur.is_symlink():
            try:
                cur_res = cur.resolve(strict=False)
            except OSError as exc:
                raise ValidationError(f"Cannot resolve symlink '{cur}': {exc}") from exc
            if not cur_res.is_relative_to(root_resolved):
                raise ValidationError(
                    f"Path '{cur}' escapes --root '{root_path}' via symlink ('{cur_res}')"
                )

    try:
        final_res = cur.resolve(strict=False)
    except OSError as exc:
        raise ValidationError(f"Cannot resolve target path '{cur}': {exc}") from exc
    if not final_res.is_relative_to(root_resolved) or final_res == root_resolved:
        raise ValidationError(
            f"Target path '{rel_str}' resolves outside --root '{root_path}' ('{final_res}')"
        )
    if cur.exists() and cur.is_dir():
        raise ValidationError(f"{flag_name} points to an existing directory: {cur}")
    return cur


def _detect_primary_language(root_path: Path) -> str:
    """Read-only primary language detection for init defaults."""
    if (root_path / "Cargo.toml").is_file():
        return "rust"
    if (root_path / "go.mod").is_file():
        return "go"
    if (root_path / "tsconfig.json").is_file():
        return "typescript"
    for py_marker in ("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt"):
        if (root_path / py_marker).is_file():
            return "python"
    pkg_json = root_path / "package.json"
    if pkg_json.is_file():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
            if isinstance(pkg, dict):
                deps = {}
                for section in ("dependencies", "devDependencies"):
                    sec = pkg.get(section)
                    if isinstance(sec, dict):
                        deps.update(sec)
                if "typescript" in deps:
                    return "typescript"
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            pass
        return "node"

    # Shallow fallback scan across root, src, scripts, tests
    ext_counts: dict[str, int] = {"python": 0, "typescript": 0, "node": 0, "rust": 0, "go": 0}
    scan_dirs = [root_path] + [
        root_path / sub for sub in ("src", "scripts", "tests", "lib") if (root_path / sub).is_dir()
    ]
    for sdir in scan_dirs:
        try:
            for child in sorted(sdir.iterdir()):
                if child.is_symlink() or not child.is_file():
                    continue
                ext = child.suffix.lower()
                if ext == ".py":
                    ext_counts["python"] += 1
                elif ext in (".ts", ".tsx"):
                    ext_counts["typescript"] += 1
                elif ext in (".js", ".jsx", ".mjs", ".cjs"):
                    ext_counts["node"] += 1
                elif ext == ".rs":
                    ext_counts["rust"] += 1
                elif ext == ".go":
                    ext_counts["go"] += 1
        except OSError:
            continue

    best_lang = "generic"
    best_count = 0
    for lang in ("python", "typescript", "node", "rust", "go"):
        if ext_counts[lang] > best_count:
            best_lang = lang
            best_count = ext_counts[lang]
    return best_lang


def _language_defaults(language: str) -> tuple[list[str], str]:
    if language == "python":
        return ["python", "-m", "unittest", "discover", "-s", "tests"], "tests/**/test_*.py"
    if language == "typescript":
        return ["npm", "test"], "tests/**/*.test.ts"
    if language == "node":
        return ["npm", "test"], "tests/**/*.test.js"
    if language == "rust":
        return ["cargo", "test"], "tests/**/*.rs"
    if language == "go":
        return ["go", "test", "./..."], "**/*_test.go"
    return [], "tests/**/*"


def _render_overlord_ratchet_workflow(tests_glob: str, test_cmd: Sequence[str]) -> str:
    test_step = ""
    if test_cmd:
        cmd_str = " ".join(shlex.quote(tok) for tok in test_cmd)
        test_step = (
            "      - name: Run project tests\n"
            f"        run: {cmd_str}\n"
        )
    return (
        "name: Overlord Ratchet Gate\n"
        "\n"
        "on:\n"
        "  pull_request:\n"
        "\n"
        "permissions:\n"
        "  contents: read\n"
        "\n"
        "jobs:\n"
        "  overlord-ratchet:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n"
        "        with:\n"
        '          python-version: "3.12"\n'
        f"{test_step}"
        "      - name: Verify fuzz replay manifest and property-test ratchet (if configured)\n"
        "        run: |\n"
        "          if [ -f overlord-artifacts/fuzz-manifest.json ] && [ -f scripts/overlord_check.py ]; then\n"
        f"            python scripts/overlord_check.py ratchet --manifest overlord-artifacts/fuzz-manifest.json --root . --tests-glob {shlex.quote(tests_glob)} --min-property-tests 1\n"
        "          fi\n"
    )


_AGENT_DOC_TEMPLATE = (
    AGENT_DOC_START
    + "\n## Overlord Mode Engineering Gates\n"
    + "- Read .overlord.json for this repo's default tier ({tier}), language commands, and {domain} taste card.\n"
    + "- Follow overlord-mode SKILL.md progressive disclosure: load one host adapter and one domain taste card on demand.\n"
    + "- Run overlord_check.py (fuzz, ratchet, snapshot, subtract, doctor) to verify stateful and high-risk changes.\n"
    + AGENT_DOC_END
)


def _render_agent_doc_block(tier: str, domain: str) -> str:
    return _AGENT_DOC_TEMPLATE.replace("{tier}", tier).replace("{domain}", domain)


def _find_agent_doc_span(text: str, path: Path) -> tuple[int, int] | None:
    """Locate a single valid <!-- overlord-mode:start --> ... <!-- overlord-mode:end --> span."""
    starts: list[int] = []
    pos = 0
    while True:
        idx = text.find(AGENT_DOC_START, pos)
        if idx == -1:
            break
        starts.append(idx)
        pos = idx + len(AGENT_DOC_START)

    ends: list[int] = []
    pos = 0
    while True:
        idx = text.find(AGENT_DOC_END, pos)
        if idx == -1:
            break
        ends.append(idx)
        pos = idx + len(AGENT_DOC_END)

    if len(starts) == 0 and len(ends) == 0:
        return None
    if len(starts) != 1 or len(ends) != 1:
        raise ValidationError(
            f"Malformed overlord-mode anchor markers in '{path}': "
            f"found {len(starts)} start marker(s) and {len(ends)} end marker(s)"
        )
    if ends[0] < starts[0]:
        raise ValidationError(
            f"Malformed overlord-mode anchor markers in '{path}': end marker appears before start marker"
        )
    return starts[0], ends[0] + len(AGENT_DOC_END)


def _apply_remove_agent_doc_span(text: str, start_idx: int, end_idx: int) -> str:
    before = text[:start_idx]
    after = text[end_idx:]
    before_trimmed = before.rstrip("\r\n")
    after_trimmed = after.lstrip("\r\n")
    if not before_trimmed and not after_trimmed:
        return ""
    if not before_trimmed:
        return after_trimmed.rstrip("\r\n") + "\n"
    if not after_trimmed:
        return before_trimmed + "\n"
    return before_trimmed + "\n\n" + after_trimmed.rstrip("\r\n") + "\n"


def handle_init(raw_args: Sequence[str]) -> int:
    parser = _FailClosedParser(
        prog="overlord_check.py init",
        description="Initialize .overlord.json, .gitignore, optional CI workflow, and agent doc block.",
    )
    parser.add_argument("--root", required=True, type=str, help="Target repository root directory.")
    parser.add_argument("--tier", type=str, default="L2", help="Default intensity tier: L1, L2, or L3.")
    parser.add_argument(
        "--domain",
        type=str,
        default=None,
        help="Optional domain taste card ID (default: software-and-ui).",
    )
    parser.add_argument(
        "--with-ci",
        action="store_true",
        help="Generate .github/workflows/overlord-ratchet.yml.",
    )
    parser.add_argument(
        "--inject-agent-doc",
        type=str,
        default=None,
        help="Relative path under --root to inject/update anchored overlord-mode instructions.",
    )
    parser.add_argument(
        "--remove-agent-doc",
        type=str,
        default=None,
        help="Relative path under --root to cleanly strip anchored overlord-mode instructions.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview planned actions with zero writes.")
    parser.add_argument("--force", action="store_true", help="Overwrite differing .overlord.json or CI workflow.")
    parser.add_argument("--json", action="store_true", help="Emit pure JSON output only.")

    ns = parser.parse_args(list(raw_args))

    root_path = Path(ns.root)
    if not root_path.exists() or not root_path.is_dir():
        raise ValidationError(f"--root must be an existing directory: {root_path}")
    if ns.tier not in VALID_TIERS:
        raise ValidationError(f"--tier must be one of {VALID_TIERS}, got {ns.tier!r}")
    if ns.domain is not None and ns.domain not in VALID_DOMAINS:
        raise ValidationError(f"--domain must be one of {VALID_DOMAINS}, got {ns.domain!r}")
    if ns.inject_agent_doc is not None and ns.remove_agent_doc is not None:
        raise ValidationError("--inject-agent-doc and --remove-agent-doc are mutually exclusive")

    language = _detect_primary_language(root_path)
    domain_name = ns.domain or "software-and-ui"
    taste_card = f"references/taste-primitives/{domain_name}.md"
    test_cmd, tests_glob = _language_defaults(language)

    config_payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "default_tier": ns.tier,
        "language": language,
        "domain": domain_name,
        "taste_card": taste_card,
        "test_cmd": test_cmd,
        "tests_glob": tests_glob,
        "fuzz": {
            "seeds": 100,
            "jobs": 4,
            "timeout_sec": 10.0,
            "manifest": "overlord-artifacts/fuzz-manifest.json",
        },
        "subtract": {
            "max_regression_pct": 5.0,
            "min_reduction_pct": 0.0,
            "runs": 5,
        },
    }
    config_text = json.dumps(config_payload, indent=2, ensure_ascii=False) + "\n"

    # Plan all writes and fail closed BEFORE mutating any file
    planned_ops: list[dict[str, Any]] = []
    remove_only = (ns.remove_agent_doc is not None) and (not ns.with_ci)

    if not remove_only:
        # 1. .overlord.json
        cfg_path = _resolve_safe_relpath(root_path, ".overlord.json", ".overlord.json")
        if not cfg_path.exists():
            planned_ops.append({"relpath": ".overlord.json", "path": cfg_path, "action": "create", "content": config_text})
        else:
            try:
                existing_cfg_raw = cfg_path.read_text(encoding="utf-8")
                existing_cfg_obj = json.loads(existing_cfg_raw, parse_constant=_reject_json_constant)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValidationError):
                existing_cfg_obj = None
            if existing_cfg_obj == config_payload:
                planned_ops.append({"relpath": ".overlord.json", "path": cfg_path, "action": "unchanged", "content": None})
            elif ns.force:
                planned_ops.append({"relpath": ".overlord.json", "path": cfg_path, "action": "update", "content": config_text})
            else:
                raise ValidationError(
                    f"Existing '{cfg_path}' differs from generated config. Pass --force to overwrite."
                )

        # 2. .gitignore
        gi_path = _resolve_safe_relpath(root_path, ".gitignore", ".gitignore")
        ignore_entry = "overlord-artifacts/"
        if not gi_path.exists():
            planned_ops.append(
                {"relpath": ".gitignore", "path": gi_path, "action": "create", "content": f"{ignore_entry}\n"}
            )
        else:
            try:
                gi_existing = gi_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise ValidationError(f"Unable to read '{gi_path}': {exc}") from exc
            gi_lines = [ln.strip() for ln in gi_existing.splitlines()]
            if ignore_entry in gi_lines:
                planned_ops.append({"relpath": ".gitignore", "path": gi_path, "action": "unchanged", "content": None})
            else:
                if gi_existing == "":
                    gi_new = f"{ignore_entry}\n"
                elif gi_existing.endswith("\n"):
                    gi_new = f"{gi_existing}{ignore_entry}\n"
                else:
                    gi_new = f"{gi_existing}\n{ignore_entry}\n"
                planned_ops.append({"relpath": ".gitignore", "path": gi_path, "action": "update", "content": gi_new})

        # 3. Optional --with-ci
        if ns.with_ci:
            ci_rel = ".github/workflows/overlord-ratchet.yml"
            ci_path = _resolve_safe_relpath(root_path, ci_rel, "--with-ci")
            ci_content = _render_overlord_ratchet_workflow(tests_glob, test_cmd)
            if not ci_path.exists():
                planned_ops.append({"relpath": ci_rel, "path": ci_path, "action": "create", "content": ci_content})
            else:
                try:
                    ci_existing = ci_path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError) as exc:
                    raise ValidationError(f"Unable to read '{ci_path}': {exc}") from exc
                if ci_existing == ci_content:
                    planned_ops.append({"relpath": ci_rel, "path": ci_path, "action": "unchanged", "content": None})
                elif ns.force:
                    planned_ops.append({"relpath": ci_rel, "path": ci_path, "action": "update", "content": ci_content})
                else:
                    raise ValidationError(
                        f"Existing '{ci_path}' differs from generated workflow. Pass --force to overwrite."
                    )

    # 4. Optional --inject-agent-doc / --remove-agent-doc
    if ns.inject_agent_doc is not None:
        doc_path = _resolve_safe_relpath(root_path, ns.inject_agent_doc, "--inject-agent-doc")
        block = _render_agent_doc_block(ns.tier, domain_name)
        if not doc_path.exists():
            planned_ops.append(
                {
                    "relpath": ns.inject_agent_doc,
                    "path": doc_path,
                    "action": "create",
                    "content": block + "\n",
                }
            )
        else:
            try:
                doc_existing = doc_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise ValidationError(f"Unable to read '{doc_path}': {exc}") from exc
            span = _find_agent_doc_span(doc_existing, doc_path)
            if span is None:
                if doc_existing.strip() == "":
                    doc_new = block + "\n"
                else:
                    doc_new = doc_existing.rstrip("\r\n") + "\n\n" + block + "\n"
                planned_ops.append(
                    {"relpath": ns.inject_agent_doc, "path": doc_path, "action": "update", "content": doc_new}
                )
            else:
                s_idx, e_idx = span
                doc_new = doc_existing[:s_idx] + block + doc_existing[e_idx:]
                if doc_new == doc_existing:
                    planned_ops.append(
                        {"relpath": ns.inject_agent_doc, "path": doc_path, "action": "unchanged", "content": None}
                    )
                else:
                    planned_ops.append(
                        {"relpath": ns.inject_agent_doc, "path": doc_path, "action": "update", "content": doc_new}
                    )

    if ns.remove_agent_doc is not None:
        doc_path = _resolve_safe_relpath(root_path, ns.remove_agent_doc, "--remove-agent-doc")
        if not doc_path.exists():
            planned_ops.append(
                {"relpath": ns.remove_agent_doc, "path": doc_path, "action": "unchanged", "content": None}
            )
        else:
            try:
                doc_existing = doc_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise ValidationError(f"Unable to read '{doc_path}': {exc}") from exc
            span = _find_agent_doc_span(doc_existing, doc_path)
            if span is None:
                planned_ops.append(
                    {"relpath": ns.remove_agent_doc, "path": doc_path, "action": "unchanged", "content": None}
                )
            else:
                doc_new = _apply_remove_agent_doc_span(doc_existing, span[0], span[1])
                planned_ops.append(
                    {"relpath": ns.remove_agent_doc, "path": doc_path, "action": "remove", "content": doc_new}
                )

    # Apply atomic writes unless --dry-run
    if not ns.dry_run:
        for op in planned_ops:
            if op["action"] in ("create", "update", "remove") and op["content"] is not None:
                atomic_write_text(op["path"], op["content"])

    actions_summary = [
        {"path": str(op["path"]), "relpath": op["relpath"], "action": op["action"]}
        for op in planned_ops
    ]
    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "root": str(root_path),
        "dry_run": bool(ns.dry_run),
        "language": language,
        "default_tier": ns.tier,
        "domain": domain_name,
        "taste_card": taste_card,
        "actions": actions_summary,
    }
    tag = "DRY-RUN" if ns.dry_run else "PASS"
    lines = [
        f"[{tag}] overlord init: language={language} tier={ns.tier} domain={domain_name}"
    ]
    for act in actions_summary:
        lines.append(f"  {act['action']:9s} {act['relpath']}")

    emit_output(payload, lines, ns.json)
    return 0


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def build_top_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="overlord_check.py",
        description=(
            "Deterministic verification CLI for overlord-mode "
            "(fuzz, snapshot, subtract, ratchet, doctor, init)."
        ),
    )
    parser.add_argument(
        "subcommand",
        choices=("fuzz", "snapshot", "subtract", "ratchet", "doctor", "init"),
        help="Verification gate subcommand to execute.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        top = build_top_parser()
        top.print_help()
        return 0 if args else 2

    sub = args[0]
    rest = args[1:]
    try:
        if sub == "fuzz":
            return handle_fuzz(rest)
        if sub == "snapshot":
            return handle_snapshot(rest)
        if sub == "subtract":
            return handle_subtract(rest)
        if sub == "ratchet":
            return handle_ratchet(rest)
        if sub == "doctor":
            return handle_doctor(rest)
        if sub == "init":
            return handle_init(rest)
        raise ValidationError(
            f"Unknown subcommand '{sub}'. Expected one of: fuzz, snapshot, subtract, ratchet, doctor, init"
        )
    except ValidationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
