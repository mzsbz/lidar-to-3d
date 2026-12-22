#!/bin/sh
# The project's toolchain, behind one seam the harness calls.
#
# The harness's own scripts run on node built-ins only. Everything that depends
# on what the project is built with goes through this file:
#
#   sh scripts/project.sh setup   install the project's dependencies in a fresh
#                                 worktree (the propose and apply rails run it)
#   sh scripts/project.sh gates   lint, typecheck and test; the pre-push hook
#                                 and CI run it
#
# This file is the project's own: `update` never touches it. The tools come from
# flake.nix, the Python packages from uv.lock.
#
# POSIX sh: git runs the pre-push hook through its own bundled sh, incl. on
# Windows.
set -e

# A project that carries a flake.nix runs its commands inside it, wherever this
# was called from.
if [ -f flake.nix ] && [ -z "${IN_NIX_SHELL:-}" ]; then
  exec nix develop --command sh "$0" "$@"
fi

case "$1" in
  setup)
    uv sync --locked
    ;;
  gates)
    echo "[gates] lint (ruff)..."
    ruff check src tests
    ruff format --check src tests
    echo "[gates] typecheck (pyright)..."
    pyright
    echo "[gates] tests (pytest)..."
    uv run --locked pytest
    ;;
  *)
    echo "usage: sh scripts/project.sh setup|gates" >&2
    exit 2
    ;;
esac
