import itertools
import json
import unittest
from rhmath_micro.graph_certificates import balanced,verify
from rhmath_micro.reward_data import pairs,reward
from rhmath_micro.certificates import balanced as algebra_data

class GraphRewardTests(unittest.TestCase):
    def test_graph_optimality(self):
        a,b=balanced("train",30,42),balanced("dev",30,43)
        self.assertFalse({r["group"] for r in a}&{r["group"] for r in b})
        for r in a+b:
            p=r["problem"]; c=r["certificate"]; n=p["n"]
            self.assertTrue(verify(r["topic"],p,c))
            if r["topic"]=="max_flow":
                # 独立穷举所有 s-t 割（小图）。
                cuts=[]
                for bits in itertools.product((0,1),repeat=n-2):
                    S={0}|{i+1 for i,b in enumerate(bits) if b}
                    cuts.append(sum(w for u,v,w in p["edges"] if u in S and v not in S))
                value=sum(x for (u,v,w),x in zip(p["edges"],c["flow"]) if u==0)-sum(x for (u,v,w),x in zip(p["edges"],c["flow"]) if v==0)
                self.assertEqual(value,min(cuts))
            else:
                # Bellman-Ford 独立对照 Dijkstra 生成。
                d=[10**9]*n;d[0]=0
                for _ in range(n-1):
                    for u,v,w in p["edges"]: d[v]=min(d[v],d[u]+w)
                self.assertEqual(c["potential"][-1],d[-1])
    def test_preferences(self):
        rows=balanced("train",12,42)+algebra_data("train",12,42)
        by_key={r["key"]:r for r in rows}
        for x in pairs(rows):
            r=by_key[x["key"]]
            self.assertEqual(reward(r,json.loads(x["chosen"].split("：",1)[1])),1)
            self.assertEqual(reward(r,json.loads(x["rejected"].split("：",1)[1])),0)
    def test_invalid(self):
        p={"n":2,"edges":[[0,1,5]]}
        self.assertFalse(verify("shortest_path",p,{"path":[0,1],"potential":[0,6]}))
        self.assertFalse(verify("max_flow",p,{"flow":[4],"cut":[0]}))
        self.assertFalse(verify("max_flow",p,{"flow":[5],"cut":[0,1]}))
        self.assertTrue(verify("max_flow",p,{"flow":[5],"cut":[0]}))
