import json,unittest
from rhmath_micro.external_proof_audit import inspect,git_blob
class ExternalAuditTest(unittest.TestCase):
    def row(self):
        return dict(id=1,split="level1",informal_statement="fixture",formal_statement="fixture theorem",header="fixture header",topic="analysis",tag="fixture",version="v")
    def test_metadata_only(self):
        raw=json.dumps(self.row()).encode()
        r=inspect(raw,check_pin=False)
        self.assertEqual(r["total"],1)
        self.assertEqual(r["splits"],{"level1":1})
        self.assertNotIn("fixture theorem",json.dumps(r))
        self.assertEqual(len(git_blob(raw)),40)
        with self.assertRaises(ValueError):inspect(raw)
    def test_bad_schema(self):
        r=self.row()
        with self.assertRaises(ValueError):inspect((json.dumps(r)+"\n"+json.dumps(r)).encode(),check_pin=False)
        r["split"]="train"
        with self.assertRaises(ValueError):inspect(json.dumps(r).encode(),check_pin=False)
