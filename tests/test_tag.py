import subprocess
import sys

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
