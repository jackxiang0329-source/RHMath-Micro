import json,unittest
from rhmath_micro.teacher_intake import admit,training_registry
from rhmath_micro.certificates import balanced
class TeacherIntakeTests(unittest.TestCase):
    def test_admit_and_reject(self):
        registry=training_registry(2,42)
        row=next(r for r in registry.values() if r["topic"]=="bezout")
        good=dict(key=row["key"],teacher="fixture-not-real-teacher",revision="a"*40,license="Apache-2.0",truncated=False,output="错误自由文本不应保留。\n证书："+json.dumps(row["certificate"]))
        dev=balanced("dev",1,43)[0]
        records=[good,good,dict(good,key=dev["key"]),dict(good,license="unknown"),dict(good,revision="main"),dict(good,truncated=True),dict(good,output="证书：[1,0,0]")]
        rows,report=admit(records,registry)
        self.assertEqual(report["accepted"],1)
        self.assertEqual(report["rejected"],6)
        self.assertNotIn("错误自由文本",rows[0]["completion"])
        self.assertEqual(rows[0]["partition"],"train")
    def test_empty_input(self):
        rows,report=admit([],training_registry(1,42))
        self.assertEqual(rows,[])
        self.assertEqual(report["accepted"],0)
