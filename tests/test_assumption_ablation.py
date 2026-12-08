import copy
import unittest

from rhmath_micro.assumption_adapt import compare_orders, training_batches


class AssumptionAblationTests(unittest.TestCase):
    def test_paired_updates_preserve_all_supervision(self):
        fit = [
            (dict(key=f"{i}-{holds}", pair_id=str(i), reference={"holds": holds}), [i], [int(holds)])
            for i in range(8) for holds in (True, False)
        ]
        expected = sorted(r["key"] for r, _, _ in fit)
        for order in ("shuffled", "paired"):
            batches = training_batches(fit, order, 42)
            self.assertEqual(batches, training_batches(fit, order, 42))
            self.assertEqual(len(batches), 8)
            self.assertEqual(sorted(r["key"] for batch in batches for r, _, _ in batch), expected)
            self.assertTrue(all(len(batch) == 2 for batch in batches))
        for batch in training_batches(fit, "paired", 42):
            self.assertEqual(len({r["pair_id"] for r, _, _ in batch}), 1)
            self.assertEqual({r["reference"]["holds"] for r, _, _ in batch}, {True, False})
        with self.assertRaises(ValueError):
            training_batches(fit[:-1], "paired", 42)

    def test_comparison_detects_pair_gain_and_mismatched_budgets(self):
        rows = [
            dict(key=str(holds), topic="measure", pair_id="measure-1", reference_holds=holds,
                 truncated=False, response=str(holds), tokens=4, seconds=.1,
                 format_ok=True, condition_correct=holds, evidence_correct=True, all_correct=holds)
            for holds in (True, False)
        ]
        control = dict(base="qwen", base_revision="fixed", dtype="bfloat16", train_count=96,
                       steps=48, target_tokens=6297, data_sha256={}, max_new=1024, learning_rate=5e-5,
                       train_seed=42, batch_size=2, batch_order="shuffled",
                       before={split: {"rows": copy.deepcopy(rows)} for split in ("dev", "transfer")},
                       after={split: {"rows": copy.deepcopy(rows)} for split in ("dev", "transfer")})
        paired = copy.deepcopy(control)
        paired["batch_order"] = "paired"
        paired["after"]["transfer"]["rows"][1].update(condition_correct=True, all_correct=True)
        transfer = compare_orders(control, paired)["transfer"]
        self.assertEqual(transfer["shuffled"]["both_correct"], 0)
        self.assertEqual(transfer["paired"]["both_correct"], 1)
        self.assertEqual(transfer["gained"], ["False"])
        paired["before"]["dev"]["rows"][0]["response"] = "不同基线"
        with self.assertRaisesRegex(ValueError, "baseline"):
            compare_orders(control, paired)
        paired["max_new"] = 512
        with self.assertRaisesRegex(ValueError, "configuration"):
            compare_orders(control, paired)
