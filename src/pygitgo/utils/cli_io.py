from pygitgo.exceptions import DeclinedError
from pygitgo.utils.colors import RED, GREEN, YELLOW, BLUE, CYAN, RESET
import builtins
import getpass
import os
import shutil
import sys
import re


_BUILTIN_INPUT = builtins.input
_BUILTIN_GETPASS = getpass.getpass


_QUIET = False
_VERBOSE = False
_ASSUME_YES = False
_SHOW_GIT = False
_DRY_RUN = False


_ASCII_FALLBACK = str.maketrans({
    "╭": "+", "╮": "+", "╰": "+", "╯": "+", "─": "-", "│": "|",
    "✔": "OK", "✖": "X", "→": "->",
})


def _stdout_encoding():
    return getattr(sys.stdout, "encoding", None) or "ascii"


def _can_encode(text):
    try:
        text.encode(_stdout_encoding())
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def ok_mark():
    """Check mark for spinners; falls back to ASCII on legacy encodings."""
    return "✔" if _can_encode("✔") else "OK"


def fail_mark():
    return "✖" if _can_encode("✖") else "X"


def safe_print(msg="", end="\n", file=None):
    """print() that never crashes on terminals/pipes that can't encode box-drawing chars."""
    kwargs = {"end": end}
    if file is not None:
        kwargs["file"] = file
    try:
        print(msg, **kwargs)
    except UnicodeEncodeError:
        stream = file or sys.stdout
        enc = getattr(stream, "encoding", None) or "ascii"
        text = str(msg).translate(_ASCII_FALLBACK).encode(enc, errors="replace").decode(enc, errors="replace")
        print(text, **kwargs)


_CMD_PATTERN = re.compile(r"(gitgo(?:[ ][\w./-]+)+)")

def _highlight_cmd(msg, resume_color=""):
    def replacer(m):
        return f"{GREEN}{m.group(1)}{RESET}{resume_color}"
    return _CMD_PATTERN.sub(replacer, msg)

def has_terminal(secret=False):
    if secret and getpass.getpass is not _BUILTIN_GETPASS:
        return True
    if not secret and builtins.input is not _BUILTIN_INPUT:
        return True
    isatty = getattr(sys.stdin, "isatty", None)
    if not (isatty and isatty()):
        return False
    if os.name == "nt":
        fileno = getattr(sys.stdin, "fileno", None)
        if fileno is not None:
            try:
                fd = fileno()
            except (OSError, ValueError):
                return True
            try:
                import ctypes
                import msvcrt
                handle = msvcrt.get_osfhandle(fd)
                mode = ctypes.c_ulong()
                return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))
            except Exception:
                return False
    return True


def require_terminal(reason="This step needs confirmation, but no terminal is attached.", secret=False):
    if not has_terminal(secret=secret):
        raise DeclinedError(f"{reason}\nRe-run this command in an interactive terminal.")


def ask(prompt, default=None, secret=False):
    if not has_terminal(secret=secret):
        if default is not None:
            return default
        raise DeclinedError(
            "Input is required, but no terminal is attached.\n"
            "Re-run this command in an interactive terminal."
        )
    try:
        raw = getpass.getpass(prompt) if secret else input(prompt)
    except (EOFError, OSError):
        if default is not None:
            return default
        raise DeclinedError("Input ended before a response was read. Nothing was changed.")
    return raw.strip()


def confirm(prompt, destructive=False, require_tty=False, allow_yes=True):
    if _ASSUME_YES and allow_yes and not destructive:
        return True
    if not has_terminal():
        if destructive:
            raise DeclinedError(
                "This destructive step needs confirmation, but no terminal is attached.\n"
                "Nothing was changed. Re-run this command in an interactive terminal."
            )
        if require_tty:
            raise DeclinedError(
                "This step needs confirmation, but no terminal is attached.\n"
                "Nothing was changed. Re-run in a terminal, or add --yes to confirm."
            )
        return False
    prefix = ""
    if destructive:
        prefix = f"{RED}DANGER: {RESET}"
    try:
        user_input = input(f"{prefix}{prompt}").strip().lower()
    except (EOFError, OSError):
        if destructive:
            raise DeclinedError("Input ended before confirmation was read. Nothing was changed.")
        if require_tty:
            raise DeclinedError(
                "Input ended before confirmation was read. Nothing was changed.\n"
                "Re-run in a terminal, or add --yes to confirm."
            )
        return False
    return user_input in ('y', 'yes')

def danger(msg):
    safe_print(f"{RED}DANGER: {msg.strip()}{RESET}")

def error(msg):
    safe_print(f"{RED}{msg.strip()}{RESET}", file=sys.stderr)

def warning(msg, required=False):
    if _QUIET and not required:
        return
    safe_print(f"{YELLOW}WARNING: {_highlight_cmd(msg.strip(), YELLOW)}{RESET}", file=sys.stderr)

def info(msg, required=False):
    if _QUIET and not required:
        return
    safe_print(f"{BLUE}{_highlight_cmd(msg.strip(), BLUE)}{RESET}")

def success(msg, required=False):
    if _QUIET and not required:
        return
    safe_print(f"{GREEN}{msg.strip()}{RESET}")

def banner(title, subtitle="", required=False):
    if _QUIET and not required:
        return
    plain_title = title.strip()
    plain_sub = subtitle.strip() if subtitle else ""
    if not sys.stdout.isatty():
        line = f"{plain_title} {plain_sub}".strip()
        safe_print(line)
        return
    width = max(46, min(shutil.get_terminal_size((80, 20)).columns - 2, 70))
    inner_width = width - 2

    top = GREEN + "╭" + "─" * inner_width + "╮" + RESET

    padding_title = inner_width - len(plain_title)
    if padding_title > 0:
        left_title = padding_title // 2
        right_title = padding_title - left_title
        title_line = GREEN + "│" + RESET + " " * left_title + GREEN + plain_title + RESET + " " * right_title + GREEN + "│" + RESET
    else:
        title_line = GREEN + "│" + RESET + plain_title[:inner_width] + GREEN + "│" + RESET

    sub_line = None
    if plain_sub:
        padding_sub = inner_width - len(plain_sub)
        if padding_sub > 0:
            left_sub = padding_sub // 2
            right_sub = padding_sub - left_sub
            sub_line = GREEN + "│" + RESET + " " * left_sub + CYAN + plain_sub + RESET + " " * right_sub + GREEN + "│" + RESET
        else:
            sub_line = GREEN + "│" + RESET + plain_sub[:inner_width] + GREEN + "│" + RESET

    bottom = GREEN + "╰" + "─" * inner_width + "╯" + RESET

    safe_print()
    safe_print(top)
    safe_print(title_line)
    if sub_line:
        safe_print(sub_line)
    safe_print(bottom)
    safe_print()


def write(msg="", end="\n", required=False):
    if _QUIET and not required:
        return
    safe_print(_highlight_cmd(str(msg)) if msg else msg, end=end)

def set_git_modes(show_git=False, dry_run=False):
    global _SHOW_GIT, _DRY_RUN
    _SHOW_GIT = show_git
    _DRY_RUN = dry_run


def set_verbosity(quiet=False, verbose=False, assume_yes=False):
    global _QUIET, _VERBOSE, _ASSUME_YES
    _QUIET = quiet
    _VERBOSE = verbose
    _ASSUME_YES = assume_yes
