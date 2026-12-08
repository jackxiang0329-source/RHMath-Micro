import tempfile,unittest
from pathlib import Path
from rhmath_micro.portable_trainer import storage,child_env,train_command,newest_stage,PLAN_STEPS
class PortableTrainerTest(unittest.TestCase):
    def test_storage_and_resume_command(self):
        with tempfile.TemporaryDirectory() as d:
            r=storage(Path(d)/"external data")
            e=child_env(r)
            self.assertEqual(Path(e["HF_HOME"]),r/"cache"/"huggingface")
            self.assertEqual(Path(e["TEMP"]),r/"tmp")
            p=dict(corpus_sha256="a"*64,offset=0,base="math",dtype="bfloat16",steps=PLAN_STEPS,context=1024,threads=2)
            self.assertEqual(newest_stage(r,p),(None,0,0))
            cmd=train_command(r,r/"run",r/"stop",p,r/"stage-0016",True)
            self.assertIn("--checkpoint-state",cmd)
            self.assertIn("--public-train-only",cmd)
            self.assertIn("--allow-download",cmd)
            self.assertEqual(cmd[cmd.index("--resume-stage")+1],str(r/"stage-0016"))
            self.assertEqual(cmd[cmd.index("--session-steps")+1],"16")
    def test_git_guard(self):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d);(r/".git").mkdir()
            with self.assertRaises(ValueError):storage(r/"data")

    def test_layout_priority(self):
        from pathlib import Path
        import rhmath_micro.portable_trainer as trainer
        code=Path(trainer.__file__).read_text(encoding="utf-8")
        self.assertLess(code.index('buttons.pack(side="top"'),code.index('rootrow=ttk.Frame'))
        self.assertLess(code.index('grid(row=i//3,column=i%3'),code.index('logframe.pack(side="top"'))
        self.assertIn('height=3,width=30',code)
