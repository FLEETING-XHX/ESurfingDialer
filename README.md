# ESurfingDialer（天翼校园）

**ESurfingDialer** 是一款开源的天翼校园网认证工具，支持 Windows 电脑及 OpenWrt / iStoreOS 软路由，提供自动认证、心跳保活和断线恢复等功能。

## 下载与安装

版本变化请查看[更新日志](CHANGELOG.md)。

### Docker C++ 版（v3.0.1）

采用原生 C++ 实现，资源占用更低，支持 **amd64、arm64、armv7** 三种架构。

适用于安装了 Docker 和 Docker Compose 的 OpenWrt / iStoreOS 等设备。

[**下载 v3.0.1 自动版**](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/ESurfingDialer-Docker-v3.0.1-auto.zip) · [amd64](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/ESurfingDialer-Docker-v3.0.1-amd64.zip) · [arm64](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/ESurfingDialer-Docker-v3.0.1-arm64.zip) · [armv7](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/ESurfingDialer-Docker-v3.0.1-armv7.zip)

[查看 Docker 版本安装运行教程](Docs/教程/Docker新手安装教程.md)

推荐下载 `ESurfingDialer-Docker-v3.0.1-auto.zip` 自动适配版本，也可以根据设备架构选择对应安装包。

主要功能：

- 自动认证与心跳保活，支持异常恢复。
- 每日定时重启，减少长期运行故障。
- 中文运行日志，支持自动清理。
- 保留设备身份和配置，方便后续升级。

**注意：** arm64 / armv7 已通过模拟环境测试，暂未完成真机长期运行验证。

### OpenWrt 原生软件包（v3.0.1）

无需 Docker。OpenWrt **24.10** 使用 IPK，**25.12** 使用 APK。按固件版本和设备架构下载核心包；需要网页管理界面时，再安装同格式的 LuCI 包。

| 设备架构 | OpenWrt 24.10（IPK） | OpenWrt 25.12（APK） |
| --- | --- | --- |
| x86_64 | [IPK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/esurfingdialer_openwrt_v3.0.1_x86_64.ipk) | [APK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/esurfingdialer_openwrt_v3.0.1_x86_64.apk) |
| aarch64_cortex-a53 | [IPK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/esurfingdialer_openwrt_v3.0.1_aarch64_cortex-a53.ipk) | [APK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/esurfingdialer_openwrt_v3.0.1_aarch64_cortex-a53.apk) |
| arm_cortex-a7_neon-vfpv4 | [IPK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/esurfingdialer_openwrt_v3.0.1_arm_cortex-a7_neon-vfpv4.ipk) | [APK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/esurfingdialer_openwrt_v3.0.1_arm_cortex-a7_neon-vfpv4.apk) |
| LuCI 管理界面（通用） | [IPK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/luci-app-esurfingdialer_openwrt_v3.0.1_all.ipk) | [APK](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/luci-app-esurfingdialer_openwrt_v3.0.1_noarch.apk) |

[升级说明](https://github.com/FLEETING-XHX/ESurfingDialer/releases/tag/v3.0.0#openwrt-原生安装包)

### Windows 客户端（v2.4 稳定版）

适用于 Windows x64，提供图形化操作界面，内置所需运行环境。

[**下载 Windows 客户端 v2.4**](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v2.4/ESurfingDialer-Windows-v2.4-Setup.exe)

[查看 Windows 使用说明](Docs/Windows/WINDOWS-USER-GUIDE.md)

### Windows C++ 客户端（0.1.1 测试版）

适用于 Windows x64，使用 2082 认证通道。真实校园网登录和长期运行仍待验证，日常使用建议选 v2.4 稳定版。

[**下载 Windows C++ 0.1.1 测试版**](https://github.com/FLEETING-XHX/ESurfingDialer/releases/download/v3.0.0/ESurfingDialer-WindowsCpp-0.1.1-2082-test-x64-Setup.exe)

## 版本状态

| 产品 | 当前版本 | 状态 |
| --- | --- | --- |
| Docker C++ | v3.0.1 | 已发布 |
| OpenWrt 原生软件包 | v3.0.1 | 已发布 |
| Windows 客户端 | v2.4 | 稳定版已发布 |
| Windows C++ 客户端 | 0.1.1 | 测试版已发布 |

历史版本可在 [Releases](https://github.com/FLEETING-XHX/ESurfingDialer/releases) 中下载。

## 项目文档

- [v3.0.1 发布说明](https://github.com/FLEETING-XHX/ESurfingDialer/releases/tag/v3.0.0)
- [Docker 版本安装运行教程](Docs/教程/Docker新手安装教程.md)
- [Windows 使用说明](Docs/Windows/WINDOWS-USER-GUIDE.md)
- [文档目录](Docs/README.md)
- [项目目录与源码说明](Docs/目录与产物说明.md)

## 致谢

本项目核心认证逻辑参考 [Itsuwarii/ESurfingDialer](https://github.com/Itsuwarii/ESurfingDialer)，感谢原作者的开源贡献。
