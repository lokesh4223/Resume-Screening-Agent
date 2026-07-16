export type KeywordStatus = {
  keyword: string;
  status: "added" | "missing" | "optional" | string;
};

export type StrengthAnalysis = {
  technical_skills: number;
  projects: number;
  experience: number;
  education: number;
  formatting: number;
};

export type JobMatchBreakdown = {
  overall: number;
  skills: number;
  experience: number;
  education: number;
  projects: number;
};

export type ResumeComparison = {
  ats_score: { old: number; new: number };
  keywords_added: string[];
  section_improvements: { original: string[]; improved: string[] };
  ai_confidence: number;
  ai_confidence_message: string;
  job_match: JobMatchBreakdown;
  ats_compatibility: string[];
  recommendations: string[];
  missing_keywords: KeywordStatus[];
  strength_analysis: StrengthAnalysis;
  ai_suggestions: {
    professional_summary?: string;
    project_descriptions?: string[];
    internship_description?: string;
    skills_ordering?: string[];
    achievements?: string[];
  };
};

export type ResumeRevision = {
  id: string;
  resume_id: string;
  job_description_id?: string | null;
  version_number: number;
  original_text: string;
  improved_text: string;
  original_ats_score: number;
  improved_ats_score: number;
  ai_confidence: number;
  job_match_score: number;
  recommendations?: string[] | null;
  missing_keywords?: KeywordStatus[] | null;
  comparison_data?: ResumeComparison | null;
  is_default: boolean;
  created_at: string;
};

export type ResumeRevisionListItem = {
  id: string;
  resume_id: string;
  version_number: number;
  original_ats_score: number;
  improved_ats_score: number;
  ai_confidence: number;
  job_match_score: number;
  is_default: boolean;
  created_at: string;
};

export type FixResumeResponse = {
  revision: ResumeRevision;
  comparison: ResumeComparison;
};
