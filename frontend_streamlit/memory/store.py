"""CampusOS persistence — profiles, runs, actions, saves."""

from __future__ import annotations

import json
import uuid
from typing import Any

from memory.sqlite import get_conn, init_db, now_iso


class CampusOSStore:
    def __init__(self):
        init_db()

    def upsert_profile(self, user_id: str, profile: dict) -> None:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO profiles (user_id, name, university, city, course, monthly_budget, career_goal, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    name=excluded.name, university=excluded.university, city=excluded.city,
                    course=excluded.course, monthly_budget=excluded.monthly_budget,
                    career_goal=excluded.career_goal, updated_at=excluded.updated_at
                """,
                (
                    user_id,
                    profile.get("name"),
                    profile.get("university"),
                    profile.get("city"),
                    profile.get("course"),
                    profile.get("monthly_budget"),
                    profile.get("career_goal"),
                    now_iso(),
                ),
            )

    def get_profile(self, user_id: str) -> dict:
        with get_conn() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else {}

    def save_run(self, user_id: str, task: str, result: dict, formatted: dict) -> str:
        run_id = str(uuid.uuid4())[:12]
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO agent_runs (id, user_id, task, summary, agents_json, formatted_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    user_id,
                    task,
                    result.get("summary", ""),
                    json.dumps(result.get("agents_activated", [])),
                    json.dumps(formatted),
                    now_iso(),
                ),
            )
        return run_id

    def get_latest_formatted(self, user_id: str) -> dict | None:
        with get_conn() as conn:
            row = conn.execute(
                "SELECT formatted_json FROM agent_runs WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
        if row and row["formatted_json"]:
            return json.loads(row["formatted_json"])
        return None

    def sync_actions(self, user_id: str, actions: list[dict]) -> None:
        with get_conn() as conn:
            conn.execute(
                "DELETE FROM actions WHERE user_id = ? AND completed = 0",
                (user_id,),
            )
            for a in actions:
                aid = a.get("id") or str(uuid.uuid4())[:12]
                conn.execute(
                    """
                    INSERT INTO actions (id, user_id, text, category, agent, priority, due_date, completed, icon, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        text=excluded.text, priority=excluded.priority, due_date=excluded.due_date
                    """,
                    (
                        aid,
                        user_id,
                        a["text"],
                        a.get("category", "system"),
                        a.get("agent", a.get("category")),
                        a.get("priority", "medium"),
                        a.get("due_date"),
                        a.get("icon", "→"),
                        now_iso(),
                    ),
                )

    def list_actions(self, user_id: str, include_completed: bool = False) -> list[dict]:
        q = "SELECT * FROM actions WHERE user_id = ?"
        if not include_completed:
            q += " AND completed = 0"
        q += " ORDER BY CASE priority WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, due_date"
        with get_conn() as conn:
            rows = conn.execute(q, (user_id,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["completed"] = bool(d.get("completed"))
            out.append(d)
        return out

    def set_action_completed(self, action_id: str, completed: bool) -> None:
        with get_conn() as conn:
            conn.execute(
                "UPDATE actions SET completed = ? WHERE id = ?",
                (1 if completed else 0, action_id),
            )

    def save_item(self, user_id: str, item_type: str, title: str, payload: dict) -> str:
        iid = str(uuid.uuid4())[:12]
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO saved_items (id, user_id, item_type, title, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (iid, user_id, item_type, title, json.dumps(payload), now_iso()),
            )
        return iid

    def list_saved(self, user_id: str, item_type: str | None = None) -> list[dict]:
        q = "SELECT * FROM saved_items WHERE user_id = ?"
        params: list[Any] = [user_id]
        if item_type:
            q += " AND item_type = ?"
            params.append(item_type)
        q += " ORDER BY created_at DESC"
        with get_conn() as conn:
            rows = conn.execute(q, params).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["payload"] = json.loads(d.pop("payload_json", "{}") or "{}")
            out.append(d)
        return out

    def set_study_week(self, user_id: str, week_key: str, completed: bool, notes: str = "") -> None:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO study_progress (user_id, week_key, completed, notes, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, week_key) DO UPDATE SET
                    completed=excluded.completed, notes=excluded.notes, updated_at=excluded.updated_at
                """,
                (user_id, week_key, 1 if completed else 0, notes, now_iso()),
            )

    def get_study_progress(self, user_id: str) -> dict[str, dict]:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT week_key, completed, notes FROM study_progress WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        return {r["week_key"]: {"completed": bool(r["completed"]), "notes": r["notes"]} for r in rows}
