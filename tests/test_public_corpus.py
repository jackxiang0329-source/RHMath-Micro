import hashlib,json,tempfile,unittest
from pathlib import Path
from rhmath_micro.public_corpus import admit,write_corpus,verified_window
from rhmath_micro.openmath_distill import qkey

class PublicCorpusTest(unittest.TestCase):
    def row(self):
        q="Compute an exact rational answer for this exercise. "
        for i in range(100):
            problem=q+str(i)
            if int(qkey(problem)[:8],16)%5:break
        return dict(problem=problem,expected_answer="2",generated_solution="A direct calculation from the stated assumptions gives the exact integer result. We verify by substitution into the expression.\nAnswer: 2",problem_source="augmented_math")
    def test_corpus(self):
        row=self.row()
        self.assertIsNotNone(admit(row,"openmath")[0])
        self.assertIsNone(admit(dict(row,expected_answer="3"),"openmath")[0])
        self.assertIsNone(admit(dict(row,problem_source="test"),"openmath")[0])
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"corpus"
            m=write_corpus([("openmath",iter([row,row]),2)],set(),out,2)
            self.assertEqual(m["records"],1)
            (out/"manifest.json").write_text(json.dumps(m))
            rows,_=verified_window(out,m["sha256"],0)
            self.assertEqual(list(rows)[0]["position"],0)
            with (out/"train.jsonl").open("a") as f:f.write(" ")
            with self.assertRaises(ValueError):verified_window(out,m["sha256"],0)
    def test_exclusion(self):
        row=self.row()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                write_corpus([("openmath",iter([row]),1)],{qkey(row["problem"])},Path(tmp)/"out",1)
    def test_r1(self):
        row=self.row()
        r=dict(problem=row["problem"],answer="2",source="math",generations=[row["generated_solution"]],is_reasoning_complete=[True],correctness_math_verify=[True],finish_reasons=["stop"])
        self.assertIsNotNone(admit(r,"openr1")[0])
        self.assertIsNone(admit(dict(r,correctness_math_verify=[False]),"openr1")[0])

    def test_close_when_cap_reached(self):
        closed=[]
        def rows():
            try:
                yield self.row()
                raise AssertionError("unexpected scan after cap")
            finally:
                closed.append(True)
        with tempfile.TemporaryDirectory() as tmp:
            stream=rows()
            m=write_corpus([("openmath",stream,1)],set(),Path(tmp)/"corpus",1)
            self.assertEqual(m["records"],1)
            self.assertEqual(closed,[True])

    def test_local_parquet_scan(self):
        import importlib.util
        if importlib.util.find_spec("pyarrow") is None:self.skipTest("pyarrow in public corpus workflow")
        import pyarrow as pa
        import pyarrow.parquet as pq
        from rhmath_micro.public_corpus import parquet_rows
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.parquet"
            row=self.row();pq.write_table(pa.Table.from_pylist([row]*200),p,row_group_size=50)
            self.assertEqual(list(parquet_rows(p,129)),[row]*129)
            self.assertEqual(list(parquet_rows(p,0)),[])
