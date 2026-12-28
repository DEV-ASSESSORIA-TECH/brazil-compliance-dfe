import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from scripts import ci_plan
from scripts.ci_plan import (
	ALL,
	GROUPS,
	RELEASE_BRANCH,
	check_results,
	find_server_run,
	get_fingerprint,
	groups_for,
	make_plan,
	reuse_server_tests,
)

REPOSITORY = "owner/brazil-compliance-dfe"
RELEASE = {
	"brazil_compliance_dfe/__init__.py": '__version__ = "0.2.0"\n',
	".release-please-manifest.json": '{".": "0.2.0"}\n',
	"CHANGELOG.md": "# Changelog\n\n## 0.2.0\n",
}


class TestGroups(TestCase):
	def test_paths(self):
		cases = {
			"docs/roadmap.md": {"docs"},
			"CONTRIBUTING.md": {"docs"},
			"README.md": {"docs", "package"},
			"brazil_compliance_dfe/validators/address.py": {"linters", "package", "server"},
			"brazil_compliance_dfe/manifests/company.json": {"linters", "package", "server"},
			"tests/test_scripts.py": {"linters", "scripts"},
			"tests/docs/test_links.py": {"linters", "docs"},
			"scripts/release_notes.py": {"linters", "scripts"},
			"scripts/check_package.py": {"linters", "scripts", "package"},
			"requirements/server.txt": {"server", "upgrade"},
			"scripts/check_upgrade.py": {"linters", "scripts", "upgrade"},
			".github/ISSUE_TEMPLATE/bug_report.yml": {"linters"},
			".github/workflows/ci.yml": ALL,
			"scripts/ci_plan.py": ALL,
			"unknown.cfg": ALL,
		}
		for path, expected in cases.items():
			self.assertEqual(groups_for(path), set(expected), path)


class Repository:
	def __init__(self, directory):
		self.directory = directory
		self.git("init", "-q", "-b", "main")
		self.git("config", "user.email", "ci@example.invalid")
		self.git("config", "user.name", "CI")

	def git(self, *args):
		return subprocess.check_output(["git", *args], cwd=self.directory, text=True).strip()

	def commit(self, files):
		for path, content in files.items():
			target = Path(self.directory, path)
			target.parent.mkdir(parents=True, exist_ok=True)
			target.write_text(content)
		self.git("add", "-A")
		self.git("commit", "-q", "-m", "change")
		return self.git("rev-parse", "HEAD")


class TestPlan(TestCase):
	def setUp(self):
		self.repo = Repository(self.enterContext(TemporaryDirectory()))
		self.base = self.repo.commit(
			{
				"brazil_compliance_dfe/__init__.py": '__version__ = "0.1.0"\n',
				".release-please-manifest.json": '{".": "0.1.0"}\n',
				"CHANGELOG.md": "# Changelog\n",
				"docs/index.md": "# Index\n",
			}
		)

	def plan(self, event="push", base=None, **kwargs):
		return make_plan(event, base or self.base, cwd=self.repo.directory, **kwargs)

	def runs(self, plan):
		return {group for group, decision in plan["groups"].items() if decision["run"]}

	def test_docs_change_runs_only_docs(self):
		self.repo.commit({"docs/index.md": "# Changed\n"})
		self.assertEqual(self.runs(self.plan()), {"docs"})

	def test_code_change(self):
		self.repo.commit({"brazil_compliance_dfe/hooks.py": "app_name = 'x'\n"})
		self.assertEqual(self.runs(self.plan()), {"linters", "package", "server"})

	def test_pull_request_compares_with_merge_base(self):
		self.repo.git("checkout", "-q", "-b", "feature")
		self.repo.commit({"docs/index.md": "# Feature\n"})
		self.repo.git("checkout", "-q", "main")
		main_tip = self.repo.commit({"brazil_compliance_dfe/hooks.py": "app_name = 'x'\n"})
		self.repo.git("checkout", "-q", "feature")
		# The code change on main is not part of the pull request.
		self.assertEqual(self.runs(self.plan("pull_request", main_tip)), {"docs"})

	def test_full_runs(self):
		self.repo.commit({"docs/index.md": "# Changed\n"})
		for plan in (
			self.plan("schedule"),
			self.plan("workflow_dispatch"),
			make_plan("push", "0" * 40, cwd=self.repo.directory),
			make_plan("push", "f" * 40, cwd=self.repo.directory),
		):
			self.assertEqual(self.runs(plan), set(GROUPS))

	def release(self, files, head_ref=RELEASE_BRANCH, head_repository=REPOSITORY):
		self.repo.git("checkout", "-q", "-b", head_ref)
		self.repo.commit(files)
		return self.plan(
			"pull_request", head_ref=head_ref, head_repository=head_repository, repository=REPOSITORY
		)

	def test_release_pull_request_runs_only_the_upgrade(self):
		plan = self.release(
			{
				"brazil_compliance_dfe/__init__.py": '__version__ = "0.2.0"\n',
				".release-please-manifest.json": '{".": "0.2.0"}\n',
				"CHANGELOG.md": "# Changelog\n\n## 0.2.0\n",
			}
		)
		self.assertEqual(self.runs(plan), {"upgrade"})

	def test_merged_release_skips_the_server_tests(self):
		self.repo.commit(RELEASE)
		plan = self.plan()
		self.assertEqual(self.runs(plan), {"linters", "package", "docs"})
		self.assertEqual(plan["groups"]["server"]["reason"], "only the version changed")

	def test_merged_release_with_unvalidated_code_runs_the_server_tests(self):
		for files in (
			{"brazil_compliance_dfe/hooks.py": "app_name = 'x'\n"},
			{"brazil_compliance_dfe/__init__.py": '__version__ = "0.2.0"\nimport os\n'},
			{"pyproject.toml": "[project]\n"},
		):
			with self.subTest(files):
				self.repo.git("reset", "-q", "--hard", self.base)
				self.repo.commit(RELEASE | files)
				self.assertIn("server", self.runs(self.plan()))

	def test_release_branch_with_code_runs_normally(self):
		plan = self.release({"brazil_compliance_dfe/__init__.py": '__version__ = "0.2.0"\nimport os\n'})
		self.assertEqual(self.runs(plan), {"linters", "package", "server", "upgrade"})

	def test_release_files_from_another_branch_run_normally(self):
		files = {"brazil_compliance_dfe/__init__.py": '__version__ = "0.2.0"\n'}
		self.assertEqual(self.runs(self.release(files, head_ref="feat/x")), {"linters", "package", "server"})

	def test_release_files_from_a_fork_run_normally(self):
		files = {"brazil_compliance_dfe/__init__.py": '__version__ = "0.2.0"\n'}
		plan = self.release(files, head_repository="someone/brazil-compliance-dfe")
		self.assertEqual(self.runs(plan), {"linters", "package", "server"})

	def test_upgrade_runs_before_the_merge(self):
		self.repo.git("checkout", "-q", "-b", "feature")
		self.repo.commit({"scripts/check_upgrade.py": "pass\n"})
		self.assertEqual(self.runs(self.plan("pull_request")), {"linters", "scripts", "upgrade"})
		self.assertEqual(self.runs(self.plan()), {"linters", "scripts"})


class TestServerReuse(TestCase):
	def setUp(self):
		self.repo = Repository(self.enterContext(TemporaryDirectory()))
		self.base = self.repo.commit({"pyproject.toml": "[project]\n", "docs/index.md": "# Index\n"})

	def test_fingerprint_follows_only_the_files_of_the_group(self):
		first = get_fingerprint("server", self.repo.directory)
		self.repo.commit({"docs/index.md": "# Changed\n"})
		self.assertEqual(get_fingerprint("server", self.repo.directory), first)
		self.repo.commit({"pyproject.toml": "[build]\n"})
		self.assertNotEqual(get_fingerprint("server", self.repo.directory), first)

	def find(self, *answers):
		with patch.object(ci_plan.subprocess, "check_output", side_effect=answers):
			return find_server_run("abc", REPOSITORY)

	def artifacts(self, *runs, expired=False, head=1):
		return json.dumps(
			{
				"artifacts": [
					{
						"expired": expired,
						"workflow_run": {"id": run, "repository_id": 1, "head_repository_id": head},
					}
					for run in runs
				]
			}
		)

	def test_run_with_every_mode(self):
		found = self.artifacts(7, 8)
		self.assertEqual(self.find(found, self.artifacts(8, 9)), 8)
		for other in (
			self.artifacts(9),
			self.artifacts(),
			self.artifacts(8, expired=True),
			self.artifacts(8, head=2),
			"not json",
			"{}",
			subprocess.CalledProcessError(1, "gh"),
		):
			with self.subTest(other):
				self.assertIsNone(self.find(found, other))

	def reuse(self, event, run=8):
		plan = make_plan(event, self.base, cwd=self.repo.directory)
		plan["server_fingerprint"] = "abc"
		with patch.object(ci_plan, "find_server_run", return_value=run) as find:
			reuse_server_tests(plan, REPOSITORY)
		return plan["groups"]["server"]["run"], plan.get("server_run"), find.called

	def test_reuse(self):
		self.assertEqual(self.reuse("push"), (False, None, False))
		self.repo.commit({"pyproject.toml": "[build]\n"})
		for event in ("push", "pull_request"):
			self.assertEqual(self.reuse(event), (False, 8, True))
			self.assertEqual(self.reuse(event, None), (True, None, True))
		for event in ("schedule", "workflow_dispatch"):
			self.assertEqual(self.reuse(event), (True, None, False))


class TestCheckResults(TestCase):
	def test_planned_jobs_succeed_and_others_are_skipped(self):
		outputs = {"linters": "true", "server": "false"}
		self.assertEqual(
			check_results(outputs, {"changes": "success", "linters": "success", "server": "skipped"}), []
		)

	def test_failures(self):
		outputs = {"linters": "true", "server": "false"}
		self.assertEqual(
			check_results(outputs, {"changes": "success", "linters": "skipped", "server": "failure"}),
			["linters: skipped, expected success", "server: failure, expected skipped"],
		)
		self.assertEqual(
			check_results({}, {"changes": "failure", "linters": "skipped"}), ["validation plan: failure"]
		)
