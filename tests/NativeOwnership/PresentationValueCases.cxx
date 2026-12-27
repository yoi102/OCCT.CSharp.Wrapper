#include "OCCTPresentationOwnerFixtureTraits.hxx"
#include <BRepPrimAPI_MakeBox.hxx>
#include <TDocStd_Document.hxx>
#include <XCAFDoc_DocumentTool.hxx>
#include <XCAFDoc_ShapeTool.hxx>
#include <iostream>
#include <stdexcept>

namespace
{
using Policy = OCCTBinding::OcafOwnerPolicy;
void Require(bool value, const char* message) { if (!value) throw std::runtime_error(message); }
template<class T> struct Dispose
{
  void operator()(T* value) const { OCCTBinding::DeleteProxy(value); }
};
template<class T> using Proxy = std::unique_ptr<T, Dispose<T>>;
template<class T> Proxy<T> Track(T* value)
{
  Proxy<T> proxy(value);
  OCCTBinding::TrackProxy<T, Policy>(value);
  return proxy;
}

void StyleCopiesAndAttributeAliases()
{
  occ::handle<TDF_Data> first = new TDF_Data, second = new TDF_Data;
  const auto from = first->Root().FindChild(121), to = second->Root().FindChild(122);
  occ::handle<XCAFDoc_VisMaterial> material = new XCAFDoc_VisMaterial;
  from.AddAttribute(material);
  auto original = Track(new XCAFPrs_Style);
  original->SetMaterial(material);
  OCCTBinding::TrackProxy<XCAFPrs_Style, Policy>(original.get());
  auto copy = Track(new XCAFPrs_Style(*original));
  original.reset();
  auto alias = Track(new occ::handle<XCAFDoc_VisMaterial>(material));
  {
    OCCTBinding::RefreshOwnersOnExit<occ::handle<XCAFDoc_VisMaterial>, Policy> guard(alias.get());
    OCCTBinding::OwnerCallScope call;
    call.Validate();
    from.ForgetAttribute(material);
    to.AddAttribute(material);
    call.Complete();
  }
  Require(first->GetRefCount() == 1, "style pin kept the previous document after attribute reassociation");
  alias.reset(); material.Nullify(); first.Nullify(); second.Nullify();
  OCCTBinding::RequireValidProxy(copy.get());
  Require(copy->Material()->Label().Tag() == 122, "copied style lost material document after source and alias disposal");
}

void IndependentNodeAndMetadataOwners()
{
  occ::handle<TDF_Data> labels = new TDF_Data, cursorData = new TDF_Data, metadata = new TDF_Data;
  auto node = Track(new XCAFPrs_DocumentNode);
  node->Label = labels->Root().FindChild(123);
  node->RefLabel = node->Label;
  cursorData->Root().FindChild(124);
  node->ChildIter = TDF_ChildIterator(cursorData->Root());
  OCCTBinding::TrackProxy<XCAFPrs_DocumentNode, Policy>(node.get());
  auto copy = Track(new XCAFPrs_DocumentNode(*node));
  node.reset(); labels.Nullify(); cursorData.Nullify();
  Require(copy->Label.Tag() == 123 && copy->ChildIter.Value().Tag() == 124,
          "node copy lost an independently owned label or cursor document");
  auto attributes = Track(new RWMesh_NodeAttributes);
  attributes->NamedData = new TDataStd_NamedData;
  metadata->Root().FindChild(125).AddAttribute(attributes->NamedData);
  OCCTBinding::TrackProxy<RWMesh_NodeAttributes, Policy>(attributes.get());
  metadata.Nullify();
  Require(attributes->NamedData->Label().Tag() == 125, "node metadata lost its document");
}

void ExplorerRootCursorIsIndependent()
{
  occ::handle<TDocStd_Document> document = new TDocStd_Document(TCollection_ExtendedString("BinXCAF"));
  auto tool = XCAFDoc_DocumentTool::ShapeTool(document->Main());
  BRepPrimAPI_MakeBox firstBox(1., 2., 3.), secondBox(4., 5., 6.);
  NCollection_Sequence<TDF_Label> roots;
  roots.Append(tool->AddShape(firstBox.Shape(), false));
  roots.Append(tool->AddShape(secondBox.Shape(), false));
  const int expected = roots.Value(2).Tag();
  auto source = Track(new XCAFPrs_DocumentExplorer(document, roots, XCAFPrs_DocumentExplorerFlags_NoStyle));
  source->Next();
  OCCTBinding::TrackProxy<XCAFPrs_DocumentExplorer, Policy>(source.get());
  auto copy = Track(OCCTBinding::PresentationStorage::CopyDocumentExplorer(*source));
  source.reset(); tool.Nullify(); document.Nullify(); roots.Clear();
  Require(copy->More() && copy->Current().Label.Tag() == expected, "explorer copy lost its exact native position");
  copy->Next();
  Require(!copy->More(), "copied root cursor did not reach exhaustion independently");
  auto exhausted = Track(OCCTBinding::PresentationStorage::CopyDocumentExplorer(*copy));
  copy.reset();
  Require(!exhausted->More(), "exhausted explorer copy changed its state");
  auto empty = Track(new XCAFPrs_DocumentExplorer);
  auto emptyCopy = Track(OCCTBinding::PresentationStorage::CopyDocumentExplorer(*empty));
  empty.reset();
  Require(!emptyCopy->More(), "default explorer copy became nonempty");
}
}

int main()
{
  try
  {
    for (int iteration = 0; iteration < 10000; ++iteration)
    {
      StyleCopiesAndAttributeAliases();
      IndependentNodeAndMetadataOwners();
      ExplorerRootCursorIsIndependent();
      const auto statistics = OCCTBinding::GetRegistryStatistics();
      Require(statistics.proxies == 0 && statistics.identities == 0 && statistics.ownerReferences == 0,
              "presentation value registry or hidden owner pins leaked");
    }
    std::cout << "presentation value copies, mutable material aliases and independent explorer cursors passed\n";
    return 0;
  }
  catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
