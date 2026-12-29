# Docker C++ v3.0.0 local stable release

Built on 2026-11-09. All packages use stable channel; no experimental opt-in.

| Package | ZIP MiB | Expanded package directory MiB |
| --- | ---: | ---: |
| amd64 | 8.22 | 8.21 |
| arm64 | 7.79 | 7.78 |
| armv7 | 6.76 | 6.76 |
| auto | 22.69 | 22.69 |

Runtime rootfs: amd64 24.73 MiB, arm64 25.27 MiB, armv7 19.3 MiB.

Each architecture passed 29 regression tests; two optional private tests were skipped in CTest and nine private corpora were then tested separately in each actual runtime filesystem. Each corpus passed 331 checks. Coverage includes logs, heartbeat recovery, log failure, planned exit, identity, state sync failures, DNS, twelve encoding conversions, XML, TLS, health, watchdog and clean nonroot PID1 exit.

ARM testing used QEMU, not physical hardware or campus authentication. The user reported amd64 test-build field acceptance; stable builds were checked offline afterward.

ICU, unused network libraries, Bash and ldd are absent. CA trust, Chinese/Unicode conversion and timezone data remain. Build tools and source archives stay in builder stages. Package entry names are ASCII and documents are English.

The auto bundle imports only the detected architecture. Engine, caches, logs and old images are excluded from size metrics.

Stop the previous native container, extract into a new directory, copy the old .env or create it from .env.example, then run sh install.sh and sh start.sh. Keep existing volumes. The previous Compose project/container identity is deliberately retained to preserve state. Do not use docker compose down -v. Detailed UTF-8 logs remain in ./log, keeping today and the previous two calendar dates.

For source builds select --target runtime-slim --build-arg NATIVE_RELEASE_CHANNEL=stable. The default Dockerfile target remains the full-runtime fallback.

Evidence: artifacts/build/release-20261109/release-validation.json and per-architecture logs. No remote push or public publishing was performed.

## 2026-10-30 实验版记录

> 历史开发记录：本文保留当时的实现和验证快照；当前功能、配置及交付状态见[文档入口](../README.md#dockercpp)。

### 测试包

从仓库根目录进入：

`artifacts/packages/DockerCpp/ESurfingDialer-DockerCpp-v3.0.0-experimental.zip`

大小143426271字节（约136.8MiB）；SHA256：

`cbeed6f931db6333bada6d6c5a6b36ee40e18bd87d09dbf07ecbca41978c7054`

同名目录是已核对的解压内容，包含三架构镜像（amd64、arm64、ARMv7）、安装/启动脚本、Compose、环境模板、中文说明、许可证及文件校验。没有真实.env、账号、密码或用户data；本包不含Java/JVM。

本次从当前`Products/DockerCpp`重新构建，并将CMake版本、程序`--version`、镜像版本标签统一为3.0.0；不是从旧0.1.0镜像直接改名。原丢失的历史实验包没有恢复，本包是新交付。

### 启动即退出：NATIVE_EXPERIMENTAL_REQUIRED

该错误表示实验开关未开启，程序主动以78退出；不是这条日志已证明认证或镜像架构有故障。原实验包默认关闭开关，安装只创建容器，直接点击Docker界面“启动”会遇到此提示。

在软路由的实验包目录编辑 `.env`，将原有的 `NATIVE_EXPERIMENTAL=0` 改为 `NATIVE_EXPERIMENTAL=1`，保存后执行：

```sh
sh start.sh
docker compose -f compose.native.yml logs --tail 80
```

先手动停止其他认证程序。必须通过 `start.sh` 应用配置；Docker界面的“启动”或“重启”沿用旧容器环境，不能应用修改后的 `.env`。如果仍提示同一错误，检查启动命令所在终端是否设置了 `NATIVE_EXPERIMENTAL=0`：终端环境优先于 `.env`，应取消该覆盖后再运行脚本。不要公开 `.env` 内容。

2026-10-30启动脚本修复：安装结束提示明确列出实验开关；启动前使用Compose实际插值结果检查开关，未开启时直接提示操作方法，不再执行容器启动。配置解析失败同样拒绝启动。不执行或自动修改账号文件，保留默认关闭和旧容器互斥。脚本源码修复不会自动更新此前交付的ZIP或镜像；上述手动处理方式适用于原包，无需重建镜像。

开启开关只解除实验模式阻断，后续认证、原生算法等价和长期稳定性仍需验收。

### 验证与限制

- 三架构各17组Dockerfile构建回归通过；amd64原生运行，ARM为Docker CPU仿真。
- 三架构使用network:none、合成账户、只读根目录和UID10001验证真实PID1、健康、过期实例/启动标记拒绝、同UID停止守卫和最终stopped状态；只清理各自测试容器，没有访问用户生产配置或现有容器。
- 导出三架构镜像，压缩后流式解压摘要一致；Docker归档标签、架构、用户和版本核对通过。实际重新导入本轮三镜像，配置及所有文件系统层与受测镜像一致。
- 程序实际`--version`为3.0.0，包内SHA256、ZIP CRC通过；安装/启动脚本的42项隔离检查通过，覆盖架构选择、已有配置保留、仅创建/显式启动、旧实例互斥和不支持架构拒绝。
- Compose用独立合成.env进行真实config语法检查；未在实体路由器执行完整install/start操作。

**尚未验收**：真实校园网认证、Android32/2082原生算法等价、实体ARM/OpenWrt和长期稳定性。本地回归与无网启动不能替代这些验收。版本号3.0.0不表示已成为稳定正式版。

构建、镜像导出、导入和脚本检查证据在`artifacts/build/DockerCpp/v3.0.0`；各架构生命周期原始证据在`Products/DockerCpp/build-msvc/v300-*`。BUILDINFO.json记录源码摘要、未提交状态及明确验证边界，SHA256SUMS核对包内文件。
