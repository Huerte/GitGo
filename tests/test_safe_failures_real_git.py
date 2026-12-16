"""Commands that cannot finish should say why, and should not leave half the work done."""
import subprocess
import sys
from pathlib import Path

import pytest

from pygitgo import main as cli
from pygitgo.utils import cli_io


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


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

    git("init", "-q", "--bare", str(tmp_path / "remote.git"))
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    Path("a.txt").write_text("base\n")
    git("add", "-A")
    git("commit", "-qm", "base")
    git("remote", "add", "origin", str(tmp_path / "remote.git"))
    git("push", "-qu", "origin", "main")
    return work


@pytest.fixture
def run(monkeypatch, capsys):
    def invoke(*argv):
        monkeypatch.setattr(sys, "argv", ["gitgo", *argv])
        code = 0
        try:
            cli.main()
        except SystemExit as e:
            code = e.code
        captured = capsys.readouterr()
        return code, captured.out + captured.err
    return invoke


@pytest.mark.parametrize("command", ["push", "sync"])
def test_no_remote_stops_before_committing(repo, run, command):
    git("remote", "remove", "origin")
    head = git("rev-parse", "HEAD")
    Path("a.txt").write_text("work in progress\n")

    code, output = run(command, "my message")

    assert code == 1
    assert "no remote" in output
    assert "gitgo link" in output
    assert git("rev-parse", "HEAD") == head
    assert git("diff", "--cached", "--name-only") == ""
    assert Path("a.txt").read_text() == "work in progress\n"


def test_sync_stops_before_committing_when_the_remote_is_unreachable(repo, run, tmp_path):
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"))
    head = git("rev-parse", "HEAD")
    Path("a.txt").write_text("work in progress\n")

    code, output = run("sync", "my message")

    assert code == 1
    assert "Could not reach 'origin'" in output
    assert git("rev-parse", "HEAD") == head


def test_sync_still_publishes_a_branch_the_remote_has_never_seen(repo, run, tmp_path):
    git("checkout", "-qb", "feature")
    Path("a.txt").write_text("feature work\n")

    code, output = run("sync", "feature work")

    assert code == 0, output
    assert git("rev-parse", "feature", cwd=tmp_path / "remote.git") == git("rev-parse", "HEAD")


def test_local_only_undo_of_a_pushed_commit_warns_about_the_next_push(repo, run):
    Path("b.txt").write_text("b\n")
    git("add", "-A")
    git("commit", "-qm", "second")
    git("push", "-q")

    code, output = run("undo", "commit", "--local-only")

    assert code == 0
    assert "still on the remote" in output
    assert "next push will be rejected" in output


def test_undo_of_an_unpushed_commit_does_not_warn(repo, run):
    Path("b.txt").write_text("b\n")
    git("add", "-A")
    git("commit", "-qm", "second")

    code, output = run("undo", "commit", "--local-only")

    assert code == 0
    assert "still on the remote" not in output


def test_a_locked_repository_is_explained(repo, run):
    Path(".git/index.lock").write_text("")
    Path("a.txt").write_text("blocked\n")

    code, output = run("push", "blocked")

    assert code == 1
    assert "Another Git command is using this repository" in output
    assert "gitgo doctor" in output
    assert "Unable to create" not in output


def test_ignore_help_explains_names_that_start_with_a_dash(repo, run):
    code, output = run("ignore", "--help")

    assert code == 0
    assert "gitgo ignore -- -notes.txt" in output
