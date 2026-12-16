"""Real-git tests for 1.12.0: undo commit guards, unborn undo add, jump repo check, resolve exit 0, --yes, and push no-upstream."""
from argparse import Namespace
import os
from pathlib import Path
import subprocess
import sys

import pytest

from pygitgo.commands.jump import jump_operation
from pygitgo.commands.push import push_operation
from pygitgo.commands.undo import undo_add, undo_commit
from pygitgo.exceptions import GitGoError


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


@pytest.fixture
def git_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".ssh").mkdir(parents=True)
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env["GIT_CONFIG_GLOBAL"] = str(home / ".gitconfig")
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(home / ".gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key, val in (
        ("user.name", "Test User"),
        ("user.email", "test@example.com"),
        ("init.defaultBranch", "main"),
        ("commit.gpgsign", "false"),
    ):
        git("config", "--global", key, val, env=env)
    return tmp_path, env


def test_undo_commit_allows_unpushed_and_refuses_pushed_unless_local_only(git_env, monkeypatch):
    root, _ = git_env
    remote = root / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "first", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    git("push", "-q", "-u", "origin", "main", cwd=work)

    (work / "b.txt").write_text("v2\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "second unpushed", cwd=work)

    monkeypatch.chdir(work)
    assert undo_commit() is True
    assert git("log", "-1", "--format=%s", cwd=work) == "first"
    assert "b.txt" in git("diff", "--cached", "--name-only", cwd=work)

    git("commit", "-qm", "second pushed", cwd=work)
    git("push", "-q", cwd=work)

    with pytest.raises(GitGoError, match="already on the remote"):
        undo_commit()
    assert git("log", "-1", "--format=%s", cwd=work) == "second pushed"

    assert undo_commit(local_only=True) is True
    assert git("log", "-1", "--format=%s", cwd=work) == "first"


def test_undo_commit_refuses_merge_commit_and_unborn_repo(git_env, monkeypatch):
    root, _ = git_env
    unborn = root / "unborn"
    unborn.mkdir()
    git("init", "-q", "-b", "main", cwd=unborn)
    monkeypatch.chdir(unborn)
    with pytest.raises(GitGoError, match="No commits to undo"):
        undo_commit()

    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "base.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "base", cwd=work)

    git("checkout", "-qb", "side", cwd=work)
    (work / "side.txt").write_text("side\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "side", cwd=work)

    git("checkout", "-q", "main", cwd=work)
    (work / "main.txt").write_text("main\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "main", cwd=work)
    git("merge", "--no-ff", "-qm", "merge side", "side", cwd=work)

    monkeypatch.chdir(work)
    with pytest.raises(GitGoError, match="merge commit"):
        undo_commit()


def test_undo_add_works_on_unborn_branch_without_deleting_files(git_env, monkeypatch):
    root, _ = git_env
    work = root / "work"
    (work / "sub").mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=work)
    (work / "root.txt").write_text("keep root\n", encoding="utf-8")
    (work / "sub" / "nested.txt").write_text("keep nested\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    assert set(git("diff", "--cached", "--name-only", cwd=work).splitlines()) == {
        "root.txt",
        "sub/nested.txt",
    }

    monkeypatch.chdir(work)
    assert undo_add() is True
    assert git("diff", "--cached", "--name-only", cwd=work) == ""
    assert (work / "root.txt").read_text(encoding="utf-8") == "keep root\n"
    assert (work / "sub" / "nested.txt").read_text(encoding="utf-8") == "keep nested\n"


def test_jump_outside_git_repo_raises_clean_gitgo_error(git_env, monkeypatch):
    root, _ = git_env
    outside = root / "not-a-repo"
    outside.mkdir()
    monkeypatch.chdir(outside)
    with pytest.raises(GitGoError, match="Not inside a git repository"):
        jump_operation(Namespace(branch="feature"))


def test_resolve_with_no_conflict_exits_zero(git_env):
    root, env = git_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)

    proc = run_gitgo(["resolve"], cwd=work, base_env=env)
    assert proc.returncode == 0, proc.stderr
    assert "No conflict resolution is currently in progress" in proc.stdout


def test_yes_flag_confirms_non_destructive_and_still_refuses_destructive(git_env):
    root, env = git_env
    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work, env=env)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "init", cwd=work, env=env)
    (work / "a.txt").write_text("wip\n", encoding="utf-8")

    proc_non_destructive = run_gitgo(["undo", "changes", "--yes"], cwd=work, base_env=env)
    assert proc_non_destructive.returncode == 0, proc_non_destructive.stderr
    assert (work / "a.txt").read_text(encoding="utf-8") == "v1\n"
    assert "GitGo undo-changes backup" in git("stash", "list", cwd=work, env=env)

    (work / "a.txt").write_text("danger\n", encoding="utf-8")
    proc_destructive = run_gitgo(["undo", "changes", "--permanent", "--yes"], cwd=work, base_env=env)
    assert proc_destructive.returncode == 3, proc_destructive.stderr
    assert (work / "a.txt").read_text(encoding="utf-8") == "danger\n"


def test_push_with_no_upstream_pushes_existing_commits(git_env, monkeypatch):
    root, _ = git_env
    remote = root / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = root / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "a.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "initial", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)

    monkeypatch.chdir(work)
    push_operation(
        Namespace(branch=None, message=None, new=False, select=False, allow_sensitive=False)
    )
    assert git("log", "-1", "--format=%s", "main", cwd=remote) == "initial"

