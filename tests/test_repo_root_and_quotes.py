"""Real-git tests for subfolder/worktree staging, conflict checks, and commit message quotes."""
from argparse import Namespace
import io
import subprocess
import sys

import pytest

from pygitgo.commands.git_core import git_commit
from pygitgo.commands.push import push_operation
from pygitgo.commands.resolve import resolve_operation
from pygitgo.commands.staging import selective_stage
from pygitgo.exceptions import GitGoError


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


class FakeTTY(io.StringIO):
    def isatty(self):
        return True


def set_answer(monkeypatch, choice):
    monkeypatch.setattr(sys, "stdin", FakeTTY())
    monkeypatch.setattr("builtins.input", lambda *_: choice)


@pytest.fixture
def git_env(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".ssh").mkdir(parents=True)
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
        git("config", "--global", key, val)
    return tmp_path


def test_push_from_subfolder_commits_and_pushes_whole_repo(git_env, monkeypatch):
    remote = git_env / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = git_env / "work"
    sub = work / "sub"
    sub.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=work)
    (work / "root.txt").write_text("v1\n", encoding="utf-8")
    (sub / "nested.txt").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "init", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    git("push", "-q", "-u", "origin", "main", cwd=work)

    (work / "root.txt").write_text("v2\n", encoding="utf-8")
    (work / "new_root.txt").write_text("new\n", encoding="utf-8")
    (sub / "nested.txt").write_text("v2\n", encoding="utf-8")

    monkeypatch.chdir(sub)
    push_operation(
        Namespace(
            branch=None,
            message="update from subfolder",
            new=False,
            select=False,
            allow_sensitive=False,
        )
    )

    assert git("status", "--porcelain", cwd=work) == ""
    remote_files = set(git("ls-tree", "-r", "--name-only", "main", cwd=remote).splitlines())
    assert remote_files == {"root.txt", "new_root.txt", "sub/nested.txt"}
    assert git("show", "main:root.txt", cwd=remote) == "v2"


def test_secret_guard_from_subfolder_excludes_root_secret_and_writes_root_gitignore(git_env, monkeypatch):
    work = git_env / "work"
    sub = work / "sub"
    sub.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=work)
    (work / "app.py").write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "init", cwd=work)

    (work / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
    (sub / "private.pem").write_text("KEY\n", encoding="utf-8")
    (work / "app.py").write_text("v2\n", encoding="utf-8")
    (sub / "mod.py").write_text("ok\n", encoding="utf-8")

    monkeypatch.chdir(sub)
    set_answer(monkeypatch, "i")

    assert git_commit("safe update") is True

    committed = set(git("ls-tree", "-r", "--name-only", "HEAD", cwd=work).splitlines())
    assert ".env" not in committed
    assert "sub/private.pem" not in committed
    assert {"app.py", "sub/mod.py", ".gitignore"}.issubset(committed)
    assert not (sub / ".gitignore").exists()
    root_ignore = (work / ".gitignore").read_text(encoding="utf-8")
    assert "/.env" in root_ignore
    assert "/sub/private.pem" in root_ignore


def test_selective_stage_from_subfolder_handles_root_and_nested_paths(git_env, monkeypatch):
    work = git_env / "work"
    sub = work / "sub"
    sub.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=work)
    (work / "root.py").write_text("a\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "init", cwd=work)

    (work / "root.py").write_text("b\n", encoding="utf-8")
    (sub / "child.py").write_text("c\n", encoding="utf-8")

    monkeypatch.chdir(sub)
    selective_stage(["root.py", "sub/child.py"])

    staged = set(git("diff", "--cached", "--name-only", cwd=work).splitlines())
    assert staged == {"root.py", "sub/child.py"}


def test_resolve_from_subfolder_checks_root_markers_and_finishes_rebase(git_env, monkeypatch):
    work = git_env / "work"
    sub = work / "sub"
    sub.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=work)
    (work / "root.txt").write_text("base\n", encoding="utf-8")
    (sub / "keep.txt").write_text("ok\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "base", cwd=work)

    git("checkout", "-qb", "feature", cwd=work)
    (work / "root.txt").write_text("feature line\n", encoding="utf-8")
    git("commit", "-qam", "feature edit", cwd=work)

    git("checkout", "-q", "main", cwd=work)
    (work / "root.txt").write_text("main line\n", encoding="utf-8")
    git("commit", "-qam", "main edit", cwd=work)

    git("checkout", "-q", "feature", cwd=work)
    rebase_run = subprocess.run(
        ["git", "rebase", "main"], cwd=work, capture_output=True, text=True
    )
    assert rebase_run.returncode != 0

    monkeypatch.chdir(sub)
    with pytest.raises(GitGoError, match="Fix those files"):
        resolve_operation(Namespace(abort=False))

    (work / "root.txt").write_text("merged line\n", encoding="utf-8")
    resolve_operation(Namespace(abort=False))

    assert git("status", "--porcelain", cwd=work) == ""
    assert (work / "root.txt").read_text(encoding="utf-8") == "merged line\n"


def test_resolve_abort_works_inside_git_worktree_subfolder(git_env, monkeypatch):
    base = git_env / "base"
    base.mkdir()
    git("init", "-q", "-b", "main", cwd=base)
    (base / "doc.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A", cwd=base)
    git("commit", "-qm", "base", cwd=base)

    wt = git_env / "wt"
    git("worktree", "add", "-q", "-b", "wt-branch", str(wt), "main", cwd=base)
    (wt / "sub").mkdir()
    (wt / "doc.txt").write_text("wt edit\n", encoding="utf-8")
    git("commit", "-qam", "wt commit", cwd=wt)

    (base / "doc.txt").write_text("main edit\n", encoding="utf-8")
    git("commit", "-qam", "main commit", cwd=base)

    rebase_run = subprocess.run(
        ["git", "rebase", "main"], cwd=wt, capture_output=True, text=True
    )
    assert rebase_run.returncode != 0
    assert (wt / ".git").is_file()

    monkeypatch.chdir(wt / "sub")
    set_answer(monkeypatch, "y")
    resolve_operation(Namespace(abort=True))

    assert git("log", "-1", "--format=%s", cwd=wt) == "wt commit"
    assert (wt / "doc.txt").read_text(encoding="utf-8") == "wt edit\n"


@pytest.mark.parametrize(
    "raw_message",
    [
        '"fix" it',
        'revert "login" flow',
        "update users'",
        '"quoted title"',
        "it's working",
    ],
)
def test_commit_preserves_quotes_and_apostrophes(git_env, monkeypatch, raw_message):
    work = git_env / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "file.txt").write_text("content\n", encoding="utf-8")
    monkeypatch.chdir(work)

    assert git_commit(raw_message) is True
    assert git("log", "-1", "--format=%s", cwd=work) == raw_message

