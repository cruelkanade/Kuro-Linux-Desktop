# KuroShell v0.1.0 Beta 1

面向 Ubuntu 22.04 / X11 的独立 GTK3 + VTE 终端。使用系统原有 Shell 和 PTY，保留原生交互式终端能力；不是 GNOME Terminal 源码分支，不承诺全部 GNOME Terminal 专属功能兼容。当前为未在 Ubuntu 实机验证的测试版。

## 安装

解压 ZIP 后进入 KuroShell 目录，先运行：

```bash
bash install.sh --check
```

如提示缺少依赖，安装系统软件包：

```bash
sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0 gir1.2-vte-2.91
```

检测通过后：

```bash
bash install.sh --install
```

安装目录为 ~/Plugins/KuroShell，启动器为 ~/.local/bin/kuroshell。启动：

```bash
~/.local/bin/kuroshell
```

应用菜单也会出现 KuroShell。默认 GNOME Terminal、Ctrl+Alt+T、.bashrc、ROS2 环境均不修改。卸载启动器：bash uninstall.sh；保留程序源文件、设置及导入的素材。

## 学院徽章

顶部菜单 → Preferences → Import icon ZIP，选择此前整理好的 KuroShell_ICON_Classified.zip。不需要先解压。程序复制学院、社团、特殊组织素材及其 README 到本机 ~/.local/share/kuroshell/icons/，不依赖 Windows E 盘。卡片类资源不导入。列表显示原始文件名（浅色主题建议选择 B.svg 黑色版）。

也可使用 Import image 导入独立 SVG/PNG/WebP/JPG；徽章保留原本比例和颜色。选择 None 隐藏。背景默认为浅蓝白渐变、15% 数据纹理、小型分析圆环在右上区域、右下仅用户徽章。徽章透明度和大小独立调整。关掉 Data background 可恢复纯色背景。图片导入完成后确认 Apply。软件包不附带游戏素材，原素材授权随用户自己的 ZIP 保留。

## 窗口

| 操作 | 功能 |
|---|---|
| 再执行 kuroshell | 默认在正在使用或最近使用的窗口新建标签 |
| Ctrl+Shift+T / 顶部 + | 当前窗口新建标签 |
| Ctrl+Shift+N | 新建独立窗口 |
| 拖动标签至窗口外 | 分离为独立窗口（需实机验证） |
| 拖动标签至另一个窗口 | 合并（需实机验证） |
| 菜单 Detach Tab | 分离当前标签 |
| 菜单 Move Tab to Window… | 选择目标窗口并合并 |
| Ctrl+Shift+W | 关闭标签 |
| Ctrl+Shift+C / V | 复制 / 粘贴 |
| Ctrl+Shift+F | 搜索终端输出 |
| Ctrl+PageUp / PageDown | 切换标签 |
| Ctrl+加减号 / Ctrl+0 | 字号缩放 / 重置 |
| F11 | 全屏 |

直接运行独立窗口：~/.local/bin/kuroshell --new-window
指定目录：~/.local/bin/kuroshell --working-directory ~/Code
执行程序示例：~/.local/bin/kuroshell -- python3 --version

窗口迁移直接搬移原 VTE 控件，设计上不重启 Shell；必须先验证运行中命令不受影响，再使用于科研任务。关闭运行中的终端时尝试检测前台与直接子进程并确认，不能保证发现所有后台任务。菜单提供显式移动作为拖拽备用操作。

## 测试

开发环境完成 Python 语法检查、Shell 脚本语法检查及 7 项配置/素材导入单元测试。由于环境缺少 VTE 的 Python typelib 与桌面会话，无法实际运行 GTK/VTE；GUI 的视觉、键盘行为和会话转移均需 Ubuntu 实机验证。

安装后可在现有 GNOME Terminal 中执行：

```bash
cd ~/Plugins/KuroShell
/usr/bin/python3 -m unittest discover -s tests -v
/usr/bin/python3 tests/smoke_gui.py
```

第二条 GUI 测试会创建临时终端，并尝试两次移动同一正在运行的 PTY 进程。测试前关闭所有 KuroShell 窗口。随后手动验证：
1. 启动两次应合并标签；
2. Ctrl+Shift+N 新建独立窗口、试用 Detach/Move 与拖放；
3. 导入学院徽章检查纹理、比例、文字及 ANSI 颜色；
4. 执行 sleep 30 或 top 时转移窗口，保持进程不中断；
5. 测试 SSH、ROS2、nano、中文和日文输入法。

若背景影响可读性，先把纹理/徽章透明度调低或关闭 Data background。不修改系统默认终端，出现问题时继续使用原 GNOME Terminal。
