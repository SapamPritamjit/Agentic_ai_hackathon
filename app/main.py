from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional
import time
import uuid

from app.core.config import get_settings
from app.core.logging_config import logger, setup_logging
from app.orchestrator import orchestrator
from app.memory.memory import memory
from app.services.formatter import empty_formatted_response
from app.services.llm_provider_router import get_llm_provider_router
from app.tools.calendar_tool import calendar_tool

settings = get_settings()
setup_logging()

app = FastAPI(
    title="CampusOS API",
    description="Autonomous Multi-Agent AI Operating System for Students",
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"] if settings.debug else settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TaskRequest(BaseModel):
    user_id: Optional[str] = None
    task: str = Field(..., min_length=3, max_length=8000)
    auto_execute: bool = True
    demo: bool = False
    groq_model: Optional[str] = None


class PermissionResponse(BaseModel):
    user_id: str
    task_id: str
    permission_granted: bool


class ProfileRequest(BaseModel):
    user_id: str
    name: Optional[str] = None
    university: Optional[str] = None
    city: Optional[str] = None
    monthly_budget: Optional[float] = None
    course: Optional[str] = None
    career_goal: Optional[str] = None


@app.get("/task/{user_id}/formatted")
async def get_formatted_results(user_id: str):
    """Structured payload for Streamlit dashboard tabs."""
    try:
        last = memory.get(user_id, "last_interaction")
        if not last:
            return empty_formatted_response()
        return last
    except Exception as exc:
        logger.exception("Formatted endpoint failed")
        payload = empty_formatted_response()
        payload["error"] = str(exc)
        return payload


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "type": "Agentic AI Task Engine",
        "agents": list(orchestrator.agents.keys()),
    }


@app.get("/health")
async def health():
    router = get_llm_provider_router()
    provider_stats = router.get_all_stats()
    active_provider = router.get_active_provider()
    
    return {
        "status": "healthy",
        "version": settings.app_version,
        "agents": list(orchestrator.agents.keys()),
        "calendar_events": len(calendar_tool.events_created),
        "memory": "active",
        "groq_configured": bool(settings.groq_api_key),
        "tavily_configured": bool(settings.tavily_api_key),
        "demo_mode": settings.demo_mode,
        "model": settings.groq_fast_model,
        "available_models": settings.groq_model_options,
        "llm_providers": {
            "active_provider": active_provider,
            "provider_stats": provider_stats,
        },
    }


@app.get("/providers/health")
async def providers_health():
    """Detailed provider health and statistics."""
    router = get_llm_provider_router()
    router.initialize()
    
    health_status = await router.health_check_all()
    provider_stats = router.get_all_stats()
    active_provider = router.get_active_provider()
    
    return {
        "active_provider": active_provider,
        "health_status": health_status,
        "provider_stats": provider_stats,
        "timestamp": time.time(),
    }


@app.post("/task")
async def execute_task(request: TaskRequest):
    user_id = request.user_id or str(uuid.uuid4())[:8]
    task_id = str(uuid.uuid4())[:8]
    task = request.task.strip()

    if not task:
        raise HTTPException(status_code=400, detail="Task cannot be empty")

    logger.info("Task %s | user=%s | task=%s", task_id, user_id, task[:100])

    try:
        start = time.time()
        result = await orchestrator.route_and_execute(
            user_id,
            task,
            force_demo=request.demo,
            selected_model=request.groq_model,
        )
        elapsed = round(time.time() - start, 1)

        return JSONResponse(content={
            "task_id": task_id,
            "user_id": user_id,
            "task": task,
            "status": "complete",
            "demo_mode": result.get("demo_mode", False),
            "summary": result.get("summary"),
            "elapsed_seconds": elapsed,
            "agents_activated": result.get("agents_activated", []),
            "agent_status": result.get("agent_status", {}),
            "total_actions": result.get("total_actions", 0),
            "calendar_events_created": len(calendar_tool.events_created),
            "suggested_next_actions": _suggest_next_actions(result),
            "results": result.get("results", {}),
        })
    except Exception as exc:
        logger.exception("Task execution failed")
        return JSONResponse(
            status_code=500,
            content={"task_id": task_id, "status": "failed", "error": str(exc)},
        )


def _suggest_next_actions(result: dict) -> list[str]:
    agents = result.get("agents_activated", [])
    suggestions = []
    if "housing" in agents:
        suggestions.append("Book a hostel viewing and verify commute on Google Maps")
    if "finance" in agents:
        suggestions.append("Set monthly budget alerts for rent and food")
    if "academic" in agents:
        suggestions.append("Sync study plan blocks to Google Calendar")
    if "travel" in agents:
        suggestions.append("Book train or flight tickets early for best fares")
    if "government" in agents:
        suggestions.append("Gather documents and apply on NSP before deadlines")
    if "career" in agents:
        suggestions.append("Tailor resume and apply to 3 internships this week")
    return suggestions or ["Review agent results and pick your next action"]


@app.post("/permission")
async def handle_permission(request: PermissionResponse):
    return {"task_id": request.task_id, "status": "acknowledged"}


@app.post("/profile")
async def update_profile(request: ProfileRequest):
    profile = {
        k: v for k, v in request.model_dump().items()
        if v is not None and k != "user_id"
    }
    memory.store_user_profile(request.user_id, profile)
    from app.core.user_context import resolve_user_context, set_active_context
    ctx = resolve_user_context(request.user_id, overrides=profile)
    set_active_context(request.user_id, ctx)
    return {"status": "profile_updated", "user_id": request.user_id, "context": ctx.model_dump()}


@app.get("/profile/{user_id}")
async def get_profile(user_id: str):
    return {"user_id": user_id, "profile": memory.get_user_profile(user_id)}


@app.get("/calendar")
async def get_calendar():
    return {
        "total_events": len(calendar_tool.events_created),
        "events": calendar_tool.events_created,
    }


@app.get("/memory/working/{user_id}")
async def get_working_memory(user_id: str):
    return {"user_id": user_id, "working_memory": memory.get_all_working(user_id)}


@app.get("/memory/interactions/{user_id}")
async def get_interactions(user_id: str):
    return {
        "user_id": user_id,
        "interactions": memory.get_recent_interactions(user_id, limit=20),
    }


@app.get("/dashboard/{user_id}")
async def dashboard(user_id: str):
    last = memory.get(user_id, "last_interaction") or {}
    return {
        "user_id": user_id,
        "profile": memory.get_user_profile(user_id),
        "calendar_events": len(calendar_tool.events_created),
        "agent_interactions": len(memory.get_recent_interactions(user_id, limit=100)),
        "last_agents": last.get("agents", []),
        "last_summary": last.get("input", ""),
    }


@app.on_event("startup")
async def startup():
    logger.info("%s v%s initializing...", settings.app_name, settings.app_version)
    
    # Initialize and health check LLM providers
    router = get_llm_provider_router()
    router.initialize()
    
    provider_health = await router.health_check_all()
    for provider_name, is_healthy in provider_health.items():
        if is_healthy:
            logger.info(f"✓ {provider_name} provider online")
        else:
            logger.warning(f"✗ {provider_name} provider unavailable - will use fallback")
    
    active_provider = router.get_active_provider()
    logger.info(f"Active LLM provider: {active_provider}")
    logger.info("%s v%s ready", settings.app_name, settings.app_version)
