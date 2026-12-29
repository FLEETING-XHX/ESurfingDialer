# Docker C++ 兼容与现场验收

当前交付为 3.0.1。部署和定时策略见[运维说明](../../Products/DockerCpp/README.md)，旧状态迁移见[兼容规则](../../Products/DockerCpp/COMPATIBILITY.md)。下列历史结果按版本与通道使用。

## 必须保持的行为

- Docker沿用已验证Android32/2082通道，不能因Windows候选命中而擅自切2104；未知算法明确拒绝，有界重试，不无限重新取模块。
- 保留门户返回的动态端点、会话独立身份/IP，首次keep确认前authenticated=false。
- 外网可达与本核心会话分开；外网已通但无会话是明确状态，不伪造成功也不因此重启。
- 一个状态目录一个核心所有者；停止/切账户/代次切换取消旧工作，旧写入不得覆盖新状态。
- 超时/心跳/退避用单调时钟；日志不能输出账号密码、ticket、明密文、密钥和完整敏感URL。
- 定时维护采用每日容器重启，保留旧版周期学习数据。

## DCPP-5 现场验收

现场测试须避开现有连接的使用时段，并先确认旧核心的停止/回退安排；新状态目录只能复制稳定快照中的身份和计划，不能与Kotlin共享活动卷或同时用同一账号认证。

| 场景 | 验收关注点 | 目前证据边界 |
| --- | --- | --- |
| 首次认证，服务端延迟5–10秒 | authorizing/confirming均authenticated=false；首次keep成功才online | 已有合成链路；现场待验 |
| 浏览器能上网，但无本进程会话 | external_online、networkOnline=true、authenticated=false；无无限补登/重启 | 已有离线状态与真实进程替身；旧服务端会话仍有效也可能造成该现象 |
| 登录返回后首次keep失败 | 不假报已认证；有限确认和恢复预算 | 已有合成回归；现场待验 |
| 探测慢/失效，但本会话keep正常 | 探测线程不饿死keep，报告继续更新 | 已有线程和实际进程回环；现场链路待验 |
| 同门户/换门户/换IP | 同候选计数、宽限/冷却不被成功keep延长；旧响应不能推进新代次 | 已有离线策略和请求测试；现场切网待验 |
| 心跳短暂失败后恢复 | 恢复事件只记录一次，恢复预算只按正式确认规则处理 | 已有合成测试；不能用外网恢复冒充本会话恢复 |
| 未知/轮换模块 | 有界取模块，未知ID明确paused；外网观测仍更新 | 已有实际进程合成用例；运营商真实轮换待验 |
| 主动停止/进程异常退出 | PID1停止、无残留写入者/旧健康覆盖；TERM_REQUEST_SENT_UNCONFIRMED不当作注销确认 | 已有实际容器/子进程；服务器注销语义待验 |
| 每日重启 | UTC+8 窗口、计划持久化和回拨，重启后首次心跳确认 | amd64 测试包有现场反馈，跨窗口手动停止和错过窗口仍需复测 |
| 文件满/日志失败/健康停更 | 有界队列、不阻塞心跳；失败退出；watchdog冷却且不误杀新实例 | 已有合成/实际管道和容器守卫；不可中断内核I/O仍靠容器停止兜底 |
| 手动停止/暂停容器 | watchdog永不主动启动；默认关闭，仅监督运行中的匹配容器 | 已有替身和实际守卫；实体OpenWrt安装待验 |
| 物理ARMv7/ARM64路由器 | 内核、Docker、glibc/time64、只读根目录、UID/卷权限、信号、资源 | 当前ARM仅Docker CPU仿真 |

资源验收应记录首次认证、解密、正常心跳、重试/切网、重认证的峰值与稳定期CPU/内存，并观察至少一个计划周期。当前隔离无会话容器的docker stats只是空闲快照，不能拿来承诺认证峰值或长期稳定性。镜像逻辑大小、ELF大小、压缩下载大小、进程RSS与容器内存也必须分开。

## 回退与停止条件

如原生差分不匹配、身份变化、认证误报、恢复无界、状态覆盖或持续增长，停止实验并保留固定错误码、版本/镜像摘要和经过脱敏的时间线。保留旧身份/计划与原Kotlin部署配置；不删除旧卷、不执行down -v、不把新schema3健康文件复制回旧目录。文件级回退演练已通过，实际生产容器回退尚未执行。

## 原生对照起点（2026-10-30）

旧Docker源码的Constants.kt使用CCTP/Android8_vpn/2082，hook/AndroidMock.kt明确for32Bit()，资源libdaproxy.so的SHA256为69948f5005c308166f7de48a0520edde792ad786ed3bf52d6d0d674d6b055a3c。本轮只读源码和计算摘要，没有执行该原生库。

Session.kt的正式接口顺序是load(模块字节)→aid(handle)，其后enc/dec使用该句柄，结束free(handle)。模块头部候选UUID不能直接代替aid返回值。当前Research保存的官方Windows .zxm与Windows 2104历史日志，均不能补上此Docker通道的实际模块和可重建上下文；本轮文件清单未找到可用的2082原始.zsm与方向性黄金向量。只有动态模块响应摘要、候选ID或成功日志，无法还原这些字节。

C++的95分支参考输出、参考自身往返、合成HTTP闭环、ARMv7/ARM64 Docker仿真都已有独立用途；它们不等同于上述原生库在同一实际模块下的输出。Linux ARM镜像能执行，也不代表Android认证算法已经等价。

## DCPP-VALIDATE-01 离线对照要求

按通道与版本保留以下材料。

| 材料 | 必须记录 | 缺失时的处理 |
| --- | --- | --- |
| 正确通道模块 | Android32/2082、响应原始字节、长度、SHA256、来源时间 | 标记MODULE_MISSING，不能拿2104或虚构UUID替代 |
| 实际原生身份 | 指定lib摘要、load成功、aid实际返回值、头候选值及二者关系 | 标记AID_UNVERIFIED，不能默认等于候选 |
| 可重建会话 | 明确MAC/Client-ID、合成IP/输入、随机/时间/序列条件、调用顺序与释放边界 | 标记CONTEXT_INCOMPLETE，不要求无条件密文相等 |
| 同方向输出 | 请求enc输入/输出完整字节；独立合法响应密文的dec输入/输出完整字节 | 标记DIRECTIONAL_VECTORS_MISSING，不用enc→dec自身往返替代 |

尽量只使用合成XML和合成身份，不包含真实账号、密码、ticket或用户网络标识；不能把线上原始请求/响应直接放入公开fixture、日志或发布包。保留模块与oracle产物的来源、摘要和实验命令；默认不输出密钥。已有参考数据的来源等级保持不变。

最小输入集覆盖UTF-8字节长度0、1、7/8/9、15/16/17、31/32/33，中文/补充平面字符，以及XML转义和CR/LF。零字节只在原生接口契约确认允许后测试。比较请求方向、响应方向、hex大小写/长度、首尾字节和错误分类；重复同会话与新会话调用，检查状态依赖。

若不相等，先定位选择算法、编码、显式长度、填充/封装、方向和上下文；不裁掉不理解的前后缀来制造一致。历史Windows原生实验曾出现字符串往返长度不同，因此不能强加dec(enc(x))==x作为官方接口已知契约。只对有独立证据的分支登记等价；不能用一例覆盖95分支。

## 早期迁移与离线验证（2026-10-29 至 10-30）

| 阶段 | 工作与退出条件 | 当时状态 |
| --- | --- | --- |
| DCPP-0 | 固定协议、生命周期、阶段和回退边界 | 已完成本轮规格记录 |
| DCPP-1 | C++状态机、有限重试、网络与会话分离、目录所有权、原子健康上报；真实编译和离线回归 | 本地通过，包含跨进程锁与SIGTERM实际进程检查 |
| DCPP-2 | 独立C算法库适配、严格输入边界、模块ID解析、来源清单；参考对照与边界回归 | 95分支适配及参考对照通过；ARM32原生等价仍待证 |
| DCPP-3 | libcurl/libxml2传输与门户发现、XML/checksum/ticket/login/首次keep/持续keep/term；本地HTTP模拟闭环 | 核心链路、身份/周期计划、独立探测调度和实际进程回环闭环通过；完整协议异常/现场兼容仍待验 |
| DCPP-4 | Docker构建、非root运行、信号/健康/日志/配置/重启计划、隔离容器验证 | 三架构compat实验镜像、非root只读根目录和文件级回退通过；未切生产，日志/监控/长期/实体环境仍待验 |
| DCPP-OPS-01 | 旧文件日志归档/保留与schema3监控迁移，保持直接PID1和停止/手动暂停边界 | 本地完成；三架构文件日志/健康/监控边界与实际容器守卫通过；实体OpenWrt仍待验 |
| DCPP-5 | 目标校园网与算法等价、真实恢复/注销、长期资源验收 | 等待现场资源；不能由模拟替代 |

- Windows MSVC/Ninja三组回归通过；Linux GCC/CMake五组通过：25项状态/所有权断言、2000项算法检查（含475条修改前参考输出）、2280项畸形密文边界、55项协议检查（含每请求时间刷新）、4个真实loopback HTTP场景。
- Linux ASan+UBSan+泄漏检查五组全部通过。发现并修正参考SM4/SNOW3G的整数提升左移UB，修正前475条合成参考输出全部保留，修正后逐条相同；来源清单记录原摘要和local_sha256，37文件及独立工厂核对通过。
- 检测环境出现默认PIE下最小空main也5/20随机ASan崩溃；仅sanitizer构建改非PIE后最小main20/20通过，完整套件通过。Release构建未因此关闭PIE。早期失败日志保留，不把失败当通过。
- 实验运行镜像`esurfing-dialer-native:experimental`当前ID `sha256:753322a08029cdfd125362086368bc391577f34f03902a618259777f2a9ece98`，镜像逻辑大小50204507字节；Release ELF374632字节，SHA256 `c5b9046638d9328e5e626aa01c99086f06064680b31def6de1573f9719d6f21d`。不是压缩下载、内存或长期认证实测。
- 实际镜像默认UID/GID10001、无Java；在`--network none`下以合成账户测试默认实验开关、第二进程锁拒绝、SIGTERM结束、健康脚本拒绝已停止状态均通过。Compose仅用.env.example执行config语法核对，未load任何真实.env。
- 来源与可移植验证脚本：Native/scripts/Verify-Sources.ps1；完整Linux/Windows/ASan与镜像构建日志在Native/build-msvc/（忽略目录）。测试向量均为合成全'a'输入，不含真实账号/票据。
- Native/build-msvc/validation-report.json记录77份源文件身份、最终ELF/镜像摘要及实际验证边界。早期ASan递归诊断产生225766448字节日志，已完整压缩为sanitize-fixed-full.log.zip（1097152字节），解压流SHA256与原文件相同后才移除原生成日志，失败证据保留。

新增证据：Windows五组回归、Linux十一组（32状态/配置/时间、38身份/JSON、122计划/门户、2000算法、2280畸形密文、139协议、68旧门户兼容、探测线程并发、两个实际进程回环场景、五个HTTP场景）。十一组ASan+UBSan+泄漏检查通过；实际进程回环使用独立fixture可执行文件，生产ELF不包含允许回环的测试开关。amd64/ARMv7/ARM64镜像各以UID10001、--network none、只读根目录、4m临时目录、cap_drop=ALL通过运行/状态迁移冒烟；19个健康阶段/schema案例及慢报告/坏JSON/无读取权限检查通过。ARM CPU是Docker仿真，未验物理路由器；所有认证均合成，不是现场或Android32/2082原生差分。

第二个实际进程场景专门验证“暂停认证不等于停止网络监测”：未知算法确实只取三次模块后进入paused，随后模拟外网恢复，networkOnline继续变true、authenticated仍false、计划不记录认证成功，TERM正常退出。修复了runtime.cpp原先paused提前continue导致探测快照不再消费的遗漏，不会为了更新外网状态偷偷恢复认证。

本轮异常矩阵还覆盖坏缓存只能被新有效配置修复、坏缓存不得静默回落、三跳限制、重复IP拒绝、有界旧端点回落；冲突Location响应头现在明确HTTP_HEADERS_INVALID，不再采用最后一个值。未知算法的确定性错误三次即暂停（不等30次普通恢复）；心跳协议错误与传输错误在日志/健康中分开，新IP取消直接进入重新发现。

Import-Ciphers.ps1已在新临时目录重放两处unsigned修复，37算法/头文件、独立工厂和95项注册表逐字节摘要与当前相同；没有覆盖原算法文件。导入时核对固定版本的全部原始源文件、工厂与许可证，不把其他上游版本误标为当前commit；要求PowerShell7以保持生成字节。新增.gitattributes让脚本保持LF，同时禁止转换已核对第三方/注册表/向量的字节；core.autocrlf=true下工厂clean-filter摘要仍与原始字节相同。真实.env被Git和Docker上下文排除。

ARMv7曾导入time/localtime_r的GLIBC_2.4接口；最终ELF已实查为__time64/__localtime64_r@GLIBC_2.34，C++要求time_t至少64位。32位glibc显式_FILE_OFFSET_BITS=64/_TIME_BITS=64，测试2038转换及远期计划但没有改系统时间，不外推为现场全栈未来时间保证。密码文件读首行有界且去CRLF，实际回环链路以合成CRLF密码文件优先于错误环境变量通过。

镜像额外健康矩阵最初在ARM仿真失败：正例复用较早的epoch、299秒接近300秒TTL，脚本自身耗时令正例过期。保留*-smoke-timing-failure.log，测试改逐例新epoch并给正例合理余量后，三架构均通过；没有修改生产健康判定来迎合测试。

实际PID1补验（lifecycle-report.json）：只用自建合成断网容器，原生UID10001/cap_drop=ALL时，旧watchdog的docker exec --user0 kill权限被拒绝；同UID发送TERM能退出0并写stopped健康。**OPS-01不能盲搬旧--user0**，必须保持正确同UID、直接C++ PID1、手动停止/暂停不启动、无会话但外网通/paused不循环重启。旧schema2 watchdog对schema3跳过，也不能当已经有原生监督能力。

本机MSVC的中文/showIncludes前缀被CMake识别为乱码，造成一次增量构建旧对象链接失败；失败日志保留。已在忽略目录build-msvc-compat/include-prefix.cmake局部修正前缀并干净构建，实际触碰config.hpp后验证依赖对象重新编译，ninja -t deps列出该头文件。不要把原build-msvc的未经核对增量结果当新代码证据。旧build-msvc/validation-report.json保留为上一阶段镜像记录；新阶段证据写build-msvc/compatibility-validation-report.json。

证据：Windows七组；amd64/ARMv7/ARM64实验镜像各17组构建回归；amd64完整17组ASan/UBSan/泄漏检查通过。Linux63项文件日志/异步/心跳摘要，两个真实子进程满/闭stdout管道，第三个实际运行场景专门验证日志故障取消网络/会话、退出1、最终stopped及一次term。三架构另以当前源码重跑22健康阶段/schema案例加慢报告/重复字段/多JSON/权限检查、26监控边界、原身份/计划复制和日志排空冒烟。监控最后一处Docker .Path调整只涉及宿主脚本，已用当前脚本另做三架构完整回归及实际守卫验证；不把构建时脚本旧副本冒充新证据。ARM仍是CPU仿真。资源只采集无会话空闲快照，不是认证峰值或长时验收。

本地目录Native/build-msvc/experimental-bundle-20261030，包含native-source.zip（105个已核对源文件）、三种平台镜像tar.gz、28份测试/容器证据、阶段/现场规格和SHA256SUMS。镜像压缩归档合计143536062 字节；这是本次Docker保存归档的压缩文件大小，不能替代下载大小/实际内存或认证峰值。逐个核对Docker manifest标签，gzip流式解压SHA256与原导出tar相同，源码ZIP每个entry摘要与验证报告相同。没有执行docker load、推送、发布或部署。离线包为本地实验检查产物，production_ready=false、NATIVE_EXPERIMENTAL默认0；不包含真实.env/用户状态和旧Kotlin发行包。
