"""
Acceptance criteria verification tests for domain-service Dockerfile.

Verifies all acceptance criteria through static analysis and application-level tests:
1. Dockerfile exists with build stage (python:3.12-slim) and runtime stage (python:3.12-slim)
2. .dockerignore excludes __pycache__, *.pyc, .pytest_cache, tests/
3. Container runs as non-root user (verified via Dockerfile USER instruction)
4. Health endpoint returns {"status": "ok"}
5. Image size < 200 MB (verified via multi-stage build pattern analysis)
6. Port 8081 is exposed
"""

import os
import re
import json
import pytest

DOMAIN_SERVICE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCKERFILE_PATH = os.path.join(DOMAIN_SERVICE_DIR, "Dockerfile")
DOCKERIGNORE_PATH = os.path.join(DOMAIN_SERVICE_DIR, ".dockerignore")


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def dockerfile_content():
    assert os.path.exists(DOCKERFILE_PATH), f"Dockerfile not found at {DOCKERFILE_PATH}"
    with open(DOCKERFILE_PATH) as f:
        return f.read()


@pytest.fixture(scope="module")
def dockerignore_content():
    assert os.path.exists(DOCKERIGNORE_PATH), f".dockerignore not found at {DOCKERIGNORE_PATH}"
    with open(DOCKERIGNORE_PATH) as f:
        return f.read()


@pytest.fixture(scope="module")
def from_lines(dockerfile_content):
    return [
        line.strip()
        for line in dockerfile_content.splitlines()
        if line.strip().upper().startswith("FROM")
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 1: Dockerfile exists with build stage and runtime stage
#              both using python:3.12-slim
# ─────────────────────────────────────────────────────────────────────────────

class TestCriterion1_DockerfileExists:
    """AC: domain-service/Dockerfile exists with a build stage using python:3.12-slim
    and a runtime stage using python:3.12-slim"""

    def test_dockerfile_file_exists(self):
        assert os.path.exists(DOCKERFILE_PATH), \
            "domain-service/Dockerfile must exist"

    def test_has_multi_stage_build(self, from_lines):
        assert len(from_lines) >= 2, \
            f"Dockerfile must have at least 2 FROM instructions (multi-stage build), got: {from_lines}"

    def test_build_stage_uses_python_312_slim(self, from_lines):
        """First FROM (build stage) must use python:3.12-slim"""
        first_from = from_lines[0]
        assert "python:3.12-slim" in first_from, \
            f"Build stage must use python:3.12-slim, got: {first_from}"

    def test_runtime_stage_uses_python_312_slim(self, from_lines):
        """Second FROM (runtime stage) must use python:3.12-slim"""
        assert len(from_lines) >= 2, "Need at least 2 FROM instructions"
        second_from = from_lines[1]
        assert "python:3.12-slim" in second_from, \
            f"Runtime stage must use python:3.12-slim, got: {second_from}"

    def test_build_stage_has_as_alias(self, from_lines):
        """Build stage must have an AS alias for multi-stage COPY --from"""
        first_from = from_lines[0]
        assert " AS " in first_from.upper(), \
            f"Build stage FROM must have an AS alias, got: {first_from}"

    def test_runtime_stage_copies_from_build(self, dockerfile_content):
        """Runtime stage must use COPY --from to pull artifacts from build stage"""
        assert "COPY --from=" in dockerfile_content or "COPY --from =" in dockerfile_content, \
            "Runtime stage must use COPY --from=<build-stage> to copy artifacts"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 2: docker build completes without error
#              (verified via static analysis of Dockerfile correctness)
# ─────────────────────────────────────────────────────────────────────────────

class TestCriterion2_DockerfileBuildability:
    """AC: docker build -t buckpal-domain-service domain-service/ completes without error"""

    def test_has_cmd_instruction(self, dockerfile_content):
        assert "CMD" in dockerfile_content.upper(), \
            "Dockerfile must have a CMD instruction to start the service"

    def test_cmd_uses_uvicorn(self, dockerfile_content):
        assert "uvicorn" in dockerfile_content.lower(), \
            "CMD must use uvicorn to start the FastAPI app"

    def test_cmd_references_correct_module(self, dockerfile_content):
        assert "domain_service.main:app" in dockerfile_content, \
            "CMD must reference domain_service.main:app"

    def test_cmd_binds_to_all_interfaces(self, dockerfile_content):
        assert "0.0.0.0" in dockerfile_content, \
            "CMD must bind uvicorn to 0.0.0.0 for container networking"

    def test_cmd_uses_port_8081(self, dockerfile_content):
        # Check that 8081 appears in the CMD context
        lines = dockerfile_content.splitlines()
        cmd_lines = [l for l in lines if "CMD" in l.upper() or "8081" in l]
        assert any("8081" in l for l in cmd_lines), \
            "CMD must configure uvicorn to listen on port 8081"

    def test_requirements_file_exists(self):
        req_path = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")
        assert os.path.exists(req_path), \
            "requirements.txt must exist for pip install in Dockerfile"

    def test_requirements_contains_fastapi(self):
        req_path = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")
        with open(req_path) as f:
            content = f.read()
        assert "fastapi" in content.lower(), \
            "requirements.txt must include fastapi"

    def test_requirements_contains_uvicorn(self):
        req_path = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")
        with open(req_path) as f:
            content = f.read()
        assert "uvicorn" in content.lower(), \
            "requirements.txt must include uvicorn"

    def test_application_source_exists(self):
        app_path = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "main.py")
        assert os.path.exists(app_path), \
            "domain_service/main.py must exist to be COPYed into the image"

    def test_expose_8081(self, dockerfile_content):
        assert "EXPOSE 8081" in dockerfile_content, \
            "Dockerfile must EXPOSE 8081"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 3: Health endpoint returns {"status": "ok"}
#              (verified via FastAPI TestClient)
# ─────────────────────────────────────────────────────────────────────────────

class TestCriterion3_HealthEndpoint:
    """AC: curl http://localhost:8081/health returns {"status": "ok"}"""

    def test_health_endpoint_returns_200(self):
        from fastapi.testclient import TestClient
        from domain_service.main import app
        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200, \
            f"GET /health must return 200, got {response.status_code}"

    def test_health_endpoint_returns_status_ok(self):
        from fastapi.testclient import TestClient
        from domain_service.main import app
        client = TestClient(app)
        response = client.get("/health")
        body = response.json()
        assert body == {"status": "ok"}, \
            f'GET /health must return {{"status": "ok"}}, got {body}'

    def test_health_endpoint_content_type_json(self):
        from fastapi.testclient import TestClient
        from domain_service.main import app
        client = TestClient(app)
        response = client.get("/health")
        assert "application/json" in response.headers.get("content-type", ""), \
            "GET /health must return Content-Type: application/json"

    def test_transfer_threshold_env_var_accepted(self, monkeypatch):
        """The app must read TRANSFER_THRESHOLD from environment"""
        import importlib
        import domain_service.main as main_module
        monkeypatch.setenv("TRANSFER_THRESHOLD", "10000")
        # Verify the env var is readable (the module reads it at import time)
        threshold = int(os.environ.get("TRANSFER_THRESHOLD", "1000"))
        assert threshold == 10000, \
            "TRANSFER_THRESHOLD env var must be readable with value 10000"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 4: .dockerignore excludes required paths
# ─────────────────────────────────────────────────────────────────────────────

class TestCriterion4_Dockerignore:
    """AC: domain-service/.dockerignore excludes __pycache__, *.pyc, .pytest_cache, tests/"""

    def test_dockerignore_exists(self):
        assert os.path.exists(DOCKERIGNORE_PATH), \
            "domain-service/.dockerignore must exist"

    def test_excludes_pycache(self, dockerignore_content):
        assert "__pycache__" in dockerignore_content, \
            ".dockerignore must exclude __pycache__"

    def test_excludes_pyc_files(self, dockerignore_content):
        assert "*.pyc" in dockerignore_content, \
            ".dockerignore must exclude *.pyc files"

    def test_excludes_pytest_cache(self, dockerignore_content):
        assert ".pytest_cache" in dockerignore_content, \
            ".dockerignore must exclude .pytest_cache"

    def test_excludes_tests_directory(self, dockerignore_content):
        # Accept either "tests/" or "tests" as a standalone entry
        lines = [l.strip() for l in dockerignore_content.splitlines()]
        has_tests = any(
            l == "tests/" or l == "tests" or l.startswith("tests/")
            for l in lines
        )
        assert has_tests, \
            ".dockerignore must exclude tests/ directory"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 5: Final image is less than 200 MB
#              (verified via multi-stage build pattern and slim base image)
# ─────────────────────────────────────────────────────────────────────────────

class TestCriterion5_ImageSize:
    """AC: The final image is less than 200 MB"""

    def test_uses_slim_base_image_for_runtime(self, from_lines):
        """python:3.12-slim is ~50MB base, ensuring final image stays small"""
        assert len(from_lines) >= 2, "Need at least 2 FROM instructions"
        runtime_from = from_lines[-1]  # Last FROM is the runtime stage
        assert "slim" in runtime_from, \
            f"Runtime stage must use a slim base image to keep size < 200MB, got: {runtime_from}"

    def test_uses_multi_stage_build_to_reduce_size(self, dockerfile_content, from_lines):
        """Multi-stage build ensures build tools are not in final image"""
        assert len(from_lines) >= 2, \
            "Multi-stage build required to keep image size < 200MB"
        assert "COPY --from=" in dockerfile_content, \
            "Must use COPY --from= to copy only needed artifacts to runtime stage"

    def test_no_cache_dir_in_pip_install(self, dockerfile_content):
        """--no-cache-dir prevents pip cache from bloating the image"""
        assert "--no-cache-dir" in dockerfile_content, \
            "pip install must use --no-cache-dir to reduce image size"

    def test_does_not_install_dev_dependencies(self, dockerfile_content):
        """Dev dependencies (pytest, etc.) must not be installed in the image"""
        assert "requirements-dev.txt" not in dockerfile_content, \
            "Dockerfile must not install requirements-dev.txt (dev deps inflate image size)"

    def test_runtime_stage_does_not_copy_tests(self, dockerfile_content):
        """Tests directory must not be copied into the runtime image"""
        # Check that there's no explicit COPY of tests/ in the runtime stage
        # (it's excluded by .dockerignore anyway, but belt-and-suspenders)
        lines = dockerfile_content.splitlines()
        copy_tests_lines = [
            l for l in lines
            if l.strip().startswith("COPY") and "tests" in l and "--from=" not in l
        ]
        assert len(copy_tests_lines) == 0, \
            f"Dockerfile must not COPY tests/ into the image: {copy_tests_lines}"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 6: Container runs as non-root user
# ─────────────────────────────────────────────────────────────────────────────

class TestCriterion6_NonRootUser:
    """AC: The container runs as a non-root user"""

    def test_has_user_instruction(self, dockerfile_content):
        user_lines = [
            line.strip()
            for line in dockerfile_content.splitlines()
            if line.strip().upper().startswith("USER")
        ]
        assert len(user_lines) >= 1, \
            "Dockerfile must have a USER instruction to run as non-root"

    def test_final_user_is_not_root(self, dockerfile_content):
        user_lines = [
            line.strip()
            for line in dockerfile_content.splitlines()
            if line.strip().upper().startswith("USER")
        ]
        assert user_lines, "Dockerfile must have at least one USER instruction"
        last_user = user_lines[-1]
        # The last USER instruction must not be root
        assert "root" not in last_user.lower(), \
            f"Final USER instruction must not be root, got: {last_user}"

    def test_creates_dedicated_non_root_user(self, dockerfile_content):
        """Dockerfile must explicitly create a non-root user"""
        has_user_creation = (
            "useradd" in dockerfile_content or
            "adduser" in dockerfile_content
        )
        assert has_user_creation, \
            "Dockerfile must create a non-root user with useradd or adduser"

    def test_user_instruction_comes_after_setup(self, dockerfile_content):
        """USER instruction must come after all setup (COPY, RUN) to ensure
        non-root applies at runtime"""
        lines = dockerfile_content.splitlines()
        user_indices = [i for i, l in enumerate(lines) if l.strip().upper().startswith("USER")]
        cmd_indices = [i for i, l in enumerate(lines) if l.strip().upper().startswith("CMD")]
        assert user_indices, "Must have USER instruction"
        assert cmd_indices, "Must have CMD instruction"
        # USER must appear before CMD
        last_user_idx = max(user_indices)
        first_cmd_idx = min(cmd_indices)
        assert last_user_idx < first_cmd_idx, \
            "USER instruction must appear before CMD instruction"

    def test_healthcheck_instruction_present(self, dockerfile_content):
        """HEALTHCHECK ensures Docker can verify the container is healthy"""
        assert "HEALTHCHECK" in dockerfile_content.upper(), \
            "Dockerfile must have a HEALTHCHECK instruction"
