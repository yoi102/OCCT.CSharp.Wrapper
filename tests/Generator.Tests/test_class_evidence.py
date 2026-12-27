from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "generator"))
from occtwrap.class_evidence import summarize


class ClassEvidence(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory)
        cs = root / "csharp/Foundation"
        cs.mkdir(parents=True)
        for name in ("Handle_A", "Ns_B", "Empty"):
            (cs / (name + ".cs")).write_text("namespace OCCT { public class " + name + " {} }")
        plan = dict(modules=[dict(name="Foundation")], type_owners={"A": "Foundation", "Ns::B": "Foundation", "Empty": "Foundation"},
                    handle_owners={"Handle_A": "Foundation"}, members=[
                        dict(owner="Foundation", receiver="A", member_id="a", signature="A::F", variants=[dict(binding_id="a0"), dict(binding_id="a1")]),
                        dict(owner="Foundation", receiver="Ns::B", member_id="b", signature="Ns::B::G", variants=[dict(binding_id="b0")])])
        coverage = dict(modules=[dict(module="Foundation", candidate_classes=4)])
        def stage(name):
            return dict(status=name + "_members_attributed", members=[dict(binding_id=key, status=name + "_member_attributed") for key in ("a0", "a1", "b0")])
        runtime = dict(status="runtime_members_attributed", members=[dict(binding_id=key, status="not_observed" if key == "a1" else "runtime_member_observed") for key in ("a0", "a1", "b0")])
        contract = dict(status="metadata_read_only", assemblies={"OCCT.Wrapper.Foundation": dict(rows={
            "Type|OCCT." + name: json.dumps(dict(flags=1)) for name in ("Handle_A", "Ns_B", "Empty")})})
        return root, plan, coverage, stage("native"), stage("managed"), contract, runtime

    def test_unmeasured_stages_remain_null(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan, coverage, *_ = self.fixture(directory)
            result = summarize(plan, coverage, root, "OCCT")
            self.assertEqual(3, result["totals"]["generated_classes"])
            self.assertIsNone(result["totals"]["native_compiled_classes"])
            self.assertIsNone(result["totals"]["runtime_exercised_classes"])

    def test_empty_native_surface_and_partial_runtime_are_not_fully_covered(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan, coverage, native, managed, contract, runtime = self.fixture(directory)
            result = summarize(plan, coverage, root, "OCCT", native, managed, contract, runtime)
            self.assertEqual(dict(candidate_classes=4, admitted_classes=3, generated_classes=3, native_compiled_classes=2,
                                  managed_compiled_classes=3, runtime_exercised_classes=2,
                                  runtime_complete_admitted_surface_classes=1, native_class_count_exclusions=1), result["totals"])

    def test_missing_proxy_and_wrong_compiled_owner_are_rejected(self):
        for generated in (True, False):
            with tempfile.TemporaryDirectory() as directory:
                root, plan, coverage, native, managed, contract, runtime = self.fixture(directory)
                if generated:
                    (root / "csharp/Foundation/Handle_A.cs").write_text("// public class Handle_Alias {}")
                else:
                    del contract["assemblies"]["OCCT.Wrapper.Foundation"]["rows"]["Type|OCCT.Handle_A"]
                with self.assertRaisesRegex(ValueError, "no actual public generated proxy|absent from its actual owner"):
                    summarize(plan, coverage, root, "OCCT", native, managed, contract, runtime)

    def test_member_evidence_must_cover_exact_binding_identity_set(self):
        with tempfile.TemporaryDirectory() as directory:
            root, plan, coverage, native, *_ = self.fixture(directory)
            native["members"][0]["binding_id"] = "foreign"
            with self.assertRaisesRegex(ValueError, "exact complete member evidence"):
                summarize(plan, coverage, root, "OCCT", native=native)


if __name__ == "__main__":
    unittest.main()
