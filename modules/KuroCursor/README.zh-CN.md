# KuroCursor v0.6.7

面向 Ubuntu 22.04 / GNOME X11 的鼠标指针管理器。此版本采用浅蓝三栏布局，保留命令行启动和 Snap 同步入口，并保留 v0.3.0 的实际像素缩放，同时保留原始 Windows 光标的动画、透明度与点击热点，不依赖 COO，不常驻后台。

## 一键升级

在旧版窗口关闭后，将压缩包解压，在解压目录执行 `bash install.sh`。已经安装的 v0.1.0 / v0.2.0 / v0.3.0 会被原位升级到 `~/Apps/KuroCursor/`，不会覆盖用户的主题、已导入素材、方案或首次应用前的设置备份。首次启动不自动修改当前光标。v0.3.0 已生成的主题可直接保留，不必重新应用或同步。使用系统 Python、Tkinter 与 Pillow；只有缺失依赖时安装器会询问是否通过 apt 安装，不需要 pip 或虚拟环境。

## 操作

中栏可预览并调整实际尺寸。右栏可在方案库与素材管理间切换。

1. 左侧点选指针用途，例如正常选择、忙碌、链接选择；每一项显示实际光标的缩略图。
2. 右侧素材库选择某个主题或「全部素材」，点击任意图片直接将它替换到左侧所选用途。可自由混搭，例如千年版普通指针、迷你版文本指针和千年动态版链接指针。支持全部 22 个用途。下方预览展示当前用途的实际动画；标有「动」的素材含动画。
3. 点「保存并应用」：首次保存时输入方案名称。后续可以直接在「光标方案」的方案库中选择之前保存的组合，编辑后再次保存并应用。若要保留旧组合，在「方案选项 → 另存为新方案」中使用新名称。

- 四套蔚蓝档案主题内置；系统中其他已安装的 Xcursor 主题也会出现。「原版额外素材」包括原始包的 Optional/Experimental 光标。
- 「导入素材」支持多选 CUR、ANI、ICO 或 Xcursor 文件；会出现在「我的素材」中，不会自动替换当前指针。
- 「方案选项」提供整套替换及另存为。方案库中点击条目载入，点击右侧「删除」并确认即可删除。「配置选项」可刷新素材和恢复默认设置。「同步与兼容」提供 Snap 同步。
- 「实际尺寸」支持 16 至 128 px 的多个档位。应用时为所有静态及动画光标重新生成实际像素尺寸对应的 Xcursor 图像，并按比例调整点击热点。选定尺寸存在原生素材时直接使用，否则按最合适的源分辨率缩放。每个生成的文件只含选定的一个名义尺寸，避免客户端选择原素材中较小的尺寸。预览区域按 1:1 像素绘制，不再自动放大。透明留白、显示缩放、硬件/工具包限制会影响肉眼观察到的大小。

## 兼容性

v0.3.0 生成完整的自定义 Xcursor 主题，不再只保存修改过的几种光标。常用 X11、GTK、Qt 和网页 CSS 别名均被映射；同时保留基础主题及其继承链的其他可读取指针。采用素材和尺寸哈希生成新的主题名称，避免同名缓存。相同的自定义主题发布到 `~/.icons/` 和 `${XDG_DATA_HOME:-~/.local/share}/icons/`，数据去重、别名为内部相对链接。

### Snap 浏览器（Firefox / Chromium）

Ubuntu 22.04 的 Snap Firefox 可能无法访问用户普通主题目录。新版提供独立的本地内容主题包，使用 Snap 官方 `icon-themes` 内容接口，而不是解除沙盒或修改浏览器。先在管理器中保存并应用当前方案，再彻底退出浏览器，在终端运行：

```bash
kurocursor snap sync
```

脚本只在检测到受支持的 Firefox / Chromium Snap 插口时继续。会提示确认 `y`，然后以普通用户构建只含 Xcursor 素材及主题元数据的本地 Snap，使用 `sudo snap install --dangerous` 安装或更新，并连接 `icon-themes`。`--dangerous` 表示这是本机生成、未经商店签名的包，不是关闭沙盒；该包为 strict confinement，没有任何可执行应用或 hooks。无需 Snapcraft、LXD 或开发者模式；可能需要已安装的 snapd、squashfs 工具及 core22 基础包。不会卸载浏览器、断开原主题连接或修改个人资料。每次保存不同素材或尺寸后，需要再运行一次同步，也可以使用「⋯ → 同步 Snap 浏览器」打开交互式终端。兼容脚本同时识别 `content` 和 `content[icon-themes]` 两种连接输出格式。同步完成后重新启动浏览器。

检查当前状态：

```bash
kurocursor snap check
```

撤销此兼容层（只移除 KuroCursor 自建主题包）：

```bash
kurocursor snap remove
```

实际浏览器运行效果需在 Ubuntu 实机验证；当前开发环境没有运行中的 snapd。如果连接成功后仍回退，请保留命令输出，不要关闭浏览器安全功能。Mozilla 官方 DEB 版也是可选路径：[Firefox 官方 Linux 安装说明](https://support.mozilla.org/en-US/kb/install-firefox-linux)。网页主动用 CSS `cursor: url(...)` 指定的图像不会被系统主题强制覆盖。

参考：[Snap content interface](https://snapcraft.io/docs/reference/interfaces/content-interface/)，[Snap 主题兼容讨论](https://forum.snapcraft.io/t/snap-package-ignoring-cursor-theme/38810)。

- 点击触发的特殊动画不能由原生 Xcursor 实现，只能当作普通循环动画。复杂旧式 XOR 光标或特殊文件格式可能不支持。
- 不修改 `/usr/share/icons`，不改动 GNOME 扩展，不启动守护进程。关闭程序后系统光标仍保持设置。

## 路径及卸载

- `~/Apps/KuroCursor/`：程序与内置素材。
- `~/.local/bin/kurocursor`：启动命令。
- `~/.local/share/applications/kurocursor.desktop`：应用菜单入口。
- `~/.icons/` 和 `~/.local/share/icons/`（或 XDG 数据目录）：生成的主题。
- `${XDG_CONFIG_HOME:-~/.config}/kurocursor/`：方案、导入素材、最后应用的方案、首次应用前的设置备份。与 v0.1.0 兼容。

可在 GNOME 菜单启动，也可执行 `kurocursor`（若 PATH 尚未更新，执行 `~/.local/bin/kurocursor` 或 `export PATH="$HOME/.local/bin:$PATH"`）。在源码目录也可直接运行 `bash kurocursor`。`bash ~/Apps/KuroCursor/uninstall.sh` 卸载程序与启动入口，保留用户主题、方案和设置。卸载前可以在菜单恢复默认；如果安装了 Snap 兼容层，可先执行上述 remove 命令。

## 测试

`cd ~/Apps/KuroCursor && /usr/bin/python3 test_kurocursor.py`。设置 `KUROCURSOR_NATIVE_TEST=1` 可额外验证 Xcursor 原生库。`test_gui.py` 在 X11 或 Xvfb 中使用临时目录与模拟 GNOME 设置执行 UI 测试，不修改真实系统主题。`xvfb-run -a /usr/bin/python3 test_popups.py` 额外验证自绘菜单的交互。测试还覆盖固定像素尺寸、动画帧延迟、点击热点和 Snap 内容包目录生成；不包含实际 Snap 安装及浏览器显示测试。

## 内置素材版权

Blue Archive Cursors by Maki, MIT license. Source: https://github.com/makipom/BlueArchive-Cursors (Millennium 1.3, 2023-10-17). Original license included in `examples/windows/LICENSE` and each converted theme. Original artwork belongs to its respective rights holders. KuroCursor does not modify the source artwork.
