import unittest
import torch
from rhmath_micro.data import generate,batch,encode,BOS,EOS,split_of
from rhmath_micro.model import Config,Micro

class CoreTests(unittest.TestCase):
    def test_split(self):
        rows=[generate(s,100) for s in ("train","val","test")]
        keys=[{r[3] for r in rs} for rs in rows]
        self.assertEqual(len(set.union(*keys)),300)
        for s,rs in zip(("train","val","test"),rows):
            self.assertTrue(all(split_of(r[3])==s for r in rs))
            for p,a,op,_ in rs:
                if op=="linear":
                    lhs,rhs=p.split(";")[0].split("=")
                    self.assertEqual(eval(lhs.replace("x",f"({int(a)})"),{"__builtins__":{}}),int(rhs))
                else:
                    self.assertEqual(eval(p.split("=")[0],{"__builtins__":{}}),int(a))

    def test_mask(self):
        x,y=batch([("1+2=?A","3","+","k")],16)
        n=len(encode("1+2=?A"))
        self.assertTrue(torch.all(y[0,:n]==-100))
        self.assertEqual(y[0,n].item(),encode("3")[0])
        self.assertEqual(y[0,n+1].item(),EOS)

    def test_causal(self):
        torch.manual_seed(1)
        m=Micro(Config(width=32,heads=4,layers=1)).eval()
        a=torch.tensor([[BOS,3,4,5]])
        b=torch.tensor([[BOS,3,6,7]])
        torch.testing.assert_close(m(a)[:,:2],m(b)[:,:2])

    def test_gradient(self):
        m=Micro(Config(width=32,heads=4,layers=1))
        x,y=batch(generate("train",4),32)
        before=m.token.weight.detach().clone()
        opt=torch.optim.AdamW(m.parameters())
        loss=torch.nn.functional.cross_entropy(m(x).flatten(0,1),y.flatten())
        loss.backward()
        opt.step()
        self.assertTrue(torch.isfinite(loss))
        self.assertFalse(torch.equal(before,m.token.weight))

if __name__=="__main__":
    unittest.main()
