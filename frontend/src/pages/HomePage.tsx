import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Clock,
  Compass,
  RefreshCw,
  Search,
  WifiOff,
} from "lucide-react";
import LiveAgentStepper, { StepItem } from "../components/LiveAgentStepper";
import { DifficultyBadge } from "../components/ReadinessScorecard";
import { Difficulty, OAuthGuide } from "../types";
import { API_BASE_URL, fetchGuides, streamGenerateGuide } from "../utils/api";

const FILTER_OPTIONS: Array<{ value: "All" | Difficulty; label: string }> = [
  { value: "All", label: "All" },
  { value: "Easy", label: "Easy" },
  { value: "Moderate", label: "Moderate" },
  { value: "Hard", label: "Approval Required" },
  { value: "Gated", label: "Partner Gated" },
];

const EXAMPLE_QUERIES = [
  { label: "Linear", value: "Linear" },
  { label: "Airtable", value: "Airtable" },
  { label: "Zoom", value: "Zoom" },
  { label: "Cal.com", value: "https://cal.com" },
];

function summarizeOneLine(blocker: string): string {
  const clean = blocker.trim();
  if (clean.includes(" — ")) {
    return clean.split(" — ")[0].trim();
  }
  const dot = clean.indexOf(". ");
  if (dot > 12 && dot < 110) {
    return clean.slice(0, dot + 1);
  }
  return clean;
}

export default function HomePage() {
  const navigate = useNavigate();
  const [guides, setGuides] = useState<OAuthGuide[]>([]);
  const [loadingGuides, setLoadingGuides] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [difficultyFilter, setDifficultyFilter] = useState<"All" | Difficulty>(
    "All"
  );
  const [directorySearch, setDirectorySearch] = useState("");

  // Live generator state
  const [query, setQuery] = useState("");
  const [activeQuery, setActiveQuery] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [steps, setSteps] = useState<StepItem[]>([]);
  const [streamError, setStreamError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const queryInputRef = useRef<HTMLInputElement | null>(null);

  const loadDirectory = async () => {
    setLoadingGuides(true);
    setLoadError(null);
    try {
      const data = await fetchGuides();
      setGuides(data);
    } catch (err) {
      setLoadError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the backend API."
      );
    } finally {
      setLoadingGuides(false);
    }
  };

  useEffect(() => {
    loadDirectory();
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const filteredGuides = useMemo(() => {
    const term = directorySearch.trim().toLowerCase();
    return guides.filter((g) => {
      const matchesDifficulty =
        difficultyFilter === "All" || g.difficulty === difficultyFilter;
      if (!matchesDifficulty) return false;
      if (!term) return true;
      return (
        g.app_name.toLowerCase().includes(term) ||
        g.category.toLowerCase().includes(term) ||
        g.primary_blocker.toLowerCase().includes(term) ||
        g.slug.toLowerCase().includes(term)
      );
    });
  }, [guides, difficultyFilter, directorySearch]);

  const countsByDifficulty = useMemo(() => {
    const counts: Record<string, number> = {
      All: guides.length,
      Easy: 0,
      Moderate: 0,
      Hard: 0,
      Gated: 0,
    };
    for (const g of guides) {
      counts[g.difficulty] = (counts[g.difficulty] || 0) + 1;
    }
    return counts;
  }, [guides]);

  const handleGenerate = async (e?: FormEvent, overrideQuery?: string) => {
    if (e) e.preventDefault();
    const targetQuery = (overrideQuery ?? query).trim();
    if (isGenerating) return;
    if (!targetQuery) {
      queryInputRef.current?.focus();
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setActiveQuery(targetQuery);
    setIsGenerating(true);
    setStreamError(null);
    setSteps([
      {
        label: "Checking official developer portal & OAuth docs...",
        status: "running",
      },
    ]);

    try {
      let targetSlug: string | null = null;
      let receivedError = false;
      await streamGenerateGuide(
        targetQuery,
        (event) => {
          if (event.step) {
            setSteps((prev) => {
              const cleaned = prev.map((s) =>
                s.status === "running" && event.status === "running"
                  ? { ...s, status: "done" as const }
                  : s
              );
              const existingIdx = cleaned.findIndex(
                (s) => s.label === event.step
              );
              if (existingIdx >= 0) {
                const updated = [...cleaned];
                updated[existingIdx] = {
                  label: event.step!,
                  status: event.status || "done",
                };
                return updated;
              }
              return [
                ...cleaned,
                {
                  label: event.step!,
                  status: event.status || "running",
                },
              ];
            });
          }

          if (event.error) {
            receivedError = true;
            setStreamError(event.error);
            setSteps((prev) =>
              prev.map((s) =>
                s.status === "running" ? { ...s, status: "error" } : s
              )
            );
          }

          if (event.done && event.slug) {
            targetSlug = event.slug;
            setSteps((prev) =>
              prev.map((s) =>
                s.status === "running" ? { ...s, status: "done" } : s
              )
            );
          }
        },
        controller.signal,
        false
      );

      if (targetSlug) {
        await loadDirectory();
        navigate(`/guide/${targetSlug}`);
      } else if (!receivedError) {
        setStreamError(
          "The connection ended before the guide finished saving. Please retry."
        );
        setSteps((prev) =>
          prev.map((s) =>
            s.status === "running" ? { ...s, status: "error" } : s
          )
        );
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setStreamError(
          err instanceof Error
            ? err.message
            : "Could not complete guide generation. Check backend connection and API key."
        );
        setSteps((prev) =>
          prev.map((s) =>
            s.status === "running" ? { ...s, status: "error" } : s
          )
        );
      }
    } finally {
      setIsGenerating(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#FAFAFA]">
      {/* Calm, Minimal Hero */}
      <header className="border-b border-slate-200/70 bg-gradient-to-b from-slate-50/70 to-white">
        {/* Minimal Top Bar */}
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link
            to="/"
            className="inline-flex items-center gap-2 font-display text-sm font-semibold tracking-tight text-slate-900"
          >
            <Compass className="h-4 w-4 text-indigo-600" />
            Composio OAuth Guide
          </Link>
          <a
            href="#directory"
            className="text-sm text-slate-500 transition-colors hover:text-slate-900"
          >
            Browse Verified Apps ↓
          </a>
        </nav>

        {/* Centered Hero Content */}
        <div className="px-6 pb-16 pt-16 sm:pt-20">
          <div className="mx-auto max-w-2xl text-center">
            <h1 className="font-display text-3xl font-semibold leading-[1.2] tracking-normal text-slate-900 [word-spacing:0.06em] sm:text-4xl">
              Set up custom OAuth for any app in minutes.
            </h1>
            <p className="mx-auto mt-3 max-w-xl text-[15px] leading-[1.6] text-slate-600 sm:text-base">
              Enter any app name or docs URL to get exact setup steps, required
              permissions, and approval warnings before you hit a review wall.
            </p>
          </div>

          {/* Unified Prompt Bar */}
          <form onSubmit={handleGenerate} className="mx-auto mt-7 max-w-xl">
            <div className="flex items-center gap-2 rounded-2xl border border-slate-200/90 bg-white p-2 shadow-[0_8px_28px_rgba(15,23,42,0.05)] transition-all focus-within:border-slate-400">
              <input
                ref={queryInputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                disabled={isGenerating}
                placeholder="Type an app name (e.g., Linear, Airtable, Zoom, Cal.com)..."
                className="min-w-0 flex-1 bg-transparent px-3.5 py-2.5 text-[15px] text-slate-900 placeholder:text-slate-400 focus:outline-none disabled:opacity-60"
              />
              <button
                type="submit"
                disabled={isGenerating}
                className="shrink-0 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-slate-800 disabled:cursor-wait disabled:opacity-75"
              >
                {isGenerating ? "Generating..." : "Get Setup Guide"}
              </button>
            </div>

            {/* Quiet Quick-Try Row */}
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs text-slate-500">
              <span>Try:</span>
              {EXAMPLE_QUERIES.map((example) => (
                <button
                  key={example.label}
                  type="button"
                  disabled={isGenerating}
                  onClick={() => setQuery(example.value)}
                  className="rounded-full border border-slate-200/80 bg-white px-3 py-1 text-xs text-slate-600 transition-colors hover:border-slate-300 hover:text-slate-900 disabled:opacity-50"
                >
                  {example.label}
                </button>
              ))}
            </div>

            <LiveAgentStepper
              query={activeQuery}
              steps={steps}
              isRunning={isGenerating}
              error={streamError}
              onRetry={() => handleGenerate(undefined, activeQuery)}
            />
          </form>
        </div>
      </header>

      {/* Pre-Verified App Guides Directory */}
      <main
        id="directory"
        className="mx-auto w-full max-w-6xl flex-1 px-6 pt-12"
      >
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <h2 className="font-display text-lg font-semibold tracking-tight text-slate-900">
              Pre-Verified App Guides
            </h2>
            <p className="mt-1 text-[14.5px] leading-[1.6] text-slate-600">
              Tested against official developer portals so you know what works
              immediately and what requires review.
            </p>
          </div>

          <div className="relative w-full md:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={directorySearch}
              onChange={(e) => setDirectorySearch(e.target.value)}
              placeholder="Search apps or categories..."
              className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 shadow-[0_1px_3px_rgba(15,23,42,0.03)] focus:border-slate-400 focus:outline-none"
            />
          </div>
        </div>

        {/* Difficulty Filter Pills */}
        <div className="mt-5 flex flex-wrap items-center gap-2">
          {FILTER_OPTIONS.map((option) => {
            const count = countsByDifficulty[option.value] ?? 0;
            if (option.value === "Gated" && count === 0) return null;
            const active = difficultyFilter === option.value;
            return (
              <button
                key={option.value}
                type="button"
                onClick={() => setDifficultyFilter(option.value)}
                className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
                  active
                    ? "bg-slate-900 text-white"
                    : "border border-slate-200/80 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900"
                }`}
              >
                {option.label}
                <span
                  className={`rounded-full px-1.5 text-[11px] ${
                    active
                      ? "bg-slate-700 text-slate-200"
                      : "bg-slate-100 text-slate-500"
                  }`}
                >
                  {count}
                </span>
              </button>
            );
          })}
        </div>

        {/* Backend Offline Error */}
        {loadError && (
          <div className="mt-6 flex flex-col items-start justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50/70 p-4 text-sm text-rose-800 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2.5">
              <WifiOff className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <div>
                <p className="font-semibold">
                  Could not load guides from backend API
                </p>
                <p className="mt-0.5 text-xs text-rose-700">
                  {loadError}. Make sure FastAPI is reachable at{" "}
                  <code className="font-mono">{API_BASE_URL}</code>.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={loadDirectory}
              className="inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
          </div>
        )}

        {/* Directory Cards Grid */}
        {loadingGuides ? (
          <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3, 4, 5].map((n) => (
              <div
                key={n}
                className="h-48 animate-pulse rounded-2xl border border-slate-200/80 bg-white p-5"
              >
                <div className="h-5 w-1/2 rounded bg-slate-200" />
                <div className="mt-3 h-4 w-3/4 rounded bg-slate-100" />
                <div className="mt-6 h-10 rounded bg-slate-100" />
              </div>
            ))}
          </div>
        ) : filteredGuides.length === 0 ? (
          <div className="mt-8 rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center">
            <p className="text-sm font-medium text-slate-900">
              No apps match your current filter.
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Clear your filter or type any app name into the search box above
              to generate a guide immediately.
            </p>
          </div>
        ) : (
          <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
            {filteredGuides.map((guide) => (
              <Link
                key={guide.slug}
                to={`/guide/${guide.slug}`}
                className="group flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-white p-5 shadow-[0_1px_3px_rgba(15,23,42,0.03)] transition-all hover:border-slate-300 hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-display text-base font-semibold text-slate-900 group-hover:text-indigo-600">
                        {guide.app_name}
                      </h3>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {guide.category}
                      </p>
                    </div>
                    <DifficultyBadge difficulty={guide.difficulty} />
                  </div>

                  <p className="mt-3 line-clamp-2 text-[14px] leading-relaxed text-slate-600">
                    {summarizeOneLine(guide.primary_blocker)}
                  </p>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-3.5 text-xs">
                  <span className="inline-flex items-center gap-1.5 font-medium text-slate-600">
                    <Clock className="h-3.5 w-3.5 text-slate-400" />
                    {guide.time_to_sandbox}
                  </span>
                  <span className="inline-flex items-center gap-1 font-medium text-slate-700 group-hover:text-indigo-600">
                    View guide
                    <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </main>

      {/* Clean Product Footer */}
      <footer className="mt-20 border-t border-slate-200/70 py-10">
        <div className="mx-auto max-w-xl px-6 text-center">
          <p className="text-xs leading-relaxed text-slate-500">
            Composio OAuth Guide helps developers move from prototype to
            production credentials without guesswork. Search any provider to
            uncover exact scopes, callback rules, and review blockers in one
            place.
          </p>
        </div>
      </footer>
    </div>
  );
}
