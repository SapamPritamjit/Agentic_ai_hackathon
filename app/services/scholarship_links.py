"""Official scholarship portal URLs for actionable CTAs."""

from __future__ import annotations

NSP = {
    "apply_url": "https://scholarships.gov.in/",
    "official_url": "https://scholarships.gov.in/",
    "pdf_url": "https://scholarships.gov.in/fresh/schemeGuidelines",
    "track_url": "https://scholarships.gov.in/fresh/trackStatus",
}

SCHEME_URL_REGISTRY: dict[str, dict[str, str]] = {
    "nsp": NSP,
    "nsp_post_matric": NSP,
    "manipur_merit": {
        "apply_url": "https://scholarships.gov.in/",
        "official_url": "https://manipur.gov.in/",
        "pdf_url": "https://scholarships.gov.in/fresh/schemeGuidelines",
        "track_url": "https://scholarships.gov.in/fresh/trackStatus",
    },
    "nec": {
        "apply_url": "https://necouncil.gov.in/en/scholarship",
        "official_url": "https://necouncil.gov.in/en/scholarship",
        "pdf_url": "https://necouncil.gov.in/en/scholarship",
        "track_url": "https://necouncil.gov.in/en/scholarship",
    },
    "state": {
        "apply_url": "https://scholarships.gov.in/",
        "official_url": "https://scholarships.gov.in/",
        "pdf_url": "https://scholarships.gov.in/fresh/schemeGuidelines",
        "track_url": "https://scholarships.gov.in/fresh/trackStatus",
    },
    "institutional": {},
}

URL_KEYS = ("apply_url", "official_url", "pdf_url", "track_url")


def _valid_url(url: str | None) -> bool:
    return bool(url and isinstance(url, str) and url.strip().lower().startswith("http"))


def _scheme_key_for(scholarship: dict) -> str:
    name = (scholarship.get("name") or "").lower()
    provider = (scholarship.get("provider") or "").lower()
    scheme_type = (scholarship.get("scheme_type") or "").lower()

    if "nsp" in name or "national scholarship portal" in name:
        return "nsp"
    if "nec" in name or "north eastern council" in name:
        return "nec"
    if "manipur" in name or ("manipur" in provider and "merit" in name):
        return "manipur_merit"
    if scheme_type == "institutional":
        return "institutional"
    if scheme_type == "central":
        return "nsp"
    return "state"


def enrich_scholarship_urls(scholarship: dict) -> dict:
    """Merge registry URLs; keep LLM-provided URLs when valid."""
    out = dict(scholarship)
    scheme_key = out.pop("url_scheme_key", None) or _scheme_key_for(out)
    registry = SCHEME_URL_REGISTRY.get(scheme_key, SCHEME_URL_REGISTRY["state"])

    for key in URL_KEYS:
        if _valid_url(out.get(key)):
            continue
        fallback = registry.get(key)
        if _valid_url(fallback):
            out[key] = fallback.strip()

    # Legacy alias from career agent
    if not _valid_url(out.get("apply_url")) and _valid_url(out.get("apply_link")):
        out["apply_url"] = out["apply_link"]

    return out


def enrich_government_data(data: dict) -> dict:
    if not isinstance(data, dict):
        return data
    scholarships = data.get("scholarships") or []
    data["scholarships"] = [enrich_scholarship_urls(s) for s in scholarships if isinstance(s, dict)]
    return data
