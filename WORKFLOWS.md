# Component Diagrams

This document contains component diagrams for the AI Resume Screening Agent system architecture.

## Entity Relationship Diagram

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

## System Architecture Component Diagram

```mermaid
graph TB
    subgraph "Frontend Layer"
        FE1[React UI]
        FE2[API Client]
        FE3[State Management]
    end
    
    subgraph "API Layer"
        API1[FastAPI Endpoints]
        API2[Authentication Middleware]
        API3[Rate Limiting]
        API4[Request Validation]
    end
    
    subgraph "Service Layer"
        SVC1[ResumeService]
        SVC2[JobService]
        SVC3[ScreeningService]
        SVC4[ResumeFixService]
        SVC5[AuthService]
    end
    
    subgraph "AI Layer"
        AI1[Resume Parser]
        AI2[JD Parser]
        AI3[Embedding Service]
        AI4[LLM Client]
        AI5[ATS Scoring Engine]
        AI6[Semantic Matcher]
        AI7[Resume Improver]
    end
    
    subgraph "Repository Layer"
        REP1[User Repository]
        REP2[Resume Repository]
        REP3[Job Repository]
        REP4[Analysis Repository]
    end
    
    subgraph "Data Layer"
        DB[(PostgreSQL)]
        REDIS[(Redis)]
        STORAGE[File Storage]
    end
    
    subgraph "Background Processing"
        CELERY[Celery Workers]
        QUEUE[Task Queue]
    end
    
    FE2 --> API1
    API1 --> API2
    API1 --> API3
    API1 --> API4
    API1 --> SVC1
    API1 --> SVC2
    API1 --> SVC3
    API1 --> SVC4
    API1 --> SVC5
    SVC1 --> AI1
    SVC1 --> AI3
    SVC2 --> AI2
    SVC3 --> AI5
    SVC3 --> AI6
    SVC4 --> AI7
    SVC1 --> REP2
    SVC2 --> REP3
    SVC3 --> REP4
    SVC5 --> REP1
    REP1 --> DB
    REP2 --> DB
    REP3 --> DB
    REP4 --> DB
    AI3 --> REDIS
    AI4 --> REDIS
    API3 --> REDIS
    SVC1 --> STORAGE
    SVC1 --> QUEUE
    SVC3 --> QUEUE
    QUEUE --> CELERY
    CELERY --> AI1
    CELERY --> AI5
    CELERY --> AI6
    
    style FE1 fill:#e1f5ff
    style FE2 fill:#e1f5ff
    style FE3 fill:#e1f5ff
    style API1 fill:#fff9c4
    style API2 fill:#fff9c4
    style API3 fill:#fff9c4
    style API4 fill:#fff9c4
    style SVC1 fill:#fff9c4
    style SVC2 fill:#fff9c4
    style SVC3 fill:#fff9c4
    style SVC4 fill:#fff9c4
    style SVC5 fill:#fff9c4
    style AI1 fill:#e8f5e9
    style AI2 fill:#e8f5e9
    style AI3 fill:#e8f5e9
    style AI4 fill:#e8f5e9
    style AI5 fill:#e8f5e9
    style AI6 fill:#e8f5e9
    style AI7 fill:#e8f5e9
    style REP1 fill:#f3e5f5
    style REP2 fill:#f3e5f5
    style REP3 fill:#f3e5f5
    style REP4 fill:#f3e5f5
    style DB fill:#f3e5f5
    style REDIS fill:#f3e5f5
    style STORAGE fill:#f3e5f5
    style CELERY fill:#ffe0b2
    style QUEUE fill:#ffe0b2
```

## Resume Screening Component Diagram

```mermaid
graph TB
    subgraph "Input Components"
        IN1[Resume Upload]
        IN2[Job Description Input]
        IN3[User Authentication]
    end
    
    subgraph "Processing Components"
        PROC1[Document Extractor]
        PROC2[Resume Parser]
        PROC3[JD Parser]
        PROC4[ATS Scoring Engine]
        PROC5[Embedding Generator]
        PROC6[Semantic Matcher]
        PROC7[Feedback Generator]
    end
    
    subgraph "Storage Components"
        STOR1[Resume Storage]
        STOR2[JD Storage]
        STOR3[Analysis Storage]
        STOR4[FAISS Index]
    end
    
    subgraph "Output Components"
        OUT1[Match Results]
        OUT2[ATS Report]
        OUT3[Recruiter Feedback]
        OUT4[Ranking List]
    end
    
    IN1 --> PROC1
    IN1 --> PROC2
    IN2 --> PROC3
    IN3 --> IN1
    IN3 --> IN2
    PROC1 --> STOR1
    PROC2 --> STOR1
    PROC3 --> STOR2
    PROC2 --> PROC4
    PROC3 --> PROC4
    PROC2 --> PROC5
    PROC3 --> PROC5
    PROC5 --> STOR4
    PROC5 --> PROC6
    PROC4 --> OUT2
    PROC6 --> OUT1
    PROC4 --> OUT1
    PROC6 --> STOR3
    PROC4 --> STOR3
    PROC7 --> OUT3
    PROC4 --> PROC7
    PROC6 --> PROC7
    STOR4 --> OUT4
    
    style IN1 fill:#e1f5ff
    style IN2 fill:#e1f5ff
    style IN3 fill:#e1f5ff
    style PROC1 fill:#fff9c4
    style PROC2 fill:#fff9c4
    style PROC3 fill:#fff9c4
    style PROC4 fill:#fff9c4
    style PROC5 fill:#fff9c4
    style PROC6 fill:#fff9c4
    style PROC7 fill:#fff9c4
    style STOR1 fill:#f3e5f5
    style STOR2 fill:#f3e5f5
    style STOR3 fill:#f3e5f5
    style STOR4 fill:#f3e5f5
    style OUT1 fill:#c8e6c9
    style OUT2 fill:#c8e6c9
    style OUT3 fill:#c8e6c9
    style OUT4 fill:#c8e6c9
```

## ATS Scoring Component Diagram

```mermaid
graph TB
    subgraph "Input Data"
        ATSIN1[Resume Data]
        ATSIN2[Job Description]
        ATSIN3[Skill Taxonomy]
    end
    
    subgraph "Scoring Components"
        ATSS1[Skills Scorer]
        ATSS2[Experience Scorer]
        ATSS3[Education Scorer]
        ATSS4[Keyword Scorer]
        ATSS5[Project Scorer]
        ATSS6[Certification Scorer]
        ATSS7[Score Aggregator]
    end
    
    subgraph "Output Components"
        ATSOUT1[Component Scores]
        ATSOUT2[Overall Score]
        ATSOUT3[Score Explanations]
    end
    
    ATSIN1 --> ATSS1
    ATSIN2 --> ATSS1
    ATSIN3 --> ATSS1
    ATSIN1 --> ATSS2
    ATSIN2 --> ATSS2
    ATSIN1 --> ATSS3
    ATSIN2 --> ATSS3
    ATSIN1 --> ATSS4
    ATSIN2 --> ATSS4
    ATSIN1 --> ATSS5
    ATSIN2 --> ATSS5
    ATSIN1 --> ATSS6
    ATSIN2 --> ATSS6
    ATSS1 --> ATSS7
    ATSS2 --> ATSS7
    ATSS3 --> ATSS7
    ATSS4 --> ATSS7
    ATSS5 --> ATSS7
    ATSS6 --> ATSS7
    ATSS1 --> ATSOUT1
    ATSS2 --> ATSOUT1
    ATSS3 --> ATSOUT1
    ATSS4 --> ATSOUT1
    ATSS5 --> ATSOUT1
    ATSS6 --> ATSOUT1
    ATSS7 --> ATSOUT2
    ATSS7 --> ATSOUT3
    
    style ATSIN1 fill:#e1f5ff
    style ATSIN2 fill:#e1f5ff
    style ATSIN3 fill:#e1f5ff
    style ATSS1 fill:#fff9c4
    style ATSS2 fill:#fff9c4
    style ATSS3 fill:#fff9c4
    style ATSS4 fill:#fff9c4
    style ATSS5 fill:#fff9c4
    style ATSS6 fill:#fff9c4
    style ATSS7 fill:#fff9c4
    style ATSOUT1 fill:#c8e6c9
    style ATSOUT2 fill:#c8e6c9
    style ATSOUT3 fill:#c8e6c9
```

## Resume Optimization Component Diagram

```mermaid
graph TB
    subgraph "Input Components"
        OPTIN1[Original Resume]
        OPTIN2[Job Analysis]
        OPTIN3[User Preferences]
    end
    
    subgraph "Analysis Components"
        OPTA1[Gap Analyzer]
        OPTA2[Keyword Extractor]
        OPTA3[ATS Evaluator]
    end
    
    subgraph "Optimization Components"
        OPTO1[Resume Improver]
        OPTO2[Formatter]
        OPTO3[Keyword Inserter]
    end
    
    subgraph "Validation Components"
        OPTV1[ATS Scorer]
        OPTV2[Quality Checker]
        OPTV3[Comparison Engine]
    end
    
    subgraph "Output Components"
        OPTOUT1[Improved Resume]
        OPTOUT2[Comparison Report]
        OPTOUT3[Revision History]
    end
    
    OPTIN1 --> OPTA1
    OPTIN2 --> OPTA1
    OPTA1 --> OPTA2
    OPTA2 --> OPTO1
    OPTIN3 --> OPTO1
    OPTO1 --> OPTO2
    OPTO2 --> OPTO3
    OPTA2 --> OPTO3
    OPTO3 --> OPTV1
    OPTIN1 --> OPTV3
    OPTO3 --> OPTV3
    OPTV1 --> OPTV2
    OPTV2 --> OPTOUT1
    OPTV3 --> OPTOUT2
    OPTV1 --> OPTOUT2
    OPTOUT1 --> OPTOUT3
    
    style OPTIN1 fill:#e1f5ff
    style OPTIN2 fill:#e1f5ff
    style OPTIN3 fill:#e1f5ff
    style OPTA1 fill:#fff9c4
    style OPTA2 fill:#fff9c4
    style OPTA3 fill:#fff9c4
    style OPTO1 fill:#e8f5e9
    style OPTO2 fill:#e8f5e9
    style OPTO3 fill:#e8f5e9
    style OPTV1 fill:#f3e5f5
    style OPTV2 fill:#f3e5f5
    style OPTV3 fill:#f3e5f5
    style OPTOUT1 fill:#c8e6c9
    style OPTOUT2 fill:#c8e6c9
    style OPTOUT3 fill:#c8e6c9
```

## Authentication Component Diagram

```mermaid
graph TB
    subgraph "Client Components"
        AUTHC1[User Interface]
        AUTHC2[Token Storage]
    end
    
    subgraph "API Components"
        AUTHA1[Auth Endpoints]
        AUTHA2[Token Validator]
        AUTHA3[Permission Checker]
    end
    
    subgraph "Service Components"
        AUTHS1[AuthService]
        AUTHS2[Token Generator]
        AUTHS3[Password Hasher]
    end
    
    subgraph "Data Components"
        AUTHD1[User Repository]
        AUTHD2[Token Repository]
        AUTHD3[Session Store]
    end
    
    subgraph "Security Components"
        AUTHSEC1[JWT Handler]
        AUTHSEC2[Rate Limiter]
        AUTHSEC3[CSRF Protection]
    end
    
    AUTHC1 --> AUTHA1
    AUTHC2 --> AUTHA2
    AUTHA1 --> AUTHS1
    AUTHA2 --> AUTHSEC1
    AUTHA3 --> AUTHSEC1
    AUTHS1 --> AUTHS3
    AUTHS1 --> AUTHS2
    AUTHS1 --> AUTHD1
    AUTHS2 --> AUTHD2
    AUTHSEC1 --> AUTHD3
    AUTHA2 --> AUTHA3
    AUTHA1 --> AUTHSEC2
    AUTHA1 --> AUTHSEC3
    AUTHS2 --> AUTHC2
    
    style AUTHC1 fill:#e1f5ff
    style AUTHC2 fill:#e1f5ff
    style AUTHA1 fill:#fff9c4
    style AUTHA2 fill:#fff9c4
    style AUTHA3 fill:#fff9c4
    style AUTHS1 fill:#fff9c4
    style AUTHS2 fill:#fff9c4
    style AUTHS3 fill:#fff9c4
    style AUTHD1 fill:#f3e5f5
    style AUTHD2 fill:#f3e5f5
    style AUTHD3 fill:#f3e5f5
    style AUTHSEC1 fill:#ffe0b2
    style AUTHSEC2 fill:#ffe0b2
    style AUTHSEC3 fill:#ffe0b2
```

## Data Access Component Diagram

```mermaid
graph TB
    subgraph "Service Layer"
        DAS1[ResumeService]
        DAS2[JobService]
        DAS3[UserService]
        DAS4[AnalysisService]
    end
    
    subgraph "Repository Layer"
        DAR1[BaseRepository]
        DAR2[UserRepository]
        DAR3[ResumeRepository]
        DAR4[JobRepository]
        DAR5[AnalysisRepository]
    end
    
    subgraph "ORM Layer"
        DORM1[SQLAlchemy Models]
        DORM2[Session Manager]
        DORM3[Query Builder]
    end
    
    subgraph "Database Layer"
        DDB[(PostgreSQL)]
        DDB1[Connection Pool]
        DDB2[Transaction Manager]
    end
    
    DAS1 --> DAR3
    DAS2 --> DAR4
    DAS3 --> DAR2
    DAS4 --> DAR5
    DAR2 --> DAR1
    DAR3 --> DAR1
    DAR4 --> DAR1
    DAR5 --> DAR1
    DAR1 --> DORM1
    DAR1 --> DORM2
    DORM1 --> DORM3
    DORM2 --> DDB1
    DORM3 --> DDB1
    DDB1 --> DDB2
    DDB2 --> DDB
    
    style DAS1 fill:#e1f5ff
    style DAS2 fill:#e1f5ff
    style DAS3 fill:#e1f5ff
    style DAS4 fill:#e1f5ff
    style DAR1 fill:#fff9c4
    style DAR2 fill:#fff9c4
    style DAR3 fill:#fff9c4
    style DAR4 fill:#fff9c4
    style DAR5 fill:#fff9c4
    style DORM1 fill:#e8f5e9
    style DORM2 fill:#e8f5e9
    style DORM3 fill:#e8f5e9
    style DDB fill:#f3e5f5
    style DDB1 fill:#f3e5f5
    style DDB2 fill:#f3e5f5
```

## AI Processing Component Diagram

```mermaid
graph TB
    subgraph "Input Components"
        AIIN1[Resume Text]
        AIIN2[JD Text]
        AIIN3[Configuration]
    end
    
    subgraph "Embedding Components"
        AIE1[Embedding Service]
        AIE2[SentenceTransformers]
        AIE3[OpenAI Embeddings]
        AIE4[Hash Fallback]
    end
    
    subgraph "LLM Components"
        AILL1[LLM Client]
        AILL2[OpenAI GPT-4o]
        AILL3[Prompt Manager]
        AILL4[Response Parser]
    end
    
    subgraph "Vector Components"
        AIV1[FAISS Index]
        AIV2[Vector Store]
        AIV3[Similarity Search]
    end
    
    subgraph "Output Components"
        AIOUT1[Embeddings]
        AIOUT2[Parsed Data]
        AIOUT3[Feedback]
        AIOUT4[Similarity Scores]
    end
    
    AIIN1 --> AIE1
    AIIN2 --> AIE1
    AIIN3 --> AIE1
    AIE1 --> AIE2
    AIE1 --> AIE3
    AIE1 --> AIE4
    AIE2 --> AIOUT1
    AIE3 --> AIOUT1
    AIE4 --> AIOUT1
    AIIN1 --> AILL1
    AIIN2 --> AILL1
    AIIN3 --> AILL3
    AILL1 --> AILL2
    AILL1 --> AILL4
    AILL2 --> AIOUT2
    AILL2 --> AIOUT3
    AIOUT1 --> AIV1
    AIV1 --> AIV2
    AIV2 --> AIV3
    AIV3 --> AIOUT4
    
    style AIIN1 fill:#e1f5ff
    style AIIN2 fill:#e1f5ff
    style AIIN3 fill:#e1f5ff
    style AIE1 fill:#fff9c4
    style AIE2 fill:#fff9c4
    style AIE3 fill:#fff9c4
    style AIE4 fill:#fff9c4
    style AILL1 fill:#e8f5e9
    style AILL2 fill:#e8f5e9
    style AILL3 fill:#e8f5e9
    style AILL4 fill:#e8f5e9
    style AIV1 fill:#f3e5f5
    style AIV2 fill:#f3e5f5
    style AIV3 fill:#f3e5f5
    style AIOUT1 fill:#c8e6c9
    style AIOUT2 fill:#c8e6c9
    style AIOUT3 fill:#c8e6c9
    style AIOUT4 fill:#c8e6c9
```

## Background Processing Component Diagram

```mermaid
graph TB
    subgraph "Task Creation"
        BGTC1[API Request]
        BGTC2[Task Creator]
        BGTC3[Task Queue]
    end
    
    subgraph "Worker Components"
        BGW1[Celery Worker]
        BGW2[Task Executor]
        BGW3[Result Handler]
    end
    
    subgraph "Task Types"
        BGT1[Resume Parsing]
        BGT2[ATS Scoring]
        BGT3[Candidate Ranking]
        BGT4[Resume Optimization]
    end
    
    subgraph "Storage Components"
        BGS1[Task Store]
        BGS2[Result Store]
        BGS3[Error Log]
    end
    
    subgraph "Monitoring Components"
        BGM1[Task Monitor]
        BGM2[Health Checker]
        BGM3[Retry Manager]
    end
    
    BGTC1 --> BGTC2
    BGTC2 --> BGTC3
    BGTC3 --> BGW1
    BGW1 --> BGW2
    BGW2 --> BGT1
    BGW2 --> BGT2
    BGW2 --> BGT3
    BGW2 --> BGT4
    BGW2 --> BGW3
    BGW3 --> BGS2
    BGW2 --> BGS1
    BGW2 --> BGS3
    BGM1 --> BGW1
    BGM2 --> BGW1
    BGM3 --> BGW2
    
    style BGTC1 fill:#e1f5ff
    style BGTC2 fill:#e1f5ff
    style BGTC3 fill:#e1f5ff
    style BGW1 fill:#fff9c4
    style BGW2 fill:#fff9c4
    style BGW3 fill:#fff9c4
    style BGT1 fill:#e8f5e9
    style BGT2 fill:#e8f5e9
    style BGT3 fill:#e8f5e9
    style BGT4 fill:#e8f5e9
    style BGS1 fill:#f3e5f5
    style BGS2 fill:#f3e5f5
    style BGS3 fill:#f3e5f5
    style BGM1 fill:#ffe0b2
    style BGM2 fill:#ffe0b2
    style BGM3 fill:#ffe0b2
```

## Deployment Component Diagram

```mermaid
graph TB
    subgraph "Development"
        DEV1[Local Environment]
        DEV2[Docker Compose]
        DEV3[Hot Reload]
    end
    
    subgraph "CI/CD"
        CICD1[GitHub Actions]
        CICD2[ automated Tests]
        CICD3[Build Pipeline]
        CICD4[Docker Registry]
    end
    
    subgraph "Production"
        PROD1[Load Balancer]
        PROD2[API Servers]
        PROD3[Worker Nodes]
        PROD4[Database Cluster]
        PROD5[Redis Cluster]
    end
    
    subgraph "Infrastructure"
        INFRA1[Cloud Provider]
        INFRA2[CDN]
        INFRA3[Monitoring]
        INFRA4[Logging]
    end
    
    DEV1 --> DEV2
    DEV2 --> DEV3
    DEV3 --> CICD1
    CICD1 --> CICD2
    CICD2 --> CICD3
    CICD3 --> CICD4
    CICD4 --> PROD1
    PROD1 --> PROD2
    PROD1 --> PROD3
    PROD2 --> PROD4
    PROD3 --> PROD4
    PROD2 --> PROD5
    PROD3 --> PROD5
    PROD1 --> INFRA2
    PROD2 --> INFRA3
    PROD3 --> INFRA3
    PROD4 --> INFRA4
    PROD5 --> INFRA4
    INFRA1 --> PROD1
    
    style DEV1 fill:#e1f5ff
    style DEV2 fill:#e1f5ff
    style DEV3 fill:#e1f5ff
    style CICD1 fill:#fff9c4
    style CICD2 fill:#fff9c4
    style CICD3 fill:#fff9c4
    style CICD4 fill:#fff9c4
    style PROD1 fill:#e8f5e9
    style PROD2 fill:#e8f5e9
    style PROD3 fill:#e8f5e9
    style PROD4 fill:#e8f5e9
    style PROD5 fill:#e8f5e9
    style INFRA1 fill:#f3e5f5
    style INFRA2 fill:#f3e5f5
    style INFRA3 fill:#f3e5f5
    style INFRA4 fill:#f3e5f5
```
