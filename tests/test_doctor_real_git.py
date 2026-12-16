"""Tests for `gitgo doctor`, mostly against deliberately broken real repositories."""
import subprocess
from argparse import Namespace

import pytest

from pygitgo.commands import doctor
from pygitgo.exceptions import GitGoError


def git(*args, cwd=None, check=True):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=check, capture_output=True, text=True
    ).stdout.strip()


IDENTITY = "[user]\n name = Test\n email = test@example.com\n"


@pytest.fixture
def config(tmp_path, monkeypatch):
    path = tmp_path / "gitconfig"
    path.write_text(IDENTITY, encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(path))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    for name in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
        monkeypatch.delenv(name, raising=False)
    return path


@pytest.fixture
def repo(tmp_path, config, monkeypatch):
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
    return work


@pytest.fixture
def run(capsys):
    def invoke(offline=False):
        capsys.readouterr()
        code, message = 0, ""
        try:
            doctor.doctor_operation(Namespace(offline=offline))
        except GitGoError as e:
            code, message = 1, str(e)
        return code, capsys.readouterr().out + message
    return invoke


def test_healthy_repository(repo, run):
    code, out = run()
    assert code == 0, out
    assert "On branch main" in out
    assert "Remote 'origin' is reachable" in out
    assert "No problems found." in out


def test_git_missing(config, run, monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda name: None)
    code, out = run()
    assert code == 1
    assert "Git is not installed" in out


@pytest.mark.parametrize("output,level", [
    ("git version 2.21.9", "fail"),
    ("git version 2.22.0", "ok"),
    ("git version 2.47.1.windows.1", "ok"),
    ("git version 3.0.0", "ok"),
])
def test_git_version(monkeypatch, output, level):
    monkeypatch.setattr(doctor.shutil, "which", lambda name: "git")
    monkeypatch.setattr(doctor, "_git", lambda *a, **k: doctor.Result(0, output, ""))
    assert doctor.check_git_version().level == level


def test_missing_identity(repo, config, run):
    config.write_text("", encoding="utf-8")
    code, out = run(offline=True)
    assert code == 1
    assert "Git does not know who you are" in out


def test_outside_a_repository(tmp_path, config, run, monkeypatch):
    plain = tmp_path / "plain"
    plain.mkdir()
    monkeypatch.chdir(plain)
    code, out = run()
    assert code == 0, out
    assert "not a Git repository" in out


def test_folder_owned_by_someone_else(config, monkeypatch):
    error = "fatal: detected dubious ownership in repository at '/x'"
    monkeypatch.setattr(doctor, "_git", lambda *a, **k: doctor.Result(128, "", error))
    findings = doctor.check_repository(offline=True)
    assert [f.level for f in findings] == ["fail"]
    assert "safe.directory" in findings[0].fix


def test_no_remote_is_only_a_warning(repo, run):
    git("remote", "remove", "origin")
    code, out = run()
    assert code == 0, out
    assert "No remote is connected" in out
    assert "1 warning found." in out


def test_unreachable_remote(repo, run, tmp_path):
    git("remote", "set-url", "origin", str(tmp_path / "gone.git"))
    code, out = run()
    assert code == 1
    assert "does not exist, or that you cannot see" in out


def test_offline_does_not_contact_the_remote(repo, run, monkeypatch):
    monkeypatch.setattr(doctor, "check_reachable", lambda remote: pytest.fail("used the network"))
    code, out = run(offline=True)
    assert code == 0, out
    assert "connection not tested" in out


def test_paused_merge(repo, run):
    git("checkout", "-qb", "other")
    (repo / "f.txt").write_text("other\n", encoding="utf-8")
    git("commit", "-qam", "other")
    git("checkout", "-q", "main")
    (repo / "f.txt").write_text("main\n", encoding="utf-8")
    git("commit", "-qam", "main")
    git("merge", "other", check=False)
    code, out = run(offline=True)
    assert code == 1
    assert "A merge is paused" in out


def test_detached_head(repo, run):
    git("checkout", "-q", "--detach")
    code, out = run(offline=True)
    assert code == 0, out
    assert "detached HEAD" in out


def test_stale_lock_is_reported_and_left_in_place(repo, run):
    lock = repo / ".git" / "index.lock"
    lock.write_text("", encoding="utf-8")
    code, out = run(offline=True)
    assert code == 1
    assert "lock file exists" in out
    assert lock.exists()


def test_committed_secret_is_found_from_a_subfolder(repo, run, monkeypatch):
    (repo / ".env").write_text("TOKEN=fake\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "oops")
    (repo / "src").mkdir()
    monkeypatch.chdir(repo / "src")
    code, out = run(offline=True)
    assert code == 0, out
    assert "look like secrets are committed: .env" in out


def test_token_in_remote_url_is_flagged_and_never_printed(repo, run):
    git("remote", "set-url", "origin", "https://someone:ghp_supersecret@example.invalid/a.git")
    code, out = run(offline=True)
    assert "password or token saved in it" in out
    assert "ghp_supersecret" not in out


def test_unrecognised_error_does_not_leak_a_token():
    finding = doctor.explain_remote_error("origin", "fatal: odd failure at https://me:ghp_supersecret@host/a.git")
    assert "ghp_supersecret" not in finding.message


@pytest.mark.parametrize("stderr,expected", [
    ("timed out", "did not answer in time"),
    ("ssh: Could not resolve hostname github.com", "Could not find the server"),
    ("Host key verification failed.", "does not trust the server"),
    ("git@github.com: Permission denied (publickey).", "rejected your SSH key"),
    ("fatal: Authentication failed for 'https://x/'", "needs you to sign in"),
    ("remote: Repository not found.", "does not exist"),
])
def test_remote_errors_are_explained(stderr, expected):
    assert expected in doctor.explain_remote_error("origin", stderr).message


def test_missing_signing_key(repo, config, run, tmp_path):
    missing = (tmp_path / "nope_key").as_posix()
    config.write_text(
        IDENTITY + " signingkey = " + missing + "\n[commit]\n gpgsign = true\n[gpg]\n format = ssh\n",
        encoding="utf-8",
    )
    code, out = run(offline=True)
    assert code == 0, out
    assert "the key file is missing" in out


def test_doctor_changes_nothing(repo, config, run):
    def everything():
        files = {str(p): p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        files["global"] = config.read_bytes()
        return files

    (repo / "f.txt").write_text("edited\n", encoding="utf-8")
    before = everything()
    run()
    assert everything() == before
