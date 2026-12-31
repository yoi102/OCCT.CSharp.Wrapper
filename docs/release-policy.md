# 许可、版本和发布状态

当前最新 MIT 候选是 **8.0.1-preview.28**（2026-12-30–31，D197，双基线 **`net6.0;netstandard2.0`** + 统一 **`occt/native/`** 原生子目录部署，消费端 exe 根目录零原生库泄漏，三平台严格对齐同一 934 份冻结源码）：`win-x64` 桌面 **`p113`**（9 包 116.08 MiB，`feeds\8.0.1-preview.28-p113`，原生/`net6.0`/`netstandard2.0` 三侧各 179,602 成员，ABI `E40526D5…`）完成全量消费扫描 `cp113-01`（177,015/179,602）、严格 `REGEN-01`（`p113` vs `r112` 15,579/15,579 零差异）、全框架矩阵 `mtfm113-01`（`.NET 6.0–11.0` + 6× `Viewer.Wpf` + `netstandard2.0` 双宿主 + `.NET Framework 4.6.2–4.8.1`）、示例 `s113-01`（5/5）与亮屏自动 UI `ui113-03`（9/9；保留熄屏失败 `ui113-01`/`ui113-02`）；`win-x64` GLES **`g87`**（9 包 117.96 MiB，179,194 成员三侧归因，ABI `AA6B0626…`）完成全量消费扫描 `c87-02`（176,644/179,194；保留 `c87-01` 失败记录）与 `c87-netfx-01`；`linux-x64` **`lp43`**（9 包 276.38 MiB，179,451 成员三侧归因，ABI `031CD975…`）与跨 RID 契约比对 `p113` vs `lp43` 已完成，`lc43-01`（WSLg `:0`）通过 `collecting` 165/165 及 164 项功能与 `occt/native/` 校验并在 12h 超时线处完成约 89% 扫描，完整重跑 `lc43-02`（`--timeout-seconds 86400`）安排为后续项；证据归档 `reports/preview28-20261230/`，发布暂存于 `G:\proCache\OCCT.CSharp.Wrapper\release-staging-8.0.1-preview.28\`；2026-12-31 经所有者明确授权已推送 `main`（`56176c2`）并将 `win-x64` 桌面版 9 个未签名 MIT 包按依赖顺序提交至 NuGet.org（账号 `yoiri`，0 告警，待验证索引；GLES 与 Linux 不推送至同一 NuGet.org 命名空间）。先前候选 **8.0.1-preview.27**（D196，`p111` 桌面多框架验证）、**8.0.1-preview.26**（`p107`/`g86`/`lp41`，`win-x64` 桌面 9 包已提交至 NuGet.org）与 **8.0.1-preview.25**（D194，已发布 NuGet.org 与 GitHub Prerelease `v8.0.1-preview.25`）保留不变。上一套三平台候选是 **8.0.1-preview.24**（D193，FULL-05）：p105/cp105-02（win-x64，含示例 s105-01 与自动 UI ui105-01 9/9）、g84/c84-01（GLES）、lp39/lc39-07（linux-x64，WSLg `:0`），三平台不可变候选均已整理。上一套三平台候选是 **8.0.1-preview.23**（D190–D192）：p104/cp104-01（win-x64）、g83/c83-02（GLES）、lp38/lc38-02（linux-x64）。再上一套是 **8.0.1-preview.22**（D189）：p103/cp103-01（win-x64）、g81/c81-01（GLES）、lp37/lc37-01（linux-x64）。上一套三平台候选是 **8.0.1-preview.21**（D187）：p102/cp102-03、g80/c80-03、lp36/lc36-02。**8.0.1-preview.20** 的本机验证候选是 p100/cp100-01（win-x64）、g78/c78-01（GLES）与 lp34/lc34-02（linux-x64），三者源码相同，含 D182–D186。**8.0.1-preview.19** 只有桌面包 p99，消费矩阵 cp99-01 失败，不作候选（D186）。**8.0.1-preview.18** 的本机验证候选是 p97/cp97-01（win-x64）、g76/c76-01（GLES）与 lp32/lc32-01（linux-x64），三者源码相同，`NCollection_Handle<T>(T *)` 改为接管参数的独立副本（D181），并含 D180 的代理析构顺序。**8.0.1-preview.17** 只打了桌面包 p96（cp96-01、cp96-09），含 D180。再上一版本 **8.0.1-preview.16** 的本机验证候选是 p95/cp95-01（win-x64）、g75/c75-01（GLES）与 lp31/lc31-02（linux-x64），三者源码相同，删除 `Standard_ErrorHandler` 的构造（作用域绑定类型），扫描增加带合成参数的方法调用一步（Linux 的 lc31-01 因未复查的 `ViewerTest_CmdParser.GetOptionNameByKey` 越界读取失败，复查并改为单独运行后 lc31-02 通过）。再上一版本 **8.0.1-preview.15** 的本机验证候选是 p94/cp94-02（win-x64）、g74/c74-02（GLES）与 lp30/lc30-02（linux-x64），三者源码相同，删除 32 个析构别名 `Destroy()`，扫描增加无参方法一步；lc30-01 曾因一个未复查的扫描故障失败（矩阵驱动当时只看退出码，见 D179 第十一批）。再上一版本 **8.0.1-preview.14** 的本机验证候选是 p93/cp93-01（win-x64）、g73/c73-01（GLES）与 lp29/lc29-01（linux-x64），三者源码相同，含 FULL-04 的扫描、策略用例与工作流。**8.0.1-preview.13** 已打包，但桌面与 GLES 的矩阵未通过（扫描发现 `XBRepMesh_Factory` 的 `Create()` 仍然生成），不是候选。上一版本 **8.0.1-preview.12** 的本机验证候选是 p91/cp91-01（win-x64）、g71/c71-01（GLES）与 lp27/lc27-01（linux-x64），三者源码相同；`Draw_Interpretor` 代理从此不再结束进程（preview.11 及更早的包中释放它会结束进程）。再上一版本 **8.0.1-preview.11** 的本机验证候选是 p90/cp90-02（win-x64）、g70/c70-02（GLES）与 lp26/lc26-01（linux-x64）；Linux 的生成源码多一处只影响 libstdc++ 拼写的修正（桌面输出经 dg89i 比较不变）。再上一版本 **8.0.1-preview.10** 的本机验证候选是 p88/cp88-01（win-x64）、g69/c69-01（GLES）与 lp23/lc23-01（linux-x64），三者源码相同。上一版本 **8.0.1-preview.9** 的本机验证候选是 p87/cp87-01（win-x64）与 g68/c68-01（GLES）；Linux lp22 原生编译失败，不产出 preview.9 的 Linux 包。上一版本 **8.0.1-preview.8** 的本机验证候选是 p86/cp86-01（win-x64）与 g67/c67-01（GLES）；Linux lp21 原生编译失败，不产出 preview.8 的 Linux 包。上一版本 **8.0.1-preview.7** 的本机验证候选是 p84/cp84-01（win-x64）；GLES 为 g66/c66-01；Linux lp20 生成失败，不产出 preview.7 的 Linux 包。上一版本 **8.0.1-preview.6** 的本机验证候选是 p79/cp79-01（win-x64）、g65/c65-01（GLES）、lp19/lc19-01（linux-x64），每个 RID 各一个 ABI 指纹；p78 同版本号但 ABI 不同、未经消费验证，是内部中间产物，不得分发。上一版本 **8.0.1-preview.5** 的本机验证候选是 p75/cp75-01（win-x64）、g64/c64-01（GLES）、lp18/lc18-01（linux-x64），每个 RID 各一个 ABI 指纹。上一版本 **8.0.1-preview.4** 的本机验证候选是 p70（cp70-01）；p73 同版本号但 ABI 不同，是内部中间产物，不得分发。上一版本 **8.0.1-preview.3** 的本机验证候选是 p68（cp68-01）；p69 同版本号但 ABI 不同，是违反下述规则的内部中间产物，其包不得分发（D179）。上一版本 **8.0.1-preview.2**（p63 与 p67 两批本机包，ABI 指纹不同）保留为不可变本机记录，不再产出新包。上一有限范围 **8.0.1-preview.1 / p14** 已通过其适用本机检查，保留为不可变 local development candidate，不能作为当前全量通过证据。干净系统、CI、其他 RID 和人工验收仍独立；当前没有签名、公共推送或发布授权。

## 版本组

同一候选的全部模块使用同一 Wrapper 版本，NuGet 依赖使用 `[完整版本]`；OCCT commit、SWIG、实际工具链、RID、ABI 选项和源码指纹形成可追溯身份。不要只替换某一个 Toolkit、bridge 或 managed DLL 来修复版本冲突。

版本格式固定为 `OCCT主版本.次版本.补丁版本-preview.预览编号`。当前 OCCT 为 8.0.1，当前最新 MIT 候选为 **`8.0.1-preview.28`**（D197，2026-12-30–31，双基线 `net6.0;netstandard2.0` + 统一 `occt/native/` 子目录部署，桌面 `p113` / GLES `g87` / Linux `lp43`，后续若修改 ABI/包内容须按 D178 递增至 `8.0.1-preview.29`）；先前候选 **`8.0.1-preview.27`**（D196）、**`8.0.1-preview.26`**（`win-x64` 桌面 9 包已提交至 NuGet.org）、**`8.0.1-preview.25`**（D194，已上线 NuGet.org 与 GitHub Prerelease `v8.0.1-preview.25`）及旧候选 `8.0.1-preview.1` 至 `8.0.1-preview.24` 均保持不可改写。预览编号从 1 递增。同一版本号只能对应一个 ABI 指纹：已产出本机包后 ABI 指纹发生变化，必须先递增预览编号再打包，避免 NuGet 全局缓存按“包 ID + 版本”复用旧二进制（D178）。操作上，候选一旦通过消费矩阵，立即在作者目录递增预览编号，后续任何打包都用新编号；p69、p73 因未及时递增而与已验证候选同号不同 ABI，只作内部中间产物（D179）。升级到新的 OCCT 正式版时，前三段同步修改，例如 `8.1.0-preview.1`。不得通过独立提升 Wrapper 的前三段来脱离所封装的 OCCT 版本。

当前版本维护在 generator/config/production.json、Directory.Build.props 的生产默认值、managed/Module.props 和消费者/示例的精确 PackageReference。生产 driver 显式传 WrapperVersion；生成和打包入口检查版本是否匹配冻结源码锁中的 OCCT 版本及 preview 编号格式。调整产品版本时同步全部生产消费者、矩阵默认值与迁移记录。只有显式 Bootstrap profile 保留 0.1.0-preview.1；历史报告、工具锁和旧包不改写。

预览阶段允许调整 API，但须记录删除/重命名、所有权变化、重载选择、参数宽度和异常行为，并递增 preview 编号。相同 OCCT 版本不代表 Wrapper 的托管 API 或行为没有变化；兼容性以对应预览版本的 API/ABI/行为比较为依据。正式版及正式版之后的 Wrapper 修订编号另行决定，当前不自动去掉 preview 或发布稳定包。

2026-10-23 按用户要求将尚未构建或发布的生产版本从 0.2.0-preview.1 改为 8.0.1-preview.1；此调整不代表已生成新候选或已有兼容性验证。

## 许可和对应源码

- **Wrapper 自身许可证（2026-12-25 所有者决定，D194）**：项目所有者已明确决定 `OCCT.CSharp.Wrapper` 采用 **MIT License**。根目录 [LICENSE](../LICENSE) 与随包 [packages/licenses/LICENSE_MIT.txt](../packages/licenses/LICENSE_MIT.txt) 逐字节一致，每个生产 NuGet 包的 `.nuspec` 声明 `<license type="file">licenses/LICENSE_MIT.txt</license>` 并由 `delivery.inspect_feed` 强制校验。MIT 许可仅覆盖本包装项目自身的生成器、接口规则、托管/原生桥接胶水与构建脚本，不取代或改变随包分发的 OCCT 或第三方原生库许可。
- **OCCT 许可与源码覆盖披露**：OCCT 8.0.1（commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`，归档 SHA-256 `DBA62B81…`）采用 **GNU LGPL 2.1 加 OCCT exception**。每个模块包随附 `licenses/LICENSE_LGPL_21.txt`、`licenses/OCCT_LGPL_EXCEPTION.txt` 和 `licenses/THIRD-PARTY-NOTICES.md`。生产构建不直接修改上游压缩包，但会在构建期应用一处显式源码覆盖（`native/occt-patches/interface-paramset.json` 覆盖 `Interface_ParamSet.cxx`，保留原 OCCT LGPL 2.1 + exception 文件头，详见 [occt-source-overrides.md](occt-source-overrides.md)）。
- **LGPL 2.1 对应源码交付方案**：完整对应源码（Complete Corresponding Source）由三部分组成——① 上游冻结 OCCT 8.0.1 源码归档（URL 与 SHA-256 见 `versions/toolchain.lock.json` 与 `THIRD-PARTY-NOTICES.md`）；② 本仓库完整源码快照（含 `native/occt-patches/`、`CMakeLists.txt`、`generator/`、`tools/`、`versions/production/*.lock.json`，每份不可变候选的 `source/` 目录已自动保存）；③ 动态库链接与重建说明（OCCT 以共享库随包内 `native/<rid>/` 交付并部署至消费端 `occt/native/`，接收方可按锁定配置重编替换）。公开发布二进制包时须同步发布对应源码归档（见 [release-checklist.md](release-checklist.md)）。
- **第三方原生库**：FreeType 2.13.3、Tcl/Tk 8.6.16、VTK 9.3.0-paraview-5.12.0、RapidJSON 1.1.0、zlib 1.3.1 与（GLES 专用）ANGLE chromium_7258 的精确提交、归档 SHA-256 与许可路径全部登记于 [THIRD-PARTY-NOTICES.md](../packages/licenses/THIRD-PARTY-NOTICES.md)，包准备阶段自动随拥有包携带 `licenses/<dep>/` 并拒绝未知原生导入。
- **构建工具与运行时前置条件**：SWIG 4.5.1 仅用于构建期代码生成，不随 `.nupkg` 发送；VC++ x64 Runtime（Windows）与 glibc 2.39 / libstdc++（Ubuntu 24.04 Linux）是独立目标系统前置条件，自包含 `.NET` 发布不包含它们。

## 多 RID 分发策略

2026-12-24 至 2026-12-30 的多轮跨 RID 契约比对（`p105` vs `lp39`、`p106` vs `lp40`、`p107` vs `lp41` 与 `preview.28` `p113` vs `lp43` `contract-compare-p113-lp43`）均已确认 `win-x64`（桌面）、`win-x64`（GLES）与 `linux-x64` 存在真实的托管程序集契约差异（Windows 专属 `D3DHost`、`WNT_*`/`Xw_*`、平台导出及 MSVC/Clang 无作用域枚举底层宽度差异），**不进行跨 RID 合包**。对外分发保持各 RID/配置独立 feed，绝不在同一包源中互相覆盖同 ID/同版本包；公开发布实操清单见 [release-checklist.md](release-checklist.md)。

## 候选到发布

| 状态 | 能证明什么 | 必需依据 |
|---|---|---|
| source_authored | 开发文件存在 | source-changes、源码 diff |
| generated / built / packed | 对应构建步骤退出成功 | 同一 run 的命令、日志和哈希 |
| package_contents_checked | 实际 nupkg 布局、版本和资产一致 | 包检查报告 |
| runtime / consumers passed | 已运行的具体场景通过 | 场景报告及真实加载来源 |
| clean_system passed | 对应干净系统已验收 | 机器说明和运行证据 |
| release_candidate | 适用 Gate 与许可/版本条件已闭合 | 完整候选及独立报告 |
| signed / published | 签名或实际公共发布完成 | 证书/签名结果、目标 URL 和发布结果 |

development candidate 可以保留缺失 Gate，但不能自动晋升为 release candidate。CI artifact 上传也不等于公共 NuGet/GitHub release。发布须基于用户明确授权的目标执行，并分别报告签名、上传、平台状态；当前脚本没有公共上传命令。

若未来发现坏包，冻结其候选证据，发布新版本修复；不要覆盖同一个 id/version 包，也不要删除失败日志来改变历史状态。
