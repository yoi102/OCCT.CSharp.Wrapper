#pragma once
#include "ScopedCallbacks.hxx"
#include "BindingGuardErrors.hxx"
#include <BinObjMgt_Persistent.hxx>
#include <BinObjMgt_RRelocationTable.hxx>
#include <XmlObjMgt_Persistent.hxx>
#include <XmlObjMgt_RRelocationTable.hxx>
#include <XmlObjMgt_SRelocationTable.hxx>
#include <BinMDF_ADriverTable.hxx>
#include <XmlMDF_ADriverTable.hxx>
#include <Message_Messenger.hxx>
#include <TDF_Attribute.hxx>
#include <TCollection_AsciiString.hxx>
#include <Standard_GUID.hxx>
#include <LDOM_Document.hxx>
#include <XmlObjMgt.hxx>
#include <functional>
#include <string>

namespace OCCTBinding
{
using PersistenceStorageMap = NCollection_IndexedMap<opencascade::handle<Standard_Transient>>;

// The native arguments remain owned by the original OCCT read/write call.
// Managed code receives frame tokens, never these addresses or persistent refs.
struct PersistenceArguments
{
  bool document = false, xml = false, retrieval = false, resultSet = false, result = false;
  bool newEmpty = false;
  opencascade::handle<TDF_Attribute> newEmptyResult;
  std::function<opencascade::handle<TDF_Attribute>()> newEmptyBase;
  opencascade::handle<TDF_Attribute> source, target;
  opencascade::handle<Message_Messenger> messenger;
  opencascade::handle<BinMDF_ADriverTable> binaryTable;
  opencascade::handle<XmlMDF_ADriverTable> xmlTable;
  BinObjMgt_Persistent* binaryTarget = nullptr;
  const BinObjMgt_Persistent* binarySource = nullptr;
  XmlObjMgt_Persistent* xmlTarget = nullptr;
  const XmlObjMgt_Persistent* xmlSource = nullptr;
  BinObjMgt_RRelocationTable* binaryReadMap = nullptr;
  XmlObjMgt_RRelocationTable* xmlReadMap = nullptr;
  PersistenceStorageMap* binaryWriteMap = nullptr;
  XmlObjMgt_SRelocationTable* xmlWriteMap = nullptr;
  std::function<void(const opencascade::handle<TDF_Attribute>&)> storageBase;
  std::function<bool()> retrievalBase;
  std::function<opencascade::handle<BinMDF_ADriverTable>()> binaryTableBase;
  std::function<opencascade::handle<XmlMDF_ADriverTable>()> xmlTableBase;
};

class PersistenceCallbackProvider
{
public:
  virtual ~PersistenceCallbackProvider() = default;
  mutable PersistenceArguments* currentArguments = nullptr;
};

class PersistenceArgumentScope final
{
  PersistenceCallbackProvider& provider;
  PersistenceArguments* previous;
public:
  PersistenceArgumentScope(PersistenceCallbackProvider& value, PersistenceArguments& arguments)
    : provider(value), previous(value.currentArguments)
  {
    provider.currentArguments = &arguments;
  }
  ~PersistenceArgumentScope() { provider.currentArguments = previous; }
  PersistenceArgumentScope(const PersistenceArgumentScope&) = delete;
  PersistenceArgumentScope& operator=(const PersistenceArgumentScope&) = delete;
};

class PersistenceWriteScope final
{
  bool& writing;
public:
  explicit PersistenceWriteScope(bool& active) : writing(active)
  {
    if (writing) throw ScopedCallbackInvalidState();
    writing = true;
  }
  ~PersistenceWriteScope() { writing = false; }
  PersistenceWriteScope(const PersistenceWriteScope&) = delete;
  PersistenceWriteScope& operator=(const PersistenceWriteScope&) = delete;
};

class PersistenceFrameToken
{
protected:
  ScopedCallbackId registration, context;
  unsigned int kind;
  PersistenceArguments& Arguments() const
  {
    auto& subject = RequireScopedCallbackState(registration, context, kind);
    auto* provider = dynamic_cast<PersistenceCallbackProvider*>(&subject);
    if (!provider || !provider->currentArguments) throw ScopedCallbackInvalidState();
    return *provider->currentArguments;
  }
public:
  PersistenceFrameToken(ScopedCallbackId id, ScopedCallbackId frame, unsigned int category)
    : registration(id), context(frame), kind(category) {}
};

class PersistenceXmlNode final : public PersistenceFrameToken
{
  LDOM_Node node;
  LDOM_Node Node() const
  {
    auto& arguments = Arguments();
    if (!arguments.xml || arguments.document || arguments.newEmpty) throw ScopedCallbackInvalidState();
    return node;
  }
  LDOM_Element Element(bool writable = false) const
  {
    if (writable && Arguments().retrieval) throw ScopedCallbackInvalidState();
    const auto node = Node();
    if (node == nullptr || node.getNodeType() != LDOM_Node::ELEMENT_NODE)
      throw GuardDomainError("Callback XML node is not an element");
    return static_cast<const LDOM_Element&>(node);
  }
  static std::string Text(const LDOMString& value)
  {
    int integer = 0;
    if (value.GetInteger(integer)) return std::to_string(integer);
    const auto text = value.GetString();
    return text ? std::string(text) : std::string();
  }
public:
  PersistenceXmlNode(ScopedCallbackId id, ScopedCallbackId frame, unsigned int category, const LDOM_Node& value)
    : PersistenceFrameToken(id, frame, category), node(value) {}
  bool IsNull() const { return Node() == nullptr; }
  PersistenceXmlNode FirstChild() const { return PersistenceXmlNode(registration, context, kind, Node().getFirstChild()); }
  PersistenceXmlNode NextSibling() const
  {
    return PersistenceXmlNode(registration, context, kind, Node().getNextSibling());
  }
  bool HasAttribute(const char* name) const { return Element().getAttributeNode(name) != nullptr; }
  bool AttributeInteger(const char* name, int& value) const { return Element().getAttribute(name).GetInteger(value); }
  std::string AttributeText(const char* name) const { return Text(Element().getAttribute(name)); }
  void SetAttributeText(const char* name, const char* value) const { auto element = Element(true); element.setAttribute(name, value); }
  void SetAttributeInteger(const char* name, int value) const { auto element = Element(true); element.setAttribute(name, value); }
  std::string StringValue() const { return Text(XmlObjMgt::GetStringValue(Element())); }
  void SetStringValue(const char* value) const { auto element = Element(true); XmlObjMgt::SetStringValue(element, value); }
  PersistenceXmlNode AppendElement(const char* tag) const
  {
    auto element = Element(true);
    LDOM_Document document(element.getOwnerDocument());
    const auto child = document.createElement(tag);
    element.appendChild(child);
    return PersistenceXmlNode(registration, context, kind, child);
  }
};

class PersistenceCallbackState final : public PersistenceFrameToken
{
  const BinObjMgt_Persistent& BinaryInput() const
  {
    auto& arguments = Arguments();
    if (arguments.xml || arguments.document || !arguments.retrieval || !arguments.binarySource) throw ScopedCallbackInvalidState();
    return *arguments.binarySource;
  }
  BinObjMgt_Persistent& BinaryOutput() const
  {
    auto& arguments = Arguments();
    if (arguments.xml || arguments.document || arguments.retrieval || !arguments.binaryTarget) throw ScopedCallbackInvalidState();
    return *arguments.binaryTarget;
  }
  PersistenceStorageMap& StorageMap() const
  {
    auto& arguments = Arguments();
    if (arguments.document || arguments.retrieval) throw ScopedCallbackInvalidState();
    if (arguments.xmlWriteMap) return *arguments.xmlWriteMap;
    if (arguments.binaryWriteMap) return *arguments.binaryWriteMap;
    throw ScopedCallbackInvalidState();
  }
  NCollection_DataMap<int, opencascade::handle<Standard_Transient>>& RetrievalMap() const
  {
    auto& arguments = Arguments();
    if (arguments.document || !arguments.retrieval) throw ScopedCallbackInvalidState();
    if (arguments.xmlReadMap) return *arguments.xmlReadMap;
    if (arguments.binaryReadMap) return *arguments.binaryReadMap;
    throw ScopedCallbackInvalidState();
  }
public:
  PersistenceCallbackState(ScopedCallbackId id, ScopedCallbackId frame, unsigned int category)
    : PersistenceFrameToken(id, frame, category) {}
  bool IsDocument() const { return Arguments().document; }
  bool IsXml() const { return Arguments().xml; }
  bool IsRetrieval() const { return Arguments().retrieval; }
  bool IsNewEmpty() const { return Arguments().newEmpty; }
  opencascade::handle<TDF_Attribute> NewEmptyBase() const
  {
    auto& args = Arguments(); if (!args.newEmptyBase) throw ScopedCallbackInvalidState(); return args.newEmptyBase();
  }
  void SetNewEmptyResult(const opencascade::handle<TDF_Attribute>& value) const
  {
    auto& args = Arguments(); if (!args.newEmpty) throw ScopedCallbackInvalidState();
    args.newEmptyResult = value; args.resultSet = true;
  }
  opencascade::handle<TDF_Attribute> SourceAttribute() const { auto& args = Arguments(); if (args.document || args.retrieval || args.newEmpty) throw ScopedCallbackInvalidState(); return args.source; }
  opencascade::handle<TDF_Attribute> TargetAttribute() const { auto& args = Arguments(); if (args.document || !args.retrieval) throw ScopedCallbackInvalidState(); return args.target; }
  opencascade::handle<Message_Messenger> Messenger() const { return Arguments().messenger; }
  void PasteStorageBase(const opencascade::handle<TDF_Attribute>& source) const
  {
    auto& args = Arguments(); if (!args.storageBase || source.IsNull()) throw ScopedCallbackInvalidState(); args.storageBase(source);
  }
  bool PasteRetrievalBase() const { auto& args = Arguments(); if (!args.retrievalBase) throw ScopedCallbackInvalidState(); return args.retrievalBase(); }
  void SetRetrievalResult(bool value) const { auto& args = Arguments(); if (args.document || !args.retrieval || args.newEmpty) throw ScopedCallbackInvalidState(); args.result = value; args.resultSet = true; }
  opencascade::handle<BinMDF_ADriverTable> BinaryTableBase() const { auto& args = Arguments(); if (!args.binaryTableBase) throw ScopedCallbackInvalidState(); return args.binaryTableBase(); }
  opencascade::handle<XmlMDF_ADriverTable> XmlTableBase() const { auto& args = Arguments(); if (!args.xmlTableBase) throw ScopedCallbackInvalidState(); return args.xmlTableBase(); }
  void SetBinaryTable(const opencascade::handle<BinMDF_ADriverTable>& value) const { auto& args = Arguments(); if (!args.document || args.xml || value.IsNull()) throw ScopedCallbackInvalidState(); args.binaryTable = value; args.resultSet = true; }
  void SetXmlTable(const opencascade::handle<XmlMDF_ADriverTable>& value) const { auto& args = Arguments(); if (!args.document || !args.xml || value.IsNull()) throw ScopedCallbackInvalidState(); args.xmlTable = value; args.resultSet = true; }
  int BinaryLength() const { return BinaryInput().Length(); }
  int BinaryPosition() const { return BinaryInput().Position(); }
  bool BinarySetPosition(int value) const { return BinaryInput().SetPosition(value); }
  bool BinaryIsOk() const { return BinaryInput().IsOK(); }
  bool GetInteger(int& value) const { BinaryInput().GetInteger(value); return BinaryInput().IsOK(); }
  bool GetAsciiString(TCollection_AsciiString& value) const { BinaryInput().GetAsciiString(value); return BinaryInput().IsOK(); }
  bool GetGuid(Standard_GUID& value) const { BinaryInput().GetGUID(value); return BinaryInput().IsOK(); }
  void PutInteger(int value) const { BinaryOutput().PutInteger(value); }
  void PutAsciiString(const TCollection_AsciiString& value) const { BinaryOutput().PutAsciiString(value); }
  void PutGuid(const Standard_GUID& value) const { BinaryOutput().PutGUID(value); }
  PersistenceXmlNode XmlElement() const { auto& args = Arguments(); if (!args.xml || args.document || args.newEmpty) throw ScopedCallbackInvalidState(); return PersistenceXmlNode(registration, context, kind, args.retrieval ? args.xmlSource->Element() : args.xmlTarget->Element()); }
  bool IsBound(int key) const { return RetrievalMap().IsBound(key); }
  opencascade::handle<Standard_Transient> Find(int key) const { return RetrievalMap().Find(key); }
  bool Bind(int key, const opencascade::handle<Standard_Transient>& value) const { return RetrievalMap().Bind(key, value); }
  int Add(const opencascade::handle<Standard_Transient>& value) const { return StorageMap().Add(value); }
  int FindIndex(const opencascade::handle<Standard_Transient>& value) const { return StorageMap().FindIndex(value); }
  opencascade::handle<Standard_Transient> FindKey(int index) const { return StorageMap().FindKey(index); }
  int RelocationExtent() const { auto& args = Arguments(); return args.retrieval ? RetrievalMap().Extent() : StorageMap().Extent(); }
  opencascade::handle<Storage_HeaderData> HeaderData() const
  {
    auto& args = Arguments();
    if (args.binaryReadMap) return args.binaryReadMap->GetHeaderData();
    if (args.xmlReadMap) return args.xmlReadMap->GetHeaderData();
    if (args.xmlWriteMap) return args.xmlWriteMap->GetHeaderData();
    throw ScopedCallbackInvalidState();
  }
  void SetHeaderData(const opencascade::handle<Storage_HeaderData>& value) const
  {
    auto& args = Arguments();
    if (args.binaryReadMap) { args.binaryReadMap->SetHeaderData(value); return; }
    if (args.xmlReadMap) { args.xmlReadMap->SetHeaderData(value); return; }
    if (args.xmlWriteMap) { args.xmlWriteMap->SetHeaderData(value); return; }
    throw ScopedCallbackInvalidState();
  }
};
}
