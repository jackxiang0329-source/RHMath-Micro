import hashlib,json,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from rhmath_micro.local_sft import build,pointer,private_path
class LocalSftTest(unittest.TestCase):
    def test_pointer(self):
        self.assertEqual(pointer({"a/b":[{"~k":3}]},"/a~1b/0/~0k"),3)
        with self.assertRaises(ValueError):pointer({},"/bad~3")
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo";root.mkdir();local=Path(d)/"private"
            def git(*a):return subprocess.check_output(["git","-C",str(root),*a])
            git("init","-q");git("config","user.email","fixture@example.invalid");git("config","user.name","Fixture")
            q="合成测试数学问题：证明一个等式。";a="合成测试解答，仅用于检查私有题解导出，不是实际数学训练数据。"
            (root/"notes.json").write_text(json.dumps({"rows":[{"题目":q,"解答":a}]},ensure_ascii=False),encoding="utf-8")
            git("add",".");git("commit","-qm","fixture")
            e=dict(root=str(root),revision=git("rev-parse","HEAD").decode().strip(),path="notes.json",pointer="/rows/0",question_field="题目",solution_field="解答",reviewed_sha256=hashlib.sha256(json.dumps([q,a],ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),rights_reviewed=True,math_reviewed=True,partition="train")
            with patch("rhmath_micro.local_sft.local_dir",return_value=local):
                out=local/"train.jsonl"
                r=build([e,e],out);self.assertEqual(r["records"],1)
                self.assertEqual(json.loads(out.read_text())["question"],q)
                with self.assertRaises(ValueError):build([dict(e,math_reviewed=False)],local/"bad.jsonl")
                with self.assertRaises(ValueError):build([dict(e,reviewed_sha256="0"*64)],local/"bad.jsonl")
                with self.assertRaises(ValueError):private_path(root/"train.jsonl")
