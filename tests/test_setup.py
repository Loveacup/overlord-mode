"""Comprehensive stdlib unittest suite for scripts/cli_registry.py and scripts/setup.py.

All tests run 100% isolated inside tempfile.TemporaryDirectory() with patched
HOME / USERPROFILE / env and never inspect or mutate the real user home directory.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import cli_registry  # noqa: E402
import setup  # noqa: E402


class _FakeTtyStringIO(io.StringIO):
    def isatty(self) -> bool:
        return True


class _NonTtyStringIO(io.StringIO):
    def isatty(self) -> bool:
        return False


def run_setup(
    *args: str,
    env: dict[str, str],
    home: Path,
    platform_name: str | None = None,
    stdin: io.StringIO | None = None,
) -> tuple[int, str, str]:
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
        rc = setup.main(
            list(args),
            env=env,
            home=home,
            platform_name=platform_name,
            stdin=stdin if stdin is not None else _NonTtyStringIO(""),
            stdout=out_buf,
        )
    return rc, out_buf.getvalue(), err_buf.getvalue()


class TestRegistryAndSetupSafety(unittest.TestCase):
    def test_ast_safety_no_subprocess_in_registry_and_no_unsafe_calls(self) -> None:
        reg_src = (SCRIPTS_DIR / "cli_registry.py").read_text(encoding="utf-8")
        reg_tree = ast.parse(reg_src, filename="cli_registry.py")
        for node in ast.walk(reg_tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotEqual(alias.name, "subprocess")
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, "subprocess")

        for fname in ("cli_registry.py", "setup.py"):
            src = (SCRIPTS_DIR / fname).read_text(encoding="utf-8")
            tree = ast.parse(src, filename=fname)
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                if isinstance(node.func, ast.Name):
                    self.assertNotIn(node.func.id, {"eval", "exec"})
                if isinstance(node.func, ast.Attribute):
                    if isinstance(node.func.value, ast.Name) and node.func.value.id == "os":
                        self.assertNotIn(node.func.attr, {"system", "popen"})
                for kw in node.keywords:
                    if kw.arg == "shell":
                        self.assertIsInstance(kw.value, ast.Constant)
                        self.assertIs(kw.value.value, False)

    def test_list_agents_exact_19_canonical_ids_and_readonly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}
            rc, out, err = run_setup("--list-agents", "--json", env=env, home=home)
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertEqual(data["count"], 19)
            expected_ids = [
                "dsh",
                "claude-code",
                "codex",
                "cursor",
                "antigravity",
                "gemini-cli",
                "opencode",
                "pi",
                "omp",
                "kiro",
                "hermes",
                "github-copilot",
                "windsurf",
                "cline",
                "roo",
                "goose",
                "kimi-code",
                "qwen-code",
                "universal",
            ]
            self.assertEqual([a["id"] for a in data["agents"]], expected_ids)
            self.assertEqual(data["detected_count"], 0)
            # Strictly read-only: temp home must remain empty
            self.assertEqual(list(home.iterdir()), [])


class TestSetupModesAndDeduplication(unittest.TestCase):
    def test_symlink_copy_auto_fallback_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            # 1. Copy mode install + metadata verification + uninstall
            rc, out, err = run_setup(
                "--agents",
                "codex",
                "--mode",
                "copy",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertEqual(len(data["actions"]), 1)
            self.assertEqual(data["actions"][0]["actual_mode"], "copy")
            dest = home / ".codex" / "skills" / "overlord-mode"
            self.assertTrue(dest.is_dir() and not dest.is_symlink())
            self.assertTrue((dest / "SKILL.md").is_file())
            self.assertFalse((dest / ".git").exists())
            meta = json.loads((dest / ".overlord-mode-install.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["schema_version"], 1)
            self.assertEqual(meta["managed_by"], "overlord-mode-setup")
            self.assertEqual(meta["skill"], "overlord-mode")
            self.assertEqual(meta["mode"], "copy")

            rc, out, err = run_setup(
                "--agents",
                "codex",
                "--uninstall",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc, 0, err)
            self.assertEqual(json.loads(out)["actions"][0]["action"], "removed")
            self.assertFalse(dest.exists() or dest.is_symlink())

            # 2. Symlink mode (or skip symlink assertion only if OS denies symlinks)
            rc, out, err = run_setup(
                "--agents",
                "codex",
                "--mode",
                "auto",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc, 0, err)
            auto_rec = json.loads(out)["actions"][0]
            if auto_rec["actual_mode"] == "symlink":
                self.assertTrue(dest.is_symlink())
                # Idempotent re-run -> unchanged
                rc2, out2, err2 = run_setup(
                    "--agents",
                    "codex",
                    "--mode",
                    "symlink",
                    "--yes",
                    "--json",
                    env=env,
                    home=home,
                )
                self.assertEqual(rc2, 0, err2)
                self.assertEqual(json.loads(out2)["actions"][0]["action"], "unchanged")

            rc3, out3, err3 = run_setup(
                "--agents",
                "codex",
                "--uninstall",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc3, 0, err3)
            self.assertFalse(dest.exists() or dest.is_symlink())

            # 3. Simulated symlink OSError in --mode auto gracefully falls back to managed copy
            with mock.patch.object(setup.os, "symlink", side_effect=OSError("symlink privilege missing")):
                rc4, out4, err4 = run_setup(
                    "--agents",
                    "codex",
                    "--mode",
                    "auto",
                    "--yes",
                    "--json",
                    env=env,
                    home=home,
                )
            self.assertEqual(rc4, 0, err4)
            fb_rec = json.loads(out4)["actions"][0]
            self.assertEqual(fb_rec["actual_mode"], "copy")
            self.assertIn("symlink privilege missing", fb_rec["fallback_reason"])
            self.assertTrue((dest / ".overlord-mode-install.json").is_file())

    def test_shared_target_deduplication_and_dry_run_zero_writes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            proj = Path(tmp) / "proj"
            home.mkdir()
            proj.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            # Dry-run writes zero files
            rc, out, err = run_setup(
                "--agents",
                "codex,cursor",
                "--scope",
                "project",
                "--project",
                str(proj),
                "--install-bin",
                "--dry-run",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc, 0, err)
            data = json.loads(out)
            self.assertTrue(data["dry_run"])
            self.assertEqual(len(data["actions"]), 1)
            self.assertEqual(data["actions"][0]["agents"], ["codex", "cursor"])
            self.assertEqual(list(proj.iterdir()), [])
            self.assertEqual(list(home.iterdir()), [])

            # Apply deduplicated target once
            rc2, out2, err2 = run_setup(
                "--agents",
                "codex,cursor",
                "--scope",
                "project",
                "--project",
                str(proj),
                "--mode",
                "copy",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc2, 0, err2)
            data2 = json.loads(out2)
            self.assertEqual(len(data2["actions"]), 1)
            self.assertEqual(data2["actions"][0]["agents"], ["codex", "cursor"])
            self.assertTrue((proj / ".agents" / "skills" / "overlord-mode" / "SKILL.md").is_file())


class TestBinWrapperAndProtectedPaths(unittest.TestCase):
    def test_install_bin_posix_windows_and_unmanaged_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            # 1. Default POSIX wrapper into ~/.local/bin
            rc, out, err = run_setup(
                "--install-bin",
                "--yes",
                "--json",
                env=env,
                home=home,
                platform_name="posix",
            )
            self.assertEqual(rc, 0, err)
            wrapper = home / ".local" / "bin" / "overlord-check"
            self.assertTrue(wrapper.is_file())
            content = wrapper.read_text(encoding="utf-8")
            self.assertIn("# managed-by: overlord-mode-setup", content)
            self.assertIn("exec python3 ", content)
            if os.name != "nt":
                self.assertTrue(bool(wrapper.stat().st_mode & stat.S_IXUSR))

            # Uninstall managed wrapper
            rc2, out2, err2 = run_setup(
                "--uninstall",
                "--install-bin",
                "--yes",
                "--json",
                env=env,
                home=home,
                platform_name="posix",
            )
            self.assertEqual(rc2, 0, err2)
            self.assertEqual(json.loads(out2)["bin_action"]["action"], "removed")
            self.assertFalse(wrapper.exists())

            # 2. Windows .cmd wrapper generation in custom dir
            win_bin = Path(tmp) / "winbin"
            rc3, out3, err3 = run_setup(
                "--install-bin",
                str(win_bin),
                "--yes",
                "--json",
                env=env,
                home=home,
                platform_name="nt",
            )
            self.assertEqual(rc3, 0, err3)
            cmd_wrapper = win_bin / "overlord-check.cmd"
            self.assertTrue(cmd_wrapper.is_file())
            cmd_text = cmd_wrapper.read_text(encoding="utf-8")
            self.assertIn("REM managed-by: overlord-mode-setup", cmd_text)
            self.assertIn("overlord_check.py", cmd_text)

            # 3. Unmanaged bin wrapper blocked (exit 2) without --force
            custom_bin = Path(tmp) / "custom_bin"
            custom_bin.mkdir()
            foreign = custom_bin / "overlord-check"
            foreign.write_text("#!/bin/sh\necho custom\n", encoding="utf-8")

            rc4, _, _ = run_setup(
                "--install-bin",
                str(custom_bin),
                "--yes",
                env=env,
                home=home,
                platform_name="posix",
            )
            self.assertEqual(rc4, 2)
            rc5, _, _ = run_setup(
                "--uninstall",
                "--install-bin",
                str(custom_bin),
                "--yes",
                env=env,
                home=home,
                platform_name="posix",
            )
            self.assertEqual(rc5, 2)
            self.assertIn("echo custom", foreign.read_text(encoding="utf-8"))

            # With --force it replaces cleanly
            rc6, _, err6 = run_setup(
                "--install-bin",
                str(custom_bin),
                "--force",
                "--yes",
                env=env,
                home=home,
                platform_name="posix",
            )
            self.assertEqual(rc6, 0, err6)
            self.assertIn("# managed-by: overlord-mode-setup", foreign.read_text(encoding="utf-8"))

    def test_dsh_env_override_system_guard_and_omp_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            custom_dsh = Path(tmp) / "custom_dsh"
            (custom_dsh / "skills" / ".system" / "builtin").mkdir(parents=True)
            sys_marker = custom_dsh / "skills" / ".system" / "builtin" / "keep.txt"
            sys_marker.write_text("untouched", encoding="utf-8")

            env = {
                "HOME": str(home),
                "USERPROFILE": str(home),
                "DSH_HOME": str(custom_dsh),
                "PATH": "",
            }

            # 1. dsh installs into $DSH_HOME/skills/overlord-mode without touching .system
            rc, out, err = run_setup(
                "--agents",
                "dsh",
                "--mode",
                "copy",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc, 0, err)
            dsh_dest = custom_dsh / "skills" / "overlord-mode"
            self.assertTrue((dsh_dest / "SKILL.md").is_file())
            self.assertEqual(sys_marker.read_text(encoding="utf-8"), "untouched")

            # 2. Protected DSH .system paths fail closed exit 2
            for bad_target in (
                custom_dsh / "skills" / ".system",
                custom_dsh / "skills" / ".system" / "nested",
                home / ".dsh" / "skills" / ".system",
            ):
                rc_bad, _, _ = run_setup(
                    "--target-dir",
                    str(bad_target),
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
                self.assertEqual(rc_bad, 2, f"Expected exit 2 for {bad_target}")

            # 3. Protected ~/.omp/** paths fail closed exit 2 (never touching ~/.omp)
            for bad_omp in (home / ".omp", home / ".omp" / "skills", home / ".omp" / "a" / "b"):
                rc_omp, _, _ = run_setup(
                    "--target-dir",
                    str(bad_omp),
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
                self.assertEqual(rc_omp, 2, f"Expected exit 2 for {bad_omp}")

            # 4. omp detection ignores ~/.omp and uses ~/.agents/pools/omp
            omp_probe = cli_registry.probe_agent("omp", env=env, home=home)
            self.assertFalse(omp_probe["detected"])
            self.assertEqual(omp_probe["global_skills_dir"], str(home / ".agents" / "skills"))
            omp_pool = home / ".agents" / "pools" / "omp"
            omp_pool.mkdir(parents=True)
            omp_probe2 = cli_registry.probe_agent("omp", env=env, home=home)
            self.assertTrue(omp_probe2["detected"])
            self.assertEqual(omp_probe2["global_skills_dir"], str(omp_pool))

    def test_unmanaged_dangling_force_siblings_self_overwrite_and_nontty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            skills_dir = Path(tmp) / "custom_skills"
            skills_dir.mkdir()
            sibling = skills_dir / "other-skill"
            sibling.mkdir()
            sibling_file = sibling / "keep.txt"
            sibling_file.write_text("safe", encoding="utf-8")

            dest = skills_dir / "overlord-mode"
            dest.mkdir()
            (dest / "foreign.txt").write_text("unmanaged", encoding="utf-8")

            # Unmanaged dir blocked on install and uninstall without --force
            rc, _, _ = run_setup("--target-dir", str(skills_dir), "--mode", "copy", "--yes", env=env, home=home)
            self.assertEqual(rc, 2)
            rc_u, _, _ = run_setup("--target-dir", str(skills_dir), "--uninstall", "--yes", env=env, home=home)
            self.assertEqual(rc_u, 2)

            # With --force, replaces ONLY dest and keeps sibling untouched
            rc_f, _, err_f = run_setup(
                "--target-dir",
                str(skills_dir),
                "--mode",
                "copy",
                "--force",
                "--yes",
                env=env,
                home=home,
            )
            self.assertEqual(rc_f, 0, err_f)
            self.assertTrue((dest / ".overlord-mode-install.json").is_file())
            self.assertEqual(sibling_file.read_text(encoding="utf-8"), "safe")

            # Dangling symlink blocked without --force (POSIX / symlink-enabled OS)
            rc_rm, _, _ = run_setup("--target-dir", str(skills_dir), "--uninstall", "--yes", env=env, home=home)
            self.assertEqual(rc_rm, 0)
            try:
                os.symlink(str(Path(tmp) / "does-not-exist"), str(dest))
                dangling_created = True
            except OSError:
                dangling_created = False
            if dangling_created:
                rc_d, _, _ = run_setup("--target-dir", str(skills_dir), "--mode", "copy", "--yes", env=env, home=home)
                self.assertEqual(rc_d, 2)
                rc_df, _, err_df = run_setup(
                    "--target-dir",
                    str(skills_dir),
                    "--mode",
                    "copy",
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
                self.assertEqual(rc_df, 0, err_df)
                self.assertEqual(sibling_file.read_text(encoding="utf-8"), "safe")

            # Self-overwrite & root & home_dir blocked (exit 2)
            fake_repo_parent = Path(tmp) / "repo_parent"
            fake_repo = fake_repo_parent / "overlord-mode"
            fake_repo.mkdir(parents=True)
            (fake_repo / "SKILL.md").write_text("# test\n", encoding="utf-8")
            with mock.patch.object(setup, "_source_repo_root", return_value=fake_repo):
                rc_self, _, _ = run_setup(
                    "--target-dir",
                    str(fake_repo_parent),
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
                self.assertEqual(rc_self, 2, "Expected exit 2 when dest overlaps source_repo")

            for forbidden in (Path(os.path.abspath(os.sep)), home):
                rc_bad, _, _ = run_setup(
                    "--target-dir",
                    str(forbidden),
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
                self.assertEqual(rc_bad, 2, f"Expected exit 2 for forbidden target {forbidden}")

            # Unknown agent ID blocked (exit 2)
            rc_unk, _, _ = run_setup("--agents", "nonexistent-cli", "--yes", env=env, home=home)
            self.assertEqual(rc_unk, 2)

            # Non-TTY interactive invocation without --yes blocked (exit 2)
            rc_nontty, _, err_nontty = run_setup(env=env, home=home)
            self.assertEqual(rc_nontty, 2)
            self.assertIn("TTY", err_nontty)

            # Interactive TTY wizard cancellation leaves home untouched
            tty_in = _FakeTtyStringIO("global\nuniversal\ncopy\nn\nn\n")
            rc_tty, out_tty, err_tty = run_setup(env=env, home=home, stdin=tty_in)
            self.assertEqual(rc_tty, 0, err_tty)
            self.assertIn("cancelled", out_tty.lower())
            self.assertFalse((home / ".agents" / "skills" / "overlord-mode").exists())

    def test_case_insensitive_omp_and_system_guards_never_stat_omp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            orig_resolve = Path.resolve
            orig_stat = Path.stat
            touched_omp: list[str] = []

            def spy_resolve(self_path: Path, *args: object, **kwargs: object) -> Path:
                if any(p.lower() == ".omp" for p in self_path.parts):
                    touched_omp.append(f"resolve:{self_path}")
                return orig_resolve(self_path, *args, **kwargs)  # type: ignore[arg-type]

            def spy_stat(self_path: Path, *args: object, **kwargs: object) -> os.stat_result:
                if any(p.lower() == ".omp" for p in self_path.parts):
                    touched_omp.append(f"stat:{self_path}")
                return orig_stat(self_path, *args, **kwargs)  # type: ignore[arg-type]

            # 1. Absent ~/.omp: ~/.OMP/skills rejected fail-closed on darwin/nt without stat/resolve
            with (
                mock.patch.object(cli_registry.sys, "platform", "darwin"),
                mock.patch.object(Path, "resolve", spy_resolve),
                mock.patch.object(Path, "stat", spy_stat),
            ):
                rc1, _, _ = run_setup(
                    "--target-dir",
                    str(home / ".OMP" / "skills"),
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
            self.assertEqual(rc1, 2)
            self.assertEqual(touched_omp, [], f"Guard must never stat/resolve .omp: {touched_omp}")

            # 2. Existing ~/.omp: ~/.OMP/skills still rejected BEFORE any stat/resolve on .omp
            (home / ".omp" / "skills").mkdir(parents=True)
            with (
                mock.patch.object(cli_registry.sys, "platform", "darwin"),
                mock.patch.object(Path, "resolve", spy_resolve),
                mock.patch.object(Path, "stat", spy_stat),
            ):
                rc2, _, _ = run_setup(
                    "--target-dir",
                    str(home / ".OMP" / "skills"),
                    "--force",
                    "--yes",
                    env=env,
                    home=home,
                )
            self.assertEqual(rc2, 2)
            self.assertEqual(touched_omp, [], f"Guard must never stat/resolve .omp: {touched_omp}")

            # 3. Uppercase .SYSTEM inside DSH skills rejected fail-closed exit 2
            rc3, _, _ = run_setup(
                "--target-dir",
                str(home / ".dsh" / "skills" / ".SYSTEM"),
                "--force",
                "--yes",
                env=env,
                home=home,
            )
            self.assertEqual(rc3, 2)

    def test_windows_cmd_wrapper_rerun_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            home.mkdir()
            win_bin = Path(tmp) / "winbin"
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            rc1, out1, err1 = run_setup(
                "--install-bin",
                str(win_bin),
                "--yes",
                "--json",
                env=env,
                home=home,
                platform_name="nt",
            )
            self.assertEqual(rc1, 0, err1)
            self.assertEqual(json.loads(out1)["bin_action"]["action"], "installed")

            rc2, out2, err2 = run_setup(
                "--install-bin",
                str(win_bin),
                "--yes",
                "--json",
                env=env,
                home=home,
                platform_name="nt",
            )
            self.assertEqual(rc2, 0, err2)
            self.assertEqual(json.loads(out2)["bin_action"]["action"], "unchanged")

            rc3, out3, err3 = run_setup(
                "--install-bin",
                str(win_bin),
                "--dry-run",
                "--json",
                env=env,
                home=home,
                platform_name="nt",
            )
            self.assertEqual(rc3, 0, err3)
            self.assertEqual(json.loads(out3)["bin_action"]["action"], "unchanged")

    def test_project_flag_infers_project_scope_and_rejects_explicit_global_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            proj = Path(tmp) / "proj"
            home.mkdir()
            proj.mkdir()
            env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": ""}

            # Omitting --scope while passing --project infers scope="project"
            rc1, out1, err1 = run_setup(
                "--agents",
                "dsh",
                "--project",
                str(proj),
                "--mode",
                "copy",
                "--yes",
                "--json",
                env=env,
                home=home,
            )
            self.assertEqual(rc1, 0, err1)
            data1 = json.loads(out1)
            self.assertEqual(data1["scope"], "project")
            self.assertTrue((proj / ".dsh" / "skills" / "overlord-mode" / "SKILL.md").is_file())
            self.assertFalse((home / ".dsh" / "skills" / "overlord-mode").exists())

            # Explicitly passing --scope global alongside --project fails closed with exit 2
            rc2, _, err2 = run_setup(
                "--agents",
                "dsh",
                "--scope",
                "global",
                "--project",
                str(proj),
                "--yes",
                env=env,
                home=home,
            )
            self.assertEqual(rc2, 2)
            self.assertIn("--scope global", err2)


if __name__ == "__main__":
    unittest.main()
