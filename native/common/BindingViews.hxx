#pragma once
#include "BindingGuardErrors.hxx"
#include <cstddef>
#include <memory>
#include <vector>
#include <utility>
#include <limits>
#include <cstdint>
#include <type_traits>
#include "BindingOwnerErrors.hxx"
#include <Standard_NullObject.hxx>
#include <Standard_OutOfRange.hxx>
#include <stdexcept>

#if defined(_WIN32)
# if defined(OCCT_WRAPPER_FOUNDATION_EXPORTS)
#  define OCCT_VIEW_API __declspec(dllexport)
# else
#  define OCCT_VIEW_API __declspec(dllimport)
# endif
#else
# define OCCT_VIEW_API __attribute__((visibility("default")))
#endif

namespace OCCTBinding
{
class InvalidatedBufferView : public InvalidatedProxy
{
public:
  const char* what() const noexcept override { return "Native buffer view owner has been disposed or invalidated"; }
};
class ViewOwnerState;
using ViewOwnerToken=std::shared_ptr<ViewOwnerState>;
OCCT_VIEW_API void RegisterViewStorage(const void* root,std::vector<const void*> aliases);
OCCT_VIEW_API void InvalidateViewStorage(const void* alias) noexcept;
OCCT_VIEW_API ViewOwnerToken AcquireViewOwner(const void* alias);
OCCT_VIEW_API void RequireViewOwner(const ViewOwnerToken& token);
struct ViewRegistryStatistics { std::size_t owners,aliases,states; };
OCCT_VIEW_API ViewRegistryStatistics GetViewRegistryStatistics();

// The generator specializes only types participating in reviewed buffer
// contracts, including each public inheritance path to an applicable base.
template<class T> struct ViewProxyTraits
{
  static constexpr bool Enabled=false;
};
template<class T> void RegisterViewProxy(T* proxy)
{
  if constexpr(ViewProxyTraits<T>::Enabled)
    if(proxy)RegisterViewStorage(proxy,ViewProxyTraits<T>::Aliases(proxy));
}
template<class T> void InvalidateViewProxy(T* proxy) noexcept
{
  if constexpr(ViewProxyTraits<T>::Enabled)
    if(proxy)InvalidateViewStorage(proxy);
}
template<class T> std::size_t CheckedViewLength(T value)
{
  static_assert(std::is_integral_v<T> && sizeof(T)<=sizeof(std::uintmax_t));
  if constexpr(std::is_signed_v<T>)
    if(value<0)throw std::length_error("Native buffer length is negative");
  if(static_cast<std::uintmax_t>(value)>(std::numeric_limits<std::size_t>::max)())
    throw std::length_error("Native buffer length exceeds size_t");
  return static_cast<std::size_t>(value);
}

template<class T> class BufferView
{
public:
  using Reader=const T* (*)(const void*);
  using Writer=T* (*)(void*);
  using LengthReader=std::size_t (*)(const void*);
  static BufferView Create(const void* owner,Reader reader,Writer writer,LengthReader length)
  {
    auto token=AcquireViewOwner(owner);
    BufferView view(owner,std::move(token),reader,writer,length);
    // Invoke the original accessor once as part of the attributed native
    // action. Subsequent accesses reacquire storage after validating owner.
    view.ReadPointer(view.Length());
    return view;
  }
  ~BufferView() noexcept=default;
  BufferView(const BufferView&)=default;
  std::size_t Length() const { Validate();return myLength(myOwner); }
  bool IsReadOnly() const { Validate();return myWriter==nullptr; }
  T Value(std::size_t index) const
  {
    const std::size_t length=Length();
    if(index>=length)throw OCCTBinding::GuardOutOfRange("Buffer view index");
    return ReadPointer(length)[index];
  }
  void SetValue(std::size_t index,const T& value)
  {
    const std::size_t length=Length();
    if(index>=length)throw OCCTBinding::GuardOutOfRange("Buffer view index");
    if(!myWriter)throw std::invalid_argument("Buffer view is read-only");
    T* pointer=myWriter(const_cast<void*>(myOwner));
    if(!pointer)throw OCCTBinding::GuardNullObject("Null native buffer");
    pointer[index]=value;
  }
  BufferView Share() const { Validate();return *this; }
private:
  BufferView(const void* owner,ViewOwnerToken token,Reader reader,Writer writer,LengthReader length)
    :myOwner(owner),myToken(std::move(token)),myReader(reader),myWriter(writer),myLength(length) {}
  void Validate() const { RequireViewOwner(myToken); }
  const T* ReadPointer(std::size_t length) const
  {
    const T* pointer=myReader(myOwner);
    if(length && !pointer)throw OCCTBinding::GuardNullObject("Null native buffer");
    return pointer;
  }
  const void* myOwner;
  ViewOwnerToken myToken;
  Reader myReader;
  Writer myWriter;
  LengthReader myLength;
};
}
