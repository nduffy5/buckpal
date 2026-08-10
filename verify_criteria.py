"""
Verification script for acceptance criteria:
Scaffold Python service project structure
"""
import os
import subprocess
import sys
import tomllib

REPO_ROOT = "/workspace/a568bbd4-1865-4550-ab86-7e0a59d338cc/worker-0/repo"
DS = os.path.join(REPO_ROOT, "domain-service")

results = {}

# ── Criterion 1: Directory structure ─────────────────────────────────────────
def check_directories():
    checks = {
        "domain-service/ exists": os.path.isdir(DS),
        "domain-service/domain_service/ exists": os.path.isdir(os.path.join(DS, "domain_service")),
        "domain-service/tests/ exists": os.path.isdir(os.path.join(DS, "tests")),
    }
    return checks

# ── Criterion 2: pyproject.toml dependency versions ──────────────────────────
def check_pyproject():
    toml_path = os.path.join(DS, "pyproject.toml")
    if not os.path.isfile(toml_path):
        return {"pyproject.toml exists": False}

    with open(toml_path, "rb") as f:
        data = tomllib.load(f)

    deps = data.get("project", {}).get("dependencies", [])
    dev_deps = data.get("project", {}).get("optional-dependencies", {}).get("dev", [])
    all_deps = deps + dev_deps

    def has_dep(name, version_str):
        for d in all_deps:
            if d.startswith(name):
                # Check version constraint is present
                if version_str in d:
                    return True
        return False

    return {
        "fastapi>=0.111 declared": has_dep("fastapi", "0.111"),
        "uvicorn[standard]>=0.29 declared": has_dep("uvicorn", "0.29"),
        "pydantic>=2.7 declared": has_dep("pydantic", "2.7"),
        "pytest>=8 declared": has_dep("pytest", "8"),
        "httpx>=0.27 declared": has_dep("httpx", "0.27"),
    }

# ── Criterion 3: Required Python files exist ──────────────────────────────────
def check_files():
    return {
        "domain_service/__init__.py exists": os.path.isfile(
            os.path.join(DS, "domain_service", "__init__.py")
        ),
        "domain_service/main.py exists": os.path.isfile(
            os.path.join(DS, "domain_service", "main.py")
        ),
        "tests/__init__.py exists": os.path.isfile(
            os.path.join(DS, "tests", "__init__.py")
        ),
    }

# ── Criterion 4: pip install -e '.[dev]' succeeds ────────────────────────────
def check_pip_install():
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-e", ".[dev]"],
        cwd=DS,
        capture_output=True,
        text=True,
    )
    return {
        "pip install -e '.[dev]' exits 0": result.returncode == 0,
    }

# ── Criterion 5: pytest tests/ exits 0 ───────────────────────────────────────
def check_pytest():
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/", "-v"],
        cwd=DS,
        capture_output=True,
        text=True,
    )
    print("\n--- pytest output ---")
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    return {
        "pytest tests/ exits 0": result.returncode == 0,
    }

# ── Run all checks ────────────────────────────────────────────────────────────
all_checks = {}
all_checks.update(check_directories())
all_checks.update(check_pyproject())
all_checks.update(check_files())
all_checks.update(check_pip_install())
all_checks.update(check_pytest())

print("\n=== Acceptance Criteria Verification ===")
passed = []
failed = []
for criterion, ok in all_checks.items():
    status = "PASS" if ok else "FAIL"
    print(f"  [{status}] {criterion}")
    if ok:
        passed.append(criterion)
    else:
        failed.append(criterion)

print(f"\nTotal: {len(passed)} passed, {len(failed)} failed")
sys.exit(0 if not failed else 1)
