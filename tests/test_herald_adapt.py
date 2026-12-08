import tempfile,unittest,json
from pathlib import Path
from rhmath_micro.herald_adapt import load
class HeraldAdaptTests(unittest.TestCase):
    def test_reject_unadmitted(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"admission.json").write_text(json.dumps({"eligible":False,"verified":{"train":0,"dev":0}}))
            with self.assertRaises(ValueError):load(d)
