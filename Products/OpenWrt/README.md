# OpenWrt / iStoreOS 原生系统包（r3 LuCI 修正版）

首个目标是用户的 **iStoreOS 24.10.8 2026073111、x86_64、opkg/IPK**。固件版本字符串不能证明 CPU 架构，安装前务必核对 `ubus call system board` 和 `opkg print-architecture`。本包不是固件，不刷写分区；不适用于 APK 系统、ARM 或 MIPS。

共用 `Products/DockerCpp` 的 v3.0.0 C++ 认证核心，OpenWrt 层负责构建、配置、procd 服务和 LuCI 页面。不安装 Docker、Java、定时任务或容器 watchdog。Docker 正式包验证不能代替 musl、procd 或实际路由器验证。r1 是此前不含网页的首版；当前 r3 提供核心和界面两个配套 IPK。

## LuCI 网页使用（r3）

r3修复了此前 `disabled:false` 被LuCI写成HTML属性、导致所有按钮变灰的问题，同时修复复选框错误勾选。界面使用原生“保存 / 保存并应用 / 重置”底栏，升级时以新的 `overview-r3.js` 资源路径避开旧脚本缓存。

- **保存**：保存账号选择、开关和时间窗口，不立即改变当前连接；页面提示“已保存，尚未应用”。当前账号密码的编辑也需要之后应用。
- **保存并应用**：保存设置并更新服务；需要时先退出旧进程再启动新进程。
- **重置**：放弃页面尚未保存的输入，重新读取已保存设置，不删除账号。

只需先升级核心r3，再升级界面r3，通常不必先卸载。升级前请备份 `/etc/config/esurfingdialer` 和整个 `/etc/esurfingdialer`；安装测试已覆盖资料保留，但不代替设备备份。升级后重新打开“服务 → ESurfingDialer”，必要时退出登录后按Ctrl+F5刷新。

### 日志

“认证日志”显示最新日期文件的最近200行，最多32 KiB，支持手动刷新及每5秒自动刷新。空日志、程序未启动时会有说明；日志位于 `/tmp`，重启路由器后清空。只显示本程序日志，不读取整个系统日志；前端不获授通用文件或命令权限。读取器固定目录，拒绝符号链接、硬链接、特殊文件、非服务用户所有的文件，并限制扫描和输出大小。只读会话可以看日志，但不能操作账号或配置。

安装 `esurfingdialer_3.0.0-r3_x86_64.ipk` 和 `luci-app-esurfingdialer_3.0.0-r3_all.ipk` 后，刷新或重新登录路由器网页，进入 **服务 → ESurfingDialer**。界面包要求核心至少为 r3，不能与 r1/r2 混用。

1. 点击“添加账号”，填写备注、校园网账号和密码。最多保存 20 个账号，添加不会自动连接。
2. 选择“当前账号”，勾选“启用认证服务”，点击原生页面底栏的“保存并应用”；或在账号表格点击“切换并连接”，确认后应用。
3. 密码不会读取或回显；编辑时留空保留原密码。编辑当前账号后仅保存，点击底栏“保存并应用”才重新连接；删除当前账号前必须先切换。
4. “自动重启认证程序”控制已有的每日重启策略，**不是重启路由器**。起止窗口使用 UTC+8，默认04:00–06:00；结束边界不包含在窗口中，暂不支持跨午夜。关闭它仍保留掉线恢复。
5. “启动”“停止”“重新连接”均控制认证服务。停止会同时保存禁用状态，避免改其他设置后意外启动。启动前请先保存页面尚未处理的设置。停止操作可在确认放弃未保存的页面修改后直接执行。

进程运行不代表已认证。页面只在健康记录新鲜、PID与当前服务一致时显示会话确认；网络可用性仍需实际打开网页检查。页面每5秒刷新状态，不覆盖未保存的表单。

账号元数据保存在 UCI；密码保存在 `/etc/esurfingdialer/accounts/<id>`（root专用目录0700、文件0600），仅当前密码复制到 `/tmp/esurfingdialer/password` 供服务读取。RPC不会返回密码，也不授予前端通用文件读写或命令执行权限。旧命令行账号继续显示为“原有命令行账号”，原密码文件保留；要通过网页编辑，可新增一个网页账号后切换。

切换账号不会重置设备身份。procd更换同一实例，等待旧进程退出再启动新进程；服务端注销是否成功仍需现场确认。配置变更可能导致短暂断网。

## 构建

使用官方 SDK `openwrt-sdk-24.10.8-x86-64_gcc-13.3.0_musl.Linux-x86_64.tar.zst`，SHA-256：

```text
ac4a0405d2eea821b06f93c14ba13ffa90ad0457648903df7dde02570027ab21
```

SDK 放在 Linux 文件系统中，避免 Windows 大小写、权限和符号链接影响。准备 CMake、Ninja、GNU make、GCC/G++、Git、wget/curl、Python3/distutils、gawk、rsync、patch、unzip、zstd 等 SDK 主机工具后执行：

```sh
SDK_DIR=/opt/openwrt/sdk REPO_DIR=/workspace sh Products/OpenWrt/scripts/build-ipk.sh
```

脚本会下载 SDK feeds 和库源码，实际依赖包括 libstdc++、libcurl、OpenSSL、liblzma、zlib、证书包及其传递依赖；不沿用 Debian/glibc 动态库。安装包输出在 `artifacts/packages/OpenWrt/24.10.8-x86_64` 下按核心和 LuCI 版本命名的目录，构建日志位于 `artifacts/build/OpenWrt/24.10.8-x86_64`。不自动提交、推送或发布。

SDK 必须启用 `CONFIG_BUILD_NLS=y`。核心 r8 将私有精简版 libxml2 2.14.5 和 GNU libiconv 1.17 安装到 `/usr/lib/esurfingdialer`。提供 GB18030、GBK／CP936、GB2312、Big5／Big5-HKSCS、UTF-8／16／32、ISO-8859-1／15、Windows-1252 等编码。安装依赖、库来源及裁剪说明见仓库中的私有库文档和包内许可证。识别用 ARM ELF 数据以 gzip 保存，由服务用户解压并作为数据解析。

## 安装与首次使用

先确认 CPU、包管理器、可用空间，并停止旧 Docker/其他版本的认证服务及其自动重启任务。同一账号同一网络只运行一个认证程序；本包不自动停止已有容器，也不能自动复用其设备身份。

```sh
ubus call system board
opkg print-architecture
df -h /overlay /tmp
opkg update
opkg install /tmp/esurfingdialer_3.0.0-r3_x86_64.ipk /tmp/luci-app-esurfingdialer_3.0.0-r3_all.ipk
/usr/sbin/esurfing-native --version
```

`opkg` 从设备当前配置的软件源解析依赖；不要为了本包替换系统软件源或使用 `--force-depends`。首版不是完整离线依赖合集，认证前无法访问软件源时需另行准备依赖。若出现架构或依赖版本错误，请保留错误信息停止安装。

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
cat /etc/esurfingdialer/state/health.json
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

身份和计划保存在 `/etc/esurfingdialer/state`；日志位于 `/tmp/esurfingdialer/logs`，总量上限 1 MiB，重启系统即丢失。首版健康记录每 60 秒写入持久目录，适合先在 x86_64 存储设备测试；小闪存设备适配前需分离易变状态。不要删除或随意覆盖 `device-state.json`，不要向运行中的程序复制 Docker 状态。

升级或卸载前，停止服务并备份整个 `/etc/esurfingdialer` 和 `/etc/config/esurfingdialer` 到安全位置。opkg 配置保留和 sysupgrade keep 列表不等于异地备份，设备恢复出厂、强制卸载或不保留配置刷机仍可能丢失资料。

```sh
/etc/init.d/esurfingdialer stop
/etc/init.d/esurfingdialer disable
opkg remove luci-app-esurfingdialer
opkg remove esurfingdialer
```

不自动清理设备身份和用户配置；不自动启动旧 Docker。

## 验收边界

构建、隔离安装和替身测试通过后，仍需在目标 iStoreOS 完成：首次登录及心跳、真实上网、断网恢复、计划退出重启、手动停止不复活、系统重启身份不变、安装升级和长期资源观察。未实测的设备不列为已支持。

参考：[官方 SDK](https://downloads.openwrt.org/releases/24.10.8/targets/x86/64/)、[iStoreOS 版本源码](https://github.com/istoreos/istoreos/blob/istoreos-24.10/include/version.mk)、[procd 服务机制](https://openwrt.org/docs/guide-developer/procd-init-scripts)。
