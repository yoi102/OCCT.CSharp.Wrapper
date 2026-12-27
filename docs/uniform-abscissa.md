# 原生等弧长采样

D158 · GCPnts_UniformAbscissa · Geometry

## C# 输入合同

3D 与 2D 原 adaptor 参数分别映射为 `Handle_Adaptor3d_Curve` 和 `Handle_Adaptor2d_Curve2d`。两种维度各有以下四种原构造及对应 Initialize，区间/容差参数顺序保留。每项另有省略原最后容差参数的重载。

```csharp
public GCPnts_UniformAbscissa(Handle_Adaptor3d_Curve theC, double theAbscissa, double theToler);
public GCPnts_UniformAbscissa(Handle_Adaptor3d_Curve theC, double theAbscissa, double theU1, double theU2, double theToler);
public GCPnts_UniformAbscissa(Handle_Adaptor3d_Curve theC, int theNbPoints, double theToler);
public GCPnts_UniformAbscissa(Handle_Adaptor3d_Curve theC, int theNbPoints, double theU1, double theU2, double theToler);
public void Initialize(Handle_Adaptor3d_Curve theC, double theAbscissa, double theToler);
public void Initialize(Handle_Adaptor3d_Curve theC, double theAbscissa, double theU1, double theU2, double theToler);
public void Initialize(Handle_Adaptor3d_Curve theC, int theNbPoints, double theToler);
public void Initialize(Handle_Adaptor3d_Curve theC, int theNbPoints, double theU1, double theU2, double theToler);
```

2D 使用完全对应的 `Handle_Adaptor2d_Curve2d` 首参数。全部16个原槽、32个调用形式的完整签名保存在本批机器合同。

```csharp
using var concrete = Handle_BRepAdaptor_Curve.Create(edge);
using var curve = concrete.AsAdaptor3d_Curve();
using var sampling = new GCPnts_UniformAbscissa(
    curve, count, first, last, tolerance);
bool done = sampling.IsDone();
if (done)
{
    int actualCount = sampling.NbPoints();
    double firstParameter = sampling.Parameter(1);
}
```

`GCPnts_UniformAbscissa` 是 IDisposable owning 值代理。IsDone、NbPoints、Parameter 和 Abscissa 沿用既有入口及原状态/下标/异常语义。

## 调用期所有权与算法

原对象只保存 done、point count、abscissa 和拥有的标量参数数组，adaptor 仅用于同步计算。Perform 内的局部 GCPnts_AbscissaPoint/CPnts root/Gauss 对象在当前调用结束前销毁，其曲线地址随局部计算对象结束而失效。

包装入口以局部独立 Handle 保活输入，以同一真实 adaptor 的 const 引用直接调用原构造或 Initialize。原解析、复合及数值求解分支、原默认容差、采样参数、失败状态和异常均由 OCCT 自身处理。Initialize 的原状态修改顺序保留，包括非法点数在状态重置前抛出的行为。空 Handle 在原调用前检查，托管 null/Dispose、owner 和 pending 沿用公共通道。

SameParameter/SameRange 检查、reverse 次序、D1 归一化和应用位置变换由应用保留。

## 验证

本批按原完整声明/native symbol、结果存储及29份源文件核对，执行累计输入检查。实际 SWIG、编译、运行及包消费待集中验证。后续覆盖3D/2D、点数/弧长、全域/子区间、默认/显式容差、曲线先释放、Initialize 重试与失败状态、原 IsDone/Parameter 异常及跨模块消费。[D158 报告](../reports/full-coverage/20261112-types-and-sampling-01/status.json)
