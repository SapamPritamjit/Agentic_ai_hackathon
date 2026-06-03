"""Finance tab view."""

import streamlit as st

from services.narrative import finance_intro
from ui.context_banner import render_ai_banner
from ui.primitives import render_budget_chart, render_chips, render_empty_state, render_metric_row, render_section_header


def render_finance_tab(formatted: dict) -> None:
    fin = formatted.get("finance") or {}
    uctx = formatted.get("user_context") or {}
    budget = formatted.get("budget") or fin.get("breakdown") or {}
    render_section_header("Finance", "Budget health & savings", "💰")
    render_ai_banner(
        finance_intro(formatted),
        "high" if fin.get("verdict") in ("critical", "tight") else "info",
    )

    total = fin.get("monthly_budget_inr") or fin.get("total_inr") or sum(
        v for v in budget.values() if isinstance(v, (int, float))
    )
    verdict = fin.get("verdict", "unknown")
    verdict_colors = {"comfortable": "success", "tight": "warn", "critical": "danger"}
    verdict_label = verdict.replace("_", " ").title()

    render_metric_row([
        {"label": "Monthly budget", "value": f"₹{int(total):,}" if total else "—"},
        {"label": "Health", "value": verdict_label},
        {"label": "City", "value": fin.get("city") or uctx.get("city") or "—"},
    ])

    if verdict in verdict_colors:
        render_chips([f"Status: {verdict_label}"], verdict_colors[verdict])

    risks = fin.get("risk_flags") or []
    if risks:
        st.warning("**Warnings**\n\n" + "\n".join(f"- {r}" for r in risks))

    savings = fin.get("savings_tips") or []
    if savings:
        render_section_header("Savings insights", icon="💡")
        for tip in savings:
            st.markdown(f"- {tip}")

    c1, c2 = st.columns([1, 1])
    with c1:
        render_budget_chart(budget, "Budget allocation")
    with c2:
        if budget:
            st.markdown("**Category breakdown**")
            for cat, amt in budget.items():
                if isinstance(amt, (int, float)):
                    pct = (amt / total * 100) if total else 0
                    st.progress(min(pct / 100, 1.0), text=f"{cat.title()}: ₹{int(amt):,} ({pct:.0f}%)")

    if not budget and not fin:
        render_empty_state("Include a monthly budget (e.g. ₹15,000) in your task.")
