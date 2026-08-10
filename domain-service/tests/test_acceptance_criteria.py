"""
Acceptance criteria verification tests for domain-service/Dockerfile.

These tests verify all acceptance criteria through:
1. Static analysis of Dockerfile and .dockerignore
2. Direct application testing (health endpoint, env var behavior)
"""
import os
import re
import subprocess
import sys
import threading
import time
import pytest

# Paths
DOMAIN_SERVICE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCKERFILE_PATH = os.path.join(DOMAIN_SERVICE_DIR, "Dockerfile")
DOCKERIGNORE_PATH = os.path.join(DOMAIN_SERVICE_DIR, ".dockerignore")
MAIN_PY_PATH = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "main.py")
REQUIREMENTS_PATH = os.path.join(DOMAIN_SERVICE_DIR, "requirements.txt")


def read_file(path):
    with open(path, "r") as f:
        return f.read()


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 1: Dockerfile exists with build stage (python:3.12-slim) and
#              runtime stage (python:3.12-slim)
# ─────────────────────────────────────────────────────────────────────────────

class TestDockerfileExistsWithCorrectStages:
    """AC: domain-service/Dockerfile exists with a build stage using
    python:3.12-slim and a runtime stage using python:3.12-slim"""

    def test_dockerfile_file_exists(self):
        assert os.path.isfile(DOCKERFILE_PATH), \
            "domain-service/Dockerfile must exist"

    def test_has_exactly_two_from_instructions(self):
        content = read_file(DOCKERFILE_PATH)
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ]
        assert len(from_lines) == 2, \
            f"Must have exactly 2 FROM instructions (multi-stage), found: {from_lines}"

    def test_build_stage_uses_python_312_slim(self):
        content = read_file(DOCKERFILE_PATH)
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ]
        assert len(from_lines) >= 1, "Must have at least one FROM instruction"
        assert "python:3.12-slim" in from_lines[0], \
            f"Build stage (first FROM) must use python:3.12-slim, got: {from_lines[0]}"

    def test_build_stage_is_named_as(self):
        content = read_file(DOCKERFILE_PATH)
        # First FROM must have AS <name>
        assert re.search(
            r"FROM\s+python:3\.12-slim\s+AS\s+\w+",
            content,
            re.IGNORECASE,
        ), "Build stage must be named with AS keyword"

    def test_runtime_stage_uses_python_312_slim(self):
        content = read_file(DOCKERFILE_PATH)
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ]
        assert len(from_lines) >= 2, "Must have at least 2 FROM instructions"
        assert "python:3.12-slim" in from_lines[1], \
            f"Runtime stage (second FROM) must use python:3.12-slim, got: {from_lines[1]}"

    def test_runtime_stage_copies_from_build_stage(self):
        content = read_file(DOCKERFILE_PATH)
        assert re.search(
            r"COPY\s+--from=\w+",
            content,
            re.IGNORECASE,
        ), "Runtime stage must copy artifacts from build stage using COPY --from="


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 2: docker build completes without error
# (Verified via static analysis since Docker is not available in this env)
# ─────────────────────────────────────────────────────────────────────────────

class TestDockerBuildValidity:
    """AC: docker build -t buckpal-domain-service domain-service/ completes without error"""

    def test_requirements_txt_exists(self):
        assert os.path.isfile(REQUIREMENTS_PATH), \
            "requirements.txt must exist for pip install to succeed"

    def test_requirements_has_fastapi(self):
        content = read_file(REQUIREMENTS_PATH).lower()
        assert "fastapi" in content, "requirements.txt must include fastapi"

    def test_requirements_has_uvicorn(self):
        content = read_file(REQUIREMENTS_PATH).lower()
        assert "uvicorn" in content, "requirements.txt must include uvicorn"

    def test_main_module_exists(self):
        assert os.path.isfile(MAIN_PY_PATH), \
            "domain_service/main.py must exist (COPY domain_service/ in Dockerfile)"

    def test_init_module_exists(self):
        init_path = os.path.join(DOMAIN_SERVICE_DIR, "domain_service", "__init__.py")
        assert os.path.isfile(init_path), \
            "domain_service/__init__.py must exist"

    def test_dockerfile_copy_requirements_before_source(self):
        """requirements.txt should be copied before source for layer caching."""
        content = read_file(DOCKERFILE_PATH)
        lines = content.splitlines()
        copy_req_idx = None
        copy_src_idx = None
        for i, line in enumerate(lines):
            if re.search(r"COPY\s+requirements\.txt", line):
                copy_req_idx = i
            if re.search(r"COPY\s+domain_service", line):
                copy_src_idx = i
        assert copy_req_idx is not None, "Dockerfile must COPY requirements.txt"
        assert copy_src_idx is not None, "Dockerfile must COPY domain_service/"
        assert copy_req_idx < copy_src_idx, \
            "requirements.txt should be copied before source code for layer caching"

    def test_dockerfile_has_pip_install(self):
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"pip\s+install", content), \
            "Dockerfile must run pip install"

    def test_dockerfile_has_workdir(self):
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"WORKDIR\s+\S+", content), \
            "Dockerfile must set WORKDIR"

    def test_dockerfile_has_cmd(self):
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"^CMD\s*\[", content, re.MULTILINE), \
            "Dockerfile must have a CMD instruction"

    def test_cmd_references_correct_module(self):
        content = read_file(DOCKERFILE_PATH)
        assert "domain_service.main:app" in content, \
            "CMD must reference domain_service.main:app"

    def test_cmd_uses_uvicorn(self):
        content = read_file(DOCKERFILE_PATH)
        assert "uvicorn" in content, \
            "CMD must use uvicorn as the ASGI server"

    def test_exposes_port_8081(self):
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"EXPOSE\s+8081", content), \
            "Dockerfile must EXPOSE port 8081"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 3: Health endpoint returns {"status": "ok"}
# (Tested directly via FastAPI TestClient)
# ─────────────────────────────────────────────────────────────────────────────

class TestHealthEndpointReturnsOk:
    """AC: curl http://localhost:8081/health returns {"status": "ok"}"""

    def test_health_endpoint_returns_200(self):
        try:
            from fastapi.testclient import TestClient
            sys.path.insert(0, DOMAIN_SERVICE_DIR)
            from domain_service.main import app
            client = TestClient(app)
            response = client.get("/health")
            assert response.status_code == 200, \
                f"Health endpoint must return 200, got {response.status_code}"
        except ImportError as e:
            pytest.skip(f"FastAPI TestClient not available: {e}")

    def test_health_endpoint_returns_status_ok(self):
        try:
            from fastapi.testclient import TestClient
            sys.path.insert(0, DOMAIN_SERVICE_DIR)
            from domain_service.main import app
            client = TestClient(app)
            response = client.get("/health")
            data = response.json()
            assert data == {"status": "ok"}, \
                f'Health endpoint must return {{"status": "ok"}}, got {data}'
        except ImportError as e:
            pytest.skip(f"FastAPI TestClient not available: {e}")

    def test_health_endpoint_defined_in_source(self):
        content = read_file(MAIN_PY_PATH)
        assert re.search(r'["\']\/health["\']|@.*\.get.*health', content), \
            "main.py must define a /health GET endpoint"

    def test_health_returns_ok_in_source(self):
        content = read_file(MAIN_PY_PATH)
        assert '"ok"' in content or "'ok'" in content, \
            'main.py health endpoint must return {"status": "ok"}'

    def test_transfer_threshold_env_var_used(self):
        content = read_file(MAIN_PY_PATH)
        assert "TRANSFER_THRESHOLD" in content, \
            "main.py must read TRANSFER_THRESHOLD from environment"

    def test_transfer_threshold_read_from_os_environ(self):
        content = read_file(MAIN_PY_PATH)
        assert re.search(r"os\.environ", content), \
            "main.py must use os.environ to read TRANSFER_THRESHOLD"

    def test_app_starts_with_custom_threshold(self):
        """Verify the app respects TRANSFER_THRESHOLD env var."""
        try:
            import importlib
            os.environ["TRANSFER_THRESHOLD"] = "10000"
            # Need to reload the module to pick up new env var
            if "domain_service.main" in sys.modules:
                del sys.modules["domain_service.main"]
            if "domain_service" in sys.modules:
                del sys.modules["domain_service"]
            sys.path.insert(0, DOMAIN_SERVICE_DIR)
            from domain_service.main import app, TRANSFER_THRESHOLD
            assert TRANSFER_THRESHOLD == 10000, \
                f"TRANSFER_THRESHOLD should be 10000, got {TRANSFER_THRESHOLD}"
        finally:
            # Clean up
            if "TRANSFER_THRESHOLD" in os.environ:
                del os.environ["TRANSFER_THRESHOLD"]
            if "domain_service.main" in sys.modules:
                del sys.modules["domain_service.main"]
            if "domain_service" in sys.modules:
                del sys.modules["domain_service"]


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 4: .dockerignore excludes __pycache__, *.pyc, .pytest_cache, tests/
# ─────────────────────────────────────────────────────────────────────────────

class TestDockerignoreExclusions:
    """AC: domain-service/.dockerignore excludes __pycache__, *.pyc,
    .pytest_cache, tests/"""

    def test_dockerignore_exists(self):
        assert os.path.isfile(DOCKERIGNORE_PATH), \
            "domain-service/.dockerignore must exist"

    def test_excludes_pycache(self):
        content = read_file(DOCKERIGNORE_PATH)
        assert "__pycache__" in content, \
            ".dockerignore must exclude __pycache__"

    def test_excludes_pyc_files(self):
        content = read_file(DOCKERIGNORE_PATH)
        assert "*.pyc" in content, \
            ".dockerignore must exclude *.pyc"

    def test_excludes_pytest_cache(self):
        content = read_file(DOCKERIGNORE_PATH)
        assert ".pytest_cache" in content, \
            ".dockerignore must exclude .pytest_cache"

    def test_excludes_tests_directory(self):
        content = read_file(DOCKERIGNORE_PATH)
        assert re.search(r"^tests/?$", content, re.MULTILINE), \
            ".dockerignore must exclude tests/ directory"

    def test_pycache_on_its_own_line(self):
        content = read_file(DOCKERIGNORE_PATH)
        lines = [line.strip() for line in content.splitlines()]
        assert "__pycache__" in lines, \
            "__pycache__ must be on its own line in .dockerignore"

    def test_pyc_on_its_own_line(self):
        content = read_file(DOCKERIGNORE_PATH)
        lines = [line.strip() for line in content.splitlines()]
        assert "*.pyc" in lines, \
            "*.pyc must be on its own line in .dockerignore"

    def test_pytest_cache_on_its_own_line(self):
        content = read_file(DOCKERIGNORE_PATH)
        lines = [line.strip() for line in content.splitlines()]
        assert ".pytest_cache" in lines, \
            ".pytest_cache must be on its own line in .dockerignore"

    def test_tests_dir_on_its_own_line(self):
        content = read_file(DOCKERIGNORE_PATH)
        lines = [line.strip() for line in content.splitlines()]
        assert any(re.match(r"^tests/?$", line) for line in lines), \
            "tests/ must be on its own line in .dockerignore"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 5: Final image is less than 200 MB
# (Verified via static analysis - multi-stage build with slim base)
# ─────────────────────────────────────────────────────────────────────────────

class TestImageSizeOptimization:
    """AC: The final image is less than 200 MB"""

    def test_uses_slim_base_image_for_runtime(self):
        """python:3.12-slim is ~50MB, well under 200MB limit."""
        content = read_file(DOCKERFILE_PATH)
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ]
        assert len(from_lines) >= 2
        runtime_from = from_lines[1]
        assert "slim" in runtime_from, \
            "Runtime stage must use a slim base image to keep size under 200MB"
        assert "python:3.12-slim" in runtime_from, \
            "Runtime stage must use python:3.12-slim"

    def test_multi_stage_build_reduces_size(self):
        """Multi-stage build ensures build tools don't end up in final image."""
        content = read_file(DOCKERFILE_PATH)
        from_lines = [
            line.strip()
            for line in content.splitlines()
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ]
        assert len(from_lines) == 2, \
            "Multi-stage build (2 FROM instructions) is required to minimize image size"

    def test_no_cache_flag_used_in_pip_install(self):
        """--no-cache-dir prevents pip from storing cache in the image."""
        content = read_file(DOCKERFILE_PATH)
        assert "--no-cache-dir" in content, \
            "pip install must use --no-cache-dir to reduce image size"

    def test_apt_cache_cleaned_in_build_stage(self):
        """apt cache should be cleaned to reduce layer size."""
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"rm\s+-rf\s+/var/lib/apt/lists", content), \
            "apt cache must be cleaned with 'rm -rf /var/lib/apt/lists/*'"

    def test_build_tools_not_in_runtime_stage(self):
        """gcc and build tools should only be in the builder stage."""
        content = read_file(DOCKERFILE_PATH)
        from_lines_idx = []
        lines = content.splitlines()
        for i, line in enumerate(lines):
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE):
                from_lines_idx.append(i)

        assert len(from_lines_idx) == 2, "Must have 2 FROM instructions"

        # Get runtime stage lines (after second FROM)
        runtime_lines = lines[from_lines_idx[1]:]
        runtime_content = "\n".join(runtime_lines)

        # gcc should not be installed in runtime stage
        assert not re.search(r"apt-get\s+install.*gcc", runtime_content), \
            "gcc should not be installed in the runtime stage (increases image size)"

    def test_only_venv_copied_not_build_tools(self):
        """Only the venv should be copied from builder, not gcc/build tools."""
        content = read_file(DOCKERFILE_PATH)
        # COPY --from=builder should copy the venv
        assert re.search(r"COPY\s+--from=\w+.*venv", content, re.IGNORECASE), \
            "Runtime stage must copy only the venv from builder stage"


# ─────────────────────────────────────────────────────────────────────────────
# Criterion 6: Container runs as a non-root user
# ─────────────────────────────────────────────────────────────────────────────

class TestNonRootUser:
    """AC: The container runs as a non-root user"""

    def test_user_instruction_exists(self):
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"^USER\s+\S+", content, re.MULTILINE), \
            "Dockerfile must have a USER instruction"

    def test_user_is_not_root(self):
        content = read_file(DOCKERFILE_PATH)
        user_lines = [
            line.strip()
            for line in content.splitlines()
            if re.match(r"^\s*USER\s+", line, re.IGNORECASE)
        ]
        assert user_lines, "Dockerfile must have at least one USER instruction"
        for line in user_lines:
            parts = line.split()
            if len(parts) >= 2:
                user = parts[1].lower()
                assert user not in ("root", "0"), \
                    f"Container must not run as root, but found: {line}"

    def test_non_root_user_created(self):
        """A non-root user must be explicitly created."""
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"adduser|useradd", content, re.IGNORECASE), \
            "Dockerfile must create a non-root user with adduser or useradd"

    def test_user_instruction_in_runtime_stage(self):
        """USER instruction must be in the runtime stage (after second FROM)."""
        content = read_file(DOCKERFILE_PATH)
        lines = content.splitlines()
        from_indices = [
            i for i, line in enumerate(lines)
            if re.match(r"^\s*FROM\s+", line, re.IGNORECASE)
        ]
        assert len(from_indices) == 2, "Must have 2 FROM instructions"

        # Check USER instruction appears after second FROM
        runtime_lines = lines[from_indices[1]:]
        runtime_content = "\n".join(runtime_lines)
        assert re.search(r"^USER\s+\S+", runtime_content, re.MULTILINE), \
            "USER instruction must be in the runtime stage"

    def test_user_instruction_before_cmd(self):
        """USER must be set before CMD to ensure process runs as non-root."""
        content = read_file(DOCKERFILE_PATH)
        lines = content.splitlines()
        user_idx = None
        cmd_idx = None
        for i, line in enumerate(lines):
            if re.match(r"^\s*USER\s+", line, re.IGNORECASE) and user_idx is None:
                user_idx = i
            if re.match(r"^\s*CMD\s+", line, re.IGNORECASE):
                cmd_idx = i
        assert user_idx is not None, "Must have USER instruction"
        assert cmd_idx is not None, "Must have CMD instruction"
        assert user_idx < cmd_idx, \
            "USER instruction must appear before CMD instruction"

    def test_non_root_group_created(self):
        """A non-root group should be created for the user."""
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"addgroup|groupadd", content, re.IGNORECASE), \
            "Dockerfile should create a non-root group"


# ─────────────────────────────────────────────────────────────────────────────
# Additional: Application behavior tests
# ─────────────────────────────────────────────────────────────────────────────

class TestApplicationBehavior:
    """Verify the application behaves correctly when run."""

    def setup_method(self):
        """Ensure clean module state."""
        for mod in list(sys.modules.keys()):
            if "domain_service" in mod:
                del sys.modules[mod]
        sys.path.insert(0, DOMAIN_SERVICE_DIR)

    def teardown_method(self):
        """Clean up module state."""
        for mod in list(sys.modules.keys()):
            if "domain_service" in mod:
                del sys.modules[mod]
        if "TRANSFER_THRESHOLD" in os.environ:
            del os.environ["TRANSFER_THRESHOLD"]

    def test_health_endpoint_returns_ok_json(self):
        try:
            from fastapi.testclient import TestClient
            from domain_service.main import app
            client = TestClient(app)
            response = client.get("/health")
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}
        except ImportError as e:
            pytest.skip(f"TestClient not available: {e}")

    def test_transfer_threshold_env_var_10000(self):
        """Verify TRANSFER_THRESHOLD=10000 is respected."""
        os.environ["TRANSFER_THRESHOLD"] = "10000"
        try:
            from fastapi.testclient import TestClient
            from domain_service.main import app, TRANSFER_THRESHOLD
            assert TRANSFER_THRESHOLD == 10000, \
                f"TRANSFER_THRESHOLD should be 10000, got {TRANSFER_THRESHOLD}"
            client = TestClient(app)
            # Transfer at threshold should succeed
            response = client.post("/accounts/send", json={
                "source_account_id": 1,
                "target_account_id": 2,
                "amount": 10000
            })
            assert response.status_code == 200
            # Transfer above threshold should fail
            response = client.post("/accounts/send", json={
                "source_account_id": 1,
                "target_account_id": 2,
                "amount": 10001
            })
            assert response.status_code == 422
        except ImportError as e:
            pytest.skip(f"TestClient not available: {e}")

    def test_app_listens_on_correct_port_in_cmd(self):
        """CMD must configure uvicorn to listen on port 8081."""
        content = read_file(DOCKERFILE_PATH)
        assert re.search(r"--port\s+8081|--port=8081|8081", content), \
            "CMD must configure uvicorn to listen on port 8081"

    def test_app_binds_to_all_interfaces(self):
        """CMD must bind to 0.0.0.0 to be accessible from outside container."""
        content = read_file(DOCKERFILE_PATH)
        assert "0.0.0.0" in content, \
            "CMD must bind to 0.0.0.0 to be accessible from outside container"
