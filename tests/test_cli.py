import os.path
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from pathsub.cli import (
    generate_temp_name,
    make_pattern,
    make_plan,
    resub_basename,
    resub_path,
)


class TestMakePattern(unittest.TestCase):
    def test_make_pattern_literal_false_ignore_case_false(self):
        expect_flags = re.compile("x").flags
        got_pattern = make_pattern("a.b", False, False)

        self.assertEqual(got_pattern.pattern, "a.b")
        self.assertEqual(got_pattern.flags, expect_flags)
        self.assertIsNotNone(got_pattern.match("axb"))
        self.assertIsNone(got_pattern.match("Axb"))

    def test_make_pattern_literal_true_ignore_case_false(self):
        expect_flags = re.compile("x").flags
        got_pattern = make_pattern("a.b", True, False)

        self.assertEqual(got_pattern.pattern, "a\\.b")
        self.assertEqual(got_pattern.flags, expect_flags)
        self.assertIsNotNone(got_pattern.match("a.b"))
        self.assertIsNone(got_pattern.match("axb"))

    def test_make_pattern_literal_false_ignore_case_true(self):
        expect_flags = re.compile("x", re.IGNORECASE).flags
        got_pattern = make_pattern("a.b", False, True)

        self.assertEqual(got_pattern.pattern, "a.b")
        self.assertEqual(got_pattern.flags, expect_flags)
        self.assertIsNotNone(got_pattern.match("axb"))
        self.assertIsNotNone(got_pattern.match("Axb"))
        self.assertIsNone(got_pattern.match("Axc"))

    def test_make_pattern_literal_true_ignore_case_true(self):
        expect_flags = re.compile("x", re.IGNORECASE).flags
        got_pattern = make_pattern("a.b", True, True)

        self.assertEqual(got_pattern.pattern, "a\\.b")
        self.assertEqual(got_pattern.flags, expect_flags)
        self.assertIsNotNone(got_pattern.match("a.b"))
        self.assertIsNotNone(got_pattern.match("A.b"))
        self.assertIsNone(got_pattern.match("axb"))


class TestResubBasename(unittest.TestCase):
    def test_resub_basename_without_sep_match(self):
        pattern = re.compile("foo")
        got = resub_basename(pattern, "bar", "foo")
        self.assertEqual(got, "bar")

    def test_resub_basename_with_sep_match(self):
        pattern = re.compile("foo")
        subject = os.path.join("foo", "foo")
        expect = os.path.join("foo", "bar")
        got = resub_basename(pattern, "bar", subject)
        self.assertEqual(got, expect)

    def test_resub_basename_without_sep_miss(self):
        pattern = re.compile("foo")
        got = resub_basename(pattern, "bar", "baz")
        self.assertEqual(got, "baz")

    def test_resub_basename_with_sep_miss(self):
        pattern = re.compile("foo")
        subject = os.path.join("foo", "baz")
        expect = os.path.join("foo", "baz")
        got = resub_basename(pattern, "bar", subject)
        self.assertEqual(got, expect)


class TestGenerateTempName(unittest.TestCase):
    def test_generate_temp_name_without_sep_without_dot(self):
        subject = "foo"
        got = generate_temp_name(subject)
        self.assertRegex(got, r"^foo__submv\w+$")

    def test_generate_temp_name_without_sep_with_dot(self):
        subject = "foo.txt"
        got = generate_temp_name(subject)
        self.assertRegex(got, r"^foo__submv\w+\.txt$")

    def test_generate_temp_name_without_sep_hidden(self):
        subject = ".foo"
        got = generate_temp_name(subject)
        self.assertRegex(got, r"^\.foo__submv\w+$")

    def test_generate_temp_name_with_sep_without_dot(self):
        subject = os.path.join("foo", "bar")
        got = generate_temp_name(subject)
        self.assertRegex(got, rf"^foo{os.sep}bar__submv\w+$")

    def test_generate_temp_name_with_sep_with_dot(self):
        subject = os.path.join("foo", "bar.txt")
        got = generate_temp_name(subject)
        self.assertRegex(got, rf"^foo{os.sep}bar__submv\w+\.txt$")

    def test_generate_temp_name_with_sep_hidden(self):
        subject = os.path.join("foo", ".bar")
        got = generate_temp_name(subject)
        self.assertRegex(got, rf"^foo{os.sep}\.bar__submv\w+$")


class TestResubPath(unittest.TestCase):
    def test_resub_basename_without_sep_match(self):
        pattern = re.compile("foo")
        got = resub_path(pattern, "bar", "foo")
        self.assertEqual(got, "bar")

    def test_resub_basename_with_sep_match(self):
        pattern = re.compile("foo")
        subject = os.path.join("foo", "foo")
        expect = os.path.join("bar", "bar")
        got = resub_path(pattern, "bar", subject)
        self.assertEqual(got, expect)

    def test_resub_basename_without_sep_miss(self):
        pattern = re.compile("foo")
        got = resub_path(pattern, "bar", "baz")
        self.assertEqual(got, "baz")

    def test_resub_basename_with_sep_dirname_match(self):
        pattern = re.compile("foo")
        subject = os.path.join("foo", "baz")
        expect = os.path.join("bar", "baz")
        got = resub_path(pattern, "bar", subject)
        self.assertEqual(got, expect)

    def test_resub_basename_with_sep_miss(self):
        pattern = re.compile("foo")
        subject = os.path.join("baz", "baz")
        expect = os.path.join("baz", "baz")
        got = resub_basename(pattern, "bar", subject)
        self.assertEqual(got, expect)


class TestMakePlan(unittest.TestCase):
    def test_existing_target(self):
        with TemporaryDirectory() as directory:
            src = os.path.join(directory, "before")
            dest = os.path.join(directory, "after")
            Path(src).touch()
            Path(dest).touch()
            for paths in ([src], [src, dest]):
                with self.subTest(paths=paths):
                    plan = make_plan(lambda path: dest, paths)
                    self.assertEqual(plan.conflicts, [([src], dest)])
                    self.assertEqual(plan.valid_moves, [])

    def test_case_change(self):
        with TemporaryDirectory() as directory:
            src = os.path.join(directory, "old")
            dest = os.path.join(directory, "OLD")
            Path(src).touch()
            plan = make_plan(lambda path: dest, [src])
            self.assertEqual(plan.valid_moves, [(src, dest)])

    def test_swap(self):
        with TemporaryDirectory() as directory:
            a = os.path.join(directory, "a")
            b = os.path.join(directory, "b")
            Path(a).touch()
            Path(b).touch()
            moves = {a: os.path.join(directory, ".", "b"), b: a}
            plan = make_plan(moves.__getitem__, [a, b])
            self.assertFalse(plan.has_conflicts)
            self.assertCountEqual(plan.valid_moves, moves.items())

    def test_same_name_in_different_directories(self):
        with TemporaryDirectory() as directory:
            paths = []
            for folder in ("one", "two"):
                parent = Path(directory, folder)
                parent.mkdir()
                (parent / "old").touch()
                paths.append(str(parent / "old"))
            plan = make_plan(
                lambda path: os.path.join(os.path.dirname(path), "new"), paths
            )
            self.assertFalse(plan.has_conflicts)
            self.assertEqual(len(plan.valid_moves), 2)

    def test_same_target_with_different_spellings(self):
        with TemporaryDirectory() as directory:
            dest = os.path.join(directory, "new")
            moves = {"a": dest, "b": os.path.join(directory, ".", "new")}
            plan = make_plan(moves.__getitem__, ["a", "b"])
            self.assertEqual(plan.conflicts, [(["a", "b"], dest)])

    def test_without_conflicts(self):
        paths = ["a", "b1", "c1"]

        def map_path(x: str):
            return x.replace("1", "2")

        plan = make_plan(map_path, paths)

        self.assertFalse(plan.has_conflicts)
        self.assertEqual(plan.valid_moves, [("b1", "b2"), ("c1", "c2")])
        self.assertEqual(plan.conflicts, [])

    def test_with_conflicts(self):
        paths = ["a", "b1", "b2", "c1"]

        def map_path(x: str):
            return x.replace("1", "3").replace("2", "3")

        plan = make_plan(map_path, paths)

        self.assertTrue(plan.has_conflicts)
        self.assertEqual(plan.valid_moves, [("c1", "c3")])
        self.assertEqual(plan.conflicts, [(["b1", "b2"], "b3")])
