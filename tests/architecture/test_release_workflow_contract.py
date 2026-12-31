"""Contracts shared by release and distribution verification workflows."""

import json
from pathlib import Path
import re
import runpy
import textwrap
import tomllib

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
LOCAL_ACTIONS = ROOT / ".github" / "actions"
RULESETS = ROOT / ".github" / "rulesets"
MAKEFILE = ROOT / "Makefile"
BUILD_DISTRIBUTIONS = "uses: ./.github/actions/build-distributions"
BUILD_DOCS = "uses: ./.github/actions/build-docs"
SETUP_PROJECT = "uses: ./.github/actions/setup-project"
SKIA_SETUP = "uses: ./.github/actions/setup-skia-runtime"
_FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
_USES = re.compile(r"^\s*uses:\s+([^\s@]+)@([^\s#]+)", re.MULTILINE)


def _workflow(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def test_skia_runtime_action_owns_linux_dependencies() -> None:
    action = (LOCAL_ACTIONS / "setup-skia-runtime" / "action.yml").read_text(
        encoding="utf-8"
    )

    assert "using: composite" in action
    for package in ("libegl1", "libexpat1", "libgl1"):
        assert package in action

    for workflow in WORKFLOWS.glob("*.yml"):
        assert "sudo apt-get install" not in workflow.read_text(encoding="utf-8")


def test_all_skia_smoke_workflows_use_shared_runtime_setup() -> None:
    expected_uses = {
        "auto-tag.yml": 1,
        "ci.yml": 2,
        "coverage.yml": 1,
        "publish-test.yml": 1,
        "publish.yml": 1,
    }

    for workflow, count in expected_uses.items():
        assert _workflow(workflow).count(SKIA_SETUP) == count


def test_distribution_preflight_installs_skia_runtime_first() -> None:
    for workflow in ("auto-tag.yml", "ci.yml", "publish-test.yml", "publish.yml"):
        content = _workflow(workflow)
        assert BUILD_DISTRIBUTIONS in content
        assert content.index(SKIA_SETUP) < content.index(BUILD_DISTRIBUTIONS)


def test_distribution_action_owns_the_build_and_verification_pipeline() -> None:
    action = (LOCAL_ACTIONS / "build-distributions" / "action.yml").read_text(
        encoding="utf-8"
    )

    for command in (
        "uv build --clear --no-sources --wheel --sdist",
        "twine check dist/*",
        "make verify-artifacts DIST_DIR=dist",
        "sha256sum dist/*",
    ):
        assert command in action

    expected_uses = {
        "auto-tag.yml": 1,
        "ci.yml": 1,
        "publish-test.yml": 1,
        "publish.yml": 1,
    }
    for workflow, count in expected_uses.items():
        assert _workflow(workflow).count(BUILD_DISTRIBUTIONS) == count

    for workflow in WORKFLOWS.glob("*.yml"):
        content = workflow.read_text(encoding="utf-8")
        assert "uv build " not in content
        assert "make verify-artifacts" not in content


def test_project_and_docs_setup_have_single_owners() -> None:
    setup = (LOCAL_ACTIONS / "setup-project" / "action.yml").read_text(encoding="utf-8")
    docs = (LOCAL_ACTIONS / "build-docs" / "action.yml").read_text(encoding="utf-8")

    assert "astral-sh/setup-uv@" in setup
    for scope in ("all)", "ci)", "docs)", "test)"):
        assert scope in setup
    assert "uv run zensical build --strict" in docs

    for workflow in WORKFLOWS.glob("*.yml"):
        content = workflow.read_text(encoding="utf-8")
        assert "astral-sh/setup-uv@" not in content
        assert "uv sync " not in content
        assert "uv run zensical build --strict" not in content

    assert _workflow("docs.yml").count(BUILD_DOCS) == 1
    assert _workflow("docs-pr-preview.yml").count(BUILD_DOCS) == 1
    assert _workflow("publish.yml").count(BUILD_DOCS) == 1
    assert SETUP_PROJECT in _workflow("coverage.yml")


def test_production_workflows_use_the_entari_loader_smoke() -> None:
    for workflow in WORKFLOWS.glob("*.yml"):
        assert "tests/host" not in workflow.read_text(encoding="utf-8")

    ci = _workflow("ci.yml")
    assert "uv run pytest tests/entari/test_plugin.py -q --no-cov" in ci


def test_runtime_and_distribution_matrices_start_at_python_311() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    ci = _workflow("ci.yml")
    coverage = _workflow("coverage.yml")
    verifier = (ROOT / "scripts" / "verify_distribution.py").read_text(encoding="utf-8")

    assert project["requires-python"] == ">=3.11,<4.0"
    assert "arclet-entari[pydantic]>=0.19.4,<0.20.0" in project["dependencies"]
    assert 'python-version: ["3.11", "3.13", "3.14"]' in ci
    assert 'python-version: ["3.11", "3.12", "3.13", "3.14"]' in ci
    assert 'python-version: ["3.11", "3.12", "3.13", "3.14"]' in coverage
    assert '"3.10"' not in ci
    assert '"3.10"' not in coverage
    assert '">=3.11,<4.0"' in verifier
    assert '"arclet-entari[pydantic]>=0.19.4,<0.20.0"' in verifier


def test_all_dependency_sets_and_lockfile_are_independent_of_nonebot() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = pyproject["project"]
    extras = project["optional-dependencies"]
    requirements = [
        *project["dependencies"],
        *(requirement for group in extras.values() for requirement in group),
        *(
            requirement
            for group in pyproject["dependency-groups"].values()
            for requirement in group
            if isinstance(requirement, str)
        ),
    ]
    assert "htmlkit" not in extras
    assert not [value for value in requirements if "nonebot" in value.lower()]

    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    assert not [
        package["name"]
        for package in lock["package"]
        if package["name"].lower().startswith("nonebot")
    ]


def test_markdown_dependencies_use_the_shared_pymdown_math_extension() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    dependencies = pyproject["project"]["dependencies"]
    for requirement in (
        "anyio>=4.13.0",
        "markdown>=3.11.3",
        "pymdown-extensions>=12.3",
    ):
        assert requirement in dependencies
    assert not any("python-markdown-math" in value for value in dependencies)

    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    assert "python-markdown-math" not in {
        package["name"] for package in lock["package"]
    }


def test_external_actions_are_pinned_to_full_commit_shas() -> None:
    action_files = [*WORKFLOWS.glob("*.yml"), *LOCAL_ACTIONS.glob("*/action.yml")]

    for action_file in action_files:
        for action, revision in _USES.findall(action_file.read_text(encoding="utf-8")):
            assert _FULL_SHA.fullmatch(revision), (
                f"{action_file.relative_to(ROOT)}: {action}@{revision} is not SHA-pinned"
            )


def test_required_check_contexts_remain_stable() -> None:
    ruleset = (RULESETS / "protect-main.json").read_text(encoding="utf-8")

    assert "name: Required Checks" in _workflow("ci.yml")
    assert "name: Coverage Matrix" in _workflow("coverage.yml")
    assert "name: Prek" in _workflow("prek.yml")
    assert "name: Docs Preview" in _workflow("docs-pr-preview.yml")
    assert "name: Entari Compatibility Matrix" in _workflow("entari-compat.yml")
    for context in (
        "Required Checks",
        "Coverage Matrix",
        "Prek",
        "Docs Preview",
        "Entari Compatibility Matrix",
    ):
        assert f'"context": "{context}"' in ruleset


def test_ci_runs_arm_wheel_and_restricts_self_hosted_tests() -> None:
    ci = _workflow("ci.yml")
    wheel = ci.split("  package-wheel-smoke:\n", 1)[1].split("    steps:", 1)[0]
    assert 'python-version: "3.12"\n            arch: arm64' in wheel
    assert "runner: ubuntu-24.04-arm" in wheel
    macos = ci.split("  macos-tests:\n", 1)[1].split("    steps:", 1)[0]
    assert "runs-on: [self-hosted, macOS, ARM64]" in macos
    assert (
        "if: github.event_name == 'workflow_dispatch' && "
        "github.ref == 'refs/heads/main' && inputs.run_macos_tests" in macos
    )


@pytest.mark.parametrize(
    ("requested", "macos", "quality", "passes"),
    [
        (False, "skipped", "success", True),
        (True, "success", "success", True),
        (True, "skipped", "success", False),
        (True, "failure", "success", False),
        (False, "skipped", "failure", False),
        (False, "skipped", "skipped", False),
        (False, "skipped", "cancelled", False),
    ],
)
def test_ci_summary_requires_all_selected_jobs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    requested: bool,
    macos: str,
    quality: str,
    passes: bool,
) -> None:
    ci = _workflow("ci.yml")
    jobs, summary = ci.split("  result:\n", 1)
    needs = re.findall(r"^      - ([a-z-]+)$", summary, re.MULTILINE)
    assert set(needs) == set(
        re.findall(r"^  ([a-z-]+):$", jobs.split("jobs:\n")[1], re.MULTILINE)
    )
    results = dict.fromkeys(needs, "success")
    results.update({"macos-tests": macos, "quality": quality})
    report = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(report))
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("MACOS_REQUESTED", json.dumps(requested))
    monkeypatch.setenv(
        "RESULTS", json.dumps({k: {"result": v} for k, v in results.items()})
    )
    script = tmp_path / "summary.py"
    script.write_text(
        textwrap.dedent(summary.split("run: |\n", 1)[1]), encoding="utf-8"
    )
    if passes:
        runpy.run_path(str(script))
    else:
        with pytest.raises(SystemExit, match="Required checks failed"):
            runpy.run_path(str(script))
    output = report.read_text(encoding="utf-8")
    for job, result in results.items():
        assert f"| {job} | {result} |" in output


def test_entari_compatibility_gates_main_and_release_merges() -> None:
    auto_tag = _workflow("auto-tag.yml")
    ruleset = json.loads((RULESETS / "protect-main.json").read_text(encoding="utf-8"))

    assert (
        "      - Entari Compatibility\n"
        in auto_tag.partition("  workflow_dispatch:")[0]
    )
    assert '"Entari Compatibility:entari-compat.yml"' in auto_tag

    required_checks = next(
        rule["parameters"]["required_status_checks"]
        for rule in ruleset["rules"]
        if rule["type"] == "required_status_checks"
    )
    assert "Entari Compatibility Matrix" in {
        check["context"] for check in required_checks
    }


def test_browser_compatibility_uses_project_local_browser_and_rejects_skips() -> None:
    workflow = _workflow("entari-compat.yml")
    browser_job = workflow.split("  browser-integration:\n", 1)[1].split(
        "  result:\n", 1
    )[0]
    project_browser_path = "${{ github.workspace }}/.artifacts/playwright-browsers"

    assert "PLAYWRIGHT_BROWSERS_PATH: ${{ runner.temp }}" not in browser_job
    assert f"PLAYWRIGHT_BROWSERS_PATH: {project_browser_path}" in browser_job
    assert "uv run playwright install --with-deps chromium" in browser_job
    assert "Verify project-local Chromium" in browser_job
    assert (
        "uv run pytest tests/adapters/playwright/test_browser_integration.py"
        in browser_job
    )
    assert 'HTMLRENDER_REQUIRE_BROWSER: "1"' in browser_job
    assert "--junitxml=" in browser_job
    for result_contract in (
        'tests = int(suite.attrib["tests"])',
        'skipped = int(suite.attrib["skipped"])',
        "assert tests > 0",
        "assert skipped == 0",
    ):
        assert result_contract in browser_job


def test_strict_browser_mode_rejects_ci_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HTMLRENDER_TEST_PROFILE", "ci")
    monkeypatch.setenv("HTMLRENDER_REQUIRE_BROWSER", "1")
    conftest = runpy.run_path(str(ROOT / "tests" / "conftest.py"))

    with pytest.raises(
        pytest.UsageError,
        match="requires HTMLRENDER_TEST_PROFILE=local",
    ):
        conftest["pytest_configure"](object())


def test_local_and_remote_coverage_gates_share_the_release_threshold() -> None:
    makefile = MAKEFILE.read_text(encoding="utf-8")
    coverage = _workflow("coverage.yml")

    assert "COVERAGE_FAIL_UNDER ?= 90" in makefile
    assert "--cov-fail-under=$(COVERAGE_FAIL_UNDER)" in makefile
    assert "--cov-fail-under=90" in coverage


def test_pre_tag_recovery_preserves_release_gates() -> None:
    workflow = _workflow("auto-tag.yml")
    docs_trigger = _workflow("docs.yml").partition("permissions:")[0]

    assert "workflow_dispatch:" in workflow
    assert "source_sha:" in workflow
    assert '"${SOURCE_SHA}" != "${MASTER_SHA}"' in workflow
    assert "Tag ${TAG} already exists; recover with Publish instead." in workflow
    assert "paths:" not in docs_trigger
    for required in (
        "CI:ci.yml",
        "Coverage:coverage.yml",
        "Docs:docs.yml",
        "Prek:prek.yml",
    ):
        assert required in workflow


def test_publish_workflow_is_verified_before_tag_creation() -> None:
    auto_tag = _workflow("auto-tag.yml")
    publish = _workflow("publish.yml")
    publish_test = _workflow("publish-test.yml")

    assert "run-name: Publish ${{ inputs.release_tag }}" in publish
    assert "run-name: TestPyPI from ${{ github.ref_name }}" in publish_test
    assert "actions/workflows/publish.yml" in auto_tag
    assert auto_tag.index("Verify publish workflow is dispatchable") < auto_tag.index(
        "Create and push the tag"
    )
    assert "existing_runs=$(publish_run_count)" in auto_tag
