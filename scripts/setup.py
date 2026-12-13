#!/usr/bin/env python3
"""Cross-platform installer and uninstaller for overlord-mode (Python 3.10+ stdlib only).

Supports 19 canonical standalone CLIs (including dsh, claude-code, codex, cursor,
antigravity, gemini-cli, opencode, pi, omp, kiro, hermes, github-copilot, windsurf,
cline, roo, goose, kimi-code, qwen-code, universal) plus custom --target-dir paths.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import shlex
import shutil
import sys
import tempfile
from typing import Any, Mapping, Sequence, TextIO

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import cli_registry  # noqa: E402

SCHEMA_VERSION = 1
MANAGER_ID = "overlord-mode-setup"
INSTALL_METADATA_NAME = ".overlord-mode-install.json"
POSIX_BIN_MARKER = "# managed-by: overlord-mode-setup"
WIN_BIN_MARKER = "REM managed-by: overlord-mode-setup"

COPY_EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".agents",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "overlord-artifacts",
    }
)
COPY_EXCLUDED_FILES: frozenset[str] = frozenset({".DS_Store", ".git"})
COPY_EXCLUDED_SUFFIXES: frozenset[str] = frozenset({".pyc", ".pyo"})


class SetupError(Exception):
    """Fail-closed setup error mapping to exit code 2."""


class _FailClosedParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise SetupError(message)


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _source_repo_root() -> Path:
    root = Path(__file__).resolve().parent.parent
    if not (root / "SKILL.md").is_file():
        raise SetupError(f"Cannot locate SKILL.md inside source repository: {root}")
    return root


def _atomic_write_text(path: Path, content: str, *, mode: int | None = None) -> None:
    if path.exists() and path.is_dir() and not path.is_symlink():
        raise SetupError(f"Refusing to overwrite directory with file: {path}")
    parent = path.parent
    parent.mkdir(parents=True, exist_ok=True)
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
            tmp_file.write(content)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        if mode is not None and os.name != "nt":
            os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
        tmp_path = None
    except OSError as exc:
        raise SetupError(f"Failed atomic write to '{path}': {exc}") from exc
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def inspect_install_target(dest: Path, source_repo: Path) -> str:
    """Return 'absent', 'managed_symlink', 'managed_copy', or 'unmanaged'."""
    if not dest.exists() and not dest.is_symlink():
        return "absent"

    if dest.is_symlink():
        try:
            target_res = dest.resolve(strict=True)
            src_res = source_repo.resolve(strict=True)
        except OSError:
            return "unmanaged"
        if Path(os.path.normcase(str(target_res))) == Path(os.path.normcase(str(src_res))):
            return "managed_symlink"
        return "unmanaged"

    if not dest.is_dir():
        return "unmanaged"

    marker = dest / INSTALL_METADATA_NAME
    if marker.is_symlink() or not marker.is_file():
        return "unmanaged"
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "unmanaged"
    if not isinstance(data, dict):
        return "unmanaged"
    if (
        _is_strict_int(data.get("schema_version"))
        and data.get("schema_version") == SCHEMA_VERSION
        and data.get("managed_by") == MANAGER_ID
        and data.get("skill") == cli_registry.SKILL_NAME
    ):
        return "managed_copy"
    return "unmanaged"


def _remove_path_tree(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _backup_existing(dest: Path) -> Path | None:
    if not dest.exists() and not dest.is_symlink():
        return None
    backup = dest.parent / f".{dest.name}.backup-{secrets.token_hex(6)}"
    os.replace(dest, backup)
    return backup


def _restore_backup(backup: Path | None, dest: Path) -> None:
    if backup is None:
        return
    try:
        if dest.exists() or dest.is_symlink():
            _remove_path_tree(dest)
        os.replace(backup, dest)
    except OSError:
        pass


def _copy_repo_into_dir(source_repo: Path, staging_dir: Path, avoid_dirs: set[Path]) -> None:
    src_resolved = source_repo.resolve()
    for dirpath, dirnames, filenames in os.walk(src_resolved, topdown=True, followlinks=False):
        base = Path(dirpath)
        rel_dir = base.relative_to(src_resolved)
        kept: list[str] = []
        for d in sorted(dirnames):
            if d in COPY_EXCLUDED_DIRS:
                continue
            cand = base / d
            if cand.is_symlink():
                continue
            try:
                cand_res = cand.resolve()
            except OSError:
                continue
            if cand_res in avoid_dirs:
                continue
            kept.append(d)
        dirnames[:] = kept

        target_sub = staging_dir / rel_dir
        target_sub.mkdir(parents=True, exist_ok=True)
        for fname in sorted(filenames):
            if fname in COPY_EXCLUDED_FILES:
                continue
            fpath = base / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            if fpath.suffix.lower() in COPY_EXCLUDED_SUFFIXES:
                continue
            shutil.copy2(fpath, target_sub / fname)


def _install_managed_copy(dest: Path, source_repo: Path) -> None:
    parent = dest.parent
    parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".overlord-mode-stage-", dir=parent))
    backup: Path | None = None
    try:
        avoid: set[Path] = {staging.resolve()}
        if dest.exists() and not dest.is_symlink():
            try:
                avoid.add(dest.resolve())
            except OSError:
                pass
        _copy_repo_into_dir(source_repo, staging, avoid)
        metadata = {
            "schema_version": SCHEMA_VERSION,
            "managed_by": MANAGER_ID,
            "skill": cli_registry.SKILL_NAME,
            "mode": "copy",
            "source_repo": str(source_repo.resolve()),
            "version": cli_registry.VERSION,
        }
        _atomic_write_text(
            staging / INSTALL_METADATA_NAME,
            json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
        )
        backup = _backup_existing(dest)
        os.replace(staging, dest)
        staging_moved = True
    except Exception as exc:
        staging_moved = False
        _restore_backup(backup, dest)
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        raise SetupError(f"Failed managed copy install to '{dest}': {exc}") from exc
    if staging_moved and backup is not None:
        _remove_path_tree(backup)


def _install_symlink(dest: Path, source_repo: Path) -> None:
    parent = dest.parent
    parent.mkdir(parents=True, exist_ok=True)
    tmp_link = parent / f".{dest.name}.link-{secrets.token_hex(6)}"
    backup: Path | None = None
    try:
        os.symlink(str(source_repo.resolve()), str(tmp_link), target_is_directory=True)
    except (OSError, NotImplementedError):
        if tmp_link.is_symlink():
            try:
                tmp_link.unlink()
            except OSError:
                pass
        raise
    try:
        backup = _backup_existing(dest)
        os.replace(tmp_link, dest)
    except Exception as exc:
        _restore_backup(backup, dest)
        if tmp_link.is_symlink():
            try:
                tmp_link.unlink()
            except OSError:
                pass
        raise SetupError(f"Failed to activate symlink at '{dest}': {exc}") from exc
    if backup is not None:
        _remove_path_tree(backup)


def build_bin_wrapper_spec(
    bin_dir: Path,
    source_repo: Path,
    *,
    platform_name: str | None = None,
) -> tuple[Path, str, int | None]:
    """Return (wrapper_path, wrapper_content, posix_mode_or_none)."""
    plat = os.name if platform_name is None else platform_name
    check_script = (source_repo / "scripts" / "overlord_check.py").resolve()
    if plat == "nt":
        wrapper_path = bin_dir / "overlord-check.cmd"
        escaped_path = str(check_script).replace("%", "%%")
        content = (
            "@echo off\r\n"
            f"{WIN_BIN_MARKER}\r\n"
            f'python "{escaped_path}" %*\r\n'
        )
        return wrapper_path, content, None

    wrapper_path = bin_dir / "overlord-check"
    content = (
        "#!/bin/sh\n"
        f"{POSIX_BIN_MARKER}\n"
        f'exec python3 {shlex.quote(str(check_script))} "$@"\n'
    )
    return wrapper_path, content, 0o755


def inspect_bin_wrapper(wrapper_path: Path) -> str:
    """Return 'absent', 'managed', or 'unmanaged' for a bin wrapper path."""
    if not wrapper_path.exists() and not wrapper_path.is_symlink():
        return "absent"
    if wrapper_path.is_symlink() or not wrapper_path.is_file():
        return "unmanaged"
    try:
        lines = wrapper_path.read_text(encoding="utf-8", errors="replace").splitlines()[:10]
    except OSError:
        return "unmanaged"
    if any(ln.strip() in (POSIX_BIN_MARKER, WIN_BIN_MARKER) for ln in lines):
        return "managed"
    return "unmanaged"


def _parse_agents_csv(raw: str) -> list[str]:
    if not raw or not raw.strip():
        raise SetupError("--agents cannot be empty")
    selected: list[str] = []
    seen: set[str] = set()
    for part in raw.split(","):
        aid = part.strip()
        if not aid:
            raise SetupError(f"Empty agent entry in --agents: {raw!r}")
        if aid not in cli_registry.AGENT_MAP:
            valid = ", ".join(cli_registry.CANONICAL_AGENT_IDS)
            raise SetupError(f"Unknown agent ID '{aid}'. Valid IDs: {valid}")
        if aid not in seen:
            seen.add(aid)
            selected.append(aid)
    return selected


def _resolve_targets(
    agent_ids: Sequence[str],
    target_dirs: Sequence[str],
    *,
    scope: str,
    project_dir: Path | None,
    env: Mapping[str, str],
    home_dir: Path,
) -> list[dict[str, Any]]:
    """Resolve and deduplicate install/uninstall targets by normalized destination path."""
    by_key: dict[str, dict[str, Any]] = {}
    ordered_keys: list[str] = []

    def add_target(parent_dir: Path, label: str) -> None:
        dest_dir = parent_dir / cli_registry.SKILL_NAME
        key = os.path.normcase(os.path.abspath(str(dest_dir)))
        if key not in by_key:
            by_key[key] = {
                "skills_parent_dir": parent_dir,
                "dest_dir": dest_dir,
                "agents": [],
            }
            ordered_keys.append(key)
        if label not in by_key[key]["agents"]:
            by_key[key]["agents"].append(label)

    for aid in agent_ids:
        parent = cli_registry.get_skills_dir(
            aid,
            scope=scope,
            project_dir=project_dir,
            env=env,
            home=home_dir,
        )
        add_target(parent, aid)

    for raw_dir in target_dirs:
        if not raw_dir or not raw_dir.strip():
            raise SetupError("--target-dir cannot be empty")
        parent = cli_registry._expand_tilde(raw_dir, home_dir)
        add_target(parent, "custom")

    return [by_key[k] for k in ordered_keys]


def _run_interactive_wizard(
    *,
    env: Mapping[str, str],
    home_dir: Path,
    stdin: TextIO,
    stdout: TextIO,
) -> tuple[str, Path | None, list[str], str, str | None, bool]:
    """Prompt a TTY user for scope, agents, mode, and optional bin install."""
    probed = cli_registry.probe_all_agents(project_dir=Path.cwd(), env=env, home=home_dir)
    detected = [a for a in probed if a["detected"]]

    stdout.write("overlord-mode interactive setup\n")
    stdout.write("Detected standalone CLIs:\n")
    if detected:
        for idx, item in enumerate(detected, start=1):
            stdout.write(f"  {idx}. {item['id']} ({item['name']}) -> {item['global_skills_dir']}\n")
    else:
        stdout.write("  (none detected on PATH or in standard config directories)\n")

    stdout.write("\nScope [global/project] (default: global): ")
    stdout.flush()
    scope_in = stdin.readline().strip().lower()
    if scope_in == "":
        scope = "global"
    elif scope_in in ("global", "project"):
        scope = scope_in
    else:
        raise SetupError(f"Invalid scope selection: {scope_in!r}")

    project_dir: Path | None = None
    if scope == "project":
        stdout.write(f"Project directory (default: {Path.cwd()}): ")
        stdout.flush()
        proj_in = stdin.readline().strip()
        project_dir = Path(proj_in) if proj_in else Path.cwd()
        if not project_dir.exists() or not project_dir.is_dir():
            raise SetupError(f"Project directory does not exist: {project_dir}")

    default_ids = [a["id"] for a in detected] if detected else ["universal"]
    stdout.write(
        f"Agents (Enter for {', '.join(default_ids)}, or CSV of IDs / numbers): "
    )
    stdout.flush()
    agents_in = stdin.readline().strip()
    if not agents_in:
        selected_agents = default_ids
    else:
        tokens = [t.strip() for t in agents_in.split(",") if t.strip()]
        selected_agents = []
        for tok in tokens:
            if tok.isdigit() and detected:
                idx = int(tok)
                if 1 <= idx <= len(detected):
                    aid = detected[idx - 1]["id"]
                    if aid not in selected_agents:
                        selected_agents.append(aid)
                    continue
                raise SetupError(f"Agent number out of range: {tok}")
            if tok not in cli_registry.AGENT_MAP:
                raise SetupError(f"Unknown agent ID: {tok!r}")
            if tok not in selected_agents:
                selected_agents.append(tok)

    stdout.write("Install mode [auto/symlink/copy] (default: auto): ")
    stdout.flush()
    mode_in = stdin.readline().strip().lower()
    if mode_in == "":
        mode = "auto"
    elif mode_in in ("auto", "symlink", "copy"):
        mode = mode_in
    else:
        raise SetupError(f"Invalid mode selection: {mode_in!r}")

    stdout.write("Install overlord-check bin wrapper into ~/.local/bin? [y/N]: ")
    stdout.flush()
    bin_in = stdin.readline().strip().lower()
    install_bin: str | None = "__DEFAULT__" if bin_in in ("y", "yes") else None

    return scope, project_dir, selected_agents, mode, install_bin, True


def _emit(payload: dict[str, Any], lines: Sequence[str], json_only: bool) -> None:
    if json_only:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    for ln in lines:
        print(ln)


def build_parser() -> _FailClosedParser:
    parser = _FailClosedParser(
        prog="setup.py",
        description="Install or uninstall overlord-mode across 19+ standalone agent CLIs.",
    )
    parser.add_argument(
        "--list-agents",
        action="store_true",
        help="List all 19 canonical standalone CLIs with read-only detection status.",
    )
    parser.add_argument(
        "--agents",
        type=str,
        default=None,
        help="Comma-separated canonical agent IDs (e.g. dsh,claude-code,codex).",
    )
    parser.add_argument(
        "--all-detected",
        action="store_true",
        help="Select all standalone CLIs detected on PATH or via existing config dirs.",
    )
    parser.add_argument(
        "--scope",
        choices=("global", "project"),
        default=None,
        help="Installation scope (default: global, or project when --project is provided).",
    )
    parser.add_argument(
        "--project",
        type=str,
        default=None,
        help="Target project directory for --scope project (defaults to current working directory).",
    )
    parser.add_argument(
        "--target-dir",
        action="append",
        default=None,
        help="Custom skills parent directory; installs into <dir>/overlord-mode (repeatable).",
    )
    parser.add_argument(
        "--mode",
        choices=("auto", "symlink", "copy"),
        default="auto",
        help="Install mode: auto (symlink with copy fallback), symlink, or copy.",
    )
    parser.add_argument(
        "--install-bin",
        nargs="?",
        const="__DEFAULT__",
        default=None,
        help="Install (or with --uninstall, remove) overlord-check wrapper into ~/.local/bin or [dir].",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview planned actions with strictly zero filesystem writes.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm actions non-interactively.",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove managed overlord-mode installations (and bin wrapper if --install-bin is set).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Allow replacing/removing unmanaged existing overlord-mode target or wrapper (respecting protected paths).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit pure JSON output only.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
    platform_name: str | None = None,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
) -> int:
    eff_env = os.environ if env is None else env
    home_dir = cli_registry.resolve_home(eff_env, home)
    eff_stdin = sys.stdin if stdin is None else stdin
    eff_stdout = sys.stdout if stdout is None else stdout

    try:
        parser = build_parser()
        ns = parser.parse_args(list(sys.argv[1:] if argv is None else argv))
        source_repo = _source_repo_root()

        if ns.scope == "global" and ns.project is not None:
            raise SetupError("--scope global cannot be combined with --project")

        if ns.scope is not None:
            scope = ns.scope
        elif ns.project is not None:
            scope = "project"
        else:
            scope = "global"

        project_dir: Path | None = None
        if ns.project is not None:
            project_dir = Path(ns.project)
            if not project_dir.exists() or not project_dir.is_dir():
                raise SetupError(f"--project must be an existing directory: {project_dir}")
        elif scope == "project":
            project_dir = Path.cwd()
            if not project_dir.exists() or not project_dir.is_dir():
                raise SetupError(f"Current working directory is not accessible: {project_dir}")

        if ns.list_agents:
            agents = cli_registry.probe_all_agents(
                project_dir=project_dir,
                env=eff_env,
                home=home_dir,
            )
            payload: dict[str, Any] = {
                "schema_version": SCHEMA_VERSION,
                "version": cli_registry.VERSION,
                "count": len(agents),
                "detected_count": sum(1 for a in agents if a["detected"]),
                "agents": agents,
            }
            lines = [
                f"Supported standalone CLIs ({len(agents)}, detected={payload['detected_count']}):"
            ]
            for a in agents:
                det = "detected" if a["detected"] else "not-detected"
                inst = "installed" if a["global_installed"] else "not-installed"
                lines.append(
                    f"  - {a['id']:15s} [{det:12s}] [{inst:13s}] {a['global_skills_dir']}"
                )
            _emit(payload, lines, ns.json)
            return 0

        has_action_flag = any(
            [
                ns.agents is not None,
                ns.all_detected,
                bool(ns.target_dir),
                ns.uninstall,
                ns.install_bin is not None,
            ]
        )

        mode = ns.mode
        install_bin = ns.install_bin
        selected_agents: list[str] = []
        target_dirs: list[str] = list(ns.target_dir or [])
        need_interactive_confirm = False

        if not has_action_flag:
            is_tty = False
            try:
                is_tty = bool(eff_stdin.isatty())
            except Exception:
                is_tty = False
            if not is_tty:
                if not ns.yes:
                    raise SetupError(
                        "Interactive setup requires a TTY. Pass explicit flags such as "
                        "'--all-detected --yes', '--agents dsh,codex --yes', "
                        "'--target-dir <dir>', or '--list-agents'."
                    )
                probed = cli_registry.probe_all_agents(
                    project_dir=project_dir, env=eff_env, home=home_dir
                )
                selected_agents = [a["id"] for a in probed if a["detected"]]
            else:
                (
                    scope,
                    project_dir,
                    selected_agents,
                    mode,
                    install_bin,
                    need_interactive_confirm,
                ) = _run_interactive_wizard(
                    env=eff_env,
                    home_dir=home_dir,
                    stdin=eff_stdin,
                    stdout=eff_stdout,
                )
        else:
            if ns.all_detected:
                probed = cli_registry.probe_all_agents(
                    project_dir=project_dir, env=eff_env, home=home_dir
                )
                for a in probed:
                    if a["detected"]:
                        selected_agents.append(a["id"])
            if ns.agents is not None:
                for aid in _parse_agents_csv(ns.agents):
                    if aid not in selected_agents:
                        selected_agents.append(aid)
            if ns.uninstall and not selected_agents and not target_dirs and install_bin is None:
                raise SetupError(
                    "--uninstall requires at least one of --agents, --all-detected, --target-dir, or --install-bin"
                )

        targets = _resolve_targets(
            selected_agents,
            target_dirs,
            scope=scope,
            project_dir=project_dir,
            env=eff_env,
            home_dir=home_dir,
        )

        # Pre-flight protected-path & ownership checks BEFORE any filesystem writes
        planned_targets: list[dict[str, Any]] = []
        for entry in targets:
            parent_dir: Path = entry["skills_parent_dir"]
            dest_dir: Path = entry["dest_dir"]
            cli_registry.validate_safe_install_dir(
                parent_dir,
                dest_dir,
                source_repo,
                home_dir=home_dir,
                env=eff_env,
            )
            state = inspect_install_target(dest_dir, source_repo)
            if state == "unmanaged" and not ns.force:
                raise SetupError(
                    f"Refusing to modify unmanaged target '{dest_dir}'. "
                    "Pass --force to replace or remove only this target."
                )
            planned_targets.append(
                {
                    "skills_parent_dir": parent_dir,
                    "dest_dir": dest_dir,
                    "agents": entry["agents"],
                    "existing_state": state,
                }
            )

        bin_plan: dict[str, Any] | None = None
        if install_bin is not None:
            if install_bin == "__DEFAULT__":
                bin_dir = home_dir / ".local" / "bin"
            else:
                if not install_bin.strip():
                    raise SetupError("--install-bin directory cannot be blank")
                bin_dir = cli_registry._expand_tilde(install_bin, home_dir)
            wrapper_path, wrapper_content, wrapper_mode = build_bin_wrapper_spec(
                bin_dir, source_repo, platform_name=platform_name
            )
            cli_registry.validate_safe_install_dir(
                bin_dir,
                wrapper_path,
                source_repo,
                home_dir=home_dir,
                env=eff_env,
            )
            bin_state = inspect_bin_wrapper(wrapper_path)
            if bin_state == "unmanaged" and not ns.force:
                raise SetupError(
                    f"Refusing to modify unmanaged binary '{wrapper_path}'. "
                    "Pass --force to overwrite or remove it."
                )
            bin_plan = {
                "bin_dir": bin_dir,
                "wrapper_path": wrapper_path,
                "wrapper_content": wrapper_content,
                "wrapper_mode": wrapper_mode,
                "existing_state": bin_state,
            }

        # Interactive confirmation prompt with full dry-run summary
        if need_interactive_confirm and not ns.dry_run and not ns.yes:
            eff_stdout.write("\nPlanned setup actions:\n")
            for t in planned_targets:
                eff_stdout.write(
                    f"  - install ({mode}) -> {t['dest_dir']} [agents: {', '.join(t['agents'])}]\n"
                )
            if bin_plan is not None:
                eff_stdout.write(f"  - install bin wrapper -> {bin_plan['wrapper_path']}\n")
            eff_stdout.write("Proceed? [y/N]: ")
            eff_stdout.flush()
            ans = eff_stdin.readline().strip().lower()
            if ans not in ("y", "yes"):
                cancelled_payload: dict[str, Any] = {
                    "schema_version": SCHEMA_VERSION,
                    "operation": "install",
                    "dry_run": True,
                    "cancelled": True,
                    "actions": [],
                    "bin_action": None,
                }
                _emit(cancelled_payload, ["Setup cancelled; no files were modified."], ns.json)
                return 0

        # Execute or dry-run
        action_records: list[dict[str, Any]] = []
        for t in planned_targets:
            dest_dir = t["dest_dir"]
            state = t["existing_state"]
            rec: dict[str, Any] = {
                "dest": str(dest_dir),
                "skills_parent_dir": str(t["skills_parent_dir"]),
                "agents": list(t["agents"]),
                "existing_state": state,
                "requested_mode": None if ns.uninstall else mode,
                "actual_mode": None,
                "fallback_reason": None,
                "action": "noop",
            }

            if ns.uninstall:
                if state == "absent":
                    rec["action"] = "absent"
                elif ns.dry_run:
                    rec["action"] = "would_remove"
                else:
                    _remove_path_tree(dest_dir)
                    rec["action"] = "removed"
            else:
                if state == "managed_symlink" and mode in ("auto", "symlink"):
                    rec["action"] = "unchanged"
                    rec["actual_mode"] = "symlink"
                elif ns.dry_run:
                    rec["action"] = "would_install" if state == "absent" else "would_update"
                    rec["actual_mode"] = "copy" if mode == "copy" else "symlink"
                else:
                    if mode == "copy":
                        _install_managed_copy(dest_dir, source_repo)
                        rec["actual_mode"] = "copy"
                        rec["action"] = "installed" if state == "absent" else "updated"
                    elif mode == "symlink":
                        try:
                            _install_symlink(dest_dir, source_repo)
                        except (OSError, NotImplementedError) as exc:
                            raise SetupError(
                                f"Symlink mode failed at '{dest_dir}': {exc}. "
                                "Use --mode auto or --mode copy instead."
                            ) from exc
                        rec["actual_mode"] = "symlink"
                        rec["action"] = "installed" if state == "absent" else "updated"
                    else:  # auto
                        try:
                            _install_symlink(dest_dir, source_repo)
                            rec["actual_mode"] = "symlink"
                        except (OSError, NotImplementedError) as exc:
                            _install_managed_copy(dest_dir, source_repo)
                            rec["actual_mode"] = "copy"
                            rec["fallback_reason"] = str(exc)
                        rec["action"] = "installed" if state == "absent" else "updated"
            action_records.append(rec)

        bin_record: dict[str, Any] | None = None
        if bin_plan is not None:
            wpath: Path = bin_plan["wrapper_path"]
            bstate: str = bin_plan["existing_state"]
            bin_record = {
                "path": str(wpath),
                "existing_state": bstate,
                "action": "noop",
            }
            if ns.uninstall:
                if bstate == "absent":
                    bin_record["action"] = "absent"
                elif ns.dry_run:
                    bin_record["action"] = "would_remove"
                else:
                    _remove_path_tree(wpath)
                    bin_record["action"] = "removed"
            else:
                already_same = False
                if bstate == "managed":
                    try:
                        already_same = (
                            wpath.read_bytes().decode("utf-8") == bin_plan["wrapper_content"]
                        )
                    except (OSError, UnicodeDecodeError):
                        already_same = False
                if already_same:
                    bin_record["action"] = "unchanged"
                elif ns.dry_run:
                    bin_record["action"] = "would_install" if bstate == "absent" else "would_update"
                else:
                    _atomic_write_text(
                        wpath,
                        bin_plan["wrapper_content"],
                        mode=bin_plan["wrapper_mode"],
                    )
                    bin_record["action"] = "installed" if bstate == "absent" else "updated"

        operation = "uninstall" if ns.uninstall else "install"
        result_payload: dict[str, Any] = {
            "schema_version": SCHEMA_VERSION,
            "version": cli_registry.VERSION,
            "operation": operation,
            "scope": scope,
            "mode": None if ns.uninstall else mode,
            "dry_run": bool(ns.dry_run),
            "source_repo": str(source_repo.resolve()),
            "actions": action_records,
            "bin_action": bin_record,
        }

        summary_lines = [
            f"[{'DRY-RUN' if ns.dry_run else 'OK'}] overlord-mode setup ({operation}, scope={scope}): {len(action_records)} target(s)"
        ]
        for rec in action_records:
            mode_note = f" mode={rec['actual_mode']}" if rec["actual_mode"] else ""
            fb_note = f" fallback={rec['fallback_reason']}" if rec["fallback_reason"] else ""
            summary_lines.append(
                f"  - {rec['action']}: {rec['dest']} (agents={','.join(rec['agents'])}{mode_note}{fb_note})"
            )
        if bin_record is not None:
            summary_lines.append(f"  - bin {bin_record['action']}: {bin_record['path']}")

        _emit(result_payload, summary_lines, ns.json)
        return 0
    except (SetupError, cli_registry.ProtectedPathError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
