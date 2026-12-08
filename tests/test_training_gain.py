import hashlib,json,tempfile,unittest
from pathlib import Path
from rhmath_micro.training_gain import assess_gain,checked_stage

def row(k,correct,domain="academic",complete=True,seconds=1):
    return dict(key=k,correct=correct,domain=domain,complete=complete,seconds=seconds)

class TrainingGainTest(unittest.TestCase):
    def test_reject_even_if_net_positive(self):
        before=[row("a",True),row("b",False),row("c",False)]
        after=[row("a",False),row("b",True),row("c",True)]
        self.assertEqual(assess_gain(before,after,["a","b","c"])["decision"],"reject_regression")
    def test_candidates_not_promoted(self):
        a=[row("a",True),row("b",False)]
        b=[row("a",True),row("b",True)]
        self.assertEqual(assess_gain(a,b,["a","b"])["decision"],"development_candidate")
        self.assertEqual(assess_gain(a,b,["a","b"])["promotion"],"not_approved")
        self.assertEqual(assess_gain(a,a,["a","b"])["decision"],"no_demonstrated_gain")
        self.assertEqual(assess_gain(a,b[:1],["a","b"])["decision"],"incomplete")
        self.assertEqual(assess_gain(a,[row("a",True,seconds=.5),row("b",False,seconds=.5)],["a","b"])["decision"],"speed_candidate")
        self.assertEqual(assess_gain([row("a",False)],[row("a",False,seconds=.1)],["a"])["decision"],"no_demonstrated_gain")
    def test_incomplete_or_duplicate(self):
        a=[row("a",False)]
        self.assertEqual(assess_gain(a,[row("a",False,complete=False)],["a"])["decision"],"reject_regression")
        with self.assertRaises(ValueError):assess_gain(a,a+a,["a"])
        with self.assertRaises(ValueError):assess_gain(a,[row("a",True,complete=False)],["a"])
    def test_incomplete_swap_is_regression(self):
        before=[row("a",False),row("b",False,complete=False)]
        after=[row("a",False,complete=False),row("b",True)]
        gate=assess_gain(before,after,["a","b"])
        self.assertEqual(gate["decision"],"reject_regression")
        self.assertIn("academic:newly_incomplete",gate["reasons"])

    def test_stage_digest_and_final(self):
        with tempfile.TemporaryDirectory() as d:
            run=Path(d);stage=run/"stage-0008";adapter=stage/"adapter";adapter.mkdir(parents=True)
            w=adapter/"adapter_model.safetensors";w.write_bytes(b"synthetic fixture")
            h=hashlib.sha256(w.read_bytes()).hexdigest()
            def put(p,x):p.write_text(json.dumps(x),encoding="utf-8")
            m=stage/"metrics.json";put(m,dict(base="b",base_revision="r",weight_sha256=h,steps=8,target_tokens=100))
            put(run/"manifest.json",dict(base="b",base_revision="r",dev_keys=["a"],settings={"steps":8}))
            put(run/"metrics.json",dict(status="completed_development",latest_stage=stage.name,weight_sha256=h,steps=8,target_tokens=100,before=[row("a",False)],after=[row("a",True)]))
            self.assertEqual(checked_stage(m)["decision"],"development_candidate")
            self.assertEqual(checked_stage(m,adapter)["decision"],"development_candidate")
            with self.assertRaises(ValueError):checked_stage(m,run/"other-adapter")
            rp=run/"metrics.json";original=json.loads(rp.read_text(encoding="utf-8"))
            for change in ({"steps":7},{"target_tokens":99},{"stop_reason":"user_stop"}):
                put(rp,{**original,**change})
                with self.assertRaises(ValueError):checked_stage(m)
            put(rp,original)
            w.write_bytes(b"changed")
            with self.assertRaises(ValueError):checked_stage(m)
