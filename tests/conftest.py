"""Shared pytest fixtures."""

from __future__ import annotations

import os
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Force test env before app imports settings cache
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-must-be-at-least-32-chars")
os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("USE_LOCAL_EMBEDDINGS", "true")
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("STORAGE_BACKEND", "local")
os.environ.setdefault("LOCAL_STORAGE_PATH", "./storage")
os.environ.setdefault("REDIS_URL", "memory://")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://resume:resume@localhost:5432/resume_screening_test",
)
os.environ.setdefault(
    "DATABASE_URL_SYNC",
    "postgresql://resume:resume@localhost:5432/resume_screening_test",
)

from app.config import get_settings

get_settings.cache_clear()


@pytest.fixture
def sample_resume_text() -> str:
    return """
Jane Doe
jane.doe@email.com | +1-555-0100
https://linkedin.com/in/janedoe | https://github.com/janedoe

Summary
Senior Python engineer with 6 years of experience in FastAPI, machine learning, and cloud.

Skills
Python, FastAPI, SQL, PostgreSQL, Docker, Kubernetes, AWS, Machine Learning, NLP, LangChain

Experience
Senior Software Engineer
Acme Corp
Built AI resume screening APIs with FastAPI and LangChain.
Present

Software Engineer
Beta Inc
Developed microservices with Docker and PostgreSQL.

Education
Stanford University
Bachelor of Science in Computer Science
CGPA: 3.8

Projects
Resume Matcher
Semantic matching using sentence transformers and FAISS.

Certifications
AWS Certified Solutions Architect
"""


@pytest.fixture
def sample_jd_text() -> str:
    return """
Senior Python Backend Engineer

We are looking for a senior engineer with 5+ years of experience.

Required skills: Python, FastAPI, PostgreSQL, Docker, AWS
Preferred: Kubernetes, Machine Learning, NLP

Responsibilities:
- Design and build scalable APIs
- Collaborate with ML engineers on LLM features

Education: Bachelor's degree in Computer Science or related field.
"""


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """HTTP client against the FastAPI app (requires Postgres for full API tests)."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
