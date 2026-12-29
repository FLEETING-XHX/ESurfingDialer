# OpenWrt 3.0.1 安装与升级

从[下载表](../../README.md#openwrt-原生软件包v301)选择固件对应的列，下载一个核心包。需要网页管理时再下载同列的通用 LuCI 包。两者版本都是 `3.0.1-r1`，直接安装下载的文件。

| 固件 SDK 基线 | 包格式 | 包架构 |
| --- | --- | --- |
| OpenWrt 24.10.8 | IPK | `x86_64`、`aarch64_cortex-a53`、`arm_cortex-a7_neon-vfpv4` |
| OpenWrt 25.12.6 | APK | `x86_64`、`aarch64_cortex-a53`、`arm_cortex-a7_neon-vfpv4` |

通过 `ubus call system board` 查看固件版本，通过 `opkg print-architecture` 或 `cat /etc/apk/arch` 查看包架构。联发科版 AX3000T 对应 `aarch64_cortex-a53`。ARMv7 包面向同一浮点 ABI 的 `arm_cortex-a7_neon-vfpv4` 固件。KWRT、iStoreOS 等派生固件还需确认软件源能提供对应依赖。

## 安装

先检查 `df -h /overlay /tmp`，确认固件软件源可以提供依赖。停止旧的认证容器或其他认证服务。将选好的文件放入单独目录，在该目录按固件选择一组命令。仅安装核心时跳过 LuCI 安装命令。

```sh
# OpenWrt 24.10
opkg update
opkg install ./esurfingdialer_openwrt_v3.0.1_*.ipk
opkg install ./luci-app-esurfingdialer_openwrt_v3.0.1_all.ipk
```

```sh
# OpenWrt 25.12，仅用于从项目发布页获取的本地 APK
apk add --allow-untrusted ./esurfingdialer_openwrt_v3.0.1_*.apk
apk add --allow-untrusted ./luci-app-esurfingdialer_openwrt_v3.0.1_noarch.apk
```

首次安装默认关闭认证。在 **服务 → ESurfingDialer** 添加账号，启用服务并保存应用。无 LuCI 时按[命令行配置](README.md#命令行配置)操作。若缺少依赖，请先解决软件源或架构问题，避免强制跳过依赖。

## 升级与回退

- 停止服务，备份 `/etc/config/esurfingdialer` 和整个 `/etc/esurfingdialer/`，包括账号、密码和设备身份。普通升级按上面的顺序先装核心再装 LuCI。
- x86_64 IPK 的 3.0.2、3.0.3 测试版号高于正式版，核心改用 `opkg --force-downgrade install ./esurfingdialer_openwrt_v3.0.1_x86_64.ipk`。同版本候测包改用 `opkg --force-reinstall install` 加相应包路径。
- 出现 `resolve_conffiles` 或看到 `-opkg`、`.apk-new` 时保留原文件，按需对照合并新增配置。不要用默认账号文件覆盖旧密码。
- 确认 `/usr/sbin/esurfing-native --version` 显示 `3.0.1 (stable)`，重启认证服务并刷新 LuCI。概览页使用 `overview-3-0-1.js`。若仍出现 404，检查界面包版本并重新登录管理页。
