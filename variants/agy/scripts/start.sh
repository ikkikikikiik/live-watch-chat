#!/usr/bin/env bash
set -euo pipefail
directory="$(cd -- "$(dirname -- "$0")" && pwd)"
if systemctl --user is-active --quiet live-watch-chat-agy.service; then
    echo "live-watch-chat-agy.service is already running"
    exit 1
fi
if systemctl --user is-active --quiet live-watch-chat.service; then
    echo "live-watch-chat.service (Codex) is currently running; stop it first"
    exit 1
fi
python "$directory/setup.py"
python "$directory/chat.py" --check "$@"
exec systemd-run --user --unit=live-watch-chat-agy --collect \
    --setenv=PATH --setenv=HYPRLAND_INSTANCE_SIGNATURE --setenv=WAYLAND_DISPLAY \
    --working-directory="$directory" "$(command -v python)" "$directory/chat.py" "$@"
