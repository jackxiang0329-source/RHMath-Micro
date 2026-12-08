import json,tempfile,unittest
from pathlib import Path
from rhmath_micro.teacher_intake import training_registry
from rhmath_micro.distill_student import prepare
class StudentGateTest(unittest.TestCase):
    def test_gate(self):
        registry=training_registry(1,42)
        # 测试夹具而非实际教师数据。
        raw=[dict(key=r["key"],teacher="fixture",revision="a"*40,license="MIT",truncated=False,output="证书："+json.dumps(r["certificate"])) for r in registry.values()]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"raw.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in raw[:1]))
            self.assertFalse(prepare(path,1)[1]["eligible"])
            path.write_text("\n".join(json.dumps(r) for r in raw))
            a,report=prepare(path,1)
            self.assertTrue(report["eligible"]);self.assertEqual(len(a),6)
            raw[-1]["truncated"]=True
            path.write_text("\n".join(json.dumps(r) for r in raw))
            self.assertFalse(prepare(path,1)[1]["eligible"])
