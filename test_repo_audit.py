import tempfile
import unittest
from pathlib import Path
from repo_audit import inspect, markdown, main

class TestRepoAudit(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def file(self,name,body="demo"):
        p=self.root/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(body)
    def status(self,key):
        return next(x["status"] for x in inspect(self.root)["checks"] if x["id"]==key)
    def test_empty(self):
        self.assertEqual(self.status("readme"),"warn")
    def test_readme(self):
        self.file("README.md");self.assertEqual(self.status("readme"),"pass")
    def test_license(self):
        self.file("LICENSE");self.assertEqual(self.status("license"),"pass")
    def test_ci(self):
        self.file(".github/workflows/test.yml");self.assertEqual(self.status("ci"),"pass")
    def test_tests(self):
        self.file("core.test.cjs");self.assertEqual(self.status("tests"),"pass")
    def test_sensitive(self):
        self.file(".env","do not read");self.assertEqual(self.status("sensitive_names"),"fail")
        self.assertNotIn("do not read",markdown(inspect(self.root)))
    def test_example(self):
        self.file(".env.example");self.assertEqual(self.status("sensitive_names"),"pass")
    def test_large(self):
        self.file("big.dat","abcde")
        r=inspect(self.root,0.000001);self.assertEqual(r["large_files"],["big.dat"])
    def test_skip(self):
        self.file("node_modules/pkg/.env");self.assertEqual(self.status("sensitive_names"),"pass")
    def test_bad_path(self):
        with self.assertRaises(ValueError):inspect(self.root/"missing")

if __name__=="__main__":unittest.main()
