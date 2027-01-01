"""Tests use synthetic packs and the fixed cases, never a model call."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


validator = load("pack_validator", "scripts/validate_skill_pack.py")
runner = load("run", "eval/run.py")
generator = load("to_plugin_evals", "eval/to_plugin_evals.py")
triggers = load("to_trigger_evals", "eval/to_trigger_evals.py")


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="skill-pack-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skill = self.root / validator.SKILL
        self.plugin = self.root / validator.PLUGIN
        self.write(self.skill / "SKILL.md", "---\nname: shopware-development\nversion: 0.10.0\ndescription: Review and implement Shopware extensions.\n---\n# Development\n\nRead [backend](references/backend.md) for backend changes and [transactions](references/transactions.md) for payments.\n")
        self.write(self.skill / "LICENSE", "MIT License\n\nCopyright (c) Example Maintainers\n")
        self.write(self.skill / "references/backend.md", "# Backend\n\nSee [transactions][tx].\n\n[tx]: transactions.md#transactions\n")
        self.write(self.skill / "references/transactions.md", "# Transactions\n\nResolve the owning customer before changing a stored method.\n")
        for runtime in ("claude", "codex"):
            self.json(self.plugin / f".{runtime}-plugin/plugin.json", {"name": "shopware-knowledge", "version": "0.10.0"})

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def json(self, path, data):
        self.write(path, json.dumps(data))

    def replace(self, path, old, new):
        self.write(path, path.read_text().replace(old, new))

    def errors(self):
        return validator.PackValidator(self.root).run()

    def assert_code(self, code):
        errors = self.errors()
        self.assertTrue(any(e.startswith(code + ":") for e in errors), errors)

    def test_valid_minimal_pack(self):
        self.assertEqual([], self.errors())

    def test_shipped_pack_is_valid(self):
        self.assertEqual([], validator.PackValidator(ROOT).run())

    def test_missing_license_notice_is_rejected(self):
        (self.skill / "LICENSE").unlink()
        self.assert_code("license-notice")

    def test_blank_license_notice_is_rejected(self):
        self.write(self.skill / "LICENSE", "\n")
        self.assert_code("license-notice")

    def test_reference_must_be_reachable(self):
        self.write(self.skill / "references/orphan.md", "# Orphan\n\nNothing links here.\n")
        self.assert_code("unreachable-reference")

    def test_reference_must_be_linked_from_the_entrypoint(self):
        self.write(self.skill / "references/nested.md", "# Nested\n\nOnly backend links here.\n")
        path = self.skill / "references/backend.md"
        self.write(path, path.read_text() + "\nSee [nested](nested.md).\n")
        self.assert_code("not-linked-from-entry")

    def test_long_reference_needs_a_contents_line(self):
        path = self.skill / "references/transactions.md"
        self.write(path, "# Transactions\n\n" + "Rule.\n" * 110)
        self.assert_code("missing-contents")
        self.write(path, "# Transactions\n\nContents: [Rules](#rules)\n\n## Rules\n\n" + "Rule.\n" * 110)
        self.assertEqual([], self.errors())

    def test_broken_link(self):
        self.write(self.skill / "references/backend.md", "[Missing](missing.md)\n")
        self.assert_code("link")

    def test_undefined_reference_link(self):
        self.write(self.skill / "references/backend.md", "[Details][unknown]\n")
        self.assert_code("markdown")

    def test_unknown_heading(self):
        self.write(self.skill / "references/backend.md", "[Details](transactions.md#absent)\n")
        self.assert_code("link")

    def test_out_of_bundle_existing_reference(self):
        self.write(self.plugin / "private.md", "# Not shipped\n")
        self.write(self.skill / "references/backend.md", "[Details](../../../private.md)\n")
        self.assert_code("link")

    def test_percent_encoded_escape(self):
        self.write(self.plugin / "private.md", "# Not shipped\n")
        self.write(self.skill / "references/backend.md", "[Details](%2e%2e/%2e%2e/%2e%2e/private.md)\n")
        self.assert_code("link")

    def test_symlink_escape(self):
        outside = self.root / "outside.md"
        self.write(outside, "# Outside\n")
        (self.skill / "references/alias.md").symlink_to(outside)
        self.assert_code("symlink")

    def test_skill_version_drift(self):
        self.replace(self.skill / "SKILL.md", "version: 0.10.0", "version: 0.9.0")
        self.assert_code("version")

    def test_manifest_version_drift(self):
        self.json(self.plugin / ".codex-plugin/plugin.json", {"name": "shopware-knowledge", "version": "0.9.0"})
        self.assert_code("version")

    def test_duplicate_frontmatter_keys(self):
        self.replace(self.skill / "SKILL.md", "name: shopware-development", "name: shopware-development\nname: another")
        self.assert_code("frontmatter")

    def test_description_budget(self):
        self.replace(self.skill / "SKILL.md", "Review and implement Shopware extensions.", "x" * 1025)
        self.assert_code("description")

    def test_folded_description_is_measured_as_one_string(self):
        self.replace(self.skill / "SKILL.md", "description: Review and implement Shopware extensions.", "description: >-\n  Review and implement\n  Shopware extensions.")
        self.assertEqual([], self.errors())
        data, _ = validator.frontmatter((self.skill / "SKILL.md").read_text())
        self.assertEqual("Review and implement Shopware extensions.", data["description"])

    def test_description_rejects_xml_tags(self):
        self.replace(self.skill / "SKILL.md", "Review and implement", "Review <b>and</b> implement")
        self.assert_code("description")

    def test_private_path_and_provenance_are_hygiene_failures(self):
        self.write(self.skill / "references/transactions.md", "# Transactions\n\nSee /Users/example/private/source.php and https://example.slack.com/archives/channel/message.\n")
        self.assert_code("private-path")
        self.assert_code("private-provenance")

    def test_runtime_tool_dependency_is_linted(self):
        self.write(self.skill / "references/transactions.md", "# Transactions\n\nOpen the file with the Read tool.\n")
        self.assert_code("runtime-neutrality")

    def test_example_links_are_not_treated_as_runtime_links(self):
        path = self.skill / "references/transactions.md"
        self.write(path, path.read_text() + "\n```markdown\n[Example](missing.md)\n```\n")
        self.assertEqual([], self.errors())

    def test_same_document_heading_link(self):
        path = self.skill / "references/transactions.md"
        self.write(path, path.read_text() + "\n[Top](#transactions)\n")
        self.assertEqual([], self.errors())


class RunnerTests(unittest.TestCase):
    def test_all_fixed_fixtures_have_valid_schema_and_targets(self):
        self.assertEqual(14, len(runner.load_cases()))

    def test_materialization_does_not_include_expected_rubric(self):
        case = runner.load_cases()[0]
        with tempfile.TemporaryDirectory() as temp:
            # Keep tests self-cleaning without changing runner's default retention.
            run_dir = Path(temp) / "run"
            run_dir.mkdir()
            with patch.object(runner.tempfile, "mkdtemp", return_value=str(run_dir)):
                _, fixture, _ = runner.materialize(case, "codex")
            actual = {p.relative_to(fixture).as_posix(): p.read_text() for p in fixture.rglob("*") if p.is_file()}
            self.assertEqual(case["files"], actual)
            self.assertFalse((fixture / "cases.json").exists())

    def test_unsafe_fixture_path_rejected(self):
        for name in ("../rubric.json", "/tmp/file", ".agents/settings.json", "src/../../file"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                runner.fixture_path(name)

    def test_default_model_is_not_overridden(self):
        args = runner.command("codex", "codex", Path("/tmp/project"), None, None, [], 2)
        self.assertNotIn("--model", args)
        self.assertIn("--ignore-user-config", args)
        self.assertIn("--ignore-rules", args)
        self.assertIn("read-only", args)

    def test_claude_loads_only_supplied_plugin_and_read_tools(self):
        args = runner.command("claude", "claude", Path("/tmp/project"), Path("/tmp/project/plugin"), None, [], 2)
        self.assertIn("--plugin-dir", args)
        self.assertEqual("", args[args.index("--setting-sources") + 1])
        self.assertIn("--restricted", args)
        self.assertNotIn("--model", args)
        self.assertEqual("Read,Glob,Grep,Skill", args[args.index("--tools") + 1])


class PluginEvalCaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="plugin-evals-test-")
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / "evals"

    def test_every_case_gets_a_prompt_a_fixture_and_a_scored_grader(self):
        written = generator.write_cases(self.out)
        self.assertEqual(14, len(written))
        for case_id in written:
            case = self.out / case_id
            self.assertTrue((case / "case.yaml").is_file(), case_id)
            self.assertTrue((case / "prompt.md").is_file(), case_id)
            self.assertTrue((case / "fixture.sh").is_file(), case_id)
            scored = [p for p in (case / "graders").glob("*.md") if "type: llm" in p.read_text()]
            self.assertTrue(scored, case_id)

    def test_rubric_never_enters_the_reviewed_workspace(self):
        generator.write_cases(self.out)
        for case in runner.load_cases():
            visible = (self.out / case["id"] / "prompt.md").read_text() + (self.out / case["id"] / "fixture.sh").read_text()
            for finding in case["expected"].get("findings", []):
                self.assertNotIn(finding["behavior"], visible, case["id"])
            for line in case["expected"].get("must_avoid", []):
                self.assertNotIn(line, visible, case["id"])

    def test_clean_controls_get_a_no_false_finding_grader(self):
        generator.write_cases(self.out)
        clean = [c["id"] for c in runner.load_cases() if not c["expected"].get("findings")]
        self.assertTrue(clean)
        for case_id in clean:
            self.assertTrue((self.out / case_id / "graders/no-false-finding.md").is_file(), case_id)

    def test_rule_graders_tell_the_judge_what_is_true_about_the_code(self):
        generator.write_cases(self.out)
        for case in runner.load_cases():
            findings = case["expected"].get("findings", [])
            truth = findings[0]["behavior"] if findings else generator.NO_DEFECT
            rules = sorted((self.out / case["id"] / "graders").glob("avoid-*.md"))
            rules += sorted((self.out / case["id"] / "graders").glob("required-*.md"))
            for grader in rules:
                self.assertIn(truth, grader.read_text(), f"{case['id']}/{grader.name}")

    def test_skill_indicator_can_be_left_out(self):
        generator.write_cases(self.out, skill_indicator=False, only={"c01"})
        self.assertFalse((self.out / "c01/graders/skill-fired.md").exists())
        self.assertEqual(["c01"], sorted(p.name for p in self.out.iterdir()))

    def test_trigger_cases_cover_both_lists_and_carry_no_files(self):
        written = triggers.write_cases(self.out)
        self.assertEqual(12, len([name for name in written if name.startswith("pos-")]))
        self.assertEqual(8, len([name for name in written if name.startswith("neg-")]))
        for name in written:
            self.assertEqual(["skill-fired.md"], [p.name for p in (self.out / name / "graders").iterdir()])
            self.assertFalse((self.out / name / "fixture.sh").exists())

    def test_fixture_script_refuses_content_with_its_delimiter(self):
        with self.assertRaises(ValueError):
            generator.fixture_script({"src/a.php": f"<?php\n{generator.DELIMITER}\n"})


if __name__ == "__main__":
    unittest.main()
