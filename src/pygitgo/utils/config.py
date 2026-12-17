from pygitgo.utils.cli_io import error, success
from pygitgo.utils.executor import run_command
from pygitgo.exceptions import GitCommandError


def get_config(key, fallback_value):

    config_key = f"gitgo.{key}"

    try:
        result = run_command(['git', 'config', '--global', config_key])                                                                                                                     
        return result.strip()
    except GitCommandError:
        return fallback_value


def set_config(key, value, silent=False):

    config_key = f"gitgo.{key}"

    try:
        run_command(['git', 'config', '--global', config_key, value])
        if not silent:
            success(f"\nConfiguration saved: {key} = '{value}'")
        return True
    except GitCommandError:
        if not silent:
            error(f"\nFailed to save configuration for '{key}'.")
        return False


def get_default_branch() -> str:
    """GitGo's own setting wins, then Git's init.defaultBranch, then 'main'."""
    branch = get_config("default-branch", None)
    if branch:
        return branch

    try:
        branch = run_command(["git", "config", "--get", "init.defaultBranch"])
        if branch:
            return branch
    except GitCommandError:
        pass

    return "main"

