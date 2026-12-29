# OpenWrt / iStoreOS 原生系统包 3.0.1

[安装与升级](RELEASE.md) · [下载](../../README.md) · [发布记录](../../CHANGELOG.md)

核心和 LuCI 均为 `3.0.1-r1`。原生包共用 [DockerCpp](../DockerCpp/) 的 C++ 认证核心，用 UCI 管理配置、procd 管理进程。无需安装 Docker 或 Java。

## LuCI 网页使用

登录路由器，在 **服务 → ESurfingDialer** 中管理账号。

1. 点击“添加账号”，填写备注、校园网账号和密码。最多保存 20 个账号，添加不会自动连接。
2. 选择“当前账号”，勾选“启用认证服务”，点击原生页面底栏的“保存并应用”；或在账号表格点击“切换并连接”，确认后应用。
3. 密码不会读取或回显；编辑时留空保留原密码。编辑当前账号后仅保存，点击底栏“保存并应用”才重新连接；删除当前账号前必须先切换。
4. “自动重启认证程序”控制已有的每日重启策略，**不是重启路由器**。起止窗口使用 UTC+8，默认04:00–06:00；结束边界不包含在窗口中，暂不支持跨午夜。关闭它仍保留掉线恢复。
5. “启动”“停止”“重新连接”均控制认证服务。停止会同时保存禁用状态，避免改其他设置后意外启动。启动前请先保存页面尚未处理的设置。停止操作可在确认放弃未保存的页面修改后直接执行。

进程运行不代表已认证。页面只在健康记录新鲜、PID与当前服务一致时显示会话确认；网络可用性仍需实际打开网页检查。页面每5秒刷新状态，不覆盖未保存的表单。

账号元数据保存在 UCI；密码保存在 `/etc/esurfingdialer/accounts/<id>`（root专用目录0700、文件0600），仅当前密码复制到 `/tmp/esurfingdialer/password` 供服务读取。RPC不会返回密码，也不授予前端通用文件读写或命令执行权限。旧命令行账号继续显示为“原有命令行账号”，原密码文件保留；要通过网页编辑，可新增一个网页账号后切换。

切换账号不会重置设备身份。procd更换同一实例，等待旧进程退出再启动新进程；服务端注销是否成功仍需现场确认。配置变更可能导致短暂断网。

- **保存**：保存账号选择、开关和时间窗口，不立即改变当前连接；页面提示“已保存，尚未应用”。当前账号密码的编辑也需要之后应用。
- **保存并应用**：保存设置并更新服务；需要时先退出旧进程再启动新进程。
- **重置**：放弃页面尚未保存的输入，重新读取已保存设置，不删除账号。

### 日志

“认证日志”显示最新日期文件的最近200行，最多32 KiB，支持手动刷新及每5秒自动刷新。空日志、程序未启动时会有说明；日志位于 `/tmp`，重启路由器后清空。只显示本程序日志，不读取整个系统日志；前端不获授通用文件或命令权限。读取器固定目录，拒绝符号链接、硬链接、特殊文件、非服务用户所有的文件，并限制扫描和输出大小。只读会话可以看日志，但不能操作账号或配置。

## 命令行配置

安装后 `enabled=0`，不会开始认证。账户名用 UCI 设置，密码保存为独立文件，避免放入命令行或 shell 历史：

```sh
uci set esurfingdialer.main.username='校园网账号'
uci set esurfingdialer.main.active_account='legacy'
uci commit esurfingdialer
vi /etc/esurfingdialer/password
```

本段是旧命令行账号的可选配置方式，使用网页时不需要再编辑这些文件。用编辑器将密码写在第一行，不加引号。配置文件和保存的密码仅 root 可读；启动时选中的密码副本为 root/esurfing 0640。服务以 esurfing 用户运行；密码不进入 procd 环境变量或程序参数。UCI 账号仍可能由 root 查阅，不能将配置、状态目录或日志原件直接公开。

如需链路诊断，在 `/etc/config/esurfingdialer` 设置 `wan_interface` 和 `wan_physical_interface` 为 Linux 接口名，例如 `pppoe-wan`、`eth1`，不是 LuCI 的逻辑接口别名；留空使用核心默认行为。默认重启窗口为 UTC+8 04:00–06:00，日志使用路由器时区。

确认旧认证程序已停止，再明确启用：

```sh
uci set esurfingdialer.main.enabled='1'
uci commit esurfingdialer
/etc/init.d/esurfingdialer start
logread -e esurfingdialer
cat /tmp/esurfingdialer/run/health.json
```

首次安装不需要执行开机启用；确认运行稳定后可运行 `/etc/init.d/esurfingdialer enable`。正常安装可能由系统默认服务钩子建立开机链接，但 `enabled=0` 仍会阻止认证。

## 停止、配置更新与卸载

```sh
# 手动停止：procd 不应再次拉起
/etc/init.d/esurfingdialer stop
# 修改配置或密码后明确重启
/etc/init.d/esurfingdialer restart
# 长期停用，包括开机启动
uci set esurfingdialer.main.enabled='0'
uci commit esurfingdialer
/etc/init.d/esurfingdialer stop
/etc/init.d/esurfingdialer disable
```

程序正常退出也由 procd 接管重启，以沿用每日重启策略；短时间连续失败五次后停止重试，排错后手动启动。关闭服务通过 procd 执行，不能用杀进程代替。停止时允许 30 秒清理，服务端注销仍需现场确认。

身份和计划保存在 `/etc/esurfingdialer/state`；日志位于 `/tmp/esurfingdialer/logs`，总量上限 1 MiB，重启系统即丢失。健康记录写入 `/tmp/esurfingdialer/run/health.json`，每 5 秒更新，LuCI 将超过 20 秒的记录视为过期。不要删除或随意覆盖 `device-state.json`，不要向运行中的程序复制 Docker 状态。

升级或卸载前，停止服务并备份整个 `/etc/esurfingdialer` 和 `/etc/config/esurfingdialer` 到安全位置。opkg 配置保留和 sysupgrade keep 列表不等于异地备份，设备恢复出厂、强制卸载或不保留配置刷机仍可能丢失资料。

```sh
/etc/init.d/esurfingdialer stop
/etc/init.d/esurfingdialer disable
# IPK 卸载，APK 系统使用 apk del luci-app-esurfingdialer esurfingdialer
opkg remove luci-app-esurfingdialer
opkg remove esurfingdialer
```

不自动清理设备身份和用户配置；不自动启动旧 Docker。

## 构建

[目标清单](scripts/release-targets.tsv)列出六种 SDK 和包架构。在 Linux 文件系统中设置 `BUILD_ROOT`，按清单准备 SDK，使用 `scripts/build-release-target.sh <固件版本> <包架构>` 构建。配套验证见 `scripts/test-release-install.py` 和 `scripts/test-release-runtime.sh`。以下保留单目标 IPK 开发入口。

使用官方 SDK `openwrt-sdk-24.10.8-x86-64_gcc-13.3.0_musl.Linux-x86_64.tar.zst`，SHA-256：

```text
ac4a0405d2eea821b06f93c14ba13ffa90ad0457648903df7dde02570027ab21
```

SDK 放在 Linux 文件系统中，避免 Windows 大小写、权限和符号链接影响。准备 CMake、Ninja、GNU make、GCC/G++、Git、wget/curl、Python3/distutils、gawk、rsync、patch、unzip、zstd 等 SDK 主机工具后执行：

```sh
SDK_DIR=/opt/openwrt/sdk REPO_DIR=/workspace sh Products/OpenWrt/scripts/build-ipk.sh
```

脚本会下载 SDK feeds 和库源码，实际依赖包括 libstdc++、libcurl、OpenSSL、liblzma、zlib、证书包及其传递依赖；不沿用 Debian/glibc 动态库。安装包输出在 `artifacts/packages/OpenWrt/24.10.8-x86_64` 下按核心和 LuCI 版本命名的目录，构建日志位于 `artifacts/build/OpenWrt/24.10.8-x86_64`。不自动提交、推送或发布。

SDK 必须启用 `CONFIG_BUILD_NLS=y`。核心 将私有精简版 libxml2 2.14.5 和 GNU libiconv 1.17 安装到 `/usr/lib/esurfingdialer`。提供 GB18030、GBK／CP936、GB2312、Big5／Big5-HKSCS、UTF-8／16／32、ISO-8859-1／15、Windows-1252 等编码。安装依赖、库来源及裁剪说明见[私有库说明](package/esurfingdialer/files/private-libraries.md)和包内许可证。识别用 ARM ELF 数据以 gzip 保存，由服务用户解压并作为数据解析。

## 验证范围

六种组合已覆盖隔离安装、重装、配置与密码保留、LuCI 路径和模拟认证。真机仍需观察首次登录和心跳、断网恢复、计划重启、手动停止、重启后身份及长期资源占用。

参考：[官方 SDK](https://downloads.openwrt.org/releases/24.10.8/targets/x86/64/)、[iStoreOS 版本源码](https://github.com/istoreos/istoreos/blob/istoreos-24.10/include/version.mk)、[procd 服务机制](https://openwrt.org/docs/guide-developer/procd-init-scripts)。

## 历史构建与审查依据

以下为 3.0.0 系列的修订记录。当前安装步骤见[升级说明](RELEASE.md)。

### 核心 r6 与 LuCI r7

- `esurfing-prepare` 通过 `openat` 和 `O_NOFOLLOW` 固定目录，用描述符设置权限。临时根目录由 root 持有，模式 0750。服务只能写入 run 和 logs 子目录。状态迁移拒绝符号链接、硬链接和特殊文件，凭据仍归 root。
- `HEALTH_DIR` 与 `STATE_DIR` 分离。LuCI r7 开始读取临时目录中的健康记录，因此要求核心至少为 r6。身份、所有权锁和重启计划继续存放在持久目录。
- `build-ipk.sh` 调用 `export-ipks.sh`，从两个 Makefile 读取确切版本，拒绝混用旧包，按版本独立导出。
- 当时 33 组 CTest 中 2 组私有输入默认跳过，其余通过。另验证目录迁移及权限、健康路径、身份和锁、隔离升级、procd 账号切换、rpcd ACL、日志读取以及重复、过期和缺包导出。

### 核心 r7 私有 XML 库

独立构建包 `esurfing-libxml2` 使用 libxml2 2.14.5，源文件 SHA-256 为 `03d006f3537616833c16c53addcdc32a0eb20e55443cba4038307e3fa7d8d44b`。使用私有头文件和动态库，保留系统库，编译选项随 IPK 提供。

保留 XML 解析、树、序列化、线程和 iconv，移除 HTML、XPath、XPointer、Schema、RelaxNG、Schematron、XInclude、DTD 验证、reader/writer、catalog、debug、push/SAX1、正则、C14N 和压缩接口。应用层保留语法、DTD 和实体拒绝回归。该阶段的完整 libiconv 与 r5 相同。

| 项目（字节） | 回退基线 r5 | r7 |
| --- | ---: | ---: |
| IPK | 1,335,816 | 1,009,496 |
| 安装后的普通文件 | 2,336,143 | 1,644,478 |
| 私有 libxml2 | 1,008,617 | 304,091 |

IPK 减少 326,320 字节（24.43%），差异包含 r6 的安全修复。普通文件统计不含文件系统块开销和外部依赖。LuCI r7 仍为 9,529 字节。旧回退组合为核心 r5 与 LuCI r6，缺少上述 r6 核心修复。

在没有系统 libiconv 的 OpenWrt 24.10.8 musl 隔离根中验证了 140 项协议、68 项门户兼容、12 种编码（含 GB18030 XML）、三个时区、CA/TLS 与主机名拒绝、截止时间与取消、30 项 AES、状态路径和锁、模块解析及 331 项模拟会话。还覆盖真实 procd 的 30 项账号与状态操作、rpcd ACL 和 10 项日志读取。运行时用 `xmlHasFeature` 对照裁剪结果。
