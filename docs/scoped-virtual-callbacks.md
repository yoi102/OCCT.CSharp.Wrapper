# 调用期虚函数及 protected 状态回调

2026-11-12，D147 已实现三个 ShapeUpgrade 家族的生成规则、普通 C++ 派生工具、调用期状态桥及托管 scope 支持源码。当前只准备累计输入。SWIG、native/managed 编译、运行、GC 故障矩阵及包消费等待应用源码迁移完成后集中执行。

## 当前 C# 消费合同

命名空间为 `OCCT`。以下声明是生成输入合同，实际 C# 输出等待后续 SWIG。Foundation 拥有注册与 scope 类型，Modeling 拥有工厂与状态类型。公开名称与 Cadoryx 当前源码接入保持一致。

```csharp
public abstract class ScopedCallbackRegistration : IDisposable;
public sealed class ScopedCallbackRegistration<TTool> : ScopedCallbackRegistration
    where TTool : class, IDisposable
{
    public TTool Tool { get; }
}

public static class ShapeUpgradeCallbacks
{
    public static ScopedCallbackRegistration<Handle_ShapeUpgrade_SplitCurve2d>
        CreateCurve2d(Action<ShapeUpgrade_SplitCurve2dCallbackState> compute);
    public static ScopedCallbackRegistration<Handle_ShapeUpgrade_SplitCurve3d>
        CreateCurve3d(Action<ShapeUpgrade_SplitCurve3dCallbackState> compute);
    public static ScopedCallbackRegistration<Handle_ShapeUpgrade_SplitSurface>
        CreateSurface(Action<ShapeUpgrade_SplitSurfaceCallbackState, bool> compute);
}

public static class ScopedCallbackScope
{
    public static void Invoke(Action action, params ScopedCallbackRegistration[] registrations);
    public static TResult Invoke<TResult>(Func<TResult> action, params ScopedCallbackRegistration[] registrations);
}
```

`ShapeUpgrade_SplitCurve2dCallbackState` 提供以下方法。3d 状态同名，`Curve()` 返回 `Handle_Geom_Curve`。

```csharp
public Handle_Geom2d_Curve Curve();
public Handle_NCollection_HSequence_double SplitValues();
public void SetSplitValues(Handle_NCollection_HSequence_double values);
public int NbCurves();
public void SetNbCurves(int value);
public int StatusCode();
public void SetStatusCode(int value);
public void ComputeBase();
```

`ShapeUpgrade_SplitSurfaceCallbackState` 提供以下方法。`CreateSurface` 回调的第二个参数来自原虚函数的 `Segment`。

```csharp
public Handle_Geom_Surface Surface();
public Handle_NCollection_HSequence_double USplitValues();
public Handle_NCollection_HSequence_double VSplitValues();
public void SetUSplitValues(Handle_NCollection_HSequence_double values);
public void SetVSplitValues(Handle_NCollection_HSequence_double values);
public int NbResultingRow();
public int NbResultingCol();
public void SetNbResultingRow(int value);
public void SetNbResultingCol(int value);
public int StatusCode();
public void SetStatusCode(int value);
public void ComputeBase(bool segment);
```

注册对象通过 `Tool` 暴露相应基类的普通 owning Handle。调用方用原有 `SetSplitCurve2dTool`、`SetSplitCurve3dTool`、`SetSplitSurfaceTool` 安装，并把同一组注册传给 scope。

```csharp
using var curve2d = ShapeUpgradeCallbacks.CreateCurve2d(ComputeCurve2dSpans);
using var curve3d = ShapeUpgradeCallbacks.CreateCurve3d(ComputeCurve3dSpans);
using var surface = ShapeUpgradeCallbacks.CreateSurface(ComputeSurfaceSpans);

wireDivide.SetSplitCurve2dTool(curve2d.Tool);
wireDivide.SetSplitCurve3dTool(curve3d.Tool);
faceDivide.SetWireDivideTool(wireDivide);
faceDivide.SetSplitSurfaceTool(surface.Tool);
shapeDivide.SetSplitFaceTool(faceDivide);

ScopedCallbackScope.Invoke(() => shapeDivide.Perform(), curve2d, curve3d, surface);
// 此后由应用检查原 Status 和取得结果。
```

`ComputeCurve2dSpans`、`ComputeCurve3dSpans`、`ComputeSurfaceSpans` 是应用方法。它们自己求 CN intervals，调用原 SetSplitValues，再读取合并后序列 Length 设置数量与 EncodeStatus。数量与当前序列长度减一必须一致，曲面按 U→Row、V→Col 对应。零长度或未初始化几何会通过保护通道失败。

## 已实现的寿命和错误协议

native 派生对象的 `Compute` 通过真实虚表进入回调。protected 字段由派生类成员合法访问，状态对象只携带注册与当前帧的数字 token。每次访问核对线程、家族、对象 identity 和有效帧。几何及序列返回独立 Handle 包装，可在其原有 Handle 合同下使用。状态视图在本次回调返回时 Dispose，过期 token 的 native 访问失败。

scope 在进入原生动作前对每个注册取得独立 `Tool.Share()` 包装，并强持有注册和委托，退出时释放。native 父工具可继续持有原工具 Handle，后续调用需要再次进入有效 scope。注册 Dispose 禁止发生在活动 lease 内。重复注册、嵌套 scope、回调重入、错误线程和识别到的 async delegate 会被拒绝。调用方负责保持整个 action 和 callback 同步，并遵守既有代理调用与 Dispose 的并发边界。

回调 trampoline 捕获原异常，保存 ExceptionDispatchInfo 和原异常引用，返回失败码。scope 完成 native 清理后优先重抛该原异常，随后才处理原生 action 或清理错误。状态 Dispose 失败保留次要优先级。应用必须在 scope 成功返回后才消费状态及结果。`ComputeBase` 显式调用原类的 qualified Compute，可在应用回调内选择使用。

Foundation 的内部 transport 只接收数字 ID。用户态工厂、状态和 scope 的签名均使用现有代理与委托。各家族支持源绑定 8 类声明、protected 布局和 16 份原生命周期源码哈希。binding-plan 记录准确签名、支持源路径与 SHA-256，CMake 只在 Foundation 编译共享 registry，托管源各归属一个模块。

## 待集中执行的资格

源码合同已覆盖 D145 的五个缺口。后续须实测基类 Handle 虚派发、qualified base 路径、Init→Compute→Build、Wire→Face→Shape 链、合并后计数与状态、显式 Dispose、父对象保留与别名、GC/finalizer、注销后调用、异常被 native 捕获后外层重抛、线程、重入及跨模块 pending 来源。完整 CN 跨距与面积/十矩积分继续按应用原验收执行。

累计输入统计保留 D146 的 159216/172082 和 166650 个形式。回调 transport 与状态辅助接口在此分母外记账。最近实际生成来源仍为 D141/s113 的完整 25 模块及 D142/s117 的受影响 11 模块。

## D145 历史审查与设计

以下内容保留 2026-11-03 的审查结论和当时状态。D147 的当前实现合同见本页前部。

## 已核实的调用契约

用户指定的旧源码 `C:\Users\yoiri\source\repos\OcctSharp\OcctSharp\src\OcctSharp.Native\src\Modeling\InspectionIntegration.cpp` 中，三个应用自定义派生工具执行以下工作。该文件只作为需求证据，不移入本包装器，不把完整矩积分改写成 wrapper 业务接口。

| 应用派生工具 | 原生基类与 override | 需要读取/写入的原状态 |
|---|---|---|
| ExactCurve2dSpans | `ShapeUpgrade_SplitCurve2d`，继承的 `virtual void ShapeUpgrade_SplitCurve::Compute()` | 读取 `myCurve`、`mySplitValues`；调用 `SetSplitValues`；写 `myNbCurves`、`myStatus` |
| ExactCurve3dSpans | `ShapeUpgrade_SplitCurve3d`，继承的 `virtual void ShapeUpgrade_SplitCurve::Compute()` | 读取 `myCurve`、`mySplitValues`；调用 `SetSplitValues`；写 `myNbCurves`、`myStatus` |
| ExactSurfaceSpans | `ShapeUpgrade_SplitSurface`，`virtual void Compute(const bool Segment = true)` | 读取 `mySurface`、`myUSplitValues`、`myVSplitValues`；调用 `SetUSplitValues`/`SetVSplitValues`；写 `myNbResultingRow`、`myNbResultingCol`、`myStatus` |

应用按 `GeomAbs_CN` 求 adaptor 的 intervals，把边界交给原 SetSplitValues 方法，再按实际合并后的序列长度设置计数与 `ShapeExtend::EncodeStatus`。这些 setter 自身有 PConfusion 合并行为，方案必须保持原调用语义，不能擅自换成另一种断点合并/修复算法。应用为何选择这些跨距策略以及完整补偿矩积分，继续属于 Cadoryx。

冻结 OCCT 的真实调用顺序如下：

1. `ShapeUpgrade_ShapeDivide` 保存 FaceDivide Handle；FaceDivide 保存 WireDivide 与 SplitSurface Handle；WireDivide 保存 SplitCurve2d/3d Handle。工具不是仅在注册函数返回前存在的裸参数。
2. `ShapeUpgrade_EdgeDivide::Compute` 针对当前曲线/PCurve 调用工具 `Init(...)`，随后通过基类 Handle 调用虚函数 `Compute()`。Init 会重建当前 split values，2d Init 还会复制曲线。
3. `ShapeUpgrade_FaceDivide::SplitSurface` 针对当前曲面调用 `Init(...)` 后再 `Perform(mySegmentMode)`；SplitSurface::Perform 依次虚调用 Compute(Segment) 与 Build(Segment)。
4. ShapeDivide 处理 FaceDivide 时有 `catch (Standard_Failure const&)`，可把 native 异常转换为 FAIL2 状态并继续。仅在回调中抛出一种 OCCT 异常不足以保证托管调用方收到原回调错误。

因此不能把三个 override 换成默认 Compute、在 Perform 前预置一次 split 序列、普通连续性修复器、普通面积/体积计算，或更弱的采样。面积分跨距契约作为显式待办保留。

## 当前机制的准确缺口

- 原虚函数和完整继承关系已在 AST 中索引；实际 C# Handle 代理的 Compute 是非 virtual 的公共方法，除了 Dispose 之外没有可覆写的 Compute。C# 派生这个 Handle 包装类不会让 OCCT 持有的 native 对象变成 C# 的派生实现。
- 生成器给 `opencascade::handle<T>` 发射转发方法，不给真实 `T` 构造可回调的 native director 派生对象。全局开启 directors 或在 handle 模板上加一个 feature 不能连接 `T::Compute` 的虚表。
- 生成器和生产输入没有应用级 `%feature("director")`、director 连接/注销或受控 protected 状态桥。公共异常回调 delegate 仅用于 SWIG pending exception，不是用户可注册的虚函数机制。
- protected 成员是基类/派生类合法访问的一部分，不是本项目的公开字段。现有普通代理不能设置上述计数/状态或取得部分几何字段；不得用 public IntPtr、私有偏移、反射或普遍公开 protected 字段补洞。
- 原生父工具可继续保留 C++ Handle。托管强引用、delegate、GCHandle、Dispose、父对象释放、注销后再调用及异常清理尚无经过资格的共同协议。

SWIG 4.5.1 的官方本地 CSharp.html 23.6 和 csharp/director.swg 确实提供 C# directors 基础能力。工具具备能力与本项目已完成 Handle/所有权/错误协议是两个状态。

## 后续生成器方案（尚未实施，名称未冻结）

保持原类名/方法/参数、普通 C++ bridge、OCCT Handle 拥有权，以及应用侧 Compute 业务实现。按精确原生类型与虚函数合同选择性生成，先以本组继承 family 作为准入类别，不全局开启所有类。

1. **真实 native 派生与 Handle 工厂。** 在真实 T 上生成 director 派生类，或由通用生成规则发射等效的普通 C++ 回调派生类，再通过 owning `occ::handle<T>` 工厂交给现有 WireDivide/FaceDivide setter。类析构只释放包装/Handle，不直接 delete 已被 Handle 管理的 transient；跨模块类型仍只有一个拥有者。SWIG 继续生成 transport 和 P/Invoke，不另写 CAD 兼容桥。
2. **精确 override 与显式 base 路径。** 以真实 native symbol、签名、继承、virtual 和访问级别选中 Compute() 与 Compute(bool)。生成的 callback 由原 native 虚表派发；如允许调用原 base.Compute，必须生成 qualified 非虚调用，避免经现有 `(*handle)->Compute()` 再次进入相同 override。普通方法名字不等于已接通 override。
3. **回调期 protected 状态。** 在生成的真实派生类内用合法 protected 访问，生成受类型/当前调用 token 约束的派生专用状态视图。只开放这类实现所需的基类与派生字段；几何/序列返回使用独立 owning Handle 或明确快照，不能暴露悬空字段引用。计数、split 长度和状态的合法关系须按该原类源码合同核对后准入，protected 写入仅在有效 callback 内允许。app 仍自己求 CN intervals 和选择 status，wrapper 不代为积分。
4. **区分注册寿命与调用寿命。** native 回调控制块必须跟随被父对象保留的 Handle；调用 scope 对本次目标与 delegate 进行强 pin，并在退出时释放。调用结束后 retained native 对象可能仍存在，此时令 token 失效，后续虚调用清晰失败；不能解引用已释放 delegate，也不能静默调用默认 Compute。若以后支持持续注册/异步回调，须另有注销、并发排空和无循环保活合同；不能用一个永久 strong GCHandle 使 native→managed→native 环泄漏。
5. **回调异常不跨 reverse P/Invoke。** 托管 trampoline 捕获并保存原异常及派发信息，通过明确的失败协议返回 native；native trampoline 再中止本次原生算法。最外层托管入口必须检查调用 scope 的错误，即使 OCCT 捕获 Standard_Failure 并只设置 FAIL2，也应拒绝部分结果并重抛原托管错误。错误不能被转换成“无跨距/无需拆分”或正常成功。
6. **调用后失效与重入。** 状态视图以 generation/token 验证仅属于当前 override；调用后、Dispose 后、错误后及错误线程使用必须失败。首期只承诺同步、受控线程调用，不凭这组源码宣称任意 OCCT 后台线程安全；禁止 callback 中释放当前实例或依赖对象的重入路径，或为其另行定义明确失败行为。

上述协议是类别级方案，三个精确跨度实现继续位于应用。不建议在包装器引入 ExactCurve2dSpans/ExactSurfaceSpans 的业务实现或 `ComputeStableMoments` 门面。

## 后续集中资格

需要实际证明通过基类 Handle 的 native Compute 回到 C#、正确的 base 调用路径、2d/3d/surface 当前状态访问、split 合并后计数/状态、完整 Wire→Face→Shape 链、父/子释放与复制别名、GC/finalizer/注销后再调用、回调异常被 native catch 后仍正确重抛、部分结果不消费、重入和跨模块来源。真实跨距与稳定面积/10矩积分由应用原有验收保持，不降低标准。

本轮只核对并登记方案，不修改生成器或 generated，不执行 SWIG、编译、单元/运行测试，不增加 API/覆盖率。当前 callback/director 功能保持未实施，不能由 D144 标量 setter 输入或其他 SDK 的能力推断为已经支持。
