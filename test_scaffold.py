"""
TDD scaffold validation tests.
These tests verify the acceptance criteria for the domain-service scaffolding.
Run from repo root: python test_scaffold.py
"""
import os
import subprocess
import sys
import tomllib
import unittest

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
SERVICE_DIR = os.path.join(REPO_ROOT, "domain-service")


class TestDirectoryStructure(unittest.TestCase):
    """Verify required directories exist."""

    def test_domain_service_root_exists(self):
        self.assertTrue(
            os.path.isdir(SERVICE_DIR),
            "domain-service/ directory must exist at repo root",
        )

    def test_domain_service_package_dir_exists(self):
        self.assertTrue(
            os.path.isdir(os.path.join(SERVICE_DIR, "domain_service")),
            "domain-service/domain_service/ subdirectory must exist",
        )

    def test_tests_dir_exists(self):
        self.assertTrue(
            os.path.isdir(os.path.join(SERVICE_DIR, "tests")),
            "domain-service/tests/ subdirectory must exist",
        )


class TestRequiredFiles(unittest.TestCase):
    """Verify required files exist."""

    def test_pyproject_toml_exists(self):
        self.assertTrue(
            os.path.isfile(os.path.join(SERVICE_DIR, "pyproject.toml")),
            "domain-service/pyproject.toml must exist",
        )

    def test_domain_service_init_exists(self):
        self.assertTrue(
            os.path.isfile(os.path.join(SERVICE_DIR, "domain_service", "__init__.py")),
            "domain-service/domain_service/__init__.py must exist",
        )

    def test_domain_service_main_exists(self):
        self.assertTrue(
            os.path.isfile(os.path.join(SERVICE_DIR, "domain_service", "main.py")),
            "domain-service/domain_service/main.py must exist",
        )

    def test_tests_init_exists(self):
        self.assertTrue(
            os.path.isfile(os.path.join(SERVICE_DIR, "tests", "__init__.py")),
            "domain-service/tests/__init__.py must exist",
        )


class TestPyprojectToml(unittest.TestCase):
    """Verify pyproject.toml declares the required dependencies."""

    def setUp(self):
        toml_path = os.path.join(SERVICE_DIR, "pyproject.toml")
        if not os.path.isfile(toml_path):
            self.skipTest("pyproject.toml does not exist yet")
        with open(toml_path, "rb") as f:
            self.config = tomllib.load(f)

    def _get_all_deps(self):
        deps = list(self.config.get("project", {}).get("dependencies", []))
        optional = self.config.get("project", {}).get("optional-dependencies", {})
        for group_deps in optional.values():
            deps.extend(group_deps)
        return deps

    def _assert_dep_present(self, name, min_version, deps):
        """Check that a dependency with the given name and minimum version is declared."""
        import re
        found = False
        for dep in deps:
            # Match package name (case-insensitive, normalise - and _)
            dep_name = re.split(r"[>=<!;\[]", dep)[0].strip().lower().replace("-", "_")
            if dep_name == name.lower().replace("-", "_"):
                found = True
                # Extract version constraint
                match = re.search(r">=\s*([\d.]+)", dep)
                if match:
                    declared = tuple(int(x) for x in match.group(1).split("."))
                    required = tuple(int(x) for x in min_version.split("."))
                    self.assertGreaterEqual(
                        declared,
                        required,
                        f"{name} version {match.group(1)} must be >= {min_version}",
                    )
                break
        self.assertTrue(found, f"Dependency '{name}' not found in pyproject.toml. Found: {deps}")

    def test_fastapi_dependency(self):
        self._assert_dep_present("fastapi", "0.111", self._get_all_deps())

    def test_uvicorn_dependency(self):
        deps = self._get_all_deps()
        # uvicorn may appear as uvicorn[standard]
        import re
        found = any(
            re.split(r"[>=<!;\[]", d)[0].strip().lower() == "uvicorn"
            for d in deps
        )
        self.assertTrue(found, f"Dependency 'uvicorn' not found. Found: {deps}")
        # Check version
        for d in deps:
            if re.split(r"[>=<!;\[]", d)[0].strip().lower() == "uvicorn":
                match = re.search(r">=\s*([\d.]+)", d)
                if match:
                    declared = tuple(int(x) for x in match.group(1).split("."))
                    self.assertGreaterEqual(declared, (0, 29))

    def test_pydantic_dependency(self):
        self._assert_dep_present("pydantic", "2.7", self._get_all_deps())

    def test_pytest_dependency(self):
        self._assert_dep_present("pytest", "8", self._get_all_deps())

    def test_httpx_dependency(self):
        self._assert_dep_present("httpx", "0.27", self._get_all_deps())

    def test_project_table_exists(self):
        self.assertIn("project", self.config, "pyproject.toml must have a [project] table")

    def test_project_name(self):
        self.assertIn("name", self.config["project"], "[project] table must have a 'name' field")

    def test_python_requires(self):
        requires = self.config["project"].get("requires-python", "")
        self.assertTrue(
            requires,
            "[project] table should declare requires-python",
        )


class TestInstallAndPytest(unittest.TestCase):
    """Verify the package installs cleanly and pytest collects with exit 0."""

    def test_pip_install_editable(self):
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-e", ".[dev]", "--quiet"],
            cwd=SERVICE_DIR,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"pip install -e '.[dev]' failed:\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}",
        )

    def test_pytest_collection_succeeds(self):
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/", "--tb=short", "-q"],
            cwd=SERVICE_DIR,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            result.returncode,
            0,
            f"pytest tests/ failed (exit {result.returncode}):\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
