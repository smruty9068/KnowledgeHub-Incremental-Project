"""Simple metadata and role-based access filters."""

from typing import Any

ROLE_HIERARCHY = {
    "public": {"public"},
    "adjuster": {"public", "adjuster"},
    "supervisor": {"public", "adjuster", "supervisor"},
}
ALLOWED_FILTER_KEYS = {"doc_type", "effective_date", "doc_id", "filename", "access_role"}


class InvalidFilterError(ValueError):
    pass


def allowed_roles_for(role: str) -> set[str]:
    norm = (role or "").strip().lower()
    if norm not in ROLE_HIERARCHY:
        raise InvalidFilterError(f"Unknown role '{role}'")
    return ROLE_HIERARCHY[norm]


def validate_filters(filters: dict[str, Any] | None) -> dict[str, Any]:
    if not filters:
        return {}
    for k in filters:
        if k not in ALLOWED_FILTER_KEYS:
            raise InvalidFilterError(f"Unsupported filter: {k}")
    return {k: v for k, v in filters.items() if v}


def build_chroma_where(role: str = "public", filters: dict[str, Any] | None = None) -> dict[str, Any]:
    permitted = sorted(allowed_roles_for(role))
    clauses: list[dict[str, Any]] = [{"access_role": {"$in": permitted}}]
    for k, v in validate_filters(filters).items():
        clauses.append({k: v})
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


def matches_metadata(metadata: dict[str, Any], role: str = "public", filters: dict[str, Any] | None = None) -> bool:
    if str(metadata.get("access_role", "")).lower() not in allowed_roles_for(role):
        return False
    return all(str(metadata.get(k, "")) == str(v) for k, v in validate_filters(filters).items())
