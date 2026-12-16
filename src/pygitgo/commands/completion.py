"""`gitgo completion <shell>`: print a tab-completion script.

The script is generated from the argument parser, so commands, flags and choices
cannot drift from the real CLI. They are baked into the output: pressing Tab never
starts GitGo, and branch names are read from Git directly.

Branch names are untrusted input. None of the scripts may pass them through anything
that evaluates them (such as bash's `compgen -W`), and each one quotes what it inserts.
"""
import argparse
import sys

SHELLS = ("powershell", "bash", "zsh")

BRANCH = "@branch"
_BRANCH_ARGS = {"branch"}
_PREVIEWABLE = ("jump", "pull", "push", "sync")

SETUP = """\
Add one line to your shell's startup file, then open a new terminal.

  PowerShell   (run 'notepad $PROFILE' to open the file)
    gitgo completion powershell | Out-String | Invoke-Expression

  Bash         (~/.bashrc)
    eval "$(gitgo completion bash)"

  Zsh          (~/.zshrc)
    eval "$(gitgo completion zsh)"
"""


def build_tables(parser):
    """Describe the CLI as flat lookup tables that are easy to embed in any shell.

    Returns (commands, global_flags, flags, takes_value, words):
      flags[command]              long flags to offer
      takes_value[command]        flags whose next word is a value, not an argument
      words["command 0"]          what can fill that positional argument
      words["command --flag"]     what can follow that flag
    """
    subparsers = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))

    def long_flags(p):
        return sorted(
            flag for action in p._actions if action.help != argparse.SUPPRESS
            for flag in action.option_strings if flag.startswith("--")
        )

    commands = sorted(subparsers.choices)
    flags, takes_value, words = {}, {}, {}
    for command in commands:
        sub = subparsers.choices[command]
        offered = long_flags(sub)
        if command in _PREVIEWABLE:
            offered = sorted(offered + ["--dry-run", "--show-git"])
        flags[command] = offered

        valued, position = [], 0
        for action in sub._actions:
            if action.choices:
                options = " ".join(action.choices)
            elif action.dest in _BRANCH_ARGS:
                options = BRANCH
            else:
                options = ""

            if not action.option_strings:
                if options:
                    words[f"{command} {position}"] = options
                position += 1
            elif action.nargs is None:
                valued.extend(action.option_strings)
                for flag in action.option_strings:
                    if options:
                        words[f"{command} {flag}"] = options
        if valued:
            takes_value[command] = valued

    return commands, long_flags(parser), flags, takes_value, words


_BASH = r'''# GitGo tab completion for Bash. Load with: eval "$(gitgo completion bash)"
_gitgo_words() {
    case "$1" in
@WORDS@
    esac
}

_gitgo_flags() {
    case "$1" in
@FLAGS@
    esac
}

_gitgo_takes_value() {
    case "$1" in
@TAKES@
    esac
    return 1
}

_gitgo_add() {
    local quoted
    printf -v quoted '%q' "$1"
    if [[ "$quoted" == "$2"* ]]; then
        COMPREPLY[${#COMPREPLY[@]}]="$quoted"
    fi
}

_gitgo() {
    local cur="${COMP_WORDS[COMP_CWORD]}" cmd="" pending="" pos=0 i word list ref seen
    COMPREPLY=()

    for ((i = 1; i < COMP_CWORD; i++)); do
        word="${COMP_WORDS[i]}"
        if [[ -z "$cmd" ]]; then
            [[ "$word" == -* ]] || cmd="$word"
        elif [[ -n "$pending" ]]; then
            pending=""
        elif [[ "$word" == -* ]]; then
            _gitgo_takes_value "$cmd $word" && pending="$word"
        else
            pos=$((pos + 1))
        fi
    done

    if [[ -z "$cmd" ]]; then
        if [[ "$cur" == -* ]]; then list="@GLOBAL@"; else list="@COMMANDS@"; fi
    elif [[ -n "$pending" ]]; then
        list="$(_gitgo_words "$cmd $pending")"
    elif [[ "$cur" == -* ]]; then
        list="$(_gitgo_flags "$cmd")"
    else
        list="$(_gitgo_words "$cmd $pos")"
    fi

    if [[ "$list" == "@branch" ]]; then
        seen=$'\n'
        while IFS= read -r ref; do
            ref="${ref%$'\r'}"
            case "$ref" in
                refs/remotes/origin/HEAD) continue ;;
                refs/heads/*) ref="${ref#refs/heads/}" ;;
                refs/remotes/origin/*) ref="${ref#refs/remotes/origin/}" ;;
                *) continue ;;
            esac
            [[ "$seen" == *$'\n'"$ref"$'\n'* ]] && continue
            seen="$seen$ref"$'\n'
            _gitgo_add "$ref" "$cur"
        done < <(git for-each-ref --format='%(refname)' refs/heads refs/remotes/origin 2>/dev/null)
    else
        for word in $list; do
            _gitgo_add "$word" "$cur"
        done
    fi
}

complete -o default -F _gitgo gitgo gitgo.exe
'''


_ZSH = r'''# GitGo tab completion for Zsh. Load with: eval "$(gitgo completion zsh)"
if (( ! $+functions[compdef] )); then
    autoload -Uz compinit && compinit
fi

_gitgo() {
    local -A list_for flags_for takes_value
    list_for=(
@WORDS@
    )
    flags_for=(
@FLAGS@
    )
    takes_value=(
@TAKES@
    )

    local cur="${words[CURRENT]}" cmd="" pending="" list="" word key
    local -i pos=0 i
    local -a found

    for ((i = 2; i < CURRENT; i++)); do
        word="${words[i]}"
        key="$cmd $word"
        if [[ -z "$cmd" ]]; then
            [[ "$word" == -* ]] || cmd="$word"
        elif [[ -n "$pending" ]]; then
            pending=""
        elif [[ "$word" == -* ]]; then
            (( ${+takes_value[$key]} )) && pending="$word"
        else
            (( pos += 1 ))
        fi
    done

    if [[ -z "$cmd" ]]; then
        if [[ "$cur" == -* ]]; then list="@GLOBAL@"; else list="@COMMANDS@"; fi
    elif [[ -n "$pending" ]]; then
        key="$cmd $pending"
        list="${list_for[$key]}"
    elif [[ "$cur" == -* ]]; then
        list="${flags_for[$cmd]}"
    else
        key="$cmd $pos"
        list="${list_for[$key]}"
    fi

    if [[ -z "$list" ]]; then
        _files
        return
    fi

    if [[ "$list" == "@branch" ]]; then
        found=(${(f)"$(git for-each-ref --format='%(refname)' refs/heads refs/remotes/origin 2>/dev/null)"})
        found=(${found:#refs/remotes/origin/HEAD})
        found=(${found#refs/heads/})
        found=(${found#refs/remotes/origin/})
        found=(${(u)found})
    else
        found=(${=list})
    fi

    compadd -a found
}

compdef _gitgo gitgo
'''


_POWERSHELL = r'''# GitGo tab completion for PowerShell. Load with:
#   gitgo completion powershell | Out-String | Invoke-Expression
Register-ArgumentCompleter -Native -CommandName gitgo, gitgo.exe -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)

    $words = @{
@WORDS@
    }
    $flags = @{
@FLAGS@
    }
    $takesValue = @{
@TAKES@
    }

    $typed = @($commandAst.CommandElements | Select-Object -Skip 1 |
        Where-Object { $_.Extent.EndOffset -lt $cursorPosition } |
        ForEach-Object { $_.Extent.Text })

    $cmd = ''; $pending = ''; $pos = 0
    foreach ($word in $typed) {
        if (-not $cmd) {
            if (-not $word.StartsWith('-')) { $cmd = $word }
        } elseif ($pending) {
            $pending = ''
        } elseif ($word.StartsWith('-')) {
            if ($takesValue.ContainsKey("$cmd $word")) { $pending = $word }
        } else {
            $pos++
        }
    }

    $current = "$wordToComplete"
    if (-not $cmd) {
        $list = if ($current.StartsWith('-')) { '@GLOBAL@' } else { '@COMMANDS@' }
    } elseif ($pending) {
        $list = $words["$cmd $pending"]
    } elseif ($current.StartsWith('-')) {
        $list = $flags[$cmd]
    } else {
        $list = $words["$cmd $pos"]
    }
    if (-not $list) { return }

    if ($list -eq '@branch') {
        $found = @(git for-each-ref --format='%(refname)' refs/heads refs/remotes/origin 2>$null |
            Where-Object { $_ -ne 'refs/remotes/origin/HEAD' } |
            ForEach-Object { $_ -replace '^refs/heads/', '' -replace '^refs/remotes/origin/', '' } |
            Select-Object -Unique)
    } else {
        $found = -split $list
    }

    $prefix = $current.Trim("'", '"')
    foreach ($item in $found) {
        if (-not $item.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) { continue }
        $text = $item
        if ($item -notmatch '^[A-Za-z0-9._/+-]+$') {
            $text = "'" + [System.Management.Automation.Language.CodeGeneration]::EscapeSingleQuotedStringContent($item) + "'"
        }
        [System.Management.Automation.CompletionResult]::new($text, $item, 'ParameterValue', $item)
    }
}
'''


def render(parser, shell):
    commands, global_flags, flags, takes_value, words = build_tables(parser)
    valued = [f"{command} {flag}" for command, names in takes_value.items() for flag in names]

    if shell == "bash":
        template = _BASH
        word_lines = [f'        "{k}") echo "{v}" ;;' for k, v in words.items()]
        flag_lines = [f'        "{k}") echo "{" ".join(v)}" ;;' for k, v in flags.items()]
        take_lines = [f'        "{k}") return 0 ;;' for k in valued]
    elif shell == "zsh":
        template = _ZSH
        word_lines = [f"        '{k}' '{v}'" for k, v in words.items()]
        flag_lines = [f"        '{k}' '{' '.join(v)}'" for k, v in flags.items()]
        take_lines = [f"        '{k}' 1" for k in valued]
    else:
        template = _POWERSHELL
        word_lines = [f"        '{k}' = '{v}'" for k, v in words.items()]
        flag_lines = [f"        '{k}' = '{' '.join(v)}'" for k, v in flags.items()]
        take_lines = [f"        '{k}' = $true" for k in valued]

    for marker, value in (
        ("@WORDS@", "\n".join(word_lines)),
        ("@FLAGS@", "\n".join(flag_lines)),
        ("@TAKES@", "\n".join(take_lines)),
        ("@COMMANDS@", " ".join(commands)),
        ("@GLOBAL@", " ".join(global_flags)),
    ):
        template = template.replace(marker, value)
    return template


def completion_operation(parser, shell):
    text = render(parser, shell) if shell else SETUP
    # Bytes, because text mode on Windows would write CRLF and Bash cannot eval that.
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:
        sys.stdout.write(text)
    else:
        sys.stdout.flush()
        buffer.write(text.encode("utf-8"))
        buffer.flush()
