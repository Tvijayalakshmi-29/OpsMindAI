"""Synthetic demonstration scenarios for OpsMind AI (clearly tagged as demo data)."""

from typing import List

from app.models.schemas import DemoScenarioInfo

DEMO_SCENARIOS: List[DemoScenarioInfo] = [
    DemoScenarioInfo(
        key="db_timeout_first",
        step_number=1,
        title="[SYNTHETIC DEMO DATA] Incident #1: PostgreSQL Connection Pool Timeout (Cold Start)",
        service_name="checkout-service",
        deployment_version="v2.14.0",
        expected_learning_behavior=(
            "First occurrence with empty/cold memory for this failure signature. "
            "OpsMind AI analyzes the HikariCP timeout, diagnoses likely connection pool exhaustion, "
            "recommends checking pool limits and idle leaks, and prompts the engineer to confirm the fix so Hindsight stores it."
        ),
        suggested_confirmed_resolution=(
            "Increased HikariCP maximumPoolSize from 10 to 30, reduced idleTimeout to 120000ms, "
            "and patched an unclosed SQLAlchemy session in checkout-service/orders_repo.py."
        ),
        logs=(
            "2026-12-17T08:12:04.112Z ERROR [checkout-service] [http-nio-8080-exec-14] "
            "com.zaxxer.hikari.pool.HikariPool - HikariPool-1 - Connection is not available, request timed out after 30001ms.\n"
            "2026-12-17T08:12:04.115Z ERROR [checkout-service] org.postgresql.util.PSQLException: "
            "FATAL: remaining connection slots are reserved for non-replication superuser connections\n"
            "2026-12-17T08:12:04.220Z WARN  [checkout-service] Active connections: 10/10, Idle: 0, Waiting threads: 42\n"
            "2026-12-17T08:12:04.510Z ERROR [api-gateway] POST /api/v1/checkout -> 504 Gateway Timeout (upstream=checkout-service:8080)\n"
            "Deployment: checkout-service v2.14.0 | Region: ap-south-1"
        ),
    ),
    DemoScenarioInfo(
        key="db_timeout_recurring",
        step_number=2,
        title="[SYNTHETIC DEMO DATA] Incident #2: Recurring Connection Timeout (Memory Recall)",
        service_name="checkout-service",
        deployment_version="v2.15.2",
        expected_learning_behavior=(
            "Second occurrence after Incident #1 was confirmed and retained in Hindsight. "
            "OpsMind AI recalls Incident #1 from Hindsight, explains the exact similarities (HikariPool exhaustion + waiting threads), "
            "prioritizes investigating connection pool limits and session leaks first, and cites the historical resolution."
        ),
        suggested_confirmed_resolution=(
            "Confirmed regression in v2.15.2: new webhook worker shared the primary HikariPool. "
            "Applied Incident #1 playbook: isolated worker pool and raised primary pool cap to 40."
        ),
        logs=(
            "2026-12-17T10:44:19.803Z ERROR [checkout-service] [http-nio-8080-exec-29] "
            "com.zaxxer.hikari.pool.HikariPool - HikariPool-1 - Connection is not available, request timed out after 30005ms.\n"
            "2026-12-17T10:44:19.810Z WARN  [checkout-service] Pool stats: total=20, active=20, idle=0, waiting=67\n"
            "2026-12-17T10:44:20.002Z ERROR [checkout-service] CannotAcquireTransactionConnectionException: "
            "Could not open JPA EntityManager for transaction; nested exception is java.sql.SQLTransientConnectionException\n"
            "2026-12-17T10:44:20.120Z ERROR [api-gateway] POST /api/v1/checkout -> 503 Service Unavailable\n"
            "Deployment: checkout-service v2.15.2 | Region: ap-south-1"
        ),
    ),
    DemoScenarioInfo(
        key="db_deadlock_different",
        step_number=3,
        title="[SYNTHETIC DEMO DATA] Incident #3: PostgreSQL Deadlock 40P01 (Nuanced Reasoning)",
        service_name="inventory-service",
        deployment_version="v3.1.0",
        expected_learning_behavior=(
            "A different PostgreSQL failure mode (deadlock SQLSTATE 40P01, NOT connection pool exhaustion). "
            "OpsMind AI retrieves past DB memories from Hindsight, contrasts them against current lock-wait logs, "
            "explicitly avoids blindly repeating the connection-pool fix, and diagnoses inconsistent row-lock ordering."
        ),
        suggested_confirmed_resolution=(
            "Refactored inventory-service batch reservation to sort SKU IDs ascending before SELECT ... FOR UPDATE "
            "and added bounded exponential retry on SQLSTATE 40P01."
        ),
        logs=(
            "2026-12-17T14:05:11.401Z ERROR [inventory-service] [worker-pool-7] "
            "org.postgresql.util.PSQLException: ERROR: deadlock detected\n"
            "  Detail: Process 18422 waits for ShareLock on transaction 9841221; blocked by process 18499.\n"
            "  Process 18499 waits for ShareLock on transaction 9841219; blocked by process 18422.\n"
            "  Hint: See server log for query details.\n"
            "  Where: while updating tuple (142,19) in relation \"inventory_reservations\"\n"
            "2026-12-17T14:05:11.405Z ERROR [inventory-service] SQLState: 40P01 | HikariPool active=6/30 idle=24 waiting=0\n"
            "2026-12-17T14:05:11.512Z ERROR [order-orchestrator] Batch inventory lock failed for order_batch_id=OB-88412\n"
            "Deployment: inventory-service v3.1.0 | Region: ap-south-1"
        ),
    ),
]


def get_demo_scenarios() -> List[DemoScenarioInfo]:
    return DEMO_SCENARIOS


def get_demo_scenario(key: str) -> DemoScenarioInfo:
    for scenario in DEMO_SCENARIOS:
        if scenario.key == key:
            return scenario
    raise KeyError(f"Unknown demo scenario key: {key}")
