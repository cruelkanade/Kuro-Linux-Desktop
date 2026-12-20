#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
kd_need_user
[[ -d "$KD_ROOT/modules/KuroShell" && -d "$KD_ROOT/modules/KuroFrames" && -d "$KD_ROOT/modules/KuroCursor" && -d "$KD_ROOT/modules/KuroSettings" ]] || { echo "模块目录不完整。" >&2; exit 1; }
for cmd in gsettings systemctl tar; do command -v "$cmd" >/dev/null || { echo "缺少命令：$cmd"; exit 1; }; done
echo "Kuro-Desktop 将安装四个模块。不会注销、重启或修改 CUDA/MuJoCo/GPU/壁纸。"
read -r -p "继续？[y/N] " answer
[[ "$answer" == [yY] || "$answer" == [yY][eE][sS] ]] || exit 0
backup="$(kd_backup)"
mkdir -p "$(dirname "$KD_LOG")"
exec > >(tee -a "$KD_LOG") 2>&1
echo "备份已创建：$backup"
run() { echo; echo ">>> $*"; "$@"; }
rollback=1
trap 'rc=$?; if [[ $rollback -eq 1 ]]; then echo "安装失败（$rc）。请运行 installer/restore-all.sh"; fi; exit $rc' ERR
run bash "$(kd_module KuroShell install.sh)" --install
if [[ ! -x "$HOME/Scripts/kuro-frames" ]]; then
  [[ ! -d "$HOME/.local/share/gnome-shell/extensions/kuroframes@cruelkanade.github.io" ]] || { echo "检测到旧扩展，请先检查迁移。"; exit 1; }
  run bash "$(kd_module KuroFrames KuroFrames-0.2.0.sh)"
fi
if [[ ! -d "$HOME/.local/share/icons/KuroFrames-Blue" ]]; then run "$HOME/Scripts/kuro-frames" folders on; fi
run bash "$(kd_module KuroFrames KuroFrames-Rabbit-Sky.sh)" install
run bash "$(kd_module KuroFrames KuroFrames-Light-Fix.sh)" install
run bash "$(kd_module KuroFrames KuroFrames-Menu-Single.sh)" on
run bash "$(kd_module KuroCursor install.sh)" --no-launch
run bash "$(kd_module KuroSettings KuroSettings-0.1.4.sh)" install
run bash "$KD_ROOT/installer/settings-route.sh" install
rollback=0
trap - ERR
echo
echo "Kuro-Desktop 安装完成。备份：$backup"
echo "已启用的 Route 无需刷新。首次安装请刷新 Shell 后运行 bash installer/settings-route.sh test"
