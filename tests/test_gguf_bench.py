import unittest
from rhmath_micro.gguf_bench import parse_result,evaluate_pair,summary,prompt
from rhmath_micro.reasoning_repair_data import make

class GGUFBenchTest(unittest.TestCase):
    def test_complete_and_cut(self):
        c=make("radical",3)
        raw=dict(content=" 4\nOnly the nonnegative root is valid.",stop_type="eos",timings=dict(predicted_n=12,predicted_ms=1000))
        a=parse_result(raw,c,2,.2)
        self.assertTrue(a["correct"]);self.assertEqual(a["tokens_per_second"],12)
        b=parse_result(dict(raw,stop_type="limit"),c,1,.1)
        self.assertTrue(b["answer_correct"]);self.assertFalse(b["correct"])
        self.assertEqual(evaluate_pair([a],[b],[c.key])["gate"]["decision"],"reject_regression")
        self.assertTrue(prompt(c.question).endswith("Answer:"))
        self.assertEqual(summary([a])["correct_per_minute"],30)
    def test_bad_timing(self):
        c=make("radical",3)
        with self.assertRaises(ValueError):parse_result(dict(content="",stop_type="eos",timings=dict(predicted_n=-1,predicted_ms=1)),c,1,None)
