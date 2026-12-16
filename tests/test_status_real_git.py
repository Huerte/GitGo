"""Real-git tests for `gitgo status`."""
import subprocess
from argparse import Namespace

import pytest

from pygitgo.commands.status import status_operation
from pygitgo.exceptions import GitGoError


def git(*args, cwd=None, check=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=check, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n name = Test\n email = test@example.com\n"
        "[commit]\n gpgsign = false\n[core]\n autocrlf = false\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    return work


def commit(work, name, text):
    (work / name).write_text(text + "\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", text)


@pytest.fixture
def linked(repo, tmp_path):
    commit(repo, "f.txt", "base")
    bare = tmp_path / "remote.git"
    git("init", "-q", "--bare", str(bare))
    git("remote", "add", "origin", str(bare))
    git("push", "-qu", "origin", "main")
    return repo


@pytest.fixture
def status(capsys):
    def run():
        capsys.readouterr()
        status_operation(Namespace())
        return capsys.readouterr().out
    return run


def test_no_commits_no_remote(repo, status):
    out = status()
    assert "On branch main (no commits yet)" in out
    assert "Working tree is clean." in out
    assert "link <url>" in out


def test_clean_and_up_to_date_suggests_nothing(linked, status):
    out = status()
    assert "Up to date with origin/main, as of the last fetch." in out
    assert "Next:" not in out


def test_groups_staged_unstaged_and_untracked(linked, status):
    (linked / "staged.txt").write_text("s\n", encoding="utf-8")
    git("add", "staged.txt")
    (linked / "f.txt").write_text("edited\n", encoding="utf-8")
    (linked / "new file.txt").write_text("n\n", encoding="utf-8")
    out = status()
    assert "Staged (1)" in out and "added: staged.txt" in out
    assert "Not staged (1)" in out and "modified: f.txt" in out
    assert "Untracked (1)" in out and "new file.txt" in out
    assert "gitgo push" in out


def test_rename_shows_both_names(linked, status):
    git("mv", "f.txt", "g.txt")
    assert "renamed: f.txt -> g.txt" in status()


def test_ahead(linked, status):
    commit(linked, "f.txt", "local")
    out = status()
    assert "1 commit to push to origin/main." in out
    assert "gitgo push" in out


def test_behind(linked, status):
    commit(linked, "f.txt", "remote")
    git("push", "-q")
    git("reset", "-q", "--hard", "HEAD~1")
    out = status()
    assert "1 commit to pull from origin/main." in out
    assert "gitgo pull" in out


def test_diverged_suggests_sync(linked, status):
    commit(linked, "f.txt", "remote")
    git("push", "-q")
    git("reset", "-q", "--hard", "HEAD~1")
    commit(linked, "g.txt", "local")
    out = status()
    assert "Diverged from origin/main: 1 to push, 1 to pull." in out
    assert "gitgo sync" in out


def test_branch_without_upstream(linked, status):
    git("checkout", "-qb", "feat")
    out = status()
    assert "No upstream branch." in out
    assert "gitgo push" in out


def test_feature_branch_behind_main_is_not_told_to_pull(linked, status):
    commit(linked, "f.txt", "remote")
    git("push", "-q")
    git("checkout", "-q", "-b", "feat", "--track", "origin/main")
    git("reset", "-q", "--hard", "HEAD~1")
    out = status()
    assert "1 commit to pull from origin/main." in out
    assert "gitgo pull" not in out


def test_upstream_deleted(linked, status):
    git("update-ref", "-d", "refs/remotes/origin/main")
    assert "Upstream 'origin/main' no longer exists." in status()


def test_detached_head(linked, status):
    git("checkout", "-q", "--detach")
    out = status()
    assert "Detached HEAD at " + git("rev-parse", "HEAD")[:7] in out
    assert "switch -c" in out


@pytest.mark.parametrize("operation", ["merge", "rebase", "cherry-pick"])
def test_paused_operation_with_conflicts(repo, status, operation):
    commit(repo, "f.txt", "base")
    git("checkout", "-qb", "other")
    commit(repo, "f.txt", "other")
    git("checkout", "-q", "main")
    commit(repo, "f.txt", "main")
    git(operation, "other", check=False)
    out = status()
    assert f"A {operation} is paused." in out
    assert "Conflicts (1)" in out
    assert "resolve --abort" in out


def test_stash_conflict_does_not_offer_abort(repo, status):
    commit(repo, "f.txt", "base")
    (repo / "f.txt").write_text("stashed\n", encoding="utf-8")
    git("stash")
    commit(repo, "f.txt", "newer")
    git("stash", "pop", check=False)
    out = status()
    assert "Conflicts from applying a stash." in out
    assert "1 saved state." in out
    assert "--abort" not in out


def test_long_lists_are_capped(linked, status):
    for i in range(13):
        (linked / f"file{i:02}.txt").write_text("x", encoding="utf-8")
    out = status()
    assert "Untracked (13)" in out
    assert "... and 3 more" in out


def test_output_survives_quiet(linked, status, monkeypatch):
    from pygitgo.utils import cli_io
    monkeypatch.setattr(cli_io, "_QUIET", True)
    assert "On branch main" in status()


def test_changes_nothing(linked, status):
    (linked / "f.txt").write_text("edited\n", encoding="utf-8")
    index = (linked / ".git" / "index").read_bytes()
    head = git("rev-parse", "HEAD")
    status()
    assert (linked / ".git" / "index").read_bytes() == index
    assert git("rev-parse", "HEAD") == head


def test_outside_a_repository(tmp_path, monkeypatch):
    outside = tmp_path / "plain"
    outside.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    monkeypatch.chdir(outside)
    with pytest.raises(GitGoError, match="Not inside a git repository"):
        status_operation(Namespace())
