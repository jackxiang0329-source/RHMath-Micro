import json,unittest
from rhmath_micro.academic_planner import candidate,CASES
from rhmath_micro.solve import solve_request
class PlannerTest(unittest.TestCase):
    def test_reference(self):
        for i,q,op,p,expected in CASES:
            r=solve_request(dict(operation=op,parameters=p))
            self.assertEqual(r.get("answer"),expected,(i,r))
    def test_candidate_scope(self):
        r=candidate('{"operation":"linear_system","parameters":{"matrix":[[1]],"rhs":[2]}}')
        self.assertEqual(r["status"],"candidate_only")
        self.assertFalse(r["semantic_verified"])
        self.assertEqual(r["tool_result"]["answer"],"Matrix([[2]])")
    def test_refusal(self):
        for t in ('{"operation":"exec","parameters":{}}','{"operation":"abstain","parameters":{}}','{"operation":"linear_system","operation":"linear_system","parameters":{}}','text {}','{"operation":"linear_system","parameters":{"matrix":[[0]],"rhs":[2]}}'):
            self.assertEqual(candidate(t)["status"],"unverified")
        self.assertEqual(candidate('{"operation":"linear_system","parameters":{"matrix":[[1]],"rhs":[2]}}',True)["status"],"unverified")
