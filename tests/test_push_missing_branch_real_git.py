"""`gitgo push <branch> <message>` must not commit anything if <branch> does not exist."""
import subprocess
import sys

import pytest

from pygitgo import main as cli
from pygitgo.utils import cli_io


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def empty_repo(tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n name = Test\n email = test@example.com\n"
        "[commit]\n gpgsign = false\n[core]\n autocrlf = false\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setattr(cli, "ensure_first_run_setup", lambda: None)
    monkeypatch.setattr(cli, "check_for_updates_background", lambda v: None)
    monkeypatch.setattr(cli, "cached_update_notice", lambda v: None)
    monkeypatch.setattr("pygitgo.commands.git_core._get_signing_flags", lambda: [])
    monkeypatch.setattr("pygitgo.commands.git_core.sanitize_signing_config", lambda: None)
    for name in ("_QUIET", "_VERBOSE", "_ASSUME_YES", "_SHOW_GIT", "_DRY_RUN"):
        monkeypatch.setattr(cli_io, name, False)

    bare = tmp_path / "remote.git"
    git("init", "-q", "--bare", str(bare))
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    git("remote", "add", "origin", str(bare))
    (work / "f.txt").write_text("base\n", encoding="utf-8")
    return work, bare


@pytest.fixture
def repo(empty_repo):
    work, bare = empty_repo
    git("add", "-A")
    git("commit", "-qm", "base")
    git("push", "-qu", "origin", "main")
    (work / "f.txt").write_text("work in progress\n", encoding="utf-8")
    return work, bare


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


def state(bare):
    return (
        git("rev-parse", "HEAD"),
        git("symbolic-ref", "--short", "HEAD"),
        git("diff", "--cached", "--name-only"),
        git("diff", "--name-only"),
        git("for-each-ref", cwd=bare),
    )


def test_missing_branch_changes_nothing(repo, run):
    _, bare = repo
    before = state(bare)

    code, out = run("push", "no-such-branch", "some message")

    assert code == 1
    assert "Branch 'no-such-branch' does not exist" in out
    assert "Nothing was committed or pushed" in out
    assert "--new" in out
    assert state(bare) == before


def test_typo_suggests_the_close_branch(repo, run):
    git("branch", "feature")
    _, bare = repo
    before = state(bare)

    code, out = run("push", "featre", "some message")

    assert code == 1
    assert "Did you mean 'feature'?" in out
    assert state(bare) == before


def test_select_is_refused_before_the_file_picker_opens(repo, run, monkeypatch):
    monkeypatch.setattr(
        "pygitgo.commands.push.display_file_picker", lambda files: pytest.fail("picker opened")
    )
    _, bare = repo
    before = state(bare)

    code, out = run("push", "no-such-branch", "some message", "--select")

    assert code == 1
    assert "does not exist" in out
    assert state(bare) == before


def test_new_still_creates_the_branch(repo, run):
    _, bare = repo
    code, out = run("push", "topic", "start topic", "--new")
    assert code == 0, out
    assert git("rev-parse", "topic", cwd=bare) == git("rev-parse", "HEAD")


def test_current_branch_still_pushes(repo, run):
    _, bare = repo
    code, out = run("push", "main", "a fix")
    assert code == 0, out
    assert git("rev-parse", "main", cwd=bare) == git("rev-parse", "HEAD")


def test_first_commit_on_an_unborn_branch_still_works(empty_repo, run):
    _, bare = empty_repo
    code, out = run("push", "main", "first commit")
    assert code == 0, out
    assert git("rev-parse", "main", cwd=bare) == git("rev-parse", "HEAD")


def test_dry_run_allows_the_first_commit_on_an_unborn_branch(empty_repo, run):
    code, out = run("push", "main", "first commit", "--dry-run")
    assert code == 0, out
    assert 'git commit -m "first commit"' in out
