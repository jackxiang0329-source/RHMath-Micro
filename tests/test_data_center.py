import json,tempfile,unittest
from pathlib import Path
from rhmath_micro.data_center import connect,normalize,store_batch,stats
from rhmath_micro.openmath_distill import qkey
class DataCenterTest(unittest.TestCase):
    def row(self):
        for i in range(100):
            q="Compute the exact value of this mathematical expression "+str(i)
            if int(qkey(q)[:8],16)%5:break
        return dict(problem=q,solution="A direct mathematical derivation evaluates the expression exactly, and the final value is verified by substitution.\nAnswer: 2",source="synthetic_math")
    def test_transaction_resume_and_dedup(self):
        with tempfile.TemporaryDirectory() as d:
            db=connect(d)
            with db:db.execute("INSERT INTO shards(kind,path,size) VALUES('numina','fixture',1)")
            row=self.row()
            self.assertEqual(store_batch(db,"numina","fixture",0,[row,row],set()),2)
            db.close();db=connect(d)
            self.assertEqual(store_batch(db,"numina","fixture",2,[row],set()),3)
            self.assertEqual(stats(d)["accepted"]["numina"],1)
            self.assertEqual(stats(d)["rejected"]["numina:duplicate"],2)
            with self.assertRaises(ValueError):store_batch(db,"numina","fixture",0,[row],set())
            self.assertEqual(stats(d)["shards"]["numina"]["scanned"],3)
            db.close()
    def test_quality_and_rights(self):
        r=self.row();item,why=normalize(r,"numina",set())
        self.assertIsNone(why);self.assertEqual(item["tier"],"teacher_terminal_only")
        self.assertEqual(normalize(r,"numina",{qkey(r["problem"])})[1],"heldout")
        self.assertEqual(normalize(dict(instruction=r["problem"],output=r["solution"],source="data/CoT/camel_math.json"),"mathinstruct",set())[1],"subset_rights_or_format")
        self.assertEqual(normalize(dict(r,solution=r["solution"]+"\nmore text"),"numina",set())[1],"no_exact_terminal")
