import unittest
from rhmath_micro.openr1_long_curriculum import admit,bucket,trace_text,select,audit_report,choose_fit,stop_reason,paired_summary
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

    def test_bounded_selection_and_paired_evaluation(self):
        class PromptTok:
            def apply_chat_template(self,*args,**kwargs):return "prompt"
            def encode(self,*args,**kwargs):return [1]*32
        groups={}
        for part,count in (("train",12),("dev",4)):
            for b,n in (("256-1023",500),("1024-2047",1500)):
                groups[(part,b)]=[dict(key=f"{part}:{b}:{i}",question="fixture",target=[1]*n,bucket=b) for i in range(count)]
        train,dev,eligible=choose_fit(groups,PromptTok(),12,4)
        self.assertTrue(eligible);self.assertEqual(len(train),24);self.assertEqual(len(dev),8)
        self.assertEqual(len({r["key"] for r,_ in train}),24)
        groups[("train","256-1023")].pop()
        self.assertFalse(choose_fit(groups,PromptTok(),12,4)[2])
        with self.assertRaises(ValueError):choose_fit(groups,PromptTok(),17,4)
        self.assertEqual(stop_reason([1,0],[0],2),"eos")
        self.assertEqual(stop_reason([1,1],[0],2),"token_budget")
        self.assertEqual(stop_reason([1],[0],2),"early_stop_or_time_budget")
        def report(v):
            return {"rows":[dict(key=str(i),correct=x,seconds=1,tokens=2) for i,x in enumerate(v)]}
        pair=paired_summary(report([True,False]),report([False,True]))
        self.assertEqual((pair["gained"],pair["lost"],pair["total"]),(1,1,2))
        with self.assertRaises(ValueError):paired_summary(report([True]),report([True,False]))
