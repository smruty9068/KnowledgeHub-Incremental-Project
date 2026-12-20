"""Unit tests for metadata filtering and fail-closed access control (Day 34)."""

import pytest

from knowledgehub.retrieval.filters import InvalidFilterError, build_chroma_where, matches_metadata


def test_and_combined_chroma_where():
    where = build_chroma_where(role="adjuster", filters={"doc_type": "policy", "effective_date": "2025-01-01"})
    assert "$and" in where
    assert len(where["$and"]) == 3


def test_fail_closed_on_unknown_role():
    with pytest.raises(InvalidFilterError):
        build_chroma_where(role="anonymous_guest")


def test_fail_closed_on_missing_or_restricted_access_role():
    assert matches_metadata({"access_role": "supervisor", "doc_type": "sop"}, role="public") is False
    assert matches_metadata({"doc_type": "sop"}, role="public") is False
    assert matches_metadata({"access_role": "adjuster", "doc_type": "sop"}, role="adjuster") is True


def test_invalid_filter_key_rejected():
    with pytest.raises(InvalidFilterError):
        build_chroma_where(role="public", filters={"sql_injection": "1=1"})
