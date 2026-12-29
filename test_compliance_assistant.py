"""Regression checks for the fictional vendor-policy workflow."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from compliance_assistant import CONTROLS, review


class ReviewTests(unittest.TestCase):
    def case(self, personal=True, evidence=None):
        return {"vendor": "Example Vendor", "processes_personal_data": personal,
                "evidence": {} if evidence is None else evidence}

    def test_missing_and_unmet_are_distinct(self):
        result = review(self.case(evidence={"security_review_complete": True,
                              "data_processing_agreement_signed": False}))
        self.assertEqual(result["review_status"], "follow_up_required")
        self.assertEqual([item["status"] for item in result["findings"]],
                         ["met", "not_met", "missing"])
        self.assertIsNone(result["findings"][0]["follow_up"])
        self.assertTrue(result["findings"][1]["follow_up"])
        self.assertIsNone(result["findings"][0]["evidence_source"])
        self.assertIsNone(result["findings"][0]["evidence_excerpt"])

    def test_sourced_evidence_is_returned_with_its_finding(self):
        result = review(self.case(evidence={
            "security_review_complete": {
                "value": True,
                "source": "security-review-summary.txt",
                "excerpt": "Security review status: complete.",
            },
        }))
        finding = result["findings"][0]
        self.assertEqual(finding["evidence"], True)
        self.assertEqual(finding["evidence_source"], "security-review-summary.txt")
        self.assertEqual(finding["evidence_excerpt"], "Security review status: complete.")
        self.assertEqual(finding["status"], "met")

    def test_sourced_evidence_schema_and_size_are_validated(self):
        invalid_evidence = [
            {"value": True, "source": "policy.txt"},
            {"value": "true", "source": "policy.txt", "excerpt": "Complete."},
            {"value": True, "source": " ", "excerpt": "Complete."},
            {"value": True, "source": "policy.txt", "excerpt": "Complete.", "extra": "no"},
            {"value": True, "source": "policy.txt", "excerpt": "x" * 1001},
        ]
        for observed in invalid_evidence:
            with self.subTest(observed=observed), self.assertRaises(ValueError):
                review(self.case(evidence={"security_review_complete": observed}))

    def test_complete_case_is_ready_for_human_not_approved(self):
        result = review(self.case(evidence={control: True for control in CONTROLS}))
        self.assertEqual(result["review_status"], "ready_for_human_review")
        self.assertTrue(all(item["status"] == "met" for item in result["findings"]))

    def test_non_personal_data_case_only_requires_security(self):
        result = review(self.case(False, {"security_review_complete": True}))
        self.assertEqual(result["review_status"], "ready_for_human_review")
        self.assertEqual([item["control"] for item in result["findings"]],
                         ["security_review_complete"])

    def test_explicit_null_is_missing(self):
        result = review(self.case(evidence={"security_review_complete": None}))
        self.assertEqual(result["findings"][0]["status"], "missing")

    def test_invalid_case_rejected(self):
        for case in ([], {}, {"vendor": " ", "processes_personal_data": True},
                     self.case("yes"), self.case(evidence=[]),
                     self.case(evidence={"security_review_complete": 1}),
                     self.case(evidence={"security_review_complete": "true"})):
            with self.subTest(case=case), self.assertRaises(ValueError):
                review(case)

    def test_unknown_evidence_control_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown evidence controls"):
            review(self.case(evidence={"security_review_complet": True}))

    def test_invalid_inapplicable_evidence_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be true, false, or null"):
            review(self.case(False, {"security_review_complete": True,
                                    "retention_schedule_documented": "yes"}))

    def test_valid_inapplicable_evidence_does_not_add_controls(self):
        result = review(self.case(False, {"security_review_complete": True,
                                          "retention_schedule_documented": False}))
        self.assertEqual(result["review_status"], "ready_for_human_review")
        self.assertEqual(len(result["findings"]), 1)

    def test_sample_cli(self):
        script = Path(__file__).with_name("compliance_assistant.py")
        process = subprocess.run([sys.executable, str(script)], capture_output=True,
                                 text=True, check=True)
        self.assertEqual(json.loads(process.stdout)["review_status"], "follow_up_required")

    def test_ambiguous_json_cli_fails_without_report(self):
        script = Path(__file__).with_name("compliance_assistant.py")
        cases = [
            '{"vendor":"Example","processes_personal_data":true,'
            '"evidence":{"security_review_complete":false,"security_review_complete":true}}',
            '{"vendor":"Example","processes_personal_data":true,'
            '"evidence":{"security_review_complete":{"value":false,"value":true,'
            '"source":"review.txt","excerpt":"Complete"}}}',
            '{"vendor":"Example","processes_personal_data":true,"unused":NaN}',
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ambiguous.json"
            for case in cases:
                with self.subTest(case=case):
                    path.write_text(case, encoding="utf-8")
                    process = subprocess.run([sys.executable, str(script), str(path)],
                                             capture_output=True, text=True)
                    self.assertEqual(process.returncode, 2)
                    self.assertEqual(process.stdout, "")
                    self.assertIn("error:", process.stderr)

    def test_malformed_json_cli_fails_without_report(self):
        script = Path(__file__).with_name("compliance_assistant.py")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{", encoding="utf-8")
            process = subprocess.run([sys.executable, str(script), str(path)],
                                     capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)
        self.assertEqual(process.stdout, "")
        self.assertIn("error:", process.stderr)


if __name__ == "__main__":
    unittest.main()
