#!/usr/bin/env bash
set -euo pipefail

payload=$(cat)
model=$(jq -r '.model.display_name // .model.id // "unknown"' <<<"$payload")
cwd=$(jq -r '.workspace.current_dir // .cwd // ""' <<<"$payload")
context=$(jq -r '(.context_window.used_percentage // 0) | floor' <<<"$payload")
cost=$(jq -r '.cost.total_usd // empty' <<<"$payload")

location=""
if [[ -n "$cwd" ]]; then
  repo=$(git -C "$cwd" rev-parse --show-toplevel 2>/dev/null || true)
  if [[ -n "$repo" ]]; then
    branch=$(git -C "$cwd" branch --show-current 2>/dev/null || true)
    location="$(basename "$repo")${branch:+·$branch} | "
  fi
fi

printf '[%s] %sContext: %s%%' "$model" "$location" "$context"
if [[ -n "$cost" ]]; then
  printf ' | Est. $%.2f' "$cost"
fi
printf '\n'
