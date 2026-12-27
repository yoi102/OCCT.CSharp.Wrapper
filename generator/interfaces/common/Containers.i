#ifndef OCCT_APPROVED_CONTAINERS_I
#define OCCT_APPROVED_CONTAINERS_I
%{
#include <NCollection_Array1.hxx>
#include <NCollection_Array2.hxx>
#include <NCollection_Sequence.hxx>
#include <NCollection_List.hxx>
#include <NCollection_HArray1.hxx>
#include <NCollection_HArray2.hxx>
#include <NCollection_HSequence.hxx>
#include <NCollection_Map.hxx>
#include <NCollection_DataMap.hxx>
#include <NCollection_IndexedMap.hxx>
#include <NCollection_IndexedDataMap.hxx>
#include <Standard_OutOfRange.hxx>
#include <optional>
#include <array>
#include <bitset>
#include <complex>
#include <sstream>
#include <string_view>
#include <utility>
%}
// Parser views for approved families. Bounds and storage remain native.
// Only their intrusive Handle instances are public; no raw HArray ownership.
// D179: parser view of std::optional; members are added per instance by %extend.
namespace std { template<class T> class optional {}; }
// D179 batch 6: parser views of plain std values, with the same per-instance members.
namespace std { template<class A, class B> class pair {}; template<class T, unsigned long long N> class array {};
                template<class T> class complex {}; template<unsigned long long N> class bitset {}; }
template<class T> class NCollection_HArray1;
template<class T> class NCollection_HArray2;
template<class T> class NCollection_HSequence;
template<class T> struct NCollection_DefaultHasher;
template<class K, class Hasher = NCollection_DefaultHasher<K>> class NCollection_Map {
public:
  int Extent() const;
  bool IsEmpty() const;
  bool Add(const K& key);
  bool Contains(const K& key) const;
  bool Remove(const K& key);
  void Clear();
};
template<class K, class V, class Hasher = NCollection_DefaultHasher<K>> class NCollection_DataMap {
public:
  int Extent() const;
  bool IsEmpty() const;
  bool Bind(const K& key, const V& value);
  bool TryBind(const K& key, const V& value);
  bool IsBound(const K& key) const;
  bool UnBind(const K& key);
  bool Find(const K& key, V& value) const;
  void Clear();
};
template<class K, class Hasher = NCollection_DefaultHasher<K>> class NCollection_IndexedMap {
public:
  int Extent() const;
  bool IsEmpty() const;
  int Add(const K& key);
  bool Contains(const K& key) const;
  int FindIndex(const K& key) const;
  void Substitute(int index, const K& key);
  void Swap(int first, int second);
  void RemoveLast();
  void RemoveFromIndex(int index);
  bool RemoveKey(const K& key);
  void Clear();
};
template<class K, class V, class Hasher = NCollection_DefaultHasher<K>> class NCollection_IndexedDataMap {
public:
  int Extent() const;
  bool IsEmpty() const;
  int Add(const K& key, const V& value);
  bool Bind(const K& key, const V& value);
  bool TryBind(const K& key, const V& value);
  bool Contains(const K& key) const;
  int FindIndex(const K& key) const;
  void Substitute(int index, const K& key, const V& value);
  void Swap(int first, int second);
  void RemoveLast();
  void RemoveFromIndex(int index);
  void RemoveKey(const K& key);
  void Clear();
};
template<class T> class NCollection_Array1 {
public:
  int Lower() const;
  int Upper() const;
  int Length() const;
  size_t Size() const;
  bool IsEmpty() const;
  void SetValue(int index, const T& value);
};
template<class T> class NCollection_Array2 {
public:
  int LowerRow() const;
  int UpperRow() const;
  int LowerCol() const;
  int UpperCol() const;
  int NbRows() const;
  int NbColumns() const;
  int Length() const;
  size_t Size() const;
  void SetValue(int row, int column, const T& value);
};
template<class T> class NCollection_Sequence {
public:
  int Length() const;
  bool IsEmpty() const;
  void Append(const T& value);
  void Prepend(const T& value);
  void Remove(int index);
  void SetValue(int index, const T& value);
  void Clear();
};
template<class T> class NCollection_List {
public:
  int Size() const;
  bool IsEmpty() const;
  void RemoveFirst();
  void Clear();
};
#endif
