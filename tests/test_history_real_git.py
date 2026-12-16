"""Real-git tests for `gitgo history` and bare `gitgo undo`, run through main()."""
import subprocess
import sys

import pytest

from pygitgo import main as cli
from pygitgo.commands import history, undo
from pygitgo.utils import cli_io, journal


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def env(tmp_path, monkeypatch):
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
    for name in ("_QUIET", "_VERBOSE", "_ASSUME_YES"):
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
        return code, captured.out + captured.err
    return invoke


@pytest.fixture
def yes(monkeypatch):
    for module in (history, undo):
        monkeypatch.setattr(module, "confirm", lambda *a, **k: True)


def push_change(work, run, text):
    (work / "f.txt").write_text(text + "\n", encoding="utf-8")
    code, out = run("push", "main", text)
    assert code == 0, out


def test_empty_history(env, run):
    code, out = run("history")
    assert code == 0
    assert "No GitGo actions recorded" in out


def test_read_only_commands_are_not_recorded(env, run):
    run("status")
    run("log")
    run("tag")
    assert journal.load(str(env[0] / ".git")) == []


def test_history_lists_a_push_and_what_undo_would_do(env, run):
    push_change(env[0], run, "first")
    code, out = run("history")
    assert code == 0
    assert "gitgo push main first" in out
    assert "here and on the remote" in out


def test_undo_reverses_a_push(env, run, yes):
    work, bare = env
    base = git("rev-parse", "HEAD")
    push_change(work, run, "first")

    code, out = run("undo")

    assert code == 0, out
    assert git("rev-parse", "HEAD") == base
    assert git("rev-parse", "main", cwd=bare) == base
    assert (work / "f.txt").read_text(encoding="utf-8") == "first\n"
    assert "(undone)" in run("history")[1]


def test_undo_walks_back_one_push_at_a_time(env, run, yes):
    work, bare = env
    base = git("rev-parse", "HEAD")
    push_change(work, run, "first")
    first = git("rev-parse", "HEAD")
    push_change(work, run, "second")

    assert run("undo")[0] == 0
    assert git("rev-parse", "main", cwd=bare) == first
    git("reset", "-q", "--hard")
    assert run("undo")[0] == 0
    assert git("rev-parse", "main", cwd=bare) == base


def test_declining_changes_nothing(env, run, monkeypatch):
    work, bare = env
    push_change(work, run, "first")
    head = git("rev-parse", "HEAD")
    monkeypatch.setattr(undo, "confirm", lambda *a, **k: False)

    code, out = run("undo")

    assert code == 0, out
    assert git("rev-parse", "main", cwd=bare) == head
    assert "(undone)" not in run("history")[1]


def test_yes_flag_does_not_authorize_a_force_push(env, run, monkeypatch):
    work, bare = env
    push_change(work, run, "first")
    head = git("rev-parse", "HEAD")
    monkeypatch.setattr(cli_io, "has_terminal", lambda secret=False: False)

    code, out = run("undo", "--yes")

    assert code == 3, out
    assert git("rev-parse", "main", cwd=bare) == head


def test_commit_whose_push_failed_is_undone_locally(env, run, yes, tmp_path):
    work, bare = env
    base = git("rev-parse", "HEAD")
    git("config", "remote.origin.pushurl", str(tmp_path / "unreachable.git"))
    (work / "f.txt").write_text("offline\n", encoding="utf-8")
    assert run("push", "main", "offline")[0] == 1
    assert git("rev-parse", "HEAD") != base

    code, out = run("undo")

    assert code == 0, out
    assert "It was not pushed" in out
    assert git("rev-parse", "HEAD") == base
    assert git("rev-parse", "main", cwd=bare) == base


def test_refuses_after_a_commit_made_outside_gitgo(env, run, yes):
    work, bare = env
    push_change(work, run, "first")
    pushed = git("rev-parse", "HEAD")
    (work / "other.txt").write_text("x\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "made with plain git")
    head = git("rev-parse", "HEAD")

    code, out = run("undo")

    assert code == 1
    assert "has changed since" in out
    assert git("rev-parse", "HEAD") == head
    assert git("rev-parse", "main", cwd=bare) == pushed


def test_sync_that_pulled_someone_elses_commit_is_never_undone(env, run, yes, tmp_path):
    work, bare = env
    other = tmp_path / "teammate"
    git("clone", "-q", "-b", "main", str(bare), str(other))
    (other / "theirs.txt").write_text("theirs\n", encoding="utf-8")
    git("add", "-A", cwd=other)
    git("commit", "-qm", "teammate work", cwd=other)
    git("push", "-q", cwd=other)
    theirs = git("rev-parse", "HEAD", cwd=other)

    code, out = run("sync")
    assert code == 0, out
    assert git("rev-parse", "HEAD") == theirs

    code, out = run("undo")

    assert code == 1
    assert "cannot undo automatically" in out
    assert git("rev-parse", "main", cwd=bare) == theirs


def test_does_not_skip_past_an_action_it_cannot_undo(env, run, yes):
    work, bare = env
    push_change(work, run, "first")
    head = git("rev-parse", "HEAD")
    assert run("tag", "v1")[0] == 0

    code, out = run("undo")

    assert code == 1
    assert "gitgo tag v1" in out
    assert git("rev-parse", "main", cwd=bare) == head


def test_undo_reverses_a_pull(env, run, monkeypatch, tmp_path):
    work, bare = env
    base = git("rev-parse", "HEAD")
    other = tmp_path / "teammate"
    git("clone", "-q", "-b", "main", str(bare), str(other))
    (other / "theirs.txt").write_text("theirs\n", encoding="utf-8")
    git("add", "-A", cwd=other)
    git("commit", "-qm", "teammate work", cwd=other)
    git("push", "-q", cwd=other)
    assert run("pull")[0] == 0
    monkeypatch.setattr(cli_io, "confirm", lambda *a, **k: True)

    code, out = run("undo")

    assert code == 0, out
    assert git("rev-parse", "HEAD") == base


def test_undo_reverses_a_jump(env, run, yes):
    git("branch", "feature")
    assert run("jump", "feature")[0] == 0

    code, out = run("undo")

    assert code == 0, out
    assert git("symbolic-ref", "--short", "HEAD") == "main"


def test_jump_back_by_hand_counts_as_already_undone(env, run):
    git("branch", "feature")
    assert run("jump", "feature")[0] == 0
    git("checkout", "-q", "main")

    code, out = run("undo")

    assert code == 1
    assert "nothing to undo" in out


def test_refuses_while_a_merge_is_paused(env, run, yes):
    work, _ = env
    push_change(work, run, "first")
    git("checkout", "-qb", "other", "HEAD~1")
    (work / "f.txt").write_text("conflicting\n", encoding="utf-8")
    git("commit", "-qam", "conflicting")
    git("checkout", "-q", "main")
    subprocess.run(["git", "merge", "other"], capture_output=True)

    code, out = run("undo")

    assert code == 1
    assert "middle of resolving conflicts" in out


def test_flags_without_an_action_are_rejected(env, run):
    code, out = run("undo", "--permanent")
    assert code == 2
    assert "need an action" in out


def test_credentials_in_a_url_are_not_recorded():
    line = journal.describe_argv(["link", "https://someone:s3cret@github.com/a/b.git"])
    assert line == "gitgo link https://github.com/a/b.git"


def test_a_broken_journal_does_not_break_commands(env, run):
    work, bare = env
    path = work / ".git" / "gitgo"
    path.mkdir()
    (path / "history.jsonl").write_text("not json\n{}\n", encoding="utf-8")
    push_change(work, run, "first")
    assert git("rev-parse", "main", cwd=bare) == git("rev-parse", "HEAD")


def _entry(command, before, after):
    base = {"branch": "main", "head": "a", "parent": None, "remote": "a", "has_origin": True}
    return {"command": command, "before": {**base, **before}, "after": {**base, **after}}


@pytest.mark.parametrize(
    "entry,expected",
    [
        (_entry("push", {}, {"head": "b", "parent": "a", "remote": "b"}), "push"),
        (_entry("push", {}, {"head": "b", "parent": "a", "remote": "a"}), "commit"),
        (_entry("push", {}, {"head": "c", "parent": "b", "remote": "c"}), None),
        (_entry("push", {}, {"branch": "feat", "head": "b", "parent": "a", "remote": "b"}), None),
        (_entry("push", {"remote": "z"}, {"remote": "a"}), None),
        (_entry("sync", {}, {"head": "b", "parent": "a", "remote": "b"}), None),
        (_entry("pull", {}, {"head": "b"}), "pull"),
        (_entry("jump", {}, {"branch": "feat"}), "jump"),
        (_entry("jump", {"branch": None}, {"branch": "feat"}), None),
        (_entry("link", {"has_origin": False}, {}), "link"),
        (_entry("link", {}, {}), None),
        (_entry("tag", {}, {}), None),
    ],
)
def test_classify(entry, expected):
    assert history.classify(entry) == expected
