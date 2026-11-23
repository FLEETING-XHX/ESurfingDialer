# ESurfingDialer OpenWrt v3.0.0

每个下载包含核心 `3.0.0-r9`、LuCI `3.0.0-r8` 和 SHA-256 校验清单。核心包含精简的私有 XML 解析及字符转换库。

| 固件 SDK 基线 | 包格式 | 包架构 |
| --- | --- | --- |
| OpenWrt 24.10.8 | IPK | `x86_64`、`aarch64_cortex-a53`、`arm_cortex-a7_neon-vfpv4` |
| OpenWrt 25.12.6 | APK | `x86_64`、`aarch64_cortex-a53`、`arm_cortex-a7_neon-vfpv4` |

通过 `ubus call system board` 查看固件版本，通过 `opkg print-architecture` 或 `cat /etc/apk/arch` 查看包架构。联发科版 AX3000T 对应 `aarch64_cortex-a53`。ARMv7 包面向同一浮点 ABI 的 `arm_cortex-a7_neon-vfpv4` 固件。KWRT、iStoreOS 等派生固件还需确认软件源能提供对应依赖。

解压对应下载并核对 `SHA256SUMS`。通过 LuCI 软件包管理器先装核心，再装 LuCI。也可在路由器上从解压目录执行：

```sh
# IPK
opkg install ./esurfingdialer_*.ipk ./luci-app-esurfingdialer_*.ipk

# APK，本地包通过 SHA-256 校验后安装
apk add --allow-untrusted ./esurfingdialer-*.apk ./luci-app-esurfingdialer-*.apk
```

已有安装可直接升级。首次安装通过 LuCI 添加账号，打开认证开关并保存。升级后可在 LuCI 重启认证服务。

此前 x86_64 IPK 基线已在 iStoreOS 联网。发布构建验证情况见发布目录的 `VALIDATION.tsv`，ARM 的 QEMU 验证与实际校园网认证分开记录。
