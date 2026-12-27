# TDF 文档游标映射（D142）

本批按三个原生类型统一接入 SWIG：`TDF_ChildIterator`、`TDF_ChildIDIterator`、`TDF_AttributeIterator`。保留原始类名、构造/Initialize、More、Next、NextBrother、Value、默认参数及原生遍历顺序，不增加 CAD 业务组合层。原生值复制对应独立 C++ 包装；C# Dispose 仅释放该包装及其所有权记录。

## 原生存储和最小安全适配

- ChildIterator 的裸 LabelNode 通过实际 Value 对应的 TDF_Data 保持存活；默认和耗尽 Value 保持 null label。只在原生真正解引用空指针的 Next/NextBrother 前检查 current。
- 三个游标的 label 构造/Initialize 在原调用前拒绝 null label；ChildIDIterator 和 AttributeIterator 原生允许的耗尽 Next 保持可调用。
- ChildIDIterator 同时提取内部子游标的文档及当前属性的共享 identity pin；复制和重新初始化不依赖原 C# 实例存活。
- AttributeIterator 保存裸属性指针。只保活 Data 不足以保护从标签移除的属性；本批为当前属性和真实 myNext 链逐项保留 Handle 与共享 identity pin。TDF_LabelNode::RemoveAttribute 明确保留被移除属性的 myNext，不能只在当前属性 Label 上获取 Data。循环访问按实际 native identity 去重，不推进原游标；通过属性别名的 owner 刷新和失效使用同一登记身份。
- 每次原生调用完成后，按实际新存储刷新所有权；重新初始化和耗尽可释放不再使用的文档/pin。尾链扫描的成本随剩余属性数增长，尚未进行性能测量。
- 私有成员读取使用 Clang 已测的真实字段类型及类型化成员指针。`decltype(auto)` 与括号成员表达式保留字段的顶层 const，避免把 `T* const&` 错生成为 `const T*&`；不按偏移转换。

XCAFPrs_DocumentNode 的 ChildIter 字段因此可复用原有 GetField/SetField 生成规则；getter 返回独立、带文档所有权的游标副本。全模块 native header 闭包同时考虑文档游标和样式依赖；每个 bridge 只生成一个 ChildIterator owner trait，C# 类型仍唯一归属 OCAF。

## 源码资格与验证边界

`generator/config/document-cursors.json` 冻结完整布局、可复制/析构特征、原方法与符号清单、hxx/cxx/lxx，以及 TDF_Label/LabelNode/Attribute/Data 的实际生命周期源。缺少、变更或重复不静默准入。原 OCCT 文件没有修改，辅助所有权 API 不计 OCCT 公开槽。

输入及 SWIG 完成后，`tools/Test-DocumentCursorOwners.py` 可集中验证本类别的原生复制、父释放、过滤、移除当前属性后的尾链、重新初始化、共享身份失效、默认/耗尽状态和生成 guard；每个场景核对 registry 归零及实际加载库来源。它使用已核实未变的 TDF/TKernel/TKLCAF 输入，不能证明其他源码修补对应的新 SDK、完整 wrapper、托管或 NuGet 已通过。具体实际结果见本批 status 报告。

托管行为用例在 `tests/Production.Consumer/DocumentCursorCases.cs`，须由后续当前生成的 wrapper 和本轮包执行；测试源码不计运行通过。

本批实际11模块SWIG归因及生成源码审核通过，524生成器检查中522通过/2平台跳过。集中原生fixture在`G:\proCache\OCCT.CSharp.Wrapper\document-cursors-20261103-01\native-fixture-06`完成6场景及8个真实生成guard，W4/WX零warning，每场景registry归零；TKernel/TKLCAF/TKCDF三个实际加载文件与p49安装清单的路径/哈希匹配。原生循环、GC/分配故障、完整bridge及C#运行仍未做。

首次fixture准备曾误列不存在的LabelNode.lxx；首次编译的弃用报告接口诊断未被抑制，改用what。其后三次运行访问冲突源于测试把默认追加的属性链当成头插，向下转换为空后仍调用Get；改为显式AddAttribute(..., true)、释放所有输入别名并先检查真实类型，保持原有移除当前属性后保留尾链及文档的验收。原头的默认append=true与旧cxx注释default=false不一致，以原头及实际行为为准。上述失败与诊断源均保留，未把它们改写为通过。

## 仍然开放的边界

- AttributeIterator 的原生 LabelNodePtr 构造及 PtrValue 原始指针返回仍待独立映射，不开放任意 IntPtr，不算覆盖。
- 普通 Dispose 生命周期与显式调用原生 TDF_Data::Destroy 不等价。源码检查发现后者直接销毁标签树且没有重复销毁保护；现有通用绑定仍有这个公开入口。本批未修补上游、未关闭这一危险显式销毁及借用失效缺口，不应对保有标签/游标的数据调用该方法。该问题须按独立源码修补或受控生命周期合同处理，不能算全量运行验收完成。
- 未承诺任意未跟踪 native 修改、并发遍历/修改、全部属性自定义生命周期或全局线程安全。其余迭代器/借用视图、回调、模板及其他待映射 API 仍属 FULL-03。
