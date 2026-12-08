import unittest
from pathlib import Path
from rhmath_micro.local_trainer import command

class LocalTrainerTest(unittest.TestCase):
    def test_default(self):
        args=command(Path("out"),Path("stop"),"light")
        self.assertIn("--local-guard",args)
        self.assertEqual(args[args.index("--threads")+1],"2")
        self.assertEqual(args[args.index("--device")+1],"cpu")
        self.assertNotIn("--allow-download",args)
        self.assertEqual(args[args.index("--dev-per-topic")+1],"1")
    def test_opt_in(self):
        args=command(Path("out"),Path("stop"),"balanced",True,("adapter","manifest"))
        self.assertIn("--allow-download",args)
        self.assertEqual(args[args.index("--parent-manifest")+1],"manifest")
        self.assertEqual(args[args.index("--minutes")+1],"60")
        with self.assertRaises(ValueError):command("x","y","invalid")
