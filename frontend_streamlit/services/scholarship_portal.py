"""Resilient scholarship portal links with mirrors and offline fallbacks."""

from __future__ import annotations

from typing import Any

from app.services.scholarship_links import NSP

# Mirrors and alternates when NSP is under maintenance
PORTAL_MIRRORS: list[dict[str, str]] = [
    {"label": "NSP — Fresh Application", "url": "https://scholarships.gov.in/"},
    {"label": "NSP — Track Application", "url": "https://scholarships.gov.in/fresh/trackStatus"},
    {"label": "NSP — Scheme Guidelines (PDF)", "url": "https://scholarships.gov.in/fresh/schemeGuidelines"},
    {"label": "DigiLocker (documents)", "url": "https://www.digilocker.gov.in/"},
    {"label": "UMANG — Government services", "url": "https://web.umang.gov.in/"},
]

HELPLINE = {
    "title": "NSP Student Helpline",
    "phone": "0120-6619540",
    "email": "helpdesk[at]nsp.gov.in",
    "hours": "Mon–Sat, 9 AM – 6 PM IST",
}

CACHED_FORMS = [
    {"name": "Income Certificate (format guide)", "url": "https://scholarships.gov.in/fresh/schemeGuidelines"},
    {"name": "Caste/Category certificate info", "url": "https://www.india.gov.in/"},
]


def get_portal_bundle(scholarship: dict | None = None) -> dict[str, Any]:
    """URLs and fallbacks for a scholarship card."""
    s = scholarship or {}
    primary = {
        "apply_url": s.get("apply_url") or NSP["apply_url"],
        "official_url": s.get("official_url") or NSP["official_url"],
        "pdf_url": s.get("pdf_url") or NSP["pdf_url"],
        "track_url": s.get("track_url") or NSP["track_url"],
    }
    return {
        "primary": primary,
        "mirrors": PORTAL_MIRRORS,
        "helpline": HELPLINE,
        "forms": CACHED_FORMS,
        "maintenance_hint": (
            "If the National Scholarships Portal shows maintenance, use Track Status or "
            "DigiLocker while retrying NSP later."
        ),
    }
