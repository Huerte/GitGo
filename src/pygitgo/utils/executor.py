from pygitgo.utils import cli_io
from pygitgo.utils.cli_io import error, info, success, warning, confirm, danger, ok_mark, fail_mark
from pygitgo.exceptions import GitCommandError
from yaspin import yaspin
import subprocess
import os
import re


def run_command(command, return_complete=False, loading_msg=None, ok_text=None, err_text=None, extra_env=None):

    import sys
    kwargs = {"text": loading_msg}
    if sys.stdout.isatty():
        kwargs["color"] = "cyan"
    spinner = yaspin(**kwargs) if (loading_msg and not cli_io._QUIET) else None

    if spinner:
        spinner.start()

    try:
        env = os.environ.copy()
        env["GIT_TERMINAL_PROMPT"] = "0"
        base_ssh_cmd = env.get("GIT_SSH_COMMAND", "ssh")
        env["GIT_SSH_COMMAND"] = f"{base_ssh_cmd} -o BatchMode=yes"

        if extra_env:
            env.update(extra_env)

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
            if confirm("Trust this folder and allow Git commands to run in it? (y/n): "):
                info("Running security fix...")
                fix_command = ["git", "config", "--global", "--add", "safe.directory", repo_path]
                try:
                    subprocess.run(fix_command, check=True)
                    success("Directory trusted. Retrying command...")
                    return run_command(command, return_complete, loading_msg=loading_msg)
                except OSError as fix_err:
                    error(f"Failed to apply fix: {fix_err}")
            else:
                warning("Fix declined. Operations in this directory will continue to fail.")

        raise GitCommandError(command, stderr=stderr, returncode=returncode)


def run_stdout(command, **kwargs):
    """Run a command with return_complete=True and return raw stdout without stripping."""
    kwargs["return_complete"] = True
    result = run_command(command, **kwargs)
    return result.stdout if hasattr(result, "stdout") else str(result)


def err_text(exc):
    """Return the most informative error text from a GitCommandError or OSError."""
    return getattr(exc, "stderr", "") or str(exc)
