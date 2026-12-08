import unittest,json,tempfile,hashlib
from pathlib import Path
from types import SimpleNamespace
from rhmath_micro.long_reasoning import budget,score_budgets,sample_rows,make_prompt,adapter_info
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
    def test_proof_prompt(self):
        class Tok:
            def apply_chat_template(self,msg,**kw):return msg[0]["content"]
        p=make_prompt(Tok(),"证明命题","minicpm","native","proof")
        self.assertIn("反例",p);self.assertNotIn("精确整数或分数",p)
        self.assertIn("精确整数或分数",make_prompt(Tok(),"计算","qwen","off"))
    def test_adapter_manifest(self):
        from rhmath_micro.long_reasoning import MODELS
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);w=p/"adapter_model.safetensors";w.write_bytes(b"fixture")
            name,rev,_=MODELS["qwen"]
            (p/"adapter_config.json").write_text(json.dumps(dict(base_model_name_or_path=name,peft_type="LORA",task_type="CAUSAL_LM")))
            m=p/"manifest.json"
            data=dict(base=name,base_revision=rev,weight_sha256=hashlib.sha256(b"fixture").hexdigest());m.write_text(json.dumps(data))
            self.assertEqual(adapter_info(p,m,"qwen")[1]["weight_sha256"],data["weight_sha256"])
            with self.assertRaises(ValueError):adapter_info(p,m,"minicpm")
            w.write_bytes(b"changed")
            with self.assertRaises(ValueError):adapter_info(p,m,"qwen")
