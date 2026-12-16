"""`gitgo clone`: download a repository, by URL, path or GitHub owner/repo."""
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

from pygitgo.auth.ssh_utils import check_connection, ensure_known_host, get_remote_host
from pygitgo.exceptions import GitGoError
from pygitgo.utils import cli_io
from pygitgo.utils.cli_io import banner, info, safe_print, warning, write
from pygitgo.utils.executor import (
    _configured_ssh_command, _use_english_messages, batch_ssh_command,
)
from pygitgo.utils.git_commands import format_command
from pygitgo.utils.interrupt import exit_interrupted

_SHORTHAND = re.compile(r"^[A-Za-z0-9][\w.-]*/[\w.-]+$")
_GITHUB_PAGE = re.compile(
    r"^https?://(?:www\.)?github\.com/([^/]+)/([^/]+)/(?:tree|blob|pull|pulls|issues|commit|commits|releases|actions)(?:/|$)"
)
_STOP_TIMEOUT = 5


def resolve_source(source):
    """Turn what the user typed into what Git should clone from."""
    if not source or source.startswith("-"):
        raise GitGoError(f"'{source}' is not a repository URL.")

    page = _GITHUB_PAGE.match(source)
    if page:
        raise GitGoError(
            "That link points to a page inside the repository, not to the repository itself.\n"
            f"Try: gitgo clone {page.group(1)}/{page.group(2)}"
        )

    if os.path.exists(source) or not _SHORTHAND.match(source):
        if get_remote_host(source) == "github.com" and source.startswith("git@"):
            ensure_known_host("github.com")
        return source

    path = source[:-4] if source.endswith(".git") else source
    if check_connection(
        ok_text="GitHub SSH key works. Cloning over SSH.",
        fail_text="No working GitHub SSH key. Cloning over HTTPS.",
    ):
        return f"git@github.com:{path}.git"
    return f"https://github.com/{path}.git"


def folder_name(source):
    trimmed = source.rstrip("/\\")
    for suffix in ("/.git", "\\.git", ".git"):
        if trimmed.endswith(suffix):
            trimmed = trimmed[: -len(suffix)]
            break
    name = re.split(r"[/\\:]", trimmed.rstrip("/\\"))[-1]
    if name in ("", ".", ".."):
        raise GitGoError("Could not work out a folder name from that. Give one: gitgo clone <url> <folder>")
    return name


def _check_destination(dest):
    if not os.path.lexists(dest):
        return
    if not dest.is_dir():
        raise GitGoError(f"A file named '{dest}' already exists. Give another name: gitgo clone <url> <folder>")
    if any(dest.iterdir()):
        raise GitGoError(f"The folder '{dest}' already exists and is not empty. Give another name: gitgo clone <url> <folder>")


def explain_failure(stderr):
    text = stderr.lower()
    if "could not resolve" in text or "network is unreachable" in text:
        return "Could not find the server. Check your internet connection and the address."
    if "host key verification failed" in text:
        return "SSH does not trust this server yet. Connect once with 'ssh -T git@<host>' and confirm the fingerprint."
    if "permission denied (publickey" in text:
        return "The server rejected your SSH key. For GitHub, run: gitgo user login"
    if any(s in text for s in ("authentication failed", "could not read username", "terminal prompts disabled")):
        return "This repository needs you to sign in, or it does not exist. For GitHub, run: gitgo user login"
    if "repository not found" in text or "does not appear to be a git repository" in text or re.search(r"repository '.*' (not found|does not exist)", text):
        return "No repository was found there. Check the name. If it is private, check that you have access."
    lines = [line.strip() for line in re.split(r"[\r\n]+", stderr) if line.strip()]
    fatal = [line for line in lines if line.startswith(("fatal:", "error:"))]
    detail = " ".join(fatal or lines[-1:]) or "Git gave no details."
    return format_command(detail.split(" "))


def _run_git(command, show_progress):
    """Run git, passing its progress through as it arrives. Returns (exit code, end of stderr)."""
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    ssh_command = batch_ssh_command(env, _configured_ssh_command(env, None))
    if ssh_command:
        env["GIT_SSH_COMMAND"] = ssh_command
    _use_english_messages(env)

    if cli_io._SHOW_GIT:
        safe_print(f"$ {format_command(command)}", file=sys.stderr)

    process = subprocess.Popen(
        command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE
    )
    tail = b""
    try:
        while True:
            chunk = os.read(process.stderr.fileno(), 4096)
            if not chunk:
                break
            tail = (tail + chunk)[-8192:]
            if show_progress:
                sys.stderr.write(chunk.decode("utf-8", "replace"))
                sys.stderr.flush()
        return process.wait(), tail.decode("utf-8", "replace")
    except KeyboardInterrupt:
        _stop(process)
        raise
    finally:
        process.stderr.close()


def _stop(process):
    """Git received the Ctrl+C too. Give it time to clean up before forcing it."""
    try:
        process.wait(timeout=_STOP_TIMEOUT)
        return
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        pass
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        process.kill()
    process.wait()


def _make_writable_and_retry(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _interrupt_cleanup(dest, existed):
    if not os.path.lexists(dest):
        info("Nothing was left behind.")
        return
    if existed:
        if any(dest.iterdir()):
            warning(f"'{dest}' existed before the clone, so it was not deleted. Check what is in it before trying again.")
        return
    for _ in range(5):
        try:
            shutil.rmtree(dest, onerror=_make_writable_and_retry)
        except OSError:
            time.sleep(0.5)
        if not os.path.lexists(dest):
            info(f"Removed the unfinished folder '{dest}'.")
            return
    warning(f"Could not remove the unfinished folder '{dest}'. Delete it before trying again.")


def clone_operation(args):
    source = resolve_source(args.repository)
    dest = Path(args.folder or folder_name(source))
    _check_destination(dest)
    existed = os.path.lexists(dest)

    show_progress = not cli_io._QUIET and bool(getattr(sys.stderr, "isatty", lambda: False)())
    command = ["git", "clone"]
    if show_progress:
        command.append("--progress")
    command += ["--", source, str(dest)]

    if not show_progress:  # otherwise Git prints this line itself
        info(f"Cloning into '{dest}'...")
    try:
        code, stderr = _run_git(command, show_progress)
    except KeyboardInterrupt:
        exit_interrupted("Clone canceled (Ctrl+C).", _interrupt_cleanup, dest, existed)
    except OSError as e:
        raise GitGoError(f"Could not start Git: {e}")

    if code != 0:
        if (dest / ".git").exists() and "checkout failed" in stderr.lower():
            raise GitGoError(
                f"The repository was downloaded to '{dest}', but Git could not check out its files.\n"
                f"{explain_failure(stderr)}\n"
                "The folder was kept. Fix the cause, then run 'git restore --source=HEAD :/' inside it."
            )
        raise GitGoError(f"Clone failed. {explain_failure(stderr)}")

    if re.match(r"https?://[^/@\s]+:[^/@\s]+@", source):
        warning("The URL had a password or token in it, and Git saved it in this repository's config.")
        warning(f"To remove it: git -C {dest} remote set-url origin <url without the token>")

    banner(f"Cloned into '{dest}'.")
    if "empty repository" in stderr.lower():
        info("The repository is empty. Add files, then run 'gitgo push'.")
    if (dest / ".gitmodules").exists():
        info("This project uses submodules, which were not downloaded. To get them: git submodule update --init --recursive")
    write(f"Next: cd {format_command([str(dest)])}", required=True)
