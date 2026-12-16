from pygitgo.utils import cli_io
from pygitgo.utils.cli_io import error, info, success, warning, confirm, danger, ok_mark, fail_mark
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.git_commands import format_command, is_read_only
from yaspin import yaspin
import subprocess
import os
import re


def _is_git(command):
    return isinstance(command, list) and bool(command) and command[0] == "git"


# Git writes paths and commit messages as UTF-8. Decoding them with the Windows
# code page turns 'café' into 'cafÃ©', and GitGo then writes into a folder that
# does not exist.
GIT_OUTPUT = {"encoding": "utf-8", "errors": "replace"}


def _use_english_messages(env):
    """GitGo matches on Git's messages, so they must not be translated.

    Only the message language changes. LC_ALL would override LC_MESSAGES, so its
    value moves to LC_CTYPE, which keeps the user's encoding for paths and hooks.
    """
    lc_all = env.pop("LC_ALL", None)
    if lc_all:
        env["LC_CTYPE"] = lc_all
    env["LC_MESSAGES"] = "C"
    env["LANGUAGE"] = "C"


_PROGRAM = re.compile(r"""^\s*(?:"([^"]+)"|'([^']+)'|(\S+))""")


def _talks_to_remote(command):
    if not _is_git(command):
        return False
    args = list(command[1:])
    while args and args[0] in ("--no-optional-locks", "-c", "-C"):
        del args[: 1 if args[0] == "--no-optional-locks" else 2]
    if not args:
        return False
    if args[0] == "remote":
        return args[1:2] in (["show"], ["update"])
    return args[0] in ("push", "pull", "fetch", "ls-remote", "clone", "submodule")


def batch_ssh_command(env, configured, options="-o BatchMode=yes"):
    """The GIT_SSH_COMMAND that makes SSH non-interactive, or None to leave SSH alone.

    Follows Git's precedence: GIT_SSH_COMMAND, then core.sshCommand, then GIT_SSH.
    Options are only added to OpenSSH. plink and wrapper scripts may not accept '-o'.
    """
    command = env.get("GIT_SSH_COMMAND") or configured
    if not command:
        if env.get("GIT_SSH"):
            return None  # setting GIT_SSH_COMMAND would override it
        command = "ssh"

    match = _PROGRAM.match(command)
    if not match:
        return None
    program = next(group for group in match.groups() if group)
    name = re.split(r"[\\/]", program)[-1].lower()
    if name not in ("ssh", "ssh.exe"):
        return None
    return f"{command} {options}"


def _configured_ssh_command(env, cwd):
    if env.get("GIT_SSH_COMMAND"):
        return ""
    try:
        result = subprocess.run(
            ["git", "config", "--get", "core.sshCommand"],
            capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env, cwd=cwd,
            **GIT_OUTPUT,
        )
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def run_command(command, return_complete=False, loading_msg=None, ok_text=None, err_text=None, extra_env=None, cwd=None):

    import sys
    if (cli_io._DRY_RUN or cli_io._SHOW_GIT) and not is_read_only(command):
        if cli_io._DRY_RUN:
            raise GitGoError(f"Refusing to run '{format_command(command)}' during a dry run.")
        if _is_git(command):
            cli_io.safe_print(f"$ {format_command(command)}", file=sys.stderr)

    kwargs = {"text": loading_msg}
    if sys.stdout.isatty():
        kwargs["color"] = "cyan"
    spinner = yaspin(**kwargs) if (loading_msg and not cli_io._QUIET) else None

    if spinner:
        spinner.start()

    try:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        if _talks_to_remote(command):
            ssh_command = batch_ssh_command(env, _configured_ssh_command(env, cwd))
            if ssh_command:
                env["GIT_SSH_COMMAND"] = ssh_command

        if _is_git(command):
            _use_english_messages(env)

        if extra_env:
            env.update(extra_env)

        run_kwargs = {} if cwd is None else {"cwd": cwd}
        if _is_git(command):
            run_kwargs.update(GIT_OUTPUT)

        if cli_io._VERBOSE:
            cmd_str = " ".join(command) if isinstance(command, list) else command
            print(f"[DEBUG] Running command: {cmd_str}")

        try:
            result = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                env=env,
                **run_kwargs,
            )
        except KeyboardInterrupt:
            if spinner:
                spinner.stop()
            raise

        if cli_io._VERBOSE:
            if result.stdout.strip():
                print(f"[DEBUG] stdout:\n{result.stdout.strip()}")
            if result.stderr.strip():
                print(f"[DEBUG] stderr:\n{result.stderr.strip()}")

        if spinner:
            if ok_text:
                spinner.text = ok_text
            spinner.ok(ok_mark())

        return result if return_complete else result.stdout.strip()
    except (subprocess.CalledProcessError, OSError) as e:
        if spinner:
            if err_text:
                spinner.text = err_text
            spinner.fail(fail_mark())

        stderr = ""
        returncode = 1

        if isinstance(e, subprocess.CalledProcessError):
            stderr = e.stderr.strip() if e.stderr else ""
            returncode = e.returncode
        else:
            cmd_name = command[0] if isinstance(command, list) else str(command).split()[0]
            if "cannot find the file" in str(e) or "No such file or directory" in str(e):
                stderr = (
                    f"'{cmd_name}' is not installed or not on your PATH. "
                    "Install it and make sure it is accessible from your terminal."
                )
            else:
                stderr = f"Failed to run '{cmd_name}': {e}"

        if _is_git(command) and "index.lock" in stderr and "File exists" in stderr:
            stderr = (
                "Another Git command is using this repository, or one crashed and left a lock file behind.\n"
                "Wait a moment and try again. If it keeps happening, run 'gitgo doctor'."
            )

        if cli_io._VERBOSE:
            print(f"[DEBUG] Command failed with exit code: {returncode}")
            if stderr:
                print(f"[DEBUG] stderr:\n{stderr}")


        if "detected dubious ownership" in stderr:
            danger("Git blocked this folder for security reasons (dubious ownership).")
            warning("This usually happens in shared environments like Termux or network drives.")
            info("GitGo can add this folder to Git's trusted list so commands work here.")

            path_match = re.search(r"repository at '(.+)'", stderr)
            repo_path = path_match.group(1) if path_match else os.getcwd()

            info(f"Folder to trust: {repo_path}")
            if confirm("Trust this folder and allow Git commands to run in it? (y/n): ", allow_yes=False):
                info("Running security fix...")
                fix_command = ["git", "config", "--global", "--add", "safe.directory", repo_path]
                try:
                    subprocess.run(fix_command, check=True)
                    success("Directory trusted. Retrying command...")
                    return run_command(command, return_complete, loading_msg=loading_msg, extra_env=extra_env, cwd=cwd)
                except OSError as fix_err:
                    error(f"Failed to apply fix: {fix_err}")
            else:
                warning("Fix declined. Operations in this directory will continue to fail.")

        raise GitCommandError(command, stderr=stderr, returncode=returncode)


def extract_stdout(result):
    """Return raw stdout from a CompletedProcess or string mock."""
    return result.stdout if hasattr(result, "stdout") else str(result)


def err_text(exc):
    """Return the most informative error text from a GitCommandError or OSError."""
    return getattr(exc, "stderr", "") or str(exc)
