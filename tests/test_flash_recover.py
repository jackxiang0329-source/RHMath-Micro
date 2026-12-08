import tempfile,json,hashlib,unittest
from pathlib import Path
from rhmath_micro.flash_recover import checked_archive,summarize
from rhmath_micro.flash_distill import DATASET,DATASET_REVISION,DATASET_SHA256,STUDENT,STUDENT_REVISION,heldout

class FlashRecoveryTest(unittest.TestCase):
    def test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);ad=root/"adapter";ad.mkdir()
            w=ad/"adapter_model.safetensors";w.write_bytes(b"synthetic")
            def put(p,x):p.write_text(json.dumps(x),encoding="utf-8")
            m=dict(dataset=DATASET,dataset_revision=DATASET_REVISION,dataset_sha256=DATASET_SHA256,student=STUDENT,student_revision=STUDENT_REVISION,
                status="trained_not_evaluated",promotion="not_approved",steps=1,target_tokens=4,weight_sha256=hashlib.sha256(w.read_bytes()).hexdigest())
            put(root/"metrics.json",m)
            put(root/"manifest.json",dict(heldout=heldout(),seed=42,context=768,eval_tokens=384,steps=1,train=[dict(key="fixture",target_tokens=4)]))
            put(root/"steps.json",[dict(key="fixture",target_tokens=4,loss=1.)])
            put(ad/"adapter_config.json",dict(base_model_name_or_path=STUDENT,peft_type="LORA",r=8,target_modules=["q_proj","v_proj"]))
            self.assertEqual(checked_archive(root)[0]["steps"],1)
            w.write_bytes(b"tampered")
            with self.assertRaises(ValueError):checked_archive(root)
    def test_summary(self):
        rows=[dict(answer_correct=True,correct=False,complete=False,conflicting=False,tokens=20,seconds=1)]
        self.assertEqual(summarize(rows)["exact"],1)
        self.assertEqual(summarize(rows)["complete_exact"],0)
        self.assertIsNone(summarize([])["median_seconds"])
