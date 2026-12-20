#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
echo "Kuro-Desktop source: $KD_ROOT"
echo "Latest backup: $(kd_latest_backup || true)"
echo
echo "KuroShell:"
[[ -x "$KD_HOME/.local/bin/kuroshell" ]] && echo "  launcher installed" || echo "  launcher missing"
echo "KuroFrames:"
gsettings get org.gnome.desktop.interface icon-theme || true
systemctl --user is-active kuroframes-light-link.service 2>/dev/null || true
echo "KuroCursor:"
[[ -x "$KD_HOME/.local/bin/kurocursor" ]] && "$KD_HOME/.local/bin/kurocursor" --version || echo "  launcher missing"
echo "KuroSettings:"
[[ -f "$KD_HOME/.local/share/applications/gnome-control-center.desktop" ]] && echo "  user Settings entry exists" || echo "  user Settings entry missing"
bash "$KD_ROOT/installer/settings-route.sh" status
