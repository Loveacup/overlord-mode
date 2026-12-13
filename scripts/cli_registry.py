"""Shared standalone CLI registry and protected-path guards for overlord-mode.

Pure Python 3.10+ standard library module (no subprocess imports).
Shared by scripts/setup.py and scripts/overlord_check.py doctor.
All detection and probing helpers are strictly read-only and never touch
~/.omp/** or any ~/.dsh/skills/.system/** ($DSH_HOME/skills/.system/**) subtree.
"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import sys
from typing import Any, Mapping, Sequence

SKILL_NAME = "overlord-mode"
VERSION = "0.2.0"


class ProtectedPathError(Exception):
    """Raised when an install/uninstall target hits a protected or unsafe path."""


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    display_name: str
    binaries: tuple[str, ...]
    env_var: str | None
    project_rel: str
    project_secondary_rels: tuple[str, ...] = ()
    notes: str = ""


CANONICAL_AGENTS: tuple[AgentSpec, ...] = (
    AgentSpec(
        agent_id="dsh",
        display_name="DeepSeek Harness",
        binaries=("dsh",),
        env_var="DSH_HOME",
        project_rel=".dsh/skills",
        project_secondary_rels=(".agents/skills",),
        notes="Discovery order: .dsh/skills -> .agents/skills -> ~/.dsh/skills -> ~/.agents/skills (.system excluded).",
    ),
    AgentSpec(
        agent_id="claude-code",
        display_name="Claude Code",
        binaries=("claude",),
        env_var="CLAUDE_CONFIG_DIR",
        project_rel=".claude/skills",
    ),
    AgentSpec(
        agent_id="codex",
        display_name="Codex CLI",
        binaries=("codex",),
        env_var="CODEX_HOME",
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="cursor",
        display_name="Cursor",
        binaries=("cursor",),
        env_var=None,
        project_rel=".agents/skills",
        project_secondary_rels=(".cursor/skills",),
    ),
    AgentSpec(
        agent_id="antigravity",
        display_name="Antigravity",
        binaries=("agy", "antigravity"),
        env_var=None,
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="gemini-cli",
        display_name="Gemini CLI",
        binaries=("gemini",),
        env_var=None,
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="opencode",
        display_name="OpenCode",
        binaries=("opencode",),
        env_var="XDG_CONFIG_HOME",
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="pi",
        display_name="Pi",
        binaries=("pi",),
        env_var=None,
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="omp",
        display_name="Oh My Pi",
        binaries=("omp",),
        env_var=None,
        project_rel=".agents/skills",
        notes="Uses ~/.agents/pools/omp when present, else ~/.agents/skills (~/.omp is never touched).",
    ),
    AgentSpec(
        agent_id="kiro",
        display_name="Kiro CLI",
        binaries=("kiro-cli", "kiro"),
        env_var=None,
        project_rel=".kiro/skills",
    ),
    AgentSpec(
        agent_id="hermes",
        display_name="Hermes Agent",
        binaries=("hermes",),
        env_var="HERMES_HOME",
        project_rel=".hermes/skills",
    ),
    AgentSpec(
        agent_id="github-copilot",
        display_name="GitHub Copilot",
        binaries=("copilot",),
        env_var=None,
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="windsurf",
        display_name="Windsurf",
        binaries=("windsurf",),
        env_var=None,
        project_rel=".windsurf/skills",
    ),
    AgentSpec(
        agent_id="cline",
        display_name="Cline",
        binaries=("cline",),
        env_var=None,
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="roo",
        display_name="Roo Code",
        binaries=("roo",),
        env_var=None,
        project_rel=".roo/skills",
    ),
    AgentSpec(
        agent_id="goose",
        display_name="Goose",
        binaries=("goose",),
        env_var="XDG_CONFIG_HOME",
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="kimi-code",
        display_name="Kimi Code CLI",
        binaries=("kimi",),
        env_var=None,
        project_rel=".agents/skills",
    ),
    AgentSpec(
        agent_id="qwen-code",
        display_name="Qwen Code",
        binaries=("qwen",),
        env_var=None,
        project_rel=".qwen/skills",
    ),
    AgentSpec(
        agent_id="universal",
        display_name="Universal (.agents/skills)",
        binaries=(),
        env_var="XDG_CONFIG_HOME",
        project_rel=".agents/skills",
    ),
)

AGENT_MAP: dict[str, AgentSpec] = {spec.agent_id: spec for spec in CANONICAL_AGENTS}
CANONICAL_AGENT_IDS: tuple[str, ...] = tuple(spec.agent_id for spec in CANONICAL_AGENTS)


def resolve_home(
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    """Resolve the effective user home directory honoring isolated test overrides."""
    if home is not None:
        return Path(home)
    eff = os.environ if env is None else env
    if os.name == "nt":
        raw = eff.get("USERPROFILE") or eff.get("HOME")
    else:
        raw = eff.get("HOME") or eff.get("USERPROFILE")
    if raw and raw.strip():
        return Path(raw)
    return Path.home()


def _expand_tilde(raw: str, home_dir: Path) -> Path:
    text = raw.strip()
    if text == "~":
        return home_dir
    if text.startswith("~/") or text.startswith("~\\"):
        return home_dir / text[2:]
    return Path(text)


def _env_dir(env: Mapping[str, str], var_name: str, home_dir: Path) -> Path | None:
    raw = env.get(var_name)
    if raw is None or not raw.strip():
        return None
    return _expand_tilde(raw, home_dir)


def _which_in_env(binary: str, env: Mapping[str, str]) -> str | None:
    path_val = env.get("PATH", "")
    if not path_val:
        return None
    return shutil.which(binary, path=path_val)


def _abs_lexical(path: Path) -> Path:
    return Path(os.path.abspath(str(path)))


def _norm_compare(path: Path | str) -> str:
    """Normalize a path for case-aware comparisons (case-insensitive on macOS and Windows)."""
    norm = os.path.normcase(os.path.normpath(str(path)))
    if sys.platform == "darwin" or os.name == "nt":
        return norm.lower()
    return norm


def _path_is_or_under(candidate: Path, protected: Path) -> bool:
    cand_norm = Path(_norm_compare(candidate))
    prot_norm = Path(_norm_compare(protected))
    return cand_norm == prot_norm or cand_norm.is_relative_to(prot_norm)


def _has_system_segment(path: Path) -> bool:
    return any(p.lower() == ".system" for p in path.parts)


def _is_filesystem_root(path: Path) -> bool:
    return path == path.parent


def _get_dsh_base(env: Mapping[str, str], home_dir: Path) -> Path:
    return _env_dir(env, "DSH_HOME", home_dir) or (home_dir / ".dsh")


def _get_xdg_config_home(env: Mapping[str, str], home_dir: Path) -> tuple[Path, bool]:
    override = _env_dir(env, "XDG_CONFIG_HOME", home_dir)
    if override is not None:
        return override, True
    return home_dir / ".config", False


def _get_agent_global_paths(
    agent_id: str,
    env: Mapping[str, str],
    home_dir: Path,
) -> tuple[Path, list[Path], list[Path]]:
    """Return (primary_skills_dir, secondary_probe_dirs, config_detect_dirs) read-only."""
    if agent_id not in AGENT_MAP:
        raise ValueError(f"Unknown agent ID: {agent_id!r}")

    agents_skills = home_dir / ".agents" / "skills"
    xdg_base, has_xdg = _get_xdg_config_home(env, home_dir)

    if agent_id == "dsh":
        base = _get_dsh_base(env, home_dir)
        return base / "skills", [agents_skills], [base]
    if agent_id == "claude-code":
        base = _env_dir(env, "CLAUDE_CONFIG_DIR", home_dir) or (home_dir / ".claude")
        return base / "skills", [], [base]
    if agent_id == "codex":
        base = _env_dir(env, "CODEX_HOME", home_dir) or (home_dir / ".codex")
        return base / "skills", [agents_skills], [base]
    if agent_id == "cursor":
        base = home_dir / ".cursor"
        return base / "skills", [], [base]
    if agent_id == "antigravity":
        base = home_dir / ".gemini" / "config"
        return base / "skills", [home_dir / ".gemini" / "skills"], [base]
    if agent_id == "gemini-cli":
        base = home_dir / ".gemini"
        return base / "skills", [], [base]
    if agent_id == "opencode":
        base = xdg_base / "opencode"
        return base / "skills", [], [base]
    if agent_id == "pi":
        agent_base = home_dir / ".pi" / "agent"
        return agent_base / "skills", [agents_skills], [agent_base, home_dir / ".pi"]
    if agent_id == "omp":
        # Strictly NEVER stat, list, or touch ~/.omp/**
        omp_pool = home_dir / ".agents" / "pools" / "omp"
        if omp_pool.exists():
            return omp_pool, [agents_skills], [omp_pool]
        return agents_skills, [omp_pool], [omp_pool]
    if agent_id == "kiro":
        base = home_dir / ".kiro"
        return base / "skills", [], [base]
    if agent_id == "hermes":
        base = _env_dir(env, "HERMES_HOME", home_dir) or (home_dir / ".hermes")
        return base / "skills", [], [base]
    if agent_id == "github-copilot":
        base = home_dir / ".copilot"
        return base / "skills", [], [base]
    if agent_id == "windsurf":
        base = home_dir / ".codeium" / "windsurf"
        return base / "skills", [], [base]
    if agent_id == "cline":
        return agents_skills, [], [home_dir / ".cline"]
    if agent_id == "roo":
        base = home_dir / ".roo"
        return base / "skills", [], [base]
    if agent_id == "goose":
        base = xdg_base / "goose"
        return base / "skills", [], [base]
    if agent_id == "kimi-code":
        return agents_skills, [], [home_dir / ".kimi"]
    if agent_id == "qwen-code":
        base = home_dir / ".qwen"
        return base / "skills", [], [base]
    if agent_id == "universal":
        secondary = [xdg_base / "agents" / "skills"] if has_xdg else []
        detect_dirs = [agents_skills] + secondary
        return agents_skills, secondary, detect_dirs

    raise ValueError(f"Unhandled agent ID: {agent_id!r}")


def get_skills_dir(
    agent_id: str,
    *,
    scope: str = "global",
    project_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    """Return the primary skills parent directory for an agent in global or project scope."""
    if agent_id not in AGENT_MAP:
        raise ValueError(f"Unknown agent ID: {agent_id!r}")
    if scope not in ("global", "project"):
        raise ValueError(f"Invalid scope: {scope!r}")

    eff_env = os.environ if env is None else env
    home_dir = resolve_home(eff_env, home)

    if scope == "global":
        primary, _, _ = _get_agent_global_paths(agent_id, eff_env, home_dir)
        return primary

    base_proj = Path.cwd() if project_dir is None else Path(project_dir)
    return base_proj / AGENT_MAP[agent_id].project_rel


def _dedupe_paths(paths: Sequence[Path]) -> list[Path]:
    out: list[Path] = []
    seen: set[str] = set()
    for p in paths:
        key = _norm_compare(os.path.abspath(str(p)))
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def _is_skill_present_readonly(skills_dir: Path, skill_name: str = SKILL_NAME) -> bool:
    """Strictly read-only probe for an installed skill directory or symlink (never mutates)."""
    cand = skills_dir / skill_name
    try:
        if not (cand.exists() or cand.is_symlink()):
            return False
        if cand.is_symlink() and not cand.exists():
            return False
        return (cand / "SKILL.md").is_file()
    except OSError:
        return False


def probe_agent(
    agent_id: str,
    *,
    project_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> dict[str, Any]:
    """Read-only detection and installation probe for a single canonical standalone CLI."""
    if agent_id not in AGENT_MAP:
        raise ValueError(f"Unknown agent ID: {agent_id!r}")

    spec = AGENT_MAP[agent_id]
    eff_env = os.environ if env is None else env
    home_dir = resolve_home(eff_env, home)

    global_primary, global_secondary, detect_dirs = _get_agent_global_paths(
        agent_id, eff_env, home_dir
    )

    detected_via: list[str] = []
    for binary in spec.binaries:
        found = _which_in_env(binary, eff_env)
        if found is not None:
            detected_via.append(f"path:{binary}")
    for d in _dedupe_paths(detect_dirs):
        try:
            if d.exists():
                detected_via.append(f"dir:{d}")
        except OSError:
            pass

    global_probe_dirs = _dedupe_paths([global_primary] + list(global_secondary))
    global_installed_in = [
        str(d / SKILL_NAME) for d in global_probe_dirs if _is_skill_present_readonly(d)
    ]

    proj_primary_str: str | None = None
    proj_installed_in: list[str] = []
    if project_dir is not None:
        proj_base = Path(project_dir)
        proj_primary = proj_base / spec.project_rel
        proj_primary_str = str(proj_primary)
        proj_probes = _dedupe_paths(
            [proj_primary] + [proj_base / rel for rel in spec.project_secondary_rels]
        )
        proj_installed_in = [
            str(d / SKILL_NAME) for d in proj_probes if _is_skill_present_readonly(d)
        ]

    return {
        "id": spec.agent_id,
        "name": spec.display_name,
        "detected": len(detected_via) > 0,
        "detected_via": detected_via,
        "global_skills_dir": str(global_primary),
        "global_probe_dirs": [str(d) for d in global_probe_dirs],
        "global_installed": len(global_installed_in) > 0,
        "global_installed_paths": global_installed_in,
        "project_skills_dir": proj_primary_str,
        "project_installed": len(proj_installed_in) > 0,
        "project_installed_paths": proj_installed_in,
        "notes": spec.notes,
    }


def probe_all_agents(
    *,
    project_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> list[dict[str, Any]]:
    """Read-only probe across all 19 canonical standalone CLIs in canonical order."""
    return [
        probe_agent(agent_id, project_dir=project_dir, env=env, home=home)
        for agent_id in CANONICAL_AGENT_IDS
    ]


def _check_protected_candidate(
    candidate: Path,
    *,
    label: str,
    home_roots: Sequence[Path],
    omp_roots: Sequence[Path],
    dsh_system_roots: Sequence[Path],
) -> None:
    if _is_filesystem_root(candidate):
        raise ProtectedPathError(f"Refusing to operate on filesystem root ({label}): {candidate}")
    for home_root in home_roots:
        if _norm_compare(candidate) == _norm_compare(home_root):
            raise ProtectedPathError(
                f"Refusing to operate directly on home directory ({label}): {candidate}"
            )
    for omp_root in omp_roots:
        if _path_is_or_under(candidate, omp_root):
            raise ProtectedPathError(
                f"Refusing to access protected ~/.omp subtree ({label}): {candidate}"
            )
    for sys_root in dsh_system_roots:
        if _path_is_or_under(candidate, sys_root):
            raise ProtectedPathError(
                f"Refusing to access protected DSH .system subtree ({label}): {candidate}"
            )
    if _has_system_segment(candidate):
        raise ProtectedPathError(
            f"Refusing to access protected .system subtree ({label}): {candidate}"
        )


def validate_safe_install_dir(
    skills_parent_dir: Path,
    dest_dir: Path,
    source_repo: Path,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> None:
    """Fail-closed guard protecting ~/.omp/**, DSH .system/**, roots, home_dir, and source_repo.

    Checks lexical paths first (without touching ~/.omp or .system), then resolved parent paths.
    """
    eff_env = os.environ if env is None else env
    eff_home = resolve_home(eff_env, home_dir)

    home_lex = _abs_lexical(eff_home)
    try:
        home_res = eff_home.resolve()
    except OSError:
        home_res = home_lex

    home_roots = _dedupe_paths([home_lex, home_res])
    omp_roots = _dedupe_paths([home_lex / ".omp", home_res / ".omp"])

    dsh_system_list: list[Path] = [
        home_lex / ".dsh" / "skills" / ".system",
        home_res / ".dsh" / "skills" / ".system",
    ]
    dsh_override = _env_dir(eff_env, "DSH_HOME", eff_home)
    if dsh_override is not None:
        dsh_lex = _abs_lexical(dsh_override)
        dsh_system_list.append(dsh_lex / "skills" / ".system")
        try:
            dsh_res = dsh_override.resolve()
            dsh_system_list.append(dsh_res / "skills" / ".system")
        except OSError:
            pass
    dsh_system_roots = _dedupe_paths(dsh_system_list)

    parent_lex = _abs_lexical(skills_parent_dir)
    dest_lex = _abs_lexical(dest_dir)

    # 1. Lexical checks FIRST (never stat/resolve ~/.omp or .system)
    _check_protected_candidate(
        parent_lex,
        label="skills_parent_dir",
        home_roots=home_roots,
        omp_roots=omp_roots,
        dsh_system_roots=dsh_system_roots,
    )
    _check_protected_candidate(
        dest_lex,
        label="dest_dir",
        home_roots=home_roots,
        omp_roots=omp_roots,
        dsh_system_roots=dsh_system_roots,
    )

    # 2. Resolved checks on skills_parent_dir and dest location within resolved parent
    try:
        parent_res = skills_parent_dir.resolve()
    except OSError as exc:
        raise ProtectedPathError(
            f"Cannot resolve skills parent directory '{skills_parent_dir}': {exc}"
        ) from exc

    dest_in_res_parent = parent_res / dest_dir.name

    _check_protected_candidate(
        parent_res,
        label="resolved skills_parent_dir",
        home_roots=home_roots,
        omp_roots=omp_roots,
        dsh_system_roots=dsh_system_roots,
    )
    _check_protected_candidate(
        dest_in_res_parent,
        label="resolved dest_dir",
        home_roots=home_roots,
        omp_roots=omp_roots,
        dsh_system_roots=dsh_system_roots,
    )

    # 3. Also check resolved dest_dir if it is a non-symlink existing directory
    # (for symlinks, unlinking only removes the link, and managed symlinks point to source_repo)
    dest_res_candidates: list[Path] = [dest_lex, dest_in_res_parent]
    if dest_dir.exists() and not dest_dir.is_symlink():
        try:
            dest_res = dest_dir.resolve()
        except OSError as exc:
            raise ProtectedPathError(f"Cannot resolve destination '{dest_dir}': {exc}") from exc
        _check_protected_candidate(
            dest_res,
            label="resolved existing dest_dir",
            home_roots=home_roots,
            omp_roots=omp_roots,
            dsh_system_roots=dsh_system_roots,
        )
        dest_res_candidates.append(dest_res)

    # 4. Source repository self-overwrite / self-deletion protection
    source_lex = _abs_lexical(source_repo)
    try:
        source_res = source_repo.resolve()
    except OSError as exc:
        raise ProtectedPathError(f"Cannot resolve source repository '{source_repo}': {exc}") from exc

    for cand in dest_res_candidates:
        for src in (source_lex, source_res):
            cand_norm = Path(_norm_compare(cand))
            src_norm = Path(_norm_compare(src))
            if cand_norm == src_norm or src_norm.is_relative_to(cand_norm):
                raise ProtectedPathError(
                    f"Destination '{dest_dir}' overlaps source repository '{source_repo}'; refusing self-overwrite"
                )
