# NuGet 包代码签名与公网 CA 接入指南

本文档说明 `OCCT.CSharp.Wrapper` 的 NuGet 包作者签名工具（[tools/Sign-Packages.py](../tools/Sign-Packages.py)）以及向 **NuGet.org** 发布受信任签名包所需的公网 CA 接入流程。

## 1. 核心安全约束

1. **绝不原地改写候选包**：`tools/Sign-Packages.py` 始终将输入 `feed/` 复制到一个**全新的输出目录**（`<output>/feed/`）后再签名，原未签名候选与校验和保持不可变。
2. **绝不记录密码/令牌**：PFX 密码只能通过环境变量名（`--certificate-password-env`）传入，禁止明文写在命令行或脚本里；报告 `signing-report.json` 会将敏感参数统一脱敏为 `<REDACTED>`。
3. **严格区分公网 CA 签名与本地自签名演练**：
   - 默认模式要求**受 Windows 公开受信任根 CA 信任的代码签名证书** + **RFC 3161 时间戳**，且 `dotnet nuget verify --all` 必须返回退出码 `0` 才标记 `"nuget_org_eligible": true`。
   - 自签名证书（例如本机开发证书 `CN=yoiri`）仅允许显式加 `--allow-untrusted-root` 做本地流水线演练，报告始终强制标记 `"nuget_org_eligible": false`。**NuGet.org 会直接拒绝自签名证书上传（`NU3018`）。**
4. **NuGet.org 版本不可覆写**：已上线的未签名版本（如 `8.0.1-preview.28`）不可原版本号重传签名包；获得受信任 CA 证书后，须按 D178 递增版本号（如 `8.0.1-preview.29`）重新构建、签名并推送。

---

## 2. 推荐公网 CA 方案（个人/开源项目）

| 方案 | 适用对象与成本 | 集成方式 |
|---|---|---|
| **Microsoft Artifact Signing（原 Azure Trusted Signing）** | 个人开发者（支持 Entra Verified ID 实名认证）或组织，约 \$9.99/月，云端短生命周期证书无需硬件 USB 令牌，原生受 Windows 根 CA 与 NuGet.org 信任 | `--mode trusted-signing`（调用 `sign code trusted-signing`）+ GitHub Actions OIDC |
| **SignPath.io Foundation** | 开源项目可申请免费计划，提供受信任公网 CA 证书及与 GitHub Actions 集成的审计审批流 | 在 SignPath 审批流程中接入 GitHub Actions Artifact |
| **Certum Open Source Code Signing / 商业 CA（DigiCert / Sectigo / SSL.com）** | 硬件令牌或云 HSM（满足 CA/B Forum 2023+ 私钥硬件存储规则） | Windows 证书存储 `--mode store --certificate-fingerprint <SHA256>`（或 HSM 导出/CSP 驱动） |

### NuGet.org 注册签名证书（所有公网 CA 方案均须执行一次）

1. 导出代码签名证书的**公钥**文件（`.cer`，DER 编码，不含私钥）。
2. 登录 [NuGet.org 账号设置 → Certificates](https://www.nuget.org/account) 上传 `.cer` 并绑定为账号的作者签名证书。
3. （可选但推荐）开启 `Require signed packages` 强制校验，阻止未签名包被误传。

---

## 3. 使用 `tools/Sign-Packages.py`

### 3.1 Windows 证书存储（硬件令牌 / 已安装 CA 证书）

```powershell
& <python-path> ./tools/Sign-Packages.py `
  --feed "<候选目录>\feed" `
  --output "<新目录>\signed-run-01" `
  --build-run "<构建报告目录>" `
  --mode store `
  --certificate-fingerprint "<64位SHA256指纹>" `
  --timestamper "http://timestamp.digicert.com"
```

### 3.2 PFX 证书文件（密码仅走环境变量）

```powershell
$env:OCCTWRAP_SIGN_PFX_PASSWORD = '<从安全密钥库注入>'
& <python-path> ./tools/Sign-Packages.py `
  --feed "<候选目录>\feed" `
  --output "<新目录>\signed-run-01" `
  --build-run "<构建报告目录>" `
  --mode pfx `
  --certificate-path "C:\secure\codesign.pfx" `
  --certificate-password-env OCCTWRAP_SIGN_PFX_PASSWORD `
  --timestamper "http://timestamp.digicert.com"
Remove-Item Env:OCCTWRAP_SIGN_PFX_PASSWORD
```

### 3.3 Microsoft Artifact Signing（Azure Trusted Signing）

先在隔离工具目录安装微软官方签名 CLI（不写入持久 PATH）：`dotnet tool install --tool-path <dir> sign --prerelease`，并配置 Azure 登录/OIDC 凭据后执行：

```powershell
& <python-path> ./tools/Sign-Packages.py `
  --feed "<候选目录>\feed" `
  --output "<新目录>\signed-run-01" `
  --build-run "<构建报告目录>" `
  --mode trusted-signing `
  --sign-tool "<dir>\sign.exe" `
  --trusted-signing-endpoint "https://wus2.codesigning.azure.net" `
  --trusted-signing-account "<AccountName>" `
  --trusted-signing-profile "<CertificateProfileName>" `
  --timestamper "http://timestamp.digicert.com"
```

### 3.4 本地自签名端到端演练（仅限本地验证，不可推 NuGet.org）

```powershell
& <python-path> ./tools/Sign-Packages.py `
  --feed "<候选目录>\feed" `
  --output "<新目录>\sign-smoke-01" `
  --build-run "<构建报告目录>" `
  --mode store `
  --certificate-subject-name "yoiri" `
  --timestamper "http://timestamp.digicert.com" `
  --allow-untrusted-root
```

---

## 4. CI 集成（`.github/workflows/production-candidate.yml`）

`production-candidate.yml` 的 `workflow_dispatch` 提供可选输入 `sign_mode`（`none` / `pfx` / `store` / `trusted-signing`，默认 `none`）。选择非 `none` 时，runner 需预先通过安全环境变量/GitHub Secrets 提供对应坐标（`OCCTWRAP_SIGN_PFX_PATH` + `OCCTWRAP_SIGN_PFX_PASSWORD`，或 `OCCTWRAP_SIGN_CERT_FINGERPRINT` / `OCCTWRAP_SIGN_CERT_SUBJECT`，或 `OCCTWRAP_TRUSTED_SIGNING_*`），CI 会在 `Pack` 成功后将签名结果输出到 `artifacts/signed/<run_id>/` 并随 artifact 一并归档，不自动执行公开推送。
