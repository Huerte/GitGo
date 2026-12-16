"""`gitgo doctor`: check the Git setup and the current repository for common problems.

Read-only. It runs Git through its own helper and not through run_command, because
it has to keep working when Git is missing or refuses the folder, and it must never
offer to change configuration.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

from pygitgo.commands.git_core import _PAUSED_MARKERS
from pygitgo.exceptions import GitGoError
from pygitgo.utils.cli_io import write
from pygitgo.utils.colors import GREEN, RED, RESET, YELLOW
from pygitgo.utils.executor import _use_english_messages, batch_ssh_command
from pygitgo.utils.git_commands import format_command
from pygitgo.utils.journal import _push_remote
from pygitgo.utils.safety import find_sensitive

MIN_GIT = (2, 22)
_LOCAL_TIMEOUT = 15
_NETWORK_TIMEOUT = 20

OK, WARN, FAIL = "ok", "warn", "fail"


class Finding(NamedTuple):
    level: str
    message: str
    fix: str = ""


class Result(NamedTuple):
    code: int
    out: str
    err: str


def _git(*args, env=None, timeout=_LOCAL_TIMEOUT):
    full_env = os.environ.copy()
    _use_english_messages(full_env)
    full_env["GIT_TERMINAL_PROMPT"] = "0"
    full_env["GCM_INTERACTIVE"] = "never"
    full_env.update(env or {})
    # Temp files and not pipes: an ssh child that outlives a timed-out git would
    # otherwise hold the pipe open and hang doctor.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            code = subprocess.run(
                ["git", "--no-optional-locks"] + list(args),
                stdin=subprocess.DEVNULL, stdout=out, stderr=err, env=full_env, timeout=timeout,
            ).returncode
        except subprocess.TimeoutExpired:
            return Result(124, "", "timed out")
        except OSError as e:
            return Result(127, "", str(e))
        out.seek(0)
        err.seek(0)
        return Result(
            code,
            out.read().decode("utf-8", "replace"),
            err.read().decode("utf-8", "replace").strip(),
        )


def check_git_version():
    if not shutil.which("git"):
        return Finding(FAIL, "Git is not installed or not on your PATH.",
                       "Install it from https://git-scm.com/downloads, then restart your terminal.")
    result = _git("--version")
    match = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", result.out)
    if result.code != 0 or not match:
        return Finding(FAIL, "Git is installed but 'git --version' did not work.", "Reinstall Git.")
    version = ".".join(part for part in match.groups() if part)
    if (int(match.group(1)), int(match.group(2))) < MIN_GIT:
        return Finding(FAIL, f"Git {version} is too old. GitGo needs 2.22 or newer.",
                       "Update Git from https://git-scm.com/downloads")
    return Finding(OK, f"Git {version}")


def check_identity():
    name = _git("config", "user.name").out.strip()
    email = _git("config", "user.email").out.strip()
    if name and email:
        return Finding(OK, f"Commits will be signed off as {name} <{email}>")
    missing = [key for key, value in (("user.name", name), ("user.email", email)) if not value]
    example = "\"Your Name\"" if not name else "you@example.com"
    return Finding(FAIL, f"Git does not know who you are ({' and '.join(missing)} not set), so commits will fail.",
                   f"Run: git config --global {missing[0]} {example}")


def check_signing():
    if _git("config", "--type=bool", "commit.gpgsign").out.strip() != "true":
        return None
    if _git("config", "gpg.format").out.strip() != "ssh":
        return None
    key = _git("config", "--type=path", "user.signingkey").out.strip()
    if not key or key.startswith(("key::", "ssh-")):
        return None
    if Path(key).exists():
        return Finding(OK, "Commit signing key found")
    return Finding(WARN, f"Commit signing is on, but the key file is missing: {key}",
                   "Run: gitgo user login")


def explain_remote_error(remote, stderr):
    text = stderr.lower()
    if "timed out" in text:
        return Finding(FAIL, f"'{remote}' did not answer in time.", "Check your internet connection and try again.")
    if "could not resolve" in text or "network is unreachable" in text:
        return Finding(FAIL, f"Could not find the server for '{remote}'.", "Check your internet connection and the URL in 'git remote -v'.")
    if "host key verification failed" in text:
        return Finding(FAIL, f"SSH does not trust the server for '{remote}' yet.", "Connect once with 'ssh -T git@<host>' and confirm the fingerprint.")
    if "permission denied (publickey" in text:
        return Finding(FAIL, f"'{remote}' rejected your SSH key.", "Run: gitgo user login")
    if any(s in text for s in ("authentication failed", "could not read username", "terminal prompts disabled", "invalid username")):
        return Finding(FAIL, f"'{remote}' needs you to sign in.", "For GitHub, run 'gitgo user login'. Otherwise update your saved credentials.")
    if "repository not found" in text or "does not appear to be a git repository" in text:
        return Finding(FAIL, f"'{remote}' points to a repository that does not exist, or that you cannot see.", "Check the URL with 'git remote -v'.")
    first = stderr.splitlines()[0] if stderr else "no details from Git"
    return Finding(FAIL, f"Could not reach '{remote}': {format_command(first.split())}", "Run 'git ls-remote' for the full error.")


def check_reachable(remote):
    ssh = batch_ssh_command(
        os.environ, _git("config", "core.sshCommand").out.strip(), "-o BatchMode=yes -o ConnectTimeout=10"
    )
    result = _git(
        "-c", "http.lowSpeedLimit=1", "-c", "http.lowSpeedTime=10", "ls-remote", remote,
        env={"GIT_SSH_COMMAND": ssh} if ssh else None,
        timeout=_NETWORK_TIMEOUT,
    )
    if result.code == 0:
        return Finding(OK, f"Remote '{remote}' is reachable")
    return explain_remote_error(remote, result.err)


def _settings():
    settings = {}
    for record in _git("config", "-z", "--get-regexp", r"^(branch|remote)\.").out.split("\0"):
        key, _, value = record.partition("\n")
        if key:
            settings[key] = value
    return settings


def check_repository(offline):
    where = _git("rev-parse", "--absolute-git-dir")
    if where.code != 0:
        if "dubious ownership" in where.err:
            return [Finding(FAIL, "Git refuses to work here because another user owns this folder.",
                            "If you trust it, run: git config --global --add safe.directory <this folder>")]
        if "not a git repository" in where.err.lower():
            return [Finding(OK, "This folder is not a Git repository. Repository checks were skipped.")]
        return [Finding(FAIL, f"Git could not read this folder: {where.err or 'no details'}")]

    git_dir = Path(where.out.strip())
    if _git("rev-parse", "--is-inside-work-tree").out.strip() != "true":
        return [Finding(OK, "This is a bare repository or a .git folder. Repository checks were skipped.")]

    findings = []
    branch = _git("symbolic-ref", "--quiet", "--short", "HEAD").out.strip()
    paused = next(
        (name for name, markers in _PAUSED_MARKERS if any((git_dir / m).exists() for m in markers)), None
    )
    if paused:
        findings.append(Finding(FAIL, f"A {paused} is paused and waiting for you.",
                                "Run 'gitgo resolve' to finish it, or 'gitgo resolve --abort' to cancel it."))
    elif _git("ls-files", "--unmerged").out.strip():
        findings.append(Finding(FAIL, "Some files still have unresolved conflicts.", "Fix them, then run 'gitgo resolve'."))
    elif not branch:
        findings.append(Finding(WARN, "You are not on a branch (detached HEAD).", "Run: git switch -c <name>"))
    else:
        findings.append(Finding(OK, f"On branch {branch}"))

    lock = git_dir / "index.lock"
    if lock.exists():
        findings.append(Finding(FAIL, f"Git's lock file exists: {lock}",
                                "If no other Git command or editor is running here, delete that file."))

    top = _git("rev-parse", "--show-toplevel").out.strip()
    tracked = _git("-C", top, "ls-files", "-z").out.split("\0")
    secrets = find_sensitive([p for p in tracked if p])
    if secrets:
        more = f" and {len(secrets) - 5} more" if len(secrets) > 5 else ""
        findings.append(Finding(WARN, f"Files that look like secrets are committed: {', '.join(secrets[:5])}{more}",
                                "Run 'gitgo ignore <file>'. If they were pushed, also replace the passwords or keys in them."))

    settings = _settings()
    remotes = {
        key[len("remote."):-len(".url")]: value
        for key, value in settings.items()
        if key.startswith("remote.") and key.endswith(".url")
    }
    for name, url in sorted(remotes.items()):
        if re.match(r"https?://[^/@\s]+:[^/@\s]+@", url):
            findings.append(Finding(WARN, f"The URL of '{name}' has a password or token saved in it, as plain text.",
                                    f"Run 'git remote set-url {name} <url without the token>', then revoke that token."))

    if not remotes:
        findings.append(Finding(WARN, "No remote is connected, so there is nowhere to push.", "Run: gitgo link <url>"))
        return findings

    remote = _push_remote(branch, settings, set(remotes)) if branch else next(iter(sorted(remotes)))
    if remote not in remotes:
        findings.append(Finding(FAIL, f"GitGo would push to '{remote}', but no remote has that name.",
                                "Check 'git remote -v' and your branch settings."))
    elif offline:
        findings.append(Finding(OK, f"Remote '{remote}' is configured (connection not tested)"))
    else:
        findings.append(check_reachable(remote))
    return findings


_MARKS = {OK: (GREEN, "ok  "), WARN: (YELLOW, "warn"), FAIL: (RED, "fail")}


def _print(title, findings):
    write(required=True)
    write(title, required=True)
    for finding in findings:
        color, mark = _MARKS[finding.level]
        write(f"  {color}{mark}{RESET}  {finding.message}", required=True)
        if finding.fix:
            write(f"        {finding.fix}", required=True)


def doctor_operation(args):
    git = check_git_version()
    if git.level == FAIL:
        system, repository = [git], []
    else:
        system = [f for f in (git, check_identity(), check_signing()) if f]
        repository = check_repository(getattr(args, "offline", False))

    _print("Your setup", system)
    if repository:
        _print("This repository", repository)

    findings = system + repository
    problems = sum(f.level == FAIL for f in findings)
    warnings = sum(f.level == WARN for f in findings)
    write(required=True)
    if not problems and not warnings:
        write("No problems found.", required=True)
        return
    summary = []
    if problems:
        summary.append(f"{problems} problem{'' if problems == 1 else 's'}")
    if warnings:
        summary.append(f"{warnings} warning{'' if warnings == 1 else 's'}")
    if problems:
        raise GitGoError(", ".join(summary) + " found.")
    write(", ".join(summary) + " found.", required=True)
