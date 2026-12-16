import sys
from pygitgo.utils.cli_io import confirm, danger, warning, error, info, success, banner
from pygitgo.utils.colors import RED, GREEN, YELLOW, BLUE, RESET
import os

def test_confirm_yes(mocker):
    mocker.patch("builtins.input", return_value="y")
    assert confirm("Proceed?") is True

def test_confirm_no(mocker):
    mocker.patch("builtins.input", return_value="n")
    assert confirm("Proceed?") is False

def test_confirm_destructive(mocker):
    mock_input = mocker.patch("builtins.input", return_value="y")
    assert confirm("Proceed?", destructive=True) is True
    # check that DANGER: prefix is included in prompt
    mock_input.assert_called_once_with(f"{RED}DANGER: {RESET}Proceed?")

def test_danger(mocker):
    mock_print = mocker.patch("builtins.print")
    danger("irreversible action")
    mock_print.assert_called_once_with(f"{RED}DANGER: irreversible action{RESET}", end="\n")

def test_warning(mocker):
    mock_print = mocker.patch("builtins.print")
    warning("recoverable risk")
    mock_print.assert_called_once_with(f"{YELLOW}WARNING: recoverable risk{RESET}", end="\n", file=sys.stderr)

def test_error(mocker):
    mock_print = mocker.patch("builtins.print")
    error("failed operation")
    mock_print.assert_called_once_with(f"{RED}failed operation{RESET}", end="\n", file=sys.stderr)

def test_info(mocker):
    mock_print = mocker.patch("builtins.print")
    info("some info")
    mock_print.assert_called_once_with(f"{BLUE}some info{RESET}", end="\n")

def test_success(mocker):
    mock_print = mocker.patch("builtins.print")
    success("action done")
    mock_print.assert_called_once_with(f"{GREEN}action done{RESET}", end="\n")

def test_banner(mocker):
    mock_print = mocker.patch("builtins.print")
    mocker.patch("sys.stdout.isatty", return_value=True)
    mocker.patch("shutil.get_terminal_size", return_value=os.terminal_size((80, 24)))
    
    banner("TITLE", "SUBTITLE")
    
    # Check that print was called to output the banner
    assert mock_print.call_count >= 4


def test_assume_yes_does_not_answer_prompts_that_opt_out(monkeypatch):
    from pygitgo.utils import cli_io

    monkeypatch.setattr(cli_io, "_ASSUME_YES", True)
    monkeypatch.setattr(cli_io, "has_terminal", lambda secret=False: False)
    assert cli_io.confirm("ok? ") is True
    assert cli_io.confirm("trust? ", allow_yes=False) is False


def test_banner_non_tty_prints_plain_line(mocker):
    mock_print = mocker.patch("builtins.print")
    mocker.patch("sys.stdout.isatty", return_value=False)

    banner("Pushed to origin/main.", "Local and remote are in sync.")

    mock_print.assert_called_once_with("Pushed to origin/main. Local and remote are in sync.", end="\n")

def test_quiet_mode(mocker):
    from pygitgo.utils.cli_io import set_verbosity, write
    mock_print = mocker.patch("builtins.print")
    
    # Enable quiet mode
    set_verbosity(quiet=True)
    try:
        info("quiet info")
        success("quiet success")
        warning("quiet warning")
        banner("quiet banner")
        write("quiet write")
        
        # None of these should call print
        assert mock_print.call_count == 0
        
        # But error and danger should still print
        error("quiet error")
        assert mock_print.call_count == 1
        
        danger("quiet danger")
        assert mock_print.call_count == 2
    finally:
        # Reset verbosity
        set_verbosity(quiet=False)


def test_supports_color_non_tty(mocker):
    from pygitgo.utils.colors import _supports_color
    mocker.patch("sys.stdout.isatty", return_value=False)
    assert _supports_color() is False


def test_supports_color_dumb_term(mocker):
    from pygitgo.utils.colors import _supports_color
    mocker.patch("sys.stdout.isatty", return_value=True)
    mocker.patch("os.environ", {"TERM": "dumb"})
    assert _supports_color() is False


def test_supports_color_no_color_env(mocker):
    from pygitgo.utils.colors import _supports_color
    mocker.patch("sys.stdout.isatty", return_value=True)
    mocker.patch("os.environ", {"NO_COLOR": "1"})
    assert _supports_color() is False


def test_confirm_eof_non_destructive_returns_false(mocker):
    mocker.patch("builtins.input", side_effect=EOFError)
    assert confirm("Proceed?") is False


def test_confirm_eof_destructive_raises_gitgo_error(mocker):
    import pytest
    from pygitgo.exceptions import GitGoError
    mocker.patch("builtins.input", side_effect=EOFError)
    with pytest.raises(GitGoError, match="Nothing was changed"):
        confirm("Proceed?", destructive=True)


def test_ask_eof_raises_gitgo_error(mocker):
    import pytest
    from pygitgo.exceptions import GitGoError
    from pygitgo.utils.cli_io import ask
    mocker.patch("builtins.input", side_effect=EOFError)
    with pytest.raises(GitGoError, match="Nothing was changed"):
        ask("Name: ")


