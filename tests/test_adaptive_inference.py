import unittest
from rhmath_micro.adaptive_inference import retry_reason,run_policy,comparison
from rhmath_micro.reasoning_repair_data import make
from rhmath_micro.gguf_bench import evaluate_pair
from rhmath_micro.reasoning_repair import score_response

class AdaptiveInferenceTest(unittest.TestCase):
    def row(self,c,raw,complete,tokens=10,seconds=2):
        return dict(key=c.key,domain=c.level,complete=complete,response=raw,tokens=tokens,seconds=seconds,
            decode_seconds=seconds,ttft_seconds=.1,**score_response(raw,complete,c.answer))
    def test_no_oracle_retry(self):
        c=make("radical",3)
        wrong=self.row(c,"Answer: 99\nA wrong proof.",True)
        self.assertFalse(wrong["answer_correct"]);self.assertIsNone(retry_reason(wrong))
        self.assertEqual(retry_reason(self.row(c,"Answer: 4\nunfinished",False)),"unfinished")
    def test_cumulative_budget(self):
        c=make("radical",3);calls=[];now=[0.]
        def generate(case,**kw):
            calls.append(kw);now[0]+=2
            return self.row(case,"Answer: 4\nunfinished" if len(calls)==1 else "Answer: 4\nPositive root only.",len(calls)>1,80 if len(calls)==1 else 30)
        r=run_policy(c,generate,clock=lambda:now[0])
        self.assertEqual([x["max_new"] for x in calls],[96,304])
        self.assertEqual([x["max_seconds"] for x in calls],[15,58])
        self.assertEqual((r["tokens"],r["seconds"],r["attempt_count"]),(110,4,2))
        self.assertTrue(r["correct"])
    def test_incomplete_gate_does_not_crash(self):
        c=make("radical",3);d=make("radical",4)
        old=[self.row(c,"Answer: 4\n",True),self.row(d,"Answer: 5\n",True)]
        new=[self.row(c,"Answer: 99\n",True)]
        self.assertEqual(evaluate_pair(old,new,[c.key,d.key])["gate"]["decision"],"incomplete")
    def test_fast_wrong_is_reported(self):
        c=make("radical",3)
        fixed=self.row(c,"Answer: 4\n",True)
        wrong=self.row(c,"Answer: 99\n",True)
        wrong.update(attempt_count=1,fast_accepted=True)
        r=comparison([fixed],[wrong],[c.key])
        self.assertEqual(r["incorrect_fast_accepts"],1)
        self.assertEqual(r["gate"]["decision"],"reject_regression")
