import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import mapper

CROSSWALK = mapper.load_crosswalk(mapper.DEFAULT_CROSSWALK)


class TestCrosswalk(unittest.TestCase):
    def test_all_14_controls(self):
        self.assertEqual(sorted(CROSSWALK["controls"]),
                         [f"AG-{i:02d}" for i in range(1, 15)])

    def test_twelve_frameworks(self):
        self.assertEqual(len(CROSSWALK["frameworks"]), 12)

    def test_mapping_shape(self):
        for control in CROSSWALK["controls"].values():
            self.assertTrue(control["mappings"])
            for m in control["mappings"]:
                self.assertIn(m["framework"], CROSSWALK["frameworks"])
                self.assertIn(m["confidence"], ("high", "medium", "low"))
                self.assertTrue(m["requirement"])


class TestViews(unittest.TestCase):
    def test_control_view(self):
        view = mapper.control_view(CROSSWALK, "AG-07")
        frameworks = {m["framework"] for m in view["mappings"]}
        self.assertIn("HIPAA", frameworks)
        self.assertIn("EU AI Act", frameworks)

    def test_control_case_insensitive(self):
        self.assertIsNotNone(mapper.control_view(CROSSWALK, "ag-07"))

    def test_unknown_control(self):
        self.assertIsNone(mapper.control_view(CROSSWALK, "AG-99"))

    def test_framework_view_coverage_and_gaps(self):
        view = mapper.framework_view(CROSSWALK, "HIPAA")
        self.assertEqual(len(view["covered"]) + len(view["gaps"]), 14)
        self.assertTrue(view["covered"])

    def test_framework_case_insensitive(self):
        self.assertIsNotNone(mapper.framework_view(CROSSWALK, "hipaa"))

    def test_unknown_framework(self):
        self.assertIsNone(mapper.framework_view(CROSSWALK, "Nope"))

    def test_evidence_view_sorted(self):
        rows = mapper.evidence_view(CROSSWALK)["evidence_reuse"]
        self.assertEqual(len(rows), 14)
        counts = [r["framework_count"] for r in rows]
        self.assertEqual(counts, sorted(counts, reverse=True))

    def test_cli_exit_codes(self):
        self.assertEqual(mapper.main(["control", "AG-07"]), 0)
        self.assertEqual(mapper.main(["framework", "HIPAA"]), 0)
        self.assertEqual(mapper.main(["evidence"]), 0)
        self.assertEqual(mapper.main(["control", "AG-99"]), 2)
        self.assertEqual(mapper.main(["framework", "Nope"]), 2)


if __name__ == "__main__":
    unittest.main()
