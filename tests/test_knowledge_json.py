import json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from rhmath_micro.knowledge_index import build,search,json_sections
class JsonKnowledgeTest(unittest.TestCase):
    def test_selection(self):
        obj={"记录":[{"原文":"一致收敛","secret":"不允许字段"},{"原文":"矩阵分解"}],"other":"隐藏"}
        self.assertEqual(list(json_sections(json.dumps(obj,ensure_ascii=False),[["记录","*","原文"]])),[("/记录/0/原文","一致收敛"),("/记录/1/原文","矩阵分解")])
        self.assertEqual(list(json_sections(json.dumps(obj),[["*"]])),[])
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"src";root.mkdir();private=Path(d)/"private"
            def git(*args):return subprocess.check_output(["git","-C",str(root),*args])
            git("init","-q");git("config","user.email","fixture@example.invalid");git("config","user.name","Fixture")
            (root/"notes").mkdir()
            (root/"notes"/"sample.json").write_text(json.dumps({"years":[{"problems":[{"question":"一致收敛定理","hidden":"秘密答案"}]}]},ensure_ascii=False),encoding="utf-8")
            git("add",".");git("commit","-qm","fixture")
            entry=dict(root=str(root),revision=git("rev-parse","HEAD").decode().strip(),id="fixture",rights_reviewed=True,include_prefixes=["notes"],json_fields=[["years","*","problems","*","question"]])
            with patch("rhmath_micro.knowledge_index.local_dir",return_value=private):
                db=private/"index.sqlite"
                self.assertEqual(build([entry],db)["files"],1)
                hits=search(db,"一致收敛")
                self.assertEqual(hits[0]["pointer"],"/years/0/problems/0/question")
                self.assertEqual(search(db,"秘密答案"),[])
                other=private/"nojson.sqlite"
                self.assertEqual(build([{k:v for k,v in entry.items() if k!="json_fields"}],other)["files"],0)
