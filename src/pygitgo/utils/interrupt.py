"""Shared Ctrl+C handling for commands."""
import sys

from pygitgo.utils.cli_io import warning, write


def exit_interrupted(message, cleanup=None, *args):
    """Report the interruption, run the command's cleanup, and exit with 130."""
    write()
    warning(message)
    if cleanup is not None:
        cleanup(*args)
    sys.exit(130)
