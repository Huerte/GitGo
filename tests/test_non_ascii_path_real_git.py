"""A repository whose path has non-ASCII characters, such as a Windows user folder 'José'."""
import subprocess
import sys
from pathlib import Path

import pytest

from pygitgo import main as cli
from pygitgo.utils import cli_io, executor
from pygitgo.utils.repo_context import repo_context


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True
    ).stdout.decode("utf-8").strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n name = Test\n email = test@example.com\n"
        "[commit]\n gpgsign = false\n[core]\n autocrlf = false\n"
        "[init]\n defaultBranch = main\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setattr(cli, "ensure_first_run_setup", lambda: None)
    monkeypatch.setattr(cli, "check_for_updates_background", lambda v: None)
    monkeypatch.setattr(cli, "cached_update_notice", lambda v: None)
    for name in ("_QUIET", "_VERBOSE", "_ASSUME_YES", "_SHOW_GIT", "_DRY_RUN"):
        monkeypatch.setattr(cli_io, name, False)

    parent = tmp_path / "José café"
    parent.mkdir()
    git("init", "-q", "--bare", str(parent / "remote.git"))
    work = parent / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    (work / "a.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base")
    git("remote", "add", "origin", str(parent / "remote.git"))
    git("push", "-qu", "origin", "main")
    return work


def run(monkeypatch, *argv, answers=()):
    queue = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(queue))
    monkeypatch.setattr(sys, "argv", ["gitgo", *argv])
    try:
        cli.main()
    except SystemExit as e:
        return e.code
    return 0


def test_git_output_is_decoded_as_utf8_whatever_the_locale(repo):
    context = repo_context()
    assert context.toplevel == repo
    assert context.git_dir == repo / ".git"
    assert executor.GIT_OUTPUT["encoding"] == "utf-8"


def test_push_ignoring_a_secret_writes_the_root_gitignore(repo, monkeypatch):
    (repo / ".env").write_text("KEY=1\n", encoding="utf-8")
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")

    assert run(monkeypatch, "push", "secret nearby", answers=["i"]) == 0

    assert "/.env" in (repo / ".gitignore").read_text(encoding="utf-8")
    assert ".env" not in git("ls-tree", "-r", "--name-only", "HEAD").split()
    assert sorted(p.name for p in repo.parent.parent.iterdir()) == ["José café", "gitconfig"]


def test_history_is_kept_inside_the_repository(repo, monkeypatch):
    (repo / "a.txt").write_text("changed\n", encoding="utf-8")
    assert run(monkeypatch, "push", "second") == 0
    assert (repo / ".git" / "gitgo" / "history.jsonl").is_file()
    assert sorted(p.name for p in repo.parent.parent.iterdir()) == ["José café", "gitconfig"]


def test_ignore_writes_into_the_repository(repo, monkeypatch):
    assert run(monkeypatch, "ignore", "*.log") == 0
    assert "*.log" in (repo / ".gitignore").read_text(encoding="utf-8")
