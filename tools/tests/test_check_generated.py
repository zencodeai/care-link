#!/usr/bin/env python3
import pathlib
import tempfile
import unittest
from unittest import mock

import sys

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import check_generated  # noqa: E402


class CompareTreesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.temp.name)
        self.actual = root / "actual"
        self.expected = root / "expected"
        self.actual.mkdir()
        self.expected.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, root, name, content):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_clean_trees(self):
        self.write(self.actual, "a.txt", "same")
        self.write(self.expected, "a.txt", "same")
        self.assertEqual(
            check_generated.compare_trees(self.actual, self.expected),
            {"missing": [], "unexpected": [], "modified": []},
        )

    def test_modified_file(self):
        self.write(self.actual, "a.txt", "old")
        self.write(self.expected, "a.txt", "new")
        self.assertEqual(
            check_generated.compare_trees(self.actual, self.expected)["modified"],
            ["a.txt"],
        )

    def test_missing_file(self):
        self.write(self.expected, "nested/a.txt", "expected")
        self.assertEqual(
            check_generated.compare_trees(self.actual, self.expected)["missing"],
            ["nested/a.txt"],
        )

    def test_unexpected_file(self):
        self.write(self.actual, "extra.txt", "extra")
        self.assertEqual(
            check_generated.compare_trees(self.actual, self.expected)["unexpected"],
            ["extra.txt"],
        )


class GeneratorFailureTests(unittest.TestCase):
    def test_generator_failure_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = pathlib.Path(tmp)
            (repo / "generated").mkdir()
            with mock.patch.object(check_generated, "GENERATORS", (("broken.py",),)), \
                 mock.patch.object(check_generated, "run_command",
                                   return_value=(False, "synthetic failure")), \
                 mock.patch.object(check_generated, "operations_revision",
                                   return_value="HEAD"):
                ok, error = check_generated.generate_expected(repo)
        self.assertFalse(ok)
        self.assertIn("broken.py failed", error)
        self.assertIn("synthetic failure", error)


class OperationsRevisionTests(unittest.TestCase):
    def test_dirty_tree_uses_current_head_for_every_change(self):
        result = mock.Mock(returncode=1)
        with mock.patch.object(check_generated.subprocess, "run", return_value=result) as run:
            self.assertEqual(check_generated.operations_revision(pathlib.Path("/repo")), "HEAD")
        run.assert_called_once_with(["git", "-C", "/repo", "diff", "--quiet", "HEAD"])

    def test_clean_tree_uses_parent_head(self):
        clean = mock.Mock(returncode=0)
        parent = mock.Mock(returncode=0)
        with mock.patch.object(check_generated.subprocess, "run", side_effect=[clean, parent]):
            self.assertEqual(check_generated.operations_revision(pathlib.Path("/repo")), "HEAD^")

    def test_check_resolves_operations_revision_before_copying(self):
        root = pathlib.Path("/source")
        with tempfile.TemporaryDirectory() as tmp:
            replica = pathlib.Path(tmp) / "repo"
            replica.mkdir()
            with mock.patch.object(check_generated, "operations_revision",
                                   return_value="HEAD^") as revision, \
                 mock.patch.object(check_generated, "copy_repository"), \
                 mock.patch.object(check_generated, "generate_expected",
                                   return_value=(True, "")) as generate, \
                 mock.patch.object(check_generated, "compare_trees",
                                   return_value={"missing": [], "unexpected": [], "modified": []}):
                ok, differences, error = check_generated.check(root)
        self.assertTrue(ok)
        self.assertEqual(differences, {"missing": [], "unexpected": [], "modified": []})
        self.assertEqual(error, "")
        revision.assert_called_once_with(root)
        self.assertEqual(generate.call_args.args[1], "HEAD^")


if __name__ == "__main__":
    unittest.main()
