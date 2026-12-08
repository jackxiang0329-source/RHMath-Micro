import unittest
from types import SimpleNamespace
from rhmath_micro.long_reasoning import budget,score_budgets,sample_rows
class LongBudgetTest(unittest.TestCase):
    def config(self):
        return SimpleNamespace(max_position_embeddings=131072,num_hidden_layers=24,num_key_value_heads=2,head_dim=128,hidden_size=1536,num_attention_heads=16)
    def test_limits(self):
        c=self.config();r=budget("minicpm",c,1024,65536)
        self.assertEqual(r["total_budget"],66560)
        self.assertEqual(r["kv_bytes_per_token"],24576)
        with self.assertRaises(ValueError):budget("qwen",c,1024,65536)
        with self.assertRaises(ValueError):budget("math",c,1,4096)
        with self.assertRaises(ValueError):budget("minicpm",c,1024,65536,1)
        c.max_position_embeddings=4096
        with self.assertRaises(ValueError):budget("minicpm",c,1024,65536)
    def test_prefix(self):
        class Tok:
            def decode(self,ids,skip_special_tokens=True):
                return "答案：1/2" if 9 in ids else "推导"
        r=score_budgets([1,2,9],Tok(),{9},"1/2",[2,3,4])
        self.assertFalse(r["2"]["relaxed"])
        self.assertTrue(r["3"]["relaxed"])
        self.assertTrue(r["4"]["completed"])
        r=score_budgets([1,2],Tok(),{9},"1/2",[2,3])
        self.assertFalse(r["3"]["completed"])
    def test_fixed_sample(self):
        self.assertEqual([r["topic"] for r in sample_rows()],["calculus","markov"])
