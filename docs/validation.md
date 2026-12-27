# 验证与证据规则

2026-10-23 用户明确“你可以用本机验证”，恢复本机生成、编译、测试、打包和包消费。全部开发授权保持；干净系统验收继续延期，不使用 Windows Sandbox，不触发 CI 或公共发布。未运行 Gate 不能标为通过，历史 Bootstrap 结果不能覆盖新生产输入。

完整 p14 本机生成、两侧编译、11 包检查、FDD/SCD、部署负例、示例及自动 UI 已完成，最新范围见 docs/progress.md、docs/project-state.json 及独立 run 报告。历史工具/局部绑定/所有权诊断仅证明各自输入，不能替代该生产证据。

2026-11-02用户再次确认生成优先：按API类别批量补SWIG输入与C#生成，中间只做必要的源码、生成器轻量检查和类型语义索引；不每补一点就跑wrapper语法编译、完整native/managed构建或长循环。新增编译、运行/GC/故障及包消费在生成阶段后集中执行，未运行状态照实保留。必要Clang语义索引不等于wrapper编译；不重复未变输入的成功测量，也不以生成代替编译和运行。

本文件定义工程验收方法。[任务清单](implementation-plan.md)定义任务级完成条件，[规格书](../.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)定义技术要求。实际结果见 reports 和进度；历史 Bootstrap 本地构建、26 项场景与包消费曾验证，最终候选的干净系统 Gate 尚未关闭。用户明确禁止 Windows Sandbox，不得重新启动它。

## 每次运行的记录

实施开始后使用独立 `reports/runs/<run-id>/`，run ID 可采用 `yyyyMMdd-HHmmss-<stage>-<rid>`；冲突时追加序号。记录明确时区，不能将无时区本机时间当作 UTC。

每轮至少记录：

- 任务 ID、源码输入 commit/哈希、工具链锁指纹、Wrapper 版本、RID 和配置。
- 实际命令及工作目录、开始/结束时间、每条命令退出码和日志相对路径。
- 生成、native 编译、managed 编译、运行、打包、包消费各层结果。
- 本轮产物路径、SHA-256、加载模块位置、依赖闭包和已知缺项。
- 失败原因、修复及重试记录。没有执行的项目是 not_run，不是 passed 或 failed。

日志中的凭据应移除；不能把 NuGet token、环境变量全集或其他秘密写入报告。

## 运行结果约定

命令检查结果用 `passed`、`failed`、`not_run`。任务状态还允许 not_started、in_progress、blocked、deferred，见 AGENTS。一次命令成功不自动等于整个任务 passed。

run 记录可以用如下结构，**下面是格式示意，当前不创建虚假的成功报告**：

```json
{
  "run_id": "本轮唯一标识",
  "task_ids": ["P1-02"],
  "rid": "win-x64",
  "configuration": "Release",
  "input_fingerprint": "实际锁文件及输入的哈希",
  "commands": [],
  "checks": [],
  "artifacts": [],
  "limitations": []
}
```

每条实际 command 写 command、working_directory、started_at、finished_at、exit_code、log；每条 check 写 id、status、evidence、reason；每条 artifact 写 path、sha256、kind。未运行 check 的 evidence 为空，reason 必填；成功 check 的证据必须存在并属于该版本组。

顶层 environment/build/native/package/coverage 报告是最新摘要，应引用具体 run。不能覆盖唯一失败日志。重新运行后保留原始失败，以新 run 说明修复和结果；旧成功证据只有在输入未变且适用范围一致时可复用，并标出来源。

## 分层检查

| 层 | 必须检查 | 不能代替的证据 |
|---|---|---|
| 版本与输入 | 官方来源、固定 commit/哈希、工具版本和 SWIG library | 下载页面可访问不代表归档已校验 |
| SWIG 生成 | 退出码、诊断、类型拥有者、目标方法声明 | 生成 .cs 数量不代表 API 可用 |
| native 编译 | 架构、CRT、链接、所有导出和动态依赖 | 只有 OCCT 自身编译不能证明 bridge 成功 |
| managed 编译 | net10.0、跨程序集访问、无重复类型 | 编译成功不能证明 DLL 能加载 |
| 运行与内存 | 正确结果、异常、释放后调用、循环 | 工作集单个数值不证明无泄漏 |
| NuGet | 包实际内容、精确版本、RID、唯一文件归属 | 项目间引用成功不能证明包可消费 |
| 干净消费者 | 本轮包、独立目录、环境说明、实际加载路径 | 开发机 PATH 可运行不等于干净机器通过 |
| 发布与平台 | 各 publish 模式、CI、各 RID、人工 UI | Windows 本地运行不能替代其他状态 |

## P0 和 P1 的最小检查集合

| 检查 ID | 阶段 | 通过条件 |
|---|---|---|
| ENV-01 | P0 | 工具检测结果有真实路径、版本或明确缺失原因 |
| INPUT-01 | P0 | 来源冻结，源码/归档校验成功，锁文件无猜测版本 |
| BUILD-01 | P0 | 编排入口对子命令失败返回非零并停止下游 |
| NATIVE-01 | P0 | 最小 OCCT install 与依赖扫描成功 |
| LOAD-01 | P0 | net10.0 实际调用自建 bridge 并用到固定 OCCT |
| SWIG-01 | P1 | 精选 gp 接口由固定 SWIG 真实生成 |
| COMPILE-01 | P1 | 本轮生成的 native 与 managed 均实际编译 |
| GP-01 | P1 | 点 (1,2,3) 坐标和选定运算结果正确 |
| LIFE-01 | P1 | 重复 Dispose、释放后调用和参数传入正确失败 |
| LIFE-02 | P1 | 至少 10,000 次创建释放与 GC 循环完成并记录观测范围 |
| EXC-01 | P1 | 可控 native 异常转译，之后正常调用未被污染 |
| MODULE-01 | P1 | 两个实际程序集互传唯一 Foundation 类型并正确释放 |
| PACK-01 | P1 | 包资产、闭包、精确依赖和唯一归属实际核验 |
| CONSUME-01 | P1 | 独立 nupkg 消费者通过，不引用源码工程 |
| CONSUME-02 | P1 | 无 OCCT SDK/PATH 的实际干净环境验证通过 |
| REGEN-01 | P1 | 第二干净目录生成比较通过并记录差异策略 |

这些检查是最低集合，不能缩减规格和任务中的适用条件。P1 的释放测试只证明当前公开 gp 接口，不关闭 P2 Handle/Shape Gate；P1 消费者不关闭 P4 完整 publish Gate。

## 命令入口使用规则

`build.ps1`、Solution、CMake、托管项目和测试现已实现。测试为控制台行为检查，通过真实返回值和进程退出码判定；不要把未实际发现和运行用例的 dotnet test 输出算作通过。每轮使用新 RunId 保存证据，脚本拒绝覆盖已有 run。

历史 Bootstrap 验证命令如下；不必重复输入未变的历史验证：

```powershell
./build.ps1 -Profile Bootstrap -Configuration Release -Rid win-x64 -Modules Foundation
```

它编排冻结输入、生成、构建、适用测试、本地打包和消费验证。默认成功只证明本地步骤通过，run.json 单列严格阶段 Gate；使用 -RequireAllGates 可在必需外部 Gate 缺失时失败。按失败层诊断，不盲目重复整个 OCCT 编译。

## 干净消费者要求

生产入口已经分离，见 [交付入口](delivery.md)。Production 的 Generate/Build/Pack 不自动执行运行时验收；工具锁/索引/生成/两侧编译/静态依赖/包内容各自留记录。每个 RID 和候选只引用其自己的证据。现有 Windows 矩阵源码新增实际加载模块路径/哈希以及独立错架构 DLL 输入；缺少后者时状态为 incomplete_wrong_architecture_not_run，不能关闭该 Gate。

消费者通过 PackageReference 恢复本轮本地 feed 的精确版本，隔离测试缓存或记录缓存策略；检查实际 resolved assets 和文件哈希，不把旧包命中当作新包通过。第二模块探针可使用测试包，但不得作为公开产品发布。

生产矩阵已接入 consumer_assets.py 的来源检查源码：逐一对应成功 Pack 的原始 feed、复制 feed、project.assets.json、packages.lock.json、缓存 nupkg/解包资产、publish/deps。检查在运行消费者前执行，结果写入每种模式的 asset-provenance.json；ProjectReference、其他缓存、混合版本/RID、未知 OCCT 文件或哈希变化会失败。该入口已在 p14 的本机 FDD/SCD 消费者通过；CONSUME-02 真实干净系统 Gate 仍延期。详细命令见 delivery.md 和 development-deliverables.md。

Unix 的显式消费入口与 OS 模块采集源码也已补入：命令、退出码、超时和失败均保存，来源报告与业务结果/加载模块快照分别记录。Python 的 host RID 判断不能作为没有模拟层的证据，运行结果另外记录进程和 OS 架构。独立 collector fixture 通过也只能证明 OS 采集器，不证明 OCCT 包；Windows CoreCLR collector fixture 已通过；Unix OCCT 包验证未运行；win-x64 完整 p14 的 FDD/SCD、加载路径/哈希及 7 个部署负例已通过，具体证据见 progress。

生产包保留在独立工作副本的 artifacts/production/<rid>/<run-id>/feed；历史 Bootstrap 的 artifacts/packages/<run-id>/feed 与 artifacts/feed 已按清理记录完整归档，不能作为当前生产证据。restore、build、publish 均固定同一包目录与配置，并禁用 fallback package folder；publish 的隐式恢复也必须遵循隔离配置。核验 project.assets.json 无源码项目、只使用指定缓存，缓存中的 nupkg 与本轮 feed 哈希一致，FDD/SCD 输出及实际加载的全部声明原生文件与包内内容一致。run 内保存解析资产和清单快照。

记录环境中是否安装 OCCT、是否设置有关 PATH/环境变量、.NET runtime 来源、CRT 前置条件、工作目录及 publish 模式。缺少真实干净环境时可以完成本机隔离测试，必须留下 CONSUME-02 未通过，不能自动延期后算 P1 通过。

用户已允许本机验证，实际干净系统验收继续延期。目前记录 CONSUME-02 为 not_run、disposition 为 deferred_by_user；允许继续 P2 以后的源码开发，不执行外部环境验收。历史 [离线验收包](acceptance-kit.md)只属于 Bootstrap 候选；prepared 和 executed 分开记录，准备 ZIP 不能关闭 Gate。

## 生成安全回归

生成时先验证模块名、依赖顺序和输出范围，在独立暂存目录生成全部模块，成功后替换整个输出树；失败保存暂存与诊断，保持原输出。替换前核实绝对路径位于工作区且不跨 reparse point，旧树保存在 artifacts/generation。

GEN-SAFETY-01 在专用 fixture 目录验证旧文件清除、后续模块生成失败保留原输出、错误依赖顺序/输出路径拒绝以及 SWIG_LIB 恢复。缺少 include 的 SWIG 错误是受控负例，必须保留对应非零日志，不当作本轮产品失败。

## 覆盖与 Gate

候选、排除、已生成、native 已编译、managed 已编译、运行已测试分别计数，类与方法分别统计，百分比附分母和定义。未知计数为 null，状态为 not_measured；不得初始化成 0 后解释为全量已测。

阶段只有在所有必需任务和检查通过时 passed。失败、blocked、deferred、not_run 必须显式保留；减少承诺范围不能悄悄更改已约定 Gate。后续输入版本升级、所有权变化、加载或打包变化时，重跑受影响检查，并撤回失效的通过状态。
