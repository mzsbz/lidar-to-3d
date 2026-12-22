#!/bin/sh
# watch-pr.sh — the merge watch /opsx:archive runs on an open pull request.
#
# Blocks, at zero model tokens, until a pull request reaches an outcome the
# parent session must act on, then prints exactly ONE line and exits 0:
#
#   MERGED | CLOSED                 the PR's final state
#   CHECKS_FAILED <names>           one or more checks failed
#   CHECKS_MISSING                  no check registered within the wait
#   CONFLICT                        the PR no longer merges into its base
#   <state> CHANGES_REQUESTED       a new changes-requested review round
#   WATCH_EXPIRED <last seen>       the deadline passed with no outcome
#
# Usage:   sh scripts/watch-pr.sh <pr-number>
#
# Baselines, both empty on the first arm. The parent sets them only when it
# re-arms after handling an event, so the watch does not fire again on the
# event it was just handed:
#   BASE_OID         PR head SHA captured at handling time; phase 0 waits for
#                    the head to move off it (the fix push) before watching CI
#   BASE_REVIEW_TS   submittedAt of the handled CHANGES_REQUESTED review; only
#                    a strictly newer review round is reported
#
# Tuning (seconds):
#   WATCH_DEADLINE_S      whole-run deadline, default 21600 (6 h)
#   WATCH_CHECKS_WAIT_S   how long to wait for checks to register, default 180;
#                         0 skips the wait
#   WATCH_CHECKS_POLL_S   poll interval while waiting for checks, default 5
#   WATCH_NAP_S           first poll interval, default 15; doubles to
#   WATCH_NAP_MAX_S       the cap, default 300
#
# POSIX sh. Uses raw `gh`: it needs `gh pr checks --watch` and JSON output.

set -u

PR=${1:-}
case "$PR" in
  '' | *[!0-9]*)
    echo "usage: sh scripts/watch-pr.sh <pr-number>" >&2
    exit 2
    ;;
esac

BASE_OID=${BASE_OID:-}
BASE_REVIEW_TS=${BASE_REVIEW_TS:-}
DEADLINE=${WATCH_DEADLINE_S:-21600}
CHECKS_WAIT=${WATCH_CHECKS_WAIT_S:-180}
CHECKS_POLL=${WATCH_CHECKS_POLL_S:-5}
NAP_START=${WATCH_NAP_S:-15}
NAP_MAX=${WATCH_NAP_MAX_S:-300}

t0=$(date +%s) # before phase 0, so the deadline spans every phase

expired() { [ $(($(date +%s) - t0)) -ge "$DEADLINE" ]; }

nap=$NAP_START
backoff() {
  sleep "$nap"
  nap=$((nap * 2))
  if [ "$nap" -gt "$NAP_MAX" ]; then nap=$NAP_MAX; fi
}

# True when $1 sorts strictly after $2. ISO-8601 UTC timestamps sort as text.
newer() {
  [ "$1" != "$2" ] && [ "$(printf '%s\n%s\n' "$1" "$2" | LC_ALL=C sort | tail -n 1)" = "$1" ]
}

# GitHub answers UNKNOWN while it works this out; only a definite no counts.
conflicting() {
  [ "$(gh pr view "$PR" --json mergeable -q .mergeable 2>/dev/null)" = CONFLICTING ]
}

# Phase 0 — wait for the fix push. A no-op unless re-armed with BASE_OID.
if [ -n "$BASE_OID" ]; then
  nap=$NAP_START
  while [ "$(gh pr view "$PR" --json headRefOid -q .headRefOid 2>/dev/null)" = "$BASE_OID" ]; do
    if expired; then
      echo "WATCH_EXPIRED PENDING_PUSH"
      exit 0
    fi
    backoff
  done
fi

# Phase 1a — wait for checks to register. For a few seconds after a PR opens
# or a commit is pushed, the head has no check runs; `gh pr checks --watch`
# then exits non-zero at once and nothing reads as failed, so without this wait
# a red run is never noticed.
if [ "$CHECKS_WAIT" -gt 0 ]; then
  w0=$(date +%s)
  while :; do
    n=$(gh pr checks "$PR" --json name -q length 2>/dev/null)
    case "$n" in '' | *[!0-9]*) n=0 ;; esac
    if [ "$n" -gt 0 ]; then break; fi
    if [ $(($(date +%s) - w0)) -ge "$CHECKS_WAIT" ]; then
      # GitHub runs no pull_request workflow on a PR that conflicts.
      if conflicting; then echo "CONFLICT"; else echo "CHECKS_MISSING"; fi
      exit 0
    fi
    sleep "$CHECKS_POLL"
  done
fi

# Phase 1b — block on CI. A non-zero --watch exit is not proof of failure (the
# PR can merge mid-watch, checks can be cancelled, gh can hit a network error),
# so report CHECKS_FAILED only when a check's bucket really reads `fail`.
if ! gh pr checks "$PR" --watch >/dev/null 2>&1; then
  failed=$(gh pr checks "$PR" --json name,bucket -q '[.[]|select(.bucket=="fail").name]|join(" ")' 2>/dev/null)
  if [ -n "$failed" ]; then
    echo "CHECKS_FAILED $failed"
    exit 0
  fi
fi

# Phase 2 — poll for the merge or a new review round.
nap=$NAP_START
while :; do
  s=$(gh pr view "$PR" --json state,reviewDecision -q '[.state, .reviewDecision // ""] | join(" ")' 2>/dev/null)
  case "$s" in
    MERGED* | CLOSED*)
      echo "$s"
      exit 0
      ;;
    *CHANGES_REQUESTED*)
      # GitHub keeps reviewDecision at CHANGES_REQUESTED until the reviewer
      # re-reviews, so after a fix push only a newer round is an event.
      ts=$(gh pr view "$PR" --json reviews -q '[.reviews[]|select(.state=="CHANGES_REQUESTED").submittedAt]|max // ""' 2>/dev/null)
      if [ -z "$BASE_REVIEW_TS" ] || newer "$ts" "$BASE_REVIEW_TS"; then
        echo "$s"
        exit 0
      fi
      ;;
  esac
  if conflicting; then
    echo "CONFLICT"
    exit 0
  fi
  if expired; then
    echo "WATCH_EXPIRED $s"
    exit 0
  fi
  backoff
done
