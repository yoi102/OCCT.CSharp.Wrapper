# 手动删除目录清单

**2026-11-19 核对：** `G:\proCache\OCCT.CSharp.Wrapper` 下当前只有 `MANUAL-CLEANUP.md`（目录修改时间 2026-11-18 19:57）。下文列为“可删除”和“必须保留”的目录、归档都已不在记录路径下，因此以下清单只是历史台账，当前没有待删除项。AI 没有执行删除或移动；原因未核实。以后新建工作副本时从这里继续登记。

## 2026-11-19 本机验证工作副本（D166–D173）

结构化台账：[reports/cleanup-20261119-manual.json](../reports/cleanup-20261119-manual.json)。2026-11-20 按用户明确要求删除了下表 22 个目录（先保留报告和日志）；其余目录未改动。下表大小由 du/find 于 2026-11-19 测得（逻辑大小 MiB）。

### 2026-11-20 已删除（用户在对话中明确要求）

用户 2026-11-20 要求“清理删除没用的”，并在确认对话中选择“留报告再删”，同时选择一并删除 w60 和 g61。删除前核对：没有进程引用这些目录；当前 p63（w63）和 g62 的输入不引用它们。共删除 22 个目录、1370085 个文件、约 338350 MiB（约 330.4 GiB）。

删除前，每个目录的顶层文件（如 `*.console.log`、`workspace.json`、源输入清单）、`workspace\reports` 全部内容和 `workspace\artifacts` 下的 `*.log`/`*.binlog` 已复制到 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261120\<目录名>`，逐文件比对 SHA-256 一致后才删除，共 39051 个文件、约 23873 MiB。每个目录的 `manifest.json` 列出逐文件哈希；总表为 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261120\summary.json`，过程日志为 `purge.log`。OCCT 编译中间产物、生成源码和 nupkg 没有保留，需要时可由锁定输入重建。w60 的 p60 feed 也已删除，Cadoryx 需要改用 p63 feed。

| 已删除目录 | 删除前文件数 | 删除前 MiB | 保留证据文件数 | 保留证据 MiB |
|---|---:|---:|---:|---:|
| `G:\proCache\OCCT.CSharp.Wrapper\targeting-pack-20261119-01` | 361 | 48 | 3 | 0 |
| `G:\proCache\OCCT.CSharp.Wrapper\prod-20261119-01` | 44625 | 969 | 14 | 150 |
| `G:\proCache\OCCT.CSharp.Wrapper\prod-20261119-02` | 36172 | 611 | 5 | 6 |
| `G:\proCache\OCCT.CSharp.Wrapper\gles-20261119-01` | 45101 | 1088 | 14 | 150 |
| `G:\proCache\OCCT.CSharp.Wrapper\w51` | 62773 | 17919 | 1164 | 201 |
| `G:\proCache\OCCT.CSharp.Wrapper\w53` | 43777 | 786 | 12 | 149 |
| `G:\proCache\OCCT.CSharp.Wrapper\w55` | 59301 | 18693 | 1913 | 199 |
| `G:\proCache\OCCT.CSharp.Wrapper\w57` | 59174 | 17902 | 1911 | 199 |
| `G:\proCache\OCCT.CSharp.Wrapper\w58` | 88359 | 25494 | 1952 | 768 |
| `G:\proCache\OCCT.CSharp.Wrapper\w59` | 52959 | 7924 | 233 | 198 |
| `G:\proCache\OCCT.CSharp.Wrapper\w61` | 59281 | 18094 | 1911 | 200 |
| `G:\proCache\OCCT.CSharp.Wrapper\w62` | 88314 | 23051 | 1952 | 769 |
| `G:\proCache\OCCT.CSharp.Wrapper\g51` | 60520 | 16786 | 470 | 201 |
| `G:\proCache\OCCT.CSharp.Wrapper\g52` | 64206 | 18085 | 1570 | 202 |
| `G:\proCache\OCCT.CSharp.Wrapper\g53` | 43757 | 788 | 12 | 149 |
| `G:\proCache\OCCT.CSharp.Wrapper\g55` | 64752 | 17752 | 1573 | 199 |
| `G:\proCache\OCCT.CSharp.Wrapper\g56` | 71705 | 18306 | 1588 | 199 |
| `G:\proCache\OCCT.CSharp.Wrapper\g57` | 87232 | 25221 | 1611 | 819 |
| `G:\proCache\OCCT.CSharp.Wrapper\g58` | 52927 | 7864 | 233 | 199 |
| `G:\proCache\OCCT.CSharp.Wrapper\g59` | 89298 | 28158 | 2773 | 2519 |
| `G:\proCache\OCCT.CSharp.Wrapper\g61` | 94851 | 33362 | 7418 | 6491 |
| `G:\proCache\OCCT.CSharp.Wrapper\w60` | 100640 | 39449 | 10719 | 9906 |

**第二批（同日，用户选择“留报告再删这 6 个”）。** 这 6 个目录只剩证据用途，代码和当前锁都不读取。处理方式同上；另外把 w52 中被 `generator/config/semantic-diagnostics.json` 的 observed_in 引用的审核来源目录（ast.jsons、command.json、diagnostics.log）完整复制到 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261120\w52-audit-source\workspace\artifacts\production\win-x64\p52\bindings\literal-cstrings\RWGltf_GltfJsonParser`，哈希见同级 `SHA256SUMS`。共删除 178107 个文件、约 38632 MiB，保留证据 6236 个文件、约 830 MiB。

| 已删除目录 | 删除前文件数 | 删除前 MiB | 保留证据文件数 | 保留证据 MiB |
|---|---:|---:|---:|---:|
| `G:\proCache\OCCT.CSharp.Wrapper\w52` | 64763 | 18588 | 1727 | 202 |
| `G:\proCache\OCCT.CSharp.Wrapper\g54` | 64206 | 18086 | 1570 | 203 |
| `G:\proCache\OCCT.CSharp.Wrapper\deps-20261119-01` | 47610 | 1453 | 2888 | 401 |
| `G:\proCache\OCCT.CSharp.Wrapper\targeting-pack-20261119-02` | 645 | 114 | 5 | 0 |
| `G:\proCache\OCCT.CSharp.Wrapper\dotnet-repair-20261119-01` | 31 | 231 | 29 | 24 |
| `G:\proCache\OCCT.CSharp.Wrapper\targeting-pack-probe-20261119-01` | 852 | 160 | 17 | 0 |

**更正（2026-11-21）。** 上面说这 6 个目录“代码和当前锁都不读取”是错的：当前 win-x64 工具锁的 `native_input_migrations` 指向 `versions/production/migrations/20261119-dotnet-sdk-repair.json`，它要求 `dotnet-repair-20261119-01` 中的资格证明、31 个日志、官方安装包，以及 `targeting-pack-probe-20261119-01` 的探针日志都在原路径且哈希不变。复用 w54 的 OCCT、旧锁下的第三方依赖或 AST 时都会做这项校验。删除后 Windows 回归 p64、p65 因此失败。已从 `evidence-archive-20261120` 把两目录的归档文件逐一复制回原路径（48 个文件，哈希核对一致，清单见 `dotnet-repair-20261119-01\restored-20261121.json`），并经用户同意从微软官方地址重新下载 `dotnet-sdk-10.0.402-win-x64.exe`，SHA-512 与记录一致（未运行）。两个目录现在必须保留。

### 必须保留

- `G:\proCache\OCCT.CSharp.Wrapper\w54`：当前（p69/p70）复用的 OCCT 安装来源（occt-reuse source_run）。
- ~~`G:\proCache\OCCT.CSharp.Wrapper\w56`~~：2026-11-22 归档后已删除。
- ~~`G:\proCache\OCCT.CSharp.Wrapper\w63`~~：2026-11-22 归档后已删除，p63 feed 保留在归档中。
- `G:\proCache\OCCT.CSharp.Wrapper\w66`：当前版本 8.0.1-preview.3 的桌面 p68 与消费矩阵 cp68-01（D178）。
- ~~`G:\proCache\OCCT.CSharp.Wrapper\w65`~~：2026-11-22 归档后已删除。
- ~~`G:\proCache\OCCT.CSharp.Wrapper\w64`~~：2026-11-22 归档报告后已删除（见“2026-11-22 删除结果与复用链计划”）。
- `G:\proCache\OCCT.CSharp.Wrapper\g63`：当前 8.0.1-preview.3 的 GLES g63 与消费矩阵 c63-01（D178）。
- `G:\proCache\OCCT.CSharp.Wrapper\g62`：preview.2 的 GLES g62 与消费矩阵 c62-01（D174）；g63 的 AST 重放来源。
- `G:\proCache\OCCT.CSharp.Wrapper\g60`：g61 复用的 OCCT 安装与 AST 重放来源；D173 首次失败证据；GLES 审核行 observed_in。
- `G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04`：D176 linux-x64 构建用 WSL 发行版的磁盘映像（工具、sysroot、依赖和 Linux 工作副本都在其中的 /opt/occtwrap）。不要直接删文件，Linux 工作归档后用 wsl --unregister 移除。
- `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261120`：2026-11-20 删除的 22 个目录的报告、日志与逐文件哈希清单。
- `G:\proCache\OCCT.CSharp.Wrapper\deps-20261119-02`：当前第三方依赖安装。
- `G:\proCache\OCCT.CSharp.Wrapper\dotnet-repair-20261119-01`、`targeting-pack-probe-20261119-01`：2026-11-21 恢复。当前 win-x64 工具锁的 dotnet SDK 修复迁移凭据要求的资格证明、日志与官方安装包；缺了就不能复用 w54 的 OCCT、旧锁下的依赖和 AST。
- `G:\proCache\OCCT.CSharp.Wrapper\cap-20261119-03`：当前 win-x64.lock.json 的工具采集证据。
- `G:\proCache\OCCT.CSharp.Wrapper\third-party`：第三方下载。
- `G:\proCache\OCCT.CSharp.Wrapper\tools`：工具。
- `G:\proCache\OCCT.CSharp.Wrapper\wrong-arch-probe-20261119-01`：消费矩阵错误架构负例输入。

### 其他

- `C:\Program Files\dotnet\sdk\10.0.403` 是 D170 修复后留下的空目录，属于系统目录，AI 未改动。
- 残留的 `workspace\artifacts\production-write.lock` 位于 g51、g55、g56、g58、prod-20261119-02、w54、w58、w59，没有对应的活动进程，删除目录时一并删除即可；w54 需要保留，其锁文件不影响复用。g61 成功结束后已自行释放锁。

更新：2026-11-12。按用户最新要求，AI 只整理清单和归档，由用户手动删除。本轮没有执行删除或移动目录。清单只针对本项目已核实的废弃目录，未列为可删的目录继续保留。

## 2026-11-22 删除结果与复用链计划

用户说“没用的要删除掉”，在确认对话中选择“留报告再删”和“全量解析后再删”。

**已删除（2026-11-22）：**

| 目录 | 删除前 | 归档 | 说明 |
|---|---|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\w64` | 56612 个文件，17009 MiB | 1172 个文件，488 MiB，`evidence-archive-20261122\w64`（manifest.json 含逐文件 SHA-256） | D177 失败记录 p64–p66；不在任何复用链上 |
| `w66\workspace\artifacts\production\win-x64\d01-baseline`…`d04-mathvec` | 共 52 个文件，约 1477 MiB | 不归档（诊断副本） | 生成计划诊断目录；先用 rmdir 单独拆掉指向 p68 的目录联接，删后核对 p68 的 occt-install（7478 个头）与 translation-units（466 个）不变 |
| `/opt/occtwrap/work/lc16-03`（WSL） | 6682 个文件，10707 MiB | 5881 个文件，10266 MiB，`evidence-archive-20261122-linux\lc16-03`（SHA256SUMS） | preview.2 的 Linux 消费矩阵，已被 lc17-01 取代 |

删除前核对：p68/cp68-01、g63/c63-01、lp17/lc17-01 的报告与 AST 重放输入不引用 w64、d01–d04、lc16-03；没有进程引用这些目录。

**注意：** lc16-03 的 `workspace/reports` 里含消费矩阵的包缓存与发布产物，归档时整体复制，所以归档几乎和原目录一样大（10266 MiB）。这些 nupkg 和发布产物可由仍保留的 lp16 feed 重新生成；是否从归档里删去由用户决定。WSL 映像在压缩前不会缩小。

**复用链（暂不能删）：** p68 的 AST 重放回溯 w65 → w63 → w56，g63 回溯 g62 → g60，lp17 回溯 lp16 → lp15。用户选择下一轮全量解析：p69（w67，2026-11-22 启动）不复用旧 AST。新一轮桌面、GLES、Linux 都通过后，旧链目录（w56、w63、w65、w66、g62、lp15、lp16、lc17-01 等）归档报告后可删；OCCT 安装来源 w54、g60、lp03 继续保留。w63 的 p63 feed 是 Cadoryx 当前使用的包，删 w63 前单独保留该 feed。

### 2026-11-22 第二轮：p68 之前的桌面目录

用户问“p68 之前的没用的吧？要删除掉吧”，在确认对话中选择“留报告再删”。删除前核对：当前构建链是 p70 → p69（全量解析，不复用 AST），OCCT 复用 w54；p70 的配置与报告不引用 w56、w63、w65；没有进程引用这些目录。

| 目录 | 删除前 | 归档（`evidence-archive-20261122\<目录>`，manifest.json 含逐文件 SHA-256） |
|---|---|---|
| `w56`（p56，旧 AST 复用源头） | 88288 个文件，22221 MiB | 1952 个文件，768 MiB |
| `w63`（p63/cp63-01） | 95060 个文件，33509 MiB | 5248 个文件，4681 MiB；含 p63 feed 的 9 个 nupkg（Cadoryx 可能仍在用） |
| `w65`（p67/cp67-01） | 95088 个文件，33530 MiB | 5248 个文件，4681 MiB |
| `w66\...\d05-author-base`…`d22-pinned`（诊断） | 720 个文件，12687 MiB | 不归档；先用 rmdir 拆掉指向 p68 的目录联接，删后核对 p68 的头文件 7478、编译单元 466、occt-build 22 项不变 |

这次归档不复制消费矩阵的包缓存、发布产物、bin/obj（都可重新生成），只保留报告、日志与 feed 中的 nupkg。脚本：`reports/linux-x64-20261120/scripts/purge_windows_desktop_20261122.py`。

**仍保留：** w54（当前 OCCT 来源）、w66（p68，当前可用的本机验证版本）、w67（p69，p70 的 AST 复用源）、w68（p70）、g60/g62/g63、WSL 中的 lp03/lp15/lp16/lp17/lc17-01。g62、lp15、lp16 在 p71 之后 GLES 与 Linux 全量解析通过后再归档删除（用户选择“p71 后一起跑”）。

### 2026-11-22 第三轮：保留项复核

用户问“保留的那些还有必要的吗？没必要的就删除了”，确认对话中选择“连 w66 也删”。逐项复核后，保留的目录都仍在使用（w54、w66、w67、w68、g60/g62/g63、WSL 发行版、dotnet-repair/targeting-pack-probe/cap-20261119-03、deps-20261119-02、third-party、tools、wrong-arch-probe、各 evidence-archive）。本轮删除：

| 对象 | 处理 |
|---|---|
| `evidence-archive-20261122-linux\lc16-03` 内可重新生成的部分 | 5881 个文件中删除 5313 个：7 个负面测试的部署副本、发布目录、包缓存、source/bin、source/obj、NuGet http-cache；删前逐个核对原 SHA-256。保留 568 个报告、日志、源码与 feed，SHA256SUMS 已重写，删除清单（含原哈希）在 `trimmed-20261122.json`。10280 MiB → 506 MiB |
| `G:\proCache\OCCT.CSharp.Wrapper\w65.prepare.log` | 已删（47 字节，SHA-256 23A1FF66…，w65 已删除） |
| `G:\proCache\OCCT.CSharp.Wrapper\MANUAL-CLEANUP.md` | 已删（40318 字节，SHA-256 B8942CE3…，2026-11-12 的旧清单，已由本文件取代） |

注意：WSL 写到 NTFS 的文件名中的冒号保存为 U+F03A，路径长度可超过 260 字符，处理归档时需用 `\\?\` 长路径。

**w66 已删除（2026-11-22 16:18）：** p70 的消费矩阵 cp70-01 通过后，按用户选择归档 w66（p68）：97889 个文件、48991 MiB；归档 5715 个文件、4681 MiB（含 p68 feed 的 9 个 nupkg），位于 `evidence-archive-20261122\w66`。删前核对 p69/p70/p71 的配置与 AST 复用输入不引用 w66。

### 2026-11-22 第四轮：断开复用链后删除旧工作副本

用户说“旧的不要的、要删除”，选择“停 p74 并删除”；之后又说“没必要的要删除”，选择“全部删除”。处理：
1. 停掉 p74（w72，AST 复用 p73），改为全量解析的 p75（w73），不再依赖任何旧链目录。
2. 各版本的包复制到固定目录 `G:\proCache\OCCT.CSharp.Wrapper\feeds`，逐个核对 SHA-256，附 README：`8.0.1-preview.4-p70`（桌面，Cadoryx 用）、`8.0.1-preview.3-gles-g63`、`8.0.1-preview.3-linux-lp17`。
3. 归档报告与日志（不归档消费矩阵的包缓存、发布产物、负面部署副本、bin/obj、http-cache；保留 feed 中的 nupkg），核对哈希后删除。

Windows（归档在 `evidence-archive-20261122\<目录>`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w67`（p69 (internal intermediate)） | 89654 个文件，28601 MiB | 2009 个文件，1526 MiB |
| `w69`（p71 (failed native link)） | 88697 个文件，26583 MiB | 1957 个文件，781 MiB |
| `w70`（p72 (failed native link)） | 88730 个文件，26742 MiB | 1957 个文件，781 MiB |
| `w71`（p73 (internal intermediate; cp73-01 failed 1 case)） | 91537 个文件，30542 MiB | 2084 个文件，1896 MiB |
| `w72`（p74 (stopped during AST replay)） | 67156 个文件，19174 MiB | 1924 个文件，200 MiB |
| `w68`（p70 (preview.4 candidate; feed kept in feeds/)） | 95117 个文件，33770 MiB | 5252 个文件，4735 MiB |
| `g62`（GLES g62 / c62-01 (old replay chain)） | 94869 个文件，33363 MiB | 5209 个文件，4714 MiB |
| `g63`（GLES g63 / c63-01 (preview.3; feed kept in feeds/)） | 94897 个文件，33385 MiB | 5209 个文件，4714 MiB |

WSL（归档在 `evidence-archive-20261122-linux\<目录>`，脚本 `purge_linux_20261122.py` / `wsl_purge2_20261122.sh`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp15` | 89479 个文件，28720 MiB | 74 个文件，1279 MiB |
| `/opt/occtwrap/work/lp16` | 90421 个文件，30674 MiB | 124 个文件，1778 MiB |
| `/opt/occtwrap/work/lp17` | 89510 个文件，28964 MiB | 75 个文件，1516 MiB |
| `/opt/occtwrap/work/lc17-01` | 6682 个文件，10707 MiB | 148 个文件，264 MiB |

缓存根目录下已删目录的 10 个小日志移入 `evidence-archive-20261122\_root-logs`（SHA256SUMS）。删除后 G: 剩 298 GiB；WSL 发行版内已用 40G，ext4.vhdx 要由用户以管理员压缩后才会缩小。

**现在保留：** w54（桌面 OCCT 安装来源）、g60（GLES OCCT 安装来源）、w73（p75，运行中）、WSL 中的 lp03（Linux OCCT 安装来源）与 cap-l02、feeds、各 evidence-archive、cap-20261119-03、deps-20261119-02、dotnet-repair-20261119-01、targeting-pack-probe-20261119-01、third-party、tools、wrong-arch-probe-20261119-01、wsl。下一轮 GLES 与 Linux 用全量解析，只复用 g60 / lp03 的 OCCT 安装。

### 2026-11-23 第五轮：preview.5 三个平台通过后删除工作副本

p75、g64、lp18 的消费矩阵都通过，包已复制到 `G:\proCache\OCCT.CSharp.Wrapper\feeds`（哈希一致）。用户选择“删除，p70 包留着”。归档方式同第四轮（脚本 `purge_windows_20261123.py`、`wsl_purge_20261123.sh`）。

Windows（归档在 `evidence-archive-20261123\<目录>`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w73`（p75 (preview.5 desktop; feed kept in feeds/)） | 95333 个文件，33837 MiB | 5253 个文件，4749 MiB |
| `g64`（GLES g64 / c64-01 (preview.5; feed kept in feeds/)） | 95142 个文件，33690 MiB | 5214 个文件，4781 MiB |

WSL（归档在 `evidence-archive-20261123-linux\<目录>`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp18` | 89758 个文件，29157 MiB | 75 个文件，1548 MiB |
| `/opt/occtwrap/work/lc18-01` | 6687 个文件，10833 MiB | 149 个文件，268 MiB |

旧包 `feeds\8.0.1-preview.3-gles-g63`（11 个文件，93 MiB）与 `feeds\8.0.1-preview.3-linux-lp17`（11 个文件，237 MiB）已删除，README 与 SHA256SUMS 归档在 `evidence-archive-20261123\feeds`。缓存根目录的 4 个日志移入 `evidence-archive-20261123\_root-logs`（SHA256SUMS）。删除后 G: 剩 290 GiB；WSL 发行版内已用 40G（ext4.vhdx 仍需用户以管理员压缩）。

**现在的包目录：** `8.0.1-preview.4-p70`（用户要求保留）、`8.0.1-preview.5-p75`、`8.0.1-preview.5-gles-g64`、`8.0.1-preview.5-linux-lp18`。工作副本只剩 OCCT 安装来源 w54、g60 与 WSL 的 lp03、cap-l02。

### 2026-11-24 第六轮：preview.6 三个平台通过后删除

p79、g65、lp19 的消费矩阵都通过，包已复制到 `G:\proCache\OCCT.CSharp.Wrapper\feeds`。用户选择“Delete, keep w74/w77”：保留 w74（p76 索引）与 w77（p79）供下一轮桌面构建复用 AST。归档方式同前（脚本 `purge_windows_20261124.py`、`wsl_purge_20261124.sh`）。

Windows（归档在 `evidence-archive-20261124\<目录>`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w75`（p77 (failed native build)） | 89991 个文件，26542 MiB | 2206 个文件，792 MiB |
| `w76`（p78 (internal intermediate)） | 127847 个文件，61665 MiB | 3192 个文件，1573 MiB |
| `cp79-01`（consumer-matrix source copy of cp79-01） | 6270 个文件，5560 MiB | 3246 个文件，3233 MiB |
| `g65`（GLES g65 / c65-01 (preview.6; feed kept in feeds/)） | 96500 个文件，34410 MiB | 5461 个文件，4840 MiB |

WSL（归档在 `evidence-archive-20261124-linux\<目录>`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp19` | 91098 个文件，29772 MiB | 75 个文件，1575 MiB |
| `/opt/occtwrap/work/lc19-01` | 6690 个文件，10945 MiB | 149 个文件，273 MiB |

preview.5 的包 `8.0.1-preview.5-p75`（93 MiB）、`8.0.1-preview.5-gles-g64`（95 MiB）、`8.0.1-preview.5-linux-lp18`（241 MiB）已删除，README 与 SHA256SUMS 归档在 `evidence-archive-20261124\feeds`。缓存根目录 9 个日志与分析文件移入 `evidence-archive-20261124\_root-logs`（SHA256SUMS）。删除后 G: 剩 222 GiB；WSL 发行版内已用 40G（ext4.vhdx 仍需用户以管理员压缩）。

**现在的包目录：** `8.0.1-preview.4-p70`（用户要求保留）、`8.0.1-preview.6-p79`、`8.0.1-preview.6-gles-g65`、`8.0.1-preview.6-linux-lp19`。工作副本：w54、g60（OCCT 安装来源）、w74、w77（AST 复用来源），WSL 的 lp03、cap-l02。

### 2026-11-24 第七轮：p84 通过后删除

用户要求“没用的记得要删除”，并在列出目录后选择“删这 5 个，再删 w77”和“压缩”。脚本 `purge_windows_20261124b.py` 分两步：`archive` 只复制并校验；`delete` 在确认后逐文件复核再删（不跟随目录联接；w79 的 3 个联接都指向 w79 内部）。w77 在 cp84-01 通过后才删。

Windows（归档在 `evidence-archive-20261124\<目录>`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w77`（p79（preview.6 桌面候选，包在 feeds）） | 91243 个文件，29446 MiB | 2258 个文件，1574 MiB |
| `w78`（p80（主动停止）） | 74286 个文件，21442 MiB | 2676 个文件，200 MiB |
| `w79`（p81（生成失败）与诊断 dg82a） | 91929 个文件，23573 MiB | 2714 个文件，200 MiB |
| `w80`（p82（原生链接失败）与诊断） | 94134 个文件，35290 MiB | 2804 个文件，817 MiB |
| `w81`（p83（原生链接失败）与诊断） | 95024 个文件，36285 MiB | 2881 个文件，823 MiB |
| `diag-b3`（第三批规则的离线探针） | 5626 个文件，4261 MiB | 2810 个文件，3 MiB |

缓存根目录 10 个日志移入 `evidence-archive-20261124\_root-logs-round7`（SHA256SUMS）。WSL 虚拟盘：`fstrim` 后 `wsl --shutdown`，用户同意 UAC，`diskpart compact vdisk` 将 ext4.vhdx 从 338 GiB 压到 41.8 GiB，发行版内文件未改动。G: 可用空间 73 GiB 升到约 500 GiB。

**现在的包目录：** `8.0.1-preview.4-p70`（用户要求保留）、`8.0.1-preview.6-p79`、`8.0.1-preview.6-gles-g65`、`8.0.1-preview.6-linux-lp19`、`8.0.1-preview.7-p84`。工作副本：w54、g60（OCCT 安装来源）、w74（AST 复用来源）、w82（p84）、cp84-01，WSL 的 lp03、cap-l02；g66、lp20 运行中。

### 2026-11-25 第八轮：用户授权直接删除

用户 2026-11-25 要求“如果不需要的、你直接帮我删除、不需要我确认”。此后本项目自己产生的废弃工作副本、诊断目录和日志，由 AI 核对锁、活动进程、目录联接与复用链，归档并逐文件校验 SHA-256 后直接删除，再登记到本文件；有疑问的保留或先问。删除前核对：p87（w85）只引用 w54、w74；当前锁没有引用下列目录；保留目录中没有指向它们的目录联接；目录联接只拆链接，不跟随。删除后 w82 的 p84、w84 的 p86（各 466 个编译单元）与 w54 的安装目录仍在。

Windows（合计 112653 MiB；归档在 `evidence-archive-20261125`，每个目录有 manifest.json）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w83`（p85（失败）与诊断 dg86a） | 98990 个文件，32223 MiB | 2778 个文件，902 MiB |
| `g66`（GLES g66 / c66-01（preview.7，包在 feeds）） | 99213 个文件，36324 MiB | 3415 个文件，2114 MiB |
| `cp84-01`（cp84-01 消费矩阵的源码副本） | 6271 个文件，5680 MiB | 632 个文件，573 MiB |
| `w82\workspace\artifacts\production\win-x64\dg85a`（离线诊断） | 3210 个文件，995 MiB | 2 个文件，49 MiB |
| `w82\workspace\artifacts\production\win-x64\dg85b`（离线诊断） | 40 个文件，754 MiB | 2 个文件，49 MiB |
| `w82\workspace\artifacts\production\win-x64\dg85c`（离线诊断） | 40 个文件，754 MiB | 2 个文件，49 MiB |
| `w82\workspace\artifacts\production\win-x64\dg85d`（离线诊断） | 40 个文件，756 MiB | 2 个文件，49 MiB |
| `w82\workspace\artifacts\production\win-x64\dg85e`（离线诊断） | 15171 个文件，1956 MiB | 2 个文件，49 MiB |
| `w82\workspace\artifacts\production\win-x64\dg85f`（离线诊断） | 15171 个文件，1956 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87a`（离线诊断） | 40 个文件，756 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87b`（离线诊断） | 4 个文件，274 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87c`（离线诊断） | 11 个文件，274 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87d`（离线诊断） | 11 个文件，274 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87e`（离线诊断） | 40 个文件，756 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87f`（离线诊断） | 30494 个文件，4985 MiB | 3 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87g`（离线诊断） | 6 个文件，52 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87h`（离线诊断） | 606 个文件，58 MiB | 35 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87i`（离线诊断） | 11182 个文件，19633 MiB | 3012 个文件，50 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87k`（离线诊断） | 40 个文件，771 MiB | 2 个文件，49 MiB |
| `w84\workspace\artifacts\production\win-x64\dg87l`（离线诊断） | 40 个文件，771 MiB | 2 个文件，49 MiB |
| `w84\diag-managed`（离线诊断的托管编译副本） | 1064 个文件，1311 MiB | 0 个文件，0 MiB |
| `w84\diag-managed-j`（离线诊断的托管编译副本） | 1064 个文件，1340 MiB | 0 个文件，0 MiB |

WSL（归档在 `evidence-archive-20261125-linux`，SHA256SUMS；ext4.vhdx 未压缩）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp20` | 60057 个文件，22332 MiB | 2263 个文件，51 MiB |
| `/opt/occtwrap/work/lp21` | 92644 个文件，30569 MiB | 2768 个文件，673 MiB |
| `/opt/occtwrap/work/lc20-01` | 0 个文件，0 MiB | 0 个文件，0 MiB |

缓存根目录 23 个日志与脚本移入 `evidence-archive-20261125\_root-logs-round8`（SHA256SUMS）。删除后 G: 剩 332 GiB。

**暂时保留：** w84 的 dg87j、dg87m 与 diag-managed-m、diag-consumer（p87 失败时用于定位，通过后删除）；w82（p84）、g67、cp86-01 与 preview.6–8 的包（preview.9 通过后再清理）；preview.6 的 Linux 包是最近一次通过矩阵的 Linux 包。`8.0.1-preview.4-p70` 按用户要求保留。

### 2026-12-31 第五十五轮：修剪 `8.0.1-preview.28` 构建中间产物与可再生消费二进制，归档并删除已被取代的 `8.0.1-preview.26` 工作副本（Windows + WSL）

按用户 2026-12-31 要求“清理下不需要的、旧的 编译后的产物”及 2026-11-25 直接删除授权。删除前核对：Windows 与 WSL 均 0 个活动构建/消费进程；目标 Windows 目录内 0 个符号链接/目录联接（WSL `lp43` 的 141 个符号链接全部位于完整保留的 `occt-install` 内）；`w113`/`g87`/`w107`/`g86` 及 WSL `lp43`/`lp41` 各自 `feed` 中的 9 个 `.nupkg` 均与 `feeds\8.0.1-preview.{28,26}-*` 逐文件 SHA-256 核验一致；`w113`（复用 `w54/p54` OCCT + 重放 `w74/p76` AST）、`g87`（复用 `g60/g60` OCCT + 重放 `g81/g81` AST）、WSL `lp43`（复用 `lp03` OCCT + 重放 `lp40` AST）均非 AST 重放根；作者仓库 `git status --ignored -s` 无未跟踪 `bin`/`obj`/`__pycache__` 残留。所有归档文件逐文件校验 SHA-256（≥1 MiB 的 `.json`/`.jsonl`/`.step`/`.igs`/`.xml`/`.txt`/`.log` 无损 gzip 并经解压 SHA-256 复核一致，全程采用 `\\?\` 长路径）后分别归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261231-round55`（Windows，44,952 份载荷文件 / 1.008 GiB，含各子目录 `manifest.json`/`SHA256SUMS` 与 `summary.json` 共 44,979 文件 / 1.038 GiB）与 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261231-linux-r55`（WSL，22,306 份载荷文件 / 0.419 GiB，含元数据共 22,315 文件 / 0.434 GiB）；原地修剪目录各写入 `trim-20261231.json`（逐文件大小与 SHA-256）。结构化台账同步登记于 [reports/cleanup-20261119-manual.json](../reports/cleanup-20261119-manual.json) 的 `deleted_20261231_round55`。

**Windows 侧**（`G:\proCache\OCCT.CSharp.Wrapper`，毛清理 **141.377 GiB**，验证归档 **1.008 GiB**，净清理 **140.369 GiB**；计入 WSL 归档与同期磁盘变动后，G: 盘可用空间由 **104.854 GiB** 升至 **226.354 GiB（243.05 GB）**，净增 **+121.500 GiB**；持久用户/系统 `PATH` 哈希与值类型前后逐字节一致）：

| 对象 | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `w113`（preview.28 桌面 `p113`） | 修剪 `workspace\generated`、`bindings`、`generated`、`native-build`、`managed`、`contract-tool`、`dotnet-home`、`nuget-cache`、`nuget-http-cache`、`temp`：删除 45,664 文件，**30.219 GiB** | 日志与独有 `bindings` 元数据归档至 `evidence-archive-20261231-round55\w113-trimmed`（6,185 文件，127.05 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.28-p113`（3.048 GiB）、`reports\runs\p113`、`feed`、`occt-install`、`occt-build`、`occt-source-overrides`、`packaging`（剩余 6.332 GiB） |
| `g87`（preview.28 GLES `g87`） | 修剪同上 10 个编译中间目录：删除 45,454 文件，**29.959 GiB** | 归档至 `evidence-archive-20261231-round55\g87-trimmed`（6,152 文件，127.37 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.28-gles-g87`（3.044 GiB）、`reports\runs\g87`、`feed`、`occt-install`、`occt-build`、`occt-source-overrides`、`packaging`（剩余 6.327 GiB） |
| `c116`（preview.28 多目标框架矩阵 `mtfm113-01`） | 原地删除 `.NET 6–11`、`netstandard2.0` 与 `.NET Framework 4.6.2–4.8.1` 下 `packages`/`nuget-packages`/`negative`/`negatives/<scenario>`/`中文 日本語 publish`/`publish-net*`/`source/**/{bin,obj}`/`http-cache`/`dotnet-home`/`temp`/`empty-packs`：删除 52,269 文件，**44.764 GiB** | 写入 `c116\trim-20261231.json`；完整保留全部报告、`negatives/*.{json,log}`、`feed`、`build-evidence`、`*.member-evidence`、`*.work`、WPF/`netstandard2.0` 溯源与消费源码（剩余 4.537 GiB） |
| `c87-01`（preview.28 GLES 首次失败 `c87-01` 与通过的 `c87-netfx-01`） | 原地删除两套运行下的 `packages`/`negatives/<scenario>`/`中文 日本語 publish`/`publish-net*`/`source/**/{bin,obj}`/`http-cache`/`dotnet-home`/`temp`：删除 10,528 文件，**10.765 GiB** | 写入 `c87-01\trim-20261231.json`；完整保留 `c87-01` 失败日志/矩阵结果与 `c87-netfx-01` 全部通过报告及负例 JSON/日志（剩余 0.997 GiB） |
| `c87-02`、`cp113-01`、`s113-01`（preview.28 全量扫描与示例） | 原地删除 `negative`/`packages`/`中文 日本語 publish`/`source/**/{bin,obj}`/`http-cache`/`dotnet-home`/`temp`：分别删 5,341（**4.753 GiB**）、5,358（**4.700 GiB**）、2,700（**3.243 GiB**），合计 **12.696 GiB** | 各自写入 `trim-20261231.json`；完整保留 `feed`、`build-evidence`、`*.member-evidence`、`*.work`、报告、日志、示例源码与 `输出/`（剩余 1.414 / 1.414 / 0.001 GiB） |
| `w107`、`g86`（已被 preview.28 取代的 preview.26 桌面/GLES 构建；9 包留于 `feeds\8.0.1-preview.26-*`） | 归档顶层清单、完整 `reports\runs\*` 与候选元数据后整目录删除：分别删 68,478（**4.974 GiB**）、68,419（**4.972 GiB**） | 归档至 `evidence-archive-20261231-round55\{w107,g86}`（各 71 文件，183.55 / 183.26 MiB） |
| `cp107-01`、`c86-01`、`s107-01`、`ui107-01..03`、`regen-compare-p107-r107`、`contract-compare-p107-lp41` 及 8 个根日志（已取代的 preview.26 验证目录） | 归档全部报告、日志、截图与比对结果（跳过已存于 `feeds\` 的 `.nupkg`）后整目录删除：合计 34,372 文件 + 8 根日志，**3.028 GiB** | 逐目录归档至 `evidence-archive-20261231-round55\<目录>` 及 `_root-logs-round55`（合计 32,473 文件，410.61 MiB；大 JSON/STEP 无损 gzip 校验，含 ANGLE 超长路径） |

**WSL 侧**（`OCCT-Ubuntu-24.04`，合计毛清理 **39.769 GiB**，验证归档 **0.419 GiB**；发行版内已用空间由 **98 GiB** 降至 **58 GiB**；已运行 `fstrim -v /` 裁剪 931.7 GiB，`ext4.vhdx` 仍占 G: 盘 **130.58 GiB**，如需向 G: 盘回收约 **70 GiB** 可在管理员 PowerShell 执行 `wsl --terminate OCCT-Ubuntu-24.04` 后运行 `Optimize-VHD -Path G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04\ext4.vhdx -Mode Full`）：

| 目录（WSL 内） | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `/opt/occtwrap/work/lp43`（preview.28 Linux `lp43`，重放 `lp40` AST） | 修剪 `workspace/generated`、`bindings`、`generated`、`native-build`、`managed`、`contract-tool`、`dotnet-home`、`nuget-cache`、`nuget-http-cache`、`temp`：删除 46,093 文件，**30.270 GiB** | 日志与独有 `bindings` 元数据归档至 `evidence-archive-20261231-linux-r55/lp43-trimmed`（6,276 文件，122.84 MiB）；完整保留 `candidates/8.0.1-preview.28-linux-lp43`（3.054 GiB）、`reports/runs/lp43`、`feed`（9 包）、`occt-install`（141 符号链接完好）、`occt-build`、`packaging`（剩余 6.6 GiB） |
| `/opt/occtwrap/work/lc43-01`（preview.28 Linux 首轮超时扫描） | 原地删除 `packages`/`中文 日本語 publish`/`source/{bin,obj}`/`http-cache`/`dotnet-home`：删除 1,530 文件，**3.021 GiB** | 写入 `/opt/occtwrap/work/lc43-01/trim-20261231.json`；保留 `feed`、`build-evidence`、`framework-dependent*.work` 与全部日志报告（剩余 1.2 GiB） |
| `/opt/occtwrap/work/lp41`、`/opt/occtwrap/work/lc41-01` 及 2 个 `.prepare.log`（已被 preview.28 取代的 preview.26 Linux 目录；9 包留于 `feeds\8.0.1-preview.26-linux-lp41`） | 归档报告、日志与候选元数据后整目录删除：分别删 68,273 文件（+141 符号链接，**4.984 GiB**）、16,892 文件（**1.495 GiB**）及 2 日志 | 归档至 `evidence-archive-20261231-linux-r55/{lp41,lc41-01,_work-logs-round55}`（70 / 15,958 / 2 文件，157.23 / 148.80 / 0.00 MiB） |

**删后复核与保留：** 复核 `w54/occt-install`（7,873）、`g60/occt-install`（7,859）与 `observed_in`（3/3）、`w74/bindings`（8,572）、`g81/bindings`（11,809）、WSL `lp03/occt-install`（7,794 文件 + 141 符号链接）与 `lp40/bindings`（11,879 文件，含 463 TU / 2,778 文件）、`w113`/`g87`/WSL `lp43` 不可变候选、`ui113-01..03`、`regen-compare-p112-r112`、`regen-compare-p113-r112`、`contract-compare-p113-lp43`、`release-staging-8.0.1-preview.{26,28}`、全部 `feeds/*` 及工具/锁/归档目录完整无损。**仍保留的可选项（待用户决定）：** 管理员压缩 WSL `ext4.vhdx`（130.58 GiB → 约 60 GiB，可再回收约 70 GiB）、旧版 `feeds\8.0.1-preview.6`–`preview.25`（保留 `preview.4-p70`、`preview.26-*`、`preview.27-p111`、`preview.28-*`）、D180 复现证据 `own-20261204-*`/`race-20261204-*`（约 2.93 GiB）、未记明来源的 `session-scripts-20261126`（2.155 GiB）、历史 70 个 `evidence-archive-*`（须保留 `evidence-archive-20261124\w80`）、WSL `/opt/occtwrap/build`（468 MiB）。

### 2026-12-30 第五十四轮（WSL）：归档并删除被 `lp43` 取代的 `lp42`

删除前核对：0 个活动 WSL 构建/消费进程；`lp42` 因诊断 `c87-01` 时仓库根目录临时遗留 1 个 103 字节未跟踪 `occt` 文件导致源文件数（935）与 Windows `p113`/`g87`（934）不一致，已被干净的 `lp43`（934/934 源码一致）取代。已将 `lp42` 的 `production-build.json` 与 `source-inputs.json` 归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261230-linux-r54\lp42\` 后删除 `/opt/occtwrap/work/lp42`。

### 2026-12-30 第五十三轮：归档并删除被 `p113` 取代的 `p112` 系列与已校验完成的 `r112`

按 2026-11-25 直接删除授权。删除前核对：0 个活动进程；`p112`（源码指纹 `33293515…`）已被对齐源码指纹 `589B8CBC…` 的 `p113` 取代；`r112` 已完成严格 `REGEN-01`（`p113` vs `r112` 15,579/15,579 零差异），其 `occt-reuse.json`/`production-build.json`/`production-generation.json` 及两份比对报告已校验归档至 `reports/preview28-20261230/`，并将 4,515 份关键报告与日志（81.89 MiB）逐文件 SHA-256 核验归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261230-round53`（含 `summary.json`）后删除 `w112`、`c114`、`c115`、`s112-01`、`ui112-01`、`cp112-01`、`r112`、`feeds\8.0.1-preview.28-p112`。合计毛清理 **128.087 GiB**，验证归档 **81.89 MiB**，净释放 **128.007 GiB**，清理后 G: 盘可用 **194.47 GiB**。

### 2026-12-30 第五十二轮：归档 `ui111-01` 并删除已被 `preview.28` 取代的 `preview.27` 工作副本

按 2026-11-25 直接删除授权。删除前核对：0 个进程引用；`ui111-01` 观测记录与 8 张截图归档至 `reports/preview27-20261229/ui111-01/`（更新 `SHA256SUMS` 至 219 项），并将 3,334 份报告/日志（38.39 MiB）逐文件 SHA-256 核验归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261230-round52`（含 `summary.json`）后删除 `w111`、`c112`、`c113`、`s111-01`、`ui111-01`（完整保留 `feeds\8.0.1-preview.27-p111`）。合计毛清理 **90.521 GiB**，验证归档 **38.39 MiB**，净释放 **90.482 GiB**，清理后 G: 盘可用 **179.19 GiB**。

### 2026-12-29 第五十一轮：归档并删除已被取代的 `preview.27` 中间目录（`w109`/`c109`/`c110`/`c111`/`feeds\8.0.1-preview.27-p109`）

按 2026-11-25 直接删除授权。删除前核对：0 个活动构建/消费进程；`w109`/`p109` 因 `.NET Framework` `LoadLibraryExW` 含点 DLL 名缺陷（`netfx109-01`）已被 `w111`/`p111` 取代，且不位于任何复用链上；`c109`/`c110`/`c111` 为 `preview.27` 中间失败消费记录，其精简摘要与失败日志已归档至 `reports/preview27-20261229/`，并进一步将 670 份报告/日志（19.768 MiB）逐文件 SHA-256 核验归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261229-round51`（含 `summary.json` 与各子目录 `manifest.json`）后整目录删除。结构化台账同步登记于 [reports/cleanup-20261119-manual.json](../reports/cleanup-20261119-manual.json) 的 `deleted_20261229_round51`。

| 已删除目录 | 删除前文件数 | 删除前 GiB | 归档文件数 | 归档 MiB | 说明 |
|---|---:|---:|---:|---:|---|
| `G:\proCache\OCCT.CSharp.Wrapper\w109` | 114,154 | 36.554 | 54 | 13.537 | 被 `w111`/`p111` 取代的 `p109` 构建目录（无 `#if NETSTANDARD2_0` `.dll` 修复） |
| `G:\proCache\OCCT.CSharp.Wrapper\c109` | 1,913 | 1.416 | 19 | 0.185 | 首次 `.NET Framework` 失败记录 `netfx109-01` |
| `G:\proCache\OCCT.CSharp.Wrapper\c110` | 2,167 | 1.720 | 16 | 0.468 | 消费端 `.NET 6` API 编译失败记录 `mtfm111-01` |
| `G:\proCache\OCCT.CSharp.Wrapper\c111` | 16,192 | 14.602 | 580 | 5.577 | 宿主机残缺 `packs/8.0.32` 失败记录 `mtfm111-02` |
| `G:\proCache\OCCT.CSharp.Wrapper\feeds\8.0.1-preview.27-p109` | 10 | 0.113 | 1 | 0.001 | 被 `feeds\8.0.1-preview.27-p111` 取代的旧包备份 |

合计毛清理 **54.405 GiB**，验证归档 **19.768 MiB**，净释放 **54.386 GiB**，清理后 G: 盘可用 **193.91 GiB**（另因重启中断的半成品 `w110` 在启动 `w111` 前已直接移除）。完整保留当前有效 `preview.27` 产物与证据：`w111`（含不可变候选 `8.0.1-preview.27-p111`）、`feeds\8.0.1-preview.27-p111`、`c112`（`mtfm111-03`）、`c113`（`mtfm111-netfx-01`）与 `s111-01`，以及全部既有复用链与 `preview.26` 归档。

### 2026-12-29 第五十轮：清理仓库残留、`preview.26` 构建中间产物/临时重生成副本 `r107` 及已取代的 `preview.25` 废弃工作副本

按用户 2026-12-29 要求“去清理下不需要的旧的编译产物”及 2026-11-25 直接删除授权。删除前核对：Windows 与 WSL 均 0 个活动构建/消费进程；目标清理目录内 0 个符号链接/目录联接（WSL `lp41` 的 141 个符号链接全部位于完整保留的 `occt-install` 内）；`w107`/`g86`/`w106`/`g85` 与 WSL `lp41`/`lp40` 各自 `feed` 中的 9 个 `.nupkg` 均与 `feeds\8.0.1-preview.{26,25}-*` 逐文件 SHA-256 核验一致；桌面 `w107`（复用 `w54/p54` OCCT + `w74/p76` AST）、GLES `g86`（复用 `g60/g60` OCCT + `g81/g81` AST）、Linux `lp41`（复用 `lp03` OCCT + 重放 `lp40` AST）均非 AST 重放根；临时重生成副本 `r107` 已完成严格 `REGEN-01`（`regen-compare-p107-r107`，15,579/15,579 零差异并归档至 `reports/preview26-20261228/`）；当前进行中的 `8.0.1-preview.27` 工作副本（`w109`、`c109` 含失败日志 `netfx109-01`、`feeds\8.0.1-preview.27-p109` 及作者仓库未提交改动）与 `release-staging-8.0.1-preview.26` 全部原样保留。证据与日志逐文件校验 SHA-256（≥1 MiB 的 `.json`/`.jsonl`/`.step`/`.igs`/`.xml` 无损 gzip 并经解压 SHA-256 复核一致；`c85-01` 首次归档遇到 ANGLE 许可路径超 260 字符 `MAX_PATH` 后切换 `\\?\` 长路径续跑校验完成）后归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261229-round50`（Windows，48,682 文件 + `summary.json`，0.984 GiB）与 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261229-linux-r50`（WSL，21,397 文件，0.197 GiB，含 `summary.json` 及各子目录 `manifest.json`/`SHA256SUMS`）；原地修剪目录各写入 `trim-20261229.json`（逐文件大小与 SHA-256）。结构化台账已更新至 [reports/cleanup-20261119-manual.json](../reports/cleanup-20261119-manual.json) 的 `deleted_20261229_round50`。

**作者仓库侧**（`C:\Users\yoiri\source\repos\OCCT.CSharp.Wrapper`，`git status` 前后逐行一致，未动任何未提交源码）：
- 清理 git 忽略的 `generator/occtwrap/__pycache__`、`tools/__pycache__`、`samples/FoundationSmoke/{bin,obj}`、`tests/{Foundation.Tests,InteropProbe,NativeLoadProbe}/{bin,obj}`：共 **10 个目录、273 个文件、3.20 MiB**（保留 `.vs/`、`external/`、`artifacts/local-tools/`、`reports/`、`versions/`）。

**Windows 侧**（`G:\proCache\OCCT.CSharp.Wrapper`，毛清理 **107.137 GiB**，验证归档 **0.984 GiB**，净释放 **106.153 GiB**；计入 WSL 归档 0.197 GiB 后，G: 盘实际可用空间由 **140.08 GiB（150.41 GB）** 升至 **246.58 GiB（264.76 GB）**，净增 **+106.50 GiB**，持久用户/系统 `PATH` 前后逐字节一致）：

| 对象 | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `w107`（preview.26 桌面 `p107`） | 修剪 `workspace\generated`、`bindings`、`native-build`、`generated`、`managed`、`contract-tool`、`dotnet-home`、`temp`：删除 44,537 个文件，**28.931 GiB** | 日志与独有 `bindings` 元数据归档至 `evidence-archive-20261229-round50\w107-trimmed`（5,928 文件，30.24 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.26-p107`、`reports\runs\p107`、`feed`、`occt-install`、`occt-build`、`packaging`（剩余 4.974 GiB） |
| `g86`（preview.26 GLES `g86`） | 修剪同上 8 个编译中间目录：删除 44,362 个文件，**28.709 GiB** | 归档至 `evidence-archive-20261229-round50\g86-trimmed`（5,899 文件，30.74 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.26-gles-g86`、`reports\runs\g86`、`feed`、`occt-install`、`occt-build`、`packaging`（剩余 4.972 GiB） |
| `r107`（preview.26 严格 `REGEN-01` 临时重生成副本） | 归档顶层清单、完整 `reports\runs\r107` 与独有 `bindings` 元数据/日志后整目录删除：95,140 个文件，**24.222 GiB** | 归档至 `evidence-archive-20261229-round50\r107`（5,945 文件，138.95 MiB）；保留 `regen-compare-p107-r107` 与 `reports/preview26-20261228/` 证据 |
| `cp107-01`、`c86-01`、`s107-01`（preview.26 消费矩阵与示例） | 原地删除 `negative`/`packages`/`中文 日本語 publish`/`source`（bin/obj 二进制）/`http-cache`/`dotnet-home` 内可再生二进制：分别删 4,391（**4.580 GiB**）、4,358（**4.633 GiB**）、1,795（**3.149 GiB**），合计 **12.362 GiB** | 各自写入 `trim-20261229.json`（逐文件 SHA-256）；完整保留 `feed`、报告、日志、扫描明细、示例源码与 `输出/`（剩余 1.443 / 1.443 / 0.022 GiB） |
| `w106`、`g85`（已取代的 preview.25 桌面/GLES 构建；9 包各留于 `feeds\8.0.1-preview.25-*`） | 归档报告、日志与候选元数据后整目录删除：分别删 68,462（**4.973 GiB**）、68,403（**4.971 GiB**） | 归档至 `evidence-archive-20261229-round50\{w106,g85}`（各 69 文件，183.55 / 183.26 MiB） |
| `cp106-01`、`c85-01`、`s106-01`、`ui106-01`、`regen-compare-p106-r106`、`contract-compare-p106-lp40-02`（已取代的 preview.25 验证目录） | 归档后整目录删除：合计 32,594 文件，**2.969 GiB** | 逐目录归档至 `evidence-archive-20261229-round50\<目录>`（合计 30,740 文件，398.27 MiB；大 JSON/STEP 无损 gzip 校验，`c85-01` 采用 `\\?\` 长路径完整归档） |
| 缓存根目录已删运行的 8 个零散日志 | 逐文件归档校验后删除（`r107`/`w106`/`g85`/`cp106-01`/`c85-01`/`s106-01`/`ui106-01`/`regen-compare-p106-r106`） | 归档至 `evidence-archive-20261229-round50\_root-logs-round50`（8 文件）；保留当前有效目录对应的 12 个根文件 |

**WSL 侧**（`OCCT-Ubuntu-24.04`，合计清理 **43.265 GiB**；发行版内已用空间由 **100 GiB** 降至 **57 GiB**；已运行 `fstrim -v /` 裁剪 937.1 GiB，`ext4.vhdx` 仍占 G: 盘 **103.12 GiB**，如需把约 **45 GiB** 回收至 G: 盘可在管理员 PowerShell 中执行 `wsl --terminate OCCT-Ubuntu-24.04` 后运行 `Optimize-VHD -Path G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04\ext4.vhdx -Mode Full`）：

| 目录（WSL 内） | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `/opt/occtwrap/work/lp41`（preview.26 Linux `lp41`，重放 `lp40` AST） | 修剪 `workspace/generated`、`bindings`、`generated`、`native-build`、`managed`、`contract-tool`、`dotnet-home`、`nuget-http-cache`、`temp`：删除 44,395 个文件，**28.962 GiB** | 日志与独有 `bindings` 元数据归档至 `evidence-archive-20261229-linux-r50/lp41-trimmed`（5,916 文件，25.50 MiB）；完整保留 `candidates/8.0.1-preview.26-linux-lp41`、`reports/runs/lp41`、`feed`、`occt-install`（141 符号链接完好）、`occt-build`、`packaging` 与作者源码 |
| `/opt/occtwrap/work/lc41-01`（preview.26 Linux 矩阵） | 原地删除 `negative`/`中文 日本語 publish`/`packages`/`source`（bin/obj 二进制）/`http-cache`/`dotnet-home` 内可再生二进制与 ELF：4,823 文件，**10.343 GiB** | 写入 `/opt/occtwrap/work/lc41-01/trim-20261229.json`（逐文件 SHA-256）；保留 `feed`、报告、日志与扫描明细 |
| `/opt/occtwrap/work/lc40-01`（已取代的 preview.25 Linux 矩阵） | 归档后整目录删除：16,310 文件，**1.574 GiB** | 归档至 `evidence-archive-20261229-linux-r50/lc40-01`（15,371 文件，152.35 MiB） |
| `/opt/occtwrap/work/lp40/workspace/artifacts/candidates/8.0.1-preview.25-linux-lp40`（`lp40` 内已取代的 preview.25 候选；9 包留于 `feeds\8.0.1-preview.25-linux-lp40`） | 归档候选元数据后仅删除该候选子目录：16,502 文件，**2.378 GiB** | 归档至 `evidence-archive-20261229-linux-r50/lp40-candidate-trimmed`（4 文件，1.67 MiB）；**完整保留 `lp40` Linux AST 重放根**（`bindings` 463 TU / 2,778 文件、`discovery.json`、`occt-install`、`reports/runs/lp40`、作者源码）并复核 `source_inventory`（`537F1D3F…`）与 `occt-install`（`837E9695…`）逐字节一致 |
| `/opt/occtwrap/work/*.log`（已删历史运行的 97 个旧日志） | 归档校验后删除：97 文件，**7.53 MiB** | 归档至 `evidence-archive-20261229-linux-r50/_work-logs-round50`；保留 `lp03`/`lp40`/`lp41`/`lc41-01` 对应的 4 个 `.prepare.log` |

**删后复核与保留：** 已复核 `w54/p54`（`91483968…`）、`g60/g60`（`464BAD88…` 及 `observed_in` 3/3）、`w74/p76`（`source_inventory` 一致、`bindings` 8,572、`occt-install` 7,873、`occt-build` 7,593）、`g81/g81`（`source_inventory` 一致、`bindings` 11,809、`occt-install` 7,859、`occt-build` 7,578）、WSL `lp03`（`837E9695…`）与 `lp40`（`source_inventory` `537F1D3F…` + `bindings` 463 TU / 2,778 文件）、`w107`/`g86`/WSL `lp41` 不可变候选、`ui107-01/02/03`、`regen-compare-p107-r107`、`contract-compare-p107-lp41`、`release-staging-8.0.1-preview.26`、当前进行中的 `preview.27`（`w109`/`c109`/`feeds\8.0.1-preview.27-p109`）及全部锁/工具/归档目录完整无损。**仍保留的可选项（待用户决定）：** 管理员压缩 WSL `ext4.vhdx`（103.12 GiB → 约 58 GiB，可再回收约 45 GiB）、旧版 `feeds\8.0.1-preview.6`–`preview.25`（保留 `preview.4-p70`、`preview.26-*` 与进行中的 `preview.27-p109`，其余约 6.9 GiB）、D180 故障复现证据 `own-20261204-*` / `race-20261204-*`（约 2.93 GiB）、未记明来源的 `session-scripts-20261126`（2.15 GiB）、历史 64 个 `evidence-archive-*`（合计 31.64 GiB，须保留 `evidence-archive-20261124\w80`）、WSL `/opt/occtwrap/build`（468 MiB）。

### 2026-12-27 第四十九轮：清理仓库残留、preview.25 构建中间产物及已取代的 preview.24/18/16 废弃工作副本

按用户 2026-12-27 要求“清理下旧的编译产物”及 2026-11-25 直接删除授权。删除前核对：Windows 与 WSL 均 0 个活动构建/消费进程；所有目标目录 0 个符号链接/目录联接；`w106`/`g85`/`w105`/`g84`/`w96`/`g76` 与 WSL `lp40`/`lp39` 各自 `feed` 中的 9 个 `.nupkg` 均与 `feeds\8.0.1-preview.*` 逐文件 SHA-256 核验一致；`w106`（复用 `w54/p54` OCCT + `w74/p76` AST）与 `g85`（复用 `g60/g60` OCCT + `g81/g81` AST）的 `bindings/{binding-plan.json,generated-members.json}` 与 `reports/runs/*` 逐文件一致，且两者均非 AST 重放根；WSL `lp40` 为 Linux 全新 Clang 解析根（`replay_ast_run=null`），因此**完整保留 `lp40/bindings` 供后续 Linux AST 重放**，仅修剪其构建中间产物；`w93` 经核验仅剩孤立 `occt-install`（7,873 文件，0 报告/日志）。证据与日志逐文件校验 SHA-256（≥1 MiB 的 `.json`/`.jsonl`/`.step` 无损 gzip 并经解压 SHA-256 复核一致）后归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261227-round49`（Windows，38,763 文件，1.157 GiB，含 `summary.json` 及各子目录 `manifest.json`/`SHA256SUMS`）与 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261227-linux-r49`（WSL，15,441 文件，0.300 GiB）；原地修剪目录各写入 `trim-20261227.json`（逐文件大小与 SHA-256）。结构化台账已更新至 [reports/cleanup-20261119-manual.json](../reports/cleanup-20261119-manual.json) 的 `deleted_20261227_round49`。

**作者仓库侧**（`C:\Users\yoiri\source\repos\OCCT.CSharp.Wrapper`，`git status` 前后均干净）：
- 清理 git 忽略的 `managed/*/bin`、`managed/*/obj`、`samples/*/bin`、`samples/*/obj`、`tests/*/bin`、`tests/*/obj` 与 `generator`/`tests`/`tools` 下 `__pycache__`：共 **75 个目录、956 个文件、14.96 MiB**（保留 `.vs/`、`external/`、`artifacts/local-tools/`、`reports/`、`versions/`）。

**Windows 侧**（`G:\proCache\OCCT.CSharp.Wrapper`，毛清理 **89.927 GiB**，验证归档 **1.131 GiB**，净释放 **88.796 GiB**；另含 WSL 归档 0.300 GiB，G: 盘实际可用空间由 **221.68 GiB（238.03 GB）** 升至 **310.77 GiB（333.68 GB）**，持久用户/系统 `PATH` 前后逐字节一致）：

| 对象 | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `w106`（preview.25 桌面 `p106`） | 修剪 `workspace\generated`、`bindings`、`native-build`、`generated`、`managed`、`contract-tool`、`dotnet-home`、`temp`：删除 44,537 个文件，**28.931 GiB** | 日志与独有 `bindings` 元数据归档至 `evidence-archive-20261227-round49\w106-trimmed`（3,313 文件，6.30 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.25-p106`、`reports\runs\p106`、`feed`、`occt-install`、`occt-build`、`packaging`（剩余 4.973 GiB） |
| `g85`（preview.25 GLES `g85`） | 修剪同上 8 个编译中间目录：删除 44,362 个文件，**28.709 GiB** | 归档至 `evidence-archive-20261227-round49\g85-trimmed`（3,294 文件，6.29 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.25-gles-g85`、`reports\runs\g85`、`feed`、`occt-install`、`occt-build`、`packaging`（剩余 4.971 GiB） |
| `cp106-01`、`c85-01`、`s106-01`（preview.25 消费矩阵与示例） | 原地删除 `negative`/`packages`/`中文 日本語 publish`/`bin`/`obj`/`http-cache`/`dotnet-home` 内可再生二进制：分别删 4,982（**4.581 GiB**）、4,938（**4.634 GiB**）、2,339（**3.151 GiB**），合计 **12.366 GiB** | 各自写入 `trim-20261227.json`（逐文件 SHA-256）；完整保留 `feed`、报告、日志、扫描明细、示例源码与 `输出/`（剩余 1.439 / 1.439 / 0.019 GiB） |
| `w105`、`g84`（已取代的 preview.24 桌面/GLES 构建；9 包各留于 `feeds\8.0.1-preview.24-*`） | 归档报告、日志与候选元数据后整目录删除：分别删 68,455（**4.973 GiB**）、68,396（**4.971 GiB**） | 归档至 `evidence-archive-20261227-round49\{w105,g84}`（各 68 文件，183.54 / 183.26 MiB） |
| `cp105-02`、`c84-01`、`s105-01`、`ui105-01`、`regen-compare-p105-r105`、`contract-compare-p105-lp39-02`、`contract-compare-p106-lp40` | 归档后整目录删除：合计 32,557 文件，**2.874 GiB**（含 `contract-compare-p106-lp40` UNC `MAX_PATH` 失败记录 389 B） | 逐目录归档至 `evidence-archive-20261227-round49\<目录>`（合计 30,708 文件，307.17 MiB，大 JSON/STEP 无损 gzip 校验） |
| `w96`、`g76`、`cp95-12`、`w93`（已取代的 preview.18/preview.16 工作副本与孤立目录；9 包各留于 `feeds\8.0.1-preview.18-*`） | 归档报告与日志后整目录删除：分别删 51,837（**2.519 GiB**）、51,807（**2.520 GiB**）、3,408（**1.885 GiB**）、7,873（**0.169 GiB**，孤立 `occt-install`） | `w96`/`g76`/`cp95-12` 归档至 `evidence-archive-20261227-round49\<目录>`（67 / 67 / 1,105 文件，178.62 / 178.34 / 110.88 MiB） |
| 缓存根目录已删运行的 89 个零散日志 | 逐文件归档校验后删除（**6.07 MiB**） | 归档至 `evidence-archive-20261227-round49\_root-logs-round49`（89 文件，0.89 MiB）；保留当前有效目录对应的 11 个根日志 |

**WSL 侧**（`OCCT-Ubuntu-24.04`，合计清理 **22.599 GiB**；发行版内已用空间由 **77 GiB** 降至 **54 GiB**；已运行 `fstrim -v /` 裁剪 947.8 GiB，`ext4.vhdx` 仍占 G: 盘 **79.92 GiB**，如需把 ~24 GiB 回收至 G: 盘可在管理员 PowerShell 中执行 `wsl --terminate OCCT-Ubuntu-24.04` 后运行 `Optimize-VHD -Path G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04\ext4.vhdx -Mode Full`）：

| 目录（WSL 内） | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `/opt/occtwrap/work/lp40`（preview.25 Linux `lp40` 与最新全量 Clang AST 重放根） | 仅修剪 `workspace/generated`、`generated`、`native-build`、`managed`、`contract-tool`、`dotnet-home`、`nuget-http-cache`、`temp`：删除 32,515 个文件，**5.877 GiB** | **保留 `bindings`（2,778 个编译单元 AST）**、`candidates/8.0.1-preview.25-linux-lp40`、`reports/runs/lp40`、`feed`、`occt-install`、`occt-build`、`packaging` 与作者源码；删后复核 `source_inventory` 指纹 `537F1D3F…` 与录制值逐字节一致（剩余 29 GiB） |
| `/opt/occtwrap/work/lc40-01`（preview.25 Linux 矩阵） | 原地删除 `negative`/`中文 日本語 publish`/`packages`/`source/bin`/`source/obj`/`http-cache`/`dotnet-home` 内可再生二进制：5,395 文件，**10.261 GiB** | 写入 `/opt/occtwrap/work/lc40-01/trim-20261227.json`（逐文件 SHA-256）；保留 `feed`、报告、日志与扫描明细（剩余 1.7 GiB） |
| `/opt/occtwrap/work/lp39`、`/opt/occtwrap/work/lc39-07`（已取代的 preview.24 Linux 构建与矩阵；9 包留于 `feeds\8.0.1-preview.24-linux-lp39`） | 归档后整目录删除：分别删 68,252（**4.983 GiB**）、16,307（**1.477 GiB**） | 归档至 `evidence-archive-20261227-linux-r49\{lp39,lc39-07}`（69 / 15,365 文件，160.57 / 136.12 MiB）；删后复核 `lp03/occt-install` 指纹 `837E9695…` 不变 |

**删后复核与保留：** 已复核 `w54/p54`（`91483968…`）、`g60/g60`（`464BAD88…` 及 `observed_in` 3/3）、`w74/p76`（`bindings` 8,572、`occt-install` 7,873、`occt-build` 7,593）、`g81/g81`（`bindings` 11,809、`occt-install` 7,859、`occt-build` 7,578）、WSL `lp03`（`837E9695…`）与 `lp40`（`source_inventory` + `bindings` + 候选）、`w106`/`g85` 不可变候选及全部锁/工具/归档目录完整无损。**仍保留的可选项（待用户决定）：** 管理员压缩 WSL `ext4.vhdx`（79.92 GiB → 约 55 GiB，可再回收约 24 GiB）、旧版 `feeds\8.0.1-preview.6`–`preview.24`（保留 `preview.4-p70` 与 `preview.25-*`，其余约 6.5 GiB）、D180 故障复现证据 `own-20261204-*` / `race-20261204-*`（约 2.93 GiB）、未记明来源的 `session-scripts-20261126`（2.15 GiB）、历史 `evidence-archive-*`（合计约 30.4 GiB，须保留 `evidence-archive-20261124\w80`）、WSL `/opt/occtwrap/build`（468 MiB）。

### 2026-12-25 第四十八轮：归档并删除 `8.0.1-preview.25` 临时重生成工作副本 `r106`

按用户 2026-11-25 直接删除授权。核对：`8.0.1-preview.25`（D194）严格 `REGEN-01` 比对（`regen-compare-p106-r106`）已确认 `p106` 与 `r106` 全部 15,579 个生成文件（含 `modules.cmake`）逐字节一致（`exit 0`、`status=passed`、0 差异），比对结果与摘要已归档至 `reports/d194-20261225/`；0 个活动进程，无工具锁或复用链引用 `r106`。先将 `r106` 的 `workspace.json`、`source-inputs.json`、`r106.console.log` 与 `reports/runs/r106/` 全部日志/报告（大 JSON 无损 gzip）逐文件校验 SHA-256 后归档至 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261225-round48\r106`（27 个文件 + `SHA256SUMS`），随后删除 `G:\proCache\OCCT.CSharp.Wrapper\r106`（释放 **24.22 GiB**）；完整保留 `w106`（含不可变候选 `8.0.1-preview.25-p106`）、`feeds\8.0.1-preview.25-p106`、`regen-compare-p106-r106`、`s106-01`、`ui106-01`。删除后 G: 盘可用空间为 **315.83 GiB（339.12 GB）**，持久 `PATH` 不变。

### 2026-12-25 第四十七轮：清理 Windows 与 WSL 编译中间产物、可再生二进制及近期归档压缩

按用户 2026-12-25 要求“清理下旧的不必要的编译后的产物”及 2026-11-25 直接删除授权。删除前核对：0 个活动构建/消费进程；作者仓库无 `bin`/`obj`/`build`/`generated`/`artifacts` 编译残留；核对 `generator/occtwrap/production.py`（`reuse_occt` 仅校验 `occt-install`、`occt-install-inventory.json` 与运行报告，不读 `bindings`/`occt-build`）、`generator/occtwrap/ast_replay.py`（桌面重放根 `w74/p76`、GLES 重放根 `g81` 均为全量解析，`w105`/`g84`/`lp39` 非重放根，且 `lp39` 的上游 `lp38` 已在第四十六轮删除）、`versions/production/*.lock.json` 与 `generator/config/semantic-diagnostics-gles.json`（保留 `g60/.../bindings/literal-cstrings/RWGltf_GltfJsonParser` 3 个文件）。删除前核对 `w105`/`g84`/`lp39` 各自 `feed` 中的 9 个 `.nupkg` 与 `feeds\8.0.1-preview.24-*` 逐文件 SHA-256 一致，且 `bindings/{binding-plan.json,generated-members.json}` 与 `reports/runs/*` 逐文件一致；删除诊断目录 `w74/.../p76-d1` 与 `g60/.../g60-d179b` 前先用 `os.rmdir` 拆掉各 3 个目录联接，未跟随联接。证据与日志逐文件校验 SHA-256 后归档至 `evidence-archive-20261225-round47`（Windows，`summary.json` 与各子目录 `manifest.json`）与 `evidence-archive-20261225-linux-r47`（WSL，`summary.json`、`SHA256SUMS` 与各子目录 `manifest.json`）；原地修剪的目录各写 `trim-20261225.json` 记录删除文件的原大小与 SHA-256（大 JSON 压缩均经解压 SHA-256 校验一致后才删原文件）。

**Windows 侧**（合计净腾出约 **147.5 GiB**，G: 盘可用空间由 **67.79 GB** 升至 **207.77 GB**，持久 `PATH` 哈希前后一致）：

| 对象 | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\w105`（preview.24 桌面 `p105`） | 修剪 `workspace\generated`、`bindings`、`native-build`、`generated`、`managed`、`contract-tool`、`dotnet-home`、`temp`：删除 44,537 个文件，**28.93 GiB** | 日志与 `coverage.json`/`generation.json`/`ast-replay-inputs.json`/`discovery.json` 归档至 `evidence-archive-20261225-round47\w105-trimmed`（3,248 文件，3.8 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.24-p105`（2.37 GiB）、`reports\runs\p105`、`feed`、`occt-install`、`occt-build`、`packaging`（剩余 4.97 GiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\g84`（preview.24 GLES `g84`） | 修剪同上编译中间产物：删除 44,362 个文件，**28.71 GiB** | 归档至 `evidence-archive-20261225-round47\g84-trimmed`（3,231 文件，3.8 MiB）；完整保留不可变候选 `candidates\8.0.1-preview.24-gles-g84`（2.37 GiB）、`reports\runs\g84`、`feed`、`occt-install`、`occt-build`、`packaging`（剩余 4.97 GiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\w54`（桌面 OCCT 安装复用源 `p54`） | 仅删除 `p54\bindings` 与 `p54\occt-build`：21,337 个文件，**17.53 GiB** | 日志归档至 `evidence-archive-20261225-round47\w54-trimmed`（1,896 文件，1.1 MiB）；删后复核 `p54\occt-install`（7,873 文件）`install_inventory` 指纹 `91483968…` 逐字节不变（剩余 0.96 GiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\g60`（GLES OCCT 安装复用源 `g60`） | 先拆 `g60-d179b` 的 3 个联接后删 `g60-d179b`、`g60\occt-build` 与 `g60\bindings`（保留 `literal-cstrings\RWGltf_GltfJsonParser`）：删除 20,617 个文件，**17.23 GiB** | 日志归档至 `evidence-archive-20261225-round47\g60-trimmed`（1,701 文件，16.8 MiB）；删后复核 `g60\occt-install`（7,859 文件）指纹 `464BAD88…` 及 `observed_in` 3 个文件 SHA-256 不变（剩余 1.03 GiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\w74\...\p76-d1`（旧诊断子目录） | 先拆 3 个指向 `p76` 的联接后删除 `p76-d1`：14,711 个文件，**1.79 GiB** | 归档至 `evidence-archive-20261225-round47\w74-p76-d1`（29 文件，0.6 MiB）；删后复核 `w74\...\p76` 完整未动（`bindings` 8,572、`occt-install` 7,873、`occt-build` 7,593） |
| `cp105-02`、`c84-01`、`s105-01`（preview.24 消费矩阵与示例） | 原地删除 `negative`/`packages`/`中文 日本語 publish`/`bin`/`obj`/`http-cache`/`dotnet-home` 中可再生二进制：分别删 4,990（**4.62 GiB**）、4,946（**4.67 GiB**）、2,342（**3.17 GiB**），合计 **12.46 GiB** | 各自写入 `trim-20261225.json`（逐文件 SHA-256）；完整保留 `feed`、报告、日志、扫描明细、示例源码与 `输出/`（剩余 1.40 / 1.40 / <0.01 GiB） |
| `lc37-01-matrix`、`lc37-01-fdd`、`refl19`（历史临时副本） | 归档后整目录删除：分别删 184（701.0 MiB）、8,095（511.2 MiB）、38（0.5 MiB），合计 **1.18 GiB** | 非二进制文件压缩校验归档至 `evidence-archive-20261225-round47\{lc37-01-matrix,lc37-01-fdd,refl19}`（约 173.8 MiB） |
| 第 25–46 轮 18 个 `evidence-archive-*`（同第二十四轮规则） | 删除归档内残留可再生二进制 8,254 个（**12.25 GiB**，主要为 `round46` 5.57 GiB 与 `linux-r46` 6.39 GiB 的 `negative/` 部署副本），并将 1,031 个 ≥1 MiB 的 `.json`/`.jsonl` 无损 gzip（**31.05 GiB → 3.61 GiB**），净省 **39.69 GiB** | 每个归档写入 `trim-20261225.json`（逐文件原哈希）；不改 `.log`/`.binlog`/`.txt`/`manifest.json`/`SHA256SUMS` 与 `feed`；`evidence-archive-20261124\w80` 未动；全部 59 个归档合计降至 **28.89 GiB** |

**WSL 侧**（`OCCT-Ubuntu-24.04`，合计清理 **57.03 GiB**；发行版已用空间由 **88 GiB** 降至 **31 GiB**，`/opt/occtwrap/work` 由 66 GiB 降至 **8.5 GiB**；已运行 `fstrim -v /` 裁剪 956 GiB，但 `ext4.vhdx` 仍占 G: 盘 **188.56 GiB**，需用户以管理员运行 `wsl --terminate OCCT-Ubuntu-24.04` 与 `Optimize-VHD` / `diskpart compact vdisk` 后方可回收约 **155 GiB**）：

| 目录（WSL 内） | 清理范围与数量 | 归档 / 保留与复核 |
|---|---|---|
| `/opt/occtwrap/work/lp39`（preview.24 Linux `lp39`） | 修剪 `workspace/generated`、`bindings`、`native-build`、`generated`、`managed`、`contract-tool`、`dotnet-home`、`nuget-http-cache`、`temp`：删除 44,395 个文件，**28.96 GiB** | 日志与独有 `bindings` 摘要归档至 `evidence-archive-20261225-linux-r47\lp39-trimmed`（3,234 文件，3.4 MiB，`SHA256SUMS`）；完整保留 `candidates/8.0.1-preview.24-linux-lp39`（2.5 GiB）、`reports/runs/lp39`、`feed`、`occt-install`、`occt-build`、`packaging` |
| `/opt/occtwrap/work/lp03`（Linux OCCT 安装复用源） | 仅删除 `lp03/bindings` 与 `lp03/occt-build`：16,098 个文件，**17.71 GiB** | 日志归档至 `evidence-archive-20261225-linux-r47\lp03-trimmed`（504 文件，0.4 MiB，`SHA256SUMS`）；删后复核 `lp03/occt-install` 指纹 `837E9695…` 不变 |
| `/opt/occtwrap/work/lc39-07`（preview.24 Linux 矩阵） | 原地删除 `negative`/`中文 日本語 publish`/`packages`/`bin`/`obj`/`http-cache`/`dotnet-home` 中可再生二进制：5,384 项，**10.36 GiB** | 写入 `/opt/occtwrap/work/lc39-07/trim-20261225.json`（逐文件 SHA-256）；完整保留 `feed`、报告、日志与扫描明细 |

**保留（必须保留或待用户确认的可选项）：** 必须保留——复用链与 AST 重放源（`w54`、`w74`、`g60`、`g81`、WSL `lp03`、`cap-l02`）、工具/依赖与迁移锁证明（`deps-20261119-02`、`dotnet-repair-20261119-01`、`targeting-pack-probe-20261119-01`、`vs-servicing-20261211-01`、`cap-20261119-03`、`third-party`、`tools`、`wrong-arch-probe-20261119-01`、`G:\proCache\ocwtools01`、`evidence-archive-20261124\w80`）、`preview.24` 候选与包（`feeds\8.0.1-preview.24-*`、`w105`/`g84`/WSL `lp39` 的不可变候选）及用户要求保留的 `feeds\8.0.1-preview.4-p70`。可选项（本次未删，待用户决定）——压缩 WSL `ext4.vhdx`（188.56 GiB → 约 33 GiB，可再省约 155 GiB，需管理员）、旧版 `feeds\8.0.1-preview.6`–`preview.23`（约 5.8 GiB）、历史 preview.18/D180 证据目录 `w96`/`g76`/`cp95-12`/`w93`/`own-20261204-*`/`race-20261204-*`（合计约 10.0 GiB）、未记明来源的 `session-scripts-20261126`（2.15 GiB）、59 个历史 `evidence-archive-*`（合计 28.89 GiB，须保留 `evidence-archive-20261124\w80`）、WSL `/opt/occtwrap/build`（468 MiB）。

### 2026-12-25 第四十六轮：8.0.1-preview.24 三平台本机矩阵通过后清理被取代的 preview.23 与中间目录

按用户 2026-11-25 的直接删除授权。核对：`8.0.1-preview.24`（D193，FULL-05）桌面 `p105`/`cp105-02`（含示例 `s105-01`、自动 UI `ui105-01`）、GLES `g84`/`c84-01` 与 Linux `lp39`/`lc39-07` 均已通过本机验证并归档至 `reports/full05-20261224/`；被取代的 preview.23 全部包均已在删除前逐文件核对 SHA-256 保留于 `feeds/8.0.1-preview.23-*`；复用链（`w54`、`w74`、`g60`、`g81`、WSL `lp03`）及当前工具锁不引用下列目录，无活动进程、无外部符号链接或目录联接。Windows 侧证据逐文件校验 SHA-256 后归档至 `evidence-archive-20261224-round46/<目录>`（各含 `manifest.json`），WSL 侧证据逐文件校验 SHA-256 后归档至 `evidence-archive-20261224-linux-r46/<目录>`（各含 `SHA256SUMS`）。Windows 侧共删除 10 个目录（删除前约 132,139 MiB，归档约 12,139 MiB）；WSL 侧共删除 7 个目录（删除前约 65,384 MiB，归档约 10,471 MiB；另删除仅运行 5 分钟即主动停止的空跑目录 `lc39-05`），WSL 发行版内已用 138.6 GiB（`ext4.vhdx` 需管理员压缩后才会在 G: 盘缩小）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\s100-01`（历史示例运行，已被 `s105-01` 取代） | 2725 个文件，3217 MiB | `evidence-archive-20261224-round46\s100-01`（316 个文件，1 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\s104-01`（preview.23 示例运行，已被 `s105-01` 取代） | 2725 个文件，3222 MiB | `evidence-archive-20261224-round46\s104-01`（316 个文件，1 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\w104`（preview.23 桌面构建 `p104`；9 包保留于 `feeds\8.0.1-preview.23-p104`） | 96415 个文件，32130 MiB | `evidence-archive-20261224-round46\w104`（3309 个文件，1604 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\g83`（preview.23 GLES 构建 `g83`；9 包保留于 `feeds\8.0.1-preview.23-gles-g83`） | 96227 个文件，31904 MiB | `evidence-archive-20261224-round46\g83`（3292 个文件，1600 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\w105-regen`（REGEN-01 首次尝试，因 264 字符触及 Windows `MAX_PATH` 失败） | 79012 个文件，22041 MiB | `evidence-archive-20261224-round46\w105-regen`（3248 个文件，200 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\r105`（REGEN-01 重生成运行；比对结果另存于 `regen-compare-p105-r105` 与 `reports/full05-20261224/`） | 95129 个文件，24803 MiB | `evidence-archive-20261224-round46\r105`（3260 个文件，862 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\cp104-01`（preview.23 桌面矩阵，已被 `cp105-02` 取代） | 20649 个文件，6125 MiB | `evidence-archive-20261224-round46\cp104-01`（17517 个文件，3657 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\c83-02`（preview.23 GLES 矩阵，已被 `c84-01` 取代） | 20583 个文件，6179 MiB | `evidence-archive-20261224-round46\c83-02`（17439 个文件，3689 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\cp105-01`（preview.24 桌面首跑，225 项 `View*` 前提正则失败，由 `cp105-02` 复验通过） | 11027 个文件，2519 MiB | `evidence-archive-20261224-round46\cp105-01`（8530 个文件，526 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\contract-compare-p105-lp39`（跨 OS 路径排序修复前的首次比对失败；已由 `-02` 取代） | 1 个文件，0 MiB | `evidence-archive-20261224-round46\contract-compare-p105-lp39`（1 个文件，0 MiB） |
| `/opt/occtwrap/work/lp38`（preview.23 Linux 构建；9 包核对保留于 `feeds\8.0.1-preview.23-linux-lp38`） | 96104 个文件，32195 MiB | `evidence-archive-20261224-linux-r46\lp38`（3293 个文件，1455 MiB） |
| `/opt/occtwrap/work/lc38-02`（preview.23 Linux 矩阵，已被 `lc39-07` 取代） | 21135 个文件，12045 MiB | `evidence-archive-20261224-linux-r46\lc38-02`（3839 个文件，7246 MiB） |
| `/opt/occtwrap/work/lc39-01`（preview.24 Linux 首跑，`CoverageRuleCases` 适配已类型化迭代器） | 1856 个文件，2349 MiB | `evidence-archive-20261224-linux-r46\lc39-01`（101 个文件，300 MiB） |
| `/opt/occtwrap/work/lc39-02`（preview.24 Linux 第 2 跑，233 项 `View*` 前提正则） | 10991 个文件，4217 MiB | `evidence-archive-20261224-linux-r46\lc39-02`（194 个文件，426 MiB） |
| `/opt/occtwrap/work/lc39-03`（preview.24 Linux 第 3 跑，`GeomFill_LocFunction::DN` 越界写入） | 12110 个文件，4182 MiB | `evidence-archive-20261224-linux-r46\lc39-03`（191 个文件，309 MiB） |
| `/opt/occtwrap/work/lc39-04`（preview.24 Linux 第 4 跑，Xwayland `MaxClients` 耗尽） | 11092 个文件，4217 MiB | `evidence-archive-20261224-linux-r46\lc39-04`（194 个文件，426 MiB） |
| `/opt/occtwrap/work/lc39-06`（preview.24 Linux 第 6 跑，`BVH_BuildThread.Run` 未 `Wait` 即释放） | 11894 个文件，4179 MiB | `evidence-archive-20261224-linux-r46\lc39-06`（191 个文件，309 MiB） |

保留：`w54`、`w74`、`g60`、`g81`（复用链），当前 `8.0.1-preview.24` 候选与验证目录 `w105`、`g84`、`cp105-02`、`c84-01`、`s105-01`、`ui105-01`、`contract-compare-p105-lp39-02`、`regen-compare-p105-r105`、`feeds\*`，以及 WSL 中的 `lp03`、`cap-l02`、`lp39`、`lc39-07`。

### 2026-12-23 第四十五轮：c83-02 通过后清理被取代的 GLES c81-01 与 g81 构建中间产物

按用户 2026-11-25 的直接删除授权及 2026-12-23 的空间清理提醒。核对：preview.23 的 GLES 矩阵 `c83-02` 已通过并归档，取代 preview.22 的 `c81-01`；`g81` 为 GLES 最新全量解析 AST 重放来源（`g83` 重放它），因此仅修剪 `g81` 的构建中间产物（`native-build`、`managed`、`generated`、`packaging`、`contract-tool`、`dotnet-home`、`temp`），完整保留 `bindings`、`occt-install`、`occt-build`、`feed`、`reports/runs/g81` 与作者源码（与桌面 `w74` 一致）。删除前核对无活动进程、无符号链接、无 `g83`/`c83-02` 引用；`c81-01` 证据逐文件校验 SHA-256 后归档至 `evidence-archive-20261223-round45\c81-01`（`manifest.json`）。本轮释放约 14.2 GiB，G: 盘可用空间升至 **93.03 GB**。

| 目录 | 删除前 | 归档 / 保留 |
|---|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\c81-01`（preview.22 GLES 矩阵，passed；摘要另存于 `reports/full04-workflows-20261214/c81-01`；被 `c83-02` 取代） | 20330 个文件，6165 MiB | `evidence-archive-20261223-round45\c81-01`（417 个文件，1135 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\g81`（仅修剪 `native-build`/`managed`/`generated`/`packaging` 等构建中间产物） | 删除 32556 个文件，9467 MiB | 保留 `bindings`、`occt-install`、`reports/runs/g81`、`feed` 与作者源码供后续 GLES AST 重放 |

### 2026-12-23 第四十四轮：被 preview.23 取代的桌面/Linux preview.22 目录与中断的 c83-01

按用户 2026-11-25 的直接删除授权及 2026-12-23 的空间清理提醒。核对：preview.23 的桌面 `p104`/`cp104-01` 与 Linux `lp38`/`lc38-02` 均已通过本机验证并归档，取代 preview.22 的 `w103`/`cp103-01` 与 WSL `lp37`/`lc37-01`；`wf-smoke-p104`、`wf-lin2`、`wf-lin3` 为已归档试跑副本；GLES `c83-01` 因 14:15 服务重启在自包含第 514 分段被中断，已重跑为 `c83-02`。删除前逐项核对：无活动进程引用、`w104`/`cp104-01`/`g83`/`lp38`/`lc38-02` 的报告 JSON 无引用、`w103` 与 `lp37` 的 9 个 nupkg 与对应 `feeds\8.0.1-preview.22-*` 的 `SHA256SUMS` 逐文件一致、无外部符号链接或目录联接。Windows 证据逐文件校验 SHA-256 后归档至 `evidence-archive-20261223-round44/<目录>`（各含 `manifest.json`），WSL 证据逐文件校验 SHA-256 后归档至 `evidence-archive-20261223-linux-r44/<目录>`（各含 `SHA256SUMS`）。Windows 侧删除 43352 MiB（归档 3765 MiB），WSL 侧删除 46017 MiB（归档 2527 MiB），WSL 发行版内已用空间由 131 GiB 降至 86 GiB（`ext4.vhdx` 188.6 GiB 未压缩，需管理员 `diskpart`）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\w103`（preview.22 桌面构建 `p103`；包另存于 `feeds\8.0.1-preview.22-p103`，删除前核对散列；被 `p104` 取代） | 96364 个文件，32114 MiB | `evidence-archive-20261223-round44\w103`（3307 个文件，1603 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\cp103-01`（preview.22 桌面矩阵，passed；摘要另存于 `reports/full04-workflows-20261214/cp103-01`；被 `cp104-01` 取代） | 20395 个文件，6111 MiB | `evidence-archive-20261223-round44\cp103-01`（424 个文件，1136 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\wf-smoke-p104`（p104 第 13 步冒烟；摘要另存于 `smoke-16/desktop`） | 10807 个文件，1944 MiB | `evidence-archive-20261223-round44\wf-smoke-p104`（136 个文件，17 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\c83-01`（preview.23 GLES 矩阵，14:15 服务重启中断于自包含第 514 分段；重跑为 `c83-02`） | 18247 个文件，3183 MiB | `evidence-archive-20261223-round44\c83-01`（190 个文件，1009 MiB） |
| `/opt/occtwrap/work/lp37`（preview.22 Linux 构建；包另存于 `feeds\8.0.1-preview.22-linux-lp37`，删除前核对散列；被 `lp38` 取代） | 96195 个文件，32184 MiB | `evidence-archive-20261223-linux-r44\lp37`（3290 个文件，1454 MiB） |
| `/opt/occtwrap/work/lc37-01`（preview.22 Linux 矩阵，passed；摘要另存于 `reports/full04-workflows-20261214/lc37-01`；被 `lc38-02` 取代） | 20916 个文件，12025 MiB | `evidence-archive-20261223-linux-r44\lc37-01`（430 个文件，1054 MiB） |
| `/opt/occtwrap/work/wf-lin2`（preview.23 Linux 试跑；结果另存于 `smoke-16/linux`） | 8412 个文件，881 MiB | `evidence-archive-20261223-linux-r44\wf-lin2`（15 个文件，7 MiB） |
| `/opt/occtwrap/work/wf-lin3`（preview.23 Linux 试跑；结果另存于 `smoke-16/linux`） | 8967 个文件，927 MiB | `evidence-archive-20261223-linux-r44\wf-lin3`（15 个文件，12 MiB） |

保留：`w54`、`w74`、`g60`、`w104`、`cp104-01`、`s104-01`、`g83`、`c83-02`（运行中）、`g81` 与 `c81-01`（待 `c83-02` 通过后清理），以及 WSL 中的 `lp03`、`lp38`、`lc38-02`。

### 2026-12-23 第四十三轮：中断的 g82 与 WSL lc38-01，以及 preview.22/23 试跑目录

按用户 2026-11-25 的直接删除授权。核对：2026-12-17 03:09 前后会话/主机中断导致 GLES `g82`（停在原生编译 `[29/63]` / `STEP_wrap.cxx.obj`）与 WSL `lc38-01`（停在依赖框架扫描约第 215k 目标）未完成；桌面 `p104` 已打包完成（9 包已核对散列并复制至 `feeds/8.0.1-preview.23-p104`）；其余四个目录为已归档的 smoke-14/15/16 试跑副本。删除前核对：无活动进程引用，无目录联接或符号链接，且当前工具锁、复用链（`w54`、`w74`、`g60`、`g81`、`lp03`）均不引用这些目录。Windows 目录的日志、报告与绑定 JSON 逐文件校验 SHA-256 后归档至 `evidence-archive-20261223-round43/<目录>`（各含 `manifest.json`），WSL `lc38-01` 中断现场（控制台/矩阵日志、GC 压力与具名用例结果、扫描进度摘要）校验 `SHA256SUMS` 后归档至 `evidence-archive-20261223-linux-r43/lc38-01`。Windows 侧删除约 36.1 GiB，删除后 G: 可用空间从 58.67 GB 升至 90.95 GB；WSL 删除约 4.1 GiB（vhdx 未压缩）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\g82`（preview.23 GLES 构建，2026-12-17 02:30 编译 `STEP_wrap.cxx.obj` 时中断；由 `g83` 重跑） | 95000 个文件，27529 MiB | `evidence-archive-20261223-round43\g82`（7363 个文件，690 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\wf-smoke-14`（第九批冒烟，p104 打包后已可清理；另存 `smoke-14/`） | 2126 个文件，1491 MiB | `evidence-archive-20261223-round43\wf-smoke-14`（336 个文件，4 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\wf-r-gles`（smoke-15 GLES 试跑；另存 `smoke-15/`） | 1735 个文件，1515 MiB | `evidence-archive-20261223-round43\wf-r-gles`（64 个文件，8 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\wf-r-linux`（smoke-15 Linux 试跑；另存 `smoke-15/`） | 1929 个文件，3076 MiB | `evidence-archive-20261223-round43\wf-r-linux`（373 个文件，2 MiB） |
| `G:\proCache\OCCT.CSharp.Wrapper\wf23-linux`（smoke-16 preview.23 Linux 试跑；另存 `smoke-16/`） | 1939 个文件，3347 MiB | `evidence-archive-20261223-round43\wf23-linux`（390 个文件，27 MiB） |
| `/opt/occtwrap/work/lc38-01`（preview.23 Linux 矩阵，2026-12-17 03:09 依赖框架扫描中断；由 `lc38-02` 重跑） | 约 4.1 GiB（7225 个扫描文件） | `evidence-archive-20261223-linux-r43\lc38-01`（`SHA256SUMS` 校验通过） |

保留：`w54`、`w74`、`g60`、`g81`、`w103`、`cp103-01`、`c81-01`、`w104`（p104 打包产物）、`s104-01`、`g83`（新 GLES 构建），以及 WSL 中的 `lp03`、`lp37`、`lc37-01`、`lp38`、`wf-lin2`、`wf-lin3`。

### 2026-12-17 第四十二轮：被 preview.22 取代的 Linux lp36 与 lc36-05，以及三个试跑目录

按用户 2026-11-25 的直接删除授权。核对：preview.22 的 Linux 矩阵 lc37-01 已通过（仅本机），取代 lc36-05；lp37、lp38 与 lc37-01 的运行 JSON 中没有引用这些目录，也没有指向它们的符号链接；没有进程使用它们；lp36 的 9 个包删除前与 `feeds/8.0.1-preview.21-linux-lp36/SHA256SUMS` 逐个核对。证据逐文件校验 SHA-256 后归档到 `evidence-archive-20261217-linux-r42`（每个目录一个 `SHA256SUMS`）。合计删除 48351 MiB，WSL 发行版内已用空间从 167 GiB 降到 120 GiB；G: 上的 vhdx 要压缩后才会变小，压缩需用户批准管理员权限，未执行。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp36`（preview.21 Linux 构建（D187）；包另存于 feeds/8.0.1-preview.21-linux-lp36（删除前核对散列）；被 lp37 取代） | 96046 个文件，32426 MiB | 3290 个文件，1456 MiB |
| `/opt/occtwrap/work/lc36-05`（preview.21 Linux 矩阵（lp36，扫描 schema 18），passed；摘要另存于 reports/full04-workflows-20261214/lc36-05；被 lc37-01 取代） | 20692 个文件，12091 MiB | 14259 个文件，752 MiB |
| `/opt/occtwrap/work/wf-lin1`（在 lp37 上重跑第 13 步全部目标（lall）的试跑；结果另存于 smoke-15/linux） | 8660 个文件，914 MiB | 8275 个文件，39 MiB |
| `/opt/occtwrap/work/ls01`（带 WSLg 显示的视图场景试跑；结果另存于 smoke-linux-display） | 2893 个文件，2893 MiB | 1763 个文件，64 MiB |
| `/opt/occtwrap/work/ldisp02`（重跑 lc36-05 中因没有显示而失败的目标；结果另存于 smoke-linux-display） | 2604 个文件，27 MiB | 2604 个文件，23 MiB |

保留：WSL 的 lp37、lc37-01（preview.22 当前证据）、lp38、lp03（OCCT 安装来源）、wf-lin2 与 wf-lin3（preview.23 的试跑）。

### 2026-12-16 第四十一轮：第 13 步全量重跑与第九批的编译检查

按用户 2026-11-25 的直接删除授权。核对：只是试跑与编译检查，运行中的矩阵和构建不使用它们；没有进程的命令行引用这些目录；没有目录联接或符号链接；归档逐文件校验 SHA-256。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `wf-smoke-13`（第 13 步的全量重跑） | 10471 个文件，1519 MiB | `reports/full04-workflows-20261214/smoke-13/` |
| `t103`（单独运行一个目标的试验） | 8 个文件，7 MiB | `reports/full04-workflows-20261214/smoke-13/t103.tar.gz` |
| `wf-c-gles`（消费者源码在 GLES g81 包上的编译检查） | 1667 个文件，1494 MiB | `reports/full04-workflows-20261214/smoke-13/publish-gles.log` |
| `wf-c-linux`（消费者源码在 Linux lp37 包上的编译检查） | 1563 个文件，3071 MiB | `reports/full04-workflows-20261214/smoke-13/publish-linux.log` |
| `wf-c9-d`（加入第九批后的合并编译检查，桌面包） | 1147 个文件，820 MiB | `reports/full04-workflows-20261214/smoke-14/joint-compile-d.txt` |
| `wf-c9-g`（同上，GLES 包） | 1171 个文件，827 MiB | `reports/full04-workflows-20261214/smoke-14/joint-compile-g.txt` |
| `wf-c9-l`（同上，Linux 包） | 931 个文件，1360 MiB | `reports/full04-workflows-20261214/smoke-14/joint-compile-l.txt` |

合计 9098 MiB，删除后 G: 剩 94 GB。同日 20:43 另删 `wf-r-gles`、`wf-r-linux` 与 WSL 的 `rtest1`（新用例在 GLES、Linux 包上的编译与试跑；结果与源码在 `smoke-14/cases/`，没有单独计大小）。保留 `wf-smoke-14`（第九批冒烟，已归档），到 preview.23 的桌面包打包为止。

### 2026-12-16 第四十轮：第七、八批的冒烟与编译检查

按用户 2026-11-25 的直接删除授权。核对：这些目录只是第 13 步第七、八批（schema 20）的试跑与编译检查，运行中的矩阵不使用它们；没有进程引用，没有目录联接或符号链接；归档逐文件校验 SHA-256。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `wf-smoke-10`（第七批最早的四轮试跑） | 1902 个文件，1487 MiB | `reports/full04-workflows-20261214/smoke-10/` |
| `wf-smoke-11`（第七批冒烟） | 3140 个文件，1492 MiB | `reports/full04-workflows-20261214/smoke-11/` |
| `wf-smoke-12`（第八批冒烟） | 1896 个文件，1487 MiB | `reports/full04-workflows-20261214/smoke-12/` |
| `wf-c-gles`（消费者源码在 GLES g81 包上的编译检查） | 1669 个文件，1494 MiB | `reports/full04-workflows-20261214/smoke-12/publish-gles.log` |
| `wf-c-linux`（消费者源码在 Linux lp37 包上的编译检查） | 1565 个文件，3071 MiB | `reports/full04-workflows-20261214/smoke-12/publish-linux.log` |
| `wf-probe`（单独试验调用方式的小程序） | 546 个文件，654 MiB | `reports/full04-workflows-20261214/smoke-12/probe/` |
| `wf-c9-d`（schema 20 消费者在 preview.22 包上的合并编译检查） | 1147 个文件，822 MiB | `reports/full04-workflows-20261214/smoke-12/joint-compile-d.txt` |
| `wf-c9-g`（schema 20 消费者在 preview.22 包上的合并编译检查） | 1162 个文件，827 MiB | `reports/full04-workflows-20261214/smoke-12/joint-compile-g.txt` |
| `wf-c9-l`（schema 20 消费者在 preview.22 包上的合并编译检查） | 922 个文件，1361 MiB | `reports/full04-workflows-20261214/smoke-12/joint-compile-l.txt` |

第一部分删除后 G: 剩 63 GB。

第二部分（同日 18:18 至 18:27）：preview.22 的桌面矩阵 cp103-01 与 GLES 矩阵 c81-01 通过后，被取代的 preview.21 构建副本与矩阵。核对：四个作业都已结束；删除前没有单独检查进程引用，删除时没有文件因被占用而失败；没有目录联接或符号链接；构建副本的包与 feeds 中的副本逐文件核对 SHA-256；日志、报告与清单归档到 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261216-round40\<目录>`，逐文件核对后才删除。第一次运行在只读的扫描阶段失败（`feeds` 的 SHA256SUMS 用两个空格分隔，脚本只认 ` *`），没有删除任何文件；改正解析后重跑完成。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w101`（p102 工作副本：preview.21 桌面构建；包另存于 feeds/8.0.1-preview.21-p102；被 p103 取代） | 96359 个文件，32113 MiB | 3294 个文件，1603 MiB |
| `g80`（preview.21 GLES 构建；包另存于 feeds/8.0.1-preview.21-gles-g80；被 g81 取代） | 96153 个文件，31883 MiB | 3277 个文件，1599 MiB |
| `cp102-06`（preview.21 桌面矩阵（p102，扫描 schema 18），passed；摘要另存于 reports/full04-workflows-20261214；被 cp103-01 取代） | 20302 个文件，6103 MiB | 14603 个文件，838 MiB |
| `c80-06`（preview.21 GLES 矩阵（g80，扫描 schema 18），passed；摘要另存于 reports/full04-workflows-20261214；被 c81-01 取代） | 20257 个文件，6157 MiB | 14567 个文件，836 MiB |

保留：WSL 的 lc36-05 与 lp36，到 preview.22 的 Linux 矩阵 lc37-01 通过为止。两部分合计删除约 87 GiB；删除后 G: 剩 125 GB（GLES g82 正在构建）。

### 2026-12-16 第三十九轮：schema 19 的冒烟、preview.21 的首轮矩阵与离线试生成副本

按用户 2026-11-25 的直接删除授权。核对：三个冒烟目录与离线试生成只是试跑；cp102-03、c80-03、lc36-02（扫描 schema 15）已由同一套包上通过的 cp102-06、c80-06、lc36-05（schema 18）取代。没有进程引用，没有目录联接或符号链接；归档逐文件核对 SHA-256，全部一致（`consumers-preview21-20261213` 的 12、12、11 个直接记录的文件，`full04-workflows-20261214` 的 154 个，lc36-05 的 23 个）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `wf-smoke-07`（第四批准备中的试跑） | 1678 个文件，1483 MiB | `reports/full04-workflows-20261214/smoke-07/` |
| `wf-smoke-08`（第四批冒烟） | 2372 个文件，1489 MiB | `reports/full04-workflows-20261214/smoke-08/` |
| `wf-smoke-09`（第五批冒烟） | 2878 个文件，1494 MiB | `reports/full04-workflows-20261214/smoke-09/` |
| `lc36-05-matrix`（WSL 中 lc36-05 的部分复制件，用于分类） | 152 个文件，708 MiB | `reports/full04-workflows-20261214/lc36-05/` |
| `cp102-03`（preview.21 桌面矩阵，扫描 schema 15，通过） | 20223 个文件，6100 MiB | `reports/consumers-preview21-20261213/cp102-03/` |
| `c80-03`（preview.21 GLES 矩阵，扫描 schema 15，通过） | 20170 个文件，6155 MiB | `reports/consumers-preview21-20261213/c80-03/` |
| `gen22`（D189 的离线试生成副本，08:44 删除） | 约 20 GB，未单独计数 | `reports/d189-returned-objects-20261216/` |
| WSL `/opt/occtwrap/work/lc36-02`（preview.21 Linux 矩阵，扫描 schema 15，通过） | 20624 个文件，12088 MiB | `reports/consumers-preview21-20261213/lc36-02/` |

保留：cp102-06、c80-06 与 WSL 的 lc36-05（当前矩阵，preview.22 的矩阵通过前保留）；w101、g80、WSL 的 lp36（preview.21 的构建副本，同上）。删除后 G: 剩 81 GB；WSL 发行版已用 91 GiB，磁盘文件要压缩才会变小，需用户批准管理员操作，未执行。

### 2026-12-16 第三十八轮：被 schema 18 取代的矩阵、最后一次冒烟与 WSL 崩溃转储

按用户 2026-11-25 的直接删除授权。核对：cp102-05、c80-05（schema 17）已由通过的 cp102-06、c80-06（schema 18，同一套包）取代；lc36-04 超时失败，由 lc36-05 重跑；wf-smoke-06 只是试跑。没有进程引用，没有目录联接或符号链接；归档逐文件核对 SHA-256（26、26、18 个文件与 smoke-06 的 14 个，全部一致）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp102-05`（preview.21 桌面矩阵，扫描 schema 17，通过） | 20284 个文件，6102 MiB | `reports/full04-workflows-20261214/cp102-05/` |
| `c80-05`（preview.21 GLES 矩阵，扫描 schema 17，通过） | 20231 个文件，6157 MiB | `reports/full04-workflows-20261214/c80-05/` |
| `wf-smoke-06`（第三批冒烟） | 1683 个文件，1483 MiB | `reports/full04-workflows-20261214/smoke-06/` |
| WSL `/opt/occtwrap/work/lc36-04`（preview.21 Linux 矩阵，扫描 schema 17，超时） | 9923 个文件，4156 MiB | `reports/full04-workflows-20261214/lc36-04-timeout/`（完整扫描分段日志与失败记录） |
| `C:\Users\yoiri\AppData\Local\Temp\wsl-crashes` 的 10 个 `.dmp` | 3343 MiB | 不归档：3 个是 lc36-04 扫描子进程的崩溃转储（目标已在分段日志中），7 个是测量转储开销的 python 进程（D188 第 13 点） |

缓存根目录的 `cp102-05.*`、`c80-05.*`、`lc36-04.*` 小日志保留。删除后 G: 剩 134 GB，C: 剩 676 GB；WSL 发行版已用 90 GiB，磁盘文件要压缩才会变小，需用户批准管理员操作，未执行。

### 2026-12-15 第三十七轮：第三批工作流的冒烟

按用户 2026-11-25 的直接删除授权。核对：两个目录只是第 13 步第三批（schema 18）的试跑，结果已读完；没有进程引用，没有目录联接或符号链接。日志、PATH 记录、编译的扫描源码、工作流清单、分段结果与逐目标结果逐文件校验 SHA-256 后归档到 `reports/full04-workflows-20261214/smoke-04/`、`smoke-05/`（该报告的 SHA256SUMS；追踪记录打包为 tar.gz，逐个成员核对）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `wf-smoke-04`（第三批冒烟，不含 IVtk、草图规律与 Expr） | 1677 个文件，1487 MiB | smoke-04/ |
| `wf-smoke-05`（第三批冒烟，含 IVtk、草图规律、Expr 与按成员选面的适配器） | 1680 个文件，1487 MiB | smoke-05/ |

**暂时保留：** cp102-05（wf-smoke-06 以它的依赖框架扫描为已完成输入）与 c80-05，是当前通过的矩阵，schema 18 的新矩阵通过后再清理。

### 2026-12-15 第三十六轮：中断的 D188 矩阵、第 13 步冒烟与原型

按用户 2026-11-25 的直接删除授权。核对：cp102-04、c80-04、lc36-03 于 2026-12-14 19:44 因主机睡眠与会话注销中断（D188 第 8 点），已由 cp102-05、c80-05、lc36-04 重跑；冒烟与原型只是试跑。删除前确认没有进程引用这些目录、目录内没有目录联接或符号链接，重跑的三个工作副本中的消费者源码与作者目录逐字节相同。证据逐文件校验 SHA-256 后归档：
- 中断的矩阵：`reports/full04-workflows-20261214/interrupted-20261214/`（65 个文件与 README，约 55 MiB，SHA256SUMS）。归档内容包括控制台日志、各遍结果、依赖框架那一遍的运行归因与扫描清单、最后几个扫描分段、主机事件摘录与分类结果。
- 冒烟与原型：`reports/full04-workflows-20261214/` 的 `smoke/`、`smoke-02/`、`smoke-03/`、`harvest-proto-01/`（34 个文件，追踪记录打包为 tar.gz，逐个成员核对）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp102-04`（preview.21 桌面矩阵，扫描 schema 16，中断；重跑为 cp102-05） | 13538 个文件，3110 MiB | 见 interrupted-20261214/cp102-04 |
| `c80-04`（preview.21 GLES 矩阵，扫描 schema 16，中断；重跑为 c80-05） | 13552 个文件，3132 MiB | 见 interrupted-20261214/c80-04 |
| `wf-smoke-01`（第 13 步第一批冒烟） | 1679 个文件，1482 MiB | smoke/（日志、追踪记录） |
| `wf-smoke-02`（第二批首次冒烟，含首次编译失败日志） | 1679 个文件，1482 MiB | smoke-02/ |
| `wf-smoke-03`（第二批修正后冒烟） | 未单独统计（与 wf-smoke-02 同样的构建与包缓存） | smoke-03/ |
| `harvest-proto-01`（第 13 步之前的工作流原型） | 707 个文件，753 MiB | harvest-proto-01/（源码、运行日志、PATH） |

WSL：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc36-03`（preview.21 Linux 矩阵，中断；重跑为 lc36-04） | 4897 个文件，4091 MiB | 见 interrupted-20261214/lc36-03 |

`/opt/occtwrap/work/lc36-03.prepare.log` 与缓存根目录的 `lc36-03.*` 小日志保留。删除后 WSL 发行版已用 90 GiB；WSL 磁盘文件要压缩才会变小，需用户批准管理员操作，未执行。

### 2026-12-14 第三十五轮：被 preview.21 取代的 Linux lp34 与 lc34-02

按用户 2026-11-25 的直接删除授权。核对：preview.21 的 Linux lc36-02 已本机通过（D187 第 10 点），取代 preview.20 的 lc34-02；lp36 复用的是 lp03 的 OCCT 安装，lp36 与 lc36-02 的运行 JSON 中没有引用 lp34，也没有指向它的符号链接；lp34 的 9 个包删除前与 `feeds/8.0.1-preview.20-linux-lp34/SHA256SUMS` 逐个核对；没有进程使用这两个目录。证据（顶层文件、报告中除二进制、包、发布输出与缓存外的文件、扫描明细与日志）逐文件校验 SHA-256 后归档到 `evidence-archive-20261214-linux-r35`（每个目录一个 `SHA256SUMS`）。合计删除 44386 MiB，WSL 发行版内已用空间从 129 GiB 降到 86 GiB；G: 上的 vhdx 要压缩后才会变小，压缩需用户批准管理员权限，未执行。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp34`（preview.20 Linux 构建（D186）；包另存于 feeds/8.0.1-preview.20-linux-lp34（删除前核对哈希）；被 lp36 取代） | 95939 个文件，32410 MiB | 3248 个文件，1455 MiB |
| `/opt/occtwrap/work/lc34-02`（preview.20 Linux 矩阵（lp34），passed；摘要另存于 reports/consumers-preview20-20261212/lc34-02；被 lc36-02 取代） | 20587 个文件，11976 MiB | 14158 个文件，646 MiB |

保留：WSL 的 lp36、lc36-02（preview.21 当前证据）与 lp03（OCCT 安装来源）。

### 2026-12-14 第三十四轮：被 preview.21 取代的 preview.20 构建与矩阵；断电中断的 lc36-01

按用户 2026-11-25 的直接删除授权。核对：preview.21 的桌面 cp102-03、GLES c80-03 已本机通过，取代 preview.20 的 cp100-01、c78-01；w101、g80、cp102-03、c80-03 的 JSON 中没有引用这四个目录；目录内没有目录联接；preview.20 的两套包仍在 `feeds/8.0.1-preview.20-p100`、`feeds/8.0.1-preview.20-gles-g78`（各 9 个）；没有进程使用它们。证据逐文件校验 SHA-256 后归档到 `evidence-archive-20261213-round34`（构建：运行报告与绑定 JSON；矩阵：除包、发布输出、缓存外的报告；大于 2 MB 的 gzip，`manifest.json` 记原文件散列）。删除后 G: 剩 165 GiB。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w99`（p100 工作副本：preview.20 桌面构建；包另存于 feeds/8.0.1-preview.20-p100；被 p102 取代） | 96249 个文件，32089 MiB | 7391 个文件，768 MiB |
| `g78`（preview.20 GLES 构建；包另存于 feeds/8.0.1-preview.20-gles-g78；被 g80 取代） | 96047 个文件，31864 MiB | 7346 个文件，761 MiB |
| `cp100-01`（preview.20 桌面矩阵（p100），passed；摘要另存于 reports/consumers-preview20-20261212；被 cp102-03 取代） | 20205 个文件，6097 MiB | 14100 个文件，132 MiB |
| `c78-01`（preview.20 GLES 矩阵（g78），passed；摘要另存于 reports/consumers-preview20-20261212；被 c80-03 取代） | 20135 个文件，6151 MiB | 14041 个文件，132 MiB |

WSL（归档在 `reports/typed-gaps-20261212/lc36-01-interrupted/`，`lc36-01-interrupted.SHA256SUMS`）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc36-01`（preview.21 Linux 矩阵，2026-12-13 23:39 主机断电时中断，D187 第 10 点；重跑为 lc36-02） | 10570 个文件，4130 MiB | 日志、中间结果、扫描清单、最后 5 个分段、日志摘录，2.2 MiB |

保留：Linux 的 lp34 与 lc34-02，到 lc36-02 通过后再清理（现用作 Linux 对照）。WSL 磁盘文件不会因此变小，压缩需用户批准的管理员操作，未执行。

### 2026-12-13 第三十三轮：被主机睡眠打断的 preview.21 矩阵与停止的重跑

按用户 2026-11-25 的直接删除授权。核对：cp102-01、c80-01 的失败原因是主机睡眠（D187 第 10 点），不是封装器缺陷，已由 cp102-03、c80-03 重跑；cp102-02、c80-02 是为了改用修正后的扫描代码而停止的重跑。删除前确认没有进程引用这四个目录、目录内没有目录联接。证据逐文件校验 SHA-256 后归档到 `reports/typed-gaps-20261212/matrix-sleep-20261213/`（110 个文件，5.3 MiB，`matrix-sleep-20261213.SHA256SUMS`），含 Windows 电源事件摘录与 `summary.json`。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp102-01`（桌面 preview.21 矩阵（p102），失败：主机 11:27–12:57 睡眠，扫描的 8 个工作线程都以 "outside a target" 结束） | 10910 个文件，2444 MiB | 结果 JSON、日志、睡眠时正在运行的 8 个扫描分段 |
| `c80-01`（GLES preview.21 矩阵（g80），同一次睡眠失败（7 个工作线程）） | 10915 个文件，2461 MiB | 结果 JSON、日志、睡眠前一分钟内写过的 8 个扫描分段（7 个仍在运行） |
| `cp102-02`（cp102-01 的重跑（旧扫描代码），5 分钟后停止，改用含挂起修正的 cp102-03） | 2773 个文件，2361 MiB | 控制台日志与准备文件 |
| `c80-02`（c80-01 的重跑，同理停止（改为 c80-03）） | 2725 个文件，2376 MiB | 控制台日志与准备文件 |

删除后 G: 剩 106 GiB。

### 2026-12-12 第三十二轮：D187 的模板实例试跑、离线生成与托管编译试跑

按用户 2026-11-25 的直接删除授权。核对：三个 probe 目录都只是 `probe_trial.py` 的试跑输出（D187 第 2 点），全部文件已复制到 `reports/typed-gaps-20261212/`，逐文件 SHA-256 与原目录一致（`d187-probe-01.SHA256SUMS` 至 `d187-probe-03.SHA256SUMS`）；没有进程或配置引用它们。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `d187-probe-01`（第一次试跑：隐式实例的特化在 `ClassTemplateDecl` 内，IntPolyh 三种未进入索引；首次失败证据） | 47 个文件，9 MiB | 47 个文件，9 MiB |
| `d187-probe-02`（修正后的试跑：8 个实例全部进入索引） | 17 个文件，1 MiB | 17 个文件，1 MiB |
| `d187-probe-03`（最终源码复查 IntPolyh 三种与一种 `NCollection_Shared`：只排除 `Dump`） | 23 个文件，4 MiB | 23 个文件，4 MiB |
| `gen21`（D187 离线生成试跑：p100 的 `bindings` 复制改路径后只运行 `emit`，加 Foundation、Draw 的 SWIG；结论已写入 D187 第 7 点） | 57290 个文件，20739 MiB | 结果摘要、日志、9 个生成 C# 文件、`kept-references.json`、比较结果，17 个文件，0.5 MiB（`reports/typed-gaps-20261212/gen21/`，`gen21.SHA256SUMS`） |
| `mt22h`（p100 C# 换入 gen21 的 Foundation、Draw 后编译消费者的试跑，0 错误） | 16589 个文件，1761 MiB | 构建日志 `mt22h-01.log`（同上） |
| G 盘根目录的 `gen21.emit*.log`（5 个）、`gen21.cmp-fields.json` | 6 个文件，3 MiB | 日志原样、比较结果压缩为 `gen21.cmp-fields.json.gz` |
| `gen21.prepare.log` | 1 个文件，49 字节 | **未归档**：与其他日志一并删除时漏掉；只是工作副本准备的输出 |

删除 gen21 前先用 `rmdir` 去掉指向 w99 `occt-build` 的目录联接（试跑时建立），w99 该目录删除前后都是 22 项。

同一轮（2026-12-13），lp35 失败后（D187 第 9 点）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w100`（p101：第一次桌面 preview.21 构建，生成阶段停止，未产生包） | 76621 个文件，21742 MiB | 准备日志、运行目录小文件 30 个（`stopped-p101-g79/`）；4 个大于 2 MB 的运行输入副本只记散列 |
| `g79`（第一次 GLES preview.21 构建，同上停止） | 73076 个文件，21316 MiB | 同上 |
| WSL `/opt/occtwrap/work/lp35`（第一次 Linux preview.21 构建，原生编译失败；首次失败证据） | 94840 个文件，28714 MiB | 运行报告、`native-build.log`、`alias-instances.json` 等 21 个文件，3 MiB（`lp35-failed/`，大文件 gzip，按原文件核对散列） |
| G 盘 `lp35.wsl.log`、`lp35.cache-limit.log` | 2 个文件 | 原样归档到 `lp35-failed/` |
| `d187-probe-04`、`d187-probe-05`（修正后的真实 Clang 复查） | 243 个文件，184 MiB | 全部归档，probe-05 的 44 个 AST 转储（约 185 MB）只记散列 |

WSL 磁盘文件不会因此变小，压缩需用户批准的管理员操作，未执行。

### 2026-12-12 第三十一轮：被 preview.20 取代的 GLES 与 Linux 运行

按用户 2026-11-25 的直接删除授权。核对：preview.20 的 GLES c78-01、Linux lc34-02 已本机通过，取代 preview.18 的 c76-03 与 lc32-01 至 lc32-04；lc34-01 的失败原因已记录（D186 第 9 点）；lp34 复用的是 lp03，不引用 lp32；lp32 的 9 个包删除前与 `feeds/8.0.1-preview.18-linux-lp32/SHA256SUMS` 逐个核对；没有进程或当前锁引用这些目录。证据逐文件校验 SHA-256 后归档：Windows 到 `evidence-archive-20261212-round31`（6222 MiB），WSL 到 `evidence-archive-20261212-linux-r31`（78374 MiB）。WSL 发行版内已用空间从 162 GiB 降到 86 GiB；G: 上的 vhdx 要压缩后才会变小，压缩需用户批准管理员权限。保留：w93、w96、g76、cp95-12（对比基准），WSL 的 lp03（lp34 的 OCCT 安装来源）与 cap-l02。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `c76-03`（preview.18 GLES 累计矩阵（第十八批，g76），passed；被 preview.20 的 c78-01 取代） | 13266 个文件，6027 MiB | 7611 个文件，762 MiB |
| `d186a`（D186 GLES 离线生成尝试，因 g60 索引没有流证据而失败（GLES 改由实际构建 g78 检查）） | 4 个文件，195 MiB | 1 个文件，0 MiB |
| `lp32`（preview.18 Linux 构建（D181）；包另存于 feeds/8.0.1-preview.18-linux-lp32（删除前核对哈希）；含 D186 离线检查的诊断 d186a–c） | 96022 个文件，33720 MiB | 3251 个文件，1454 MiB |
| `lp33`（preview.19 Linux 构建，人工停止（ABORTED.txt，被 D186 取代）） | 51635 个文件，1420 MiB | 27 个文件，50 MiB |
| `lc32-01`（preview.18 Linux 消费矩阵（lp32，D181），passed；被 lc34-02 取代） | 13129 个文件，11685 MiB | 6725 个文件，430 MiB |
| `lc32-02`（FULL-04 第十七批 Linux 首次矩阵（lp32），failed；被 lc32-03 修正） | 5617 个文件，4077 MiB | 3382 个文件，373 MiB |
| `lc32-03`（FULL-04 第十七批 Linux 最终矩阵（lp32），passed；被 lc32-04 取代） | 13089 个文件，11708 MiB | 6685 个文件，453 MiB |
| `lc32-04`（FULL-04 第十八批 Linux 累计矩阵（lp32），passed；被 preview.20 的 lc34-02 取代） | 13736 个文件，11719 MiB | 7332 个文件，463 MiB |
| `lc34-01`（preview.20 Linux 首次矩阵（lp34），failed（LDOM 用例未跟上 D186）；被 lc34-02 取代） | 2442 个文件，4045 MiB | 182 个文件，295 MiB |

### 2026-12-12 第三十轮：被 preview.20 取代的矩阵、w98 与试跑副本

按用户 2026-11-25 的直接删除授权。核对：preview.20 的桌面矩阵 cp100-01 已本机通过，取代 preview.18 的 cp97-04、cp97-06 和 preview.19 的 cp99-01；w98 的 9 个包删除前与 `feeds/8.0.1-preview.19-p99/SHA256SUMS` 逐个核对；p100 复用的是 w54、g78 复用的是 g60，都不引用 w98；试跑副本的结果已在 `reports/full04-schema14-trial-20261211`、`reports/kept-references-20261211`、`reports/collecting-20261212`、`reports/full04-schema15-trial-20261212`，UI 截图在 `reports/samples-20261212/ui-trials`；没有进程或当前锁引用这些目录。证据逐文件校验 SHA-256 后归档到 `evidence-archive-20261212-round30`。合计 48965 MiB，删除后 G: 剩 176 GiB。保留：w93、w96、g76、cp95-12（对比基准）；c76-03 等 preview.20 的 GLES 矩阵 c78-01 通过后再处理。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp97-06`（preview.18 桌面矩阵（第十九批扫描，p97），failed（IGESGeom_ToolBSplineCurve.ReadOwnParams 单独复现规则）；被 preview.20 的 cp100-01 取代） | 10790 个文件，3050 MiB | 7715 个文件，643 MiB |
| `cp97-04`（preview.18 桌面累计矩阵（第十八批，p97），passed；被 preview.20 的 cp100-01 取代） | 13295 个文件，5972 MiB | 7631 个文件，764 MiB |
| `cp99-01`（preview.19 桌面矩阵（p99），failed（D186 求值函数被回收）；摘要另存于 reports/kept-references-20261211/cp99-01；被 cp100-01 取代） | 2488 个文件，2351 MiB | 29 个文件，372 MiB |
| `w98`（p99 工作副本：preview.19 桌面构建（被 D186 取代）；包另存于 feeds/8.0.1-preview.19-p99） | 96243 个文件，32085 MiB | 3253 个文件，1601 MiB |
| `cc17-01`（schema 13/14 扫描试跑副本（preview.18 的包）；结果在 reports/full04-schema14-trial-20261211） | 17338 个文件，1878 MiB | 34 个文件，0 MiB |
| `cc19-01`（D186 试跑副本（preview.19 的包，a1）；结果在 reports/kept-references-20261211/trial-a1） | 7063 个文件，853 MiB | 9 个文件，0 MiB |
| `cc19-02`（schema 15 第 12 步试跑副本（b1、b3）；结果在 reports/full04-schema15-trial-20261212） | 16070 个文件，550 MiB | 12 个文件，0 MiB |
| `cc19-03`（GC 压力与第 12 步试跑副本（gc1–gc2、b2）；结果在 reports/collecting-20261212 与 reports/full04-schema15-trial-20261212） | 8239 个文件，393 MiB | 8 个文件，0 MiB |
| `mt21`（preview.20 桌面真实 C# 提前编译检查（0 错误）；结果记入 project-state） | 16581 个文件，1760 MiB | 3 个文件，0 MiB |
| `ui100-01`（查看器 UI 检查（pwsh 7 误用），空目录） | 0 个文件，0 MiB | 0 个文件，0 MiB |
| `ui100-02`（查看器 UI 检查，空窗口截图白色（显示器休眠）；截图在 reports/samples-20261212/ui-trials） | 6 个文件，24 MiB | 3 个文件，0 MiB |
| `ui100-03`（同上，改脚本后仍为白色；截图在 reports/samples-20261212/ui-trials） | 6 个文件，24 MiB | 3 个文件，0 MiB |
| `ui100-04`（查看器 UI 检查 9 项通过；截图与 observations.json 在 reports/samples-20261212/ui-trials） | 12 个文件，25 MiB | 9 个文件，0 MiB |

### 2026-12-12 第二十九轮：preview.19 示例试跑与 D186 的离线生成、试编译

按用户 2026-11-25 的直接删除授权。核对：s99-01 的顶层日志已在 `reports/samples-20261211/s99-01`；gen20、mt20 的脚本和比较结果在 `reports/kept-references-20261211/emission`，ct20 的源码在 `reports/kept-references-20261211/finalizer-order`；preview.20 真实生成的 C# 已由 mt21 提前编译通过，取代 mt20；没有进程或当前锁引用这些目录。证据逐文件校验 SHA-256 后归档到 `evidence-archive-20261212-round29`。合计 26318 MiB。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `s99-01`（preview.19 示例运行（p99 的包，试跑，不是矩阵证据），passed；顶层日志另存于 reports/samples-20261211/s99-01） | 2725 个文件，3219 MiB | 38 个文件，0 MiB |
| `gen20`（D186 离线生成（桌面 179383 个成员，未核对 0）；脚本与比较结果在 reports/kept-references-20261211/emission） | 64747 个文件，21339 MiB | 3204 个文件，97 MiB |
| `mt20`（D186 托管试编译（preview.19 生成结果加新规则）；被 preview.20 真实生成结果的 mt21 检查取代） | 16586 个文件，1760 MiB | 6 个文件，0 MiB |
| `ct20`（D186 终结器顺序的编译试验；源码在 reports/kept-references-20261211/finalizer-order） | 64 个文件，0 MiB | 0 个文件，0 MiB |

补登记：`ui99-01` 至 `ui99-04`（查看器 UI 脚本在 preview.19 包上的试跑）已在本轮之前删除，删除前没有记录大小；每次的截图和 `observations.json` 先存入了 `reports/samples-20261211/ui-trials`（20 张截图，452 KiB）。

### 2026-12-11 第二十八轮：被取代的 preview.18 矩阵与停止的 w97

按用户 2026-11-25 的直接删除授权。核对：桌面 cp97-04、GLES c76-03 是同一批 preview.18 包的累计矩阵，取代更早的四个通过矩阵；cp97-02、cp97-05 的失败原因已记录（D179、D184）；没有进程或当前锁引用这些目录。证据逐文件校验 SHA-256 后归档到 `evidence-archive-20261211-round28`（1 MiB 以上的 JSON 压缩为 .gz）。合计 29385 MiB。cp97-06 留到 preview.19 的桌面矩阵对比之后再删；lc32-02 在 WSL，等 lc32-04 结束后处理。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp97-01`（preview.18 桌面消费矩阵（p97，D181），passed；被累计的 cp97-04（第十八批，同一批包）取代） | 12693 个文件，5934 MiB | 7029 个文件，726 MiB |
| `cp97-02`（FULL-04 第十七批桌面首次矩阵（p97），failed；被 cp97-03 修正） | 5697 个文件，2374 MiB | 3255 个文件，448 MiB |
| `cp97-03`（FULL-04 第十七批桌面最终矩阵（p97），passed；被 cp97-04 取代） | 12649 个文件，5962 MiB | 6985 个文件，754 MiB |
| `cp97-05`（FULL-04 第十九批桌面首次矩阵（p97），failed（StepData::HeaderProtocol，OCCT 缺陷）；证据归档） | 6308 个文件，2382 MiB | 3866 个文件，456 MiB |
| `c76-01`（preview.18 GLES 消费矩阵（g76，D181），passed；被 c76-03 取代） | 12666 个文件，5989 MiB | 7011 个文件，724 MiB |
| `c76-02`（FULL-04 第十七批 GLES 最终矩阵（g76），passed；被 c76-03 取代） | 12624 个文件，6017 MiB | 6969 个文件，752 MiB |
| `w97`（p98 工作副本：桌面 preview.19 首次构建，在工具链核对处停止（D185），没有生成或编译；被 w98/p99 取代） | 36263 个文件，727 MiB | 9 个文件，51 MiB |

### 2026-12-09 第二十七轮：被 preview.18（D181）取代的构建与矩阵，w96 与 g76 的构建中间产物

按用户 2026-11-25 的直接删除授权。核对：preview.18 三个平台的矩阵 cp97-01（桌面 p97）、c76-01（GLES g76）、lc32-01（Linux lp32）都已本机通过（D181），其扫描目标与第十六批相同并多一个用例，取代第十六批最终证据 cp96-09、c75-12、lc31-18；p96、g75、lp31 的包分别在 `feeds` 中（删除前逐个核对 nupkg 哈希与 SHA256SUMS 一致，各 9 个）。删除前没有消费程序、dotnet 或构建进程在用这些目录。Windows 归档在 `evidence-archive-20261208-round27`（1 MiB 以上的 JSON 以 gzip 保存，校验解压后的 SHA-256），Linux 归档在 `evidence-archive-20261209-linux-r27`（每个目录一个 SHA256SUMS，含扫描的 sweep/alone 记录与 trace，归档后 `sha256sum -c` 校验通过）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w95`（p96 构建目录（桌面 8.0.1-preview.17，第二十五轮已修剪；包在 feeds\8.0.1-preview.17-p96）；被 preview.18 p97 取代） | 51835 个文件，2579 MiB | 67 个文件，1600 MiB |
| `g75`（g75 构建目录（GLES 8.0.1-preview.16，第二十五轮已修剪；包在 feeds\8.0.1-preview.16-gles-g75）；被 preview.18 g76 取代） | 51800 个文件，2580 MiB | 65 个文件，1597 MiB |
| `cp96-09`（FULL-04 第十六批桌面最终矩阵（p96），passed；被 D181 的累计矩阵 cp97-01（p97，扫描目标相同 159086 并多一个用例）取代） | 12693 个文件，5934 MiB | 7031 个文件，726 MiB |
| `c75-12`（FULL-04 第十六批 GLES 最终矩阵（g75），passed；被 c76-01（g76）取代） | 12667 个文件，5989 MiB | 7014 个文件，724 MiB |
| `cp96-01`（D180 preview.17 消费矩阵（p96），passed；第二十四轮已删二进制；被 cp96-09 与 cp97-01 取代） | 2600 个文件，1201 MiB | 1262 个文件，658 MiB |
| `c75-01`（preview.16 GLES 消费矩阵（g75），passed；第二十四轮已删二进制；被 c76-01 取代） | 2395 个文件，1136 MiB | 1036 个文件，591 MiB |
| `/opt/occtwrap/work/lp31`（preview.16 Linux 构建（lp31），包在 feeds\8.0.1-preview.16-linux-lp31（删除前哈希与之一致）；被 preview.18 lp32 取代） | 95895 个文件，32342 MiB | 3248 个文件，1454 MiB |
| `/opt/occtwrap/work/lc31-18`（FULL-04 第十六批 Linux 最终矩阵（lp31），passed；被 D181 的累计矩阵 lc32-01（lp32，扫描目标相同 160069 并多一个用例）取代） | 13131 个文件，11666 MiB | 6729 个文件，430 MiB |
| `/opt/occtwrap/work/lc31-02`（preview.16 Linux 消费矩阵（lp31），passed；被 lc31-18 与 lc32-01 取代） | 7138 个文件，11546 MiB | 739 个文件，322 MiB |

**w96、g76 只删构建中间产物**（`trim_build.py`，同第二十五轮的规则：保留 `workspace\reports\runs\<run>`、feed、occt-install、occt-build、packaging；.log/.binlog 先归档到 `evidence-archive-20261208-round27\<目录>`）。w96 删除 44376 个文件（29451 MiB），归档日志 3198 个，修剪后剩 51837 个文件（2579 MiB）；g76 删除 44200 个文件（29231 MiB），归档日志 3181 个，修剪后剩 51807 个文件（2580 MiB）。cp97-01、c76-01 都在修剪后的构建目录上通过。

Windows 合计删除 78101 MiB，删除后 G: 剩 387 GiB；WSL 删除 55554 MiB，`ext4.vhdx` 仍为 188.6 GiB（未压缩）。**保留：** w54、w74、g60（OCCT 源码与安装、复用链来源）、w93（p95 occt-install）、修剪后的 w96 与 g76、cp97-01、c76-01（D181 与第十六批的最终证据）、cp95-12、own-20261204-01/03/04、race-20261204-p95d/p96、feeds；WSL 的 lp03（OCCT 安装来源）、lp32、lc32-01、cap-l02；`session-scripts-20261126` 来源未记录，有疑问保留。**待办：** WSL 虚拟盘压缩（需管理员与 `wsl --shutdown`，由用户批准）。

### 2026-12-07 第二十六轮：WSL 中被第十六批取代的 Linux 矩阵

按用户 2026-11-25 的直接删除授权。第十六批 Linux 最终矩阵 lc31-18（lp31）已通过（D179 第十六批），lc31-16、lc31-17 只改消费程序，已被它取代；删除前 WSL 中没有消费程序或 dotnet 进程。归档在 `evidence-archive-20261207-linux-r26`（每个目录一个 SHA256SUMS，含扫描的 sweep/alone 记录与 trace，归档后 `sha256sum -c` 校验通过）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-16`（FULL-04 第十五批 Linux 最终证据，passed；被第十六批的累计扫描 lc31-18 取代） | 12590 个文件，11659 MiB | 6188 个文件，425 MiB |
| `/opt/occtwrap/work/lc31-17`（FULL-04 第十六批 Linux，因 BSplSLib_Cache 与向上转换释放顺序两项修正在依赖框架部署第 108826 个目标处停止；被 lc31-18 取代） | 5217 个文件，4037 MiB | 2984 个文件，340 MiB |

合计删除 15696 MiB；发行版内已用约 96 GB，`ext4.vhdx` 仍为 188.6 GiB（未压缩）。**保留：** WSL 的 lp03、lp31、lc31-02、lc31-18、cap-l02。**待办：** WSL 虚拟盘压缩（约 90 GiB，需管理员与 `wsl --shutdown`，由用户批准）。

### 2026-12-07 第二十五轮：第十六批被取代的矩阵与分诊目录、第十五批最终证据，w95 与 g75 的构建中间产物

按用户 2026-11-25 的直接删除授权；用户 2026-12-06 又要求“有很多没用到的编译的产物吧、要删除没必要的”。核对：第十六批最终矩阵 cp96-09（桌面 p96）、c75-12（GLES g75）已通过（D179 第十六批）。cp96-07、cp96-08、c75-11 只改消费程序，已被它们取代；第十五批最终证据 cp96-03、c75-10 被第十六批的累计扫描取代（扫描目标是其超集）；diag16-02、diag16-03 是分诊记录，结论与源码行号已写入 D179 第十六批与 `SweepCases.cs`，除 dll/exe/pdb 外全部归档。删除前没有消费程序或调试器进程在运行，保留目录不引用被删目录。归档在 `evidence-archive-20261207-round25`（每个目录一个 manifest.json，逐文件 SHA-256，含扫描的 sweep/alone 记录与 trace）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp96-07`（FULL-04 第十六批桌面 p96，failed：GeomAPI_PointsToBSplineSurface 光顺形式单独不复现（改为单独运行；最终由 cp96-09 取代）） | 5666 个文件，2362 MiB | 3226 个文件，436 MiB |
| `diag16-02`（第十六批 cp96-07 的分诊：单独重跑、子进程区间重跑、cdb 与内存峰值（101033/101034），分诊完成；保留全部记录） | 247 个文件，0 MiB | 247 个文件，0 MiB |
| `cp96-08`（FULL-04 第十六批桌面 p96，passed，早于 BSplSLib_Cache 单独运行与向上转换接收者释放顺序两项修正；被 cp96-09 取代） | 12692 个文件，5934 MiB | 7030 个文件，726 MiB |
| `c75-11`（FULL-04 第十六批 GLES g75，failed（自包含部署 126/127：BSplSLib_Cache 带权重 BuildCache、NewGroup 释放顺序；依赖框架部署 127/127）；被 c75-12 取代） | 9569 个文件，3029 MiB | 6484 个文件，599 MiB |
| `diag16-03`（第十六批 c75-11 的分诊：子进程区间重跑、cdb 开/关调试堆对照与修正后复验（NewGroup 40/40），分诊完成；保留全部记录） | 159 个文件，12 MiB | 159 个文件，12 MiB |
| `cp96-03`（FULL-04 第十五批桌面最终证据，passed；被第十六批的累计扫描 cp96-09 取代） | 12152 个文件，5928 MiB | 6490 个文件，720 MiB |
| `c75-10`（FULL-04 第十五批 GLES 最终证据，passed；被第十六批的累计扫描 c75-12 取代） | 12127 个文件，5984 MiB | 6474 个文件，719 MiB |

**w95、g75 只删构建中间产物**（`trim_build.py`，第二十四轮的待办）：消费矩阵只读 `workspace\reports\runs\<run>`（production-build.json、production-config.json、binding-plan.json、package-inspection.json 与成员报告）和 `artifacts\production\<rid>\<run>\feed`；occt-install、occt-build、packaging、occt-source-overrides 较小，留在原处。删除 `workspace\generated` 与运行产物目录下的 bindings、native-build、generated、managed、temp、dotnet-home、contract-tool；其中的 .log/.binlog 先归档到 `evidence-archive-20261207-round25\<目录>`（SHA-256 校验），bindings 下的 binding-plan.json 与 reports\runs 中的副本哈希一致后才删。w95 删除 44376 个文件（29451 MiB），归档日志 3198 个，修剪后剩 51835 个文件（2579 MiB）；g75 删除 44200 个文件（29238 MiB），归档日志 3181 个，修剪后剩 51800 个文件（2580 MiB）。w95 修剪后（03:34）启动的 cp96-09 在其上通过，修剪后的构建目录仍可供矩阵使用。

Windows 合计删除 81938 MiB，删除后 G: 剩 412 GiB。**保留：** w54、w74、g60（OCCT 源码与安装、复用链来源）、w93（p95 occt-install）、修剪后的 w95 与 g75、cp96-09、c75-12（第十六批最终证据）、cp96-01、c75-01、cp95-12、own-20261204-01/03/04、race-20261204-p95d/p96、feeds；`session-scripts-20261126` 来源未记录，有疑问保留。**待办：** WSL 的 lc31-16、lc31-17 在 lc31-18 通过后归档删除；WSL 虚拟盘压缩（约 90 GiB，需管理员与 `wsl --shutdown`）。

### 2026-12-06 第二十四轮：归档与保留矩阵中可重新生成的二进制，归档 JSON 改为 gzip

用户问“不是占用了500多gb吗？全部都有用的？”。实测 `G:\proCache\OCCT.CSharp.Wrapper` 共 540.4 GiB：WSL 虚拟盘 188.6 GiB（发行版内约用 96 GB）、37 个 evidence-archive 共 181.7 GiB、构建目录 w95/g75/w74/w54/g60 共约 120 GiB。归档的 181.7 GiB 中 41.5 GiB 是旧消费矩阵的负面测试部署副本、包缓存、发布输出与 bin/obj 中的二进制，136.1 GiB 是旧构建与矩阵的 JSON 报告。按 2026-11-25 的直接删除授权，参照第三轮修剪 lc16-03 归档的做法处理（脚本 `trim_archives.py`、`trim_matrices.py`）：

1. **删除可重新生成的二进制**：位于 negative、packages、http-cache、publish、`* publish`、bin、obj、deployments、source 目录下的 dll、exe、pdb、nupkg、so、lib、mibc 与负面测试的 `.removed`/`.original` 备份；任何 `feed` 目录中的 nupkg 都保留（含 w63 的 p63 feed，Cadoryx 使用）。删前逐个计算 SHA-256。
2. **1 MiB 以上的 .json/.jsonl 改为同名 `.gz`**（gzip 6 级），解压后 SHA-256 与原文件一致才删除原文件；内容完整保留，`gzip -dc` 或 Python gzip 即可读取。
3. 日志（.log、.binlog、.txt）与其他文件不动；`generator/config/native-linkage.json` 引用的 `evidence-archive-20261124\w80\...\native-build.log` 仍在原处。原有的 manifest.json 与 SHA256SUMS 不改写；每个归档新增 `trim-20261206.json`，列出删除与压缩的文件、原大小和原 SHA-256。

| 归档 | 删除二进制 | JSON 压缩 |
|---|---|---|
| `evidence-archive-20261120` | 11781 个文件，11.86 GiB | 203 个，11.69 → 1.61 GiB |
| `evidence-archive-20261121-linux` | 1089 个文件，2.72 GiB | 123 个，4.36 → 0.40 GiB |
| `evidence-archive-20261122` | 15510 个文件，15.59 GiB | 234 个，17.47 → 2.08 GiB |
| `evidence-archive-20261122-linux` | 0 个文件，0.00 GiB | 55 个，4.50 → 0.46 GiB |
| `evidence-archive-20261123` | 5163 个文件，5.26 GiB | 48 个，3.85 → 0.45 GiB |
| `evidence-archive-20261123-linux` | 0 个文件，0.00 GiB | 18 个，1.53 → 0.16 GiB |
| `evidence-archive-20261124` | 5163 个文件，5.31 GiB | 112 个，8.11 → 0.98 GiB |
| `evidence-archive-20261124-linux` | 0 个文件，0.00 GiB | 18 个，1.56 → 0.16 GiB |
| `evidence-archive-20261125` | 6 个文件，0.04 GiB | 61 个，4.26 → 0.57 GiB |
| `evidence-archive-20261125-linux` | 0 个文件，0.00 GiB | 18 个，0.70 → 0.08 GiB |
| `evidence-archive-20261125-round9` | 6 个文件，0.04 GiB | 73 个，6.09 → 0.73 GiB |
| `evidence-archive-20261126-linux` | 2 个文件，0.00 GiB | 50 个，3.07 → 0.33 GiB |
| `evidence-archive-20261126-round10` | 6 个文件，0.04 GiB | 52 个，4.42 → 0.53 GiB |
| `evidence-archive-20261126-round11` | 6 个文件，0.04 GiB | 55 个，4.76 → 0.57 GiB |
| `evidence-archive-20261127-linux` | 4 个文件，0.00 GiB | 22 个，1.98 → 0.20 GiB |
| `evidence-archive-20261127-round12` | 15 个文件，0.11 GiB | 110 个，10.75 → 1.28 GiB |
| `evidence-archive-20261130-linux` | 4 个文件，0.00 GiB | 38 个，3.39 → 0.35 GiB |
| `evidence-archive-20261130-linux-r14` | 6 个文件，0.00 GiB | 29 个，2.28 → 0.23 GiB |
| `evidence-archive-20261130-round13` | 6 个文件，0.04 GiB | 86 个，8.06 → 0.92 GiB |
| `evidence-archive-20261130-round14` | 18 个文件，0.13 GiB | 86 个，6.80 → 0.83 GiB |
| `evidence-archive-20261201-linux-r15` | 3 个文件，0.00 GiB | 27 个，2.00 → 0.20 GiB |
| `evidence-archive-20261201-linux-r16` | 2 个文件，0.00 GiB | 8 个，0.59 → 0.06 GiB |
| `evidence-archive-20261201-linux-r17` | 3 个文件，0.00 GiB | 12 个，0.87 → 0.09 GiB |
| `evidence-archive-20261201-round15` | 6 个文件，0.04 GiB | 62 个，4.98 → 0.58 GiB |
| `evidence-archive-20261201-round16` | 0 个文件，0.00 GiB | 14 个，1.13 → 0.13 GiB |
| `evidence-archive-20261201-round17` | 9 个文件，0.07 GiB | 39 个，1.75 → 0.23 GiB |
| `evidence-archive-20261203-linux-r18` | 4 个文件，0.00 GiB | 19 个，1.00 → 0.10 GiB |
| `evidence-archive-20261203-round18` | 3 个文件，0.02 GiB | 35 个，2.22 → 0.26 GiB |
| `evidence-archive-20261204-d180` | 0 个文件，0.00 GiB | 1 个，0.01 → 0.00 GiB |
| `evidence-archive-20261204-linux-r20` | 1 个文件，0.00 GiB | 4 个，0.31 → 0.03 GiB |
| `evidence-archive-20261204-round20` | 3 个文件，0.02 GiB | 37 个，2.61 → 0.30 GiB |
| `evidence-archive-20261205-linux-r21` | 1 个文件，0.00 GiB | 6 个，0.34 → 0.03 GiB |
| `evidence-archive-20261205-round21` | 3 个文件，0.02 GiB | 23 个，1.44 → 0.17 GiB |
| `evidence-archive-20261206-linux-r22` | 2 个文件，0.00 GiB | 9 个，0.39 → 0.04 GiB |
| `evidence-archive-20261206-linux-r23` | 4 个文件，0.00 GiB | 18 个，0.68 → 0.07 GiB |
| `evidence-archive-20261206-round22` | 3 个文件，0.02 GiB | 20 个，1.08 → 0.13 GiB |
| `evidence-archive-20261206-round23` | 12 个文件，0.09 GiB | 85 个，5.14 → 0.62 GiB |

归档合计删除二进制 41.5 GiB，JSON 136.2 GiB 压缩为 16.0 GiB。

**保留矩阵原地删除二进制**（规则同第 1 步，报告、日志与 JSON 留在原处，各目录写 `trim-20261206.json`）：cp96-01 4327 个文件 4.58 GiB、c75-01 4294 个文件 4.63 GiB、cp95-12 3520 个文件 3.87 GiB。cp95-12 的 `consumer-matrix\packages` 保留（D180 并发探针的 NuGet 源）。

本轮共腾出约 175 GiB，删除后 G: 剩 353 GiB。**未动：** `session-scripts-20261126`（2.2 GiB，文档未记录来源，有疑问保留）；w54、g60（OCCT 安装与源码来源）、w74（桌面构建 replay_ast_run 指向其 p76）；正在被 cp96-08、c75-11 使用的 w95、g75。**待办：** cp96-08、c75-11 通过后，w95、g75 按 w93 的方式只保留报告、feed 与 occt-install（约 55 GiB，以后的构建复用 w54/w74/g60，不读 w95/g75 的 bindings 与中间产物）；cp96-03、c75-10、lc31-16 在第十六批最终矩阵通过后归档删除；WSL 虚拟盘压缩（约 90 GiB，需管理员与 `wsl --shutdown`，等 lc31-17 结束）。

### 2026-12-06 第二十三轮：第十六批被取代的矩阵、旧批次最终证据与 w93 的构建中间产物

按用户 2026-11-25 的直接删除授权；用户 2026-12-06 又要求“有很多没用到的编译的产物吧、要删除没必要的”。核对：cp96-04、cp96-05、cp96-06 只改消费程序，已被扫描规则修正后的 cp96-07 取代；cp95-01、cp95-07、c75-03、c75-06 与 WSL 的 lc31-08、lc31-12 是 preview.16 桌面或更早批次的最终证据，已被之后的累计扫描（cp96-03、c75-10、lc31-16）或 preview.17 的 cp96-01 取代。包仍在 w95、g75、lp31 与 feeds；当前构建记录 p96 只引用 w54、w74，g75 只引用 g60；保留目录不引用被删目录；除 cp96-07 自己的进程外没有进程使用这些目录。diag16-01 只有区间重跑记录（jsonl），全部归档。归档在 `evidence-archive-20261206-round23`（每个目录一个 manifest.json，逐文件 SHA-256，含扫描日志与 trace）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp96-04`（FULL-04 第十六批桌面 p96，failed：Geom2dAPI_PointsToBSpline 由 Y 值构造单独不复现（改为单独运行，被 cp96-07 取代）） | 5507 个文件，2362 MiB | 3067 个文件，436 MiB |
| `cp96-05`（FULL-04 第十六批桌面 p96，failed：BSplCLib::BuildBoor 返回后子进程才结束，被记为目标之外（增加“返回后”归属，被 cp96-07 取代）） | 3255 个文件，2315 MiB | 815 个文件，389 MiB |
| `cp96-06`（FULL-04 第十六批桌面 p96，failed：BSplSLib::BuildCache 越界写与 NCollection_Handle 从对象构造的重复释放单独不复现（推广单独运行，被 cp96-07 取代）） | 5510 个文件，2362 MiB | 3070 个文件，436 MiB |
| `diag16-01`（第十六批区间重跑与二分（range_run.py，p96 包），分诊完成；保留全部运行记录） | 233 个文件，0 MiB | 233 个文件，0 MiB |
| `cp95-01`（preview.16 桌面 p95 消费矩阵，passed；桌面已由 preview.17 p96 的 cp96-01 取代，包仍在 feeds 的 8.0.1-preview.16-p95） | 6704 个文件，5822 MiB | 1045 个文件，614 MiB |
| `cp95-07`（FULL-04 扫描第 5 步桌面最终证据，passed；被之后的累计扫描（cp96-03 及第十六批）取代） | 6786 个文件，5835 MiB | 1127 个文件，627 MiB |
| `c75-03`（GLES FULL-04 扫描第 5 步最终证据，passed；被之后的累计扫描（c75-10）取代） | 6763 个文件，5890 MiB | 1113 个文件，626 MiB |
| `c75-06`（GLES FULL-04 扫描第 6 步最终证据，passed；被之后的累计扫描（c75-10）取代） | 6909 个文件，5942 MiB | 1259 个文件，678 MiB |

**w93 只删构建中间产物。** preview.16 桌面构建 p95 已由 preview.17 的 w95 取代，w93 中 9 个 nupkg 与 `feeds\8.0.1-preview.16-p95` 逐个哈希一致。`workspace\artifacts\production\win-x64\p95\occt-install`（7873 个文件，172 MiB）留在原处：D180 的所有权夹具 own-20261204-01/03/04 的 CMakeCache 与 `session-scripts-20261204-d180\run_own.sh` 指向它，其哈希列在归档 manifest.json 的 kept_in_place，删后逐个复核一致。其余 88333 个文件（31865 MiB：native-build、managed、generated、bindings、packaging、feed、temp 等）删除；报告与日志 3251 个文件（1601 MiB）先归档到 `evidence-archive-20261206-round23\w93`。

缓存根目录 31 个已删目录的小日志（g70–g73、w87–w91 的准备日志，lc26–lc29、lp23–lp30 的 WSL 与准备日志，diag-native-lp25.log）移入 `evidence-archive-20261206-round23\_root-logs-round23`（SHA256SUMS）。

WSL（归档在 `evidence-archive-20261206-linux-r23`，SHA256SUMS；ext4.vhdx 未压缩），合计 23167 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-08`（FULL-04 扫描第 5 步 Linux 最终证据，passed；被之后的累计扫描（lc31-16）取代） | 7220 个文件，11559 MiB | 821 个文件，334 MiB |
| `/opt/occtwrap/work/lc31-12`（FULL-04 扫描第 6 步 Linux 最终证据，passed；被之后的累计扫描（lc31-16）取代） | 7357 个文件，11608 MiB | 958 个文件，384 MiB |

Windows 合计删除 62393 MiB，删除后 G: 剩 188 GiB。**保留：** cp95-12（D180 并发探针 race-20261204-p95d/p96 的 nuget.config 从它的 packages 目录取运行时包）、own-20261204-01/03/04、race-20261204-p95d/p96、各版本的包（feeds，合计约 4 GB）、w54、w74（p96 引用其 p76 记录与 occt-install）、g60、w95、g75、cp96-01、cp96-03、c75-01、c75-10，WSL 的 lp03、lp31、lc31-02、lc31-16、cap-l02。cp96-03、c75-10、lc31-16 在第十六批最终矩阵通过后再归档删除。

### 2026-12-06 第二十二轮：第十五批释放顺序修正前的矩阵与诊断副本

按用户 2026-11-25 的直接删除授权。核对：下列矩阵只改消费程序，已被释放顺序修正后的 cp96-03、c75-10、lc31-16 取代，包仍在 w95、g75 与 lp31，没有活动的进程使用它们。diag15-01 只归档运行记录、诊断说明与源码（含 CrashDiag.cs），不含构建输出与包。Windows 合计 8961 MiB；归档在 `evidence-archive-20261206-round22`（manifest.json，逐文件 SHA-256，含扫描日志与 trace）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp96-02`（FULL-04 第十五批桌面 p96，passed，但早于扫描释放顺序修正（被 cp96-03 取代）） | 12148 个文件，5928 MiB | 6486 个文件，720 MiB |
| `c75-09`（GLES FULL-04 第十五批，failed：Graphic3d_Group 释放顺序（单独不复现，修正后被 c75-10 取代）） | 5438 个文件，2377 MiB | 2982 个文件，433 MiB |
| `diag15-01`（第十五批诊断副本（CrashDiag 原生栈，p95 包），分诊完成；保留运行记录与诊断源码） | 756 个文件，656 MiB | 202 个文件，0 MiB |

WSL（归档在 `evidence-archive-20261206-linux-r22`，SHA256SUMS；ext4.vhdx 未压缩），合计 11659 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-15`（FULL-04 第十五批 Linux，passed，但早于扫描释放顺序修正（被 lc31-16 取代）） | 12589 个文件，11659 MiB | 6187 个文件，425 MiB |

删除后 G: 剩 151 GiB。保留第十五批最终证据 cp96-03、c75-10、lc31-16。

### 2026-12-05 第二十一轮：第十五批被取代的矩阵

按用户 2026-11-25 的直接删除授权。核对：下列矩阵只改消费程序，已被后续运行取代，包仍在 w93、w95、g75 与 lp31，没有活动的进程使用它们（cp95-19 的进程已先停止）。Windows 合计 10604 MiB；归档在 `evidence-archive-20261205-round21`（manifest.json，逐文件 SHA-256，含扫描日志与 trace）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp95-18`（FULL-04 第十五批桌面 p95，passed（两种部署 127/127，负向 7/7）；桌面最终证据改在 p96（D180），被 cp96-02/cp96-03 取代） | 12150 个文件，5928 MiB | 6488 个文件，720 MiB |
| `cp95-19`（FULL-04 第十五批桌面 p95 复跑，因 D180 改用 p96 而中途停止（被 cp96-02 取代）） | 2500 个文件，2299 MiB | 60 个文件，373 MiB |
| `c75-08`（GLES FULL-04 第十五批，failed：ViewerTest::InitViewName 单独不复现（改为单独运行，被 c75-09 取代）） | 5432 个文件，2377 MiB | 2976 个文件，433 MiB |

WSL（归档在 `evidence-archive-20261205-linux-r21`，SHA256SUMS；ext4.vhdx 未压缩），合计 4056 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-14`（FULL-04 第十五批 Linux，failed：IVtk 未显示对象的属性与 SelectMgr_BVHThreadPool_Sentry.Lock（审查登记，被 lc31-15 取代）） | 5338 个文件，4056 MiB | 3107 个文件，359 MiB |

删除后 G: 剩 156 GiB。暂时保留：cp96-02、c75-09、lc31-15（释放顺序修正前的源码）与诊断副本 diag15-01，修正后的 cp96-03、c75-10、lc31-16 通过后再归档删除。

### 2026-12-04 第二十轮：FULL-04 扫描第 7 步的失败与被取代矩阵

按用户 2026-11-25 的直接删除授权。核对：下列矩阵只改消费程序（第十五批），已被后续运行取代，包仍在 w93、g75 与 lp31，没有活动的进程使用它们（c75-07、lc31-13 的进程已先停止）。Windows 合计 17577 MiB；归档在 `evidence-archive-20261204-round20`（manifest.json，逐文件 SHA-256，含扫描日志与 trace）。归档目录建立时名为 `-round19`、`-linux-r19`，因第十九轮编号已被 D180 使用，校验后改名。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp95-13`（FULL-04 扫描第 7 步首轮，failed：BuildSources 读取短于 Handle_ 的 As* 返回类型名时越界（ArgumentOutOfRangeException）） | 2499 个文件，2298 MiB | 62 个文件，372 MiB |
| `cp95-14`（FULL-04 扫描第 7 步，failed：构造句柄带来的新故障组（diag15-01 读取原生栈后审查登记）） | 2815 个文件，2350 MiB | 378 个文件，424 MiB |
| `cp95-15`（FULL-04 扫描第 7 步，failed：AIS_Plane 尺寸与轴位成员等剩余组（审查登记）） | 2823 个文件，2350 MiB | 386 个文件，424 MiB |
| `cp95-16`（FULL-04 扫描第 7 步，passed，但每 250 个目标才保存成员记录，8220 个子进程仅 318 个留下记录（被 cp95-18 取代）） | 6950 个文件，5904 MiB | 1291 个文件，696 MiB |
| `cp95-17`（FULL-04 扫描第 7 步逐目标保存记录，failed：D3DHost_FrameBuffer.ColorTexture(Int32) 单独不复现（改为单独运行）） | 5417 个文件，2359 MiB | 2979 个文件，433 MiB |
| `c75-07`（GLES FULL-04 扫描第 7 步，因逐目标保存记录的修改而中途停止（被 c75-08 取代）） | 2513 个文件，2316 MiB | 60 个文件，372 MiB |

WSL（归档在 `evidence-archive-20261204-linux-r20`，SHA256SUMS；ext4.vhdx 未压缩），合计 4017 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-13`（FULL-04 扫描第 7 步，因逐目标保存记录的修改而中途停止（被 lc31-14 取代）） | 2691 个文件，4017 MiB | 461 个文件，324 MiB |

删除后 G: 剩 160 GiB。暂时保留：cp95-18、c75-08、cp95-19（停止）与诊断副本 diag15-01，第十五批最终矩阵通过后再归档删除。

### 2026-12-04 第十九轮：D180 本轮与缺陷无关的失败和临时副本

按用户 2026-11-25 的直接删除授权。核对：下列目录都是 D180 本轮自己产生的，失败原因与代理析构缺陷无关（准备被拒、还原或编译配置、测试自身错误、单测副本缺上游源码），或只为跑单测而建；没有进程使用它们，后续运行不引用它们。日志、清单、命令记录与测试源码复制到 `evidence-archive-20261204-d180`（每个目录一个 manifest.json，根目录 SHA256SUMS，逐文件校验）后删除。结构化台账：`reports/cleanup-20261119-manual.json` 的 `deleted_20261204_round19`。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w94`（生产副本准备被拒：复制期间作者目录写入了探针文件；改用 w95） | 36240 个文件，740 MiB | 3 个文件 |
| `race-20261204-p95`（托管探针，还原找不到运行时包） | 146 个文件，206 MiB | 8 个文件 |
| `race-20261204-p95b`（同上，加 SelfContained=false 仍失败） | 146 个文件，206 MiB | 8 个文件 |
| `race-20261204-p95c`（托管探针，编译 CA1416） | 809 个文件，511 MiB | 9 个文件 |
| `own-20261204-02`（原生夹具，测试自身错误，已改正） | 900 个文件，451 MiB | 21 个文件，0.3 MiB |
| `gt-20261204-01`（生成器单测，副本不含上游源码，1 项出错） | 831 个文件，442 MiB | 4 个文件，0.1 MiB |
| `gt-20261204-02`（生成器单测 passed，741 项，2 项平台跳过） | 36246 个文件，682 MiB | 5 个文件，6.1 MiB |

**保留：** `own-20261204-01`、`own-20261204-04`（修复前失败证据）、`own-20261204-03`（修复后通过）、`race-20261204-p95d`（preview.16 探针复现）、`race-20261204-p96`（preview.17 探针通过）、`cp96-01`（p96 消费矩阵）、`w95`（p96 的构建与包）、`feeds\8.0.1-preview.17-p96`、`session-scripts-20261204-d180`。

### 2026-12-03 第十八轮：FULL-04 扫描第 6 步的失败与被取代矩阵

按用户 2026-11-25 的直接删除授权。核对：下列矩阵只改消费程序，已被最终源码的 cp95-12、c75-06、lc31-12 取代，包仍在 w93、g75 与 lp31，没有活动的进程使用它们（cp95-11 的进程已先停止）。Windows 合计 15245 MiB；归档在 `evidence-archive-20261203-round18`（manifest.json，逐文件 SHA-256，含扫描日志与 trace）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp95-08`（FULL-04 扫描第 6 步，failed：新曲线夹具的 2 个参数有效故障（GetShape、MakeCurves），已审查登记） | 2803 个文件，2342 MiB | 366 个文件，416 MiB |
| `cp95-09`（FULL-04 扫描第 6 步，failed：BRepCheck_Edge.Init 单独 3 次不复现（改为单独运行）） | 2803 个文件，2342 MiB | 366 个文件，416 MiB |
| `cp95-10`（FULL-04 扫描第 6 步，passed，但消费程序尚未停止单独重跑的成员记录（被 cp95-12 取代）） | 6917 个文件，5887 MiB | 1258 个文件，680 MiB |
| `cp95-11`（FULL-04 扫描第 6 步，因 OpenGl_FrameBuffer.ColorTexture 的单独运行修改而中途停止（被 cp95-12 取代）） | 2733 个文件，2314 MiB | 296 个文件，388 MiB |
| `c75-04`（GLES FULL-04 扫描第 6 步，failed：单独重跑的 IntTools_Context.SurfaceAdaptor 破坏已记录的绑定 ID，成员归因拒绝） | 2821 个文件，2360 MiB | 368 个文件，416 MiB |

WSL（归档在 `evidence-archive-20261203-linux-r18`，SHA256SUMS；ext4.vhdx 未压缩），合计 13140 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-09`（FULL-04 扫描第 6 步，failed：GetShape、MakeCurves（源码早于登记）） | 2720 个文件，4031 MiB | 490 个文件，338 MiB |
| `/opt/occtwrap/work/lc31-10`（FULL-04 扫描第 6 步，failed：OpenGl_FrameBuffer.ColorTexture 越界后下一目标 abort） | 2720 个文件，4031 MiB | 490 个文件，338 MiB |
| `/opt/occtwrap/work/lc31-11`（FULL-04 扫描第 6 步，failed：自包含部署达到 28800 秒超时） | 3770 个文件，5078 MiB | 921 个文件，375 MiB |

删除后 G: 剩 220 GiB。保留：各版本的包（feeds）、w54、w74、g60；preview.16 的 w93、g75、cp95-01、cp95-07、cp95-12、c75-01、c75-03、c75-06，WSL 的 lp31、lc31-02、lc31-08、lc31-12；WSL lp03、cap-l02。

### 2026-12-01 第十七轮：FULL-04 扫描第 5 步被最终源码取代的矩阵

按用户 2026-11-25 的直接删除授权。核对：下列矩阵只改消费程序，已被最终源码的 cp95-07、c75-03、lc31-08 取代，包仍在 w93、g75 与 lp31，没有活动的进程使用它们。Windows 合计 17560 MiB；归档在 `evidence-archive-20261201-round17`（manifest.json，逐文件 SHA-256）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp95-05`（FULL-04 扫描第 5 步，passed，但消费程序尚无内存上限（被 cp95-07 取代）） | 6737 个文件，5835 MiB | 1078 个文件，627 MiB |
| `cp95-06`（FULL-04 扫描第 5 步，passed，但消费程序尚无 Linux 复查（被 cp95-07 取代）） | 6736 个文件，5835 MiB | 1077 个文件，628 MiB |
| `c75-02`（GLES FULL-04 扫描第 5 步，passed，但消费程序尚无内存上限（被 c75-03 取代）） | 6721 个文件，5890 MiB | 1071 个文件，626 MiB |

WSL（归档在 `evidence-archive-20261201-linux-r17`，SHA256SUMS；ext4.vhdx 未压缩），合计 11980 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-05`（WSL 服务故障中断（扫描第 1 步，非测试结果）） | 2408 个文件，3987 MiB | 178 个文件，295 MiB |
| `/opt/occtwrap/work/lc31-06`（WSL 服务故障中断（开始阶段，非测试结果）） | 2408 个文件，3987 MiB | 178 个文件，295 MiB |
| `/opt/occtwrap/work/lc31-07`（FULL-04 扫描第 5 步，failed：6 个 Linux 特有静态故障未复查（已复查，见 lc31-08）） | 2631 个文件，4006 MiB | 401 个文件，314 MiB |

删除后 G: 剩 235 GiB。保留：各版本的包（feeds）、w54、w74、g60；preview.16 的 w93、g75、cp95-01、cp95-07、c75-01、c75-03，WSL 的 lp31、lc31-02、lc31-08；WSL lp03、cap-l02。

### 2026-12-01 第十六轮：FULL-04 扫描第 5 步的失败分诊目录

按用户 2026-11-25 的直接删除授权。核对：下列都是只改消费程序的失败矩阵，包仍在 w93 与 lp31，后续矩阵不引用它们，没有活动的进程使用它们。Windows 合计 6936 MiB；归档在 `evidence-archive-20261201-round16`（manifest.json，逐文件 SHA-256），含 repro-static、repro-teardown 的单目标与区间重现记录。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `cp95-02`（FULL-04 扫描第 5 步分诊（preview.16，failed：17 个有效参数静态故障未复查）） | 2711 个文件，2317 MiB | 274 个文件，392 MiB |
| `cp95-03`（FULL-04 扫描第 5 步分诊（preview.16，failed：子进程在目标外以 0xC000041D 结束）） | 2701 个文件，2309 MiB | 264 个文件，383 MiB |
| `cp95-04`（FULL-04 扫描第 5 步分诊（preview.16，failed：同上，二分定位到退出时析构）） | 2709 个文件，2310 MiB | 272 个文件，384 MiB |

WSL（归档在 `evidence-archive-20261201-linux-r16`，SHA256SUMS，另有 `lc31-04-oom-journal.txt`；ext4.vhdx 未压缩），合计 7998 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lc31-03`（FULL-04 扫描第 5 步，failed：消费程序 3600 秒超时（仍在第 4 步）） | 2509 个文件，3996 MiB | 279 个文件，303 MiB |
| `/opt/occtwrap/work/lc31-04`（FULL-04 扫描第 5 步，failed：扫描子进程 `BRepGraph_Tool_Shell.IsClosed` 占内存约 15 GiB 被 OOM 结束，含内核日志） | 2625 个文件，4002 MiB | 395 个文件，309 MiB |

删除后 G: 剩 242 GiB。保留：各版本的包（feeds）、w54、w74、g60；preview.16 的 w93、g75、cp95-01、cp95-05、c75-01，WSL 的 lp31、lc31-02；WSL lp03、cap-l02。

### 2026-12-01 第十五轮：preview.16 三个平台通过后删除

按用户 2026-11-25 的直接删除授权。核对：p95、g75、lp31 的运行记录都不引用下列目录（p95 复用 w54/w74，g75 复用 g60，lp31 只引用 lp03），没有活动的进程使用它们。Windows 合计 80158 MiB；归档在 `evidence-archive-20261201-round15`（manifest.json，逐文件 SHA-256），含 cp94-03/cp94-04 的扫描分诊结果。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w92`（p94（preview.15 桌面，包在 feeds）） | 96206 个文件，32038 MiB | 3251 个文件，1601 MiB |
| `g74`（GLES g74（preview.15，包在 feeds）） | 96000 个文件，31819 MiB | 3234 个文件，1598 MiB |
| `cp94-02`（preview.15 桌面矩阵） | 6357 个文件，5811 MiB | 698 个文件，603 MiB |
| `c74-02`（preview.15 GLES 矩阵） | 6341 个文件，5866 MiB | 691 个文件，602 MiB |
| `cp94-03`（FULL-04 扫描第 4 步分诊（preview.15，failed：674 个未复查）） | 2566 个文件，2312 MiB | 129 个文件，386 MiB |
| `cp94-04`（FULL-04 扫描第 4 步分诊（preview.15，failed：1 个未复查、3 个单独不复现）） | 2711 个文件，2312 MiB | 274 个文件，386 MiB |

WSL（归档在 `evidence-archive-20261201-linux-r15`，SHA256SUMS；ext4.vhdx 未压缩），合计 47878 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp30`（preview.15 Linux 构建，包在 feeds） | 95895 个文件，32343 MiB | 3248 个文件，1454 MiB |
| `/opt/occtwrap/work/lc30-02`（preview.15 Linux 矩阵） | 6782 个文件，11535 MiB | 383 个文件，311 MiB |
| `/opt/occtwrap/work/lc31-01`（preview.16 Linux 矩阵，failed：`ViewerTest_CmdParser.GetOptionNameByKey` 单独不复现，含区间重现记录） | 2623 个文件，4000 MiB | 389 个文件，307 MiB |

删除后 G: 剩 251 GiB。保留：各版本的包（feeds）、w54、w74、g60；preview.16 的 w93、g75、cp95-01、c75-01，WSL 的 lp31、lc31-02；WSL lp03、cap-l02。

### 2026-11-30 第十四轮：preview.15 三个平台通过后删除

按用户 2026-11-25 的直接删除授权。核对：p94、g74、lp30 的运行记录都不引用下列目录（p94 复用 w54/w74，g74 复用 g60，lp30 只引用 lp03），没有活动的进程使用它们。Windows 合计 101151 MiB；归档在 `evidence-archive-20261130-round14`（manifest.json，逐文件 SHA-256）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w91`（p93（preview.14 桌面，包在 feeds）） | 96206 个文件，32039 MiB | 3251 个文件，1601 MiB |
| `g73`（GLES g73（preview.14，包在 feeds）） | 96000 个文件，31820 MiB | 3234 个文件，1598 MiB |
| `cp93-01`（preview.14 桌面矩阵） | 6314 个文件，5797 MiB | 655 个文件，590 MiB |
| `cp93-04`（FULL-04 扩展扫描（preview.14）） | 6329 个文件，5802 MiB | 670 个文件，595 MiB |
| `cp93-05`（FULL-04 扫描第 3 步分诊（preview.14）） | 2524 个文件，2306 MiB | 87 个文件，380 MiB |
| `c73-01`（preview.14 GLES 矩阵） | 6298 个文件，5852 MiB | 648 个文件，589 MiB |
| `c73-02`（FULL-04 扩展扫描 GLES（preview.14）） | 6313 个文件，5858 MiB | 663 个文件，594 MiB |
| `cp94-01`（preview.15 桌面矩阵（旧驱动，已由 cp94-02 重跑）） | 6357 个文件，5811 MiB | 698 个文件，603 MiB |
| `c74-01`（preview.15 GLES 矩阵（旧驱动，已由 c74-02 重跑）） | 6341 个文件，5866 MiB | 691 个文件，602 MiB |

WSL（归档在 `evidence-archive-20261130-linux-r14`，SHA256SUMS；ext4.vhdx 未压缩），合计 66929 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp29` | 95895 个文件，32343 MiB | 3248 个文件，1454 MiB |
| `/opt/occtwrap/work/lc29-01` | 6733 个文件，11523 MiB | 334 个文件，299 MiB |
| `/opt/occtwrap/work/lc29-02` | 6754 个文件，11528 MiB | 355 个文件，303 MiB |
| `/opt/occtwrap/work/lc30-01` | 6782 个文件，11535 MiB | 383 个文件，311 MiB |

删除后 G: 剩 259 GiB。保留：各版本的包（feeds）、w54、w74、g60；preview.15 的 w92、g74、cp94-02、c74-02，WSL 的 lp30、lc30-02；WSL lp03、cap-l02。cp93-05 的扫描分诊结果（sweep.json）在归档中。

### 2026-11-30 第十三轮：preview.14 三个平台通过后删除

按用户 2026-11-25 的直接删除授权。核对：p93、g73、lp29 的运行记录都不引用下列目录（lp29 只引用 lp03），没有活动的进程使用它们。Windows 合计 144737 MiB；归档在 `evidence-archive-20261130-round13`（manifest.json，逐文件 SHA-256）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w89`（p91（preview.12 桌面，包在 feeds）） | 96203 个文件，32039 MiB | 3251 个文件，1601 MiB |
| `g71`（GLES g71（preview.12，包在 feeds）） | 95997 个文件，31819 MiB | 3234 个文件，1598 MiB |
| `cp91-01`（preview.12 桌面矩阵） | 6296 个文件，5793 MiB | 643 个文件，587 MiB |
| `c71-01`（preview.12 GLES 矩阵） | 6280 个文件，5849 MiB | 636 个文件，586 MiB |
| `w90`（p92（preview.13 桌面，矩阵未通过）） | 96246 个文件，32814 MiB | 3252 个文件，1601 MiB |
| `g72`（GLES g72（preview.13，矩阵未通过）） | 96000 个文件，31819 MiB | 3234 个文件，1598 MiB |
| `cp93-02`（FULL-04 扩展扫描（无参方法，超时）） | 2513 个文件，2302 MiB | 76 个文件，376 MiB |
| `cp93-03`（FULL-04 扩展扫描（1 个未复查故障）） | 2510 个文件，2302 MiB | 73 个文件，376 MiB |

WSL（归档在 `evidence-archive-20261130-linux`，SHA256SUMS；ext4.vhdx 未压缩），合计 87728 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp27` | 95892 个文件，32343 MiB | 3248 个文件，1454 MiB |
| `/opt/occtwrap/work/lc27-01` | 6715 个文件，11519 MiB | 319 个文件，296 MiB |
| `/opt/occtwrap/work/lp28` | 95895 个文件，32343 MiB | 3248 个文件，1454 MiB |
| `/opt/occtwrap/work/lc28-01` | 6733 个文件，11523 MiB | 334 个文件，299 MiB |

删除后 G: 剩 258 GiB。保留：各版本的包（feeds）、w54、w74、g60；preview.14 的 w91、g73、cp93-01、cp93-04、c73-01、c73-02，WSL 的 lp29、lc29-01、lc29-02；WSL lp03、cap-l02。

### 2026-11-27 第十二轮：preview.12 三个平台通过后删除

按用户 2026-11-25 的直接删除授权。清理时 G: 只剩 102 GiB，而 preview.14 的构建正在运行。核对：p91、g71、lp27 及正在运行的 preview.14 构建都不引用下列目录（lp27 只引用 lp03），没有活动的进程使用它们。Windows 合计 133254 MiB；归档在 `evidence-archive-20261127-round12`（manifest.json，逐文件 SHA-256；消费矩阵的报告、扫描结果与日志都在归档中）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w88`（p90（preview.11 桌面，包在 feeds）与第八、九批诊断） | 143303 个文件，43834 MiB | 3261 个文件，1601 MiB |
| `g70`（GLES g70（preview.11，包在 feeds）） | 95994 个文件，31820 MiB | 3233 个文件，1598 MiB |
| `cp90-02`（preview.11 桌面矩阵） | 6281 个文件，5793 MiB | 633 个文件，586 MiB |
| `cp90-03`（preview.11 桌面矩阵（编译失败）） | 1932 个文件，1642 MiB | 23 个文件，372 MiB |
| `cp90-04`（preview.11 桌面矩阵（Draw 用例结束进程）） | 2490 个文件，2298 MiB | 60 个文件，372 MiB |
| `cp90-05`（preview.11 桌面矩阵（模块用例）） | 6295 个文件，5794 MiB | 643 个文件，587 MiB |
| `c70-02`（preview.11 GLES 矩阵） | 6265 个文件，5849 MiB | 626 个文件，585 MiB |
| `c70-03`（preview.11 GLES 矩阵（模块用例）） | 6279 个文件，5849 MiB | 636 个文件，586 MiB |
| `cp91-02`（FULL-04 扫描迭代） | 6302 个文件，5795 MiB | 647 个文件，588 MiB |
| `cp91-03`（FULL-04 扫描迭代（编译失败）） | 1935 个文件，1643 MiB | 23 个文件，372 MiB |
| `cp91-04`（FULL-04 扫描迭代（发现 XBRepMesh_Factory）） | 3178 个文件，2876 MiB | 112 个文件，470 MiB |
| `cp91-05`（FULL-04 规则用例迭代） | 2499 个文件，2299 MiB | 64 个文件，374 MiB |
| `cp91-06`（FULL-04 工作流迭代（编译失败）） | 1939 个文件，1643 MiB | 23 个文件，372 MiB |
| `cp91-07`（FULL-04 工作流迭代） | 2503 个文件，2299 MiB | 66 个文件，374 MiB |
| `cp91-08`（FULL-04 用例在 preview.12 上的最终验证） | 2503 个文件，2299 MiB | 66 个文件，374 MiB |
| `cp92-01`（误测 p91 的无效尝试） | 2503 个文件，2299 MiB | 66 个文件，374 MiB |
| `cp92-02`（误测 p91，主动停止） | 1923 个文件，1730 MiB | 17 个文件，372 MiB |
| `c72-01`（误测 p91 的无效尝试） | 3188 个文件，2876 MiB | 118 个文件，470 MiB |
| `cp92-03`（preview.13 桌面矩阵（failed，扫描缺陷项）） | 2503 个文件，2299 MiB | 66 个文件，374 MiB |
| `c72-03`（preview.13 GLES 矩阵（failed，扫描缺陷项）） | 2519 个文件，2317 MiB | 66 个文件，373 MiB |

WSL（归档在 `evidence-archive-20261127-linux`，SHA256SUMS；ext4.vhdx 未压缩），合计 56825 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp26` | 95968 个文件，33787 MiB | 3252 个文件，1454 MiB |
| `/opt/occtwrap/work/lc26-01` | 6700 个文件，11519 MiB | 306 个文件，296 MiB |
| `/opt/occtwrap/work/lc26-02` | 6714 个文件，11519 MiB | 319 个文件，296 MiB |

删除后 G: 剩 216 GiB（构建同时在写入）。保留：各版本的包（feeds）、w54、w74、g60；preview.12 候选 w89、g71、cp91-01、c71-01、WSL lp27、lc27-01；preview.13 的 w90、g72、WSL lp28、lc28-01（preview.14 通过后清理）；preview.14 构建中的 w91、g73、WSL lp29；WSL lp03、cap-l02。

### 2026-11-26 第十一轮：preview.11 三个平台通过后删除

按用户 2026-11-25 的直接删除授权。核对：p90、g70、lp26 的运行记录不引用下列目录（lp26 只引用 lp03），没有活动的构建进程（仅有 .NET 的常驻编译节点与无关项目的进程，未触碰）。Windows 合计 131426 MiB；归档在 `evidence-archive-20261126-round11`（manifest.json，逐文件 SHA-256）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w86`（p88（preview.10 桌面，包在 feeds）与第七批诊断） | 187910 个文件，62583 MiB | 6432 个文件，1599 MiB |
| `g69`（GLES g69 / c69-01（preview.10，包在 feeds）） | 101308 个文件，37174 MiB | 3855 个文件，2178 MiB |
| `cp88-01`（cp88-01 消费矩阵的源码副本） | 6279 个文件，5782 MiB | 633 个文件，585 MiB |
| `w87`（p89（preview.11，生成阶段主动停止）） | 76986 个文件，21716 MiB | 3196 个文件，200 MiB |
| `cp90-01`（cp90-01 消费矩阵（2 个用例预期错误，失败）） | 2481 个文件，2298 MiB | 54 个文件，372 MiB |
| `g70\c70-01`（c70-01（主动停止）的环境目录） | 7 个文件，0 MiB | 3 个文件，0 MiB |
| `g70\workspace\reports\consumers\c70-01`（c70-01（主动停止）的报告） | 1636 个文件，1873 MiB | 2 个文件，0 MiB |

WSL（归档在 `evidence-archive-20261126-linux`，SHA256SUMS；ext4.vhdx 未压缩），合计 100531 MiB：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp23` | 95790 个文件，32314 MiB | 3248 个文件，1450 MiB |
| `/opt/occtwrap/work/lc23-01` | 6698 个文件，11492 MiB | 306 个文件，295 MiB |
| `/opt/occtwrap/work/lp24` | 78820 个文件，25598 MiB | 3200 个文件，52 MiB |
| `/opt/occtwrap/work/lp25` | 94843 个文件，31127 MiB | 3217 个文件，690 MiB |

删除后 G: 剩 300 GiB（WSL 虚拟盘未压缩）。保留：各版本的包（feeds）、w54、w74、g60、w88（p90）、g70（含 c70-02 之外的工作副本）、c70-02、cp90-02 及之后的消费矩阵、WSL 的 lp03、lp26、lc26-01、cap-l02。

### 2026-11-26 第十轮：preview.10 三个平台通过后删除

按用户 2026-11-25 的直接删除授权。核对：p88、g69、lp23 的运行记录与工具锁不引用下列目录（lp23 只引用 lp03），没有活动的构建进程；诊断目录中的目录联接只作为联接删除，删除后核对 w54/p54 与 w86/p88 的目标仍在。Windows 合计 74818 MiB（不含 w85）；归档在 `evidence-archive-20261126-round10`（manifest.json，逐文件 SHA-256）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w85`（p87（preview.9 桌面，包在 feeds）与第六批诊断） | 未记录 | 6273 个文件，1588 MiB |
| `g68`（GLES g68 / c68-01（preview.9，包在 feeds）） | 100562 个文件，37009 MiB | 3706 个文件，2166 MiB |
| `cp87-01`（cp87-01 消费矩阵的源码副本） | 6277 个文件，5755 MiB | 633 个文件，584 MiB |
| `w86\workspace\artifacts\production\win-x64\dg89a`（第七批离线诊断） | 4 个文件，280 MiB | 2 个文件，49 MiB |
| `w86\workspace\artifacts\production\win-x64\dg89b`（第七批离线诊断） | 40 个文件，773 MiB | 2 个文件，49 MiB |
| `w86\workspace\artifacts\production\win-x64\dg89c`（第七批离线诊断） | 10451 个文件，18102 MiB | 2803 个文件，49 MiB |
| `w86\workspace\artifacts\production\win-x64\dg89e`（第七批离线诊断） | 32154 个文件，3845 MiB | 2 个文件，49 MiB |
| `w86\workspace\artifacts\production\win-x64\dg89f`（第七批离线诊断） | 32379 个文件，9054 MiB | 2 个文件，49 MiB |

首次运行处理完 w85 后在打印时因控制台编码中断（日志在 scratchpad 的 round10-run-1.log 未入库），w85 删除前大小未记录；归档清单完整。

WSL（归档在 `evidence-archive-20261126-linux`，SHA256SUMS；ext4.vhdx 未压缩）：

| 目录 | 删除前 | 归档 |
|---|---|---|
| `/opt/occtwrap/work/lp22` | 93979 个文件，30789 MiB | 3067 个文件，685 MiB |

缓存根目录 10 个日志（lp22 的诊断与构建日志，g67、g68、w82、w84、w85 的准备日志）移入 `evidence-archive-20261126-round10\_root-logs-round10`（SHA256SUMS）。删除后 G: 剩 353 GiB。保留：各版本的包（feeds）、w54、w74、g60、w86（p88 与第七批索引 dg89d、复查 dg89g）、cp88-01、g69、WSL 的 lp03、lp23、lc23-01、cap-l02。

### 2026-11-25 第九轮：preview.9 桌面与 GLES 通过后删除

按用户 2026-11-25 的直接删除授权。核对：p87、g68、p76、g60 的记录，保留目录的目录联接与活动进程都不引用下列目录。合计 144216 MiB；归档在 `evidence-archive-20261125-round9`（manifest.json，逐文件 SHA-256）。

| 目录 | 删除前 | 归档 |
|---|---|---|
| `w82`（p84（preview.7 桌面，包在 feeds）） | 93956 个文件，31242 MiB | 2805 个文件，1544 MiB |
| `w84`（p86（preview.8 桌面，包在 feeds）与第五批诊断） | 167904 个文件，61619 MiB | 5825 个文件，1559 MiB |
| `g67`（GLES g67 / c67-01（preview.8，包在 feeds）） | 99233 个文件，36443 MiB | 3413 个文件，2128 MiB |
| `cp86-01`（cp86-01 消费矩阵的源码副本） | 6276 个文件，5705 MiB | 633 个文件，574 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88a`（第六批离线诊断） | 40 个文件，771 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88b`（第六批离线诊断） | 40 个文件，771 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88c`（第六批离线诊断） | 11 个文件，280 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88d`（第六批离线诊断） | 40 个文件，771 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88e`（第六批离线诊断） | 40 个文件，771 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88g`（第六批离线诊断） | 4 个文件，280 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88h`（第六批离线诊断） | 40 个文件，772 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88i`（第六批离线诊断） | 15429 个文件，2005 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88j`（第六批离线诊断） | 15447 个文件，2007 MiB | 2 个文件，49 MiB |
| `w85\workspace\artifacts\production\win-x64\dg88k`（第六批离线诊断） | 40 个文件，779 MiB | 2 个文件，49 MiB |

各版本的包（preview.4 p70、preview.6 至 preview.9）都保留在 feeds。w85 保留 p87、dg88f（第六批索引）与 dg88l。

## 2026-11-21 Linux 构建发行版内的工作副本（D176）

以下都在 WSL 发行版 `OCCT-Ubuntu-24.04` 内（磁盘映像 `G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04\ext4.vhdx`，2026-11-21 约 338 GiB）。下表 18 个目录已在 2026-11-21 按用户要求（“不需要的要删除掉”，选择“留报告再删”）删除，见下面“删除结果”。从 Windows 可经 `\\wsl.localhost\OCCT-Ubuntu-24.04\opt\occtwrap\work\` 访问。

### 已被替代、可删（合计约 231949 MiB）

失败记录的摘要已写进 D176 和 `reports/linux-x64-20261120/README.md`；删除前如需保留日志，可只留各目录的 `workspace/reports`。

| 目录（发行版内） | 逻辑大小 MiB | 原因 |
|---|---:|---|
| `/opt/occtwrap/work/cap-l01` | 6 | 工具采集第一次尝试（复制时源码变化而失败），已由 cap-l02 替代 |
| `/opt/occtwrap/work/ld01` | 1835 | 第一次依赖构建 deps-01（Tcl/Tk 缺 SONAME），已由 /opt/occtwrap/deps/deps-03 替代 |
| `/opt/occtwrap/work/lp01` | 1245 | RapidJSON 与 Clang 19+ 不兼容导致 OCCT 编译失败 |
| `/opt/occtwrap/work/lp02` | 1418 | OCCT 安装清单不支持符号链接 |
| `/opt/occtwrap/work/lp04` | 1068 | AST 重放拒绝减少的头集合 |
| `/opt/occtwrap/work/lp05` | 20097 | 具体模板存储审核缺 linux-x64 行（2026-11-20 暂停点） |
| `/opt/occtwrap/work/lp06` | 20559 | 复制特性探针：OpenGl 头依赖 MSVC 宽松规则 |
| `/opt/occtwrap/work/lp07` | 20408 | AST 重放路径缺陷（148 个冲突） |
| `/opt/occtwrap/work/lp08` | 20713 | 字段探针：MathUtils_Config.hxx 缺 size_t 来源；lp15 起不再作重放来源 |
| `/opt/occtwrap/work/lp09` | 20395 | AST 冲突余下 18 个（immutable_cstring_origin） |
| `/opt/occtwrap/work/lp10` | 20716 | 字段探针：MathUtils 头级前置太晚 |
| `/opt/occtwrap/work/lp11` | 20778 | 标准异常基类探针：sysroot 链接行无 sha256 |
| `/opt/occtwrap/work/lp11-diag-01` | 78 | 索引后探针诊断（缺 translation-units 误报） |
| `/opt/occtwrap/work/lp11-diag-02` | 943 | 索引后探针诊断（通过） |
| `/opt/occtwrap/work/lp12` | 24452 | 生成计划：单平台配置的 Windows 写死值（含 artifacts/diagnostics/emit-01..07） |
| `/opt/occtwrap/work/lp13` | 26642 | bridge 编译：WinHeapAllocator、PackedMap、size_t（含 native -k 0 诊断日志在 /opt/occtwrap/work/lp13-native-k0*.log） |
| `/opt/occtwrap/work/lp14` | 26862 | Visualization 链接：Cocoa_Window typeinfo |
| `/opt/occtwrap/work/lc16-02` | 3734 | 消费矩阵：还原多出 win-x64 目标 |

### 删除结果（2026-11-21）

删除前核对：保留的 lp16、lp15、lc16-03、lp03 的报告里只引用 lp15、lp03、cap-l02 和 deps-03，不引用这 18 个目录。每个目录先把 `workspace/reports`、目录顶层文件、`workspace/artifacts/diagnostics` 下的 .log/.json/.txt（非工作副本目录则取全部 .log/.json/.txt）以及旁边的 `<目录>*.log` 复制到 `G:\proCache\OCCT.CSharp.Wrapper\evidence-archive-20261121-linux\<目录>`，逐文件重算 SHA-256 一致后才删除；哈希在各子目录的 `SHA256SUMS`，汇总在 `summary-01-cap-l01.json` 与 `summary.json`。脚本是 `reports/linux-x64-20261120/scripts/purge_linux_20261121.py`。旁边的 `<目录>*.log` 原件留在原处。

共删除 867176 个文件、约 229567 MiB；保留证据 2822 个文件、约 7543 MiB。发行版内已用空间从 335G 降到 109G。

| 已删除目录 | 删除前文件数 | 删除前 MiB | 保留证据文件数 | 保留证据 MiB |
|---|---:|---:|---:|---:|
| `/opt/occtwrap/work/cap-l01` | 223 | 5 | 2 | 0 |
| `/opt/occtwrap/work/ld01` | 69001 | 1658 | 6 | 6 |
| `/opt/occtwrap/work/lp01` | 49777 | 1101 | 17 | 41 |
| `/opt/occtwrap/work/lp02` | 57724 | 1258 | 18 | 41 |
| `/opt/occtwrap/work/lp04` | 51663 | 920 | 18 | 50 |
| `/opt/occtwrap/work/lp05` | 54449 | 19941 | 18 | 50 |
| `/opt/occtwrap/work/lp06` | 57565 | 20396 | 18 | 50 |
| `/opt/occtwrap/work/lp07` | 56546 | 20248 | 18 | 50 |
| `/opt/occtwrap/work/lp08` | 57970 | 20549 | 18 | 50 |
| `/opt/occtwrap/work/lp09` | 56547 | 20235 | 18 | 50 |
| `/opt/occtwrap/work/lp10` | 57972 | 20552 | 18 | 50 |
| `/opt/occtwrap/work/lp11` | 58054 | 20614 | 18 | 50 |
| `/opt/occtwrap/work/lp11-diag-01` | 111 | 77 | 78 | 4 |
| `/opt/occtwrap/work/lp11-diag-02` | 1217 | 939 | 871 | 214 |
| `/opt/occtwrap/work/lp12` | 59422 | 24284 | 51 | 2319 |
| `/opt/occtwrap/work/lp13` | 88284 | 26421 | 36 | 615 |
| `/opt/occtwrap/work/lp14` | 88286 | 26642 | 35 | 617 |
| `/opt/occtwrap/work/lc16-02` | 2365 | 3727 | 1564 | 3286 |

**映像还没变小。** 删除后又在发行版内运行了 `fstrim -v /`，但 `ext4.vhdx` 仍是 337.6 GiB。`wsl --manage OCCT-Ubuntu-24.04 --set-sparse true` 被 WSL 2.5.9 拒绝（提示稀疏 VHD 因可能损坏数据而停用，只能加 `--allow-unsafe` 强制），AI 没有强制。压缩需要管理员权限，由用户执行，步骤见下面“删除后压缩映像”。

### 必须保留

- `/opt/occtwrap/work/lp03`：当前 OCCT 安装复用来源（--reuse-occt-run）。
- `/opt/occtwrap/work/lp15`：lp16 的 AST 重放来源；重放会回溯校验原始记录（含打包准备诊断 pkg-01）。
- `/opt/occtwrap/work/lp16`：当前 linux-x64 包（feed）与生产记录。
- ~~`/opt/occtwrap/work/lc16-03`~~：已被 lc17-01 取代，2026-11-22 归档报告后已删除。
- `/opt/occtwrap/work/lp17`、`lc17-01`：当前 preview.3 的 linux-x64 包与消费矩阵（D178）。
- `/opt/occtwrap/work/cap-l02`：当前 linux-x64.lock.json 的工具采集证据。
- `/opt/occtwrap/deps/deps-03`、`tools`、`sysroot`：当前 Linux 依赖锁和工具锁的根目录；`downloads`、`third-party`、`wrong-arch-probe-linux-01` 也保留。

### 删除后压缩映像

在发行版里删文件不会让 `ext4.vhdx` 变小。在管理员 PowerShell 中先 `wsl --terminate OCCT-Ubuntu-24.04`（确认没有在跑 Linux 构建），再运行 `Optimize-VHD -Path G:\proCache\OCCT.CSharp.Wrapper\wsl\OCCT-Ubuntu-24.04\ext4.vhdx -Mode Full`（本机已有该命令）；也可用 diskpart 的 `select vdisk file=...`、`attach vdisk readonly`、`compact vdisk`、`detach vdisk`。不要用 `--set-sparse --allow-unsafe`。

## D141 本轮清理结果

`G:\proCache\OCCT.CSharp.Wrapper\s113`、`s115`、`mesh-iterators-20261103-01` 和
`manual-cleanup-20261103-01` 必须保留。s113 是本批全部25模块SWIG来源/产物，s115是最终行为测试源码副本。
已替代的 s111、s112、s114 已完整归档并逐文件校验，另核对当前锁/输入及活动工具进程，列入下表供用户手动删除。
首次失败和成功输入的完整源码、日志与来源均保留在归档中；AI没有删除或移动目录。

## 当前可整目录删除

以下 8 个精确目录已完整归档并逐文件校验，合计 5,119 个文件、2,121,376,000 字节（约 2,023.10 MiB 逻辑大小；实际回收空间受压缩等影响）。各项目的工具、依赖锁、descriptor和活动进程核对日期见JSON；本轮新增三项也核对了s113实际输入，均无当前输入引用；检查时未发现命令行引用这些子树的活动进程。只删除表中精确目录，保留父目录、归档和报告。

| 完整目录 | 文件数 | 逻辑大小 MiB | 原因 | 归档 |
|---|---:|---:|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\dependency-restore-20261029-01\build-01\src\tcl` | 2190 | 84.70 | 已由native-r107-02成功重建替代的首次Tcl安装失败源码 | A1 |
| `G:\proCache\OCCT.CSharp.Wrapper\dependency-restore-20261029-01\build-01\install\tcl` | 5 | 2.13 | 已由native-r107-02成功安装替代的首次Tcl部分安装 | A1 |
| `G:\proCache\OCCT.CSharp.Wrapper\concrete-runtime-20261028-01\run-01` | 447 | 241.66 | 未执行且已被后续资格替代的旧源码准备副本 | A2 |
| `G:\proCache\OCCT.CSharp.Wrapper\concrete-runtime-20261028-01\run-05` | 447 | 241.66 | 未执行且已被后续资格替代的旧源码准备副本 | A3 |
| `G:\proCache\OCCT.CSharp.Wrapper\short-vector-20261029-01\qualification-01\native` | 37 | 18.34 | qualification-02已替代的首轮short原生失败构建；完整保留首次警告/失败归档 | A4 |
| `G:\proCache\OCCT.CSharp.Wrapper\s111` | 652 | 261.41 | D141首轮抽象复制typemap与流参数清单失败的完整源码/失败输入，已由s113替代 | A5 |
| `G:\proCache\OCCT.CSharp.Wrapper\s112` | 686 | 911.78 | D141补跨模块闭包前的成功输入及完整源码，已由s113完整生成替代 | A6 |
| `G:\proCache\OCCT.CSharp.Wrapper\s114` | 655 | 261.43 | 后续fixture源码准备副本，最终源码为s115，生产规则与s113完全相同 | A7 |

## 必须保留的归档

- **A1**：`G:\proCache\OCCT.CSharp.Wrapper\dependency-restore-20261029-01\retired-tcl-build01-01\tcl-failed-source-and-install.zip`；SHA-256：`A1EC4B948E659E1682EBCBF3E5A3885EB615F8E4294CDB2642C18026C8C55DDC`。
- **A2**：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261029-01\archives\concrete-run-01.zip`；SHA-256：`46F8B9DBF9F9234FCBD4C39F768753C30323BD59269A052DF525F61B70C9B3BC`。
- **A3**：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261029-01\archives\concrete-run-05.zip`；SHA-256：`44DF33BB04B2E27A119066C362682F63CE5D679063A98B6C2F249B6F84414926`。
- **A4**：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261029-01\archives\short-native-01.zip`；SHA-256：`8C77AF8F8BFB7334CAAAE8F87B7C52E25C1DC42F72217BB78DC2EA444D167B9C`。

- **A5**：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261103-01\s111-complete-source-and-evidence.zip`；SHA-256：`24C47EB5CB16390B2D7AB7D39670D2EB5ECE86D37E85E7F16C4817BDBED4CC5B`。
- **A6**：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261103-01\s112-complete-source-and-evidence.zip`；SHA-256：`81FB5DF75D66B508F8D50657D87D0A6C414D4A7FB283E926667CF2592C8C975C`。
- **A7**：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261103-01\s114-complete-source-and-evidence.zip`；SHA-256：`71C6770601F78AB8C6DD9326227396BAC4CC9F112407FE8E928BEA3F88FF552E`。

D141三项的逐文件清单、完整归档校验及当前输入/进程复核见 `G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261103-01`。

每个目标的完整文件清单、空目录清单、逐文件 SHA-256、归档校验结果和时间在 `G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261029-01` 下对应 ID 的 JSON 中；总表为 `inventory.json`。两处 Tcl 的原始归档清单在 `G:\proCache\OCCT.CSharp.Wrapper\dependency-restore-20261029-01\retired-tcl-build01-01\archive.json`。两份 concrete 旧 retired-preparations-01 当时只保留了元数据；本轮新建的是包含完整源码副本的归档。short 首次拒绝操作没有产生归档，本轮另建完整归档，没有改写历史失败记录。

## 候选清理目录：目前先保留

以下目录已被后续尝试替代，但尚未完成独有证据的完整归档与依赖复核，**当前不能删除**。完成后再更新为可删；不把父目录下的失败/中断日志一并丢弃。

| 完整目录 | 升为可删的条件 |
|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\p43` | 保留并校验冻结源清单、实际命令、失败/中断与警告日志、终态/观察收据及仍需的上游来源；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\p44` | 保留并校验冻结源清单、实际命令、失败/中断与警告日志、终态/观察收据及仍需的上游来源；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\p45` | 保留并校验冻结源清单、实际命令、失败/中断与警告日志、终态/观察收据及仍需的上游来源；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\p46` | 保留并校验冻结源清单、实际命令、失败/中断与警告日志、终态/观察收据及仍需的上游来源；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\p47` | 保留并校验冻结源清单、实际命令、失败/中断与警告日志、终态/观察收据及仍需的上游来源；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\p48` | 保留并校验冻结源清单、实际命令、失败/中断与警告日志、终态/观察收据及仍需的上游来源；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\c42-01` | 完整归档并校验此前消费者失败/不完整矩阵、发布与来源报告及对应源码；再确认没有当前输入或活动进程引用。 |
| `G:\proCache\OCCT.CSharp.Wrapper\c42-02` | 完整归档并校验此前消费者失败/不完整矩阵、发布与来源报告及对应源码；再确认没有当前输入或活动进程引用。 |

## 当前必须保留

| 完整目录或文件范围 | 原因 |
|---|---|
| `G:\proCache\OCCT.CSharp.Wrapper\p49` | 已终态的历史生产来源；当前仍使用其原头/AST，不能以未修补SDK替代新修补二进制验收 |
| `G:\proCache\OCCT.CSharp.Wrapper\p42` | 上一完整 Pack 候选、26 个实际包、SDK/raw AST 与当前包消费者来源 |
| `G:\proCache\OCCT.CSharp.Wrapper\third-party` | 已按冻结 SHA-256 恢复的官方源归档 |
| `G:\proCache\OCCT.CSharp.Wrapper\native-r107-02` | 当前 Tcl/Tk/FreeType 安装、源码及成功重建/资格来源 |
| `G:\proCache\OCCT.CSharp.Wrapper\native-v01` | 当前冻结 VTK 安装、源码及成功构建来源 |
| `G:\proCache\OCCT.CSharp.Wrapper\native-g03` | 当前冻结 zlib/ANGLE 安装、源码及成功构建来源 |
| `G:\proCache\OCCT.CSharp.Wrapper\dependency-restore-20261029-01` | 当前锁仍引用 build-01\install\rapidjson；保留原始失败日志、运行资格及 Tcl 归档。只能删除上表两处 Tcl 子目录 |
| `G:\proCache\OCCT.CSharp.Wrapper\dotnet-recovery-20261028-01` | descriptor-04 所引用的精确 .NET 10.0.402 工具 |
| `G:\proCache\OCCT.CSharp.Wrapper\dotnet-restore-20261029-01` | 活动 p49 和消费者所引用的 safe-runner.py 及 PATH 保护证据 |
| `G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261029-01` | 本次新建完整归档、精确文件清单与清理台账 |
| `G:\proCache\OCCT.CSharp.Wrapper\package-consumers-20261029-01` | 原包消费的失败、修复、x86 负例与当前验证来源 |
| `G:\proCache\OCCT.CSharp.Wrapper\c42-03` | 本轮真实 wrong-architecture 负例消费者及完整矩阵 |
| `G:\proCache\OCCT.CSharp.Wrapper\unsigned-conversions-20261029-01` | D105 十一类型资格、首次失败、PATH 长窗口失败和后续复验 |
| `G:\proCache\OCCT.CSharp.Wrapper\scalar-domains-20261029-01` | D108 当前标量域编译资格与下一运行输入 |
| `G:\proCache\ocwtools01` | 当前工具锁引用的 Python 等工具及库存；其中 9 个历史拟清理的 .pyc 已纳入冻结库存，不能按旧建议删除 |
| `G:\proCache\ocwvcpkg01` | 当前锁引用的原生工具/依赖输入 |

其余现存项目缓存根目录也继续保留，本轮未完成独有证据归档与可删除性评估。完整根目录快照见 JSON 的 `root_inventory`；存在于 proCache 不代表无用。整个 `G:\proCache\OCCT.CSharp.Wrapper`、上述可删目录的父目录以及归档目录均不在可删范围。

## 历史清理候选：本轮已不存在

这些路径只记录当前不存在，不推断删除者、时间或归档是否仍可用，也不补写为本轮删除成功。

- `G:\proCache\OCCT.CSharp.Wrapper\dependency-tools-test-01`
- `G:\proCache\OCCT.CSharp.Wrapper\dependency-qualification-source-01`
- `G:\proCache\OCCT.CSharp.Wrapper\native-warnings-01`
- `G:\proCache\OCCT.CSharp.Wrapper\native-g01\build`
- `G:\proCache\OCCT.CSharp.Wrapper\native-g02\build`
- `G:\proCache\ocwdeps02`
- `G:\proCache\ocw125`

用户已明确确认曾清理 dependencies-20261028-02 和 third-party；后者现已恢复并被当前锁引用，不在可删列表。历史已完成 100 个目录的清理仍见 `reports/cleanup-20261024.json`，不重复列入待删数量。此前自动审批拒绝原样保留；本轮只完成归档、只读检查与清单，没有换机制重试删除。

## 证据与后续维护

- 作者摘要：`reports/cleanup-20261029-manual.json`；详细总表：`G:\proCache\OCCT.CSharp.Wrapper\manual-cleanup-20261029-01\inventory.json`。
- 本轮归档入口：同目录 `prepare-inventory.py`，只有读取、写入新 ZIP/JSON 及校验逻辑，没有删除或移动操作。
- 用户自行删除后，下次按实际存在性更新台账；在此之前，5 项均记录为 ready_for_user_deletion、deleted=false。
- 长期以后新增废弃目录继续记入此文件与对应 JSON；先保留最终候选、复用输入与独有证据，再交由用户删除。

## 2026-10-30新增候选：先保留，归档后由用户删除

- `G:\proCache\OCCT.CSharp.Wrapper\raw-allocations-20261029-01\run-07`：已被替代的源码准备，含首次新单元fixture上下文。
- `G:\proCache\OCCT.CSharp.Wrapper\raw-allocations-20261029-01\run-08`：已被替代的源码准备，含首次工具路径检查失败上下文。
- `G:\proCache\OCCT.CSharp.Wrapper\raw-allocations-20261029-01\run-09`：首次完整分配索引源码及长路径SWIG失败stage；相同源码已在s01保留。

上述3项暂不具备删除条件，须等当前生成完成后归档并逐文件校验独有证据、复核所有保留引用。AI未删除。`s01`（活动）、`run-10`（新增20类型配置）、整个raw-allocations父目录及其中完整索引/接口/重试日志继续保留，不能连同候选父目录删除。

## 2026-10-30后续源码批次：候选仍须先归档

- `G:\proCache\OCCT.CSharp.Wrapper\s05`：旧迭代器源单元副本。
- `G:\proCache\OCCT.CSharp.Wrapper\s06`：旧迭代器真实语法和输入副本。
- `G:\proCache\OCCT.CSharp.Wrapper\s07`：手动生命周期322单元与首次缺导出宏warningGate失败来源。
- `G:\proCache\OCCT.CSharp.Wrapper\s08`：手动生命周期成功语法/完整输入的来源，当前累计SWIG引用其输入收据。

上述四目录都只是后续候选，`deletion_permitted_now=false`：保留独有源/失败/资格证据，等活动生成结束后完整归档并逐文件校验，再复核引用，由用户删除。当前活动`s09`、`owned-iterators-20261030-01`、`manual-lifetimes-20261030-01`、`swig-cumulative-20261030-01`、全部原始索引/输入与历史生成stage继续保留，不能删除父目录。AI未执行删除。


## 2026-10-31数学向量源码批次：记录后由用户处理

- `G:\proCache\OCCT.CSharp.Wrapper\s10`：首次错误import的源快照。
- `G:\proCache\OCCT.CSharp.Wrapper\s11`：第二次错误module import源快照。
- `G:\proCache\OCCT.CSharp.Wrapper\s12`：类外模板声明身份失败源快照。
- `G:\proCache\OCCT.CSharp.Wrapper\s13`：138个实际原成员体及误查DRAWEXE.dll失败的源快照，资格来源仍被引用。
- `G:\proCache\OCCT.CSharp.Wrapper\s14`：inputs-05成功输入源快照。
- `G:\proCache\OCCT.CSharp.Wrapper\s15`：332项轻量单元及TKFillet语义前置头失败的源快照，单元证据仍被引用。

以上6项只登记后续候选，当前均不能删除，尚未完整归档/逐文件校验或清除保留证据的引用。本轮检查没有相关python/SWIG/Clang/CMake/.NET活动进程；这不替代锁和唯一证据归档。当前`s16`、整个`dynamic-numeric-20261030-01`（含138成员体原AST、各轮诊断/命令与新语义报告）、D115的`s09`和`swig-cumulative-20261030-01`继续保留。AI未执行删除，父目录不在候选范围。


## 2026-10-31 allocator源码批次：先保留，归档后由用户删除

- `G:\proCache\OCCT.CSharp.Wrapper\s17`：原NCollection宏AST解析来源副本。
- `G:\proCache\OCCT.CSharp.Wrapper\s18`：首次收据路径工具失败源副本。
- `G:\proCache\OCCT.CSharp.Wrapper\s19`：336单元与原typeid warning Gate失败来源副本。
- `G:\proCache\OCCT.CSharp.Wrapper\s20`：已通过三模块定点SWIG、原成员归因及累计输入的源副本，仍被引用。

上述4项只登记后续候选，当前不能删除：尚未完成独有证据/全部源文件归档及逐文件校验，来源引用仍需保留。本轮确认没有相关生成/检查活动进程，但不能据此跳过归档与引用复核。当前`s21`、整个`allocator-storage-20261031-01`、原`raw-allocations-20261029-01`过滤AST、数学输入/成员体和D115完整SWIG来源继续保留；AI未执行删除，父目录不在候选范围。


## 2026-10-31直接allocator批次：活动生成目录必须保留

- `G:\proCache\OCCT.CSharp.Wrapper\s21`：上一批最终GC锁保护语法源快照，仍被D117/syntax-04引用；只登记后续候选，未完整归档/逐文件校验及复核引用，当前不能删除。

当前`s22`及其generated/production-generation是活动25模块SWIG来源；整个`allocator-operations-20261031-01`、`swig-cumulative-20261031-01`、D117/D116原始输入及p49 SDK/AST都必须继续保留。检查已确认累计生成父PID5484及真实SWIG子进程活动，不能把源目录或父目录列为可删。AI未删除。


## 2026-10-31异常批次：只登记后续候选，当前均须保留

- `G:\proCache\OCCT.CSharp.Wrapper\s23`：原标准异常支持AST/semantic/traits索引来源，保留原始证据。
- `G:\proCache\OCCT.CSharp.Wrapper\s24`：首轮9模块SWIG及缺OCAF检查头失败来源。
- `G:\proCache\OCCT.CSharp.Wrapper\s25`：实际112异常类型的SWIG与8份复用syntax收据来源，成功source-check04仍直接引用。
- `G:\proCache\OCCT.CSharp.Wrapper\s26`：349项轻量单元与归因列表顺序误判的来源。

以上4项当前不能删除，deletion_permitted_now=false；尚未完成全部源、独有失败/成功证据的完整归档与逐文件校验，也未移除保留引用。本轮精确进程核对无相关python/SWIG/Clang/CMake/.NET活动；当前锁哈希不变，这不替代归档。当前`s27`、已完成全25模块生成的`s22`、整个`exception-support-20261031-01`及`swig-cumulative-20261031-01`、原AST/SDK/工具和support索引全部保留。AI没有删除文件或目录。


## 2026-10-31异常字符串批次：新候选仍未具删除条件

- `G:\proCache\OCCT.CSharp.Wrapper\s27`：D119成功source-check04的来源，原有引用/成功证据保留。
- `G:\proCache\OCCT.CSharp.Wrapper\s28`：D120首轮354单元、数学异常头缺Handle宏的AST失败来源。
- `G:\proCache\OCCT.CSharp.Wrapper\s29`：真实112字面量AST、9模块SWIG及复用syntax来源；D120成功source-check03仍直接引用。

以上3项只登记后续候选，当前不能删除，deletion_permitted_now=false；原完整源、AST、失败与成功日志尚未完整归档并逐文件校验，保留引用未解除。此次已核对当前锁哈希不变及当时无相关生成/检查进程，但这不豁免归档。当前`s30`、完整25模块候选`s22`、整个`exception-cstrings-20261031-01`及D119原输入/support evidence、p49 SDK和工具继续保留，不能删除父目录。AI没有删除文件或目录。


## 2026-10-31重载批次：保留活动s32和全部默认值/失败来源

- `G:\proCache\OCCT.CSharp.Wrapper\s30`：D120成功355单元、source-check03和废弃getter严格审核的源快照，仍被引用。
- `G:\proCache\OCCT.CSharp.Wrapper\s31`：D121首轮361单元旧预期失败、真实默认值AST及定点Handle模板Warning302失败来源；原证据仍被引用。

这2项只登记后续候选，当前不能删除，deletion_permitted_now=false。完整源、AST及失败/成功日志尚未完整归档/逐文件校验，来源引用未解除；当前锁哈希不变，精确s30/s31进程检查无活动作业，不能替代归档条件。当前`s32`正在全25模块SWIG，父34484/真实Python14812，整个`swig-cumulative-20261031-02`、`overload-aliases-20261031-01`（含仍被活动批次使用的qualification02输入、qualification01默认AST）和D119-D120原输入/support evidence、s22旧完整生成/SDK/工具均须保留，禁止删除父目录。AI没有删除。


## 2026-11-01固定数组批次：当前源与生成证据均保留

`s32`及`swig-cumulative-20261031-02`仍有原全25模块SWIG作业，最新精确进程观察在observation-02.json；本批`s33`、`fixed-array-inputs-20261101-01`和原`overload-aliases-20261031-01`是当前输入/生成/轻量检查的直接来源，均不可删除。deletion_permitted_now=false；尚未完整归档逐文件校验，也未解除来源引用。本轮没有新增可立即删除目录，没有执行删除或移动。后续确实废弃时再核对锁、精确活动进程、唯一来源与完整归档并登记，由用户手动删除。


## 2026-11-01内联C-string批次：仅登记未来候选，当前全部保留

`s33`为D122成功来源，`s34`保存D123首轮AST失败与四批已复用证据，`s35`是71声明成功原AST重放的直接来源，`s36`保存372项轻量检查和原签名审核误判的唯一来源。这4项只登记未来候选，deletion_permitted_now=false；当前仍被引用、未完整归档逐文件校验，不能删除。

当前`s37`、整个`inline-cstring-inputs-20261101-01`（含全部原始失败和实际28成员SWIG）、旧数组输入、p49原AST/SDK及工具继续保留；s32和swig-cumulative-20261031-02仍有原全25模块SWIG，00:32:32 JST/IGES进程观察已记录。当前锁/descriptor哈希已登记，这不等于已完成可删除审核。以后满足归档、来源解除、锁/精确进程复核后再列为可删，由用户手动执行。本轮无新增可立即删除目录，AI未删除或移动任何目录。


## 2026-11-01模板观察与s32完整生成终态

原s32全25模块SWIG已自然完成，不再活动；完整生成源码、14417文件哈希清单和两次发布输出审核均继续保留，不能因完成删除唯一来源。当前s39和persistent-template-inputs-20261101-01保存私有访问/存储及51特化原AST证据，全部保留。s37（D123成功来源）和s38（初版模板观察）只登记为未来候选，均deletion_permitted_now=false，仍有来源引用且未完整归档逐文件校验。当前锁和descriptor摘要已登记，不等于获得删除条件；本轮AI没有删除或移动目录，没有新增可立即删除项。


## 2026-11-01容器别名修复与基类语义测量

s39（51特化访问/存储原观察源）和s40（最初377项轻量检查源）仅登记未来候选，仍被引用、未完整归档/逐文件验证，deletion_permitted_now=false。s41、container-aliases-20261101-01和s42、persistent-template-inputs-20261101-01是当前成功语义观察/输入/SWIG的直接来源，全部保留；p49 SDK/原AST及所有历史失败继续保留。本轮无新增可立即删除目录，未执行删除或移动。


## 2026-11-01持久化继承闭包批次

精确目录`G:\proCache\OCCT.CSharp.Wrapper\s43`、`s44`、`s45`、`s46`、`s47`已登记为未来候选：分别保留原不完整CIndex观察、extern实例化诊断、三次重放失败与首次成功源码，仍被直接引用且未完整归档/逐文件校验，deletion_permitted_now=false，当前不能删除。`G:\proCache\OCCT.CSharp.Wrapper\s48`、整个`persistent-template-inputs-20261101-01`、s41当前输入和p49原完整AST/SDK继续保留。实际进程快照本项目工具作业为0，当前锁/descriptor哈希已记录；这不替代归档或解除来源引用。本轮没有新增可立即删除目录，没有执行删除或移动，由用户在以后条件满足后手动删除。


## 2026-11-01公开traits与继承视图批次

`G:\proCache\OCCT.CSharp.Wrapper\s49`登记未来候选：保留首次模板实参头缺失的traits失败及400单元源，仍被直接引用、未完整归档逐文件核验，deletion_permitted_now=false，当前不能删除。`G:\proCache\OCCT.CSharp.Wrapper\s50`为53主体/2批真实traits成功来源，`s51`为继承视图复核与401单元最终源码，`s48`为原继承闭包来源，及整个`persistent-template-inputs-20261101-01`继续保留。实际本项目工具作业0、当前锁/descriptor已记录，不等于目录可删。本轮没有新增可立即删除项，没有执行删除或移动，由用户以后条件满足后手动删除。


## 2026-11-01持久化私有存储访问批次

`G:\proCache\OCCT.CSharp.Wrapper\s52`为174字段首次真实语义测量/404单元源，`s53`为扩展原完整AST的8头存储观察源，`s54`为11私有类型16字段真实测量源，`s55`为190项重放复核与407单元当前源码，及整个`persistent-template-inputs-20261101-01`均是仍使用的直接来源，全部保留。deletion_permitted_now=false；尚未完整归档逐文件核验/解除来源引用，不是可删目录。实际本项目工具作业0、当前锁/descriptor已记录。本轮无新增可立即删除项，没有执行删除或移动；现有未来候选仍按其保留条件由用户以后手动删除。


## 2026-11-01递归owner核心源码批次

`G:\proCache\OCCT.CSharp.Wrapper\s56`为190操作分类与411生成器检查源，`s57`为最终隐藏依赖pin/递归核心及authoritative自pin修复源码，原s52-s55语义字段来源和整个`persistent-template-inputs-20261101-01`均继续被引用，必须保留，deletion_permitted_now=false。新原生源码尚未编译/运行，不能按旧通过报告清理其输入或原始版本。当前项目工具进程0、锁/descriptor已记录；本轮无新增可立即删除项、未执行删除或移动，仍由用户以后条件满足后手动删除。

## 2026-11-02 leaf存储与整类reader源码批次

`G:\proCache\OCCT.CSharp.Wrapper\s58`保留四中性leaf合同/416单元来源，`s59`保留Shape/Location四字段与实际基类关系的唯一语义测量源，`s60`保留194操作分类/418单元源，`s61`保留77种reader源码规则及423单元源；整个`G:\proCache\OCCT.CSharp.Wrapper\leaf-storage-20261102-01`及原p49、s48、s50–s57与D124证据继续使用，全部保留，deletion_permitted_now=false。当前项目工具进程0，锁/descriptor及PATH不变收据已记录；尚未完整归档逐文件核验/解除来源依赖，不能列为可立即删除。本轮新增可立即删除目录0，未执行删除或移动，由用户以后按台账条件手动删除。

## 2026-11-02 持久化工厂与载荷闭包批次

精确目录`G:\proCache\OCCT.CSharp.Wrapper\s62`保存两份原cxx工厂AST入口；`s63`–`s67`保留首次路径类型错误、模板参数JSON缺项、原AST重放及缺头失败的源码；`s68`保存65工厂/262字段成功语义测量，`s69`保存OCAF hook源码/429单元，`s70`保存两私有载荷缺口及测试fixture失败前版本，`s71`保存79接收者/319字段成功测量和414字段reader生成，`s72`保存最终431单元测试fixture修正。整个`persistent-factories-20261102-01`、D127及p49输入/SDK继续被直接引用，全部保留，deletion_permitted_now=false；未完整归档和逐文件核验前不能删除。当前项目工具作业0，锁/descriptor与PATH收据已登记。本轮没有新增可立即删除目录，也未删除或移动；由用户以后按台账条件手动删除。

## 2026-11-02 持久化生产输入与OCAF SWIG批次

`G:\proCache\OCCT.CSharp.Wrapper\s73`保留首次std::exception旧schema检查失败及435单元源，`s74`保留q02的841槽生成和21代理缺失审计来源，`s75`保留限定名修正的中间源码（未执行验证），`s76`为最终53主体/1541新槽输入、OCAF SWIG及437单元源。整个`G:\proCache\OCCT.CSharp.Wrapper\persistent-admission-20261102-01`、D124/D127/D128及p49原AST/SDK仍被source-contract引用，全部保留，deletion_permitted_now=false。缺少完整归档/逐文件核验和解除依赖，当前不能删除；新增可立即删除目录0。实际项目工具进程0，当前锁/descriptor及PATH收据已记录；本轮没有删除或移动，由用户以后按条件手动清理。

## 2026-11-02 模板header定义重放批次

`G:\proCache\OCCT.CSharp.Wrapper\s77`保存48定义原AST重放/442单元源，`s78`保存16新增槽、24恢复默认工厂和OCAF SWIG来源，`s79`保存完整public-base构造资格复核及443单元最终源码。整个`G:\proCache\OCCT.CSharp.Wrapper\header-definitions-20261102-01`、两份D128原factory AST、D124–D129数据及p49SDK继续被引用，全部保留，deletion_permitted_now=false；未完整归档/逐文件核验/解除依赖前不能删除。当前工具进程0，锁/descriptor和PATH收据已记录；新增可立即删除目录0，本轮未删除或移动，由用户以后按条件手动清理。


## 2026-11-02 自有集合迭代器批次

`G:\proCache\OCCT.CSharp.Wrapper\s80`保留首次输出父目录缺失失败和4项定点单元源；`s81`为104新增槽/5模块SWIG及447单元生成源，`s82`为强化header库存/裸引用拒绝和448单元最终源，5合同复核与s81完全一致，未重复生成。整个`G:\proCache\OCCT.CSharp.Wrapper\collection-iterators-20261102-01`、D130输入及其全部原AST/SDK来源继续保留，deletion_permitted_now=false；尚未完整归档逐文件核验或解除依赖。当前工具进程0，锁/descriptor/PATH收据已记录，新增可立即删除目录0；本轮没有删除或移动，由用户以后按条件手动清理。


## 2026-11-02 自有CString返回与可空UTF8批次

`G:\proCache\OCCT.CSharp.Wrapper\s83`为27原cxx索引/早期37方法观察源；`s84`为初始可空输出/5定点单元源，`s85`为38方法、87新槽和7模块SWIG源，`s86`为更严格实际编译器/profile/source/节点资格与emit-only源，`s87`为455单元及38合同/输出规则不变复核源。整个`G:\proCache\OCCT.CSharp.Wrapper\owned-cstrings-20261102-01`、p49原SDK/AST、D130/D131输入均继续保留；deletion_permitted_now=false，尚未完整归档逐文件核验/解除依赖。当前工具进程0，锁/descriptor及PATH收据已记录，新增可立即删除目录0；本轮未删除或移动，由用户以后按条件手动清理。


## 2026-11-02 保留型CString输入与符号批次

`G:\proCache\OCCT.CSharp.Wrapper\s88`保留首次native源归属单元失败、原错误native清单及55形式迁移/实际SWIG源；`s89`为源归属修正/458单元源，`s90`为真实Draw测试源码、最终458单元/55合同复核及独立正确native清单来源。整个`G:\proCache\OCCT.CSharp.Wrapper\retained-cstrings-20261102-01`和原D132/SDK输入继续保留，deletion_permitted_now=false；未完整归档逐文件核验及解除引用。当前工具进程0，锁/descriptor及PATH收据已记录，新增可立即删除目录0；本轮没有删除或移动，用户以后按条件手动清理。


## 2026-11-02 保留型CString值成员与构造类别批次

`G:\proCache\OCCT.CSharp.Wrapper\s91`保留8方法/9形式迁移、两模块实际SWIG、461轻量单元及native用例私有字段误读的原源码；`s92`只修正该源码读取方式，63合同和全部生成规则/原生服务与s91一致，未重复SWIG。整个`G:\proCache\OCCT.CSharp.Wrapper\retained-cstrings-20261102-02`、D133/D132和原SDK/AST来源仍被引用，全部保留，deletion_permitted_now=false；未完整归档逐文件核验及解除依赖。当前项目工具进程0，锁/descriptor及PATH收据已记录，新增可立即删除目录0；本轮未删除或移动，由用户以后按条件手动清理。


## 2026-11-02 ParamSet独立源码修补批次

`G:\proCache\OCCT.CSharp.Wrapper\s93`保留首次诊断换行误判失败、两份真实源选择/重复源拒绝配置及468单元；`s94`保存精确重放、第三配置及全部输入/修补ABI，`s95`只新增SDK复用生产入口单元、最终469单元。整个`G:\proCache\OCCT.CSharp.Wrapper\paramset-overrides-20261102-01`、p49官方原SDK/AST及所有前序输入继续保留，deletion_permitted_now=false；未完整归档逐文件核验和解除直接引用。当前工具作业0，锁/descriptor/PATH收据已记录，新增可立即删除目录0；本轮未删除或移动，由用户以后按条件手动清理。


## 2026-11-02 ParamSet带长度保留输入与追加修补批次

`G:\proCache\OCCT.CSharp.Wrapper\s96`保存472单元、当前两源修补/CMake fixture、1形式迁移和DataExchange实际SWIG。整个`G:\proCache\OCCT.CSharp.Wrapper\paramset-inputs-20261102-01`、s94基准输入及p49原SDK/AST、全部先前失败/来源继续保留，deletion_permitted_now=false；未完整归档逐文件核验和解除引用。当前工具作业0，锁/descriptor/PATH收据已记录，新增可立即删除目录0；本轮未删除或移动，由用户以后按条件手动清理。


## 2026-11-02 字面量/null分支CString批次

`G:\proCache\OCCT.CSharp.Wrapper\s97`、`s98`保存最初源码、原cxx AST与诊断审核来源；`s99`保存审核清单副本路径误判的首次输入失败；`s100`为486单元及43新增槽/7模块SWIG的当前源。整个`G:\proCache\OCCT.CSharp.Wrapper\literal-cstrings-20261102-01`、s96输入和p49原SDK/AST以及全部间接来源继续保留，deletion_permitted_now=false。尚未完整归档逐文件核验或解除引用，新增可立即删除目录0；当前活动工具0，锁/descriptor/PATH收据已记录，AI未删除或移动，由用户以后手动清理。


## 2026-11-02 输出流原别名与原始字节批次

`G:\proCache\OCCT.CSharp.Wrapper\s101`保存初版文本输出/全部SWIG及真实二进制write发现；`s102`保存修正byte[]输入、494单元和最终7模块SWIG。整个`G:\proCache\OCCT.CSharp.Wrapper\stream-aliases-20261102-01`及s100输入、p49原SDK/AST和全部间接来源继续保留，deletion_permitted_now=false。尚未完整归档逐文件核验或解除引用，新增可立即删除目录0；当前活动工具0，锁/descriptor/PATH收据已记录，AI未删除或移动，由用户以后手动清理。


## 2026-11-02 自有内存流批次

`G:\proCache\OCCT.CSharp.Wrapper\s103`、`s104`保存初版规则与原AST/重放，`s105`保存Read大小/SeekOrigin接口迭代源，`s106`保存最终504单元、内存流唯一代理及7模块SWIG。整个`G:\proCache\OCCT.CSharp.Wrapper\memory-streams-20261102-01`、s102输入、p49原SDK/AST及全部间接来源继续保留，deletion_permitted_now=false。尚未完整归档逐文件核验或解除引用，新增可立即删除目录0；当前活动工具0，锁/descriptor/PATH收据已记录，AI未删除或移动，由用户以后手动清理。


## 2026-11-03 流真实调用目标与转发图批次

`G:\proCache\OCCT.CSharp.Wrapper\s107`保存补充库/语义原始解析及fixture首败，`s108`保存直接调用目标源，`s109`保存510检查与53合同图证明，`s110`保存最终7模块SWIG。整个`G:\proCache\OCCT.CSharp.Wrapper\stream-callees-20261103-01`、s106输入、p49原SDK/AST及全部间接来源继续保留，deletion_permitted_now=false。未完整归档逐文件核验及解除引用，新增立即可删目录0；活动工具0，主/补充锁及PATH收据已记录，AI未删除或移动，由用户以后手动清理。


## 2026-11-03 TDF文档游标与集中原生fixture批次

`G:\proCache\OCCT.CSharp.Wrapper\s116`保留首次fixture配置与新增字段审计失败；`s117`保存当前输入/11模块SWIG和524轻量检查；`s118`–`s123`保存fixture准备/弃用诊断及首次运行失败源，`s124`保存最终通过的原生fixture源和补充托管用例/CMake/说明。整个`G:\proCache\OCCT.CSharp.Wrapper\document-cursors-20261103-01`及s113/p49原来源继续保留，deletion_permitted_now=false。本批6场景/8生成guard原生验证成功，全部失败/来源仍被直接引用，尚未完整归档逐文件核验和解除引用，新增可立即删除目录0；无活动作业，AI未删除或移动。


## 2026-11-03 标量引用赋值输入批次

`G:\proCache\OCCT.CSharp.Wrapper\s125`保留当前累计输入和待执行测试源，整个`G:\proCache\OCCT.CSharp.Wrapper\scalar-references-20261103-01`保留首次源码审核别名查找失败及修正核对。s117基准输入、s113实际全量生成和p49原来源继续保留，deletion_permitted_now=false；未完整归档逐文件核验/解除引用。新增可立即删除目录0，无活动工具，AI未删除或移动；本批未生成SWIG或构建/运行测试。


## 2026-11-03 默认标量指针省略输入

`G:\proCache\OCCT.CSharp.Wrapper\s126`及整个`G:\proCache\OCCT.CSharp.Wrapper\default-pointers-20261103-01`保留当前累计输入/来源核对和待执行测试源，s125/s117/s113/p49继续引用；未归档逐文件核验/解除依赖，deletion_permitted_now=false，新增立即可删0。无活动工具，AI未删除或移动。


## 2026-11-12 调用期回调与异常来源输入

`G:\proCache\OCCT.CSharp.Wrapper\s127`保留首轮HSequence登记键检查失败，`s128`保留首轮成功累计输入与源码，`s129`保留最终累计输入、准确C#合同及支持payload。整个`G:\proCache\OCCT.CSharp.Wrapper\scoped-callbacks-origin-20261112-01`与s126/s117/s113/p49来源继续引用。当前未完整归档及解除依赖，deletion_permitted_now=false，新增立即可手动删除目录0。终态观察项目工具0、原生资源空闲。AI未删除或移动目录。


## 2026-11-12 TopoDS游标及ShapeSet输入流

`G:\proCache\OCCT.CSharp.Wrapper\s130`保存主动停止的低效source检查与原部分输入，`s131`保存额外空sentinel预期失败，`s132`保存规范化前资格失败，`s133`保存最终累计输入与源码。整个`G:\proCache\OCCT.CSharp.Wrapper\topology-cursor-streams-20261112-01`及s129/s126/s117/s113/p49继续引用。未完整归档或解除依赖，deletion_permitted_now=false，新增立即可手动删除0，终态项目工具0、原生资源空闲。AI未删除或移动目录。


## 2026-11-12 受限捕获与可写引用赋值

`G:\proCache\OCCT.CSharp.Wrapper\s134`保留首轮成功输入与早期buffer/父依赖清单，`s135`保存最终累计输入、seek/tell与独立寿命赋值资格。整个`G:\proCache\OCCT.CSharp.Wrapper\bounded-value-references-20261112-01`及s133/s129等来源继续引用。未完整归档或解除依赖，deletion_permitted_now=false，新增立即可手动删除0。终态项目工具0、原生资源空闲，AI未删除或移动目录。


## 2026-11-12 BRepFeat_Form状态快照

`G:\proCache\OCCT.CSharp.Wrapper\s136`保存当前累计输入和原builder状态资格源，整个`G:\proCache\OCCT.CSharp.Wrapper\feature-form-state-20261112-01`保存源码/输入核对与准确消费合同。s135及全部旧来源继续引用。尚未完整归档或解除依赖，deletion_permitted_now=false，新增立即可手动删除0。终态项目工具0、原生资源空闲，AI未删除或移动目录。


## 2026-11-12 调用期adaptor参数

`G:\proCache\OCCT.CSharp.Wrapper\s137`保留首轮成功输入及消费签名摘要核对失败来源，`s138`保存最终累计输入和准确C#合同。整个`G:\proCache\OCCT.CSharp.Wrapper\call-borrowed-transients-20261112-01`及s136等旧来源继续引用。尚未完整归档或解除依赖，deletion_permitted_now=false，新增可立即手动删除0。终态项目工具0，本轮未启动native作业。


## 2026-11-12 曲线及曲面复制构造

`G:\proCache\OCCT.CSharp.Wrapper\s139`保存四个原生复制构造的当前累计输入、准确C#合同及源码资格。整个`G:\proCache\OCCT.CSharp.Wrapper\transient-copies-20261112-01`及s138等来源继续引用。尚未完整归档或解除依赖，deletion_permitted_now=false，新增可立即手动删除0。终态项目工具0，本轮未启动native作业。


## 2026-11-12 精确动态类型方案

`G:\proCache\OCCT.CSharp.Wrapper\native-type-audit-20261112-01`保留原守卫24个目标、现有输入及查询缺口的源码核对证据。当前继续引用，新增可立即手动删除0。


## 2026-11-12 曲面局部性质别名

`G:\proCache\OCCT.CSharp.Wrapper\s140`保留首轮源码检查失败，`s141`保留当前累计输入。`G:\proCache\OCCT.CSharp.Wrapper\surface-properties-20261112-01`及全部来源继续引用。新增可立即手动删除0。


## 2026-11-16 精确类型与等弧长采样

`G:\proCache\OCCT.CSharp.Wrapper\s142`保留首次alias身份检查失败，`s143`保存最终累计输入、准确C#合同及源码身份。整个`G:\proCache\OCCT.CSharp.Wrapper\types-and-sampling-20261112-01`及s141等旧来源继续引用。尚未完整归档或解除依赖，新增可立即手动删除0。终态项目工具0，本轮未启动native作业。


## 2026-11-16 原生完整版本字符串

`G:\proCache\OCCT.CSharp.Wrapper\s144`保留首轮检查失败，`s145`保留当前累计输入。`G:\proCache\OCCT.CSharp.Wrapper\native-version-20261116-01`保存源码/版本导出及输入核对证据。来源继续引用，新增可立即手动删除0，终态项目工具0，本轮未启动native作业。


## 2026-11-16 XDE合同核对

`G:\proCache\OCCT.CSharp.Wrapper\xde-contract-audit-20261116-01`保存17份实际生成C#、44份原源码、原应用扩展与缺口合同哈希。来源继续引用，新增可立即手动删除0。


## 2026-11-16 STEP原路径流输入

`G:\proCache\OCCT.CSharp.Wrapper\s146`保留首轮声明资格失败，`s147`保留当前累计输入。整个`G:\proCache\OCCT.CSharp.Wrapper\step-reader-stream-20261116-01`与来源继续引用，新增可立即手动删除0，终态项目工具0，本轮未启动native作业。


## 2026-11-16 持久化driver回调

`G:\proCache\OCCT.CSharp.Wrapper\s148`保留首次JSON变量遮蔽失败，`s149`保留中间成功输入，`s150`保留最终原XML节点identity与累计输入。整个`G:\proCache\OCCT.CSharp.Wrapper\persistence-callbacks-20261116-01`与来源继续引用。尚未完整归档或解除依赖，新增可立即手动删除0，终态项目工具0，本轮未启动native作业。


## 2026-11-16 原descriptor名称

`G:\proCache\OCCT.CSharp.Wrapper\s151`及`G:\proCache\OCCT.CSharp.Wrapper\descriptor-name-20261116-01`保存当前输入与名称存储资格，继续引用，新增可立即手动删除0。
