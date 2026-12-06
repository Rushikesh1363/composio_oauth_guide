import { useState } from "react";
import {
  Bot,
  Check,
  ChevronDown,
  ChevronUp,
  Code2,
  Copy,
  UserCheck,
} from "lucide-react";
import { OAuthGuide } from "../types";

interface AgentHumanSplitProps {
  guide: OAuthGuide;
}

export default function AgentHumanSplit({ guide }: AgentHumanSplitProps) {
  const [copied, setCopied] = useState(false);
  const [expanded, setExpanded] = useState(true);

  const handleCopyArtifact = async () => {
    if (!guide.copyable_artifact) return;
    await navigator.clipboard.writeText(guide.copyable_artifact);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <section aria-label="Agent vs Human Responsibility Split">
      <div className="mb-4">
        <h2 className="text-lg font-semibold tracking-tight text-slate-900">
          Agent vs. Human Responsibility Split
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Delegate deterministic OAuth scaffolding to your coding agent; keep
          human identity, 2FA, and legal ownership explicitly manual.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Left Column: AI Agent Can Automate */}
        <div className="flex flex-col rounded-xl border border-emerald-200/90 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-emerald-100 bg-emerald-50/60 px-5 py-3.5 rounded-t-xl">
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-white shadow-sm">
                <Bot className="h-4 w-4" />
              </span>
              <div>
                <h3 className="text-sm font-semibold text-emerald-950">
                  What Your AI Agent Can Automate
                </h3>
                <p className="text-xs text-emerald-700">
                  Deterministic configs, manifests &amp; scope validation
                </p>
              </div>
            </div>
            <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
              {guide.agent_can_automate.length} tasks
            </span>
          </div>

          <div className="flex-1 p-5">
            <ul className="space-y-2.5">
              {guide.agent_can_automate.map((item, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2.5 text-sm leading-relaxed text-slate-700"
                >
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-500" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>

            {guide.copyable_artifact && (
              <div className="mt-5 overflow-hidden rounded-lg border border-slate-800 bg-slate-950">
                <div className="flex items-center justify-between border-b border-slate-800 px-3.5 py-2.5">
                  <button
                    type="button"
                    onClick={() => setExpanded((prev) => !prev)}
                    className="flex items-center gap-2 text-left text-xs font-medium text-slate-200 hover:text-white"
                  >
                    <Code2 className="h-3.5 w-3.5 text-emerald-400" />
                    <span className="truncate">
                      {guide.copyable_artifact_title || "Starter OAuth Artifact"}
                    </span>
                    {expanded ? (
                      <ChevronUp className="h-3.5 w-3.5 text-slate-400" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={handleCopyArtifact}
                    className="inline-flex items-center gap-1.5 rounded-md bg-slate-800 px-2.5 py-1 text-xs font-medium text-slate-200 transition hover:bg-slate-700 hover:text-white"
                  >
                    {copied ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-emerald-400" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copy
                      </>
                    )}
                  </button>
                </div>

                {expanded && (
                  <pre className="max-h-72 overflow-x-auto overflow-y-auto p-3.5 font-mono text-xs leading-relaxed text-slate-200">
                    <code>{guide.copyable_artifact}</code>
                  </pre>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Human Must Take Over */}
        <div className="flex flex-col rounded-xl border border-amber-200/90 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-amber-100 bg-amber-50/70 px-5 py-3.5 rounded-t-xl">
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-600 text-white shadow-sm">
                <UserCheck className="h-4 w-4" />
              </span>
              <div>
                <h3 className="text-sm font-semibold text-amber-950">
                  Where You Must Take Over Manually
                </h3>
                <p className="text-xs text-amber-800">
                  Identity, 2FA, DNS verification &amp; review submission
                </p>
              </div>
            </div>
            <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
              {guide.human_must_do.length} tasks
            </span>
          </div>

          <div className="flex flex-1 flex-col justify-between p-5">
            <ul className="space-y-3">
              {guide.human_must_do.map((item, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2.5 text-sm leading-relaxed text-slate-700"
                >
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-500" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>

            <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-xs leading-relaxed text-slate-600">
              <strong className="font-semibold text-slate-800">
                Why we don&apos;t headless-automate these steps:
              </strong>{" "}
              Provider portals gate secret generation, domain ownership, and app
              reviews behind 2FA/passkeys, CAPTCHAs, and legal attestations.
              Automating browser clicks here breaks reliably and can violate
              provider Terms of Service.
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
