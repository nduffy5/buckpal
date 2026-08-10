"""
TDD tests for the domain-service Dockerfile and .dockerignore.

These tests validate the structure and content of the Dockerfile
and .dockerignore without requiring Docker to be installed.
"""
import os
import re
import pytest

# tests/ lives inside domain-service/, so go up one level to reach domain-service/
DOMAIN_SERVICE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCKERFILE_PATH = os.path.join(DOMAIN_SERVICE_DIR, "Dockerfile")
DOCKERIGNORE_PATH = os.path.join(DOMAIN_SERVICE_DIR, ".dockerignore")


def read_dockerfile():
    with open(DOCKERFILE_PATH, "r") as f:
        return f.read()


def read_dockerignore():
    with open(DOCKERIGNORE_PATH, "r") as f:
        return f.read()


# ── Dockerfile existence ──────────────────────────────────────────────────────

class TestDockerfileExists:
    def test_dockerfile_exists(self):
        assert os.path.isfile(DOCKERFILE_PATH), "domain-service/Dockerfile must exist"

    def test_dockerignore_exists(self):
        assert os.path.isfile(DOCKERIGNORE_PATH), "domain-service/.dockerignore must exist"


# ── Build stage ───────────────────────────────────────────────────────────────

class TestBuildStage:
    def test_build_stage_uses_python_312_slim(self):
        content = read_dockerfile()
        # Must have a FROM python:3.12-slim as <name> (first stage)
        assert re.search(
            r"FROM\s+python:3\.12-slim\s+AS\s+\w+",
            content,
            re.IGNORECASE,
        ), "Build stage must use python:3.12-slim"

    def test_build_stage_creates_virtualenv(self):
        content = read_dockerfile()
        assert "venv" in content.lower(), "Build stage must create a virtual environment"

    def test_build_stage_installs_dependencies(self):
        content = read_dockerfile()
        assert re.search(
            r"pip\s+install",
            content,
        ), "Build stage must run pip install"

    def test_two_from_instructions(self):
        content = read_dockerfile()
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if line.strip().upper().startswith("FROM")
        ]
        assert len(from_lines) == 2, (
            f"Dockerfile must have exactly 2 FROM instructions (multi-stage build), "
            f"found: {from_lines}"
        )


# ── Runtime stage ─────────────────────────────────────────────────────────────

class TestRuntimeStage:
    def test_runtime_stage_uses_python_312_slim(self):
        content = read_dockerfile()
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if line.strip().upper().startswith("FROM")
        ]
        # Second FROM must also be python:3.12-slim
        assert any(
            "python:3.12-slim" in line for line in from_lines[1:]
        ), "Runtime stage must use python:3.12-slim"

    def test_runtime_stage_copies_venv(self):
        content = read_dockerfile()
        # COPY --from=<build_stage> ... venv
        assert re.search(
            r"COPY\s+--from=\w+",
            content,
            re.IGNORECASE,
        ), "Runtime stage must copy artifacts from build stage"

    def test_exposes_port_8081(self):
        content = read_dockerfile()
        assert re.search(
            r"EXPOSE\s+8081",
            content,
        ), "Dockerfile must EXPOSE port 8081"

    def test_cmd_uses_uvicorn_on_port_8081(self):
        content = read_dockerfile()
        assert re.search(
            r'CMD\s*\[.*uvicorn.*domain_service\.main:app.*8081.*\]',
            content,
            re.DOTALL,
        ), 'CMD must run uvicorn domain_service.main:app on port 8081'

    def test_cmd_binds_to_all_interfaces(self):
        content = read_dockerfile()
        assert "0.0.0.0" in content, "CMD must bind to 0.0.0.0"

    def test_has_healthcheck(self):
        content = read_dockerfile()
        assert re.search(
            r"HEALTHCHECK",
            content,
            re.IGNORECASE,
        ), "Dockerfile must include a HEALTHCHECK instruction"

    def test_healthcheck_points_to_health_endpoint(self):
        content = read_dockerfile()
        assert re.search(
            r"HEALTHCHECK.*health",
            content,
            re.IGNORECASE | re.DOTALL,
        ), "HEALTHCHECK must point to /health endpoint"

    def test_non_root_user(self):
        content = read_dockerfile()
        assert re.search(
            r"USER\s+\w+",
            content,
        ), "Dockerfile must switch to a non-root USER"

    def test_non_root_user_is_not_root(self):
        content = read_dockerfile()
        user_lines = [
            line.strip()
            for line in content.splitlines()
            if line.strip().upper().startswith("USER")
        ]
        assert user_lines, "Dockerfile must have at least one USER instruction"
        # None of the USER instructions should be 'root' or '0'
        for line in user_lines:
            parts = line.split()
            if len(parts) >= 2:
                assert parts[1].lower() not in ("root", "0"), (
                    f"Container must not run as root, but found: {line}"
                )

    def test_transfer_threshold_env_documented(self):
        content = read_dockerfile()
        # ENV or ARG for TRANSFER_THRESHOLD, or at minimum it's referenced
        assert re.search(
            r"TRANSFER_THRESHOLD",
            content,
        ), "Dockerfile must reference TRANSFER_THRESHOLD environment variable"


# ── .dockerignore ─────────────────────────────────────────────────────────────

class TestDockerignore:
    def test_excludes_pycache(self):
        content = read_dockerignore()
        assert "__pycache__" in content, ".dockerignore must exclude __pycache__"

    def test_excludes_pyc_files(self):
        content = read_dockerignore()
        assert "*.pyc" in content, ".dockerignore must exclude *.pyc"

    def test_excludes_pytest_cache(self):
        content = read_dockerignore()
        assert ".pytest_cache" in content, ".dockerignore must exclude .pytest_cache"

    def test_excludes_tests_directory(self):
        content = read_dockerignore()
        assert re.search(r"tests/?", content), ".dockerignore must exclude tests/"


# ── Application source files ──────────────────────────────────────────────────

class TestApplicationSource:
    def test_main_module_exists(self):
        main_path = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "main.py")
        assert os.path.isfile(main_path), "domain_service/main.py must exist"

    def test_requirements_file_exists(self):
        req_path = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")
        assert os.path.isfile(req_path), "domain-service/requirements.txt must exist"

    def test_requirements_includes_fastapi(self):
        req_path = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")
        with open(req_path) as f:
            content = f.read().lower()
        assert "fastapi" in content, "requirements.txt must include fastapi"

    def test_requirements_includes_uvicorn(self):
        req_path = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")
        with open(req_path) as f:
            content = f.read().lower()
        assert "uvicorn" in content, "requirements.txt must include uvicorn"

    def test_health_endpoint_defined(self):
        main_path = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "main.py")
        with open(main_path) as f:
            content = f.read()
        assert re.search(
            r'["\']\/health["\']|@.*\.get.*health',
            content,
        ), "main.py must define a /health endpoint"

    def test_health_endpoint_returns_ok(self):
        main_path = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "main.py")
        with open(main_path) as f:
            content = f.read()
        assert '"ok"' in content or "'ok'" in content, (
            'main.py health endpoint must return {"status": "ok"}'
        )

    def test_transfer_threshold_read_from_env(self):
        main_path = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "main.py")
        with open(main_path) as f:
            content = f.read()
        assert "TRANSFER_THRESHOLD" in content, (
            "main.py must read TRANSFER_THRESHOLD from environment"
        )
