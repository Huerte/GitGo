"""--dry-run must change nothing, and must predict what the real command runs."""
import subprocess
import sys

import pytest

from pygitgo import main as cli
from pygitgo.exceptions import GitGoError
from pygitgo.utils import cli_io, executor
from pygitgo.utils.git_commands import format_command, is_read_only


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def env(tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n name = Test\n email = test@example.com\n"
        "[commit]\n gpgsign = false\n[core]\n autocrlf = false\n"
        # Background maintenance creates and removes lock files on its own schedule,
        # which looks like the dry run changed the repository.
        "[maintenance]\n auto = false\n[gc]\n auto = 0\n",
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
    (work / "f.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base")
    git("remote", "add", "origin", str(bare))
    git("push", "-qu", "origin", "main")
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
        return code, captured.out, captured.err
    return invoke


def everything(*roots):
    """Every file under the given folders, .git included, with its contents."""
    return {
        str(p): p.read_bytes() for root in roots for p in root.rglob("*") if p.is_file()
    }


def planned(out):
    steps = []
    for line in out.splitlines():
        number, dot, rest = line.strip().partition(". ")
        if dot and number.isdigit() and rest.startswith("git "):
            steps.append(rest)
    return steps


def executed(err):
    return [line[2:] for line in err.splitlines() if line.startswith("$ git ")]


def dirty(work):
    (work / "f.txt").write_text("edited\n", encoding="utf-8")


def ahead(work):
    dirty(work)
    git("commit", "-qam", "local")


def with_feature(work):
    git("branch", "feature")


def dirty_with_feature(work):
    git("branch", "feature")
    dirty(work)


@pytest.mark.parametrize(
    "setup,argv",
    [
        (dirty, ["push"]),
        (dirty, ["push", "fix the login"]),
        (dirty, ["push", "main", "fix"]),
        (dirty, ["push", "topic", "start topic", "--new"]),
        (ahead, ["push"]),
        (dirty, ["sync", "work"]),
        (ahead, ["sync"]),
        (lambda w: None, ["pull"]),
        (with_feature, ["jump", "feature"]),
        (dirty_with_feature, ["jump", "feature"]),
    ],
    ids=["push", "push-message", "push-branch", "push-new", "push-ahead",
         "sync", "sync-ahead", "pull", "jump", "jump-dirty"],
)
def test_plan_matches_the_real_command(env, run, setup, argv):
    work, bare = env
    setup(work)

    before = everything(work, bare)
    code, out, err = run(*argv, "--dry-run")
    assert code == 0, out + err
    assert everything(work, bare) == before
    plan = planned(out)
    assert plan, out

    code, out, err = run(*argv, "--show-git")
    assert code == 0, out + err
    assert executed(err) == plan


def test_nothing_to_do(env, run):
    code, out, err = run("push", "--dry-run")
    assert code == 0
    assert "nothing to commit or push" in out


def test_secret_files_are_reported(env, run):
    work, bare = env
    (work / ".env").write_text("TOKEN=fake\n", encoding="utf-8")
    before = everything(work, bare)
    code, out, err = run("push", "--dry-run")
    assert code == 1
    assert "look like secrets" in out + err
    assert everything(work, bare) == before


@pytest.mark.parametrize(
    "argv",
    [["undo", "changes"], ["link", "https://example.invalid/a.git"], ["ignore", "*.txt"], ["tag", "v1"], ["state", "save"]],
)
def test_unsupported_commands_are_rejected_before_they_run(env, run, argv):
    work, bare = env
    dirty(work)
    before = everything(work, bare)
    code, out, err = run("--dry-run", *argv)
    assert code == 2
    assert "Nothing was run" in err
    assert everything(work, bare) == before


def test_executor_refuses_to_change_anything_during_a_dry_run(env, monkeypatch):
    monkeypatch.setattr(cli_io, "_DRY_RUN", True)
    head = git("rev-parse", "HEAD")
    with pytest.raises(GitGoError, match="during a dry run"):
        executor.run_command(["git", "commit", "--allow-empty", "-m", "no"])
    assert git("rev-parse", "HEAD") == head


def test_show_git_is_off_by_default(env, run):
    dirty(env[0])
    code, out, err = run("push")
    assert code == 0
    assert executed(err) == []


@pytest.mark.parametrize(
    "command",
    ["git status --porcelain", "git rev-parse HEAD", "git config --global gitgo.key",
     "git config --get user.name", "git branch --show-current", "git branch -r --list origin/x",
     "git remote", "git remote get-url origin", "git stash list", "git tag",
     "git symbolic-ref --quiet --short HEAD", "git --no-optional-locks status"],
)
def test_read_only_commands(command):
    assert is_read_only(command.split())


@pytest.mark.parametrize(
    "command",
    ["git add -A", "git commit -m x", "git push", "git pull", "git fetch", "git checkout main",
     "git reset --hard", "git clean -fd", "git stash", "git stash push", "git stash drop",
     "git branch topic", "git branch -D topic", "git tag v1", "git config user.name Bob",
     "git config --unset user.name", "git remote add origin x", "git symbolic-ref HEAD refs/heads/x",
     "git -c user.name=x commit -m y", "git some-future-command", "rm -rf x"],
)
def test_everything_else_counts_as_a_change(command):
    assert not is_read_only(command.split())


def test_displayed_commands_hide_credentials():
    line = format_command(["git", "remote", "add", "origin", "https://me:s3cret@github.com/a/b.git"])
    assert line == "git remote add origin https://github.com/a/b.git"
