import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from rhmath_micro.reasoning_repair import choose, only_errors, score_response, verified_rows, write
from rhmath_micro.reasoning_repair_data import make, splits


class ReasoningRepairTests(unittest.TestCase):
    def test_selection_and_training_identity(self):
        data = splits()
        rows = sum(data.values(), [])
        self.assertEqual(len({r.key for r in rows}), len(rows))
        self.assertEqual(len({r.question for r in rows}), len(rows))
        self.assertFalse({r.family for r in data["transfer"]}
                         & {r.family for r in data["train"]+data["select"]})
        self.assertEqual({r.level for r in data["transfer"]}, {"school", "university", "graduate"})

    def test_only_observed_wrong_answers_are_corrections(self):
        train = splits()["train"][:4]
        outputs = [(True, "0"), (False, "0"), (True, "no final answer"),
                   (True, train[3].answer)]
        attempts = [dict(key=r.key, complete=eos,
                         **score_response("Answer: "+text, eos, r.answer))
                    for r, (eos, text) in zip(train, outputs)]
        self.assertEqual(only_errors(train, attempts), train[:1])
        attempts[0]["key"] = splits()["transfer"][0].key
        with self.assertRaises(ValueError):
            only_errors(train, attempts)

    def test_order_prefers_math_and_stops_on_partial_reports(self):
        rows = {"fast": dict(n=9, correct=1, answer_correct=1, parsed=3, incomplete=0, seconds=1),
                "better": dict(n=9, correct=2, answer_correct=3, parsed=3, incomplete=1, seconds=100)}
        self.assertEqual(choose(rows, 9), "better")
        with self.assertRaisesRegex(ValueError, "scorable"):
            choose({key: {**r, "parsed": 0} for key, r in rows.items()}, 9)
        rows["fast"]["n"] = 8
        with self.assertRaises(ValueError):
            choose(rows, 9)

    def test_finished_first_line_survives_cutoff_without_claiming_complete_proof(self):
        self.assertEqual(score_response("Answer: 4\nThe proof", False, "4"),
                         dict(parsed="4", answer_correct=True, conflicting=False, correct=False))
        self.assertIsNone(score_response("Answer: 4", False, "4")["parsed"])
        row = dict(key="radical-2", complete=False,
                   **score_response("Answer: 4\nThe proof", False, "3"))
        self.assertEqual(only_errors([make("radical", 2)], [row]), [make("radical", 2)])

    def test_contradictory_first_answer_and_boxed_result(self):
        response = "Answer: 3. Here is the justification. The number is " + r"\boxed{0}."
        scored = score_response(response, True, "0")
        self.assertTrue(scored["conflicting"])
        self.assertFalse(scored["correct"])
        self.assertIsNone(scored["parsed"])
        self.assertTrue(score_response("Answer: 3. Justification follows.", True, "3")["correct"])
        self.assertIsNone(score_response("Answer: 3.5", True, "3")["parsed"])

    def test_reuse_verifies_scores_against_frozen_questions(self):
        case = make("radical", 2)
        row = dict(key=case.key, domain=case.level, family=case.family, complete=True,
                   tokens=5, seconds=.1, response="Answer: 3",
                   **score_response("Answer: 3", True, case.answer))
        with TemporaryDirectory() as directory:
            root = Path(directory)
            write(root/"attempt.json", [row])
            self.assertEqual(verified_rows(root, "attempt", [case], [case.key]), [row])
            row["response"] = "Answer: 2"
            write(root/"attempt.json", [row])
            with self.assertRaisesRegex(ValueError, "archive score mismatch"):
                verified_rows(root, "attempt", [case], [case.key])

    def test_closed_forms_against_enumeration(self):
        for k in (2, 4, 5, 7, 9):
            self.assertEqual(int(make("divisibility", k).answer),
                             sum((i % 4 == 0) != (i % 6 == 0) for i in range(1, 12*k+6)))
            cutoff = 100
            p = sum(Fraction(1, (n+k)*(n+k+2)) for n in range(1, cutoff+1))
            tail = (Fraction(1, cutoff+k+1)+Fraction(1, cutoff+k+2))/2
            self.assertEqual(Fraction(make("series", k).answer), p+tail)
