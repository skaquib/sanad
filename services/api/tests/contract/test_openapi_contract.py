"""Contract test: the design-first spec (contract/openapi.yaml) and the implementation must agree.

The frontend's TypeScript types are generated from the contract. If the backend drifts
(renames a path, drops an endpoint, changes an operationId), this test fails in CI before
the frontend breaks in production.
"""

from pathlib import Path

import pytest
import yaml

from app.core.config import Settings
from app.main import create_app

CONTRACT = Path(__file__).resolve().parents[4] / "contract" / "openapi.yaml"
METHODS = {"get", "post", "put", "patch", "delete"}


def _operations(spec: dict) -> dict[tuple[str, str], str | None]:
    return {
        (path, method): op.get("operationId")
        for path, item in spec["paths"].items()
        for method, op in item.items()
        if method in METHODS
    }


@pytest.fixture(scope="module")
def contract() -> dict:
    return yaml.safe_load(CONTRACT.read_text())


@pytest.fixture(scope="module")
def implemented() -> dict:
    return create_app(Settings(environment="test", auth_mode="dev")).openapi()


def test_every_contract_operation_is_implemented(contract, implemented):
    missing = set(_operations(contract)) - set(_operations(implemented))
    assert not missing, f"In contract but not implemented: {sorted(missing)}"


def test_no_undocumented_operations(contract, implemented):
    extra = set(_operations(implemented)) - set(_operations(contract))
    assert not extra, f"Implemented but missing from contract: {sorted(extra)}"


def test_operation_ids_match(contract, implemented):
    want, got = _operations(contract), _operations(implemented)
    mismatched = {k: (want[k], got[k]) for k in want if k in got and want[k] != got[k]}
    assert not mismatched, f"operationId mismatch (contract, implemented): {mismatched}"


def test_response_schemas_have_same_required_fields(contract, implemented):
    for name in ["ServiceRequestOut", "ServiceRequestPage", "AnalyticsSummary"]:
        contract_name = name.removesuffix("Out")
        want = set(contract["components"]["schemas"][contract_name]["required"])
        got = set(implemented["components"]["schemas"][name].get("required", []))
        assert want == got, f"{name}: contract={sorted(want)} implemented={sorted(got)}"
