#pragma once
#include "Fixture.hxx"

namespace NestedFixture {
class Consumer {
public:
  struct Derived : public Outer::Value {
    explicit Derived(int number) : Outer::Value(number) {}
    int Twice() const { return Number() * 2; }
  };
  explicit Consumer(int number) : myValue(number) {}
  const Outer::Value& Current() const { return myValue; }
  Outer::Value Copy(const Outer::Value& input) const { return input; }
  occ::handle<Outer::Node> Share(const occ::handle<Outer::Node>& input) const { return input; }
  Other::Value Values[2] = {Other::Value(41), Other::Value(42)};
  occ::handle<Outer::Node> Nodes[2];
  NCollection_List<int> Buckets[2];
private:
  Outer::Value myValue;
};
}
