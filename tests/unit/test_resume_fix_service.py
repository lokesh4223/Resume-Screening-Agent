from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.resume_fix_service import ResumeFixService


def test_normalize_missing_keywords_converts_statuses_to_expected_values():
    service = ResumeFixService.__new__(ResumeFixService)

    normalized = service._normalize_missing_keywords(
        [
            {"keyword": "Docker", "status": "Added"},
            {"keyword": "Redis"},
            "GraphQL",
        ]
    )

    assert normalized == [
        {"keyword": "Docker", "status": "added"},
        {"keyword": "Redis", "status": "missing"},
        {"keyword": "GraphQL", "status": "optional"},
    ]
