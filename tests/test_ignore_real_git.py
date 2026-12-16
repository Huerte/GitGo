"""Real-git tests for `gitgo ignore`."""
import subprocess
from argparse import Namespace

import pytest

from pygitgo.commands import git_core, ignore
from pygitgo.exceptions import GitGoError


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
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    return work


def commit(work, *names):
    for name in names:
        path = work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name + "\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "add files")


def run(*patterns):
    ignore.ignore_operation(Namespace(patterns=list(patterns)))


def answer(monkeypatch, value):
    monkeypatch.setattr(ignore, "confirm", lambda *a, **k: value)


def test_creates_gitignore(repo):
    run("*.log", "dist/")
    assert (repo / ".gitignore").read_bytes() == b"*.log\ndist/\n"


def test_does_not_duplicate(repo):
    run("*.log")
    run("*.log", "*.log")
    assert (repo / ".gitignore").read_bytes() == b"*.log\n"


def test_keeps_crlf_and_adds_missing_newline(repo):
    (repo / ".gitignore").write_bytes(b"a\r\nb")
    run("c")
    assert (repo / ".gitignore").read_bytes() == b"a\r\nb\r\nc\r\n"


def test_path_from_a_subfolder_is_anchored_at_the_root(repo, monkeypatch):
    (repo / "web" / "out").mkdir(parents=True)
    monkeypatch.chdir(repo / "web")
    run("./out")
    assert (repo / ".gitignore").read_text() == "/web/out/\n"
    assert not (repo / "web" / ".gitignore").exists()


def test_existing_name_with_brackets_is_escaped(repo, monkeypatch):
    commit(repo, "[id].txt", "i.txt")
    answer(monkeypatch, True)
    run("[id].txt")
    assert git("ls-files").split() == ["i.txt"]


def test_tracked_file_is_untracked_and_kept_on_disk(repo, monkeypatch):
    commit(repo, "keep.txt", "debug.log", "logs/old.log")
    answer(monkeypatch, True)
    run("*.log")
    assert git("ls-files").split() == ["keep.txt"]
    assert (repo / "debug.log").exists()
    assert (repo / "logs" / "old.log").exists()


def test_declining_leaves_files_tracked(repo, monkeypatch):
    commit(repo, "debug.log")
    answer(monkeypatch, False)
    run("*.log")
    assert git("ls-files") == "debug.log"


def test_negation_never_untracks(repo, monkeypatch):
    commit(repo, "keep.log")
    monkeypatch.setattr(ignore, "confirm", lambda *a, **k: pytest.fail("should not ask"))
    run("!keep.log.bak")
    assert git("ls-files") == "keep.log"


@pytest.mark.parametrize("argument", [".", "../elsewhere/x", ".git", ".git/config"])
def test_rejects_unsafe_targets(repo, argument):
    with pytest.raises(GitGoError):
        run(argument)
    assert not (repo / ".gitignore").exists()


def test_ignoring_env_then_committing_removes_it_without_tripping_the_guard(repo, monkeypatch):
    commit(repo, "app.py", ".env")
    answer(monkeypatch, True)
    run(".env")

    monkeypatch.setattr(git_core, "_get_signing_flags", lambda: [])
    monkeypatch.setattr(git_core, "sanitize_signing_config", lambda: None)
    monkeypatch.setattr(git_core, "has_terminal", lambda: False)
    assert git_core.git_commit("chore: stop tracking .env") is True

    assert sorted(git("ls-files").split()) == [".gitignore", "app.py"]
    assert (repo / ".env").exists()


def test_guard_still_blocks_a_secret_that_would_be_re_added(repo, monkeypatch):
    commit(repo, "app.py", ".env")
    git("rm", "--cached", "-q", ".env")
    monkeypatch.setattr(git_core, "sanitize_signing_config", lambda: None)
    monkeypatch.setattr(git_core, "has_terminal", lambda: False)
    with pytest.raises(GitGoError, match="look like secrets"):
        git_core.git_commit("oops")
