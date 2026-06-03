"""Demo payloads — always contextual (no Bangalore/Goa defaults)."""

from app.core.user_context import UserContext, get_user_context
from app.services.contextual_generators import GENERATORS, generate_for_agent


def demo_finance(ctx: UserContext | None = None) -> dict:
    return generate_for_agent("finance", ctx or UserContext(user_id="demo"))


def demo_housing(ctx: UserContext | None = None) -> dict:
    return generate_for_agent("housing", ctx or UserContext(user_id="demo"))


def demo_career(ctx: UserContext | None = None) -> dict:
    return generate_for_agent("career", ctx or UserContext(user_id="demo"))


def demo_academic(ctx: UserContext | None = None) -> dict:
    return generate_for_agent("academic", ctx or UserContext(user_id="demo"))


def demo_government(ctx: UserContext | None = None) -> dict:
    return generate_for_agent("government", ctx or UserContext(user_id="demo"))


def demo_travel(ctx: UserContext | None = None) -> dict:
    return generate_for_agent("travel", ctx or UserContext(user_id="demo"))


DEMO_BY_AGENT = {
    "finance": demo_finance,
    "housing": demo_housing,
    "career": demo_career,
    "academic": demo_academic,
    "government": demo_government,
    "travel": demo_travel,
}


def get_demo(agent_key: str, user_id: str) -> dict:
    ctx = get_user_context(user_id)
    return generate_for_agent(agent_key, ctx)
