from datetime import datetime, timedelta
from pathlib import Path
import threading
import atexit
import sys
import json



CACHE_DIR = Path.home() / ".gitgo"
CACHE_FILE = CACHE_DIR / "update_check.json"
PYPI_URL = "https://pypi.org/pypi/pygitgo/json"
CHECK_INTERVAL = timedelta(days=7)
REQUEST_TIMEOUT = 2


def upgrade_command():
    """The right upgrade command for how GitGo was installed."""
    exe = (sys.executable or "").replace("\\", "/").lower()
    prefix = (sys.prefix or "").replace("\\", "/").lower()
    if getattr(sys, "frozen", False) or "/winget/" in exe or "/winget/" in prefix:
        return "winget upgrade Huerte.GitGo"
    if "/pipx/" in prefix:
        return "pipx upgrade pygitgo"
    if "/.gitgo/" in prefix:
        return "re-run the GitGo install script"
    return "pip install --upgrade pygitgo"


def cached_update_notice(current_version):
    """Show a saved 'update available' message at most once a day, with no network call."""
    cache = read_cache()
    latest = cache.get("notified_version")
    today = datetime.now().date().isoformat()
    if not latest or cache.get("last_notice") == today:
        return None
    try:
        if parse_version(latest) <= parse_version(current_version):
            return None
    except Exception:
        return None
    cache["last_notice"] = today
    write_cache(cache)
    from pygitgo.utils.colors import YELLOW, RESET
    return f"{YELLOW}GitGo update available:{RESET} {current_version} -> {latest}. Run: {upgrade_command()}"


def read_cache():
    if not CACHE_FILE.exists():
        return {}
    try:
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def write_cache(data):
    try:
        CACHE_DIR.mkdir(exist_ok=True)
        with open(CACHE_FILE, "w") as f:
            json.dump(data, f)
    except IOError:
        pass


def should_check():
    cache = read_cache()
    last_check = cache.get("last_check")

    if not last_check:
        return True

    try:
        last_check_time = datetime.fromisoformat(last_check)
        return (datetime.now() - last_check_time) > CHECK_INTERVAL
    except ValueError:
        return True


def get_latest_version():
    import urllib.request
    try:
        with urllib.request.urlopen(PYPI_URL, timeout=REQUEST_TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data["info"]["version"]
    except Exception:
        return None


def parse_version(version_string):
    parts = [int(x) for x in version_string.split(".")]
    while len(parts) < 3:
        parts.append(0)
    return parts


def check_for_updates(current_version):
    cache = read_cache()
    
    msg = None
    notified_version = cache.get("notified_version")
    if notified_version:
        try:
            if parse_version(notified_version) > parse_version(current_version):
                from pygitgo.utils.colors import YELLOW, RESET
                msg = f"  {YELLOW}GitGo update available:{RESET} {current_version} -> {notified_version}\n  Run: {upgrade_command()}"
        except Exception:
            pass

    if not should_check():
        return msg

    cache["last_check"] = datetime.now().isoformat()
    write_cache(cache)

    latest_version = get_latest_version()
    if not latest_version or latest_version == current_version:
        return msg

    try:
        current_parts = parse_version(current_version)
        latest_parts = parse_version(latest_version)

        if latest_parts > current_parts:
            cache["notified_version"] = latest_version
            write_cache(cache)
            from pygitgo.utils.colors import YELLOW, RESET
            msg = f"  {YELLOW}GitGo update available:{RESET} {current_version} -> {latest_version}\n  Run: {upgrade_command()}"
            return msg
    except (ValueError, AttributeError):
        pass

    return msg


def check_for_updates_background(current_version):
    # Scripts and CI never see the notice, so skip the network call there.
    isatty = getattr(sys.stdin, "isatty", None)
    if not (isatty and isatty()):
        return None
    thread = threading.Thread(target=check_for_updates, args=(current_version,), daemon=True)
    thread.start()
    # A daemon thread still inside urllib when Python shuts down can crash the
    # process (seen as a segfault on macOS), so give it a moment to finish.
    atexit.register(thread.join, REQUEST_TIMEOUT + 1)
    return thread
