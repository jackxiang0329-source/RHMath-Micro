import unittest
from rhmath_micro.openr1_long_curriculum import admit,bucket,trace_text,select,audit_report
from rhmath_micro.openmath_distill import qkey
class Tok:
    eos_token_id=0
    all_special_tokens=["<eos>"]
    def encode(self,text,add_special_tokens=False):return list(range(1100))
class LongTeacherTest(unittest.TestCase):
    def fixture(self):
        return dict(problem="Find the exact value of this synthetic fixture.",answer="1/2",source="synthetic_fixture",generations=["<think>"+("Mathematical fixture. "*10)+"</think>\nAnswer: 2/4"],is_reasoning_complete=[True],correctness_math_verify=[True],finish_reasons=["stop"])
    def test_admission(self):
        r,why=admit(self.fixture(),Tok(),set());self.assertIsNone(why);self.assertEqual(r["bucket"],"1024-2047")
        self.assertEqual(admit(dict(self.fixture(),correctness_math_verify=[False]),Tok(),set())[1],"no_complete_verified_rational_trace")
        self.assertEqual(admit(dict(self.fixture(),finish_reasons=["length"]),Tok(),set())[1],"no_complete_verified_rational_trace")
        self.assertEqual(admit(dict(self.fixture(),source="aime"),Tok(),set())[1],"excluded_source")
        self.assertEqual(admit(self.fixture(),Tok(),{qkey(self.fixture()["problem"])})[1],"blocked_or_duplicate")
        self.assertIsNone(trace_text("<think>"+("abc "*40)))
    def test_bucket_and_dedup(self):
        self.assertIsNone(bucket(255));self.assertEqual(bucket(2048),"2048-4095")
        _,r=select([self.fixture(),self.fixture()],Tok(),set())
        self.assertEqual(r["eligible"],1);self.assertEqual(r["rejected"]["blocked_or_duplicate"],1)
    def test_audit_report(self):
        r,_=admit(self.fixture(),Tok(),set())
        a=audit_report({"eligible":1,"examined":1},[(r,[1])],[],False,source="fixture")
        self.assertEqual(a["eligible"],1)
        self.assertIs(a["training_eligible"],False)
        self.assertNotIn("target",a["selected_train"][0])
        self.assertNotIn("question",a["selected_train"][0])
        self.assertEqual(a["selected_train"][0]["target_tokens"],1101)
