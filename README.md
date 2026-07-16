# AI Resume Screening Agent

A production-ready SaaS platform for AI-powered resume screening, ATS scoring, semantic matching, candidate ranking, and recruiter feedback. Built to help hiring teams evaluate candidates efficiently with explainable AI insights.

## Features

- **Authentication & Authorization**: JWT auth with refresh tokens, password reset, role-based access control (recruiter/admin)
- **Resume Processing**: Upload (PDF/DOCX), validation, duplicate detection, secure storage with structured parsing
- **Job Description Analysis**: Extract required/preferred skills, seniority levels, keywords, and education requirements
- **ATS Scoring**: Explainable scores across skills, experience, education, keywords, projects, and certifications
- **Semantic Matching**: Resume-to-JD semantic similarity using embeddings combined with skill overlap analysis
- **Candidate Ranking**: Efficient ranking of large candidate pools using FAISS vector search
- **AI Recruiter Feedback**: AI-generated candidate summaries, gap analysis, course recommendations, career roadmaps, and interview readiness assessment
- **Resume Optimization**: AI-powered resume improvement with ATS-friendly formatting and keyword enhancement
- **Dashboard & Analytics**: Search, filter, analytics, and CSV/PDF export capabilities
- **Background Processing**: Celery-based async task processing for scalability
- **Developer Experience**: Docker Compose, GitHub Actions CI, OpenAPI documentation at `/docs`

## Architecture

### Overview

The system follows Clean Architecture principles with clear separation of concerns across layers:

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                         │
│  - React 19 + TypeScript + Vite                             │
│  - Framer Motion for animations                             │
│  - Recharts for data visualization                           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   API Layer (FastAPI)                        │
│  - RESTful endpoints with Pydantic validation               │
│  - JWT authentication middleware                             │
│  - Rate limiting with SlowAPI + Redis                        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                Service Layer (Business Logic)                │
│  - ResumeService, JobService, ScreeningService              │
│  - ResumeFixService, AuthService                            │
│  - Orchestration of AI workflows                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    AI Layer (Intelligence)                   │
│  - Resume/JD Parsers (heuristic + LLM)                      │
│  - Embedding Service (SentenceTransformers/OpenAI)          │
│  - ATS Scoring Engine                                        │
│  - Semantic Matcher                                          │
│  - Resume Improvement Agent                                  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Repository Layer (Data Access)                 │
│  - SQLAlchemy async repositories                            │
│  - Database abstraction layer                                │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Database (PostgreSQL)                      │
│  - Users, Resumes, JobDescriptions, Candidates              │
│  - Analyses, ATSReports, Feedback, Rankings                  │
│  - ResumeRevisions for optimization tracking                 │
└─────────────────────────────────────────────────────────────┘
```

### Frontend
React 19, TypeScript, Vite, Framer Motion, Recharts

### Backend  
Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, Celery, Redis

**Layers**: API endpoints → Services → Repositories → Models → Database

### Database

**Technology**: PostgreSQL with async SQLAlchemy ORM

**Schema Highlights**:
- `users`: User accounts with roles (recruiter/admin)
- `resumes`: Uploaded resume documents with parsed data
- `job_descriptions`: Job postings with extracted requirements
- `candidates`: Candidate profiles linked to resumes
- `resume_analyses`: Semantic matching results
- `ats_reports`: Detailed ATS scoring breakdowns
- `recruiter_feedback`: AI-generated recruiter insights
- `candidate_rankings`: Ranked candidate lists for jobs
- `resume_revisions`: Resume optimization history

**Migration**: Alembic for schema versioning and migrations

**Entity Relationship Diagram**:

```mermaid
erDiagram
    User ||--o{ RefreshToken : "issues"
    User ||--o{ PasswordResetToken : "creates"
    User ||--o{ Resume : "uploads"
    User ||--o{ ResumeRevision : "creates"
    
    Candidate ||--o{ Resume : "has"
    Candidate ||--o{ CandidateExperience : "has"
    Candidate ||--o{ CandidateEducation : "has"
    Candidate ||--o{ Certification : "holds"
    Candidate ||--o{ Project : "owns"
    Candidate ||--o{ ResumeAnalysis : "subject of"
    Candidate ||--o{ ATSReport : "subject of"
    Candidate ||--o{ RecruiterFeedback : "receives"
    Candidate ||--o{ CandidateRanking : "appears in"
    
    Resume ||--o{ ResumeSkill : "contains"
    Resume ||--o{ ResumeAnalysis : "analyzed in"
    Resume ||--o{ ATSReport : "scored in"
    Resume ||--o{ ResumeRevision : "has revisions of"
    
    JobDescription ||--o{ JobSkill : "requires"
    JobDescription ||--o{ ResumeAnalysis : "matched with"
    JobDescription ||--o{ ATSReport : "scored against"
    JobDescription ||--o{ RecruiterFeedback : "context for"
    JobDescription ||--o{ CandidateRanking : "ranked for"
    
    Resume ||--|| ResumeRevision : "original"
    JobDescription ||--o{ ResumeRevision : "optimized for"
```

### AI Model

**Embedding Models**:
- Primary: SentenceTransformers `all-MiniLM-L6-v2` (384-dimensional, fast, local)
- Fallback: Deterministic hash-based embeddings (no external dependencies)
- Optional: OpenAI `text-embedding-3-small` (when API key available)

**LLM Integration**:
- Primary: OpenAI GPT-4o for enhanced parsing and feedback
- Fallback: Heuristic rule-based parsers always available
- Graceful degradation when LLM unavailable

**Vector Search**: FAISS CPU for efficient candidate ranking

### API Flow

**Resume Screening Workflow**:
1. User uploads resume (PDF/DOCX) → validation → storage
2. Document extraction → text parsing → structured data extraction
3. User creates/inputs job description → JD analysis
4. ATS scoring engine computes component scores (skills, experience, education, etc.)
5. Embedding generation → semantic similarity calculation
6. Skill overlap analysis → strengths/weaknesses derivation
7. AI feedback generation (optional, requires LLM)
8. Composite match percentage calculation
9. Results returned with explainable breakdowns

**Resume Optimization Flow**:
1. Original resume + job analysis retrieved
2. AI agent generates improved resume with ATS-friendly formatting
3. Missing keywords identified and incorporated
4. New ATS score calculated for comparison
5. Revision saved with before/after metrics
6. User can download improved version (PDF/DOCX/TXT)

**Detailed Workflow Diagrams**: See [WORKFLOWS.md](WORKFLOWS.md) for comprehensive workflow diagrams including ATS scoring breakdown, candidate ranking, authentication, data flow, error handling, and more.

## Installation

### Prerequisites

- Python 3.12 or higher
- Node.js 18+ (for frontend development)
- PostgreSQL 14+ (or use Docker)
- Redis 6+ (or use Docker)

### Clone Repository

```bash
git clone https://github.com/your-org/ai-resume-screening.git
cd ai-resume-screening
```

### Backend Setup

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment configuration
cp .env.example .env

# Configure environment variables (see below)
nano .env  # or use your preferred editor
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Copy environment configuration (if needed)
cp .env.example .env.local
```

### Environment Variables

**Required**:
```bash
SECRET_KEY=your-secret-key-minimum-32-characters
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/resume_screening
REDIS_URL=redis://localhost:6379/0
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

**Optional (AI)**:
```bash
OPENAI_API_KEY=sk-your-openai-api-key  # For enhanced features
USE_LOCAL_EMBEDDINGS=true  # Default: local SentenceTransformers
```

**Storage**:
```bash
STORAGE_BACKEND=local
LOCAL_STORAGE_PATH=./storage
MAX_UPLOAD_SIZE_MB=10
```

See `.env.example` for full configuration.

### Database Setup

**Docker (Recommended)**:
```bash
docker compose up -d db redis
alembic upgrade head
```

**Manual**:
```bash
createdb resume_screening
alembic upgrade head
python scripts/create_admin.py admin@example.com 'Admin123!'
```

## Running

### Development Mode

**Backend**:
```bash
# Terminal 1: Start API server
uvicorn app.main:app --reload --port 8000

# Terminal 2: Start Celery worker
celery -A app.workers.celery_app.celery_app worker -Q parsing,screening,celery -l info

# Terminal 3: Start Celery beat (for scheduled tasks, optional)
celery -A app.workers.celery_app.celery_app beat -l info
```

**Frontend**:
```bash
cd frontend
npm run dev
```

Access:
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Production Mode

**Using Docker Compose**:
```bash
docker compose up --build -d
```

**Manual Deployment**:
```bash
# Backend
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Celery Worker
celery -A app.workers.celery_app.celery_app worker -Q parsing,screening,celery --loglevel=info --concurrency=4

# Frontend (build and serve)
cd frontend
npm run build
# Serve dist/ with nginx or your preferred web server
```

### Production Considerations

Set `DEBUG=false`, use strong `SECRET_KEY`, configure CORS origins, enable HTTPS, use managed PostgreSQL/Redis, set up monitoring and backups.

## Folder Structure

```
ai-resume-screening/
├── app/                          # Backend application
│   ├── ai/                       # AI/ML components
│   │   ├── agents/              # AI agents (resume improver)
│   │   ├── embeddings.py        # Embedding generation & FAISS search
│   │   ├── llm.py               # LLM client wrapper
│   │   ├── parsers/             # Document parsers
│   │   │   ├── document_extractor.py  # PDF/DOCX text extraction
│   │   │   ├── jd_parser.py           # Job description parsing
│   │   │   └── resume_parser.py       # Resume parsing (heuristic + LLM)
│   │   └── scoring/             # Scoring engines
│   │       ├── ats.py           # ATS scoring with explanations
│   │       ├── matcher.py       # Semantic matching & skill overlap
│   │       └── ranking.py       # Candidate ranking
│   ├── api/                     # API layer
│   │   └── v1/                  # API v1 endpoints
│   │       ├── endpoints/       # Route handlers
│   │       └── __init__.py
│   ├── core/                    # Core functionality
│   │   ├── config.py            # Configuration management
│   │   ├── security.py          # Security utilities
│   │   ├── exceptions.py        # Custom exceptions
│   │   └── logging.py           # Logging configuration
│   ├── db/                      # Database layer
│   │   ├── base.py              # SQLAlchemy base classes
│   │   ├── session.py           # Database session management
│   │   └── models/              # ORM models
│   │       ├── user.py          # User, RefreshToken, PasswordResetToken
│   │       ├── resume.py        # Resume document model
│   │       ├── job_description.py  # Job description model
│   │       ├── candidate.py    # Candidate profile model
│   │       ├── skill.py         # Skill and association models
│   │       ├── experience.py   # Work experience model
│   │       ├── education.py    # Education model
│   │       ├── project.py       # Project model
│   │       ├── certification.py # Certification model
│   │       ├── analysis.py      # Analysis, ATS, ranking, feedback models
│   │       ├── audit.py         # Audit log model
│   │       └── resume_revision.py  # Resume optimization revisions
│   ├── repositories/            # Data access layer
│   │   ├── user.py
│   │   ├── resume.py
│   │   ├── job.py
│   │   ├── candidate.py
│   │   └── analysis.py
│   ├── schemas/                 # Pydantic schemas
│   │   ├── user.py
│   │   ├── resume.py
│   │   ├── job.py
│   │   └── analysis.py
│   ├── services/                # Business logic layer
│   │   ├── auth_service.py      # Authentication logic
│   │   ├── resume_service.py    # Resume management
│   │   ├── job_service.py       # Job description management
│   │   ├── screening_service.py # Screening orchestration
│   │   ├── resume_fix_service.py # Resume optimization
│   │   └── candidate_service.py # Candidate management
│   ├── workers/                 # Celery background tasks
│   │   └── celery_app.py        # Celery application configuration
│   ├── utils/                   # Utility functions
│   │   └── resume_export.py     # Resume export utilities
│   ├── dependencies.py          # FastAPI dependencies
│   ├── main.py                  # FastAPI application entry point
│   └── config.py                # Settings configuration
├── frontend/                    # Frontend application
│   ├── public/                  # Static assets
│   ├── src/
│   │   ├── components/         # React components
│   │   │   └── fix-resume/      # Resume optimization components
│   │   ├── hooks/               # Custom React hooks
│   │   ├── types/               # TypeScript type definitions
│   │   ├── assets/              # Asset files
│   │   ├── App.tsx              # Main application component
│   │   ├── api.ts               # API client
│   │   ├── main.tsx             # React entry point
│   │   └── styles.css           # Global styles
│   ├── index.html               # HTML template
│   ├── package.json             # Node dependencies
│   └── vite.config.ts           # Vite configuration
├── alembic/                     # Database migrations
│   ├── versions/                # Migration scripts
│   └── env.py                   # Alembic environment
├── scripts/                     # Utility scripts
│   ├── create_admin.py          # Admin user creation
│   └── ensure_db.py             # Database initialization
├── storage/                     # File storage
│   ├── resumes/                 # Uploaded resumes
│   └── exports/                 # Generated exports
├── tests/                       # Test suite
│   ├── unit/                    # Unit tests
│   ├── api/                     # API tests
│   └── integration/            # Integration tests
├── .github/                     # GitHub configuration
│   └── workflows/               # CI/CD workflows
├── .env.example                 # Environment variables template
├── .gitignore                   # Git ignore rules
├── alembic.ini                   # Alembic configuration
├── docker-compose.yml            # Docker Compose configuration
├── Dockerfile                   # Docker image definition
├── pyproject.toml               # Python project configuration
├── requirements.txt             # Python dependencies
├── render.yaml                  # Render deployment config
└── README.md                    # This file
```

## Resume Screening Workflow

### Step-by-Step Process

1. **User Authentication**: JWT login with role-based access
2. **Resume Upload**: PDF/DOCX upload → validation → storage → text extraction
3. **Resume Parsing**: LLM-enhanced or heuristic parsing → structured data (skills, experience, education, projects, certifications)
4. **Job Description Analysis**: Extract required/preferred skills, experience, education, keywords
5. **ATS Scoring**: Weighted scores for skills (30%), experience (20%), education (10%), keywords (15%), projects (15%), certifications (10%)
6. **Semantic Matching**: Embedding generation → cosine similarity → skill overlap analysis
7. **AI Feedback** (optional): Candidate summary, strengths/weaknesses, recommendations, interview readiness
8. **Results**: Match percentage, ATS breakdown, skill visualization, hiring recommendation
9. **Candidate Ranking**: FAISS vector search for efficient ranking of multiple candidates

## AI Model

### Embedding Model

**Primary**: SentenceTransformers `all-MiniLM-L6-v2` (384-dim, ~50ms, local)
**Fallback**: Hash-based embeddings (no dependencies)
**Optional**: OpenAI `text-embedding-3-small` (higher quality, paid)

### LLM Integration

**Primary**: OpenAI GPT-4o for enhanced parsing, feedback, and optimization
**Fallback**: Heuristic rule-based parsers (always available)

### Similarity Calculation

Cosine similarity between embeddings with FAISS vector search for efficient ranking.

### Why These Models

- **Cost**: Local models = zero cost; OpenAI = pay-as-needed
- **Performance**: Sub-100ms embeddings, async processing
- **Accuracy**: State-of-the-art semantic understanding
- **Reliability**: Multiple fallback layers, local processing
- **Privacy**: On-premises processing by default

## Sample Input

### Sample Resume (Text Format)

```
John Doe
john.doe@email.com | (555) 123-4567 | linkedin.com/in/johndoe | github.com/johndoe

PROFESSIONAL SUMMARY
Results-driven software engineer with 5+ years of experience in full-stack development.
Expertise in Python, JavaScript, cloud technologies, and building scalable applications.

SKILLS
Technical: Python, JavaScript, TypeScript, React, Node.js, FastAPI, PostgreSQL, MongoDB,
Docker, AWS, Kubernetes, Git, CI/CD, REST APIs, GraphQL
Soft: Communication, Teamwork, Problem-solving, Leadership

EXPERIENCE
Senior Software Engineer
TechCorp Inc. | San Francisco, CA | 2021 - Present
- Led development of microservices architecture serving 1M+ users
- Implemented CI/CD pipelines reducing deployment time by 60%
- Mentored junior developers and conducted code reviews

Software Engineer
StartupXYZ | Remote | 2019 - 2021
- Built RESTful APIs using FastAPI and PostgreSQL
- Developed React frontend with TypeScript
- Deployed applications on AWS using Docker and Kubernetes

EDUCATION
Bachelor of Science in Computer Science
University of Technology | 2015 - 2019
CGPA: 3.8/4.0

PROJECTS
E-Commerce Platform
- Built full-stack e-commerce platform with React and FastAPI
- Implemented payment processing with Stripe
- Deployed on AWS with auto-scaling

Task Management App
- Developed real-time task management application
- Used WebSocket for live updates
- Integrated with Google Calendar API

CERTIFICATIONS
AWS Certified Solutions Architect (2022)
Google Cloud Professional Developer (2021)
```

### Sample Job Description

```
Senior Full-Stack Engineer

We are looking for a Senior Full-Stack Engineer to join our growing team.

Required Skills:
- Python (FastAPI, Django)
- JavaScript/TypeScript
- React or similar frontend framework
- PostgreSQL or similar relational databases
- Docker and containerization
- AWS or similar cloud platforms
- Git and version control

Preferred Skills:
- Kubernetes
- GraphQL
- CI/CD pipelines
- Microservices architecture
- MongoDB or NoSQL databases

Requirements:
- 5+ years of professional software development experience
- 3+ years of experience with Python backend development
- 2+ years of experience with React frontend development
- Bachelor's degree in Computer Science or related field
- Experience with cloud deployment (AWS preferred)

Responsibilities:
- Design and develop scalable web applications
- Collaborate with cross-functional teams
- Mentor junior developers
- Implement best practices and coding standards
- Participate in code reviews and architectural decisions

Benefits:
- Competitive salary and equity
- Remote work flexibility
- Professional development budget
- Health insurance and 401(k)
```

### Sample Output

```json
{
  "analysis": {
    "match_percentage": 87.5,
    "matched_skills": ["python", "javascript", "typescript", "react", "postgresql", "docker", "aws", "git"],
    "missing_skills": ["django", "kubernetes", "graphql"],
    "hiring_recommendation": "strong_hire",
    "ai_confidence": 0.92
  },
  "ats_report": {
    "overall_score": 85.3,
    "skill_match_score": 88.9,
    "experience_match_score": 95.0,
    "education_match_score": 90.0
  },
  "feedback": {
    "strengths": ["Strong technical foundation", "Leadership experience", "Cloud deployment"],
    "weaknesses": ["Missing Django", "Limited Kubernetes", "No GraphQL"],
    "suggested_improvements": ["Gain Django experience", "Kubernetes certification", "Learn GraphQL"]
  }
}
```

### Score Interpretation

**Match Percentage**: 87.5%
- 85%+: Strong Hire
- 70-84%: Hire
- 55-69%: Maybe
- 40-54%: Lean No
- <40%: No Hire

**ATS Score**: 85.3/100 (90-100: Excellent, 75-89: Good, 60-74: Moderate, <60: Poor)

## Testing

### Manual Testing

1. **Perfect Match**: Senior Python Engineer resume + Senior Python Engineer JD → Match >90%, strong_hire
2. **Partial Match**: Mid-level developer + Senior role → Match 60-75%, maybe
3. **No Match**: Junior developer + Senior specialist → Match <40%, no_hire
4. **Missing Experience**: Strong skills, insufficient years → High skill, low experience score
5. **Overqualified**: Executive + Mid-level role → High scores, note overqualification
6. **Resume Gaps**: Employment gaps → Should parse and score appropriately
7. **Different Formats**: PDF/DOCX, various layouts → Consistent parsing
8. **International Resume**: Non-US format → Should handle international formats
9. **Technical Role**: Specialist + Niche role → High semantic similarity
10. **Leadership Role**: Management-focused + Technical leadership → Balanced scoring

### Automated Testing

```bash
# Run unit tests
pytest tests/unit -v

# Run API tests
pytest tests/api -v

# Run integration tests
pytest tests/integration -v

# Run all tests with coverage
pytest tests/ --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/test_ats_scoring.py -v
```

### API Testing with cURL

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test registration
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"TestPass1","full_name":"Test User"}'

# Test login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"test@example.com","password":"TestPass1"}'

# Test resume upload
curl -X POST http://localhost:8000/api/v1/resumes/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test_resume.pdf"

# Test job creation
curl -X POST http://localhost:8000/api/v1/jobs \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"title":"Test Role","raw_text":"Test job description text"}'

# Test analysis
curl -X POST http://localhost:8000/api/v1/analyze \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"resume_id":"RESUME_ID","job_description_id":"JOB_ID","generate_feedback":true}'
```

## Tradeoffs

**Accuracy vs Speed**: LLM parsing = higher accuracy + latency; Heuristic = faster + lower accuracy. Default to heuristic for real-time, LLM for batch.

**Cost vs Quality**: Local models = zero cost, 80-90% quality; OpenAI = ~$0.05-0.10 per analysis, 15-20% better accuracy.

**Token Usage**: Resume parsing (~2K tokens), JD analysis (~500), feedback (~1.5K), optimization (~3K). Caching reduces costs.

**Scalability**: Current: single-server, in-memory FAISS. Scale with: load balancers, distributed FAISS, Celery cluster, read replicas.

**Performance**: 100 resumes/sec parsing, 50 analyses/sec (local), 10 analyses/sec (LLM).

**Privacy**: Local processing by default (no external API calls). Optional cloud enhancement with consent.

## Future Improvements

**Short-term (3 months)**: Additional resume formats (RTF, TXT), multi-language support, candidate dashboard, batch processing.

**Medium-term (3-6 months)**: Advanced analytics (hiring trends, skill gaps), ATS integrations (Greenhouse, Lever), video interview analysis, skill assessment tests.

**Long-term (6-12 months)**: Custom ML models, knowledge graphs, real-time collaboration, mobile apps, enterprise features (SSO, audit trails).

**Technical**: Distributed caching, query optimization, APM monitoring, E2E testing, comprehensive documentation.

## Troubleshooting

**Database**: `docker compose ps db`, `docker compose logs db`, check `DATABASE_URL` in .env

**Redis**: `docker compose ps redis`, `redis-cli ping`, check `REDIS_URL`

**Import Errors**: `pip install -r requirements.txt --force-reinstall`, check Python 3.12+

**Celery**: `celery -A app.workers.celery_app.celery_app inspect active`, verify `CELERY_BROKER_URL`

**File Upload**: Check `storage/` permissions, verify `STORAGE_BACKEND=local`

**LLM API**: Verify `OPENAI_API_KEY`, test with `curl https://api.openai.com/v1/models`

**Frontend**: `cd frontend && rm -rf node_modules && npm install`, check Node 18+

**Debug**: Set `DEBUG=true`, `LOG_LEVEL=debug` in .env, view `docker compose logs -f api`

**Performance**: Check `docker compose stats`, add database indexes, enable caching

**Help**: API docs at `/docs`, GitHub Issues for bugs/features

## License

MIT License - See LICENSE file for details.

**Summary**:
- Free to use for personal and commercial projects
- No warranty or liability provided
- Attribution appreciated but not required
- Modifications and derivatives allowed

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request with description
5. Follow code style guidelines (Ruff formatting)

## Contact

For questions, support, or inquiries:
- GitHub Issues: https://github.com/your-org/ai-resume-screening/issues
- Email: support@example.com
- Documentation: https://docs.example.com

---

**Built with ❤️ for hiring teams everywhere**
