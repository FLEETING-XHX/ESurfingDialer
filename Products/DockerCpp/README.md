# Docker C++ 3.0.1

[下载](../../README.md) · [图文安装](../../Docs/教程/Docker新手安装教程.md) · [兼容规则](COMPATIBILITY.md) · [运行时裁剪](../../Docs/DockerCpp/MINIMAL-GLIBC-RUNTIME.md)

正式包支持 amd64、arm64、armv7。自动版只导入本机架构。升级时停止旧容器，保留 `.env` 和状态卷，在新目录执行 `sh install.sh`，填写账号后执行 `sh start.sh`。安装只创建容器。默认容器名为 `ESurfingDialerNative-v3.0.1`，项目名沿用 `esurfing-native-v300`，以复用 `native-state` 卷。自定义项目名的部署需沿用原名，避免执行 `down -v`。

## 状态与每日重启

- 状态卷挂载在 `/data`，保存设备身份和 `daily-restart.json`。旧 `reauth-plan.json` 保留，当前程序不读写它。
- `DAILY_RESTART_ENABLED=1` 时，每天在北京时间 04:00 至 06:00 前首次满足条件时登记当天计划、清理会话并退出。Docker 通过 `unless-stopped` 拉起新进程。手动停止后保持停止，错过窗口不补执行。进程启动至少 15 秒后才触发计划，计划不可写时继续普通认证和故障恢复。
- 使用 `DAILY_RESTART_SAFE_WINDOW_START_HOUR` 和 `DAILY_RESTART_SAFE_WINDOW_END_HOUR` 设置同日窗口。未配置新键时兼容 `AUTO_REAUTH_ENABLED` 和 `AUTO_REAUTH_SAFE_WINDOW_*`。查看 `RESTART_PLAN`、`SCHEDULED_RESTART_TRIGGERED`，再核对新进程的 `LOGIN_CONFIRMED` 和 `HEARTBEAT_OK`。

## 日志与排障

`docker compose -f compose.native.yml logs --tail 80` 查看中文摘要。首次心跳成功后每 30 分钟汇总，失败和恢复即时记录。详细日志在 `./log`，挂到 `/data/logs`。安装脚本将目录设为 10001:10001、0700，直接用 Compose 时需自行准备权限。旧卷中的日志不会自动迁移，避免与 Kotlin 版共用目录。

默认 `LOG_RETENTION_DAYS=3`，按本地日历保留今天和前两天，设为 0 只保留当天。每小时和跨日检查。单文件 `LOG_FILE_MAX_BYTES=10485760`，总量 `LOG_TOTAL_MAX_BYTES=52428800`，轮转 `LOG_ROTATED_FILES=2`。容量限制可提前清理旧文件，当前活动文件受保护。Docker 的 json-file 单独限额。

- `OPERATION_FAILED` 记录阶段、进程内尝试序号、耗时、curl 与 HTTP 结果和恢复延迟。HTTP 状态 0 表示没收到状态码。检查 `NETWORK_STATE` 与同一时段的探测结果。
- 每 5 秒观察接口。用 `WAN_INTERFACE`、`WAN_PHYSICAL_INTERFACE` 指定 Linux 逻辑及物理设备名。留空只从 IPv4 默认路由识别候选，IPv6 或策略路由请显式配置。最多汇总八个探测失败，证据变化后重新报告。
- 运行 `sh collect-host-diagnostics.sh` 对照退出状态、OOM、重启、健康记录和接口变化。退出码 137 需结合 OOM 标志研判。此脚本在宿主机执行，容器无需 Docker 套接字或额外权限。

## 构建与验证

Linux 需要 CMake、Ninja、C++20、libcurl、libxml2、LZMA、OpenSSL、CA 证书、时区数据和 jq，时间 ABI 至少 64 位。在本目录执行以下命令。

```sh
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DNATIVE_RELEASE_CHANNEL=stable
cmake --build build
ctest --test-dir build --output-on-failure
```

Compose 使用 stable。直接构建 Dockerfile 时默认是实验通道和完整运行时，正式精简镜像选择 `--target runtime-slim --build-arg NATIVE_RELEASE_CHANNEL=stable`。保留 `runtime-slim-control` 作对照。正式导出入口为 `scripts/package-release.py`，版本取自 CMake，镜像、生命周期记录和构建输入必须匹配。实验包使用独立标签及显式 `NATIVE_EXPERIMENTAL=1`。

Windows 仅进行核心测试。离线用例使用合成账户和回环服务，私有样本缺失时对应组跳过。生产镜像不含 JVM 或时钟替身。[ARM 文件](profiles/README.md)只作为识别数据。
