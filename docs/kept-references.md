# 保存地址的参数、副本与返回值（D186）

OCCT 的很多类只保存别人的地址：构造函数把 `const T&` 或裸指针记进成员，`Handle` 参数只留下裸指针，隐式副本和按值返回的对象与来源共用同一个指针。C++ 调用方自己保证先后顺序；C# 里对象由垃圾回收器释放，地址就可能先失效。从 preview.20 起，代理之间登记这些依赖。

## 使用方看到的行为

| 情形 | 行为 |
|---|---|
| 对象保存了参数的地址 | 参数代理不会被提前回收；显式释放参数时，依赖它的对象一并失效，再用会抛 `ObjectDisposedException` |
| 构造函数保存参数地址 | 没有公开构造函数，改用 `类型.Create(...)`（例：`AdvApprox_SimpleApprox.Create(...)`、`Message_ProgressScope.Create(...)`、带 `Message_ProgressRange` 的 `BRepAlgoAPI_Fuse.Create(...)`） |
| 隐式副本与来源共用指针 | `类型.Create(other)`，副本依赖来源 |
| 对象只留下 `Handle` 背后的裸指针 | 接收者额外持有一个 `Handle`，原对象不会提前销毁 |
| 按值返回、内含指针的对象 | 依赖接收者（或静态方法中列出的参数） |
| 被 OCCT 接管并删除的参数 | 调用后参数代理不再拥有对象，并随新的拥有者失效；重复传入抛 `InvalidOperationException` |
| 保存输出流的成员 | 传入 `NativeMemoryStream`，例：`BinObjMgt_Persistent.SetOStream(NativeMemoryStream)` |
| 以 `void *` 保存、实际只转回一个类的参数（D187，preview.21 起） | 参数是该类的代理，按上面“构造函数保存参数地址”处理；例：`Handle_DrawFairCurve_Batten.Create(FairCurve_Batten)`、`Handle_DrawFairCurve_MinimalVariation.Create(FairCurve_MinimalVariation)`。规则在生产配置的 `typed_void_pointers`，没有用上的规则使生成失败 |

释放顺序：`Dispose` 与终结器都先释放依赖者，再释放被依赖者。有些 OCCT 析构函数会访问父对象（`Message_ProgressScope`、`BRepGraph_MutGuard`），终结器的执行顺序本来不确定，preview.19 及以前偶尔会先释放父对象。

## 仍由调用方负责

- 映射为 `NativeAddress`（`nint`）的指针（D179）。
- 未加入文档的 `TDataStd_TreeNode` 之间的链接；平时由文档持有。
- 对象已释放后的 `SelectMgr_EntityOwner.Selectable()`。
- 静态的 `TDocStd_Owner.SetDocument`。

## 规则与维护

- 规则：`generator/config/kept-references.json`，三个生产配置共用；开关是配置项 `kept_references`。实现：`generator/occtwrap/kept_references.py`，依赖登记：`managed/OCCT.Wrapper.Foundation/BorrowedDependents.cs`。
- 各节：`arguments`（依赖参数；`mutual` 表示互相依赖）、`shares`/`argument_shares`/`result_shares`（共享 `Handle`）、`inherited`（接管参数已有的依赖）、`results`（静态方法的返回值）、`transferred`（OCCT 接管）、`streams`（保存输出流）、`uncopyable`（副本会重复释放，不导出）、`addresses`（无名联合中的地址）、`independent`（存有指针但副本独立）、`not_kept`（核对过、不保存）。每条都写明源码依据。
- 生成器会找出“接收者能保存、但没有核对过”的参数。出现未核对的参数，或规则匹配不到任何成员时，生成失败；OCCT 升级后要据此复核。平台上不存在的类型和只在部分平台导出的成员（`platforms`）只写入报告。
- 每次生成在 `bindings/kept-references.json` 写出报告。
- 测试：`tests/Generator.Tests/test_kept_references.py`、`tests/Production.Consumer/KeptReferenceCases.cs`、`EvaluatorCases.cs`。
