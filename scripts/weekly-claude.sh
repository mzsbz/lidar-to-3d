#!/usr/bin/env bash
# Cron entrypoint for the weekly Claude routines (/weekly:hygiene, /weekly:report).
# Usage: weekly-claude.sh [--require-clean] [--expect <path-template>]
#                         [--max-turns <n>] [--max-budget-usd <n>] [--] "<prompt>"
#
#   --require-clean   Fail fast (exit 65) without invoking claude if the repo's
#                     working tree is dirty. Use for routines that refuse to run
#                     on a dirty tree anyway (/weekly:hygiene) — a headless run
#                     can't answer the "commit or stash?" question, so asking it
#                     just burns the run and exits 0.
#   --expect <path>   Repo-relative artifact the run must have COMMITTED (on any
#                     ref — the routines commit to side branches) for the run to
#                     count as success; "{date}" expands to today's YYYY-MM-DD.
#                     A headless claude -p that stops early (interactive question,
#                     denied permission) still exits 0, so without this check cron
#                     records success on a silent miss. On a miss: exit 66 and a
#                     MISSED-* marker file in $LOG_DIR.
#   --max-turns       Turn fuse for the run (default 250).
#   --max-budget-usd  Dollar fuse for the run (default 25). Both fuses always
#                     apply — a cron job with no ceiling is a blank cheque.
#
# The `claude -p` invocation itself lives in `scripts/claude-headless.sh`, which
# owns every unattended-run flag (auto permission mode with prompting disabled,
# the background-wait ceiling, JSON output, the fuses). This wrapper adds only
# what cron needs around it: PATH repair, the log, the dirty-tree refusal, the
# artifact gate, and the routines' allowed-tools list.
#
# A project's own toolchain, set on the cron line:
#   WEEKLY_CLAUDE_EXTRA_TOOLS   more allowed tools, e.g. 'Bash(uv:*)'
#   WEEKLY_CLAUDE_PATH_PREFIX   directories put first on PATH, after the cron
#                               PATH repair (the tests use it for a stub claude)
set -euo pipefail

REQUIRE_CLEAN=0
EXPECT=""
TURNS=250
BUDGET=25
while [ $# -gt 1 ]; do
  case "$1" in
    --) shift; break ;;
    --require-clean) REQUIRE_CLEAN=1; shift ;;
    --expect) EXPECT="$2"; shift 2 ;;
    --max-turns) TURNS="$2"; shift 2 ;;
    --max-budget-usd) BUDGET="$2"; shift 2 ;;
    *) echo "unknown option: $1" >&2; exit 64 ;;
  esac
done
PROMPT="${1:?usage: weekly-claude.sh [--require-clean] [--expect <path>] [--max-turns <n>] [--max-budget-usd <n>] \"<prompt>\"}"

# Derived, not hardcoded: this script lives in <repo>/scripts/, so the repo root
# is one level up and the log dir is keyed by the repo directory name.
REPO="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$HOME/.local/state/$(basename "$REPO")-weekly"
mkdir -p "$LOG_DIR"
STAMP="$(date +%Y-%m-%d-%H%M%S)"
LOG="$LOG_DIR/$STAMP.log"
RESULT="$LOG_DIR/$STAMP.json"
EXPECT="${EXPECT//\{date\}/$(date +%F)}"

# cron's PATH lacks fnm-managed node and claude
export PATH="$HOME/.local/share/fnm:$HOME/.local/bin:/run/current-system/sw/bin:/usr/local/bin:/usr/bin:/bin"
command -v fnm >/dev/null && eval "$(fnm env)"
if [ -n "${WEEKLY_CLAUDE_PATH_PREFIX:-}" ]; then
  export PATH="$WEEKLY_CLAUDE_PATH_PREFIX:$PATH"
fi

# The routines' wrap-up needs branch/commit/push/PR plumbing; headless mode
# denies anything outside this list instead of prompting. Keep it explicit: a
# run can be silently blocked on plumbing like `git switch -c` or `git fetch`
# and still exit 0.
ALLOWED_TOOLS='Bash(git:*) Bash(npm:*) Bash(npx:*) Bash(node:*) Bash(gh:*) Bash(treehouse:*) Bash(openspec:*) Bash(ls:*) Bash(cat:*) Bash(grep:*) Bash(rg:*) Bash(find:*) Bash(head:*) Bash(tail:*) Bash(wc:*) Bash(sed:*) Bash(sort:*) Bash(cut:*) Bash(diff:*) Bash(sh:*) Bash(mkdir:*) Bash(rm:*) Read Write Edit Glob Grep Agent'
ALLOWED_TOOLS="$ALLOWED_TOOLS${WEEKLY_CLAUDE_EXTRA_TOOLS:+ $WEEKLY_CLAUDE_EXTRA_TOOLS}"

# /weekly:hygiene can go on to /opsx:propose, which works in a treehouse worktree.
POOL_ARGS=()
if [ -d "$HOME/.treehouse" ]; then POOL_ARGS=(--add-dir "$HOME/.treehouse"); fi

cd "$REPO"
status=0
{
  echo "=== $(date -Is) prompt: $PROMPT"
  if [ "$REQUIRE_CLEAN" -eq 1 ] && [ -n "$(git status --porcelain)" ]; then
    status=65
    echo "=== MISSED: working tree dirty, run not attempted (fix the tree, then re-run: $0 ${EXPECT:+--expect $EXPECT }\"$PROMPT\")"
    git status --porcelain
    touch "$LOG_DIR/MISSED-$(date +%F)-dirty-tree"
  else
    bash "$REPO/scripts/claude-headless.sh" \
      --out "$RESULT" \
      --max-turns "$TURNS" \
      --max-budget-usd "$BUDGET" \
      --allowed-tools "$ALLOWED_TOOLS" \
      ${POOL_ARGS[@]+"${POOL_ARGS[@]}"} \
      -- "$PROMPT" || status=$?
    echo "=== result: $RESULT"
    cat "$RESULT" 2>/dev/null || true
    echo
    # A zero exit is NOT success: a headless run that stops early exits 0. The
    # artifact gate below is what decides.
    if [ -n "$EXPECT" ] && [ "$status" -eq 0 ] && [ -z "$(git log --all --oneline -1 -- "$EXPECT")" ]; then
      status=66
      echo "=== MISSED: expected artifact $EXPECT was never committed on any ref — the headless run stopped early (see result above)"
      touch "$LOG_DIR/MISSED-$(date +%F)-artifact"
    fi
  fi
  echo "=== exit $status at $(date -Is)"
} >>"$LOG" 2>&1
exit "$status"
