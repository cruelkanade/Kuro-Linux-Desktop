# 0.2.1 RC1 快照与恢复

只在本机同一个普通账户使用。安装前自动创建 pre 快照，手动使用 bash installer/backup.sh。位置为 ~/.local/state/kuro-desktop/snapshots-v3/ 。成功后保留输出的绝对路径。旧版 tar.gz 保持原样，与新版格式不兼容。

bash installer/restore-all.sh 默认选择最近一次 pre 快照。建议追加指定快照目录的绝对路径。只使用自己生成、未被外部改动的快照。恢复会替换 snapshot.py 中列出的完整目录和文件，含 GTK CSS、程序目录、四套内置主题和用户入口。安装后手改的内容将被覆盖，先自动保留 rescue 快照。不要从受管目录内运行。恢复期间关闭相关应用，不要并发运行安装或编辑配置。失败时保留 rescue 目录和错误信息，不自动重试。恢复只管理 icon-theme、联动服务启用和运行状态及 Route 启用状态，不改壁纸和当前指针设置。不备份个人导入素材、浏览器配置、仿真环境或所有 GNOME 设置。
若 GNOME 尚未发现恢复的扩展，请刷新 Shell 后重新检查扩展启用状态。脚本不会主动重启 Shell。

隔离测试使用 /usr/bin/python3 -B installer/test_snapshot.py。文件操作使用临时目录，GSettings 使用内存，服务和扩展状态使用模拟对象。未在真实 GNOME 会话完成整体恢复。旧版弹窗测试曾有超时或断言失败，本次未重新验证 GUI。
