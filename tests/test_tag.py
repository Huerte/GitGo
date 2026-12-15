import subprocess
import sys
from pathlib import Path

import pytest

from pygitgo import main


@pytest.fixture
def tag(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "--allow-empty", "-qm", "initial"], check=True)
    monkeypatch.setenv("GIT_COMMITTER_NAME", "Test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.org")
    for helper in ("ensure_first_run_setup", "check_for_updates_background", "cached_update_notice"):
        monkeypatch.setattr(main, helper, lambda *args: None)

    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["gitgo", "tag", *args])
        main.main()
    return invoke


@pytest.mark.parametrize("filename, contents", [
    ("package.json", '{"version":"1.2.3"}'),
    ("pyproject.toml", '[project]\nversion = "v1.2.3"'),
])
def test_manifest_tag(tag, tmp_path, filename, contents):
    (tmp_path / filename).write_text(contents)
    tag("--from-manifest")
    assert subprocess.check_output(["git", "tag"], text=True).strip() == "v1.2.3"
    with pytest.raises(SystemExit) as error:
        tag("--from-manifest")
    assert error.value.code == 1


def test_explicit_annotated_tag_and_list(tag, capsys):
    tag("release", "-m", "Ready")
    assert subprocess.check_output(["git", "cat-file", "-t", "release"], text=True).strip() == "tag"
    capsys.readouterr()
    tag()
    assert "release" in capsys.readouterr().out


@pytest.mark.parametrize("contents", ["{", "{}", '{"version":"-d"}', '{"version":42}'])
def test_invalid_manifest_creates_no_tag(tag, tmp_path, contents):
    (tmp_path / "package.json").write_text(contents)
    with pytest.raises(SystemExit) as error:
        tag("--from-manifest")
    assert error.value.code == 1
    assert not subprocess.check_output(["git", "tag"])


def tags():
    return subprocess.check_output(["git", "tag"], text=True).split()


def fails(tag, capsys, *args):
    with pytest.raises(SystemExit) as error:
        tag(*args)
    assert error.value.code == 1
    captured = capsys.readouterr()
    return captured.out + captured.err


def test_both_manifests_present(tag, tmp_path, capsys):
    (tmp_path / "package.json").write_text('{"version":"1.0.0"}')
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.0.0"')
    assert "Both package.json and pyproject.toml found" in fails(tag, capsys, "--from-manifest")
    assert not tags()


def test_no_manifest_present(tag, capsys):
    assert "No package.json or pyproject.toml found" in fails(tag, capsys, "--from-manifest")
    assert not tags()


def test_explicit_path_in_subdirectory(tag, tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "package.json").write_text('{"version":"2.0.1"}')
    tag("--from-manifest", str(Path("pkg") / "package.json"))
    assert tags() == ["v2.0.1"]


def test_poetry_version(tag, tmp_path):
    (tmp_path / "pyproject.toml").write_text('[tool.poetry]\nversion = "0.4.0"')
    tag("--from-manifest")
    assert tags() == ["v0.4.0"]


def test_dynamic_pyproject_version(tag, tmp_path, capsys):
    (tmp_path / "pyproject.toml").write_text('[project]\ndynamic = ["version"]')
    assert "not static" in fails(tag, capsys, "--from-manifest")
    assert not tags()


def test_missing_version_message(tag, tmp_path, capsys):
    (tmp_path / "package.json").write_text("{}")
    assert "No `version` field found in package.json." in fails(tag, capsys, "--from-manifest")


def test_unsupported_manifest_filename(tag, tmp_path, capsys):
    (tmp_path / "v1.2.3").write_text("{}")
    assert "Supported manifests are package.json and pyproject.toml." in fails(
        tag, capsys, "--from-manifest", "v1.2.3")
    assert not tags()


def test_message_without_name(tag, capsys):
    assert "Supply a tag name" in fails(tag, capsys, "-m", "oops")
    assert not tags()


def test_name_and_from_manifest_are_exclusive(tag, capsys):
    with pytest.raises(SystemExit) as error:
        tag("v1", "--from-manifest")
    assert error.value.code == 2
    assert "not allowed with" in capsys.readouterr().err
    assert not tags()


def test_existing_explicit_tag_fails(tag):
    tag("v1")
    with pytest.raises(SystemExit) as error:
        tag("v1")
    assert error.value.code == 1


@pytest.mark.parametrize("name", ["-d", "--force"])
def test_name_starting_with_dash(tag, capsys, name):
    # argparse treats these as unknown options, so the dash check is reached via "--".
    with pytest.raises(SystemExit) as error:
        tag("--", name)
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert "Invalid tag name" in captured.out + captured.err
    assert not tags()


def test_invalid_git_tag_name_shows_git_error(tag, capsys):
    out = fails(tag, capsys, "bad name")
    assert "not a valid tag name" in out
    assert "Command failed" not in out


def test_repo_without_commits(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True)
    for helper in ("ensure_first_run_setup", "check_for_updates_background", "cached_update_notice"):
        monkeypatch.setattr(main, helper, lambda *args: None)
    monkeypatch.setattr(sys, "argv", ["gitgo", "tag", "v1"])
    with pytest.raises(SystemExit) as error:
        main.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    out = captured.out + captured.err
    assert "HEAD" in out
    assert "Command failed" not in out


def test_outside_git_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    for helper in ("ensure_first_run_setup", "check_for_updates_background", "cached_update_notice"):
        monkeypatch.setattr(main, helper, lambda *args: None)
    monkeypatch.setattr(sys, "argv", ["gitgo", "tag", "v1"])
    with pytest.raises(SystemExit) as error:
        main.main()
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert "Not inside a git repository" in captured.out + captured.err


def test_list_sorted_by_version(tag, capsys):
    for name in ("v1.10.0", "v1.2.0", "v1.9.0"):
        tag(name)
    capsys.readouterr()
    tag()
    listed = [word for word in capsys.readouterr().out.split() if word.startswith("v1.")]
    assert listed == ["v1.2.0", "v1.9.0", "v1.10.0"]


def test_list_empty(tag, capsys):
    tag()
    assert "No tags yet." in capsys.readouterr().out
