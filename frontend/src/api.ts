/** API client for the Resume Screening backend. */
import type { FixResumeResponse, ResumeRevisionListItem } from "./types/fixResume";


// Use environment variable for backend URL, fallback to relative path for development
const API_BASE = import.meta.env.VITE_API_URL || "";
const API = API_BASE ? `${API_BASE}/api/v1` : "/api/v1";

export type TokenResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
};

export type JobResponse = {
  id: string;
  title: string;
  company?: string;
  required_skills?: string[];
  preferred_skills?: string[];
  seniority_level?: string;
  min_experience_years?: number;
};

export type ResumeUploadResponse = {
  id: string;
  original_filename: string;
  parse_status: string;
  candidate_id?: string;
  is_duplicate: boolean;
};

export type AnalyzeResult = {
  analysis: {
    id: string;
    match_percentage: number;
    matched_skills?: string[];
    missing_skills?: string[];
    additional_skills?: string[];
    strengths?: string[];
    weaknesses?: string[];
    hiring_recommendation: string;
    semantic_similarity?: number;
    ai_confidence?: number;
  };
  ats_report: {
    id: string;
    overall_score: number;
    skill_match_score: number;
    experience_match_score: number;
    education_match_score: number;
    keyword_match_score: number;
    project_match_score: number;
    certification_match_score: number;
    score_explanations: Record<string, unknown>;
  };
  feedback?: {
    resume_summary?: string;
    candidate_summary?: string;
    strengths?: string[];
    weaknesses?: string[];
    missing_skills?: string[];
    suggested_improvements?: string[];
    interview_readiness?: string;
    hiring_recommendation?: string;
  } | null;
};

function authHeaders(token: string): HeadersInit {
  return {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  };
}

export class ApiError extends Error {
  status?: number;

  constructor(message: string, status?: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    const details = body?.error?.details;
    if (Array.isArray(details) && details.length) {
      const msgs = details
        .map((d: { msg?: string; ctx?: { error?: string } }) => d?.ctx?.error || d?.msg)
        .filter(Boolean);
      if (msgs.length) return msgs.join(". ");
    }
    return body?.error?.message || body?.detail || res.statusText;
  } catch {
    return res.statusText;
  }
}

export async function login(email: string, password: string): Promise<TokenResponse> {
  const res = await fetch(`${API}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.json();
}

export async function register(
  email: string,
  password: string,
  fullName: string
): Promise<void> {
  const res = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, full_name: fullName }),
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
}

export async function createJob(
  token: string,
  title: string,
  rawText: string,
  company?: string
): Promise<JobResponse> {
  const res = await fetch(`${API}/jobs`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ title, raw_text: rawText, company: company || null }),
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.json();
}

export async function uploadResume(
  token: string,
  file: File
): Promise<ResumeUploadResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API}/resumes/upload`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.json();
}

export async function analyze(
  token: string,
  resumeId: string,
  jobId: string
): Promise<AnalyzeResult> {
  const res = await fetch(`${API}/analyze`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({
      resume_id: resumeId,
      job_description_id: jobId,
      generate_feedback: true,
    }),
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.json();
}

export async function fixResume(
  token: string,
  resumeId: string,
  jobId: string
): Promise<FixResumeResponse> {
  const res = await fetch(`${API}/resumes/optimize-resume`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ resume_id: resumeId, job_description_id: jobId }),
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.json();
}

export async function listResumeRevisions(
  token: string,
  resumeId: string
): Promise<ResumeRevisionListItem[]> {
  const res = await fetch(`${API}/resumes/${resumeId}/revisions`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.json();
}

export async function setDefaultRevision(token: string, revisionId: string): Promise<void> {
  const res = await fetch(`${API}/resumes/revisions/${revisionId}/default`, {
    method: "POST",
    headers: authHeaders(token),
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
}

export async function downloadRevision(
  token: string,
  revisionId: string,
  format: "pdf" | "docx" | "txt"
): Promise<Blob> {
  const res = await fetch(`${API}/resumes/revisions/${revisionId}/download?format=${format}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new ApiError(await parseError(res), res.status);
  return res.blob();
}
