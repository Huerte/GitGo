"""GitGo must not report success when the work did not finish."""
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


def commit(name, content, message, cwd=None):
    (Path(cwd or ".") / name).write_text(content, encoding="utf-8")
    git("add", "-A", cwd=cwd)
    git("commit", "-qm", message, cwd=cwd)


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
    commit("a.txt", "base\n", "base")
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


@pytest.fixture
def conflicting_edit(repo, tmp_path):
    """A teammate pushed a change to the line we have edited and not committed."""
    mate = str(tmp_path / "mate")
    git("clone", "-q", "-b", "main", str(tmp_path / "remote.git"), mate)
    commit("a.txt", "teammate\n", "teammate edit", cwd=mate)
    git("push", "-q", cwd=mate)
    (repo / "a.txt").write_text("mine\n", encoding="utf-8")
    return tmp_path / "remote.git"


def test_pull_reports_conflicting_local_edits(conflicting_edit, run):
    code, out = run("pull")
    assert code == 1, out
    assert "conflict" in out.lower()
    assert "gitgo resolve" in out
    assert "Pulled latest updates" not in out


def test_sync_does_not_push_conflict_markers(conflicting_edit, run):
    remote_before = git("rev-parse", "main", cwd=conflicting_edit)
    code, out = run("sync", "my work")
    assert code == 1, out
    assert "Synced 'main'" not in out
    assert git("rev-parse", "main", cwd=conflicting_edit) == remote_before
    assert git("show", "main:a.txt", cwd=conflicting_edit) == "teammate"


def test_push_refuses_while_files_are_unmerged(conflicting_edit, run):
    run("pull")
    head = git("rev-parse", "HEAD")
    code, out = run("push", "oops")
    assert code == 1, out
    assert "unresolved conflicts" in out
    assert git("rev-parse", "HEAD") == head


def test_push_works_again_after_resolving(conflicting_edit, run):
    run("pull")
    Path("a.txt").write_text("both\n", encoding="utf-8")
    code, out = run("resolve")
    assert code == 0, out
    code, out = run("push", "combined")
    assert code == 0, out
    assert git("show", "main:a.txt", cwd=conflicting_edit) == "both"


def test_jump_reports_a_sync_that_stopped_on_a_conflict(repo, run):
    git("checkout", "-qb", "feature")
    commit("a.txt", "feature\n", "feature edit")
    git("push", "-qu", "origin", "feature")
    git("checkout", "-q", "main")
    commit("a.txt", "main\n", "main edit")
    git("push", "-q")
    code, out = run("jump", "feature", "--sync")
    assert code == 1, out
    assert "stopped on a conflict" in out


def test_selective_push_with_nothing_committed_is_not_a_push(repo, run, monkeypatch):
    (repo / "note.txt").write_text("x\n", encoding="utf-8")
    monkeypatch.setattr("pygitgo.commands.push.display_file_picker", lambda files: ["note.txt"])
    monkeypatch.setattr("pygitgo.commands.push.git_commit", lambda *a, **k: False)
    code, out = run("push", "-s", "partial")
    assert "Pushed to" not in out
    assert "in sync" not in out


def test_new_with_an_empty_folder_does_not_claim_it_pushed(repo, run, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("pygitgo.commands.new.repo_operation", lambda args, silent: "https://github.com/someone/empty-app.git")
    monkeypatch.setattr("pygitgo.commands.link.ensure_known_host", lambda host: None)
    monkeypatch.setattr("pygitgo.commands.link.check_connection", lambda **kwargs: False)
    monkeypatch.setattr("pygitgo.commands.link.add_remote_origin", lambda url: None)
    code, out = run("new", "empty-app")
    assert code == 0, out
    assert "and pushed" not in out
    assert "nothing was pushed" in out.lower()
