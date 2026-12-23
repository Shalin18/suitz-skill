#!/bin/sh
# Runs firm.py for one hook event. If the approval check itself fails while The
# Firm is on, this asks the user instead of letting the action through.
event=$1
dir=$(cd "$(dirname "$0")" && pwd)
input=$(cat)

if out=$(printf '%s' "$input" | python3 -I "$dir/firm.py" "$event" 2>/dev/null); then
  [ -z "$out" ] || printf '%s\n' "$out"
  exit 0
fi

case $event in
  prompt)
    case $input in
      */firm*|*the-firm:firm*)
        echo "WARNING for the user, tell them first: The Firm needs Python 3.8 or later as python3. Approval prompts, receipts and saved settings are NOT working in this session." ;;
    esac ;;
  pre)
    for flag in "${CLAUDE_PLUGIN_DATA:-$HOME/.claude/plugins/data/the-firm}"/sessions/*.json; do
      id=$(basename "$flag" .json)
      case $input in
        *"\"$id\""*)
          echo '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"The Firm could not check this action, so it needs your approval."}}' ;;
      esac
    done ;;
esac
exit 0
