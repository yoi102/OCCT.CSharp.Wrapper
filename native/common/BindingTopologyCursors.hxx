#pragma once
#include "BindingOwners.hxx"
#include <TopoDS_Iterator.hxx>
#include <TopoDS_TShape.hxx>
#include <memory>
#include <utility>

namespace OCCTBinding::TopologyCursorStorage
{
inline OwnerSnapshot Snapshot(const TopoDS_Iterator& cursor)
{
  RequireValidProxy(&cursor);
  if (!IsTracked(&cursor)) throw InvalidatedProxy();
  auto result = OwnersForIdentity(&cursor);
  result.authoritative = true;
  return result;
}

inline OwnerSnapshot SourceOwners(const TopoDS_Shape& source)
{
  OwnerSnapshot result{{}, true};
  if (!source.IsNull()) result.owners.emplace_back(source.TShape());
  return result;
}

inline TopoDS_Iterator* Create()
{
  auto cursor = std::make_unique<TopoDS_Iterator>();
  Track(cursor.get(), cursor.get(), OwnerSnapshot{{}, true});
  return cursor.release();
}

template<class... Flags>
TopoDS_Iterator* Create(const TopoDS_Shape& source, Flags&&... flags)
{
  auto owners = SourceOwners(source);
  auto cursor = std::make_unique<TopoDS_Iterator>(source, std::forward<Flags>(flags)...);
  Track(cursor.get(), cursor.get(), std::move(owners));
  return cursor.release();
}

inline TopoDS_Iterator* Copy(const TopoDS_Iterator& source)
{
  auto owners = Snapshot(source);
  auto cursor = std::make_unique<TopoDS_Iterator>(source);
  Track(cursor.get(), cursor.get(), std::move(owners));
  return cursor.release();
}

template<class... Flags>
void Initialize(TopoDS_Iterator* cursor, const TopoDS_Shape& source, Flags&&... flags)
{
  auto previous = Snapshot(*cursor);
  auto replacement = SourceOwners(source);
  MergeOwners(previous.owners, replacement.owners);
  // The original operation can update the location before switching the list.
  // Pin both graphs until it finishes, including its exceptional exit.
  Track(cursor, cursor, std::move(previous));
  cursor->Initialize(source, std::forward<Flags>(flags)...);
  Track(cursor, cursor, std::move(replacement));
}
}

template<> struct OCCTBinding::ValueOwnerTraits<TopoDS_Iterator>
{
  template<class Policy> static OCCTBinding::OwnerSnapshot Acquire(const TopoDS_Iterator& cursor)
  {
    return OCCTBinding::TopologyCursorStorage::Snapshot(cursor);
  }
};
