"""`gitgo jump --sync` rebases private work and merges into branches that were already pushed."""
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
    return git("rev-parse", "HEAD", cwd=cwd)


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
    git("symbolic-ref", "HEAD", "refs/heads/main")
    (work / "b.txt").write_text("other\n", encoding="utf-8")
    commit("a.txt", "base\n", "base")
    git("remote", "add", "origin", str(tmp_path / "remote.git"))
    git("push", "-qu", "origin", "main")
    return work


def make_feature(pushed, conflicting=False):
    """A feature branch with one commit, and a main that has moved on since. Ends on main."""
    git("checkout", "-qb", "feature")
    sha = commit("a.txt" if conflicting else "login.txt", "feature\n", "add login")
    if pushed:
        git("push", "-qu", "origin", "feature")
    git("checkout", "-q", "main")
    commit("a.txt" if conflicting else "news.txt", "main\n", "main moved on")
    git("push", "-q")
    return sha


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


def is_ancestor(old, new="HEAD"):
    return subprocess.run(["git", "merge-base", "--is-ancestor", old, new]).returncode == 0


def merges():
    return int(git("rev-list", "--count", "--merges", "HEAD"))


def paused():
    markers = ("MERGE_HEAD", "rebase-merge", "rebase-apply")
    return [m for m in markers if (Path(".git") / m).exists()]


def test_pushed_branch_gets_a_merge(repo, run):
    pushed = make_feature(pushed=True)
    code, out = run("jump", "feature", "--sync")
    assert code == 0, out
    assert "already pushed" in out
    assert is_ancestor(pushed)
    assert is_ancestor("main")
    assert merges() == 1


def test_the_next_push_works(repo, run):
    make_feature(pushed=True)
    run("jump", "feature", "--sync")
    (repo / "login.txt").write_text("finished\n", encoding="utf-8")
    code, out = run("push", "finish login")
    assert code == 0, out
    assert git("rev-parse", "origin/feature") == git("rev-parse", "HEAD")


def test_private_branch_is_still_rebased(repo, run):
    private = make_feature(pushed=False)
    code, out = run("jump", "feature", "--sync")
    assert code == 0, out
    assert is_ancestor("main")
    assert not is_ancestor(private)
    assert merges() == 0


def test_partly_pushed_branch_gets_a_merge(repo, run):
    pushed = make_feature(pushed=True)
    git("checkout", "-q", "feature")
    local = commit("extra.txt", "x\n", "not pushed yet")
    git("checkout", "-q", "main")
    code, out = run("jump", "feature", "--sync")
    assert code == 0, out
    assert is_ancestor(pushed) and is_ancestor(local)


def test_pull_strategy_in_user_config_does_not_interfere(repo, run):
    make_feature(pushed=True)
    git("config", "pull.ff", "only")
    code, out = run("jump", "feature", "--sync")
    assert code == 0, out
    assert merges() == 1


def test_sync_afterwards_keeps_the_merge(repo, run):
    make_feature(pushed=True)
    run("jump", "feature", "--sync")
    merged = git("rev-parse", "HEAD")
    code, out = run("sync")
    assert code == 0, out
    assert git("rev-parse", "HEAD") == merged


@pytest.mark.parametrize("command", ["pull", "sync"])
def test_merge_survives_a_teammate_pushing(repo, run, tmp_path, command):
    make_feature(pushed=True)
    run("jump", "feature", "--sync")
    mate = str(tmp_path / "mate")
    git("clone", "-q", "-b", "feature", str(tmp_path / "remote.git"), mate)
    theirs = commit("mate.txt", "mate\n", "teammate work", cwd=mate)
    git("push", "-q", cwd=mate)
    code, out = run(command)
    assert code == 0, out
    assert is_ancestor(theirs)
    assert merges() == 1


@pytest.mark.parametrize("pushed,marker", [(True, "MERGE_HEAD"), (False, "rebase-merge")])
def test_conflict_with_a_clean_tree_waits_for_resolve(repo, run, pushed, marker):
    make_feature(pushed=pushed, conflicting=True)
    code, out = run("jump", "feature", "--sync")
    assert "gitgo resolve" in out
    assert paused() == [marker]


@pytest.mark.parametrize("pushed", [True, False])
def test_conflict_with_uncommitted_work_skips_the_sync(repo, run, pushed):
    tip = make_feature(pushed=pushed, conflicting=True)
    (repo / "b.txt").write_text("my unfinished work\n", encoding="utf-8")
    code, out = run("jump", "feature", "--sync")
    assert code == 0, out
    assert "was not synced" in out
    assert paused() == []
    assert git("branch", "--show-current") == "feature"
    assert git("rev-parse", "HEAD") == tip
    assert (repo / "b.txt").read_text(encoding="utf-8") == "my unfinished work\n"
    assert git("stash", "list") == ""


@pytest.mark.parametrize("pushed,expected,unexpected", [
    (True, "--no-rebase", "--rebase=merges"),
    (False, "--rebase=merges", "--no-rebase"),
])
def test_dry_run_shows_which_one_it_will_do(repo, run, pushed, expected, unexpected):
    make_feature(pushed=pushed)
    code, out = run("jump", "feature", "--sync", "--dry-run")
    assert code == 0, out
    assert expected in out
    assert unexpected not in out
