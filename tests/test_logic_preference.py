import unittest
from fractions import Fraction
from rhmath_micro.logic_preference_data import dataset,pair
from rhmath_micro.logic_preference import stats
class LogicPreferenceTest(unittest.TestCase):
    def test_data(self):
        train,dev,held=dataset()
        self.assertEqual((len(train),len(dev),len(held)),(24,12,12))
        self.assertEqual(len({r["case"]["question"] for r in train+dev}|{c.question for c in held}),48)
        for r in train+dev:
            self.assertNotEqual(r["chosen"],r["rejected"])
            self.assertEqual(Fraction(r["rejected_answer"])==Fraction(r["case"]["answer"]),r["kind"]=="wrong_logic")
        self.assertEqual(sum(r["kind"]=="wrong_logic" for r in train),12)
        self.assertEqual(sum(c.level=="graduate" for c in held),4)
        with self.assertRaises(ValueError):pair("variance",3,"wrong_logic")
    def test_preference_is_not_generation(self):
        rows=[pair("variance",37,"wrong_logic")]
        result=stats(rows,[(-3.,-2.)],[(-2.,-4.)])
        self.assertEqual(result["preferred"],1)
        self.assertEqual(result["mean_relative"],3.)
        self.assertEqual(result["mean_chosen_delta"],1.)

    def test_training_archive(self):
        import tempfile,json,hashlib,random
        from pathlib import Path
        from rhmath_micro.logic_preference import checked_training
        train,_,_=dataset()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);stage=root/"stage-0001";ad=stage/"adapter";ad.mkdir(parents=True)
            def put(p,x):p.write_text(json.dumps(x),encoding="utf-8")
            put(root/"train.json",train)
            config=dict(base=["fixture"],data_sha256={"train":hashlib.sha256((root/"train.json").read_bytes()).hexdigest()})
            put(root/"manifest.json",config)
            w=ad/"adapter_model.safetensors";w.write_bytes(b"synthetic")
            put(ad/"adapter_config.json",dict(base_model_name_or_path="fixture",peft_type="LORA",r=8,target_modules=["q_proj","v_proj"]))
            order=list(range(len(train)));random.Random(42).shuffle(order)
            put(stage/"steps.json",[dict(key=train[order[0]]["key"],chosen_tokens=3,rejected_tokens=4,loss=.5)])
            record=dict(status="trained_not_evaluated",promotion="not_approved",steps=1,latest_stage=stage.name,
                chosen_tokens=3,rejected_tokens=4,weight_sha256=hashlib.sha256(w.read_bytes()).hexdigest())
            put(stage/"metrics.json",record);put(root/"metrics.json",record)
            self.assertEqual(checked_training(root,config,train)[1]["steps"],1)
            w.write_bytes(b"tampered")
            with self.assertRaises(ValueError):checked_training(root,config,train)
