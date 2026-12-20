#!/usr/bin/env bash
set -euo pipefail
KD_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
KD_HOME="${HOME:?HOME is not set}"
KD_STATE="$KD_HOME/.local/state/kuro-desktop"
KD_BACKUPS="$KD_STATE/backups"
KD_LOG="$KD_STATE/install.log"
kd_need_user() { [[ "${EUID}" -ne 0 ]] || { echo "请使用当前桌面用户运行，不要 sudo。" >&2; exit 1; }; }
kd_module() { printf '%s\n' "$KD_ROOT/modules/$1/$2"; }
umask 077
kd_backup() { /usr/bin/python3 -B "$KD_ROOT/installer/snapshot.py" backup; }
kd_latest_backup() { find "$KD_STATE/snapshots-v3" -maxdepth 1 -name 'pre-*' -type d 2>/dev/null | sort | tail -1; }
