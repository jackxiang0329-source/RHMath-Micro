import json,tempfile,unittest
from pathlib import Path
from rhmath_micro.lean_export import export,proposition,integer
from rhmath_micro.certificates import balanced
from rhmath_micro.graph_certificates import balanced as graphs
class LeanExportTest(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            export(balanced("dev",2,42)+graphs("dev",2,42),d)
            code=(Path(d)/"Generated.lean").read_text()
            self.assertEqual(code.count("theorem certificate_"),12)
            self.assertEqual(code.count("  decide"),12)
            self.assertNotIn("sorry",code)
            self.assertEqual(json.loads((Path(d)/"manifest.json").read_text())["count"],12)
    def test_invalid(self):
        with self.assertRaises(ValueError): proposition("bezout",[30,18],[1,0,0])
        with self.assertRaises(ValueError): integer("1); sorry")
        with self.assertRaises(ValueError): integer(True)
