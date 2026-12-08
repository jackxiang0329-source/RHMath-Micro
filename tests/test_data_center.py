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

    def test_freeze_verified_window(self):
        from rhmath_micro.data_center import freeze
        from rhmath_micro.public_corpus import verified_window,SOURCES
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/"tmp").mkdir()
            db=connect(root)
            name,rev,license=SOURCES["openmath"]
            with db:
                db.execute("INSERT INTO sources VALUES(?,?)",("openmath",json.dumps(dict(dataset=name,revision=rev,license=license))))
                db.execute("INSERT INTO settings VALUES('excluded','fixture')")
                for i in range(800):
                    q="Compute an exact mathematical quantity for synthetic fixture "+str(i)
                    if int(qkey(q)[:8],16)%5==0:continue
                    s="This is a synthetic unit-test record, not mathematical training data.\nAnswer: 2"
                    import hashlib
                    item=dict(key=qkey(q),question=q,solution=s,answer="2",origin="openmath",problem_source="math",solution_sha256=hashlib.sha256(s.encode()).hexdigest(),tier="reference_agreement")
                    db.execute("INSERT INTO records(key,origin,tier,payload) VALUES(?,?,?,?)",(item["key"],"openmath",item["tier"],json.dumps(item)))
            db.close();freeze(root)
            corpus=root/"public-corpus";m=json.loads((corpus/"manifest.json").read_text(encoding="utf-8"))
            rows,_=verified_window(corpus,m["sha256"],0)
            self.assertEqual(len(list(rows)),m["records"])
            self.assertEqual(m["plan_steps"],256)
            with self.assertRaises(ValueError):freeze(root)
