<p align="center">
  <img src="packages/icon.png" alt="OCCT.CSharp.Wrapper" width="96" height="96" />
</p>

# OCCT.CSharp.Wrapper

[English](README.md) | [简体中文](README.zh-CN.md) | **日本語**

**`.NET 6 / 7 / 8 / 9 / 10 / 11`**、**`.NET Standard 2.0 / 2.1`**、および **64 ビット `.NET Framework 4.6.2–4.8.1`**（デュアルベース `net6.0;netstandard2.0`）向けの **Open CASCADE Technology（OCCT 8.0.1）** モジュール式 SWIG C# ラッパーです。

`OCCT.CSharp.Wrapper` は、OCCT の CMake メタデータおよび Clang AST 解析から、SWIG C# コード生成、純粋な C++ ネイティブブリッジ（C++/CLI 不使用）、機能別のモジュール式 NuGet パッケージ構築までを一貫して自動化し、デスクトップ OpenGL と OpenGL ES の両プロファイルを通じて上流 OCCT の全 75 ターゲットをカバーします。

> **現在のステータス**：最新の公開済み MIT プレリリースは **`8.0.1-preview.29`**（D198、デュアルベース `net6.0;netstandard2.0` + 統一 **`occt/native/`** 配置 + プロファイル別 NuGet パッケージ ID）です。`win-x64` デスクトップ（`OCCT.Wrapper.*`）・`win-x64` GLES（`OCCT.Wrapper.GLES.*`）・`linux-x64`（`OCCT.Wrapper.Linux.*`）の **全 27 / 27 パッケージ** を [NuGet.org](https://www.nuget.org/) へ提出済み（現在は未署名、[docs/distribution.md](docs/distribution.md) 参照）、[GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29) にはオフラインフィードアーカイブと LGPL 2.1 対応ソースを添付しています。`8.0.1-preview.28` と `8.0.1-preview.29` の両方で 3 プラットフォーム完全ローカル検証（厳密 `REGEN-01` 15,579/15,579 差分ゼロ、`.NET 6–11` / `netstandard2.0` / `.NET Framework 4.6.2–4.8.1`、自動 + オーナー手動 `Viewer.Wpf` UI、セルフホスト CI [Run `52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174)、自己署名ローカル検証 `sign-smoke-20261231-02`）を完了済みです。残る外部ゲートは独立クリーン環境 `CONSUME-02` と `8.0.1-preview.30+` 向けの公的 CA 署名導入のみです（[docs/signing.md](docs/signing.md)・[docs/release-checklist.md](docs/release-checklist.md)）。

---

## 主な特徴

- **OCCT 8.0.1 の全面カバー**：OCCT の `adm/MODULES` と `PACKAGES.cmake` メタデータおよび Clang AST 解析を併用し、デスクトップ版と GLES 版の和集合で上流 **75** ターゲット・**25** モジュールを網羅しています（`win-x64` デスクトップ版では生成・ネイティブコンパイル・マネージドコンパイルともに **179,602** メンバー、`pending: 0`）。
- **純粋 C++ ブリッジ + マルチ TFM P/Invoke + 統一 `occt/native/` 配置**：**SWIG 4.5.1** と標準 C++17 ネイティブブリッジ（`OCCT.Wrapper.<Module>.Native`）で構成され、C++/CLI（`/clr`）に依存しません。`net6.0;netstandard2.0` のデュアルベースで `.NET 6–11+`（外部 NuGet 依存ゼロ）、`.NET Standard 2.0 / 2.1`、64 ビット `.NET Framework 4.6.2–4.8.1`（`OCCT.Wrapper.Modeling` の `netstandard2.0` のみ `System.Memory 4.5.5` に依存）に対応し、すべてのネイティブブリッジ・OCCT Toolkit・サードパーティライブラリ・`DRAWEXE` を **`occt/native/`** に集約配置して実行ファイル直下をクリーンに保ちます。
- **決定的な所有権管理とメモリ安全性**：
  - `Handle_<T>` プロキシは OCCT の侵入型 Handle を管理し、`Standard_Transient` を直接 `delete` しません。
  - 値返却は安全にコピーされ、変更可能参照・借用ビュー・参照保持・C# デリゲートによる評価コールバックに明示的なライフタイム規約を適用します。
  - すべての P/Invoke ネイティブ入口で例外を変換し、`Dispose()` は冪等かつ解放後の不正呼び出しをネイティブ側到達前に拒否します。
- **モジュール式 NuGet 配布**：25 個のモジュールアセンブリとネイティブブリッジを **7** つの機能別パッケージと **2** つの依存専用メタパッケージ（`Essentials` / `All`）として配布します。公開型はすべて統一された `OCCT` 名前空間に配置されます。
- **設定可能なローカル作業ディレクトリ**：分離ビルドコピー・キャッシュ・大容量中間成果物は既定で**本リポジトリ内の `.work/` フォルダ**に作成され、CLI オプション・環境変数・Git 管理外の設定ファイルで任意の場所へ変更できます。

---

## 技術ベースライン

| 項目 | ベースライン |
|---|---|
| ラッパーバージョン | `8.0.1-preview.29`（固定 OCCT バージョン + `-preview.N`） |
| 上流 OCCT | `8.0.1`（`V8.0.1`、commit `b8f597c677811d1f9f4d8a97f5ae2825c0353a42`） |
| バインディング生成器 | `SWIG 4.5.1`（`v4.5.1`、commit `88649f559942c29a228fa783dd01581e217bcb20`）+ Clang AST |
| ターゲットフレームワーク | デュアルベース **`net6.0;netstandard2.0`** — `.NET 6 / 7 / 8 / 9 / 10 / 11`、`.NET Standard 2.0 / 2.1`、64 ビット `.NET Framework 4.6.2–4.8.1` に対応（WPF サンプルは `net6.0-windows`–`net11.0-windows` 検証済み） |
| C++ 標準 | `C++17`（Release、Windows は動的 CRT） |
| ローカル検証済み RID | `win-x64`（デスクトップ OpenGL / GLES）、`linux-x64`（Ubuntu 24.04 / glibc 2.39 ベースライン） |
| 対応予定 RID（未検証） | `linux-arm64`、`osx-x64`、`osx-arm64` |
| ラッパーライセンス | **MIT**（[LICENSE](LICENSE)）／同梱 OCCT は **GNU LGPL 2.1 + OCCT Exception** |

---

## NuGet パッケージ構成

SWIG 生成・型所有権・マネージドアセンブリ・ネイティブブリッジの単位はモジュール（25 個）のまま維持し、配布単位である NuGet パッケージは製品境界ごとにグループ化しています。ネイティブバイナリやリソースの重複同梱は行いません。

| NuGet パッケージ | 含まれるモジュール | 主な用途 |
|---|---|---|
| `OCCT.Wrapper.Modeling` | `Foundation`, `Geometry`, `Topology`, `Modeling`, `Mesh` | 基礎数学、曲線・曲面、B-Rep モデリング、ブーリアン演算、メッシュ生成 |
| `OCCT.Wrapper.Visualization` | `Visualization`, `MeshVS` | AIS、V3d、Graphic3d、メッシュ表示 |
| `OCCT.Wrapper.Rendering` | `Rendering`, `D3DHost` *（win-x64 デスクトップ）* / `Rendering` *（GLES・linux-x64）* | OpenGL / GLES レンダリングバックエンド |
| `OCCT.Wrapper.OCAF` | `OCAF`, `TObj` | ドキュメントフレームワーク、ラベル、属性、トランザクション、永続化 |
| `OCCT.Wrapper.DataExchange` | `DataExchange`, `STEP`, `XDE`, `IGES`, `STL`, `VRML`, `OBJ`, `PLY`, `GLTF`, `MeshExchange`, `Cascade`, `Express` | CAD・メッシュ入出力、XDE アセンブリ |
| `OCCT.Wrapper.IVtk` | `IVtk` | VTK 9.3 可視化連携 |
| `OCCT.Wrapper.Draw` | `Draw` | OCCT Draw テストハーネス（`DRAWEXE`） |
| `OCCT.Wrapper.Essentials` *（メタ）* | `Modeling`, `Visualization`, `Rendering`, `OCAF`, `DataExchange` に依存 | 一般的な CAD アプリ向けの推奨構成（VTK・Draw を除外） |
| `OCCT.Wrapper.All` *（メタ）* | `Essentials`, `IVtk`, `Draw` に依存 | OCCT 全モジュール構成 |

> **RID ごとの独立配布**：RID 間マネージド契約比較（`p113` 対 `lp43`）により、プラットフォーム固有モジュール（`D3DHost`、`WNT_*`/`Xw_*`）や MSVC／Clang 間の列挙型基底幅の差異が確認されています。そのため `win-x64` デスクトップ、`win-x64` GLES、`linux-x64` はそれぞれ独立した単一 RID フィードとして配布します。アプリケーション全体で同一バージョン・同一 RID／プロファイルを使用してください。詳細は [packages/README.md](packages/README.md) と [docs/release-policy.md](docs/release-policy.md) を参照してください。

---

## クイックスタート

### 1. パッケージ参照

[NuGet.org](https://www.nuget.org/)（`win-x64` デスクトップ プレリリース）またはローカル候補フィードから厳密なバージョンと対象 RID を指定して参照します。

```xml
<!-- モダン .NET（net6.0 / net7.0 / net8.0 / net9.0 / net10.0 / net11.0） -->
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <RuntimeIdentifier>win-x64</RuntimeIdentifier>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="OCCT.Wrapper.Essentials" Version="[8.0.1-preview.28]" />
  </ItemGroup>
</Project>
```

**64 ビット `.NET Framework 4.6.2–4.8.1`**（SDK スタイル `PackageReference`）では `<PlatformTarget>x64</PlatformTarget>` と `<Prefer32Bit>false</Prefer32Bit>` を指定するだけで、パッケージ内の `buildTransitive/` ターゲットがすべての対応 `.NET`／`.NET Framework` 向けにネイティブライブラリとリソースを `occt/native/`・`occt/` へ自動配置し、`PlatformTarget=x86` や不一致な `RuntimeIdentifier` をビルド時に拒否します。共通クラスライブラリは `netstandard2.0` を直接ターゲットにできます。

.NET CLI から追加する場合：

```powershell
dotnet add package OCCT.Wrapper.Essentials --version 8.0.1-preview.28
```

### 2. 最小 C# サンプル（直方体を作成して STEP 出力）

```csharp
using OCCT;

OcctRuntime.Initialize();

using var builder = new BRepPrimAPI_MakeBox(10, 20, 30);
using var shape = builder.Shape();
if (!builder.IsDone())
    throw new InvalidOperationException("Box construction failed.");

using var props = new GProp_GProps();
BRepGProp.VolumeProperties(shape, props, true, false, false);
Console.WriteLine($"Volume: {props.Mass():R}");

using var writer = new STEPControl_Writer();
if (writer.Transfer(shape, STEPControl_StepModelType.STEPControl_AsIs) != IFSelect_ReturnStatus.IFSelect_RetDone)
    throw new InvalidOperationException("STEP transfer failed.");
if (writer.Write("box.step") != IFSelect_ReturnStatus.IFSelect_RetDone)
    throw new IOException("STEP write failed.");
```

### 実行時の注意点

- OCCT ネイティブ API を呼び出す前に必ず `OcctRuntime.Initialize()` を実行し、統一された `occt/` フォルダ（`occt/native/`、`occt/manifests/`、`occt/<resources>/`）を保持してください。実行ファイル直下にはネイティブ DLL/SO を配置しません。
- 所有権を持つプロキシは `using` 等で確実に `Dispose()` してください。同一インスタンスに対するメソッド呼び出しと `Dispose()` の並行実行はサポート対象外です。
- **Windows 前提条件**：自己完結型（self-contained）`.NET` 発行であっても、実行環境には **Microsoft Visual C++ x64 Runtime** が別途必要です。
- **Linux 前提条件**：`linux-x64` パッケージは Ubuntu 24.04（`glibc 2.39` / `libstdc++`）を基準にビルドされています。

---

## サンプルプロジェクト

独立したサンプルソリューション [OCCT.CSharp.Wrapper.Samples.slnx](OCCT.CSharp.Wrapper.Samples.slnx) は、ソースプロジェクト参照ではなく生成済み `.nupkg` を `PackageReference` で直接利用します。

| サンプル | ターゲット | 内容 |
|---|---|---|
| [samples/ModelingStep](samples/ModelingStep) | `net10.0` / `win-x64` | 10×20×30 の直方体を生成し、形状検証・体積計測のうえ STEP 出力 |
| [samples/XdeAssembly](samples/XdeAssembly) | `net10.0` / `win-x64` | 名前・色・配置を持つ複数インスタンスの XDE アセンブリを作成し STEPCAF 出力 |
| [samples/MeshExport](samples/MeshExport) | `net10.0`（既定 `win-x64`） | 直方体または読み込み STEP ファイルをメッシュ化し OBJ 出力 |
| [samples/EssentialsSuite](samples/EssentialsSuite) | `net10.0` / `win-x64` | `OCCT.Wrapper.Essentials` のみを参照し、23 モジュール読込・STEP 往復・メッシュ・OpenGL コンテキストを検証 |
| [samples/Viewer.Wpf](samples/Viewer.Wpf) | `net10.0-windows` / `win-x64` | バックグラウンド STEP 読込・回転・ズーム・全体表示を備えた WPF `Viewport3D` ビューア |

復元・発行・実行手順とビューアのライフタイム設計は [samples/README.md](samples/README.md) を参照してください。

---

## ソースからのビルド

### 設定可能なローカル作業コピー／キャッシュディレクトリ

分離ビルドコピー、キャッシュ、大容量中間成果物は、特定のドライブに固定せず、**既定で本リポジトリ直下の `.work/`** に作成されます（[generator/config/workspace.json](generator/config/workspace.json) で定義され、`.gitignore` 対象かつ `source_inventory` 除外対象です）。

別のドライブや短いパスへ移動したい場合は、以下の優先順位（上から優先）で設定できます。

1. **CLI オプション**：`tools/New-LocalWorkspace.py` に `--cache-root <パス>`（または明示的な `--output <パス>`）を指定
2. **環境変数**：`OCCTWRAP_CACHE_ROOT`
3. **ローカル上書き設定ファイル（Git 管理外・ソース指紋に影響なし）**：`artifacts/local-workspace.json` を作成（または環境変数 `OCCTWRAP_WORKSPACE_CONFIG` で任意の JSON ファイルを指定）：
   ```json
   {
     "cache_root": "D:/work/occt-wrapper"
   }
   ```
4. **リポジトリ既定設定**：[generator/config/workspace.json](generator/config/workspace.json)（`"cache_root": ".work"`、リポジトリルート基準で解決）

> **Windows のパス長に関するヒント**：フル OCCT + SWIG ビルドでは深いパスが生成されます。Windows で長いパス（`LongPathsEnabled`）が無効な場合は、短い `--run-id`（例：`w01`）を使うか、`OCCTWRAP_CACHE_ROOT`／`artifacts/local-workspace.json` に短いパスを設定してください。

### ビルド要件

- **Windows（`win-x64`）**：PowerShell 7.4+、`.NET SDK 10.0.402`、MSVC v143（`14.44`）、Windows SDK `10.0.26100.0`、CMake `4.4.2`、Ninja `1.13.2`、Clang、Python 3.12、SWIG 4.5.1。固定ロック：[versions/production/win-x64.lock.json](versions/production/win-x64.lock.json)。
- **Linux（`linux-x64`）**：POSIX `sh`、`.NET SDK 10.0.402`、Clang + LLD、Ubuntu 24.04 sysroot、CMake、Ninja、Python 3.12、SWIG 4.5.1。固定ロック：[versions/production/linux-x64.lock.json](versions/production/linux-x64.lock.json)。
- 各ビルドマシンで明示的なツール記述 JSON（テンプレート：`versions/tool-descriptor.*.example.json`）を用意し、`tools/delivery.py capture-tools` で固定ツールロックと照合します。

### プロダクションビルド手順

**Windows（PowerShell 7.4+）：**

```powershell
# 1. 分離作業コピーを作成（既定では <リポジトリ>/.work/<run-id>/workspace）
& <Pythonパス> ./tools/New-LocalWorkspace.py --run-id <run-id>

# 任意：環境変数または CLI オプションでカスタムキャッシュ先を指定
# $env:OCCTWRAP_CACHE_ROOT = 'D:/work/occt-wrapper'
# & <Pythonパス> ./tools/New-LocalWorkspace.py --cache-root D:/work/occt-wrapper --run-id <run-id>

# 2. 作成した作業コピー内で Pack を実行（デスクトップ OpenGL）
Set-Location ./.work/<run-id>/workspace
pwsh -NoProfile -File ./build.ps1 `
  -Profile Production -Action Pack -Modules All `
  -Python <Pythonパス> `
  -ToolDescriptor <ローカルツール記述.json> `
  -ToolchainLock versions/production/win-x64.lock.json `
  -RunId <run-id>

# Windows GLES バックエンドをビルドする場合は次を追加：
# -ProductionConfig generator/config/production-gles.json
```

**Linux（`linux-x64`）：**

```sh
python3 ./tools/New-LocalWorkspace.py --run-id <run-id>
cd ./.work/<run-id>/workspace
OCCTWRAP_PYTHON=/absolute/path/to/python3 sh ./build.sh \
  --config generator/config/production-linux-x64.json \
  --descriptor /absolute/path/to/linux-tool-descriptor.json \
  --tool-lock versions/production/linux-x64.lock.json \
  --run-id <run-id> --action Pack
```

- `build.ps1` / `build.sh` は固定入力の検証、OCCT のビルドとインストール、Clang AST 解析、SWIG 生成、ネイティブ／マネージド両側のビルド、バイナリ・パッケージ検査を実行し、9 つの `.nupkg` を `artifacts/production/<rid>/<run-id>/feed/` に出力します（ログは `reports/runs/<run-id>/`）。
- パッケージ消費マトリクス（`tools/Test-ProductionConsumers.ps1` / `tools/Test-ProductionConsumers.py`）、サンプル検証（`tools/Test-ProductionSamples.py`）、不変候補パッケージ整理（`tools/delivery.py candidate`）は独立したコマンドとして提供されています。詳細は [docs/delivery.md](docs/delivery.md) と [docs/generator.md](docs/generator.md) を参照してください。
- `generated/` 配下は手動編集せず、生成ルール・`.i` インターフェース・typemap・ネイティブアダプタを修正して再生成してください。
- 27 プロジェクトのメインソリューションは [OCCT.CSharp.Wrapper.sln](OCCT.CSharp.Wrapper.sln)、履歴用の P0/P1 最小プローブは [OCCT.CSharp.Wrapper.Bootstrap.sln](OCCT.CSharp.Wrapper.Bootstrap.sln)（`-Profile Bootstrap`）に分離されています。

### 生成器ユニットテスト

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:DOTNET_ADD_GLOBAL_TOOLS_TO_PATH = '0'
& <Pythonパス> -m unittest discover -s tests/Generator.Tests -p "test_*.py"
```

---

## 検証状況とリリース境界

本プロジェクトでは、生成・コンパイル・ローカル消費・クリーン環境・UI・CI・公開リリースの各段階を独立して記録し、ある段階の成功をもって別段階の完了とみなしません。

### 最新ローカル検証済み・公開候補：`8.0.1-preview.29`（D198・MIT・`net6.0;netstandard2.0` + `occt/native/` + プロファイル別パッケージ ID）

| プロファイル / RID（NuGet 接頭辞） | ビルド / 消費マトリクス | 生成・両側コンパイル済みメンバー | 検証済みターゲットフレームワーク・追加検証 |
|---|---|---|---|
| `win-x64` デスクトップ（`OCCT.Wrapper.*`） | `p114` / `cp114-01` + `mtfm114-01` + `s114-01` + `ui114-02` | 179,602（`pending: 0`；ネイティブ・`net6.0`・`netstandard2.0` 全帰属） | 全量スイープ `cp114-01` **177,015 / 179,602**（10/10、ルート直下ネイティブ 0）；厳密 `REGEN-01` `p114` 対 `r114` **15,579 / 15,579** 差分ゼロ；`.NET 6.0–11.0`（6/6 + 6 版 `Viewer.Wpf`）；`.NET Standard 2.0` 両ホスト；`.NET Framework 4.6.2–4.8.1`；サンプル `s114-01` 5/5；自動 UI `ui114-02` **9/9** + オーナー手動 UI 受入 |
| `win-x64` GLES（`OCCT.Wrapper.GLES.*`） | `g89` / `c89-02` + `c89-netfx-01` | 179,194（`pending: 0`；ネイティブ・`net6.0`・`netstandard2.0`） | 全量スイープ `c89-02` **176,644 / 179,194**（10/10、ルート直下ネイティブ 0）；`c89-netfx-01`（`netstandard2.0` + `.NET Framework 4.6.2–4.8.1`）全合格 |
| `linux-x64`（`OCCT.Wrapper.Linux.*`、WSL Ubuntu 24.04） | `lp44` / `lc44-01` | 179,451（`pending: 0`；ネイティブ・`net6.0`・`netstandard2.0`） | 全量スイープ `lc44-01`（WSLg `:0`）**177,164 / 179,451**（10/10、実 ARM64 ELF を含む 7/7 負例合格、ルート直下 `.so` ゼロ）；RID 間契約比較（`p114` 対 `lp44`、`framework` 差分 0）。先行の `8.0.1-preview.28` も `lc43-03`（**177,160 / 179,451**、10/10）を完了 |

### 完了済み・未実施の外部／オーナー確認ゲート

具体的な手順は [docs/release-checklist.md](docs/release-checklist.md)、[docs/distribution.md](docs/distribution.md)、および [docs/signing.md](docs/signing.md) を参照してください。

- **完了済み（D198）**：
  - 手動セルフホスト CI（[Run `52941140174`](https://github.com/yoi102/OCCT.CSharp.Wrapper/actions/runs/52941140174)、`8.0.1-preview.29` `ci-52941140174-1`：9 パッケージ・179,602 メンバー×3・高速消費マトリクス 168/168×3 + 7/7 負例・artifact アップロード合格）
  - 3 プラットフォーム公開配布：`8.0.1-preview.29` 全 27 パッケージ（`OCCT.Wrapper.*`・`OCCT.Wrapper.GLES.*`・`OCCT.Wrapper.Linux.*`）を [NuGet.org](https://www.nuget.org/) へ提出済み、[GitHub Prerelease `v8.0.1-preview.29`](https://github.com/yoi102/OCCT.CSharp.Wrapper/releases/tag/v8.0.1-preview.29)（および `v8.0.1-preview.28`）にオフラインフィードと LGPL 2.1 対応ソースを添付
  - オーナーによる `samples/Viewer.Wpf` 手動 UI 受入（2026-12-31、自動 UI `ui113-03`・`ui114-02` 9/9 と併用）
  - 非破壊 NuGet 署名・検証パイプライン（`tools/Sign-Packages.py`）の実装および自己署名ローカル検証（`sign-smoke-20261231-02`、DigiCert RFC 3161 TSA、`nuget_org_eligible=false`）
- **未実施（`not_run`、外部マシン／公的 CA 証明書が必要）**：
  - 独立したクリーン環境での検証（`CONSUME-02`、プロジェクト方針により Windows Sandbox は使用禁止）
  - `8.0.1-preview.30+` 向けの公的信頼 CA による NuGet 署名（現在の NuGet.org プレリリースは未署名。公開 CA 証明書 / Microsoft Artifact Signing / SignPath.io が必要）

---

## ディレクトリ構成とドキュメント

```text
OCCT.CSharp.Wrapper/
├── generator/               Clang AST + SWIG 生成器、設定、SWIG .i インターフェース
│   └── config/workspace.json  ローカル作業キャッシュ先の既定設定（.work）
├── native/                  共通 C++ 所有権・例外ランタイム、アダプタ、OCCT ビルド時上書きパッチ
├── managed/                 25 個のデュアルベース（net6.0;netstandard2.0）モジュールライブラリと Essentials / All メタパッケージ
├── packages/                パッケージ説明書および MIT / LGPL / サードパーティライセンス通知
├── samples/                 5 つの PackageReference サンプル（OCCT.CSharp.Wrapper.Samples.slnx）
├── tests/                   生成器単体テスト、ネイティブ所有権テスト、プロダクション消費テストスイート
├── tools/                   作業コピー生成、ビルド・配布、消費マトリクス、自動 UI 検証スクリプト
├── versions/                固定ツールチェーン・依存関係ロック、ツール記述テンプレート、プラットフォーム表
├── docs/                    アーキテクチャ、進捗、構造化ステータス、意思決定記録、配布・リリース手順
└── .doc/                    技術実装仕様書（Markdown および同期済み Word 版）
```

### 主なドキュメント

- **AI 開発者向け入口**：[AGENTS.md](AGENTS.md) および [docs/ai-start-here.md](docs/ai-start-here.md) から参照してください。
- **進捗と意思決定**：[docs/progress.md](docs/progress.md)、[docs/project-state.json](docs/project-state.json)、[docs/decisions.md](docs/decisions.md)。
- **技術仕様と計画**：[.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.md)（[Word 版](.doc/OCCT.CSharp.Wrapper_Implementation_Spec.docx)）、[docs/implementation-plan.md](docs/implementation-plan.md)。
- **開発・配布ガイド**：[docs/generator.md](docs/generator.md)、[docs/delivery.md](docs/delivery.md)、[docs/validation.md](docs/validation.md)、[docs/platforms.md](docs/platforms.md)、[docs/distribution.md](docs/distribution.md)、[docs/signing.md](docs/signing.md)、[docs/release-policy.md](docs/release-policy.md)、[docs/release-checklist.md](docs/release-checklist.md)。

---

## ライセンスとサードパーティ表記

- **ラッパー本体コード（`OCCT.CSharp.Wrapper`）**：**[MIT License](LICENSE)** の下で提供されます（各 NuGet パッケージにも [packages/licenses/LICENSE_MIT.txt](packages/licenses/LICENSE_MIT.txt) を同梱）。
- **同梱 Open CASCADE Technology 8.0.1**：**GNU LGPL 2.1 + Open CASCADE Exception** が適用されます。ビルド時ソース上書き（`native/occt-patches/interface-paramset.json`）の開示および対応ソースの提供方法については [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) および [docs/release-policy.md](docs/release-policy.md) を参照してください。
- **同梱サードパーティネイティブライブラリ**（FreeType、Tcl/Tk、VTK、RapidJSON、zlib、ANGLE）：固定コミット、SHA-256 ハッシュ、ライセンス一覧は [packages/licenses/THIRD-PARTY-NOTICES.md](packages/licenses/THIRD-PARTY-NOTICES.md) に記載しています。
