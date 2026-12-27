# Managed metadata contract

The tool and its fixture were built locally on 2026-10-23 with .NET 10.0.402;
the compiled fixture's binding attribution checks passed. Production OCCT
assemblies were subsequently built and inspected in the complete p14 run. Initial fixture evidence:
`reports/runs/20261023-member-version-local-01`. The tool uses
System.Reflection.Metadata/PEReader from .NET 10. It never loads the inspected
assembly, runs an initializer or invokes its P/Invoke methods.

Production Build/Pack compiles this tool into that
run's isolated directory and writes `managed-contract.json` for every actual
module assembly. Standalone invocation after building the tool is:

```text
<dotnet> <ManagedContract.dll> <new-report.json> <module-assembly.dll> [...]
```

The report covers every defined type/member, including private interop helpers:
type ownership, inheritance/interfaces, generic constraints, signatures and
class/value-type encoding, constants, parameter direction/defaults, field layout,
custom attributes, marshaling descriptors, P/Invoke library/entry/convention and
explicit method implementations. It rejects non-neutral IL, non-net10.0,
embedded managed resources, static RVA payloads, multifile assemblies and type
forwarders until those gain explicit comparison rules.

MVID, PE timestamps, debug paths and method bodies are excluded from contract
rows. A separate `binding_evidence` section decodes IL instruction boundaries,
follows local call/callvirt/newobj edges and links public attributed proxy methods
to their compiled P/Invoke entries. Constructor helpers are followed; ldftn and
ldtoken do not count as invocation edges. No target assembly code is executed.
This proves compiled associations, not call execution or semantic correctness.
Equality of contract rows alone is insufficient for sharing a managed assembly. Candidate comparison
also requires identical authored-source fingerprints, exact generated C#/props,
module graphs and type owners, and verifies report hashes against the actual
nupkg assemblies. A merged package must still undergo fresh consumption on every
included RID.

`tests/ManagedContractFixture` is a metadata fixture containing a 64-bit
enum, struct layout, generics, property accessors, explicit interface method,
default/ref arguments and an internal UTF-8 P/Invoke. The local validation built it into separate
directories with no extra constant, `ALTER_CONSTANT`, and `ALTER_MARSHAL`.
All three contracts were extracted; the enum constant and method parameter marshal changes were detected in the exact affected metadata rows. Never invoke the fixture import: it intentionally has no native
implementation. Synthetic comparison/inventory scenarios are in
`tests/Generator.Tests/test_managed_contracts.py`; these synthetic comparison
cases passed in the same local run. ALTER_CONSTANT/ALTER_MARSHAL compiled variants passed in
`G:/proCache/ocw77/metadata-variants-02/summary.json`; the first helper setup failure remains in `metadata-variants-01`. These checks do not establish cross-RID compatibility.

`BindingFixture.cs` additionally exercises attributed direct calls, a constructor
helper, a switch without native calls, and a function reference without invocation.
After reading the compiled fixture, run
`<python> tools/Assert-MemberMetadataFixture.py <fixture-contract.json>`.
These checks passed locally. `tools/Test-SwigMemberEvidence.py` also generated
and attributed two synthetic SWIG modules; their real compiled C# proxies were
read with this tool and matched 6 members / 7 parameter variants. This fixture
does not prove production OCCT coverage or native compilation.
