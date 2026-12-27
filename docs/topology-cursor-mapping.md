# TopoDS 直接子形状游标

2026-11-12，D149 实现 TopoDS_Iterator 的源图保活、复制与重新初始化支持源码，当前准备累计输入。消费合同保留原类名。

```csharp
public TopoDS_Iterator();
public TopoDS_Iterator(TopoDS_Shape S);
public TopoDS_Iterator(TopoDS_Shape S, bool cumOri);
public TopoDS_Iterator(TopoDS_Shape S, bool cumOri, bool cumLoc);
public TopoDS_Iterator(TopoDS_Iterator other);
public void Initialize(TopoDS_Shape S);
public void Initialize(TopoDS_Shape S, bool cumOri);
public void Initialize(TopoDS_Shape S, bool cumOri, bool cumLoc);
public bool More();
public void Next();
public TopoDS_Shape Value();
```

构造、Initialize、More、Next 和 Value 调用原 TopoDS_Iterator，省略参数由原 C++ 头提供默认值。原生游标保留直接子形状的列表顺序及 cumOri/cumLoc 合成。Value 取得原形状后按现有 TopoDS 值复制规则返回独立包装。

原 TopoDS_Iterator 的私有 list iterator 只保存节点位置。包装层在源图构造时把源的 TShape Handle 独立保存到已有 native owner registry，使根 TShape、其子形状列表节点及图继续存活。源 C# 代理显式 Dispose 后，游标仍拥有原图的原生引用。复制构造先取得源游标的独立 owner 快照，再复制原游标位置及累积方向/位置，随后登记新代理。默认游标登记空 owner 状态。

Initialize 进入原调用前同时保留旧图和新图。原调用成功后替换成新图保活，失败时保留两图，保证原操作可能留下的游标仍有所有者。下一次成功 Initialize 释放旧保活。重新初始化到 null 或空形状遵循原 More/Value 状态。Next 和 Value 在耗尽时通过相应保护错误拒绝。

所有权登记失败时，构造清理调用已有 DeleteProxy，释放代理及可能已经登记的 root pin。析构、Dispose 和复制继续使用通用 owner-call 与 pending 异常通道。辅助代码使用原图 Handle 和 registry。

源图子形状列表的结构编辑会使原生列表游标失效。活动游标及其副本要求调用方同步图编辑，并在结构编辑后重新初始化所有游标。并发结构编辑和使用失效的原生节点位置留在未支持范围。本实现维持原图的存储寿命。返回的 Value 包装按自己的 TopoDS 值合同持有形状。

begin 的 ForwardRangeIterator 形式继续在未映射台账中。end 返回独立的空 sentinel，使用已有安全值映射并作为额外形式单独记账。后续集中检查需覆盖默认/空/非空源、直接顺序、所有 cumOri/cumLoc 组合、非首位/耗尽复制、源/副本显式释放、重新初始化、失败清理与 registry 归零。当前 SWIG、编译、单测、行为和包消费待执行。
