"""Subprocess tests verifying GitGo refuses cleanly without a terminal (stdin=DEVNULL)."""
import os
from pathlib import Path
import subprocess
import sys

import pytest


SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")


def git(*args, cwd=None, env=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True
    ).stdout.strip()


def run_gitgo(args, cwd, base_env):
    env = base_env.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else SRC_DIR
    return subprocess.run(
        [sys.executable, "-m", "pygitgo.main", *args],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=15,
    )


def assert_clean_refusal(proc, expected_code=3):
    combined = f"{proc.stdout}\n{proc.stderr}"
    assert proc.returncode == expected_code, combined
    assert "Unexpected error" not in combined
    assert "EOFError" not in combined
    assert "Traceback" not in combined


@pytest.fixture
def isolated_env(tmp_path):
    home = tmp_path / "home"
    (home / ".ssh").mkdir(parents=True)
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env["GIT_CONFIG_GLOBAL"] = str(home / ".gitconfig")
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    for key, val in (
        ("user.name", "Test User"),
        ("user.email", "test@example.com"),
        ("init.defaultBranch", "main"),
        ("commit.gpgsign", "false"),
    ):
        git("config", "--global", key, val, env=env)
    return tmp_path, env


def test_undo_changes_refuses_without_terminal(isolated_env):
    root, env = isolated_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)
    (work / "a.txt").write_text("unsaved\n", encoding="utf-8")

    for extra in ([], ["--permanent"]):
        proc = run_gitgo(["undo", "changes", *extra], cwd=work, base_env=env)
        assert_clean_refusal(proc)
        assert (work / "a.txt").read_text(encoding="utf-8") == "unsaved\n"
        assert git("stash", "list", cwd=work, env=env) == ""


def test_undo_link_refuses_without_terminal(isolated_env):
    root, env = isolated_env
    remote = root / "remote.git"
    git("init", "--bare", "-q", str(remote), env=env)

    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)
    git("remote", "add", "origin", str(remote), cwd=work, env=env)
    before_head = git("rev-parse", "HEAD", cwd=work, env=env)

    proc = run_gitgo(["undo", "link"], cwd=work, base_env=env)
    assert_clean_refusal(proc)
    assert git("remote", "get-url", "origin", cwd=work, env=env) == str(remote)
    assert git("rev-parse", "HEAD", cwd=work, env=env) == before_head


def test_jump_new_branch_refuses_without_terminal_and_restores_changes(isolated_env):
    root, env = isolated_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)
    (work / "a.txt").write_text("dirty\n", encoding="utf-8")

    proc = run_gitgo(["jump", "brand-new"], cwd=work, base_env=env)
    assert_clean_refusal(proc)
    assert git("branch", "--show-current", cwd=work, env=env) == "main"
    assert git("branch", "--list", "brand-new", cwd=work, env=env) == ""
    assert (work / "a.txt").read_text(encoding="utf-8") == "dirty\n"
    assert git("stash", "list", cwd=work, env=env) == ""


def test_secret_guard_and_select_picker_refuse_without_terminal(isolated_env):
    root, env = isolated_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)
    git("remote", "add", "origin", str(root / "remote.git"), cwd=work, env=env)

    (work / "a.txt").write_text("v2\n", encoding="utf-8")
    proc_select =run_gitgo(["push", "-s", "pick files"], cwd=work, base_env=env)
    assert_clean_refusal(proc_select)
    assert git("diff", "--cached", "--name-only", cwd=work, env=env) == ""

    (work / ".env").write_text("API_KEY=123\n", encoding="utf-8")
    proc_secret = run_gitgo(["push", "with secret"], cwd=work, base_env=env)
    assert_clean_refusal(proc_secret)
    assert git("rev-list", "--count", "HEAD", cwd=work, env=env) == "1"


def test_state_load_without_id_refuses_without_terminal(isolated_env):
    root, env = isolated_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)
    (work / "a.txt").write_text("stashed\n", encoding="utf-8")
    git("stash", "push", "-q", "-m", "wip", cwd=work, env=env)

    proc = run_gitgo(["state", "load"], cwd=work, base_env=env)
    assert_clean_refusal(proc)
    assert (work / "a.txt").read_text(encoding="utf-8") == "v1\n"
    assert "wip" in git("stash", "list", cwd=work, env=env)


@pytest.mark.parametrize(
    "argv",
    [
        ["--version"],
        ["--ready"],
        ["status"],
        ["log"],
        ["tag"],
        ["ignore", "a.txt"],
        ["history"],
        ["clone", "./no-such-repository"],
        ["doctor", "--offline"],
        ["undo"],
        ["state", "list"],
        ["resolve"],
        ["config", "get", "default-branch"],
        ["jump"],
        ["jump", "nonexistent"],
        ["undo", "changes"],
        ["undo", "link"],
        ["undo", "commit"],
        ["undo", "add"],
        ["undo", "push"],
        ["undo", "pull"],
    ],
)
def test_every_subcommand_never_crashes_without_terminal(isolated_env, argv):
    root, env = isolated_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)

    proc = run_gitgo(argv, cwd=work, base_env=env)
    combined = f"{proc.stdout}\n{proc.stderr}"
    assert proc.returncode in (0, 1, 2, 3), (argv, proc.returncode, combined)
    assert "Unexpected error" not in combined
    assert "EOFError" not in combined
    assert "Traceback" not in combined

