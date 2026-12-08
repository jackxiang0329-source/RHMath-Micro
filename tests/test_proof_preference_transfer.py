import unittest
from rhmath_micro.proof_preference_transfer import select
class PreferenceTransferTest(unittest.TestCase):
    def test_protected(self):
        def r(i,g,s,p="dev"):return dict(id=i,module_group=g,statement_sha256=s,partition=p,topic="analysis")
        old=[r(1,"a","a")]
        rows=[r(1,"b","b"),r(2,"a","b"),r(3,"b","a"),r(4,"c","c","train"),r(5,"d","d"),r(6,"d","e"),r(7,"f","f")]
        out=select(rows,old)
        self.assertEqual(len(out),2);self.assertIn(7,{x["id"] for x in out})
        self.assertTrue({x["id"] for x in out}<={5,6,7})
        self.assertEqual(len({x["module_group"] for x in out}),2)
        self.assertEqual(select(rows,old),select(rows[::-1],old))
