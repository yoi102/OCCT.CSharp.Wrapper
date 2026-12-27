# 原生类型描述符名称

D163 · Foundation

```csharp
// OCCT.Handle_Standard_Type
public string Name();
```

例如枚举原属性的动态类型名称。

```csharp
using var descriptor = attribute.DynamicType();
string nativeName = descriptor.Name();
```

调用原 `Standard_Type::Name()` 一次，按既有字符串规则复制为独立托管 string。原 Standard_Type::Register 将系统名及给定名称深复制到 descriptor 同一分配块的尾部，Name 返回其中 myName。拥有型 descriptor Handle 在调用与复制期间保活该存储，结果在 descriptor Dispose 后仍独立有效。

原构造是 private，名称来自原 Register 的非空字符串深复制路径。本入口对意外空结果使用既有 CopyNonNullCString 保护，空Handle及已释放代理依既有Handle/托管生命周期通道失败，原生异常及分配失败依公共pending通道转译。未扩大任意裸char指针或Register入口。

原完整声明、native symbol、descriptor存储与声明/实现哈希按独立源合同核对。原公开槽新增1项，保留原Name拼写。它读取传入描述符本身的原名字，可用于原DynamicType属性表签名。真实C++精确类型判定沿用独立IsExactNativeType合同。

当前执行源码与累计输入检查，SWIG、编译、运行与包消费待集中验证。后续核对真实属性DynamicType名称、空/Dispose、独立结果寿命及字符串分配故障恢复。[D163报告](../reports/full-coverage/20261116-descriptor-name-01/status.json)
