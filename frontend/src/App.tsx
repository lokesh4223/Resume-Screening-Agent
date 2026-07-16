import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  ApiError,
  type AnalyzeResult,
  analyze,
  createJob,
  login,
  register,
  uploadResume,
} from "./api";
import FixMyResumePanel from "./components/fix-resume/FixMyResumePanel";

const TOKEN_KEY = "vetted_token";
const EMAIL_KEY = "vetted_email";

function formatRec(value: string): string {
  return value.replaceAll("_", " ");
}

function scoreColorClass(score: number): string {
  if (score >= 75) return "ok";
  if (score >= 55) return "warn";
  return "danger";
}

export default function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [email, setEmail] = useState(() => localStorage.getItem(EMAIL_KEY) || "");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);

  const [jobTitle, setJobTitle] = useState("Senior Python Backend Engineer");
  const [company, setCompany] = useState("Acme Hiring");
  const [jobText, setJobText] = useState(
    `We are hiring a Senior Python Backend Engineer with 5+ years of experience.

Required skills: Python, FastAPI, PostgreSQL, Docker, AWS
Preferred: Kubernetes, Machine Learning, NLP, LangChain

Responsibilities:
- Design and build scalable APIs
- Collaborate with ML engineers on LLM features
- Own CI/CD, observability, and production reliability

Education: Bachelor's degree in Computer Science or related field.
Nice to have: AWS Certified Solutions Architect.`
  );

  const [file, setFile] = useState<File | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [resumeId, setResumeId] = useState<string | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);

  useEffect(() => {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
      if (email) localStorage.setItem(EMAIL_KEY, email);
    } else {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(EMAIL_KEY);
    }
  }, [token, email]);

  const canScreen = useMemo(
    () => Boolean(token && file && jobTitle.trim() && jobText.trim().length >= 50 && !busy),
    [token, file, jobTitle, jobText, busy]
  );

  const logout = () => {
    setToken(null);
    setEmail("");
    setPassword("");
    setFullName("");
    setFile(null);
    setResult(null);
    setResumeId(null);
    setJobId(null);
    setStatus("");
    setError("");
    setAuthError("");
    setAuthMode("login");
  };

  const onAuth = async (e: FormEvent) => {
    e.preventDefault();
    setAuthBusy(true);
    setAuthError("");
    const trimmedEmail = email.trim().toLowerCase();
    try {
      if (authMode === "register") {
        await register(trimmedEmail, password, fullName.trim() || "Recruiter");
      }
      const tokens = await login(trimmedEmail, password);
      setEmail(trimmedEmail);
      setToken(tokens.access_token);
      setPassword("");
    } catch (err) {
      setAuthError(
        err instanceof Error
          ? err.message
          : authMode === "register"
            ? "Could not create account"
            : "Login failed"
      );
    } finally {
      setAuthBusy(false);
    }
  };

  const onFiles = useCallback((list: FileList | null) => {
    if (!list || !list.length) return;
    const next = list[0];
    const ext = next.name.split(".").pop()?.toLowerCase();
    if (ext !== "pdf" && ext !== "docx") {
      setError("Only PDF or DOCX resumes are supported.");
      return;
    }
    setError("");
    setFile(next);
    setResult(null);
    setResumeId(null);
    setJobId(null);
  }, []);

  const runScreening = async () => {
    if (!token || !file) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setStatus("Creating job description…");
      const job = await createJob(token, jobTitle.trim(), jobText.trim(), company.trim() || undefined);

      setStatus("Uploading & parsing resume…");
      const resume = await uploadResume(token, file);

      setStatus("Running ATS scoring & AI matching…");
      const analysis = await analyze(token, resume.id, job.id);
      setResult(analysis);
      setResumeId(resume.id);
      setJobId(job.id);
      setStatus("Screening complete.");
    } catch (err) {
      const message = err instanceof Error ? err.message : "Screening failed";
      const isAuthFailure =
        (err instanceof ApiError && (err.status === 401 || err.status === 403)) ||
        /invalid|expired|unauthorized|forbidden|authentication|required/i.test(message);

      if (isAuthFailure) {
        logout();
        setAuthError("Your session expired or was rejected. Please sign in again.");
      } else {
        setError(message);
      }
      setStatus("");
    } finally {
      setBusy(false);
    }
  };

  if (!token) {
    return (
      <div className="login-gate">
        <form className="login-card" onSubmit={onAuth}>
          <div className="brand-mark">VETTED</div>
          <p>
            {authMode === "login"
              ? "Sign in with your account to screen resumes."
              : "Create an account to start screening resumes."}
          </p>
          <div className="auth-tabs" role="tablist">
            <button
              type="button"
              className={`auth-tab${authMode === "login" ? " active" : ""}`}
              onClick={() => {
                setAuthMode("login");
                setAuthError("");
              }}
            >
              Sign in
            </button>
            <button
              type="button"
              className={`auth-tab${authMode === "register" ? " active" : ""}`}
              onClick={() => {
                setAuthMode("register");
                setAuthError("");
              }}
            >
              Create account
            </button>
          </div>
          <div className="stack">
            {authMode === "register" ? (
              <label className="field">
                Full name
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  type="text"
                  placeholder="Your name"
                  autoComplete="name"
                />
              </label>
            ) : null}
            <label className="field">
              Email
              <input
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                type="email"
                required
                placeholder="you@company.com"
                autoComplete="email"
              />
            </label>
            <label className="field">
              Password
              <input
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                type="password"
                required
                minLength={8}
                placeholder="e.g. DemoPass1"
                autoComplete={authMode === "login" ? "current-password" : "new-password"}
              />
            </label>
            {authMode === "register" ? (
              <p className="field-hint">Use 8+ characters with an uppercase letter and a number.</p>
            ) : null}
            {authError ? <div className="status-bar error">{authError}</div> : null}
            <button className="btn btn-primary" type="submit" disabled={authBusy}>
              {authBusy
                ? authMode === "register"
                  ? "Creating account…"
                  : "Signing in…"
                : authMode === "register"
                  ? "Create account & continue"
                  : "Sign in"}
            </button>
          </div>
        </form>
      </div>
    );
  }

  const ats = result?.ats_report;
  const match = result?.analysis;
  const feedback = result?.feedback;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">VETTED</div>
          <div className="brand-tag">AI resume screening for hiring teams</div>
        </div>
        <div className="session-pill">
          <span>
            Signed in as <strong>{email || "user"}</strong>
          </span>
          <button className="btn btn-ghost" type="button" onClick={logout}>
            Log out
          </button>
        </div>
      </header>

      <div className="hero-line">
        <h1>Drop a resume. Paste the role. Get an ATS-ready match.</h1>
        <p>
          Upload PDF or DOCX, describe the job, and VETTED scores skills, experience, education,
          and keywords — then explains what to hire for.
        </p>
      </div>

      <section className="workspace">
        <div className="panel">
          <div className="panel-head">
            <h2>Job description</h2>
            <span>Required · preferred · seniority</span>
          </div>
          <label className="field">
            Role title
            <input value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} placeholder="e.g. Senior Backend Engineer" />
          </label>
          <label className="field">
            Company
            <input value={company} onChange={(e) => setCompany(e.target.value)} placeholder="Optional" />
          </label>
          <label className="field">
            Full job description
            <textarea
              value={jobText}
              onChange={(e) => setJobText(e.target.value)}
              placeholder="Paste the complete job description (at least 50 characters)…"
            />
          </label>
        </div>

        <div className="panel">
          <div className="panel-head">
            <h2>Resume</h2>
            <span>PDF or DOCX · max 10 MB</span>
          </div>
          <div
            className={`dropzone${dragActive ? " active" : ""}${file ? " has-file" : ""}`}
            onDragEnter={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={(e) => {
              e.preventDefault();
              setDragActive(false);
            }}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              onFiles(e.dataTransfer.files);
            }}
            onClick={() => document.getElementById("resume-input")?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                document.getElementById("resume-input")?.click();
              }
            }}
          >
            <div className="drop-icon">↑</div>
            <strong>{file ? "Resume ready" : "Drag & drop resume here"}</strong>
            <p>{file ? "Click to replace file" : "or click to browse from your computer"}</p>
            {file ? <div className="file-chip">{file.name}</div> : null}
            <input
              id="resume-input"
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              hidden
              onChange={(e) => onFiles(e.target.files)}
            />
          </div>
        </div>
      </section>

      <div className="actions">
        <button className="btn btn-primary" type="button" disabled={!canScreen} onClick={runScreening}>
          {busy ? "Screening…" : "Screen candidate"}
        </button>
        <button
          className="btn btn-ghost"
          type="button"
          disabled={busy}
          onClick={() => {
            setFile(null);
            setJobTitle("");
            setCompany("");
            setJobText("");
            setResult(null);
            setResumeId(null);
            setJobId(null);
            setStatus("");
            setError("");
          }}
        >
          Clear all
        </button>
      </div>

      <div className={`status-bar${error ? " error" : ""}`}>{error || status}</div>

      {result && ats && match ? (
        <section className="results">
          <div className="score-row">
            <div className="score-tile">
              <div className="label">Match</div>
              <div className={`value ${scoreColorClass(match.match_percentage)}`}>
                {Math.round(match.match_percentage)}%
              </div>
            </div>
            <div className="score-tile">
              <div className="label">ATS score</div>
              <div className={`value ${scoreColorClass(ats.overall_score)}`}>
                {Math.round(ats.overall_score)}
              </div>
            </div>
            <div className="score-tile">
              <div className="label">AI confidence</div>
              <div className="value">
                {Math.round((match.ai_confidence ?? 0) * 100)}%
              </div>
            </div>
            <div className="score-tile rec">
              <div className="label">Recommendation</div>
              <div className="value">{formatRec(match.hiring_recommendation)}</div>
            </div>
          </div>

          <div className="detail-grid">
            <div className="detail-block">
              <h3>Skills overlap</h3>
              <div className="chip-list">
                {(match.matched_skills || []).map((s) => (
                  <span className="chip" key={`m-${s}`}>
                    {s}
                  </span>
                ))}
                {(match.missing_skills || []).map((s) => (
                  <span className="chip miss" key={`x-${s}`}>
                    missing · {s}
                  </span>
                ))}
                {(match.additional_skills || []).slice(0, 8).map((s) => (
                  <span className="chip extra" key={`a-${s}`}>
                    + {s}
                  </span>
                ))}
              </div>
              <div className="meter" style={{ marginTop: "1.1rem" }}>
                {[
                  ["Skills", ats.skill_match_score],
                  ["Experience", ats.experience_match_score],
                  ["Education", ats.education_match_score],
                  ["Keywords", ats.keyword_match_score],
                  ["Projects", ats.project_match_score],
                  ["Certs", ats.certification_match_score],
                ].map(([label, value]) => (
                  <div className="meter-row" key={String(label)}>
                    <span>{label}</span>
                    <div className="meter-track">
                      <div className="meter-fill" style={{ width: `${Number(value)}%` }} />
                    </div>
                    <span>{Math.round(Number(value))}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="detail-block">
              <h3>Recruiter notes</h3>
              {feedback?.candidate_summary || feedback?.resume_summary ? (
                <p style={{ marginTop: 0, color: "var(--mist)", lineHeight: 1.55 }}>
                  {feedback.candidate_summary || feedback.resume_summary}
                </p>
              ) : null}
              <h3 style={{ marginTop: "1rem" }}>Strengths</h3>
              <ul className="bullet-list">
                {(feedback?.strengths || match.strengths || []).slice(0, 6).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <h3 style={{ marginTop: "1rem" }}>Gaps</h3>
              <ul className="bullet-list">
                {(feedback?.weaknesses || match.weaknesses || []).slice(0, 6).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          {token && resumeId && jobId ? (
            <FixMyResumePanel token={token} resumeId={resumeId} jobId={jobId} />
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
