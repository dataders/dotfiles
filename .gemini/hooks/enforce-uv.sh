#!/usr/bin/env bash
set -euo pipefail

command_line=$(jq -r '.toolCall.args.CommandLine // ""')

if [[ "$command_line" =~ (^|[[:space:];\&|\`])(pip|pip3)[[:space:]] ]]; then
  printf '{"decision":"deny","reason":"Use uv instead of bare pip or pip3."}\n'
elif [[ "$command_line" =~ (^|[[:space:];\&|\`])python3[[:space:]] ]] &&
     [[ ! "$command_line" =~ uv[[:space:]]+(run|tool) ]]; then
  printf '{"decision":"deny","reason":"Use uv run for Python scripts."}\n'
else
  printf '{"decision":"allow"}\n'
fi
