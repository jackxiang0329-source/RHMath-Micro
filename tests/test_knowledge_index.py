import subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from rhmath_micro.knowledge_index import build,search,terms
class KnowledgeIndexTest(unittest.TestCase):
    def test_local_git_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"source";root.mkdir();private=Path(d)/"private"
            def git(*args):return subprocess.check_output(["git","-C",str(root),*args])
            git("init","-q");git("config","user.email","fixture@example.invalid");git("config","user.name","Fixture")
            (root/"notes").mkdir();(root/"notes"/"eval").mkdir()
            (root/"notes"/"analysis.tex").write_text("一致收敛 定理 函数列 极限",encoding="utf-8")
            (root/"notes"/"copy.md").write_text("一致收敛 定理 函数列 极限",encoding="utf-8")
            (root/"notes"/"eval"/"exam.md").write_text("秘密答案",encoding="utf-8")
            (root/"notes"/"run.py").write_text("raise RuntimeError('not executed')",encoding="utf-8")
            git("add",".");git("commit","-qm","fixture")
            rev=git("rev-parse","HEAD").decode().strip()
            entry=dict(root=str(root),revision=rev,id="fixture",rights_reviewed=True,include_prefixes=["notes"])
            with patch("rhmath_micro.knowledge_index.local_dir",return_value=private):
                db=private/"index.sqlite"
                r=build([entry],db)
                self.assertEqual(r["files"],1)
                self.assertEqual(r["chunks"],1)
                hits=search(db,"一致收敛")
                self.assertEqual(len(hits),1);self.assertEqual(hits[0]["revision"],rev)
                self.assertEqual(search(db,"秘密答案"),[])
                with self.assertRaises(ValueError):build([dict(entry,rights_reviewed=False)],private/"other.sqlite")
                with self.assertRaises(ValueError):build([entry],root/"leak.sqlite")
    def test_terms(self):
        self.assertIn("收敛",terms("一致收敛"))
        self.assertIn("hilbert",terms("Hilbert 空间"))
