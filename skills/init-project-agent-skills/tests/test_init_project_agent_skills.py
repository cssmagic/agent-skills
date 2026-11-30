from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = (
	Path(__file__).resolve().parents[1]
	/ "scripts"
	/ "init_project_agent_skills.py"
)


def load_module():
	spec = importlib.util.spec_from_file_location(
		"init_project_agent_skills",
		MODULE_PATH,
	)
	module = importlib.util.module_from_spec(spec)
	assert spec.loader is not None
	spec.loader.exec_module(module)
	return module


class InitProjectAgentSkillsTests(unittest.TestCase):
	def setUp(self) -> None:
		self.module = load_module()
		self.temp_dir = tempfile.TemporaryDirectory()
		self.project = Path(self.temp_dir.name) / "project"
		self.project.mkdir()

	def tearDown(self) -> None:
		self.temp_dir.cleanup()

	def test_initializes_project_agent_skills(self) -> None:
		result = self.module.init_project_agent_skills(self.project)

		source = self.project / ".agents" / "skills"
		target = self.project / ".claude" / "skills"

		self.assertTrue(source.is_dir())
		self.assertTrue((source / ".gitkeep").is_file())
		self.assertTrue(target.is_symlink())
		self.assertEqual(os.readlink(target), "../.agents/skills")
		self.assertEqual(result.source_status, "created_directory")
		self.assertEqual(result.gitkeep_status, "created_file")
		self.assertEqual(result.target_status, "created_symlink")

	def test_rerun_is_unchanged(self) -> None:
		self.module.init_project_agent_skills(self.project)

		result = self.module.init_project_agent_skills(self.project)

		self.assertEqual(result.source_status, "unchanged")
		self.assertEqual(result.gitkeep_status, "unchanged")
		self.assertEqual(result.target_status, "unchanged")

	def test_skips_gitkeep_when_source_directory_has_content(self) -> None:
		source = self.project / ".agents" / "skills"
		(source / "existing-skill").mkdir(parents=True)

		result = self.module.init_project_agent_skills(self.project)

		self.assertFalse((source / ".gitkeep").exists())
		self.assertEqual(result.source_status, "unchanged")
		self.assertEqual(result.gitkeep_status, "skipped_non_empty_directory")
		self.assertEqual(result.target_status, "created_symlink")

	def test_updates_existing_wrong_symlink(self) -> None:
		(self.project / ".agents" / "other").mkdir(parents=True)
		(self.project / ".claude").mkdir()
		target = self.project / ".claude" / "skills"
		target.symlink_to("../.agents/other")

		result = self.module.init_project_agent_skills(self.project)

		self.assertEqual(os.readlink(target), "../.agents/skills")
		self.assertEqual(result.target_status, "updated_symlink")
		self.assertEqual(
			result.previous_target,
			(self.project / ".agents" / "other").resolve(),
		)

	def test_refuses_existing_claude_skills_directory(self) -> None:
		(self.project / ".claude" / "skills").mkdir(parents=True)

		with self.assertRaisesRegex(
			ValueError,
			"Refusing to overwrite existing non-symlink target",
		):
			self.module.init_project_agent_skills(self.project)

		self.assertFalse((self.project / ".agents").exists())
		self.assertTrue((self.project / ".claude" / "skills").is_dir())

	def test_refuses_agents_skills_regular_file(self) -> None:
		(self.project / ".agents").mkdir()
		source = self.project / ".agents" / "skills"
		source.write_text("not a directory\n", encoding="utf-8")

		with self.assertRaisesRegex(
			ValueError,
			"Refusing to overwrite non-directory source path",
		):
			self.module.init_project_agent_skills(self.project)

		self.assertTrue(source.is_file())
		self.assertFalse((self.project / ".claude").exists())

	def test_dry_run_does_not_modify_project(self) -> None:
		result = self.module.init_project_agent_skills(self.project, dry_run=True)

		self.assertEqual(result.source_status, "would_create_directory")
		self.assertEqual(result.gitkeep_status, "would_create_file")
		self.assertEqual(result.target_status, "would_create_symlink")
		self.assertFalse((self.project / ".agents").exists())
		self.assertFalse((self.project / ".claude").exists())

	def test_refuses_missing_project_directory(self) -> None:
		missing_project = Path(self.temp_dir.name) / "missing"

		with self.assertRaisesRegex(ValueError, "Project directory does not exist"):
			self.module.init_project_agent_skills(missing_project)


if __name__ == "__main__":
	unittest.main()
