"""Bare `gitgo jump` opens a branch picker. A failed jump must give local changes back."""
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
    monkeypatch.setattr(cli_io, "has_terminal", lambda secret=False: True)

    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    (work / "a.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base")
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
def menu(monkeypatch):
    """Replace the curses menu. Records what was offered and picks the option starting with `choose`."""
    class Menu:
        choose = "Cancel"
        offered = None
        title = None

        def __call__(self, options, title, **kwargs):
            self.offered, self.title = list(options), title
            index = next(i for i, o in enumerate(options) if o.split()[0] == self.choose)
            return options[index], index

    fake = Menu()
    monkeypatch.setattr("pick.pick", fake)
    return fake


def names(menu):
    return [option.split()[0] for option in menu.offered]


def current():
    return git("symbolic-ref", "--short", "HEAD")


def test_picking_a_branch_switches_to_it(repo, run, menu):
    git("branch", "feature")
    menu.choose = "feature"
    code, out = run("jump")
    assert code == 0, out
    assert current() == "feature"


def test_current_branch_is_not_offered(repo, run, menu):
    git("branch", "feature")
    run("jump")
    assert names(menu) == ["feature", "Cancel"]
    assert "main" in menu.title


def test_most_recent_branch_is_first(repo, run, menu, monkeypatch):
    for name, date in (("older", "2020-01-01T00:00:00"), ("newer", "2024-01-01T00:00:00")):
        git("checkout", "-qb", name, "main")
        monkeypatch.setenv("GIT_COMMITTER_DATE", date)
        git("commit", "-q", "--allow-empty", "-m", name)
    monkeypatch.delenv("GIT_COMMITTER_DATE")
    git("checkout", "-q", "main")
    run("jump")
    listed = names(menu)
    assert listed.index("newer") < listed.index("older")


def test_cancel_changes_nothing(repo, run, menu):
    git("branch", "feature")
    (repo / "a.txt").write_text("unfinished\n", encoding="utf-8")
    code, out = run("jump")
    assert code == 0, out
    assert "Jump canceled" in out
    assert current() == "main"
    assert (repo / "a.txt").read_text(encoding="utf-8") == "unfinished\n"
    assert git("stash", "list") == ""


def test_changes_come_along(repo, run, menu):
    git("branch", "feature")
    (repo / "a.txt").write_text("unfinished\n", encoding="utf-8")
    menu.choose = "feature"
    code, out = run("jump")
    assert code == 0, out
    assert current() == "feature"
    assert (repo / "a.txt").read_text(encoding="utf-8") == "unfinished\n"


def test_remote_only_branch_is_offered_once_and_can_be_picked(repo, run, menu, tmp_path):
    bare = tmp_path / "remote.git"
    git("init", "-q", "--bare", str(bare))
    git("remote", "add", "origin", str(bare))
    git("push", "-qu", "origin", "main")
    git("branch", "shared")
    git("push", "-q", "origin", "shared", "shared:refs/heads/theirs")
    git("fetch", "-q")
    menu.choose = "theirs"
    code, out = run("jump")
    assert sorted(names(menu)) == ["Cancel", "shared", "theirs"]
    assert code == 0, out
    assert current() == "theirs"


def test_branch_open_in_another_worktree_is_not_offered(repo, run, menu, tmp_path):
    git("branch", "feature")
    git("branch", "busy")
    git("worktree", "add", "-q", str(tmp_path / "other"), "busy")
    run("jump")
    assert names(menu) == ["feature", "Cancel"]
    assert "1 more open in another folder" in menu.title


def test_no_other_branches(repo, run, menu):
    code, out = run("jump")
    assert code == 0, out
    assert "no other branches" in out
    assert menu.offered is None


def test_without_a_terminal_it_asks_for_a_name(repo, run, menu, monkeypatch):
    monkeypatch.setattr(cli_io, "has_terminal", lambda secret=False: False)
    code, out = run("jump")
    assert code == 3
    assert "gitgo jump <branch>" in out
    assert menu.offered is None


def test_dry_run_needs_a_branch_name(repo, run, menu):
    code, out = run("jump", "--dry-run")
    assert code == 1
    assert "Name the branch" in out


def test_failed_switch_gives_the_changes_back(repo, run, tmp_path):
    git("branch", "busy")
    git("worktree", "add", "-q", str(tmp_path / "other"), "busy")
    (repo / "a.txt").write_text("unfinished\n", encoding="utf-8")
    (repo / "new.txt").write_text("untracked\n", encoding="utf-8")

    code, out = run("jump", "busy")

    assert code == 1
    assert "Could not switch to 'busy'" in out
    assert current() == "main"
    assert (repo / "a.txt").read_text(encoding="utf-8") == "unfinished\n"
    assert (repo / "new.txt").read_text(encoding="utf-8") == "untracked\n"
    assert git("stash", "list") == ""


def test_failed_branch_creation_gives_the_changes_back(repo, run, monkeypatch):
    monkeypatch.setattr("pygitgo.commands.jump.confirm", lambda *a, **k: True)
    monkeypatch.setattr("pygitgo.commands.git_branch.confirm", lambda *a, **k: False)
    (repo / "a.txt").write_text("unfinished\n", encoding="utf-8")

    code, out = run("jump", "bad..name")

    assert code == 1
    assert current() == "main"
    assert (repo / "a.txt").read_text(encoding="utf-8") == "unfinished\n"
    assert git("stash", "list") == ""
