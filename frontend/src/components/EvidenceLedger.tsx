import { useState } from "react";
import {
  AlertCircle,
  BookOpenCheck,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ExternalLink,
  HelpCircle,
  ShieldCheck,
  Sparkles,
  Terminal,
} from "lucide-react";
import { EvidenceItem, EvidenceStatus } from "../types";

interface EvidenceLedgerProps {
  items: EvidenceItem[];
  agentTrace: string[];
}

const STATUS_META: Record<
  EvidenceStatus,
  {
    label: string;
    badgeClass: string;
    cardClass: string;
    icon: typeof CheckCircle2;
    description: string;
  }
> = {
  tested_live: {
    label: "Tested in Portal",
    badgeClass: "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-600/20",
    cardClass:
      "border-[1.5px] border-emerald-300 bg-emerald-50/15 hover:border-emerald-400",
    icon: CheckCircle2,
    description: "Verified directly inside the live developer portal",
  },
  doc_verified: {
    label: "Official Docs",
    badgeClass: "bg-sky-50 text-sky-700 ring-1 ring-sky-600/20",
    cardClass:
      "border-[1.5px] border-sky-300 bg-sky-50/15 hover:border-sky-400",
    icon: BookOpenCheck,
    description: "Confirmed directly against official provider documentation",
  },
  corrected: {
    label: "Important Nuance",
    badgeClass: "bg-indigo-50 text-indigo-700 ring-1 ring-indigo-600/20",
    cardClass:
      "border-[1.5px] border-indigo-300 bg-indigo-50/15 hover:border-indigo-400",
    icon: AlertCircle,
    description: "Key gotcha or nuance that commonly trips up developers",
  },
  platform_verified: {
    label: "Composio Standard",
    badgeClass: "bg-indigo-50 text-indigo-700 ring-1 ring-indigo-600/20",
    cardClass:
      "border-[1.5px] border-indigo-300 bg-indigo-50/15 hover:border-indigo-400",
    icon: ShieldCheck,
    description: "Built-in Composio OAuth callback or auth config standard",
  },
  uncertain: {
    label: "Verify in Portal",
    badgeClass: "bg-amber-50 text-amber-800 ring-1 ring-amber-500/30",
    cardClass:
      "border-[1.5px] border-amber-300 bg-amber-50/20 hover:border-amber-400",
    icon: HelpCircle,
    description: "Not published in official docs — double-check in the portal",
  },
};

const ALL_STATUSES: EvidenceStatus[] = [
  "tested_live",
  "doc_verified",
  "corrected",
  "platform_verified",
  "uncertain",
];

export default function EvidenceLedger({
  items,
  agentTrace,
}: EvidenceLedgerProps) {
  const [filter, setFilter] = useState<EvidenceStatus | "all">("all");
  const [traceOpen, setTraceOpen] = useState(false);

  const counts = ALL_STATUSES.reduce<Record<EvidenceStatus, number>>(
    (acc, status) => {
      acc[status] = items.filter((item) => item.status === status).length;
      return acc;
    },
    {
      tested_live: 0,
      doc_verified: 0,
      corrected: 0,
      platform_verified: 0,
      uncertain: 0,
    }
  );

  const filteredItems =
    filter === "all" ? items : items.filter((item) => item.status === filter);

  return (
    <section aria-label="How We Verified This Guide">
      <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-[0_1px_3px_rgba(15,23,42,0.03)]">
        {/* Card Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 bg-slate-50/80 px-6 py-4">
          <div>
            <h2 className="font-display text-base font-semibold text-slate-900">
              How We Verified This Guide
            </h2>
            <p className="mt-0.5 text-[13.5px] text-slate-600">
              Every detail is checked against live developer portals or official
              docs—and anything uncertain is flagged honestly.
            </p>
          </div>

          {/* Filter Pills */}
          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setFilter("all")}
              className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                filter === "all"
                  ? "bg-slate-900 text-white"
                  : "border border-slate-200/80 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900"
              }`}
            >
              All ({items.length})
            </button>
            {ALL_STATUSES.map((status) => {
              const count = counts[status];
              if (count === 0) return null;
              const meta = STATUS_META[status];
              return (
                <button
                  key={status}
                  type="button"
                  onClick={() => setFilter(status)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    filter === status
                      ? "bg-slate-900 text-white"
                      : "border border-slate-200/80 bg-white text-slate-600 hover:border-slate-300 hover:text-slate-900"
                  }`}
                >
                  {meta.label} ({count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Claim Cards Body */}
        <div className="space-y-3 bg-white p-5">
          {filteredItems.map((item, index) => {
            const meta = STATUS_META[item.status] || STATUS_META.uncertain;
            const Icon = meta.icon;
            return (
              <div
                key={index}
                className={`rounded-xl p-4 transition-colors ${meta.cardClass}`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <span
                    title={meta.description}
                    className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${meta.badgeClass}`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    {meta.label}
                  </span>

                  {item.source_url && (
                    <a
                      href={item.source_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700 hover:underline"
                    >
                      Official Source
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>

                <p className="mt-2.5 text-[14.5px] font-medium leading-[1.6] text-slate-900">
                  {item.claim}
                </p>
                <p className="mt-1 text-[13px] leading-relaxed text-slate-600">
                  {item.note}
                </p>
              </div>
            );
          })}
        </div>

        {/* Collapsible Research Log Footer */}
        {agentTrace.length > 0 && (
          <div className="border-t border-slate-200/80 bg-slate-50/70">
            <button
              type="button"
              onClick={() => setTraceOpen((prev) => !prev)}
              className="flex w-full items-center justify-between px-6 py-3.5 text-left text-xs font-semibold text-slate-700 transition hover:bg-slate-100/70"
            >
              <span className="flex items-center gap-2">
                <Terminal className="h-3.5 w-3.5 text-indigo-600" />
                Research Log ({agentTrace.length} steps)
              </span>
              {traceOpen ? (
                <ChevronDown className="h-4 w-4 text-slate-400" />
              ) : (
                <ChevronRight className="h-4 w-4 text-slate-400" />
              )}
            </button>

            {traceOpen && (
              <div className="border-t border-slate-200/80 bg-slate-950 px-6 py-4 font-mono text-xs text-slate-300">
                <ol className="space-y-2">
                  {agentTrace.map((step, i) => (
                    <li key={i} className="flex items-start gap-2.5">
                      <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-400" />
                      <span>
                        <span className="text-slate-500">[{i + 1}]</span> {step}
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
