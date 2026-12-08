import unittest
from rhmath_micro.planner_curriculum import generate,key
from rhmath_micro.academic_planner import CASES,NEGATIVE,SCHEMAS,candidate
import json
class CurriculumTest(unittest.TestCase):
    def test_generated(self):
        rows=generate()
        self.assertEqual(len(rows),96)
        self.assertEqual(rows,generate())
        self.assertEqual(len({r["question_sha256"] for r in rows}),96)
        pos=[r for r in rows if r["plan"]["operation"]!="abstain"]
        self.assertEqual(len(pos),72)
        self.assertEqual(len({r["plan_sha256"] for r in pos}),72)
        self.assertFalse({r["plan_sha256"] for r in pos}&{key(dict(operation=o,parameters=p)) for _,_,o,p,_ in CASES})
        self.assertFalse({r["question"] for r in rows}&({q for _,q,*_ in CASES}|{q for _,q in NEGATIVE}))
        for op in SCHEMAS:self.assertEqual(sum(r["plan"]["operation"]==op for r in rows),12)
        for r in rows:
            c=candidate(json.dumps(r["plan"]))
            self.assertEqual(c["status"],"unverified" if r["plan"]["operation"]=="abstain" else "candidate_only")
