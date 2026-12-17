"""Tests for OpsMindAgentWorkflow: tool calling, error handling, malformed JSON, and Before/After comparison."""

import json

import pytest

from app.config import Settings
from app.services.agent_workflow import OpsMindAgentWorkflow
from app.services.groq_client import GroqServiceError, extract_json_object
from app.services.hindsight_service import HindsightMemoryService
from tests.conftest import FakeGroqClient, FakeHindsightSDKClient


def test_extract_json_object_handles_fences_and_think_tags():
    raw = "<think>reasoning here</think>\n```json\n{\"title\": \"DB Error\"}\n```"
    parsed = extract_json_object(raw)
    assert parsed["title"] == "DB Error"


@pytest.mark.asyncio
async def test_tool_call_handles_malformed_and_missing_arguments():
    settings = Settings(groq_api_key="gsk_test_1234567890123456")
    hindsight = HindsightMemoryService(settings, client=FakeHindsightSDKClient())  # type: ignore[arg-type]

    agent_bad = OpsMindAgentWorkflow(
        groq=FakeGroqClient(settings, mode="malformed_tool_args"),  # type: ignore[arg-type]
        hindsight=hindsight,
    )
    out = await agent_bad._execute_tool_call("recall_similar_incidents", "{bad", "logs", [], [])
    data = json.loads(out)
    assert data["tool_error"] is True
    assert data["error_type"] == "malformed_json_arguments"

    out_missing = await agent_bad._execute_tool_call("recall_similar_incidents", "{}", "logs", [], [])
    data_missing = json.loads(out_missing)
    assert data_missing["tool_error"] is True
    assert data_missing["error_type"] == "invalid_tool_arguments"


@pytest.mark.asyncio
async def test_agent_handles_llm_rate_limits_and_malformed_json():
    settings = Settings(groq_api_key="gsk_test_1234567890123456")
    hindsight = HindsightMemoryService(settings, client=FakeHindsightSDKClient())  # type: ignore[arg-type]

    rate_limited_agent = OpsMindAgentWorkflow(
        groq=FakeGroqClient(settings, mode="rate_limit"),  # type: ignore[arg-type]
        hindsight=hindsight,
    )
    with pytest.raises(GroqServiceError):
        await rate_limited_agent.run_incident_pipeline(
            logs="ERROR HikariPool connection timeout",
            service_name="checkout-service",
            deployment_version="v1.0",
        )

    bad_json_agent = OpsMindAgentWorkflow(
        groq=FakeGroqClient(settings, mode="malformed_json"),  # type: ignore[arg-type]
        hindsight=hindsight,
    )
    with pytest.raises(ValueError, match="malformed JSON"):
        await bad_json_agent.run_incident_pipeline(
            logs="ERROR HikariPool connection timeout",
            service_name="checkout-service",
            deployment_version="v1.0",
        )


@pytest.mark.asyncio
async def test_before_after_comparison_shows_memory_difference():
    settings = Settings(groq_api_key="gsk_test_1234567890123456")
    sdk = FakeHindsightSDKClient()
    hindsight = HindsightMemoryService(settings, client=sdk)  # type: ignore[arg-type]
    await hindsight.retain_incident(
        incident_id="INC-PREV-1",
        title="HikariPool Exhaustion",
        service_name="checkout-service",
        deployment_version="v2.14.0",
        error_category="Database Connection Pool Exhaustion",
        severity="critical",
        root_cause="Pool exhaustion",
        recommended_resolution="Increase pool size",
        actual_resolution="Increased maximumPoolSize to 30",
        solution_worked=True,
        engineer_feedback="Worked",
        log_excerpt="HikariPool-1 - Connection is not available",
    )

    agent = OpsMindAgentWorkflow(
        groq=FakeGroqClient(settings),  # type: ignore[arg-type]
        hindsight=hindsight,
    )
    comp = await agent.compare_before_after_memory(
        logs="ERROR HikariPool-1 - Connection is not available after 30005ms",
        service_name="checkout-service",
        deployment_version="v2.15.2",
        local_incident_outcomes=[],
    )
    assert comp.hindsight_connected is True
    assert comp.retrieved_memory_count == 1
    assert comp.without_hindsight.historical_facts == []
    assert len(comp.with_hindsight.historical_facts) > 0
    assert comp.with_hindsight.confidence_score > comp.without_hindsight.confidence_score
