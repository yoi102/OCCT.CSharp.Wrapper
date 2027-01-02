# 多平台公开分发方案（`win-x64` Desktop / `win-x64` GLES / `linux-x64`）

## 1. 背景与硬约束

多轮跨 RID 托管契约比对（`p105` vs `lp39`、`p106` vs `lp40`、`p107` vs `lp41`、`p113` vs `lp43`）已确认三套构建存在真实平台 API 与枚举底层宽度差异（`D3DHost`、`WNT_*`/`Xw_*` 及 MSVC/Clang 无作用域枚举宽度差异），因此**不合并为单一多 RID 包**。

同时，公开发布需满足以下体积与生态约束：

| 平台配置 | 包数 | 合计体积（`preview.28`） | 最大单包（`Modeling`） | 关键平台限制核对 |
|---|---:|---:|---:|---|
| `win-x64` Desktop | 9 | 116.08 MiB | 41.77 MiB | 低于 NuGet.org 250 MiB 单包上限 |
| `win-x64` GLES | 9 | 117.96 MiB | 41.77 MiB | 低于 NuGet.org 250 MiB 单包上限 |
| `linux-x64` | 9 | 276.38 MiB | **105.26 MiB** | **超过 GitHub Git 100 MB 单文件限制**；远低于 NuGet.org（250 MiB）与 GitHub Release（2 GiB）上限 |

**未采用的托管方案及原因**：
- **GitHub Packages NuGet (`https://nuget.pkg.github.com/<owner>/index.json`)**：即使公开仓库也**强制消费端配置 GitHub PAT（`read:packages`）鉴权**，对开源消费者门槛极高；且单一 owner 命名空间下同 ID/同版本包仍会冲突。
- **GitHub Pages Git 托管 `.nupkg`**：`linux-x64` 的 `Modeling` 单包 105.26 MiB 超过 GitHub Git 100 MB 限制，且超过 GitHub Pages 1 GiB 站点软限额。

---

## 2. 双轨公开分发架构（D198）

### 轨道一（`8.0.1-preview.28` 即刻生效）：NuGet.org（桌面）+ GitHub Prerelease 按平台离线 Feed 归档

- **`win-x64` Desktop**：直接发布在 [NuGet.org](https://www.nuget.org/)（包 ID `OCCT.Wrapper.*`，9 包）。
- **`win-x64` GLES 与 `linux-x64`**：随 [GitHub Prerelease `v8.0.1-preview.28`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.28) 附带独立 feed 归档、逐包 `SHA256SUMS.txt` 与完整 LGPL 2.1 对应源码（`occt-8.0.1.tar.gz` + `OCCT.CSharp.Wrapper-8.0.1-preview.28-source.tar.gz`）。
- 消费方式：下载并校验对应平台归档，解压至本地目录后通过 `NuGet.Config` `<packageSourceMapping>` 锁定 `OCCT.Wrapper.*` 指向本地源（同机同时消费桌面与 GLES/Linux 时使用独立 `--packages` 缓存目录隔离）。

### 轨道二（`8.0.1-preview.29+` 已上线）：按 Profile 区分 NuGet.org 包 ID（免鉴权零冲突）

自 **`8.0.1-preview.29`** 起（全部 27 包已提交至 [NuGet.org](https://www.nuget.org/)，离线归档与 LGPL 2.1 对应源码同步发布于 [GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29)），生成器通过各生产配置的 `package_id_prefix` 字段为三个平台分配互不冲突的 NuGet 包 ID 前缀，使三套包均能**直接发布到 NuGet.org 免鉴权消费**，同时保持 C# 命名空间（`OCCT`）、托管程序集文件名（`OCCT.Wrapper.<Module>.dll`）与原生桥接名完全一致：

| 平台配置 | 配置文件 | `package_id_prefix` | 示例包 ID（推荐默认 / 全量） | 托管命名空间与程序集 |
|---|---|---|---|---|
| `win-x64` Desktop | `generator/config/production.json` | `OCCT.Wrapper` | `OCCT.Wrapper.Essentials` / `OCCT.Wrapper.All` | `OCCT` / `OCCT.Wrapper.<Module>.dll` |
| `win-x64` GLES | `generator/config/production-gles.json` | `OCCT.Wrapper.GLES` | `OCCT.Wrapper.GLES.Essentials` / `OCCT.Wrapper.GLES.All` | `OCCT` / `OCCT.Wrapper.<Module>.dll` |
| `linux-x64` | `generator/config/production-linux-x64.json` | `OCCT.Wrapper.Linux` | `OCCT.Wrapper.Linux.Essentials` / `OCCT.Wrapper.Linux.All` | `OCCT` / `OCCT.Wrapper.<Module>.dll` |

#### 核心实现不变量
1. **MSBuild `.targets` 文件名严格匹配 `<PackageId>`**：打包自动生成 `buildTransitive/<PackageId>.targets`（及 `netstandard2.0` 配套的 `build/<PackageId>.targets`），确保 NuGet 自动导入 `occt/native/` 复制与架构校验目标。
2. **包间依赖图保持隔离闭环**：`OCCT.Wrapper.GLES.*` 仅依赖同版本 `OCCT.Wrapper.GLES.*`；`OCCT.Wrapper.Linux.*` 仅依赖同版本 `OCCT.Wrapper.Linux.*`，绝不跨 profile 混用。
3. **跨平台单工程条件引用（`8.0.1-preview.29+`）**：同一份 C# 业务代码无需改动源码，仅在 `.csproj` 中按目标平台切换包前缀：

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <OcctVersion>8.0.1-preview.29</OcctVersion>
    <!-- 可按需切为 OCCT.Wrapper（win-x64 桌面）、OCCT.Wrapper.GLES 或 OCCT.Wrapper.Linux -->
    <OcctPackagePrefix Condition="'$(RuntimeIdentifier)' == 'linux-x64'">OCCT.Wrapper.Linux</OcctPackagePrefix>
    <OcctPackagePrefix Condition="'$(OcctPackagePrefix)' == ''">OCCT.Wrapper</OcctPackagePrefix>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="$(OcctPackagePrefix).Essentials" Version="[$(OcctVersion)]" />
  </ItemGroup>
</Project>
```

4. **全量验证与 LGPL 2.1 合规不变**：每次公开推送任何平台的包组到 NuGet.org 前，该平台仍须完成对应版本的完整本机构建、包检查、消费矩阵验证，并在同版本 GitHub Release 附带 `occt-8.0.1.tar.gz`、仓库源码归档及 `SHA256SUMS.txt`。
5. **包名保留建议**：首次向 NuGet.org 推送 `OCCT.Wrapper.GLES.*` 与 `OCCT.Wrapper.Linux.*` 前，建议在 NuGet.org 账号设置中申请保留 `OCCT.Wrapper.*` 命名空间前缀（涵盖所有子前缀）。
