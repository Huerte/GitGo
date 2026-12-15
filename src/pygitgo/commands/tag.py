"""Create local Git tags from an explicit name or a release manifest."""

import json
from pathlib import Path

from pygitgo.commands.git_core import ensure_inside_git_repository
from pygitgo.exceptions import GitGoError
from pygitgo.utils.cli_io import write
from pygitgo.utils.executor import run_command


def _load_toml(text):
    # Imported lazily: main.py imports this module at startup, and tomli may be
    # missing on Python 3.8-3.10, which must not break unrelated commands.
    try:
        import tomllib
    except ImportError:
        try:
            import tomli as tomllib
        except ImportError:
            raise GitGoError("Reading pyproject.toml needs the `tomli` package on Python 3.10 or older.")
    return tomllib.loads(text)


def manifest_tag(filename=None):
    if filename is None:
        candidates = [Path(name) for name in ("package.json", "pyproject.toml") if Path(name).is_file()]
        if len(candidates) != 1:
            raise GitGoError("Specify one package.json or pyproject.toml with --from-manifest PATH.")
        path = candidates[0]
    else:
        path = Path(filename)
        if path.name not in ("package.json", "pyproject.toml"):
            raise GitGoError("Supported manifests are package.json and pyproject.toml.")
    try:
        text = path.read_text(encoding="utf-8")
        if path.name == "package.json":
            version = json.loads(text)["version"]
        else:
            data = _load_toml(text)
            version = data.get("project", {}).get("version") or data["tool"]["poetry"]["version"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise GitGoError(f"Cannot read a static version from {path}: {exc}") from exc
    if not isinstance(version, str):
        raise GitGoError(f"Expected a version string in {path}.")
    number = version[1:] if version.startswith("v") else version
    if not number[:1].isdigit():
        raise GitGoError(f"Expected a version such as 1.2.3 or v1.2.3 in {path}.")
    return f"v{number}"


def tag_operation(args):
    ensure_inside_git_repository()
    name = args.name
    if args.from_manifest is not None:
        name = manifest_tag(args.from_manifest or None)
    if name is None:
        if args.message is not None:
            raise GitGoError("Supply a tag name or --from-manifest with -m.")
        write(run_command(["git", "tag", "--list"]).rstrip())
        return
    if not name or name.startswith("-"):
        raise GitGoError("Invalid tag name.")
    command = ["git", "tag"]
    if args.message is not None:
        command.extend(["-a", "-m", args.message])
    run_command(command + ["--", name], loading_msg=f"Creating tag {name}...", ok_text=f"Created tag {name}.")
