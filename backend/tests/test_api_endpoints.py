"""End-to-end FastAPI API endpoint tests (analyze, feedback, recall, chat, analytics, demo, invalid inputs)."""

import pytest


@pytest.mark.asyncio
async def test_health_and_demo_learning_lifecycle(async_client):
    health = await async_client.get("/api/health")
    assert health.status_code == 200
    hdata = health.json()
    assert hdata["database_connected"] is True
    assert hdata["hindsight_connected"] is True

    # 1. Analyze Incident #1 (cold memory)
    step1 = await async_client.post("/api/demo/run/db_timeout_first")
    assert step1.status_code == 200
    inc1 = step1.json()
    assert inc1["is_synthetic_demo"] is True
    assert inc1["hindsight_memory_stored"] is True
    assert len(inc1["similar_incidents"]) == 0

    # 2. Engineer confirms resolution worked -> retained in Hindsight
    fb = await async_client.post(
        f"/api/incidents/{inc1['id']}/feedback",
        json={
            "solution_worked": True,
            "actual_resolution": "Increased HikariCP maximumPoolSize from 10 to 30.",
            "engineer_feedback": "Resolved checkout timeouts immediately.",
            "resolution_time_minutes": 14.0,
        },
    )
    assert fb.status_code == 200
    fb_data = fb.json()
    assert fb_data["resolution_status"] == "resolved"
    assert fb_data["solution_worked"] is True
    assert fb_data["hindsight_memory_stored"] is True

    # 3. Analyze Incident #2 -> recalls Incident #1 from Hindsight!
    step2 = await async_client.post("/api/demo/run/db_timeout_recurring")
    assert step2.status_code == 200
    inc2 = step2.json()
    assert len(inc2["similar_incidents"]) >= 1
    assert len(inc2["historical_facts"]) >= 1

    # 4. Before Memory vs After Memory comparison
    comp = await async_client.post(
        "/api/incidents/compare-memory",
        json={
            "logs": "ERROR HikariPool-1 - Connection is not available after 30005ms",
            "service_name": "checkout-service",
            "deployment_version": "v2.15.2",
        },
    )
    assert comp.status_code == 200
    cdata = comp.json()
    assert cdata["retrieved_memory_count"] >= 1
    assert cdata["without_hindsight"]["historical_facts"] == []
    assert len(cdata["with_hindsight"]["historical_facts"]) >= 1

    # 5. Chat assistant uses Hindsight
    chat = await async_client.post(
        "/api/chat",
        json={"message": "What fixed the previous HikariCP database timeout?"},
    )
    assert chat.status_code == 200
    chat_data = chat.json()
    assert chat_data["hindsight_used"] is True
    assert len(chat_data["recalled_memories"]) >= 1

    # 6. Memory center & Analytics endpoints
    mem = await async_client.get("/api/memory")
    assert mem.status_code == 200
    assert mem.json()["total"] >= 2

    analytics = await async_client.get("/api/analytics/overview")
    assert analytics.status_code == 200
    adata = analytics.json()
    assert adata["total_incidents"] == 2
    assert adata["resolved_incidents"] == 1
    assert adata["recurring_incidents"] == 2


@pytest.mark.asyncio
async def test_invalid_inputs_and_upload_validation(async_client):
    # Blank logs rejected
    bad_req = await async_client.post(
        "/api/incidents/analyze",
        json={"logs": "          ", "service_name": "api"},
    )
    assert bad_req.status_code == 422

    # Unsupported upload extension rejected
    bad_upload = await async_client.post(
        "/api/incidents/upload",
        files={"file": ("script.exe", b"binary-content-here", "application/octet-stream")},
        data={"service_name": "api", "deployment_version": "v1"},
    )
    assert bad_upload.status_code == 400

    # Nonexistent incident ID returns 404
    missing = await async_client.get("/api/incidents/INC-DOES-NOT-EXIST")
    assert missing.status_code == 404
