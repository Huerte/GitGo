"""Create local Git tags from an explicit name or a release manifest."""

import json
from pathlib import Path

from pygitgo.commands.git_core import ensure_inside_git_repository
from pygitgo.exceptions import GitCommandError, GitGoError
from pygitgo.utils.cli_io import write
from pygitgo.utils.executor import run_command

MANIFESTS = ("package.json", "pyproject.toml")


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


def _find_manifest():
    found = [Path(name) for name in MANIFESTS if Path(name).is_file()]
    if not found:
        raise GitGoError("No package.json or pyproject.toml found. Pass a PATH to --from-manifest.")
    if len(found) > 1:
        raise GitGoError("Both package.json and pyproject.toml found. Pass a PATH to --from-manifest.")
    return found[0]


def _read_version(path):
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(text) if path.name == "package.json" else _load_toml(text)
    except (OSError, ValueError) as exc:
        raise GitGoError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise GitGoError(f"No `version` field found in {path}.")
    if path.name == "package.json":
        return data.get("version")
    project = data.get("project")
    project = project if isinstance(project, dict) else {}
    tool = data.get("tool")
    poetry = tool.get("poetry") if isinstance(tool, dict) else None
    poetry = poetry if isinstance(poetry, dict) else {}
    version = project.get("version", poetry.get("version"))
    if version is None and "version" in (project.get("dynamic") or []):
        raise GitGoError(f"The version in {path} is not static (it is declared dynamic).")
    return version


def manifest_tag(filename=None):
    if filename is None:
        path = _find_manifest()
    else:
        path = Path(filename)
        if path.name not in MANIFESTS:
            raise GitGoError("Supported manifests are package.json and pyproject.toml.")
    version = _read_version(path)
    if version is None:
        raise GitGoError(f"No `version` field found in {path}.")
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
        tags = run_command(["git", "tag", "--list", "--sort=version:refname"]).rstrip()
        write(tags or "No tags yet.")
        return
    if not name or name.startswith("-"):
        raise GitGoError("Invalid tag name.")
    command = ["git", "tag"]
    if args.message is not None:
        command.extend(["-a", "-m", args.message])
    try:
        run_command(command + ["--", name], loading_msg=f"Creating tag {name}...", ok_text=f"Created tag {name}.")
    except GitCommandError as exc:
        # Show git's own message (invalid name, existing tag, no commits yet).
        raise GitGoError(exc.stderr or f"Could not create tag {name}.") from exc
