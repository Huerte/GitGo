"""Tests for `gitgo clone`, against real local repositories."""
import subprocess
import sys
from pathlib import Path

import pytest

from pygitgo import main as cli
from pygitgo.commands import clone
from pygitgo.exceptions import GitGoError
from pygitgo.utils import cli_io


def git(*args, cwd=None):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def source(tmp_path, monkeypatch):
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

    origin = tmp_path / "project.git"
    origin.mkdir()
    git("init", "-q", cwd=origin)
    (origin / "readme.txt").write_text("hello\n", encoding="utf-8")
    git("add", "-A", cwd=origin)
    git("commit", "-qm", "first", cwd=origin)

    downloads = tmp_path / "downloads"
    downloads.mkdir()
    monkeypatch.chdir(downloads)
    return origin


@pytest.fixture
def run(monkeypatch, capsys):
    def invoke(*argv):
        monkeypatch.setattr(sys, "argv", ["gitgo", "clone", *argv])
        code = 0
        try:
            cli.main()
        except SystemExit as e:
            code = e.code
        captured = capsys.readouterr()
        return code, captured.out + captured.err
    return invoke


def test_clone_uses_the_repository_name_as_the_folder(source, run):
    code, out = run(str(source))
    assert code == 0, out
    assert Path("project/readme.txt").read_text(encoding="utf-8") == "hello\n"
    assert "Next: cd project" in out


def test_clone_into_a_named_folder(source, run):
    code, out = run(str(source), "my app")
    assert code == 0, out
    assert Path("my app/readme.txt").exists()


def test_clone_into_an_existing_empty_folder(source, run):
    Path("empty").mkdir()
    code, out = run(str(source), "empty")
    assert code == 0, out
    assert Path("empty/readme.txt").exists()


def test_folder_with_files_is_refused_and_untouched(source, run):
    Path("project").mkdir()
    Path("project/mine.txt").write_text("keep", encoding="utf-8")
    code, out = run(str(source))
    assert code == 1
    assert "already exists and is not empty" in out
    assert [p.name for p in Path("project").iterdir()] == ["mine.txt"]


def test_file_with_the_same_name_is_refused(source, run):
    Path("project").write_text("keep", encoding="utf-8")
    code, out = run(str(source))
    assert code == 1
    assert "already exists" in out
    assert Path("project").read_text(encoding="utf-8") == "keep"


def test_missing_repository_leaves_nothing_behind(source, run, tmp_path):
    code, out = run(str(tmp_path / "nope.git"))
    assert code == 1
    assert "Clone failed" in out
    assert list(Path.cwd().iterdir()) == []


def test_empty_repository(source, run, tmp_path):
    bare = tmp_path / "blank.git"
    git("init", "-q", "--bare", str(bare))
    code, out = run(str(bare))
    assert code == 0, out
    assert "The repository is empty" in out


def test_submodules_are_mentioned(source, run):
    (source / ".gitmodules").write_text("", encoding="utf-8")
    git("add", "-A", cwd=source)
    git("commit", "-qm", "modules", cwd=source)
    code, out = run(str(source))
    assert code == 0, out
    assert "git submodule update --init --recursive" in out


def test_show_git_prints_the_command(source, run):
    code, out = run(str(source), "--show-git")
    assert code == 0, out
    assert "$ git clone -- " in out


def test_dry_run_is_refused(source, run):
    code, out = run(str(source), "--dry-run")
    assert code == 2
    assert list(Path.cwd().iterdir()) == []


@pytest.mark.parametrize("ssh_works,typed,expected", [
    (True, "Huerte/GitGo", "git@github.com:Huerte/GitGo.git"),
    (False, "Huerte/GitGo", "https://github.com/Huerte/GitGo.git"),
    (False, "Huerte/GitGo.git", "https://github.com/Huerte/GitGo.git"),
    (False, "user/site.github.io", "https://github.com/user/site.github.io.git"),
])
def test_github_shorthand(source, monkeypatch, ssh_works, typed, expected):
    monkeypatch.setattr(clone, "check_connection", lambda **kwargs: ssh_works)
    assert clone.resolve_source(typed) == expected


def test_a_local_path_beats_the_shorthand(source, monkeypatch):
    monkeypatch.setattr(clone, "check_connection", lambda **kwargs: pytest.fail("treated as GitHub"))
    Path("team/app").mkdir(parents=True)
    assert clone.resolve_source("team/app") == "team/app"


@pytest.mark.parametrize("url", [
    "https://github.com/a/b.git",
    "https://gitlab.com/group/sub/b.git",
    "ssh://git@example.com:2222/a/b.git",
    "work-alias:a/b.git",
])
def test_full_urls_are_used_as_typed(source, monkeypatch, url):
    monkeypatch.setattr(clone, "check_connection", lambda **kwargs: pytest.fail("probed SSH"))
    assert clone.resolve_source(url) == url


@pytest.mark.parametrize("url", [
    "https://github.com/Huerte/GitGo/tree/main/src",
    "https://github.com/Huerte/GitGo/pull/140",
    "https://github.com/Huerte/GitGo/issues",
])
def test_link_to_a_github_page_suggests_the_repository(url):
    with pytest.raises(GitGoError, match="gitgo clone Huerte/GitGo"):
        clone.resolve_source(url)


def test_option_lookalike_is_refused():
    with pytest.raises(GitGoError, match="not a repository URL"):
        clone.resolve_source("--upload-pack=evil")


@pytest.mark.parametrize("source_url,name", [
    ("https://github.com/a/b.git", "b"),
    ("https://github.com/a/b/", "b"),
    ("git@github.com:a/b.git", "b"),
    ("host:b.git", "b"),
    ("C:\\code\\thing", "thing"),
    ("/srv/thing/.git", "thing"),
])
def test_folder_name(source_url, name):
    assert clone.folder_name(source_url) == name


@pytest.mark.parametrize("source_url", ["..", "https://host/..", "/"])
def test_unsafe_folder_names_are_refused(source_url):
    with pytest.raises(GitGoError, match="folder name"):
        clone.folder_name(source_url)


@pytest.mark.parametrize("stderr,expected", [
    ("fatal: unable to access 'https://x/': Could not resolve host: x", "Could not find the server"),
    ("git@github.com: Permission denied (publickey).", "rejected your SSH key"),
    ("fatal: could not read Username for 'https://github.com': terminal prompts disabled", "needs you to sign in"),
    ("remote: Repository not found.", "No repository was found"),
    ("fatal: repository 'https://x/a.git/' not found", "No repository was found"),
])
def test_failures_are_explained(stderr, expected):
    assert expected in clone.explain_failure(stderr)


def test_unknown_failure_does_not_print_a_token():
    message = clone.explain_failure("fatal: odd failure at https://me:ghp_supersecret@host/a.git")
    assert "odd failure" in message
    assert "ghp_supersecret" not in message


def test_ctrl_c_removes_the_folder_clone_created(source, run, monkeypatch):
    def interrupted(command, show_progress):
        dest = Path(command[-1])
        (dest / ".git" / "objects").mkdir(parents=True)
        partial = dest / ".git" / "objects" / "partial"
        partial.write_text("x", encoding="utf-8")
        partial.chmod(0o444)
        raise KeyboardInterrupt

    monkeypatch.setattr(clone, "_run_git", interrupted)
    code, out = run(str(source))
    assert code == 130
    assert "Clone canceled" in out
    assert not Path("project").exists()


def test_ctrl_c_never_removes_a_folder_that_was_already_there(source, run, monkeypatch):
    Path("mine").mkdir()

    def interrupted(command, show_progress):
        Path("mine/something").write_text("x", encoding="utf-8")
        raise KeyboardInterrupt

    monkeypatch.setattr(clone, "_run_git", interrupted)
    code, out = run(str(source), "mine")
    assert code == 130
    assert "was not deleted" in out
    assert Path("mine/something").exists()


def test_download_is_kept_when_only_the_checkout_failed(source, run, monkeypatch):
    def checkout_failed(command, show_progress):
        (Path(command[-1]) / ".git").mkdir(parents=True)
        return 128, "error: invalid path 'a:b'\nwarning: Clone succeeded, but checkout failed."

    monkeypatch.setattr(clone, "_run_git", checkout_failed)
    code, out = run(str(source))
    assert code == 1
    assert "The folder was kept" in out
    assert "invalid path" in out
    assert Path("project/.git").exists()
