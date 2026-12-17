<div align="center">

  ![GitGo Banner](assets/banner.png)
  
  ### Stop typing the same five Git commands. Run one instead.
  
  [![Tests](https://github.com/Huerte/GitGo/actions/workflows/tests.yml/badge.svg)](https://github.com/Huerte/GitGo/actions)
  [![Codecov](https://codecov.io/gh/Huerte/GitGo/branch/main/graph/badge.svg)](https://codecov.io/gh/Huerte/GitGo)
  [![PyPI version](https://img.shields.io/pypi/v/pygitgo?color=blue&label=PyPI)](https://pypi.org/project/pygitgo)
  [![PyPI Downloads](https://img.shields.io/pypi/dm/pygitgo?color=blue)](https://pypi.org/project/pygitgo)
  [![Winget](https://img.shields.io/badge/winget-Huerte.GitGo-blue?logo=windows&logoColor=white)](https://github.com/microsoft/winget-pkgs/tree/master/manifests/h/Huerte/GitGo)  
  [![GitGo on The Terminal Index](https://cli.masoko.net/badge/gitgo.svg)](https://cli.masoko.net/tools/gitgo/)
  [![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
  [![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
  [![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS%20%7C%20Termux-lightgrey)](https://github.com/Huerte/GitGo)
  [![GitHub Sponsors](https://img.shields.io/github/sponsors/Huerte?label=Sponsor&logo=github&color=EA4AAA)](https://github.com/sponsors/Huerte)
  [![Ko-fi](https://img.shields.io/badge/Ko--fi-F16061?logo=ko-fi&logoColor=white)](https://ko-fi.com/huerte)
  
  **DANGER-red prompts before destructive operations, safe `Ctrl+C` cleanup, and `undo pull` / `resolve --abort` to put your branch back where it was.**
  
  [Report Bug](https://github.com/Huerte/GitGo/issues) · [Request Feature](https://github.com/Huerte/GitGo/issues)
  
  [Star on GitHub](https://github.com/Huerte/GitGo/stargazers) · [Support on Ko-fi](https://ko-fi.com/huerte)

</div>

---

GitGo turns the Git routines you repeat every day into one command each. It works with any Git host, asks before it does anything destructive, and tells you what to run next.

```bash
# Instead of this:
git add -A && git commit -m "fix login" && git push -u origin main

# Run this:
gitgo push "fix login"
```

![GitGo demo](assets/demo.gif)

## Install

| Platform | Command |
|----------|---------|
| **Windows** | `winget install gitgo` |
| **Linux, macOS, Termux** | `curl -sSL https://raw.githubusercontent.com/Huerte/GitGo/main/install.sh \| bash` |
| **Any, with pipx** | `pipx install pygitgo` |

You need Git 2.22 or newer. Python 3.8+ is needed too, except with winget.

<details>
<summary>Other ways to install</summary>

**Windows install script** (requires Python):

```powershell
irm https://raw.githubusercontent.com/Huerte/GitGo/main/install.ps1 | iex
```

**pip:**

```bash
pip install pygitgo
```

**From source:**

```bash
git clone https://github.com/Huerte/GitGo.git
cd GitGo
pip install -e .
```

The install scripts use an isolated virtual environment in `~/.gitgo/venv`, so they don't touch your system Python packages.

</details>

## Quick start

```bash
gitgo user login                # once per machine: SSH key + your Git identity
gitgo clone owner/repo          # get a project (or: gitgo new my-app python)
gitgo status                    # see what changed and what to run next
gitgo push "what I changed"     # stage, commit, and push
gitgo undo                      # changed your mind
```

First time? The [Login Guide](docs/login-guide.md) walks through `user login` with screenshots.

## Features

<table>
  <tr>
    <td width="50%" valign="top">
      <b>Add, commit, and push at once</b><br>
      <img src="assets/screenshots/push.png" alt="gitgo push staging, committing and pushing two files">
    </td>
    <td width="50%" valign="top">
      <b>Undo the last thing GitGo did</b><br>
      <img src="assets/screenshots/history.png" alt="gitgo history and gitgo undo asking for confirmation before removing a push">
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <b>Stops you from pushing secrets</b><br>
      <img src="assets/screenshots/secret-guard.png" alt="gitgo push stopping because a .env file is about to be committed">
    </td>
    <td width="50%" valign="top">
      <b>Tells you what to do on a conflict</b><br>
      <img src="assets/screenshots/conflict.png" alt="gitgo pull hitting a merge conflict and listing the steps to fix or cancel it">
    </td>
  </tr>
</table>

| I want to | Run |
|-----------|-----|
| [See where I am](docs/features.md#see-where-you-are) | `gitgo status` |
| [Commit and push](docs/features.md#commit-and-push) | `gitgo push "message"` |
| [Pull, commit, and push together](docs/commands.md#gitgo-sync) | `gitgo sync "message"` |
| [Switch branches mid-work](docs/features.md#switch-branches) | `gitgo jump` |
| [Park unfinished work](docs/features.md#save-work-for-later) | `gitgo state save "name"` |
| [Fix a merge conflict](docs/features.md#fix-a-merge-conflict) | `gitgo resolve` |
| [Undo a mistake](docs/features.md#undo-a-mistake) | `gitgo undo` |
| [Read the history](docs/features.md#read-the-history) | `gitgo log --graph` |
| [Find what's wrong with my repo](docs/features.md#find-problems) | `gitgo doctor` |
| [Preview before running](docs/features.md#preview-first) | `gitgo push --dry-run` |
| [Start a project and put it on GitHub](docs/commands.md#gitgo-new) | `gitgo new my-app python` |

## Docs

- **[Feature tour](docs/features.md)**: each feature in a few lines, with a screenshot
- **[Command reference](docs/commands.md)**: every command, flag, and setting
- **[Login guide](docs/login-guide.md)**: SSH keys and Verified commits, step by step
- **[Troubleshooting](docs/troubleshooting.md)**: errors and how to fix them
- **[Changelog](CHANGELOG.md)**: what's new

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), or the [First Contribution Walkthrough](docs/first-contribution.md) if you have never opened a pull request.

<a href="../../graphs/contributors">
  <img src="https://contrib.rocks/image?repo=Huerte/GitGo" alt="Contributors">
</a>

## License

Distributed under the **GPLv3** License. See [`LICENSE`](LICENSE) for details.
