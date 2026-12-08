import unittest

from rhmath_micro.flash_distill import admit, heldout, select, training_stop
from rhmath_micro.openmath_distill import qkey


class FlashDistillTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "problem": "Find the exact sum of the integers 1 through 6, inclusive.",
            "response": "Pair the first and last terms, then the second and second-last terms, "
                        "and then the two middle terms. Each of the three pairs sums to seven. "
                        r"The exact sum is \boxed{21}.",
            "gt_answer": "21",
            "source": "math",
            "domain": "Algebra",
            "task_id": "source-id",
            "status": "ok",
            "model": "deepseek-flash",
            "finish_reason": "stop",
            "reasoning": "This private-draft field is deliberately not a training target.",
        }

    def test_audits_direct_teacher_solution_without_importing_draft(self):
        row, why = admit(self.row, set())
        self.assertIsNone(why)
        self.assertEqual(row["solution"], self.row["response"])
        self.assertNotIn("reasoning", row)
        rows, reasons = select([self.row, self.row], set())
        self.assertEqual(len(rows), 1)
        self.assertEqual(reasons["blocked_or_duplicate"], 1)

    def test_rejects_wrong_teacher_truncation_heldout_and_conflicts(self):
        self.assertEqual(admit({**self.row, "model": "other"}, set())[1], "teacher_or_finish")
        self.assertEqual(admit({**self.row, "finish_reason": "length"}, set())[1],
                         "teacher_or_finish")
        self.assertEqual(admit({**self.row, "gt_answer": "22"}, set())[1], "exact_answer")
        self.assertEqual(admit(self.row, {qkey(self.row["problem"])})[1],
                         "blocked_or_duplicate")
        conflict = {"response": r"Answer: 22. " + self.row["response"]}
        self.assertEqual(admit({**self.row, **conflict}, set())[1], "conflicting_answers")

    def test_heldout_identity_is_unique(self):
        cases = heldout()
        self.assertEqual(len(cases), 9)
        self.assertEqual(len({r["key"] for r in cases}), 9)
        self.assertEqual({r["domain"] for r in cases}, {"school", "university", "graduate"})

    def test_stage_and_evaluation_time_reserve(self):
        self.assertTrue(training_stop(1000,9))
        self.assertFalse(training_stop(1200,9))
        self.assertFalse(training_stop(120,9,True))
        self.assertTrue(training_stop(30,9,True))
        with self.assertRaises(ValueError):training_stop(100,0)
