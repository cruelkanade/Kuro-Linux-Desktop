# Kuro-Desktop

[English](README.en.md)

**Millennium 风格 Ubuntu 桌面美化套件**，告别枯燥无味的 Ubuntu 大章鱼

![冰蓝发少女的俏皮 Linux 标语](README.zh-CN/%E5%86%B0%E8%93%9D%E5%8F%91%E5%B0%91%E5%A5%B3%E7%9A%84%E4%BF%8F%E7%9A%AE%20Linux%20%E6%A0%87%E8%AF%AD.png)



> **版本：** 0.2.1-rc1
> **测试环境：** Ubuntu 22.04.5 LTS、GNOME Shell 42.9、GNOME Control Center 41.7、GTK 3、X11。



## 四个模块

### KuroShell — 定制终端

![image-20261220144755483](README.zh-CN/image-20261220144755483.png)

并支持多个学院角标替换：

![image-20261220144911161](README.zh-CN/image-20261220144911161.png)

安装方式：

```bash
bash modules/KuroShell/install.sh --check
bash modules/KuroShell/install.sh --install
bash modules/KuroShell/uninstall.sh
```



### KuroFrames — 文件夹图标与 GTK 右键菜单

![image-20261220145101704](README.zh-CN/image-20261220145101704.png)

安装方式：

```bash
bash modules/KuroFrames/KuroFrames-Rabbit-Sky.sh install
bash modules/KuroFrames/KuroFrames-Light-Fix.sh install
bash modules/KuroFrames/KuroFrames-Light-Fix.sh status
bash modules/KuroFrames/KuroFrames-Menu-Single.sh on
```

分别恢复：

```bash
bash modules/KuroFrames/KuroFrames-Light-Fix.sh restore
bash modules/KuroFrames/KuroFrames-Rabbit-Sky.sh restore
bash modules/KuroFrames/KuroFrames-Menu-Single.sh off
```



### KuroCursor — 鼠标指针管理器

![image-20261220145517169](README.zh-CN/image-20261220145517169.png)

安装方式：

```bash
bash modules/KuroCursor/install.sh --no-launch
kurocursor
kurocursor --version
bash modules/KuroCursor/uninstall.sh
```





### KuroSettings — GNOME 系统设置美化

![image-20261220145354932](README.zh-CN/image-20261220145354932.png)

![image-20261220145003892](README.zh-CN/image-20261220145003892.png)





## 统一安装与恢复

运行前先阅读 `installer/README.md`。

```bash
bash installer/status.sh
bash installer/backup.sh
bash installer/install-all.sh
```

整体恢复：

```bash
bash installer/restore-all.sh
```
