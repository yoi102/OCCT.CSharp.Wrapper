# 求值函数回调（D184、D187、D190）

OCCT 有四个只供调用方派生的抽象类：把要逼近的函数，或要与样条相乘的函数，作为对象传给一次调用。C# 不能派生 native 类，所以在 preview.18 及以前，凡是收这些类型的成员都无法使用，例如 `AdvApprox_ApproxAFunction`、`AdvApp2Var_ApproxAFunc2Var`、`BSplCLib.FunctionMultiply`。从 preview.19 起，每个抽象类对应一个密封的 C# 类，构造时传入委托。

| C# 类 | OCCT 基类 | 委托 | 程序集 |
|---|---|---|---|
| `BSplCurveEvaluator` | `BSplCLib_EvaluatorFunction` | `BSplCurveFunction` | Foundation |
| `BSplSurfaceEvaluator` | `BSplSLib_EvaluatorFunction` | `BSplSurfaceFunction` | Foundation |
| `AdvApproxEvaluator` | `AdvApprox_EvaluatorFunction` | `AdvApproxFunction` | Geometry |
| `AdvApp2VarEvaluator` | `AdvApp2Var_EvaluatorFunc2Var` | `AdvApp2VarFunction` | Geometry |

从 preview.21 起（D187），OCCT 的七个抽象 math 函数类也有委托版本，都在 Foundation。求根、极小化、方程组与积分算法（`math_BrentMinimum`、`math_FunctionRoot`、`math_NewtonFunctionRoot`、`math_FunctionRoots`、`math_BFGS`、`math_NewtonMinimum`、`math_Powell`、`math_FunctionSetRoot`、`math_GaussSetIntegration` 等）由此可用。

| C# 类 | OCCT 基类 | 委托 | 构造参数 |
|---|---|---|---|
| `MathFunctionEvaluator` | `math_Function` | `MathFunctionValue(x, out value)` | 委托 |
| `MathFunctionWithDerivativeEvaluator` | `math_FunctionWithDerivative` | `MathFunctionValueAndDerivative(x, out value, out derivative)` | 委托 |
| `MathMultipleVarFunctionEvaluator` | `math_MultipleVarFunction` | `MathMultipleVarValue(x, out value)` | 变量个数、委托 |
| `MathMultipleVarFunctionWithGradientEvaluator` | `math_MultipleVarFunctionWithGradient` | `MathMultipleVarGradient(x, out value, gradient)` | 变量个数、委托 |
| `MathMultipleVarFunctionWithHessianEvaluator` | `math_MultipleVarFunctionWithHessian` | `MathMultipleVarHessian(x, out value, gradient, hessian)` | 变量个数、委托 |
| `MathFunctionSetEvaluator` | `math_FunctionSet` | `MathEquations(x, values)` | 变量个数、方程个数、委托 |
| `MathFunctionSetWithDerivativesEvaluator` | `math_FunctionSetWithDerivatives` | `MathEquationsWithDerivatives(x, values, derivatives)` | 变量个数、方程个数、委托 |

从 preview.23 起（D190，尚未构建），另有五个抽象类可以从 C# 得到对象：

| C# 类 | OCCT 基类 | 输入 | 程序集 |
|---|---|---|---|
| `AppContEvaluator` | `AppCont_Function` | 三维点数、二维点数、首末参数、委托 `AppContFunction(t, derivative, points3d, points2d)` | Geometry |
| `PolyLoops2DHelper` | `Poly_MakeLoops2D::Helper` | 委托 `PolyLoopsTangent2d(fromNode, toNode, atEnd, out x, out y)`；`AddLink`、`ClearLinks` | Foundation |
| `PolyLoops3DHelper` | `Poly_MakeLoops3D::Helper` | 委托 `PolyLoopsTangent3d` 与 `PolyLoopsNormal3d(node, out x, out y, out z)`；`AddLink`、`ClearLinks` | Foundation |
| `BVHBuildTool` | `BVH_BuildTool` | 委托 `BVHBuildStep(node)`；`FirstFailure()` | Foundation |
| `RWObjShapeReceiver` | `RWObj_IShapeReceiver` | 没有委托：收集 OBJ 读取器交出的形状，读完后用 `Size`、`Shape`、`Name`、`HasMaterial`、`Material`、`IsRootShape` 读取（从 1 起） | OBJ |

```csharp
using var circle = new AdvApproxEvaluator((range, t, derivative, result) =>
{
    double angle = t + derivative * Math.PI / 2;
    (result[0], result[1], result[2]) = (Math.Cos(angle), Math.Sin(angle), 0);
    return 0;  // 非 0 为 OCCT 错误码，结束逼近
});
using var approximation = new AdvApprox_ApproxAFunction(0, 0, 1, none, none, tolerance, 0, 1, GeomAbs_Shape.GeomAbs_C1, 8, 16, circle);

// (x - 1)^2 + 2 (y + 0.5)^2 的极小值
using var bowl = new MathMultipleVarFunctionWithGradientEvaluator(2, (ReadOnlySpan<double> x, out double value, Span<double> gradient) =>
{
    value = (x[0] - 1) * (x[0] - 1) + 2 * (x[1] + 0.5) * (x[1] + 0.5);
    if (!gradient.IsEmpty) (gradient[0], gradient[1]) = (2 * (x[0] - 1), 4 * (x[1] + 0.5));
    return true;  // false：OCCT 视为在 x 处不能求值
});
using var bfgs = new math_BFGS(2, 1e-12, 200);
bfgs.Perform(bowl, start);  // start 为 math_VectorBase_double_
```

## 合同

- 委托只在这次 OCCT 调用期间、在调用线程上执行。`ReadOnlySpan`/`Span` 参数直接指向 OCCT 的数组，不能保留。
- 委托抛出的异常不会穿过 P/Invoke。native 侧改为抛出 C++ 异常，C# 收到的异常文本是“The managed evaluator failed: 类型: 消息”。原异常对象和堆栈不保留，需要时在委托内自行捕获。
- native 对象只保存一个键，不保存托管地址。委托由进程级的表持有，native 对象析构时删除该项；`Dispose` 幂等，忘记释放时由终结器处理。
- `AdvApprox_SimpleApprox` 会保存求值函数的地址。从 preview.20 起（D186），它用 `AdvApprox_SimpleApprox.Create(...)` 创建，并依赖该求值函数：求值函数不会被提前回收，释放求值函数时该对象一并失效。preview.19 没有这层依赖，求值函数被回收后 `Perform` 会访问已释放的内存（cp99-01 首次失败的原因之一）。
- 委托运行期间不要释放正在使用的求值函数。
- math 类：变量向量 `x` 是复制出来的，与 OCCT 向量的下界无关。梯度、Hessian、函数值与导数只在 OCCT 要求时才不为空（`Span.IsEmpty` 表示这次不需要）；Hessian（n × n）与方程组的导数（方程数 × 变量数，第 i 行是第 i 个方程的导数）都按行排列。变量或方程个数不大于 0、OCCT 传来的向量或矩阵大小与构造时给的个数不符时抛 `ArgumentException`。`math_PSO`、`math_GlobOptMin` 保存函数的地址，按 D186 依赖该函数对象。
- `AppContEvaluator`：`derivative` 为 0 时填点，为 1 时填一阶导数；三维坐标按点依次为 x、y、z，二维为 x、y。返回 `false` 表示该处不能求值或没有导数。两种点数都为 0、首参数不小于末参数、OCCT 传来的数组长度不符时抛 `ArgumentException`。
- `PolyLoops2DHelper`、`PolyLoops3DHelper`：`Poly_MakeLoops` 通过 Helper 查询每个节点的连接，所以每条连接既要加到 `Poly_MakeLoops`，也要用 `AddLink` 加到 Helper。切向按行进方向给出（从 `fromNode` 到 `toNode`），不必是单位向量，但不能为零向量；只在某个节点有多条路可走时才会被询问。
- `BVHBuildTool` 的委托在 `BVH_BuildThread` 自己的线程上执行。异常不能离开该线程（否则进程结束），第一次失败的文本由 `FirstFailure()` 给出，其余节点继续执行。释放工具、队列或线程对象之前先调用 `Wait()`。

## 实现

- 规则与审核：`generator/occtwrap/evaluator_callbacks.py`，`generator/config/evaluator-callbacks.json`（每个基类所在头文件的 SHA-256；头文件变化时生成失败）。生产配置开关 `evaluator_callbacks`。
- SWIG：`generator/interfaces/common/Evaluators.i`（按构造参数的形式分为几个宏）。
- C++：`native/common/EvaluatorCallbacks.hxx`、`GeometryEvaluatorCallbacks.hxx`、`MathEvaluatorCallbacks.hxx`、`PolyEvaluatorCallbacks.hxx`、`BuildToolCallbacks.hxx`、`ShapeReceiverCallbacks.hxx`。
- C#：`generator/templates/EvaluatorCallbacks.Foundation.cs`、`EvaluatorCallbacks.Geometry.cs`、`EvaluatorCallbacks.Math.cs`、`EvaluatorCallbacks.Poly.cs`、`EvaluatorCallbacks.BuildTool.cs`。
- 测试：`tests/Generator.Tests/test_evaluator_callbacks.py`，`tests/Production.Consumer/EvaluatorCases.cs`。

preview.22 及以前，上表五个类的成员已经生成，但在 C# 里得不到对象。`Media_IFrameQueue` 从 preview.23 起由 `Handle_Graphic3d_MediaTextureSet.AsMedia_IFrameQueue()` 取得（见 [基类视图](base-views.md)）。
