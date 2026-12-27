#include "BindingTrace.hxx"
#include <iostream>
#include <stdexcept>
#include <thread>

void Require(bool condition) { if (!condition) throw std::runtime_error("Member trace check failed"); }
int main()
{
  try
  {
    OCCTBinding::RecordMemberCall("disabled");
    OCCTBinding::BeginMemberTrace();
    Require(OCCTBinding::EndMemberTrace().empty());
    OCCTBinding::BeginMemberTrace();
    OCCTBinding::RecordMemberCall("b_second");
    OCCTBinding::RecordMemberCall("b_first");
    OCCTBinding::RecordMemberCall("b_first");
    bool nestedRejected = false;
    try { OCCTBinding::BeginMemberTrace(); } catch (const std::logic_error&) { nestedRejected = true; }
    Require(nestedRejected);
    std::string workerResult;
    std::thread worker([&] {
      OCCTBinding::RecordMemberCall("unscoped-worker");
      OCCTBinding::BeginMemberTrace();
      OCCTBinding::RecordMemberCall("worker-only");
      workerResult = OCCTBinding::EndMemberTrace();
    });
    worker.join();
    Require(workerResult == "worker-only\n");
    Require(OCCTBinding::EndMemberTrace() == "b_first\nb_second\n");
    bool inactiveRejected = false;
    try { OCCTBinding::EndMemberTrace(); } catch (const std::logic_error&) { inactiveRejected = true; }
    Require(inactiveRejected);
    OCCTBinding::BeginMemberTrace();
    Require(OCCTBinding::EndMemberTrace().empty());
    std::cout << "PASS disabled calls, deduplication, deterministic order, nested scope rejection, thread isolation, inactive scope rejection, scope reset\n";
    return 0;
  }
  catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
