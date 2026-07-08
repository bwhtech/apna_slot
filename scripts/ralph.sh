#!/usr/bin/env bash
#
# ralph.sh — run the prompt.md prompt through Claude Code in a loop.
#
# Usage: ./ralph.sh <max_iterations>
#
# Loops up to <max_iterations> times. Each iteration feeds prompt.md to
# Claude Code. If any run emits "complete" (case-insensitive), the loop
# stops immediately.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROMPT_FILE="$SCRIPT_DIR/prompt.md"
QA_PROMPT_FILE="$SCRIPT_DIR/qa_prompt.md"

max_iterations="${1:-}"

if [[ -z "$max_iterations" || ! "$max_iterations" =~ ^[0-9]+$ ]]; then
  echo "Usage: $0 <max_iterations>" >&2
  exit 1
fi

for file in "$PROMPT_FILE" "$QA_PROMPT_FILE"; do
  if [[ ! -f "$file" ]]; then
    echo "Prompt file not found: $file" >&2
    exit 1
  fi
done

prompt="$(cat "$PROMPT_FILE")"
qa_prompt="$(cat "$QA_PROMPT_FILE")"

for ((i = 1; i <= max_iterations; i++)); do
  echo "=== ralph iteration $i/$max_iterations: implementer ==="

  output="$(claude -p "$prompt" --dangerously-skip-permissions 2>&1 | tee /dev/tty)"

  if echo "$output" | grep -qi 'complete'; then
    echo "=== 'complete' emitted — stopping after iteration $i ==="
    exit 0
  fi

  echo "=== ralph iteration $i/$max_iterations: QA ==="
  claude -p "$qa_prompt" --dangerously-skip-permissions 2>&1 | tee /dev/tty
done

echo "=== reached max iterations ($max_iterations) without completion ==="
