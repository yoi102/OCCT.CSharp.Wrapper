# 原生 OCCT 版本字符串

D159 · Foundation 支持

```csharp
// OCCT.OCCTFoundation
public static string OcctVersion();
```

该调用通过 Foundation bridge 调用 OCCT 的原始 `OCCT_Version_String_Complete()` 导出。`Standard_VersionInfo.cxx` 的原函数返回其编译所用 `Standard_Version.hxx` 中的 `OCC_VERSION_COMPLETE`，结果来自实际加载的 TKernel。当前冻结 OCCT 为 8.0.1，wrapper 版本为 8.0.1-preview.2。

包装动作调用原导出一次，复制返回的静态原生字符串为独立托管 string。原函数意外返回 null 时通过 GuardProgramError 和 pending 通道报告。正常异常/分配失败使用已有原生异常翻译及字符串转换规则。

生成器核对原完整声明、原导出符号和声明/实现哈希，仅 Foundation 生成该辅助方法。辅助动作单列，原公开声明覆盖计数保持。程序集版本、已验证模块版本及 ABI 指纹由消费者按各自来源组合。

本批仅源码及累计输入资格，SWIG、编译、运行和包消费待集中验证。后续需核对实际加载的 TKernel 路径/哈希、原导出返回值、精确 C# 生成签名和原生/托管字符串复制。[D159 报告](../reports/full-coverage/20261116-native-version-01/status.json)
