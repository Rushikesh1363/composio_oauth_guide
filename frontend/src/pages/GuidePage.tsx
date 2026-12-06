import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Bot,
  Check,
  ChevronDown,
  ChevronUp,
  Code2,
  Copy,
  ExternalLink,
  FileText,
  KeyRound,
  LifeBuoy,
  Shield,
} from "lucide-react";
import EvidenceLedger from "../components/EvidenceLedger";
import ReadinessScorecard from "../components/ReadinessScorecard";
import { OAuthGuide, RiskLevel, StepActor } from "../types";
import { COMPOSIO_CALLBACK_URL, fetchGuideBySlug } from "../utils/api";
import {
  buildCodingAgentPrompt,
  exportGuideToMarkdown,
} from "../utils/exportMarkdown";

const RISK_BADGE: Record<RiskLevel, string> = {
  Low: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-600/20",
  Sensitive: "bg-amber-50 text-amber-800 ring-1 ring-amber-600/25",
  Restricted: "bg-rose-50 text-rose-700 ring-1 ring-rose-600/20",
};

export default function GuidePage() {
  const { slug } = useParams<{ slug: string }>();
  const [guide, setGuide] = useState<OAuthGuide | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toastMessage, setToastMessage] = useState<string | null>(null);
  const [copiedCallback, setCopiedCallback] = useState(false);
  const [copiedArtifact, setCopiedArtifact] = useState(false);
  const [artifactExpanded, setArtifactExpanded] = useState(true);
  const [actorFilter, setActorFilter] = useState<"all" | StepActor>("all");
  const [completedSteps, setCompletedSteps] = useState<number[]>([]);
  const [isBlockedOpen, setIsBlockedOpen] = useState(false);
  const [highlightRecovery, setHighlightRecovery] = useState(false);
  const blockedCardRef = useRef<HTMLElement | null>(null);
  const scrollTimerRef = useRef<number | null>(null);
  const highlightTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (scrollTimerRef.current !== null) {
        window.clearTimeout(scrollTimerRef.current);
      }
      if (highlightTimerRef.current !== null) {
        window.clearTimeout(highlightTimerRef.current);
      }
    };
  }, []);

  const handleSeeRecoveryTips = () => {
    setIsBlockedOpen(true);

    if (scrollTimerRef.current !== null) {
      window.clearTimeout(scrollTimerRef.current);
    }
    scrollTimerRef.current = window.setTimeout(() => {
      blockedCardRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "center",
      });
      scrollTimerRef.current = null;
    }, 60);

    setHighlightRecovery(true);
    if (highlightTimerRef.current !== null) {
      window.clearTimeout(highlightTimerRef.current);
    }
    highlightTimerRef.current = window.setTimeout(() => {
      setHighlightRecovery(false);
      highlightTimerRef.current = null;
    }, 2000);
  };

  useEffect(() => {
    if (!slug) return;
    try {
      const saved = localStorage.getItem(`oauth-nav-progress:${slug}`);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed)) {
          setCompletedSteps(parsed.filter((n) => typeof n === "number"));
          return;
        }
      }
    } catch {
      // Ignore storage errors
    }
    setCompletedSteps([]);
  }, [slug]);

  const toggleStepComplete = (stepNumber: number) => {
    if (!slug) return;
    setCompletedSteps((prev) => {
      const next = prev.includes(stepNumber)
        ? prev.filter((n) => n !== stepNumber)
        : [...prev, stepNumber];
      try {
        localStorage.setItem(`oauth-nav-progress:${slug}`, JSON.stringify(next));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
  };

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => {
      setToastMessage((curr) => (curr === msg ? null : curr));
    }, 2400);
  };

  useEffect(() => {
    if (!slug) return;
    let active = true;
    setLoading(true);
    setError(null);
    setActorFilter("all");
    setIsBlockedOpen(false);
    setHighlightRecovery(false);

    fetchGuideBySlug(slug)
      .then((data) => {
        if (active) {
          setGuide(data);
          document.title = `${data.app_name} OAuth Setup — Composio OAuth Guide`;
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load guide.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
      document.title = "Composio OAuth Guide";
    };
  }, [slug]);

  const stepCounts = useMemo(() => {
    if (!guide) return { total: 0, human: 0, agent: 0 };
    const human = guide.steps.filter((s) => (s.actor || "human") === "human").length;
    const agent = guide.steps.filter((s) => s.actor === "agent").length;
    return { total: guide.steps.length, human, agent };
  }, [guide]);

  const visibleSteps = useMemo(() => {
    if (!guide) return [];
    if (actorFilter === "all") return guide.steps;
    return guide.steps.filter((s) => (s.actor || "human") === actorFilter);
  }, [guide, actorFilter]);

  const handleCopyMarkdown = async () => {
    if (!guide) return;
    const md = exportGuideToMarkdown(guide);
    await navigator.clipboard.writeText(md);
    showToast("Guide copied as Markdown!");
  };

  const handleCopyAgentPrompt = async () => {
    if (!guide) return;
    const prompt = buildCodingAgentPrompt(guide);
    await navigator.clipboard.writeText(prompt);
    showToast("Agent prompt copied — paste into Cursor or Claude Code!");
  };

  const handleCopyComposioCallback = async () => {
    await navigator.clipboard.writeText(COMPOSIO_CALLBACK_URL);
    setCopiedCallback(true);
    setTimeout(() => setCopiedCallback(false), 1800);
  };

  const handleCopyArtifact = async () => {
    if (!guide?.copyable_artifact) return;
    await navigator.clipboard.writeText(guide.copyable_artifact);
    setCopiedArtifact(true);
    setTimeout(() => setCopiedArtifact(false), 1800);
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#FAFAFA]">
        <div className="mx-auto max-w-4xl space-y-6 px-4 py-12 sm:px-6">
          <div className="h-9 w-64 animate-pulse rounded bg-slate-200" />
          <div className="h-36 animate-pulse rounded-2xl border border-slate-200/80 bg-white" />
          <div className="h-44 animate-pulse rounded-2xl border border-slate-200/80 bg-white" />
          <div className="h-96 animate-pulse rounded-2xl border border-slate-200/80 bg-white" />
        </div>
      </div>
    );
  }

  if (error || !guide) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#FAFAFA] px-4 text-center">
        <div className="max-w-md rounded-2xl border border-slate-200/80 bg-white p-8 shadow-[0_1px_3px_rgba(15,23,42,0.03)]">
          <h1 className="font-display text-lg font-semibold text-slate-900">
            Guide Not Found
          </h1>
          <p className="mt-2 text-sm text-slate-600">
            {error || "We couldn't find an OAuth setup guide at this URL."}
          </p>
          <Link
            to="/"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to All Apps
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#FAFAFA] pb-20">
      {/* Top Sticky Bar */}
      <nav className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2 text-sm">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 font-medium text-slate-500 transition hover:text-slate-900"
            >
              <ArrowLeft className="h-4 w-4" />
              All Apps
            </Link>
            <span className="text-slate-300">/</span>
            <span className="font-semibold text-slate-900">
              {guide.app_name}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleCopyMarkdown}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-sm transition hover:bg-slate-50"
            >
              <FileText className="h-3.5 w-3.5 text-slate-500" />
              Copy Guide (Markdown)
            </button>
            <button
              type="button"
              onClick={handleCopyAgentPrompt}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-white shadow-sm transition hover:bg-slate-800"
            >
              <Bot className="h-3.5 w-3.5" />
              Copy Agent Prompt
            </button>
          </div>
        </div>
      </nav>

      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-5 right-5 z-50 flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-slate-900 px-4 py-2.5 text-xs font-medium text-white shadow-xl">
          <Check className="h-4 w-4 text-emerald-400" />
          {toastMessage}
        </div>
      )}

      {/* Centered Single-Column Editorial Stack (max-w-4xl) */}
      <main className="mx-auto max-w-4xl space-y-6 px-4 pt-8 sm:px-6">
        {/* 1. Clean Page Header */}
        <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h1 className="font-display text-3xl font-semibold leading-[1.2] tracking-normal text-slate-900 [word-spacing:0.04em] sm:text-4xl">
              {guide.app_name} OAuth Setup
            </h1>
            <p className="mt-2 text-[14.5px] leading-[1.6] text-slate-600">
              Everything you need to create your own {guide.app_name} OAuth
              credentials and connect them to Composio.
            </p>
          </div>

          <a
            href={guide.app_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex shrink-0 items-center gap-1.5 text-sm font-medium text-indigo-600 transition hover:text-indigo-700 hover:underline"
          >
            Open {guide.app_name} Portal
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </header>

        {/* 2. Unified Readiness Summary Card */}
        <ReadinessScorecard
          guide={guide}
          onJumpToRecovery={handleSeeRecoveryTips}
        />

        {/* 3. OAuth Essentials Bar (Callback URL + Minimal Scopes) */}
        <section
          aria-label="OAuth Essentials"
          className="divide-y divide-slate-200/80 overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.03)]"
        >
          {/* Row 1: Callback URL (Redirect URI) */}
          <div className="p-6">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <KeyRound className="h-4 w-4 text-slate-400" />
                  <h2 className="font-display text-base font-semibold text-slate-900">
                    Callback URL
                  </h2>
                </div>
                <p className="mt-0.5 text-xs text-slate-500">
                  Add this redirect URI in {guide.app_name}&apos;s OAuth app
                  settings.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs text-slate-800 sm:flex-nowrap">
                <span className="break-all select-all">
                  {COMPOSIO_CALLBACK_URL}
                </span>
                <button
                  type="button"
                  onClick={handleCopyComposioCallback}
                  className="inline-flex shrink-0 items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1 font-sans text-xs font-medium text-slate-700 transition hover:bg-slate-100"
                >
                  {copiedCallback ? (
                    <>
                      <Check className="h-3 w-3 text-emerald-600" />
                      Copied
                    </>
                  ) : (
                    <>
                      <Copy className="h-3 w-3 text-slate-500" />
                      Copy
                    </>
                  )}
                </button>
              </div>
            </div>

            {guide.redirect_uri_guidance && (
              <p className="mt-3 text-xs leading-relaxed text-slate-500">
                {guide.redirect_uri_guidance}
              </p>
            )}
          </div>

          {/* Row 2: Permissions to Request (Minimal Scopes) */}
          <div className="p-6">
            <div className="flex items-center justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <Shield className="h-4 w-4 text-slate-400" />
                  <h2 className="font-display text-base font-semibold text-slate-900">
                    Minimal Scopes
                  </h2>
                </div>
                <p className="mt-0.5 text-xs text-slate-500">
                  Request only these scopes to avoid unnecessary security
                  reviews.
                </p>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                {guide.minimal_scopes.length} scopes
              </span>
            </div>

            <div className="mt-4 divide-y divide-slate-100 rounded-xl border border-slate-200/70 bg-slate-50/40">
              {guide.minimal_scopes.map((scope, idx) => (
                <div
                  key={idx}
                  className="flex flex-col gap-1.5 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4"
                >
                  <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                    <span className="shrink-0 rounded bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-slate-900">
                      {scope.scope}
                    </span>
                    <span className="text-xs leading-relaxed text-slate-600">
                      {scope.purpose}
                    </span>
                  </div>
                  <span
                    className={`w-fit shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                      RISK_BADGE[scope.risk_level] || RISK_BADGE.Low
                    }`}
                  >
                    {scope.risk_level}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 4. Full-Width Step-by-Step Setup (Replit-Style Vertical Timeline) */}
        <section
          aria-label="Step-by-Step Setup"
          className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.03)]"
        >
          {/* Header */}
          <div className="flex flex-col gap-3 border-b border-slate-200/80 bg-slate-50/80 px-6 py-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="font-display text-base font-semibold text-slate-900">
                Step-by-Step Setup
              </h2>
              <p className="mt-0.5 text-[13.5px] text-slate-600">
                Follow these steps in order. Tasks marked &ldquo;Agent
                Ready&rdquo; can be handled by your coding assistant.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-1.5 sm:shrink-0">
              <button
                type="button"
                onClick={() => setActorFilter("all")}
                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                  actorFilter === "all"
                    ? "bg-slate-900 text-white"
                    : "border border-slate-200/80 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900"
                }`}
              >
                All ({stepCounts.total})
              </button>
              <button
                type="button"
                onClick={() => setActorFilter("human")}
                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                  actorFilter === "human"
                    ? "bg-amber-600 text-white"
                    : "border border-slate-200/80 bg-white text-slate-600 hover:border-amber-200 hover:bg-amber-50 hover:text-amber-800"
                }`}
              >
                You Do in Portal ({stepCounts.human})
              </button>
              <button
                type="button"
                onClick={() => setActorFilter("agent")}
                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                  actorFilter === "agent"
                    ? "bg-emerald-600 text-white"
                    : "border border-slate-200/80 bg-white text-slate-600 hover:border-emerald-200 hover:bg-emerald-50 hover:text-emerald-800"
                }`}
              >
                Agent Ready ({stepCounts.agent})
              </button>
            </div>
          </div>

          {/* Connected Vertical Timeline Body */}
          <div className="bg-white p-6 sm:p-8">
            {visibleSteps.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50/50 p-6 text-center text-xs text-slate-500">
                No steps match this filter. Switch to &ldquo;All&rdquo; to view
                every setup step.
              </div>
            ) : (
              <div className="relative">
                {visibleSteps.map((step, index) => {
                  const isChecked = completedSteps.includes(step.step_number);
                  const actor = step.actor || "human";
                  const isAgent = actor === "agent";
                  const isLast = index === visibleSteps.length - 1;

                  return (
                    <div
                      key={step.step_number}
                      className="relative flex gap-4 pb-8 last:pb-0"
                    >
                      {/* Numbered Square + Dashed Connector */}
                      <div className="flex flex-col items-center">
                        <button
                          type="button"
                          onClick={() => toggleStepComplete(step.step_number)}
                          title={
                            isChecked
                              ? "Completed — click to undo"
                              : "Mark step complete"
                          }
                          aria-label={`Mark step ${step.step_number} as ${
                            isChecked ? "incomplete" : "complete"
                          }`}
                          className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md font-mono text-xs font-semibold transition ${
                            isChecked
                              ? "bg-emerald-600 text-white"
                              : "bg-slate-900 text-white hover:bg-indigo-600"
                          }`}
                        >
                          {isChecked ? (
                            <Check className="h-3.5 w-3.5" />
                          ) : (
                            step.step_number
                          )}
                        </button>
                        {!isLast && (
                          <div
                            aria-hidden="true"
                            className={`mt-2 w-0 flex-1 border-l border-dashed transition-colors ${
                              isChecked
                                ? "border-emerald-400"
                                : "border-slate-300"
                            }`}
                          />
                        )}
                      </div>

                      {/* Step Prose */}
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center justify-between gap-3 sm:flex-nowrap">
                          <h3
                            className={`font-display text-base font-semibold leading-snug ${
                              isChecked
                                ? "text-slate-400 line-through"
                                : "text-slate-900"
                            }`}
                          >
                            {step.title}
                          </h3>

                          <span
                            className={`shrink-0 rounded px-2 py-0.5 text-xs font-medium ${
                              isAgent
                                ? "bg-emerald-50/80 text-emerald-700"
                                : "bg-amber-50/80 text-amber-700"
                            }`}
                          >
                            {isAgent ? "Agent Ready" : "You Do in Portal"}
                          </span>
                        </div>

                        <p className="mt-1.5 break-words text-[14.5px] leading-[1.6] text-slate-600 [overflow-wrap:anywhere]">
                          {step.instruction}
                        </p>

                        {step.blocker_warning && (
                          <div className="mt-3 border-l-2 border-amber-400 py-1 pl-3 text-[13px] leading-relaxed text-slate-600 [overflow-wrap:anywhere]">
                            <span className="font-medium text-amber-800">
                              Tip:
                            </span>{" "}
                            {step.blocker_warning}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        {/* 5. Ready-to-Use Auth Config & Test URL */}
        {guide.copyable_artifact && (
          <section
            aria-label="Starter Config"
            className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-950 shadow-sm"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-6 py-4">
              <button
                type="button"
                onClick={() => setArtifactExpanded((prev) => !prev)}
                className="flex min-w-0 flex-1 items-start gap-2.5 text-left"
              >
                <Code2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5 text-sm font-semibold text-white">
                    <span>Ready-to-Use Composio Auth Config &amp; Test URL</span>
                    {artifactExpanded ? (
                      <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
                    ) : (
                      <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
                    )}
                  </div>
                  <p className="mt-0.5 text-xs text-slate-400">
                    Copy-paste directly into Composio Custom Auth or your coding
                    agent to test the OAuth flow without manual wiring.
                  </p>
                </div>
              </button>
              <button
                type="button"
                onClick={handleCopyArtifact}
                className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-500/15 px-3.5 py-1.5 text-xs font-semibold text-emerald-300 transition hover:bg-emerald-500/25"
              >
                {copiedArtifact ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-emerald-300" />
                    Copied ✓
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    Copy Config
                  </>
                )}
              </button>
            </div>
            {artifactExpanded && (
              <pre className="max-h-80 overflow-x-auto overflow-y-auto p-6 font-mono text-xs leading-relaxed text-slate-200">
                <code>{guide.copyable_artifact}</code>
              </pre>
            )}
          </section>
        )}

        {/* 6. Full-Width Troubleshooting & Blockers (Target of "See how to fix ->") */}
        <section
          id="blocker-recovery"
          ref={blockedCardRef}
          aria-label="Troubleshooting and Blockers"
          className={`overflow-hidden rounded-2xl border transition-all duration-300 ${
            highlightRecovery
              ? "border-indigo-300 bg-indigo-50/30 shadow-md ring-2 ring-indigo-500"
              : "border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.03)]"
          }`}
        >
          <button
            type="button"
            aria-expanded={isBlockedOpen}
            onClick={() => setIsBlockedOpen((prev) => !prev)}
            className={`flex w-full cursor-pointer items-center justify-between bg-amber-50/50 px-6 py-4 text-left transition hover:bg-amber-50/80 ${
              isBlockedOpen ? "border-b border-amber-200/60" : ""
            }`}
          >
            <div className="min-w-0 pr-4">
              <div className="flex items-center gap-2">
                <LifeBuoy className="h-4 w-4 shrink-0 text-amber-600" />
                <h2 className="font-display text-base font-semibold text-slate-900">
                  Troubleshooting &amp; Blockers
                </h2>
                <span className="rounded-full bg-amber-100/80 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
                  {guide.blocker_recovery.length}
                </span>
              </div>
              <p className="mt-0.5 text-[13.5px] text-slate-600">
                Common issues during {guide.app_name} OAuth setup and how to
                resolve them.
              </p>
            </div>
            <ChevronDown
              className={`h-4 w-4 shrink-0 text-slate-500 transition-transform duration-200 ${
                isBlockedOpen ? "rotate-180" : ""
              }`}
            />
          </button>
          {isBlockedOpen && (
            <div className="bg-white px-6 py-5">
              <ul className="space-y-3.5">
                {guide.blocker_recovery.map((item, idx) => (
                  <li
                    key={idx}
                    className="flex items-start gap-3 text-[14.5px] leading-[1.6] text-slate-600"
                  >
                    <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-slate-100 font-mono text-[11px] font-semibold text-slate-600">
                      {idx + 1}
                    </span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>

        {/* 7. How We Verified This Guide */}
        <EvidenceLedger
          items={guide.evidence_ledger}
          agentTrace={guide.agent_trace}
        />
      </main>
    </div>
  );
}
