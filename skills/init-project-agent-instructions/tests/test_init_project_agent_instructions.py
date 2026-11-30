from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = (
	Path(__file__).resolve().parents[1]
	/ "scripts"
	/ "init_project_agent_instructions.py"
)
REFERENCES_DIR = Path(__file__).resolve().parents[1] / "references"


def load_module():
	spec = importlib.util.spec_from_file_location(
		"init_project_agent_instructions",
		MODULE_PATH,
	)
	module = importlib.util.module_from_spec(spec)
	assert spec.loader is not None
	spec.loader.exec_module(module)
	return module


class InitProjectAgentInstructionsTests(unittest.TestCase):
	def setUp(self) -> None:
		self.module = load_module()
		self.temp_dir = tempfile.TemporaryDirectory()
		self.project = Path(self.temp_dir.name) / "project"
		self.project.mkdir()

	def tearDown(self) -> None:
		self.temp_dir.cleanup()

	def test_initializes_project_agent_instructions(self) -> None:
		expected_template = (REFERENCES_DIR / "AGENTS.template.en.md").read_text(
			encoding="utf-8",
		)

		result = self.module.init_project_agent_instructions(self.project)

		source = self.project / "AGENTS.md"
		target = self.project / "CLAUDE.md"

		self.assertTrue(source.is_file())
		self.assertEqual(source.read_text(encoding="utf-8"), expected_template)
		self.assertTrue(target.is_symlink())
		self.assertEqual(os.readlink(target), "AGENTS.md")
		self.assertFalse(result.project_is_chinese)
		self.assertEqual(result.template, REFERENCES_DIR / "AGENTS.template.en.md")
		self.assertEqual(result.source_status, "created_file")
		self.assertEqual(result.target_status, "created_symlink")

	def test_initializes_chinese_project_from_chinese_template(self) -> None:
		(self.project / "README.md").write_text(
			"# 示例项目\n\n这是一个中文项目，用于验证项目级指令初始化逻辑。\n",
			encoding="utf-8",
		)
		expected_template = (REFERENCES_DIR / "AGENTS.template.zh.md").read_text(
			encoding="utf-8",
		)

		result = self.module.init_project_agent_instructions(self.project)

		self.assertEqual(
			(self.project / "AGENTS.md").read_text(encoding="utf-8"),
			expected_template,
		)
		self.assertTrue(result.project_is_chinese)
		self.assertEqual(result.template, REFERENCES_DIR / "AGENTS.template.zh.md")

	def test_rerun_is_unchanged(self) -> None:
		self.module.init_project_agent_instructions(self.project)

		result = self.module.init_project_agent_instructions(self.project)

		self.assertEqual(result.source_status, "unchanged")
		self.assertEqual(result.target_status, "unchanged")

	def test_preserves_existing_agents_file(self) -> None:
		source = self.project / "AGENTS.md"
		source.write_text("custom instructions\n", encoding="utf-8")

		result = self.module.init_project_agent_instructions(self.project)

		self.assertEqual(source.read_text(encoding="utf-8"), "custom instructions\n")
		self.assertEqual(result.source_status, "unchanged")
		self.assertEqual(result.target_status, "created_symlink")

	def test_updates_existing_wrong_symlink(self) -> None:
		other = self.project / "OTHER.md"
		other.write_text("other\n", encoding="utf-8")
		target = self.project / "CLAUDE.md"
		target.symlink_to("OTHER.md")

		result = self.module.init_project_agent_instructions(self.project)

		self.assertEqual(os.readlink(target), "AGENTS.md")
		self.assertEqual(result.target_status, "updated_symlink")
		self.assertEqual(result.previous_target, other.resolve())

	def test_refuses_agents_symlink(self) -> None:
		other = self.project / "OTHER.md"
		other.write_text("other\n", encoding="utf-8")
		source = self.project / "AGENTS.md"
		source.symlink_to("OTHER.md")

		with self.assertRaisesRegex(
			ValueError,
			"Refusing to use symlink source path",
		):
			self.module.init_project_agent_instructions(self.project)

		self.assertTrue(source.is_symlink())
		self.assertFalse((self.project / "CLAUDE.md").exists())

	def test_refuses_existing_claude_regular_file(self) -> None:
		target = self.project / "CLAUDE.md"
		target.write_text("claude instructions\n", encoding="utf-8")

		with self.assertRaisesRegex(
			ValueError,
			"Refusing to overwrite existing non-symlink target",
		):
			self.module.init_project_agent_instructions(self.project)

		self.assertTrue(target.is_file())
		self.assertFalse((self.project / "AGENTS.md").exists())

	def test_refuses_agents_directory(self) -> None:
		(self.project / "AGENTS.md").mkdir()

		with self.assertRaisesRegex(
			ValueError,
			"Refusing to overwrite non-regular source path",
		):
			self.module.init_project_agent_instructions(self.project)

		self.assertFalse((self.project / "CLAUDE.md").exists())

	def test_dry_run_does_not_modify_project(self) -> None:
		result = self.module.init_project_agent_instructions(
			self.project,
			dry_run=True,
		)

		self.assertEqual(result.source_status, "would_create_file")
		self.assertEqual(result.target_status, "would_create_symlink")
		self.assertFalse((self.project / "AGENTS.md").exists())
		self.assertFalse((self.project / "CLAUDE.md").exists())

	def test_refuses_missing_project_directory(self) -> None:
		missing_project = Path(self.temp_dir.name) / "missing"

		with self.assertRaisesRegex(ValueError, "Project directory does not exist"):
			self.module.init_project_agent_instructions(missing_project)


if __name__ == "__main__":
	unittest.main()
