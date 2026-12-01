"""
Unit tests for Part 2 — 3NF violation detection and decomposition.

Run:
  python -m unittest tests.test_3nf -v
"""

from __future__ import annotations

import unittest

from agent.models import FunctionalDependency
from agent.normalization import (
    analyze_3nf,
    attribute_closure,
    decompose_to_3nf,
    minimal_cover,
    verify_decomposition_is_3nf,
)


def fd(text: str) -> FunctionalDependency:
    return FunctionalDependency.parse(text)


class TestClosureAndCover(unittest.TestCase):
    def test_attribute_closure(self):
        fds = [fd("A -> B"), fd("B -> C")]
        self.assertEqual(attribute_closure(["A"], fds), frozenset({"A", "B", "C"}))

    def test_minimal_cover_splits_and_removes_redundant(self):
        fds = [fd("A -> B,C"), fd("B -> C"), fd("A -> C")]
        cover = minimal_cover(fds)
        # A→C is redundant given A→B and B→C
        as_str = sorted(str(x) for x in cover)
        self.assertTrue(any("A" in str(x) and "B" in str(x) for x in cover))
        # No A → C should remain if B → C and A → B are present
        self.assertFalse(any(x.determinant == frozenset({"A"}) and x.dependent == frozenset({"C"}) for x in cover))


class TestAnalyze3NF(unittest.TestCase):
    def test_detects_transitive_dependency(self):
        attrs = ["StudentID", "StudentName", "AdvisorID", "AdvisorName", "CourseID", "Grade"]
        fds = [
            fd("StudentID -> StudentName,AdvisorID"),
            fd("AdvisorID -> AdvisorName"),
            fd("StudentID,CourseID -> Grade"),
        ]
        analysis = analyze_3nf("StudentCourse", attrs, fds)
        self.assertFalse(analysis.is_3nf)
        # AdvisorID → AdvisorName should be flagged (AdvisorID not superkey, AdvisorName non-prime)
        reasons = " ".join(str(v) for v in analysis.violations)
        self.assertIn("AdvisorName", reasons)

    def test_already_3nf(self):
        attrs = ["EmpID", "EmpName", "DeptID"]
        fds = [fd("EmpID -> EmpName,DeptID")]
        analysis = analyze_3nf("Employee", attrs, fds)
        self.assertTrue(analysis.is_3nf)
        self.assertEqual(analysis.violations, [])

    def test_supplier_parts_not_3nf(self):
        attrs = ["Sno", "Sname", "City", "Status", "Pno", "Qty"]
        fds = [
            fd("Sno -> Sname,City,Status"),
            fd("City -> Status"),
            fd("Sno,Pno -> Qty"),
        ]
        analysis = analyze_3nf("SupplierParts", attrs, fds)
        self.assertFalse(analysis.is_3nf)
        self.assertGreaterEqual(len(analysis.violations), 1)


class TestDecompose3NF(unittest.TestCase):
    def test_supplier_decomposition_is_3nf_and_preserves_fds(self):
        attrs = ["Sno", "Sname", "City", "Status", "Pno", "Qty"]
        fds = [
            fd("Sno -> Sname,City,Status"),
            fd("City -> Status"),
            fd("Sno,Pno -> Qty"),
        ]
        result = decompose_to_3nf("SupplierParts", attrs, fds)
        self.assertTrue(result.preserved_fds)
        problems = verify_decomposition_is_3nf(result)
        self.assertEqual(problems, [], msg=problems)
        # Expect multiple relations (at least Status separated, and Qty on (Sno,Pno))
        self.assertGreaterEqual(len(result.relations), 2)
        # All original attributes appear somewhere
        union = set()
        for rel in result.relations:
            union |= set(rel.attributes)
        self.assertEqual(union, set(attrs))

    def test_student_decomposition(self):
        attrs = ["StudentID", "StudentName", "AdvisorID", "AdvisorName", "CourseID", "Grade"]
        fds = [
            fd("StudentID -> StudentName,AdvisorID"),
            fd("AdvisorID -> AdvisorName"),
            fd("StudentID,CourseID -> Grade"),
        ]
        result = decompose_to_3nf("StudentCourse", attrs, fds)
        self.assertTrue(result.preserved_fds)
        self.assertEqual(verify_decomposition_is_3nf(result), [])
        # AdvisorName should live with AdvisorID, not only with StudentID
        advisor_rel = [
            r for r in result.relations if "AdvisorName" in r.attributes
        ]
        self.assertTrue(advisor_rel)
        self.assertTrue(all("AdvisorID" in r.attributes for r in advisor_rel))

    def test_already_3nf_stays_single_or_equivalent(self):
        attrs = ["EmpID", "EmpName", "DeptID"]
        fds = [fd("EmpID -> EmpName,DeptID")]
        result = decompose_to_3nf("Employee", attrs, fds)
        self.assertTrue(result.preserved_fds)
        self.assertEqual(verify_decomposition_is_3nf(result), [])
        union = set()
        for rel in result.relations:
            union |= set(rel.attributes)
        self.assertEqual(union, set(attrs))


class TestPipelineDemo(unittest.TestCase):
    def test_demo_pipeline_generates_expected_artifacts(self):
        import tempfile
        from pathlib import Path

        from agent.pipeline import run_demo

        with tempfile.TemporaryDirectory() as tmp:
            result = run_demo(output_dir=tmp)
            self.assertEqual(result.mode, "demo")
            for key in ("er_text", "er_mermaid", "schema", "ddl", "report"):
                path = Path(result.output_files[key])
                self.assertTrue(path.exists(), msg=key)
                self.assertGreater(path.stat().st_size, 0, msg=key)
            ddl = Path(result.output_files["ddl"]).read_text(encoding="utf-8")
            self.assertIn("CREATE TABLE", ddl)
            self.assertIn("Book", ddl)
            self.assertIn("Author", ddl)


if __name__ == "__main__":
    unittest.main()
