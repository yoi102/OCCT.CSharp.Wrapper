# 原生曲面局部性质

D157 · GeomLProp_SLProps 原生别名的拥有型输入 · Geometry

## 准确 C# 合同

```csharp
public GeomLProp_SLProps(Handle_Geom_Surface S, double U, double V, int N, double Resolution);
public GeomLProp_SLProps(Handle_Geom_Surface S, int N, double Resolution);
public void SetSurface(Handle_Geom_Surface S);
public void SetParameters(double U, double V);
public gp_Pnt Value();
public gp_Vec D1U();
public gp_Vec D1V();
public gp_Vec D2U();
public gp_Vec D2V();
public gp_Vec DUV();
public bool IsTangentUDefined();
public void TangentU(gp_Dir D);
public bool IsTangentVDefined();
public void TangentV(gp_Dir D);
public bool IsNormalDefined();
public gp_Dir Normal();
public bool IsCurvatureDefined();
public bool IsUmbilic();
public double MaxCurvature();
public double MinCurvature();
public void CurvatureDirections(gp_Dir MaxD, gp_Dir MinD);
public double MeanCurvature();
public double GaussianCurvature();
```

`GeomLProp_SLProps` 是提供 IDisposable 的 owning 值代理。原 C++ 类型为 `GeomLProp_SLPropsBase<occ::handle<Geom_Surface>>` 的别名。原对象的 `mySurf` 字段按值拥有一个 Surface Handle，源 C# Handle 释放后仍按原生 Handle 规则保活曲面。

```csharp
using var properties = new GeomLProp_SLProps(surface, u, v, 2, tolerance);
using var point = properties.Value();
using var du = properties.D1U();
using var dv = properties.D1V();
if (properties.IsNormalDefined())
{
    using var normal = properties.Normal();
}
if (properties.IsCurvatureDefined())
{
    double minimum = properties.MinCurvature();
    double maximum = properties.MaxCurvature();
}
```

Normal 和 gp 点/导数结果复制为独立 native 值包装。TangentU、TangentV 和 CurvatureDirections 写入调用方提供的 gp_Dir 对象。原参数导数阶数校验、法线/曲率算法、状态缓存及 LProp_NotDefined 等异常继续由原类和原 SurfaceUtils 实现处理。

两个构造入口及 SetSurface 要求非空 OCCT Surface Handle，在原调用前检查。C# null/Dispose 和 native 异常、owner 注册及 pending 使用已有通道。通过 Surface 输入构造与赋值维持非空字段，原两参数 `(int N, double Resolution)` 延迟初始化构造继续待补专门状态保护。隐式复制与其他模板特化的资格也分别保留。

## 输入来源及计数

SWIG parser view 的声明从原 Clang primary AST 成员生成，仅替换已核对的 SurfaceType 参数。native 编译仍使用原 `GeomLProp_SLProps.hxx` 别名及原默认 DirectAccess 策略。输入没有合成已测量的具体模板 AST 或类型特征。

当前两个构造及21个成员作为23个别名动作单列，原声明槽分母和覆盖分子沿用 D155。通用 primary template 的排除、延迟初始化构造、其他别名和三个跨类模板消费者继续登记待办。7份声明/存储/算法源按哈希冻结。本批执行源码及累计输入检查，SWIG、编译、行为和包消费待集中验证。[D157 报告](../reports/full-coverage/20261112-surface-properties-01/status.json)

位置变换、奇异图判定和反向曲率处理由应用执行。后续集中资格包含真实 Surface Handle 保活、导数/法线/曲率、原异常与缓存状态、独立 gp 返回值、null/Dispose、构造/输出分配故障恢复及跨模块包消费。
