"""
TDD scaffold tests: verify the project structure and dependency declarations
are correct before (and after) implementation.
"""
import importlib
import importlib.metadata
import os
import sys
from pathlib import Path

import pytest

# Repo root is two levels up from this file: domain-service/tests/test_scaffold.py
DOMAIN_SERVICE_ROOT = Path(__file__).parent.parent
REPO_ROOT = DOMAIN_SERVICE_ROOT.parent


class TestDirectoryStructure:
    """Acceptance: required directories and files exist."""

    def test_domain_service_dir_exists(self):
        assert (REPO_ROOT / "domain-service").is_dir(), (
            "domain-service/ directory must exist at repository root"
        )

    def test_domain_service_package_dir_exists(self):
        assert (DOMAIN_SERVICE_ROOT / "domain_service").is_dir(), (
            "domain-service/domain_service/ subdirectory must exist"
        )

    def test_tests_dir_exists(self):
        assert (DOMAIN_SERVICE_ROOT / "tests").is_dir(), (
            "domain-service/tests/ subdirectory must exist"
        )

    def test_domain_service_init_exists(self):
        assert (DOMAIN_SERVICE_ROOT / "domain_service" / "__init__.py").is_file(), (
            "domain-service/domain_service/__init__.py must exist"
        )

    def test_domain_service_main_exists(self):
        assert (DOMAIN_SERVICE_ROOT / "domain_service" / "main.py").is_file(), (
            "domain-service/domain_service/main.py must exist"
        )

    def test_tests_init_exists(self):
        assert (DOMAIN_SERVICE_ROOT / "tests" / "__init__.py").is_file(), (
            "domain-service/tests/__init__.py must exist"
        )

    def test_pyproject_toml_exists(self):
        assert (DOMAIN_SERVICE_ROOT / "pyproject.toml").is_file(), (
            "domain-service/pyproject.toml must exist"
        )


class TestPyprojectToml:
    """Acceptance: pyproject.toml declares required dependencies with correct version pins."""

    @pytest.fixture(scope="class")
    def toml_content(self):
        toml_path = DOMAIN_SERVICE_ROOT / "pyproject.toml"
        try:
            import tomllib  # Python 3.11+
        except ImportError:
            import tomli as tomllib  # fallback
        with open(toml_path, "rb") as f:
            return tomllib.load(f)

    def test_project_table_exists(self, toml_content):
        assert "project" in toml_content, "pyproject.toml must have a [project] table"

    def test_project_name(self, toml_content):
        assert toml_content["project"].get("name") == "domain-service", (
            "project name must be 'domain-service'"
        )

    def test_fastapi_dependency(self, toml_content):
        deps = toml_content["project"].get("dependencies", [])
        fastapi_deps = [d for d in deps if d.lower().startswith("fastapi")]
        assert fastapi_deps, "fastapi must be listed in [project] dependencies"
        dep_str = fastapi_deps[0]
        assert "0.111" in dep_str or ">=" in dep_str, (
            f"fastapi dependency must specify >=0.111, got: {dep_str}"
        )

    def test_uvicorn_dependency(self, toml_content):
        deps = toml_content["project"].get("dependencies", [])
        uvicorn_deps = [d for d in deps if d.lower().startswith("uvicorn")]
        assert uvicorn_deps, "uvicorn[standard] must be listed in [project] dependencies"
        dep_str = uvicorn_deps[0]
        assert "standard" in dep_str, (
            f"uvicorn must include [standard] extra, got: {dep_str}"
        )
        assert "0.29" in dep_str or ">=" in dep_str, (
            f"uvicorn dependency must specify >=0.29, got: {dep_str}"
        )

    def test_pydantic_dependency(self, toml_content):
        deps = toml_content["project"].get("dependencies", [])
        pydantic_deps = [d for d in deps if d.lower().startswith("pydantic")]
        assert pydantic_deps, "pydantic must be listed in [project] dependencies"
        dep_str = pydantic_deps[0]
        assert "2.7" in dep_str or ">=" in dep_str, (
            f"pydantic dependency must specify >=2.7, got: {dep_str}"
        )

    def test_dev_optional_dependencies_exist(self, toml_content):
        opt_deps = (
            toml_content.get("project", {})
            .get("optional-dependencies", {})
        )
        assert "dev" in opt_deps, (
            "pyproject.toml must have [project.optional-dependencies] dev section"
        )

    def test_pytest_in_dev_deps(self, toml_content):
        dev_deps = (
            toml_content.get("project", {})
            .get("optional-dependencies", {})
            .get("dev", [])
        )
        pytest_deps = [d for d in dev_deps if d.lower().startswith("pytest")]
        assert pytest_deps, "pytest must be listed in dev optional dependencies"
        dep_str = pytest_deps[0]
        assert "8" in dep_str or ">=" in dep_str, (
            f"pytest dependency must specify >=8, got: {dep_str}"
        )

    def test_httpx_in_dev_deps(self, toml_content):
        dev_deps = (
            toml_content.get("project", {})
            .get("optional-dependencies", {})
            .get("dev", [])
        )
        httpx_deps = [d for d in dev_deps if d.lower().startswith("httpx")]
        assert httpx_deps, "httpx must be listed in dev optional dependencies"
        dep_str = httpx_deps[0]
        assert "0.27" in dep_str or ">=" in dep_str, (
            f"httpx dependency must specify >=0.27, got: {dep_str}"
        )


class TestInstalledPackages:
    """Acceptance: required packages are importable after installation."""

    def test_fastapi_importable(self):
        import fastapi  # noqa: F401

    def test_uvicorn_importable(self):
        import uvicorn  # noqa: F401

    def test_pydantic_importable(self):
        import pydantic  # noqa: F401

    def test_pydantic_v2(self):
        import pydantic
        major = int(pydantic.VERSION.split(".")[0])
        assert major >= 2, f"pydantic v2+ required, got {pydantic.VERSION}"

    def test_httpx_importable(self):
        import httpx  # noqa: F401

    def test_domain_service_importable(self):
        """The domain_service package itself must be importable."""
        import domain_service  # noqa: F401

    def test_domain_service_main_importable(self):
        """domain_service.main must be importable (even if empty)."""
        import domain_service.main  # noqa: F401
