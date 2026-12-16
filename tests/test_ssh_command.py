"""GitGo must use the same SSH command Git would, only made non-interactive."""
import subprocess

import pytest

from pygitgo.exceptions import GitCommandError
from pygitgo.utils import executor


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)
    monkeypatch.delenv("GIT_SSH", raising=False)
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    subprocess.run(["git", "init", "-q"], check=True)
    subprocess.run(["git", "remote", "add", "origin", "ssh://git@example.invalid/demo.git"], check=True)
    return tmp_path


def fake_ssh(folder, name):
    """A command that records that it was used and then fails, without any network."""
    marker = folder / (name + ".used")
    script = folder / (name + ".sh")
    script.write_bytes(f"#!/bin/sh\necho used >> '{marker.as_posix()}'\nexit 1\n".encode())
    return f"sh '{script.as_posix()}'", marker


def ls_remote(**kwargs):
    with pytest.raises(GitCommandError):
        executor.run_command(["git", "ls-remote", "origin"], **kwargs)


def test_core_ssh_command_is_used(repo):
    command, marker = fake_ssh(repo, "configured")
    subprocess.run(["git", "config", "core.sshCommand", command], check=True)
    ls_remote()
    assert marker.exists()


def test_core_ssh_command_is_read_from_the_cwd_argument(repo, monkeypatch):
    command, marker = fake_ssh(repo, "configured")
    subprocess.run(["git", "config", "core.sshCommand", command], check=True)
    monkeypatch.chdir(repo)
    ls_remote(cwd=str(repo / "work"))
    assert marker.exists()


def test_environment_variable_beats_the_config(repo, monkeypatch):
    configured, configured_marker = fake_ssh(repo, "configured")
    from_env, env_marker = fake_ssh(repo, "env")
    subprocess.run(["git", "config", "core.sshCommand", configured], check=True)
    monkeypatch.setenv("GIT_SSH_COMMAND", from_env)
    ls_remote()
    assert env_marker.exists()
    assert not configured_marker.exists()


@pytest.mark.parametrize(
    "env,configured,expected",
    [
        ({}, "", "ssh -o BatchMode=yes"),
        ({}, "ssh -i ~/.ssh/work_key", "ssh -i ~/.ssh/work_key -o BatchMode=yes"),
        ({}, '"C:/Program Files/OpenSSH/ssh.exe" -v', '"C:/Program Files/OpenSSH/ssh.exe" -v -o BatchMode=yes'),
        ({}, r"C:\Windows\System32\OpenSSH\ssh.exe", r"C:\Windows\System32\OpenSSH\ssh.exe -o BatchMode=yes"),
        ({"GIT_SSH_COMMAND": "ssh -p 2222"}, "ssh -i other", "ssh -p 2222 -o BatchMode=yes"),
        ({"GIT_SSH": "/opt/custom-ssh"}, "ssh -i work", "ssh -i work -o BatchMode=yes"),
        # Not OpenSSH: '-o' may not exist there, so leave the choice entirely to Git.
        ({}, "plink -batch", None),
        ({}, "sh '/tmp/wrapper.sh'", None),
        ({"GIT_SSH_COMMAND": "plink"}, "", None),
        # GIT_SSH_COMMAND would override GIT_SSH, so it must stay unset.
        ({"GIT_SSH": "C:/PuTTY/plink.exe"}, "", None),
    ],
)
def test_batch_ssh_command(env, configured, expected):
    assert executor.batch_ssh_command(env, configured) == expected


def test_local_commands_do_not_pay_for_a_config_lookup(repo, monkeypatch):
    calls = []
    real = subprocess.run

    def spy(command, *args, **kwargs):
        calls.append(command)
        return real(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy)
    executor.run_command(["git", "status", "--porcelain"])
    assert calls == [["git", "status", "--porcelain"]]
