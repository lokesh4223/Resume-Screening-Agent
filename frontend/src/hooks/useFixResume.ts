import { useCallback, useState } from "react";
import {
  downloadRevision,
  fixResume,
  listResumeRevisions,
  setDefaultRevision,
} from "../api";
import type { FixResumeResponse, ResumeRevisionListItem } from "../types/fixResume";

type FixStage = "idle" | "loading" | "generating" | "done" | "error";

export function useFixResume(token: string | null) {
  const [stage, setStage] = useState<FixStage>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState<FixResumeResponse | null>(null);
  const [versions, setVersions] = useState<ResumeRevisionListItem[]>([]);

  const loadVersions = useCallback(
    async (resumeId: string) => {
      if (!token) return;
      const items = await listResumeRevisions(token, resumeId);
      setVersions(items);
    },
    [token]
  );

  const generate = useCallback(
    async (resumeId: string, jobId: string) => {
      if (!token) return;
      setStage("loading");
      setProgress(10);
      setError("");
      try {
        setStage("generating");
        setProgress(35);
        const response = await fixResume(token, resumeId, jobId);
        setProgress(85);
        setResult(response);
        await loadVersions(resumeId);
        setProgress(100);
        setStage("done");
      } catch (err) {
        setStage("error");
        setError(err instanceof Error ? err.message : "Failed to improve resume");
      }
    },
    [token, loadVersions]
  );

  const saveDefault = useCallback(
    async (revisionId: string, resumeId: string) => {
      if (!token) return;
      await setDefaultRevision(token, revisionId);
      await loadVersions(resumeId);
    },
    [token, loadVersions]
  );

  const download = useCallback(
    async (revisionId: string, format: "pdf" | "docx" | "txt") => {
      if (!token) return;
      const blob = await downloadRevision(token, revisionId, format);
      const ext = format === "docx" ? "docx" : format;
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `improved-resume.${ext}`;
      link.click();
      URL.revokeObjectURL(url);
    },
    [token]
  );

  const copyText = useCallback(async (text: string) => {
    await navigator.clipboard.writeText(text);
  }, []);

  const reset = useCallback(() => {
    setStage("idle");
    setProgress(0);
    setError("");
    setResult(null);
  }, []);

  return {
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
    reset,
  };
}
