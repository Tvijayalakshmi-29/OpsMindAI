"""OpsMind AI Incident Response Agent with Groq structured tool calling and Hindsight memory."""

import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field, ValidationError

from app.models.schemas import (
    IncidentAnalysisPayload,
    MemoryComparisonResponse,
    MemoryComparisonSide,
    RecalledMemoryItem,
    RecommendedStep,
)
from app.services.groq_client import GroqClientWrapper, extract_json_object
from app.services.hindsight_service import HindsightMemoryService
from app.services.sanitizer import requires_human_approval, sanitize_logs

logger = logging.getLogger("opsmind.agent")


# --- Structured Tool Argument Schemas ---


class AnalyzeIncidentArgs(BaseModel):
    logs: str = Field(..., min_length=5)


class RecallSimilarArgs(BaseModel):
    incident_summary: str = Field(..., min_length=3)
    service_name: str = Field(default="unknown-service")


class IdentifyRootCauseArgs(BaseModel):
    logs: str = Field(..., min_length=5)
    memory_context: str = Field(default="")


class RecommendResolutionArgs(BaseModel):
    incident_summary: str = Field(..., min_length=3)
    root_cause: str = Field(..., min_length=3)
    memory_context: str = Field(default="")


class RetrieveLessonsArgs(BaseModel):
    query: str = Field(..., min_length=2)


AGENT_TOOLS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "analyze_incident",
            "description": "Parse raw sanitized incident logs to extract error signatures, affected components, and timestamps.",
            "parameters": {
                "type": "object",
                "properties": {
                    "logs": {"type": "string", "description": "Sanitized application or server error logs."}
                },
                "required": ["logs"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_similar_incidents",
            "description": "Search Hindsight persistent memory for similar historical incidents and past resolutions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "incident_summary": {
                        "type": "string",
                        "description": "Concise query describing the error signature, exception, and service.",
                    },
                    "service_name": {"type": "string", "description": "Service experiencing the incident."},
                },
                "required": ["incident_summary"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "identify_root_cause",
            "description": "Correlate current log evidence with recalled Hindsight memories to isolate the root cause.",
            "parameters": {
                "type": "object",
                "properties": {
                    "logs": {"type": "string"},
                    "memory_context": {"type": "string"},
                },
                "required": ["logs"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recommend_resolution",
            "description": "Formulate safe, prioritized troubleshooting steps informed by past successful and failed fixes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "incident_summary": {"type": "string"},
                    "root_cause": {"type": "string"},
                    "memory_context": {"type": "string"},
                },
                "required": ["incident_summary", "root_cause"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "retrieve_historical_lessons",
            "description": "Synthesize broader engineering lessons across historical incidents from Hindsight reflect.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Lesson or pattern query to ask Hindsight."}
                },
                "required": ["query"],
            },
        },
    },
]


class OpsMindAgentWorkflow:
    """Orchestrates the 7 required agent capabilities with Groq tool calling + Hindsight memory."""

    def __init__(self, groq: GroqClientWrapper, hindsight: HindsightMemoryService):
        self.groq = groq
        self.hindsight = hindsight

    # --- 7 Explicit Agent Capabilities ---

    async def analyze_incident(self, logs: str) -> Dict[str, Any]:
        clean = sanitize_logs(logs)
        lines = [ln for ln in clean.sanitized_text.splitlines() if ln.strip()]
        error_lines = [ln for ln in lines if any(k in ln.upper() for k in ("ERROR", "FATAL", "EXCEPTION", "WARN"))]
        return {
            "line_count": len(lines),
            "error_line_count": len(error_lines),
            "key_error_lines": error_lines[:8] or lines[:5],
            "redactions_applied": clean.redactions_count,
        }

    async def recall_similar_incidents(
        self, incident_summary: str
    ) -> tuple[List[RecalledMemoryItem], Optional[str]]:
        return await self.hindsight.recall_similar(incident_summary, budget="mid")

    async def identify_root_cause(self, logs: str, memories: List[RecalledMemoryItem]) -> Dict[str, Any]:
        return {
            "log_evidence_lines": len(logs.splitlines()),
            "historical_memories_available": len(memories),
            "guidance": (
                "Compare current stack traces/metrics directly against retrieved historical facts. "
                "Do not repeat a historical fix if the current failure mechanism differs (e.g., deadlock vs pool exhaustion)."
            ),
        }

    async def recommend_resolution(
        self, incident_summary: str, memories: List[RecalledMemoryItem]
    ) -> Dict[str, Any]:
        confirmed_fixes = [m.text for m in memories if "SUCCEEDED" in m.text or "Worked" in m.text]
        failed_fixes = [m.text for m in memories if "FAILED" in m.text]
        return {
            "incident_summary": incident_summary,
            "confirmed_historical_fixes": confirmed_fixes[:5],
            "failed_historical_fixes": failed_fixes[:5],
            "safety_rule": "Never auto-execute destructive commands; mark all remediations requires_human_approval=true.",
        }

    async def save_incident_memory(self, **kwargs: Any) -> Any:
        return await self.hindsight.retain_incident(**kwargs)

    async def update_resolution_feedback(self, **kwargs: Any) -> Any:
        return await self.hindsight.retain_incident(**kwargs)

    async def retrieve_historical_lessons(self, query: str) -> tuple[Optional[str], Optional[str]]:
        return await self.hindsight.reflect_lessons(query, budget="mid")

    # --- Tool Call Dispatcher with Strict Validation ---

    async def _execute_tool_call(
        self,
        name: str,
        raw_arguments: str,
        sanitized_logs: str,
        recalled_memories: List[RecalledMemoryItem],
        hindsight_errors: List[str],
    ) -> str:
        try:
            parsed_args = json.loads(raw_arguments) if raw_arguments else {}
            if not isinstance(parsed_args, dict):
                raise ValueError("Tool arguments must decode to a JSON object.")
        except Exception as exc:
            return json.dumps(
                {
                    "tool_error": True,
                    "error_type": "malformed_json_arguments",
                    "message": f"Invalid JSON arguments for tool '{name}': {exc}",
                }
            )

        try:
            if name == "analyze_incident":
                args = AnalyzeIncidentArgs(**parsed_args)
                result = await self.analyze_incident(args.logs or sanitized_logs)
                return json.dumps(result)

            if name == "recall_similar_incidents":
                args = RecallSimilarArgs(**parsed_args)
                query = f"{args.service_name}: {args.incident_summary}"
                items, err = await self.recall_similar_incidents(query)
                if err:
                    hindsight_errors.append(err)
                # Merge unique items into shared recalled list
                seen = {m.text for m in recalled_memories}
                for item in items:
                    if item.text not in seen:
                        recalled_memories.append(item)
                        seen.add(item.text)
                return json.dumps(
                    {
                        "hindsight_connected": err is None,
                        "error": err,
                        "count": len(items),
                        "memories": [m.model_dump() for m in items],
                    }
                )

            if name == "identify_root_cause":
                args = IdentifyRootCauseArgs(**parsed_args)
                result = await self.identify_root_cause(args.logs, recalled_memories)
                return json.dumps(result)

            if name == "recommend_resolution":
                args = RecommendResolutionArgs(**parsed_args)
                result = await self.recommend_resolution(args.incident_summary, recalled_memories)
                return json.dumps(result)

            if name == "retrieve_historical_lessons":
                args = RetrieveLessonsArgs(**parsed_args)
                answer, err = await self.retrieve_historical_lessons(args.query)
                if err:
                    hindsight_errors.append(err)
                return json.dumps({"hindsight_connected": err is None, "error": err, "lessons": answer})

            return json.dumps(
                {
                    "tool_error": True,
                    "error_type": "unknown_tool",
                    "message": f"Tool '{name}' is not registered in OpsMind AI.",
                }
            )

        except ValidationError as exc:
            return json.dumps(
                {
                    "tool_error": True,
                    "error_type": "invalid_tool_arguments",
                    "message": f"Validation error for tool '{name}': {exc}",
                }
            )
        except Exception as exc:
            logger.exception("Tool execution failure for %s: %s", name, exc)
            return json.dumps(
                {
                    "tool_error": True,
                    "error_type": "tool_execution_error",
                    "message": str(exc),
                }
            )

    def _build_structured_prompt(
        self,
        *,
        logs: str,
        service_name: str,
        deployment_version: str,
        recalled_memories: List[RecalledMemoryItem],
        include_memories: bool,
    ) -> str:
        memory_block = "NONE (Stateless analysis — Hindsight memory intentionally excluded)."
        if include_memories:
            if recalled_memories:
                memory_block = "\n".join(
                    f"- [{m.memory_type}] {m.text}" for m in recalled_memories[:8]
                )
            else:
                memory_block = "No similar historical incidents found in Hindsight."

        return f"""Analyze the following production incident and return ONLY a single valid JSON object matching this exact schema:
{{
  "title": "concise incident title",
  "error_category": "e.g. Database Connection Pool Exhaustion | Database Deadlock | Network Timeout | OOM | Auth Error",
  "severity": "critical | high | medium | low",
  "ai_diagnosis": "clear technical diagnosis referencing log evidence",
  "root_cause": "most probable root cause",
  "confidence_score": 0-100,
  "confidence_explanation": "why this confidence level is justified (cite log signals and whether Hindsight history matched or differed)",
  "recommended_steps": [
    {{
      "step": "actionable engineering step",
      "rationale": "why this step helps",
      "requires_human_approval": true,
      "command_hint": "optional read-only diagnostic command or config hint (never execute)"
    }}
  ],
  "historical_facts": ["only facts directly retrieved from Hindsight memories above; empty list if none"],
  "new_hypotheses": ["new hypotheses inferred from the current logs"]
}}

CRITICAL RULES:
1. Clearly distinguish Retrieved Historical Facts from New AI Hypotheses. Never invent past incidents not present in the Hindsight Memories block.
2. If historical memories describe a DIFFERENT root cause (e.g., past incident was connection pool exhaustion, but current logs show SQLSTATE 40P01 deadlock with healthy idle connections), explicitly explain why the previous fix does NOT apply instead of blindly repeating it.
3. Never suggest auto-executing destructive commands; all remediation steps must have requires_human_approval=true.

Service: {service_name}
Deployment Version: {deployment_version}

Hindsight Historical Memories:
{memory_block}

Sanitized Current Error Logs:
{logs[:6000]}
"""

    def _validate_analysis_payload(
        self, raw_dict: Dict[str, Any], fallback_title: str
    ) -> IncidentAnalysisPayload:
        # Normalize common LLM schema quirks cleanly
        severity = str(raw_dict.get("severity", "medium")).lower().strip()
        if severity not in {"critical", "high", "medium", "low"}:
            severity = "medium"

        steps_raw = raw_dict.get("recommended_steps") or []
        normalized_steps: List[RecommendedStep] = []
        for item in steps_raw:
            if isinstance(item, str):
                normalized_steps.append(
                    RecommendedStep(
                        step=item,
                        rationale="",
                        requires_human_approval=requires_human_approval(item),
                    )
                )
            elif isinstance(item, dict) and item.get("step"):
                step_text = str(item["step"])
                normalized_steps.append(
                    RecommendedStep(
                        step=step_text,
                        rationale=str(item.get("rationale") or ""),
                        requires_human_approval=bool(
                            item.get("requires_human_approval", requires_human_approval(step_text))
                        ),
                        command_hint=item.get("command_hint"),
                    )
                )

        if not normalized_steps:
            normalized_steps.append(
                RecommendedStep(
                    step="Inspect service logs, recent deployment diffs, and resource saturation metrics.",
                    rationale="Baseline triage when structured steps were omitted.",
                    requires_human_approval=True,
                )
            )

        confidence = raw_dict.get("confidence_score", 65)
        try:
            confidence_int = max(0, min(100, int(confidence)))
        except (TypeError, ValueError):
            confidence_int = 65

        return IncidentAnalysisPayload(
            title=str(raw_dict.get("title") or fallback_title)[:250],
            error_category=str(raw_dict.get("error_category") or "Application Error")[:100],
            severity=severity,  # type: ignore[arg-type]
            ai_diagnosis=str(raw_dict.get("ai_diagnosis") or "Diagnosis unavailable."),
            root_cause=str(raw_dict.get("root_cause") or "Root cause requires manual investigation."),
            confidence_score=confidence_int,
            confidence_explanation=str(raw_dict.get("confidence_explanation") or ""),
            recommended_steps=normalized_steps,
            historical_facts=[str(x) for x in (raw_dict.get("historical_facts") or [])],
            new_hypotheses=[str(x) for x in (raw_dict.get("new_hypotheses") or [])],
        )

    async def _run_structured_analysis(
        self,
        *,
        logs: str,
        service_name: str,
        deployment_version: str,
        recalled_memories: List[RecalledMemoryItem],
        include_memories: bool,
        fallback_title: str,
    ) -> Tuple[IncidentAnalysisPayload, str]:
        prompt = self._build_structured_prompt(
            logs=logs,
            service_name=service_name,
            deployment_version=deployment_version,
            recalled_memories=recalled_memories,
            include_memories=include_memories,
        )
        messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are OpsMind AI, a senior SRE and incident response agent. "
                    "Respond strictly with valid JSON matching the requested schema."
                ),
            },
            {"role": "user", "content": prompt},
        ]

        last_parse_error: Optional[Exception] = None
        for attempt in range(2):
            resp, model_used = await self.groq.chat_completion(
                messages=messages,
                temperature=0.15,
                max_tokens=4096,
                response_format={"type": "json_object"} if attempt == 0 else None,
            )
            content = resp.choices[0].message.content or ""
            try:
                parsed = extract_json_object(content)
                payload = self._validate_analysis_payload(parsed, fallback_title)
                return payload, model_used
            except Exception as exc:
                last_parse_error = exc
                logger.warning("Malformed JSON from Groq (attempt %d): %s", attempt + 1, exc)
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": f"Your previous response was not valid JSON ({exc}). Return ONLY valid JSON.",
                    }
                )

        raise ValueError(f"Groq returned malformed JSON after retries: {last_parse_error}")

    async def run_incident_pipeline(
        self,
        *,
        logs: str,
        service_name: str,
        deployment_version: str,
        custom_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Full self-learning pipeline: sanitize -> Hindsight recall + Groq tool loop -> structured diagnosis."""
        sanitized = sanitize_logs(logs)
        recalled_memories: List[RecalledMemoryItem] = []
        hindsight_errors: List[str] = []
        tool_trace: List[Dict[str, Any]] = []

        # Step 1: Deterministic pre-recall from Hindsight so memory is always consulted even if LLM skips a tool
        initial_query = f"{service_name} {deployment_version}: {sanitized.sanitized_text[:700]}"
        initial_memories, recall_err = await self.recall_similar_incidents(initial_query)
        if recall_err:
            hindsight_errors.append(recall_err)
        recalled_memories.extend(initial_memories)
        tool_trace.append(
            {
                "tool": "recall_similar_incidents (pre-flight)",
                "recalled_count": len(initial_memories),
                "hindsight_error": recall_err,
            }
        )

        # Step 2: Structured Groq tool-calling loop
        tool_messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    "You are OpsMind AI, a self-learning incident response agent. "
                    "Use the provided tools to inspect logs, recall Hindsight historical incidents, "
                    "identify root causes, and check historical lessons before summarizing."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Investigate incident on service={service_name} (deployment={deployment_version}).\n"
                    f"Pre-flight Hindsight recall returned {len(initial_memories)} item(s).\n"
                    f"Logs:\n{sanitized.sanitized_text[:3000]}"
                ),
            },
        ]

        model_used = self.groq.settings.groq_primary_model
        for _ in range(3):
            try:
                resp, model_used = await self.groq.chat_completion(
                    messages=tool_messages,
                    tools=AGENT_TOOLS,
                    tool_choice="auto",
                    temperature=0.1,
                    max_tokens=2048,
                )
            except Exception as exc:
                # If tool-calling fails cleanly on a provider quirk, log and proceed to structured synthesis
                logger.warning("Tool-calling step encountered error, proceeding to synthesis: %s", exc)
                tool_trace.append({"tool": "tool_loop", "warning": str(exc)})
                break

            msg = resp.choices[0].message
            tool_calls = getattr(msg, "tool_calls", None)
            if not tool_calls:
                break

            tool_messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )

            for tc in tool_calls:
                tool_output = await self._execute_tool_call(
                    tc.function.name,
                    tc.function.arguments,
                    sanitized.sanitized_text,
                    recalled_memories,
                    hindsight_errors,
                )
                tool_trace.append({"tool": tc.function.name, "status": "executed"})
                tool_messages.append(
                    {
                        "tool_call_id": tc.id,
                        "role": "tool",
                        "name": tc.function.name,
                        "content": tool_output,
                    }
                )

        # Step 3: Final validated structured analysis grounded in sanitized logs + recalled memories
        fallback_title = custom_title or f"{service_name} Incident"
        payload, final_model = await self._run_structured_analysis(
            logs=sanitized.sanitized_text,
            service_name=service_name,
            deployment_version=deployment_version,
            recalled_memories=recalled_memories,
            include_memories=True,
            fallback_title=fallback_title,
        )
        if custom_title:
            payload.title = custom_title

        return {
            "sanitized_logs": sanitized.sanitized_text,
            "redactions_applied": sanitized.redactions_count,
            "payload": payload,
            "recalled_memories": recalled_memories,
            "hindsight_error": "; ".join(dict.fromkeys(hindsight_errors)) if hindsight_errors else None,
            "model_used": final_model or model_used,
            "tool_trace": tool_trace,
        }

    async def compare_before_after_memory(
        self,
        *,
        logs: str,
        service_name: str,
        deployment_version: str,
        local_incident_outcomes: List[Dict[str, Any]],
    ) -> MemoryComparisonResponse:
        """Judges' Feature: compare Stateless LLM (no Hindsight) vs. Hindsight-Augmented LLM."""
        sanitized = sanitize_logs(logs)

        # Path 1: WITHOUT Hindsight
        without_payload, without_model = await self._run_structured_analysis(
            logs=sanitized.sanitized_text,
            service_name=service_name,
            deployment_version=deployment_version,
            recalled_memories=[],
            include_memories=False,
            fallback_title=f"{service_name} Incident (Without Memory)",
        )

        # Path 2: WITH Hindsight
        query = f"{service_name} {deployment_version}: {sanitized.sanitized_text[:700]}"
        recalled, recall_err = await self.recall_similar_incidents(query)
        hindsight_connected = recall_err is None

        with_payload, with_model = await self._run_structured_analysis(
            logs=sanitized.sanitized_text,
            service_name=service_name,
            deployment_version=deployment_version,
            recalled_memories=recalled,
            include_memories=True,
            fallback_title=f"{service_name} Incident (With Memory)",
        )

        if not hindsight_connected:
            explanation = (
                f"Hindsight could not be reached ({recall_err}). Both panels reflect stateless analysis until "
                "Hindsight connectivity is restored."
            )
        elif len(recalled) == 0:
            explanation = (
                "Hindsight connected cleanly, but no matching historical memories exist in the bank yet. "
                "Confirm an incident resolution first so Hindsight can influence future triage."
            )
        else:
            explanation = (
                f"Hindsight recalled {len(recalled)} relevant historical memory unit(s), shifting the agent from "
                "generic log-only speculation to context-aware prioritization grounded in past outcomes."
            )

        historical_outcomes = list(local_incident_outcomes)
        if not historical_outcomes and recalled:
            historical_outcomes = [
                {
                    "incident_id": m.metadata.get("incident_id") if isinstance(m.metadata, dict) else None,
                    "text": m.text,
                    "solution_worked": (
                        True
                        if "SUCCEEDED" in m.text
                        else False
                        if "FAILED" in m.text
                        else None
                    ),
                }
                for m in recalled[:5]
            ]

        return MemoryComparisonResponse(
            without_hindsight=MemoryComparisonSide(
                diagnosis=without_payload.ai_diagnosis,
                root_cause=without_payload.root_cause,
                severity=without_payload.severity,
                confidence_score=without_payload.confidence_score,
                confidence_explanation=without_payload.confidence_explanation,
                recommended_steps=without_payload.recommended_steps,
                historical_facts=[],
                new_hypotheses=without_payload.new_hypotheses,
                model_used=without_model,
            ),
            with_hindsight=MemoryComparisonSide(
                diagnosis=with_payload.ai_diagnosis,
                root_cause=with_payload.root_cause,
                severity=with_payload.severity,
                confidence_score=with_payload.confidence_score,
                confidence_explanation=with_payload.confidence_explanation,
                recommended_steps=with_payload.recommended_steps,
                historical_facts=with_payload.historical_facts,
                new_hypotheses=with_payload.new_hypotheses,
                model_used=with_model,
            ),
            retrieved_memory_count=len(recalled),
            recalled_memories=recalled,
            historical_outcomes=historical_outcomes,
            memory_influence_explanation=explanation,
            hindsight_connected=hindsight_connected,
            hindsight_error=recall_err,
        )

    async def answer_chat_query(self, question: str) -> Dict[str, Any]:
        """Answer engineer questions using Hindsight recall + reflect + Groq synthesis."""
        recalled, recall_err = await self.hindsight.recall_similar(question, budget="mid")
        reflection, reflect_err = await self.hindsight.reflect_lessons(question, budget="low")

        errors = [e for e in (recall_err, reflect_err) if e]
        hindsight_used = recall_err is None

        memory_context = (
            "\n".join(f"- [{m.memory_type}] {m.text}" for m in recalled[:8])
            if recalled
            else "No matching memories returned from Hindsight."
        )
        reflect_block = reflection or "No synthesized reflection returned."

        messages = [
            {
                "role": "system",
                "content": (
                    "You are OpsMind AI, a DevOps Incident Response Assistant. "
                    "Answer the engineer's question clearly and concisely using the Hindsight memories and reflection below. "
                    "Clearly distinguish verified historical facts from hypotheses. "
                    "If Hindsight returned no matching memories or failed to connect, state that transparently."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Engineer Question: {question}\n\n"
                    f"Hindsight Recalled Memories ({len(recalled)}):\n{memory_context}\n\n"
                    f"Hindsight Reflection:\n{reflect_block}"
                ),
            },
        ]

        resp, model_used = await self.groq.chat_completion(
            messages=messages,
            temperature=0.25,
            max_tokens=2500,
        )
        reply = resp.choices[0].message.content or "Unable to generate a response."
        if "<think>" in reply and "</think>" in reply:
            reply = reply[reply.rfind("</think>") + len("</think>") :].strip()

        return {
            "reply": reply,
            "recalled_memories": recalled,
            "reflection_summary": reflection,
            "hindsight_used": hindsight_used,
            "hindsight_error": "; ".join(dict.fromkeys(errors)) if errors else None,
            "model_used": model_used,
        }
