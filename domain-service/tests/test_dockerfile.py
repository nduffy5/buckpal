"""
TDD tests for the domain-service Dockerfile and .dockerignore.

These tests verify:
1. Dockerfile exists and contains required instructions
2. .dockerignore exists and excludes required paths
3. Dockerfile uses correct base images
4. Dockerfile sets up non-root user
5. Dockerfile has HEALTHCHECK instruction
6. Dockerfile exposes port 8081
7. Dockerfile uses multi-stage build
"""

import os
import re
import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMAIN_SERVICE_DIR = os.path.join(REPO_ROOT)
DOCKERFILE_PATH = os.path.join(DOMAIN_SERVICE_DIR, "Dockerfile")
DOCKERIGNORE_PATH = os.path.join(DOMAIN_SERVICE_DIR, ".dockerignore")


@pytest.fixture
def dockerfile_content():
    assert os.path.exists(DOCKERFILE_PATH), f"Dockerfile not found at {DOCKERFILE_PATH}"
    with open(DOCKERFILE_PATH, "r") as f:
        return f.read()


@pytest.fixture
def dockerignore_content():
    assert os.path.exists(DOCKERIGNORE_PATH), f".dockerignore not found at {DOCKERIGNORE_PATH}"
    with open(DOCKERIGNORE_PATH, "r") as f:
        return f.read()


class TestDockerfileExists:
    def test_dockerfile_exists(self):
        assert os.path.exists(DOCKERFILE_PATH), "Dockerfile must exist at domain-service/Dockerfile"

    def test_dockerignore_exists(self):
        assert os.path.exists(DOCKERIGNORE_PATH), ".dockerignore must exist at domain-service/.dockerignore"


class TestDockerfileMultiStageBuild:
    def test_has_two_from_instructions(self, dockerfile_content):
        from_lines = [line.strip() for line in dockerfile_content.splitlines()
                      if line.strip().upper().startswith("FROM")]
        assert len(from_lines) >= 2, (
            f"Dockerfile must have at least 2 FROM instructions for multi-stage build, "
            f"found: {from_lines}"
        )

    def test_build_stage_uses_python_312_slim(self, dockerfile_content):
        from_lines = [line.strip() for line in dockerfile_content.splitlines()
                      if line.strip().upper().startswith("FROM")]
        assert any("python:3.12-slim" in line for line in from_lines), (
            f"Build stage must use python:3.12-slim, FROM lines: {from_lines}"
        )

    def test_runtime_stage_uses_python_312_slim(self, dockerfile_content):
        from_lines = [line.strip() for line in dockerfile_content.splitlines()
                      if line.strip().upper().startswith("FROM")]
        # Both stages should use python:3.12-slim
        python_slim_stages = [line for line in from_lines if "python:3.12-slim" in line]
        assert len(python_slim_stages) >= 2, (
            f"Both build and runtime stages must use python:3.12-slim, FROM lines: {from_lines}"
        )

    def test_build_stage_has_alias(self, dockerfile_content):
        from_lines = [line.strip() for line in dockerfile_content.splitlines()
                      if line.strip().upper().startswith("FROM")]
        # First FROM should have an AS alias for multi-stage
        first_from = from_lines[0]
        assert " AS " in first_from.upper(), (
            f"First FROM instruction should have an AS alias, got: {first_from}"
        )


class TestDockerfileInstructions:
    def test_has_workdir_instruction(self, dockerfile_content):
        assert "WORKDIR" in dockerfile_content.upper(), "Dockerfile must have a WORKDIR instruction"

    def test_has_copy_requirements(self, dockerfile_content):
        assert "requirements" in dockerfile_content.lower(), (
            "Dockerfile must copy requirements file"
        )

    def test_has_pip_install(self, dockerfile_content):
        assert "pip install" in dockerfile_content.lower(), (
            "Dockerfile must run pip install"
        )

    def test_has_expose_8081(self, dockerfile_content):
        assert "EXPOSE 8081" in dockerfile_content, (
            "Dockerfile must EXPOSE port 8081"
        )

    def test_has_cmd_uvicorn(self, dockerfile_content):
        assert "uvicorn" in dockerfile_content.lower(), (
            "Dockerfile CMD must use uvicorn"
        )

    def test_cmd_uses_correct_app_module(self, dockerfile_content):
        assert "domain_service.main:app" in dockerfile_content, (
            "Dockerfile CMD must reference domain_service.main:app"
        )

    def test_cmd_uses_correct_port(self, dockerfile_content):
        assert "8081" in dockerfile_content, (
            "Dockerfile must configure uvicorn to listen on port 8081"
        )

    def test_cmd_binds_to_all_interfaces(self, dockerfile_content):
        assert "0.0.0.0" in dockerfile_content, (
            "Dockerfile CMD must bind uvicorn to 0.0.0.0"
        )

    def test_has_healthcheck(self, dockerfile_content):
        assert "HEALTHCHECK" in dockerfile_content.upper(), (
            "Dockerfile must have a HEALTHCHECK instruction"
        )

    def test_healthcheck_points_to_health_endpoint(self, dockerfile_content):
        assert "/health" in dockerfile_content, (
            "HEALTHCHECK must point to /health endpoint"
        )


class TestDockerfileNonRootUser:
    def test_has_user_instruction(self, dockerfile_content):
        user_lines = [line.strip() for line in dockerfile_content.splitlines()
                      if line.strip().upper().startswith("USER")]
        assert len(user_lines) >= 1, (
            "Dockerfile must have a USER instruction to run as non-root"
        )

    def test_user_is_not_root(self, dockerfile_content):
        user_lines = [line.strip() for line in dockerfile_content.splitlines()
                      if line.strip().upper().startswith("USER")]
        for user_line in user_lines:
            assert "root" not in user_line.lower() or user_line.lower() == "user root", (
                f"Final USER instruction must not be root, got: {user_line}"
            )
        # The last USER instruction should not be root
        if user_lines:
            last_user = user_lines[-1].lower()
            assert "root" not in last_user, (
                f"Final USER instruction must not be root, got: {user_lines[-1]}"
            )

    def test_creates_non_root_user(self, dockerfile_content):
        # Should create a user with useradd/adduser or similar
        has_user_creation = (
            "useradd" in dockerfile_content or
            "adduser" in dockerfile_content or
            "groupadd" in dockerfile_content
        )
        assert has_user_creation, (
            "Dockerfile must create a non-root user with useradd/adduser"
        )


class TestDockerignore:
    def test_excludes_pycache(self, dockerignore_content):
        assert "__pycache__" in dockerignore_content, (
            ".dockerignore must exclude __pycache__"
        )

    def test_excludes_pyc_files(self, dockerignore_content):
        assert "*.pyc" in dockerignore_content, (
            ".dockerignore must exclude *.pyc files"
        )

    def test_excludes_pytest_cache(self, dockerignore_content):
        assert ".pytest_cache" in dockerignore_content, (
            ".dockerignore must exclude .pytest_cache"
        )

    def test_excludes_tests_directory(self, dockerignore_content):
        assert "tests/" in dockerignore_content or "tests" in dockerignore_content, (
            ".dockerignore must exclude tests/ directory"
        )


class TestDockerfileVirtualEnv:
    def test_uses_virtual_environment(self, dockerfile_content):
        # Should create and use a venv
        has_venv = (
            "venv" in dockerfile_content.lower() or
            "virtualenv" in dockerfile_content.lower() or
            "/opt/" in dockerfile_content
        )
        assert has_venv, (
            "Dockerfile should use a virtual environment for dependency isolation"
        )

    def test_copies_venv_to_runtime_stage(self, dockerfile_content):
        # The runtime stage should copy from the build stage
        assert "--from=" in dockerfile_content.lower() or "COPY --from" in dockerfile_content, (
            "Runtime stage must copy artifacts from build stage using COPY --from"
        )
