import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from check import compare, records, assess

EX = Path(__file__).with_name("examples")


class EvaluationTests(unittest.TestCase):
    def test_paired_regression_despite_equal_total(self):
        report = compare(EX/"labels.jsonl", EX/"baseline.jsonl", EX/"candidate.jsonl", 3)
        self.assertEqual(report["regressions"], ["refund"])
        self.assertEqual(report["by_slice"]["shipping"]["candidate_mean_recall"], 1)
        self.assertIsNone(report["by_slice"]["unknown"]["candidate_mean_recall"])

    def test_k_bounds_citation(self):
        case = {"sources": ["a"]}
        prediction = {"retrieved": ["b", "a"], "cited": ["a"], "abstain": False}
        self.assertFalse(assess(case, prediction, 1)["pass"])
        self.assertTrue(assess(case, prediction, 2)["pass"])

    def test_abstention_with_citation_fails(self):
        self.assertFalse(assess({"sources":[]}, {"retrieved":[], "cited":["a"], "abstain":True}, 2)["pass"])

    def test_duplicate_ids_and_missing_cases(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/"in.jsonl"
            row = (EX/"candidate.jsonl").read_text().splitlines()[0] + "\n"
            path.write_text(row*2)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                records(path, {})
            path.write_text(row)
            with self.assertRaisesRegex(ValueError, "same case"):
                compare(EX/"labels.jsonl", EX/"baseline.jsonl", path, 3)
