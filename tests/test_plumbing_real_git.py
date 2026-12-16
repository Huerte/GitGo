"""Real-git tests for paused operations, remote lookup and interrupt cleanup."""
import subprocess
from argparse import Namespace

import pytest

from pygitgo.commands import git_core, jump, pull, resolve
from pygitgo.exceptions import GitGoError
from pygitgo.utils import executor
from pygitgo.utils.repo_context import push_remote_for, remote_for, repo_context


def git(*args, cwd=None, check=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=check, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n name = Test\n email = test@example.com\n"
        "[init]\n defaultBranch = main\n[commit]\n gpgsign = false\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    git("init", "-q")
    git("symbolic-ref", "HEAD", "refs/heads/main")
    (work / "f.txt").write_text("base\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base")
    return work


def diverge(work):
    """Leave 'main' and 'other' with conflicting edits to f.txt. Ends on main."""
    git("checkout", "-qb", "other")
    (work / "f.txt").write_text("other\n", encoding="utf-8")
    git("commit", "-qam", "other")
    git("checkout", "-q", "main")
    (work / "f.txt").write_text("main\n", encoding="utf-8")
    git("commit", "-qam", "main")


def test_nothing_paused(repo):
    assert git_core.paused_operation() is None


@pytest.mark.parametrize("operation", ["merge", "cherry-pick"])
def test_resolve_finishes_paused_operation(repo, operation):
    diverge(repo)
    git(operation, "other", check=False)
    assert git_core.paused_operation() == operation

    (repo / "f.txt").write_text("both\n", encoding="utf-8")
    resolve.resolve_operation(Namespace(abort=False))

    assert git_core.paused_operation() is None
    assert git("show", "HEAD:f.txt") == "both"


def test_resolve_finishes_paused_revert(repo):
    for text in ("second", "third"):
        (repo / "f.txt").write_text(text + "\n", encoding="utf-8")
        git("commit", "-qam", text)
    git("revert", "--no-edit", "HEAD~1", check=False)
    assert git_core.paused_operation() == "revert"

    (repo / "f.txt").write_text("settled\n", encoding="utf-8")
    resolve.resolve_operation(Namespace(abort=False))

    assert git_core.paused_operation() is None
    assert git("show", "HEAD:f.txt") == "settled"


def test_resolve_refuses_while_markers_remain(repo):
    diverge(repo)
    git("merge", "other", check=False)
    before = git("rev-parse", "HEAD")

    with pytest.raises(GitGoError, match="Nothing was staged or committed"):
        resolve.resolve_operation(Namespace(abort=False))

    assert git("rev-parse", "HEAD") == before
    assert git_core.paused_operation() == "merge"


@pytest.mark.parametrize("operation", ["merge", "cherry-pick"])
def test_resolve_abort_cancels_paused_operation(repo, operation, monkeypatch):
    diverge(repo)
    git(operation, "other", check=False)
    monkeypatch.setattr(resolve, "confirm", lambda *a, **k: True)
    monkeypatch.setattr(
        resolve, "abort_pull_conflict", lambda: pytest.fail("must not offer to undo a pull")
    )

    resolve.resolve_operation(Namespace(abort=True))

    assert git_core.paused_operation() is None
    assert (repo / "f.txt").read_text(encoding="utf-8") == "main\n"


def test_stash_conflict_is_resolved_without_committing(repo):
    (repo / "f.txt").write_text("stashed\n", encoding="utf-8")
    git("stash")
    (repo / "f.txt").write_text("committed\n", encoding="utf-8")
    git("commit", "-qam", "newer")
    git("stash", "pop", check=False)
    assert git_core.paused_operation() == "stash"
    before = git("rev-parse", "HEAD")

    with pytest.raises(GitGoError, match="no abort"):
        resolve.resolve_operation(Namespace(abort=True))

    (repo / "f.txt").write_text("merged\n", encoding="utf-8")
    resolve.resolve_operation(Namespace(abort=False))

    assert git_core.paused_operation() is None
    assert git("rev-parse", "HEAD") == before
    assert git("stash", "list")


def test_repo_context_from_a_subfolder(repo):
    sub = repo / "a" / "b"
    sub.mkdir(parents=True)
    ctx = repo_context(cwd=str(sub))
    assert ctx.toplevel.resolve() == repo.resolve()
    assert ctx.branch == "main"
    assert ctx.upstream is None
    assert ctx.git_path("MERGE_HEAD").parent.resolve() == (repo / ".git").resolve()


def test_remote_defaults_to_origin(repo):
    assert remote_for("main") == "origin"


def test_single_remote_is_used_whatever_its_name(repo):
    git("remote", "add", "github", "https://example.invalid/x.git")
    assert remote_for("main") == "github"


def test_tracked_remote_wins_when_branch_names_match(repo):
    git("remote", "add", "origin", "https://example.invalid/a.git")
    git("remote", "add", "company", "https://example.invalid/b.git")
    git("config", "branch.main.remote", "company")
    git("config", "branch.main.merge", "refs/heads/main")
    assert remote_for("main") == "company"
    assert push_remote_for("main") == "company"


def test_feature_branch_tracking_upstream_main_stays_on_origin(repo):
    git("remote", "add", "origin", "https://example.invalid/a.git")
    git("remote", "add", "upstream", "https://example.invalid/b.git")
    git("config", "branch.feat.remote", "upstream")
    git("config", "branch.feat.merge", "refs/heads/main")
    assert remote_for("feat") == "origin"
    assert push_remote_for("feat") == "origin"


def test_push_remote_config_wins(repo):
    git("remote", "add", "origin", "https://example.invalid/a.git")
    git("remote", "add", "fork", "https://example.invalid/b.git")
    git("config", "remote.pushDefault", "fork")
    assert push_remote_for("main") == "fork"
    assert remote_for("main") == "origin"


def test_git_push_goes_to_the_tracked_remote(repo, tmp_path):
    bare = tmp_path / "company.git"
    git("init", "-q", "--bare", str(bare))
    git("remote", "add", "origin", str(tmp_path / "does-not-exist.git"))
    git("remote", "add", "company", str(bare))
    git("config", "branch.main.remote", "company")
    git("config", "branch.main.merge", "refs/heads/main")

    git_core.git_push("main")

    assert git("rev-parse", "main", cwd=bare) == git("rev-parse", "main")


def test_jump_cleanup_keeps_a_rebase_that_was_already_paused(repo):
    diverge(repo)
    git("rebase", "other", check=False)
    assert git_core.is_rebase_in_progress()

    jump._jump_interrupt_cleanup(jump.get_current_branch(), False, None, rebase_was_paused=True)

    assert git_core.is_rebase_in_progress()


def test_pull_cleanup_keeps_a_rebase_that_was_already_paused(repo):
    diverge(repo)
    git("rebase", "other", check=False)

    pull._pull_interrupt_cleanup(rebase_was_paused=True)

    assert git_core.is_rebase_in_progress()


@pytest.mark.parametrize("lc_all", [None, "de_DE.UTF-8"])
def test_git_runs_with_english_messages(lc_all):
    env = {"LANG": "de_DE.UTF-8"}
    if lc_all:
        env["LC_ALL"] = lc_all
    executor._use_english_messages(env)
    assert env["LC_MESSAGES"] == "C"
    assert env["LANGUAGE"] == "C"
    assert "LC_ALL" not in env
    if lc_all:
        assert env["LC_CTYPE"] == lc_all
