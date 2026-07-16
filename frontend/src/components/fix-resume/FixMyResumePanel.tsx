import { motion, AnimatePresence } from "framer-motion";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useFixResume } from "../../hooks/useFixResume";
import type { ResumeComparison } from "../../types/fixResume";

type Props = {
  token: string;
  resumeId: string;
  jobId: string;
};

function Stars({ count }: { count: number }) {
  return (
    <span className="star-rating" aria-label={`${count} out of 5 stars`}>
      {Array.from({ length: 5 }, (_, i) => (
        <span key={i} className={i < count ? "star filled" : "star"}>
          ★
        </span>
      ))}
    </span>
  );
}

function CircularProgress({ value, label }: { value: number; label: string }) {
  const data = [
    { name: "score", value },
    { name: "rest", value: 100 - value },
  ];
  return (
    <div className="circular-progress">
      <ResponsiveContainer width={120} height={120}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            innerRadius={38}
            outerRadius={52}
            startAngle={90}
            endAngle={-270}
            dataKey="value"
            stroke="none"
          >
            <Cell fill="var(--accent)" />
            <Cell fill="rgba(232,245,228,0.08)" />
          </Pie>
        </PieChart>
      </ResponsiveContainer>
      <div className="circular-progress-label">
        <strong>{Math.round(value)}%</strong>
        <span>{label}</span>
      </div>
    </div>
  );
}

function ComparisonView({
  comparison,
  originalText,
  improvedText,
  revisionId,
  resumeId,
  onDownload,
  onCopy,
  onSaveDefault,
}: {
  comparison: ResumeComparison;
  originalText: string;
  improvedText: string;
  revisionId: string;
  resumeId: string;
  onDownload: (id: string, fmt: "pdf" | "docx" | "txt") => Promise<void>;
  onCopy: (text: string) => Promise<void>;
  onSaveDefault: (id: string, resumeId: string) => Promise<void>;
}) {
  const [copied, setCopied] = useState(false);
  const jobMatchData = [
    { name: "Skills", value: comparison.job_match.skills },
    { name: "Experience", value: comparison.job_match.experience },
    { name: "Education", value: comparison.job_match.education },
    { name: "Projects", value: comparison.job_match.projects },
  ];

  const strengthEntries = Object.entries(comparison.strength_analysis) as [string, number][];

  return (
    <motion.div
      className="fix-resume-results"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      <div className="fix-resume-preview-grid">
        <div className="fix-resume-preview-card">
          <h3>Original Resume</h3>
          <pre className="resume-preview-text">{originalText}</pre>
        </div>
        <div className="fix-resume-preview-card improved">
          <h3>AI Improved Resume</h3>
          <pre className="resume-preview-text">{improvedText}</pre>
        </div>
      </div>

      <div className="fix-resume-metrics-grid">
        <div className="fix-metric-card">
          <h4>ATS Score</h4>
          <div className="ats-compare">
            <div className="ats-compare-row">
              <span>Old Resume</span>
              <div className="meter-track wide">
                <motion.div
                  className="meter-fill old"
                  initial={{ width: 0 }}
                  animate={{ width: `${comparison.ats_score.old}%` }}
                  transition={{ duration: 0.8 }}
                />
              </div>
              <strong>{Math.round(comparison.ats_score.old)}/100</strong>
            </div>
            <div className="ats-compare-row">
              <span>New Resume</span>
              <div className="meter-track wide">
                <motion.div
                  className="meter-fill"
                  initial={{ width: 0 }}
                  animate={{ width: `${comparison.ats_score.new}%` }}
                  transition={{ duration: 0.8, delay: 0.2 }}
                />
              </div>
              <strong className="ok-text">{Math.round(comparison.ats_score.new)}/100</strong>
            </div>
          </div>
        </div>

        <div className="fix-metric-card">
          <h4>AI Resume Confidence</h4>
          <CircularProgress value={comparison.ai_confidence} label="Confidence" />
          <p className="confidence-msg">{comparison.ai_confidence_message}</p>
        </div>

        <div className="fix-metric-card">
          <h4>Resume Match with Job</h4>
          <div className="job-match-overall">{Math.round(comparison.job_match.overall)}%</div>
          <ResponsiveContainer width="100%" height={140}>
            <BarChart data={jobMatchData} layout="vertical" margin={{ left: 0, right: 8 }}>
              <XAxis type="number" domain={[0, 100]} hide />
              <YAxis type="category" dataKey="name" width={72} tick={{ fill: "var(--muted)", fontSize: 11 }} />
              <Tooltip
                contentStyle={{ background: "var(--panel-solid)", border: "1px solid var(--line)" }}
                formatter={(v: number) => [`${Math.round(v)}%`, "Match"]}
              />
              <Bar dataKey="value" radius={[0, 4, 4, 0]} fill="var(--accent-2)" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {comparison.keywords_added.length > 0 ? (
        <div className="fix-section-card">
          <h4>Missing Keywords Added</h4>
          <div className="chip-list">
            {comparison.keywords_added.map((kw) => (
              <span className="chip added" key={kw}>
                ✓ {kw}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="fix-section-card two-col">
        <div>
          <h4>Section Improvements — Original</h4>
          <ul className="improve-list bad">
            {comparison.section_improvements.original.map((item) => (
              <li key={item}>❌ {item}</li>
            ))}
          </ul>
        </div>
        <div>
          <h4>Section Improvements — Improved</h4>
          <ul className="improve-list good">
            {comparison.section_improvements.improved.map((item) => (
              <li key={item}>✅ {item}</li>
            ))}
          </ul>
        </div>
      </div>

      <div className="fix-section-card">
        <h4>ATS Compatibility</h4>
        <div className="compat-grid">
          {comparison.ats_compatibility.map((item) => (
            <span className="compat-item" key={item}>
              ✓ {item}
            </span>
          ))}
        </div>
      </div>

      {comparison.missing_keywords.length > 0 ? (
        <div className="fix-section-card">
          <h4>Missing Keywords</h4>
          <div className="keyword-status-grid">
            {comparison.missing_keywords.map((kw) => (
              <span className={`kw-status ${kw.status}`} key={`${kw.keyword}-${kw.status}`}>
                {kw.keyword}
                <em>{kw.status}</em>
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <div className="fix-section-card">
        <h4>Resume Strength Analysis</h4>
        <div className="strength-grid">
          {strengthEntries.map(([key, val]) => (
            <div className="strength-card" key={key}>
              <span>{key.replaceAll("_", " ")}</span>
              <Stars count={val} />
            </div>
          ))}
        </div>
      </div>

      {comparison.recommendations.length > 0 ? (
        <div className="fix-section-card">
          <h4>Recommendations</h4>
          <ul className="recommend-list">
            {comparison.recommendations.map((rec) => (
              <li key={rec}>⭐ {rec}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {comparison.ai_suggestions ? (
        <div className="fix-section-card">
          <h4>AI Suggestions</h4>
          {comparison.ai_suggestions.professional_summary ? (
            <div className="suggestion-block">
              <h5>Professional Summary</h5>
              <p>{comparison.ai_suggestions.professional_summary}</p>
            </div>
          ) : null}
          {(comparison.ai_suggestions.project_descriptions || []).length > 0 ? (
            <div className="suggestion-block">
              <h5>Project Descriptions</h5>
              <ul>
                {comparison.ai_suggestions.project_descriptions!.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          ) : null}
          {comparison.ai_suggestions.internship_description ? (
            <div className="suggestion-block">
              <h5>Internship Description</h5>
              <p>{comparison.ai_suggestions.internship_description}</p>
            </div>
          ) : null}
          {(comparison.ai_suggestions.achievements || []).length > 0 ? (
            <div className="suggestion-block">
              <h5>Achievements</h5>
              <ul>
                {comparison.ai_suggestions.achievements!.map((a) => (
                  <li key={a}>{a}</li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="fix-download-actions">
        <button className="btn btn-primary" type="button" onClick={() => onDownload(revisionId, "pdf")}>
          Download Improved Resume (PDF)
        </button>
        <button className="btn btn-ghost" type="button" onClick={() => onDownload(revisionId, "docx")}>
          Download DOCX
        </button>
        <button
          className="btn btn-ghost"
          type="button"
          onClick={async () => {
            await onCopy(improvedText);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
          }}
        >
          {copied ? "Copied!" : "Copy Text"}
        </button>
        <button className="btn btn-ghost" type="button" onClick={() => onSaveDefault(revisionId, resumeId)}>
          Save as Default Resume
        </button>
      </div>
    </motion.div>
  );
}

export default function FixMyResumePanel({ token, resumeId, jobId }: Props) {
  const {
    stage,
    progress,
    error,
    result,
    versions,
    generate,
    loadVersions,
    saveDefault,
    download,
    copyText,
  } = useFixResume(token);

  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (expanded && resumeId) {
      loadVersions(resumeId).catch(() => {});
    }
  }, [expanded, resumeId, loadVersions]);

  const handleFix = async () => {
    setExpanded(true);
    await generate(resumeId, jobId);
  };

  if (!resumeId) {
    return (
      <div className="fix-resume-error">
        No previous resume found. Please upload your resume first.
      </div>
    );
  }

  return (
    <div className="fix-resume-panel">
      <div className="fix-resume-cta">
        <button className="btn btn-primary fix-resume-btn" type="button" onClick={handleFix} disabled={stage === "loading" || stage === "generating"}>
          <span className="fix-icon" aria-hidden="true">✦</span>
          {stage === "loading" || stage === "generating" ? "Generating…" : "Fix My Resume"}
        </button>
      </div>

      <AnimatePresence>
        {(stage === "loading" || stage === "generating") && (
          <motion.div
            className="fix-loading"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
          >
            <div className="fix-loading-inner">
              <div className="fix-spinner" />
              <p>AI is optimizing your resume for ATS and job match…</p>
              <div className="fix-progress-track">
                <motion.div
                  className="fix-progress-fill"
                  animate={{ width: `${progress}%` }}
                  transition={{ duration: 0.4 }}
                />
              </div>
              <span className="fix-progress-label">{progress}%</span>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {error ? <div className="status-bar error">{error}</div> : null}

      {stage === "done" && result ? (
        <ComparisonView
          comparison={result.comparison}
          originalText={result.revision.original_text}
          improvedText={result.revision.improved_text}
          revisionId={result.revision.id}
          resumeId={resumeId}
          onDownload={download}
          onCopy={copyText}
          onSaveDefault={saveDefault}
        />
      ) : null}

      {versions.length > 0 ? (
        <div className="fix-version-history">
          <h4>Version History</h4>
          <div className="version-list">
            {versions.map((v) => (
              <div className={`version-item${v.is_default ? " default" : ""}`} key={v.id}>
                <span>Resume Version {v.version_number}</span>
                <span className="version-scores">
                  ATS {Math.round(v.original_ats_score)} → {Math.round(v.improved_ats_score)}
                  {v.is_default ? " · Default" : ""}
                </span>
                <span className="version-date">
                  {new Date(v.created_at).toLocaleDateString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}
