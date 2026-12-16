"""Tab completion, tested by loading the generated scripts into the real shells."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pygitgo import main as cli

# Valid as a Git branch name. If a completer evaluates it, a file named 'pwned' appears.
HOSTILE = "evil$(touch${IFS}pwned)"


def git(*args, cwd):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def script(monkeypatch, capfdbinary):
    def generate(*argv):
        monkeypatch.setattr(sys, "argv", ["gitgo", "completion", *argv])
        capfdbinary.readouterr()
        cli.main()
        return capfdbinary.readouterr().out.decode("utf-8")
    return generate


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    work = tmp_path / "work"
    work.mkdir()
    git("init", "-q", cwd=work)
    git("symbolic-ref", "HEAD", "refs/heads/main", cwd=work)
    git("-c", "user.name=t", "-c", "user.email=t@t.test", "-c", "commit.gpgsign=false",
        "commit", "-q", "--allow-empty", "-m", "base", cwd=work)
    git("branch", "feature/login", cwd=work)
    git("branch", HOSTILE, cwd=work)
    git("update-ref", "refs/remotes/origin/only-remote", "HEAD", cwd=work)
    git("update-ref", "refs/remotes/origin/main", "HEAD", cwd=work)
    return work


def test_no_shell_prints_setup_instructions(script):
    out = script()
    for shell in ("powershell", "bash", "zsh"):
        assert f"gitgo completion {shell}" in out


@pytest.mark.parametrize("shell", ["powershell", "bash", "zsh"])
def test_every_command_is_included(script, shell):
    out = script(shell)
    for command in ("clone", "completion", "doctor", "jump", "push", "status", "sync", "undo"):
        assert command in out
    assert "@" + "COMMANDS@" not in out


@pytest.mark.parametrize("shell", ["powershell", "bash", "zsh"])
def test_output_has_unix_line_endings(script, shell):
    assert "\r" not in script(shell)


def test_generating_a_script_does_not_need_git_or_the_network(script, monkeypatch):
    monkeypatch.setattr(cli, "ensure_first_run_setup", lambda: pytest.fail("ran setup"))
    monkeypatch.setattr(cli, "check_for_updates_background", lambda v: pytest.fail("checked for updates"))
    script("bash")


CASES = [
    (["pu"], ["pull", "push"]),
    (["do"], ["doctor"]),
    (["--qu"], ["--quiet"]),
    (["-q", "stat"], ["state", "status"]),
    (["jump", "fea"], ["feature/login"]),
    (["jump", "only"], ["only-remote"]),
    (["jump", "ma"], ["main"]),
    (["jump", "--sy"], ["--sync"]),
    (["jump", "--sync", "fea"], ["feature/login"]),
    (["push", "fea"], ["feature/login"]),
    (["pull", "fea"], ["feature/login"]),
    (["log", "-b", "fea"], ["feature/login"]),
    (["log", "-n", "5", "--gra"], ["--graph"]),
    (["undo", "c"], ["changes", "commit"]),
    (["state", "l"], ["list", "load"]),
    (["config", "s"], ["set"]),
    (["config", "set", "default-b"], ["default-branch"]),
    (["completion", "po"], ["powershell"]),
    (["push", "--dry"], ["--dry-run"]),
]


def _bash():
    if os.name != "nt":
        return shutil.which("bash")
    # On Windows 'bash' on PATH may be WSL. Use the one that ships with Git.
    git_exe = shutil.which("git")
    for parent in Path(git_exe).resolve().parents if git_exe else ():
        candidate = parent / "usr" / "bin" / "bash.exe"
        if candidate.is_file():
            return str(candidate)
    return None


@pytest.mark.skipif(not _bash(), reason="bash is not installed")
def test_bash(script, repo, tmp_path):
    lines = [script("bash"), 'export PATH="/usr/bin:$PATH"']
    for words, _ in CASES:
        quoted = " ".join(f"'{w}'" for w in ["gitgo", *words])
        lines.append(f"COMP_WORDS=({quoted}); COMP_CWORD={len(words)}; _gitgo")
        lines.append('printf "%s|" "${COMPREPLY[@]}"; echo')
    path = tmp_path / "run.sh"
    path.write_bytes("\n".join(lines).encode("utf-8"))

    result = subprocess.run([_bash(), path.as_posix()], cwd=repo, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    got = [sorted(filter(None, line.split("|"))) for line in result.stdout.splitlines()]
    for (words, expected), actual in zip(CASES, got):
        assert actual == expected, words
    assert len(got) == len(CASES)


@pytest.mark.skipif(not _bash(), reason="bash is not installed")
def test_bash_does_not_execute_a_branch_name(script, repo, tmp_path):
    body = script("bash") + '''
export PATH="/usr/bin:$PATH"
COMP_WORDS=(gitgo jump ev); COMP_CWORD=2; _gitgo
[ "${#COMPREPLY[@]}" = 1 ] || exit 9
# What the user would run after accepting the completion.
eval "printf '%s' ${COMPREPLY[0]}"
'''
    path = tmp_path / "run.sh"
    path.write_bytes(body.encode("utf-8"))
    result = subprocess.run([_bash(), path.as_posix()], cwd=repo, capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert result.stdout == HOSTILE
    assert not (repo / "pwned").exists()


@pytest.mark.skipif(os.name != "nt" or not shutil.which("powershell"), reason="needs Windows PowerShell")
def test_powershell(script, repo, tmp_path):
    completer = tmp_path / "completer.ps1"
    completer.write_text(script("powershell"), encoding="utf-8")
    lines = [
        f". '{completer}'",
        # A native completer is only consulted for a command that exists.
        "function global:gitgo.exe {}",
        "Set-Alias -Scope Global gitgo gitgo.exe",
        "function Show($line) { $r = TabExpansion2 -inputScript $line -cursorColumn $line.Length;"
        " (@($r.CompletionMatches | ForEach-Object { $_.CompletionText } | Sort-Object) -join '|') }",
    ]
    cases = CASES + [(["jump", "ev"], [f"'{HOSTILE}'"])]
    for words, _ in cases:
        lines.append(f"Show '{' '.join(['gitgo.exe', *words])}'")
    runner = tmp_path / "run.ps1"
    runner.write_text("\n".join(lines), encoding="utf-8")

    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(runner)],
        cwd=repo, capture_output=True, text=True, timeout=180,
    )
    assert result.returncode == 0, result.stderr
    got = [line.split("|") for line in result.stdout.splitlines()]
    for (words, expected), actual in zip(cases, got):
        assert actual == expected, words
    assert len(got) == len(cases)
    assert not (repo / "pwned").exists()


@pytest.mark.skipif(not shutil.which("zsh"), reason="zsh is not installed")
def test_zsh(script, repo, tmp_path):
    # compadd only works inside a real completion, so replace it with a recorder.
    lines = [
        "compdef() { }",
        script("zsh"),
        "compadd() { local w; local -a out; for w in \"${found[@]}\"; do"
        " [[ \"$w\" == \"$cur\"* ]] && out+=(\"$w\"); done; print -r -- \"${(j:|:)${(@o)out}}\"; }",
    ]
    for words, _ in CASES:
        quoted = " ".join(f"'{w}'" for w in ["gitgo", *words])
        lines.append(f"words=({quoted}); CURRENT={len(words) + 1}; _gitgo")
    path = tmp_path / "run.zsh"
    path.write_bytes("\n".join(lines).encode("utf-8"))

    result = subprocess.run(["zsh", "-f", str(path)], cwd=repo, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    got = [line.split("|") for line in result.stdout.splitlines()]
    assert got == [expected for _, expected in CASES]
