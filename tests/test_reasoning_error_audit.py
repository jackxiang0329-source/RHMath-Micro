import unittest
from rhmath_micro.reasoning_error_audit import category
class AuditTest(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(category("答案：2/4","1/2",False),"strict_correct")
        self.assertEqual(category(r"\boxed{\frac{1}{2}}","1/2",False),"alternate_format_correct")
        self.assertEqual(category("答案：3","1/2",False),"parsed_incorrect")
        self.assertEqual(category("继续推导","1/2",False),"no_recognized_terminal")
        self.assertEqual(category("答案：1/2","1/2",True),"truncated_with_matching_terminal")
        self.assertEqual(category("继续推导","1/2",True),"truncated_no_matching_terminal")
