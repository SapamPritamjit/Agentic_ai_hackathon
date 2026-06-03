"""Pydantic models — API-ready shapes for CampusOS UI."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Priority(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class ActionItem(BaseModel):
    id: str
    text: str
    category: str = "system"
    agent: str = "system"
    priority: Priority = Priority.medium
    due_date: date | None = None
    completed: bool = False
    icon: str = "→"


class StudentProfile(BaseModel):
    user_id: str
    name: str | None = None
    university: str | None = None
    city: str | None = None
    course: str | None = None
    monthly_budget: float | None = None
    career_goal: str | None = None


class InsightCard(BaseModel):
    type: str = "info"
    title: str
    message: str
    priority: Priority = Priority.medium


class AgentMeta(BaseModel):
    key: str
    name: str
    icon: str
    color: str
    description: str


class FormattedDashboard(BaseModel):
    housing: dict[str, Any] = Field(default_factory=dict)
    career: dict[str, Any] = Field(default_factory=dict)
    academic: dict[str, Any] = Field(default_factory=dict)
    government: dict[str, Any] = Field(default_factory=dict)
    finance: dict[str, Any] = Field(default_factory=dict)
    travel: dict[str, Any] = Field(default_factory=dict)
    budget: dict[str, float] = Field(default_factory=dict)
    internships: list[dict] = Field(default_factory=list)
    scholarships: list[dict] = Field(default_factory=list)
