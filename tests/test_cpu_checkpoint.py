import tempfile,unittest,random,json
from pathlib import Path
from rhmath_micro.cpu_checkpoint import save,inspect,restore,digest

class CPUCheckpointTest(unittest.TestCase):
    def test_continuation(self):
        import importlib.util
        if importlib.util.find_spec('safetensors') is None:self.skipTest('requires safetensors; covered in cpu-resume workflow')
        import torch
        from safetensors.torch import save_file,load_file
        torch.set_num_threads(2);torch.manual_seed(42);random.seed(42)
        model=torch.nn.Linear(3,2);opt=torch.optim.AdamW(model.parameters(),lr=1e-3)
        def update(m,o):
            o.zero_grad(set_to_none=True)
            x=torch.rand(1,3)*random.random()
            loss=m(x).square().sum();loss.backward();o.step()
            return float(loss.detach())
        losses=[update(model,opt) for _ in range(3)]
        with tempfile.TemporaryDirectory() as d:
            stage=Path(d)/"stage-0003";ad=stage/"adapter";ad.mkdir(parents=True)
            save_file(model.state_dict(),str(ad/"adapter_model.safetensors"))
            (ad/"adapter_config.json").write_text("{}")
            save(stage,model,opt,"fixture",losses,9,[{"key":"dev"}])
            _,m=inspect(stage,"fixture",6,["dev"])
            expected=[update(model,opt) for _ in range(3)]
            new=torch.nn.Linear(3,2);new.load_state_dict(load_file(str(ad/"adapter_model.safetensors")))
            other=torch.optim.AdamW(new.parameters(),lr=1e-3)
            restore(stage,m,new,other)
            actual=[update(new,other) for _ in range(3)]
            self.assertEqual(expected,actual)
            for p,q in zip(model.parameters(),new.parameters()):self.assertTrue(torch.equal(p,q))
            with self.assertRaises(ValueError):inspect(stage,"wrong",6,["dev"])
            (ad/"adapter_config.json").write_text('{"changed":true}')
            with self.assertRaises(ValueError):inspect(stage,"fixture",6,["dev"])
