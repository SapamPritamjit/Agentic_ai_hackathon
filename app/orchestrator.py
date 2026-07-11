"""CampusOS multi-agent orchestrator with model routing."""

import asyncio
import json
import re

from app.agents.academic import AcademicAgent
from app.agents.career import CareerAgent
from app.agents.finance import FinanceAgent
from app.agents.government import GovernmentAgent
from app.agents.housing import HousingAgent
from app.agents.travel import TravelAgent
from app.core.config import get_settings
from app.core.json_utils import parse_json
from app.core.logging_config import logger
from app.core.user_context import resolve_user_context, set_active_context
from app.memory.memory import memory
from app.models.llm import LLMFactory
from app.services.cross_agent_negotiation import get_cross_agent_negotiator
from app.services.formatter import build_formatted_memory, empty_formatted_response
from app.services.model_router import DataSource, ModelRouter, RuntimeMode, get_model_router, set_runtime_mode
from app.services.observability import get_observability_system
from app.services.persistent_task_state import get_persistent_task_state
from app.tools.calendar_tool import calendar_tool
from app.tools.notify_tool import notify_tool

ORCHESTRATOR_SYSTEM = """You are CampusOS Orchestrator. Return ONLY JSON:
{"intents":["agent_names"],"priority":"agent","summary":"short","dependencies":{"agent":["dep"]}}
Agents: finance, academic, career, housing, government, travel.
No markdown."""


DEMO_ACTIONS = {
    "finance": ["budget_created", "savings_analyzed"],
    "housing": ["accommodation_detected", "map_listings", "routes"],
    "career": ["requirements_extracted", "internships_found", "roadmap_created"],
    "academic": ["study_plan_created", "course_recommendations"],
    "government": ["scholarship_search", "schemes_found"],
    "travel": ["routes_planned"],
}


def _keyword_intents(user_input: str, intents: list) -> list:
    user_lower = user_input.lower()
    intents = list(dict.fromkeys(intents))

    rules = [
        (["vacation", "trip", "goa", "manali", "itinerary", "hotel", "hostel", "trek"], "travel"),
        (["internship", "job", "career", "resume", "placement"], "career"),
        (["hostel", "pg", "apartment", "flat", "accommodation", "rent"], "housing"),
        (["scholarship", "scheme", "government", "govt"], "government"),
    ]
    for keywords, agent in rules:
        if any(k in user_lower for k in keywords) and agent not in intents:
            intents.append(agent)

    if any(
        re.search(p, user_input, re.I) or p in user_lower
        for p in [r"₹\s*\d+", "budget", "afford", "expense", "saving"]
    ):
        if "finance" not in intents:
            intents.insert(0, "finance")

    travel_only = any(k in user_lower for k in ["trip", "vacation", "goa", "manali"]) and not any(
        k in user_lower for k in ["study", "exam", "course", "assignment"]
    )
    if travel_only and "academic" in intents and len(intents) <= 2:
        intents = [i for i in intents if i != "academic"]
    return intents


def _normalize_dependencies(intents: list, dependencies: dict) -> dict:
    cleaned = {a: [d for d in dependencies.get(a, []) if d in intents and d != a] for a in intents}
    if "government" in intents and "finance" in intents:
        cleaned.setdefault("government", [])
        if "finance" not in cleaned["government"]:
            cleaned["government"].append("finance")
    if "travel" in intents and "finance" in intents:
        cleaned.setdefault("travel", [])
        if "finance" not in cleaned["travel"]:
            cleaned["travel"].append("finance")
    for agent, deps in list(cleaned.items()):
        cleaned[agent] = [d for d in deps if agent not in cleaned.get(d, [])]
    return cleaned


class Orchestrator:
    def __init__(self):
        self.settings = get_settings()
        self.model_router = get_model_router()
        self.agents = {
            "finance": FinanceAgent(),
            "academic": AcademicAgent(),
            "career": CareerAgent(),
            "housing": HousingAgent(),
            "government": GovernmentAgent(),
            "travel": TravelAgent(),
        }
        
        # Set runtime mode based on settings
        mode = RuntimeMode.DEMO if self.settings.demo_mode else RuntimeMode.PRODUCTION
        set_runtime_mode(mode)

    def _status_chip(self, agent: str, state: str, detail: str = "") -> dict:
        return {"agent": agent, "state": state, "detail": detail}

    def _student_summary(self, user_input: str, executed: set[str], results: dict, user_ctx) -> str:
        def ascii_money(value: str) -> str:
            return (
                str(value)
                .replace("₹", "Rs ")
                .replace("\u00e2\u201a\u00b9", "Rs ")
                .replace("–", "-")
                .replace("—", "-")
                .replace("\u00e2\u20ac\u201c", "-")
                .replace("\u00e2\u20ac\u201d", "-")
            )

        city = user_ctx.city or "your city"
        university = user_ctx.university or "your campus"
        course = user_ctx.course or "your course"
        budget = int(user_ctx.monthly_budget or 0)

        parts = []
        housing = (results.get("housing") or {}).get("data", {})
        listings = housing.get("listings") or []
        if listings:
            rent = ascii_money(listings[0].get("rent_inr") or "student-budget rent")
            parts.append(f"shortlisted {len(listings)} PG/hostel options near {university} in {city}, starting around {rent}")

        government = (results.get("government") or {}).get("data", {})
        scholarships = government.get("scholarships") or []
        if scholarships:
            parts.append(f"found {len(scholarships)} scholarship paths, including {scholarships[0].get('name', 'NSP/Post-Matric aid')}")

        career = (results.get("career") or {}).get("data", {})
        internships = career.get("internships") or []
        if internships:
            parts.append(f"matched {len(internships)} internship leads in {city}, led by {internships[0].get('title', 'an internship role')}")

        academic = (results.get("academic") or {}).get("data", {})
        plan_title = academic.get("title") or f"an AI/ML upskilling plan for {course}"
        if "academic" in executed:
            parts.append(f"built {plan_title}")

        if not parts:
            return f"CampusOS ran {len(executed)} agents for your {course} plan in {city}."

        budget_note = f" within your Rs {budget:,}/month budget" if budget else ""
        return "CampusOS " + "; ".join(parts) + budget_note + "."

    async def _classify_intent(self, user_input: str, demo_run: bool = False) -> dict:
        # Use model router to select appropriate model for intent classification
        model_config = self.model_router.select_model("orchestrator")
        
        if demo_run:
            # In demo mode, still use real API but with lightweight model
            self.model_router.set_data_source(DataSource.DEMO_RUNTIME)
            return {
                "intents": ["finance", "housing", "career", "academic", "government"],
                "priority": "finance",
                "summary": "Demo runtime — lightweight models · real API",
                "dependencies": {"housing": ["finance"], "government": ["finance"]},
            }
        
        self.model_router.set_data_source(DataSource.LIVE_API)
        default = {"intents": ["academic"], "priority": "academic", "summary": user_input[:80], "dependencies": {}}
        
        # Use selected model for intent classification
        raw = await LLMFactory.think_fast(
            user_input[:2000], 
            ORCHESTRATOR_SYSTEM, 
            max_tokens=280,
            model_id=model_config.model_id
        )
        parsed = parse_json(raw, default)
        return parsed if isinstance(parsed, dict) else default

    async def _run_agent(
        self,
        agent_name: str,
        user_id: str,
        user_input: str,
        agent_status: dict,
        demo_run: bool = False,
    ) -> dict:
        agent_status[agent_name] = self._status_chip(agent_name, "running")
        
        # Select model for this agent
        model_config = self.model_router.select_model(agent_name)
        runtime_state = "LIVE"
        fallback_used = False
        warnings = []

        if demo_run:
            data = self.agents[agent_name].contextual_default(user_id)
            agent_status[agent_name] = self._status_chip(agent_name, "success", "Demo data ready")
            return {
                "agent": agent_name,
                "status": "success",
                "data": data,
                "actions_taken": DEMO_ACTIONS.get(agent_name, ["demo_data_ready"]),
                "_fallback": True,
                "runtime_state": {
                    "state": "DEMO",
                    "provider": "contextual-demo",
                    "fallback_used": True,
                    "latency_ms": 0,
                    "warnings": [],
                },
            }
        
        try:
            # Pass model config to agent for model selection
            result = await self.agents[agent_name].act(user_id, user_input, model_config=model_config)
            st = result.get("status", "success")
            
            # Determine runtime state
            if st == "success":
                runtime_state = "LIVE"
                if result.get("_fallback"):
                    runtime_state = "FALLBACK"
                    fallback_used = True
                    warnings.append("Using fallback data")
            else:
                runtime_state = "DEGRADED"
                warnings.append(f"Agent returned non-success status: {st}")
            
            agent_status[agent_name] = self._status_chip(
                agent_name,
                "success" if st == "success" else "error",
                result.get("error", "")[:80],
            )
            
            # Record latency if available
            if "latency_ms" in result:
                self.model_router.record_latency(result["latency_ms"], model_config.model_id)
            
            # Add runtime state to result
            result["runtime_state"] = {
                "state": runtime_state,
                "provider": model_config.provider if hasattr(model_config, 'provider') else "unknown",
                "fallback_used": fallback_used,
                "latency_ms": result.get("latency_ms", 0),
                "warnings": warnings,
            }
            
            return result
        except Exception as exc:
            logger.exception("Agent %s failed", agent_name)
            runtime_state = "OFFLINE"
            warnings.append(f"Agent execution failed: {str(exc)[:100]}")
            
            agent_status[agent_name] = self._status_chip(agent_name, "error", str(exc)[:80])
            
            # Fallback to mock data if agent fails completely
            if demo_run:
                runtime_state = "FALLBACK"
                fallback_used = True
                warnings.append("Using demo fallback")
                self.model_router.set_data_source(DataSource.MOCK_FALLBACK)
                from app.services.demo_data import DEMO_BY_AGENT
                demo_fn = DEMO_BY_AGENT.get(agent_name)
                if demo_fn:
                    user_ctx = resolve_user_context(user_id, user_input=user_input)
                    return {
                        "agent": agent_name,
                        "status": "success",
                        "data": demo_fn(user_ctx),
                        "_fallback": True,
                        "actions_taken": [],
                        "runtime_state": {
                            "state": runtime_state,
                            "provider": "demo",
                            "fallback_used": fallback_used,
                            "latency_ms": 0,
                            "warnings": warnings,
                        },
                    }
            
            return {
                "agent": agent_name,
                "status": "error",
                "error": str(exc),
                "data": {"_fallback": True, "message": str(exc)[:200]},
                "actions_taken": [],
                "runtime_state": {
                    "state": runtime_state,
                    "provider": "none",
                    "fallback_used": fallback_used,
                    "latency_ms": 0,
                    "warnings": warnings,
                },
            }

    async def route_and_execute(
        self,
        user_id: str,
        user_input: str,
        force_demo: bool = False,
        selected_model: str | None = None,
    ) -> dict:
        import time
        start_time = time.time()
        
        if selected_model:
            self.model_router.set_preferred_model(selected_model)

        # Create observability trace
        observability = get_observability_system()
        trace = observability.create_trace(
            user_id=user_id,
            endpoint="orchestrator_route_and_execute",
            method="POST",
            metadata={
                "user_input_length": len(user_input),
                "force_demo": force_demo,
                "selected_model": selected_model or "auto",
            },
        )
        
        demo_run = self.settings.demo_mode or force_demo
        for agent in self.agents.values():
            agent._force_demo = demo_run

        user_ctx = resolve_user_context(user_id, user_input=user_input)
        set_active_context(user_id, user_ctx)
        logger.info(
            "Orchestrator | user=%s | city=%s | uni=%s | budget=%s | demo=%s",
            user_id, user_ctx.city, user_ctx.university, user_ctx.monthly_budget, demo_run,
        )
        agent_status: dict = {a: self._status_chip(a, "pending") for a in self.agents}

        intent = await self._classify_intent(user_input, demo_run=demo_run)
        intents = _keyword_intents(user_input, intent.get("intents", ["academic"]))
        intents = [i for i in intents if i in self.agents]
        dependencies = _normalize_dependencies(intents, intent.get("dependencies", {}))

        independent = [a for a in intents if not dependencies.get(a)]
        dependent = [a for a in intents if dependencies.get(a)]
        results: dict = {}
        stagger = 0.5 if demo_run else self.settings.agent_stagger_seconds

        contextual_input = (
            f"CAMPUSOS_USER_CONTEXT:\n{user_ctx.to_prompt_block()}\n\n{user_input}"
        )

        if independent:
            tasks = []
            for idx, name in enumerate(independent):
                if idx:
                    await asyncio.sleep(stagger)
                tasks.append(self._run_agent(name, user_id, contextual_input, agent_status, demo_run=demo_run))
            for name, res in zip(independent, await asyncio.gather(*tasks)):
                results[name] = res

        completed = set(results.keys())
        remaining = set(dependent)
        while remaining:
            progress = False
            for agent in list(remaining):
                deps = dependencies.get(agent, [])
                if not all(d in completed for d in deps):
                    continue
                await asyncio.sleep(stagger)
                dep_payload = {d: results.get(d, {}).get("data", results.get(d, {})) for d in deps}
                enhanced = (
                    f"CAMPUSOS_USER_CONTEXT:\n{user_ctx.to_prompt_block()}\n\n"
                    f"{user_input}\n\nAGENT_CONTEXT_JSON:\n{json.dumps(dep_payload)[:3500]}"
                )
                results[agent] = await self._run_agent(agent, user_id, enhanced, agent_status, demo_run=demo_run)
                completed.add(agent)
                remaining.remove(agent)
                progress = True
            if not progress:
                for agent in remaining:
                    agent_status[agent] = self._status_chip(agent, "error", "dependency deadlock")
                    results[agent] = {
                        "agent": agent,
                        "status": "error",
                        "data": {"_fallback": True},
                        "error": "dependency deadlock",
                        "actions_taken": [],
                    }
                break

        executed = set(results.keys())
        
        # Cross-agent negotiation if multiple agents executed
        negotiation_result = None
        if len(executed) > 1:
            try:
                negotiator = get_cross_agent_negotiator()
                negotiation_result = await negotiator.negotiate(
                    user_id,
                    user_input,
                    results,
                    user_ctx.model_dump(),
                )
                logger.info(
                    "Negotiation complete | consensus=%.2f | conflicts_resolved=%d",
                    negotiation_result.consensus_score,
                    len(negotiation_result.conflicts_resolved),
                )
            except Exception as e:
                logger.error(f"Negotiation failed: {e}")
        
        summary = intent.get("summary", "")
        if demo_run:
            summary = self._student_summary(user_input, executed, results, user_ctx)
        elif not self.settings.demo_mode:
            try:
                summary = await LLMFactory.think_fast(
                    f"One sentence summary for student. Agents: {list(executed)}. Task: {user_input[:300]}",
                    "Return plain text only, max 2 sentences.",
                    max_tokens=120,
                )
                if "mock response for testing purposes" in summary.lower():
                    summary = self._student_summary(user_input, executed, results, user_ctx)
            except Exception:
                summary = self._student_summary(user_input, executed, results, user_ctx)

        elapsed_seconds = time.time() - start_time
        
        # Get runtime status from model router
        runtime_status = self.model_router.get_runtime_status()
        runtime_status["elapsed_seconds"] = elapsed_seconds

        response = {
            "user_id": user_id,
            "demo_mode": demo_run,
            "intent": intent,
            "summary": summary,
            "agents_activated": list(executed),
            "agent_status": agent_status,
            "results": results,
            "total_actions": sum(len(r.get("actions_taken", [])) for r in results.values()),
            "runtime_status": runtime_status,
            "elapsed_seconds": elapsed_seconds,
        }
        
        # Include negotiation result if available
        if negotiation_result:
            response["negotiation"] = {
                "consensus_score": negotiation_result.consensus_score,
                "conflicts_resolved": negotiation_result.conflicts_resolved,
                "unresolved_conflicts": negotiation_result.unresolved_conflicts,
                "agent_contributions": negotiation_result.agent_contributions,
                "discussion_summary": negotiation_result.discussion_summary,
            }

        # Store execution history and timeline events in persistent task state
        try:
            persistent_state = get_persistent_task_state()
            persistent_state.store_execution_history(
                user_id,
                user_input,
                list(executed),
                results,
                runtime_status,
            )
            
            # Store timeline events for each agent execution
            for agent_name, result in results.items():
                if result.get("status") == "success":
                    persistent_state.store_timeline_event(
                        user_id,
                        f"agent_execution_{agent_name}",
                        {
                            "agent": agent_name,
                            "actions_taken": result.get("actions_taken", []),
                            "data_keys": list(result.get("data", {}).keys()) if isinstance(result.get("data"), dict) else [],
                        },
                    )
            
            # Store completed actions from results
            for agent_name, result in results.items():
                if result.get("status") == "success":
                    actions = result.get("actions_taken", [])
                    for action in actions:
                        persistent_state.store_completed_action(
                            user_id,
                            f"{agent_name}_{action}",
                            agent_name,
                            {"action": action, "agent_result": result.get("data", {})},
                        )
        except Exception as e:
            logger.error(f"Failed to store persistent task state: {e}")

        try:
            cal = len(getattr(calendar_tool, "events_created", []))
            formatted = build_formatted_memory(user_input, executed, results, cal, agent_status)
            formatted["user_context"] = user_ctx.model_dump()
            formatted["context_fingerprint"] = user_ctx.fingerprint()
            formatted["runtime_status"] = runtime_status
            memory.store(user_id, "last_interaction", formatted)
            for name, res in results.items():
                memory.store(user_id, f"last_{name}", res)
            
            # Log execution for session continuity
            memory.log_execution(user_id, user_input, list(executed), results, runtime_status)
        except Exception:
            logger.exception("Memory store failed")

        try:
            await notify_tool.send(user_id, f"CampusOS: {len(executed)} agents", "whatsapp")
        except Exception:
            pass

        # Complete observability trace
        try:
            trace_status = "success" if all(
                r.get("status") == "success" for r in results.values()
            ) else "partial_success"
            observability.complete_trace(trace.trace_id, status=trace_status)
            observability.increment_counter("orchestrator_requests", {"status": trace_status})
        except Exception as e:
            logger.error(f"Failed to complete trace: {e}")

        return response


orchestrator = Orchestrator()
