# Windows 经典客户端

本目录维护 C# / WPF 客户端和 Kotlin/JVM 核心。[v2.4](../../Docs/V2.4-RELEASE.md) 是公开稳定版，当前源码与本地测试安装器为 [v2.4.1](../../Docs/V2.4.1-FIXES.md)。[C++ 测试客户端](../WindowsCpp/README.md) 独立维护。

[使用说明](../../Docs/Windows/WINDOWS-USER-GUIDE.md) · [故障基线](../../Docs/Windows/WINDOWS-STABILITY-AND-MIGRATION-BASELINE.md) · [修复与验收](../../Docs/修复与优化总记录.md#windows)

## 当前能力

- 按 Pen 的449×912窗口预览实现主页、日志、设置和账户弹层；固定悬浮导航和上下渐隐，右上角只留最小化/关闭。修正连续缩放回跳和账户圆角遮罩缺口；设置入口只留悬停反馈。
- 启动尺寸以125% DPI下449×912为基准，跟随Windows缩放比例并按工作区90%等比限幅，留出屏幕边缘和任务栏；手动等比调整与后台恢复保留。2K/125%实机仍为449×912，小屏及高DPI运算已覆盖，跨屏实机仍待验证；此项进入 v2.4，历史安装包保持原样。
- 设置页支持滚动，新增宽带充值、修改密码的默认浏览器跳转（v2.4）。
- 内嵌 Noto Sans SC 静态字体，换机器无需另外安装字体；来源和许可见 `app/ESurfingDialerLite/Fonts/NOTICE.txt`。
- 托盘后台运行，可设置后台连接状态提示。
- 多账户添加、编辑、删除和切换，兼容旧版单账户配置。
- 密码使用 Windows DPAPI 按当前用户加密保存。
- 可选开机自启。
- 可选启动后自动连接。
- 可选开机启动后后台运行，以及增强连接恢复。
- 内置日志查看和日志包导出。
- 安装包内置 .NET 运行环境和精简 Java 运行环境。
- 认证核心从 `core/ESurfingDialerCore` 源码重新构建，不反编译旧 `client.jar`。

## 版本沿革

- `1.00`：第一版测试安装包。
- `1.01`：界面底部增加免费开源说明和原作者项目致谢链接。
- `2.0`：重做客户端界面，加入多账户、日志导出、连接恢复和认证状态托盘图标。
- `2.1`：完成轻量增强连接策略，加入有边界的异常恢复与恢复事件日志。
- `2.2`：完善认证核心的健康信号、异常恢复边界和回归覆盖；此 Windows 客户端未经真实长期环境验证，仅供尝鲜测试。
- `2.3beta`：补齐会话初始化诊断、动态门户入口、严格响应校验、会话 IP 隔离、无效句柄边界、有限协议重试与有时限的阶段监督；真实认证兼容性待现场验证。
- `2.3beta.2`：本地测试包，加入八项与六项后续修复、修复实际程序入口崩溃；文件版本 2.3.0.2，核心仍为 1.4.0。未推送或发布，真实连接与长期使用仍待验收。
- `2.3beta.3`：加入门户属性查询串/等值auth兼容与分阶段XML诊断；修复启动验证误通过，统一执行核心回归、发布副本回归、实际EXE就绪/清理及来源/摘要检查。文件版本2.3.0.3，核心仍为1.4.0；UA2104修复版10-09首次认证已通过，长期待验。
- `2.4`：纳入 UA2104、内嵌字体、设置入口、自适应窗口和统一发布验证。
- `2.4.1`：修复会话归属与恢复预算，增加每日重登。

## 源码验证

以下命令在本目录执行，要求已准备 .NET 10 SDK、JDK 17/21 与 Gradle/依赖缓存。JDK 路径不同的机器替换参数；此流程不生成安装器。

```powershell
./scripts/Build-Core.ps1 -Offline -Regression -Jdk17 'D:/Java/JDK17' -Jdk21 'D:/Java/JDK21'
dotnet build ./app/ESurfingDialerLite/ESurfingDialerLite.csproj --no-restore
dotnet run --project ./tests/ClientRegression/ClientRegression.csproj --no-restore -- artifacts/client-regression --core
```

缺少还原资产时先执行 `dotnet restore ./tests/ClientRegression/ClientRegression.csproj --ignore-failed-sources`；忽略不可用源不等于缺少依赖也能离线构建。09-29 本地结果为 167 项认证、63 项恢复、121 项客户端检查，使用本机 HTTP/原生替身；实际学校认证仍需验证。

## 安装包构建

使用 PowerShell 7 与已有 Inno Setup 6、SDK/JDK/依赖缓存。统一入口按版本创建新的dist、验证和交付目录，拒绝覆盖；只有核心回归、包内DLL/JRE/.NET/JAR副本回归、真实EXE就绪及清理、文档和保护检查均成功，才复制最终安装器并记录通过。源码验证不需要打包。

```powershell
pwsh -NoProfile -File scripts/Build-LocalBeta.ps1 -Offline
```

正式构建入口为 `scripts/Build-Release.ps1`。两个入口从工程读取版本。重复构建需指定新的 `-OutputRoot`、`-ValidationDirectory` 和 `-DeliveryDirectory`。底层 `Build-Installer.ps1` 只负责安装器编译。

## 日志位置

运行后日志保存在：

```text
%LOCALAPPDATA%\ESurfingDialerLite\logs
```

在“设置”里点击“导出日志”，选择保存位置后生成 ZIP。导出包不包含账户配置文件，并对已知账号、密码等敏感字段脱敏；分享前仍建议检查内容。

正式 v2.4 构建并执行全部门禁：`pwsh -NoProfile -File scripts/Build-Release.ps1 -Offline`。输出目录必须全新，支持 OutputRoot、ValidationDirectory、DeliveryDirectory；旧本地 beta 构建仍使用 Build-LocalBeta.ps1。详见[v2.4说明](../../Docs/V2.4-RELEASE.md)。
