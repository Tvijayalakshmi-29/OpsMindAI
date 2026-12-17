"""Unit and integration tests for HindsightMemoryService (storage, recall, reflect, failures)."""

import pytest

from app.config import Settings
from app.services.hindsight_service import HindsightMemoryService
from tests.conftest import FakeHindsightSDKClient


@pytest.mark.asyncio
async def test_hindsight_retain_and_recall_flow():
    settings = Settings(hindsight_api_url="http://localhost:8888", hindsight_bank_id="test-bank")
    sdk = FakeHindsightSDKClient()
    service = HindsightMemoryService(settings, client=sdk)  # type: ignore[arg-type]

    res = await service.retain_incident(
        incident_id="INC-001",
        title="HikariPool Timeout",
        service_name="checkout-service",
        deployment_version="v2.14.0",
        error_category="Database Connection Pool Exhaustion",
        severity="critical",
        root_cause="Pool exhausted due to unclosed sessions",
        recommended_resolution="Increase maximumPoolSize",
        actual_resolution="Increased pool size from 10 to 30",
        solution_worked=True,
        engineer_feedback="Resolved immediately",
        log_excerpt="HikariPool-1 - Connection is not available gsk_secretkey12345678901234",
    )
    assert res.success is True
    assert res.document_id == "incident-INC-001"
    # Verify secrets were stripped before retaining
    assert "gsk_secretkey12345678901234" not in sdk.retained[0]["content"]

    items, err = await service.recall_similar("HikariPool timeout checkout-service")
    assert err is None
    assert len(items) == 1
    assert "INC-001" in items[0].text

    reflection, ref_err = await service.reflect_lessons("What caused checkout-service timeouts?")
    assert ref_err is None
    assert reflection and "INC-001" in reflection


@pytest.mark.asyncio
async def test_hindsight_never_pretends_success_when_disconnected():
    settings = Settings(hindsight_api_url="http://localhost:8888", hindsight_bank_id="test-bank")
    sdk = FakeHindsightSDKClient(fail_on="retain")
    service = HindsightMemoryService(settings, client=sdk)  # type: ignore[arg-type]

    res = await service.retain_incident(
        incident_id="INC-FAIL",
        title="Test",
        service_name="svc",
        deployment_version="v1",
        error_category="Error",
        severity="high",
        root_cause="Cause",
        recommended_resolution="Step",
        actual_resolution=None,
        solution_worked=None,
        engineer_feedback=None,
        log_excerpt="Some error log",
    )
    assert res.success is False
    assert res.error is not None
    assert "retain timed out" in res.error


@pytest.mark.asyncio
async def test_hindsight_recall_failure_surfaces_error():
    settings = Settings(hindsight_api_url="http://localhost:8888", hindsight_bank_id="test-bank")
    sdk = FakeHindsightSDKClient(fail_on="recall")
    service = HindsightMemoryService(settings, client=sdk)  # type: ignore[arg-type]

    items, err = await service.recall_similar("database timeout")
    assert items == []
    assert err is not None
    assert "recall connection refused" in err
