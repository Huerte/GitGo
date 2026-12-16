"""Real-git tests for `gitgo undo link` safety checks."""
import io
import subprocess
import sys

import pytest

from pygitgo.commands.undo import undo_link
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


def test_undo_link_reverses_fresh_unpushed_link(git_env, monkeypatch):
    remote = git_env / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = git_env / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "app.py").write_text("print('hi')\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "Initial commit", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    monkeypatch.chdir(work)
    set_answer(monkeypatch, "y")

    assert undo_link() is True

    assert git("remote", cwd=work) == ""
    head_check = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"], cwd=work, capture_output=True, text=True
    )
    assert head_check.returncode != 0
    assert git("diff", "--cached", "--name-only", cwd=work) == "app.py"
    assert (work / "app.py").read_text(encoding="utf-8") == "print('hi')\n"


def test_undo_link_declined_changes_nothing(git_env, monkeypatch):
    remote = git_env / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = git_env / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "app.py").write_text("print(1)\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "Initial commit", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    before_head = git("rev-parse", "HEAD", cwd=work)
    monkeypatch.chdir(work)
    set_answer(monkeypatch, "n")

    assert undo_link() is False
    assert git("remote", "get-url", "origin", cwd=work) == str(remote)
    assert git("rev-parse", "HEAD", cwd=work) == before_head


def test_undo_link_refuses_multi_commit_pushed_repo(git_env, monkeypatch):
    remote = git_env / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = git_env / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "a.txt").write_text("one\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "first", cwd=work)
    (work / "b.txt").write_text("two\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "second", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    git("push", "-q", "-u", "origin", "main", cwd=work)
    before_head = git("rev-parse", "HEAD", cwd=work)
    monkeypatch.chdir(work)
    set_answer(monkeypatch, "y")

    with pytest.raises(GitGoError, match="2 commits"):
        undo_link()

    assert git("remote", "get-url", "origin", cwd=work) == str(remote)
    assert git("rev-parse", "HEAD", cwd=work) == before_head


def test_undo_link_after_push_removes_remote_and_keeps_commit(git_env, monkeypatch):
    remote = git_env / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = git_env / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    (work / "a.txt").write_text("one\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "first", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    git("push", "-q", "-u", "origin", "main", cwd=work)
    before_head = git("rev-parse", "HEAD", cwd=work)
    monkeypatch.chdir(work)
    set_answer(monkeypatch, "y")

    assert undo_link() is True

    assert git("remote", cwd=work) == ""
    assert git("rev-parse", "HEAD", cwd=work) == before_head
    assert git("rev-parse", "main", cwd=remote) == before_head


def test_selective_stage_treats_brackets_literally(git_env, monkeypatch):
    from pygitgo.commands.staging import selective_stage

    work = git_env / "work"
    (work / "app").mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=work)
    for name in ("[id].txt", "i.txt"):
        (work / "app" / name).write_text("v1\n", encoding="utf-8")
    git("add", "-A", cwd=work)
    git("commit", "-qm", "first", cwd=work)
    for name in ("[id].txt", "i.txt"):
        (work / "app" / name).write_text("v2\n", encoding="utf-8")
    monkeypatch.chdir(work)

    selective_stage(["app/[id].txt"])

    assert git("diff", "--cached", "--name-only", cwd=work) == "app/[id].txt"


def test_undo_link_unborn_repo_removes_remote(git_env, monkeypatch):
    remote = git_env / "remote.git"
    git("init", "--bare", "-q", str(remote))

    work = git_env / "work"
    work.mkdir()
    git("init", "-q", "-b", "main", cwd=work)
    git("remote", "add", "origin", str(remote), cwd=work)
    monkeypatch.chdir(work)
    set_answer(monkeypatch, "y")

    assert undo_link() is True
    assert git("remote", cwd=work) == ""

