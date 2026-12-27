# OCCT CSharp Wrapper 开发启动指令

版本 2.2 · 2026-10-23

本文件定义工程启动与续接方式，不作为实时进度。先读同目录 `OCCT.CSharp.Wrapper_Implementation_Spec.md`。Markdown 为维护源，Word 为同步阅读版。

AI 的完整入口现为仓库根目录 [AGENTS.md](../AGENTS.md) 和 [docs/ai-start-here.md](../docs/ai-start-here.md)。开始前读取 [当前进度](../docs/progress.md)、[任务依赖与完成条件](../docs/implementation-plan.md)、[验证规则](../docs/validation.md)及 [结构化状态](../docs/project-state.json)。以下内容是技术摘要，不能代替任务与 Gate。

用户要求完成全部开发并使用 SWIG 批量生成，不逐类手工迁移；已覆盖此前不进入 P2 的限制。2026-10-23 已允许本机生成、编译、测试、打包和包消费，编译/测试在 G:\proCache\OCCT.CSharp.Wrapper 独立副本执行。版本跟随 OCCT 加 -preview.N，当前 8.0.1-preview.1。干净系统验收延期，不执行 CI 和公共发布；未执行 Gate 不标通过。用户禁止 Windows Sandbox，不得启动它。先读进度和 docs/generator.md；旧运行证据属于 Bootstrap 候选，不覆盖新生产输入。

## 固定目标

- 用 SWIG C# 后端生成 OCCT 绑定，bridge 用普通 C++，不使用 C++/CLI。
- 首期只有 `net10.0`、Windows x64；不支持 .NET Framework，不建立 packages.config 消费者。
- OCCT 8.0.1，标签 `V8.0.1`，commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`。
- SWIG 4.5.1，commit `88649f559942c29a228fa783dd01581e217bcb20`。该组合仍须兼容性实测。
- 最新正式版信息已于 2026-10-22 在线核实。实施前若升级，统一更新版本组、重跑 Gate，构建中不追随 latest。
- 用 `runtimes/<rid>/native` 预留多平台结构，未经过目标平台运行的 RID 不声称支持。

## 架构要求

每模块一个程序集、一个 SWIG bridge 及独有 Toolkit，不建收纳全部 native 的大包。类型、Toolkit、第三方文件和资源有唯一拥有者，依赖图无环。归属从 8.0.1 源码和二进制确定，不照抄候选清单。

跨模块使用 `%import`，但须单独处理 C# internal 访问和继承转换；用最小第二模块实际编译运行，不公开任意指针构造器来修补。

不修改生成目录和 OCCT 源码。Handle 代理释放 Handle 包装，不直接 delete transient；Shape 内部引用优先复制。全部 native 入口转译异常，Dispose 幂等，拦截释放后调用及参数传入。

## 第一轮只做 P0 和 P1

1. 检测 .NET 10 SDK、MSVC v143、Windows SDK、CMake、构建工具、Python、SWIG 的实际版本和路径，不需要 Framework Developer Pack。
2. 获取冻结 OCCT/SWIG，检查 commit、归档哈希和许可；建立 global.json、版本锁、CMake 和 build.ps1。未校验下载不进入发布构建。
3. 用 SWIG 真实生成 gp_Pnt、gp_Vec 的 C# 和 C++，编译 net10.0 与 win-x64 bridge。P0 手写 native 探针不代替 P1 绑定。
4. 生成 Foundation 本地 NuGet，使用 lib/net10.0 与 runtimes/win-x64/native；校验原生依赖闭包和唯一归属。
5. 用第二程序集探针验证 Foundation 类型作为参数和返回值，检查 `%import`、内部访问、类型唯一性和释放路径。
6. 干净 Console 只引用 nupkg，指定 win-x64，验证 gp_Pnt(1,2,3)、坐标、运算、10,000 次创建释放、重复 Dispose 及释放后使用，不借开发机 OCCT PATH。
7. 输出环境、构建、依赖、包内容、覆盖及测试报告。分别记录通过、失败、未运行，P0/P1 Gate 通过后再进 P2。

## 后续要求

P2 关闭 Shape/Handle、借用、继承和异常；P3 验证 Box、布尔和 Unicode STEP 往返；P4 完成多包及 framework-dependent/self-contained publish 消费；P5 扩覆盖；P6 发布工程；P7 按需增加平台和 Viewer。

不能把生成成功当作运行成功，Windows 成功当作跨平台成功。报告包括修改、命令、证据、阻塞、下一步；CI、人工 UI、签名和公共发布分别报告。
