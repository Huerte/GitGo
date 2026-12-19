"""Build the GitGo download site into a folder GitHub Pages can serve.

Reads the latest GitHub release and the latest PyPI upload, fills the
placeholders in site/index.html, and copies the page, its styles and the
screenshots into the output folder. Uses only the standard library.

    python scripts/build_site.py            # writes _site/
    python scripts/build_site.py --out dist-site

Set GITHUB_TOKEN to avoid the API's anonymous rate limit. With no network,
the build still works: it falls back to the version in pyproject.toml and
to links that always point at the newest release.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "Huerte/GitGo")
PYPI_NAME = "pygitgo"
ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

GH = f"https://github.com/{REPO}"
OWNER, NAME = REPO.split("/")
SITE_URL = f"https://{OWNER.lower()}.github.io/{NAME}/"
RAW = f"https://raw.githubusercontent.com/{REPO}/main"
PYPI_URL = f"https://pypi.org/project/{PYPI_NAME}/"
PYPISTATS_URL = f"https://pypistats.org/packages/{PYPI_NAME}"


def fetch_json(url: str) -> dict | None:
    headers = {"Accept": "application/json", "User-Agent": "gitgo-site-build"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
            return json.load(r)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        print(f"warning: could not read {url}: {e}", file=sys.stderr)
        return None


def local_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    return m.group(1) if m else "0.0.0"


def human_size(n: int | None) -> str:
    if not n:
        return ""
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("bytes", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def long_date(iso: str | None) -> str:
    if not iso:
        return ""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d:%B} {d.day}, {d.year}"


# --- a small Markdown subset, enough for release notes ---------------------

def inline_md(text: str) -> str:
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2">\1</a>',
        text,
    )
    return text


def render_md(md: str) -> str:
    out: list[str] = []
    in_list = False
    para: list[str] = []

    def flush_para() -> None:
        if para:
            out.append(f"<p>{inline_md(' '.join(para))}</p>")
            para.clear()

    for raw in md.replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        bullet = re.match(r"^[-*]\s+(.*)", line)
        if bullet:
            flush_para()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_md(bullet.group(1))}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if not line:
            flush_para()
        elif line.startswith("#"):
            flush_para()
            title = line.lstrip("#").strip()
            # The site already has its own heading for this section.
            if title.lower().rstrip("?!") not in ("what's new", "whats new"):
                out.append(f"<h3>{inline_md(title)}</h3>")
        else:
            para.append(line)
    flush_para()
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


# --- release files -----------------------------------------------------------

def classify(name: str) -> tuple[str, str]:
    """Return (os, arch) for a release file name."""
    n = name.lower()
    arch = "ARM64" if re.search(r"arm64|aarch64", n) else "x64"
    if n.endswith((".exe", ".msi")) or "win" in n:
        return "windows", arch
    if re.search(r"mac|darwin|osx", n) or n.endswith((".dmg", ".pkg")):
        return "macos", arch
    if "linux" in n or n.endswith((".deb", ".rpm", ".appimage")):
        return "linux", arch
    return "other", arch


OS_LABEL = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "other": "Any"}


def collect(version_hint: str) -> dict:
    release = fetch_json(f"https://api.github.com/repos/{REPO}/releases/latest") or {}
    pypi = fetch_json(f"https://pypi.org/pypi/{PYPI_NAME}/json") or {}

    tag = release.get("tag_name") or f"v{version_hint}"
    version = tag.lstrip("v")

    files = []
    for a in release.get("assets", []):
        os_name, arch = classify(a["name"])
        digest = (a.get("digest") or "").removeprefix("sha256:")
        files.append({
            "name": a["name"],
            "os": os_name,
            "arch": arch,
            "label": f"{OS_LABEL[os_name]} {arch}" if os_name != "other" else "Any",
            "kind": "Standalone program" if a["name"].endswith(".exe") else "Download",
            "url": a["browser_download_url"],
            "size": a.get("size"),
            "sha256": digest,
        })

    if not files:
        # No API access at build time: the newest release's exe is still
        # reachable through GitHub's "latest" redirect.
        files.append({
            "name": "gitgo.exe", "os": "windows", "arch": "x64", "label": "Windows x64",
            "kind": "Standalone program",
            "url": f"{GH}/releases/latest/download/gitgo.exe", "size": None, "sha256": "",
        })

    if pypi.get("info", {}).get("version") == version:
        for u in pypi.get("urls", []):
            wheel = u["filename"].endswith(".whl")
            files.append({
                "name": u["filename"], "os": "other", "arch": "", "label": "Any, Python 3.8+",
                "kind": "Python wheel" if wheel else "Source archive",
                "url": u["url"], "size": u.get("size"),
                "sha256": u.get("digests", {}).get("sha256", ""),
            })

    for script, label in (("install.sh", "macOS, Linux, Termux"), ("install.ps1", "Windows")):
        files.append({
            "name": script, "os": "other", "arch": "", "label": label,
            "kind": "Install script", "url": f"{RAW}/{script}", "size": None, "sha256": "",
        })

    return {
        "version": version,
        "tag": tag,
        "date": long_date(release.get("published_at")),
        "date_iso": (release.get("published_at") or "")[:10],
        "release_url": release.get("html_url") or f"{GH}/releases/latest",
        "notes_html": render_md(release.get("body") or ""),
        "files": files,
    }


def files_table(files: list[dict]) -> str:
    rows = []
    for f in files:
        sha = (
            f'<button class="sha" type="button" data-copy="{f["sha256"]}" '
            f'title="Copy the full SHA-256">{f["sha256"][:12]}&hellip;</button>'
            if f["sha256"] else '<span class="dim">&mdash;</span>'
        )
        rows.append(
            "<tr>"
            f'<td><a href="{html.escape(f["url"])}">{html.escape(f["name"])}</a></td>'
            f"<td>{html.escape(f['kind'])}</td>"
            f"<td>{html.escape(f['label'])}</td>"
            f'<td class="num">{human_size(f["size"]) or "<span class=dim>&mdash;</span>"}</td>'
            f"<td>{sha}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def compact(n: int) -> str:
    """12,345 -> 12.3k, so the numbers stay short in a narrow box."""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1000:.1f}k"
    return f"{n:,}"


def stats_section() -> str:
    """A strip of real numbers. A figure that cannot be fetched is left out, never invented."""
    recent = (fetch_json(f"https://pypistats.org/api/packages/{PYPI_NAME}/recent") or {}).get("data") or {}
    repo = fetch_json(f"https://api.github.com/repos/{REPO}") or {}
    releases = fetch_json(f"https://api.github.com/repos/{REPO}/releases?per_page=100")
    pypi_info = (fetch_json(f"https://pypi.org/pypi/{PYPI_NAME}/json") or {}).get("info") or {}

    items: list[tuple[str, str]] = []
    if recent.get("last_month"):
        items.append((compact(recent["last_month"]), "PyPI downloads, last 30 days"))
    if recent.get("last_week"):
        items.append((compact(recent["last_week"]), "PyPI downloads, last 7 days"))
    if isinstance(releases, list):
        total = sum(a.get("download_count", 0) for r in releases for a in r.get("assets", []))
        if total:
            items.append((compact(total), "GitHub release downloads"))
    if repo.get("stargazers_count"):
        items.append((compact(repo["stargazers_count"]), "GitHub stars"))
    if pypi_info.get("requires_python"):
        items.append((html.escape(pypi_info["requires_python"].replace(">=", "") + "+"), "Python versions"))
    if not items:
        return ""

    cells = "\n".join(f'    <div class="stat"><strong>{v}</strong><span>{label}</span></div>' for v, label in items)
    return (
        '<section class="stats" aria-label="GitGo in numbers">\n'
        '  <div class="wrap">\n'
        f'  <div class="stats-grid">\n{cells}\n  </div>\n'
        f'  <p class="stats-note">Download counts from <a href="{PYPISTATS_URL}">pypistats.org</a> '
        f'and <a href="{GH}/releases">GitHub releases</a>, refreshed every day. '
        f'Package: <a href="{PYPI_URL}">pypi.org/project/{PYPI_NAME}</a>.</p>\n'
        '  </div>\n'
        '</section>'
    )


def build(out: Path) -> None:
    data = collect(local_version())
    win = next((f for f in data["files"] if f["os"] == "windows" and f["arch"] == "x64"), None)
    native = {os_name: next((f for f in data["files"] if f["os"] == os_name), None)
              for os_name in ("macos", "linux")}

    def native_button(os_name: str) -> str:
        f = native[os_name]
        if not f:
            return ""
        return (f'<a class="btn btn-ghost" href="{html.escape(f["url"])}" download>'
                f'Download {html.escape(f["name"])}</a>')

    values = {
        "VERSION": data["version"],
        "TAG": data["tag"],
        "RELEASE_DATE": data["date"] or "",
        "RELEASE_DATE_ISO": data["date_iso"],
        "RELEASE_URL": data["release_url"],
        "RELEASE_NOTES": data["notes_html"] or
            f'<p>See the <a href="{GH}/blob/main/CHANGELOG.md">changelog</a>.</p>',
        "WIN_URL": win["url"] if win else f"{GH}/releases/latest",
        "WIN_NAME": win["name"] if win else "gitgo.exe",
        "WIN_SIZE": human_size(win["size"]) if win else "",
        "MAC_NATIVE": native_button("macos"),
        "LINUX_NATIVE": native_button("linux"),
        "FILES_ROWS": files_table(data["files"]),
        "REPO_URL": GH,
        "SITE_URL": SITE_URL,
        "RAW_URL": RAW,
        "PYPI_URL": PYPI_URL,
        "STATS": stats_section(),
        "BUILD_YEAR": str(datetime.now().year),
    }

    # Empty the folder rather than delete it, so a preview server running in it keeps working.
    out.mkdir(parents=True, exist_ok=True)
    for old in out.iterdir():
        shutil.rmtree(old) if old.is_dir() else old.unlink()

    for item in SITE.iterdir():
        if item.name == "index.html":
            continue
        (shutil.copytree if item.is_dir() else shutil.copy2)(item, out / item.name)

    page = (SITE / "index.html").read_text(encoding="utf-8")
    page = re.sub(r"\{\{\s*([A-Z_]+)\s*\}\}", lambda m: values[m.group(1)], page)
    (out / "index.html").write_text(page, encoding="utf-8")

    media = out / "media"
    media.mkdir()
    shutil.copy2(ROOT / "assets" / "banner.png", media / "banner.png")
    shutil.copy2(ROOT / "assets" / "demo.gif", media / "demo.gif")
    shutil.copytree(ROOT / "assets" / "screenshots", media / "screenshots",
                    ignore=shutil.ignore_patterns("commands"))

    (out / "release.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Built GitGo {data['version']} site into {out} with {len(data['files'])} files listed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", default=str(ROOT / "_site"), help="output folder (default: _site)")
    build(Path(p.parse_args().out))
