import { MouseEvent } from "react";
import { AlertTriangle, Clock, Gauge, ShieldAlert } from "lucide-react";
import { Difficulty, OAuthGuide } from "../types";

interface ReadinessScorecardProps {
  guide: OAuthGuide;
  onJumpToRecovery?: (
    e?: MouseEvent<HTMLAnchorElement | HTMLButtonElement>
  ) => void;
}

export const DIFFICULTY_STYLES: Record<
  Difficulty,
  { badge: string; dot: string; label: string; caption: string }
> = {
  Easy: {
    badge: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-600/20",
    dot: "bg-emerald-500",
    label: "Easy",
    caption: "No review required",
  },
  Moderate: {
    badge: "bg-amber-50 text-amber-800 ring-1 ring-amber-600/25",
    dot: "bg-amber-500",
    label: "Moderate",
    caption: "Review for public apps",
  },
  Hard: {
    badge: "bg-rose-50 text-rose-700 ring-1 ring-rose-600/20",
    dot: "bg-rose-500",
    label: "Approval Required",
    caption: "Security review required",
  },
  Gated: {
    badge: "bg-violet-50 text-violet-700 ring-1 ring-violet-600/20",
    dot: "bg-violet-500",
    label: "Partner Gated",
    caption: "Partner approval required",
  },
};

export function DifficultyBadge({
  difficulty,
  size = "sm",
}: {
  difficulty: Difficulty;
  size?: "sm" | "md";
}) {
  const style = DIFFICULTY_STYLES[difficulty] || DIFFICULTY_STYLES.Moderate;
  const sizeClass =
    size === "md"
      ? "px-3 py-1 text-sm font-semibold"
      : "px-2.5 py-0.5 text-xs font-semibold";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full ${sizeClass} ${style.badge}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} />
      {style.label}
    </span>
  );
}

/**
 * Splits a verbose summary into a concise primary headline and optional detail
 * without ever truncating with "...".
 */
function splitHeadlineAndDetail(raw: string): {
  headline: string;
  detail: string | null;
} {
  const text = raw.trim();
  if (!text) return { headline: "None reported", detail: null };

  if (text.includes(" — ")) {
    const [head, ...rest] = text.split(" — ");
    return { headline: head.trim(), detail: rest.join(" — ").trim() || null };
  }

  if (text.includes("; ")) {
    const [head, ...rest] = text.split("; ");
    return { headline: head.trim(), detail: rest.join("; ").trim() || null };
  }

  const parenMatch = text.match(/^([^(]+?)\s*\(([^)]+)\)\s*\.?$/);
  if (parenMatch && parenMatch[1].trim().length >= 4) {
    return {
      headline: parenMatch[1].trim(),
      detail: parenMatch[2].trim(),
    };
  }

  const sentenceIdx = text.indexOf(". ");
  if (sentenceIdx > 10 && sentenceIdx < text.length - 3) {
    return {
      headline: text.slice(0, sentenceIdx).trim(),
      detail: text.slice(sentenceIdx + 2).trim(),
    };
  }

  const embeddedParen = text.match(/^(.+?)\s*\(([^)]+)\)(.*)$/);
  if (text.length > 68 && embeddedParen) {
    const cleanHead = `${embeddedParen[1].trim()}${embeddedParen[3]}`.trim();
    const commaIdx = cleanHead.indexOf(", ");
    if (cleanHead.length > 68 && commaIdx > 18) {
      return {
        headline: cleanHead.slice(0, commaIdx).trim(),
        detail: `${cleanHead.slice(commaIdx + 2).trim()} (${embeddedParen[2].trim()})`,
      };
    }
    return {
      headline: cleanHead,
      detail: embeddedParen[2].trim(),
    };
  }

  return { headline: text, detail: null };
}

export default function ReadinessScorecard({
  guide,
  onJumpToRecovery,
}: ReadinessScorecardProps) {
  const diffMeta =
    DIFFICULTY_STYLES[guide.difficulty] || DIFFICULTY_STYLES.Moderate;
  const sandboxParts = splitHeadlineAndDetail(guide.time_to_sandbox);
  const prodParts = splitHeadlineAndDetail(guide.time_to_production);
  const blockerParts = splitHeadlineAndDetail(guide.primary_blocker);

  const isManagedAvailable = guide.composio_managed_status
    .toLowerCase()
    .includes("managed available");

  const isImmediateExternal = guide.time_to_production
    .toLowerCase()
    .includes("instant");

  const externalHeadline = isImmediateExternal
    ? "Immediate"
    : prodParts.headline;
  const externalCaption = isImmediateExternal
    ? "Works for any user right away"
    : "Approval wait for external users";

  return (
    <section aria-label="Readiness Summary">
      <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.03)]">
        {/* Top Strip: Composio Quick Start */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200/80 bg-slate-50/80 px-6 py-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Composio Quick Start
            </span>
            <span
              title={guide.composio_managed_status}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                isManagedAvailable
                  ? "border-emerald-200/80 bg-emerald-50 text-emerald-700"
                  : "border-slate-200 bg-white text-slate-700"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  isManagedAvailable ? "bg-emerald-500" : "bg-slate-400"
                }`}
              />
              {isManagedAvailable
                ? "Ready with Composio Auth"
                : "Custom App Required"}
            </span>
          </div>
          <p className="text-xs text-slate-600">
            Test immediately using Composio&apos;s built-in OAuth — switch to
            your own credentials below when launching to users.
          </p>
        </div>

        {/* 4-Column Plain-English Summary Grid */}
        <div className="grid grid-cols-1 divide-y divide-slate-200/80 bg-white sm:grid-cols-2 sm:divide-x sm:divide-y-0 lg:grid-cols-4">
          {/* Column 1: Setup Difficulty */}
          <div className="flex flex-col justify-between gap-2 px-6 py-5">
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <Gauge className="h-3.5 w-3.5 text-slate-400" />
              Setup Difficulty
            </div>

            <div className="flex items-center">
              <DifficultyBadge difficulty={guide.difficulty} size="md" />
            </div>

            <p className="mt-auto pt-3 text-xs leading-relaxed text-slate-500">
              {diffMeta.caption}
            </p>
          </div>

          {/* Column 2: Estimated Time */}
          <div
            title={guide.time_to_sandbox}
            className="flex flex-col justify-between gap-2 px-6 py-5"
          >
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <Clock className="h-3.5 w-3.5 text-slate-400" />
              Estimated Time
            </div>

            <div>
              <p className="text-[15px] font-semibold leading-snug text-slate-900">
                {sandboxParts.headline}
              </p>
              {sandboxParts.detail && (
                <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">
                  {sandboxParts.detail}
                </p>
              )}
            </div>

            <p className="mt-auto pt-3 text-xs leading-relaxed text-slate-500">
              {guide.difficulty === "Easy"
                ? "Instant credentials"
                : "To get working test credentials"}
            </p>
          </div>

          {/* Column 3: External Users */}
          <div
            title={guide.time_to_production}
            className="flex flex-col justify-between gap-2 px-6 py-5"
          >
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <ShieldAlert className="h-3.5 w-3.5 text-slate-400" />
              External Users
            </div>

            <div>
              <p className="text-[15px] font-semibold leading-snug text-slate-900">
                {externalHeadline}
              </p>
              {!isImmediateExternal && prodParts.detail && (
                <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">
                  {prodParts.detail}
                </p>
              )}
            </div>

            <p className="mt-auto pt-3 text-xs leading-relaxed text-slate-500">
              {externalCaption}
            </p>
          </div>

          {/* Column 4: Main Watch-Out */}
          <div
            title={guide.primary_blocker}
            className="flex flex-col justify-between gap-2 px-6 py-5"
          >
            <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
              Main Watch-Out
            </div>

            <p className="text-[15px] font-semibold leading-snug text-slate-900">
              {blockerParts.headline}
            </p>

            <div className="mt-auto pt-3">
              <a
                href="#blocker-recovery"
                onClick={(e) => {
                  if (onJumpToRecovery) {
                    e.preventDefault();
                    onJumpToRecovery(e);
                  }
                }}
                className="inline-flex items-center text-xs font-medium text-indigo-600 transition hover:text-indigo-700 hover:underline"
              >
                See how to fix →
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
