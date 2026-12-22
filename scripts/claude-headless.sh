#!/usr/bin/env bash
# The hardened unattended `claude -p` invocation, in one place.
#
# Usage:
#   claude-headless.sh --out <json-path> --max-turns <n> --max-budget-usd <n>
#                      [--model <name>] [--add-dir <dir>]... [--allowed-tools "<list>"]
#                      [--] "<prompt>"
#
# Every flag this script sets closes one recorded unattended-run failure mode:
#
#   --permission-mode auto           a run that stops to ask a question nobody
#   --permission-prompts none        can answer — print mode exits 0 on that,
#                                    so cron records success on a silent miss
#   CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0
#                                    print mode's ~10-minute background-wait
#                                    ceiling, which kills a long subagent (a
#                                    change-loop rail) mid-flight
#   --max-turns / --max-budget-usd   the fuses: a runaway run is bounded in both
#                                    turns and dollars, and both are REQUIRED —
#                                    an unattended run without a fuse is a blank
#                                    cheque, so this script refuses to guess one
#   --output-format json             the cost and turn record, written to --out
#                                    so the caller can account per run
#   --add-dir <dir>                  extra roots the run may touch (a worktree
#                                    pool outside the repo is the usual one);
#                                    repeatable, passed through in order
#   --allowed-tools "<list>"         the explicit allow-list; headless mode
#                                    denies anything outside it INSTEAD of
#                                    prompting, and a silently denied
#                                    `git switch -c` still exits 0 — keep it
#                                    explicit rather than trusting a mode
#   --model <name>                   default `opus`; callers override
#
# What this script deliberately does NOT do: judge success. A headless run that
# stops early exits 0 like any other. The caller's artifact gate — did the file
# the run was supposed to commit actually land on some ref? — is the only thing
# that decides, and `weekly-claude.sh --expect` is the reference implementation.
#
# stdout of `claude` goes to --out; its stderr and exit code pass through.
#
# Test seam: CLAUDE_HEADLESS_PATH_PREFIX, when set, is prepended to PATH so a
# fixture can substitute a stub `claude`. Test-only; unset in production.
set -euo pipefail

OUT=""
TURNS=""
BUDGET=""
MODEL="opus"
ALLOWED=""
ADD_DIRS=()

usage() {
  echo "usage: claude-headless.sh --out <json-path> --max-turns <n> --max-budget-usd <n> [--model <name>] [--add-dir <dir>]... [--allowed-tools \"<list>\"] [--] \"<prompt>\"" >&2
  exit 64
}

# Every option takes a non-empty value; an empty one is a caller bug (an unset
# variable expanded to "") and is reported as usage, not as a bare bash abort.
need() { [ -n "${2-}" ] || { echo "$1 needs a non-empty value" >&2; usage; }; }

DASHDASH=0
while [ $# -gt 1 ]; do
  case "$1" in
    --) DASHDASH=1; shift; break ;;
    --out) need "$1" "${2-}"; OUT="$2"; shift 2 ;;
    --max-turns) need "$1" "${2-}"; TURNS="$2"; shift 2 ;;
    --max-budget-usd) need "$1" "${2-}"; BUDGET="$2"; shift 2 ;;
    --model) need "$1" "${2-}"; MODEL="$2"; shift 2 ;;
    --add-dir) need "$1" "${2-}"; ADD_DIRS+=("$2"); shift 2 ;;
    --allowed-tools) need "$1" "${2-}"; ALLOWED="$2"; shift 2 ;;
    --*) echo "unknown option: $1" >&2; usage ;;
    *) break ;;
  esac
done
[ $# -eq 1 ] || usage
PROMPT="$1"
# A prompt that starts with dashes is only accepted after `--`; without it, it
# is almost certainly a misspelled option.
if [ "$DASHDASH" -eq 0 ]; then case "$PROMPT" in --*) usage ;; esac; fi
[ -n "$OUT" ] && [ -n "$TURNS" ] && [ -n "$BUDGET" ] || usage

if [ -n "${CLAUDE_HEADLESS_PATH_PREFIX:-}" ]; then
  export PATH="$CLAUDE_HEADLESS_PATH_PREFIX:$PATH"
fi

ARGS=(-p "$PROMPT"
  --model "$MODEL"
  --permission-mode auto
  --permission-prompts none
  --max-turns "$TURNS"
  --max-budget-usd "$BUDGET"
  --output-format json)
for d in "${ADD_DIRS[@]+"${ADD_DIRS[@]}"}"; do ARGS+=(--add-dir "$d"); done
if [ -n "$ALLOWED" ]; then ARGS+=(--allowedTools "$ALLOWED"); fi

mkdir -p "$(dirname "$OUT")"
rc=0
CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 claude "${ARGS[@]}" >"$OUT" || rc=$?
exit "$rc"
