import unittest
from rhmath_micro.herald_expand import partition_rows
class ExpandTest(unittest.TestCase):
    def test_protection(self):
        def r(i,g,p):return dict(id=i,module_group=g,statement_sha256=str(i),partition=p,topic="analysis")
        old=[r(1,"a","train"),r(2,"b","dev")]
        rows=old+[r(3,"c","dev"),r(4,"a","train"),r(5,"c","dev"),r(6,"d","train"),r(7,"e","dev")]
        new,transfer=partition_rows(rows,old,{3})
        self.assertEqual({x["id"] for x in new},{6,7})
        self.assertEqual([x["id"] for x in transfer],[3])
