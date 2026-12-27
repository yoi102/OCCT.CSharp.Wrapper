# P1 离线验收包

当前用户决定：干净系统验收先不做。此文件说明以后如何使用验收包，不表示已经运行；P1 严格 Gate 保持未通过，P2 保持未开始。

build.ps1 从本轮已核验的 PackageReference 消费者生成 artifacts/acceptance/<run-id>.zip。包括 self-contained .NET 10 win-x64 程序、原始 nupkg、许可证、SHA-256 清单和兼容 Windows PowerShell 5.1 的运行器。不需要安装 .NET SDK、OCCT 或 SWIG，不联网、不启动 Windows Sandbox、不自动安装前置组件。

## 前置条件

- Windows 10/11 x64，使用 64 位 PowerShell。
- 已安装与 MSVC 14.44 兼容的 Microsoft VC++ 2015–2022 x64 Redistributable。self-contained 只包含 .NET runtime，不包含 VC++ runtime。运行器检查缺项并报告失败。
- 使用本轮 ZIP，解压到新的本地目录。将 ZIP 的 SHA-256 与原仓库 reports/runs/<run-id>/acceptance-kit.json 比较，再运行。清单用于检查传输完整性，不是数字签名。

## 以后执行

普通本机回归使用：

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Run-Acceptance.ps1 -MachineRole local

真正的干净机器或普通虚拟机上，先说明机器的来源和已安装前置条件，然后运行：

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Run-Acceptance.ps1 -MachineRole clean_system -MachineDescription "新建的 Windows x64 VM，仅安装官方 VC++ x64 runtime，无 OCCT/SWIG/开发工具链"

MachineDescription 必须写真实环境，不能照抄示例冒充实测。运行器记录选定的环境字段、工具路径、CRT 版本、原生命名模块路径及哈希；从 TEMP 运行，清理相关进程变量并在结束时恢复。它只执行验收程序，环境清理不是干净机器证明。

每次输出到 results/<时间-随机号>/，包括命令、退出码、26 项场景、环境、模块来源及结果。失败也保留日志。将整个结果目录连同本轮 ZIP 哈希交回开发仓库复核；人工确认是真正独立干净环境，并核对 run ID、包和模块哈希后，才可关闭 CONSUME-02。运行器不自动修改项目状态，local 结果不能关闭该 Gate。

## 当前状态

包已准备和实际运行是两个状态。以 acceptance-kit.json 的 prepared / executed 和项目进度为准。目前干净系统验收按用户要求延期；没有这项日志时，不将 P1 或完整发布能力标成通过。
